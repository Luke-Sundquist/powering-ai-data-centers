def _edges_from_graph(graph):
    edges, seen = [], set()
    for u in graph:
        for v, weight in graph[u]:
            if (v, u) not in seen:
                seen.add((u, v))
                edges.append((u, v, weight))
    return edges


def find_bridges(graph):
    """Returns every bridge in an undirected graph as a list of (u,v,weight)"""
    edges = _edges_from_graph(graph)

    # adjacency by edge id, so parallel edges stay distinct
    adj = {u: [] for u in graph}
    for eid, (u, v, _) in enumerate(edges):
        adj.setdefault(u, []).append((v, eid))
        adj.setdefault(v, []).append((u, eid))

    disc, low, bridges, t = {}, {}, [], 0

    for s in adj:
        if s in disc:
            continue
        disc[s] = low[s] = t; t += 1
        stack = [(s, -1, iter(adj[s]))]       # (vertex, edge id we came in on, neighbor iterator)

        while stack:
            u, parent_eid, it = stack[-1]
            for v, eid in it:
                if eid == parent_eid:
                    continue                  # don't reuse the edge we came in on
                if v not in disc:             # tree edge: go deeper
                    disc[v] = low[v] = t; t += 1
                    stack.append((v, eid, iter(adj[v])))
                    break
                low[u] = min(low[u], disc[v]) # back edge
            else:                             # finished u: report up to parent
                stack.pop()
                if stack:
                    p = stack[-1][0]
                    low[p] = min(low[p], low[u])
                    if low[u] > disc[p]:
                        bridges.append(edges[parent_eid])

    return bridges


def is_two_edge_connected(graph):
    if len(graph) <= 1:
        return True
    start = next(iter(graph))
    seen, stack = {start}, [start]
    while stack:
        for v, _ in graph[stack.pop()]:
            if v not in seen:
                seen.add(v); stack.append(v)

    return len(seen) == len(graph) and not find_bridges(graph)




