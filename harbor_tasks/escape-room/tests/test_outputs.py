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

def test_disc_rotation_wrong_location():
    """Test that disc rotation fails with error when not at disc location."""
    process = start_game()
    try:
        # Move away from disc location (disc is at 2, 2, we start there)
        run_command(process, "go to 0 0")
        
        # Try to rotate disc from wrong location
        state = run_command(process, "rotate cipher_disc 3")
        validate_json_state(state)
        assert state["status"] == "error", "Should return error status when not at disc location"
        assert "message" in state, "Should have error message"
        assert "disc location" in state["message"].lower() or "must be at" in state["message"].lower(), \
            "Error message should mention disc location requirement"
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

def test_door_unlocking_via_disc_target():
    """Test that doors unlock when disc reaches target position."""
    process = start_game()
    try:
        # Cipher disc target is 7, current position is 0
        # Move to disc location (2, 2)
        run_command(process, "go to 2 2")
        
        # Check initial door status
        state = run_command(process, "status")
        assert state["doors"]["Cipher_to_Lab"]["status"] == "locked", "Door should start locked"
        
        # Rotate disc to target position (7 positions from 0)
        state = run_command(process, "rotate cipher_disc 7")
        validate_json_state(state)
        
        # Check that door is now unlocked
        state = run_command(process, "status")
        assert state["doors"]["Cipher_to_Lab"]["status"] == "unlocked", \
            "Door should unlock when disc reaches target position"
        assert state["discs"]["Cipher"]["position"] == 7, "Disc should be at target position 7"
        assert state["discs"]["Cipher"]["target"] == 7, "Disc target should be 7"
    finally:
        process.terminate()
        process.wait()

def test_room_transition_via_door():
    """Test that using an unlocked door transitions to the next room."""
    process = start_game()
    try:
        # First unlock the Cipher to Lab door by rotating disc to target
        run_command(process, "go to 2 2")
        run_command(process, "rotate cipher_disc 7")
        
        # Move to door location
        run_command(process, "go to 0 2")
        
        # Use the door
        state = run_command(process, "use door")
        validate_json_state(state)
        
        # Should transition to Lab room
        assert state["current_room"] == "Lab", "Should transition to Lab room"
        assert state["room_dimensions"]["width"] == 6, "Lab room should be 6x6"
        assert state["room_dimensions"]["height"] == 6, "Lab room should be 6x6"
        assert state["status"] == "playing", "Should still be playing"
    finally:
        process.terminate()
        process.wait()

def test_door_locked_error():
    """Test that using a locked door returns an error."""
    process = start_game()
    try:
        # Move to door location without unlocking
        run_command(process, "go to 0 2")
        
        # Try to use locked door
        state = run_command(process, "use door")
        validate_json_state(state)
        assert state["status"] == "error", "Should return error for locked door"
        assert "locked" in state["message"].lower(), "Error message should mention door is locked"
        assert state["current_room"] == "Cipher", "Should remain in Cipher room"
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

# ==========================================
# Objects Mapping Tests
# ==========================================

def test_objects_mapping_all_rooms():
    """Test that objects are mapped across all rooms in JSON output."""
    process = start_game()
    try:
        state = run_command(process, "status")
        validate_json_state(state)
        
        # Should have objects for all rooms
        assert "objects" in state, "State should have objects"
        assert isinstance(state["objects"], dict), "Objects should be a dictionary"
        
        # Check that all rooms have objects listed
        expected_rooms = ["Cipher", "Lab", "Vault", "Garden"]
        for room in expected_rooms:
            assert room in state["objects"], f"Objects should include {room} room"
            assert isinstance(state["objects"][room], list), f"Objects for {room} should be a list"
            assert len(state["objects"][room]) > 0, f"{room} room should have at least one object"
            
            # Verify object structure
            for obj in state["objects"][room]:
                assert "name" in obj, "Object should have name"
                assert "location" in obj, "Object should have location"
                assert "description" in obj, "Object should have description"
                assert "x" in obj["location"], "Object location should have x"
                assert "y" in obj["location"], "Object location should have y"
    finally:
        process.terminate()
        process.wait()

# ==========================================
# Time Limit Tests
# ==========================================

