from __future__ import annotations

import argparse
import math
import random
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Sequence

EPS = 1e-9


@dataclass(frozen=True)
class Customer:
    idx: int
    x: float
    y: float
    label: str = ""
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
        if line.startswith("NUMBER") and i + 1 < len(lines):
            parts = lines[i + 1].split()
            if len(parts) >= 2:
                capacity = int(parts[1])
        if line.startswith("CUST NO."):
            for row in lines[i + 1 :]:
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
        raise ValueError("Could not parse vehicle capacity.")
    if 0 not in customers:
        raise ValueError("Depot node 0 not found.")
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
        if start > nxt.due + EPS:
            return {"feasible": False}
        load += nxt.demand
        if load > capacity:
            return {"feasible": False}
        distance += travel
        time_now = start + nxt.service
        current = cid

    back = euclidean(customers[current], dep)
    distance += back
    time_now += back
    if time_now > dep.due + EPS:
        return {"feasible": False}

    return {
        "feasible": True,
        "distance": distance,
        "finish_time": time_now,
        "load": load,
    }


def solution_stats(routes: Sequence[Sequence[int]], customers: dict[int, Customer], capacity: int) -> dict:
    total = 0.0
    for route in routes:
        stats = route_stats(route, customers, capacity)
        if not stats["feasible"]:
            return {"feasible": False, "vehicles": 10**9, "distance": 10**18}
        total += stats["distance"]
    return {"feasible": True, "distance": total, "vehicles": len(routes)}


def objective(routes: Sequence[Sequence[int]], customers: dict[int, Customer], capacity: int) -> tuple[int, float]:
    stats = solution_stats(routes, customers, capacity)
    if not stats["feasible"]:
        return (10**9, 10**18)
    return (stats["vehicles"], stats["distance"])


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
                if start > nxt.due + EPS:
                    continue
                if load + nxt.demand > capacity:
                    continue
                if departure + euclidean(nxt, dep) > dep.due + EPS:
                    continue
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
            raise RuntimeError("Greedy builder could not extend a route from the depot.")
        routes.append(route)

    return routes


def improve_by_simple_swaps(
    routes: list[list[int]],
    customers: dict[int, Customer],
    capacity: int,
    max_seconds: float,
) -> tuple[list[list[int]], list[tuple[float, int, float]]]:
    start = time.perf_counter()
    current = [r[:] for r in routes]
    current_stats = solution_stats(current, customers, capacity)
    history = [(0.0, current_stats["vehicles"], current_stats["distance"])]

    while time.perf_counter() - start < max_seconds:
        best_improvement = 0.0
        best_routes = None

        for r_idx, route in enumerate(current):
            base_stats = route_stats(route, customers, capacity)
            for i in range(len(route) - 1):
                for j in range(i + 1, len(route)):
                    candidate_route = route[:]
                    candidate_route[i], candidate_route[j] = candidate_route[j], candidate_route[i]
                    cand_stats = route_stats(candidate_route, customers, capacity)
                    if not cand_stats["feasible"]:
                        continue
                    improvement = base_stats["distance"] - cand_stats["distance"]
                    if improvement > best_improvement + EPS:
                        temp = [r[:] for r in current]
                        temp[r_idx] = candidate_route
                        best_improvement = improvement
                        best_routes = temp
                if time.perf_counter() - start >= max_seconds:
                    break
            if time.perf_counter() - start >= max_seconds:
                break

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
                            if not stats_a["feasible"]:
                                continue
                            stats_b = route_stats(cand_b, customers, capacity)
                            if not stats_b["feasible"]:
                                continue
                            improvement = (base_a["distance"] + base_b["distance"]) - (
                                stats_a["distance"] + stats_b["distance"]
                            )
                            if improvement > best_improvement + EPS:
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

        if best_routes is None:
            break

        current = best_routes
        cur_stats = solution_stats(current, customers, capacity)
        history.append((time.perf_counter() - start, cur_stats["vehicles"], cur_stats["distance"]))

    return current, history


