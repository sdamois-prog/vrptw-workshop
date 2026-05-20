from __future__ import annotations

import argparse
import math
import random
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Sequence

from common import Point, plot_multi_routes
from program3_vrptw_50 import Customer, euclidean, parse_solomon, route_stats, solution_stats


EPS = 1e-9

def plot_routes(routes, customers, title="", save_path=None):
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(10, 8))

    depot = customers[0]
    ax.scatter([depot.x], [depot.y], s=160, marker="s", label="Depot")

    xs = [c.x for i, c in customers.items() if i != 0]
    ys = [c.y for i, c in customers.items() if i != 0]
    ax.scatter(xs, ys, s=25, alpha=0.8, label="Customers")

    for i, c in customers.items():
        ax.text(c.x + 0.5, c.y + 0.5, str(i), fontsize=7)

    cmap = plt.get_cmap("tab20")
    for r_idx, route in enumerate(routes):
        color = cmap(r_idx % 20)
        full_route = [0] + route + [0]
        x_path = [customers[i].x for i in full_route]
        y_path = [customers[i].y for i in full_route]
        ax.plot(x_path, y_path, "-", linewidth=2, color=color, label=f"Route {r_idx+1}")

    ax.set_title(title)
    ax.set_xlabel("x")
    ax.set_ylabel("y")
    ax.grid(True, alpha=0.3)
    ax.legend(fontsize=8, loc="best")
    fig.tight_layout()

    if save_path:
        fig.savefig(save_path, dpi=180, bbox_inches="tight")
    plt.show()
    
def objective(routes: Sequence[Sequence[int]], customers: dict[int, Customer], capacity: int) -> tuple[int, float]:
    stats = solution_stats(routes, customers, capacity)
    if not stats['feasible']:
        return (10**9, 10**18)
    return (stats['vehicles'], stats['distance'])


