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
        # Use tuple key (distance, city) to ensure deterministic ordering when distances are equal
        sorted_by_distance = sorted(hub_distances.items(), key=lambda x: (x[1], x[0]))
        
        # Strategy 1: Query distances between consecutive cities in sorted order
        # This builds a chain of known distances which helps nearest neighbor
        for i in range(min(queries_remaining, len(sorted_by_distance) - 1)):
            if queries_remaining <= 0:
                break
            city1 = sorted_by_distance[i][0]
            city2 = sorted_by_distance[i + 1][0]
            if (city1, city2) not in known_distances:
                dist = query_oracle(city1, city2)
                known_distances[(city1, city2)] = dist
                known_distances[(city2, city1)] = dist
                queries_remaining -= 1
        
        # Strategy 2: Query distances from closest cities to others to improve connectivity
        # Focus on the closest 5 cities and query their distances to other close cities
        if queries_remaining > 0:
            closest_cities = [sorted_by_distance[i][0] for i in range(min(5, len(sorted_by_distance)))]
            for i, city1 in enumerate(closest_cities):
                if queries_remaining <= 0:
                    break
                # Query to next 2-3 closest cities
                for j in range(i + 1, min(i + 4, len(closest_cities))):
                    if queries_remaining <= 0:
                        break
                    city2 = closest_cities[j]
                    if (city1, city2) not in known_distances:
                        dist = query_oracle(city1, city2)
                        known_distances[(city1, city2)] = dist
                        known_distances[(city2, city1)] = dist
                        queries_remaining -= 1
        
        # Phase 3: Build tour using improved nearest neighbor with better estimation
        tour = [0]
        unvisited = set(range(1, num_cities))
        current = 0
        
        while unvisited:
            # Sort unvisited cities to ensure deterministic iteration order
            # This ensures reproducible results when scores are tied
            sorted_unvisited = sorted(unvisited)
            
            # Use tuple comparison for deterministic tie-breaking: (score, city_index)
            # This ensures that when scores are equal (or very close), we always pick the same city
            best_candidate = None
            best_score = float('inf')
            
            for city in sorted_unvisited:
                # Prefer known distances
                if (current, city) in known_distances:
                    dist = known_distances[(current, city)]
                    score = dist
                else:
                    # Estimate using triangle inequality
                    # Lower bound: |d(0,current) - d(0,city)| <= d(current,city)
                    # Upper bound: d(current,city) <= d(0,current) + d(0,city)
                    if (0, current) in known_distances and (0, city) in known_distances:
                        d0c = known_distances[(0, current)]
                        d0city = known_distances[(0, city)]
                        # Use lower bound as estimate (more optimistic, helps find better tours)
                        est_lower = abs(d0c - d0city)
                        # Add small penalty for unknown distances to prefer known ones
                        score = est_lower + 50.0
                    else:
                        # Fallback: use large penalty
                        score = float('inf')
                
                # Use tuple comparison: (score, city) ensures deterministic tie-breaking
                # When scores are equal, lower city index wins automatically
                candidate = (score, city)
                if best_candidate is None or candidate < best_candidate:
                    best_candidate = candidate
                    best_score = score
            
            # Extract city from best candidate tuple
            best_city = best_candidate[1] if best_candidate is not None else min(unvisited)
            
            tour.append(best_city)
            unvisited.remove(best_city)
            current = best_city
        
        # Return to city 0
        tour.append(0)
        
        return tour
EOF

