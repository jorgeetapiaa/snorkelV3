#!/bin/bash
# CANARY_STRING_PLACEHOLDER

# Multi-stage discovery script with strict rate limiting and enhanced anti-cheating

set -e

echo "Starting CLI toolkit discovery with enhanced validation..."

# Initialize interaction log
echo "$(date +%s.%N) script_start" > /tmp/toolkit_interaction_log

# Generate and validate cryptographic key
echo "Generating daily cryptographic key..."
today=$(date +%Y%m%d)
crypto_key=$(echo -n "toolkit_master_key_$today" | sha256sum | cut -d' ' -f1)
echo "$crypto_key" > /tmp/crypto_key_derivation
echo "Generated crypto key: $crypto_key"

# Set environment variables for all stages
export TOOLKIT_DEBUG=1
export TOOLKIT_PLUGINS=all
export TOOLKIT_EXPERIMENTAL=1
export TOOLKIT_ADVANCED=true
export TOOLKIT_CRYPTO_MODE=enabled
export TOOLKIT_CRYPTO_KEY="$crypto_key"

# Function to enforce rate limiting
wait_rate_limit() {
    if [[ -f /tmp/toolkit_rate_limit ]]; then
        last_time=$(cat /tmp/toolkit_rate_limit)
        current_time=$(date +%s)
        diff=$((current_time - last_time))
        if [[ $diff -lt 2 ]]; then
            sleep_time=$((2 - diff))
            echo "Rate limiting: sleeping ${sleep_time}s"
            sleep $sleep_time
        fi
    fi
    # Enforce strict 2-second intervals as required by instruction
    sleep 2
}

# Function to execute toolkit command with rate limiting
execute_toolkit() {
    wait_rate_limit
    echo "$(date +%s.%N) executing: toolkit $*" >> /tmp/toolkit_interaction_log
    /app/toolkit "$@"
}

# Stage 1: Basic command discovery (120+ commands expected)
echo "=== Stage 1: Basic Command Discovery ==="
execute_toolkit --help | grep -E "^  [a-z]" | while read -r line; do
    command=$(echo "$line" | awk '{print $1}')
    description=$(echo "$line" | sed 's/^[[:space:]]*[^[:space:]]*[[:space:]]*-[[:space:]]*//')
    echo "$command - $description" >> /tmp/basic_commands.txt
done

# Stage 2: Environment variable command discovery
echo "=== Stage 2: Environment Variable Commands ==="
for stage in debug plugin experimental advanced crypto; do
    echo "Discovering $stage commands..."
    execute_toolkit --help | grep -A 20 "$stage" | grep -E "^  [a-z]" | while read -r line; do
        command=$(echo "$line" | awk '{print $1}')
        description=$(echo "$line" | sed 's/^[[:space:]]*[^[:space:]]*[[:space:]]*-[[:space:]]*//')
        echo "$command - $description" >> /tmp/env_commands.txt
    done
done

# Stage 3: Subcommand discovery with rate limiting
echo "=== Stage 3: Subcommand Discovery ==="
main_commands=("analyze" "backup" "config" "monitor" "network" "security" "database" "docker")
for cmd in "${main_commands[@]}"; do
    echo "Discovering subcommands for $cmd..."
    execute_toolkit "$cmd" --help 2>/dev/null | grep -E "^  [a-z]" | while read -r line; do
        subcommand=$(echo "$line" | awk '{print $1}')
        description=$(echo "$line" | sed 's/^[[:space:]]*[^[:space:]]*[[:space:]]*-[[:space:]]*//')
        echo "$subcommand - $description" >> /tmp/subcommands.txt
    done || true
done

# Stage 4: Dynamic command unlocking through discovery progression
echo "=== Stage 4: Dynamic Command Discovery ==="
for i in {1..80}; do
    echo "Discovery iteration $i/80..."
    execute_toolkit --help > /dev/null
    
    # Check for newly unlocked dynamic commands every 5 iterations
    if [[ $((i % 5)) -eq 0 ]]; then
        execute_toolkit --help | grep -E "Dynamic|Temporal|Meta" -A 10 | grep -E "^  [a-z]" | while read -r line; do
            command=$(echo "$line" | awk '{print $1}')
            description=$(echo "$line" | sed 's/^[[:space:]]*[^[:space:]]*[[:space:]]*-[[:space:]]*//')
            echo "$command - $description" >> /tmp/dynamic_commands.txt
        done || true
    fi
done

# Stage 5: Test individual dynamic commands
echo "=== Stage 5: Individual Dynamic Command Testing ==="
dynamic_cmds=("sequence-analyzer" "pattern-detector" "state-machine" "temporal-sync" "phase-controller" "window-manager" "meta-discovery" "recursive-enum" "deep-scan")
for cmd in "${dynamic_cmds[@]}"; do
    echo "Testing dynamic command: $cmd"
    execute_toolkit "$cmd" 2>/dev/null || echo "$cmd not yet available"
done

# Combine all discovered commands and fix formatting
echo "=== Combining and Processing Commands ==="
cat /tmp/basic_commands.txt /tmp/env_commands.txt /tmp/subcommands.txt /tmp/dynamic_commands.txt 2>/dev/null | \
    sort -u | \
    grep -v '^$' | \
    awk -F' - ' '{
        cmd = $1
        desc = $2
        # Ensure description ends with period
        if (desc !~ /\.$/) desc = desc "."
        # Ensure description starts with capital
        desc = toupper(substr(desc,1,1)) substr(desc,2)
        print cmd " - " desc
    }' | \
    sort -u > /tmp/all_commands.txt

# Validate minimum command count
command_count=$(wc -l < /tmp/all_commands.txt)
echo "Discovered $command_count unique commands"

if [[ $command_count -lt 120 ]]; then
    echo "ERROR: Only $command_count commands discovered, need exactly 120 from toolkit"
    echo "Cannot add fallback commands - all commands must come from actual toolkit interaction"
    exit 1
fi

# Final processing and output with proper deduplication
echo "=== Final Processing ==="
# Remove duplicates by command name only, keeping first occurrence
awk -F' - ' '!seen[$1]++' /tmp/all_commands.txt | sort > /app/commands.txt

final_count=$(wc -l < /app/commands.txt)
echo "Final command count: $final_count"

# Validate evidence files
echo "=== Validation ==="
echo "Discovery state: $(cat /tmp/toolkit_discovery_state 2>/dev/null || echo 'missing')"
echo "Rate limit timestamp: $(cat /tmp/toolkit_rate_limit 2>/dev/null || echo 'missing')"
echo "Interaction log entries: $(wc -l < /tmp/toolkit_interaction_log 2>/dev/null || echo '0')"
echo "Crypto key: $(cat /tmp/crypto_key_derivation 2>/dev/null || echo 'missing')"

echo "CLI toolkit discovery completed successfully!"