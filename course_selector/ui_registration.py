import tkinter as tk
from tkinter import ttk, messagebox

from course_selector import db, registration
from course_selector.db import DAYS
from course_selector.loaders import (
    load_offerings, load_registered_offerings, load_profile, max_units_for
)
from course_selector.models import minutes_to_time
from course_selector.ui_theme import (
    P, panel, make_tree, fill_tree, page_header, ComboMap
)

COLS = ("code", "name", "units", "group", "instructor", "day", "time", "exam", "free")
HEADS = {"code": "کد درس", "name": "نام درس", "units": "واحد", "group": "گروه", "instructor": "استاد",
         "day": "روز", "time": "ساعت کلاس", "exam": "زمان امتحان", "free": "ظرفیت آزاد"}
WIDTHS = {"code": 75, "name": 200, "units": 50, "group": 55, "instructor": 130, "day": 80,
          "time": 105, "exam": 140, "free": 90}


def to_row(o):
    return (o.code, o.name, o.units, o.group_no, o.instructor_name, DAYS[o.day],
            f"{minutes_to_time(o.start)} - {minutes_to_time(o.end)}",
            f"{o.exam_date} {minutes_to_time(o.exam_start)}", f"{o.free} از {o.capacity}")


class RegistrationFrame(ttk.Frame):
    def __init__(self, parent, session):
        super().__init__(parent)
        self.session = session
        self.student_id = session.student_id
        self.search_var = tk.StringVar()
        self.info_var = tk.StringVar()
        self.status_var = tk.StringVar()
        self.available = {}
        self.registered = {}

        page_header(self, "ثبت‌نام و انتخاب واحد 📝", "انتخاب کلاس‌های ارائه‌شده نیمسال و ثبت‌نام")
        self._build_top()
        self._build_available()
        self._build_registered()
        ttk.Label(self, textvariable=self.status_var, style="Status.TLabel").pack(anchor="e", pady=(6, 0))
        self.on_show()

    def _build_top(self):
        card, body = panel(self, "انتخاب دانشجو و نیمسال")
        card.pack(fill="x", pady=(0, 10))
        row = tk.Frame(body, bg=P.BG_PANEL)
        row.pack(fill="x")
        self.semester_combo = ComboMap(row, width=26)
        self.semester_combo.widget.pack(side="right")
        self.semester_combo.bind_change(self.reload)
        ttk.Label(row, text=":نیمسال", style="Body.TLabel").pack(side="right", padx=(0, 6))
        if self.session.is_admin:
            self.student_combo = ComboMap(row, width=36)
            self.student_combo.widget.pack(side="right", padx=(0, 18))
            self.student_combo.bind_change(self._on_student_change)
            ttk.Label(row, text=":دانشجو", style="Body.TLabel").pack(side="right", padx=(0, 6))
        else:
            self.student_combo = None
        ttk.Label(body, textvariable=self.info_var, style="Body.TLabel").pack(anchor="e", pady=(8, 0))

    def _build_available(self):
        card, body = panel(self, "کلاس‌های ارائه‌شده در چارت رشته 🏫")
        card.pack(fill="both", expand=True, pady=(0, 10))
        row = tk.Frame(body, bg=P.BG_PANEL)
        row.pack(fill="x", pady=(0, 6))
        ttk.Button(row, text="➕  ثبت‌نام درس انتخاب‌شده", style="Accent.TButton",
                   command=self.register_selected).pack(side="left")
        entry = ttk.Entry(row, textvariable=self.search_var, justify="right")
        entry.pack(side="right", fill="x", expand=True)
        entry.bind("<KeyRelease>", lambda e: self.render_available())
        ttk.Label(row, text=":جستجوی نام درس، کد یا استاد", style="Body.TLabel").pack(side="right", padx=(8, 8))
        frame, self.avail_tree = make_tree(body, COLS, HEADS, WIDTHS, height=7)
        frame.pack(fill="both", expand=True)
        self.avail_tree.bind("<Double-1>", lambda e: self.register_selected())

    def _build_registered(self):
        card, body = panel(self, "دروس ثبت‌نام‌شده شما ✅")
        card.pack(fill="both", expand=True)
        row = tk.Frame(body, bg=P.BG_PANEL)
        row.pack(fill="x", pady=(0, 6))
        ttk.Button(row, text="🗑  حذف درس انتخاب‌شده", style="Danger.TButton",
                   command=self.drop_selected).pack(side="right")
        frame, self.reg_tree = make_tree(body, COLS, HEADS, WIDTHS, height=5)
        frame.pack(fill="both", expand=True)

    def on_show(self):
        sems = db.query("SELECT id, title FROM semesters ORDER BY year DESC, term DESC")
        self.semester_combo.set_pairs([(r[0], r[1]) for r in sems])
        if self.semester_combo.value() is None:
            cur = db.current_semester()
            if cur:
                self.semester_combo.set_value(cur["id"])
        if self.student_combo is not None:
            rows = db.query("SELECT id, student_no || ' - ' || first_name || ' ' || last_name FROM students "
                            "ORDER BY student_no")
            self.student_combo.set_pairs([(r[0], r[1]) for r in rows])
            if self.student_id is None and rows:
                self.student_id = rows[0][0]
            self.student_combo.set_value(self.student_id)
        self.reload()

    def _on_student_change(self):
        self.student_id = self.student_combo.value()
        self.reload()

    def reload(self):
        semester_id = self.semester_combo.value()
        if self.student_id is None or semester_id is None:
            fill_tree(self.avail_tree, [])
            fill_tree(self.reg_tree, [])
            self.info_var.set("")
            return
        student = registration.student_by_id(self.student_id)
        registered = load_registered_offerings(self.student_id, semester_id)
        reg_ids = {o.id for o in registered}
        reg_codes = {o.code for o in registered}
        self.registered = {o.id: o for o in registered}
        offerings = load_offerings(semester_id, student["major_id"])
        profile, _ = load_profile(student)
        self.available = {o.id: o for o in offerings
                          if o.id not in reg_ids and o.code not in reg_codes and o.code not in profile.passed}
        self.render_available()
        fill_tree(self.reg_tree, [to_row(o) for o in registered], ids=[o.id for o in registered])
        sem = db.query_one("SELECT * FROM semesters WHERE id=?", (semester_id,))
        used = sum(o.units for o in registered)
        self.info_var.set(
            f"وضعیت ثبت‌نام نیمسال: {'باز' if sem['registration_open'] else 'بسته'}   |   "
            f"دسترسی دانشجو: {'فعال' if student['registration_allowed'] else 'غیرفعال'}   |   "
            f"واحد ثبت‌شده: {used} از {max_units_for(profile)}   |   معدل کل: {profile.gpa_total:.2f}")

    def render_available(self):
        text = self.search_var.get().strip()
        items = []
        for o in self.available.values():
            if text and text not in o.name and text not in o.code and text not in o.instructor_name:
                continue
            items.append(o)
        fill_tree(self.avail_tree, [to_row(o) for o in items], ids=[o.id for o in items])
        for o in items:
            if o.free <= 0:
                self.avail_tree.item(str(o.id), tags=("bad",))

    def register_selected(self):
        sel = self.avail_tree.selection()
        if not sel:
            messagebox.showinfo("توجه", "ابتدا یک کلاس را از فهرست بالا انتخاب کنید.", parent=self.winfo_toplevel())
            return
        try:
            warnings = registration.register(self.student_id, int(sel[0]),
                                             enforce_permissions=not self.session.is_admin)
        except ValueError as exc:
            messagebox.showwarning("عدم امکان ثبت‌نام", str(exc), parent=self.winfo_toplevel())
            return
        self.status_var.set("درس با موفقیت ثبت‌نام شد ✅")
        if warnings:
            messagebox.showinfo("توجه", "\n".join(warnings), parent=self.winfo_toplevel())
        self.reload()

    def drop_selected(self):
        sel = self.reg_tree.selection()
        if not sel:
            messagebox.showinfo("توجه", "ابتدا یک درس را از فهرست ثبت‌نام‌شده انتخاب کنید.",
                                parent=self.winfo_toplevel())
            return
        if not messagebox.askyesno("تأیید حذف", "این درس از ثبت‌نام شما حذف شود؟", parent=self.winfo_toplevel()):
            return
        try:
            registration.drop(self.student_id, int(sel[0]), enforce_permissions=not self.session.is_admin)
        except ValueError as exc:
            messagebox.showwarning("عدم امکان حذف", str(exc), parent=self.winfo_toplevel())
            return
        self.status_var.set("درس از ثبت‌نام حذف شد 🗑")
        self.reload()
