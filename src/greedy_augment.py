

import heapq
import itertools
import math

try:
    from src.dfs_bridge import find_bridges
except ModuleNotFoundError:
    from dfs_bridge import find_bridges


def edges_to_graph(edges, vertices=()):
    """Turn a list of (u, v, cost) into the project's adjacency-list format."""
    graph = {v: [] for v in vertices}
    for u, v, cost in edges:
        graph.setdefault(u, []).append((v, cost))
        graph.setdefault(v, []).append((u, cost))
    return graph


def _bridge_tree(network, bridges):
    """Label each node with its 2-edge-connected piece and build the bridge tree.
    Returns (piece_of, tree) where piece_of[node] = piece id and
    tree[piece] = [(neighbor_piece, bridge_edge), ...].
    """
    bridge_keys = {frozenset((u, v)) for u, v, _ in bridges}

    piece_of = {}
    piece_id = 0
    for start in network:
        if start in piece_of:
            continue
        piece_of[start] = piece_id
        stack = [start]
        while stack:
            u = stack.pop()
            for v, _ in network[u]:
                # walk everywhere except across a bridge
                if v not in piece_of and frozenset((u, v)) not in bridge_keys:
                    piece_of[v] = piece_id
                    stack.append(v)
        piece_id += 1

    tree = {p: [] for p in range(piece_id)}
    for edge in bridges:
        a, b = piece_of[edge[0]], piece_of[edge[1]]
        tree[a].append((b, edge))
        tree[b].append((a, edge))
    return piece_of, tree


def _root_bridge_tree(tree, piece_terminals):
    """Root each tree of the bridge forest; record parents, depths, and
    which bridges are critical (terminals on both sides)."""
    parent, parent_edge, depth = {}, {}, {}
    critical = set()

    for root in tree:
        if root in parent:
            continue
        parent[root], parent_edge[root], depth[root] = None, None, 0
        order, stack = [], [root]
        while stack:
            p = stack.pop()
            order.append(p)
            for q, edge in tree[p]:
                if q not in parent:
                    parent[q], parent_edge[q], depth[q] = p, edge, depth[p] + 1
                    stack.append(q)

        # terminals inside each subtree, counted bottom-up
        below = {p: piece_terminals.get(p, 0) for p in order}
        for p in reversed(order):
            if parent[p] is not None:
                below[parent[p]] += below[p]
        total = below[root]
        for p in order:
            if parent[p] is not None and 0 < below[p] < total:
                critical.add(frozenset(parent_edge[p][:2]))

    return parent, parent_edge, depth, critical


def _bridges_between(a, b, parent, parent_edge, depth):
    """Bridges on the bridge-tree path between pieces a and b,
    or None if they are in different trees of the forest."""
    path = []
    while depth[a] > depth[b]:
        path.append(parent_edge[a]); a = parent[a]
    while depth[b] > depth[a]:
        path.append(parent_edge[b]); b = parent[b]
    while a != b:
        if parent[a] is None:
            return None
        path.append(parent_edge[a]); a = parent[a]
        path.append(parent_edge[b]); b = parent[b]
    return path


def _cheapest_routes(graph, source, in_network, used):
    """Dijkstra from a network node over unbuilt lines only.

    Stops at the first network node on each branch, so every route found
    goes s -> (outside nodes) -> t. Returns {t: (cost, [edges on route])}.
    """
    dist = {source: 0}
    prev = {}
    found = {}
    serial = itertools.count()
    queue = [(0, next(serial), source)]

    while queue:
        d, _, u = heapq.heappop(queue)
        if d != dist[u]:
            continue
        if u != source and u in in_network:
            route, cur = [], u
            while cur != source:
                p, w = prev[cur]
                route.append((p, cur, w))
                cur = p
            found[u] = (d, route)
            continue  # don't pass through another network node
        for v, w in graph[u]:
            if frozenset((u, v)) in used:
                continue
            nd = d + w
            if nd < dist.get(v, math.inf):
                dist[v] = nd
                prev[v] = (u, w)
                heapq.heappush(queue, (nd, next(serial), v))
    return found


def greedy_augment(graph, network_edges, terminals, max_rounds=None):
  
    network = edges_to_graph(network_edges)
    terminals = set(terminals)
    used = {frozenset((u, v)) for u, v, _ in network_edges}
    added_edges, rounds = [], []

    while max_rounds is None or len(rounds) < max_rounds:
        bridges = find_bridges(network)
        piece_of, tree = _bridge_tree(network, bridges)

        piece_terminals = {}
        for t in terminals:
            if t in piece_of:
                piece_terminals[piece_of[t]] = piece_terminals.get(piece_of[t], 0) + 1
        parent, parent_edge, depth, critical = _root_bridge_tree(tree, piece_terminals)

        if not critical:
            break

        best = None  # (score, -protected, cost, route)
        in_network = set(network)
        for s in network:
            for t, (cost, route) in _cheapest_routes(graph, s, in_network, used).items():
                path = _bridges_between(piece_of[s], piece_of[t], parent, parent_edge, depth)
                if not path:
                    continue
                protected = sum(1 for e in path if frozenset(e[:2]) in critical)
                if protected == 0:
                    continue
                key = (cost / protected, -protected, cost)
                if best is None or key < best[:3]:
                    best = (*key, route)

        if best is None:
            break  # 

        _, neg_protected, cost, route = best
        for u, v, w in route:
            network.setdefault(u, []).append((v, w))
            network.setdefault(v, []).append((u, w))
            used.add(frozenset((u, v)))
            added_edges.append((u, v, w))
        rounds.append({"cost": cost, "protected": -neg_protected, "route": route})

    bridges = find_bridges(network)
    piece_of, tree = _bridge_tree(network, bridges)
    piece_terminals = {}
    for t in terminals:
        if t in piece_of:
            piece_terminals[piece_of[t]] = piece_terminals.get(piece_of[t], 0) + 1
    _, _, _, critical = _root_bridge_tree(tree, piece_terminals)

    return {
        "added_edges": added_edges,
        "added_cost": sum(w for _, _, w in added_edges),
        "rounds": rounds,
        "remaining_critical": [b for b in bridges if frozenset(b[:2]) in critical],
        "ignored_bridges": [b for b in bridges if frozenset(b[:2]) not in critical],
    }


def survives_single_failures(network_edges, terminals):
    """Brute-force check: remove each line in turn and confirm all terminals
    stay connected. Slow (one search per edge) but independent of the
    bridge code, so it's a good cross-check for tests and Ethan's evaluation."""
    terminals = list(terminals)
    if len(terminals) <= 1:
        return True
    for i in range(len(network_edges)):
        g = edges_to_graph(network_edges[:i] + network_edges[i + 1:], terminals)
        seen, stack = {terminals[0]}, [terminals[0]]
        while stack:
            for v, _ in g[stack.pop()]:
                if v not in seen:
                    seen.add(v); stack.append(v)
        if any(t not in seen for t in terminals):
            return False
    return True
