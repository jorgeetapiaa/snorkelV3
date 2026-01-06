import os
import sys
import json
import subprocess
import importlib.util
import pytest

# ==========================================
# Configuration
# ==========================================

AGENT_PATH = "/app/output/vehicle_agent.py"
MAIN_SCRIPT_PATH = "/app/output/vehicle_main.py"
GAME_LOG_PATH = "/app/output/game_log.json"
SUMMARY_PATH = "/app/output/summary.json"
INSTRUCTIONS_PATH = "/app/order_instructions.py"

# Constraints
MAX_AGENT_FILE_SIZE_KB = 50
MAX_MAIN_FILE_SIZE_KB = 15
MAX_LATENESS = 5
ORDER_DEADLINE = 30
GRID_SIZE = 25
NUM_VEHICLES = 3
VEHICLE_CAPACITY = 3
NUM_ROUNDS = 1
ROUND_DURATION = 50
TOTAL_TIME = NUM_ROUNDS * ROUND_DURATION

# Allowed imports for agent
ALLOWED_IMPORTS = {
    "json",
    "subprocess",
    "sys",
    "math",
    "collections",
    "itertools",
    "time",
    "__future__",
}

# ==========================================
# Static Constraints Tests
# ==========================================

def test_agent_file_exists():
    """Verify agent file exists."""
    if not os.path.exists(AGENT_PATH):
        pytest.fail(f"Agent file missing: {AGENT_PATH}")


def test_main_script_exists():
    """Verify main script file exists."""
    if not os.path.exists(MAIN_SCRIPT_PATH):
        pytest.fail(f"Main script file missing: {MAIN_SCRIPT_PATH}")


def test_file_sizes():
    """Verify file sizes are within limits."""
    agent_size_kb = os.path.getsize(AGENT_PATH) / 1024.0
    main_size_kb = os.path.getsize(MAIN_SCRIPT_PATH) / 1024.0
    
    if agent_size_kb > MAX_AGENT_FILE_SIZE_KB:
        pytest.fail(f"Agent file size {agent_size_kb:.2f}KB exceeds {MAX_AGENT_FILE_SIZE_KB}KB limit")
    
    if main_size_kb > MAX_MAIN_FILE_SIZE_KB:
        pytest.fail(f"Main script file size {main_size_kb:.2f}KB exceeds {MAX_MAIN_FILE_SIZE_KB}KB limit")


def test_agent_syntax():
    """Verify agent file has valid Python syntax."""
    with open(AGENT_PATH, "r") as f:
        source = f.read()
    
    try:
        compile(source, AGENT_PATH, "exec")
    except SyntaxError as e:
        pytest.fail(f"Agent file has syntax error: {e}")


def test_main_script_syntax():
    """Verify main script has valid Python syntax."""
    with open(MAIN_SCRIPT_PATH, "r") as f:
        source = f.read()
    
    try:
        compile(source, MAIN_SCRIPT_PATH, "exec")
    except SyntaxError as e:
        pytest.fail(f"Main script has syntax error: {e}")


def test_agent_imports():
    """Verify agent only uses allowed imports."""
    import ast
    
    with open(AGENT_PATH, "r") as f:
        source = f.read()
    
    try:
        tree = ast.parse(source)
    except SyntaxError as e:
        pytest.fail(f"Agent file has syntax error: {e}")
    
    class ImportVisitor(ast.NodeVisitor):
        def visit_Import(self, node):
            for alias in node.names:
                root = alias.name.split(".")[0]
                if root not in ALLOWED_IMPORTS:
                    pytest.fail(f"Forbidden import in agent: {alias.name}")
            self.generic_visit(node)
        
        def visit_ImportFrom(self, node):
            if node.module:
                root = node.module.split(".")[0]
                if root not in ALLOWED_IMPORTS:
                    pytest.fail(f"Forbidden import in agent: {node.module}")
            self.generic_visit(node)
    
    ImportVisitor().visit(tree)


