import unittest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src.dijkstra import dijkstra, reconstruct_path


class TestDijkstra(unittest.TestCase):
    def test_simple_shortest_path(self):
        graph = {
            "A": [("B", 1), ("C", 4)],
            "B": [("A", 1), ("C", 2), ("D", 5)],
            "C": [("A", 4), ("B", 2), ("D", 1)],
            "D": [("B", 5), ("C", 1)]
        }
        distances, previous = dijkstra(graph, "A")
        self.assertEqual(distances["A"], 0)
        self.assertEqual(distances["B"], 1)
        self.assertEqual(distances["C"], 3)  # A -> B -> C: 1 + 2 = 3
        self.assertEqual(distances["D"], 4)  # A -> B -> C -> D: 1 + 2 + 1 = 4

        path, edges = reconstruct_path(previous, "A", "D")
        self.assertEqual(path, ["A", "B", "C", "D"])
        self.assertEqual(edges, [("A", "B", 1), ("B", "C", 2), ("C", "D", 1)])

    def test_disconnected_node(self):
        graph = {
            "A": [("B", 1)],
            "B": [("A", 1)],
            "C": []
        }
        distances, previous = dijkstra(graph, "A")
        self.assertNotIn("C", distances)
        path, edges = reconstruct_path(previous, "A", "C")
        self.assertIsNone(path)
        self.assertEqual(edges, [])

    def test_negative_weight_raises(self):
        graph = {
            "A": [("B", -2)],
            "B": [("A", -2)]
        }
        with self.assertRaises(ValueError):
            dijkstra(graph, "A")

    def test_invalid_source_raises(self):
        graph = {"A": []}
        with self.assertRaises(ValueError):
            dijkstra(graph, "Z")


if __name__ == "__main__":
    unittest.main()
