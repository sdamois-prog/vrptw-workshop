from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Sequence
import math

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt


@dataclass(frozen=True)
class Point:
    idx: int
    x: float
    y: float
    label: str | None = None


def euclidean(a: Point, b: Point) -> float:
    return math.hypot(a.x - b.x, a.y - b.y)


def cycle_distance(order: Sequence[int], points: dict[int, Point], depot: int = 0) -> float:
    route = [depot, *order, depot]
    total = 0.0
    for i in range(len(route) - 1):
        total += euclidean(points[route[i]], points[route[i + 1]])
    return total


def plot_single_route(
    points: dict[int, Point],
    order: Sequence[int],
    out_path: str | Path,
    title: str,
    depot: int = 0,
) -> None:
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    fig, ax = plt.subplots(figsize=(6, 6))
    depot_pt = points[depot]
    cust_ids = [i for i in points if i != depot]
    cust_x = [points[i].x for i in cust_ids]
    cust_y = [points[i].y for i in cust_ids]

    ax.scatter(cust_x, cust_y, s=90, zorder=3)
    ax.scatter([depot_pt.x], [depot_pt.y], s=140, marker='s', zorder=4)

    for idx, pt in points.items():
        ax.text(pt.x + 0.15, pt.y + 0.15, str(idx), fontsize=9)

    route = [depot, *order, depot]
    rx = [points[i].x for i in route]
    ry = [points[i].y for i in route]
    ax.plot(rx, ry, linewidth=2, zorder=2)

    ax.set_title(title)
    ax.set_xlabel('x')
    ax.set_ylabel('y')
    ax.set_aspect('equal', adjustable='box')
    ax.grid(True, alpha=0.25)
    plt.tight_layout()
    plt.savefig(out_path, dpi=180)
    plt.close(fig)


def plot_multi_routes(
    points: dict[int, Point],
    routes: Sequence[Sequence[int]],
    out_path: str | Path,
    title: str,
    depot: int = 0,
) -> None:
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    fig, ax = plt.subplots(figsize=(7, 7))
    depot_pt = points[depot]
    cust_ids = [i for i in points if i != depot]
    cust_x = [points[i].x for i in cust_ids]
    cust_y = [points[i].y for i in cust_ids]

    ax.scatter(cust_x, cust_y, s=70, zorder=3)
    ax.scatter([depot_pt.x], [depot_pt.y], s=150, marker='s', zorder=4)

    for idx, pt in points.items():
        ax.text(pt.x + 0.2, pt.y + 0.2, str(idx), fontsize=8)

    for route in routes:
        cycle = [depot, *route, depot]
        rx = [points[i].x for i in cycle]
        ry = [points[i].y for i in cycle]
        ax.plot(rx, ry, linewidth=1.8, alpha=0.9, zorder=2)

    ax.set_title(title)
    ax.set_xlabel('x')
    ax.set_ylabel('y')
    ax.set_aspect('equal', adjustable='box')
    ax.grid(True, alpha=0.25)
    plt.tight_layout()
    plt.savefig(out_path, dpi=180)
    plt.close(fig)


def route_str(order: Sequence[int], depot: int = 0) -> str:
    return ' -> '.join(map(str, [depot, *order, depot]))


def total_distance_for_routes(routes: Sequence[Sequence[int]], points: dict[int, Point], depot: int = 0) -> float:
    return sum(cycle_distance(route, points, depot=depot) for route in routes)