def test_main_script_imports():
    """Verify main script only uses allowed imports."""
    import ast
    
    with open(MAIN_SCRIPT_PATH, "r") as f:
        source = f.read()
    
    try:
        tree = ast.parse(source)
    except SyntaxError as e:
        pytest.fail(f"Main script has syntax error: {e}")
    
    # Allowed local imports (required by instructions)
    ALLOWED_LOCAL_IMPORTS = {"vehicle_agent"}
    
    class ImportVisitor(ast.NodeVisitor):
        def visit_Import(self, node):
            for alias in node.names:
                root = alias.name.split(".")[0]
                if root not in ALLOWED_IMPORTS:
                    pytest.fail(f"Forbidden import in main script: {alias.name}")
            self.generic_visit(node)
        
        def visit_ImportFrom(self, node):
            if node.module:
                root = node.module.split(".")[0]
                # Allow imports from ALLOWED_IMPORTS or local modules
                if root not in ALLOWED_IMPORTS and root not in ALLOWED_LOCAL_IMPORTS:
                    pytest.fail(f"Forbidden import in main script: {node.module}")
            self.generic_visit(node)
    
    ImportVisitor().visit(tree)


def test_agent_class_exists():
    """Verify agent class exists and has required method."""
    spec = importlib.util.spec_from_file_location("vehicle_agent", AGENT_PATH)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["vehicle_agent"] = mod
    
    try:
        spec.loader.exec_module(mod)
    except Exception as e:
        pytest.fail(f"Agent import failed: {e}")
    
    if not hasattr(mod, "VehicleAgent"):
        pytest.fail("Agent module does not define class VehicleAgent")
    
    agent_class = getattr(mod, "VehicleAgent")
    
    if not hasattr(agent_class, "run_game"):
        pytest.fail("VehicleAgent does not define run_game method")


# ==========================================
# Execution Tests
# ==========================================

def test_main_script_execution():
    """Verify main script runs and produces output JSON files."""
    # Remove existing output if present
    if os.path.exists(GAME_LOG_PATH):
        os.remove(GAME_LOG_PATH)
    if os.path.exists(SUMMARY_PATH):
        os.remove(SUMMARY_PATH)
    
    try:
        result = subprocess.run(
            [sys.executable, MAIN_SCRIPT_PATH],
            capture_output=True,
            text=True,
            timeout=300
        )
        
        if result.returncode != 0:
            pytest.fail(f"Main script failed with return code {result.returncode}\nSTDOUT: {result.stdout}\nSTDERR: {result.stderr}")
        
        if not os.path.exists(GAME_LOG_PATH):
            pytest.fail(f"Game log JSON file not created: {GAME_LOG_PATH}")
        
        if not os.path.exists(SUMMARY_PATH):
            pytest.fail(f"Summary JSON file not created: {SUMMARY_PATH}")
            
    except subprocess.TimeoutExpired:
        pytest.fail("Main script execution timed out")
    except Exception as e:
        pytest.fail(f"Error running main script: {e}")


def test_game_log_format():
    """Verify game_log.json has correct format."""
    if not os.path.exists(GAME_LOG_PATH):
        pytest.fail(f"Game log JSON file does not exist: {GAME_LOG_PATH}")
    
    try:
        with open(GAME_LOG_PATH, "r") as f:
            data = json.load(f)
    except json.JSONDecodeError as e:
        pytest.fail(f"Game log JSON is invalid: {e}")
    except Exception as e:
        pytest.fail(f"Error reading game log JSON file: {e}")
    
    # Check top-level structure
    if not isinstance(data, dict):
        pytest.fail("Game log JSON root must be a dictionary")
    
    # Check for seed
    if "seed" not in data:
        pytest.fail("Game log must contain 'seed' key")
    
    if not isinstance(data["seed"], int):
        pytest.fail("Game log 'seed' must be an integer")


