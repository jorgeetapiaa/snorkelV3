Your task is to write a Python agent that optimizes paper delivery routes.

Save your solution as `/app/output/paper_route_agent.py`. This file should define a `PaperRouteAgent` class containing an `optimize_routes(city_blocks, depots, dropboxes, density_horiz, density_vert)` method.

The method receives the following arguments:
 - `city_blocks`: A tuple `(width, height)` representing the dimensions of the city grid
 - `depots`: A list of tuples `(x, y)` representing depot coordinates
 - `dropboxes`: A list of tuples `(x, y)`, representing dropbox coordinates 
 - `density_horiz`: A list of lists with dimensions `(height + 1) × width`, where each entry is the number of papers to deliver along that horizontal block
 - `density_vert`: A list of lists with dimensions `height × (width + 1)`, where each entry is the number of papers to deliver along that vertical block

Your method must return a list of routes, where each route is a tuple of the form `(vehicle_type, start_location, start_time, route)`. `start_time` is an integer minute of the day. 
 - `vehicle_type` is a string, one of `'bike'`, `'car'`, or `'truck'`, indicating which vehicle executes the route.
 - `start_location` is a tuple `(x, y)` giving the vehicle’s initial (and final) grid coordinate. This must be a valid start for the vehicle type: for Trucks it must be one of the `depots`; for Cars both `x` and `y` must be multiples of 10; for Bikes both `x` and `y` must be multiples of 5.
 - `start_time` is a non-negative integer minute of the day at which the vehicle begins executing the actions in `route`; after completing all actions, the vehicle must have returned to `start_location`.
 - `route` is a sequence of atomic actions; valid tuples within `route` include:
   - `((x, y), 'drive')` - Move one unit from the prior coordinate to the specified coordinate.
   - `((x, y), 'deliver')` - Deliver papers while moving one unit, along the edge between from prior coordinate to the specified coordinate. 
   - `((x, y), 'pickup', n)` - Pick up n papers from a dropbox, where n is a positive multiple of 50. Only Cars and Bikes may pickup from Dropboxes. This action is only valid when already at position (x, y), and uses one minute per such action.
   - `((x, y), 'dropoff', n)` - Drop off n papers at a dropbox, where n is a positive multiple of 500. This action is only valid when already at position (x, y), and uses one minute per such action. 

Available vehicles include:
 - Bikes: Carry capacity of 100 papers, base travel time of 3 minutes per block, cost of $10/hour, and bikes incur no additional time cost for making a delivery.
 - Cars: Carry capacity of 500 papers, base travel time of 1 minute per block, cost of $20/hour, delivery takes an additional 1 minute per 5 units of paper density, rounded up, in addition to the base travel time.
 - Trucks: Carry capacity of 10,000 papers, base travel time of 1 minute per block, cost of $50/hour, and do not complete any pickups or deliveries, only using the drive and dropoff actions. 

Cars and bikes always start with zero papers and can only obtain papers via pickup from dropboxes; trucks always start full at depots and can only move papers from depots to dropboxes via dropoff. For each dropbox, the total amount dropped off by trucks across all routes must be at least as large as the total amount picked up there by cars and bikes.

 All trucks begin at depots, cars may begin at any locations where both coordinates are multiples of 10, and bikes are available at any locations where both coordinates are multiples of 5. Each type of vehicle is available in infinite supply at each location, and depots have unlimited numbers of papers, while dropboxes have unlimited capacity.

Game mechanics:
 - Vehicles can start at any non-negative integer time specified as their `start_time`.
 - All routes must start at a valid start location for each vehicle type and end at the same location.
 - Papers become available at all depots at timestamp 0, while all papers not delivered within 180 minutes incur a late penalty of $1 each.
 - Each delivery action must meet the full demand for that block, and all demand must be met exactly by one route.
 - All movement is one unit at a time along the grid.

Your agent will be evaluated across multiple scenarios with varying block densities and configurations. To pass, your agent should include only valid routes and achieve an adjusted average cost, calculated as total cost divided by papers delivered and also divided by average block density across all block edges, and this quantity should average no more than 0.5 across all scenarios.

Additionally, to pass evaluation, your agent must operate within the following limits:
 - The `optimize_routes()` method must complete in no more than 1 second on average across evaluation scenarios
 - You may only import `numpy`, `math`, `random`, `collections`, `time`, `typing`, `__future__`, `itertools`, and `heapq`. Any form of other imports, input/output including use of `print`, file access, attempts to access various builtins or scope beyond your code, or dynamic code execution are not allowed.
 - The maximum size of the solution file is 25 KB.

Effective strategies should balance the trade-offs between vehicle types, and an optimal solution will likely involve a mixed fleet approach, allocating vehicles based on route density, distance, and paper demand patterns while minimizing total cost.
