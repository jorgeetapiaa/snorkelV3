# API_SEED_PATH

When API_SEED_PATH points at a readable JSON file, the server loads { "users": [ ... ] } at startup. If the variable is unset or the path is missing, the server behaves as if the user list were empty (single-page mode).
