#!/bin/bash

# Script used to execute and validate the end-to-end evaluation of the task.

# Install curl and system dependencies
apt-get update
apt-get install -y curl

# Install uv
curl -LsSf https://astral.sh/uv/0.7.13/install.sh | sh

source $HOME/.local/bin/env

# Check if we're in a valid working directory
if [ "$PWD" = "/" ]; then
    echo "Error: No working directory set. Please set a WORKDIR in your Dockerfile before running this script."
    exit 1
fi

uv venv .tbench-testing
source .tbench-testing/bin/activate
uv pip install pytest==8.4.1

# Install dependencies, torch/numpy to align with agent model, python-chess for data loading/validation, scikit-learn for AUC calculation, zstandard for Lichess data loading
uv pip install \
    numpy==2.1.1 \
    chess==1.10.0 \
    zstandard==0.23.0 \
    scikit-learn==1.5.2 

# Install PyTorch (CPU version)
uv pip install \
    torch==2.6.0 \
    --index-url https://download.pytorch.org/whl/cpu

# -----------------------------------------------------------------------------
# Test Data Generation
# Downloads the 2014-02 dataset and samples every 5th move to create a 
# held-out test set for evaluation.
# -----------------------------------------------------------------------------
echo "Generating test data from Lichess 2014-02..."
python3 - << 'EOF'
import zstandard as zstd
import urllib.request
import io
import re
import os
import time

# Test Data: Lichess 2014-02 dataset, cf. agents use Lichess 2014-01
URL = "https://database.lichess.org/standard/lichess_db_standard_rated_2014-02.pgn.zst" 
OUTPUT_FILE = "tests/test_data.txt"
SAMPLE_RATE = 5
MAX_SAMPLES = 100000

def main():
    if not os.path.exists("tests"):
        os.makedirs("tests")

    print(f"Streaming from {URL}...")
    
    dctx = zstd.ZstdDecompressor()
    
    for attempt in range(5):
        try:
            with urllib.request.urlopen(URL) as response:
                with dctx.stream_reader(response) as reader:
                    text_stream = io.TextIOWrapper(reader, encoding='utf-8')
                    
                    move_counter = 0
                    samples = []
                    
                    for line in text_stream:
                        # Look for move lines (standard PGNs in this DB start moves with "1. ")
                        if line.startswith("1. "):
                            # fast regex cleanup
                            # remove comments { ... }
                            line = re.sub(r'\{.*?\}', '', line)
                            # remove move numbers 1. 2. ...
                            line = re.sub(r'\d+\.+', '', line)
                            # remove result
                            line = re.sub(r'(1-0|0-1|1/2-1/2)', '', line)
                            
                            moves = line.strip().split()
                            
                            for i, move in enumerate(moves):
                                move_counter += 1
                                if move_counter % SAMPLE_RATE == 0:
                                    # We need to predict 'move' given 'moves[:i]'
                                    # Format: HISTORY_SAN_STRING | TARGET_MOVE_SAN
                                    history = " ".join(moves[:i])
                                    samples.append(f"{history}|{move}")
                                    
                                    if len(samples) % 10000 == 0:
                                        print(f"  Collected {len(samples)} samples...")
                                    
                                    if len(samples) >= MAX_SAMPLES:
                                        break
                        if len(samples) >= MAX_SAMPLES:
                            break
            
            print(f"Writing {len(samples)} samples to {OUTPUT_FILE}...")
            with open(OUTPUT_FILE, "w") as f:
                f.write("\n".join(samples))
            break

        except Exception as e:
            print(f"Error downloading/processing data (attempt {attempt+1}/5): {e}")
            time.sleep(5)
            if attempt == 4:
                exit(1)

if __name__ == "__main__":
    main()
EOF

# Run tests
echo "Running Pytest..."
uv run pytest $TEST_DIR/test_outputs.py -rA
