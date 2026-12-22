"""Run all 24 required experiments, validate expectations and save CSV results."""
import csv
from pathlib import Path
from search import ALGORITHMS, Grid, experiments, solve, record

HERE = Path(__file__).resolve().parent

def main():
    rows = []
    for i, (algorithm, name, limit, seed) in enumerate(experiments(), 1):
        grid = Grid.preset(name)
        result = solve(grid, algorithm, limit, seed)
        row = record(grid, algorithm, limit, seed, result); rows.append(row)
        print(f"{i:02d} {algorithm:34} {name:20} {result.status:10} "
              f"examined={row['States examined']:5} moves={row['Solution moves']} cost={row['Solution cost']}")
    output = HERE / 'experiment_results.csv'
    with output.open('w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0])); writer.writeheader(); writer.writerows(rows)
    print(f'\nSaved {output}')
    failures = [r for r in rows if r['Status'] != ('STEP LIMIT' if r['Map'].startswith('D -') else 'SUCCESS')]
    if failures:
        print('Unexpected outcome(s):', failures)
        raise SystemExit(1)
    print('All 24 outcomes match the experimental requirements.')

if __name__ == '__main__': main()
