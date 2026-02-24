# Vehicle Delivery: Fleet Management and Route Optimization

## Objective

Build a Python agent that manages a fleet of 3 delivery vehicles to fulfill orders across 6 rounds. Your agent must optimize routes, assign vehicles to orders, track timing constraints, and write decision logs and performance metrics to JSON files while ensuring all orders are delivered on time.

## Solution Requirements

### File Location and Structure

Your implementation must consist of two files:

1. **`/app/output/vehicle_agent.py`**: Define a class named `VehicleAgent` with the following method:
   ```python
   def run_game(self, instructions_path: str, seed: int) -> dict
   ```

2. **`/app/output/vehicle_main.py`**: A main script that runs the game and writes results to JSON files.

### Method Specification

The `run_game` method accepts two parameters:

- **`instructions_path`**: Path to the order instructions program executable (will be `/app/order_instructions.py`)
- **`seed`**: Integer seed for reproducible order generation

The method must:
- Spawn the order instructions program as a subprocess with the seed as a command-line argument
- Communicate via stdin/stdout using the JSON protocol (see below)
- Manage 3 vehicles (IDs: 0, 1, 2) on a 25x25 grid
- Track vehicle positions, cargo, and active orders
- Issue MOVE, DISPATCH, and DELIVER commands
- Return a dictionary with game results

### Terminal Communication Protocol

The agent communicates with the order instructions program via stdin/stdout using JSON:

**Agent → Order Instructions:**
- `MOVE <vehicle_id> <x> <y>` - Move vehicle one step toward target coordinates
- `DISPATCH <vehicle_id> <order_id>` - Assign order to vehicle (vehicle must be at base)
- `DELIVER <vehicle_id> <order_id>` - Deliver order (vehicle must be at order address)
- `STATUS` - Request current game state

**Order Instructions → Agent:**
- JSON responses containing:
  - `state`: Current game state with vehicles, orders, time
  - `message`: Status message
  - `new_orders`: List of newly arrived orders (when applicable)
  - `summary`: Final game summary (when game completes)
  - `error`: Error message (if command failed)

### Main Script Requirements

The main script (`vehicle_main.py`) must:
- Run the game with a seed (default: 0)
- Import and use the `VehicleAgent` class
- Collect all decisions and game state throughout the game
- Write output to `/app/output/game_log.json` with the following JSON structure:
```json
{
  "seed": 0,
  "rounds": [
    {
      "round": 1,
      "orders": [...],
      "actions": [...],
      "vehicle_states": [...]
    },
    ...
  ],
  "final_state": {...}
}
```

- Write performance metrics to `/app/output/summary.json`:
```json
{
  "total_distance": 450,
  "total_lateness": 0,
  "max_lateness": 0,
  "orders_completed": 12,
  "orders_failed": 0
}
```

## Game Configuration

### Grid and Base
- **Grid dimensions**: 25 rows × 25 columns (coordinates 0-24)
- **Base location**: (0, 0) - headquarters where vehicles pick up orders
- **Movement**: Each cell movement takes 1 game minute (Manhattan distance)

### Vehicles
- **Number of vehicles**: 3 (IDs: 0, 1, 2)
- **Initial position**: All vehicles start at base (0, 0)
- **Capacity**: Each vehicle can carry up to 3 items simultaneously
- **Movement**: Vehicles move one cell at a time toward a target coordinate

### Rounds and Orders
- **Number of rounds**: 1
- **Round duration**: 50 game minutes (30 required + 20 extra buffer)
- **Order schedule**:
  - **Round 1**: 3 orders arrive at the start (at minute 0)
- **Order structure**: Each order has:
  - `order_id`: Unique identifier
  - `time`: Game minute when order arrives
  - `address`: Delivery coordinates (x, y)
  - `item`: Item identifier string
  - `status`: "pending", "active", "delivered", or "failed"

