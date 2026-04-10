from core.node import Node

class Graph:
    def __init__(self):
        self.nodes = {}

    def add_node(self, name, locked=False):
        node = Node(name, locked)
        self.nodes[name] = node
        return node

    def add_edge(self, from_node, to_node, cost=0):
        self.nodes[from_node].add_neighbor(self.nodes[to_node], cost)

    def get_node(self, name):
        return self.nodes.get(name)