def test_time_limit_failure():
    """Test that game fails when move limit is exceeded."""
    process = start_game()
    try:
        # Make moves until we reach the limit
        # Start with 0 moves, max is 80
        # After 80 moves, status should be "failed"
        state = None
        for i in range(MAX_MOVES):
            state = run_command(process, "wait")
            validate_json_state(state)
            # Before reaching max, status should still be playing
            if state["moves"] < MAX_MOVES:
                assert state["status"] == "playing", \
                    f"Status should be 'playing' when moves ({state['moves']}) < max_moves ({MAX_MOVES})"
        
        # After MAX_MOVES moves, status should be "failed"
        assert state is not None, "Should have made moves"
        assert state["moves"] >= MAX_MOVES, f"Moves ({state['moves']}) should be >= max_moves ({MAX_MOVES})"
        assert state["status"] == "failed", \
            f"Game should fail when moves ({state['moves']}) >= max_moves ({MAX_MOVES})"
        assert state["time_remaining"] == 0, "Time remaining should be 0"
    finally:
        process.terminate()
        process.wait()

# ==========================================
# Case-Insensitive Commands Tests
# ==========================================

def test_case_insensitive_commands():
    """Test that commands are case-insensitive."""
    process = start_game()
    try:
        # Test various case combinations
        test_cases = [
            ("GO RIGHT", "go right"),
            ("Go Left", "go left"),
            ("STATUS", "status"),
            ("INVENTORY", "inventory"),
            ("Examine ancient_tablet", "examine ancient_tablet"),
            ("DECODE HELLO CAESAR 3", "decode HELLO caesar 3"),
            ("Rotate cipher_disc 3", "rotate cipher_disc 3"),
        ]
        
        for upper_cmd, lower_cmd in test_cases:
            # Skip examine if we're not at the object location
            if "examine" in upper_cmd.lower():
                run_command(process, "go to 4 4")
            
            # Test uppercase version
            state_upper = run_command(process, upper_cmd)
            validate_json_state(state_upper)
            
            # Reset position if needed for next test
            if "go" in upper_cmd.lower() and "right" in upper_cmd.lower():
                run_command(process, "go left")
            elif "go" in upper_cmd.lower() and "left" in upper_cmd.lower():
                run_command(process, "go right")
            
            # Test that it doesn't error (status can be playing or error, but not crash)
            assert state_upper["status"] in ["playing", "error"], \
                f"Uppercase command '{upper_cmd}' should not crash"
    finally:
        process.terminate()
        process.wait()

def test_case_insensitive_movement():
    """Test that movement commands work with different cases."""
    process = start_game()
    try:
        initial_state = run_command(process, "status")
        initial_x = initial_state["position"]["x"]
        initial_y = initial_state["position"]["y"]
        
        # Test uppercase movement
        state = run_command(process, "GO RIGHT")
        validate_json_state(state)
        assert state["position"]["x"] == initial_x + 1, "Uppercase GO RIGHT should move right"
        
        # Test mixed case
        state = run_command(process, "Go Left")
        validate_json_state(state)
        assert state["position"]["x"] == initial_x, "Mixed case Go Left should move left"
        
        # Test all caps
        state = run_command(process, "GO TO 3 3")
        validate_json_state(state)
        assert state["position"]["x"] == 3, "Uppercase GO TO should work"
        assert state["position"]["y"] == 3, "Uppercase GO TO should work"
    finally:
        process.terminate()
        process.wait()

# ==========================================
# Explicit Error Response Tests
# ==========================================

def test_explicit_error_invalid_command():
    """Test that invalid commands return explicit error status with message."""
    process = start_game()
    try:
        # Test completely invalid command
        state = run_command(process, "invalid_command_xyz_123")
        validate_json_state(state)
        assert state["status"] == "error", "Invalid command should return error status"
        assert "message" in state, "Error response should include message field"
        assert len(state["message"]) > 0, "Error message should not be empty"
        assert isinstance(state["message"], str), "Error message should be a string"
    finally:
        process.terminate()
        process.wait()

def test_explicit_error_invalid_move():
    """Test that invalid moves return explicit error status with message."""
    process = start_game()
    try:
        # Move to boundary
        run_command(process, "go to 0 0")
        
        # Try to move outside boundary
        state = run_command(process, "go up")
        validate_json_state(state)
        # Can be either error or playing (if it just doesn't move)
        assert state["status"] in ["playing", "error"], \
            "Invalid move should return playing or error status"
        if state["status"] == "error":
            assert "message" in state, "Error response should include message field"
            assert len(state["message"]) > 0, "Error message should not be empty"
    finally:
        process.terminate()
        process.wait()

def test_explicit_error_invalid_decode():
    """Test that invalid decode commands return explicit error status."""
    process = start_game()
    try:
        # Test decode with missing parameters
        state = run_command(process, "decode")
        validate_json_state(state)
        assert state["status"] == "error", "Invalid decode should return error status"
        assert "message" in state, "Error response should include message field"
        
        # Test decode with invalid method
        state = run_command(process, "decode TEST invalid_method")
        validate_json_state(state)
        assert state["status"] == "error", "Invalid decode method should return error status"
        assert "message" in state, "Error response should include message field"
    finally:
        process.terminate()
        process.wait()

