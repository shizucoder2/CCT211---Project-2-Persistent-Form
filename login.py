# the sign in window

import tkinter as tk
from tkinter import ttk
import database
from popup import Popup


class Login(tk.Toplevel):

    def __init__(self, parent, ok, close):
        super().__init__(parent)
        self.ok = ok
        self.title("SpendWise - Sign in")
        self.resizable(False, False)

        self.username = tk.StringVar()
        self.password = tk.StringVar()
        self.error = tk.StringVar()
        self.info = tk.StringVar()
        if database.numusers() == 0:
            self.info.set("No accounts yet. Create one to begin; the first account is the administrator.")

        frame = ttk.Frame(self, padding=24)
        frame.grid(sticky="nsew")
        ttk.Label(frame, text="SpendWise", font=("TkDefaultFont", 16, "bold")).grid(
            row=0, column=0, columnspan=2, pady=(0, 4))
        ttk.Label(frame, text="Know where your money goes").grid(
            row=1, column=0, columnspan=2, pady=(0, 14))

        ttk.Label(frame, text="Username").grid(row=2, column=0, sticky="e", padx=(0, 10))
        ubox = ttk.Entry(frame, textvariable=self.username, width=26)
        ubox.grid(row=2, column=1, pady=4)
        ttk.Label(frame, text="Password").grid(row=3, column=0, sticky="e", padx=(0, 10))
        ttk.Entry(frame, textvariable=self.password, show="*", width=26).grid(row=3, column=1, pady=4)

        ttk.Label(frame, textvariable=self.error, foreground="#b00020").grid(
            row=4, column=0, columnspan=2, pady=(8, 0))
        ttk.Label(frame, textvariable=self.info, wraplength=300, justify="center").grid(
            row=5, column=0, columnspan=2)

        buttons = ttk.Frame(frame)
        buttons.grid(row=6, column=0, columnspan=2, pady=(12, 0))
        ttk.Button(buttons, text="Sign in", command=self.go).pack(side="left", padx=4)
        ttk.Button(buttons, text="Create account", command=self.signup).pack(side="left", padx=4)
        ubox.focus_set()

        self.protocol("WM_DELETE_WINDOW", close)
        self.bind("<Return>", self.go)

    def go(self, event=None):
        try:
            user = database.login(self.username.get(), self.password.get())
        except database.Problem as e:
            self.error.set(str(e))
            self.password.set("")
            return
        self.destroy()
        self.ok(user)

    def signup(self):
        fields = [
            ["username", "Username", None],
            ["password", "Password (6+ characters)", None],
        ]
        Popup(self, "Create account", fields, {}, self.makeacc)

    def makeacc(self, values):
        database.newuser(values["username"], values["password"])
        # put their name in so they just have to type the password
        self.username.set(values["username"].strip())
        self.password.set("")
        self.error.set("")
        self.info.set("Account created. Enter your password to sign in.")
