# reports window + the math for it (pandas) + the charts (matplotlib)

import datetime
import tkinter as tk
from tkinter import ttk
import pandas as pd
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import database


# calculations

def makedf(uid):
    rows = []
    for t in database.getallt(uid):
        rows.append({
            "date": t["date"],
            "month": t["date"][:7],
            "kind": t["kind"],
            "category": t["cname"],
            "amount": t["amount"],
            "description": t["description"],
        })
    return pd.DataFrame(rows, columns=["date", "month", "kind", "category", "amount", "description"])


def months1(uid):
    # every month that has data, newest first (always has this month)
    df = makedf(uid)
    months = set(df["month"])
    months.add(datetime.date.today().strftime("%Y-%m"))
    return sorted(months, reverse=True)


def summ(uid, month):
    df = makedf(uid)
    df = df[df["month"] == month]
    income = df.loc[df["kind"] == "Income", "amount"].sum()
    expenses = df.loc[df["kind"] == "Expense", "amount"].sum()
    return {"income": float(income), "expenses": float(expenses),
            "balance": float(income - expenses), "count": len(df)}


def spending(uid, month):
    df = makedf(uid)
    df = df[(df["month"] == month) & (df["kind"] == "Expense")]
    tot = df.groupby("category")["amount"].sum().sort_values(ascending=False)
    result = []
    for name, total in tot.items():
        result.append((str(name), float(total)))
    return result


def trend(uid, n=6):
    # (month, income, expenses) for the last few months, oldest first
    df = makedf(uid)
    if df.empty:
        return []
    tot = df.groupby(["month", "kind"])["amount"].sum().unstack(fill_value=0)
    tot = tot.reindex(columns=["Income", "Expense"], fill_value=0)
    tot = tot.sort_index().tail(n)
    result = []
    for month, row in tot.iterrows():
        result.append((str(month), float(row["Income"]), float(row["Expense"])))
    return result


def status1(uid, month):
    spent = dict(spending(uid, month))
    rows = []
    for c in database.getallc():
        limit = c["cap"]
        if limit > 0:
            s = spent.get(c["name"], 0.0)
            pct = s / limit * 100
            if s > limit:
                status = "Over"
            elif pct >= 80:
                status = "Near limit"
            else:
                status = "OK"
            rows.append({"category": c["name"], "limit": limit, "spent": s,
                         "percent": pct, "status": status})
    rows.sort(key=lambda r: r["percent"], reverse=True)
    return rows


def safe(text):
    # stops excel from running stuff like =SUM() that someone typed in
    if text.startswith(("=", "+", "-", "@", "\t", "\r")):
        return "'" + text
    return text


def export(uid, path):
    df = makedf(uid)[["date", "kind", "category", "amount", "description"]].copy()
    df["category"] = df["category"].map(safe)
    df["description"] = df["description"].map(safe)
    df.to_csv(path, index=False)
    return len(df)


# charts

def empty(ax, title, message):
    ax.set_title(title)
    ax.text(0.5, 0.5, message, ha="center", va="center", transform=ax.transAxes)
    ax.set_axis_off()


def chart1(ax, spending, limits):
    ax.clear()
    if len(spending) == 0:
        empty(ax, "Spending by category", "No expenses this month")
        return
    names = []
    amounts = []
    colors = []
    for name, amount in spending:
        names.append(name)
        amounts.append(amount)
        # red if over the limit
        if 0 < limits.get(name, 0) < amount:
            colors.append("#E45756")
        else:
            colors.append("#4C78A8")
    ax.barh(names, amounts, color=colors)
    ax.invert_yaxis()
    haslimit = False
    for i in range(len(names)):
        limit = limits.get(names[i], 0)
        if limit > 0:
            haslimit = True
            ax.vlines(limit, i - 0.4, i + 0.4, colors="black", linestyles="dashed")
    ax.set_title("Spending by category")
    if haslimit:
        ax.set_xlabel("Amount ($); dashed line = monthly limit")
    else:
        ax.set_xlabel("Amount ($)")


def chart2(ax, trend):
    ax.clear()
    if len(trend) == 0:
        empty(ax, "Income vs. expenses", "No transactions yet")
        return
    x = list(range(len(trend)))
    incomes = []
    expenses = []
    labels = []
    for row in trend:
        labels.append(row[0])
        incomes.append(row[1])
        expenses.append(row[2])
    ax.bar([i - 0.2 for i in x], incomes, 0.4, label="Income", color="#54A24B")
    ax.bar([i + 0.2 for i in x], expenses, 0.4, label="Expenses", color="#F58518")
    ax.set_xticks(x)
    ax.set_xticklabels(labels, rotation=30, ha="right")
    ax.set_title("Income vs. expenses")
    ax.set_ylabel("Amount ($)")
    ax.legend()


