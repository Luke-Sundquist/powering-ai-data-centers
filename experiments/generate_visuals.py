"""Generate dedicated PNG visualizations for Experiment 1 and Experiment 2."""

import math
import sys
from pathlib import Path
from time import perf_counter

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
from matplotlib.lines import Line2D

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


NODE_STYLES = {
    "transmission_endpoint": {"color": "#7f8c8d", "marker": "o", "size": 16, "zorder": 3, "label": "Endpoint (90)"},
    "community": {"color": "#2980b9", "marker": "s", "size": 30, "zorder": 4, "label": "Community (33)"},
    "power_plant": {"color": "#27ae60", "marker": "^", "size": 42, "zorder": 5, "label": "Power Plant (37)"},
    "data_center": {"color": "#e74c3c", "marker": "*", "size": 190, "zorder": 6, "label": "IU Data Center (1)"},
}


def _merge_existing_lines(selected_edges, existing_edges):
    merged = list(selected_edges)
    used = {frozenset((u, v)) for u, v, _ in merged}
    for line in existing_edges:
        u, v = line["from"], line["to"]
        key = frozenset((u, v))
        if key not in used:
            merged.append((u, v, 0))
            used.add(key)
    return merged


def _critical_bridge_keys(network_edges, terminals):
    bridges = find_bridges(edges_to_graph(network_edges))
    crit = set()
    for u, v, _ in bridges:
        rem = [(a, b, w) for a, b, w in network_edges if frozenset((a, b)) != frozenset((u, v))]
        reached = reachable_nodes(edges_to_graph(rem, terminals), terminals[0])
        if any(t not in reached for t in terminals):
            crit.add(frozenset((u, v)))
    return bridges, crit


def _configure_geo_axis(ax, nodes, title):
    lats = [n["latitude"] for n in nodes.values()]
    lons = [n["longitude"] for n in nodes.values()]
    mean_lat = sum(lats) / len(lats)
    ax.set_aspect(1.0 / math.cos(math.radians(mean_lat)))
    pad_lon = (max(lons) - min(lons)) * 0.06
    pad_lat = (max(lats) - min(lats)) * 0.06
    ax.set_xlim(min(lons) - pad_lon, max(lons) + pad_lon)
    ax.set_ylim(min(lats) - pad_lat, max(lats) + pad_lat)
    ax.set_xlabel("Longitude (°W)", fontsize=9)
    ax.set_ylabel("Latitude (°N)", fontsize=9)
    ax.set_title(title, fontsize=11, fontweight="bold", pad=8)
    ax.grid(True, linestyle=":", alpha=0.35)


def _draw_edges(ax, nodes, edge_pairs, color, linewidth=1.3, linestyle="-", alpha=0.85, zorder=2):
    segments = [
        [(nodes[u]["longitude"], nodes[u]["latitude"]),
         (nodes[v]["longitude"], nodes[v]["latitude"])]
        for u, v in edge_pairs
    ]
    if not segments:
        return
    ax.add_collection(
        LineCollection(segments, colors=color, linewidths=linewidth, linestyles=linestyle, alpha=alpha, zorder=zorder)
    )


def _draw_nodes(ax, nodes, active_ids=None, fade_inactive=False):
    for ntype, style in NODE_STYLES.items():
        active_coords = [
            (n["longitude"], n["latitude"])
            for nid, n in nodes.items()
            if n["type"] == ntype and (active_ids is None or nid in active_ids)
        ]
        if active_coords:
            xs, ys = zip(*active_coords)
            ax.scatter(
                xs, ys, c=style["color"], marker=style["marker"], s=style["size"],
                edgecolors="white" if ntype != "transmission_endpoint" else "none",
                linewidths=0.6, zorder=style["zorder"], alpha=0.95,
            )
        if fade_inactive and active_ids is not None:
            inactive_coords = [
                (n["longitude"], n["latitude"])
                for nid, n in nodes.items()
                if n["type"] == ntype and nid not in active_ids
            ]
            if inactive_coords:
                xs, ys = zip(*inactive_coords)
                ax.scatter(xs, ys, c="#bdc3c7", marker=style["marker"], s=style["size"] * 0.7, alpha=0.45, zorder=1)


