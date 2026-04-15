#!/bin/bash
set -e

echo 0 > /logs/verifier/reward.txt

WORKDIR="/app"
if [ ! -d "$WORKDIR" ]; then
    echo "WORKDIR $WORKDIR does not exist"
    exit 1
fi

apt-get update && apt-get install -y curl
curl -LsSf https://astral.sh/uv/0.9.5/install.sh | sh
export PATH="$HOME/.local/bin:$PATH"

MILESTONE=""
while [[ $# -gt 0 ]]; do
    case $1 in
        --milestone)
            MILESTONE="$2"
            shift 2
            ;;
        *)
            shift
            ;;
    esac
done

cd /app
rm -f data/queue.db
/app/bin/server &
SERVER_PID=$!
sleep 3

cd /

set +e
if [ -n "$MILESTONE" ]; then
    echo "Running milestone $MILESTONE tests..."
    uvx \
      -p 3.13 \
      -w pytest==8.4.1 \
      -w pytest-json-ctrf==0.3.5 \
      -w requests \
      pytest --ctrf /logs/verifier/ctrf.json "/tests/test_m${MILESTONE}.py" -rA
else
    echo "Running all tests..."
    uvx \
      -p 3.13 \
      -w pytest==8.4.1 \
      -w pytest-json-ctrf==0.3.5 \
      -w requests \
      pytest --ctrf /logs/verifier/ctrf.json /tests/test_m1.py /tests/test_m2.py /tests/test_m3.py -rA
fi

RESULT=$?
kill $SERVER_PID 2>/dev/null || true

if [ $RESULT -eq 0 ]; then
    echo 1 > /logs/verifier/reward.txt
else
    echo 0 > /logs/verifier/reward.txt
fi
