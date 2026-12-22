"""Eight uninformed search algorithms for a multi-target cleaning robot.
Coordinates are (row, column). A state includes position AND remaining dirt.
No Pygame dependency: experiments can run independently of the GUI.
"""
from dataclasses import dataclass, field
from collections import deque
from itertools import count
import heapq
import random
import time

ALGORITHMS = ["Random Search", "Pseudorandom Search", "BFS (Tree Search)",
              "BFS (Graph Search)", "DFS (Tree Search)", "DFS (Graph Search)",
              "Uniform Cost Search (UCS)", "Iterative Deepening Search (IDS)"]
# All deterministic searches expand right, down, left, up, in that order.
DIRECTIONS = [(0, 1), (1, 0), (0, -1), (-1, 0)]
ROWS, COLS = 7, 9
PRESETS = {
    "A - Corridor": ["#########", "#########", "#########", "#S.D.D###", "#########", "#########", "#########"],
    "B - Weighted loop": ["#########", "#########", "#S5D5.D##", "#......##", "#########", "#########", "#########"],
    "C - Maze": ["#########", "#S..#..D#", "#.#.#.#.#", "#.#...#.#", "#...#...#", "###D#####", "#########"],
    "D - Blocked dirt": ["#########", "#S..#####", "#..D###D#", "#########", "#########", "#########", "#########"],
}

@dataclass
class Grid:
    tiles: list
    start: tuple
    dirt: set
    name: str = "Custom"

    @classmethod
    def parse(cls, lines, name="Custom"):
        if len(lines) != ROWS or any(len(line) != COLS for line in lines):
            raise ValueError("Grid must be 7 x 9")
        tiles, dirt, starts = [], set(), []
        for r, line in enumerate(lines):
            row = []
            for c, ch in enumerate(line):
                if ch == 'S': starts.append((r, c))
                if ch == 'D': dirt.add((r, c))
                row.append(0 if ch == '#' else int(ch) if ch in '135' else 1)
            tiles.append(row)
        if len(starts) != 1: raise ValueError("Exactly one start is required")
        return cls(tiles, starts[0], dirt, name)

    @classmethod
    def preset(cls, name):
        return cls.parse(PRESETS[name], name)

    @classmethod
    def blank(cls):
        return cls([[1]*COLS for _ in range(ROWS)], (0, 0), set(), "Custom")

    def initial(self):
        return (self.start, frozenset(self.dirt - {self.start}))

    def successors(self, state):
        (r, c), remaining = state
        for dr, dc in DIRECTIONS:
            nr, nc = r+dr, c+dc
            if 0 <= nr < ROWS and 0 <= nc < COLS and self.tiles[nr][nc]:
                pos = (nr, nc)
                yield (pos, remaining - {pos}), self.tiles[nr][nc]

@dataclass(slots=True)
class Node:
    state: tuple
    parent: object = None
    depth: int = 0
    cost: int = 0

    def child(self, state, cost):
        return Node(state, self, self.depth+1, self.cost+cost)

    def path(self):
        out, node = [], self
        while node is not None:
            out.append(node.state[0]); node = node.parent
        return out[::-1]

    def ancestors(self):
        node = self
        while node is not None:
            yield node.state
            node = node.parent

@dataclass
class Stats:
    examined: int = 0
    generated: int = 0
    max_frontier: int = 0
    unique: set = field(default_factory=set)
    cells: set = field(default_factory=set)
    depth_limit: int = 0
    seconds: float = 0.0

    def examine(self, node):
        self.examined += 1
        self.unique.add(node.state)
        self.cells.add(node.state[0])
        return node.state

@dataclass
class Result:
    status: str
    node: Node | None
    stats: Stats

    @property
    def path(self):
        return self.node.path() if self.node else []

    @property
    def moves(self):
        return self.node.depth if self.node else None

    @property
    def cost(self):
        return self.node.cost if self.node else None


