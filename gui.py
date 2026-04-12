
import tkinter as tk
import threading
import time
import math
from collections import deque

from core.graph import Graph
from puzzles.puzzle import Puzzle
from search.algoritmoA import AStarSearch


# ══════════════════════════════════════════════════════════════════════════
#  PALETA  — verde neón sobre negro profundo
# ══════════════════════════════════════════════════════════════════════════
BG        = "#080c10"   # negro azulado muy oscuro
BG2       = "#0e1419"   # paneles
BG3       = "#131920"   # tarjetas
BORDER    = "#1e2d3d"
BORDER_HI = "#2a4a66"
FG        = "#a8c0d6"
FG_DIM    = "#4a6741" if False else "#4d6a7a"  # muted

NEON      = "#00d4aa"   # verde-teal principal
NEON_DIM  = "#00473a"
NEON2     = "#00aaff"   # azul eléctrico
NEON2_DIM = "#002244"
AMBER     = "#ffaa00"   # amarillo ámbar
AMBER_DIM = "#2a1f00"
CRIMSON   = "#ff3355"   # rojo
CRIMSON_DIM = "#2a0010"
SLATE     = "#445566"
SLATE_DIM = "#1a2030"

FONT_MONO = "Courier New"
FONT_UI   = "Courier New"

NODE_STYLE = {
    "initial":   (NEON_DIM,    NEON,    NEON,    2),
    "solved":    (NEON_DIM,    NEON,    NEON,    2),
    "available": (NEON2_DIM,   NEON2,   NEON2,   1),
    "active":    (AMBER_DIM,   AMBER,   AMBER,   2),
    "locked":    (SLATE_DIM,   SLATE,   SLATE,   1),
    "goal":      (CRIMSON_DIM, CRIMSON, CRIMSON, 2),
}


