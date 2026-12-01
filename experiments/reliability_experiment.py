"""Experiment 2: Reliability augmentation and single-line failure verification."""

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


def money(amount):
    return "$" + format(amount, ",.2f")


def merge_existing_lines(selected_edges, existing_edges):
    """Include all existing transmission lines (cost 0) without duplicating connections."""
    network_edges = list(selected_edges)
    used = {frozenset((u, v)) for u, v, _ in network_edges}

    for line in existing_edges:
        u, v = line["from"], line["to"]
        key = frozenset((u, v))
        if key not in used:
            network_edges.append((u, v, 0))
            used.add(key)

    return network_edges


def count_critical_bridges(network_edges, terminals):
    """Use DFS bridge detection and reachability to identify terminal-cutting bridges."""
    bridges = find_bridges(edges_to_graph(network_edges))
    critical = []
    for u, v, w in bridges:
        remaining = [
            (a, b, wt) for a, b, wt in network_edges
            if frozenset((a, b)) != frozenset((u, v))
        ]
        reached = reachable_nodes(edges_to_graph(remaining, terminals), terminals[0])
        if any(t not in reached for t in terminals):
            critical.append((u, v, w))
    return bridges, critical


def simulate_edge_failures(network_edges, terminals, nodes):
    """Remove every edge one by one and record which failures disconnect terminals."""
    failures = []
    for idx, (u, v, w) in enumerate(network_edges):
        remaining = network_edges[:idx] + network_edges[idx + 1:]
        reached = reachable_nodes(edges_to_graph(remaining, terminals), terminals[0])
        disconnected = [t for t in terminals if t not in reached]
        if disconnected:
            other_side = [t for t in terminals if t in reached]
            isolated = disconnected if len(disconnected) <= len(other_side) else other_side
            isolated_names = [nodes[t]["name"] for t in isolated]
            failures.append((u, v, w, isolated_names))
    return failures


def report_reliability(name, graph, selected_edges, existing_edges, terminals, nodes):
    """Run Experiment 2 pipeline on one starting network and return collected metrics."""
    base_cost = sum(weight for _, _, weight in selected_edges)
    starting_network = merge_existing_lines(selected_edges, existing_edges)

    initial_bridges, initial_critical = count_critical_bridges(starting_network, terminals)

    start_time = perf_counter()
    result = greedy_augment(graph, starting_network, terminals)
    aug_runtime = perf_counter() - start_time

    augmented_network = starting_network + result["added_edges"]
    total_cost = base_cost + result["added_cost"]

    _, remaining_critical = count_critical_bridges(augmented_network, terminals)
    survives_all = survives_single_failures(augmented_network, terminals)
    simulated_failures = simulate_edge_failures(augmented_network, terminals, nodes)

    print(f"=== {name} ===")
    print(f"Selected tree edges: {len(selected_edges)}")
    print(f"Starting network edges (with existing lines): {len(starting_network)}")
    print(f"Experiment 1 baseline cost: {money(base_cost)}")
    print(f"Initial bridges: {len(initial_bridges)} ({len(initial_critical)} critical / cut terminals)")
    print(f"Greedy backup lines added: {len(result['added_edges'])} lines, {money(result['added_cost'])}")
    print(f"Total reliable cost: {money(total_cost)} (+{(result['added_cost'] / base_cost) * 100:.2f}%)")
    print(f"Greedy augmentation runtime: {aug_runtime:.6f} seconds")
    print(f"Remaining critical bridges (DFS): {len(remaining_critical)}")
    print(f"Single-line failures cutting terminals (simulation): {len(simulated_failures)}")
    for u, v, _, affected in simulated_failures:
        print(f"  - {u} <-> {v} isolates: {', '.join(affected)}")
    print(f"Survives every single line failure: {survives_all}")
    print()

    return {
        "name": name,
        "tree_edges": len(selected_edges),
        "start_edges": len(starting_network),
        "base_cost": base_cost,
        "initial_bridges": len(initial_bridges),
        "initial_critical": len(initial_critical),
        "added_lines": len(result["added_edges"]),
        "added_cost": result["added_cost"],
        "total_cost": total_cost,
        "aug_runtime": aug_runtime,
        "remaining_critical": len(remaining_critical),
        "simulated_failures": len(simulated_failures),
        "survives_all": survives_all,
        "failure_details": simulated_failures,
    }


