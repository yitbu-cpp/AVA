"""Tiny, hidden-until-called desktop companion (Tkinter)."""
import queue
import threading
import tkinter as tk


class Companion:
    def __init__(self, on_quit=None):
        self.root = tk.Tk()
        self.root.withdraw()
        self.root.title("AVA")
        self.root.overrideredirect(True)
        self.root.attributes("-topmost", True)
        self.root.configure(bg="#171326")
        self.canvas = tk.Canvas(self.root, width=58, height=58, bg="#171326",
                                highlightthickness=0)
        self.canvas.pack()
        self.canvas.create_oval(8, 8, 50, 50, fill="#9b7cff", outline="#d8caff", width=2)
        self.canvas.create_oval(18, 21, 23, 26, fill="white", outline="")
        self.canvas.create_oval(35, 21, 40, 26, fill="white", outline="")
        self.canvas.create_arc(20, 23, 38, 41, start=205, extent=130,
                               style=tk.ARC, outline="white", width=2)
        self.events = queue.Queue()
        self.on_quit = on_quit
        self.root.protocol("WM_DELETE_WINDOW", self._quit)
        self.root.after(100, self._poll)

    def run(self):
        self.root.mainloop()

    def _quit(self):
        if self.on_quit:
            self.on_quit()
        self.root.destroy()

    def set_status(self, status):
        self.events.put(("status", status))

    def _poll(self):
        try:
            while True:
                kind, value = self.events.get_nowait()
                if kind == "status":
                    if value == "sleeping":
                        self.root.withdraw()
                    else:
                        self.root.deiconify()
                        self.root.geometry("58x58+30+80")
                        self.root.title(f"AVA — {value}")
                elif kind == "confirm":
                    self._show_confirmation(value)
        except queue.Empty:
            pass
        if self.root.winfo_exists():
            self.root.after(100, self._poll)

    def confirm(self, action):
        event = threading.Event()
        answer = {"value": False}
        self.events.put(("confirm", (action, event, answer)))
        event.wait()
        return answer["value"]

    def _show_confirmation(self, payload):
        action, event, answer = payload
        dialog = tk.Toplevel(self.root)
        dialog.title("AVA needs permission")
        dialog.attributes("-topmost", True)
        dialog.resizable(False, False)
        tk.Label(dialog, text=f"Allow AVA to {action}?", wraplength=300,
                 padx=18, pady=16).pack()
        buttons = tk.Frame(dialog)
        buttons.pack(pady=(0, 14))

        def finish(value):
            answer["value"] = value
            event.set()
            dialog.destroy()

        tk.Button(buttons, text="Allow", width=10, command=lambda: finish(True)).pack(side="left", padx=6)
        tk.Button(buttons, text="Deny", width=10, command=lambda: finish(False)).pack(side="left", padx=6)
        dialog.protocol("WM_DELETE_WINDOW", lambda: finish(False))
