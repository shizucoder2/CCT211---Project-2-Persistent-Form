# popup window with a form, used for adding/editing everything and making accounts

import tkinter as tk
from tkinter import ttk
import database


class Popup(tk.Toplevel):
    # fields is a list like [name, label, choices]
    # choices is None for a normal text box, or a list of (text, value) for a dropdown
    # done gets called with a dictionary of what the user typed in

    def __init__(self, parent, title, fields, start, done):
        super().__init__(parent)
        self.title(title)
        self.transient(parent)
        self.resizable(False, False)
        self.fields = fields
        self.done = done
        self.boxes = {}
        self.drops = {}
        self.error = tk.StringVar()

        frame = ttk.Frame(self, padding=16)
        frame.grid(sticky="nsew")
        first = None
        row = 0
        for field in fields:
            name = field[0]
            label = field[1]
            opts = field[2]
            ttk.Label(frame, text=label).grid(row=row, column=0, sticky="e", padx=(0, 10), pady=5)
            var = tk.StringVar()

            if opts is None:
                if name in start:
                    var.set(str(start[name]))
                if name == "password":
                    box = ttk.Entry(frame, textvariable=var, width=32, show="*")
                else:
                    box = ttk.Entry(frame, textvariable=var, width=32)
            else:
                thing2 = {}
                words = []
                for c in opts:
                    thing2[c[0]] = c[1]
                    words.append(c[0])
                self.drops[name] = thing2
                chosen = ""
                for c in opts:
                    if c[1] == start.get(name):
                        chosen = c[0]
                        break
                if chosen == "" and len(words) > 0:
                    chosen = words[0]
                var.set(chosen)
                box = ttk.Combobox(frame, textvariable=var, values=words, state="readonly", width=30)

            box.grid(row=row, column=1, sticky="ew", pady=5)
            self.boxes[name] = var
            if first is None:
                first = box
            row = row + 1

        ttk.Label(frame, textvariable=self.error, foreground="#b00020").grid(
            row=row, column=0, columnspan=2, sticky="w", pady=(6, 0))
        buttons = ttk.Frame(frame)
        buttons.grid(row=row + 1, column=0, columnspan=2, pady=(12, 0))
        ttk.Button(buttons, text="Save", command=self.save).pack(side="left", padx=4)
        ttk.Button(buttons, text="Cancel", command=self.destroy).pack(side="left", padx=4)
        if first is not None:
            first.focus_set()

        self.bind("<Return>", self.save)
        self.bind("<Escape>", lambda e: self.destroy())
        self.tries = 0
        self.grab1()

    def grab1(self):
        # grab_set crashes on linux if the window isnt showing yet so keep trying for a bit
        try:
            self.grab_set()
        except tk.TclError:
            self.tries = self.tries + 1
            if self.tries <= 20:
                self.after(25, self.grab1)

    def read(self):
        values = {}
        for field in self.fields:
            name = field[0]
            text = self.boxes[name].get()
            if name in self.drops:
                values[name] = self.drops[name].get(text)
            else:
                values[name] = text
        return values

    def save(self, event=None):
        try:
            self.done(self.read())
        except database.Problem as e:
            # show the problem in the popup so they can fix it
            self.error.set(str(e))
            return
        self.destroy()
