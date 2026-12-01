import sys
from pathlib import Path
from time import perf_counter
PROJECT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_DIR))
from src.graph_io import load_graph
from src.prim import prim
from src.kruskal import kruskal
from src.steiner import steiner_tree
from src.dfs_bridge import find_bridges
from src.greedy_augment import edges_to_graph, greedy_augment, survives_single_failures
from src.graph_utils import reachable_nodes


# Measures network fragility by identifying bridges and checking
# which ones would disconnect required terminals if removed.
def report_fragility(name, selected_edges, existing_edges, terminals):
    # start with the edges selected by the algorithm
    network_edges = selected_edges.copy()

    # track connections already included
    used = {frozenset((u, v)) for u, v, _ in network_edges}

    # include all existing transmission lines
    for line in existing_edges:
        u, v = line["from"], line["to"]

        if frozenset((u, v)) not in used:
            network_edges.append((u, v, 0))
            used.add(frozenset((u, v)))

    # find bridges in the network
    bridges = find_bridges(edges_to_graph(network_edges))
    critical = 0

    # remove each bridge and check required terminal connectivity
    for u, v, weight in bridges:
        remaining_edges = [
            (a, b, w) for a, b, w in network_edges
            if frozenset((a, b)) != frozenset((u, v))
        ]

        failed_graph = edges_to_graph(remaining_edges, terminals)
        reachable = reachable_nodes(failed_graph, terminals[0])

        if any(t not in reachable for t in terminals):
            critical += 1

    print("Total bridges:", len(bridges))
    print("Bridges disconnecting required terminals:", critical)


def main():
    # load the graph
    graph_data = load_graph()
    graph = graph_data["graph"]
    terminals = graph_data["terminals"]

    # find starting node (iu data center)
    start_node = next(
        node_id
        for node_id, node in graph_data["nodes"].items()
        if node["type"] == "data_center"
    )

    print("Total nodes in graph:", len(graph))
    print("Required terminals:", len(terminals))
    print()

    # run prims algorithm on graph
    start_time = perf_counter()
    prim_edges = prim(graph, start_node)
    prim_runtime = perf_counter() - start_time
    prim_cost = sum(weight for _, _, weight in prim_edges)

    # report results
    print("Prim")
    print("Edges:", len(prim_edges))
    print(f"Estimated construction cost: ${prim_cost:,.2f}")
    print(f"Runtime: {prim_runtime:.6f} seconds")
    report_fragility("Prim", prim_edges, graph_data["existing_edges"], terminals)
    print()
    

    # run kruskals algorithm on graph
    start_time = perf_counter()
    kruskal_edges = kruskal(graph)
    kruskal_runtime = perf_counter() - start_time
    kruskal_cost = sum(weight for _, _, weight in kruskal_edges)

    print("Kruskal")
    print("Edges:", len(kruskal_edges))
    print(f"Estimated construction cost: ${kruskal_cost:,.2f}")
    print(f"Runtime: {kruskal_runtime:.6f} seconds")
    #report_reliability(graph, kruskal_edges, terminals)
    report_fragility("Kruskal", kruskal_edges, graph_data["existing_edges"], terminals)
    print()

    # run steiner approximation for required terminals
    start_time = perf_counter()
    steiner_edges, steiner_cost = steiner_tree(graph, terminals)
    steiner_runtime = perf_counter() - start_time

    print("Steiner (KMB approximation)")
    print("Edges:", len(steiner_edges))
    print(f"Estimated construction cost: ${steiner_cost:,.2f}")
    print(f"Runtime: {steiner_runtime:.6f} seconds")
    #report_reliability(graph, steiner_edges, terminals)
    report_fragility("Steiner", steiner_edges, graph_data["existing_edges"], terminals)
    print()

if __name__ == "__main__":
    main()
