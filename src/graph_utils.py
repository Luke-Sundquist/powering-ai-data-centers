# Graph utilities
# Provides helper functions used to construct and validate
# the network graph

from math import radians, sin, cos, asin, sqrt, isfinite

# This function uses the Haversine formula to calculate
# the distance between two loacations using their coordinates.
#   lat1, lon1 = latitude and longitude of location 1
#   lat2, lon2 = latitude and longitude of location 2
# return:
#   distance between the two locations in km
def distance_km(lat1, lon1, lat2, lon2):
    # convert differences to radians
    dlat = radians(lat2 - lat1)
    dlon = radians(lon2 - lon1)

    # Haversine formula
    a = (sin(dlat / 2) ** 2
         + cos(radians(lat1)) * cos(radians(lat2))
         * sin(dlon / 2) ** 2)

    # uses earths radius of 6371 km.
    return 6371 * 2 * asin(sqrt(a))


# use DFS find all reachable nodes from a starting location, used to verify connectivity
def reachable_nodes(graph, start):
    visited = {start}
    stack = [start]

    while stack:
        current = stack.pop()

        for neighbor, weight in graph[current]:
            if neighbor not in visited:
                visited.add(neighbor)
                stack.append(neighbor)
    return visited


# used to count connected components
def connected_components(graph, start_nodes):
    visited = set()
    components = []

    for start in start_nodes:
        # skip nodes already in component
        if start in visited:
            continue

        component = []
        stack = [start]
        visited.add(start)

        while stack:
            current = stack.pop()
            component.append(current)

            # expore all neighboring endpoints
            for neighbor, weight in graph[current]:
                if neighbor not in visited:
                    visited.add(neighbor)
                    stack.append(neighbor)

        components.append(component)

    return components


# validates the graphs connections
# each edge must:
#      point to existing node
#      have nonnegative cost
#      appear in both directions
def validate_graph(graph):
    for u, neighbors in graph.items():
        for v, cost in neighbors:

            if v not in graph:
                raise ValueError(f"Unknown neighbor: {v}")

            if not isfinite(cost) or cost < 0:
                raise ValueError(f"Invalid cost: {u} -> {v}")

            # verify reverse connection exists
            if (u, cost) not in graph[v]:
                raise ValueError(f"Missing reverse edge: {u} -> {v}")