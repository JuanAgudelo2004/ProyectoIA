from collections import deque

from core.graph import GRAPH_NODES, GRAPH_EDGES, LOCKED_PUZZLES
from puzzles.puzzle import solve_astar


def build_all_steps():
    steps = []
    node_status = {
        n: ("locked" if GRAPH_NODES[n]["locked"] else ("start" if n == "A" else "available"))
        for n in GRAPH_NODES
    }
    unlocked = set()
    visited = set()
    queue = deque([["A"]])
    bfs_expanded = 0

    def snap(type_, node, path, msg, msgtype="normal", extra=None):
        s = {
            "type": type_,
            "node": node,
            "path": list(path),
            "node_status": dict(node_status),
            "bfs_expanded": bfs_expanded,
            "bfs_depth": len(path) - 1,
            "msg": msg,
            "msgtype": msgtype,
        }
        if extra:
            s.update(extra)
        steps.append(s)

    while queue:
        path = queue.popleft()
        node = path[-1]
        if node in visited:
            continue
        visited.add(node)
        bfs_expanded += 1

        snap("bfs-expand", node, path, f"Expandiendo nodo: {node}  (prof={len(path)-1})")
        if node != "A":
            node_status[node] = "solved"

        if node == "F":
            node_status["F"] = "goal"
            snap("bfs-goal", node, path, f"¡Meta alcanzada! Camino: {' → '.join(path)}", "highlight")
            break

        neighbors = [(t, c) for (f, t, c) in GRAPH_EDGES if f == node]
        for nb, cost in neighbors:
            if nb in visited:
                continue
            if GRAPH_NODES[nb]["locked"] and nb not in unlocked:
                snap("bfs-locked", nb, path,
                     f"Nodo {nb} BLOQUEADO — iniciando A* para resolver el puzzle", "warn")

                # Insertar pasos A*
                pdata = LOCKED_PUZZLES[nb]
                astar_steps, solved = solve_astar(pdata["initial"], pdata["goal"])
                for ps in astar_steps:
                    steps.append({**ps, "locked_node": nb})

                unlocked.add(nb)
                node_status[nb] = "available"
                snap("bfs-unlock", nb, path + [nb],
                     f"Nodo {nb} DESBLOQUEADO — continuando BFS", "highlight")
                queue.append(path + [nb])
            else:
                queue.append(path + [nb])

    return steps