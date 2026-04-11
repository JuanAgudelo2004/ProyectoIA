import tkinter as tk
from gui import EscapeRoomGUI

def main():
    root = tk.Tk()
    app = EscapeRoomGUI(root)
    root.mainloop()

if __name__ == "__main__":
    main()