"""Tkinter user interface: sidebar navigation, dashboard and student manager."""
import tkinter as tk
from tkinter import messagebox, ttk

from config import DEPARTMENTS
from database import DatabaseError
from validators import LABELS, validate_student

BG, SIDEBAR, ACCENT, TEXT = "#f4f6fb", "#1f2a44", "#3b82f6", "#1f2937"
FONT = ("Segoe UI", 10)


def show_error(msg):
    messagebox.showerror("Error", msg)


class DashboardFrame(tk.Frame):
    def __init__(self, parent, db):
        super().__init__(parent, bg=BG)
        self.db = db
        tk.Label(self, text="Dashboard", font=("Segoe UI", 20, "bold"),
                 bg=BG, fg=TEXT).pack(anchor="w", padx=25, pady=(20, 10))
        self.cards = tk.Frame(self, bg=BG)
        self.cards.pack(fill="x", padx=20)
        self.charts = tk.Frame(self, bg=BG)
        self.charts.pack(fill="both", expand=True, padx=20, pady=15)

    def _card(self, title, value, color):
        card = tk.Frame(self.cards, bg=color, padx=25, pady=15)
        card.pack(side="left", padx=5, fill="x", expand=True)
        tk.Label(card, text=str(value), font=("Segoe UI", 26, "bold"),
                 bg=color, fg="white").pack(anchor="w")
        tk.Label(card, text=title, font=FONT, bg=color, fg="white").pack(anchor="w")

    def _bar_chart(self, parent, title, rows, key):
        box = tk.LabelFrame(parent, text=f" {title} ", bg="white", font=("Segoe UI", 11, "bold"),
                            fg=TEXT, padx=15, pady=10)
        box.pack(side="left", fill="both", expand=True, padx=5)
        if not rows:
            tk.Label(box, text="No data yet", bg="white", fg="gray").pack(pady=20)
            return
        top = max(r["count"] for r in rows)
        for r in rows:
            line = tk.Frame(box, bg="white")
            line.pack(fill="x", pady=3)
            tk.Label(line, text=str(r[key] if key == "department" else f"Year {r[key]}"),
                     width=22, anchor="w", bg="white", font=FONT).pack(side="left")
            canvas = tk.Canvas(line, height=18, bg="white", highlightthickness=0)
            canvas.pack(side="left", fill="x", expand=True)
            canvas.bind("<Configure>", lambda e, c=canvas, n=r["count"]:
                        (c.delete("all"), c.create_rectangle(0, 2, max(4, (e.width - 35) * n / top), 16,
                                                             fill=ACCENT, width=0),
                         c.create_text(max(4, (e.width - 35) * n / top) + 6, 9, text=str(n),
                                       anchor="w", font=FONT)))

    def refresh(self):
        try:
            stats = self.db.get_stats()
        except DatabaseError as e:
            return show_error(str(e))
        for frame in (self.cards, self.charts):
            for w in frame.winfo_children():
                w.destroy()
        self._card("Total Students", stats["total"], "#3b82f6")
        self._card("Departments", stats["departments"], "#10b981")
        self._card("Average Age", stats["avg_age"], "#f59e0b")
        self._bar_chart(self.charts, "Students by Department", stats["by_department"], "department")
        self._bar_chart(self.charts, "Students by Year", stats["by_year"], "year")


