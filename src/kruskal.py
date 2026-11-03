try:
    from src.union_find import UnionFind
except ModuleNotFoundError:
    from union_find import UnionFind

def kruskal(graph):
    # handle empty graph or single vertex graph
    if len(graph) <= 1:
        return []

    # extract unique edges from adjacency list
    edges = []
    seen = set()
    for u in graph:
        for v, weight in graph[u]:
            # only process each undirected edge once
            if (v, u) not in seen:
                seen.add((u, v))
                edges.append((weight, u, v))

    # sort edges by non-decreasing weight
    edges.sort(key=lambda edge: edge[0])

    # initialize union-find with all vertices
    uf = UnionFind(graph.keys())

    # mst edges
    T = []

    # examine sorted edges and add if endpoints belong to different components
    for weight, u, v in edges:
        if uf.union(u, v):
            T.append((u, v, weight))
            # stop early once we have n - 1 edges
            if len(T) == len(graph) - 1:
                break

    # if graph has fewer than n-1 edges, it is disconnected, no mst exists
    if len(T) != len(graph) - 1:
        raise ValueError("No MST exists.")

    return T
