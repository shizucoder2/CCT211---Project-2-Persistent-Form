# tests for the windows
# run with: python -m unittest testwindows.py
# these get skipped if tkinter or a screen isnt there

import unittest
import datetime
import database
import demo

try:
    import tkinter as tk
    root = tk.Tk()
    root.withdraw()
    hasscreen = True
except Exception:
    hasscreen = False


def fresh():
    # new empty database in memory for every test so they dont mess each other up
    database.connect(":memory:")


def foodid():
    for c in database.getallc():
        if c["name"] == "Food":
            return c["id"]


@unittest.skipUnless(hasscreen, "no screen for tkinter")
class TestWindows(unittest.TestCase):
    # these actually open the windows (they get closed right away)

    def setUp(self):
        fresh()
        demo.makedemo(datetime.date(2026, 11, 30))
        self.user = database.login("demo", "demo123")

    def test_login_window(self):
        from login import Login
        results = []
        w = Login(root, results.append, lambda: None)
        w.username.set("demo")
        w.password.set("wrong")
        w.go()
        self.assertEqual(w.error.get(), "Incorrect username or password.")
        w.makeacc({"username": "sam", "password": "secret2"})
        self.assertIn("Account created", w.info.get())
        w.password.set("secret2")
        w.go()
        self.assertEqual(results[0]["username"], "sam")

    def test_popup(self):
        from popup import Popup
        saved = []

        def done(values):
            if values["amount"] == "bad":
                raise database.Problem("nope")
            saved.append(values)

        fields = [["amount", "Amount", None], ["kind", "Type", [("A", 1), ("B", 2)]],
                  ["password", "Password", None]]
        p = Popup(root, "Test", fields, {"amount": "bad", "kind": 2}, done)
        root.update()
        self.assertEqual(p.boxes["kind"].get(), "B")
        p.save()
        self.assertEqual(p.error.get(), "nope")
        p.boxes["amount"].set("5")
        p.save()
        self.assertEqual(saved[0], {"amount": "5", "kind": 2, "password": ""})

    def test_main_window(self):
        from mainwindow import Main
        import mainwindow
        w = Main(root, self.user, lambda: None, lambda: None)
        root.update()
        rows = w.tab1.table.get_children()
        self.assertEqual(len(rows), 33)
        w.tab1.search.set("pharmacy")
        self.assertEqual(len(w.tab1.table.get_children()), 3)
        w.tab1.search.set("")
        mainwindow.sortit(w.tab1.table, "amount", w.tab1.flip)
        first = w.tab1.table.set(w.tab1.table.get_children()[0], "amount")
        self.assertEqual(first, "-$950.00")
        self.assertEqual(len(w.tab2.table.get_children()), 8)
        self.assertEqual(mainwindow.sk("$1,200.50"), (0, 1200.5, ""))
        self.assertEqual(mainwindow.sk("Food"), (1, 0.0, "food"))

        # add, edit and delete through the tab (skipping the popups)
        w.tab1.save1({"date": "2026-11-30", "amount": "5", "kind": "Income",
                      "cid": foodid(), "description": "found it"})
        self.assertEqual(len(w.tab1.table.get_children()), 34)
        newid = int(w.tab1.table.get_children()[0])
        w.tab1.save2(newid, {"date": "2026-11-30", "amount": "6", "kind": "Income",
                             "cid": foodid(), "description": "found more"})
        self.assertEqual(database.gett(newid, self.user["id"])["amount"], 6)
        w.tab2.save1({"name": "Pets", "cap": "10"})
        self.assertEqual(len(w.tab2.table.get_children()), 9)
        w.tab2.search.set("pet")
        pets = int(w.tab2.table.get_children()[0])
        w.tab2.save2(pets, {"name": "Pets", "cap": "0"})
        self.assertEqual(w.tab2.table.set(str(pets), "limit"), "None")
        self.assertEqual(len(w.tab1.fields()), 5)
        w.cur().refresh()
        w.destroy()

    def test_regular_user_cant_edit_categories(self):
        from mainwindow import Main
        sam = database.newuser("sam", "secret2")
        w = Main(root, sam, lambda: None, lambda: None)
        root.update()
        self.assertFalse(w.tab2.admin)
        w.tab2.add()
        w.tab2.edit()
        w.tab2.delete()
        w.destroy()

    def test_reports_window(self):
        from reports import Reports
        r = Reports(root, self.user)
        root.update()
        self.assertEqual(r.income.get(), "$2,400.00")
        self.assertEqual(len(r.table.get_children()), 3)
        r.month.set("2026-10")
        r.refresh()
        r.reload()
        r.destroy()


if __name__ == "__main__":
    unittest.main()
