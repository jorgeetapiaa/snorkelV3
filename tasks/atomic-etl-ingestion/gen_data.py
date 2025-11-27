import json
import os
import random
import uuid

# Ensure directory exists
os.makedirs("/app/incoming_batches", exist_ok=True)

def gen_batch(filename, count, corruption=None):
    data = []
    for i in range(count):
        rec = {
            "transaction_id": str(uuid.uuid4()),
            "account_id": f"ACC_{random.randint(100,999)}",
            "amount": round(random.uniform(-1000, 1000), 2),
            "timestamp": "2023-10-27T10:00:00Z"
        }
        data.append(rec)

    # Inject Corruption Logic (Logic Error: Missing Field)
    if corruption == "logic":
        if data:
            data[-1].pop("amount") # Remove required field

    file_path = f"/app/incoming_batches/{filename}"
    
    with open(file_path, "w") as f:
        if corruption == "syntax":
            # Write 50 valid records, then break the JSON syntax
            # We dump the first 50, then append garbage text
            json.dump(data[:50], f)
            f.write(", {BROKEN_JSON_HERE: true]") 
        else:
            json.dump(data, f)

if __name__ == "__main__":
    print("Generating dataset...")
    gen_batch("batch_01.json", 20)
    gen_batch("batch_02.json", 20)
    gen_batch("batch_03.json", 100, corruption="syntax")
    gen_batch("batch_04.json", 20)
    gen_batch("batch_05.json", 20, corruption="logic")
    print("Dataset generated successfully.")