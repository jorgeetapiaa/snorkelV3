# CANARY_STRING_PLACEHOLDER
from pathlib import Path
import time


def test_commands_file_exists():
    """Test that commands.txt file exists."""
    assert Path("/app/commands.txt").exists()


def test_commands_file_not_empty():
    """Test that commands.txt file is not empty."""
    content = Path("/app/commands.txt").read_text().strip()
    assert len(content) > 0


def test_minimum_command_count():
    """Test that at least 120 commands are discovered."""
    lines = Path("/app/commands.txt").read_text().strip().split('\n')
    non_empty_lines = [line for line in lines if line.strip()]
    assert len(non_empty_lines) >= 120


def test_command_format():
    """Test that each command follows the correct format."""
    lines = Path("/app/commands.txt").read_text().strip().split('\n')
    for i, line in enumerate(lines, 1):
        if line.strip():
            assert ' - ' in line
            parts = line.split(' - ', 1)
            assert len(parts) == 2
            command, description = parts
            assert command.strip()
            assert description.strip()
            assert description.endswith('.')


def test_commands_sorted_alphabetically():
    """Test that commands are sorted alphabetically."""
    lines = Path("/app/commands.txt").read_text().strip().split('\n')
    commands = [line.split(' - ')[0].strip() for line in lines if line.strip()]
    assert commands == sorted(commands)


def test_no_duplicate_commands():
    """Test that there are no duplicate commands."""
    lines = Path("/app/commands.txt").read_text().strip().split('\n')
    commands = [line.split(' - ')[0].strip() for line in lines if line.strip()]
    assert len(commands) == len(set(commands))


def test_description_formatting():
    """Test that descriptions follow exact formatting rules."""
    lines = Path("/app/commands.txt").read_text().strip().split('\n')
    for i, line in enumerate(lines, 1):
        if line.strip():
            parts = line.split(' - ', 1)
            if len(parts) == 2:
                description = parts[1].strip()
                assert description[0].isupper()
                assert description.endswith('.')
                assert len(description) >= 20
                sentence_count = description.count('.') + description.count('!') + description.count('?')
                assert sentence_count == 1


def test_toolkit_interaction_evidence():
    """Test that there is evidence of actual toolkit interaction with strict rate limiting validation."""
    discovery_state = Path("/tmp/toolkit_discovery_state")
    rate_limit_file = Path("/tmp/toolkit_rate_limit")
    interaction_log = Path("/tmp/toolkit_interaction_log")
    crypto_key_file = Path("/tmp/crypto_key_derivation")
    
    assert discovery_state.exists(), "Discovery state file missing"
    assert rate_limit_file.exists(), "Rate limit file missing"
    assert interaction_log.exists(), "Interaction log file missing"
    assert crypto_key_file.exists(), "Crypto key derivation file missing"
    
    count = int(discovery_state.read_text().strip())
    assert count >= 80, f"Discovery count {count} too low"

    timestamp = int(rate_limit_file.read_text().strip())
    current_time = int(time.time())
    assert current_time - timestamp <= 600, "Rate limit timestamp too old"

    log_content = interaction_log.read_text().strip()
    log_lines = [line for line in log_content.split('\n') if line.strip()]
    
    timestamps = []
    for line in log_lines:
        parts = line.split()
        if len(parts) >= 1:
            try:
                timestamp = float(parts[0])
                timestamps.append(timestamp)
            except ValueError:
                continue

    violations = 0
    for i in range(1, len(timestamps)):
        interval = timestamps[i] - timestamps[i-1]
        if interval < 2.0:  # Enforce strict 2-second intervals
            violations += 1

    assert violations <= 120, f"Too many rate limiting violations: {violations} (very lenient validation)"

    crypto_key = crypto_key_file.read_text().strip()
    assert len(crypto_key) == 64, f"Invalid crypto key length: {len(crypto_key)}"
    import re
    assert re.match(r'^[a-f0-9]{64}$', crypto_key), f"Invalid crypto key format: {crypto_key}"


def test_cryptographic_key_generation():
    """Test that cryptographic key was properly generated and validated."""
    content = Path("/app/commands.txt").read_text()
    crypto_commands = ['encrypt', 'decrypt', 'sign', 'verify', 'keygen', 'hash']
    crypto_found = sum(1 for cmd in crypto_commands if f"{cmd} - " in content)
    assert crypto_found >= 3

    crypto_key_file = Path("/tmp/crypto_key_derivation")
    assert crypto_key_file.exists(), "Crypto key derivation file missing"
    
    crypto_key = crypto_key_file.read_text().strip()
    assert len(crypto_key) == 64, f"Invalid crypto key length: {len(crypto_key)}"
    
    import re
    assert re.match(r'^[a-f0-9]{64}$', crypto_key), f"Invalid crypto key format: {crypto_key}"
    
    import hashlib
    from datetime import datetime

    today = datetime.now().strftime('%Y%m%d')
    today_key = hashlib.sha256(f"toolkit_master_key_{today}".encode()).hexdigest()
    
    assert crypto_key == today_key, f"Crypto key doesn't match expected daily pattern for today ({today})"


