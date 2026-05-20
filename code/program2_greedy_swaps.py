from __future__ import annotations

from pathlib import Path

from common import Point, cycle_distance, plot_single_route, route_str, euclidean


POINTS = {
    0: Point(0, 0.0, 0.0, 'Depot'),
    1: Point(1, 2.0, 8.0),
    2: Point(2, 5.0, 3.0),
    3: Point(3, 8.0, 7.0),
    4: Point(4, 6.0, 1.0),
}


def greedy_route(points: dict[int, Point], depot: int = 0) -> list[int]:
    remaining = set(points) - {depot}
    current = depot
    route: list[int] = []
    while remaining:
        nxt = min(remaining, key=lambda j: euclidean(points[current], points[j]))
        route.append(nxt)
        remaining.remove(nxt)
        current = nxt
    return route


def best_swap_local_search(route: list[int], points: dict[int, Point], depot: int = 0) -> tuple[list[int], list[tuple[list[int], float]]]:
    current = route[:]
    history = [(current[:], cycle_distance(current, points, depot))]

    while True:
        base_distance = cycle_distance(current, points, depot)
        best_distance = base_distance
        best_route = current[:]

        for i in range(len(current) - 1):
            for j in range(i + 1, len(current)):
                candidate = current[:]
                candidate[i], candidate[j] = candidate[j], candidate[i]
                cand_distance = cycle_distance(candidate, points, depot)
                if cand_distance + 1e-9 < best_distance:
                    best_distance = cand_distance
                    best_route = candidate

        if best_distance + 1e-9 < base_distance:
            current = best_route
            history.append((current[:], best_distance))
        else:
            break

    return current, history


def main() -> None:
    print('PROGRAM 2 - Greedy construction + swap improvement')
    print('=' * 58)

    greedy = greedy_route(POINTS)
    greedy_distance = cycle_distance(greedy, POINTS)
    print(f'Greedy route : {route_str(greedy)}')
    print(f'Greedy distance = {greedy_distance:.2f}\n')

    improved, history = best_swap_local_search(greedy, POINTS)
    improved_distance = cycle_distance(improved, POINTS)

    print('Improvement history')
    print('-' * 58)
    for step, (route, dist) in enumerate(history):
        print(f'Step {step}: {route_str(route):26s}  distance = {dist:6.2f}')

    print('\nFinal locally improved route')
    print('-' * 58)
    print(route_str(improved))
    print(f'Total distance = {improved_distance:.2f}')
    print(f'Improvement = {greedy_distance - improved_distance:.2f}')

    out_dir = Path(__file__).resolve().parents[1]
    plot_single_route(
        POINTS,
        greedy,
        out_dir / 'figures' / 'program2_greedy_route.png',
        title=f'Program 2 greedy route (distance = {greedy_distance:.2f})',
    )
    plot_single_route(
        POINTS,
        improved,
        out_dir / 'figures' / 'program2_improved_route.png',
        title=f'Program 2 improved route (distance = {improved_distance:.2f})',
    )


if __name__ == '__main__':
    main()
