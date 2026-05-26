# Strategy Notes

A strategy controls line priority, per-cook assignment modes, scoring weights, and oven batch size. The simulator sorts tickets within each rush, assigns cooks and stations, and models prep congestion, oven waits, spoilage from holding prepped food, and rush lateness.

Tune weights to favor rush and delivery channels when tickets are time-sensitive, and raise spoilage or oven penalties when the menu has fragile pastry or grilled items.