# ══════════════════════════════════════════════════════════════════════════
#  CANVAS DE GRAFO
# ══════════════════════════════════════════════════════════════════════════
class GraphCanvas(tk.Canvas):
    R = 22

    def __init__(self, parent, **kw):
        kw.setdefault("bg", BG)
        kw.setdefault("highlightthickness", 0)
        super().__init__(parent, **kw)
        self._nodes: dict = {}
        self._edges: list = []
        self._items: dict = {}
        self.bind("<Configure>", lambda _: self.redraw())

    def load(self, nodes: dict, edges: list):
        self._nodes = {k: dict(v) for k, v in nodes.items()}
        self._edges = list(edges)
        self.redraw()

    def set_state(self, name: str, state: str):
        if name in self._nodes:
            self._nodes[name]["state"] = state
            self._repaint(name)

    def redraw(self):
        self.delete("all")
        W, H = self.winfo_width(), self.winfo_height()
        if W < 4 or H < 4:
            return
        self._items.clear()
        # grid sutil de fondo
        for x in range(0, W, 40):
            self.create_line(x, 0, x, H, fill="#0d1520", width=1)
        for y in range(0, H, 40):
            self.create_line(0, y, W, y, fill="#0d1520", width=1)

        for edge in self._edges:
            cost = edge[2] if len(edge) == 3 else None
            self._draw_edge(edge[0], edge[1], cost, W, H)
        for name in self._nodes:
            self._draw_node(name, W, H)

    def _px(self, name, W, H):
        rx, ry = self._nodes[name]["pos"]
        pad = 40
        return pad + rx * (W - 2 * pad), pad + ry * (H - 2 * pad)

    def _draw_edge(self, src, dst, cost, W, H):
        if src not in self._nodes or dst not in self._nodes:
            return
        x1, y1 = self._px(src, W, H)
        x2, y2 = self._px(dst, W, H)
        dx, dy  = x2 - x1, y2 - y1
        dist    = math.hypot(dx, dy) or 1
        R = self.R
        sx, sy = x1 + dx/dist * R, y1 + dy/dist * R
        ex, ey = x2 - dx/dist * (R + 7), y2 - dy/dist * (R + 7)

        src_st = self._nodes[src]["state"]
        if src_st in ("solved", "initial"):
            col, w = NEON, 1.5
        elif src_st == "active":
            col, w = AMBER, 1.5
        else:
            col, w = "#1a2a3a", 1

        tag = f"e_{src}_{dst}"
        self.create_line(sx, sy, ex, ey, fill=col, width=w,
                         arrow=tk.LAST, arrowshape=(8, 10, 3), tags=(tag,))

        if cost is not None:
            mx, my = (sx + ex) / 2, (sy + ey) / 2
            # badge de costo
            self.create_rectangle(mx-10, my-8, mx+10, my+8,
                                  fill=BG3, outline=BORDER, width=1)
            self.create_text(mx, my, text=str(cost),
                             fill=NEON2, font=(FONT_MONO, 8, "bold"))

    def _draw_node(self, name, W, H):
        x, y = self._px(name, W, H)
        state = self._nodes[name].get("state", "locked")
        bg, ol, fg, lw = NODE_STYLE.get(state, NODE_STYLE["locked"])
        R = self.R

        # sombra/glow exterior si está activo o resuelto
        if state in ("active", "solved", "initial", "goal"):
            glow_col = ol + "33"  # hex con alpha (tk no soporta pero da efecto con capas)
            for r_off in (R+6, R+4):
                self.create_oval(x-r_off, y-r_off, x+r_off, y+r_off,
                                 fill="", outline=ol, width=1)

        oid = self.create_oval(x-R, y-R, x+R, y+R,
                               fill=bg, outline=ol, width=lw)
        tid = self.create_text(x, y, text=name, fill=fg,
                               font=(FONT_MONO, 11, "bold"))

        if state == "locked":
            # candado visual: líneas diagonales
            self.create_line(x-6, y-6, x+6, y+6, fill=SLATE, width=1)
            self.create_line(x+6, y-6, x-6, y+6, fill=SLATE, width=1)

        if state == "goal":
            # corona/diamante alrededor
            pts = [x, y-R-10, x+8, y-R-4, x, y-R+2, x-8, y-R-4]
            self.create_polygon(pts, fill=CRIMSON, outline="")

        self._items[name] = (oid, tid)

    def _repaint(self, name):
        if name not in self._items:
            self.redraw()
            return
        W, H = self.winfo_width(), self.winfo_height()
        oid, tid = self._items[name]
        state = self._nodes[name]["state"]
        bg, ol, fg, lw = NODE_STYLE.get(state, NODE_STYLE["locked"])
        self.itemconfig(oid, fill=bg, outline=ol, width=lw)
        self.itemconfig(tid, fill=fg)
        # redibujar glow (simplificado: solo repintar)
        self.redraw()


# ══════════════════════════════════════════════════════════════════════════
#  CONSOLA TERMINAL
# ══════════════════════════════════════════════════════════════════════════
class Console(tk.Text):
    _TAGS = {
        "ok":   NEON,
        "info": NEON2,
        "warn": AMBER,
        "err":  CRIMSON,
        "dim":  "#3a5a6a",
        "base": FG,
    }

    def __init__(self, parent, **kw):
        kw.setdefault("bg", BG)
        kw.setdefault("fg", FG)
        kw.setdefault("font", (FONT_MONO, 8))
        kw.setdefault("relief", "flat")
        kw.setdefault("bd", 0)
        kw.setdefault("state", "disabled")
        kw.setdefault("wrap", "word")
        kw.setdefault("insertbackground", NEON)
        kw.setdefault("selectbackground", BORDER_HI)
        super().__init__(parent, **kw)
        for tag, color in self._TAGS.items():
            self.tag_configure(tag, foreground=color)

    def log(self, msg: str, tag: str = "base"):
        self.config(state="normal")
        self.insert("end", msg + "\n", tag)
        self.see("end")
        self.config(state="disabled")

    def clear(self):
        self.config(state="normal")
        self.delete("1.0", "end")
        self.config(state="disabled")


# ══════════════════════════════════════════════════════════════════════════
#  WIDGETS REUTILIZABLES
# ══════════════════════════════════════════════════════════════════════════
def divider(parent, color=BORDER):
    tk.Frame(parent, bg=color, height=1).pack(fill="x")