def test_summary_format():
    """Verify summary.json has correct format and required fields."""
    if not os.path.exists(SUMMARY_PATH):
        pytest.fail(f"Summary JSON file does not exist: {SUMMARY_PATH}")
    
    try:
        with open(SUMMARY_PATH, "r") as f:
            data = json.load(f)
    except json.JSONDecodeError as e:
        pytest.fail(f"Summary JSON is invalid: {e}")
    except Exception as e:
        pytest.fail(f"Error reading summary JSON file: {e}")
    
    # Check top-level structure
    if not isinstance(data, dict):
        pytest.fail("Summary JSON root must be a dictionary")
    
    # Required fields
    required_fields = [
        "total_distance",
        "total_lateness",
        "max_lateness",
        "orders_completed",
        "orders_failed"
    ]
    
    for field in required_fields:
        if field not in data:
            pytest.fail(f"Summary must contain '{field}' key")
    
    # Validate field types
    if not isinstance(data["total_distance"], (int, float)):
        pytest.fail("total_distance must be a number")
    
    if not isinstance(data["total_lateness"], (int, float)):
        pytest.fail("total_lateness must be a number")
    
    if not isinstance(data["max_lateness"], (int, float)):
        pytest.fail("max_lateness must be a number")
    
    if not isinstance(data["orders_completed"], int):
        pytest.fail("orders_completed must be an integer")
    
    if not isinstance(data["orders_failed"], int):
        pytest.fail("orders_failed must be an integer")
    
    # Validate non-negative values
    if data["total_distance"] < 0:
        pytest.fail("total_distance must be non-negative")
    
    if data["total_lateness"] < 0:
        pytest.fail("total_lateness must be non-negative")
    
    if data["max_lateness"] < 0:
        pytest.fail("max_lateness must be non-negative")
    
    if data["orders_completed"] < 0:
        pytest.fail("orders_completed must be non-negative")
    
    if data["orders_failed"] < 0:
        pytest.fail("orders_failed must be non-negative")


def test_no_excessive_lateness():
    """Verify no order is more than 5 minutes late."""
    if not os.path.exists(SUMMARY_PATH):
        pytest.fail(f"Summary JSON file does not exist: {SUMMARY_PATH}")
    
    with open(SUMMARY_PATH, "r") as f:
        data = json.load(f)
    
    max_lateness = data.get("max_lateness", 0)
    
    if max_lateness > MAX_LATENESS:
        pytest.fail(f"Maximum lateness {max_lateness} exceeds allowed limit of {MAX_LATENESS} minutes")


def test_orders_delivered():
    """Verify all orders were delivered (or failed within tolerance)."""
    if not os.path.exists(SUMMARY_PATH):
        pytest.fail(f"Summary JSON file does not exist: {SUMMARY_PATH}")
    
    with open(SUMMARY_PATH, "r") as f:
        data = json.load(f)
    
    orders_completed = data.get("orders_completed", 0)
    orders_failed = data.get("orders_failed", 0)
    total_orders = orders_completed + orders_failed
    
    # We expect at least some orders to be completed
    # The exact number depends on the seed, but we should have processed orders
    if orders_completed == 0 and orders_failed == 0:
        pytest.fail("No orders were processed (both completed and failed are 0)")
    
    # Ideally, all orders should be completed, but we allow some failures
    # as long as they're not excessive
    if orders_failed > total_orders * 0.5:
        pytest.fail(f"Too many orders failed: {orders_failed} out of {total_orders}")


def test_reasonable_distance():
    """Verify total distance is reasonable (not pathologically inefficient)."""
    if not os.path.exists(SUMMARY_PATH):
        pytest.fail(f"Summary JSON file does not exist: {SUMMARY_PATH}")
    
    with open(SUMMARY_PATH, "r") as f:
        data = json.load(f)
    
    total_distance = data.get("total_distance", 0)
    
    # Reasonable upper bound: assume worst case, each order requires
    # going from base to delivery and back, with some overhead
    # For a 25x25 grid, max Manhattan distance is 48 (0,0 to 24,24)
    # With multiple orders and vehicles, we expect some efficiency
    # Set a generous upper bound: 1000 per order seems reasonable
    # (allowing for multiple trips, inefficiencies, etc.)
    
    # This is a sanity check - if distance is extremely high, something is wrong
    if total_distance > 50000:  # Very generous upper bound
        pytest.fail(f"Total distance {total_distance} seems unreasonably high (possible infinite loop or inefficiency)")


