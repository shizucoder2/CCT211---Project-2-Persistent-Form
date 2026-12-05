# main window with the transactions tab and categories tab

import datetime
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import database
import reports
from popup import Popup


def sk(text):
    # sort numbers like numbers (so $100 comes after $9) and words alphabetically
    try:
        return (0, float(text.replace("$", "").replace(",", "")), "")
    except ValueError:
        return (1, 0.0, text.lower())


def sortit(table, column, flip):
    reverse = flip.get(column, False)
    items = []
    for item in table.get_children(""):
        items.append((table.set(item, column), item))
    items.sort(key=lambda x: sk(x[0]), reverse=reverse)
    for i in range(len(items)):
        table.move(items[i][1], "", i)
    flip[column] = not reverse


def mktable(parent, columns, flip):
    box1 = ttk.Frame(parent)
    box1.pack(fill="both", expand=True)
    names = []
    for c in columns:
        names.append(c[0])
    table = ttk.Treeview(box1, columns=names, show="headings", selectmode="browse")
    for c in columns:
        table.heading(c[0], text=c[1], command=lambda col=c[0]: sortit(table, col, flip))
        table.column(c[0], width=c[2], anchor="w")
    sb = ttk.Scrollbar(box1, orient="vertical", command=table.yview)
    table.configure(yscrollcommand=sb.set)
    table.pack(side="left", fill="both", expand=True)
    sb.pack(side="right", fill="y")
    return table


class Tab1(ttk.Frame):

    def __init__(self, parent, user):
        super().__init__(parent, padding=8)
        self.user = user
        self.search = tk.StringVar()
        self.flip = {}

        bar = ttk.Frame(self)
        bar.pack(fill="x", pady=(0, 8))
        ttk.Label(bar, text="Search:").pack(side="left")
        ttk.Entry(bar, textvariable=self.search, width=28).pack(side="left", padx=(6, 12))
        self.search.trace_add("write", self.refresh)
        ttk.Button(bar, text="Add transaction", command=self.add).pack(side="left", padx=2)
        ttk.Button(bar, text="Edit", command=self.edit).pack(side="left", padx=2)
        ttk.Button(bar, text="Delete", command=self.delete).pack(side="left", padx=2)

        columns = [
            ["date", "Date", 100],
            ["kind", "Type", 80],
            ["category", "Category", 140],
            ["amount", "Amount", 110],
            ["description", "Description", 280],
        ]
        self.table = mktable(self, columns, self.flip)
        self.table.bind("<Double-1>", lambda e: self.edit())
        self.refresh()

    def refresh(self, *args):
        self.table.delete(*self.table.get_children())
        for t in database.getallt(self.user["id"], self.search.get().strip()):
            if t["kind"] == "Expense":
                sign = "-"
            else:
                sign = "+"
            amount = sign + "$" + format(t["amount"], ",.2f")
            self.table.insert("", "end", iid=str(t["id"]),
                              values=(t["date"], t["kind"], t["cname"], amount, t["description"]))

    def picked(self):
        selected = self.table.selection()
        if len(selected) == 0:
            messagebox.showinfo("Select a row", "Select a transaction first.")
            return None
        return int(selected[0])

    def fields(self):
        categories = database.getallc()
        if len(categories) == 0:
            raise database.Problem("Ask an administrator to add a category first.")
        choices = []
        for c in categories:
            choices.append((c["name"], c["id"]))
        return [
            ["date", "Date (YYYY-MM-DD)", None],
            ["kind", "Type", [("Expense", "Expense"), ("Income", "Income")]],
            ["cid", "Category", choices],
            ["amount", "Amount ($)", None],
            ["description", "Description (optional)", None],
        ]

    def add(self):
        try:
            fields = self.fields()
        except database.Problem as e:
            messagebox.showwarning("Cannot add", str(e))
            return
        start = {"date": datetime.date.today().isoformat(), "kind": "Expense"}
        Popup(self.winfo_toplevel(), "Add transaction", fields, start, self.save1)

    def save1(self, values):
        t = database.addt(self.user["id"], values["date"], values["amount"],
                                    values["kind"], values["cid"], values["description"])
        self.check(t)
        self.refresh()

    def edit(self):
        tid = self.picked()
        if tid is None:
            return
        try:
            fields = self.fields()
            t = database.gett(tid, self.user["id"])
        except database.Problem as e:
            messagebox.showerror("Cannot edit", str(e))
            self.refresh()
            return
        start = {
            "date": t["date"],
            "kind": t["kind"],
            "cid": t["cid"],
            "amount": format(t["amount"], ".2f"),
            "description": t["description"],
        }
        Popup(self.winfo_toplevel(), "Edit transaction", fields, start,
                  lambda values: self.save2(tid, values))

    def save2(self, tid, values):
        t = database.editt(tid, self.user["id"], values["date"], values["amount"],
                                     values["kind"], values["cid"], values["description"])
        self.check(t)
        self.refresh()

    def delete(self):
        tid = self.picked()
        if tid is None:
            return
        if not messagebox.askyesno("Confirm delete", "Delete this transaction?"):
            return
        try:
            database.delt(tid, self.user["id"])
        except database.Problem as e:
            messagebox.showerror("Cannot delete", str(e))
        self.refresh()

    def check(self, t):
        message = database.warning(t)
        if message is not None:
            messagebox.showwarning("Budget exceeded", message)


