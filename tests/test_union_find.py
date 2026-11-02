
from src.union_find import UnionFind

# test 1
vertices1 = ["A", "B", "C", "D"]
uf1 = UnionFind(vertices1)

uf1.union("A", "B")
uf1.union("B", "C")

print("Test 1")
print("Expected: True")
print("Actual:", uf1.find("A") == uf1.find("C"))
print()

# test 2
vertices2 = ["A", "B", "C", "D"]
uf2 = UnionFind(vertices2)

uf2.union("A", "B")
uf2.union("C", "D")

print("Test 2")
print("Expected: False")
print("Actual:", uf2.find("A") == uf2.find("D"))
print()

# test 3
print("Test 3")
print("Expected: False")
print("Actual:", uf2.union("A", "B"))
