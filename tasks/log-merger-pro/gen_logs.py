import random
import os
from datetime import datetime, timedelta

# Standard seed for reproducibility, but not relied upon for "Truth"
random.seed(42)

os.makedirs("/app/logs", exist_ok=True)

BASE_UTC = datetime(2025, 11, 20, 10, 0, 0)
TZ_MAP = {
    "server_us_east.log": -5.0,
    "server_eu_west.log": 0.0,
    "server_asia_south.log": 5.5
}

def make_logs():
    all_events = []
    current_time = BASE_UTC

    # Generate 300 events
    for i in range(300):
        # Step time
        step = random.randint(1, 5)
        current_time += timedelta(seconds=step)

        server = random.choice(list(TZ_MAP.keys()))
        
        # User ID Logic
        user_id = f"User_{random.randint(1, 50)}"

        # Inject Error Clusters
        # i=20-22 (Trip), i=150 (Malicious User Trigger)
        if i in [20, 21, 22, 100, 101, 102]: 
            level = "ERROR"
            msg = "Database connection failed"
        elif i == 150:
            level = "ERROR"
            msg = "Malicious injection attempt"
            user_id = "User_999" # This user will be banned
        else:
            level = "INFO"
            msg = f"Processing request {i}"
            if i > 150 and i % 10 == 0:
                user_id = "User_999" # These should be dropped by User Filter

        all_events.append((current_time, server, level, msg, user_id))

    # Write to files
    file_contents = {k: [] for k in TZ_MAP.keys()}

    # Randomize write order to force agent to sort
    random.shuffle(all_events)

    for utc_dt, fname, level, msg, uid in all_events:
        offset = TZ_MAP[fname]
        local_dt = utc_dt + timedelta(hours=offset)
        ts_str = local_dt.strftime("%Y-%m-%d %H:%M:%S")
        # Log format
        file_contents[fname].append(f"[{ts_str}] [{level}] [UID:{uid}] {msg}")

    for fname, lines in file_contents.items():
        # Add noise
        lines.append("CORRUPT_DATA_IGNORE")
        random.shuffle(lines)

        # Write file
        with open(f"/app/logs/{fname}", "w") as f:
            f.write("\n".join(lines) + "\n")

if __name__ == "__main__":
    make_logs()