# graph I/O
# Handles saving and loading the network graph as a JSON file
#
# The JSON file contains node info, weighted adjacency list, required terminals,
# existing edges, candidate edges, and our model assumptions.
import json
from pathlib import Path


# save graph to JSON file
def save_graph(DATA_DIR, nodes, graph, terminals,
               existing_edges, candidate_edges,
               COST_PER_KM, radius_km):

    output_path = DATA_DIR / "regional_graph.json"

    graph_data = {
        "nodes": nodes,
        "graph": graph,
        "terminals": terminals,
        "existing_edges": existing_edges,
        "candidate_edges": candidate_edges,
        "cost_per_km": COST_PER_KM,
        "study_radius_km": radius_km
    }

    with open(output_path, "w", encoding="utf-8") as file:
        json.dump(graph_data, file, indent=2)

    print("\nGraph saved successfully.")
    print("Output file:", output_path)

    return output_path


# load the graph without reprocessing data
def load_graph(DATA_DIR=None):

    # if no folder is provided, use project data folder
    if DATA_DIR is None:
        DATA_DIR = Path(__file__).resolve().parent.parent / "data"

    graph_path = DATA_DIR / "regional_graph.json"

    with open(graph_path, "r", encoding="utf-8") as file:
        graph_data = json.load(file)

    return graph_data