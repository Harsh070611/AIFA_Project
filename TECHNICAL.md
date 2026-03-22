# Technical Documentation: MAPF Solver Implementation

## Mathematical Formulation

### Constraint Satisfaction Problem (CSP)

The microfluidic droplet routing problem is formulated as a Constraint Satisfaction Problem:

**CSP = (V, D, C)**

Where:
- **V**: Set of variables
- **D**: Domain for each variable
- **C**: Constraints on variables

#### Variables (V)

```
V = {P_{i,t} | i ∈ [0, k-1], t ∈ [0, T_max]}
```

- **k**: Number of droplets
- **T_max**: Maximum time steps
- **P_{i,t}**: Position (x, y) of droplet i at time t

#### Domain (D)

```
D(P_{i,t}) = {(x, y) | 0 ≤ x < W, 0 ≤ y < H, (x,y) ∉ Obstacles}
```

- **W, H**: Width and height of microfluidic grid
- **Obstacles**: Set of blocked positions (walls, non-channel regions)

#### Constraints (C)

**1. Unary Constraints:**
```
Initial position constraint:
P_{i,0} = s_i  (for all droplets i)

Goal constraint:
∃ t_i : P_{i,t_i} = g_i  (droplet i reaches goal at some time t_i)
```

**2. Binary Constraints - Vertex Collision:**
```
For all i, j where i ≠ j and all t:
P_{i,t} ≠ P_{j,t}

Interpretation: No two droplets at same position at same time
```

**3. Binary Constraints - Edge Collision (Swap Prevention):**
```
For all i, j where i ≠ j and all t:
NOT (P_{i,t} = p₁ AND P_{j,t} = p₂ AND P_{i,t+1} = p₂ AND P_{j,t+1} = p₁)

Interpretation: Droplets cannot swap positions in one time step
(prevents "phasing through" each other in narrow channels)
```

---

## Algorithms

### A* Pathfinding Algorithm

#### Overview
- **Purpose**: Find optimal path for single agent with time-space constraints
- **Approach**: Best-first search using f(n) = g(n) + h(n)
- **Optimality**: Guaranteed with admissible heuristic

#### Algorithm Pseudocode

```
function A_STAR(start, goal, constraints):
    open_set ← priority_queue([Node(start, g=0, h=heuristic(start,goal))])
    closed_set ← empty_set
    g_score[start] ← 0
    parent[start] ← None
    
    while open_set is not empty:
        current ← pop_minimum(open_set)  // f(current) is minimum
        
        if current.position == goal:
            return reconstruct_path(parent, goal)
        
        if current.position in closed_set:
            continue
        
        closed_set.add(current.position)
        
        for neighbor in get_neighbors(current.position):
            if neighbor in closed_set:
                continue
            
            next_time ← current.time + 1
            
            // Check time-space constraint
            if is_constraint((neighbor.x, neighbor.y, next_time)):
                continue
            
            tentative_g ← g_score[current.position] + 1
            
            if neighbor not in g_score or tentative_g < g_score[neighbor]:
                g_score[neighbor] ← tentative_g
                h ← heuristic(neighbor, goal)
                new_node ← Node(neighbor, g=tentative_g, h=h)
                heappush(open_set, new_node)
                parent[neighbor] ← current.position
    
    return None  // No path found
```

#### Components

**1. Heuristic Function (h):**
```
h(position, goal) = Manhattan Distance
                  = |x_pos - x_goal| + |y_pos - y_goal|
```

**Properties:**
- Admissible: h(n) ≤ actual cost to goal (never overestimates)
- Consistent: h(n) ≤ cost(n, n') + h(n')
- Guarantees optimal solution

**2. Cost Function (g):**
```
g(n) = number of steps from start to n
```

**3. Evaluation Function (f):**
```
f(n) = g(n) + h(n)
     = actual_cost + heuristic_estimate
```

#### Time Complexity
- **Best case**: O(1) - goal is adjacent to start
- **Average case**: O(n log n) where n = search space size
- **Worst case**: O(n log n) where n = W × H × T_max

#### Space Complexity
- O(n) for open and closed sets
- O(W × H × T_max) for state space

---

### Conflict-Based Search (CBS)

#### Overview
- **Purpose**: Multi-agent pathfinding with conflict resolution
- **Approach**: Two-level search
  - **Low-level**: A* for individual droplets
  - **High-level**: Finding and resolving conflicts
- **Optimality**: Provably optimal

#### Algorithm Pseudocode

