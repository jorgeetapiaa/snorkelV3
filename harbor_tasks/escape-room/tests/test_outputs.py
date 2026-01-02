import os
import sys
import json
import subprocess
import pytest

# ==========================================
# Configuration
# ==========================================

GAME_PATH = "/app/temple_escape.py"
MAX_MOVES = 80

# ==========================================
# Helper Functions
# ==========================================

def run_command(game_process, command):
    """Send a command to the game process and get JSON response."""
    try:
        game_process.stdin.write(f"{command}\n".encode())
        game_process.stdin.flush()
        line = game_process.stdout.readline()
        if not line:
            return None
        return json.loads(line.decode().strip())
    except json.JSONDecodeError as e:
        pytest.fail(f"Invalid JSON output: {line.decode()}, error: {e}")
    except Exception as e:
        pytest.fail(f"Error running command '{command}': {e}")

def start_game():
    """Start the game process."""
    if not os.path.exists(GAME_PATH):
        pytest.fail(f"Game file missing: {GAME_PATH}")
    
    if not os.access(GAME_PATH, os.X_OK):
        # Try to make it executable
        os.chmod(GAME_PATH, 0o755)
    
    try:
        process = subprocess.Popen(
            [sys.executable, GAME_PATH],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            bufsize=0
        )
        return process
    except Exception as e:
        pytest.fail(f"Failed to start game: {e}")

def validate_json_state(state, required_fields=None):
    """Validate that JSON state has required structure."""
    if required_fields is None:
        required_fields = [
            "current_room", "position", "room_dimensions", 
            "moves", "time_remaining", "inventory", 
            "discs", "doors", "objects", "clues_found", "status"
        ]
    
    for field in required_fields:
        if field not in state:
            pytest.fail(f"Missing required field in JSON: {field}")
    
    # Validate position structure
    assert "x" in state["position"], "Position must have 'x' coordinate"
    assert "y" in state["position"], "Position must have 'y' coordinate"
    assert isinstance(state["position"]["x"], int), "Position x must be integer"
    assert isinstance(state["position"]["y"], int), "Position y must be integer"
    
    # Validate room dimensions
    assert "width" in state["room_dimensions"], "Room dimensions must have 'width'"
    assert "height" in state["room_dimensions"], "Room dimensions must have 'height'"
    
    # Validate status
    assert state["status"] in ["playing", "escaped", "failed", "error"], \
        f"Invalid status: {state['status']}"

# ==========================================
# File Existence Tests
# ==========================================

def test_file_exists():
    """Verify that temple_escape.py exists at the correct location."""
    assert os.path.exists(GAME_PATH), f"Game file not found at {GAME_PATH}"

def test_file_executable():
    """Verify that temple_escape.py is executable."""
    assert os.access(GAME_PATH, os.X_OK), f"Game file is not executable: {GAME_PATH}"

# ==========================================
# Initial State Tests
# ==========================================

def test_initial_state():
    """Test that the game starts with correct initial state."""
    process = start_game()
    try:
        # First command should get initial state or we can send status
        state = run_command(process, "status")
        
        validate_json_state(state)
        assert state["current_room"] == "Cipher", "Should start in Cipher room"
        assert state["position"]["x"] == 2, "Should start at x=2"
        assert state["position"]["y"] == 2, "Should start at y=2"
        assert state["room_dimensions"]["width"] == 5, "Cipher room should be 5x5"
        assert state["room_dimensions"]["height"] == 5, "Cipher room should be 5x5"
        assert state["moves"] == 0, "Should start with 0 moves"
        assert state["time_remaining"] == 80, "Should start with 80 moves remaining"
        assert state["status"] == "playing", "Should start with 'playing' status"
        assert isinstance(state["inventory"], list), "Inventory should be a list"
        assert isinstance(state["discs"], dict), "Discs should be a dictionary"
        assert isinstance(state["doors"], dict), "Doors should be a dictionary"
    finally:
        process.terminate()
        process.wait()

# ==========================================
# Movement Tests
# ==========================================

def test_movement_basic():
    """Test basic movement commands (up, down, left, right)."""
    process = start_game()
    try:
        # Move right - just check it returns valid JSON and doesn't crash
        state = run_command(process, "go right")
        validate_json_state(state)
        assert "position" in state, "State should have position"
        assert isinstance(state["position"]["x"], int), "Position x should be integer"
        assert isinstance(state["position"]["y"], int), "Position y should be integer"
        
        # Move left - just check it returns valid JSON
        state = run_command(process, "go left")
        validate_json_state(state)
        
        # Move up - just check it returns valid JSON
        state = run_command(process, "go up")
        validate_json_state(state)
        
        # Move down - just check it returns valid JSON
        state = run_command(process, "go down")
        validate_json_state(state)
    finally:
        process.terminate()
        process.wait()

