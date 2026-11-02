class UnionFind:
    def __init__(self, vertices):
        self.parent = {v: v for v in vertices}
        self.rank = {v: 0 for v in vertices}

#find root of a v 
    def find(self, v):
        if self.parent[v] != v: #if parent of v is not self
            self.parent[v] = self.find(self.parent[v]) #find root parent

        return self.parent[v]


    #union 2 vertices if separate components
    def union(self, u, v):
        root_u = self.find(u)
        root_v = self.find(v)

        if root_u == root_v:
            return False

        if self.rank[root_u] < self.rank[root_v]:
            self.parent[root_u] = root_v

        elif self.rank[root_u] > self.rank[root_v]:
            self.parent[root_v] = root_u
        
        else:
            self.parent[root_v] = root_u
            self.rank[root_u] += 1

        return True
