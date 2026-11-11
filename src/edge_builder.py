# Edge builder
# creates weighted edges between nodes in our graph. 
# 
# Existing edges are added to the graph by using real-world
# transmission line data. These have no construction cost so
# they all have a weight of 0.
#
# Candidate edges are hypothetical connections between two nodes
# that are generated using geographic proximity. These have an estimated
# construction cost, adding weight to their edges. These were identified
# in two ways.
#   1. connecting required locations - power plants, communities, and
#      data centers are considered required in our graph. These edges
#      were created by finding each required nodes 3 nearest endpoints.
#      37 (powerplants) + 33 (communities) + 1 (data center) = 71 x 3 = 213 candidate edges.
#
#   2. connecting all components - The data and study area resulted in 8
#      different connected components. We compare every possible group and find
#      the two closest endpoints, selecting one from each group.
#      8 (groups) x 7 / 2 = 28 candidate edges
#
#      213 + 28 = 241 total candidate edges.
#
# We use an estimated cost of 1,000,000/km of transmission line. Distance between
# nodes is found using the Haversine formula which uses longitude and latitude
# to measure distance.

from graph_utils import distance_km, connected_components, reachable_nodes


# constuct undirected weighted adjacency list with existing infrastructure data
def build_edges(nodes, endpoint_lookup, line_endpoint_ids,
                COST_PER_KM, NEAREST_ENDPOINTS):

    # create adjacency list. (neighbor_id, edge_weight)
    graph = {node_id: [] for node_id in nodes}

    # store existing transmission lines
    existing_edges = []

    # track endpoint pairs already added to the graph to avoid duplicates
    seen_pairs = set()

    # add connections between endpoints using line_endpoint_ids
    # which maps each record to its two endpoint node ID's
    # ex: 100523: ("endpoint_1", "endpoint_2")
    for line_id, (u, v) in line_endpoint_ids.items():

        # preserve record
        existing_edges.append({
            "line_id": line_id,
            "from": u,
            "to": v,
            "cost": 0,
            "type": "existing"
        })

        # frozenset makes both (u,v) and (v,u) the same pair so its undirected
        edge_key = frozenset((u, v))

        # avoid duplicate
        if edge_key in seen_pairs:
            continue

        seen_pairs.add(edge_key)

        # add connection in both directions, add weight of 0 because these already exist
        graph[u].append((v, 0))
        graph[v].append((u, 0))

    components = connected_components(graph, endpoint_lookup.values())

    candidate_edges = []
    candidate_pairs = set()

    # adds a proposed connection by calculating the geographic distance,
    # estimating the construction cost.
    def add_proposed_connection(u, v):
        edge_key = frozenset((u, v))

        if u == v or edge_key in seen_pairs:
            return

        if edge_key in candidate_pairs:
            return

        # get both node coordinates
        node_u = nodes[u]
        node_v = nodes[v]

        # estimate the straight line distance in km
        km = distance_km(node_u["latitude"], node_u["longitude"],
                        node_v["latitude"], node_v["longitude"])

        # estimate constuction cost using 1,000,000/km
        cost = round(km * COST_PER_KM, 2)

        # add edge in both directions
        graph[u].append((v, cost))
        graph[v].append((u, cost))

        # save info about the edge
        candidate_edges.append({
            "from": u,
            "to": v,
            "distance_km": km,
            "cost": cost,
            "type": "proposed"
        })

        candidate_pairs.add(edge_key)

    # connect the power pants, communities, and data center. For every non-transmission
    # node, find 3 nearest transmission endpoints. Create multiple connections for alternate
    # routes to consider
    transmission_ids = list(endpoint_lookup.values())
    for node_id, attributes in nodes.items():

        # skip these
        if attributes["type"] == "transmission_endpoint":
            continue

        # sort endpoints by geographic distance
        nearest = sorted(
            transmission_ids,
            key=lambda endpoint_id: distance_km(
                attributes["latitude"],
                attributes["longitude"],
                nodes[endpoint_id]["latitude"],
                nodes[endpoint_id]["longitude"]
            )
        )[:NEAREST_ENDPOINTS]

        # add every possible connection to the graph
        for endpoint_id in nearest:
            add_proposed_connection(node_id, endpoint_id)


    # connect the 8 disconnected components. for every pair of components,
    # find the closest endpoints and create a possible connection.
    for i, component_a in enumerate(components):
        for component_b in components[i + 1:]:
            # find closest endpoint pair between disconnected components
            u, v = min(
                (
                    (a, b)
                    for a in component_a
                    for b in component_b
                ),
                key=lambda pair: distance_km(
                    nodes[pair[0]]["latitude"],
                    nodes[pair[0]]["longitude"],
                    nodes[pair[1]]["latitude"],
                    nodes[pair[1]]["longitude"]
                )
            )
            add_proposed_connection(u, v)

    visited = reachable_nodes(graph, next(iter(graph)))

    # stop if any nodes remain disconnected
    if len(visited) != len(graph):
        raise ValueError("graph is disconnected")

    return graph, existing_edges, candidate_edges