# window

class Reports(tk.Toplevel):

    def __init__(self, parent, user):
        super().__init__(parent)
        self.title("SpendWise - Reports")
        self.user = user
        self.month = tk.StringVar()
        self.income = tk.StringVar()
        self.expenses = tk.StringVar()
        self.balance = tk.StringVar()

        frame = ttk.Frame(self, padding=12)
        frame.pack(fill="both", expand=True)

        top = ttk.Frame(frame)
        top.pack(fill="x")
        ttk.Label(top, text="Month:").pack(side="left")
        self.mbox = ttk.Combobox(top, textvariable=self.month, state="readonly", width=10)
        self.mbox.pack(side="left", padx=(6, 20))
        self.mbox.bind("<<ComboboxSelected>>", lambda e: self.refresh())
        bold = ("TkDefaultFont", 10, "bold")
        ttk.Label(top, text="Income:").pack(side="left")
        ttk.Label(top, textvariable=self.income, font=bold).pack(side="left", padx=(4, 18))
        ttk.Label(top, text="Expenses:").pack(side="left")
        ttk.Label(top, textvariable=self.expenses, font=bold).pack(side="left", padx=(4, 18))
        ttk.Label(top, text="Balance:").pack(side="left")
        ttk.Label(top, textvariable=self.balance, font=bold).pack(side="left", padx=(4, 18))

        charts = ttk.Frame(frame)
        charts.pack(fill="both", expand=True, pady=10)
        self.fig1 = Figure(figsize=(4.6, 3.3), tight_layout=True)
        self.fig2 = Figure(figsize=(4.6, 3.3), tight_layout=True)
        self.ax1 = self.fig1.add_subplot(111)
        self.ax2 = self.fig2.add_subplot(111)
        self.canvas1 = FigureCanvasTkAgg(self.fig1, master=charts)
        self.canvas2 = FigureCanvasTkAgg(self.fig2, master=charts)
        self.canvas1.get_tk_widget().pack(side="left", fill="both", expand=True)
        self.canvas2.get_tk_widget().pack(side="left", fill="both", expand=True)

        box = ttk.LabelFrame(frame, text="Budget status", padding=8)
        box.pack(fill="x")
        self.table = ttk.Treeview(box, columns=("category", "limit", "spent", "used", "status"),
                                        show="headings", height=5)
        self.table.heading("category", text="Category")
        self.table.heading("limit", text="Monthly limit")
        self.table.heading("spent", text="Spent")
        self.table.heading("used", text="Used")
        self.table.heading("status", text="Status")
        self.table.column("category", width=160, anchor="w")
        self.table.column("limit", width=110, anchor="w")
        self.table.column("spent", width=110, anchor="w")
        self.table.column("used", width=80, anchor="w")
        self.table.column("status", width=100, anchor="w")
        self.table.tag_configure("Over", foreground="#b00020")
        self.table.tag_configure("Near limit", foreground="#9a6700")
        self.table.pack(fill="x")

        buttons = ttk.Frame(frame)
        buttons.pack(fill="x", pady=(8, 0))
        ttk.Button(buttons, text="Refresh", command=self.reload).pack(side="left")
        ttk.Button(buttons, text="Close", command=self.destroy).pack(side="right")

        self.reload()

    def reload(self):
        months = months1(self.user["id"])
        self.mbox.configure(values=months)
        if self.month.get() not in months:
            self.month.set(months[0])
        self.refresh()

    def refresh(self):
        month = self.month.get()
        uid = self.user["id"]
        s = summ(uid, month)
        self.income.set("$" + format(s["income"], ",.2f"))
        self.expenses.set("$" + format(s["expenses"], ",.2f"))
        self.balance.set("$" + format(s["balance"], ",.2f"))

        budget = status1(uid, month)
        limits = {}
        for row in budget:
            limits[row["category"]] = row["limit"]
        chart1(self.ax1, spending(uid, month), limits)
        chart2(self.ax2, trend(uid))
        self.canvas1.draw_idle()
        self.canvas2.draw_idle()

        self.table.delete(*self.table.get_children())
        for row in budget:
            self.table.insert("", "end", tags=(row["status"],), values=(
                row["category"],
                "$" + format(row["limit"], ",.2f"),
                "$" + format(row["spent"], ",.2f"),
                format(row["percent"], ".0f") + "%",
                row["status"],
            ))
