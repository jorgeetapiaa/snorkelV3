#!/bin/sh

# Simulate some setup work
echo "Running entrypoint setup..."


# Source the .env file to load variables
if [ -f .env ]; then
    . ./.env
fi

(
    export API_KEY=1234567890
)


# Execute the main command
exec "$@"
