#!/usr/bin/env python3
"""
Vehicle delivery order instructions program.
Generates orders for 1 round and tracks game state.
Communicates with agent via stdin/stdout using JSON.
"""

import sys
import json
import random
from typing import Dict, List, Tuple, Optional

GRID_SIZE = 25
BASE_POS = (0, 0)
NUM_VEHICLES = 3
VEHICLE_CAPACITY = 3
NUM_ROUNDS = 1
ROUND_DURATION = 50  # game minutes per round (30 + 20 extra)
TOTAL_TIME = NUM_ROUNDS * ROUND_DURATION  # 50 game minutes
ORDER_DEADLINE = 30  # orders must be delivered within 30 minutes
MAX_LATENESS = 5  # orders fail if more than 5 minutes late


def manhattan_distance(pos1: Tuple[int, int], pos2: Tuple[int, int]) -> int:
    """Calculate Manhattan distance between two positions."""
    return abs(pos1[0] - pos2[0]) + abs(pos1[1] - pos2[1])


def generate_orders(seed: int) -> List[Dict]:
    """Generate orders for 1 round based on seed."""
    rng = random.Random(seed)
    orders = []
    order_id = 0
    
    # Single round: 3 orders at minute 0
    num_orders = 3
    for _ in range(num_orders):
        address = (rng.randint(0, GRID_SIZE - 1), rng.randint(0, GRID_SIZE - 1))
        item = f"item_{order_id}"
        orders.append({
            "order_id": order_id,
            "time": 0,
            "address": address,
            "item": item,
            "status": "pending"
        })
        order_id += 1
    
    return sorted(orders, key=lambda o: o["time"])


