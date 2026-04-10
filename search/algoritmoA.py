import heapq

class AStarSearch:
    def __init__(self, puzzle):
        self.puzzle = puzzle
    
    def search(self, start_state):
        """Ejecuta A* desde el estado inicial"""
        print("\n🧩 --- INICIANDO A* PARA RESOLVER PUZZLE ---")
        print("Estado inicial del puzzle:")
        self.puzzle.print_state(start_state)
        
        # Priority queue: (f_score, counter, state, path)
        counter = 0
        open_set = [(0, counter, start_state, [start_state])]
        heapq.heapify(open_set)
        
        closed_set = set()
        g_score = {start_state: 0}
        
        nodes_expanded = 0
        
        while open_set:
            f_score, _, current_state, path = heapq.heappop(open_set)
            nodes_expanded += 1
            
            if nodes_expanded % 100 == 0:
                print(f"  Nodos expandidos: {nodes_expanded}")
            
            if self.puzzle.is_goal(current_state):
                print(f"\n✅ PUZZLE RESUELTO!")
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
                    f = tentative_g + self.puzzle.heuristic(neighbor_state)
                    counter += 1
                    new_path = path + [neighbor_state]
                    heapq.heappush(open_set, (f, counter, neighbor_state, new_path))
        
        print("\n❌ No se encontró solución para el puzzle")
        return False, None
    
    def solve_from_state(self, state):
        """Método wrapper para resolver desde un estado dado"""
        return self.search(state)