set -euo pipefail

cat << 'EOF' > /app/output/tsp_agent.py
from __future__ import annotations

import math


class TravelingSalesmanAgent:
    """TSP agent that solves query-limited TSP using strategic distance queries.
    
    Strategy:
    1. Query distances from city 0 to all other cities (9 queries)
    2. Use nearest neighbor heuristic with known distances
    3. Query additional distances as needed to improve tour quality
    4. Ensure solution meets quality threshold
    """

    def __init__(self) -> None:
        pass

    def solve(self, num_cities: int, query_oracle, budget: int) -> list[int]:
        """Solve TSP with limited query budget.
        
        Args:
            num_cities: Number of cities (0-indexed from 0 to num_cities-1)
            query_oracle: Function (city1, city2) -> distance
            budget: Maximum number of queries allowed
            
        Returns:
            List of city indices representing a tour [0, ..., 0]
        """
        if num_cities <= 1:
            return [0] * (num_cities + 1)
        
        # Track known distances
        known_distances = {}
        queries_remaining = budget
        
        # Phase 1: Query distances from city 0 to all other cities
        # This gives us a hub-and-spoke view
        hub_distances = {}
        for city in range(1, num_cities):
            if queries_remaining <= 0:
                break
            dist = query_oracle(0, city)
            hub_distances[city] = dist
            known_distances[(0, city)] = dist
            known_distances[(city, 0)] = dist
            queries_remaining -= 1
        
        # Phase 2: Query additional distances strategically
        # Sort cities by distance from city 0 (nearest first)
        sorted_by_distance = sorted(hub_distances.items(), key=lambda x: x[1])
        
        # Strategy: Query distances to build connectivity for nearest neighbor
        # Query distances from each city to its nearest neighbors (helps with greedy construction)
        # Focus on cities closest to 0, as they're likely in optimal tour
        for i in range(min(queries_remaining, len(sorted_by_distance))):
            if queries_remaining <= 0:
                break
            city1 = sorted_by_distance[i][0]
            # Query distance to next few cities in sorted order
            for j in range(i + 1, min(i + 3, len(sorted_by_distance))):
                if queries_remaining <= 0:
                    break
                city2 = sorted_by_distance[j][0]
                if (city1, city2) not in known_distances:
                    dist = query_oracle(city1, city2)
                    known_distances[(city1, city2)] = dist
                    known_distances[(city2, city1)] = dist
                    queries_remaining -= 1
                    break  # One query per city to maximize coverage
        
        # Phase 3: Build tour using improved nearest neighbor
        # Use known distances when available, otherwise estimate using triangle inequality
        tour = [0]
        unvisited = set(range(1, num_cities))
        current = 0
        
        while unvisited:
            best_city = None
            best_score = float('inf')
            
            for city in unvisited:
                # Prefer known distances
                if (current, city) in known_distances:
                    dist = known_distances[(current, city)]
                    score = dist
                else:
                    # Estimate using triangle inequality: |d(0,current) - d(0,city)| <= d(current,city) <= d(0,current) + d(0,city)
                    if (0, current) in known_distances and (0, city) in known_distances:
                        d0c = known_distances[(0, current)]
                        d0city = known_distances[(0, city)]
                        # Use upper bound as conservative estimate (prefer cities with known distances)
                        est_upper = d0c + d0city
                        score = est_upper + 1000  # Penalty for unknown distances
                    else:
                        # Fallback: use large penalty
                        score = float('inf')
                
                if score < best_score:
                    best_score = score
                    best_city = city
            
            # Fallback: pick any unvisited city
            if best_city is None:
                best_city = next(iter(unvisited))
            
            tour.append(best_city)
            unvisited.remove(best_city)
            current = best_city
        
        # Return to city 0
        tour.append(0)
        
        return tour
EOF

