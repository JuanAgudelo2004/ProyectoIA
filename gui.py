import tkinter as tk
from tkinter import ttk
from core.graph import Graph
from puzzles.puzzle import Puzzle
from search.algoritmoA import AStarSearch
import time
from collections import deque
import random

class EscapeRoomGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Escape Room Solver")
        self.root.geometry("1600x950")
        self.root.state("zoomed")  # Maximizar ventana

        # Variables de control
        self.search_in_progress = False
        self.current_puzzle_state = None
        self.global_nodes_expanded = 0
        self.global_depth = 0
        self.local_nodes_expanded = 0
        self.local_total_cost = 0
        self.execution_time = 0
        self.current_node_colors = {}
        self.expanded_nodes = set()
        self.visited_nodes = set()
        self.solution_path = []
        self.last_search_tree = None  # Para almacenar árbol de búsqueda A* real
        self.last_solution_sequence = None  # Para almacenar secuencia completa de solución

        # Crear grafo global
        self.graph = self.build_test_graph()
        self.initial_graph_state = {}

        # Crear UI
        self.setup_ui()

    def build_test_graph(self):
        """Construir grafo global aleatorio"""
        g = Graph()
        
        # Generar grafo aleatorio
        num_nodes = random.randint(6, 8)  # 6-8 nodos
        node_names = [chr(65 + i) for i in range(num_nodes)]  # A, B, C, D, E, F, G, H
        
        # Crear nodos
        for i, name in enumerate(node_names):
            # Primer nodo (A) es inicio, último (F o G...) es meta, 1-2 intermedios bloqueados
            if name == "A":
                locked = False
            elif name == node_names[-1]:  # Último nodo es meta
                locked = False
            else:
                # 30% de probabilidad que un nodo intermedio esté bloqueado
                locked = random.random() < 0.3
            
            g.add_node(name, locked=locked)
        
        # Crear aristas aleatorias pero garantizando conectividad
        start = node_names[0]  # A
        goal = node_names[-1]  # F, G, H, etc.
        
        # Crear una cadena de conexiones para garantizar que hay camino A -> meta
        for i in range(len(node_names) - 1):
            g.add_edge(node_names[i], node_names[i + 1])
        
        # Agregar aristas aleatorias adicionales
        num_extra_edges = random.randint(2, 4)
        for _ in range(num_extra_edges):
            u = random.choice(node_names[:-1])  # No incluir el último
            v = random.choice(node_names[1:])   # No incluir el primero
            if u != v:
                g.add_edge(u, v)
        
        # Inicializar colores
        for node_name in g.nodes.keys():
            if node_name == "A":
                self.current_node_colors[node_name] = "green"
            elif node_name == node_names[-1]:  # Meta en rojo
                self.current_node_colors[node_name] = "red"
            elif g.nodes[node_name].locked:
                self.current_node_colors[node_name] = "gray"
            else:
                self.current_node_colors[node_name] = "lightblue"
        
        # Guardar nombre de la meta
        self.goal_node = goal
        
        return g
    
    def generate_random_puzzle_state(self):
        """Generar estado inicial aleatorio solvible del puzzle"""
        # Generar permutación aleatoria de 0-8
        state = list(range(9))
        random.shuffle(state)
        
        # Verificar si es solvible (número par de inversiones)
        def count_inversions(arr):
            inversions = 0
            for i in range(len(arr)):
                for j in range(i + 1, len(arr)):
                    if arr[i] > arr[j] and arr[i] != 0 and arr[j] != 0:
                        inversions += 1
            return inversions
        
        inversions = count_inversions(state)
        
        # Si es impar, intercambiar dos elementos para hacerlo par (solvible)
        if inversions % 2 != 0:
            # Intercambiar elementos que no sean el 0
            non_zero = [i for i in range(9) if state[i] != 0]
            if len(non_zero) >= 2:
                i, j = random.sample(non_zero, 2)
                state[i], state[j] = state[j], state[i]
        
        return tuple(state)

    def setup_ui(self):
        """Crear la interfaz con scrollbars"""
        # Estilo general
        style = ttk.Style()
        style.theme_use('clam')
        
        # Frame principal con dos hileras
        main_frame = ttk.Frame(self.root)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=8, pady=8)
        
        # ============ SECCIÓN SUPERIOR (Gráficos) ============
        upper_frame = ttk.Frame(main_frame)
        upper_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 5))
        
        # Sección Global Graph (izquierda, 50%) CON SCROLLBAR
        left_frame = ttk.LabelFrame(upper_frame, text="Global Graph – Uninformed Search", padding=5)
        left_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 3))
        
        # Frame para canvas global + scrollbar
        canvas_global_container = ttk.Frame(left_frame)
        canvas_global_container.pack(fill=tk.BOTH, expand=True)
        
        self.canvas_global = tk.Canvas(canvas_global_container, bg="white", height=350, cursor="crosshair")
        self.canvas_global.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        scrollbar_global = ttk.Scrollbar(canvas_global_container, command=self.canvas_global.yview)
        scrollbar_global.pack(side=tk.RIGHT, fill=tk.Y)
        self.canvas_global.config(yscrollcommand=scrollbar_global.set)

        # Sección Puzzle (derecha, 50%) CON SCROLLBAR HORIZONTAL
        right_frame = ttk.LabelFrame(upper_frame, text="Puzzle Solver – Informed Search", padding=5)
        right_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(3, 0))
        
        # Frame para canvas puzzle + scrollbar horizontal
        canvas_puzzle_container = ttk.Frame(right_frame)
        canvas_puzzle_container.pack(fill=tk.BOTH, expand=True)
        
        self.canvas_puzzle = tk.Canvas(canvas_puzzle_container, bg="white", height=350)
        self.canvas_puzzle.pack(side=tk.TOP, fill=tk.BOTH, expand=True)
        
        scrollbar_puzzle = ttk.Scrollbar(canvas_puzzle_container, orient=tk.HORIZONTAL, command=self.canvas_puzzle.xview)
        scrollbar_puzzle.pack(side=tk.BOTTOM, fill=tk.X)
        self.canvas_puzzle.config(xscrollcommand=scrollbar_puzzle.set)

        button_frame = ttk.Frame(right_frame)
        button_frame.pack(fill=tk.X, pady=5)
        ttk.Button(button_frame, text="Resolver Puzzle", command=self.solve_puzzle, width=15).pack(side=tk.LEFT, padx=5)

        # ============ SECCIÓN INFERIOR (Consolas + Estadísticas) ============
        lower_frame = ttk.Frame(main_frame)
        lower_frame.pack(fill=tk.BOTH, expand=True, pady=(5, 0))

        # Consolas (80%)
        console_frame = ttk.Frame(lower_frame)
        console_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 5))

        # Consola Izquierda CON SCROLLBAR CORRECTA
        left_console_frame = ttk.LabelFrame(console_frame, text="Global Execution Log", padding=3)
        left_console_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 2))

        self.console_global = tk.Text(left_console_frame, height=10, bg="#1e1e1e", fg="#00ff00", 
                                       font=("Courier", 8), wrap=tk.WORD)
        self.console_global.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        scrollbar1 = ttk.Scrollbar(left_console_frame, command=self.console_global.yview)
        scrollbar1.pack(side=tk.RIGHT, fill=tk.Y)
        self.console_global.config(yscrollcommand=scrollbar1.set)

        # Consola Derecha CON SCROLLBAR CORRECTA
        right_console_frame = ttk.LabelFrame(console_frame, text="Local Puzzle Log", padding=3)
        right_console_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(2, 0))

        self.console_puzzle = tk.Text(right_console_frame, height=10, bg="#1e1e1e", fg="#ff9900",
                                       font=("Courier", 8), wrap=tk.WORD)
        self.console_puzzle.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        scrollbar2 = ttk.Scrollbar(right_console_frame, command=self.console_puzzle.yview)
        scrollbar2.pack(side=tk.RIGHT, fill=tk.Y)
        self.console_puzzle.config(yscrollcommand=scrollbar2.set)

        # Frame de estadísticas y controles (20%)
        stats_control_frame = ttk.LabelFrame(lower_frame, text="Statistics & Controls", padding=5)
        stats_control_frame.pack(side=tk.LEFT, fill=tk.BOTH, padx=(5, 0))

        # Global Search Stats
        ttk.Label(stats_control_frame, text="Global Search", font=("Arial", 9, "bold")).pack(pady=(5, 3))
        self.global_stats_label = ttk.Label(stats_control_frame, text="Nodes: 0\nDepth: 0", 
                                            anchor="w", justify="left", font=("Arial", 8), relief="solid", padding=3)
        self.global_stats_label.pack(fill=tk.X, pady=2)

        # Local Puzzle Stats
        ttk.Label(stats_control_frame, text="Local Puzzle", font=("Arial", 9, "bold")).pack(pady=(8, 3))
        self.local_stats_label = ttk.Label(stats_control_frame, text="Nodes: 0\nCost: 0\nTime: 0.00s",
                                           anchor="w", justify="left", font=("Arial", 8), relief="solid", padding=3)
        self.local_stats_label.pack(fill=tk.X, pady=2)

        # Botones de control
        ttk.Separator(stats_control_frame, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=8)
        
        control_frame = ttk.Frame(stats_control_frame)
        control_frame.pack(fill=tk.X)
        
        ttk.Button(control_frame, text="▶ Start BFS", command=self.start_bfs, width=12).pack(fill=tk.X, pady=2)
        ttk.Button(control_frame, text="🔄 Clear", command=self.clear_all, width=12).pack(fill=tk.X, pady=2)
        ttk.Button(control_frame, text="🎲 New Game", command=self.new_game, width=12).pack(fill=tk.X, pady=2)

        # Leyenda
        ttk.Separator(stats_control_frame, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=8)
        ttk.Label(stats_control_frame, text="Legend", font=("Arial", 9, "bold")).pack(pady=(2, 5))
        
        colors_info = [
            ("green", "Initial", "#00aa00"),
            ("lightblue", "Available", "#6db3f2"),
            ("gray", "Locked", "#999999"),
            ("red", "Goal", "#ff4444")
        ]
        
        for color_name, label, hex_color in colors_info:
            lbl_frame = ttk.Frame(stats_control_frame)
            lbl_frame.pack(fill=tk.X, pady=1)
            canvas = tk.Canvas(lbl_frame, width=12, height=12, bg=hex_color, highlightthickness=1, highlightbackground="black")
            canvas.pack(side=tk.LEFT, padx=(3, 5))
            ttk.Label(lbl_frame, text=label, font=("Arial", 8)).pack(side=tk.LEFT)

        self.draw_global_graph()

    def draw_global_graph(self):
        """Dibujar grafo global aleatorio dinámicamente"""
        self.canvas_global.delete("all")
        
        # Obtener todos los nodos del grafo
        nodes = list(self.graph.nodes.keys())
        num_nodes = len(nodes)
        
        # Generar posiciones automáticamente en forma jerárquica (árbol)
        from collections import deque
        positions = {}
        
        # BFS para determinar el nivel de cada nodo desde el inicio
        start_node = nodes[0] if nodes else None  # Primer nodo es el inicio
        levels = {start_node: 0} if start_node else {}
        queue = deque([start_node]) if start_node else deque()
        visited = {start_node} if start_node else set()
        
        while queue:
            current = queue.popleft()
            current_level = levels[current]
            
            # Explorar vecinos
            node_obj = self.graph.nodes[current]
            for neighbor in node_obj.neighbors:
                if neighbor.name not in visited:
                    visited.add(neighbor.name)
                    levels[neighbor.name] = current_level + 1
                    queue.append(neighbor.name)
        
        # Agrupar nodos por nivel
        level_map = {}
        for node_name, level in levels.items():
            if level not in level_map:
                level_map[level] = []
            level_map[level].append(node_name)
        
        # Calcular posiciones basadas en niveles
        canvas_width = 350
        top_margin = 50
        level_height = 70
        
        for level, nodes_in_level in level_map.items():
            y = top_margin + level * level_height
            num_in_level = len(nodes_in_level)
            
            # Distribuir nodos horizontalmente en este nivel
            for i, node_name in enumerate(nodes_in_level):
                if num_in_level == 1:
                    x = canvas_width / 2
                else:
                    x = 40 + (canvas_width - 80) * i / (num_in_level - 1)
                positions[node_name] = (x, y)
        
        # Recolectar todas las aristas reales del grafo
        edges = []
        for node_name in self.graph.nodes:
            node = self.graph.nodes[node_name]
            for neighbor in node.neighbors:
                edges.append((node_name, neighbor.name))
        
        # Dibujar aristas
        for from_node, to_node in edges:
            if from_node in positions and to_node in positions:
                x1, y1 = positions[from_node]
                x2, y2 = positions[to_node]
                self.canvas_global.create_line(x1, y1, x2, y2, arrow=tk.LAST, fill="black", width=2)
        
        # Dibujar nodos
        for node_name in positions:
            x, y = positions[node_name]
            color = self.current_node_colors.get(node_name, "lightblue")
            
            # Determinar grosor de borde
            border_width = 3 if node_name == self.goal_node else 2
            border_color = "#FFD700" if node_name == self.goal_node else "black"  # Borde dorado para meta
            
            # Dibujar círculo del nodo
            self.canvas_global.create_oval(x-15, y-15, x+15, y+15, fill=color, 
                                          outline=border_color, width=border_width)
            
            # Dibujar etiqueta del nodo
            self.canvas_global.create_text(x, y, text=node_name, font=("Arial", 12, "bold"), 
                                          fill="white")
        
        # Información
        info_text = f"Grafo Aleatorio: {num_nodes} nodos | Meta: {self.goal_node}"
        self.canvas_global.create_text(10, 10, text=info_text, anchor="nw", font=("Arial", 9, "bold"))
        
        # Configurar scrollregion para que el scroll funcione
        self.canvas_global.configure(scrollregion=self.canvas_global.bbox("all"))


    def draw_puzzle_graph(self):
        """Dibujar secuencia de estados del puzzle"""
        self.canvas_puzzle.delete("all")
        
        # Mostrar la secuencia de solución si existe
        if hasattr(self, 'last_solution_sequence') and self.last_solution_sequence:
            self.draw_puzzle_sequence(self.last_solution_sequence)
        elif hasattr(self, 'last_search_tree') and self.last_search_tree:
            self.draw_real_search_tree(self.last_search_tree)
        else:
            self.draw_example_tree()
    
    def draw_puzzle_sequence(self, solution_sequence):
        """Dibujar la secuencia de estados del puzzle como grillas 3x3"""
        if not solution_sequence or len(solution_sequence) == 0:
            return
        
        # Mostrar hasta 5 estados clave (inicio, intermedios, meta)
        num_show = min(5, len(solution_sequence))
        step = max(1, len(solution_sequence) // num_show)
        
        states_to_show = []
        for i in range(0, len(solution_sequence), step):
            states_to_show.append((i, solution_sequence[i]))
        
        # Si la meta no está incluida, agrégala
        if states_to_show[-1][0] != len(solution_sequence) - 1:
            states_to_show.append((len(solution_sequence) - 1, solution_sequence[-1]))
        
        # Limitar a 6 estados
        states_to_show = states_to_show[:6]
        
        # Posicionar estados horizontalmente con espaciado
        cell_size = 30
        grid_size = 3
        spacing = 130
        start_x = 20
        start_y = 50
        
        # Dibujar estados
        for idx, (step_num, state) in enumerate(states_to_show):
            x = start_x + idx * spacing
            y = start_y
            
            # Dibujar grilla 3x3
            self.draw_grid_state(state, x, y, cell_size, grid_size)
            
            # Dibujar número de paso
            step_label = f"Paso {step_num}"
            self.canvas_puzzle.create_text(x + cell_size * grid_size // 2, y - 15, 
                                          text=step_label, font=("Arial", 9, "bold"), 
                                          fill="darkblue")
            
            # Dibujar flecha entre estados
            if idx < len(states_to_show) - 1:
                next_x = start_x + (idx + 1) * spacing
                arrow_x = x + cell_size * grid_size + 8
                arrow_y = y + cell_size * grid_size // 2
                arrow_end_x = next_x - 8
                arrow_end_y = y + cell_size * grid_size // 2
                
                self.canvas_puzzle.create_line(arrow_x, arrow_y, arrow_end_x, arrow_end_y, 
                                              arrow=tk.LAST, fill="green", width=2)
        
        # Información
        info_text = f"Secuencia de Solución: {len(solution_sequence)} pasos | Mostrando {len(states_to_show)} estados clave"
        self.canvas_puzzle.create_text(10, 330, 
                                      text=info_text, 
                                      anchor="nw", font=("Arial", 9), fill="darkblue")
        
        # Información sobre la heurística
        heuristic_info = "Heurística: Manhattan Distance (Admisible) | f = g + h"
        self.canvas_puzzle.create_text(10, 345, 
                                      text=heuristic_info, 
                                      anchor="nw", font=("Arial", 8, "bold"), fill="darkred")
        
        # Configurar scrollregion para que el scroll funcione
        self.canvas_puzzle.configure(scrollregion=self.canvas_puzzle.bbox("all"))
    
    def draw_grid_state(self, state, x, y, cell_size, grid_size):
        """Dibujar un estado del puzzle como grilla 3x3"""
        # Dibujar celdas
        for i, value in enumerate(state):
            row = i // grid_size
            col = i % grid_size
            
            cell_x = x + col * cell_size
            cell_y = y + row * cell_size
            
            # Color: blanco si es número, gris claro si es vacío
            if value == 0:
                color = "#f0f0f0"
            else:
                color = "#b3d9ff"
            
            # Dibujar rectángulo
            self.canvas_puzzle.create_rectangle(cell_x, cell_y, 
                                               cell_x + cell_size, cell_y + cell_size,
                                               fill=color, outline="black", width=1)
            
            # Dibujar número
            if value != 0:
                self.canvas_puzzle.create_text(cell_x + cell_size // 2, 
                                              cell_y + cell_size // 2,
                                              text=str(value), font=("Arial", 12, "bold"), 
                                              fill="black")

    
    def draw_example_tree(self):
        """Dibujar árbol de ejemplo educativo"""
        tree_nodes = {
            "A": {"pos": (150, 40), "color": "#00aa00", "g": 0, "h": 15, "parent": None},
            "B": {"pos": (150, 110), "color": "#6db3f2", "g": 7, "h": 10, "parent": "A", "cost": 7},
            "C": {"pos": (150, 180), "color": "#6db3f2", "g": 10, "h": 8, "parent": "B", "cost": 3},
            "D": {"pos": (100, 260), "color": "#FFD700", "g": 14, "h": 2, "parent": "C", "cost": 4},
            "E": {"pos": (200, 260), "color": "#ff4444", "g": 18, "h": 0, "parent": "C", "cost": 8},
        }
        
        edges_extra = [("D", "E", 2)]
        
        # Dibujar aristas padre-hijo
        for node_name, info in tree_nodes.items():
            if info["parent"]:
                parent_node = tree_nodes[info["parent"]]
                x1, y1 = parent_node["pos"]
                x2, y2 = info["pos"]
                
                self.canvas_puzzle.create_line(x1, y1, x2, y2, arrow=tk.LAST, fill="black", width=2.5)
                
                mid_x = (x1 + x2) / 2
                mid_y = (y1 + y2) / 2
                self.canvas_puzzle.create_text(mid_x - 20, mid_y, text=str(info["cost"]), 
                                              font=("Arial", 10, "bold"), fill="red")
        
        # Aristas extra
        for parent, child, cost in edges_extra:
            x1, y1 = tree_nodes[parent]["pos"]
            x2, y2 = tree_nodes[child]["pos"]
            
            self.canvas_puzzle.create_line(x1, y1, x2, y2, arrow=tk.LAST, fill="green", width=2.5)
            
            mid_x = (x1 + x2) / 2
            mid_y = (y1 + y2) / 2
            self.canvas_puzzle.create_text(mid_x + 15, mid_y, text=str(cost), 
                                          font=("Arial", 10, "bold"), fill="red")
        
        # Dibujar nodos
        for node_name, info in tree_nodes.items():
            x, y = info["pos"]
            color = info["color"]
            g = info["g"]
            h = info["h"]
            f = g + h
            
            self.canvas_puzzle.create_oval(x - 20, y - 20, x + 20, y + 20, 
                                          fill=color, outline="black", width=2.5)
            self.canvas_puzzle.create_text(x, y, text=node_name, font=("Arial", 12, "bold"), fill="white")
            
            info_text = f"g={g} h={h}\nf={f}"
            self.canvas_puzzle.create_text(x, y + 40, text=info_text, 
                                          font=("Arial", 8), fill="black", justify="center")
        
        # Información
        self.canvas_puzzle.create_text(10, 10, text="A* Search Tree: f = g + h (Example)", 
                                      anchor="nw", font=("Arial", 10, "bold"))
        
        legend_text = ("g = cost from START  |  h = heuristic estimate  |  f = total cost estimate\n"
                      "Best path: A→B→C→D→E (f=16) | Alternative: A→B→C→E (f=18)")
        self.canvas_puzzle.create_text(10, 330, text=legend_text, 
                                      anchor="nw", font=("Arial", 8), fill="darkblue")
        
        # Configurar scrollregion para que el scroll funcione
        self.canvas_puzzle.configure(scrollregion=self.canvas_puzzle.bbox("all"))
    
    def draw_real_search_tree(self, tree_data):
        """Dibujar árbol de búsqueda REAL del 8-puzzle"""
        if not tree_data or len(tree_data) == 0:
            return
        
        # Tomar solo los primeros nodos para no saturar
        num_display = min(6, len(tree_data))
        displayed_nodes = tree_data[:num_display]
        
        # Agrupar por profundidad
        by_level = {}
        for i, node_info in enumerate(displayed_nodes):
            depth = node_info['depth']
            if depth not in by_level:
                by_level[depth] = []
            by_level[depth].append((i, node_info))
        
        # Calcular posiciones
        positions = {}
        for level in sorted(by_level.keys()):
            y = 50 + level * 80
            nodes_in_level = by_level[level]
            spacing = 250 / max(len(nodes_in_level), 1)
            
            for idx, (node_id, node_info) in enumerate(nodes_in_level):
                x = 30 + idx * spacing
                positions[node_id] = (x, y)
        
        # Dibujar aristas
        for node_id, node_info in enumerate(displayed_nodes):
            if node_info['parent'] is not None:
                # Buscar nodo padre en la lista
                for parent_id, parent_info in enumerate(displayed_nodes):
                    if parent_info['state'] == node_info['parent']:
                        if parent_id in positions and node_id in positions:
                            x1, y1 = positions[parent_id]
                            x2, y2 = positions[node_id]
                            self.canvas_puzzle.create_line(x1, y1, x2, y2, arrow=tk.LAST, fill="black", width=2)
                            
                            # Costo (siempre 1 en 8-puzzle)
                            mid_x = (x1 + x2) / 2
                            mid_y = (y1 + y2) / 2
                            self.canvas_puzzle.create_text(mid_x, mid_y - 15, text="1", 
                                                          font=("Arial", 9, "bold"), fill="red")
        
        # Dibujar nodos
        for node_id, node_info in enumerate(displayed_nodes):
            if node_id in positions:
                x, y = positions[node_id]
                g = node_info['g']
                h = node_info['h']
                f = node_info['f']
                
                # Determinar color
                if node_id == 0:
                    color = "#00aa00"  # Verde: inicio
                elif node_id == num_display - 1:
                    color = "#ff4444"  # Rojo: meta
                else:
                    color = "#6db3f2"  # Azul: intermedio
                
                self.canvas_puzzle.create_oval(x - 18, y - 18, x + 18, y + 18, 
                                              fill=color, outline="black", width=2)
                self.canvas_puzzle.create_text(x, y, text=str(node_id + 1), 
                                              font=("Arial", 11, "bold"), fill="white")
                
                # Valores A*
                info_text = f"g={g} h={h}\nf={f}"
                self.canvas_puzzle.create_text(x, y + 35, text=info_text, 
                                              font=("Arial", 7), fill="black", justify="center")
        
        # Información
        self.canvas_puzzle.create_text(10, 10, text="A* Search Tree: 8-Puzzle (Real Data)", 
                                      anchor="nw", font=("Arial", 10, "bold"))
        
        summary = f"Showing {num_display}/{len(tree_data)} nodes | g=actual cost | h=Manhattan dist | f=g+h"
        self.canvas_puzzle.create_text(10, 330, text=summary, 
                                      anchor="nw", font=("Arial", 8), fill="darkblue")
        
        # Configurar scrollregion para que el scroll funcione
        self.canvas_puzzle.configure(scrollregion=self.canvas_puzzle.bbox("all"))



    def draw_simple_solution_path(self, solution_path):
        """Ya no se usa"""
        pass

    def draw_structured_tree(self, solution_path, levels):
        """Ya no se usa"""
        pass



    def start_bfs(self):
        """Iniciar búsqueda BFS"""
        if self.search_in_progress:
            return
        
        self.clear_all()
        self.search_in_progress = True
        self.console_global.insert(tk.END, "Starting BFS from node A\n")
        self.console_global.see(tk.END)
        
        self.perform_bfs()

    def perform_bfs(self):
        """Ejecutar BFS paso a paso"""
        if not self.search_in_progress:
            return

        queue = deque([[self.graph.nodes["A"]]])
        visited = set()
        self.global_depth = 0

        while queue and self.search_in_progress:
            path = queue.popleft()
            node = path[-1]
            self.global_depth = len(path) - 1

            if node not in visited:
                self.console_global.insert(tk.END, f"> Expanding node ({node.name})\n")
                self.console_global.see(tk.END)
                
                self.global_nodes_expanded += 1
                self.expanded_nodes.add(node.name)
                
                if node.name != "A":
                    self.current_node_colors[node.name] = "lightblue"
                
                self.draw_global_graph()
                self.update_stats()
                self.root.update()
                self.root.after(500)

                visited.add(node)
                
                # Verificar si es la meta
                if node.name == self.goal_node:
                    self.console_global.insert(tk.END, f"\n✅ GOAL REACHED: {self.goal_node}\n")
                    self.console_global.insert(tk.END, f"🛤️ Path: {' -> '.join([n.name for n in path])}\n")
                    self.console_global.see(tk.END)
                    self.search_in_progress = False
                    return

                for neighbor in node.neighbors:
                    if neighbor.locked:
                        self.console_global.insert(tk.END, f"> Encountered locked node ({neighbor.name})\n")
                        self.console_global.insert(tk.END, f"> Initiating informed search for Puzzle at Node ({neighbor.name})\n")
                        self.console_global.see(tk.END)

                        self.current_node_colors[neighbor.name] = "orange"
                        self.draw_global_graph()
                        self.root.update()
                        self.root.after(300)

                        # Resolver puzzle
                        if self.resolve_puzzle_for_node(neighbor.name):
                            neighbor.locked = False
                            self.current_node_colors[neighbor.name] = "lightblue"
                            self.console_global.insert(tk.END, f"> Puzzle Solved! Unlocking Node ({neighbor.name})\n")
                            self.draw_global_graph()
                            self.root.update()
                            new_path = list(path) + [neighbor]
                            queue.append(new_path)
                        else:
                            self.console_global.insert(tk.END, f"> Failed to unlock node ({neighbor.name})\n")
                        self.console_global.see(tk.END)
                    elif neighbor not in visited:
                        new_path = list(path) + [neighbor]
                        queue.append(new_path)

        self.console_global.insert(tk.END, "\n--- BFS COMPLETED ---\n")
        self.console_global.see(tk.END)
        self.search_in_progress = False

    def resolve_puzzle_for_node(self, node_name):
        """Resolver un puzzle para desbloquear un nodo"""
        # Generar estado inicial aleatorio si no existe
        if not hasattr(self, 'current_puzzle_initial_state'):
            self.current_puzzle_initial_state = self.generate_random_puzzle_state()
        
        initial_state = self.current_puzzle_initial_state
        puzzle = Puzzle(initial_state)
        a_star = AStarSearch(puzzle)

        self.console_puzzle.insert(tk.END, "═" * 50 + "\n")
        self.console_puzzle.insert(tk.END, "🔍 A* SEARCH - INFORMED SEARCH ALGORITHM\n")
        self.console_puzzle.insert(tk.END, f"Heuristic: Manhattan Distance (Admissible)\n")
        self.console_puzzle.insert(tk.END, f"> Puzzle state: {' '.join(map(str, initial_state))}\n")
        self.console_puzzle.insert(tk.END, f"> Expanding node ({node_name})\n")
        if initial_state:
            h_value = puzzle.heuristic(initial_state)
            self.console_puzzle.insert(tk.END, f"> h(initial) = {h_value} (Manhattan distance to goal)\n")
        self.console_puzzle.see(tk.END)

        start_time = time.time()
        solved, solution_path = a_star.search(initial_state)
        self.execution_time = time.time() - start_time

        if solution_path and len(solution_path) > 1:
            self.console_puzzle.insert(tk.END, f"> Expanding node ({node_name},{solution_path[1] if len(solution_path) > 1 else '?'})\n")

        if solved and solution_path:
            self.console_puzzle.insert(tk.END, f"\n✅ PUZZLE SOLVED!\n")
            self.console_puzzle.insert(tk.END, f"- Unlocking Node ({node_name})\n")
            self.console_puzzle.see(tk.END)
            
            self.local_nodes_expanded = len(a_star.search_tree)
            self.local_total_cost = len(solution_path) - 1
            
            # Guardar secuencia completa de solución
            self.last_solution_sequence = solution_path
            self.last_search_tree = a_star.search_tree
            self.draw_puzzle_graph()
            self.update_stats()
            self.root.update()
            self.root.after(300)
            
            return True
        else:
            self.console_puzzle.insert(tk.END, f"\n❌ Failed to solve puzzle for node ({node_name})\n")
            self.console_puzzle.see(tk.END)
            return False

    def solve_puzzle(self):
        """Botón para resolver puzzle manualmente"""
        # Generar estado inicial aleatorio si no existe
        if not hasattr(self, 'current_puzzle_initial_state'):
            self.current_puzzle_initial_state = self.generate_random_puzzle_state()
        
        self.console_puzzle.delete("1.0", tk.END)  # Limpiar consola previa
        
        initial_state = self.current_puzzle_initial_state
        puzzle = Puzzle(initial_state)
        a_star = AStarSearch(puzzle)

        self.console_puzzle.insert(tk.END, "═" * 50 + "\n")
        self.console_puzzle.insert(tk.END, "🔍 A* SEARCH - MANUAL PUZZLE SOLVER\n")
        self.console_puzzle.insert(tk.END, "═" * 50 + "\n\n")
        self.console_puzzle.insert(tk.END, "Algorithm: A* (Informed Search)\n")
        self.console_puzzle.insert(tk.END, "Heuristic: Manhattan Distance (Admissible)\n\n")
        self.console_puzzle.insert(tk.END, "What is an admissible heuristic?\n")
        self.console_puzzle.insert(tk.END, "  → Never overestimates the true cost\n")
        self.console_puzzle.insert(tk.END, "  → Guarantees optimal solution with A*\n")
        self.console_puzzle.insert(tk.END, "  → For 8-puzzle: sum of tile distances\n\n")
        
        h_initial = puzzle.heuristic(initial_state)
        self.console_puzzle.insert(tk.END, f"Initial puzzle state:\n")
        self.console_puzzle.insert(tk.END, f"  {' '.join(map(str, initial_state))}\n")
        self.console_puzzle.insert(tk.END, f"  h(initial) = {h_initial}\n")
        self.console_puzzle.insert(tk.END, f"  g(initial) = 0\n")
        self.console_puzzle.insert(tk.END, f"  f(initial) = {h_initial}\n\n")
        
        self.console_puzzle.insert(tk.END, "Searching...\n")
        self.console_puzzle.see(tk.END)
        self.root.update()

        start_time = time.time()
        solved, solution_path = a_star.search(initial_state)
        self.execution_time = time.time() - start_time

        if solved and solution_path:
            self.local_nodes_expanded = len(a_star.search_tree)
            self.local_total_cost = len(solution_path) - 1
            
            # Guardar secuencia completa de solución
            self.last_solution_sequence = solution_path
            self.last_search_tree = a_star.search_tree
            self.draw_puzzle_graph()
            
            self.console_puzzle.insert(tk.END, "\n✅ PUZZLE SOLVED!\n")
            self.console_puzzle.insert(tk.END, f"Time: {self.execution_time:.2f}s\n")
            self.console_puzzle.insert(tk.END, f"States explored: {self.local_nodes_expanded}\n")
            self.console_puzzle.insert(tk.END, f"Solution length: {self.local_total_cost} moves\n")
            self.console_puzzle.see(tk.END)
            self.update_stats()
        else:
            self.console_puzzle.insert(tk.END, "\n❌ Could not solve puzzle\n")
            self.console_puzzle.see(tk.END)

    def update_stats(self):
        """Actualizar estadísticas"""
        self.global_stats_label.config(
            text=f"Nodes: {self.global_nodes_expanded}\nDepth: {self.global_depth}"
        )
        self.local_stats_label.config(
            text=f"Nodes: {self.local_nodes_expanded}\nCost: {self.local_total_cost}\nTime: {self.execution_time:.2f}s"
        )

    def clear_all(self):
        """Limpiar interfaz para nueva búsqueda"""
        self.canvas_global.delete("all")
        self.canvas_puzzle.delete("all")
        self.console_global.delete("1.0", tk.END)
        self.console_puzzle.delete("1.0", tk.END)
        self.global_nodes_expanded = 0
        self.global_depth = 0
        self.local_nodes_expanded = 0
        self.local_total_cost = 0
        self.execution_time = 0
        self.expanded_nodes.clear()
        self.visited_nodes.clear()
        
        # Generar nuevo estado aleatorio para el puzzle
        self.current_puzzle_initial_state = self.generate_random_puzzle_state()
        self.last_solution_sequence = None
        self.last_search_tree = None
        
        # Reiniciar colores
        for node_name in self.graph.nodes.keys():
            if node_name == "A":
                self.current_node_colors[node_name] = "green"
            elif node_name == self.goal_node:  # Meta en rojo
                self.current_node_colors[node_name] = "red"
            elif self.graph.nodes[node_name].locked:
                self.current_node_colors[node_name] = "gray"
            else:
                self.current_node_colors[node_name] = "lightblue"
        
        self.draw_global_graph()
        self.update_stats()
    
    def new_game(self):
        """Iniciar nuevo juego con grafo y puzzle aleatorios"""
        self.clear_all()
        
        # Generar nuevo grafo aleatorio
        self.graph = self.build_test_graph()
        self.current_node_colors = {}
        self.expanded_nodes = set()
        self.visited_nodes = set()
        
        # Generar nuevo estado de puzzle aleatorio
        self.current_puzzle_initial_state = self.generate_random_puzzle_state()
        self.last_solution_sequence = None
        self.last_search_tree = None
        
        # Reiniciar colores para nuevo grafo
        for node_name in self.graph.nodes.keys():
            if node_name == "A":
                self.current_node_colors[node_name] = "green"
            elif node_name == self.goal_node:  # Meta en rojo
                self.current_node_colors[node_name] = "red"
            elif self.graph.nodes[node_name].locked:
                self.current_node_colors[node_name] = "gray"
            else:
                self.current_node_colors[node_name] = "lightblue"
        
        self.console_global.insert(tk.END, "New game initialized!\n")
        self.console_global.insert(tk.END, f"Nodes: {', '.join(self.graph.nodes.keys())}\n")
        locked_nodes = [n for n in self.graph.nodes.keys() if self.graph.nodes[n].locked]
        if locked_nodes:
            self.console_global.insert(tk.END, f"Locked nodes: {', '.join(locked_nodes)}\n")
        self.console_global.insert(tk.END, f"Goal node: {self.goal_node}\n")
        puzzle_state = ' '.join(map(str, self.current_puzzle_initial_state))
        self.console_global.insert(tk.END, f"Puzzle: {puzzle_state}\n\n")
        self.console_global.see(tk.END)
        
        self.draw_global_graph()
        self.update_stats()

if __name__ == "__main__":
    root = tk.Tk()
    app = EscapeRoomGUI(root)
    root.mainloop()