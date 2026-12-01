import math
import sys
from pathlib import Path
from time import perf_counter

PROJECT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_DIR))

from src.graph_io import load_graph
from src.prim import prim
from src.kruskal import kruskal
from src.steiner import steiner_tree
from src.dijkstra import dijkstra, reconstruct_path
from src.dfs_bridge import find_bridges
from src.greedy_augment import edges_to_graph, greedy_augment
from src.graph_utils import reachable_nodes


# Measures network fragility by identifying bridges and checking
# which ones would disconnect required terminals if removed.
def report_fragility(name, selected_edges, existing_edges, terminals, nodes=None):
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
    bridge_impacts = []
    affected_terminals = set()

    # remove each bridge and check required terminal connectivity
    for u, v, weight in bridges:
        remaining_edges = [
            (a, b, w) for a, b, w in network_edges
            if frozenset((a, b)) != frozenset((u, v))
        ]

        failed_graph = edges_to_graph(remaining_edges, terminals)
        reachable = reachable_nodes(failed_graph, terminals[0])
        disconnected = [t for t in terminals if t not in reachable]

        if disconnected:
            critical += 1
            # Report the smaller separated side so impact reflects the isolated locations
            other_side = [t for t in terminals if t in reachable]
            isolated = disconnected if len(disconnected) <= len(other_side) else other_side
            affected_terminals.update(isolated)
            bridge_impacts.append((len(isolated), u, v, isolated))

    bridge_impacts.sort(key=lambda item: item[0], reverse=True)

    print("Total bridges:", len(bridges))
    print("Bridges disconnecting required terminals:", critical)
    print("Required terminals affected by single-bridge failures:", len(affected_terminals), "/", len(terminals))
    if bridge_impacts:
        print("Top 3 highest-impact bridges (by isolated terminals):")
        for count, u, v, isolated in bridge_impacts[:3]:
            sample_names = [
                nodes[t]["name"] if nodes and t in nodes else t
                for t in isolated[:3]
            ]
            more = f" (+{len(isolated) - 3} more)" if len(isolated) > 3 else ""
            print(f"  - {u} <-> {v}: isolates {count} terminal(s) [{', '.join(sample_names)}{more}]")
    return len(bridges), critical, network_edges


def print_comparison_table(results):
    header = (
        f"{'Metric':<36} | {'Prim (MST)':<18} | {'Kruskal (MST)':<18} | {'Steiner (KMB)':<22}"
    )
    separator = "-" * len(header)
    print(separator)
    print("EXPERIMENT 1 COMPARISON TABLE")
    print(separator)
    print(header)
    print(separator)

    p, k, s = results["Prim"], results["Kruskal"], results["Steiner"]
    p_verts = len({u for e in p["edges"] for u in e[:2]})
    k_verts = len({u for e in k["edges"] for u in e[:2]})
    s_verts = len({u for e in s["edges"] for u in e[:2]})
    savings = p["cost"] - s["cost"]
    savings_pct = (savings / p["cost"]) * 100 if p["cost"] else 0.0

    rows = [
        ("Vertices in Network", f"{p_verts}", f"{k_verts}", f"{s_verts}"),
        ("Selected Edges", f"{len(p['edges'])}", f"{len(k['edges'])}", f"{len(s['edges'])}"),
        ("Construction Cost ($)", f"${p['cost']:,.2f}", f"${k['cost']:,.2f}", f"${s['cost']:,.2f}"),
        ("Savings vs MST Baseline", "$0.00 (0.00%)", "$0.00 (0.00%)", f"${savings:,.2f} ({savings_pct:.2f}%)"),
        ("Runtime (seconds)", f"{p['runtime']:.6f}", f"{k['runtime']:.6f}", f"{s['runtime']:.6f}"),
        ("Total Bridges (with existing lines)", f"{p['bridges']}", f"{k['bridges']}", f"{s['bridges']}"),
        ("Critical Bridges (cut terminals)", f"{p['critical']}", f"{k['critical']}", f"{s['critical']}"),
    ]

    for label, v1, v2, v3 in rows:
        print(f"{label:<36} | {v1:<18} | {v2:<18} | {v3:<22}")
    print(separator)
    print()


