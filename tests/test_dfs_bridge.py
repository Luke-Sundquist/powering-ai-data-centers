import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src.dfs_bridge import find_bridges, is_two_edge_connected

def make_graph(edges, vertices=()):
    graph = {v: [] for v in vertices}
    for u, v, w in edges:
        graph.setdefault(u, []).append((v, w))
        graph.setdefault(v, []).append((u, w))
    return graph

def as_set(bridges):
    """Compare bridges without caring about order or edge direction."""
    return {frozenset((u, v)) for u, v, _ in bridges}

def test_tree_every_edge_is_bridge():
    edges = [("A", "B", 1), ("B", "C", 2), ("B", "D", 3)]
    g = make_graph(edges)
    assert as_set(find_bridges(g)) == as_set(edges)
    assert not is_two_edge_connected(g)

def test_cycle_has_no_bridges():
    g = make_graph([("A", "B", 1), ("B", "C", 1), ("C", "D", 1), ("D", "A", 1)])
    assert find_bridges(g) == []
    assert is_two_edge_connected(g)


def test_two_cycles_joined_by_one_edge():
    g = make_graph([
        ("A", "B", 1), ("B", "C", 1), ("C", "A", 1),
        ("D", "E", 1), ("E", "F", 1), ("F", "D", 1),
        ("C", "D", 7),  # the only link between the two cycles
    ])
    assert as_set(find_bridges(g)) == {frozenset(("C", "D"))}

def test_disconnected_graph():
    g = make_graph([("A", "B", 1), ("C", "D", 1), ("D", "E", 1), ("E", "C", 1)])
    assert as_set(find_bridges(g)) == {frozenset(("A", "B"))}
    assert not is_two_edge_connected(g)

