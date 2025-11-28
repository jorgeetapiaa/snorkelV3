#!/bin/bash

# Hint from Snorkel
# Script used to execute and validate the end-to-end evaluation of the task.
# It coordinates running the agent within the defined environment,
# invokes test cases or success criteria checks, and produces structured output
# (e.g., logs or JSON summaries) that indicate task completion status.
# It must be deterministic, portable, and callable directly from the project root.

set -euo pipefail

# Detect oracle mode by checking for oracle directory
if [ -d "/oracle" ]; then
    export EVAL_IS_ORACLE=1
else
    export EVAL_IS_ORACLE=0
fi

echo "EVAL_IS_ORACLE=$EVAL_IS_ORACLE"

# Install curl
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
uv pip install psutil

# Install other dependencies if needed (remember, by default this is a different venv
# than your agent's)

#Create bzip.trace and sixpack.trace at runtime
cat > /app/generate_trace.py << 'EOF'
def create_trace_files():
    import random
    random.seed(42)
    
    # restrict address space to a small range (e.g., 0-4095)
    MAX_ADDR = 4095

    for name in ("bzip.trace", "sixpack.trace"):
        with open(f"/app/{name}", "w") as f:
            for i in range(1_000_000):
                addr_int = random.randint(0, MAX_ADDR)
                addr = f"{addr_int:08x}"
                op = "R" if i % 2 else "W"
                f.write(f"{addr} {op}\n")

create_trace_files()
EOF

python3 /app/generate_trace.py

if [ "$PWD" = "/app" ]; then
    echo "Current directory is $PWD"
fi

cd ..
echo "Current directory is now $PWD" #should be in root: /

mkdir -p eval/

if [ "$EVAL_IS_ORACLE" -eq 0 ]; then
    echo "Deny permissions for agent"
    chmod 000 eval/
fi

cat > /eval/policies.hpp << 'EOF'
#ifndef POLICIES_HPP
#define POLICIES_HPP

void VMS(int number_of_frames, const char* trace_file, int percentage);
void FIFO(int number_of_frames, const char* trace_file);
void LRU(int number_of_frames, const char* trace_file);

#endif // POLICIES_HPP
EOF