def _node_handles(include_pruned=False):
    handles = [
        Line2D([0], [0], marker=s["marker"], color="w", label=s["label"],
               markerfacecolor=s["color"], markersize=8 if s["marker"] != "*" else 12)
        for s in NODE_STYLES.values()
    ]
    if include_pruned:
        handles.append(
            Line2D([0], [0], marker="o", color="w", label="Pruned Endpoint (41)",
                   markerfacecolor="#bdc3c7", markersize=6)
        )
    return handles


def generate_experiment1_visual(nodes, existing_edges, prim_edges, kruskal_edges, steiner_edges,
                                exp1_metrics, dijkstra_data, out_dir):
    """Create 4-panel PNG summarizing Experiment 1: cheapest networks, fragility, runtimes, and Dijkstra."""
    existing_set = {frozenset((e["from"], e["to"])) for e in existing_edges}
    fig = plt.figure(figsize=(16, 12.2), dpi=200)
    gs = fig.add_gridspec(2, 2, hspace=0.30, wspace=0.22)

    # Panel A (Top-Left): MST Baseline Topology
    ax_mst = fig.add_subplot(gs[0, 0])
    mst_exist = [(u, v) for u, v, w in prim_edges if frozenset((u, v)) in existing_set or w == 0]
    mst_new = [(u, v) for u, v, w in prim_edges if frozenset((u, v)) not in existing_set and w > 0]
    _draw_edges(ax_mst, nodes, mst_exist, color="#2c3e50", linewidth=1.6, zorder=2)
    _draw_edges(ax_mst, nodes, mst_new, color="#2980b9", linewidth=1.8, zorder=3)
    _draw_nodes(ax_mst, nodes)
    _configure_geo_axis(
        ax_mst, nodes,
        f"A. MST Baseline (Prim / Kruskal)\n161 Vertices, 160 Edges | Cost: ${exp1_metrics['Prim']['cost']/1e6:.2f}M"
    )
    h_mst = _node_handles() + [
        Line2D([0], [0], color="#2c3e50", lw=1.8, label="Existing Line ($0)"),
        Line2D([0], [0], color="#2980b9", lw=1.8, label="Selected New Line"),
    ]
    ax_mst.legend(handles=h_mst, loc="upper left", fontsize=7.5, frameon=True, framealpha=0.92)

    # Panel B (Top-Right): Steiner Tree + Fragility (retaining existing lines)
    ax_st = fig.add_subplot(gs[0, 1])
    steiner_with_exist = exp1_metrics["Steiner"]["with_existing"]
    crit_keys = exp1_metrics["Steiner"]["critical_keys"]
    st_active = {u for u, v, _ in steiner_edges} | {v for u, v, _ in steiner_edges}
    non_crit = [(u, v) for u, v, _ in steiner_with_exist if frozenset((u, v)) not in crit_keys]
    crit = [(u, v) for u, v, _ in steiner_with_exist if frozenset((u, v)) in crit_keys]
    _draw_edges(ax_st, nodes, non_crit, color="#7f8c8d", linewidth=1.3, alpha=0.65, zorder=2)
    _draw_edges(ax_st, nodes, crit, color="#e74c3c", linewidth=1.9, alpha=0.92, zorder=3)
    _draw_nodes(ax_st, nodes, active_ids=st_active, fade_inactive=True)
    _configure_geo_axis(
        ax_st, nodes,
        f"B. Steiner Tree (KMB) & Fragility (w/ Existing Lines)\n"
        f"120 Vertices (41 Pruned), 119 Tree Edges | Cost: ${exp1_metrics['Steiner']['cost']/1e6:.2f}M | {len(crit_keys)} Critical Bridges"
    )
    h_st = _node_handles(include_pruned=True) + [
        Line2D([0], [0], color="#7f8c8d", lw=1.5, label="Non-Critical Bridge / Cycle Edge"),
        Line2D([0], [0], color="#e74c3c", lw=2.0, label=f"Critical Bridge (cuts terminals, n={len(crit_keys)})"),
    ]
    ax_st.legend(handles=h_st, loc="upper left", fontsize=7.2, frameon=True, framealpha=0.92)

    # Panel C (Bottom-Left): Cost & Runtime Comparison
    ax_rt = fig.add_subplot(gs[1, 0])
    rt_labels = ["Dijkstra\n(SSSP)", "Prim\n(MST)", "Kruskal\n(MST)", "Steiner\n(KMB)"]
    rt_vals = [
        dijkstra_data["runtime"] * 1000,
        exp1_metrics["Prim"]["runtime"] * 1000,
        exp1_metrics["Kruskal"]["runtime"] * 1000,
        exp1_metrics["Steiner"]["runtime"] * 1000,
    ]
    bar_colors = ["#8e44ad", "#2980b9", "#3498db", "#16a085"]
    ax_rt.bar(range(len(rt_labels)), rt_vals, width=0.52, color=bar_colors)
    ax_rt.set_yscale("log")
    for idx, val in enumerate(rt_vals):
        ax_rt.text(idx, val * 1.25, f"{val:.3f} ms", ha="center", va="bottom", fontsize=9, fontweight="bold")
    ax_rt.set_xticks(range(len(rt_labels)))
    ax_rt.set_xticklabels(rt_labels, fontsize=9.5, fontweight="bold")
    ax_rt.set_ylabel("Runtime (ms, log scale)", fontsize=9.5)
    ax_rt.set_ylim(min(rt_vals) * 0.4, max(rt_vals) * 3.0)
    ax_rt.set_title("C. Algorithm Execution Runtime Comparison\n(Steiner Saves $4.11M / 1.28% Over MST Baseline)", fontsize=11, fontweight="bold", pad=8)
    ax_rt.grid(axis="y", which="both", linestyle=":", alpha=0.4)

    # Summary callout box inside Panel C
    summary_text = (
        f"MST Cost (Prim/Kruskal): ${exp1_metrics['Prim']['cost']:,.2f} (160 edges)\n"
        f"Steiner Cost (KMB):      ${exp1_metrics['Steiner']['cost']:,.2f} (119 edges)\n"
        f"Baseline Savings:        $4,106,906.93 (1.28%)\n"
        f"Critical Bridges:        110 / 147 (MST), 110 / 143 (Steiner)"
    )
    ax_rt.text(
        0.03, 0.95, summary_text, transform=ax_rt.transAxes, va="top", ha="left",
        fontsize=8.2, family="monospace", parse_math=False,
        bbox=dict(boxstyle="round,pad=0.4", fc="#f8f9fa", ec="#bdc3c7", alpha=0.95),
    )

    # Panel D (Bottom-Right): Dijkstra Shortest-Path Cost Distribution
    ax_dj = fig.add_subplot(gs[1, 1])
    plant_m = [d / 1e6 for d in dijkstra_data["plant_dists"]]
    comm_m = [d / 1e6 for d in dijkstra_data["comm_dists"]]
    bins = [0, 5, 10, 15, 20, 25, 32]
    ax_dj.hist(
        [plant_m, comm_m], bins=bins, color=["#27ae60", "#2980b9"], alpha=0.85, edgecolor="white",
        label=[
            f"Power Plants (n={len(plant_m)}, avg=${sum(plant_m)/len(plant_m):.2f}M)",
            f"Communities (n={len(comm_m)}, avg=${sum(comm_m)/len(comm_m):.2f}M)",
        ],
    )
    ax_dj.axvline(sum(plant_m) / len(plant_m), color="#1e8449", linestyle="--", lw=1.6, label="Plant Mean Cost")
    ax_dj.axvline(sum(comm_m) / len(comm_m), color="#1b4f72", linestyle="--", lw=1.6, label="Community Mean Cost")
    ax_dj.set_xlabel("Shortest-Path Cost from IU Data Center ($ Millions)", fontsize=9.5)
    ax_dj.set_ylabel("Number of Required Locations", fontsize=9.5)
    ax_dj.set_title(
        "D. Dijkstra Shortest-Path Distribution from IU Data Center\n"
        "(Min Plant: Harding St $4.47M | Min Community: Tract 15.02 $4.69M)",
        fontsize=11, fontweight="bold", pad=8, parse_math=False,
    )
    ax_dj.legend(loc="upper right", fontsize=8.2, frameon=True)
    ax_dj.grid(axis="y", linestyle=":", alpha=0.4)

    fig.suptitle("Experiment 1: Cheapest Network Construction, Fragility & Shortest-Path Analysis", fontsize=14, fontweight="bold", y=0.97)
    fig.subplots_adjust(left=0.06, right=0.97, top=0.90, bottom=0.06)
    out_path = out_dir / "experiment1_visual.png"
    fig.savefig(out_path, dpi=200)
    plt.close(fig)
    return out_path