class Tab2(ttk.Frame):
    # everyone can see categories but only the admin can change them

    def __init__(self, parent, user):
        super().__init__(parent, padding=8)
        self.user = user
        self.admin = user["role"] == "admin"
        self.search = tk.StringVar()
        self.flip = {}

        bar = ttk.Frame(self)
        bar.pack(fill="x", pady=(0, 8))
        ttk.Label(bar, text="Search:").pack(side="left")
        ttk.Entry(bar, textvariable=self.search, width=28).pack(side="left", padx=(6, 12))
        self.search.trace_add("write", self.refresh)
        if self.admin:
            state = "normal"
        else:
            state = "disabled"
        ttk.Button(bar, text="Add category", command=self.add, state=state).pack(side="left", padx=2)
        ttk.Button(bar, text="Edit", command=self.edit, state=state).pack(side="left", padx=2)
        ttk.Button(bar, text="Delete", command=self.delete, state=state).pack(side="left", padx=2)
        if not self.admin:
            ttk.Label(bar, text="Read-only for your role").pack(side="right")

        columns = [["name", "Name", 220], ["limit", "Monthly limit", 140]]
        self.table = mktable(self, columns, self.flip)
        if self.admin:
            self.table.bind("<Double-1>", lambda e: self.edit())
        self.refresh()

    def refresh(self, *args):
        self.table.delete(*self.table.get_children())
        for c in database.getallc(self.search.get().strip()):
            if c["cap"]:
                limit = "$" + format(c["cap"], ",.2f")
            else:
                limit = "None"
            self.table.insert("", "end", iid=str(c["id"]), values=(c["name"], limit))

    def picked(self):
        selected = self.table.selection()
        if len(selected) == 0:
            messagebox.showinfo("Select a row", "Select a category first.")
            return None
        return int(selected[0])

    def add(self):
        if not self.admin:
            return
        fields = [["name", "Name", None], ["cap", "Monthly limit (0 = none)", None]]
        Popup(self.winfo_toplevel(), "Add category", fields, {"cap": "0"}, self.save1)

    def save1(self, values):
        database.addc(values["name"], values["cap"])
        self.refresh()

    def edit(self):
        if not self.admin:
            return
        cid = self.picked()
        if cid is None:
            return
        try:
            c = database.getc(cid)
        except database.Problem as e:
            messagebox.showerror("Cannot edit", str(e))
            self.refresh()
            return
        fields = [["name", "Name", None], ["cap", "Monthly limit (0 = none)", None]]
        start = {"name": c["name"], "cap": format(c["cap"], ".2f")}
        Popup(self.winfo_toplevel(), "Edit category", fields, start,
                  lambda values: self.save2(cid, values))

    def save2(self, cid, values):
        database.editc(cid, values["name"], values["cap"])
        self.refresh()

    def delete(self):
        if not self.admin:
            return
        cid = self.picked()
        if cid is None:
            return
        if not messagebox.askyesno("Confirm delete", "Delete this category?"):
            return
        try:
            database.delc(cid)
        except database.Problem as e:
            messagebox.showerror("Cannot delete", str(e))
        self.refresh()


class Main(tk.Toplevel):

    def __init__(self, parent, user, out, stop):
        super().__init__(parent)
        self.user = user
        self.out = out
        self.stop = stop
        self.title("SpendWise")
        self.geometry("860x520")
        self.minsize(680, 400)

        # menu bar
        bar = tk.Menu(self)
        fm = tk.Menu(bar, tearoff=False)
        fm.add_command(label="Reports...", command=self.rep)
        fm.add_command(label="Export CSV...", command=self.export)
        fm.add_separator()
        fm.add_command(label="Log out", command=out)
        fm.add_command(label="Exit", command=stop)
        bar.add_cascade(label="File", menu=fm)
        em = tk.Menu(bar, tearoff=False)
        em.add_command(label="Add", command=lambda: self.cur().add())
        em.add_command(label="Edit", command=lambda: self.cur().edit())
        em.add_command(label="Delete", command=lambda: self.cur().delete())
        bar.add_cascade(label="Edit", menu=em)
        hm = tk.Menu(bar, tearoff=False)
        hm.add_command(label="About", command=self.about)
        bar.add_cascade(label="Help", menu=hm)
        self.config(menu=bar)

        # status bar at the bottom
        text = "Signed in as " + user["username"] + " (" + user["role"] + ")"
        ttk.Label(self, text=text, relief="sunken", anchor="w", padding=4).pack(side="bottom", fill="x")

        # tabs
        self.nb = ttk.Notebook(self)
        self.nb.pack(fill="both", expand=True, padx=8, pady=8)
        self.tab1 = Tab1(self.nb, user)
        self.tab2 = Tab2(self.nb, user)
        self.nb.add(self.tab1, text="Transactions")
        self.nb.add(self.tab2, text="Categories")
        # refresh when switching tabs in case the other tab changed something
        self.nb.bind("<<NotebookTabChanged>>", lambda e: self.cur().refresh())

        self.protocol("WM_DELETE_WINDOW", stop)

    def cur(self):
        return self.nametowidget(self.nb.select())

    def rep(self):
        reports.Reports(self, self.user)

    def export(self):
        path = filedialog.asksaveasfilename(parent=self, title="Export transactions",
                                            defaultextension=".csv",
                                            initialfile="spendwiseexport.csv",
                                            filetypes=[("CSV files", "*.csv")])
        if not path:
            return
        try:
            count = reports.export(self.user["id"], path)
        except (OSError, database.Problem) as e:
            messagebox.showerror("Export failed", str(e))
            return
        if count == 1:
            word = "transaction"
        else:
            word = "transactions"
        messagebox.showinfo("Export complete", "Saved " + str(count) + " " + word + " to " + path)

    def about(self):
        messagebox.showinfo("About", "SpendWise\nA personal budget tracker.\n"
                                     "Tkinter, SQLite, pandas and matplotlib.")
