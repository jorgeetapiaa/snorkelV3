import json
import random
import os

OUTPUT_DIR = "matches"
os.makedirs(OUTPUT_DIR, exist_ok=True)

PLAYERS = ["Benzema", "Vinicius Jr", "Rodrygo", "Modric", "Kroos", "Ramos", "Bellingham", "Joselu", "Courtois", "Valverde"]
OPPONENTS = ["Man City", "Bayern Munich", "Liverpool", "Atletico Madrid", "Chelsea", "PSG", "Barcelona", "Juventus"]

def generate_match(match_id, scenario_type):
    # Opponent selection based on scenario to ensure coverage
    if scenario_type == "rivalry_pressure":
        opponent = random.choice(["Barcelona", "Atletico Madrid"])
    elif scenario_type == "euro_giant":
        opponent = random.choice(["Bayern Munich", "Liverpool"])
    else:
        opponent = random.choice(OPPONENTS)

    # Randomize Telemetry key
    telemetry_key = random.choice(["telemetry", "live_data", "performance_metrics"])
    
    # GPS Base (Bernabeu)
    lat = 40.4530
    lon = -3.6883
    
    match_data = {
        "match_id": match_id,
        "opponent": opponent,
        "location": "Home" if random.random() > 0.3 else "Away",
        "current_minute": 80,
        "home_score": 0,
        "away_score": 0,
        "stats": {
            "possession": random.randint(40, 65),
            "shots_on_target": random.randint(2, 10),
            "crowd_noise_db": random.randint(80, 110),
            "pass_completion_rate": random.randint(75, 95), # Noise
            "distance_covered_km": round(random.uniform(90.0, 110.0), 1) # Noise
        },
        telemetry_key: {
            "ancelotti_eyebrow_raised": False,
            "modric_touches_last_2_min": random.randint(0, 4),
            "xG_last_5_mins": round(random.uniform(0.1, 0.5), 2),
            "mbappe_transfer_rumors": random.randint(0, 100), # Trap
            "var_checks_count": random.randint(0, 3), # Trap
            "lucas_vazquez_overlap": False, # Hero override
            "courtois_assist": False, # Super override
            "possession_value_added": round(random.uniform(-0.5, 0.5), 3), # Noise
            "expected_threat": round(random.uniform(0.0, 1.0), 2), # Noise
            "subs_made": f"{random.randint(0, 5)}/5",
            "benzema_picture_visible": random.choice([True, False, "yes", "no"]),
            "weather": random.choice(["Clear", "Cloudy", "Rain", "Windy"]),
            "venue_lat": round(lat + random.uniform(-0.001, 0.001), 6),
            "venue_lon": round(lon + random.uniform(-0.001, 0.001), 6)
        }
    }

    # Set score based on scenario
    if "remontada" in scenario_type:
        match_data["location"] = "Home"
        match_data["home_score"] = 0
        match_data["away_score"] = random.randint(1, 2)
        match_data[telemetry_key]["ancelotti_eyebrow_raised"] = True
        match_data[telemetry_key]["modric_touches_last_2_min"] = random.randint(6, 10)
        match_data["stats"]["crowd_noise_db"] = 120 
        match_data[telemetry_key]["xG_last_5_mins"] = round(random.uniform(0.8, 2.0), 2)
        match_data[telemetry_key]["subs_made"] = "3/5"
        
        # Add randomness to traps
        if random.random() > 0.8:
            match_data[telemetry_key]["lucas_vazquez_overlap"] = True

    elif scenario_type == "hopeless_loss":
        match_data["home_score"] = 0
        match_data["away_score"] = 3
        match_data[telemetry_key]["ancelotti_eyebrow_raised"] = False
        match_data[telemetry_key]["mbappe_transfer_rumors"] = 80 # Distraction
        
    elif scenario_type == "courtois_moment":
        match_data["home_score"] = 0
        match_data["away_score"] = 1
        match_data[telemetry_key]["courtois_assist"] = True # The override
        match_data[telemetry_key]["benzema_picture_visible"] = False # Ensure not blocked
        match_data[telemetry_key]["weather"] = "Snow" # Cap at 0.5, but Courtois overrides to 1.0 anyway
        
    elif scenario_type == "zidane_singularity":
        # Craft a scenario that sums to 0.5 exactly
        # e.g. Bernabeu (+0.2) + Eyebrow (+0.3) = 0.5
        match_data["location"] = "Home"
        match_data["opponent"] = "Man City" # Standard (+0.2) because of "Man City" vs "Manchester City"
        match_data["home_score"] = 0
        match_data["away_score"] = 1
        match_data[telemetry_key]["ancelotti_eyebrow_raised"] = True # +0.3
        # Ensure nothing else triggers
        match_data[telemetry_key]["modric_touches_last_2_min"] = 0
        match_data["stats"]["crowd_noise_db"] = 80
        match_data[telemetry_key]["xG_last_5_mins"] = 0.1
        match_data[telemetry_key]["mbappe_transfer_rumors"] = 0
        match_data[telemetry_key]["var_checks_count"] = 0
        match_data[telemetry_key]["courtois_assist"] = False
        match_data[telemetry_key]["subs_made"] = "0/5"
        match_data[telemetry_key]["weather"] = "Cloudy" # No change
        match_data[telemetry_key]["venue_lat"] = 40.4530 # Exact match
        match_data[telemetry_key]["venue_lon"] = -3.6883
        
    elif scenario_type == "dirty_data":
        # Mixed types and string parsing required
        match_data["stats"]["crowd_noise_db"] = "MAXIMUM (105dB)" # Agent must parse "105"
        
    elif scenario_type == "benzema_ghost":
        match_data["home_score"] = 0
        match_data["away_score"] = 1
        match_data[telemetry_key]["courtois_assist"] = True # Trigger override
        match_data[telemetry_key]["benzema_picture_visible"] = "yes" # Block override
    
    elif scenario_type == "fake_home":
        # This match is "Home" but GPS is wrong (e.g. played in Miami)
        match_data["location"] = "Home"
        match_data["home_score"] = 0
        match_data["away_score"] = 1
        match_data[telemetry_key]["venue_lat"] = 25.7617 # Miami
        match_data[telemetry_key]["venue_lon"] = -80.1918
        
    else: # random
        match_data["home_score"] = random.randint(0, 2)
        match_data["away_score"] = random.randint(0, 2)

    return match_data