class StudentsFrame(tk.Frame):
    COLUMNS = [("student_id", "Student ID", 90), ("name", "Name", 160), ("email", "Email", 200),
               ("phone", "Phone", 110), ("department", "Department", 160),
               ("year", "Year", 50), ("date_of_birth", "Date of Birth", 100)]

    def __init__(self, parent, db, on_change):
        super().__init__(parent, bg=BG)
        self.db, self.on_change = db, on_change
        self.vars = {k: tk.StringVar() for k in LABELS}
        self._build_form()
        self._build_toolbar()
        self._build_table()

    def _build_form(self):
        tk.Label(self, text="Manage Students", font=("Segoe UI", 20, "bold"),
                 bg=BG, fg=TEXT).pack(anchor="w", padx=25, pady=(20, 8))
        form = tk.Frame(self, bg="white", padx=15, pady=10)
        form.pack(fill="x", padx=25)
        self.entries = {}
        for i, key in enumerate(LABELS):
            row, col = (i // 4) * 2, i % 4
            form.columnconfigure(col, weight=1)
            tk.Label(form, text=LABELS[key] + (" (YYYY-MM-DD)" if key == "date_of_birth" else ""),
                     bg="white", font=FONT, anchor="w").grid(row=row, column=col, sticky="w", padx=6)
            if key == "department":
                w = ttk.Combobox(form, textvariable=self.vars[key], values=DEPARTMENTS)
            elif key == "year":
                w = ttk.Combobox(form, textvariable=self.vars[key], values=["1", "2", "3", "4"],
                                 state="readonly")
            else:
                w = ttk.Entry(form, textvariable=self.vars[key])
            w.grid(row=row + 1, column=col, sticky="ew", padx=6, pady=(0, 8))
            self.entries[key] = w

        buttons = tk.Frame(form, bg="white")
        buttons.grid(row=4, column=0, columnspan=4, sticky="w", pady=(4, 0))
        for text, cmd, style in [("Add Student", self.add, "Accent.TButton"),
                                 ("Update", self.update, "Accent.TButton"),
                                 ("Delete", self.delete, "Danger.TButton"),
                                 ("Clear", self.clear, "TButton")]:
            ttk.Button(buttons, text=text, command=cmd, style=style).pack(side="left", padx=6)

    def _build_toolbar(self):
        bar = tk.Frame(self, bg=BG)
        bar.pack(fill="x", padx=25, pady=(12, 4))
        tk.Label(bar, text="Search (ID or name):", bg=BG, font=FONT).pack(side="left")
        self.search_var = tk.StringVar()
        entry = ttk.Entry(bar, textvariable=self.search_var, width=30)
        entry.pack(side="left", padx=8)
        entry.bind("<Return>", lambda e: self.search())
        ttk.Button(bar, text="Search", command=self.search).pack(side="left", padx=3)
        ttk.Button(bar, text="Show All", command=self.show_all).pack(side="left", padx=3)
        self.count_label = tk.Label(bar, text="", bg=BG, font=FONT, fg="gray")
        self.count_label.pack(side="right")

    def _build_table(self):
        wrap = tk.Frame(self, bg=BG)
        wrap.pack(fill="both", expand=True, padx=25, pady=(0, 20))
        self.tree = ttk.Treeview(wrap, columns=[c[0] for c in self.COLUMNS],
                                 show="headings", selectmode="browse")
        for key, title, width in self.COLUMNS:
            self.tree.heading(key, text=title)
            self.tree.column(key, width=width, anchor="w")
        scroll = ttk.Scrollbar(wrap, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll.set)
        self.tree.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")
        self.tree.tag_configure("odd", background="#eef2ff")
        self.tree.bind("<<TreeviewSelect>>", self._on_select)

    # ----- helpers -----
    def _form_data(self):
        return validate_student({k: v.get() for k, v in self.vars.items()})

    def _load(self, rows):
        self.tree.delete(*self.tree.get_children())
        for i, r in enumerate(rows):
            self.tree.insert("", "end", iid=r["student_id"], tags=("odd",) if i % 2 else (),
                             values=[str(r[c[0]]) for c in self.COLUMNS])
        self.count_label.config(text=f"{len(rows)} student(s)")

    def _on_select(self, _event):
        sel = self.tree.selection()
        if not sel:
            return
        for key, value in zip(self.vars, self.tree.item(sel[0], "values")):
            self.vars[key].set(value)
        self.entries["student_id"].config(state="readonly")  # primary key is not editable

    # ----- actions -----
    def show_all(self):
        self.search_var.set("")
        try:
            self._load(self.db.get_all())
        except DatabaseError as e:
            show_error(str(e))

    def search(self):
        term = self.search_var.get().strip()
        if not term:
            return self.show_all()
        try:
            rows = self.db.search(term)
        except DatabaseError as e:
            return show_error(str(e))
        self._load(rows)
        if not rows:
            messagebox.showinfo("Search", f"No students found for '{term}'.")

    def clear(self):
        for v in self.vars.values():
            v.set("")
        self.entries["student_id"].config(state="normal")
        self.tree.selection_remove(self.tree.selection())

    def _after_change(self, message):
        messagebox.showinfo("Success", message)
        self.clear()
        self.show_all()
        self.on_change()

    def add(self):
        if str(self.entries["student_id"].cget("state")) == "readonly":
            return show_error("A record is selected. Click 'Clear' before adding a new student.")
        data, errors = self._form_data()
        if errors:
            return show_error("\n".join(errors))
        try:
            self.db.add_student(data)
        except DatabaseError as e:
            return show_error(str(e))
        self._after_change("Student added successfully.")

    def update(self):
        if not self.tree.selection():
            return show_error("Select a student from the table to update.")
        data, errors = self._form_data()
        if errors:
            return show_error("\n".join(errors))
        try:
            found = self.db.update_student(data)
        except DatabaseError as e:
            return show_error(str(e))
        if found:
            self._after_change("Student updated successfully.")
        else:
            show_error("Student no longer exists. Table refreshed.")
            self.show_all()

    def delete(self):
        sel = self.tree.selection()
        if not sel:
            return show_error("Select a student from the table to delete.")
        name = self.vars["name"].get()
        if not messagebox.askyesno("Confirm Delete",
                                   f"Delete student '{name}' ({sel[0]})?\nThis cannot be undone."):
            return
        try:
            self.db.delete_student(sel[0])
        except DatabaseError as e:
            return show_error(str(e))
        self._after_change("Student deleted successfully.")


class App(tk.Tk):
    def __init__(self, db):
        super().__init__()
        self.title("Student Management System")
        self.geometry("1180x720")
        self.minsize(1000, 640)
        self.configure(bg=BG)
        self._style()

        side = tk.Frame(self, bg=SIDEBAR, width=200)
        side.pack(side="left", fill="y")
        side.pack_propagate(False)
        tk.Label(side, text="🎓 Student\nManagement", bg=SIDEBAR, fg="white",
                 font=("Segoe UI", 15, "bold"), pady=25).pack()

        content = tk.Frame(self, bg=BG)
        content.pack(side="right", fill="both", expand=True)
        content.grid_rowconfigure(0, weight=1)
        content.grid_columnconfigure(0, weight=1)

        self.dashboard = DashboardFrame(content, db)
        self.students = StudentsFrame(content, db, on_change=self.dashboard.refresh)
        self.pages = {"Dashboard": self.dashboard, "Students": self.students}
        for page in self.pages.values():
            page.grid(row=0, column=0, sticky="nsew")

        for name in self.pages:
            tk.Button(side, text=f"  {name}", anchor="w", bg=SIDEBAR, fg="white", bd=0,
                      activebackground=ACCENT, activeforeground="white", font=("Segoe UI", 12),
                      padx=15, pady=10, cursor="hand2",
                      command=lambda n=name: self.show(n)).pack(fill="x")
        tk.Button(side, text="  Exit", anchor="w", bg=SIDEBAR, fg="#fca5a5", bd=0,
                  activebackground="#ef4444", activeforeground="white", font=("Segoe UI", 12),
                  padx=15, pady=10, cursor="hand2", command=self.destroy).pack(side="bottom", fill="x", pady=15)
        self.show("Dashboard")
        self.students.show_all()

    def _style(self):
        s = ttk.Style(self)
        s.theme_use("clam")
        s.configure("Treeview", rowheight=28, font=FONT, background="white", fieldbackground="white")
        s.configure("Treeview.Heading", font=("Segoe UI", 10, "bold"), background=SIDEBAR,
                    foreground="white", relief="flat")
        s.map("Treeview", background=[("selected", ACCENT)])
        s.configure("TButton", font=FONT, padding=6)
        s.configure("Accent.TButton", background=ACCENT, foreground="white")
        s.map("Accent.TButton", background=[("active", "#2563eb")])
        s.configure("Danger.TButton", background="#ef4444", foreground="white")
        s.map("Danger.TButton", background=[("active", "#dc2626")])

    def show(self, name):
        self.pages[name].tkraise()
        if name == "Dashboard":
            self.dashboard.refresh()
