from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import argparse
import math
import time
from typing import Sequence

from common import Point, plot_multi_routes


@dataclass(frozen=True)
class Customer(Point):
    demand: int = 0
    ready: float = 0.0
    due: float = math.inf
    service: float = 0.0


def euclidean(a: Customer, b: Customer) -> float:
    return math.hypot(a.x - b.x, a.y - b.y)


def parse_solomon(path: str | Path) -> tuple[int, dict[int, Customer]]:
    lines = [line.strip() for line in Path(path).read_text().splitlines() if line.strip()]

    capacity = None
    customers: dict[int, Customer] = {}

    for i, line in enumerate(lines):
        if line.startswith('NUMBER') and i + 1 < len(lines):
            parts = lines[i + 1].split()
            if len(parts) >= 2:
                capacity = int(parts[1])
        if line.startswith('CUST NO.'):
            for row in lines[i + 1:]:
                parts = row.split()
                if len(parts) != 7:
                    continue
                idx, x, y, demand, ready, due, service = parts
                idx_i = int(idx)
                customers[idx_i] = Customer(
                    idx=idx_i,
                    x=float(x),
                    y=float(y),
                    label=str(idx_i),
                    demand=int(demand),
                    ready=float(ready),
                    due=float(due),
                    service=float(service),
                )
            break

    if capacity is None:
        raise ValueError('Could not parse vehicle capacity.')
    if 0 not in customers:
        raise ValueError('Depot node 0 not found.')
    return capacity, customers


def route_stats(route: Sequence[int], customers: dict[int, Customer], capacity: int, depot: int = 0) -> dict:
    dep = customers[depot]
    time_now = 0.0
    load = 0
    distance = 0.0
    current = depot

    for cid in route:
        nxt = customers[cid]
        travel = euclidean(customers[current], nxt)
        arrival = time_now + travel
        start = max(arrival, nxt.ready)
        if start > nxt.due + 1e-9:
            return {'feasible': False}
        load += nxt.demand
        if load > capacity:
            return {'feasible': False}
        distance += travel
        time_now = start + nxt.service
        current = cid

    back = euclidean(customers[current], dep)
    distance += back
    time_now += back
    if time_now > dep.due + 1e-9:
        return {'feasible': False}

    return {
        'feasible': True,
        'distance': distance,
        'finish_time': time_now,
        'load': load,
    }


def solution_stats(routes: Sequence[Sequence[int]], customers: dict[int, Customer], capacity: int) -> dict:
    total = 0.0
    for route in routes:
        stats = route_stats(route, customers, capacity)
        if not stats['feasible']:
            return {'feasible': False}
        total += stats['distance']
    return {'feasible': True, 'distance': total, 'vehicles': len(routes)}


def build_greedy_solution(customers: dict[int, Customer], capacity: int, depot: int = 0) -> list[list[int]]:
    remaining = set(customers) - {depot}
    routes: list[list[int]] = []
    dep = customers[depot]

    while remaining:
        route: list[int] = []
        current = depot
        time_now = 0.0
        load = 0

        while True:
            feasible_choices = []
            for cid in remaining:
                nxt = customers[cid]
                travel = euclidean(customers[current], nxt)
                arrival = time_now + travel
                start = max(arrival, nxt.ready)
                departure = start + nxt.service
                if start > nxt.due + 1e-9:
                    continue
                if load + nxt.demand > capacity:
                    continue
                if departure + euclidean(nxt, dep) > dep.due + 1e-9:
                    continue
                # nearest feasible neighbor, with earlier due time as tie-breaker
                score = (travel, nxt.due, nxt.ready, cid)
                feasible_choices.append((score, cid, departure))

            if not feasible_choices:
                break

            _, chosen, departure = min(feasible_choices, key=lambda x: x[0])
            route.append(chosen)
            remaining.remove(chosen)
            load += customers[chosen].demand
            time_now = departure
            current = chosen

        if not route:
            raise RuntimeError('Greedy builder could not extend a route from the depot.')
        routes.append(route)

    return routes