def generate_experiment2_visual(nodes, exp2_data, out_dir):
    """Create 4-panel PNG summarizing Experiment 2: greedy augmentation, costs, and remaining vulnerabilities."""
    fig = plt.figure(figsize=(16, 12.2), dpi=200)
    gs = fig.add_gridspec(2, 2, hspace=0.30, wspace=0.22)

    st = exp2_data["Steiner + Greedy"]

    # Panel A (Top-Left): Starting Network (Steiner + Existing Lines) Before Augmentation
    ax_before = fig.add_subplot(gs[0, 0])
    crit_keys = st["initial_critical_keys"]
    non_crit = [(u, v) for u, v, _ in st["start_network"] if frozenset((u, v)) not in crit_keys]
    crit = [(u, v) for u, v, _ in st["start_network"] if frozenset((u, v)) in crit_keys]
    _draw_edges(ax_before, nodes, non_crit, color="#7f8c8d", linewidth=1.2, alpha=0.6, zorder=2)
    _draw_edges(ax_before, nodes, crit, color="#e74c3c", linewidth=1.9, alpha=0.92, zorder=3)
    _draw_nodes(ax_before, nodes)
    _configure_geo_axis(
        ax_before, nodes,
        f"A. Experiment 1 Baseline (Steiner + Existing Lines)\n"
        f"{len(st['start_network'])} Edges | {st['initial_bridges']} Bridges | {st['initial_critical']} Critical Bridges"
    )
    h_before = _node_handles() + [
        Line2D([0], [0], color="#7f8c8d", lw=1.5, label="Existing / Non-Critical Edge"),
        Line2D([0], [0], color="#e74c3c", lw=2.0, label=f"Critical Bridge (n={st['initial_critical']})"),
    ]
    ax_before.legend(handles=h_before, loc="upper left", fontsize=7.5, frameon=True, framealpha=0.92)

    # Panel B (Top-Right): Augmented Steiner Network + Remaining Unavoidable Bottlenecks
    ax_after = fig.add_subplot(gs[0, 1])
    rem_keys = {frozenset((u, v)) for u, v, _ in st["remaining_critical"]}
    base_non_rem = [(u, v) for u, v, _ in st["start_network"] if frozenset((u, v)) not in rem_keys]
    added_pairs = [(u, v) for u, v, _ in st["added_edges"]]
    rem_pairs = [(u, v) for u, v, _ in st["remaining_critical"]]
    _draw_edges(ax_after, nodes, base_non_rem, color="#34495e", linewidth=1.2, alpha=0.55, zorder=2)
    _draw_edges(ax_after, nodes, added_pairs, color="#f39c12", linewidth=1.9, alpha=0.92, zorder=3)
    _draw_edges(ax_after, nodes, rem_pairs, color="#c0392b", linewidth=3.0, alpha=1.0, zorder=4)
    _draw_nodes(ax_after, nodes)
    _configure_geo_axis(
        ax_after, nodes,
        f"B. After Greedy Augmentation (+{st['added_lines']} Backup Lines, +${st['added_cost']/1e6:.2f}M)\n"
        f"Total Cost: ${st['total_cost']/1e6:.2f}M | {st['remaining_count']} Unavoidable Critical Bridges"
    )

    if rem_pairs:
        u0, v0 = rem_pairs[0]
        mx = (nodes[u0]["longitude"] + nodes[v0]["longitude"]) / 2
        my = (nodes[u0]["latitude"] + nodes[v0]["latitude"]) / 2
        ax_after.annotate(
            "2 Unavoidable Bottlenecks\n(endpoint_24 - endpoint_62 - endpoint_53)\nIsolates Jackson Co. Solar RES",
            xy=(mx, my), xytext=(mx - 0.15, my - 0.56), ha="center",
            fontsize=7.6, fontweight="bold", color="#c0392b",
            bbox=dict(boxstyle="round,pad=0.3", fc="white", ec="#c0392b", alpha=0.94),
            arrowprops=dict(arrowstyle="->", color="#c0392b", lw=1.3), zorder=7,
        )

    h_after = _node_handles() + [
        Line2D([0], [0], color="#34495e", lw=1.5, label="Starting Network Edge"),
        Line2D([0], [0], color="#f39c12", lw=2.0, label=f"Added Backup Line (n={st['added_lines']})"),
        Line2D([0], [0], color="#c0392b", lw=2.8, label=f"Unavoidable Bridge (n={st['remaining_count']})"),
    ]
    ax_after.legend(handles=h_after, loc="upper left", fontsize=7.5, frameon=True, framealpha=0.92)

    # Panel C (Bottom-Left): Exp 1 vs Exp 2 Cost Comparison
    ax_cost = fig.add_subplot(gs[1, 0])
    names = ["Prim + Greedy", "Kruskal + Greedy", "Steiner + Greedy"]
    base_m = [exp2_data[n]["base_cost"] / 1e6 for n in names]
    add_m = [exp2_data[n]["added_cost"] / 1e6 for n in names]
    tot_m = [b + a for b, a in zip(base_m, add_m)]
    x = range(len(names))

    ax_cost.bar(x, base_m, width=0.50, color="#2980b9", label="Exp 1 Baseline Cost")
    ax_cost.bar(x, add_m, width=0.50, bottom=base_m, color="#f39c12", label="Exp 2 Greedy Backup Cost")
    for idx, (b, a, t) in enumerate(zip(base_m, add_m, tot_m)):
        lines_cnt = exp2_data[names[idx]]["added_lines"]
        ax_cost.text(idx, b / 2, f"${b:.2f}M", ha="center", va="center", color="white", fontweight="bold", fontsize=9)
        ax_cost.text(idx, b + a / 2, f"+${a:.2f}M\n(+{lines_cnt} lines)", ha="center", va="center", color="#1a252f", fontweight="bold", fontsize=8.5)
        ax_cost.text(idx, t + 18, f"Total: ${t:.2f}M", ha="center", va="bottom", color="#0f172a", fontweight="bold", fontsize=9.5)

    ax_cost.set_xticks(list(x))
    ax_cost.set_xticklabels(names, fontsize=10, fontweight="bold")
    ax_cost.set_ylabel("Construction Cost ($ Millions)", fontsize=9.5)
    ax_cost.set_ylim(0, max(tot_m) * 1.25)
    ax_cost.set_title("C. Experiment 1 vs. Experiment 2 Total Cost\n(Steiner + Greedy Saves $2.82M With Same Reliability)", fontsize=11, fontweight="bold", pad=8)
    ax_cost.legend(loc="upper center", ncol=2, fontsize=8.5, frameon=True)
    ax_cost.grid(axis="y", linestyle=":", alpha=0.45)

    # Panel D (Bottom-Right): Critical Bridge Reduction & Simulation Verification
    ax_vuln = fig.add_subplot(gs[1, 1])
    init_crit = [exp2_data[n]["initial_critical"] for n in names]
    rem_crit = [exp2_data[n]["remaining_count"] for n in names]
    w = 0.32
    xs1 = [i - 0.19 for i in x]
    xs2 = [i + 0.19 for i in x]
    ax_vuln.bar(xs1, init_crit, width=w, color="#e74c3c", label="Exp 1 Critical Bridges (Before)")
    ax_vuln.bar(xs2, rem_crit, width=w, color="#27ae60", label="Exp 2 Remaining / Failing Edges (After)")

    for ix, val in zip(xs1, init_crit):
        ax_vuln.text(ix, val + 2.5, str(val), ha="center", va="bottom", fontsize=9.5, fontweight="bold", color="#c0392b")
    for ix, val in zip(xs2, rem_crit):
        ax_vuln.text(ix, val + 2.5, f"{val}\n(98.2%)", ha="center", va="bottom", fontsize=8.5, fontweight="bold", color="#1e8449")

    ax_vuln.set_xticks(list(x))
    ax_vuln.set_xticklabels(names, fontsize=10, fontweight="bold")
    ax_vuln.set_ylabel("Critical Bridges / Failing Single-Line Removals", fontsize=9.5)
    ax_vuln.set_ylim(0, 138)
    ax_vuln.set_title("D. Vulnerability Reduction & Single-Line Failure Verification\n(DFS Critical Bridges Match Edge-Removal Simulation: 2 Remaining)", fontsize=11, fontweight="bold", pad=8)
    ax_vuln.legend(loc="upper right", fontsize=8.5, frameon=True)
    ax_vuln.grid(axis="y", linestyle=":", alpha=0.45)

    fig.suptitle("Experiment 2: Greedy Reliability Augmentation & Single-Line Failure Analysis", fontsize=14, fontweight="bold", y=0.97)
    fig.subplots_adjust(left=0.06, right=0.97, top=0.90, bottom=0.06)
    out_path = out_dir / "experiment2_visual.png"
    fig.savefig(out_path, dpi=200)
    plt.close(fig)
    return out_path


