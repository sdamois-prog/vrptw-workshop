from __future__ import annotations

import argparse
from pathlib import Path

from program4_vrptw_improved import discover_default_instances, run_instance


def main() -> None:
    base_dir = Path(__file__).resolve().parents[1]
    data_dir = base_dir / 'data'

    parser = argparse.ArgumentParser(description='Batch runner for improved VRPTW heuristic on 50-customer and 200-customer instances.')
    parser.add_argument('instances', nargs='*', help='Optional explicit instance paths.')
    parser.add_argument('--max-seconds', type=float, default=15.0, help='Total time budget per instance.')
    parser.add_argument('--seed', type=int, default=0, help='Base seed.')
    args = parser.parse_args()

    if args.instances:
        paths = [Path(p) for p in args.instances]
    else:
        paths = discover_default_instances(data_dir)

    print('PROGRAM 4B - Improved VRPTW heuristic on benchmark instances')
    print('=' * 66)
    print(f'Time budget per instance: {args.max_seconds:.1f} seconds')
    print()
    print(f"{'Instance':20s} {'Cust':>5s} {'InitVeh':>8s} {'BestVeh':>8s} {'InitDist':>12s} {'BestDist':>12s}")
    print('-' * 72)
    for k, path in enumerate(paths):
        res = run_instance(path, max_seconds=args.max_seconds, seed=args.seed + k, quiet=True)
        print(
            f"{res['instance']:20s} {res['customers']:5d} {res['initial_vehicles']:8d} {res['improved_vehicles']:8d} "
            f"{res['initial_distance']:12.2f} {res['improved_distance']:12.2f}"
        )


if __name__ == '__main__':
    main()
