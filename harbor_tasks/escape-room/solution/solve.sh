#!/bin/bash
set -euo pipefail

cat << 'EOF' > /app/temple_escape.py
#!/usr/bin/env python3
"""
Temple Escape: Interactive Escape Room Simulator
A coordinate-based escape room game with four themed chambers.
"""

import json
import sys
from typing import Dict, List, Tuple, Any

# #region agent log
LOG_PATH = "/home/aleja/snorkel-tb-tasks/.cursor/debug.log"
def _log(hypothesis_id, location, message, data):
    try:
        with open(LOG_PATH, "a") as f:
            import time
            f.write(json.dumps({"sessionId": "debug-session", "runId": "run1", "hypothesisId": hypothesis_id, "location": location, "message": message, "data": data, "timestamp": int(time.time() * 1000)}) + "\n")
    except: pass
# #endregion

class TempleEscape:
    def __init__(self):
        # Room dimensions: width x height
        self.room_dimensions = {
            "Cipher": {"width": 5, "height": 5},
            "Lab": {"width": 6, "height": 6},
            "Vault": {"width": 7, "height": 7},
            "Garden": {"width": 5, "height": 5}
        }
        
        # Initial state
        self.current_room = "Cipher"
        self.position = {"x": 2, "y": 2}
        self.moves = 0
        self.max_moves = 80
        self.inventory: List[str] = []
        self.clues_found: List[str] = []
        
        # Disc states: each disc has position (0-11), target, and location
        self.discs = {
            "Cipher": {"position": 0, "target": 7, "location": {"x": 2, "y": 2}},
            "Lab": {"position": 0, "target": 5, "location": {"x": 3, "y": 3}},
            "Vault": {"position": 0, "target": 9, "location": {"x": 3, "y": 3}},
            "Garden": {"position": 0, "target": 11, "location": {"x": 2, "y": 2}}
        }
        
        # Door definitions: status, location, room, requirements
        self.doors = {
            "Cipher_to_Lab": {
                "status": "locked",
                "location": {"x": 0, "y": 2},
                "room": "Cipher",
                "requires_disc": "Cipher"
            },
            "Lab_to_Vault": {
                "status": "locked",
                "location": {"x": 5, "y": 3},
                "room": "Lab",
                "requires_disc": "Lab"
            },
            "Vault_to_Garden": {
                "status": "locked",
                "location": {"x": 0, "y": 3},
                "room": "Vault",
                "requires_disc": "Vault"
            },
            "Garden_to_Exit": {
                "status": "locked",
                "location": {"x": 4, "y": 4},
                "room": "Garden",
                "requires_disc": "Garden"
            }
        }
        
        # Objects in each room: name, location, description, clue/item
        self.objects = {
            "Cipher": [
                {
                    "name": "ancient_tablet",
                    "location": {"x": 4, "y": 4},
                    "description": "A tablet with strange symbols. It reads: 'Rotate to position 7'",
                    "gives": "clue_cipher_disc"
                },
                {
                    "name": "cipher_disc",
                    "location": {"x": 2, "y": 2},
                    "description": "A rotating disc with 12 positions, currently at position 0"
                }
            ],
            "Lab": [
                {
                    "name": "chemical_notes",
                    "location": {"x": 1, "y": 1},
                    "description": "Notes about chemical formulas. Hidden message: 'Position 5'",
                    "gives": "clue_lab_disc"
                },
                {
                    "name": "lab_disc",
                    "location": {"x": 3, "y": 3},
                    "description": "A rotating disc with 12 positions, currently at position 0"
                }
            ],
            "Vault": [
                {
                    "name": "vault_inscription",
                    "location": {"x": 5, "y": 5},
                    "description": "An inscription on the wall. It says: 'Nine positions forward'",
                    "gives": "clue_vault_disc"
                },
                {
                    "name": "vault_disc",
                    "location": {"x": 3, "y": 3},
                    "description": "A rotating disc with 12 positions, currently at position 0"
                }
            ],
            "Garden": [
                {
                    "name": "garden_marker",
                    "location": {"x": 1, "y": 1},
                    "description": "A stone marker. Carved: 'Eleven steps to freedom'",
                    "gives": "clue_garden_disc"
                },
                {
                    "name": "garden_disc",
                    "location": {"x": 2, "y": 2},
                    "description": "A rotating disc with 12 positions, currently at position 0"
                }
            ]
        }
        
        self.status = "playing"
    
    def get_room_dimensions(self) -> Dict[str, int]:
        """Get dimensions of current room."""
        return self.room_dimensions[self.current_room]
    
    def is_valid_position(self, x: int, y: int) -> bool:
        """Check if coordinates are within room boundaries."""
        dims = self.get_room_dimensions()
        return 0 <= x < dims["width"] and 0 <= y < dims["height"]
    
    def move(self, direction: str = None, x: int = None, y: int = None) -> Dict[str, Any]:
        """Move player in specified direction or to coordinates."""
        # #region agent log
        _log("B", "temple_escape.py:move:entry", "Move called", {"direction": direction, "x": x, "y": y, "current_pos": self.position})
        # #endregion
        if direction:
            direction = direction.lower()
            # #region agent log
            _log("B", "temple_escape.py:move:direction", "Processing direction", {"direction": direction, "original": direction})
            # #endregion
            new_x, new_y = self.position["x"], self.position["y"]
            
            if direction == "up":
                new_y -= 1
            elif direction == "down":
                new_y += 1
            elif direction == "left":
                new_x -= 1
            elif direction == "right":
                new_x += 1
            else:
                # #region agent log
                _log("B", "temple_escape.py:move:invalid_direction", "Invalid direction", {"direction": direction})
                # #endregion
                return self._error_response(f"Invalid direction: {direction}")
            
            # Check if trying to move through a door
            door_result = self._check_door_passage(direction, new_x, new_y)
            if door_result:
                return door_result
            
            if not self.is_valid_position(new_x, new_y):
                return self._error_response("Cannot move outside room boundaries")
            
            self.position["x"] = new_x
            self.position["y"] = new_y
            # #region agent log
            _log("B", "temple_escape.py:move:position_updated", "Position updated", {"new_pos": {"x": new_x, "y": new_y}})
            # #endregion
        
        elif x is not None and y is not None:
            if not self.is_valid_position(x, y):
                return self._error_response("Invalid coordinates: outside room boundaries")
            self.position["x"] = x
            self.position["y"] = y
        else:
            return self._error_response("Invalid move command")
        
        self.moves += 1
        self._check_timeout()
        return self._get_state("Moved successfully")
    
    def examine(self, object_name: str) -> Dict[str, Any]:
        """Examine an object at current position."""
        room_objects = self.objects.get(self.current_room, [])
        
        for obj in room_objects:
            if obj["name"].lower() == object_name.lower():
                obj_pos = obj["location"]
                if (self.position["x"] == obj_pos["x"] and 
                    self.position["y"] == obj_pos["y"]):
                    message = obj["description"]
                    
                    # Add clue/item to inventory if it gives something
                    if "gives" in obj and obj["gives"] not in self.inventory:
                        self.inventory.append(obj["gives"])
                        if obj["gives"].startswith("clue_"):
                            self.clues_found.append(obj["gives"])
                        message += f"\nYou found: {obj['gives']}"
                    
                    self.moves += 1
                    self._check_timeout()
                    state = self._get_state(message)
                    return state
        
        self.moves += 1
        self._check_timeout()
        return self._error_response(f"Object '{object_name}' not found at current position")
    
    def decode(self, text: str, method: str, *args) -> Dict[str, Any]:
        """Decode text using specified method."""
        method = method.lower()
        result = ""
        message = ""
        
        try:
            if method == "caesar":
                if not args:
                    return self._error_response("Caesar cipher requires shift value")
                shift = int(args[0])
                for char in text.upper():
                    if char.isalpha():
                        shifted = ord(char) + shift
                        if shifted > ord('Z'):
                            shifted -= 26
                        elif shifted < ord('A'):
                            shifted += 26
                        result += chr(shifted)
                    else:
                        result += char
                message = f"Decoded '{text}' with Caesar shift {shift}: {result}"
            
            elif method == "vigenere":
                if not args:
                    return self._error_response("Vigenère cipher requires key")
                key = args[0].upper()
                key_index = 0
                for char in text.upper():
                    if char.isalpha():
                        key_char = key[key_index % len(key)]
                        shift = ord(key_char) - ord('A')
                        decoded = ord(char) - shift
                        if decoded < ord('A'):
                            decoded += 26
                        result += chr(decoded)
                        key_index += 1
                    else:
                        result += char
                message = f"Decoded '{text}' with Vigenère key '{key}': {result}"
            
            elif method == "binary":
                # Convert binary string to text
                binary_str = text.replace(" ", "")
                if len(binary_str) % 8 != 0:
                    return self._error_response("Binary string length must be multiple of 8")
                
                for i in range(0, len(binary_str), 8):
                    byte = binary_str[i:i+8]
                    char_code = int(byte, 2)
                    if 32 <= char_code <= 126:  # Printable ASCII
                        result += chr(char_code)
                    else:
                        result += f"\\x{char_code:02x}"
                message = f"Decoded binary '{text}': {result}"
            
            else:
                return self._error_response(f"Unknown decode method: {method}")
            
            self.moves += 1
            self._check_timeout()
            state = self._get_state(message)
            state["decoded"] = result
            return state
        
        except Exception as e:
            return self._error_response(f"Decode error: {str(e)}")
    
    def rotate_disc(self, disc_name: str, positions: int) -> Dict[str, Any]:
        """Rotate a cipher disc."""
        # #region agent log
        _log("A", "temple_escape.py:rotate_disc:entry", "Rotate disc called", {"disc_name": disc_name, "positions": positions, "current_pos": self.position, "room": self.current_room})
        # #endregion
        # Find disc in current room
        room_objects = self.objects.get(self.current_room, [])
        disc_obj = None
        for obj in room_objects:
            if "disc" in obj["name"].lower():
                disc_obj = obj
                break
        
        if not disc_obj:
            self.moves += 1
            self._check_timeout()
            return self._error_response("No disc found in current room")
        
        # Check if player is at disc location
        disc_pos = disc_obj["location"]
        # #region agent log
        _log("A", "temple_escape.py:rotate_disc:check_location", "Checking disc location", {"player_pos": self.position, "disc_pos": disc_pos, "match": self.position["x"] == disc_pos["x"] and self.position["y"] == disc_pos["y"]})
        # #endregion
        if (self.position["x"] != disc_pos["x"] or 
            self.position["y"] != disc_pos["y"]):
            self.moves += 1
            self._check_timeout()
            # #region agent log
            _log("A", "temple_escape.py:rotate_disc:wrong_location", "Wrong location, returning error", {})
            # #endregion
            return self._error_response("You must be at the disc location to rotate it")
        
        # Rotate disc
        room_disc = self.discs[self.current_room]
        room_disc["position"] = (room_disc["position"] + positions) % 12
        
        # Check if door should unlock
        self._update_door_status()
        
        self.moves += 1
        self._check_timeout()
        message = f"Rotated {disc_name} by {positions} positions. New position: {room_disc['position']}"
        return self._get_state(message)
    
    def use_item(self, item: str) -> Dict[str, Any]:
        """Use an item from inventory."""
        if item not in self.inventory:
            self.moves += 1
            self._check_timeout()
            return self._error_response(f"Item '{item}' not in inventory")
        
        # Item usage logic can be extended here
        self.moves += 1
        self._check_timeout()
        return self._get_state(f"Used {item}")
    
    def use_door(self, door_id: str = None) -> Dict[str, Any]:
        """Use a door to move to another room."""
        # #region agent log
        _log("C", "temple_escape.py:use_door:entry", "Use door called", {"door_id": door_id, "current_room": self.current_room, "position": self.position})
        # #endregion
        # If door_id not provided, find door at current position
        if not door_id:
            door_found = None
            for did, door in self.doors.items():
                if door["room"] == self.current_room:
                    door_pos = door["location"]
                    if (self.position["x"] == door_pos["x"] and 
                        self.position["y"] == door_pos["y"]):
                        door_found = did
                        break
            
            if not door_found:
                self.moves += 1
                self._check_timeout()
                return self._error_response("No door at current position")
            door_id = door_found
        
        # Update door status before checking
        self._update_door_status()
        door = self.doors[door_id]
        # #region agent log
        _log("C", "temple_escape.py:use_door:check_status", "Checking door status", {"door_id": door_id, "door_status": door["status"], "disc_pos": self.discs[door["requires_disc"]]["position"], "disc_target": self.discs[door["requires_disc"]]["target"]})
        # #endregion
        if door["status"] != "unlocked":
            self.moves += 1
            self._check_timeout()
            # #region agent log
            _log("C", "temple_escape.py:use_door:locked", "Door is locked, returning error", {})
            # #endregion
            return self._error_response("Door is locked. Rotate the disc to the correct position.")
        
        # Move to next room
        if door_id == "Cipher_to_Lab":
            # #region agent log
            _log("C", "temple_escape.py:use_door:transition", "Transitioning to Lab", {"old_room": self.current_room})
            # #endregion
            self.current_room = "Lab"
            self.position = {"x": 0, "y": 3}  # Enter Lab at opposite side
        elif door_id == "Lab_to_Vault":
            self.current_room = "Vault"
            self.position = {"x": 0, "y": 3}
        elif door_id == "Vault_to_Garden":
            self.current_room = "Garden"
            self.position = {"x": 4, "y": 3}
        elif door_id == "Garden_to_Exit":
            self.status = "escaped"
            self.moves += 1
            self._check_timeout()
            return self._get_state("You have escaped the temple! Congratulations!")
        
        self.moves += 1
        self._check_timeout()
        return self._get_state(f"Entered {self.current_room} room")
    
    def _check_door_passage(self, direction: str, new_x: int, new_y: int) -> Dict[str, Any]:
        """Check if player is trying to move through a door."""
        # If new position is outside room, check if there's a door at current position
        if not self.is_valid_position(new_x, new_y):
            # Find door at current position
            for door_id, door in self.doors.items():
                if door["room"] == self.current_room:
                    door_pos = door["location"]
                    if (self.position["x"] == door_pos["x"] and 
                        self.position["y"] == door_pos["y"]):
                        # Player is at door and trying to move outside - attempt door passage
                        return self.use_door(door_id)
        return None
    
    def _update_door_status(self):
        """Update door status based on disc positions."""
        for door_id, door in self.doors.items():
            required_disc = door["requires_disc"]
            disc = self.discs[required_disc]
            if disc["position"] == disc["target"]:
                door["status"] = "unlocked"
            else:
                door["status"] = "locked"
    
    def _check_timeout(self):
        """Check if move limit exceeded."""
        # #region agent log
        _log("D", "temple_escape.py:_check_timeout", "Checking timeout", {"moves": self.moves, "max_moves": self.max_moves, "status": self.status, "condition": self.moves >= self.max_moves})
        # #endregion
        if self.moves >= self.max_moves and self.status == "playing":
            self.status = "failed"
            # #region agent log
            _log("D", "temple_escape.py:_check_timeout:failed", "Status set to failed", {"moves": self.moves})
            # #endregion
    
    def _error_response(self, message: str) -> Dict[str, Any]:
        """Create error response."""
        # #region agent log
        _log("A", "temple_escape.py:_error_response:entry", "Error response called", {"message": message, "self_status": self.status})
        # #endregion
        state = self._get_state(message)
        # #region agent log
        _log("A", "temple_escape.py:_error_response:before_set", "Before setting error status", {"state_status": state.get("status"), "self_status": self.status})
        # #endregion
        state["status"] = "error"
        # #region agent log
        _log("A", "temple_escape.py:_error_response:after_set", "After setting error status", {"state_status": state.get("status")})
        # #endregion
        return state
    
    def _get_state(self, message: str = "") -> Dict[str, Any]:
        """Get current game state as dictionary."""
        # #region agent log
        _log("A", "temple_escape.py:_get_state:entry", "_get_state called", {"message": message[:50], "self_status": self.status})
        # #endregion
        # Update door status
        self._update_door_status()
        
        # Get objects for all rooms
        all_objects = {}
        for room_name in self.objects.keys():
            room_objects = []
            for obj in self.objects.get(room_name, []):
                room_objects.append({
                    "name": obj["name"],
                    "location": obj["location"],
                    "description": obj["description"]
                })
            all_objects[room_name] = room_objects
        
        state = {
            "current_room": self.current_room,
            "position": self.position.copy(),
            "room_dimensions": self.get_room_dimensions().copy(),
            "moves": self.moves,
            "time_remaining": max(0, self.max_moves - self.moves),
            "inventory": self.inventory.copy(),
            "discs": {
                room: {
                    "position": disc["position"],
                    "target": disc["target"],
                    "location": disc["location"].copy()
                }
                for room, disc in self.discs.items()
            },
            "doors": {
                door_id: {
                    "status": door["status"],
                    "location": door["location"].copy(),
                    "room": door["room"]
                }
                for door_id, door in self.doors.items()
            },
            "objects": all_objects,
            "clues_found": self.clues_found.copy(),
            "status": self.status
        }
        # #region agent log
        _log("A", "temple_escape.py:_get_state:status_set", "Status set in state dict", {"state_status": state.get("status"), "self_status": self.status})
        # #endregion
        
        if message:
            state["message"] = message
        
        return state
    
    def process_command(self, command: str) -> Dict[str, Any]:
        """Process a command and return state."""
        # #region agent log
        _log("B", "temple_escape.py:process_command:entry", "Processing command", {"command": command, "self_status": self.status})
        # #endregion
        if self.status not in ["playing"]:
            return self._get_state("Game has ended")
        
        parts = command.strip().split()
        if not parts:
            return self._error_response("Empty command")
        
        # Make command case-insensitive
        cmd = parts[0].lower()
        # #region agent log
        _log("B", "temple_escape.py:process_command:parsed", "Command parsed", {"cmd": cmd, "parts": parts, "len_parts": len(parts)})
        # #endregion
        
        if cmd == "go":
            if len(parts) == 2:
                # Make direction case-insensitive
                direction = parts[1].lower()
                # #region agent log
                _log("B", "temple_escape.py:process_command:go_direction", "Go command with direction", {"direction": direction, "original": parts[1]})
                # #endregion
                return self.move(direction=direction)
            elif len(parts) == 4 and parts[1].lower() == "to":
                try:
                    x, y = int(parts[2]), int(parts[3])
                    return self.move(x=x, y=y)
                except ValueError:
                    return self._error_response("Invalid coordinates")
            else:
                return self._error_response("Invalid go command")
        
        elif cmd == "examine":
            if len(parts) < 2:
                return self._error_response("Examine what?")
            obj_name = " ".join(parts[1:])
            return self.examine(obj_name)
        
        elif cmd == "decode":
            if len(parts) < 3:
                # #region agent log
                _log("A", "temple_escape.py:process_command:decode_error", "Decode command missing params", {"parts": parts})
                # #endregion
                return self._error_response("Decode requires text and method")
            text = parts[1]
            method = parts[2].lower()
            args = parts[3:] if len(parts) > 3 else []
            return self.decode(text, method, *args)
        
        elif cmd == "use":
            if len(parts) < 2:
                return self._error_response("Use what?")
            item = " ".join(parts[1:])
            # Check if it's a door
            if "door" in item.lower():
                return self.use_door()
            else:
                return self.use_item(item)
        
        elif cmd == "rotate":
            if len(parts) < 3:
                # #region agent log
                _log("A", "temple_escape.py:process_command:rotate_error", "Rotate command missing params", {"parts": parts})
                # #endregion
                return self._error_response("Rotate requires disc name and positions")
            disc_name = parts[1]
            try:
                positions = int(parts[2])
                return self.rotate_disc(disc_name, positions)
            except ValueError:
                # #region agent log
                _log("A", "temple_escape.py:process_command:rotate_value_error", "Rotate positions not a number", {"parts": parts})
                # #endregion
                return self._error_response("Positions must be a number")
        
        elif cmd == "inventory":
            self.moves += 1
            self._check_timeout()
            return self._get_state("Inventory displayed")
        
        elif cmd == "wait":
            # #region agent log
            _log("D", "temple_escape.py:process_command:wait", "Wait command", {"moves_before": self.moves, "max_moves": self.max_moves})
            # #endregion
            self.moves += 1
            # #region agent log
            _log("D", "temple_escape.py:process_command:wait_after", "After incrementing moves", {"moves_after": self.moves})
            # #endregion
            self._check_timeout()
            return self._get_state("Time passes...")
        
        elif cmd == "status":
            room_info = f"You are in the {self.current_room} room"
            pos_info = f"at position ({self.position['x']}, {self.position['y']})"
            moves_info = f"Moves: {self.moves}/{self.max_moves}"
            time_info = f"Time remaining: {max(0, self.max_moves - self.moves)}"
            message = f"{room_info} {pos_info}. {moves_info}. {time_info}."
            return self._get_state(message)
        
        else:
            # #region agent log
            _log("A", "temple_escape.py:process_command:unknown", "Unknown command", {"cmd": cmd, "command": command})
            # #endregion
            return self._error_response(f"Unknown command: {cmd}")


def main():
    """Main game loop."""
    game = TempleEscape()
    
    # Output initial state
    initial_state = game._get_state("Welcome to Temple Escape! You are in the Cipher room.")
    print(json.dumps(initial_state), flush=True)
    
    # Process commands from stdin
    try:
        while True:
            try:
                line = sys.stdin.readline()
                if not line:
                    break
                line = line.strip()
                if not line:
                    continue
                
                state = game.process_command(line)
                print(json.dumps(state), flush=True)
                
                if state["status"] in ["escaped", "failed"]:
                    break
            except Exception as e:
                error_state = game._get_state(f"Error processing command: {str(e)}")
                error_state["status"] = "error"
                print(json.dumps(error_state), flush=True)
    
    except KeyboardInterrupt:
        pass
    except Exception as e:
        error_state = game._get_state(f"Error: {str(e)}")
        error_state["status"] = "error"
        print(json.dumps(error_state), flush=True)


if __name__ == "__main__":
    main()
EOF

chmod +x /app/temple_escape.py

