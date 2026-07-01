#!/bin/bash
set -e
cd /app/src

# Bug 1: JSON tag "availableSlots" should be "available_slots"
sed -i 's/`json:"availableSlots"`/`json:"available_slots"`/' models.go

# Bug 2: UpdateNotaryRequest value types -> pointers
cat > /tmp/fix_update_struct.py << 'PYEOF'
with open("models.go", "r") as f:
    content = f.read()
old = """type UpdateNotaryRequest struct {
\tName          string  `json:"name"`
\tDocCategory string  `json:"doc_category"`
\tServiceFee float64 `json:"service_fee"`
\tMaxDailySlots int     `json:"max_daily_slots"`
\tYearsCommissioned int     `json:"years_commissioned"`
}"""
new = """type UpdateNotaryRequest struct {
\tName          *string  `json:"name"`
\tDocCategory *string  `json:"doc_category"`
\tServiceFee *float64 `json:"service_fee"`
\tMaxDailySlots *int     `json:"max_daily_slots"`
\tYearsCommissioned *int     `json:"years_commissioned"`
}"""
content = content.replace(old, new)
with open("models.go", "w") as f:
    f.write(content)
PYEOF
python3 /tmp/fix_update_struct.py

# Bug 3: middleware WriteHeader doesn't propagate
cat > /tmp/fix_mw.py << 'PYEOF'
with open("middleware.go", "r") as f:
    content = f.read()
old = """func (lw *loggingWriter) WriteHeader(code int) {
\tlw.status = code
}"""
new = """func (lw *loggingWriter) WriteHeader(code int) {
\tlw.status = code
\tlw.ResponseWriter.WriteHeader(code)
}"""
content = content.replace(old, new)
with open("middleware.go", "w") as f:
    f.write(content)
PYEOF
python3 /tmp/fix_mw.py

# Bug 4: pagination offset
sed -i 's/offset := page \* limit/offset := (page - 1) * limit/' service.go

# Bug 5: search exact match -> LIKE
cat > /tmp/fix_search.py << 'PYEOF'
with open("service.go", "r") as f:
    content = f.read()
old = """\tif search != "" {
\t\tquery += " AND name = ?"
\t\targs = append(args, search)
\t}"""
new = """\tif search != "" {
\t\tquery += " AND name LIKE ?"
\t\targs = append(args, "%"+search+"%")
\t}"""
content = content.replace(old, new)
with open("service.go", "w") as f:
    f.write(content)
PYEOF
python3 /tmp/fix_search.py

# Bug 6: availability check <= instead of <
sed -i 's/if availUnits <= req\.Units/if availUnits < req.Units/' service.go

# Bug 7: due date uses hours instead of days
sed -i 's/5 \* time\.Hour/5 * 24 * time.Hour/' service.go

# Bug 8: blanket UPDATE -> merge with existing
cat > /tmp/fix_update.py << 'PYEOF'
with open("service.go", "r") as f:
    content = f.read()
old = """\t_, err := s.GetByID(id)
\tif err != nil { return nil, err }

\tnow := time.Now().UTC()
\t_, err = s.db.Exec(
\t\t"UPDATE notaries SET name = ?, doc_category = ?, service_fee = ?, max_daily_slots = ?, years_commissioned = ?, updated_at = ? WHERE id = ?",
\t\treq.Name, req.DocCategory, req.ServiceFee, req.MaxDailySlots, req.YearsCommissioned, now, id,
\t)
\tif err != nil { return nil, err }
\treturn s.GetByID(id)"""
new = """\texisting, err := s.GetByID(id)
\tif err != nil { return nil, err }

\tname := existing.Name
\tif req.Name != nil { name = *req.Name }
\tdoc_categoryVal := existing.DocCategory
\tif req.DocCategory != nil { doc_categoryVal = *req.DocCategory }
\tservice_feeVal := existing.ServiceFee
\tif req.ServiceFee != nil { service_feeVal = *req.ServiceFee }
\tmax_daily_slotsVal := existing.MaxDailySlots
\tif req.MaxDailySlots != nil { max_daily_slotsVal = *req.MaxDailySlots }
\tyears_commissionedVal := existing.YearsCommissioned
\tif req.YearsCommissioned != nil { years_commissionedVal = *req.YearsCommissioned }

\tnow := time.Now().UTC()
\t_, err = s.db.Exec(
\t\t"UPDATE notaries SET name = ?, doc_category = ?, service_fee = ?, max_daily_slots = ?, years_commissioned = ?, updated_at = ? WHERE id = ?",
\t\tname, doc_categoryVal, service_feeVal, max_daily_slotsVal, years_commissionedVal, now, id,
\t)
\tif err != nil { return nil, err }
\treturn s.GetByID(id)"""
# Only replace in the Update function context
idx = content.find("func (s *NotaryService) Update(")
if idx >= 0:
    chunk = content[idx:]
    chunk = chunk.replace(old.strip(), new.strip(), 1)
    content = content[:idx] + chunk