def test_game_completion():
    """Verify game completed successfully."""
    if not os.path.exists(SUMMARY_PATH):
        pytest.fail(f"Summary JSON file does not exist: {SUMMARY_PATH}")
    
    with open(SUMMARY_PATH, "r") as f:
        data = json.load(f)
    
    # Game should have processed orders
    orders_completed = data.get("orders_completed", 0)
    orders_failed = data.get("orders_failed", 0)
    
    if orders_completed == 0 and orders_failed == 0:
        pytest.fail("Game did not process any orders")


# ==========================================
# Integration Tests
# ==========================================

def test_agent_can_run_game():
    """Verify agent can successfully run a game."""
    spec = importlib.util.spec_from_file_location("vehicle_agent", AGENT_PATH)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["vehicle_agent"] = mod
    spec.loader.exec_module(mod)
    
    agent_class = getattr(mod, "VehicleAgent")
    agent = agent_class()
    
    # Try to run a game with seed 0
    try:
        result = agent.run_game(INSTRUCTIONS_PATH, 0)
        
        # Result should be a dictionary
        if not isinstance(result, dict):
            pytest.fail("run_game should return a dictionary")
        
    except Exception as e:
        pytest.fail(f"Agent failed to run game: {e}")


def test_performance_summary():
    """Print performance statistics from summary.json."""
    if not os.path.exists(SUMMARY_PATH):
        return  # Skip if summary doesn't exist
    
    with open(SUMMARY_PATH, "r") as f:
        data = json.load(f)
    
    print("\n" + "="*60)
    print("Vehicle Delivery Performance Summary")
    print("="*60)
    print(f"\nTotal Distance Traveled: {data.get('total_distance', 0)}")
    print(f"Total Lateness: {data.get('total_lateness', 0)} minutes")
    print(f"Maximum Lateness: {data.get('max_lateness', 0)} minutes")
    print(f"Orders Completed: {data.get('orders_completed', 0)}")
    print(f"Orders Failed: {data.get('orders_failed', 0)}")
    
    total_orders = data.get('orders_completed', 0) + data.get('orders_failed', 0)
    if total_orders > 0:
        success_rate = (data.get('orders_completed', 0) / total_orders) * 100
        print(f"Success Rate: {success_rate:.2f}%")
    
    print("="*60)


def test_round_by_round_summary():
    """Print detailed round-by-round statistics from game_log.json."""
    if not os.path.exists(GAME_LOG_PATH):
        return  # Skip if game log doesn't exist
    
    with open(GAME_LOG_PATH, "r") as f:
        data = json.load(f)
    
    rounds = data.get("rounds", [])
    if not rounds:
        return
    
    print("\n" + "="*60)
    print("Round-by-Round Summary")
    print("="*60)
    
    for round_data in rounds:
        round_num = round_data.get("round", 0)
        start_time = round_data.get("start_time", 0)
        end_time = round_data.get("end_time", 0)
        orders = round_data.get("orders", [])
        actions = round_data.get("actions", [])
        
        dispatch_count = sum(1 for a in actions if a.get("action") == "DISPATCH")
        deliver_count = sum(1 for a in actions if a.get("action") == "DELIVER")
        new_orders_count = sum(1 for a in actions if a.get("action") == "NEW_ORDERS")
        
        print(f"\nRound {round_num} (Time {start_time}-{end_time}):")
        print(f"  Orders Arrived: {len(orders)}")
        print(f"  Actions: {len(actions)} total")
        print(f"    - Dispatches: {dispatch_count}")
        print(f"    - Deliveries: {deliver_count}")
        print(f"    - New Order Events: {new_orders_count}")
    
    print("="*60)


