import tkinter as tk
from tkinter import ttk


class HoverPreview:
    def __init__(self, root):
        self.root = root
        self.window = None
        self.current_id = None

    def show(self, x, y, item_id, text):
        if self.current_id == item_id and self.window:
            return
        self.hide()
        self.current_id = item_id
        self.window = tk.Toplevel(self.root)
        self.window.wm_overrideredirect(True)
        self.window.wm_geometry(f"+{x + 16}+{y + 12}")
        label = ttk.Label(
            self.window,
            text=text,
            justify="left",
            padding=8,
            relief="solid",
            borderwidth=1,
            wraplength=420,
        )
        label.pack()

    def hide(self):
        if self.window:
            self.window.destroy()
        self.window = None
        self.current_id = None
