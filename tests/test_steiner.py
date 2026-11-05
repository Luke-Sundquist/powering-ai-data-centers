import unittest

from src.steiner import steiner_tree


def graph_from_edges(edges, extra_vertices=()):
    graph = {vertex: [] for vertex in extra_vertices}
    for u, v, weight in edges:
        graph.setdefault(u, []).append((v, weight))
        graph.setdefault(v, []).append((u, weight))
    return graph


class SteinerTreeTests(unittest.TestCase):
    def test_uses_shared_intermediate_vertex(self):
        graph = graph_from_edges([
            ("A", "S", 1), ("B", "S", 1), ("C", "S", 1),
            ("A", "B", 3), ("B", "C", 3), ("A", "C", 3),
        ])
        edges, cost = steiner_tree(graph, ["A", "B", "C"])
        self.assertEqual(cost, 3)
        self.assertEqual({frozenset((u, v)) for u, v, _ in edges}, {
            frozenset(("A", "S")), frozenset(("B", "S")), frozenset(("C", "S"))
        })

    def test_shared_paths_are_counted_once(self):
        graph = graph_from_edges([
            ("A", "X", 1), ("X", "Y", 1), ("Y", "B", 1),
            ("Y", "C", 1), ("A", "C", 9),
        ])
        edges, cost = steiner_tree(graph, ["A", "B", "C"])
        self.assertEqual(cost, 4)
        self.assertEqual(len(edges), 4)

    def test_disconnected_nonterminal_is_allowed(self):
        graph = graph_from_edges([("A", "B", 2)], ["unused"])
        edges, cost = steiner_tree(graph, ["A", "B"])
        self.assertEqual(cost, 2)
        self.assertEqual(len(edges), 1)

    def test_disconnected_terminals_raise(self):
        graph = graph_from_edges([("A", "B", 1)], ["C"])
        with self.assertRaisesRegex(ValueError, "disconnected"):
            steiner_tree(graph, ["A", "C"])

    def test_zero_or_one_terminal(self):
        graph = graph_from_edges([("A", "B", 2)])
        self.assertEqual(steiner_tree(graph, []), ([], 0))
        self.assertEqual(steiner_tree(graph, ["A"]), ([], 0))

    def test_rejects_unknown_terminal_and_negative_cost(self):
        graph = graph_from_edges([("A", "B", 1)])
        with self.assertRaisesRegex(ValueError, "missing"):
            steiner_tree(graph, ["A", "C"])
        graph["A"][0] = ("B", -1)
        with self.assertRaisesRegex(ValueError, "nonnegative"):
            steiner_tree(graph, ["A", "B"])


if __name__ == "__main__":
    unittest.main()