class VRPTWSolver:
    def __init__(
        self,
        customers: dict[int, Customer],
        capacity: int,
        seed: int = 0,
    ) -> None:
        self.customers = customers
        self.capacity = capacity
        self.depot = 0
        self.random = random.Random(seed)
        self.points = {idx: Point(idx, c.x, c.y, c.label) for idx, c in customers.items()}

    def feasible_route(self, route: Sequence[int]) -> bool:
        return route_stats(route, self.customers, self.capacity)['feasible']

    def route_distance(self, route: Sequence[int]) -> float:
        return route_stats(route, self.customers, self.capacity)['distance']

    def _candidate_score(self, current: int, cid: int, time_now: float, load: int) -> tuple[float, float, float, int]:
        c = self.customers[cid]
        travel = euclidean(self.customers[current], c)
        arrival = time_now + travel
        start = max(arrival, c.ready)
        slack = c.due - start
        return (travel + 0.05 * max(0.0, c.ready - arrival), slack, c.due, cid)

    def construct_solution(self, randomized: bool = True, alpha: int = 3) -> list[list[int]]:
        remaining = set(self.customers) - {self.depot}
        routes: list[list[int]] = []
        dep = self.customers[self.depot]

        while remaining:
            route: list[int] = []
            current = self.depot
            time_now = 0.0
            load = 0

            while True:
                candidates: list[tuple[tuple[float, float, float, int], int, float, int]] = []
                for cid in remaining:
                    nxt = self.customers[cid]
                    if load + nxt.demand > self.capacity:
                        continue
                    travel = euclidean(self.customers[current], nxt)
                    arrival = time_now + travel
                    start = max(arrival, nxt.ready)
                    departure = start + nxt.service
                    if start > nxt.due + EPS:
                        continue
                    if departure + euclidean(nxt, dep) > dep.due + EPS:
                        continue
                    score = self._candidate_score(current, cid, time_now, load)
                    candidates.append((score, cid, departure, load + nxt.demand))

                if not candidates:
                    break

                candidates.sort(key=lambda x: x[0])
                pick_from = candidates[: max(1, min(alpha, len(candidates)))] if randomized else candidates[:1]
                _, chosen, departure, new_load = self.random.choice(pick_from) if randomized else pick_from[0]
                route.append(chosen)
                remaining.remove(chosen)
                current = chosen
                time_now = departure
                load = new_load

            if not route:
                # fallback: force a single feasible customer on its own route
                singletons = []
                for cid in remaining:
                    if self.feasible_route([cid]):
                        singletons.append(cid)
                if not singletons:
                    raise RuntimeError('Could not build a feasible route from remaining customers.')
                chosen = min(singletons, key=lambda cid: self.customers[cid].due)
                route = [chosen]
                remaining.remove(chosen)

            routes.append(route)

        return routes

    def best_initial_solution(self, time_budget: float) -> list[list[int]]:
        deadline = time.perf_counter() + max(0.1, time_budget)
        best: list[list[int]] | None = None
        best_obj = (10**9, 10**18)
        tries = 0
        while time.perf_counter() < deadline:
            alpha = 1 if tries == 0 else self.random.choice([2, 3, 4])
            randomized = tries != 0
            cand = self.construct_solution(randomized=randomized, alpha=alpha)
            cand_obj = objective(cand, self.customers, self.capacity)
            if cand_obj < best_obj:
                best = cand
                best_obj = cand_obj
            tries += 1
        assert best is not None
        return best

    def try_two_opt(self, routes: list[list[int]]) -> tuple[bool, list[list[int]]]:
        current_obj = objective(routes, self.customers, self.capacity)
        best_routes = routes
        best_obj = current_obj
        for r_idx, route in enumerate(routes):
            n = len(route)
            for i in range(n - 1):
                for j in range(i + 1, n):
                    cand_route = route[:i] + list(reversed(route[i:j + 1])) + route[j + 1:]
                    if not self.feasible_route(cand_route):
                        continue
                    cand = [r[:] for r in routes]
                    cand[r_idx] = cand_route
                    cand_obj = objective(cand, self.customers, self.capacity)
                    if cand_obj < best_obj:
                        best_obj = cand_obj
                        best_routes = cand
        return (best_obj < current_obj, best_routes)

    def try_relocate(self, routes: list[list[int]]) -> tuple[bool, list[list[int]]]:
        current_obj = objective(routes, self.customers, self.capacity)
        best_routes = routes
        best_obj = current_obj
        for a in range(len(routes)):
            route_a = routes[a]
            for i, cust in enumerate(route_a):
                reduced_a = route_a[:i] + route_a[i + 1:]
                if reduced_a and not self.feasible_route(reduced_a):
                    continue
                for b in range(len(routes)):
                    for pos in range(len(routes[b]) + 1):
                        if a == b and (pos == i or pos == i + 1):
                            continue
                        if a == b:
                            base = route_a[:i] + route_a[i + 1:]
                            cand_b = base[:pos] + [cust] + base[pos:]
                            if not self.feasible_route(cand_b):
                                continue
                            cand = [r[:] for r in routes]
                            cand[a] = cand_b
                        else:
                            cand_b = routes[b][:pos] + [cust] + routes[b][pos:]
                            if not self.feasible_route(cand_b):
                                continue
                            cand = [r[:] for r in routes]
                            cand[a] = reduced_a
                            cand[b] = cand_b
                            if cand[a] == []:
                                del cand[a]
                        cand_obj = objective(cand, self.customers, self.capacity)
                        if cand_obj < best_obj:
                            best_obj = cand_obj
                            best_routes = cand
        return (best_obj < current_obj, best_routes)

    def try_swap(self, routes: list[list[int]]) -> tuple[bool, list[list[int]]]:
        current_obj = objective(routes, self.customers, self.capacity)
        best_routes = routes
        best_obj = current_obj
        for a in range(len(routes) - 1):
            for b in range(a + 1, len(routes)):
                route_a = routes[a]
                route_b = routes[b]
                for i in range(len(route_a)):
                    for j in range(len(route_b)):
                        cand_a = route_a[:]
                        cand_b = route_b[:]
                        cand_a[i], cand_b[j] = cand_b[j], cand_a[i]
                        if not self.feasible_route(cand_a) or not self.feasible_route(cand_b):
                            continue
                        cand = [r[:] for r in routes]
                        cand[a] = cand_a
                        cand[b] = cand_b
                        cand_obj = objective(cand, self.customers, self.capacity)
                        if cand_obj < best_obj:
                            best_obj = cand_obj
                            best_routes = cand
        return (best_obj < current_obj, best_routes)

    def try_route_elimination(self, routes: list[list[int]]) -> tuple[bool, list[list[int]]]:
        current_obj = objective(routes, self.customers, self.capacity)
        ordered = sorted(enumerate(routes), key=lambda x: (len(x[1]), self.route_distance(x[1])))
        for idx, route in ordered:
            remaining_routes = [r[:] for k, r in enumerate(routes) if k != idx]
            customers_to_insert = route[:]
            success = True
            for cust in customers_to_insert:
                placed = False
                best_cand = None
                best_obj = (10**9, 10**18)
                for b in range(len(remaining_routes)):
                    for pos in range(len(remaining_routes[b]) + 1):
                        cand_route = remaining_routes[b][:pos] + [cust] + remaining_routes[b][pos:]
                        if not self.feasible_route(cand_route):
                            continue
                        cand = [r[:] for r in remaining_routes]
                        cand[b] = cand_route
                        cand_obj = objective(cand, self.customers, self.capacity)
                        if cand_obj < best_obj:
                            best_obj = cand_obj
                            best_cand = cand
                if best_cand is None:
                    success = False
                    break
                remaining_routes = best_cand
            if success:
                cand_obj = objective(remaining_routes, self.customers, self.capacity)
                if cand_obj < current_obj:
                    return True, remaining_routes
        return False, routes

    def perturb(self, routes: list[list[int]]) -> list[list[int]]:
        cand = [r[:] for r in routes]
        if len(cand) >= 2 and self.random.random() < 0.5:
            a, b = self.random.sample(range(len(cand)), 2)
            if cand[a] and cand[b]:
                i = self.random.randrange(len(cand[a]))
                j = self.random.randrange(len(cand[b]))
                cand[a][i], cand[b][j] = cand[b][j], cand[a][i]
                if self.feasible_route(cand[a]) and self.feasible_route(cand[b]):
                    return [r for r in cand if r]
        a = self.random.randrange(len(cand))
        if cand[a]:
            i = self.random.randrange(len(cand[a]))
            cust = cand[a].pop(i)
            if not cand[a]:
                del cand[a]
            if cand:
                order = list(range(len(cand)))
                self.random.shuffle(order)
                for b in order:
                    positions = list(range(len(cand[b]) + 1))
                    self.random.shuffle(positions)
                    for pos in positions:
                        test = cand[b][:pos] + [cust] + cand[b][pos:]
                        if self.feasible_route(test):
                            cand[b] = test
                            return [r for r in cand if r]
            return routes
        return routes

    def local_search(self, routes: list[list[int]], max_seconds: float) -> tuple[list[list[int]], list[tuple[float, int, float]]]:
        start = time.perf_counter()
        deadline = start + max_seconds
        current = [r[:] for r in routes]
        best = [r[:] for r in routes]
        best_obj = objective(best, self.customers, self.capacity)
        history = [(0.0, best_obj[0], best_obj[1])]
        stagnant_rounds = 0

        while time.perf_counter() < deadline:
            improved = False
            for op in (self.try_route_elimination, self.try_relocate, self.try_two_opt, self.try_swap):
                if time.perf_counter() >= deadline:
                    break
                ok, cand = op(current)
                if ok:
                    current = cand
                    cur_obj = objective(current, self.customers, self.capacity)
                    history.append((time.perf_counter() - start, cur_obj[0], cur_obj[1]))
                    improved = True
                    stagnant_rounds = 0
                    if cur_obj < best_obj:
                        best = [r[:] for r in current]
                        best_obj = cur_obj
                    break
            if not improved:
                stagnant_rounds += 1
                # Keep exploring until the time limit: if we get stuck, perturb and try again.
                if time.perf_counter() < deadline:
                    perturbed = self.perturb(best if stagnant_rounds >= 2 else current)
                    if objective(perturbed, self.customers, self.capacity)[0] < 10**9:
                        current = perturbed
                    stagnant_rounds = 0
                else:
                    break

        return best, history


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
        print(f'          load={rstats["load"]:3d}, finish={rstats["finish_time"]:7.2f}, distance={rstats["distance"]:7.2f}')
    print()
    


