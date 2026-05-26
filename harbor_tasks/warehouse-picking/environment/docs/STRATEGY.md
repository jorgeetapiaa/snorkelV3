# Strategy Model

A strategy chooses zone priority, robot profile assignments, numeric weights, and a batch size. The built-in scorer uses these values to rank orders, choose robots, pick packing stations, and decide when charging trips are needed.

Useful weights include distance_penalty, congestion_penalty, battery_reserve_bonus, packing_bonus, and urgent_order_bonus. Robot assignment modes are packing_first, bulk_first, urgent_first, nearest_first, and energy_saver.
