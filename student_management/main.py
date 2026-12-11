"""Entry point: python main.py"""
import tkinter as tk
from tkinter import messagebox

from database import DatabaseError, StudentDB
from gui import App


def main():
    db = StudentDB()
    try:
        db.initialize()  # creates database + table on first run
    except DatabaseError as err:
        root = tk.Tk()
        root.withdraw()
        messagebox.showerror("Database Connection Error",
                             f"{err}\n\nSet DB_USER / DB_PASSWORD (see README) and retry.")
        return
    App(db).mainloop()


if __name__ == "__main__":
    main()
