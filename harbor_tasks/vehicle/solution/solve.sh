#!/bin/bash
set -euo pipefail

# Create the agent file
cat << 'EOF' > /app/output/vehicle_agent.py
from __future__ import annotations

import subprocess
import sys
import json
import math


class VehicleAgent:
    """Vehicle delivery agent that manages a fleet of 3 vehicles."""
    
    def __init__(self) -> None:
        self.base_pos = (0, 0)
        self.grid_size = 25
        
    def manhattan_distance(self, pos1: tuple[int, int], pos2: tuple[int, int]) -> int:
        """Calculate Manhattan distance between two positions."""
        return abs(pos1[0] - pos2[0]) + abs(pos1[1] - pos2[1])
    
    def send_command(self, proc: subprocess.Popen, command: str) -> dict:
        """Send command to order instructions and get response."""
        try:
            proc.stdin.write(command + "\n")
            proc.stdin.flush()
            
            response_line = proc.stdout.readline()
            if not response_line:
                return {"error": "No response from order instructions"}
            
            return json.loads(response_line.strip())
        except Exception as e:
            return {"error": f"Error sending command: {e}"}
    
    def move_vehicle_to(self, proc: subprocess.Popen, vehicle_id: int, target: tuple[int, int], current_state: dict = None) -> dict:
        """Move vehicle to target position step by step."""
        # Use provided state if available, otherwise get it
        if current_state:
            vehicles = current_state.get("vehicles", [])
            vehicle = vehicles[vehicle_id]
            current_pos = tuple(vehicle["pos"])
        else:
            state = self.send_command(proc, "STATUS")
            if "error" in state:
                return state
            vehicles = state["state"]["vehicles"]
            vehicle = vehicles[vehicle_id]
            current_pos = tuple(vehicle["pos"])
        
        # Calculate distance and limit moves to avoid excessive iterations
        distance = self.manhattan_distance(current_pos, target)
        max_moves = min(distance, 50)  # Safety limit
        moves = 0
        
        while current_pos != target and moves < max_moves:
            response = self.send_command(proc, f"MOVE {vehicle_id} {target[0]} {target[1]}")
            if "error" in response:
                return response
            
            if "state" in response:
                vehicles = response["state"]["vehicles"]
                vehicle = vehicles[vehicle_id]
                current_pos = tuple(vehicle["pos"])
                moves += 1
            else:
                break
        
        return {"success": True, "position": current_pos, "state": {"vehicles": vehicles} if "vehicles" in locals() else None}
    
    def assign_order_to_vehicle(self, proc: subprocess.Popen, vehicle_id: int, order: dict, current_state: dict = None) -> dict:
        """Assign an order to a vehicle."""
        # Use provided state if available
        if current_state:
            vehicles = current_state.get("vehicles", [])
            vehicle = vehicles[vehicle_id]
            current_pos = tuple(vehicle["pos"])
        else:
            state = self.send_command(proc, "STATUS")
            if "error" in state:
                return state
            vehicles = state["state"]["vehicles"]
            vehicle = vehicles[vehicle_id]
            current_pos = tuple(vehicle["pos"])
            current_state = state.get("state", {})
        
        # Move vehicle to base if not already there
        if current_pos != self.base_pos:
            move_result = self.move_vehicle_to(proc, vehicle_id, self.base_pos, current_state)
            if "error" in move_result:
                return move_result
            # Update state from move result
            if "state" in move_result and move_result["state"]:
                current_state = move_result["state"]
        
        # Dispatch order
        response = self.send_command(proc, f"DISPATCH {vehicle_id} {order['order_id']}")
        return response
    
    def deliver_order(self, proc: subprocess.Popen, vehicle_id: int, order: dict, current_state: dict = None) -> dict:
        """Deliver an order."""
        address = tuple(order["address"])
        
        # Move vehicle to delivery address
        move_result = self.move_vehicle_to(proc, vehicle_id, address, current_state)
        if "error" in move_result:
            return move_result
        # Update state from move result
        if "state" in move_result and move_result["state"]:
            current_state = move_result["state"]
        
        # Deliver order
        response = self.send_command(proc, f"DELIVER {vehicle_id} {order['order_id']}")
        return response
    
    def run_game(self, instructions_path: str, seed: int) -> dict:
        """Run a single game."""
        # Spawn order instructions process
        try:
            proc = subprocess.Popen(
                [sys.executable, instructions_path, str(seed)],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                bufsize=1
            )
        except Exception as e:
            return {"error": f"Failed to start order instructions: {e}"}
        
        game_log = {
            "seed": seed,
            "rounds": [],
            "actions": [],
            "timeline": []  # Per-minute state changes
        }
        
        try:
            # Read initial state
            initial_line = proc.stdout.readline()
            if not initial_line:
                return {"error": "No initial state from order instructions"}
            
            initial_state = json.loads(initial_line.strip())
            current_state = initial_state.get("state", {})
            
            # Initialize first round and capture initial pending orders
            initial_pending = current_state.get("pending_orders", [])
            # Get all orders that will arrive in round 1 (time 0-49)
            round1_orders = [o for o in initial_pending if 0 <= o.get("time", 0) < 50]
            game_log["rounds"].append({
                "round": 1,
                "start_time": 0,
                "end_time": 50,
                "orders": round1_orders,
                "actions": []
            })
            
            # Main game loop
            max_iterations = 300  # Safety limit - game has max 50 game minutes, need moves for all orders
            iteration = 0
            last_action_time = -1
            no_progress_count = 0
            last_logged_time = -1
            current_round = 1
            cached_state = current_state  # Cache state to avoid STATUS calls
            
            # Log initial state
            initial_minute_entry = {
                "time": 0,
                "round": 1,
                "vehicles": [
                    {
                        "id": v["id"],
                        "pos": v["pos"],
                        "cargo": v.get("cargo", [])
                    }
                    for v in current_state.get("vehicles", [])
                ],
                "pending_orders": len(current_state.get("pending_orders", [])),
                "active_orders": len(current_state.get("active_orders", [])),
                "completed_orders": len(current_state.get("completed_orders", [])),
                "failed_orders": len(current_state.get("failed_orders", [])),
                "total_distance": current_state.get("total_distance", 0)
            }
            game_log["timeline"].append(initial_minute_entry)
            last_logged_time = 0  # Set to 0 to avoid duplicate minute 0 log
            
            while iteration < max_iterations:
                iteration += 1
                
                # Use cached state if available, otherwise get fresh state
                if cached_state:
                    state = cached_state
                    current_time = state.get("current_time", 0)
                else:
                    status_response = self.send_command(proc, "STATUS")
                    if "error" in status_response:
                        break
                    state = status_response.get("state", {})
                    current_time = state.get("current_time", 0)
                    cached_state = state
                
                # Early exit if time limit reached
                if current_time >= 50:  # TOTAL_TIME
                    # Get final status
                    final_status = self.send_command(proc, "STATUS")
                    if "state" in final_status:
                        cached_state = final_status["state"]
                        state = cached_state
                    break
                
                # Early exit if stuck for too long (not making progress)
                # But only if we have no active orders to process and time hasn't advanced
                active_orders_count = len(state.get("active_orders", []))
                pending_orders_count = len(state.get("pending_orders", []))
                if iteration > 150 and current_time < 5 and active_orders_count == 0 and pending_orders_count == 0:
                    # Something is wrong, exit early
                    break
                
                # Track round changes (only 1 round now, but keep logic for consistency)
                new_round = (current_time // 50) + 1
                if new_round != current_round and new_round <= 1:
                    current_round = new_round
                    round_start = (current_round - 1) * 50
                    round_end = current_round * 50
                    # Find orders that belong to this round
                    round_orders = []
                    all_orders = state.get("pending_orders", []) + state.get("active_orders", [])
                    for o in all_orders:
                        order_time = o.get("time", 0)
                        if round_start <= order_time < round_end:
                            round_orders.append(o)
                    # Log round start
                    game_log["rounds"].append({
                        "round": current_round,
                        "start_time": round_start,
                        "end_time": round_end,
                        "orders": round_orders,
                        "actions": []
                    })
                
                # Log state changes every minute (for minutes 0-35)
                if current_time != last_logged_time and current_time <= 35:
                    minute_entry = {
                        "time": current_time,
                        "round": current_round,
                        "vehicles": [
                            {
                                "id": v["id"],
                                "pos": v["pos"],
                                "cargo": v.get("cargo", [])
                            }
                            for v in state.get("vehicles", [])
                        ],
                        "pending_orders": len(state.get("pending_orders", [])),
                        "active_orders": len(state.get("active_orders", [])),
                        "completed_orders": len(state.get("completed_orders", [])),
                        "failed_orders": len(state.get("failed_orders", [])),
                        "total_distance": state.get("total_distance", 0)
                    }
                    game_log["timeline"].append(minute_entry)
                    last_logged_time = current_time
                
                # Check if game is complete
                if state.get("game_complete", False):
                    # Extract from final state
                    completed_orders = state.get("completed_orders", [])
                    failed_orders = state.get("failed_orders", [])
                    total_distance = state.get("total_distance", 0)
                    
                    total_lateness = sum(o.get("lateness", 0) for o in completed_orders)
                    max_lateness = max(
                        (o.get("lateness", 0) for o in completed_orders),
                        default=0
                    )
                    
                    game_log["summary"] = {
                        "total_distance": total_distance,
                        "total_lateness": total_lateness,
                        "max_lateness": max_lateness,
                        "orders_completed": len(completed_orders),
                        "orders_failed": len(failed_orders)
                    }
                    break
                
                # Track if we made progress
                made_progress = False
                
                # Get pending and active orders
                pending_orders = state.get("pending_orders", [])
                active_orders = state.get("active_orders", [])
                vehicles = state.get("vehicles", [])
                
                # Process pending orders - assign to available vehicles
                for order in pending_orders:
                    # Check if order has arrived
                    if current_time >= order["time"]:
                        # Find vehicle with capacity
                        assigned = False
                        for vehicle_id, vehicle in enumerate(vehicles):
                            if len(vehicle["cargo"]) < 3:  # Vehicle capacity
                                result = self.assign_order_to_vehicle(proc, vehicle_id, order, state)
                                if "error" not in result:
                                    action_entry = {
                                        "time": current_time,
                                        "action": "DISPATCH",
                                        "vehicle_id": vehicle_id,
                                        "order_id": order["order_id"]
                                    }
                                    game_log["actions"].append(action_entry)
                                    # Add to current round's actions
                                    if game_log["rounds"]:
                                        game_log["rounds"][-1]["actions"].append(action_entry)
                                    assigned = True
                                    made_progress = True
                                    # Update state after dispatch
                                    if "state" in result:
                                        state = result["state"]
                                        cached_state = state
                                        vehicles = state.get("vehicles", [])
                                        active_orders = state.get("active_orders", [])
                                    break
                        
                        if not assigned:
                            # No vehicle available, try to free up capacity by delivering
                            # This will be handled in the delivery section
                            pass
                
                # Process active orders - deliver them
                # First, try to deliver orders where vehicles are already at the address
                delivery_made = False
                for vehicle_id, vehicle in enumerate(vehicles):
                    cargo = vehicle.get("cargo", [])
                    if not cargo:
                        continue
                    
                    for order_id in cargo:
                        # Find the order
                        order = None
                        for o in active_orders:
                            if o["order_id"] == order_id:
                                order = o
                                break
                        
                        if order:
                            address = tuple(order["address"])
                            current_pos = tuple(vehicle["pos"])
                            
                            # Only deliver if vehicle is at the address
                            if current_pos == address:
                                # Vehicle is at address, attempt delivery
                                result = self.send_command(proc, f"DELIVER {vehicle_id} {order_id}")
                                if "error" not in result:
                                    action_entry = {
                                        "time": current_time,
                                        "action": "DELIVER",
                                        "vehicle_id": vehicle_id,
                                        "order_id": order_id,
                                        "lateness": result.get("lateness", 0)
                                    }
                                    game_log["actions"].append(action_entry)
                                    # Add to current round's actions
                                    if game_log["rounds"]:
                                        game_log["rounds"][-1]["actions"].append(action_entry)
                                    made_progress = True
                                    delivery_made = True
                                    # Update state after delivery
                                    if "state" in result:
                                        state = result["state"]
                                        cached_state = state
                                        vehicles = state.get("vehicles", [])
                                        active_orders = state.get("active_orders", [])
                                        current_time = state.get("current_time", current_time)
                                    break  # Deliver one order at a time
                    
                    if delivery_made:
                        break  # Exit vehicle loop after successful delivery
                
                # If no delivery was made, move vehicles toward their delivery addresses
                if not delivery_made:
                    # Find vehicle closest to its delivery address
                    best_vehicle = None
                    best_order = None
                    min_distance = float('inf')
                    
                    for vehicle_id, vehicle in enumerate(vehicles):
                        cargo = vehicle.get("cargo", [])
                        if not cargo:
                            continue
                        
                        # Check first order in cargo
                        order_id = cargo[0]
                        order = None
                        for o in active_orders:
                            if o["order_id"] == order_id:
                                order = o
                                break
                        
                        if order:
                            address = tuple(order["address"])
                            current_pos = tuple(vehicle["pos"])
                            distance = abs(address[0] - current_pos[0]) + abs(address[1] - current_pos[1])
                            
                            if distance < min_distance and distance > 0:
                                min_distance = distance
                                best_vehicle = vehicle_id
                                best_order = order
                    
                    # Move the closest vehicle toward its destination
                    if best_vehicle is not None and best_order is not None:
                        address = tuple(best_order["address"])
                        move_cmd = f"MOVE {best_vehicle} {address[0]} {address[1]}"
                        result = self.send_command(proc, move_cmd)
                        if "error" not in result:
                            # Log the move command
                            action_entry = {
                                "time": current_time,
                                "action": "MOVE",
                                "vehicle_id": best_vehicle,
                                "target_x": address[0],
                                "target_y": address[1],
                                "move_command": move_cmd
                            }
                            game_log["actions"].append(action_entry)
                            if game_log["rounds"]:
                                game_log["rounds"][-1]["actions"].append(action_entry)
                            made_progress = True
                            # Update cached state
                            if "state" in result:
                                cached_state = result["state"]
                                state = cached_state
                                vehicles = state.get("vehicles", [])
                                active_orders = state.get("active_orders", [])
                                current_time = state.get("current_time", current_time)
                            # Check for new orders in response
                            if "new_orders" in result:
                                new_time = result.get("state", {}).get("current_time", current_time)
                                new_orders_list = result["new_orders"]
                                action_entry = {
                                    "time": new_time,
                                    "action": "NEW_ORDERS",
                                    "orders": new_orders_list
                                }
                                game_log["actions"].append(action_entry)
                                # Add to current round's actions
                                if game_log["rounds"]:
                                    game_log["rounds"][-1]["actions"].append(action_entry)
                                    # Add orders to the round they belong to
                                    for order in new_orders_list:
                                        order_time = order.get("time", new_time)
                                        order_round = (order_time // 20) + 1
                                        # Find the correct round
                                        for round_data in game_log["rounds"]:
                                            if round_data["round"] == order_round:
                                                if order not in round_data["orders"]:
                                                    round_data["orders"].append(order)
                                                break
                
                # If no progress was made, try to advance time by moving any vehicle
                if not made_progress:
                    # Try to move any vehicle with cargo toward delivery
                    if active_orders:
                        for vehicle_id, vehicle in enumerate(vehicles):
                            cargo = vehicle.get("cargo", [])
                            if cargo:
                                # Find the first order in cargo
                                order_id = cargo[0]
                                order = None
                                for o in active_orders:
                                    if o["order_id"] == order_id:
                                        order = o
                                        break
                                
                                if order:
                                    address = tuple(order["address"])
                                    current_pos = tuple(vehicle["pos"])
                                    
                                    # Move one step toward delivery address
                                    if current_pos != address:
                                        move_cmd = f"MOVE {vehicle_id} {address[0]} {address[1]}"
                                        result = self.send_command(proc, move_cmd)
                                        if "error" not in result:
                                            # Log the move command
                                            action_entry = {
                                                "time": current_time,
                                                "action": "MOVE",
                                                "vehicle_id": vehicle_id,
                                                "target_x": address[0],
                                                "target_y": address[1],
                                                "move_command": move_cmd
                                            }
                                            game_log["actions"].append(action_entry)
                                            if game_log["rounds"]:
                                                game_log["rounds"][-1]["actions"].append(action_entry)
                                            made_progress = True
                                            # Update cached state
                                            if "state" in result:
                                                cached_state = result["state"]
                                                state = cached_state
                                                vehicles = state.get("vehicles", [])
                                                active_orders = state.get("active_orders", [])
                                                current_time = state.get("current_time", current_time)
                                            # Check for new orders in response
                                            if "new_orders" in result:
                                                new_time = result.get("state", {}).get("current_time", current_time)
                                                new_orders_list = result["new_orders"]
                                                action_entry = {
                                                    "time": new_time,
                                                    "action": "NEW_ORDERS",
                                                    "orders": new_orders_list
                                                }
                                                game_log["actions"].append(action_entry)
                                                # Add to current round's actions and orders
                                                if game_log["rounds"]:
                                                    game_log["rounds"][-1]["actions"].append(action_entry)
                                                    # Add orders to the round they belong to
                                                    for order in new_orders_list:
                                                        order_time = order.get("time", new_time)
                                                        order_round = (order_time // 20) + 1
                                                        # Find the correct round
                                                        for round_data in game_log["rounds"]:
                                                            if round_data["round"] == order_round:
                                                                if order not in round_data["orders"]:
                                                                    round_data["orders"].append(order)
                                                                break
                                        break
                
                # If still no progress and time hasn't advanced, we might be stuck
                # Advance time by moving a vehicle (even if idle)
                if not made_progress and current_time == last_action_time:
                    no_progress_count += 1
                    if no_progress_count > 3:  # Reduced further - fail fast if stuck
                        # Try moving any vehicle slightly to advance time
                        for vehicle_id in range(len(vehicles)):
                            vehicle = vehicles[vehicle_id]
                            current_pos = tuple(vehicle["pos"])
                            # Move slightly (one step in any direction)
                            target_x = min(current_pos[0] + 1, self.grid_size - 1)
                            target_y = current_pos[1]
                            move_cmd = f"MOVE {vehicle_id} {target_x} {target_y}"
                            result = self.send_command(proc, move_cmd)
                            if "error" not in result:
                                # Log the move command
                                action_entry = {
                                    "time": current_time,
                                    "action": "MOVE",
                                    "vehicle_id": vehicle_id,
                                    "target_x": target_x,
                                    "target_y": target_y,
                                    "move_command": move_cmd
                                }
                                game_log["actions"].append(action_entry)
                                if game_log["rounds"]:
                                    game_log["rounds"][-1]["actions"].append(action_entry)
                                made_progress = True
                                # Update cached state
                                if "state" in result:
                                    cached_state = result["state"]
                                    state = cached_state
                                break
                else:
                    no_progress_count = 0
                
                last_action_time = current_time
                
                # Only check STATUS periodically (every 50 iterations) to reduce overhead
                # State is updated from command responses, so we don't need STATUS every iteration
                if iteration % 50 == 0:
                    status_response = self.send_command(proc, "STATUS")
                    if "error" not in status_response and "state" in status_response:
                        cached_state = status_response["state"]
                        state = cached_state
                        current_time = state.get("current_time", 0)
                        # Check for new orders in status response
                        if "new_orders" in status_response:
                            new_orders_list = status_response["new_orders"]
                            action_entry = {
                                "time": current_time,
                                "action": "NEW_ORDERS",
                                "orders": new_orders_list
                            }
                            game_log["actions"].append(action_entry)
                            # Add to current round's actions
                            if game_log["rounds"]:
                                game_log["rounds"][-1]["actions"].append(action_entry)
                                # Add orders to the round they belong to
                                for order in new_orders_list:
                                    order_time = order.get("time", current_time)
                                    order_round = (order_time // 20) + 1
                                    # Find the correct round
                                    for round_data in game_log["rounds"]:
                                        if round_data["round"] == order_round:
                                            if order not in round_data["orders"]:
                                                round_data["orders"].append(order)
                                            break
            
            # Get final state and summary if not already captured
            final_status = self.send_command(proc, "STATUS")
            if "state" in final_status:
                game_log["final_state"] = final_status["state"]
                
                # If we don't have a summary yet, try to extract it from final state
                if "summary" not in game_log:
                    final_state = final_status["state"]
                    completed_orders = final_state.get("completed_orders", [])
                    failed_orders = final_state.get("failed_orders", [])
                    total_distance = final_state.get("total_distance", 0)
                    
                    total_lateness = sum(o.get("lateness", 0) for o in completed_orders)
                    max_lateness = max(
                        (o.get("lateness", 0) for o in completed_orders),
                        default=0
                    )
                    
                    game_log["summary"] = {
                        "total_distance": total_distance,
                        "total_lateness": total_lateness,
                        "max_lateness": max_lateness,
                        "orders_completed": len(completed_orders),
                        "orders_failed": len(failed_orders)
                    }
            
        finally:
            try:
                proc.stdin.close()
                proc.stdout.close()
                proc.stderr.close()
                proc.terminate()
                proc.wait(timeout=1)
            except Exception:
                pass
        
        return game_log
EOF

# Create the main script
cat << 'EOF' > /app/output/vehicle_main.py
#!/usr/bin/env python3
import json
import sys

# Add /app/output to path for imports
sys.path.insert(0, '/app/output')

from vehicle_agent import VehicleAgent

def main():
    agent = VehicleAgent()
    
    # Run game with seed 0 (can be modified)
    seed = 0
    if len(sys.argv) > 1:
        try:
            seed = int(sys.argv[1])
        except ValueError:
            pass
    
    game_log = agent.run_game("/app/order_instructions.py", seed)
    
    # Write game log
    with open("/app/output/game_log.json", "w") as f:
        json.dump(game_log, f, indent=2)
    
    # Extract summary or calculate metrics
    if "summary" in game_log:
        summary = game_log["summary"]
    else:
        # Calculate from final state if summary not available
        final_state = game_log.get("final_state", {})
        
        # Try to get completed and failed orders from final state
        completed_orders = final_state.get("completed_orders", [])
        failed_orders = final_state.get("failed_orders", [])
        
        # If not in final_state, check the orders list
        if not completed_orders and not failed_orders:
            all_orders = final_state.get("orders", [])
            completed_orders = [o for o in all_orders if o.get("status") == "delivered"]
            failed_orders = [o for o in all_orders if o.get("status") == "failed"]
        
        total_distance = final_state.get("total_distance", 0)
        
        total_lateness = sum(o.get("lateness", 0) for o in completed_orders)
        max_lateness = max(
            (o.get("lateness", 0) for o in completed_orders),
            default=0
        )
        
        summary = {
            "total_distance": total_distance,
            "total_lateness": total_lateness,
            "max_lateness": max_lateness,
            "orders_completed": len(completed_orders),
            "orders_failed": len(failed_orders)
        }
    
    # Write summary
    with open("/app/output/summary.json", "w") as f:
        json.dump(summary, f, indent=2)
    
    return 0

if __name__ == "__main__":
    sys.exit(main())
EOF

chmod +x /app/output/vehicle_main.py

