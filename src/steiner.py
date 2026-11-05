"""Kou-Markowsky-Berman approximation for undirected Steiner trees.

The input uses the project's adjacency-list format: ``graph[u]`` contains
``(v, cost)`` pairs. All costs must be finite and nonnegative. The result is
``(edges, total_cost)``, where each edge is ``(u, v, cost)``.
"""

import heapq
import itertools
import math

try:
    from src.kruskal import kruskal
except ModuleNotFoundError:
    from kruskal import kruskal


def _shortest_paths(graph, source):
    distances = {source: 0}
    previous = {}
    queue = [(0, 0, source)]
    serial = itertools.count(1)

    while queue:
        distance, _, u = heapq.heappop(queue)
        if distance != distances[u]:
            continue
        for v, weight in graph[u]:
            candidate = distance + weight
            if candidate < distances.get(v, math.inf):
                distances[v] = candidate
                previous[v] = (u, weight)
                heapq.heappush(queue, (candidate, next(serial), v))
    return distances, previous


def _add_edge(graph, u, v, weight):
    graph.setdefault(u, []).append((v, weight))
    graph.setdefault(v, []).append((u, weight))


def steiner_tree(graph, terminals):
    """Approximate a minimum-cost tree connecting all required terminals.

    Raises ValueError for invalid costs, unknown or disconnected terminals.
    A graph with zero or one terminal needs no edges.
    """
    terminals = list(dict.fromkeys(terminals))
    missing = [terminal for terminal in terminals if terminal not in graph]
    if missing:
        raise ValueError(f"Terminals are missing from graph: {missing}")

    # Normalize the undirected input and keep the cheapest parallel edge.
    edges = {}
    for u, neighbors in graph.items():
        for v, weight in neighbors:
            if v not in graph:
                raise ValueError(f"Neighbor {v!r} is missing from graph")
            if not isinstance(weight, (int, float)) or not math.isfinite(weight) or weight < 0:
                raise ValueError("Edge costs must be finite and nonnegative")
            if u == v:
                continue
            key = frozenset((u, v))
            if key not in edges or weight < edges[key][2]:
                edges[key] = (u, v, weight)

    if len(terminals) <= 1:
        return [], 0

    normalized = {u: [] for u in graph}
    for u, v, weight in edges.values():
        _add_edge(normalized, u, v, weight)

    # Metric closure: every terminal pair gets its shortest-path distance.
    paths = {terminal: _shortest_paths(normalized, terminal) for terminal in terminals}
    closure = {terminal: [] for terminal in terminals}
    for i, u in enumerate(terminals):
        distances, _ = paths[u]
        for v in terminals[i + 1:]:
            if v not in distances:
                raise ValueError("Required terminals are disconnected")
            _add_edge(closure, u, v, distances[v])

    # Expand the closure MST into original edges, then remove cycles with
    # another MST. Shared path segments are counted only once.
    expanded = {}
    for source, target, _ in kruskal(closure):
        previous = paths[source][1]
        cursor = target
        while cursor != source:
            parent, weight = previous[cursor]
            expanded[frozenset((parent, cursor))] = (parent, cursor, weight)
            cursor = parent

    used_vertices = set().union(*(set(key) for key in expanded))
    subgraph = {u: [] for u in used_vertices}
    for u, v, weight in expanded.values():
        _add_edge(subgraph, u, v, weight)
    tree_edges = kruskal(subgraph)

    # Any nonterminal leaf is unnecessary in a Steiner tree.
    required = set(terminals)
    neighbors = {u: set() for u in used_vertices}
    selected = {}
    for u, v, weight in tree_edges:
        key = frozenset((u, v))
        selected[key] = (u, v, weight)
        neighbors[u].add(v)
        neighbors[v].add(u)
    leaves = [u for u in used_vertices if u not in required and len(neighbors[u]) == 1]
    while leaves:
        u = leaves.pop()
        if len(neighbors[u]) != 1:
            continue
        v = next(iter(neighbors[u]))
        del selected[frozenset((u, v))]
        neighbors[u].remove(v)
        neighbors[v].remove(u)
        if v not in required and len(neighbors[v]) == 1:
            leaves.append(v)

    result = list(selected.values())
    return result, sum(weight for _, _, weight in result)
