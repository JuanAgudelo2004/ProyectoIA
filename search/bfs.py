from collections import deque
from puzzles.puzzle import Puzzle
from search.algoritmoA import AStarSearch

def bfs(start, goal):
    queue = deque([[start]])
    visited = set()

    print("\n--- INICIANDO BFS ---")

    while queue:
        path = queue.popleft()
        node = path[-1]

        print(f"Expandiendo nodo: {node.name}")
        """
        for vecino, costo in node.neighbors.items():
            print(f"Vecino: {vecino.name}, Costo: {costo}")
        """
        if node.name == goal:
            print("\n✅ META ALCANZADA")
            return path

        if node not in visited:
            visited.add(node)

            for neighbor in node.neighbors:
                if neighbor.locked:
                    print(f"🔒 Nodo {neighbor.name} está BLOQUEADO - Iniciando resolución de puzzle")
                    
                    # Crear un puzzle de ejemplo para desbloquear
                    # Estado inicial mezclado (ejemplo)
                    initial_puzzle_state = (8, 6, 7, 2, 5, 4, 3, 0, 1)
                    
                    puzzle = Puzzle(initial_puzzle_state)
                    a_star = AStarSearch(puzzle)
                    solved, solution_path = a_star.solve_from_state(initial_puzzle_state)
                    
                    if solved:
                        print(f"🔓 Nodo {neighbor.name} DESBLOQUEADO tras resolver el puzzle!")
                        neighbor.locked = False  # Desbloquear el nodo
                        new_path = list(path)
                        new_path.append(neighbor)
                        queue.append(new_path)
                    else:
                        print(f"❌ No se pudo desbloquear el nodo {neighbor.name}")
                    continue

                new_path = list(path)
                new_path.append(neighbor)
                queue.append(new_path)

    print("\n❌ No se encontró solución")
    return None