import heapq

def manhattan(state, goal, size=3):
    #Calcula la distancia Manhattan entre state y goal
    d = 0
    for i, v in enumerate(state):
        if v != 0:
            gi = goal.index(v)
            d += abs(i // size - gi // size) + abs(i % size - gi % size)
    return d

def puzzle_neighbors(state, size=3):
    #Genera los estados vecinos moviendo el espacio vacío
    blank = state.index(0)
    r, c = divmod(blank, size)
    moves = [(-1, 0, "arriba"), (1, 0, "abajo"), (0, -1, "izq"), (0, 1, "der")]
    result = []
    for dr, dc, name in moves:
        nr, nc = r + dr, c + dc
        if 0 <= nr < size and 0 <= nc < size:
            ni = nr * size + nc
            ns = list(state)
            ns[blank], ns[ni] = ns[ni], ns[blank]
            result.append((tuple(ns), name))
    return result

def solve_astar(initial, goal):
    #Retorna lista de pasos A* para animación
    steps = []
    goal_t = tuple(goal)
    open_heap = [(manhattan(initial, goal_t), 0, initial, [initial])]
    closed = set()
    g = {initial: 0}
    expanded = 0

    while open_heap and expanded < 5000:
        f, cost, state, path = heapq.heappop(open_heap)
        if state in closed:
            continue
        closed.add(state)
        expanded += 1

        prev = path[-2] if len(path) > 1 else None
        steps.append({
            "type": "astar-expand",
            "state": state,
            "prev": prev,
            "expanded": expanded,
            "cost": cost,
            "msg": f"A* expande (g={cost}, h={manhattan(state, goal_t)})",
        })

        if state == goal_t:
            steps.append({
                "type": "astar-solved",
                "state": state,
                "prev": prev,
                "expanded": expanded,
                "cost": cost,
                "msg": f"¡Puzzle resuelto! {cost} movimientos, {expanded} nodos expandidos",
            })
            return steps, True

        for ns, direction in puzzle_neighbors(state):
            if ns in closed:
                continue
            ng = cost + 1
            if ns not in g or ng < g[ns]:
                g[ns] = ng
                heapq.heappush(open_heap, (ng + manhattan(ns, goal_t), ng, ns, path + [ns]))

    steps.append({
        "type": "astar-fail",
        "state": initial,
        "prev": None,
        "expanded": expanded,
        "cost": 0,
        "msg": "No se encontró solución"
    })
    return steps, False