with open("service.go", "w") as f:
    f.write(content)
PYEOF
python3 /tmp/fix_update.py

# Bug 9: Return doesn't restore availability
cat > /tmp/fix_return.py << 'PYEOF'
with open("service.go", "r") as f:
    content = f.read()
old = '\tlog.Printf("Appointment %d returned (notary=%d, units=%d)", id, notaryID, units)'
new = '\ts.db.Exec("UPDATE notaries SET available_slots = available_slots + ?, updated_at = ? WHERE id = ?",\n\t\tunits, time.Now().UTC(), notaryID)\n\n\tlog.Printf("Appointment %d returned (notary=%d, units=%d)", id, notaryID, units)'
content = content.replace(old, new)
with open("service.go", "w") as f:
    f.write(content)
PYEOF
python3 /tmp/fix_return.py

# Bug 10: Create sets availability to 0 instead of totalVal
sed -i 's/, 0, req\.YearsCommissioned, now, now/, totalVal, req.YearsCommissioned, now, now/' service.go

# Bug 11: List filters by status
sed -i "s/WHERE o.status = 'active' ORDER/ORDER/" service.go

# Bug 12: Create returns 200 instead of 201
cat > /tmp/fix_create_status.py << 'PYEOF'
with open("handlers.go", "r") as f:
    content = f.read()
old = '\twriteJSON(w, http.StatusOK, p)\n}\n\nfunc (h *Handlers) UpdateNotary'
new = '\twriteJSON(w, http.StatusCreated, p)\n}\n\nfunc (h *Handlers) UpdateNotary'
content = content.replace(old, new)
with open("handlers.go", "w") as f:
    f.write(content)
PYEOF
python3 /tmp/fix_create_status.py

# Bug 13: Delete returns 200+JSON instead of 204
sed -i 's/writeJSON(w, http\.StatusOK, map\[string\]string{"message": "Notary deleted"})/w.WriteHeader(http.StatusNoContent)/' handlers.go

# Bug 14: GetAppointment direct SQL -> use service
cat > /tmp/fix_get_txn.py << 'PYEOF'
with open("handlers.go", "r") as f:
    content = f.read()
old = """\tvar txn Appointment
\terr = h.db.QueryRow(
\t\t"SELECT id, notary_id, client_name, units, status, due_date, created_at FROM appointments WHERE id = ?", id,
\t).Scan(&txn.ID, &txn.NotaryID, &txn.ClientName, &txn.Units, &txn.Status, &txn.DueDate, &txn.CreatedAt)
\tif err == sql.ErrNoRows { writeError(w, http.StatusNotFound, "Appointment not found"); return }
\tif err != nil { writeError(w, http.StatusInternalServerError, "Failed to query appointment"); return }
\twriteJSON(w, http.StatusOK, txn)"""
new = """\ttxn, err := h.appointments.GetByID(id)
\tif errors.Is(err, ErrNotFound) { writeError(w, http.StatusNotFound, "Appointment not found"); return }
\tif err != nil { writeError(w, http.StatusInternalServerError, "Failed to query appointment"); return }
\twriteJSON(w, http.StatusOK, txn)"""
content = content.replace(old, new)
with open("handlers.go", "w") as f:
    f.write(content)
PYEOF
python3 /tmp/fix_get_txn.py

# Rebuild
go build -o /app/server .
echo "All bugs fixed. Server rebuilt."
