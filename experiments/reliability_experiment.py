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

def(money(amount): return "$" + format(amount, ",.2f")

#make network reliable with greedy augmentation and print results#
def report_reliability(name, graph, edges, terminals):
  cost= sum(weight for _, _, weight in edges)
  print(name)
  print("Edges:", len(edges))
  print("Construction cost:", money(cost))
  print("Bridges (single points of failure):", len(find_bridges(edges_to_graph(edges))))
  start_time = perf_counter = perf_counter()
  result = greedy_augment(graph, edges, terminals)
  runtime = perf_counter()-start_time

  print("Greedy augmentation:", len(result["added_edges"]), "lines added,",
          money(result["added_cost"]))
  print("Total reliable cost:", money(cost + result["added_cost"]))
  print("Unfixable bridges:", len(result["remaining_critical"]))
  for u, v, _ in result["remaining_critical"]:
        print("  ", u, "-", v)
  print("Survives every single line failure:",
          survives_single_failures(edges + result["added_edges"], terminals))
  print("Greedy runtime:", format(runtime, ".6f"), "seconds")
  print()

def main():
  #loading graph#
  graph_data = load_graph()
  graph = graph_data["graph"]
  terminals = graph_data["terminals"]

  start_node = next(node_id for node_id, node in graph_data["nodes"].items() if node["type"] == "data_center")
  print("Total nodes in graph:", len(graph))
  print("Required terminals:", len(terminals))
  print()

  report_reliability("Prim + greedy", graph, prim(graph, start_node), terminals)
  report_reliability("Kruskal + greedy", graph, kruskal(graph), terminals)

  steiner_edges, _ = steiner_tree(graph, terminals)
  report_reliability("Steiner + greedy", graph, steiner_edges, terminals)

if __name__ == "__main__":
  main()