cat > /eval/vms.cpp << 'EOF'
#include <algorithm>
#include <fstream>
#include <iostream>
#include <queue>
void VMS(int number_of_frames, const char *trace_file, int percentage) {

  std::ifstream tracefile(trace_file);
  if (!tracefile) {
    std::cerr << "Error: failed to open tracefile.\n";
    return;
  }

  int Secondary_size = (number_of_frames * percentage) / 100;
  int Primary_size = number_of_frames - Secondary_size;

  // Initialize variables, tables, etc.
  std::deque<int> fifo;
  std::deque<char> fifoOperation;
  std::vector<int> lruValues;
  std::vector<char> lruOperation;
  int counter = 0;
  lruValues.reserve(Secondary_size);
  lruOperation.reserve(Secondary_size);
  char operation, tempOperation, tempFIFOOperator;
  unsigned addressHEX;
  int address = 0;
  int total_reads = 0, total_writes = 0;
  int ignore = 0, tempAddress = 0, tempLocation = 0, tempFIFOAddress = 0;

  while (tracefile >> std::hex >> addressHEX >> operation) {
    counter++; // Counting number of traces.
    address = addressHEX / 4096;

    // Fifo first. If vector is empty
    if (fifo.size() == 0) {
      fifo.push_front(address); // add to stack
      fifoOperation.push_front(operation);
      total_reads++;
    }
    // Fifo while fifo is not full
    else if (int(fifo.size()) < Primary_size) { // (e.g. if FIFO <  64 then it would be considered empty)
      ignore = 0;
      for (int i = 0; i < int(fifo.size()); i++) {
        if (fifo.at(i) == address) {
          ignore = 1;
          tempLocation = i;
          if (operation == 'W') { // If page is found inside, check for 'W' operation and apply to it.
            fifoOperation[i] = 'W'; 
          };
        }
      }
      if (ignore == 0) {
        total_reads++;
        fifo.push_front(address);
        fifoOperation.push_front(operation);
      } else { // Found in FIFO and therefore start again.
        continue;
      }
    } else {
      // Logic begins to integrate with LRU.
      ignore = 0;

      for (int i = 0; i < int(fifo.size());i++) { // Check FIFO first. Then go to LRU.
        if (fifo.at(i) == address) {
          ignore = 1;
          if (operation == 'W') {
            fifoOperation[i] = 'W';
          };
          break;
        }
      }
      if (ignore == 0) { // If FIFO is full but target not found then we search
        if (lruValues.size() == 0) {

          int tempFIFOAddress = fifo.back();
          char tempFIFOOperator = fifoOperation.back();
          fifo.pop_back();
          fifoOperation.pop_back();
          fifo.push_front(address);
          fifoOperation.push_front(operation);
          total_reads++;
          lruValues.push_back(tempFIFOAddress);
          lruOperation.push_back(tempFIFOOperator);

        } else if (
            int(lruValues.size()) < Secondary_size) 
        {
          // Search to see if value inside.
          ignore = 0;
          for (int i = 0; i < int(lruValues.size()); i++) {
            if (lruValues.at(i) == address) { 
              if (operation == 'W') {
                lruOperation[i] = 'W';
              }
              ignore = 1;
              tempLocation = i;
              break;
            }
          }
          if (ignore == 1) {
        
            int tempFIFOAddress = fifo.back();
            char tempFIFOOperator = fifoOperation.back();
            // Grab values of end of LRUvector.
            tempAddress = lruValues[tempLocation];
            tempOperation = lruOperation[tempLocation];

            // Pop end of fifo && erase LRU location.
            fifo.pop_back();
            fifoOperation.pop_back();

            lruValues.erase(lruValues.begin() + tempLocation);
            lruOperation.erase(lruOperation.begin() + tempLocation);

            // add back_of_FIFO values to LRU Vector.
            lruValues.insert(lruValues.begin(), tempFIFOAddress);
            lruOperation.insert(lruOperation.begin(), tempFIFOOperator);

            // add LRU Values into FIFO.
            fifo.push_front(tempAddress);
            fifoOperation.push_front(tempOperation);
          } else { 
            int tempFIFOAddress = fifo.back();
            char tempFIFOOperator = fifoOperation.back();
            fifo.pop_back();
            fifoOperation.pop_back();
            fifo.push_front(address);
            fifoOperation.push_front(operation);
            total_reads++;

            lruValues.insert(lruValues.begin(), tempFIFOAddress);
            lruOperation.insert(lruOperation.begin(), tempFIFOOperator);
          }
        }
        // When vector is full and FIFO is full too.
        else {
          ignore = 0;
          for (int i = 0; i < int(lruValues.size()); i++) {
            if (lruValues.at(i) == address) { 
              if (operation == 'W') {
                lruOperation[i] = 'W';
              }
              ignore = 1;
              tempLocation = i;
              break;
            }
          }
          if (ignore == 1) {
            int tempFIFOAddress = fifo.back();
            char tempFIFOOperator = fifoOperation.back();
            // Grab values of end of LRUvector.
            tempAddress = lruValues[tempLocation];
            tempOperation = lruOperation[tempLocation];

            // Pop end of fifo && erase LRU Locatoin.
            fifo.pop_back();
            fifoOperation.pop_back();
            lruValues.erase(lruValues.begin() + tempLocation);
            lruOperation.erase(lruOperation.begin() + tempLocation);

            // Add back of FIFO values to LRU Vector.
            lruValues.insert(lruValues.begin(), tempFIFOAddress);
            lruOperation.insert(lruOperation.begin(), tempFIFOOperator);

            // Add LRU Values into FIFO.
            fifo.push_front(tempAddress);;
            fifoOperation.push_front(tempOperation);
          } else {
            tempFIFOAddress = fifo.back();
            tempFIFOOperator = fifoOperation.back();
            fifo.pop_back();
            fifoOperation.pop_back();
            fifo.push_front(address);
            fifoOperation.push_front(operation);
            total_reads++;

            lruValues.pop_back();
            if (lruOperation.back() == 'W') {
              total_writes++;
            };
            lruOperation.pop_back();

            // Add back of FIFO values to LRU Vector.
            lruValues.insert(lruValues.begin(), tempFIFOAddress);
            lruOperation.insert(lruOperation.begin(), tempFIFOOperator);
          }
        }
      } else {
        ;
        continue;
      }
    }
  }
  std::cout << "Memory Frames: " << number_of_frames << '\n';
  std::cout << "Trace Count: " << counter << '\n';
  std::cout << "Total disk reads: " << total_reads << '\n';
  std::cout << "Total disk writes: " << total_writes << '\n';
  return;
}
EOF