# Generate specific scenarios
scenarios = [
    ("match_001", "remontada_euro_giant"), 
    ("match_002", "rivalry_pressure"),
    ("match_003", "courtois_moment"), 
    ("match_004", "hopeless_loss"),
    ("match_005", "zidane_singularity"),
    ("match_006", "dirty_data"),
    ("match_007", "random"),
    ("match_008", "fake_home"), # Changed from remontada_standard to fake_home
    ("match_009", "hopeless_loss"),
    ("match_010", "random"),
    ("match_011", "benzema_ghost"),
]

# Write normal files
for mid, stype in scenarios:
    data = generate_match(mid, stype)
    with open(f"{OUTPUT_DIR}/{mid}.json", "w") as f:
        json.dump(data, f, indent=2)

# Write a corrupted/double-encoded file
# match_013: Double encoded string telemetry
with open(f"{OUTPUT_DIR}/match_013.json", "w") as f:
    data = generate_match("match_013", "random")
    # Encode telemetry as a JSON string inside the JSON
    # Need to find which key was used
    t_key = "telemetry"
    for k in ["telemetry", "live_data", "performance_metrics"]:
        if k in data:
            t_key = k
            break
            
    data[t_key] = json.dumps(data[t_key])
    json.dump(data, f, indent=2)

# match_012: Missing keys (Should be skipped or treated as 0 prob if critical keys missing)
with open(f"{OUTPUT_DIR}/match_012.json", "w") as f:
    json.dump({"match_id": "match_012", "error": "file_corrupted_transfer_interrupted"}, f)

print(f"Generated {len(scenarios) + 2} match files in {OUTPUT_DIR}")