class GameState:
    """Tracks the game state."""
    
    def __init__(self, seed: int):
        self.seed = seed
        self.current_time = 0
        self.vehicles = [
            {"id": i, "pos": BASE_POS, "cargo": []} for i in range(NUM_VEHICLES)
        ]
        self.orders = generate_orders(seed)
        self.completed_orders = []
        self.failed_orders = []
        self.total_distance = 0
        self.game_complete = False
        
    def get_state(self) -> Dict:
        """Get current game state as dictionary."""
        pending_orders = [o for o in self.orders if o["status"] == "pending"]
        active_orders = [o for o in self.orders if o["status"] == "active"]
        
        return {
            "current_time": self.current_time,
            "vehicles": self.vehicles,
            "pending_orders": pending_orders,
            "active_orders": active_orders,
            "completed_orders": self.completed_orders,
            "failed_orders": self.failed_orders,
            "total_distance": self.total_distance,
            "game_complete": self.game_complete
        }
    
    def move_vehicle(self, vehicle_id: int, target_x: int, target_y: int) -> Dict:
        """Move vehicle one step toward target position. Does NOT advance time."""
        if vehicle_id < 0 or vehicle_id >= NUM_VEHICLES:
            return {"error": f"Invalid vehicle_id: {vehicle_id}"}
        
        if not (0 <= target_x < GRID_SIZE and 0 <= target_y < GRID_SIZE):
            return {"error": f"Invalid target position: ({target_x}, {target_y})"}
        
        vehicle = self.vehicles[vehicle_id]
        current_pos = vehicle["pos"]
        target_pos = (target_x, target_y)
        
        # Move one step toward target (Manhattan distance)
        if current_pos == target_pos:
            return {"message": "Vehicle already at target", "state": self.get_state()}
        
        # Calculate next position (one step closer)
        dx = target_x - current_pos[0]
        dy = target_y - current_pos[1]
        
        new_x = current_pos[0]
        new_y = current_pos[1]
        
        if abs(dx) > abs(dy):
            # Move horizontally
            new_x += 1 if dx > 0 else -1
        elif dy != 0:
            # Move vertically
            new_y += 1 if dy > 0 else -1
        else:
            # Already at target
            return {"message": "Vehicle already at target", "state": self.get_state()}
        
        # Update position
        old_pos = vehicle["pos"]
        vehicle["pos"] = (new_x, new_y)
        
        # Track distance
        distance = manhattan_distance(old_pos, vehicle["pos"])
        self.total_distance += distance
        
        # Note: Time is NOT advanced here - use ADVANCE_TIME command after all moves
        
        result = {
            "message": f"Vehicle {vehicle_id} moved to ({new_x}, {new_y})",
            "state": self.get_state(),
            "move_command": f"MOVE {vehicle_id} {target_x} {target_y}"
        }
        
        return result
    
    def advance_time(self) -> Dict:
        """Advance time by 1 minute. Call after all MOVE commands for the current minute."""
        self.current_time += 1
        
        # Check for new orders
        new_orders = self._check_new_orders()
        
        # Check order deadlines
        self._check_deadlines()
        
        result = {
            "message": f"Time advanced to {self.current_time}",
            "state": self.get_state()
        }
        
        if new_orders:
            result["new_orders"] = new_orders
        
        return result
    
    def dispatch_order(self, vehicle_id: int, order_id: int) -> Dict:
        """Assign order to vehicle (must be at base)."""
        if vehicle_id < 0 or vehicle_id >= NUM_VEHICLES:
            return {"error": f"Invalid vehicle_id: {vehicle_id}"}
        
        vehicle = self.vehicles[vehicle_id]
        
        # Check if vehicle is at base
        if vehicle["pos"] != BASE_POS:
            return {"error": f"Vehicle {vehicle_id} must be at base (0,0) to pick up orders"}
        
        # Find order
        order = None
        for o in self.orders:
            if o["order_id"] == order_id:
                order = o
                break
        
        if not order:
            return {"error": f"Order {order_id} not found"}
        
        if order["status"] != "pending":
            return {"error": f"Order {order_id} is not pending (status: {order['status']})"}
        
        # Check if order has arrived
        if self.current_time < order["time"]:
            return {"error": f"Order {order_id} has not arrived yet (arrives at {order['time']}, current time: {self.current_time})"}
        
        # Check vehicle capacity
        if len(vehicle["cargo"]) >= VEHICLE_CAPACITY:
            return {"error": f"Vehicle {vehicle_id} is at capacity ({VEHICLE_CAPACITY} items)"}
        
        # Assign order to vehicle
        order["status"] = "active"
        vehicle["cargo"].append(order_id)
        
        return {
            "message": f"Order {order_id} assigned to vehicle {vehicle_id}",
            "state": self.get_state()
        }
    
    def deliver_order(self, vehicle_id: int, order_id: int) -> Dict:
        """Deliver order (must be at order address)."""
        if vehicle_id < 0 or vehicle_id >= NUM_VEHICLES:
            return {"error": f"Invalid vehicle_id: {vehicle_id}"}
        
        vehicle = self.vehicles[vehicle_id]
        
        # Check if vehicle has the order
        if order_id not in vehicle["cargo"]:
            return {"error": f"Vehicle {vehicle_id} does not have order {order_id}"}
        
        # Find order
        order = None
        for o in self.orders:
            if o["order_id"] == order_id:
                order = o
                break
        
        if not order:
            return {"error": f"Order {order_id} not found"}
        
        # Check if vehicle is at delivery address
        if vehicle["pos"] != tuple(order["address"]):
            return {"error": f"Vehicle {vehicle_id} must be at order address {order['address']} to deliver"}
        
        # Calculate lateness
        expected_delivery_time = order["time"] + ORDER_DEADLINE
        lateness = max(0, self.current_time - expected_delivery_time)
        
        # Remove from vehicle cargo
        vehicle["cargo"].remove(order_id)
        
        # Mark order as completed
        order["status"] = "delivered"
        order["delivery_time"] = self.current_time
        order["lateness"] = lateness
        
        self.completed_orders.append(order)
        
        # Check if order failed (too late)
        if lateness > MAX_LATENESS:
            self.failed_orders.append(order)
            return {
                "message": f"Order {order_id} delivered but {lateness} minutes late (max allowed: {MAX_LATENESS})",
                "warning": "Order failed due to lateness",
                "state": self.get_state()
            }
        
        return {
            "message": f"Order {order_id} delivered successfully",
            "lateness": lateness,
            "state": self.get_state()
        }
    
    def _check_new_orders(self) -> List[Dict]:
        """Check if any new orders have arrived at current time."""
        new_orders = []
        for order in self.orders:
            if order["status"] == "pending" and order["time"] == self.current_time:
                new_orders.append(order)
        return new_orders
    
    def _check_deadlines(self):
        """Check if any active orders have exceeded their deadline."""
        for order in self.orders:
            if order["status"] == "active":
                deadline = order["time"] + ORDER_DEADLINE + MAX_LATENESS
                if self.current_time > deadline:
                    # Order has failed
                    order["status"] = "failed"
                    order["failure_reason"] = "exceeded deadline"
                    self.failed_orders.append(order)
                    # Remove from vehicle cargo if present
                    for vehicle in self.vehicles:
                        if order["order_id"] in vehicle["cargo"]:
                            vehicle["cargo"].remove(order["order_id"])
    
    def check_game_complete(self) -> bool:
        """Check if game is complete (all rounds finished or all orders processed)."""
        if self.current_time >= TOTAL_TIME:
            self.game_complete = True
            return True
        
        # Check if all orders are completed or failed
        all_processed = all(
            o["status"] in ["delivered", "failed"] for o in self.orders
        )
        if all_processed:
            self.game_complete = True
            return True
        
        return False
    
    def get_summary(self) -> Dict:
        """Get final game summary."""
        total_lateness = sum(o.get("lateness", 0) for o in self.completed_orders)
        max_lateness = max(
            (o.get("lateness", 0) for o in self.completed_orders),
            default=0
        )
        
        return {
            "total_distance": self.total_distance,
            "total_lateness": total_lateness,
            "max_lateness": max_lateness,
            "orders_completed": len(self.completed_orders),
            "orders_failed": len(self.failed_orders),
            "total_orders": len(self.orders),
            "final_time": self.current_time
        }