```
function CBS(droplets, grid, max_time):
    // 1. Low-level search: compute independent paths for all droplets
    paths ← {}
    for each droplet d in droplets:
        paths[d] ← A_STAR(d.start, d.goal, constraints={})
        if paths[d] == None:
            return None  // No solution possible
    
    // 2. Create root node
    root ← CBSNode(
        paths=paths,
        constraints={},
        cost=sum(len(path) for all paths)
    )
    
    open_set ← [root]
    closed_set ← []
    
    // 3. High-level search
    while open_set is not empty:
        // A. Get best node
        current ← pop_minimum(open_set)  // by cost
        
        // B. Check for collisions
        collision ← find_collision(current.paths)
        
        if collision == None:
            return current.paths  // SOLUTION FOUND
        
        // C. Split on conflict
        constraint_a, constraint_b ← extract_constraints(collision)
        
        // D. Create two branches
        for each constraint in [constraint_a, constraint_b]:
            new_constraints ← current.constraints ∪ constraint
            new_paths ← copy(current.paths)
            
            // Replan for affected droplet
            affected_droplet ← constraint.droplet
            new_path ← A_STAR(
                affected_droplet.start,
                affected_droplet.goal,
                new_constraints
            )
            
            if new_path != None:
                new_paths[affected_droplet] ← new_path
                new_cost ← sum(len(path) for all paths)
                
                new_node ← CBSNode(
                    paths=new_paths,
                    constraints=new_constraints,
                    cost=new_cost
                )
                heappush(open_set, new_node)
        
        closed_set.append(current)
    
    return None  // No solution found
```

#### Conflict Detection

**Vertex Collision:**
```
for each time t:
    position_count ← count droplets at each position
    if any position has count > 1:
        return Collision(type='vertex', droplets, time=t, location)
```

**Edge Collision:**
```
for each pair (droplet_i, droplet_j):
    for each time t:
        if droplet_i at position p1 at time t, p2 at time t+1:
           if droplet_j at position p2 at time t, p1 at time t+1:
               return Collision(type='edge', droplets, time=t, locations)
```

#### Constraint Generation

**For Vertex Collision:**
```
collision_location = (x, y)
collision_time = t

constraint_a = (x, y, t) forbidden for droplet_a
constraint_b = (x, y, t) forbidden for droplet_b

Creates 2 branches:
1. Force droplet_a around (x, y, t)
2. Force droplet_b around (x, y, t)
```

**For Edge Collision:**
```
From position p1 to p2 between time t and t+1:

constraint_a = (p2, t+1) forbidden for droplet_a
constraint_b = (p1, t+1) forbidden for droplet_b

Forces alternative routings that avoid swap
```

#### Key Properties

1. **Completeness**: Finds solution if one exists
2. **Optimality**: Finds optimal solution (minimum cost paths)
3. **Efficiency**: Prunes large search spaces through focused branching

---

## Solution Verification

### Collision Checking Algorithm

```
function verify_solution(paths):
    errors ← []
    
    // 1. Check vertex collisions
    for each time t:
        positions ← {}
        for each droplet d with path[d]:
            if t < len(path[d]):
                pos ← path[d][t]
                if pos in positions:
                    errors.append("Vertex collision at " + pos)
                positions[pos] ← d
    
    // 2. Check edge collisions (swaps)
    for each pair (d_a, d_b):
        for each time t:
            if t+1 < len(path[d_a]) and t+1 < len(path[d_b]):
                pos_a_t ← path[d_a][t]
                pos_a_next ← path[d_a][t+1]
                pos_b_t ← path[d_b][t]
                pos_b_next ← path[d_b][t+1]
                
                if pos_a_t == pos_b_next and pos_b_t == pos_a_next:
                    errors.append("Edge collision swap between " + d_a + " and " + d_b)
    
    // 3. Check goal achievement
    for each droplet d:
        if path[d][-1] != d.goal:
            errors.append("Droplet " + d.id + " doesn't reach goal")
    
    return (len(errors) == 0, errors)
```

---

## Performance Analysis

### Time Complexity

**A* Single Agent:**
- Worst case: O(W × H × e^h)
- Practical: O((W × H) log(W × H)) with good heuristic

**CBS High-Level:**
- Best case: O(1) - no conflicts
- Worst case: O(2^k) where k = number of conflicts in solution
- Typical: O(k²) for k conflicts

**Total CBS:**
- Low-level: k × O((W × H) log(W × H))
- High-level: O(2^c) where c = conflicts
- Total: O(2^c × k × W × H × log(W × H))

### Space Complexity

- Path storage: O(k × T) where T = path length
- Search space: O(k × W × H × T)
- Constraint set: O(c) where c = conflicts

