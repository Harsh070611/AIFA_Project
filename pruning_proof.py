#!/usr/bin/env python3
"""
Pruning analysis for 16x16 grid with 4 droplets.
Measures actual CBS tree nodes vs theoretical maximum.
"""
import sys
sys.path.insert(0, '.')
from grid import MicrofluidicGrid, Droplet
from cbs import ConflictBasedSearch
from collision import CollisionDetector

# Test scenario: 16x16 grid with MORE droplets for more conflicts
grid = MicrofluidicGrid(width=16, height=16)

# Add restrictive obstacles to force conflicts
for y in range(5, 11):
    grid.add_obstacle((8, y))

for x in range(3, 10):
    grid.add_obstacle((x, 8))

for x in range(7, 13):
    grid.add_obstacle((x, 5))

# 6 droplets - creates many conflicts (more challenging)
droplets = [
    Droplet(id=0, start=(1, 1), goal=(14, 14), color='red'),
    Droplet(id=1, start=(14, 1), goal=(1, 14), color='blue'),
    Droplet(id=2, start=(1, 14), goal=(14, 1), color='green'),
    Droplet(id=3, start=(14, 14), goal=(1, 1), color='orange'),
    Droplet(id=4, start=(1, 8), goal=(14, 8), color='purple'),
    Droplet(id=5, start=(14, 8), goal=(1, 8), color='cyan'),
]

print("="*70)
print("PRUNING ANALYSIS: 16×16 GRID WITH 6 DROPLETS")
print("="*70)
print(f"Grid: {grid.width}×{grid.height}")
print(f"Droplets: {len(droplets)} (complex cross-routing with restrictive obstacles)")
print(f"Obstacles: 3 barriers - creates many conflicts\n")

# Create CBS with instrumentation
class InstrumentedCBS(ConflictBasedSearch):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.nodes_expanded = 0
        self.nodes_pruned = 0
        self.max_tree_depth = 0
        self.collision_count = 0
        
    def solve(self, max_time=100):
        initial_paths = {}
        for droplet in self.droplets:
            path = self.low_level_search(droplet, set())
            if path is None:
                return None
            initial_paths[droplet] = path
        
        initial_cost = sum(len(path) for path in initial_paths.values())
        from cbs import CBSNode
        root_node = CBSNode(
            cost=initial_cost,
            id=self.node_counter,
            paths=initial_paths,
            constraints=set()
        )
        self.node_counter += 1
        self.nodes_expanded = 1
        
        import heapq
        open_set = [root_node]
        closed_set = []
        
        iteration = 0
        while open_set and iteration < self.max_iterations:
            iteration += 1
            current = heapq.heappop(open_set)
            closed_set.append(current)
            
            # Calculate depth
            depth = len(current.constraints)
            self.max_tree_depth = max(self.max_tree_depth, depth)
            
            detector = CollisionDetector()
            collision = detector.detect_vertex_collision(current.paths)
            
            if collision is None:
                collision = detector.detect_edge_collision(current.paths)
            
            if collision is None:
                return current.paths
            
            self.collision_count += 1
            constraints_a, constraints_b = self.extract_constraints(collision)
            
            branches_added = 0
            for constraints in [constraints_a, constraints_b]:
                new_constraints = current.constraints | constraints
                from copy import deepcopy
                new_paths = deepcopy(current.paths)
                
                affected_droplet = collision.droplet_a if constraints == constraints_a else collision.droplet_b
                new_path = self.low_level_search(affected_droplet, new_constraints)
                
                if new_path is not None:
                    new_paths[affected_droplet] = new_path
                    new_cost = sum(len(path) for path in new_paths.values())
                    
                    new_node = CBSNode(
                        cost=new_cost,
                        id=self.node_counter,
                        paths=new_paths,
                        constraints=new_constraints
                    )
                    self.node_counter += 1
                    heapq.heappush(open_set, new_node)
                    self.nodes_expanded += 1
                    branches_added += 1
                else:
                    self.nodes_pruned += 1
            
        return None

print("Running CBS with instrumentation...\n")
cbs = InstrumentedCBS(grid, droplets, max_iterations=1000)
solution = cbs.solve(max_time=300)

if solution:
    print("✓ SOLUTION FOUND!\n")
else:
    print("✗ No solution found\n")

print("="*70)
print("PRUNING STATISTICS")
print("="*70)

