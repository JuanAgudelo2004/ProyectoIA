from collections import deque

def bfs(start, goal):
    queue = deque([[start]])
    visited = set()

    print("\n--- INICIANDO BFS ---")

    while queue:
        path = queue.popleft()
        node = path[-1]

        print(f"Expandiendo nodo: {node.name}")

        if node.name == goal:
            print("\n✅ META ALCANZADA")
            return path

        if node not in visited:
            visited.add(node)

            for neighbor in node.neighbors:
                if neighbor.locked:
                    print(f"🔒 Nodo {neighbor.name} está BLOQUEADO")
                    continue

                new_path = list(path)
                new_path.append(neighbor)
                queue.append(new_path)

    print("\n❌ No se encontró solución")
    return None