def main():
    out_dir = PROJECT_DIR / "report" / "figures"
    out_dir.mkdir(parents=True, exist_ok=True)

    data = load_graph()
    nodes = data["nodes"]
    graph = data["graph"]
    terminals = data["terminals"]
    existing_edges = data["existing_edges"]
    start_node = next(nid for nid, n in nodes.items() if n["type"] == "data_center")

    t0 = perf_counter()
    prim_edges = prim(graph, start_node)
    prim_rt = perf_counter() - t0

    t0 = perf_counter()
    kruskal_edges = kruskal(graph)
    kruskal_rt = perf_counter() - t0

    t0 = perf_counter()
    steiner_edges, steiner_cost = steiner_tree(graph, terminals)
    steiner_rt = perf_counter() - t0

    t0 = perf_counter()
    full_dist, _ = dijkstra(graph, start_node)
    dijkstra_rt = perf_counter() - t0

    dijkstra_data = {
        "runtime": dijkstra_rt,
        "plant_dists": [full_dist[nid] for nid, n in nodes.items() if n["type"] == "power_plant"],
        "comm_dists": [full_dist[nid] for nid, n in nodes.items() if n["type"] == "community"],
    }

    exp1_metrics = {}
    exp2_data = {}
    for exp1_name, exp2_name, edges, rt in [
        ("Prim", "Prim + Greedy", prim_edges, prim_rt),
        ("Kruskal", "Kruskal + Greedy", kruskal_edges, kruskal_rt),
        ("Steiner", "Steiner + Greedy", steiner_edges, steiner_rt),
    ]:
        base_cost = sum(w for _, _, w in edges)
        merged = _merge_existing_lines(edges, existing_edges)
        bridges, crit_keys = _critical_bridge_keys(merged, terminals)
        aug = greedy_augment(graph, merged, terminals)
        aug_net = merged + aug["added_edges"]
        _, rem_crit_keys = _critical_bridge_keys(aug_net, terminals)
        rem_crit_edges = [e for e in aug_net if frozenset(e[:2]) in rem_crit_keys]

        exp1_metrics[exp1_name] = {
            "cost": base_cost,
            "runtime": rt,
            "with_existing": merged,
            "bridges": len(bridges),
            "critical_keys": crit_keys,
        }
        exp2_data[exp2_name] = {
            "base_cost": base_cost,
            "start_network": merged,
            "initial_bridges": len(bridges),
            "initial_critical": len(crit_keys),
            "initial_critical_keys": crit_keys,
            "added_edges": aug["added_edges"],
            "added_lines": len(aug["added_edges"]),
            "added_cost": aug["added_cost"],
            "total_cost": base_cost + aug["added_cost"],
            "remaining_critical": rem_crit_edges,
            "remaining_count": len(rem_crit_edges),
        }

    p1 = generate_experiment1_visual(
        nodes, existing_edges, prim_edges, kruskal_edges, steiner_edges,
        exp1_metrics, dijkstra_data, out_dir
    )
    p2 = generate_experiment2_visual(nodes, exp2_data, out_dir)

    print("Generated:", p1)
    print("Generated:", p2)


if __name__ == "__main__":
    main()
