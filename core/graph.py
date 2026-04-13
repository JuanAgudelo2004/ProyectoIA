GRAPH_NODES = {
    "A": {"x": 0.15, "y": 0.50, "locked": False},
    "B": {"x": 0.38, "y": 0.25, "locked": False},
    "C": {"x": 0.62, "y": 0.25, "locked": True},
    "D": {"x": 0.62, "y": 0.75, "locked": False},
    "E": {"x": 0.38, "y": 0.75, "locked": False},
    "F": {"x": 0.85, "y": 0.50, "locked": False},
}

GRAPH_EDGES = [
    ("A", "B", 1), ("A", "E", 1),
    ("B", "C", 1), ("E", "D", 1),
    ("D", "F", 1), ("C", "F", 1),
]

LOCKED_PUZZLES = {
    "C": {
        "initial": (1, 2, 5, 3, 4, 0, 6, 7, 8),
        "goal":    (1, 2, 3, 4, 5, 6, 7, 8, 0),
    }
}