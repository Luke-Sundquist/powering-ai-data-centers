import sys
from pathlib import Path

# allow execution from both repo root and tests directory
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.kruskal import kruskal
from src.prim import prim

# test 1
graph1 = {
    "A": [("B", 4), ("C", 2)],
    "B": [("A", 4), ("C", 1), ("D", 5)],
    "C": [("A", 2), ("B", 1), ("D", 8)],
    "D": [("B", 5), ("C", 8)]
}

mst1 = kruskal(graph1)

print("Test 1")
print("Expected edges: [('B', 'C', 1), ('A', 'C', 2), ('B', 'D', 5)]")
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

mst2 = kruskal(graph2)

print("Test 2")
print("Expected edges: [('C', 'D', 1), ('B', 'C', 2), ('A', 'B', 3), ('D', 'E', 4)]")
print("Expected cost: 10")
print("Actual edges:", mst2)
print("Actual cost:", sum(weight for u, v, weight in mst2))
print()

# test 3: disconnected graph
graph3 = {
    "A": [("B", 2)],
    "B": [("A", 2)],
    "C": [("D", 3)],
    "D": [("C", 3)]
}

print("Test 3 (Disconnected Graph)")
print("Expected: ValueError raised ('No MST exists.')")
try:
    kruskal(graph3)
    print("Actual: No exception raised")
except ValueError as e:
    print(f"Actual: ValueError caught ('{e}')")
print()

# test 4: cross-verification with Prim on a multi-cycle network
graph4 = {
    "A": [("B", 7), ("D", 5)],
    "B": [("A", 7), ("C", 8), ("D", 9), ("E", 7)],
    "C": [("B", 8), ("E", 5)],
    "D": [("A", 5), ("B", 9), ("E", 15), ("F", 6)],
    "E": [("B", 7), ("C", 5), ("D", 15), ("F", 8), ("G", 9)],
    "F": [("D", 6), ("E", 8), ("G", 11)],
    "G": [("E", 9), ("F", 11)]
}

kruskal_mst = kruskal(graph4)
prim_mst = prim(graph4, "A")
kruskal_cost = sum(weight for u, v, weight in kruskal_mst)
prim_cost = sum(weight for u, v, weight in prim_mst)

print("Test 4 (Kruskal vs Prim Cross-Validation)")
print(f"Expected Kruskal Cost == Prim Cost: True")
print(f"Actual Kruskal Cost: {kruskal_cost}, Prim Cost: {prim_cost}")
print(f"Costs Match: {kruskal_cost == prim_cost}")
