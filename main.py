from core.graph import Graph
from search.bfs import bfs

def build_test_graph():
    g = Graph()

    # Crear nodos
    g.add_node("A")          # inicio
    g.add_node("B")
    g.add_node("C", locked=True)  # bloqueado
    g.add_node("D")
    g.add_node("E")
    g.add_node("F")          # meta

    # Crear conexiones
    g.add_edge("A", "B")
    g.add_edge("A", "E")
    g.add_edge("B", "C")
    g.add_edge("E", "D")
    g.add_edge("D", "F")
    g.add_edge("C", "F")

    return g

def main():
    graph = build_test_graph()

    start = graph.get_node("A")
    goal = "F"

    path = bfs(start, goal)

    if path:
        print("\n🛤️ Camino encontrado:")
        print(" -> ".join([node.name for node in path]))

if __name__ == "__main__":
    main()