### Order Delivery Rules
- **Pickup**: Orders must be picked up at the base (0, 0) using DISPATCH command
- **Delivery**: Orders must be delivered at the order's address using DELIVER command
- **Deadline**: Orders must be delivered within 30 game minutes of their arrival time
- **Failure condition**: Orders that are more than 5 minutes late are considered failed
- **Expected delivery**: Orders should be delivered by `order_time + 30` game minutes

## Performance Benchmarks

Your agent will be tested with various seeds. To successfully pass evaluation, you must meet the following criteria:

### Delivery Requirements
- **All orders delivered**: All orders must be delivered (status "delivered")
- **No excessive lateness**: No order may be more than 5 minutes late
- **On-time delivery**: Orders should be delivered within 30 minutes of arrival

### Optimization Goals
- **Minimize total distance**: Reduce total travel distance across all vehicles
- **Efficient routing**: Optimize vehicle assignments and routes
- **Concurrent order handling**: Manage multiple orders across rounds efficiently

### Output Requirements
- `/app/output/game_log.json` must be created with valid JSON
- `/app/output/summary.json` must be created with valid JSON
- All required fields must be present in summary.json
- Game must complete successfully (all rounds finished or all orders processed)

## Implementation Constraints

### Code Restrictions
- **Allowed imports**: You may use the following modules:
  - `json`
  - `subprocess`
  - `sys`
  - `math`
  - `collections`
  - `itertools`
  - `time`
  - `__future__`
- **Required operations**:
  - File I/O is allowed for writing output JSON files
  - Subprocess communication is required for order instructions interaction
- **Prohibited operations**:
  - Any imports beyond the allowed list
  - Print statements (except for debugging, which should be removed)
  - Reading files other than what's necessary for the task
  - Dynamic code execution: `eval`, `exec`, `compile`, `__import__`
  - Accessing forbidden builtins through the `builtins` or `__builtins__` modules

### File Size Limits
- Maximum agent file size: **50 KB**
- Maximum main script file size: **15 KB**

## Command Protocol Details

### MOVE Command
```
MOVE <vehicle_id> <x> <y>
```
- Moves the specified vehicle one step closer to the target coordinates (x, y)
- Uses Manhattan distance (moves horizontally or vertically, whichever is closer)
- Advances game time by 1 minute
- Returns updated game state

### DISPATCH Command
```
DISPATCH <vehicle_id> <order_id>
```
- Assigns an order to a vehicle
- Vehicle must be at base (0, 0)
- Order must be in "pending" status and have arrived (current_time >= order_time)
- Vehicle must have capacity (fewer than 3 items)
- Changes order status to "active" and adds to vehicle cargo

### DELIVER Command
```
DELIVER <vehicle_id> <order_id>
```
- Delivers an order to its destination
- Vehicle must have the order in its cargo
- Vehicle must be at the order's delivery address
- Calculates lateness and marks order as "delivered"
- Removes order from vehicle cargo

### STATUS Command
```
STATUS
```
- Returns current game state without advancing time
- Useful for checking state between actions

## Recommended Approach

To meet the performance targets, consider implementing:

1. **Route Planning**: Calculate optimal routes considering multiple orders, vehicle positions, and timing constraints.

2. **Vehicle Assignment**: Assign orders to vehicles based on:
   - Proximity to order pickup/delivery locations
   - Current vehicle cargo capacity
   - Estimated delivery times

3. **Time Management**: Track order deadlines and prioritize urgent orders to avoid lateness.

4. **Concurrent Order Handling**: Plan routes that allow vehicles to pick up multiple orders and deliver them efficiently.

5. **Subprocess Management**: Properly handle stdin/stdout JSON communication with the order instructions program, parsing responses and handling errors.

6. **State Tracking**: Maintain internal representation of game state to make informed decisions about vehicle movements and order assignments.

This approach allows you to optimize vehicle utilization while ensuring all orders are delivered on time.

