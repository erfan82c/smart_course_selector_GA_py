import tkinter as tk
from tkinter import ttk

from course_selector import db
from course_selector.config import classify_status
from course_selector.loaders import load_profile, max_units_for
from course_selector.ui_theme import P, panel, page_header

STATUS_FA = {"Excellent": "ممتاز", "Normal": "عادی", "Probation": "مشروط"}


class HomeFrame(ttk.Frame):
    def __init__(self, parent, session):
        super().__init__(parent)
        self.session = session
        page_header(self, f"خوش آمدید، {session.display_name} 👋",
                    "نقش: " + ("مدیر سیستم" if session.is_admin else "دانشجو"))
        self.grid_holder = ttk.Frame(self)
        self.grid_holder.pack(fill="x")
        self.info = ttk.Label(self, text="", style="Muted.TLabel", justify="right")
        self.info.pack(anchor="e", pady=(14, 0))
        self.on_show()

    def _cards(self, items):
        for w in self.grid_holder.winfo_children():
            w.destroy()
        cols = 3
        for c in range(cols):
            self.grid_holder.columnconfigure(c, weight=1, uniform="h")
        for i, (title, value) in enumerate(items):
            card, body = panel(self.grid_holder)
            card.grid(row=i // cols, column=cols - 1 - (i % cols), sticky="nsew", padx=6, pady=6)
            ttk.Label(body, text=str(value), style="Value.TLabel").pack(anchor="e")
            ttk.Label(body, text=title, style="Body.TLabel").pack(anchor="e", pady=(4, 0))

    def on_show(self):
        sem = db.current_semester()
        if self.session.is_admin:
            def count(sql, params=()):
                return db.query_one(sql, params)[0]
            items = [
                ("تعداد دانشجویان", count("SELECT COUNT(*) FROM students")),
                ("تعداد اساتید", count("SELECT COUNT(*) FROM instructors")),
                ("تعداد دروس تعریف‌شده", count("SELECT COUNT(*) FROM courses")),
                ("کلاس‌های ارائه‌شده نیمسال جاری",
                 count("SELECT COUNT(*) FROM offerings WHERE semester_id=?", (sem["id"] if sem else 0,))),
                ("ثبت‌نام‌های نیمسال جاری",
                 count("SELECT COUNT(*) FROM registrations rg JOIN offerings o ON o.id = rg.offering_id "
                       "WHERE o.semester_id=?", (sem["id"] if sem else 0,))),
                ("ارزیابی‌های ثبت‌شده اساتید", count("SELECT COUNT(*) FROM evaluations")),
            ]
            self._cards(items)
            self.info.configure(text=f"نیمسال جاری: {sem['title'] if sem else '—'}")
            return
        student = db.query_one("SELECT * FROM students WHERE id=?", (self.session.student_id,))
        profile, _ = load_profile(student)
        registered = db.query_one(
            "SELECT COALESCE(SUM(c.units), 0) FROM registrations rg JOIN offerings o ON o.id = rg.offering_id "
            "JOIN curriculum cu ON cu.id = o.curriculum_id JOIN courses c ON c.id = cu.course_id "
            "WHERE rg.student_id=? AND o.semester_id=?", (student["id"], sem["id"] if sem else 0))[0]
        evals = db.query_one("SELECT COUNT(*) FROM evaluations WHERE student_id=?", (student["id"],))[0]
        status = STATUS_FA[classify_status(profile.gpa_total)] if profile.semesters else "—"
        items = [
            ("معدل کل", f"{profile.gpa_total:.2f}" if profile.semesters else "—"),
            ("واحدهای گذرانده", f"{profile.passed_units_total:g}"),
            ("وضعیت تحصیلی", status),
            ("پیشرفت در چارت درسی", f"{profile.progress_percent:.1f}٪"),
            (f"واحدهای ثبت‌شده (سقف {max_units_for(profile)})", f"{registered}"),
            ("ارزیابی‌های ثبت‌شده توسط شما", evals),
        ]
        self._cards(items)
        allowed = "فعال" if student["registration_allowed"] else "غیرفعال (برای فعال‌سازی با مدیر تماس بگیرید)"
        reg = "باز" if sem and sem["registration_open"] else "بسته"
        self.info.configure(text=f"نیمسال جاری: {sem['title'] if sem else '—'}   |   ثبت‌نام: {reg}   |   "
                                 f"دسترسی انتخاب واحد: {allowed}")
