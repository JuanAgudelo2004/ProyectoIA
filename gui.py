import tkinter as tk
from tkinter import ttk, font as tkfont
from core.graph import GRAPH_NODES, GRAPH_EDGES, LOCKED_PUZZLES
from search.search import build_all_steps

#Paleta de colores
BG = "#1e1e2e"
PANEL_BG = "#252535"
BORDER = "#3a3a5c"
TEXT = "#cdd6f4"
TEXT_DIM = "#7f849c"
CONSOLE_BG = "#181825"
CONSOLE_FG = "#a6adc8"

# verde — nodo inicio / resuelto
COL_START = "#40a02b"
# azul — disponible
COL_AVAIL = "#89b4fa"    
# gris — bloqueado      
COL_LOCKED = "#6c7086"   
# amarillo — en expansión      
COL_EXPAND = "#f9e2af"    
# rojo — bloqueado activo     
COL_LOCKED_ACTIVE = "#f38ba8"  
# violeta — meta
COL_GOAL = "#cba6f7"  
# verde claro — camino final         
COL_PATH = "#a6e3a1"  
# gris oscuro — arista         
COL_EDGE = "#45475a" 
# arista en el camino          
COL_EDGE_PATH = "#a6e3a1"  

COL_PUZZLE_CELL = "#313244"
COL_PUZZLE_MOVED = "#40a02b"
COL_PUZZLE_EMPTY = "#1e1e2e"
COL_PUZZLE_GOAL = "#cba6f7"


class EscapeRoomGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Escape Room Solver")
        self.root.configure(bg=BG)
        self.root.resizable(True, True)

        self.steps = []
        self.step_idx = 0
        self.after_id = None
        self.running = False
        self.speed_ms = 600

        #Estado de visualización
        self.current_node = None
        self.path_nodes = set()
        self.node_status = {
            n: ("locked" if GRAPH_NODES[n]["locked"] else
                ("start" if n == "A" else "available"))
            for n in GRAPH_NODES
        }
        self.puzzle_state = None
        self.puzzle_prev = None
        self.puzzle_goal = None
        self.puzzle_expanded = 0
        self.puzzle_cost = 0
        self.bfs_expanded = 0
        self.bfs_depth = 0

        self._build_ui()
        self._draw_graph()
        self._draw_puzzle_empty()

    #Construcción de la UI
    def _build_ui(self):
        #Fuentes
        self.f_title = tkfont.Font(family="Helvetica", size=10, weight="bold")
        self.f_label = tkfont.Font(family="Helvetica", size=9)
        self.f_stat = tkfont.Font(family="Helvetica", size=18, weight="bold")
        self.f_console = tkfont.Font(family="Courier", size=9)
        self.f_badge = tkfont.Font(family="Helvetica", size=8, weight="bold")

        #Barra superior
        top = tk.Frame(self.root, bg=BG, pady=6)
        top.pack(fill="x", padx=12)

        tk.Label(top, text="Escape Room Solver", bg=BG, fg=TEXT,
                 font=tkfont.Font(family="Helvetica", size=13, weight="bold")).pack(side="left")

        self.phase_lbl = tk.Label(top, text="● Listo", bg=BG,
                                  fg=TEXT_DIM, font=self.f_badge)
        self.phase_lbl.pack(side="right", padx=8)

        #Controles
        ctrl = tk.Frame(self.root, bg=BG, pady=4)
        ctrl.pack(fill="x", padx=12)

        btn_cfg = dict(bg=PANEL_BG, fg=TEXT, relief="flat",
                       activebackground=BORDER, activeforeground=TEXT,
                       padx=12, pady=4, font=self.f_label, cursor="hand2")

        self.btn_start = tk.Button(ctrl, text="▶  Iniciar", **btn_cfg, command=self.start)
        self.btn_step = tk.Button(ctrl, text="⏭  Paso", **btn_cfg, command=self.step_once, state="disabled")
        self.btn_reset = tk.Button(ctrl, text="↺  Reiniciar", **btn_cfg, command=self.reset)
        self.btn_pause = tk.Button(ctrl, text="⏸  Pausar", **btn_cfg, command=self.toggle_pause, state="disabled")

        for b in (self.btn_start, self.btn_step, self.btn_reset, self.btn_pause):
            b.pack(side="left", padx=4)

        tk.Label(ctrl, text="Velocidad:", bg=BG, fg=TEXT_DIM,
                 font=self.f_label).pack(side="left", padx=(16, 4))
        self.speed_var = tk.IntVar(value=600)
        spd = tk.Scale(ctrl, from_=100, to=1500, orient="horizontal",
                       variable=self.speed_var, bg=BG, fg=TEXT,
                       troughcolor=PANEL_BG, highlightthickness=0,
                       length=120, showvalue=False,
                       command=lambda v: setattr(self, "speed_ms", int(v)))
        spd.pack(side="left")
        tk.Label(ctrl, text="lento", bg=BG, fg=TEXT_DIM, font=self.f_label).pack(side="left", padx=2)

        #Dos paneles principales
        panels = tk.Frame(self.root, bg=BG)
        panels.pack(fill="both", expand=True, padx=12, pady=6)
        panels.columnconfigure(0, weight=1)
        panels.columnconfigure(1, weight=1)
        panels.rowconfigure(0, weight=1)

        self.left_panel = self._make_panel(panels, "Grafo Global — Búsqueda No Informada", "BFS", "#89b4fa", 0)
        self.right_panel = self._make_panel(panels, "Puzzle Solver — Búsqueda Informada", "A★", "#a6e3a1", 1)

        #Canvas grafos
        self.graph_canvas = tk.Canvas(self.left_panel["body"], bg=PANEL_BG, highlightthickness=0, height=260)
        self.graph_canvas.pack(fill="both", expand=True)

        self.puzzle_canvas = tk.Canvas(self.right_panel["body"], bg=PANEL_BG, highlightthickness=0, height=260)
        self.puzzle_canvas.pack(fill="both", expand=True)

        #Estadísticas
        self._make_stats(self.left_panel["panel"],
                         [("Nodos expandidos", "bfs_exp_lbl"),
                          ("Profundidad", "bfs_dep_lbl")])
        self._make_stats(self.right_panel["panel"],
                         [("Nodos expandidos", "ast_exp_lbl"),
                          ("Costo total", "ast_cos_lbl")])

        #Consolas
        self.bfs_console = self._make_console(self.left_panel["panel"])
        self.astar_console = self._make_console(self.right_panel["panel"])

        #Barra de camino
        path_bar = tk.Frame(self.root, bg=PANEL_BG, pady=6)
        path_bar.pack(fill="x", padx=12, pady=(0, 8))
        tk.Label(path_bar, text="Camino encontrado:", bg=PANEL_BG,
                 fg=TEXT_DIM, font=self.f_label).pack(side="left", padx=10)
        self.path_lbl = tk.Label(path_bar, text="—", bg=PANEL_BG,
                                 fg=COL_PATH, font=tkfont.Font(family="Courier", size=10, weight="bold"))
        self.path_lbl.pack(side="left")

    def _make_panel(self, parent, title, badge_text, badge_color, col):
        frame = tk.Frame(parent, bg=PANEL_BG, bd=0, relief="flat")
        frame.grid(row=0, column=col, sticky="nsew", padx=(0 if col else 0, 6 if col == 0 else 0))

        header = tk.Frame(frame, bg=PANEL_BG, pady=6)
        header.pack(fill="x", padx=10)

        tk.Label(header, text=title, bg=PANEL_BG, fg=TEXT,
                 font=self.f_title).pack(side="left")
        tk.Label(header, text=f" {badge_text} ", bg=badge_color,
                 fg="#1e1e2e", font=self.f_badge, padx=4, pady=1).pack(side="right")

        sep = tk.Frame(frame, bg=BORDER, height=1)
        sep.pack(fill="x")

        body = tk.Frame(frame, bg=PANEL_BG)
        body.pack(fill="both", expand=True)

        return {"panel": frame, "body": body}

    def _make_stats(self, parent, fields):
        row = tk.Frame(parent, bg=PANEL_BG, pady=4)
        row.pack(fill="x", padx=10)
        for label, attr in fields:
            card = tk.Frame(row, bg=CONSOLE_BG, padx=10, pady=6)
            card.pack(side="left", fill="x", expand=True, padx=(0, 6))
            tk.Label(card, text=label, bg=CONSOLE_BG, fg=TEXT_DIM,
                     font=self.f_label).pack(anchor="w")
            lbl = tk.Label(card, text="0", bg=CONSOLE_BG, fg=TEXT,
                           font=self.f_stat)
            lbl.pack(anchor="w")
            setattr(self, attr, lbl)

    def _make_console(self, parent):
        frame = tk.Frame(parent, bg=CONSOLE_BG)
        frame.pack(fill="x", padx=10, pady=(0, 8))
        txt = tk.Text(frame, height=5, bg=CONSOLE_BG, fg=CONSOLE_FG,
                      font=self.f_console, relief="flat",
                      state="disabled", wrap="word")
        sb = tk.Scrollbar(frame, command=txt.yview, bg=CONSOLE_BG)
        txt.configure(yscrollcommand=sb.set)
        txt.tag_configure("highlight", foreground=COL_START)
        txt.tag_configure("warn", foreground=COL_LOCKED_ACTIVE)
        txt.tag_configure("error", foreground="#f38ba8")
        sb.pack(side="right", fill="y")
        txt.pack(side="left", fill="both", expand=True)
        return txt

    #Dibujo del grafo
    def _node_color(self, name):
        s = self.node_status.get(name, "available")
        if name == self.current_node:
            return COL_LOCKED_ACTIVE if s == "locked" else COL_EXPAND
        return {
            "start": COL_START,
            "solved": COL_START,
            "available": COL_AVAIL,
            "locked": COL_LOCKED,
            "goal": COL_GOAL,
        }.get(s, COL_AVAIL)

    def _draw_graph(self):
        c = self.graph_canvas
        c.delete("all")
        W = c.winfo_width() or 420
        H = c.winfo_height() or 260
        R = 22

        def pos(name):
            n = GRAPH_NODES[name]
            return int(n["x"] * W), int(n["y"] * H)

        #Aristas
        for f, t, _ in GRAPH_EDGES:
            fx, fy = pos(f)
            tx, ty = pos(t)
            in_path = f in self.path_nodes and t in self.path_nodes
            color = COL_EDGE_PATH if in_path else COL_EDGE
            width = 2.5 if in_path else 1.5
            import math
            dx, dy = tx - fx, ty - fy
            dist = math.sqrt(dx * dx + dy * dy) or 1
            x1 = fx + dx / dist * R
            y1 = fy + dy / dist * R
            x2 = tx - dx / dist * (R + 4)
            y2 = ty - dy / dist * (R + 4)
            c.create_line(x1, y1, x2, y2, fill=color, width=width,
                          arrow="last", arrowshape=(10, 12, 4))

        #Nodos
        for name in GRAPH_NODES:
            x, y = pos(name)
            col = self._node_color(name)
            if name == self.current_node:
                c.create_oval(x - R - 5, y - R - 5, x + R + 5, y + R + 5,
                              fill="", outline=col, width=2)
            c.create_oval(x - R, y - R, x + R, y + R, fill=col, outline="")
            c.create_text(x, y, text=name, fill="#1e1e2e",
                          font=tkfont.Font(family="Helvetica", size=12, weight="bold"))
            if self.node_status.get(name) in ("locked",) and name != self.current_node:
                c.create_text(x, y + R + 10, text="🔒", font=tkfont.Font(size=9))

    #Dibujo del puzzle
    def _draw_puzzle_empty(self):
        c = self.puzzle_canvas
        c.delete("all")
        W = c.winfo_width() or 420
        H = c.winfo_height() or 260
        c.create_text(W // 2, H // 2, text="Esperando nodo bloqueado…",
                      fill=TEXT_DIM, font=self.f_label)

    def _draw_puzzle(self):
        if self.puzzle_state is None:
            self._draw_puzzle_empty()
            return
        c = self.puzzle_canvas
        c.delete("all")
        W = c.winfo_width() or 420
        H = c.winfo_height() or 260

        size = 3
        cell = min(W, H) // (size + 1)
        pad = cell // 6
        total = size * cell + (size - 1) * pad
        ox = (W - total) // 2
        oy = (H - total) // 2

        goal = self.puzzle_goal or LOCKED_PUZZLES["C"]["goal"]
        prev_blank = self.puzzle_prev.index(0) if self.puzzle_prev else -1

        for i, val in enumerate(self.puzzle_state):
            row, col = divmod(i, size)
            x0 = ox + col * (cell + pad)
            y0 = oy + row * (cell + pad)
            x1, y1 = x0 + cell, y0 + cell

            if val == 0:
                bg = COL_PUZZLE_EMPTY
                fg = COL_PUZZLE_EMPTY
            elif i == prev_blank:
                bg = COL_PUZZLE_MOVED
                fg = "#1e1e2e"
            elif val == goal[i]:
                bg = COL_PUZZLE_GOAL
                fg = "#1e1e2e"
            else:
                bg = COL_PUZZLE_CELL
                fg = TEXT

            c.create_rectangle(x0, y0, x1, y1, fill=bg, outline=BORDER, width=1)
            if val != 0:
                c.create_text((x0 + x1) // 2, (y0 + y1) // 2, text=str(val),
                              fill=fg, font=tkfont.Font(family="Helvetica",
                                                        size=cell // 3, weight="bold"))

        c.create_text(W // 2, oy + total + 16,
                      text="Verde = se movió  |  Violeta = en posición correcta",
                      fill=TEXT_DIM, font=tkfont.Font(family="Helvetica", size=8))

    #Consolas
    def _log(self, widget, msg, tag="normal"):
        widget.configure(state="normal")
        widget.insert("end", f"> {msg}\n", tag)
        widget.see("end")
        widget.configure(state="disabled")

    def _clear_consoles(self):
        for w in (self.bfs_console, self.astar_console):
            w.configure(state="normal")
            w.delete("1.0", "end")
            w.configure(state="disabled")

    #Control de animación
    def start(self):
        if self.running:
            return
        self.steps = build_all_steps()
        self.step_idx = 0
        self.running = True
        self.btn_start.configure(state="disabled")
        self.btn_step.configure(state="normal")
        self.btn_pause.configure(state="normal")
        self._auto_run()

    def _auto_run(self):
        if not self.running or self.step_idx >= len(self.steps):
            self.running = False
            self.btn_pause.configure(state="disabled", text="⏸  Pausar")
            self.btn_step.configure(state="disabled")
            self.phase_lbl.configure(text="● Finalizado", fg=COL_START)
            return
        self._apply_step(self.steps[self.step_idx])
        self.step_idx += 1
        self.after_id = self.root.after(self.speed_ms, self._auto_run)

    def toggle_pause(self):
        if self.running:
            if self.after_id:
                self.root.after_cancel(self.after_id)
                self.after_id = None
            self.running = False
            self.btn_pause.configure(text="▶  Reanudar")
            self.btn_step.configure(state="normal")
            self.phase_lbl.configure(text="● Pausado", fg=COL_EXPAND)
        else:
            if self.step_idx >= len(self.steps):
                return
            self.running = True
            self.btn_pause.configure(text="⏸  Pausar")
            self.btn_step.configure(state="disabled")
            self.phase_lbl.configure(text="● BFS activo", fg=COL_AVAIL)
            self._auto_run()

    def step_once(self):
        if self.after_id:
            self.root.after_cancel(self.after_id)
            self.after_id = None
        self.running = False
        self.btn_pause.configure(text="⏸  Pausar")
        if not self.steps:
            self.steps = build_all_steps()
            self.btn_start.configure(state="disabled")
        if self.step_idx < len(self.steps):
            self._apply_step(self.steps[self.step_idx])
            self.step_idx += 1
        if self.step_idx >= len(self.steps):
            self.btn_step.configure(state="disabled")
            self.btn_pause.configure(state="disabled")
            self.phase_lbl.configure(text="● Finalizado", fg=COL_START)
        else:
            self.btn_pause.configure(state="normal")

    def reset(self):
        if self.after_id:
            self.root.after_cancel(self.after_id)
            self.after_id = None
        self.running = False
        self.steps = []
        self.step_idx = 0
        self.current_node = None
        self.path_nodes = set()
        self.node_status = {
            n: ("locked" if GRAPH_NODES[n]["locked"] else
                ("start" if n == "A" else "available"))
            for n in GRAPH_NODES
        }
        self.puzzle_state = None
        self.puzzle_prev = None
        self.puzzle_goal = None
        self.bfs_expanded = self.bfs_depth = 0
        self.puzzle_expanded = self.puzzle_cost = 0

        self.btn_start.configure(state="normal")
        self.btn_step.configure(state="normal")
        self.btn_pause.configure(state="disabled", text="⏸  Pausar")
        self.phase_lbl.configure(text="● Listo", fg=TEXT_DIM)
        self.path_lbl.configure(text="—")
        self.bfs_exp_lbl.configure(text="0")
        self.bfs_dep_lbl.configure(text="0")
        self.ast_exp_lbl.configure(text="—")
        self.ast_cos_lbl.configure(text="—")
        self._clear_consoles()
        self._draw_graph()
        self._draw_puzzle_empty()

    #Aplicar un paso
    def _apply_step(self, step):
        t = step["type"]

        if t in ("bfs-expand", "bfs-locked", "bfs-unlock", "bfs-goal"):
            self.node_status = step["node_status"]
            self.current_node = step["node"]
            self.bfs_expanded = step["bfs_expanded"]
            self.bfs_depth = step["bfs_depth"]

            if t == "bfs-goal":
                self.path_nodes = set(step["path"])
                self.path_lbl.configure(text=" → ".join(step["path"]))
                self.phase_lbl.configure(text="● Meta alcanzada", fg=COL_GOAL)
            elif t == "bfs-locked":
                self.phase_lbl.configure(text="● Resolviendo puzzle…", fg=COL_LOCKED_ACTIVE)
                pdata = LOCKED_PUZZLES.get(step["node"])
                if pdata:
                    self.puzzle_state = pdata["initial"]
                    self.puzzle_goal = pdata["goal"]
                    self.puzzle_prev = None
            elif t == "bfs-unlock":
                self.phase_lbl.configure(text="● BFS activo", fg=COL_AVAIL)
            else:
                self.phase_lbl.configure(text="● BFS activo", fg=COL_AVAIL)

            self.bfs_exp_lbl.configure(text=str(self.bfs_expanded))
            self.bfs_dep_lbl.configure(text=str(self.bfs_depth))
            self._log(self.bfs_console, step["msg"], step.get("msgtype", "normal"))
            self._draw_graph()

        elif t in ("astar-expand", "astar-solved", "astar-fail"):
            self.puzzle_state = step["state"]
            self.puzzle_prev = step.get("prev")
            self.puzzle_expanded = step["expanded"]
            self.puzzle_cost = step["cost"]

            self.ast_exp_lbl.configure(text=str(self.puzzle_expanded))
            self.ast_cos_lbl.configure(text=str(self.puzzle_cost))
            self._log(self.astar_console, step["msg"],
                      "highlight" if t == "astar-solved" else
                      "error" if t == "astar-fail" else "normal")
            if t == "astar-solved":
                self.phase_lbl.configure(text="● Puzzle resuelto", fg=COL_START)
            self._draw_puzzle()

        self.graph_canvas.update_idletasks()
        self.puzzle_canvas.update_idletasks()

    def on_resize(self, event):
        self._draw_graph()
        if self.puzzle_state:
            self._draw_puzzle()
        else:
            self._draw_puzzle_empty()