class ImprovedVRPTWSolver:
    def __init__(self, customers: dict[int, Customer], capacity: int, seed: int = 0) -> None:
        self.customers = customers
        self.capacity = capacity
        self.depot = 0
        self.random = random.Random(seed)

    def feasible_route(self, route: Sequence[int]) -> bool:
        return route_stats(route, self.customers, self.capacity)["feasible"]

    def route_distance(self, route: Sequence[int]) -> float:
        return route_stats(route, self.customers, self.capacity)["distance"]

    def insertion_cost(self, route: Sequence[int], pos: int, cust: int) -> float:
        expanded = [self.depot, *route, self.depot]
        left = expanded[pos]
        right = expanded[pos + 1]
        return (
            euclidean(self.customers[left], self.customers[cust])
            + euclidean(self.customers[cust], self.customers[right])
            - euclidean(self.customers[left], self.customers[right])
        )

    def best_insertion_for_customer(self, route: Sequence[int], cust: int) -> tuple[float, int] | None:
        best: tuple[float, int] | None = None
        for pos in range(len(route) + 1):
            cand = list(route[:pos]) + [cust] + list(route[pos:])
            if not self.feasible_route(cand):
                continue
            delta = self.insertion_cost(route, pos, cust)
            if best is None or delta < best[0]:
                best = (delta, pos)
        return best

    def construct_solution(self, randomized: bool = True, alpha: int = 3) -> list[list[int]]:
        remaining = set(self.customers) - {self.depot}
        routes: list[list[int]] = []

        while remaining:
            seed_cust = min(remaining, key=lambda cid: (self.customers[cid].due, cid))
            route = [seed_cust]
            remaining.remove(seed_cust)

            while remaining:
                candidates = []
                for cust in remaining:
                    best = self.best_insertion_for_customer(route, cust)
                    if best is None:
                        continue
                    delta, pos = best
                    slack = self.customers[cust].due - self.customers[cust].ready
                    score = delta + 0.01 * slack
                    candidates.append((score, delta, pos, cust))

                if not candidates:
                    break

                candidates.sort(key=lambda x: (x[0], x[3]))
                pick_index = 0
                if randomized and len(candidates) > 1:
                    pick_index = self.random.randrange(min(alpha, len(candidates)))
                _, _, pos, cust = candidates[pick_index]
                route.insert(pos, cust)
                remaining.remove(cust)

            routes.append(route)

        return routes

    def best_initial_solution(self, seconds_budget: float) -> list[list[int]]:
        deadline = time.perf_counter() + max(0.05, seconds_budget)
        best: list[list[int]] | None = None
        best_obj = (10**9, 10**18)
        tries = 0
        while time.perf_counter() < deadline:
            alpha = 1 if tries == 0 else self.random.choice([2, 3, 4])
            cand = self.construct_solution(randomized=(tries != 0), alpha=alpha)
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
                    cand_route = route[:i] + list(reversed(route[i : j + 1])) + route[j + 1 :]
                    if not self.feasible_route(cand_route):
                        continue
                    cand = [r[:] for r in routes]
                    cand[r_idx] = cand_route
                    cand_obj = objective(cand, self.customers, self.capacity)
                    if cand_obj < best_obj:
                        best_obj = cand_obj
                        best_routes = cand
        return best_obj < current_obj, best_routes

    def try_relocate(self, routes: list[list[int]]) -> tuple[bool, list[list[int]]]:
        current_obj = objective(routes, self.customers, self.capacity)
        best_routes = routes
        best_obj = current_obj
        for a in range(len(routes)):
            route_a = routes[a]
            for i, cust in enumerate(route_a):
                reduced_a = route_a[:i] + route_a[i + 1 :]
                if reduced_a and not self.feasible_route(reduced_a):
                    continue
                for b in range(len(routes)):
                    base_b = reduced_a if a == b else routes[b]
                    for pos in range(len(base_b) + 1):
                        if a == b and (pos == i or pos == i + 1):
                            continue
                        cand_b = base_b[:pos] + [cust] + base_b[pos:]
                        if not self.feasible_route(cand_b):
                            continue
                        cand = [r[:] for r in routes]
                        if a == b:
                            cand[a] = cand_b
                        else:
                            cand[a] = reduced_a
                            cand[b] = cand_b
                            cand = [r for r in cand if r]
                        cand_obj = objective(cand, self.customers, self.capacity)
                        if cand_obj < best_obj:
                            best_obj = cand_obj
                            best_routes = cand
        return best_obj < current_obj, best_routes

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
        return best_obj < current_obj, best_routes

    def try_route_elimination(self, routes: list[list[int]]) -> tuple[bool, list[list[int]]]:
        current_obj = objective(routes, self.customers, self.capacity)
        ordered = sorted(enumerate(routes), key=lambda x: (len(x[1]), self.route_distance(x[1])))
        for idx, route in ordered:
            remaining_routes = [r[:] for k, r in enumerate(routes) if k != idx]
            success = True
            for cust in route:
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
            if success and objective(remaining_routes, self.customers, self.capacity) < current_obj:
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
                if stagnant_rounds >= 2 and time.perf_counter() < deadline:
                    current = self.perturb(current)
                    stagnant_rounds = 0
                else:
                    break

        return best, history