def run_instance(path: Path, max_seconds: float, seed: int, figure_prefix: str | None = None, quiet: bool = False) -> dict:
    capacity, customers = parse_solomon(path)
    solver = VRPTWSolver(customers, capacity, seed=seed)

    init_budget = max(0.5, 0.25 * max_seconds)
    improve_budget = max(0.5, max_seconds - init_budget)

    initial = solver.best_initial_solution(init_budget)
    improved, history = solver.local_search(initial, improve_budget)

    initial_stats = solution_stats(initial, customers, capacity)
    improved_stats = solution_stats(improved, customers, capacity)

    if not quiet:
        print(f'Instance: {path.name}')
        print(f'Customers: {len(customers) - 1}')
        print(f'Capacity:  {capacity}')
        print(f'Initial-construction budget: {init_budget:.2f}s')
        print(f'Improvement budget:          {improve_budget:.2f}s')
        print()
        print_solution('Initial solution', initial, customers, capacity)
        print_solution('Improved solution', improved, customers, capacity)
        print('Improvement history (time, vehicles, distance)')
        for t, v, d in history:
            print(f'  t={t:6.2f}s   vehicles={v:3d}   distance={d:9.2f}')
        print()

    if figure_prefix:
        base_dir = Path(__file__).resolve().parents[1]
        plot_multi_routes(
            solver.points,
            initial,
            base_dir / 'figures' / f'{figure_prefix}_initial_routes.png',
            title=f'{path.stem}: initial solution',
        )
        plot_multi_routes(
            solver.points,
            improved,
            base_dir / 'figures' / f'{figure_prefix}_improved_routes.png',
            title=f'{path.stem}: improved solution',
        )

    return {
        'instance': path.name,
        'customers': len(customers) - 1,
        'capacity': capacity,
        'initial_vehicles': initial_stats['vehicles'],
        'initial_distance': initial_stats['distance'],
        'improved_vehicles': improved_stats['vehicles'],
        'improved_distance': improved_stats['distance'],
        'history': history,
    }