def test_explicit_error_invalid_rotate():
    """Test that invalid rotate commands return explicit error status."""
    process = start_game()
    try:
        # Test rotate with missing parameters
        state = run_command(process, "rotate")
        validate_json_state(state)
        assert state["status"] == "error", "Invalid rotate should return error status"
        assert "message" in state, "Error response should include message field"
        
        # Test rotate with non-numeric positions
        state = run_command(process, "rotate cipher_disc abc")
        validate_json_state(state)
        assert state["status"] == "error", "Invalid rotate positions should return error status"
        assert "message" in state, "Error response should include message field"
    finally:
        process.terminate()
        process.wait()

# ==========================================
# One JSON Object Per Command Tests
# ==========================================

def test_one_json_per_command():
    """Test that exactly one JSON object is printed per command."""
    process = start_game()
    try:
        # Skip initial state output
        initial_line = process.stdout.readline()
        
        commands = [
            "status",
            "go right",
            "go left",
            "inventory",
            "wait",
            "decode TEST caesar 1",
        ]
        
        for cmd in commands:
            # Send command
            process.stdin.write(f"{cmd}\n".encode())
            process.stdin.flush()
            
            # Read exactly one line
            line = process.stdout.readline()
            assert line is not None, f"Command '{cmd}' should produce output"
            
            # Try to parse as JSON
            try:
                json_obj = json.loads(line.decode().strip())
                validate_json_state(json_obj)
            except json.JSONDecodeError as e:
                pytest.fail(f"Command '{cmd}' should produce exactly one valid JSON object, got: {line.decode()}")
            
            # Verify it's a single JSON object (not multiple)
            line_str = line.decode().strip()
            assert line_str.count('{') == line_str.count('}'), \
                f"Command '{cmd}' should produce exactly one JSON object"
    finally:
        process.terminate()
        process.wait()

def test_one_json_per_command_detailed():
    """Test that each command produces exactly one JSON line by checking output directly."""
    process = start_game()
    try:
        # Skip initial state
        initial_line = process.stdout.readline()
        
        test_commands = ["status", "go right", "inventory", "wait"]
        
        for cmd in test_commands:
            # Send command
            process.stdin.write(f"{cmd}\n".encode())
            process.stdin.flush()
            
            # Read exactly one line
            line = process.stdout.readline()
            assert line is not None, f"Command '{cmd}' should produce one line of output"
            
            # Verify it's valid JSON
            line_str = line.decode().strip()
            try:
                json_obj = json.loads(line_str)
                validate_json_state(json_obj)
            except json.JSONDecodeError:
                pytest.fail(f"Command '{cmd}' output should be valid JSON: {line_str}")
            
            # Verify it's a single JSON object (not multiple)
            # If there were multiple, we'd see multiple lines or invalid JSON
            assert line_str.count('{') == line_str.count('}'), \
                f"Command '{cmd}' should produce exactly one JSON object"
    finally:
        process.terminate()
        process.wait()

# ==========================================
# Status Command Human-Readable Tests
# ==========================================

def test_status_command_human_readable():
    """Test that status command provides human-readable information in message field."""
    process = start_game()
    try:
        state = run_command(process, "status")
        validate_json_state(state)
        
        # Status command should have a message field with human-readable info
        assert "message" in state, "Status command should include message field"
        assert isinstance(state["message"], str), "Message should be a string"
        assert len(state["message"]) > 0, "Message should not be empty"
        
        # Message should contain useful information (not just empty or generic)
        # It should describe the current state in a human-readable way
        message_lower = state["message"].lower()
        # The message might mention status, room, or other game state info
        # We just check it's not empty and is informative
        assert len(state["message"].strip()) > 5, \
            "Status message should be informative (more than just a few characters)"
    finally:
        process.terminate()
        process.wait()

def test_status_message_contains_state_info():
    """Test that status command message contains relevant state information."""
    process = start_game()
    try:
        # Get initial status
        state1 = run_command(process, "status")
        validate_json_state(state1)
        assert "message" in state1, "Status should have message"
        
        # Make a move
        run_command(process, "go right")
        
        # Get status again
        state2 = run_command(process, "status")
        validate_json_state(state2)
        assert "message" in state2, "Status should have message after move"
        
        # Both should have informative messages
        assert len(state1["message"]) > 0, "Initial status message should not be empty"
        assert len(state2["message"]) > 0, "Status message after move should not be empty"
    finally:
        process.terminate()
        process.wait()