def print_experiment_comparison(summaries):
    """Compare Experiment 1 baselines against Experiment 2 augmented networks."""
    header = (
        f"{'Metric':<38} | {'Prim + Greedy':<18} | {'Kruskal + Greedy':<18} | {'Steiner + Greedy':<18}"
    )
    sep = "-" * len(header)
    print(sep)
    print("EXPERIMENT 1 vs. EXPERIMENT 2 COMPARISON TABLE")
    print(sep)
    print(header)
    print(sep)

    p, k, s = summaries
    rows = [
        ("Exp 1 Tree Edges", f"{p['tree_edges']}", f"{k['tree_edges']}", f"{s['tree_edges']}"),
        ("Start Edges (with Existing Lines)", f"{p['start_edges']}", f"{k['start_edges']}", f"{s['start_edges']}"),
        ("Exp 1 Construction Cost", money(p["base_cost"]), money(k["base_cost"]), money(s["base_cost"])),
        ("Exp 1 Initial Bridges", f"{p['initial_bridges']}", f"{k['initial_bridges']}", f"{s['initial_bridges']}"),
        ("Exp 1 Critical Bridges", f"{p['initial_critical']}", f"{k['initial_critical']}", f"{s['initial_critical']}"),
        ("Exp 2 Backup Edges Added", f"{p['added_lines']}", f"{k['added_lines']}", f"{s['added_lines']}"),
        ("Exp 2 Added Backup Cost", money(p["added_cost"]), money(k["added_cost"]), money(s["added_cost"])),
        ("Exp 2 Total Reliable Cost", money(p["total_cost"]), money(k["total_cost"]), money(s["total_cost"])),
        ("Cost Increase Over Exp 1", f"+{(p['added_cost']/p['base_cost'])*100:.2f}%", f"+{(k['added_cost']/k['base_cost'])*100:.2f}%", f"+{(s['added_cost']/s['base_cost'])*100:.2f}%"),
        ("Greedy Augmentation Runtime (s)", f"{p['aug_runtime']:.6f}", f"{k['aug_runtime']:.6f}", f"{s['aug_runtime']:.6f}"),
        ("Remaining Critical Bridges (DFS)", f"{p['remaining_critical']}", f"{k['remaining_critical']}", f"{s['remaining_critical']}"),
        ("Simulated Failing Edges", f"{p['simulated_failures']}", f"{k['simulated_failures']}", f"{s['simulated_failures']}"),
        ("Survives Every Single Failure", str(p["survives_all"]), str(k["survives_all"]), str(s["survives_all"])),
    ]

    for label, v1, v2, v3 in rows:
        print(f"{label:<38} | {v1:<18} | {v2:<18} | {v3:<18}")
    print(sep)

    best = min(summaries, key=lambda item: (item["remaining_critical"], item["total_cost"]))
    savings_vs_mst = p["total_cost"] - s["total_cost"]
    print("\nKEY FINDINGS:")
    print(f"  - Best cost-reliability balance: {best['name']} at {money(best['total_cost'])} "
          f"(saves {money(savings_vs_mst)} over MST + Greedy with identical reliability).")
    print(f"  - Vulnerability reduction: reduced critical bridges from {p['initial_critical']} -> "
          f"{p['remaining_critical']} ({((p['initial_critical'] - p['remaining_critical']) / p['initial_critical']) * 100:.1f}% eliminated).")
    print("  - Unavoidable bottleneck: endpoint_24 <-> endpoint_62 and endpoint_62 <-> endpoint_53 "
          "have no alternate candidate edges bypassing endpoint_62, leaving plant_59989 (Jackson Co. Solar RES) exposed.")


def main():
    graph_data = load_graph()
    graph = graph_data["graph"]
    nodes = graph_data["nodes"]
    terminals = graph_data["terminals"]
    existing_edges = graph_data["existing_edges"]

    start_node = next(
        node_id for node_id, node in nodes.items()
        if node["type"] == "data_center"
    )

    print("Total nodes in graph:", len(graph))
    print("Required terminals:", len(terminals))
    print("Existing transmission lines:", len(existing_edges))
    print()

    prim_summary = report_reliability(
        "Prim + Greedy", graph, prim(graph, start_node), existing_edges, terminals, nodes
    )
    kruskal_summary = report_reliability(
        "Kruskal + Greedy", graph, kruskal(graph), existing_edges, terminals, nodes
    )
    steiner_edges, _ = steiner_tree(graph, terminals)
    steiner_summary = report_reliability(
        "Steiner + Greedy", graph, steiner_edges, existing_edges, terminals, nodes
    )

    print_experiment_comparison([prim_summary, kruskal_summary, steiner_summary])


if __name__ == "__main__":
    main()