def search(grid, algorithm, max_steps=10000, seed=42, stats=None):
    """Yield each examined state for visualization; return Result on completion.
    The cap counts examined states (including the initial state), not wall time.
    Tree searches deliberately have no explored-state set. Statistics do record
    unique states, but that set never influences any tree-search decision.
    """
    if algorithm not in ALGORITHMS or max_steps < 1:
        raise ValueError("Invalid algorithm or maximum step limit")
    s = stats if stats is not None else Stats()
    root = Node(grid.initial())
    s.generated = s.max_frontier = 1

    if algorithm in ALGORITHMS[:2]:
        rng = random.SystemRandom() if algorithm == ALGORITHMS[0] else random.Random(seed)
        node = root
        while True:
            yield s.examine(node)
            if not node.state[1]: return Result("SUCCESS", node, s)
            if s.examined >= max_steps: return Result("STEP LIMIT", node, s)
            options = list(grid.successors(node.state))
            if not options: return Result("NO SOLUTION", node, s)
            state, cost = rng.choice(options)
            node = node.child(state, cost)
            s.generated += 1

    if algorithm == ALGORITHMS[6]:
        # Dijkstra over the full state space, with relaxation and stale-entry skipping.
        tiebreak = count()
        frontier = [(0, next(tiebreak), root)]
        best = {root.state: 0}
        while frontier:
            _, _, node = heapq.heappop(frontier)
            if node.cost != best[node.state]: continue
            if s.examined >= max_steps: return Result("STEP LIMIT", None, s)
            yield s.examine(node)
            if not node.state[1]: return Result("SUCCESS", node, s)
            for state, cost in grid.successors(node.state):
                child = node.child(state, cost)
                if child.cost < best.get(state, float('inf')):
                    best[state] = child.cost
                    heapq.heappush(frontier, (child.cost, next(tiebreak), child))
                    s.generated += 1
            s.max_frontier = max(s.max_frontier, len(frontier))
        return Result("NO SOLUTION", None, s)

    if algorithm == ALGORITHMS[7]:
        # Restart depth-limited DFS at each limit; only reject ancestor cycles.
        # A single global visited set would incorrectly prune some DLS routes.
        for limit in count():
            s.depth_limit = limit
            frontier = [root]
            if limit: s.generated += 1
            cutoff = False
            while frontier:
                if s.examined >= max_steps: return Result("STEP LIMIT", None, s)
                node = frontier.pop()
                yield s.examine(node)
                if not node.state[1]: return Result("SUCCESS", node, s)
                ancestors = set(node.ancestors())
                children = [(state, cost) for state, cost in grid.successors(node.state) if state not in ancestors]
                if node.depth == limit:
                    cutoff |= bool(children)
                    continue
                for state, cost in reversed(children):
                    frontier.append(node.child(state, cost)); s.generated += 1
                s.max_frontier = max(s.max_frontier, len(frontier))
            if not cutoff: return Result("NO SOLUTION", None, s)

    breadth = algorithm in ALGORITHMS[2:4]
    graph = algorithm in (ALGORITHMS[3], ALGORITHMS[5])
    frontier = deque([root])
    seen = {root.state} if graph else None
    while frontier:
        if s.examined >= max_steps: return Result("STEP LIMIT", None, s)
        node = frontier.popleft() if breadth else frontier.pop()
        yield s.examine(node)
        if not node.state[1]: return Result("SUCCESS", node, s)
        children = list(grid.successors(node.state))
        if not breadth: children.reverse()
        for state, cost in children:
            if graph:
                if state in seen: continue
                seen.add(state)
            frontier.append(node.child(state, cost)); s.generated += 1
        s.max_frontier = max(s.max_frontier, len(frontier))
    return Result("NO SOLUTION", None, s)


def advance(generator, stats):
    """Time search computation without GUI drawing or deliberate animation delays."""
    started = time.perf_counter()
    try:
        return next(generator), None
    except StopIteration as stop:
        return None, stop.value
    finally:
        stats.seconds += time.perf_counter() - started


def solve(grid, algorithm, max_steps=10000, seed=42):
    s = Stats(); gen = search(grid, algorithm, max_steps, seed, s)
    while True:
        _, result = advance(gen, s)
        if result is not None: return result


def experiments():
    """24 predefined lab runs, exactly three per algorithm."""
    for algorithm in ALGORITHMS:
        for index, name in enumerate(PRESETS):
            capped = algorithm in (ALGORITHMS[0], ALGORITHMS[1], ALGORITHMS[2], ALGORITHMS[4])
            if index == 2 and capped or index == 3 and not capped: continue
            yield algorithm, name, 600 if index == 3 else 10000, 42


def record(grid, algorithm, limit, seed, result):
    s = result.stats
    return {"Algorithm": algorithm, "Map": grid.name, "Status": result.status,
            "Step limit": limit, "Seed": seed if algorithm == ALGORITHMS[1] else "-",
            "States examined": s.examined, "Unique states": len(s.unique),
            "Unique cells": len(s.cells), "Nodes generated": s.generated,
            "Peak frontier": s.max_frontier,
            "Solution moves": result.moves if result.status == 'SUCCESS' else "-",
            "Solution cost": result.cost if result.status == 'SUCCESS' else "-",
            "Depth limit": s.depth_limit if algorithm == ALGORITHMS[7] else "-",
            "Search time (ms)": round(s.seconds*1000, 4)}
