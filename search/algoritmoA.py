import heapq

class AStarSearch:
    def __init__(self, puzzle):
        self.puzzle = puzzle
        self.search_tree = []
        self.open_set_history = []  # Historial de valores f
    
    def search(self, start_state):
        """Ejecuta A* desde el estado inicial y devuelve solución + árbol de búsqueda"""
        print("\n--- INICIANDO A* PARA RESOLVER PUZZLE ---")
        print("Estado inicial del puzzle:")
        self.puzzle.print_state(start_state)
        
        counter = 0
        open_set = [(0, counter, start_state, [start_state], None)]
        heapq.heapify(open_set)
        
        closed_set = set()
        g_score = {start_state: 0}
        f_score = {start_state: self.puzzle.heuristic(start_state)}
        
        nodes_expanded = 0
        self.search_tree = []
        self.open_set_history = []
        
        while open_set:
            f, _, current_state, path, parent_state = heapq.heappop(open_set)
            nodes_expanded += 1
            
            g = g_score[current_state]
            h = self.puzzle.heuristic(current_state)
            
            # Registrar en árbol de búsqueda
            depth = len(path) - 1
            self.search_tree.append({
                'state': current_state,
                'g': g,
                'h': h,
                'f': f,
                'depth': depth,
                'parent': parent_state
            })
            
            self.open_set_history.append({'state': current_state, 'f': f, 'g': g, 'h': h})
            
            if nodes_expanded % 100 == 0:
                print(f"  Nodos expandidos: {nodes_expanded}")
            
            if self.puzzle.is_goal(current_state):
                print(f"\nPUZZLE RESUELTO!")
                print(f"  Nodos expandidos: {nodes_expanded}")
                print(f"  Longitud del camino: {len(path) - 1} movimientos")
                print("Secuencia de movimientos:")
                for i, state in enumerate(path):
                    if i > 0:
                        print(f"Movimiento {i}:")
                    self.puzzle.print_state(state)
                return True, path
            
            if current_state in closed_set:
                continue
            
            closed_set.add(current_state)
            
            for neighbor_state, cost, direction in self.puzzle.get_neighbors(current_state):
                if neighbor_state in closed_set:
                    continue
                
                tentative_g = g_score[current_state] + cost
                
                if neighbor_state not in g_score or tentative_g < g_score[neighbor_state]:
                    g_score[neighbor_state] = tentative_g
                    h = self.puzzle.heuristic(neighbor_state)
                    f = tentative_g + h
                    f_score[neighbor_state] = f
                    counter += 1
                    new_path = path + [neighbor_state]
                    heapq.heappush(open_set, (f, counter, neighbor_state, new_path, current_state))
        
        print("\nNo se encontró solución para el puzzle")
        return False, None