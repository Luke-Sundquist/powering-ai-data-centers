import heapq

def prim(graph, start):
    # keep track of vertices in graph
    marked = {v: False for v in graph}

    # mst edges
    T = []
    # priority queue
    Q = []

    # add vertex to tree and looks at neighbors
    def visit(u):
        marked[u] = True
        for v, weight in graph[u]:
            # only look at edges that go to vertices outside mst
            if not marked[v]:
                # heap sort by cost
                heapq.heappush(Q, (weight, u, v))

    # add starting vertex and its outgoing neighbors
    visit(start)

    # continue examining all candidate edges until mst has n-1 edges
    while Q and len(T) < len(graph) - 1:
        weight, u, v = heapq.heappop(Q)

        # if both endpoints already in mst, skip
        if marked[u] and marked[v]:
            continue

        # add edge if it doesnt create a cycle
        T.append((u, v, weight))

        if not marked[u]:
            visit(u)

        if not marked[v]:
            visit(v)

    # if graph has fewer than n-1 edges, it is disconnected, no mst exists
    if len(T) != len(graph) - 1:
        raise ValueError("No MST exists.")

    return T