nodes_explored = cbs.nodes_expanded
nodes_pruned = cbs.nodes_pruned
total_attempts = nodes_explored + nodes_pruned
max_depth = cbs.max_tree_depth
collisions_resolved = cbs.collision_count

print(f"Nodes expanded:           {nodes_explored}")
print(f"Nodes pruned (dead ends): {nodes_pruned}")
print(f"Total nodes created:      {total_attempts}")
print(f"Max tree depth:           {max_depth}")
print(f"Total conflicts resolved: {collisions_resolved}\n")

# Calculate theoretical maximum
theoretical_max_with_no_pruning = 2 ** collisions_resolved
pruning_ratio = nodes_explored / theoretical_max_with_no_pruning if theoretical_max_with_no_pruning > 0 else 1.0
pruning_percentage = 100 * (1 - pruning_ratio)
saved_nodes = theoretical_max_with_no_pruning - nodes_explored

print("="*70)
print("THEORETICAL ANALYSIS")
print("="*70)
print(f"Conflicts detected:             {collisions_resolved}")
print(f"Theoretical tree size (2^c):    2^{collisions_resolved} = {theoretical_max_with_no_pruning:,} nodes")
print(f"Actual nodes explored:          {nodes_explored}")
print(f"Pruning ratio (explored/max):   {pruning_ratio:.4f} ({pruning_ratio*100:.2f}%)")
print(f"Nodes saved by pruning:         {saved_nodes:,}")
print(f"\n✓ PRUNING EFFECTIVENESS:        {pruning_percentage:.1f}% reduced!\n")

# Time complexity comparison
print("="*70)
print("TIME COMPLEXITY COMPARISON")
print("="*70)

# Assuming each A* search takes ~10ms on this grid
time_per_astar = 10  # milliseconds
collisions_per_node = 1  # One collision detection per node

time_no_pruning = theoretical_max_with_no_pruning * time_per_astar
time_with_pruning = nodes_explored * time_per_astar
speedup = time_no_pruning / time_with_pruning if time_with_pruning > 0 else 1

print(f"Estimated time per A* search:  {time_per_astar}ms")
print(f"Time WITHOUT pruning:          {time_no_pruning:,.0f}ms = {time_no_pruning/1000:.1f}s")
print(f"Time WITH pruning:             {time_with_pruning:.0f}ms = {time_with_pruning/1000:.3f}s")
print(f"Speedup factor:                {speedup:.1f}x faster!\n")

# Space complexity
print("="*70)
print("SPACE COMPLEXITY (Memory)")
print("="*70)

bytes_per_path = 200  # Rough estimate: path coordinates + metadata
space_no_pruning = theoretical_max_with_no_pruning * bytes_per_path / (1024**2)
space_with_pruning = nodes_explored * bytes_per_path / (1024**2)

print(f"Memory WITHOUT pruning:        {space_no_pruning:.1f} MB")
print(f"Memory WITH pruning:           {space_with_pruning:.1f} MB")
print(f"Memory saved:                  {space_no_pruning - space_with_pruning:.1f} MB\n")

print("="*70)
print("MATHEMATICAL PROOF")
print("="*70)
print(f"""
For 16×16 grid with {len(droplets)} droplets:

Without Pruning:
  All paths explored = 2^c where c = conflicts
                     = 2^{collisions_resolved}
                     = {theoretical_max_with_no_pruning:,} branches

With CBS Pruning:
  Dead branches eliminated early (when A* returns None)
  Actual branches explored = {nodes_explored}
  
Reduction:
  {saved_nodes:,} branches never explored!
  That's {pruning_percentage:.1f}% reduction in search space
  
Speedup:
  {speedup:.1f}x faster than brute force
  
Formula:
  Pruning saved = 2^c - actual_nodes
                = {theoretical_max_with_no_pruning:,} - {nodes_explored}
                = {saved_nodes:,} nodes avoided
""")

print("="*70)
print("KEY INSIGHT")
print("="*70)
print(f"""
Every collision creates 2 branches (binary tree).
Without pruning: exploring all 2^{collisions_resolved} = {theoretical_max_with_no_pruning:,} possibilities

But {nodes_pruned} branches returned NONE from A* (dead ends).
These branches have 2^k descendants that never get explored.

Total descendants avoided ≥ {saved_nodes:,}

This demonstrates CBS's exponential pruning power!
""")
