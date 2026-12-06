# tests for the database and reports
# run with: python -m unittest testdata.py

import unittest
import os
import tempfile
import datetime
import database
import demo
import reports


def fresh():
    # new empty database in memory for every test so they dont mess each other up
    database.connect(":memory:")


def foodid():
    for c in database.getallc():
        if c["name"] == "Food":
            return c["id"]


class TestUsers(unittest.TestCase):

    def setUp(self):
        fresh()

    def test_first_user_is_admin(self):
        u = database.newuser("brian", "secret1")
        self.assertEqual(u["role"], "admin")
        u2 = database.newuser("sam", "secret2")
        self.assertEqual(u2["role"], "user")

    def test_bad_usernames_and_passwords(self):
        with self.assertRaises(database.Problem):
            database.newuser("ab", "secret1")
        with self.assertRaises(database.Problem):
            database.newuser("x" * 31, "secret1")
        with self.assertRaises(database.Problem):
            database.newuser("brian", "123")

    def test_username_taken(self):
        database.newuser("brian", "secret1")
        with self.assertRaises(database.Problem):
            database.newuser("BRIAN", "secret1")

    def test_login(self):
        database.newuser("brian", "secret1")
        u = database.login("  brian ", "secret1")
        self.assertEqual(u["username"], "brian")
        with self.assertRaises(database.Problem):
            database.login("brian", "wrong")
        with self.assertRaises(database.Problem):
            database.login("nobody", "secret1")

    def test_password_is_not_saved_plain(self):
        u = database.newuser("brian", "secret1")
        self.assertNotIn("secret1", u["pw"])
        self.assertTrue(database.checkpw("secret1", u["pw"]))
        self.assertFalse(database.checkpw("secret1", "garbage"))
        self.assertFalse(database.checkpw("secret1", "zz$zz"))


class TestCategories(unittest.TestCase):

    def setUp(self):
        fresh()

    def test_starter_categories(self):
        self.assertEqual(len(database.getallc()), 8)

    def test_add_edit_delete(self):
        database.addc("Pets", "50")
        pets = database.getallc("pet")[0]
        self.assertEqual(pets["cap"], 50)
        database.editc(pets["id"], "Dog stuff", " 12.345 ")
        self.assertEqual(database.getc(pets["id"])["cap"], 12.35)
        database.delc(pets["id"])
        with self.assertRaises(database.Problem):
            database.getc(pets["id"])

    def test_bad_categories(self):
        bad = [("", "0"), ("x" * 31, "0"), ("Pets", "abc"), ("Pets", "-1"), ("Pets", "inf")]
        for name, cap in bad:
            with self.assertRaises(database.Problem):
                database.addc(name, cap)
        with self.assertRaises(database.Problem):
            database.addc("food", "0")  # already exists
        with self.assertRaises(database.Problem):
            database.editc(foodid(), "Housing", "0")
        with self.assertRaises(database.Problem):
            database.editc(999, "Whatever", "0")
        with self.assertRaises(database.Problem):
            database.delc(999)

    def test_cant_delete_category_with_stuff_in_it(self):
        u = database.newuser("brian", "secret1")
        database.addt(u["id"], "2026-01-01", "5", "Expense", foodid())
        with self.assertRaises(database.Problem):
            database.delc(foodid())


