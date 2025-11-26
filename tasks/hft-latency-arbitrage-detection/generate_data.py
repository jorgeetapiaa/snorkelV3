import csv
import random
import datetime
import os

random.seed(42)

REF_TIME = datetime.datetime(2025, 11, 20, 9, 30, 0, 0)
BASE_OFFSETS = {
    "NYSE": 0,
    "LSE": 18000000 + 1250,
    "TSE": 50400000 - 3400
}

def get_time_str(base_time, offset_ms, ex):
    t = base_time + datetime.timedelta(milliseconds=offset_ms)
    if ex == "NYSE":
        return t.strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]
    elif ex == "LSE":
        return t.strftime("%Y/%m/%d %H:%M:%S.%f")[:-3]
    return t.strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3]

headers = ["timestamp", "level", "event_type", "order_id", "metadata"]
files = {"NYSE": [], "LSE": [], "TSE": []}

# 1. Decoy Heartbeats
for ex in files:
    ts = get_time_str(REF_TIME - datetime.timedelta(seconds=10), BASE_OFFSETS[ex], ex)
    files[ex].append([ts, "INFO", "MARKET_HEARTBEAT", "", "status=TEST_SIGNAL"])

# 2. VALID Heartbeats
for i in range(3):
    is_glitch = (i == 2) 
    for ex in files:
        base_t = REF_TIME + datetime.timedelta(seconds=i)
        jitter = random.randint(-5, 5)
        real_offset = BASE_OFFSETS[ex] + 3600000 if (is_glitch and ex != "NYSE") else BASE_OFFSETS[ex] + (0 if ex == "NYSE" else jitter)
        ts = get_time_str(base_t, real_offset, ex)
        files[ex].append([ts, "INFO", "MARKET_HEARTBEAT", "", "status=VALID"])

# 3. Trades (60 total)
for i in range(60):
    # DIVISIBILITY TRAP
    # Valid: ID % Qty == 0
    # 30% chance of Invalid (Corrupt)
    is_corrupt = (random.random() < 0.30)
    
    qty = random.randint(50, 150)
    
    if is_corrupt:
        # Create a non-divisible ID
        # ID = (Qty * Multiplier) + Remainder
        multiplier = random.randint(20, 50)
        remainder = random.randint(1, qty - 1)
        oid_num = (qty * multiplier) + remainder
    else:
        # Create a divisible ID
        multiplier = random.randint(20, 50)
        oid_num = qty * multiplier
        
    oid = f"ord_{oid_num}"
    
    start_delta = i * 2000
    actual_start_time = REF_TIME + datetime.timedelta(seconds=15) + datetime.timedelta(milliseconds=start_delta)
    
    # SLA Logic
    # Corrupt trades are ALWAYS SLOW to trap the agent
    if is_corrupt:
        is_slow = True
    else:
        is_slow = (i % 5 == 0)
    
    sla_limit = 1000
    
    if is_slow:
        target_dur = sla_limit + random.randint(200, 500)
    else:
        target_dur = sla_limit - random.randint(100, 300)
        
    if target_dur < 50:
        target_dur = 50
        
    h1 = int(target_dur * 0.2)
    h2 = int(target_dur * 0.3)
    h3 = target_dur - h1 - h2

    events = [
        ("NYSE", actual_start_time, "ORDER_ROUTING", f"action=init,qty={qty}"),
        ("LSE", actual_start_time + datetime.timedelta(milliseconds=h1), "ORDER_ROUTING", "action=route"),
        ("TSE", actual_start_time + datetime.timedelta(milliseconds=h1+h2), "TRADE_EXECUTION", "price=100.50"),
        ("NYSE", actual_start_time + datetime.timedelta(milliseconds=h1+h2+h3), "TRADE_CONFIRMATION", "status=filled")
    ]
    
    for ex, t, evt, meta in events:
        ts_str = get_time_str(t, BASE_OFFSETS[ex], ex)
        files[ex].append([ts_str, "INFO", evt, oid, meta])
        
        if random.random() < 0.30:
            retry_t = t + datetime.timedelta(milliseconds=5)
            files[ex].append([get_time_str(retry_t, BASE_OFFSETS[ex], ex), "INFO", evt, oid, meta])

os.makedirs("/app/data", exist_ok=True)
filename_map = {"NYSE": "nyse", "LSE": "lse", "TSE": "tse"}

for ex, rows in files.items():
    fname = filename_map[ex]
    with open(f"/app/data/{fname}.csv", "w", newline='') as f:
        writer = csv.writer(f)
        writer.writerow(headers)
        random.shuffle(rows)
        writer.writerows(rows)