def run_dijkstra_analysis(graph, nodes, start_node, built_networks):
    start_time = perf_counter()
    distances, previous = dijkstra(graph, start_node)
    dijkstra_runtime = perf_counter() - start_time

    dc_name = nodes[start_node]["name"]
    plant_ids = [nid for nid, n in nodes.items() if n["type"] == "power_plant"]
    comm_ids = [nid for nid, n in nodes.items() if n["type"] == "community"]

    plants = sorted(
        ((nid, nodes[nid]["name"], distances[nid]) for nid in plant_ids if nid in distances),
        key=lambda item: item[2],
    )
    communities = sorted(
        (
            (nid, nodes[nid]["name"], distances[nid], nodes[nid].get("population", 0))
            for nid in comm_ids
            if nid in distances
        ),
        key=lambda item: item[2],
    )

    print("=" * 88)
    print(f"DIJKSTRA SHORTEST-PATH ANALYSIS FROM {dc_name.upper()} ({start_node})")
    print("=" * 88)
    print(f"Runtime on full candidate graph: {dijkstra_runtime:.6f} seconds")
    print(f"Reachable nodes: {len(distances)} / {len(graph)}")

    plant_dists = [d for _, _, d in plants]
    print(f"\nPower Plants ({len(plants)} reachable):")
    print(f"  Min path cost: ${min(plant_dists):,.2f} ({plants[0][1]})")
    print(f"  Avg path cost: ${sum(plant_dists) / len(plant_dists):,.2f}")
    print(f"  Max path cost: ${max(plant_dists):,.2f} ({plants[-1][1]})")

    print("\n  5 Nearest Power Plants:")
    for nid, name, cost in plants[:5]:
        path, _ = reconstruct_path(previous, start_node, nid)
        hops = len(path) - 1 if path else 0
        print(f"    - {name:<32} ({nid:<12}) | ${cost:>13,.2f} | {hops} hops")

    print("\n  5 Farthest Power Plants:")
    for nid, name, cost in plants[-5:]:
        path, _ = reconstruct_path(previous, start_node, nid)
        hops = len(path) - 1 if path else 0
        print(f"    - {name:<32} ({nid:<12}) | ${cost:>13,.2f} | {hops} hops")

    comm_dists = [d for _, _, d, _ in communities]
    print(f"\nCommunities ({len(communities)} reachable):")
    print(f"  Min path cost: ${min(comm_dists):,.2f} ({communities[0][1]})")
    print(f"  Avg path cost: ${sum(comm_dists) / len(comm_dists):,.2f}")
    print(f"  Max path cost: ${max(comm_dists):,.2f} ({communities[-1][1]})")

    print("\n  5 Nearest Communities:")
    for nid, name, cost, pop in communities[:5]:
        path, _ = reconstruct_path(previous, start_node, nid)
        hops = len(path) - 1 if path else 0
        print(f"    - {name:<42} (pop {pop:<5}) | ${cost:>13,.2f} | {hops} hops")

    print("\n  5 Farthest Communities:")
    for nid, name, cost, pop in communities[-5:]:
        path, _ = reconstruct_path(previous, start_node, nid)
        hops = len(path) - 1 if path else 0
        print(f"    - {name:<42} (pop {pop:<5}) | ${cost:>13,.2f} | {hops} hops")

    print("\nShortest-Path Cost Comparison Inside Built Networks vs. Full Graph:")
    print(f"  {'Network':<22} | {'Avg Cost to Plants':<20} | {'Avg Cost to Communities':<23}")
    print("  " + "-" * 71)
    print(
        f"  {'Full Candidate Graph':<22} | "
        f"${sum(plant_dists)/len(plant_dists):>17,.2f} | "
        f"${sum(comm_dists)/len(comm_dists):>20,.2f}"
    )
    for label, net_edges in built_networks.items():
        net_graph = edges_to_graph(net_edges)
        net_dist, _ = dijkstra(net_graph, start_node)
        avg_p = sum(net_dist[nid] for nid in plant_ids) / len(plant_ids)
        avg_c = sum(net_dist[nid] for nid in comm_ids) / len(comm_ids)
        print(f"  {label:<22} | ${avg_p:>17,.2f} | ${avg_c:>20,.2f}")
    print()
    return dijkstra_runtime, plant_dists, comm_dists


