import matplotlib.pyplot as plt

# 9-node distance matrix
distance_matrix = [
    [0, 4, 8, 6, 7, 3, 9, 5, 6],
    [4, 0, 5, 7, 3, 6, 4, 8, 5],
    [8, 5, 0, 4, 6, 7, 3, 5, 8],
    [6, 7, 4, 0, 5, 8, 6, 3, 4],
    [7, 3, 6, 5, 0, 4, 7, 6, 3],
    [3, 6, 7, 8, 4, 0, 5, 7, 6],
    [9, 4, 3, 6, 7, 5, 0, 4, 5],
    [5, 8, 5, 3, 6, 7, 4, 0, 4],
    [6, 5, 8, 4, 3, 6, 5, 4, 0]
]

# Approximate 2D coordinates for plotting
coords = {
    0: (-4.00,  3.00),
    1: (-1.3542, 0.00),
    2: ( 3.57,  0.00),
    3: ( 4.62,  3.08),
    4: ( 1.645, 0.00),
    5: (-3.12, -0.54),
    6: ( 2.35, -2.55),
    7: ( 2.089, 3.932),
    8: (-0.089, 1.932),
}


def prim_mst(distance_matrix):
    """
    Compute the Minimum Spanning Tree using Prim's algorithm.

    Returns:
        mst_edges: list of (u, v, weight)
        total_cost: total MST cost
    """
    n = len(distance_matrix)
    in_mst = [False] * n
    key = [float("inf")] * n
    parent = [-1] * n

    key[0] = 0  # start from node 0

    for _ in range(n):
        # Pick the node not yet in MST with smallest key value
        u = min(
            (i for i in range(n) if not in_mst[i]),
            key=lambda i: key[i]
        )
        in_mst[u] = True

        # Update neighbors
        for v in range(n):
            w = distance_matrix[u][v]
            if u != v and not in_mst[v] and w < key[v]:
                key[v] = w
                parent[v] = u

    mst_edges = []
    total_cost = 0
    for v in range(1, n):
        u = parent[v]
        w = distance_matrix[u][v]
        mst_edges.append((u, v, w))
        total_cost += w

    return mst_edges, total_cost


def plot_mst(coords, mst_edges, total_cost):
    plt.figure(figsize=(8, 6))

    # Plot all nodes
    for node, (x, y) in coords.items():
        if node == 0:
            plt.scatter(x, y, s=300, edgecolors="black", zorder=3)
        else:
            plt.scatter(x, y, s=180, edgecolors="black", zorder=3)
        plt.text(x, y, str(node), fontsize=11, ha="center", va="center", zorder=4)

    # Plot MST edges
    for u, v, w in mst_edges:
        x1, y1 = coords[u]
        x2, y2 = coords[v]
        plt.plot([x1, x2], [y1, y2], linewidth=2)
        mx, my = (x1 + x2) / 2, (y1 + y2) / 2
        plt.text(mx, my, str(w), fontsize=10, ha="center", va="center",
                 bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="gray"))

    plt.title(f"Minimum Spanning Tree (total cost = {total_cost})")
    plt.axis("equal")
    plt.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.show()


def main():
    mst_edges, total_cost = prim_mst(distance_matrix)

    print("Minimum Spanning Tree edges:")
    for u, v, w in mst_edges:
        print(f"{u} -- {v}   weight = {w}")

    print(f"\nTotal MST cost = {total_cost}")

    plot_mst(coords, mst_edges, total_cost)


if __name__ == "__main__":
    main()