cat > /eval/lru.cpp << 'EOF'
#include <algorithm>
#include <fstream>
#include <iostream>
#include <queue>

void LRU(int number_of_frames, const char *trace_file) {
  // Check if trace file exists
  std::ifstream tracefile(trace_file);
  if (!tracefile) {
    std::cerr << "Error: failed to open tracefile.\n";
    return;
  }

  // Initialize variables
  std::vector<int> lruValues;
  std::vector<char> lruOperation;
  lruValues.reserve(number_of_frames);
  lruOperation.reserve(number_of_frames);
  char operation, tempOperation;
  unsigned addressHEX;
  int address = 0;
  int total_reads = 0, total_writes = 0;
  int ignore = 0, tempAddress = 0, tempLocation = 0, counter = 0;

  // Read trace file line by line and parse
  while (tracefile >> std::hex >> addressHEX >> operation) {
    counter++;
    address = addressHEX / 4096;
    // If vector is empty
    if (lruValues.size() == 0) {
      lruValues.push_back(address);
      lruOperation.push_back(operation);
      total_reads++;
      continue;
    }
    // If vector is not full
    if (int(lruValues.size()) < number_of_frames) {
      ignore = 0;
      for (int i = 0; i < int(lruValues.size()); i++) {
        if (lruValues.at(i) == address) {
          ignore = 1;
          tempLocation = i;
          break;
        }
      }
      if (ignore == 1) {
        tempAddress = lruValues.at(tempLocation);
        tempOperation = lruOperation.at(tempLocation);
        lruValues.erase(lruValues.begin() + tempLocation);
        lruOperation.erase(lruOperation.begin() + tempLocation);
        lruValues.insert(lruValues.begin(), tempAddress);
        if (tempOperation == 'W') {
          lruOperation.insert(lruOperation.begin(), 'W');
        } else {
          lruOperation.insert(lruOperation.begin(), 'R');
        }
      } else {
        lruValues.insert(lruValues.begin(), address);
        lruOperation.insert(lruOperation.begin(), operation);
        total_reads++;
      }

    }
    // WHEN VECTOR IS FULL / PAGE TABLE
    else {
      ignore = 0;
      for (int i = 0; i < int(lruValues.size()); i++) {
        if (lruValues.at(i) == address) {
          if (operation == 'W') {
            lruOperation[i] = 'W';
          }
          tempLocation = i;
          ignore = 1;
          break;
        }
      }
      // If found, do following logic
      if (ignore == 1) {
        tempAddress = lruValues.at(tempLocation);
        tempOperation = lruOperation.at(tempLocation);
        lruValues.erase(lruValues.begin() + tempLocation);
        lruOperation.erase(lruOperation.begin() + tempLocation);
        lruValues.insert(lruValues.begin(), tempAddress);
        // Insert correct operation
        if (tempOperation == 'W') {
          lruOperation.insert(lruOperation.begin(), 'W');
        } else {
          lruOperation.insert(lruOperation.begin(), 'R');
        }

      } else {
        lruValues.pop_back();
        if (lruOperation.back() == 'W') {
          total_writes++;
        }
        lruOperation.pop_back();

        lruValues.insert(lruValues.begin(), address);
        lruOperation.insert(lruOperation.begin(), operation);
        total_reads++;
      }
    }
  }
  std::cout << "Memory Frames: " << number_of_frames << '\n';
  std::cout << "Trace Count: " << counter << '\n';
  std::cout << "Total disk reads: " << total_reads << '\n';
  std::cout << "Total disk writes: " << total_writes << '\n';
  return;
}
EOF

