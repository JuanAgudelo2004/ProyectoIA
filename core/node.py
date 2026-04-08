class Node:
    def __init__(self, name, locked=False):
        self.name = name
        self.locked = locked
        self.neighbors = []
        self.puzzle = None  # luego lo usaremos

    def add_neighbor(self, node):
        self.neighbors.append(node)

    def __repr__(self):
        return f"{self.name} ({'LOCKED' if self.locked else 'OPEN'})"