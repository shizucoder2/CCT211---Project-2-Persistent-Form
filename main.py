# SpendWise - budget tracker
# run with: python main.py
# or: python main.py --demo   (fake data, sign in as demo / demo123)

import os
import sys
import tkinter as tk
import database
import demo
from login import Login
from mainwindow import Main

folder = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")


class App:

    def __init__(self, dm=False):
        if dm:
            path = os.path.join(folder, "demo.db")
        else:
            path = os.path.join(folder, "spendwise.db")
        database.connect(path)
        if dm:
            demo.makedemo()

        self.root = tk.Tk()
        self.root.withdraw()  # hide the empty main tk window
        self.win = None
        self.start()

    def start(self):
        Login(self.root, self.start2, self.quit)

    def start2(self, user):
        self.win = Main(self.root, user, self.logout, self.quit)

    def logout(self):
        if self.win is not None:
            self.win.destroy()
            self.win = None
        self.start()

    def quit(self):
        self.root.destroy()

    def run(self):
        self.root.mainloop()
        database.conn.close()


if __name__ == "__main__":
    app = App("--demo" in sys.argv)
    app.run()
