import tkinter as tk
from gui import EscapeRoomGUI


def main():
    root = tk.Tk()
    root.geometry("1000x700")
    root.minsize(800, 580)
    app = EscapeRoomGUI(root)
    root.bind("<Configure>", app.on_resize)
    root.mainloop()

if __name__ == "__main__":
    main()