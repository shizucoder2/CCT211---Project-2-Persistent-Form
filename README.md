# SpendWise

This is our budget tracker app for CCT211 Project 2, made with Python and Tkinter. Basically you put in your income and expenses, sort them into categories, set a monthly limit if you want, and then you can see charts of where all your money went. It all gets saved in a SQLite database so nothing disappears when you close it.

## How to run it

You need Python 3.10 or newer (with Tkinter, which usually comes with it), plus pandas and matplotlib. Just do:

```
pip install -r requirements.txt
python main.py
```

If you want to try it with some fake data already in it, run `python main.py --demo` and log in with **demo** / **demo123**. The demo has its own database (`data/demo.db`) so it won't mess with your real one.

## What it can do

- Log in or make an account. Passwords get hashed so they're not just sitting there in plain text. Whoever makes the first account is the admin.
- You only see your own transactions, not anyone else's.
- Add, edit, delete and search your transactions. Click a column header to sort it, or double click a row to edit it.
- Categories can have a monthly limit (only the admin can change categories). If you go over the limit you get a warning.
- There's a reports window that shows your income, expenses and balance for a month, a chart of spending by category, an income vs expenses chart and a table showing how close you are to your limits.
- You can export your transactions to a CSV file.

## Files

| File | What it does |
| --- | --- |
| `main.py` | Starts the app and switches between the login and main window |
| `database.py` | All the SQLite stuff, checking what you type in, and password hashing |
| `login.py` | The login window |
| `mainwindow.py` | The main window with the menus, Transactions tab and Categories tab |
| `popup.py` | The popup form for adding/editing stuff |
| `reports.py` | The reports window, the pandas math and the matplotlib charts |
| `demo.py` | Fake data for `--demo` |
| `testdata.py` | Tests for the database and reports |
| `testwindows.py` | Tests for the windows |

You don't have to make the database yourself, it shows up in the `data` folder the first time you run the app.

## Tests

We have 25 tests. `testdata.py` checks the database and reports stuff, and `testwindows.py` actually opens the windows to check them (they close right away so don't worry).

```
python -m unittest
```

If you want to see how much of the code the tests actually run:

```
python -m coverage run --source=. --omit="test*.py" -m unittest
python -m coverage report
```

It's around 84% right now.
