# fills a separate database with fake data so we can show the app off
# sign in with demo / demo123

import datetime
import database

# day of month, type, category, amount, description
list1 = [
    (1, "Income", "Salary", 2400.00, "Monthly pay"),
    (2, "Expense", "Housing", 950.00, "Rent"),
    (4, "Expense", "Food", 62.40, "Groceries"),
    (6, "Expense", "Transport", 45.00, "Transit pass"),
    (9, "Expense", "Entertainment", 28.50, "Movie night"),
    (12, "Expense", "Food", 54.15, "Groceries"),
    (15, "Expense", "Education", 120.00, "Textbooks"),
    (18, "Expense", "Food", 71.80, "Dinner with friends"),
    (21, "Expense", "Health", 35.00, "Pharmacy"),
    (24, "Expense", "Entertainment", 64.99, "Concert tickets"),
    (27, "Expense", "Food", 58.25, "Groceries"),
]

limits = {"Food": 200.0, "Entertainment": 80.0, "Transport": 60.0}


def makedemo(today=None):
    # dont do anything if there are already accounts
    if database.numusers() > 0:
        return False
    if today is None:
        today = datetime.date.today()

    user = database.newuser("demo", "demo123")

    ids = {}
    for c in database.getallc():
        ids[c["name"]] = c["id"]

    for name in limits:
        database.editc(ids[name], name, limits[name])

    # 3 months of data
    for b in range(3):
        year = today.year
        month = today.month - b
        while month < 1:
            month = month + 12
            year = year - 1
        for thing1 in list1:
            date = datetime.date(year, month, thing1[0])
            if date > today:
                continue
            database.addt(user["id"], date.isoformat(), thing1[3], thing1[1],
                                    ids[thing1[2]], thing1[4])
    return True
