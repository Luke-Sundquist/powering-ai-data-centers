import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src.greedy_augment import edges_to_graph, greedy_augment, survives_single_failures


def test_already_reliable_adds_nothing():
    cycle = [("A", "B", 1), ("B", "C", 1), ("C", "A", 1)]
    result = greedy_augment(edges_to_graph(cycle), cycle, ["A", "B", "C"])
    assert result["added_edges"] == []
    assert result["remaining_critical"] == []


def test_picks_best_cost_per_bridge():
    # Tree A-B-C-D. Options: A-D costs 9 and protects all 3 bridges (3 each);
    # B-C backup costs 2 for 1 bridge (2 each); A-C costs 5 for 2 (2.5 each).
    tree = [("A", "B", 0), ("B", "C", 0), ("C", "D", 0)]
    graph = edges_to_graph(tree + [("A", "D", 9), ("A", "C", 5)])
    graph["B"].append(("X", 1)); graph["X"] = [("B", 1), ("C", 1)]
    graph["C"].append(("X", 1))  # B-X-C route costs 2 and protects B-C
    result = greedy_augment(graph, tree, ["A", "B", "C", "D"])
    first = result["rounds"][0]
    assert first["cost"] == 2 and first["protected"] == 1
    assert result["remaining_critical"] == []
    assert survives_single_failures(tree + result["added_edges"], ["A", "B", "C", "D"])


def test_route_through_outside_node():
    # Steiner-style: backup must go through S, which isn't in the network.
    tree = [("plant", "dc", 4)]
    graph = edges_to_graph(tree + [("plant", "S", 3), ("S", "dc", 3)])
    result = greedy_augment(graph, tree, ["plant", "dc"])
    assert result["added_cost"] == 6
    assert len(result["added_edges"]) == 2
    assert survives_single_failures(tree + result["added_edges"], ["plant", "dc"])


def test_dead_end_without_terminals_is_ignored():
    # E is a transmission endpoint with only one line; it isn't required,
    # so the A-E bridge doesn't matter.
    tree = [("A", "B", 1), ("A", "E", 0)]
    graph = edges_to_graph(tree + [("B", "X", 1), ("X", "A", 1)])
    result = greedy_augment(graph, tree, ["A", "B"])
    assert result["remaining_critical"] == []
    assert {frozenset(e[:2]) for e in result["ignored_bridges"]} == {frozenset(("A", "E"))}


def test_unfixable_bridge_is_reported():
    tree = [("A", "B", 1)]
    result = greedy_augment(edges_to_graph(tree), tree, ["A", "B"])
    assert result["added_edges"] == []
    assert len(result["remaining_critical"]) == 1


def test_random_graphs_end_reliable_when_possible():
    rng = random.Random(405)
    for _ in range(150):
        n = rng.randint(2, 9)
        nodes = list(range(n))
        # random spanning tree, then extra random lines
        tree = [(i, rng.randrange(i), rng.randint(0, 9)) for i in range(1, n)]
        extra = []
        for _ in range(rng.randint(0, 12)):
            u, v = rng.sample(nodes, 2)
            extra.append((u, v, rng.randint(0, 9)))
        graph = edges_to_graph(tree + extra, nodes)
        terminals = rng.sample(nodes, rng.randint(2, n))

        result = greedy_augment(graph, tree, terminals)
        final = tree + result["added_edges"]
        if result["remaining_critical"]:
            assert not survives_single_failures(final, terminals)
        else:
            assert survives_single_failures(final, terminals)