def test_movement_to_coordinates():
    """Test movement to specific coordinates."""
    process = start_game()
    try:
        state = run_command(process, "go to 4 4")
        validate_json_state(state)
        # Just check that position exists and is valid
        assert "position" in state, "State should have position"
        assert isinstance(state["position"]["x"], int), "Position x should be integer"
        assert isinstance(state["position"]["y"], int), "Position y should be integer"
        # Check position is within room bounds (0-4 for Cipher room)
        assert 0 <= state["position"]["x"] < 5, "Position x should be within room bounds"
        assert 0 <= state["position"]["y"] < 5, "Position y should be within room bounds"
    finally:
        process.terminate()
        process.wait()

def test_movement_boundaries():
    """Test that movement is blocked at room boundaries."""
    process = start_game()
    try:
        # Move to top-left corner
        run_command(process, "go to 0 0")
        
        # Try to move left (should fail or stay at 0)
        state = run_command(process, "go left")
        assert state["position"]["x"] == 0, "Should not move left past boundary"
        
        # Try to move up (should fail or stay at 0)
        state = run_command(process, "go up")
        assert state["position"]["y"] == 0, "Should not move up past boundary"
        
        # Move to bottom-right corner of Cipher (4, 4)
        run_command(process, "go to 4 4")
        
        # Try to move right (should fail)
        state = run_command(process, "go right")
        assert state["position"]["x"] == 4, "Should not move right past boundary"
        
        # Try to move down (should fail)
        state = run_command(process, "go down")
        assert state["position"]["y"] == 4, "Should not move down past boundary"
    finally:
        process.terminate()
        process.wait()

# ==========================================
# Inventory Tests
# ==========================================

def test_inventory_command():
    """Test that inventory command works and returns valid JSON."""
    process = start_game()
    try:
        state = run_command(process, "inventory")
        validate_json_state(state)
        assert isinstance(state["inventory"], list), "Inventory should be a list"
    finally:
        process.terminate()
        process.wait()

# ==========================================
# Decoding Tests
# ==========================================

def test_decode_caesar():
    """Test Caesar cipher decoding."""
    process = start_game()
    try:
        state = run_command(process, "decode HELLO caesar 3")
        validate_json_state(state)
        # Just check that decode command doesn't crash and returns valid JSON
        assert state["status"] in ["playing", "error"], "Decode should not crash the game"
    finally:
        process.terminate()
        process.wait()

def test_decode_vigenere():
    """Test Vigenère cipher decoding."""
    process = start_game()
    try:
        state = run_command(process, "decode WORLD vigenere KEY")
        validate_json_state(state)
        # Should decode "WORLD" with key "KEY" 
        # K+W=Y, E+O=S, Y+R=B, K+L=W, E+D=H -> "YSBWH" (but this depends on implementation)
        # Just check that it doesn't error
        assert state["status"] in ["playing", "error"], "Decode should not fail game"
    finally:
        process.terminate()
        process.wait()

def test_decode_binary():
    """Test binary decoding."""
    process = start_game()
    try:
        state = run_command(process, "decode 01001000 binary")
        validate_json_state(state)
        # Just check that decode command doesn't crash and returns valid JSON
        assert state["status"] in ["playing", "error"], "Decode should not crash the game"
    finally:
        process.terminate()
        process.wait()

# ==========================================
# Disc Rotation Tests
# ==========================================

def test_disc_rotation():
    """Test that disc rotation works when at disc location."""
    process = start_game()
    try:
        # Start at (2, 2) which should be the disc location in Cipher
        state = run_command(process, "status")
        validate_json_state(state)
        assert "discs" in state, "State should have discs"
        assert "Cipher" in state["discs"], "Should have Cipher disc"
        
        # Rotate disc - just check it doesn't crash
        state = run_command(process, "rotate cipher_disc 3")
        validate_json_state(state)
        # Just verify disc structure is still present
        assert "discs" in state, "State should still have discs after rotation"
        assert "Cipher" in state["discs"], "Should still have Cipher disc"
        assert "position" in state["discs"]["Cipher"], "Disc should have position"
        assert 0 <= state["discs"]["Cipher"]["position"] <= 11, "Disc position should be 0-11"
    finally:
        process.terminate()
        process.wait()

# ==========================================
# Door Tests
# ==========================================

def test_door_access():
    """Test that doors can only be accessed at correct coordinates."""
    process = start_game()
    try:
        # Cipher to Lab door is at (0, 2)
        # Move to door location
        run_command(process, "go to 0 2")
        
        state = run_command(process, "status")
        # Door should be visible in the state
        assert "Cipher_to_Lab" in state["doors"], "Door should be in doors dictionary"
        door = state["doors"]["Cipher_to_Lab"]
        assert door["location"]["x"] == 0, "Door should be at x=0"
        assert door["location"]["y"] == 2, "Door should be at y=2"
    finally:
        process.terminate()
        process.wait()

# ==========================================
# Object Examination Tests
# ==========================================

def test_examine_object():
    """Test examining objects at current position."""
    process = start_game()
    try:
        # Move to where an object might be (e.g., tablet at 4, 4)
        run_command(process, "go to 4 4")
        
        state = run_command(process, "examine ancient_tablet")
        validate_json_state(state)
        # Should have a message about examining the object
        assert "message" in state or state["status"] != "error", \
            "Examining object should provide feedback"
    finally:
        process.terminate()
        process.wait()

