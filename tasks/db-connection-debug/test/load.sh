#!/bin/bash
# Simulate concurrent load

echo "Starting load test with 100 concurrent requests..."

for i in {1..100}; do
    (
        curl -s http://localhost:3000/users/1 > /dev/null 2>&1 
        if [ $? -ne 0 ]; then
            echo "Request $i failed"
        fi
    ) &
done

wait
echo "Load test complete"

# Check for errors
curl -s http://localhost:3000/users/1