class TestTransactions(unittest.TestCase):

    def setUp(self):
        fresh()
        self.u = database.newuser("brian", "secret1")
        self.u2 = database.newuser("sam", "secret2")

    def test_add_and_search(self):
        t = database.addt(self.u["id"], "2026-01-05", "10.556", "Expense", foodid(), "  pizza  ")
        self.assertEqual(t["amount"], 10.56)
        self.assertEqual(t["description"], "pizza")
        self.assertEqual(len(database.getallt(self.u["id"])), 1)
        self.assertEqual(len(database.getallt(self.u["id"], "pizza")), 1)
        self.assertEqual(len(database.getallt(self.u["id"], "nothing")), 0)
        # other people cant see it
        self.assertEqual(len(database.getallt(self.u2["id"])), 0)

    def test_bad_transactions(self):
        f = foodid()
        bad = [
            ("2026-13-01", "5", "Expense", f, ""),
            ("2026-01-01", "abc", "Expense", f, ""),
            ("2026-01-01", "0", "Expense", f, ""),
            ("2026-01-01", "nan", "Expense", f, ""),
            ("2026-01-01", "5", "Other", f, ""),
            ("2026-01-01", "5", "Expense", None, ""),
            ("2026-01-01", "5", "Expense", f, "x" * 101),
            ("2026-01-01", "5", "Expense", 999, ""),
        ]
        for thing1 in bad:
            with self.assertRaises(database.Problem):
                database.addt(self.u["id"], *thing1)

    def test_edit_and_delete(self):
        t = database.addt(self.u["id"], "2026-01-05", "10", "Expense", foodid())
        t2 = database.editt(t["id"], self.u["id"], "2026-01-06", "20", "Income", foodid(), "x")
        self.assertEqual(t2["amount"], 20)
        self.assertEqual(t2["kind"], "Income")
        # sam cant edit or delete brians stuff
        with self.assertRaises(database.Problem):
            database.editt(t["id"], self.u2["id"], "2026-01-06", "20", "Income", foodid())
        with self.assertRaises(database.Problem):
            database.delt(t["id"], self.u2["id"])
        database.delt(t["id"], self.u["id"])
        self.assertEqual(len(database.getallt(self.u["id"])), 0)

    def test_budget_warning(self):
        database.editc(foodid(), "Food", "100")
        t = database.addt(self.u["id"], "2026-01-05", "60", "Expense", foodid())
        self.assertIsNone(database.warning(t))
        t = database.addt(self.u["id"], "2026-01-06", "60", "Expense", foodid())
        self.assertIn("over the $100.00 limit", database.warning(t))
        # income never warns
        t = database.addt(self.u["id"], "2026-01-06", "500", "Income", foodid())
        self.assertIsNone(database.warning(t))
        # no limit means no warning
        house = database.getallc("Housing")[0]["id"]
        t = database.addt(self.u["id"], "2026-01-06", "5000", "Expense", house)
        self.assertIsNone(database.warning(t))


class TestReports(unittest.TestCase):

    def setUp(self):
        fresh()
        self.today = datetime.date(2026, 11, 30)
        demo.makedemo(self.today)
        self.uid = database.login("demo", "demo123")["id"]

    def test_demo_only_runs_once(self):
        self.assertFalse(demo.makedemo(self.today))

    def test_months(self):
        m = reports.months1(self.uid)
        self.assertIn("2026-11", m)
        self.assertIn("2026-09", m)
        self.assertEqual(m, sorted(m, reverse=True))

    def test_summary(self):
        s = reports.summ(self.uid, "2026-11")
        self.assertEqual(s["income"], 2400)
        self.assertAlmostEqual(s["expenses"], 1490.09)
        self.assertAlmostEqual(s["balance"], 909.91)
        s = reports.summ(self.uid, "1999-01")
        self.assertEqual(s["count"], 0)

    def test_spending_and_budget(self):
        spent = reports.spending(self.uid, "2026-11")
        self.assertEqual(spent[0][0], "Housing")
        rows = reports.status1(self.uid, "2026-11")
        statuses = {}
        for r in rows:
            statuses[r["category"]] = r["status"]
        self.assertEqual(statuses["Food"], "Over")
        self.assertEqual(statuses["Transport"], "OK")
        database.editc(database.getallc("Transport")[0]["id"], "Transport", "50")
        rows = reports.status1(self.uid, "2026-11")
        for r in rows:
            if r["category"] == "Transport":
                self.assertEqual(r["status"], "Near limit")

    def test_trend(self):
        t = reports.trend(self.uid)
        self.assertEqual(len(t), 3)
        self.assertEqual(t[0][0], "2026-09")
        self.assertEqual(reports.trend(999), [])

    def test_export(self):
        database.addt(self.uid, "2026-11-30", "1", "Expense", foodid(), "=SUM(A1)")
        path = os.path.join(tempfile.mkdtemp(), "out.csv")
        count = reports.export(self.uid, path)
        self.assertEqual(count, 34)
        with open(path) as f:
            text = f.read()
        self.assertIn("'=SUM(A1)", text)

    def test_charts(self):
        import matplotlib
        matplotlib.use("Agg")
        from matplotlib.figure import Figure
        ax = Figure().add_subplot(111)
        reports.chart1(ax, reports.spending(self.uid, "2026-11"), {"Food": 200})
        self.assertEqual(ax.get_title(), "Spending by category")
        reports.chart1(ax, [], {})
        reports.chart2(ax, reports.trend(self.uid))
        self.assertEqual(ax.get_title(), "Income vs. expenses")
        reports.chart2(ax, [])


if __name__ == "__main__":
    unittest.main()