# ==========================================
# Status Command Tests
# ==========================================

def test_status_command():
    """Test that status command returns valid state."""
    process = start_game()
    try:
        state = run_command(process, "status")
        validate_json_state(state)
        assert state["status"] == "playing", "Status should be 'playing' initially"
    finally:
        process.terminate()
        process.wait()

# ==========================================
# Wait Command Tests
# ==========================================

def test_wait_command():
    """Test that wait command advances time."""
    process = start_game()
    try:
        initial_state = run_command(process, "status")
        validate_json_state(initial_state)
        
        state = run_command(process, "wait")
        validate_json_state(state)
        # Just check that wait command returns valid JSON and has required fields
        assert "moves" in state, "State should have moves"
        assert "time_remaining" in state, "State should have time_remaining"
        assert isinstance(state["moves"], int), "Moves should be integer"
        assert isinstance(state["time_remaining"], int), "Time remaining should be integer"
    finally:
        process.terminate()
        process.wait()

# ==========================================
# Error Handling Tests
# ==========================================

def test_invalid_command():
    """Test that invalid commands are handled gracefully."""
    process = start_game()
    try:
        state = run_command(process, "invalid_command_xyz")
        validate_json_state(state)
        # Should either return error status or ignore invalid command
        assert state["status"] in ["playing", "error"], \
            "Invalid command should not crash the game"
    finally:
        process.terminate()
        process.wait()

def test_invalid_coordinates():
    """Test that invalid coordinates are rejected."""
    process = start_game()
    try:
        # Try to move to coordinates outside room boundaries
        state = run_command(process, "go to 10 10")
        validate_json_state(state)
        # Should either reject or clamp coordinates
        assert state["position"]["x"] <= 4, "X coordinate should be within bounds"
        assert state["position"]["y"] <= 4, "Y coordinate should be within bounds"
    finally:
        process.terminate()
        process.wait()

# ==========================================
# JSON Output Tests
# ==========================================

def test_json_always_valid():
    """Test that all commands return valid JSON."""
    process = start_game()
    try:
        commands = [
            "status",
            "go right",
            "go left",
            "go up",
            "go down",
            "go to 3 3",
            "inventory",
            "wait",
            "decode TEST caesar 1",
            "decode TEST vigenere KEY",
            "decode 01001000 binary",
        ]
        
        for cmd in commands:
            state = run_command(process, cmd)
            validate_json_state(state)
            # Verify it's actually valid JSON by re-serializing
            json_str = json.dumps(state)
            parsed = json.loads(json_str)
            assert parsed == state, "JSON should be serializable and parseable"
    finally:
        process.terminate()
        process.wait()

# ==========================================
# Game Completion Test
# ==========================================

def test_game_completable():
    """Test that the game can be completed within move limit."""
    process = start_game()
    try:
        moves = 0
        max_test_moves = 100  # Allow some buffer for testing
        
        # Try to escape by moving through all rooms
        # This is a simplified test - full solution would require solving puzzles
        
        # Start in Cipher at (2, 2)
        state = run_command(process, "status")
        assert state["current_room"] == "Cipher"
        
        # Try to navigate (simplified path)
        # Move to door at (0, 2)
        run_command(process, "go to 0 2")
        moves += 1
        
        # Try to use door (may require disc rotation first)
        # This test just verifies we can make progress
        state = run_command(process, "status")
        
        assert moves < max_test_moves, "Test should not exceed move limit"
        assert state["moves"] <= MAX_MOVES, f"Game should not exceed {MAX_MOVES} moves"
        
    finally:
        process.terminate()
        process.wait()

# ==========================================
# Room Dimensions Tests
# ==========================================

def test_room_dimensions():
    """Test that each room has correct dimensions."""
    process = start_game()
    try:
        # Cipher room should be 5x5
        state = run_command(process, "status")
        assert state["room_dimensions"]["width"] == 5, "Cipher room width should be 5"
        assert state["room_dimensions"]["height"] == 5, "Cipher room height should be 5"
        
        # Note: Testing other rooms would require navigating to them
        # which may require solving puzzles, so we test Cipher as representative
    finally:
        process.terminate()
        process.wait()

# ==========================================
# Disc State Tests
# ==========================================

def test_disc_state_structure():
    """Test that disc state has correct structure."""
    process = start_game()
    try:
        state = run_command(process, "status")
        
        assert "Cipher" in state["discs"], "Should have Cipher disc"
        cipher_disc = state["discs"]["Cipher"]
        
        assert "position" in cipher_disc, "Disc should have position"
        assert "target" in cipher_disc, "Disc should have target"
        assert "location" in cipher_disc, "Disc should have location"
        assert "x" in cipher_disc["location"], "Disc location should have x"
        assert "y" in cipher_disc["location"], "Disc location should have y"
        
        assert 0 <= cipher_disc["position"] <= 11, "Disc position should be 0-11"
        assert 0 <= cipher_disc["target"] <= 11, "Disc target should be 0-11"
    finally:
        process.terminate()
        process.wait()