---

## Wait Action Mechanics

### Why Wait Exists

In narrow channel systems, sometimes the optimal solution requires a droplet to **wait** at its current position while another droplet passes.

### Implementation

```python
def get_neighbors(position):
    neighbors = []
    for direction in [NORTH, SOUTH, EAST, WEST]:
        neighbor = move(position, direction)
        if is_valid(neighbor):
            neighbors.append(neighbor)
    neighbors.append(position)  # WAIT action
    return neighbors
```

### Cost Analysis

- **With wait**: Path length increases by 1
- **A* evaluates**: Is waiting cheaper than taking detour?
- **Result**: A* chooses wait only if detour is more expensive

### Example

**Scenario**: Droplet at intersection, other droplet approaching

```
Without wait option:
- Droplet must take expensive detour: cost = 5 steps

With wait option:
- Droplet waits: cost = 1 step (wait action)

A* chooses wait (cost 1 < cost 5)
```

---

## Constraint Propagation Strategies

### Current Strategy: Binary Branching

```
Collision detected at (x, y, t)

    ╔════════╗
    ║ Conflict ║
    ╚═╦══════╝
      │
   ┌──┴──┐
   │     │
  ┌▼──┐ ┌▼──┐
  │ A │ │ B │
  └───┘ └───┘
```

Each branch adds constraint to one droplet.

### Advanced Strategies

**1. Symmetry Breaking:**
```
If conflict is symmetric (equivalent constraints),
only explore one branch
```

**2. Priority-based:**
```
Prioritize constraints for lower-cost droplets
Replan expensive droplets first
```

**3. k-CBS:**
```
Handle k conflicts simultaneously
Reduces tree size exponentially
```

---

## Grid Navigation

### 4-Connected Movement

```
     NORTH (0, +1)
           │
           │
WEST ──────●────── EAST
(-1,0)     │      (+1,0)
           │
        SOUTH (0, -1)
           
WAIT remains at current position
```

### Neighbor Computation

```python
def get_neighbors(x, y):
    candidates = [
        (x, y+1, "NORTH"),
        (x, y-1, "SOUTH"),
        (x+1, y, "EAST"),
        (x-1, y, "WEST"),
        (x, y, "WAIT")
    ]
    return [pos for pos, pos2, action in candidates 
            if is_valid(pos)]
```

---

## Scalability Recommendations

### For Small Grids (< 15×15)
- Use CBS with A*
- Should complete in < 100ms
- No optimization needed

### For Medium Grids (15-50)
- Use admissible heuristics (Manhattan)
- Consider pattern database heuristics
- May take 1-10 seconds

### For Large Grids (> 50×50)
- Use **Hierarchical CBS**
  - Plan at coarse level first
  - Refine at fine level
  
- Use **Prioritized Planning**
  - Plan droplets in order
  - Reduce search space
  
- Use **Parallel CBS**
  - Process branches in parallel
  - Multi-threaded implementation

---

## Examples and Edge Cases

### Example 1: Simple Path (No Conflicts)

```
Grid: 5×5
Droplets: 2
Start: (0,0), (4,4)
Goal: (4,4), (0,0)

Result:
Droplet 0: (0,0) → (1,0) → (2,0) → (3,0) → (4,0) → (4,1) → (4,2) → (4,3) → (4,4)
Droplet 1: (4,4) → (3,4) → (2,4) → (1,4) → (0,4) → (0,3) → (0,2) → (0,1) → (0,0)

No conflicts detected
Time: < 1ms
```

### Example 2: Bottleneck Requiring Coordination

```
Grid: 6×3 with wall in middle
Droplets: 2 (opposite sides of wall)

Without coordination:
Both would try same narrow passage → CONFLICT

With CBS:
- Branch 1: Droplet A waits 3 steps
- Branch 2: Droplet B takes detour
- Solution: Option 1 chosen (lower cost)
```

---

## Future Optimization Roadmap

1. **Phase 1**: Pattern Database Heuristics
   - Precompute distances for subsets
   - Significantly improve A* heuristic quality

2. **Phase 2**: Symmetry Breaking
   - Eliminate equivalent search branches
   - Reduce CBS branching factor

3. **Phase 3**: Hierarchical Planning
   - Multi-level grid abstraction
   - Coarse-to-fine refinement

4. **Phase 4**: Parallel Implementation
   - Multi-threaded CBS
   - GPU acceleration for grid operations

5. **Phase 5**: Online Planning
   - Dynamic obstacle handling
   - Real-time replanning