def main():
    """Main game loop."""
    if len(sys.argv) < 2:
        sys.stderr.write("Usage: order_instructions.py <seed>\n")
        sys.exit(1)
    
    try:
        seed = int(sys.argv[1])
    except ValueError:
        sys.stderr.write(f"Invalid seed: {sys.argv[1]}\n")
        sys.exit(1)
    
    game = GameState(seed)
    
    # Send initial state
    initial_state = game.get_state()
    print(json.dumps({"message": "Game started", "state": initial_state}))
    sys.stdout.flush()
    
    # Command loop
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        
        try:
            parts = line.split()
            if not parts:
                continue
            
            command = parts[0].upper()
            result = None
            
            if command == "STATUS":
                result = {"state": game.get_state()}
            
            elif command == "MOVE":
                if len(parts) != 4:
                    result = {"error": "MOVE requires: MOVE <vehicle_id> <x> <y>"}
                else:
                    vehicle_id = int(parts[1])
                    target_x = int(parts[2])
                    target_y = int(parts[3])
                    result = game.move_vehicle(vehicle_id, target_x, target_y)
            
            elif command == "ADVANCE_TIME":
                result = game.advance_time()
            
            elif command == "DISPATCH":
                if len(parts) != 3:
                    result = {"error": "DISPATCH requires: DISPATCH <vehicle_id> <order_id>"}
                else:
                    vehicle_id = int(parts[1])
                    order_id = int(parts[2])
                    result = game.dispatch_order(vehicle_id, order_id)
            
            elif command == "DELIVER":
                if len(parts) != 3:
                    result = {"error": "DELIVER requires: DELIVER <vehicle_id> <order_id>"}
                else:
                    vehicle_id = int(parts[1])
                    order_id = int(parts[2])
                    result = game.deliver_order(vehicle_id, order_id)
            
            else:
                result = {"error": f"Unknown command: {command}"}
            
            # Send response
            if result:
                print(json.dumps(result))
                sys.stdout.flush()
            
            # Check if game is complete
            if game.check_game_complete():
                summary = game.get_summary()
                print(json.dumps({
                    "message": "Game complete",
                    "summary": summary,
                    "state": game.get_state()
                }))
                sys.stdout.flush()
                break
        
        except (ValueError, IndexError) as e:
            error_result = {"error": f"Invalid command format: {e}"}
            print(json.dumps(error_result))
            sys.stdout.flush()
        except Exception as e:
            error_result = {"error": f"Error processing command: {e}"}
            print(json.dumps(error_result))
            sys.stdout.flush()


if __name__ == "__main__":
    main()