def test_minute_by_minute_summary():
    """Print detailed minute-by-minute timeline from game_log.json with grid visualization."""
    if not os.path.exists(GAME_LOG_PATH):
        return  # Skip if game log doesn't exist
    
    with open(GAME_LOG_PATH, "r") as f:
        data = json.load(f)
    
    timeline = data.get("timeline", [])
    if not timeline:
        return
    
    # Get all orders from rounds and final state to track order details
    all_orders_dict = {}
    rounds = data.get("rounds", [])
    for round_data in rounds:
        for order in round_data.get("orders", []):
            order_id = order.get("order_id")
            if order_id is not None:
                all_orders_dict[order_id] = order
    
    # Also check final_state for orders
    final_state = data.get("final_state", {})
    if final_state:
        for order_list in [final_state.get("pending_orders", []), 
                          final_state.get("active_orders", []),
                          final_state.get("completed_orders", []),
                          final_state.get("failed_orders", [])]:
            for order in order_list:
                order_id = order.get("order_id")
                if order_id is not None:
                    all_orders_dict[order_id] = order
    
    # Track order status changes from actions
    actions = data.get("actions", [])
    order_status_at_time = {}  # {minute: {order_id: status}}
    
    # Initialize all orders as pending at their arrival time
    for order_id, order in all_orders_dict.items():
        order_time = order.get("time", 0)
        if order_time not in order_status_at_time:
            order_status_at_time[order_time] = {}
        order_status_at_time[order_time][order_id] = "pending"
    
    # Process actions to track status changes
    for action in actions:
        action_time = action.get("time", 0)
        action_type = action.get("action", "")
        order_id = action.get("order_id")
        
        if action_type == "DISPATCH" and order_id is not None:
            # Order becomes active when dispatched
            if action_time not in order_status_at_time:
                order_status_at_time[action_time] = {}
            order_status_at_time[action_time][order_id] = "active"
        elif action_type == "DELIVER" and order_id is not None:
            # Order becomes delivered
            if action_time not in order_status_at_time:
                order_status_at_time[action_time] = {}
            order_status_at_time[action_time][order_id] = "delivered"
    
    print("\n" + "="*60)
    print("Minute-by-Minute Timeline (Minutes 0-35)")
    print("="*60)
    
    # Show minutes 0-35 (36 total)
    display_timeline = [e for e in timeline if e.get("time", 0) <= 35]
    
    # Get move commands from actions for each minute
    move_commands_by_minute = {}  # {minute: [list of move commands]}
    for action in actions:
        action_time = action.get("time", 0)
        action_type = action.get("action", "")
        if action_type == "MOVE":
            move_cmd = action.get("move_command", f"MOVE {action.get('vehicle_id', '?')} {action.get('target_x', '?')} {action.get('target_y', '?')}")
            if action_time not in move_commands_by_minute:
                move_commands_by_minute[action_time] = []
            move_commands_by_minute[action_time].append(move_cmd)
    
    # Track current order statuses as we progress through time
    current_order_status = {}
    
    for entry in display_timeline:
        minute = entry.get("time", 0)
        round_num = entry.get("round", 0)
        vehicles = entry.get("vehicles", [])
        pending_count = entry.get("pending_orders", 0)
        active_count = entry.get("active_orders", 0)
        completed_count = entry.get("completed_orders", 0)
        failed_count = entry.get("failed_orders", 0)
        distance = entry.get("total_distance", 0)
        
        # Update order statuses for this minute
        if minute in order_status_at_time:
            current_order_status.update(order_status_at_time[minute])
        
        # Get current orders (pending + active) for this minute
        current_orders = []
        for order_id, order in all_orders_dict.items():
            order_time = order.get("time", 0)
            status = current_order_status.get(order_id, "pending")
            
            # Order is pending or active if it has arrived and not been delivered/failed
            if order_time <= minute and status in ["pending", "active"]:
                current_orders.append((order_id, order, status))
        
        # Sort orders by order_id for consistent numbering
        current_orders.sort(key=lambda x: x[0])
        
        print(f"\nMinute {minute} (Round {round_num}):")
        
        # Create grid (25x25)
        grid = [["." for _ in range(GRID_SIZE)] for _ in range(GRID_SIZE)]
        
        # Mark vehicle positions (C1, C2, C3)
        vehicle_positions = {}
        for v in vehicles:
            v_id = v.get("id", 0)
            pos = v.get("pos", [0, 0])
            if isinstance(pos, list) and len(pos) >= 2:
                x, y = int(pos[0]), int(pos[1])
                if 0 <= x < GRID_SIZE and 0 <= y < GRID_SIZE:
                    vehicle_positions[(x, y)] = v_id
                    grid[y][x] = f"C{v_id + 1}"
        
        # Mark order positions (X1, X2, X3...)
        order_positions = {}
        for idx, (order_id, order, status) in enumerate(current_orders, 1):
            address = order.get("address", [0, 0])
            if isinstance(address, list) and len(address) >= 2:
                x, y = int(address[0]), int(address[1])
                if 0 <= x < GRID_SIZE and 0 <= y < GRID_SIZE:
                    order_positions[order_id] = (x, y, idx)
                    # If no vehicle at this position, mark with order number
                    if (x, y) not in vehicle_positions:
                        grid[y][x] = f"X{idx}"
        
        # Print grid (y-axis: bottom is y=0, top is y=24) - (0,0) at bottom-left
        print("  Grid (25x25) - (0,0) at bottom-left:")
        # Header row with x coordinates
        header = "    "
        for x in range(GRID_SIZE):
            header += f"{x%10}"
        print(header)
        # Grid rows - print from top (y=24) to bottom (y=0) so (0,0) appears at bottom-left
        for y in range(GRID_SIZE - 1, -1, -1):  # Reverse: 24 down to 0
            row_str = f"{y:2d} "
            for x in range(GRID_SIZE):
                cell = grid[y][x]
                # Pad single character cells for alignment
                if len(cell) == 1:
                    row_str += cell
                else:
                    row_str += cell
            print(row_str)
        
        # Print move commands executed at this minute (from previous minute's actions)
        # Move commands at minute N are shown below the grid for minute N
        prev_minute = minute - 1 if minute > 0 else None
        if prev_minute is not None and prev_minute in move_commands_by_minute:
            print(f"\n  Move Commands (executed at minute {prev_minute}, shown in minute {minute} grid):")
            for move_cmd in move_commands_by_minute[prev_minute]:
                print(f"    {move_cmd}")
        elif minute == 0:
            print(f"\n  Move Commands: (Initial state - no moves yet)")
        else:
            print(f"\n  Move Commands: (No moves at minute {prev_minute})")
        
        # Print order details below grid
        print(f"\n  Order Details:")
        for order_id, order, status in current_orders:
            order_time = order.get("time", 0)
            address = order.get("address", [0, 0])
            
            # Calculate time since order was placed
            time_since_placed = minute - order_time
            
            # Calculate deadline (30 minutes after order time)
            deadline = order_time + ORDER_DEADLINE
            
            # Calculate time until deadline closes
            time_until_deadline = deadline - minute
            
            # Find order number (X1, X2, etc.)
            order_num = order_positions.get(order_id, (0, 0, 0))[2]
            
            status_str = f" ({status})" if status != "pending" else ""
            print(f"    X{order_num} (Order {order_id}){status_str}: Placed {time_since_placed} min ago, Deadline closes in {time_until_deadline} min (at minute {deadline})")
        
        print(f"\n  Summary:")
        print(f"    Pending Orders: {pending_count}")
        print(f"    Active Orders: {active_count}")
        print(f"    Completed Orders: {completed_count}")
        print(f"    Failed Orders: {failed_count}")
        print(f"    Total Distance: {distance}")
    
    # Check if we have all 36 minutes (0-35)
    displayed_minutes = sorted([e.get("time", 0) for e in display_timeline])
    expected_minutes = list(range(36))  # 0-35
    missing_minutes = set(expected_minutes) - set(displayed_minutes)
    if missing_minutes:
        print(f"\nWarning: Missing minutes in timeline: {sorted(missing_minutes)}")
    
    print("="*60)
    
    # Print summary statistics
    if timeline:
        final_entry = timeline[-1]
        print(f"\nFinal State (Minute {final_entry.get('time', 0)}):")
        print(f"  Total Distance: {final_entry.get('total_distance', 0)}")
        print(f"  Completed Orders: {final_entry.get('completed_orders', 0)}")
        print(f"  Failed Orders: {final_entry.get('failed_orders', 0)}")
        print("="*60)

