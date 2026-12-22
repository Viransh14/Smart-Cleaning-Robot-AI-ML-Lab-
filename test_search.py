"""Independent checks for valid routes, search caps and optimality."""
import unittest
from collections import deque
from search import ALGORITHMS, PRESETS, Grid, experiments, solve

class SearchTests(unittest.TestCase):
    def validate_route(self, grid, result):
        self.assertEqual(result.status, 'SUCCESS')
        path = result.path
        self.assertEqual(path[0], grid.start)
        self.assertTrue(grid.dirt.issubset(set(path)))
        self.assertEqual(result.moves, len(path)-1)
        total=0
        for (r,c),(nr,nc) in zip(path,path[1:]):
            self.assertEqual(abs(r-nr)+abs(c-nc),1)
            self.assertGreater(grid.tiles[nr][nc],0)
            total+=grid.tiles[nr][nc]
        self.assertEqual(result.cost,total)

    def test_24_experiments(self):
        cases=list(experiments()); self.assertEqual(len(cases),24)
        for algorithm,name,limit,seed in cases:
            with self.subTest(algorithm=algorithm,map=name):
                grid=Grid.preset(name); result=solve(grid,algorithm,limit,seed)
                self.assertLessEqual(result.stats.examined,limit)
                if name.startswith('D -'):
                    self.assertEqual(result.status,'STEP LIMIT'); self.assertEqual(result.stats.examined,limit)
                else: self.validate_route(grid,result)

    def test_seeded_walk_reproducible(self):
        grid=Grid.preset('B - Weighted loop')
        a=solve(grid,ALGORITHMS[1],10000,42); b=solve(grid,ALGORITHMS[1],10000,42)
        self.assertEqual(a.path,b.path); self.assertEqual(a.cost,b.cost)

    def test_optimal_cost_against_independent_relaxation(self):
        # Enumerate all reachable full states, then Bellman-Ford relaxation.
        for name in list(PRESETS)[:3]:
            grid=Grid.preset(name); root=grid.initial(); states={root}; q=deque([root]); edges=[]
            while q:
                state=q.popleft()
                for child,cost in grid.successors(state):
                    edges.append((state,child,cost))
                    if child not in states: states.add(child); q.append(child)
            dist={state:float('inf') for state in states}; dist[root]=0
            for _ in range(len(states)-1):
                changed=False
                for a,b,c in edges:
                    if dist[a]+c<dist[b]: dist[b]=dist[a]+c; changed=True
                if not changed: break
            optimum=min(dist[s] for s in states if not s[1])
            self.assertEqual(solve(grid,ALGORITHMS[6]).cost,optimum)

    def test_weighted_comparison(self):
        grid=Grid.preset('B - Weighted loop'); bfs=solve(grid,ALGORITHMS[3]); ucs=solve(grid,ALGORITHMS[6])
        self.assertEqual((bfs.moves,bfs.cost),(5,13)); self.assertEqual((ucs.moves,ucs.cost),(9,9))

    def test_ids_distinct_depths(self):
        for name,expected in zip(list(PRESETS)[:3],[4,5,14]):
            grid=Grid.preset(name); result=solve(grid,ALGORITHMS[7]); bfs=solve(grid,ALGORITHMS[3])
            self.assertEqual(result.stats.depth_limit,expected); self.assertEqual(result.moves,bfs.moves)

    def test_revisiting_position_with_different_remaining_dirt(self):
        grid=Grid.parse(['#########','#########','#########','#D.S.D###','#########','#########','#########'])
        for algo in (ALGORITHMS[3],ALGORITHMS[5],ALGORITHMS[6],ALGORITHMS[7]):
            result=solve(grid,algo); self.validate_route(grid,result)
            self.assertGreater(result.path.count(grid.start),1)

    def test_unreachable_graph_algorithms_terminate(self):
        grid=Grid.preset('D - Blocked dirt')
        for algo in (ALGORITHMS[3],ALGORITHMS[5],ALGORITHMS[6],ALGORITHMS[7]):
            self.assertEqual(solve(grid,algo).status,'NO SOLUTION')

    def test_empty_goal(self):
        for algo in ALGORITHMS:
            result=solve(Grid.blank(),algo); self.assertEqual(result.status,'SUCCESS'); self.assertEqual(result.moves,0)

if __name__=='__main__': unittest.main()
