from src.prim import prim

# test 1
graph1 = {
    "A": [("B", 4), ("C", 2)],
    "B": [("A", 4), ("C", 1), ("D", 5)],
    "C": [("A", 2), ("B", 1), ("D", 8)],
    "D": [("B", 5), ("C", 8)]
}

mst1 = prim(graph1, "A")

print("Test 1")
print("Expected edges: [('A', 'C', 2), ('C', 'B', 1), ('B', 'D', 5)]")
print("Expected cost: 8")
print("Actual edges:", mst1)
print("Actual cost:", sum(weight for u, v, weight in mst1))
print()

# test 2
graph2 = {
    "A": [("B", 3), ("C", 6)],
    "B": [("A", 3), ("C", 2), ("D", 5)],
    "C": [("A", 6), ("B", 2), ("D", 1), ("E", 7)],
    "D": [("B", 5), ("C", 1), ("E", 4)],
    "E": [("C", 7), ("D", 4)]
}

mst2 = prim(graph2, "A")

print("Test 2")
print("Expected edges: [('A', 'B', 3), ('B', 'C', 2), ('C', 'D', 1), ('D', 'E', 4)]")
print("Expected cost: 10")
print("Actual edges:", mst2)
print("Actual cost:", sum(weight for u, v, weight in mst2))