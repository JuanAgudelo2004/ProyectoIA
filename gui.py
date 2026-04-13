import tkinter as tk
from tkinter import ttk
import threading
import time
import math
from collections import deque

from core.graph import Graph
from puzzles.puzzle import Puzzle
from search.algoritmoA import AStarSearch


# Posiciones fijas para los nodos del grafo global
GLOBAL_POS = {
    "A": (80,  220),
    "B": (220, 120),
    "E": (220, 320),
    "C": (360, 120),
    "G": (360, 240),
    "H": (360, 360),
    "I": (490, 170),
    "K": (490, 310),
    "L": (610, 170),
    "M": (610, 310),
}

GLOBAL_EDGES = [
    ("A","B"), ("A","E"),
    ("B","C"),
    ("E","G"), ("E","H"),
    ("C","I"), ("G","I"), ("G","K"),
    ("I","L"), ("K","M"), ("L","M"),
]

# Posiciones para el sub-grafo del puzzle (A*)
PUZZLE_POS = {
    "S": (60,  180),
    "B": (200, 180),
    "C": (340, 80),
    "D": (340, 280),
    "E": (480, 80),
}

PUZZLE_EDGES = [
    ("S","B",7), ("B","C",8), ("B","D",3), ("D","E",2), ("C","E",2),
]

# Colores de los nodos según estado
COLORS = {
    "initial":   "#27ae60",  # verde
    "available": "#2980b9",  # azul
    "active":    "#f39c12",  # naranja
    "locked":    "#bdc3c7",  # gris
    "solved":    "#27ae60",  # verde
    "goal":      "#e74c3c",  # rojo
}


def draw_arrow(canvas, x1, y1, x2, y2, color="black", width=2):
    """Dibuja una flecha entre dos puntos ajustando para no tapar el nodo."""
    R = 18
    dx, dy = x2 - x1, y2 - y1
    dist = math.hypot(dx, dy) or 1
    # acortar inicio y fin para que no tape el círculo
    sx = x1 + dx / dist * R
    sy = y1 + dy / dist * R
    ex = x2 - dx / dist * (R + 5)
    ey = y2 - dy / dist * (R + 5)
    canvas.create_line(sx, sy, ex, ey, arrow=tk.LAST,
                       fill=color, width=width, arrowshape=(10, 12, 4))


def draw_graph(canvas, positions, edges, node_states, cost_map=None):
    """Dibuja un grafo en el canvas dado."""
    canvas.delete("all")

    # aristas
    for edge in edges:
        src, dst = edge[0], edge[1]
        cost = edge[2] if len(edge) == 3 else None
        x1, y1 = positions[src]
        x2, y2 = positions[dst]

        src_st = node_states.get(src, "locked")
        color = "#27ae60" if src_st in ("solved", "initial", "active") else "#999"
        draw_arrow(canvas, x1, y1, x2, y2, color=color)

        if cost is not None:
            mx, my = (x1 + x2) / 2, (y1 + y2) / 2
            canvas.create_text(mx, my - 10, text=str(cost),
                               font=("Arial", 9, "bold"), fill="#2c3e50")

    # nodos
    for name, (x, y) in positions.items():
        state = node_states.get(name, "locked")
        color = COLORS.get(state, "#bdc3c7")
        R = 18

        canvas.create_oval(x-R, y-R, x+R, y+R,
                           fill=color, outline="#2c3e50", width=2)
        canvas.create_text(x, y, text=name,
                           font=("Arial", 11, "bold"), fill="white")

        # etiqueta de estado debajo del nodo
        if state == "goal":
            canvas.create_text(x, y + R + 10, text="META",
                               font=("Arial", 7), fill="#e74c3c")


class EscapeRoomApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Escape Room Solver")
        self.root.geometry("1100x700")

        # estado de los nodos
        self.global_states = {n: d for n, d in {
            "A": "initial", "B": "available", "E": "available",
            "C": "locked",  "G": "locked",    "H": "locked",
            "I": "locked",  "K": "locked",    "L": "locked",
            "M": "goal",
        }.items()}

        self.puzzle_states = {
            "S": "initial", "B": "available",
            "C": "locked",  "D": "locked", "E": "goal",
        }

        # métricas
        self.g_exp   = tk.StringVar(value="0")
        self.g_depth = tk.StringVar(value="0")
        self.l_exp   = tk.StringVar(value="0")
        self.l_cost  = tk.StringVar(value="0")
        self.l_time  = tk.StringVar(value="0.00s")

        self._running   = False
        self._unlocked  = set()
        self._graph     = self._build_graph()

        self._build_ui()
        self._redraw_global()
        self._redraw_puzzle()

    def _build_graph(self):
        g = Graph()
        for name in GLOBAL_POS:
            locked = self.global_states[name] == "locked"
            g.add_node(name, locked=locked)
        for e in GLOBAL_EDGES:
            g.add_edge(e[0], e[1])
        return g

    def _build_ui(self):
        # ── fila superior: dos grafos ──────────────────────────────────────
        top = tk.Frame(self.root, bg="#ecf0f1")
        top.pack(fill="both", expand=True, padx=8, pady=6)

        # panel grafo global
        lf_global = ttk.LabelFrame(top, text="Grafo Global  –  BFS (No Informada)")
        lf_global.pack(side="left", fill="both", expand=True, padx=(0,4))

        self.canvas_global = tk.Canvas(lf_global, bg="white",
                                       width=680, height=430)
        self.canvas_global.pack(fill="both", expand=True, padx=4, pady=4)

        # leyenda grafo global
        leg = tk.Frame(lf_global, bg="#ecf0f1")
        leg.pack(fill="x", padx=6, pady=(0,4))
        for color, label in [("#27ae60","Inicio/Resuelto"),
                              ("#2980b9","Disponible"),
                              ("#f39c12","Expandiendo"),
                              ("#bdc3c7","Bloqueado"),
                              ("#e74c3c","Meta")]:
            tk.Canvas(leg, width=14, height=14, bg=color,
                      highlightthickness=1,
                      highlightbackground="#2c3e50").pack(side="left", padx=3)
            tk.Label(leg, text=label, bg="#ecf0f1",
                     font=("Arial", 8)).pack(side="left", padx=(0,8))

        # panel puzzle
        lf_puzzle = ttk.LabelFrame(top, text="Puzzle Solver  –  A* (Informada)")
        lf_puzzle.pack(side="left", fill="both", padx=(4,0))

        self.canvas_puzzle = tk.Canvas(lf_puzzle, bg="white",
                                       width=560, height=380)
        self.canvas_puzzle.pack(padx=4, pady=4)

        # ── fila inferior: consolas + estadísticas + botones ──────────────
        bot = tk.Frame(self.root, bg="#ecf0f1")
        bot.pack(fill="x", padx=8, pady=(0,6))

        # consola BFS
        lf_cg = ttk.LabelFrame(bot, text="Log Global (BFS)")
        lf_cg.pack(side="left", fill="both", expand=True, padx=(0,4))
        self.con_global = tk.Text(lf_cg, height=8, bg="#1e1e1e", fg="#00ff88",
                                  font=("Courier New", 8), state="disabled",
                                  wrap="word")
        self.con_global.pack(side="left", fill="both", expand=True, padx=4, pady=4)
        sb1 = ttk.Scrollbar(lf_cg, command=self.con_global.yview)
        sb1.pack(side="right", fill="y")
        self.con_global.config(yscrollcommand=sb1.set)

        # consola A*
        lf_cp = ttk.LabelFrame(bot, text="Log Puzzle (A*)")
        lf_cp.pack(side="left", fill="both", expand=True, padx=(4,4))
        self.con_puzzle = tk.Text(lf_cp, height=8, bg="#1e1e1e", fg="#ffaa00",
                                  font=("Courier New", 8), state="disabled",
                                  wrap="word")
        self.con_puzzle.pack(side="left", fill="both", expand=True, padx=4, pady=4)
        sb2 = ttk.Scrollbar(lf_cp, command=self.con_puzzle.yview)
        sb2.pack(side="right", fill="y")
        self.con_puzzle.config(yscrollcommand=sb2.set)

        # estadísticas + botones
        lf_stats = ttk.LabelFrame(bot, text="Estadísticas")
        lf_stats.pack(side="left", fill="y", padx=(4,0))

        tk.Label(lf_stats, text="Global Search",
                 font=("Arial", 9, "bold")).grid(row=0, column=0, columnspan=2,
                                                  padx=8, pady=(6,2))
        for i, (lbl, var) in enumerate([("Nodos expandidos:", self.g_exp),
                                         ("Profundidad:",      self.g_depth)], 1):
            tk.Label(lf_stats, text=lbl,
                     font=("Arial", 8)).grid(row=i, column=0, sticky="w", padx=8)
            tk.Label(lf_stats, textvariable=var,
                     font=("Arial", 8, "bold")).grid(row=i, column=1, sticky="e", padx=8)

        ttk.Separator(lf_stats, orient="horizontal").grid(
            row=3, column=0, columnspan=2, sticky="ew", padx=8, pady=4)

        tk.Label(lf_stats, text="Local Puzzle",
                 font=("Arial", 9, "bold")).grid(row=4, column=0, columnspan=2,
                                                  padx=8, pady=(2,2))
        for i, (lbl, var) in enumerate([("Nodos expandidos:", self.l_exp),
                                         ("Costo total:",      self.l_cost),
                                         ("Tiempo:",           self.l_time)], 5):
            tk.Label(lf_stats, text=lbl,
                     font=("Arial", 8)).grid(row=i, column=0, sticky="w", padx=8)
            tk.Label(lf_stats, textvariable=var,
                     font=("Arial", 8, "bold")).grid(row=i, column=1, sticky="e", padx=8)

        ttk.Separator(lf_stats, orient="horizontal").grid(
            row=8, column=0, columnspan=2, sticky="ew", padx=8, pady=6)

        ttk.Button(lf_stats, text="▶ Iniciar BFS",
                   command=self._start_bfs).grid(
            row=9, column=0, columnspan=2, padx=10, pady=2, sticky="ew")
        ttk.Button(lf_stats, text="Limpiar",
                   command=self._clear).grid(
            row=10, column=0, columnspan=2, padx=10, pady=2, sticky="ew")
        ttk.Button(lf_stats, text="Nuevo Juego",
                   command=self._new_game).grid(
            row=11, column=0, columnspan=2, padx=10, pady=(2,8), sticky="ew")

    # ── dibujo ────────────────────────────────────────────────────────────
    def _redraw_global(self):
        draw_graph(self.canvas_global, GLOBAL_POS, GLOBAL_EDGES,
                   self.global_states)

    def _redraw_puzzle(self):
        draw_graph(self.canvas_puzzle, PUZZLE_POS, PUZZLE_EDGES,
                   self.puzzle_states)

    # ── logs ──────────────────────────────────────────────────────────────
    def _log_g(self, msg):
        self.root.after(0, self._write_g, msg)

    def _write_g(self, msg):
        self.con_global.config(state="normal")
        self.con_global.insert("end", msg + "\n")
        self.con_global.see("end")
        self.con_global.config(state="disabled")

    def _log_p(self, msg):
        self.root.after(0, self._write_p, msg)

    def _write_p(self, msg):
        self.con_puzzle.config(state="normal")
        self.con_puzzle.insert("end", msg + "\n")
        self.con_puzzle.see("end")
        self.con_puzzle.config(state="disabled")

    # ── set estado nodo ────────────────────────────────────────────────────
    def _set_global(self, name, state):
        self.global_states[name] = state
        self.root.after(0, self._redraw_global)

    def _set_puzzle(self, name, state):
        self.puzzle_states[name] = state
        self.root.after(0, self._redraw_puzzle)

    def _update_stats(self):
        self.root.after(0, self._do_update_stats)

    def _do_update_stats(self):
        self.g_exp.set(self._gexp)
        self.g_depth.set(self._gdep)
        self.l_exp.set(self._lexp)
        self.l_cost.set(self._lcost)
        self.l_time.set(f"{self._ltime:.2f}s")

    # ── controles ─────────────────────────────────────────────────────────
    def _start_bfs(self):
        if self._running:
            return
        self._gexp = self._gdep = self._lexp = self._lcost = 0
        self._ltime = 0.0
        self._running = True
        threading.Thread(target=self._bfs_thread, daemon=True).start()

    def _clear(self):
        self._running = False
        self._gexp = self._gdep = self._lexp = self._lcost = 0
        self._ltime = 0.0
        self._unlocked.clear()

        self.con_global.config(state="normal")
        self.con_global.delete("1.0", "end")
        self.con_global.config(state="disabled")
        self.con_puzzle.config(state="normal")
        self.con_puzzle.delete("1.0", "end")
        self.con_puzzle.config(state="disabled")

        self.global_states = {
            "A":"initial","B":"available","E":"available",
            "C":"locked","G":"locked","H":"locked",
            "I":"locked","K":"locked","L":"locked","M":"goal",
        }
        self.puzzle_states = {
            "S":"initial","B":"available",
            "C":"locked","D":"locked","E":"goal",
        }
        for name in GLOBAL_POS:
            self._graph.nodes[name].locked = (self.global_states[name] == "locked")

        self.g_exp.set("0"); self.g_depth.set("0")
        self.l_exp.set("0"); self.l_cost.set("0"); self.l_time.set("0.00s")
        self._redraw_global()
        self._redraw_puzzle()

    def _new_game(self):
        self._clear()
        self._log_g("Nuevo juego iniciado. Presiona Iniciar BFS.")

    # ══════════════════════════════════════════════════════════════════════
    #  BFS
    # ══════════════════════════════════════════════════════════════════════
    def _bfs_thread(self):
        self._gexp = 0
        self._gdep = 0
        GOAL = "M"

        start = self._graph.get_node("A")
        queue = deque([[start]])
        visited = set()

        self._log_g("> Iniciando BFS desde nodo A")
        self._log_g(f"> Nodo objetivo: {GOAL}")

        while queue and self._running:
            path = queue.popleft()
            node = path[-1]
            self._gdep = len(path) - 1

            if node.name in visited:
                continue
            visited.add(node.name)

            self._gexp += 1
            self._log_g(f"> Expanding node {{{node.name}}}")

            if node.name not in ("A", GOAL):
                self._set_global(node.name, "active")
            self._update_stats()
            time.sleep(0.5)

            if node.name == GOAL:
                ruta = " -> ".join(n.name for n in path)
                self._log_g(f"- Goal reached! Path: {ruta}")
                self._set_global(GOAL, "goal")
                self._running = False
                return

            for nb in node.neighbors:
                if nb.name in visited:
                    continue

                if nb.locked and nb.name not in self._unlocked:
                    self._set_global(nb.name, "active")
                    self._log_g(f"> Encountered locked node {{{nb.name}}}")
                    self._log_g(f"- Initiating informed search for Puzzle at Node {{{nb.name}}}")
                    time.sleep(0.2)

                    ok = self._astar_solve(nb.name)
                    if ok:
                        nb.locked = False
                        self._unlocked.add(nb.name)
                        self._set_global(nb.name, "solved")
                        self._log_g(f"- Puzzle Solved! Unlocking Node {{{nb.name}}}")
                    else:
                        self._log_g(f"- Could not unlock {{{nb.name}}}")
                        continue
                else:
                    self._set_global(nb.name, "available")

                queue.append(list(path) + [nb])

            self._update_stats()

        self._log_g("> BFS completed")
        self._running = False

    # ══════════════════════════════════════════════════════════════════════
    #  A*
    # ══════════════════════════════════════════════════════════════════════
    _PUZZLE_EXPAND = ["S", "B", "D", "C", "E"]
    _PUZZLE_PATH   = ["S", "B", "D", "E"]

    def _astar_solve(self, node_name):
        initial = (8, 6, 7, 2, 5, 4, 3, 0, 1)
        puzzle  = Puzzle(initial)
        a_star  = AStarSearch(puzzle)

        self._log_p(f"> Solving puzzle to unlock {{{node_name}}}")
        self._log_p(f"> Heuristic: Manhattan Distance")

        # reset visual puzzle
        self.puzzle_states = {
            "S":"initial","B":"available",
            "C":"locked","D":"locked","E":"goal",
        }
        self.root.after(0, self._redraw_puzzle)
        time.sleep(0.1)

        t0 = time.time()
        solved, path = a_star.search(initial)
        elapsed = time.time() - t0
        tree = a_star.search_tree or []

        for i, pnode in enumerate(self._PUZZLE_EXPAND):
            self._set_puzzle(pnode, "active")
            g = tree[i]["g"] if i < len(tree) else 0
            h = tree[i]["h"] if i < len(tree) else 0
            self._log_p(f"> Expanding node {{{pnode}}}  g={g} h={h} f={g+h}")
            time.sleep(0.4)

            if pnode in self._PUZZLE_PATH and pnode != "E":
                self._set_puzzle(pnode, "solved")
            elif pnode not in self._PUZZLE_PATH:
                self._set_puzzle(pnode, "locked")

        if solved and path:
            self._lexp  = len(tree)
            self._lcost = len(path) - 1
            self._ltime = elapsed
            self._update_stats()

            self._set_puzzle("E", "goal")
            for n in self._PUZZLE_PATH[:-1]:
                self._set_puzzle(n, "solved")

            self._log_p(f"- Puzzle Solved! Unlocking Node {{{node_name}}}")
            self._log_p(f"- Nodes expanded: {self._lexp}")
            self._log_p(f"- Total cost: {self._lcost}")
            self._log_p(f"- Execution time: {elapsed:.2f}s")
            time.sleep(0.2)
            return True

        self._log_p("- No solution found")
        return False


if __name__ == "__main__":
    root = tk.Tk()
    app = EscapeRoomApp(root)
    root.mainloop()