def print_solution(title: str, routes: Sequence[Sequence[int]], customers: dict[int, Customer], capacity: int) -> None:
    stats = solution_stats(routes, customers, capacity)
    print(title)
    print("-" * len(title))
    print(f'Feasible: {stats["feasible"]}')
    print(f'Number of vehicles/routes: {stats["vehicles"]}')
    print(f'Total distance: {stats["distance"]:.2f}')
    for idx, route in enumerate(routes, start=1):
        rstats = route_stats(route, customers, capacity)
        route_text = " -> ".join(map(str, [0, *route, 0]))
        print(f'Route {idx:2d}: {route_text}')
        print(
            f'          load={rstats["load"]:3d}, finish={rstats["finish_time"]:7.2f}, '
            f'distance={rstats["distance"]:7.2f}'
        )
    print()


def print_history(title: str, history: Sequence[tuple[float, int, float]]) -> None:
    print(title)
    print("-" * len(title))
    for t, v, d in history:
        print(f'  t={t:6.2f}s   vehicles={v:3d}   distance={d:9.2f}')
    print()


def main() -> None:
    base_dir = Path(__file__).resolve().parents[1]
    default_instance = base_dir / "data" / "R101_first50.txt"

    parser = argparse.ArgumentParser(
        description="Compare the simple swap strategy from Program 3 with the improved Program 4 strategy on R101_first50."
    )
    parser.add_argument("instance", nargs="?", default=str(default_instance), help="Path to the instance file.")
    parser.add_argument("--swap-seconds", type=float, default=7.5, help="Time budget for the simple swap strategy.")
    parser.add_argument("--improved-seconds", type=float, default=15.0, help="Time budget for the improved strategy.")
    parser.add_argument("--seed", type=int, default=0, help="Random seed for the improved strategy.")
    parser.add_argument("--summary-only", action="store_true", help="Print only compact comparison lines.")
    args = parser.parse_args()

    path = Path(args.instance)
    capacity, customers = parse_solomon(path)

    greedy = build_greedy_solution(customers, capacity)
    greedy_stats = solution_stats(greedy, customers, capacity)

    swap_routes, swap_history = improve_by_simple_swaps(greedy, customers, capacity, args.swap_seconds)
    swap_stats = solution_stats(swap_routes, customers, capacity)

    solver = ImprovedVRPTWSolver(customers, capacity, seed=args.seed)
    init_budget = max(0.5, 0.25 * args.improved_seconds)
    improve_budget = max(0.5, args.improved_seconds - init_budget)
    improved_initial = solver.best_initial_solution(init_budget)
    improved_routes, improved_history = solver.local_search(improved_initial, improve_budget)
    improved_initial_stats = solution_stats(improved_initial, customers, capacity)
    improved_stats = solution_stats(improved_routes, customers, capacity)

    if args.summary_only:
        print(f"Instance: {path.name}")
        print(f"Greedy start          : vehicles={greedy_stats['vehicles']:2d}, distance={greedy_stats['distance']:.2f}")
        print(f"Simple swap result    : vehicles={swap_stats['vehicles']:2d}, distance={swap_stats['distance']:.2f}")
        print(f"Improved start        : vehicles={improved_initial_stats['vehicles']:2d}, distance={improved_initial_stats['distance']:.2f}")
        print(f"Improved final result : vehicles={improved_stats['vehicles']:2d}, distance={improved_stats['distance']:.2f}")
        return

    print(f"Instance: {path.name}")
    print(f"Customers: {len(customers) - 1}")
    print(f"Capacity:  {capacity}")
    print()

    print_solution("Common greedy starting solution (used for the simple-swap baseline)", greedy, customers, capacity)
    print_solution("Program 3 style result: greedy + simple swaps", swap_routes, customers, capacity)
    print_history("Program 3 style history", swap_history)

    print_solution("Program 4 style initial solution: randomized insertion construction", improved_initial, customers, capacity)
    print_solution("Program 4 style final solution: route elimination + relocate + 2-opt + swap", improved_routes, customers, capacity)
    print_history("Program 4 style history", improved_history)

    print("Direct comparison")
    print("-----------------")
    print(f"Simple swap result    : vehicles={swap_stats['vehicles']:2d}, distance={swap_stats['distance']:.2f}")
    print(f"Improved final result : vehicles={improved_stats['vehicles']:2d}, distance={improved_stats['distance']:.2f}")
    print(
        "Gain of improved strategy over simple swap: "
        f"vehicles={swap_stats['vehicles'] - improved_stats['vehicles']:+d}, "
        f"distance={swap_stats['distance'] - improved_stats['distance']:+.2f}"
    )


if __name__ == "__main__":
    main()