def improve_by_swaps(
    routes: list[list[int]],
    customers: dict[int, Customer],
    capacity: int,
    max_seconds: float = 15.0,
) -> tuple[list[list[int]], list[tuple[float, int]]]:
    start = time.perf_counter()
    current = [r[:] for r in routes]
    current_total = solution_stats(current, customers, capacity)['distance']
    history = [(current_total, len(current))]

    while time.perf_counter() - start < max_seconds:
        best_improvement = 0.0
        best_routes = None

        # Intra-route swaps
        for r_idx, route in enumerate(current):
            base_stats = route_stats(route, customers, capacity)
            for i in range(len(route) - 1):
                for j in range(i + 1, len(route)):
                    candidate_route = route[:]
                    candidate_route[i], candidate_route[j] = candidate_route[j], candidate_route[i]
                    cand_stats = route_stats(candidate_route, customers, capacity)
                    if not cand_stats['feasible']:
                        continue
                    improvement = base_stats['distance'] - cand_stats['distance']
                    if improvement > best_improvement + 1e-9:
                        temp = [r[:] for r in current]
                        temp[r_idx] = candidate_route
                        best_improvement = improvement
                        best_routes = temp
                    if time.perf_counter() - start >= max_seconds:
                        break
                if time.perf_counter() - start >= max_seconds:
                    break
            if time.perf_counter() - start >= max_seconds:
                break

        # Inter-route customer swaps
        if time.perf_counter() - start < max_seconds:
            for a in range(len(current) - 1):
                route_a = current[a]
                base_a = route_stats(route_a, customers, capacity)
                for b in range(a + 1, len(current)):
                    route_b = current[b]
                    base_b = route_stats(route_b, customers, capacity)
                    for i in range(len(route_a)):
                        for j in range(len(route_b)):
                            cand_a = route_a[:]
                            cand_b = route_b[:]
                            cand_a[i], cand_b[j] = cand_b[j], cand_a[i]
                            stats_a = route_stats(cand_a, customers, capacity)
                            if not stats_a['feasible']:
                                continue
                            stats_b = route_stats(cand_b, customers, capacity)
                            if not stats_b['feasible']:
                                continue
                            improvement = (base_a['distance'] + base_b['distance']) - (stats_a['distance'] + stats_b['distance'])
                            if improvement > best_improvement + 1e-9:
                                temp = [r[:] for r in current]
                                temp[a] = cand_a
                                temp[b] = cand_b
                                best_improvement = improvement
                                best_routes = temp
                            if time.perf_counter() - start >= max_seconds:
                                break
                        if time.perf_counter() - start >= max_seconds:
                            break
                    if time.perf_counter() - start >= max_seconds:
                        break
                if time.perf_counter() - start >= max_seconds:
                    break

        if best_routes is None:
            break

        current = best_routes
        current_total -= best_improvement
        history.append((current_total, len(current)))

    return current, history


def print_solution(title: str, routes: Sequence[Sequence[int]], customers: dict[int, Customer], capacity: int) -> None:
    stats = solution_stats(routes, customers, capacity)
    print(title)
    print('-' * len(title))
    print(f'Feasible: {stats["feasible"]}')
    print(f'Number of vehicles/routes: {stats["vehicles"]}')
    print(f'Total distance: {stats["distance"]:.2f}')
    for idx, route in enumerate(routes, start=1):
        rstats = route_stats(route, customers, capacity)
        route_text = ' -> '.join(map(str, [0, *route, 0]))
        print(f'Route {idx:2d}: {route_text}')
        print(f'          load={rstats["load"]:3d}, finish={rstats["finish_time"]:6.2f}, distance={rstats["distance"]:6.2f}')
    print()


def main() -> None:
    base_dir = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(
        description='Run the greedy-plus-swaps VRPTW heuristic on a Solomon/Gehring-Homberger style instance.'
    )
    parser.add_argument(
        'instance',
        nargs='?',
        default=str(base_dir / 'data' / 'R101_first50.txt'),
        help='Path to an instance file. Defaults to data/R101_first50.txt.',
    )
    parser.add_argument('--max-seconds', type=float, default=15.0, help='Swap-improvement time budget.')
    parser.add_argument('--figure-prefix', default='program3', help='Prefix for saved route figures.')
    args = parser.parse_args()

    data_path = Path(args.instance)
    capacity, customers = parse_solomon(data_path)

    print('PROGRAM 3 - Greedy VRPTW solution + swap improvement')
    print('=' * 62)
    print(f'Input file: {data_path.name}')
    print(f'Customers: {len(customers) - 1}')
    print(f'Capacity:  {capacity}')
    print(f'Time limit: {args.max_seconds:.1f} seconds')
    print()

    initial = build_greedy_solution(customers, capacity)
    improved, history = improve_by_swaps(initial, customers, capacity, max_seconds=args.max_seconds)

    print_solution('Initial greedy solution', initial, customers, capacity)
    print('Distance history')
    print('----------------')
    for step, (dist, vehicles) in enumerate(history):
        print(f'Step {step:2d}: vehicles = {vehicles:2d}, total distance = {dist:8.2f}')
    print()
    print_solution('Improved solution after swaps', improved, customers, capacity)

    points = {idx: Point(idx, c.x, c.y, c.label) for idx, c in customers.items()}
    plot_multi_routes(
        points,
        initial,
        base_dir / 'figures' / f'{args.figure_prefix}_initial_routes.png',
        title=f'{data_path.stem} initial greedy VRPTW solution',
    )
    plot_multi_routes(
        points,
        improved,
        base_dir / 'figures' / f'{args.figure_prefix}_improved_routes.png',
        title=f'{data_path.stem} improved VRPTW solution after swaps',
    )


if __name__ == '__main__':
    main()