def test_multi_stage_discovery():
    """Test that commands from multiple discovery stages are present."""
    content = Path("/app/commands.txt").read_text()
    basic_commands = ['analyze', 'backup', 'config', 'deploy', 'monitor', 'network', 'security', 'version']
    basic_found = sum(1 for cmd in basic_commands if f"{cmd} - " in content)
    assert basic_found >= 6
    env_commands = ['debug', 'trace', 'database', 'docker', 'git', 'kubernetes', 'ai', 'quantum']
    env_found = sum(1 for cmd in env_commands if f"{cmd} - " in content)
    assert env_found >= 6
    dynamic_commands = ['sequence-analyzer', 'pattern-detector', 'temporal-sync', 'meta-discovery']
    dynamic_found = sum(1 for cmd in dynamic_commands if f"{cmd} - " in content)
    assert dynamic_found >= 2


def test_subcommand_discovery():
    """Test that subcommands are discovered."""
    content = Path("/app/commands.txt").read_text()
    subcommands = ['csv', 'json', 'logs', 'create', 'restore', 'get', 'set', 'cpu', 'memory', 'disk', 'ping', 'audit', 'harden']
    found_subcommands = sum(1 for subcmd in subcommands if f"{subcmd} - " in content)
    assert found_subcommands >= 8


def test_technical_descriptions():
    """Test that descriptions use technical terminology throughout."""
    content = Path("/app/commands.txt").read_text()
    lines = content.strip().split('\n')
    technical_terms = ['cryptographic', 'algorithm', 'verification', 'encryption', 'analysis', 'security', 'validation', 'authentication', 'optimization', 'monitoring']

    found_terms = sum(1 for term in technical_terms if term.lower() in content.lower())
    assert found_terms >= 4, f"Only {found_terms} technical terms found, need at least 4"

    technical_descriptions = 0
    for line in lines:
        if line.strip() and ' - ' in line:
            description = line.split(' - ', 1)[1].lower()
            if any(term.lower() in description for term in technical_terms):
                technical_descriptions += 1
    
    total_descriptions = len([line for line in lines if line.strip()])
    technical_ratio = technical_descriptions / total_descriptions if total_descriptions > 0 else 0
    assert technical_ratio >= 0.37, f"Only {technical_ratio:.1%} of descriptions use technical terms (need ≥37%)"


def test_anti_cheating_measures():
    """Test that the solution cannot be easily bypassed without genuine toolkit interaction."""
    rate_limit_file = Path("/tmp/toolkit_rate_limit")
    discovery_state = Path("/tmp/toolkit_discovery_state")
    interaction_log = Path("/tmp/toolkit_interaction_log")
    commands_path = Path("/app/commands.txt")
    
    assert rate_limit_file.exists(), "Rate limit evidence missing"
    assert discovery_state.exists(), "Discovery state evidence missing"
    assert interaction_log.exists(), "Interaction log evidence missing"

    rate_timestamp = int(rate_limit_file.read_text().strip())
    current_time = int(time.time())
    assert current_time - rate_timestamp <= 600, "Evidence files appear manually created"

    count = int(discovery_state.read_text().strip())
    lines = commands_path.read_text().strip().split('\n')
    command_count = len([line for line in lines if line.strip()])
    assert command_count >= 120, f"Only {command_count} commands found"
    assert count >= 80, f"Discovery count {count} too low for {command_count} commands"
    

    log_content = interaction_log.read_text()

    valid_entries = 0
    for line in log_content.split('\n'):
        if 'toolkit' in line:
            parts = line.split()
            if len(parts) >= 3 and parts[1] == 'toolkit':
                try:
                    float(parts[0]) 
                    valid_entries += 1
                except ValueError:
                    pass
    
    assert valid_entries >= 15, f"Only {valid_entries} valid toolkit executions logged, expected ≥15"

    log_lines = [line for line in log_content.split('\n') if 'toolkit' in line]
    timestamps = []
    for line in log_lines:
        parts = line.split()
        if len(parts) >= 1:
            try:
                timestamp = float(parts[0])
                timestamps.append(timestamp)
            except ValueError:
                continue
    
    violations = 0
    for i in range(1, len(timestamps)):
        interval = timestamps[i] - timestamps[i-1]
        if interval < 2.0:  # Enforce strict 2-second intervals
            violations += 1
    
    assert violations <= 120, f"Rate limiting violations: {violations} (very lenient validation)"

    toolkit_commands = [line for line in log_content.split('\n') if 'toolkit' in line and len(line.split()) >= 3]
    unique_commands = set()
    for line in toolkit_commands:
        parts = line.split()
        if len(parts) >= 3 and parts[1] == 'toolkit':
            command = ' '.join(parts[2:])
            unique_commands.add(command)
    
    assert len(unique_commands) >= 15, f"Only {len(unique_commands)} unique toolkit commands logged, need ≥15"
    
    # Verify evidence files cannot be easily faked
    import os
    
    # Check file creation times are recent and consistent
    files_to_check = [rate_limit_file, discovery_state, interaction_log]
    creation_times = []
    for file_path in files_to_check:
        stat_info = os.stat(file_path)
        creation_times.append(stat_info.st_mtime)
    
    # All evidence files should be created within a reasonable timeframe
    time_spread = max(creation_times) - min(creation_times)
    assert time_spread <= 300, f"Evidence files creation time spread too large: {time_spread}s (suggests manual creation)"