def _print_bar_chart(title, items, bar_width=36, log_scale=False):
    """Print an ASCII horizontal bar chart with exact values."""
    print(title)
    print("-" * 88)
    if not items:
        return

    if log_scale:
        min_pos = min(val for _, val, _ in items if val > 0)
        lo = math.log10(min_pos) - 0.5
        hi = max(math.log10(val) for _, val, _ in items if val > 0)
        span = hi - lo if hi > lo else 1.0
        for label, val, text in items:
            frac = (math.log10(val) - lo) / span if val > 0 else 0.0
            filled = max(1, round(frac * bar_width)) if val > 0 else 0
            bar = "#" * filled + "." * (bar_width - filled)
            print(f"  {label:<24} | {bar} | {text}")
    else:
        max_val = max(val for _, val, _ in items) or 1.0
        for label, val, text in items:
            filled = max(1, round((val / max_val) * bar_width)) if val > 0 else 0
            bar = "#" * filled + "." * (bar_width - filled)
            print(f"  {label:<24} | {bar} | {text}")
    print()


def print_terminal_charts(results, aug_results, dijkstra_rt, plant_dists, comm_dists):
    """Render terminal charts summarizing costs, counts, runtimes, and path distributions."""
    print("=" * 88)
    print("TERMINAL VISUALIZATION CHARTS (ACTUAL STATISTICS)")
    print("=" * 88)
    print()

    algos = ["Prim", "Kruskal", "Steiner"]
    labels = {"Prim": "Prim (MST)", "Kruskal": "Kruskal (MST)", "Steiner": "Steiner (KMB)"}

    # 1. Baseline Construction Cost Chart
    cost_items = []
    prim_cost = results["Prim"]["cost"]
    for key in algos:
        c = results[key]["cost"]
        e_cnt = len(results[key]["edges"])
        if key == "Steiner":
            diff = prim_cost - c
            pct = (diff / prim_cost) * 100
            txt = f"${c:,.2f} ({e_cnt} edges, saves ${diff:,.2f} / {pct:.2f}%)"
        else:
            txt = f"${c:,.2f} ({e_cnt} edges)"
        cost_items.append((labels[key], c, txt))
    _print_bar_chart("[CHART 1] BASELINE CONSTRUCTION COST ($)", cost_items)

    # 2. Stacked Baseline + Augmentation Reliable Cost Chart
    print("[CHART 2] BASELINE + GREEDY AUGMENTATION TOTAL COST ($)  [#: Base | +: Backup]")
    print("-" * 88)
    bar_width = 36
    max_total = max(results[k]["cost"] + aug_results[k]["added_cost"] for k in algos) or 1.0
    for key in algos:
        base = results[key]["cost"]
        added = aug_results[key]["added_cost"]
        total = base + added
        base_chars = max(1, round((base / max_total) * bar_width))
        add_chars = max(1, round((total / max_total) * bar_width) - base_chars)
        pad_chars = max(0, bar_width - base_chars - add_chars)
        bar = "#" * base_chars + "+" * add_chars + "." * pad_chars
        n_added = len(aug_results[key]["added_edges"])
        n_unfix = len(aug_results[key]["remaining_critical"])
        print(
            f"  {labels[key]:<24} | {bar} | ${total:,.2f} "
            f"(+{n_added} backup, {n_unfix} unfixable)"
        )
    print()

    # 3. Structural & Fragility Counts Chart
    print("[CHART 3] NETWORK STRUCTURE & FRAGILITY COUNTS")
    print("-" * 88)
    max_count = max(len(results["Prim"]["edges"]) + 1, 1)
    for key in algos:
        verts = len({u for e in results[key]["edges"] for u in e[:2]})
        edges_cnt = len(results[key]["edges"])
        bridges = results[key]["bridges"]
        crit = results[key]["critical"]
        n_added = len(aug_results[key]["added_edges"])
        print(f"  {labels[key]}:")
        for metric_name, val in [
            ("    Vertices Used", verts),
            ("    Selected Edges", edges_cnt),
            ("    Bridges (existing)", bridges),
            ("    Critical Bridges", crit),
            ("    Backup Lines Added", n_added),
        ]:
            filled = max(1, round((val / max_count) * bar_width)) if val > 0 else 0
            bar = "#" * filled + "." * (bar_width - filled)
            print(f"  {metric_name:<24} | {bar} | {val}")
    print()

    # 4. Algorithm Runtime Chart (log scale in ms)
    runtime_items = [
        ("Dijkstra (SSSP)", dijkstra_rt * 1000, f"{dijkstra_rt * 1000:.4f} ms ({dijkstra_rt:.6f} s)"),
        ("Prim (MST)", results["Prim"]["runtime"] * 1000, f"{results['Prim']['runtime'] * 1000:.4f} ms ({results['Prim']['runtime']:.6f} s)"),
        ("Kruskal (MST)", results["Kruskal"]["runtime"] * 1000, f"{results['Kruskal']['runtime'] * 1000:.4f} ms ({results['Kruskal']['runtime']:.6f} s)"),
        ("Steiner (KMB)", results["Steiner"]["runtime"] * 1000, f"{results['Steiner']['runtime'] * 1000:.4f} ms ({results['Steiner']['runtime']:.6f} s)"),
    ]
    _print_bar_chart("[CHART 4] ALGORITHM EXECUTION RUNTIME (ms, log scale)", runtime_items, log_scale=True)

    # 5. Dijkstra Shortest-Path Cost Distribution Histogram
    print("[CHART 5] DIJKSTRA SHORTEST-PATH COST DISTRIBUTION FROM IU DATA CENTER")
    print("-" * 88)
    buckets = [
        ("$0M - $5M", 0, 5_000_000),
        ("$5M - $10M", 5_000_000, 10_000_000),
        ("$10M - $15M", 10_000_000, 15_000_000),
        ("$15M - $20M", 15_000_000, 20_000_000),
        ("$20M+", 20_000_000, math.inf),
    ]
    max_bucket = 1
    bucket_counts = []
    for b_label, lo, hi in buckets:
        p_cnt = sum(1 for d in plant_dists if lo <= d < hi)
        c_cnt = sum(1 for d in comm_dists if lo <= d < hi)
        bucket_counts.append((b_label, p_cnt, c_cnt))
        max_bucket = max(max_bucket, p_cnt, c_cnt)

    for b_label, p_cnt, c_cnt in bucket_counts:
        p_bar = "P" * round((p_cnt / max_bucket) * 28) if p_cnt else ""
        c_bar = "C" * round((c_cnt / max_bucket) * 28) if c_cnt else ""
        print(f"  {b_label:<12} | Plants      ({p_cnt:>2}): {p_bar}")
        print(f"  {'':<12} | Communities ({c_cnt:>2}): {c_bar}")
    print()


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
    prim_bridges, prim_critical, prim_with_existing = report_fragility(
        "Prim", prim_edges, graph_data["existing_edges"], terminals, graph_data["nodes"]
    )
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
    kruskal_bridges, kruskal_critical, kruskal_with_existing = report_fragility(
        "Kruskal", kruskal_edges, graph_data["existing_edges"], terminals, graph_data["nodes"]
    )
    print()

    # run steiner approximation for required terminals
    start_time = perf_counter()
    steiner_edges, steiner_cost = steiner_tree(graph, terminals)
    steiner_runtime = perf_counter() - start_time

    print("Steiner (KMB approximation)")
    print("Edges:", len(steiner_edges))
    print(f"Estimated construction cost: ${steiner_cost:,.2f}")
    print(f"Runtime: {steiner_runtime:.6f} seconds")
    steiner_bridges, steiner_critical, steiner_with_existing = report_fragility(
        "Steiner", steiner_edges, graph_data["existing_edges"], terminals, graph_data["nodes"]
    )
    print()

    results = {
        "Prim": {
            "edges": prim_edges, "cost": prim_cost, "runtime": prim_runtime,
            "bridges": prim_bridges, "critical": prim_critical,
        },
        "Kruskal": {
            "edges": kruskal_edges, "cost": kruskal_cost, "runtime": kruskal_runtime,
            "bridges": kruskal_bridges, "critical": kruskal_critical,
        },
        "Steiner": {
            "edges": steiner_edges, "cost": steiner_cost, "runtime": steiner_runtime,
            "bridges": steiner_bridges, "critical": steiner_critical,
        },
    }

    print_comparison_table(results)

    dijkstra_rt, plant_dists, comm_dists = run_dijkstra_analysis(
        graph,
        graph_data["nodes"],
        start_node,
        {
            "Prim (MST)": prim_edges,
            "Kruskal (MST)": kruskal_edges,
            "Steiner (KMB)": steiner_edges,
        },
    )

    aug_results = {
        "Prim": greedy_augment(graph, prim_with_existing, terminals),
        "Kruskal": greedy_augment(graph, kruskal_with_existing, terminals),
        "Steiner": greedy_augment(graph, steiner_with_existing, terminals),
    }

    print_terminal_charts(results, aug_results, dijkstra_rt, plant_dists, comm_dists)

if __name__ == "__main__":
    main()