def discover_default_instances(data_dir: Path) -> list[Path]:
    preferred = [data_dir / f'C1_2_{i}.TXT' for i in range(1, 6)]
    existing = [p for p in preferred if p.exists()]
    if existing:
        return existing
    fallback = [data_dir / 'R101_first50.txt']
    existing = [p for p in fallback if p.exists()]
    if existing:
        return existing
    return sorted(data_dir.glob('*.TXT')) + sorted(data_dir.glob('*_first50.txt'))


def main() -> None:
    base_dir = Path(__file__).resolve().parents[1]
    data_dir = base_dir / 'data'

    parser = argparse.ArgumentParser(description='Improved VRPTW heuristic for 50-customer and 200-customer benchmark instances.')
    parser.add_argument('instance', nargs='?', default=None, help='Path to a Solomon/Gehring-Homberger instance file.')
    parser.add_argument('--max-seconds', type=float, default=15.0, help='Total wall-clock time budget.')
    parser.add_argument('--seed', type=int, default=0, help='Random seed for randomized construction and perturbation.')
    parser.add_argument('--figure-prefix', type=str, default=None, help='Prefix for saved route figures.')
    parser.add_argument('--quiet', action='store_true', help='Print only the final summary line.')
#   parser.add_argument("instance", help="Path to Solomon instance file")
#   parser.add_argument("--max-seconds", type=float, default=30.0)
    parser.add_argument("--plot-computed", action="store_true")
    parser.add_argument("--plot-reference", type=str, default="")
    parser.add_argument("--save-prefix", type=str, default="")
    args = parser.parse_args()

    if args.instance is None:
        instances = discover_default_instances(data_dir)
        if not instances:
            raise SystemExit('No instance files found in the data directory.')
        path = instances[0]
    else:
        path = Path(args.instance)
    
    result = run_instance(path, args.max_seconds, args.seed, args.figure_prefix, quiet=args.quiet)
    if args.quiet:
        gain_v = result['initial_vehicles'] - result['improved_vehicles']
        gain_d = result['initial_distance'] - result['improved_distance']
        print(
            f"{result['instance']} customers={result['customers']} "
            f"init=({result['initial_vehicles']},{result['initial_distance']:.2f}) "
            f"best=({result['improved_vehicles']},{result['improved_distance']:.2f}) "
            f"gain=({gain_v},{gain_d:.2f})"
        )

if __name__ == '__main__':
    main()
