# Suggested lab record: Smart Cleaning Robot using Uninformed Search

## Aim
To implement and visualize eight uninformed search strategies for cleaning multiple dirty positions in a two-dimensional grid and compare their performance in terms of state exploration, route length, total path cost, frontier size and execution time.

## Software requirements
Windows, Python 3.11/3.12, Pygame 2.6.1, VS Code (optional), Excel (optional).

## Problem formulation
- **Environment:** 7 x 9 discrete grid, obstacles, multiple dirt cells, ordinary floor with cost 1, carpet with cost 3 and rough floor with cost 5. Dirt is an independent property of traversable cells.
- **Initial state:** `(start position, set of all remaining dirt cells)`.
- **Actions:** move right, down, left or up if within bounds and not blocked.
- **Transition:** update position and remove the entered cell from the remaining dirt set.
- **Goal test:** no dirt remains.
- **Path cost:** sum of costs of the destination cells of all movements; no cost for sitting in the initial cell.

A state must include remaining dirt because revisiting a position after cleaning something is different from visiting the same position beforehand.

## Algorithm descriptions (pseudocode)

### 1. Random Search
```
current = initial
repeat until goal or step cap:
    choose a legal successor using OS-backed randomness
    move to successor and clean entered cell
```
No optimality guarantee; revisits and loops are possible.

### 2. Pseudorandom Search
Use the same random-walk procedure, but initialize a deterministic pseudorandom generator with a fixed seed (42 for the experiments). Identical settings lead to the same route.

### 3. BFS Tree Search
```
queue = [initial]
while queue and below cap:
    node = remove front
    if goal: return path
    append every legal successor to back
```
FIFO ordering explores increasing depth but repeated states are not pruned. Finds minimum moves if it reaches the goal before the cap.

### 4. BFS Graph Search
Use BFS with a discovered set. Add a full state to the set when enqueued, and only enqueue undiscovered full states. This prevents duplicate frontier entries and finds a minimum-move solution on this finite state space when not capped.

### 5. DFS Tree Search
```
stack = [initial]
while stack and below cap:
    node = pop top
    if goal: return path
    push legal successors in reverse desired order
```
LIFO ordering prioritizes deep routes. It may loop on a cyclic grid and is not guaranteed optimal.

### 6. DFS Graph Search
Use DFS with a discovered set over full states. This avoids repeated-state cycling and terminates on the finite reachable graph if no artificial cap is hit. It is not guaranteed to find the minimum move count or minimum cost.

### 7. Uniform Cost Search
```
priority queue = [(cost 0, initial)]
best[initial] = 0
while queue and below cap:
    remove node with least cumulative cost
    skip stale entries
    if goal: return path
    for each legal successor:
        new_cost = node.cost + entry_cost
        if new_cost < known best cost for successor:
            update best cost and push successor
```
With strictly positive movement costs, a goal popped at minimum cumulative cost is globally cost-optimal over the modeled state space if allowed to finish.

### 8. Iterative Deepening Search
```
for limit = 0, 1, 2, ...:
    execute depth-limited DFS from initial state
    avoid only repeats along the current ancestor path
    if goal found: return path and limit
    if no deeper states are possible: return no solution
    stop if cumulative step cap reached
```
It repeats shallow searches at increasing depth bounds, finds a minimum-depth solution when allowed to finish, and does not optimize weighted path cost.

## Procedure
1. Install Python and Pygame using the README instructions.
2. Launch the program, observe map A, and identify robot, dirt, obstacle and floor colors.
3. Use the editing tools to create a separate custom environment with multiple dirty cells, obstacles, a loop, and different tile costs. Screenshot this before running if your instructor wants evidence of grid editing.
4. Use the predefined experiments via Next run and Start search. Save a screenshot of the final status for each run (24 screenshots). For step-limit cases, use the deliberately disconnected map D; do not wait for an endless loop.
5. Run the automatic experiment suite in PowerShell. Record the resulting CSV and the comparative table. Screenshot the comparison page (both pages).
6. On map B, compare BFS graph and UCS using moves and cumulative cost. On A, B, C, observe IDS final depth limits 4, 5 and 14.
7. Write your observations and conclusion based on your actual CSV.

## Observations
Fill your recorded values from `experiment_results.csv` or the on-screen performance panel. See README for all 24 run assignments. For each row, include algorithm, map, outcome, examined states, unique states, moves, cost, peak frontier, final depth limit (IDS only), and search time in ms.

Recommended figures: a comparison of examined states on A/B for all algorithms, cost on map B, and the final IDS depth bounds on A/B/C. Do not chart step-limit attempts as successful solution costs.

## Expected conceptual comparison

| Strategy | Complete on reachable finite state graph without cap? | Minimum moves? | Minimum cost with varied positive floor costs? |
|---|---|---|---|
| Random / seeded random walk | No deterministic guarantee | No | No |
| BFS tree | Yes for reachable finite-depth goal with finite branching | Yes | Not generally |
| BFS graph | Yes | Yes | Not generally |
| DFS tree | No, cyclic branch can continue indefinitely | No | No |
| DFS graph | Yes | No | No |
| UCS | Yes | Not generally | Yes |
| IDS | Yes | Yes | Not generally |

Completeness claims assume the step cap is removed or sufficiently large and a reachable goal exists. Tree BFS may fail to prove an unreachable goal if cycles continually generate new nodes.

## Result / conclusion template
The simulator implemented eight uninformed strategies and conducted 24 experimental runs. Four intentionally bounded runs demonstrated repeated exploration on an unreachable-dirt map. On the weighted map B, BFS obtained a route with 5 moves and cost 13, while UCS obtained a longer, cheaper route with 9 moves and cost 9. IDS reached complete solutions at depths 4, 5 and 14. The observed results show how the frontier selection strategy and repeated-state handling affect work, solution depth and accumulated movement cost. Insert your actual recorded outcomes and performance data before submitting.

## Submission checklist
- Python source files, requirements.txt and README.
- CSV with 24 actual experimental rows; 20 success and 4 capped runs for the prescribed suite.
- Screenshots of each final run (especially the four limits, UCS weighted comparison, and different IDS depth limits).
- Lab record with aim, methodology, pseudocode, observations, interpretation and conclusion.
- If required, a screenshot of terminal tests or Pygame application launch.

## Viva questions
1. What makes these algorithms uninformed? No heuristic estimating distance to the goal is used.
2. Why do BFS graph and DFS graph need full states rather than coordinates? Remaining dirt changes which futures count as goal-reaching.
3. Why is UCS different from BFS? It orders by accumulated cost, not depth.
4. When is BFS cost-optimal? When every move has identical positive cost.
5. Why is DFS tree dangerous in a loop? Without cycle pruning, it may repeatedly expand the same state instead of backtracking.
6. Why does IDS repeat computations? It restarts depth-limited DFS with progressively larger bounds, trading repeated work for depth-oriented search.
7. What is the difference between random and pseudorandom? The first uses OS-backed randomness; the latter is reproducible with a fixed seed.
8. Why distinguish examined states and unique positions? Several distinct remaining-dirt sets can coexist at the same robot coordinate.
9. Why use a maximum-step limit? To guarantee that demonstrations terminate and keep the GUI responsive even if a route is impossible.
10. Which algorithm should be preferred here for nonuniform energy costs? UCS when a cost-optimal complete cleaning route matters and compute resources allow it.
