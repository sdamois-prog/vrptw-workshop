from __future__ import annotations

import itertools
from pathlib import Path

from common import Point, cycle_distance, plot_single_route, route_str


POINTS = {
    0: Point(0, 0.0, 0.0, 'Depot'),
    1: Point(1, 2.0, 8.0),
    2: Point(2, 5.0, 3.0),
    3: Point(3, 8.0, 7.0),
    4: Point(4, 6.0, 1.0),
}


def main() -> None:
    customers = [1, 2, 3, 4]
    permutations = list(itertools.permutations(customers))

    print('PROGRAM 1 - Exhaustive search on 4 deliveries')
    print('=' * 58)
    print(f'Number of candidate routes: {len(permutations)} = 4!')
    print()

    scored = []
    for order in permutations:
        length = cycle_distance(order, POINTS)
        scored.append((length, order))
        print(f'{route_str(order):26s}  distance = {length:6.2f}')

    best_length, best_order = min(scored, key=lambda x: x[0])
    print('\nBest route found by brute force')
    print('-' * 58)
    print(route_str(best_order))
    print(f'Total distance = {best_length:.2f}')

    out_dir = Path(__file__).resolve().parents[1]
    plot_single_route(
        POINTS,
        best_order,
        out_dir / 'figures' / 'program1_best_route.png',
        title=f'Program 1 best route (distance = {best_length:.2f})',
    )


if __name__ == '__main__':
    main()
