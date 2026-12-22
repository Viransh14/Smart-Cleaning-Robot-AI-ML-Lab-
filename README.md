# Smart Cleaning Robot — AI-ML Lab

## Windows setup (PowerShell)

Use Python 3.11 or 3.12 (64-bit is recommended). Install Python from python.org if `py --version` fails. Choose the Python launcher option during installation.

1. Extract the ZIP using Windows **Extract All**. Open the extracted `SmartCleaningRobot` folder in File Explorer, right-click an empty area and choose **Open in Terminal**, or open it as a folder in VS Code and use Terminal > New Terminal.
2. Execute these PowerShell commands in the folder that contains `main.py`:

```powershell
py --version
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -c "import pygame; print(pygame.version.ver)"
.\.venv\Scripts\python.exe main.py
```

This does not require changing your PowerShell execution policy or activating the environment. If the default Python is incompatible with the Pygame wheel, use `py -3.12 -m venv .venv` with Python 3.12 installed (delete/recreate only this project's `.venv` if needed). The project also works with `python` in place of `py` if the launcher is missing but Python is installed.

## Files

- `main.py`: interactive Pygame GUI, editable grid, live state visualization, result comparison and screenshots.
- `search.py`: eight search algorithms and four maps; no third-party dependency.
- `experiments.py`: runs the 24 mandatory experiments and writes CSV.
- `test_search.py`: eight automated tests including all 24 runs, repeatability, route validity, and an independent cost-optimality check.
- `requirements.txt`: Python library dependency.
- `sample_results.csv`: example measurements from a real reference run. Generate your own measurements for submission.
- `LAB_RECORD.md`: suggested written lab record and screenshot checklist.

## Using the simulator

At launch the first experimental run is selected. Click **Start search** and wait for the result. The app explores positions in blue. The robot icon is the position of the current search state, not an actual physical robot trajectory until **Replay route**. Gold marks the successful path, and a green check indicates a cleaned target in the currently displayed state. The visible explored cells are a projection of full states onto positions; more than one full state can have the same position.

- **Next run / Prev run:** cycle through the 24 predefined experiments. This loads the map, algorithm, seed and step cap for each run.
- **Start search:** execute the selected algorithm. **Pause** halts rendering/execution until resumed. Space also starts or pauses; Escape exits.
- **Speed +/-:** reduce or accelerate search (does not change algorithm logic). Higher values help limit cases finish quickly. For 600 examined states at 20/sec, expect about 30 seconds of animation. Set a higher speed to shorten this.
- **Edit grid:** select Wall, Floor 1, Carpet 3, Rough 5, Dirt or Robot start, then left-click cells. Right-click restores normal floor and removes dirt. Select Blank grid to design a new environment. Use the preset buttons to load existing layouts.
- **Step cap:** upper bound on examined states. The run automatically stops at this bound if not already solved. This prevents cyclic tree searches and random walks from freezing the GUI.
- **Seed:** used only by pseudorandom search. The same map, seed and limit reproduce the same moves. Random search uses OS-backed randomness.
- **Reset search:** clear traces without deleting the map.
- **Replay route:** animate a successful solution from the start to all dirt cells.
- **Save screenshot / F12:** save a PNG inside the project's `screenshots` folder. Save AFTER the status says SUCCESS or STEP LIMIT.
- **Compare results:** show the measurements from recorded GUI runs. Scroll or use the pagination controls.
- **Run all 24:** execute the predefined suite without animation; replaces the current GUI comparison log. This is useful for quickly generating the comparison table. Results are in `gui_results.csv`.

Search and replay are mutually exclusive. Changing algorithm, preset or search settings clears the previous visualization, so save the result image before changing them. Manual edits turn the currently selected experiment into a custom run. Pygame presents the original traversable grid as a known search model; "uninformed" means the searches have no goal-directed heuristic, not that walls are sensed by a physical robot.

## Run the automatic experiment suite

Open a separate PowerShell terminal in the project directory:

```powershell
.\.venv\Scripts\python.exe experiments.py
```

Expected: **20 SUCCESS and 4 STEP LIMIT** entries; the four capped cases are Random, Pseudorandom, BFS Tree and DFS Tree on the deliberately blocked map D. The random-run numbers vary; successful runs on A and B almost surely finish within the generous 10,000-state cap, but a stochastic failure is still possible. Rerun the suite if an unexpectedly long random walk reaches the cap. The CSV is written to `experiment_results.csv` next to the script. Open the file in Excel to compare the algorithms. Do not replace your actual measurements with the included sample results.

To verify correctness:

```powershell
.\.venv\Scripts\python.exe -m unittest -v
```

## Experiment schedule (all 24)

| Run | Algorithm | Map | Step cap | Expected result |
|---:|---|---|---:|---|
|1|Random|A|10000|Success|
|2|Random|B|10000|Success|
|3|Random|D|600|Step limit|
|4|Pseudorandom|A|10000|Success|
|5|Pseudorandom|B|10000|Success|
|6|Pseudorandom|D|600|Step limit|
|7|BFS tree|A|10000|Success|
|8|BFS tree|B|10000|Success|
|9|BFS tree|D|600|Step limit|
|10|BFS graph|A|10000|Success|
|11|BFS graph|B|10000|Success|
|12|BFS graph|C|10000|Success|
|13|DFS tree|A|10000|Success|
|14|DFS tree|B|10000|Success|
|15|DFS tree|D|600|Step limit|
|16|DFS graph|A|10000|Success|
|17|DFS graph|B|10000|Success|
|18|DFS graph|C|10000|Success|
|19|UCS|A|10000|Success, cost 4|
|20|UCS|B|10000|Success, cost 9|
|21|UCS|C|10000|Success, cost 14|
|22|IDS|A|10000|Success, depth 4|
|23|IDS|B|10000|Success, depth 5|
|24|IDS|C|10000|Success, depth 14|

All algorithms run on A and B, enabling like-for-like comparisons. D guarantees a demonstrable capped run because one dirt cell is unreachable; the accessible area has cycles. C is a solvable maze. The step cap counts examined states (including the starting state); it is not the number of robot moves. Infinite loops are not literally run forever.

## How to read the measurements

- **States examined:** count of emitted search states, including revisits and the initial state (the random variants examine one per position on their walk).
- **Unique states:** number of distinct `(position, remaining dirt)` pairs examined, not just cells.
- **Unique cells:** number of distinct positions visited during search.
- **Nodes generated:** total number of root/child entries added to the frontier or walk, including duplicates when appropriate.
- **Peak frontier:** maximum size of the frontier container (not memory in bytes).
- **Solution moves:** number of movement edges in the complete cleaning route.
- **Solution cost:** sum of floor entry costs for every movement; the robot's initial cell costs zero to occupy.
- **Depth limit:** last depth bound used by IDS; not applicable to other algorithms.
- **Search time (ms):** measured search computation time, excluding rendering, animation delay and paused time. Small timings vary from run to run. A time measurement is not a hardware-independent runtime guarantee.

When a run fails, complete-solution moves and cost are `-`. No path is claimed to solve the blocked map.

## Important expected observations

On map B, BFS graph (and BFS tree) finds 5 moves costing 13, whereas UCS finds 9 moves costing only 9 by using normal-cost cells. Both paths clean every target. This demonstrates BFS's shortest-in-moves property versus UCS's minimum total cost. IDS discovers minimum-depth solutions at limits 4, 5 and 14 on A, B and C. DFS graph may find a longer route than BFS; on C it finds 22 moves compared with BFS's 14 for the given neighbor order.

## Troubleshooting

- `No module named pygame`: install with the exact virtual environment Python used to run the program.
- `py is not recognized`: install Python or try `python --version` and `python -m venv .venv`.
- `No matching distribution found`: check that Python 3.11 or 3.12 (64-bit) is installed and create a fresh project virtual environment using `py -3.12 -m venv .venv`.
- `can't open file main.py`: use `Get-ChildItem` and change to the extracted folder containing the file.
- If the CSV is open in Excel, close Excel before rerunning the script to avoid a Windows file lock.
- The simulator uses a scalable/resizable window. If your screen has a small resolution, resize or maximize the window.
