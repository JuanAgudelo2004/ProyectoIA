class Puzzle:
    def __init__(self, initial_state, goal_state=None):
        self.state = initial_state
        self.size = int(len(initial_state) ** 0.5)
        
        if goal_state:
            self.goal_state = goal_state
        else:
            # Estado meta por defecto: 1,2,3,4,5,6,7,8,0
            self.goal_state = tuple(list(range(1, self.size * self.size)) + [0])
    
    def get_neighbors(self, state):
        """Genera los estados vecinos moviendo el espacio vacío (0)"""
        neighbors = []
        blank_index = state.index(0)
        row = blank_index // self.size
        col = blank_index % self.size
        
        # Movimientos posibles: arriba, abajo, izquierda, derecha
        moves = [
            (-1, 0, "arriba"),
            (1, 0, "abajo"),
            (0, -1, "izquierda"),
            (0, 1, "derecha")
        ]
        
        for dr, dc, direction in moves:
            new_row, new_col = row + dr, col + dc
            if 0 <= new_row < self.size and 0 <= new_col < self.size:
                new_index = new_row * self.size + new_col
                new_state = list(state)
                new_state[blank_index], new_state[new_index] = new_state[new_index], new_state[blank_index]
                neighbors.append((tuple(new_state), 1, direction))  # costo 1 por movimiento
        
        return neighbors
    
    def heuristic(self, state):
        """Heurística: distancia Manhattan"""
        distance = 0
        for i, value in enumerate(state):
            if value != 0:
                current_row = i // self.size
                current_col = i % self.size
                goal_index = self.goal_state.index(value)
                goal_row = goal_index // self.size
                goal_col = goal_index % self.size
                distance += abs(current_row - goal_row) + abs(current_col - goal_col)
        return distance
    
    def is_goal(self, state):
        return state == self.goal_state
    
    def print_state(self, state):
        for i in range(0, len(state), self.size):
            row = state[i:i+self.size]
            print(" ".join(str(x) if x != 0 else " " for x in row))
        print()