def section_label(parent, text, color=NEON):
    f = tk.Frame(parent, bg=BG2)
    f.pack(fill="x", padx=0, pady=0)
    tk.Label(f, text="  " + text, bg=BG2, fg=color,
             font=(FONT_MONO, 8), anchor="w", pady=5).pack(side="left")
    tk.Frame(f, bg=color, height=1).pack(side="bottom", fill="x")

def neon_btn(parent, text, cmd, color=NEON):
    """Botón estilo terminal con borde de color."""
    outer = tk.Frame(parent, bg=color, padx=1, pady=1)
    outer.pack(fill="x", padx=10, pady=4)
    inner = tk.Frame(outer, bg=BG3)
    inner.pack(fill="both")
    lbl = tk.Label(inner, text=text, bg=BG3, fg=color,
                   font=(FONT_MONO, 9), cursor="hand2",
                   pady=7, padx=12, anchor="center")
    lbl.pack(fill="x")
    lbl.bind("<Enter>",    lambda _: (lbl.config(bg=color, fg=BG),
                                       inner.config(bg=color)))
    lbl.bind("<Leave>",    lambda _: (lbl.config(bg=BG3, fg=color),
                                       inner.config(bg=BG3)))
    lbl.bind("<Button-1>", lambda _: cmd())
    return outer

class MetricRow(tk.Frame):
    """Fila label + valor con color."""
    def __init__(self, parent, label, color=NEON, **kw):
        super().__init__(parent, bg=BG3, **kw)
        tk.Label(self, text=label, bg=BG3, fg=FG_DIM,
                 font=(FONT_MONO, 8), anchor="w").pack(side="left", padx=(8,0))
        self._var = tk.StringVar(value="—")
        tk.Label(self, textvariable=self._var, bg=BG3, fg=color,
                 font=(FONT_MONO, 9, "bold"), anchor="e").pack(side="right", padx=(0,8))
        self.pack(fill="x", pady=2)

    def set(self, val):
        self._var.set(str(val))


