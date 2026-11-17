
import heapq
import itertools
import math


def dijkstra(graph, source):
   
    if source not in graph:
        raise ValueError(f"Source vertex '{source}' is not in the graph.")

    distances = {source: 0.0}
    previous = {}
    serial = itertools.count()
    queue = [(0.0, next(serial), source)]

    while queue:
        dist, _, u = heapq.heappop(queue)
        if dist != distances[u]:
            continue

        for v, weight in graph[u]:
            if weight < 0:
                raise ValueError(f"Negative edge weight encountered: ({u}, {v}, {weight})")
            candidate = dist + weight
            if candidate < distances.get(v, math.inf):
                distances[v] = candidate
                previous[v] = (u, weight)
                heapq.heappush(queue, (candidate, next(serial), v))

    return distances, previous


def reconstruct_path(previous, source, target):
   
    if source == target:
        return [source], []
    if target not in previous:
        return None, []

    path = []
    edges = []
    curr = target
    while curr != source:
        path.append(curr)
        if curr not in previous:
            return None, []
        parent, weight = previous[curr]
        edges.append((parent, curr, weight))
        curr = parent
    path.append(source)
    path.reverse()
    edges.reverse()
    return path, edges
