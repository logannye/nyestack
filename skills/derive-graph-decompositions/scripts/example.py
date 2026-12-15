"""Recognize forests, verify a width-one elimination order and reconstruct a coloring."""

import json


def adjacency(n, edges):
    if type(n) is not int or n < 0:
        raise ValueError("Specify a nonnegative integer vertex count.")
    graph = [set() for _ in range(n)]
    for a, b in edges:
        if any(type(v) is not int or not 0 <= v < n for v in (a, b)) or a == b:
            raise ValueError(f"Edge {(a, b)} must join distinct vertices in range({n}).")
        graph[a].add(b)
        graph[b].add(a)
    return graph


def color_with_order(graph, order):
    """Reject a defective certificate without ruling out a different order."""
    if (len(order) != len(graph) or any(type(v) is not int for v in order)
            or set(order) != set(range(len(graph)))):
        raise ValueError("List each vertex exactly once in the elimination order.")
    colors = {}
    for vertex in reversed(order):
        later = graph[vertex].intersection(colors)
        if len(later) > 1:
            return {"bad_vertex": vertex, "later": sorted(later)}
        colors[vertex] = 1 - colors[later.pop()] if later else 0
    return {"colors": [colors[v] for v in range(len(graph))]}


def recognize(graph):
    """Peel leaves and isolated vertices until the residual graph has minimum degree two."""
    remaining = set(range(len(graph)))
    order = []
    while remaining:
        leaf = next((v for v in sorted(remaining) if len(graph[v] & remaining) <= 1), None)
        if leaf is None:
            return {"obstruction": sorted(remaining)}
        remaining.remove(leaf)
        order.append(leaf)
    return {"order": order, **color_with_order(graph, order)}


def example():
    path = adjacency(4, [(0, 1), (1, 2), (2, 3)])
    square = adjacency(4, [(0, 1), (1, 2), (2, 3), (3, 0)])
    return {"supplied": color_with_order(path, [0, 1, 2, 3]),
            "defective": color_with_order(path, [1, 0, 2, 3]),
            "recovered": recognize(path), "cycle": recognize(square)}


if __name__ == "__main__":
    print(json.dumps(example()))