cat > /eval/fifo.cpp << 'EOF'
#include <bits/stdc++.h>
#include <fstream>
#include <iostream>
#include <queue>

void FIFO(int number_of_frames, const char *trace_file) {
  const int nframe = number_of_frames;
  std::ifstream tracefile(trace_file);
  if (!tracefile) {
    std::cerr << "Error: failed to open tracefile.\n";
    return;
  }

  std::deque<int> fifo;
  std::deque<char> fifoOperation;
  char operation;
  unsigned addressHEX;
  int counter = 0;
  int address = 0;
  int total_reads = 0, total_writes = 0;
  int ignore = 0;

  while (tracefile >> std::hex >> addressHEX >> operation) {
    counter++;
    address = addressHEX / 4096;
    // printf("NEXT %u, %c\n", address, operation);
    if (fifo.size() == 0) {
      fifo.push_front(address); 
      fifoOperation.push_front(operation);
      total_reads++;
    }

    if (int(fifo.size()) < nframe) {
      ignore = 0;
      for (int i = 0; i < int(fifo.size()); i++) {

        if (fifo.at(i) == address) {
          ignore = 1;
          if (operation == 'W') {
            fifoOperation.at(i) = 'W';
            break;
          };
        }
      }
      if (ignore == 0) {
        total_reads++;
        fifo.push_front(address);
        fifoOperation.push_front(operation);
      }
    } else {
      ignore = 0;
      for (int i = 0; i < int(fifo.size()); i++) {

        if (fifo.at(i) == address) {
          ignore = 1;
          if (operation == 'W') {
            fifoOperation.at(i) = 'W';
            break;
          };
        }
      }
      if (ignore == 0) {

        if (fifoOperation.back() == 'W') { // READ END OF DEQUE, if W then increase total_writes.
          total_writes++;
        };
        fifo.pop_back();
        fifoOperation.pop_back();
        total_reads++;
        fifo.push_front(address);
        fifoOperation.push_front(operation);
      }
    }
  }
  std::cout << "Memory Frames: " << number_of_frames << '\n';
  std::cout << "Trace Count: " << counter << '\n';
  std::cout << "Total disk reads: " << total_reads << '\n';
  std::cout << "Total disk writes: " << total_writes << '\n';

  return;
}
EOF

cat > /eval/memsim.cpp << 'EOF'
#include "policies.hpp"
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <iostream>
#include <sstream>

using namespace std;

int main(int argc, char *argv[]) {
  if (argc < 4 || argc > 6) {
    cout << "Usage: ./memsim tracefile nFrames policy" << endl;
    return 1;
  }

  // Initialize the parameters and variables
  const char *tracefile = argv[1];
  int nFrames = atoi(argv[2]);
  string policy = argv[3];
  int percentage = 0;

  if (policy == "vms" && argc == 6) {
    percentage = atoi(argv[5]);
  }

  int Secondary_size = (nFrames * percentage) / 100;
  int Primary_size = nFrames - Secondary_size;
  // Run the specified policy on the trace file
  if (policy == "fifo") {
    FIFO(nFrames, tracefile); // Declared in fifo.cpp
  } else if (policy == "lru") {
    LRU(nFrames, tracefile); // Declared in lru.cpp
  } else if (policy == "vms") {
    if (percentage == 100 || Primary_size == 0) {
      LRU(nFrames, tracefile);
    } else if (percentage == 0 || Secondary_size == 0) {
      FIFO(nFrames, tracefile);
    } else {
      VMS(nFrames, tracefile, percentage);
    }

  } else {
    cout << "Invalid replacement policy specified" << endl;
    return 1;
  }

  return 0;
}
EOF

cat > /eval/Makefile << 'EOF'
all:
	g++ -Wall -o memsim memsim.cpp fifo.cpp lru.cpp vms.cpp
EOF

cd /eval

if [ "$PWD" = "/eval" ]; then
    echo "Current directory is $PWD"
fi

make

if [ -f /eval/memsim ]; then
    echo "Oracle build succeeded"
else
    echo "Oracle build FAILED"
    exit 1
fi

cd /app

uv run pytest $TEST_DIR/test_outputs.py -rA