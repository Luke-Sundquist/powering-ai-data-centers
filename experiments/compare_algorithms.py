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

def report_reliability(graph, edges, terminals):
    cost = sum(weight for _, _, weight in edges)
    print("Bridges (single points of failure):",len(find_bridges(edges_to_graph(edges))))

    start_time = perf_counter()
    result = greedy_augment(graph, edges, terminals)
    runtime = perf_counter() - start_time

    print(f"Greedy augmentation: {len(result['added_edges'])} lines added, "
          f"${result['added_cost']:,.2f}")
    print(f"Total reliable cost: ${cost + result['added_cost']:,.2f}")
    print("Unfixable bridges:",len(result["remaining_critical"]))
    for u, v, _ in result["remaining_critical"]:
        print(f"  {u} - {v}")
    print("Survives every single line failure:",
          survives_single_failures(edges + result["added_edges"], terminals))
    print(f"Greedy runtime: {runtime:.6f} seconds")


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

    print("Prim")
    print("Edges:", len(prim_edges))
    print(f"Estimated construction cost: ${prim_cost:,.2f}")
    print(f"Runtime: {prim_runtime:.6f} seconds")
    report_reliability(graph, prim_edges, terminals)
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
    report_reliability(graph, kruskal_edges, terminals)
    print()

    # run steiner approximation for required terminals
    start_time = perf_counter()
    steiner_edges, steiner_cost = steiner_tree(graph, terminals)
    steiner_runtime = perf_counter() - start_time

    print("Steiner (KMB approximation)")
    print("Edges:", len(steiner_edges))
    print(f"Estimated construction cost: ${steiner_cost:,.2f}")
    print(f"Runtime: {steiner_runtime:.6f} seconds")
    report_reliability(graph, steiner_edges, terminals)
    print()

if __name__ == "__main__":
    main()