# ══════════════════════════════════════════════════════════════════════════
#  APLICACIÓN PRINCIPAL
# ══════════════════════════════════════════════════════════════════════════
class EscapeRoomGUI:

    GLOBAL_NODES = {
        "A": {"pos": (0.05, 0.45), "state": "initial"},
        "B": {"pos": (0.28, 0.18), "state": "available"},
        "E": {"pos": (0.28, 0.72), "state": "available"},
        "C": {"pos": (0.50, 0.18), "state": "locked"},
        "G": {"pos": (0.50, 0.52), "state": "locked"},
        "H": {"pos": (0.50, 0.82), "state": "locked"},
        "I": {"pos": (0.72, 0.33), "state": "locked"},
        "K": {"pos": (0.72, 0.67), "state": "locked"},
        "L": {"pos": (0.92, 0.33), "state": "locked"},
        "M": {"pos": (0.92, 0.67), "state": "goal"},
    }
    GLOBAL_EDGES = [
        ("A","B"), ("A","E"),
        ("B","C"),
        ("E","G"), ("E","H"),
        ("C","I"), ("G","I"), ("G","K"),
        ("I","L"), ("K","M"), ("L","M"),
    ]

    PUZZLE_NODES = {
        "S": {"pos": (0.06, 0.50), "state": "initial"},
        "B": {"pos": (0.35, 0.50), "state": "available"},
        "C": {"pos": (0.64, 0.18), "state": "locked"},
        "D": {"pos": (0.64, 0.80), "state": "locked"},
        "E": {"pos": (0.92, 0.18), "state": "goal"},
    }
    PUZZLE_EDGES = [
        ("S","B",7), ("B","C",8), ("B","D",3), ("D","E",2), ("C","E",2),
    ]

    _PUZZLE_EXPAND = ["S", "B", "D", "C", "E"]
    _PUZZLE_PATH   = ["S", "B", "D", "E"]

    def __init__(self, root: tk.Tk):
        self.root = root
        root.title("Escape Room Solver")
        root.configure(bg=BG)
        root.geometry("1400x840")
        root.minsize(1100, 700)

        self._g_exp = self._g_dep = 0
        self._l_exp = self._l_cost = 0
        self._l_time = 0.0
        self._running = False
        self._unlocked: set[str] = set()
        self._graph = self._build_graph()

        self._build_ui()
        self._g_canvas.load(self.GLOBAL_NODES, self.GLOBAL_EDGES)
        self._p_canvas.load(self.PUZZLE_NODES, self.PUZZLE_EDGES)

    # ── grafo ─────────────────────────────────────────────────────────────
    def _build_graph(self):
        g = Graph()
        for name, d in self.GLOBAL_NODES.items():
            g.add_node(name, locked=(d["state"] == "locked"))
        for e in self.GLOBAL_EDGES:
            g.add_edge(e[0], e[1])
        return g

    # ══════════════════════════════════════════════════════════════════════
    #  CONSTRUCCIÓN DE UI  —  3 columnas
    # ══════════════════════════════════════════════════════════════════════
    def _build_ui(self):

        # ── header ────────────────────────────────────────────────────────
        hdr = tk.Frame(self.root, bg=BG2, height=48)
        hdr.pack(fill="x"); hdr.pack_propagate(False)
        divider(hdr, BORDER)

        tk.Label(hdr, text="[ ESCAPE ROOM SOLVER ]",
                 bg=BG2, fg=NEON,
                 font=(FONT_MONO, 13, "bold")).pack(side="left", padx=18, pady=12)

        tk.Label(hdr, text="AI · BFS + A*",
                 bg=BG2, fg=FG_DIM,
                 font=(FONT_MONO, 9)).pack(side="left")

        # indicador de estado
        self._sv_lbl = tk.Label(hdr, text="● IDLE",
                                bg=BG2, fg=SLATE,
                                font=(FONT_MONO, 9))
        self._sv_lbl.pack(side="right", padx=16)

        divider(hdr, BORDER)

        # ── body: 3 columnas ──────────────────────────────────────────────
        body = tk.Frame(self.root, bg=BG)
        body.pack(fill="both", expand=True)

        # ═══ COLUMNA IZQUIERDA: controles + stats ══════════════════════════
        col_l = tk.Frame(body, bg=BG2, width=190)
        col_l.pack(side="left", fill="y")
        col_l.pack_propagate(False)
        divider(col_l, BORDER)

        # logo ASCII pequeño
        ascii_art = (
            "┌─────────────┐\n"
            "│  ESCAPE RM  │\n"
            "│  SOLVER AI  │\n"
            "└─────────────┘"
        )
        tk.Label(col_l, text=ascii_art, bg=BG2, fg=NEON_DIM,
                 font=(FONT_MONO, 8), justify="center").pack(pady=(10,4))

        divider(col_l, BORDER)
        section_label(col_l, "ACCIONES", NEON)

        neon_btn(col_l, "▶  INICIAR BFS",  self._start_bfs, NEON)
        neon_btn(col_l, "⟳  LIMPIAR",      self._clear,     NEON2)
        neon_btn(col_l, "⚄  NUEVO JUEGO",  self._new_game,  AMBER)

        divider(col_l, BORDER)
        section_label(col_l, "GLOBAL  (BFS)", NEON2)

        stats_g = tk.Frame(col_l, bg=BG3)
        stats_g.pack(fill="x", padx=8, pady=4)
        self._r_gexp   = MetricRow(stats_g, "Nodos expandidos", NEON2)
        self._r_gdep   = MetricRow(stats_g, "Profundidad",      NEON2)

        divider(col_l, BORDER)
        section_label(col_l, "PUZZLE  (A*)", AMBER)

        stats_l = tk.Frame(col_l, bg=BG3)
        stats_l.pack(fill="x", padx=8, pady=4)
        self._r_lexp   = MetricRow(stats_l, "Nodos expandidos", AMBER)
        self._r_lcost  = MetricRow(stats_l, "Costo total",      AMBER)
        self._r_ltime  = MetricRow(stats_l, "Tiempo",           AMBER)

        divider(col_l, BORDER)
        section_label(col_l, "LEYENDA", FG_DIM)

        legend_items = [
            (NEON,    "Inicio / Resuelto"),
            (NEON2,   "Disponible"),
            (AMBER,   "Expandiendo"),
            (SLATE,   "Bloqueado"),
            (CRIMSON, "Meta"),
        ]
        for color, label in legend_items:
            row = tk.Frame(col_l, bg=BG2)
            row.pack(fill="x", padx=10, pady=1)
            tk.Canvas(row, width=10, height=10, bg=BG2,
                      highlightthickness=0).pack(side="left")
            c = row.winfo_children()[-1]
            c.create_oval(1,1,9,9, fill=color, outline="")
            tk.Label(row, text=label, bg=BG2, fg=FG_DIM,
                     font=(FONT_MONO, 8)).pack(side="left", padx=4)

        divider(col_l, BORDER)

        # ═══ COLUMNA CENTRAL: grafo global ════════════════════════════════
        col_m = tk.Frame(body, bg=BG)
        col_m.pack(side="left", fill="both", expand=True,
                   padx=2, pady=2)

        # título del panel
        hdr_m = tk.Frame(col_m, bg=BG2, height=32)
        hdr_m.pack(fill="x"); hdr_m.pack_propagate(False)
        tk.Label(hdr_m, text="  GRAFO GLOBAL  ·  BFS",
                 bg=BG2, fg=NEON, font=(FONT_MONO, 9)).pack(side="left", pady=6)
        tk.Label(hdr_m, text="Búsqueda No Informada  ",
                 bg=BG2, fg=FG_DIM, font=(FONT_MONO, 8)).pack(side="right", pady=6)
        divider(col_m, BORDER)

        self._g_canvas = GraphCanvas(col_m)
        self._g_canvas.pack(fill="both", expand=True)

        divider(col_m, BORDER)

        # consola global debajo del grafo
        hdr_cg = tk.Frame(col_m, bg=BG2, height=26)
        hdr_cg.pack(fill="x"); hdr_cg.pack_propagate(False)
        tk.Label(hdr_cg, text="  ▸ LOG GLOBAL",
                 bg=BG2, fg=NEON, font=(FONT_MONO, 8)).pack(side="left", pady=4)
        divider(col_m, BORDER)

        con_g_frame = tk.Frame(col_m, bg=BG)
        con_g_frame.pack(fill="x")
        self._con_g = Console(con_g_frame, height=7)
        self._con_g.pack(side="left", fill="both", expand=True)
        sb = tk.Scrollbar(con_g_frame, command=self._con_g.yview,
                          bg=BG2, troughcolor=BG3, width=8)
        sb.pack(side="right", fill="y")
        self._con_g.config(yscrollcommand=sb.set)

        # ═══ COLUMNA DERECHA: puzzle + consola A* ═════════════════════════
        col_r = tk.Frame(body, bg=BG, width=460)
        col_r.pack(side="left", fill="both")
        col_r.pack_propagate(False)

        hdr_r = tk.Frame(col_r, bg=BG2, height=32)
        hdr_r.pack(fill="x"); hdr_r.pack_propagate(False)
        tk.Label(hdr_r, text="  PUZZLE SOLVER  ·  A*",
                 bg=BG2, fg=AMBER, font=(FONT_MONO, 9)).pack(side="left", pady=6)
        tk.Label(hdr_r, text="Búsqueda Informada  ",
                 bg=BG2, fg=FG_DIM, font=(FONT_MONO, 8)).pack(side="right", pady=6)
        divider(col_r, BORDER)

        self._p_canvas = GraphCanvas(col_r, height=330)
        self._p_canvas.pack(fill="x")

        divider(col_r, BORDER)

        # consola A* debajo del puzzle
        hdr_cp = tk.Frame(col_r, bg=BG2, height=26)
        hdr_cp.pack(fill="x"); hdr_cp.pack_propagate(False)
        tk.Label(hdr_cp, text="  ▸ LOG  A*",
                 bg=BG2, fg=AMBER, font=(FONT_MONO, 8)).pack(side="left", pady=4)
        divider(col_r, BORDER)

        con_p_frame = tk.Frame(col_r, bg=BG)
        con_p_frame.pack(fill="both", expand=True)
        self._con_p = Console(con_p_frame, height=7)
        self._con_p.pack(side="left", fill="both", expand=True)
        sb2 = tk.Scrollbar(con_p_frame, command=self._con_p.yview,
                           bg=BG2, troughcolor=BG3, width=8)
        sb2.pack(side="right", fill="y")
        self._con_p.config(yscrollcommand=sb2.set)

    # ══════════════════════════════════════════════════════════════════════
    #  ESTADO Y STATS
    # ══════════════════════════════════════════════════════════════════════
    def _status(self, text, color):
        self._sv_lbl.config(text=f"● {text}", fg=color)

    def _upd_stats(self):
        self._r_gexp.set(self._g_exp)
        self._r_gdep.set(self._g_dep)
        self._r_lexp.set(self._l_exp)
        self._r_lcost.set(self._l_cost)
        self._r_ltime.set(f"{self._l_time:.3f}s")

    # ══════════════════════════════════════════════════════════════════════
    #  CONTROLES
    # ══════════════════════════════════════════════════════════════════════
    def _start_bfs(self):
        if self._running:
            return
        self._running = True
        self._status("RUNNING", NEON)
        threading.Thread(target=self._bfs_thread, daemon=True).start()

    def _clear(self):
        self._running = False
        self._g_exp = self._g_dep = self._l_exp = self._l_cost = 0
        self._l_time = 0.0
        self._unlocked.clear()
        self._con_g.clear()
        self._con_p.clear()
        self._upd_stats()
        for name, d in self.GLOBAL_NODES.items():
            self._graph.nodes[name].locked = (d["state"] == "locked")
        self._g_canvas.load(self.GLOBAL_NODES, self.GLOBAL_EDGES)
        self._p_canvas.load(self.PUZZLE_NODES, self.PUZZLE_EDGES)
        self._status("IDLE", SLATE)

    def _new_game(self):
        self._clear()
        self._log_g("Sistema reiniciado. Presiona  ▶ INICIAR BFS.", "info")

    # ══════════════════════════════════════════════════════════════════════
    #  BFS  (hilo secundario)
    # ══════════════════════════════════════════════════════════════════════
    def _bfs_thread(self):
        self._g_exp = 0
        self._g_dep = 0
        GOAL = "M"

        start = self._graph.get_node("A")
        queue = deque([[start]])
        visited: set[str] = set()

        self._log_g("─" * 38, "dim")
        self._log_g("  BFS  iniciado  →  nodo origen: A", "info")
        self._log_g(f"  Objetivo: {GOAL}", "dim")
        self._log_g("─" * 38, "dim")

        while queue and self._running:
            path = queue.popleft()
            node = path[-1]
            self._g_dep = len(path) - 1

            if node.name in visited:
                continue
            visited.add(node.name)

            self._g_exp += 1
            self._log_g(f"  expande  [{node.name}]", "ok")

            if node.name not in ("A", GOAL):
                self._g_canvas.set_state(node.name, "active")
            self._tick(); time.sleep(0.55)

            if node.name == GOAL:
                ruta = " → ".join(n.name for n in path)
                self._log_g("─" * 38, "dim")
                self._log_g(f"  META  [{GOAL}]  alcanzada", "warn")
                self._log_g(f"  Ruta: {ruta}", "ok")
                self._g_canvas.set_state(GOAL, "goal")
                self._status("SOLVED", NEON)
                self._running = False
                return

            for nb in node.neighbors:
                if nb.name in visited:
                    continue

                if nb.locked and nb.name not in self._unlocked:
                    self._g_canvas.set_state(nb.name, "active")
                    self._log_g(f"  bloqueado [{nb.name}]  →  lanzando A*", "warn")
                    self._tick(); time.sleep(0.2)

                    ok = self._astar_solve(nb.name)

                    if ok:
                        nb.locked = False
                        self._unlocked.add(nb.name)
                        self._g_canvas.set_state(nb.name, "solved")
                        self._log_g(f"  [{nb.name}]  desbloqueado  ✓", "ok")
                    else:
                        self._log_g(f"  [{nb.name}]  no se pudo desbloquear", "err")
                        continue
                else:
                    self._g_canvas.set_state(nb.name, "available")

                queue.append(list(path) + [nb])

            self._tick()

        self._log_g("─" * 38, "dim")
        self._log_g("  BFS  finalizado", "dim")
        self._status("DONE", NEON2)
        self._running = False

    # ══════════════════════════════════════════════════════════════════════
    #  A*
    # ══════════════════════════════════════════════════════════════════════
    def _astar_solve(self, node_name: str) -> bool:
        initial = (8, 6, 7, 2, 5, 4, 3, 0, 1)
        puzzle  = Puzzle(initial)
        a_star  = AStarSearch(puzzle)

        self._log_p("─" * 36, "dim")
        self._log_p(f"  A*  →  desbloqueando  [{node_name}]", "warn")
        self._log_p("  heurística: Manhattan distance", "dim")
        self._log_p("─" * 36, "dim")

        # reset canvas puzzle
        self.root.after(0, lambda: self._p_canvas.load(
            self.PUZZLE_NODES, self.PUZZLE_EDGES))
        time.sleep(0.1)

        t0 = time.time()
        solved, path = a_star.search(initial)
        elapsed = time.time() - t0

        tree = a_star.search_tree or []

        # animar expansión nodo a nodo
        for i, pnode in enumerate(self._PUZZLE_EXPAND):
            self.root.after(0, lambda n=pnode:
                            self._p_canvas.set_state(n, "active"))
            g = tree[i]["g"] if i < len(tree) else "?"
            h = tree[i]["h"] if i < len(tree) else "?"
            f = (tree[i]["g"] + tree[i]["h"]) if i < len(tree) else "?"
            self._log_p(f"  expande [{pnode}]  g={g}  h={h}  f={f}", "dim")
            time.sleep(0.42)
            self._tick()

            if pnode in self._PUZZLE_PATH and pnode != "E":
                self.root.after(0, lambda n=pnode:
                                self._p_canvas.set_state(n, "solved"))
            elif pnode not in self._PUZZLE_PATH:
                self.root.after(0, lambda n=pnode:
                                self._p_canvas.set_state(n, "locked"))

        if solved and path:
            self._l_exp  = len(tree)
            self._l_cost = len(path) - 1
            self._l_time = elapsed
            self._tick()

            time.sleep(0.15)
            self.root.after(0, lambda: self._p_canvas.set_state("E", "goal"))
            for n in self._PUZZLE_PATH[:-1]:
                self.root.after(0, lambda x=n: self._p_canvas.set_state(x, "solved"))

            self._log_p("─" * 36, "dim")
            self._log_p(f"  RESUELTO  →  [{node_name}]  libre", "ok")
            self._log_p(f"  camino: {' → '.join(self._PUZZLE_PATH)}", "ok")
            self._log_p(f"  nodos expandidos : {self._l_exp}", "ok")
            self._log_p(f"  costo total      : {self._l_cost}", "ok")
            self._log_p(f"  tiempo           : {elapsed:.3f}s", "ok")
            time.sleep(0.2)
            return True

        self._log_p("  sin solución.", "err")
        return False

    # ── helpers thread-safe ───────────────────────────────────────────────
    def _log_g(self, msg, tag="base"):
        self.root.after(0, lambda m=msg, t=tag: self._con_g.log(m, t))

    def _log_p(self, msg, tag="base"):
        self.root.after(0, lambda m=msg, t=tag: self._con_p.log(m, t))

    def _tick(self):
        self.root.after(0, self._upd_stats)


# ══════════════════════════════════════════════════════════════════════════
if __name__ == "__main__":
    root = tk.Tk()
    EscapeRoomGUI(root)
    root.mainloop()