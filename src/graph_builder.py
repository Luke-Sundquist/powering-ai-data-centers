# Graph builder
# Coordinates the construction of our network graph
#
# this file brings together the other graph-building modules:
#   data_loader.py: loads and filters the datasets
#   node_builder.py: creates nodes
#   edge_builder.py: creates existing and hypothetical connections and costs
#   graph_utils.py: graph and connectivity checks
#   graph_io.py: saves the completed graph as a JSON file

from pathlib import Path
from data_loader import load_study_data, load_communities
from node_builder import build_nodes
from edge_builder import build_edges
from graph_utils import validate_graph
from graph_io import save_graph


# builds the power network graph
def main():
    DATA_DIR = Path(__file__).resolve().parent.parent / "data"

    # our area
    radius_km = 75
    COST_PER_KM = 1_000_000
    NEAREST_ENDPOINTS = 3

    # load and filter data
    nearby_plants, nearby_lines, iu, center_lat, center_lon = (load_study_data(DATA_DIR, radius_km))

    # load the census communities
    communities = load_communities(DATA_DIR, center_lat, center_lon, radius_km)

    # create graph nodes
    nodes, endpoint_lookup, line_endpoint_ids = build_nodes(
        nearby_plants, nearby_lines, iu, communities
    )

    # create graph edges
    graph, existing_edges, candidate_edges = build_edges(
        nodes, endpoint_lookup, line_endpoint_ids,
        COST_PER_KM, NEAREST_ENDPOINTS
    )

    # validate the graph to make sure it is built correctly before saving
    validate_graph(graph)

    # identify the required terminals.
    terminal_types = {"power_plant", "data_center", "community"}

    terminals = [node_id for node_id, attributes in nodes.items()
        if attributes["type"] in terminal_types]

    # save the JSON graph
    save_graph(
        DATA_DIR, nodes, graph, terminals,
        existing_edges, candidate_edges,
        COST_PER_KM, radius_km
    )

if __name__ == "__main__":
    main()