import sqlite3
import tkinter as tk
from tkinter import ttk, messagebox

from course_selector import db
from course_selector.ui_theme import (
    P, panel, make_tree, fill_tree, field_label, page_header, ComboMap
)


def recalc_student_stats(conn, student_id):
    sems = conn.execute("SELECT id FROM transcript_semesters WHERE student_id=? ORDER BY number",
                        (student_id,)).fetchall()
    total_points = total_units = passed = 0.0
    for s in sems:
        rows = conn.execute("SELECT units, grade FROM transcript_courses WHERE transcript_semester_id=?",
                            (s["id"],)).fetchall()
        sem_units = sum(r["units"] for r in rows)
        sem_points = sum(r["units"] * r["grade"] for r in rows)
        gpa_sem = sem_points / sem_units if sem_units else 0.0
        total_points += sem_points
        total_units += sem_units
        passed += sum(r["units"] for r in rows if r["grade"] > 10)
        gpa_total = total_points / total_units if total_units else 0.0
        conn.execute("UPDATE transcript_semesters SET gpa_total=?, passed_units=?, taken_units=?, gpa_semester=? "
                     "WHERE id=?", (round(gpa_total, 2), passed, total_units, round(gpa_sem, 2), s["id"]))


class TranscriptFrame(ttk.Frame):
    def __init__(self, parent, session):
        super().__init__(parent)
        self.session = session
        self.student_id = session.student_id
        self.sem_id = None
        self.course_row_id = None
        self.auto_var = tk.IntVar(value=1)
        self.status_var = tk.StringVar()
        self.sem_vars = {k: tk.StringVar() for k in
                         ("title", "number", "gpa_total", "passed_units", "taken_units", "gpa_semester")}
        self.grade_var = tk.StringVar()
        self.units_var = tk.StringVar()

        page_header(self, "کارنامه تحصیلی 📄", "ورود و ویرایش ترم‌ها و دروس گذرانده‌شده")
        self._build_student_bar()
        body = ttk.Frame(self)
        body.pack(fill="both", expand=True)
        body.columnconfigure(0, weight=1, uniform="c")
        body.columnconfigure(1, weight=1, uniform="c")
        body.rowconfigure(0, weight=1)
        self._build_semester_panel(body)
        self._build_course_panel(body)
        ttk.Label(self, textvariable=self.status_var, style="Status.TLabel").pack(anchor="e", pady=(8, 0))
        self.on_show()

    def _build_student_bar(self):
        card, body = panel(self, "دانشجو 🧑‍🎓")
        card.pack(fill="x", pady=(0, 10))
        row = tk.Frame(body, bg=P.BG_PANEL)
        row.pack(fill="x")
        if self.session.is_admin:
            self.student_combo = ComboMap(row, width=50)
            self.student_combo.widget.pack(side="right")
            self.student_combo.bind_change(self._on_student_change)
        else:
            self.student_combo = None
            ttk.Label(row, text=self.session.display_name + "  —  " + self.session.student["student_no"],
                      style="Body.TLabel").pack(side="right")
        ttk.Checkbutton(row, text="به‌روزرسانی خودکار آمار ترم‌ها پس از هر تغییر",
                        variable=self.auto_var).pack(side="left")

    def _build_semester_panel(self, parent):
        card, body = panel(parent, "ترم‌های کارنامه")
        card.grid(row=0, column=1, sticky="nsew", padx=(0, 6))
        cols = ("title", "number", "gpa_total", "passed_units", "taken_units", "gpa_semester")
        heads = {"title": "نیمسال", "number": "شماره ترم", "gpa_total": "معدل کل",
                 "passed_units": "واحد گذرانده", "taken_units": "واحد اخذشده", "gpa_semester": "معدل ترم"}
        widths = {"title": 130, "number": 70, "gpa_total": 70, "passed_units": 85, "taken_units": 85, "gpa_semester": 75}
        frame, self.sem_tree = make_tree(body, cols, heads, widths, height=6)
        frame.pack(fill="both", expand=True)
        self.sem_tree.bind("<<TreeviewSelect>>", self._on_sem_select)

        grid = tk.Frame(body, bg=P.BG_PANEL)
        grid.pack(fill="x", pady=(8, 0))
        for c in range(3):
            grid.columnconfigure(c, weight=1, uniform="s")
        labels = [("title", "عنوان نیمسال"), ("number", "شماره ترم"), ("gpa_total", "معدل کل"),
                  ("passed_units", "واحد گذرانده"), ("taken_units", "واحد اخذشده"), ("gpa_semester", "معدل ترم")]
        for i, (key, text) in enumerate(labels):
            cell = tk.Frame(grid, bg=P.BG_PANEL)
            cell.grid(row=i // 3, column=2 - (i % 3), sticky="ew", padx=4, pady=3)
            field_label(cell, text + ":").pack(anchor="e")
            ttk.Entry(cell, textvariable=self.sem_vars[key], justify="right").pack(fill="x")
        btns = tk.Frame(body, bg=P.BG_PANEL)
        btns.pack(fill="x", pady=(8, 0))
        ttk.Button(btns, text="➕ ثبت ترم", style="Accent.TButton", command=self.add_semester).pack(side="right")
        ttk.Button(btns, text="💾 ذخیره", style="Success.TButton", command=self.save_semester).pack(side="right", padx=6)
        ttk.Button(btns, text="🗑 حذف", style="Danger.TButton", command=self.delete_semester).pack(side="right")
        ttk.Button(btns, text="🧮 محاسبه آمار", command=self.recalc_clicked).pack(side="left")
        ttk.Button(btns, text="✖", command=self.clear_semester_form).pack(side="left", padx=6)

    def _build_course_panel(self, parent):
        card, body = panel(parent, "دروس ترم انتخاب‌شده")
        card.grid(row=0, column=0, sticky="nsew", padx=(6, 0))
        cols = ("code", "name", "units", "grade", "instructor")
        heads = {"code": "کد درس", "name": "نام درس", "units": "واحد", "grade": "نمره", "instructor": "استاد"}
        widths = {"code": 70, "name": 170, "units": 50, "grade": 60, "instructor": 120}
        frame, self.course_tree = make_tree(body, cols, heads, widths, height=6)
        frame.pack(fill="both", expand=True)
        self.course_tree.bind("<<TreeviewSelect>>", self._on_course_select)

        grid = tk.Frame(body, bg=P.BG_PANEL)
        grid.pack(fill="x", pady=(8, 0))
        grid.columnconfigure(0, weight=1)
        grid.columnconfigure(1, weight=1)
        c1 = tk.Frame(grid, bg=P.BG_PANEL)
        c1.grid(row=0, column=0, columnspan=2, sticky="ew", padx=4, pady=3)
        field_label(c1, "درس:").pack(anchor="e")
        self.course_combo = ComboMap(c1, width=40)
        self.course_combo.widget.pack(fill="x")
        self.course_combo.bind_change(self._on_course_pick)
        c2 = tk.Frame(grid, bg=P.BG_PANEL)
        c2.grid(row=1, column=1, sticky="ew", padx=4, pady=3)
        field_label(c2, "نمره (۰ تا ۲۰):").pack(anchor="e")
        ttk.Entry(c2, textvariable=self.grade_var, justify="right").pack(fill="x")
        c3 = tk.Frame(grid, bg=P.BG_PANEL)
        c3.grid(row=1, column=0, sticky="ew", padx=4, pady=3)
        field_label(c3, "تعداد واحد:").pack(anchor="e")
        ttk.Entry(c3, textvariable=self.units_var, justify="right").pack(fill="x")
        c4 = tk.Frame(grid, bg=P.BG_PANEL)
        c4.grid(row=2, column=0, columnspan=2, sticky="ew", padx=4, pady=3)
        field_label(c4, "استاد درس (اختیاری):").pack(anchor="e")
        self.instructor_combo = ComboMap(c4, width=40)
        self.instructor_combo.widget.pack(fill="x")

        btns = tk.Frame(body, bg=P.BG_PANEL)
        btns.pack(fill="x", pady=(8, 0))
        ttk.Button(btns, text="➕ افزودن درس", style="Accent.TButton", command=self.add_course).pack(side="right")
        ttk.Button(btns, text="💾 ذخیره", style="Success.TButton", command=self.save_course).pack(side="right", padx=6)
        ttk.Button(btns, text="🗑 حذف", style="Danger.TButton", command=self.delete_course).pack(side="right")
        ttk.Button(btns, text="✖", command=self.clear_course_form).pack(side="left")

    def on_show(self):
        if self.student_combo is not None:
            rows = db.query("SELECT id, student_no || ' - ' || first_name || ' ' || last_name FROM students "
                            "ORDER BY student_no")
            self.student_combo.set_pairs([(r[0], r[1]) for r in rows])
            if self.student_id is None and rows:
                self.student_id = rows[0][0]
            self.student_combo.set_value(self.student_id)
        rows = db.query("SELECT id, code || ' - ' || name FROM courses ORDER BY code")
        self.course_combo.set_pairs([(r[0], r[1]) for r in rows])
        self.refresh_instructors()
        self.load_semesters()

    def _on_student_change(self):
        self.student_id = self.student_combo.value()
        self.sem_id = None
        self.clear_semester_form()
        self.load_semesters()

    def load_semesters(self):
        self.course_tree.delete(*self.course_tree.get_children())
        if self.student_id is None:
            fill_tree(self.sem_tree, [])
            return
        rows = db.query("SELECT * FROM transcript_semesters WHERE student_id=? ORDER BY number", (self.student_id,))
        fill_tree(self.sem_tree,
                  [(r["title"], r["number"], f"{r['gpa_total']:.2f}", f"{r['passed_units']:g}",
                    f"{r['taken_units']:g}", f"{r['gpa_semester']:.2f}") for r in rows],
                  ids=[r["id"] for r in rows])
        if self.sem_id is not None and self.sem_tree.exists(str(self.sem_id)):
            self.sem_tree.selection_set(str(self.sem_id))
        else:
            self.sem_id = None
            self.course_tree.delete(*self.course_tree.get_children())

    def _on_sem_select(self, event=None):
        sel = self.sem_tree.selection()
        if not sel:
            return
        self.sem_id = int(sel[0])
        r = db.query_one("SELECT * FROM transcript_semesters WHERE id=?", (self.sem_id,))
        for k in self.sem_vars:
            self.sem_vars[k].set(str(r[k]))
        self.load_courses()
        self.clear_course_form()

    def load_courses(self):
        rows = db.query(
            "SELECT tc.id, c.code, c.name, tc.units, tc.grade, "
            "COALESCE(i.first_name || ' ' || i.last_name, '—') AS instructor FROM transcript_courses tc "
            "JOIN courses c ON c.id = tc.course_id LEFT JOIN instructors i ON i.id = tc.instructor_id "
            "WHERE tc.transcript_semester_id=? ORDER BY tc.id", (self.sem_id,))
        fill_tree(self.course_tree, [(r["code"], r["name"], r["units"], f"{r['grade']:g}", r["instructor"])
                                     for r in rows], ids=[r["id"] for r in rows])

    def refresh_instructors(self, course_id=None):
        if course_id:
            rows = db.query("SELECT i.id, i.first_name || ' ' || i.last_name FROM instructors i "
                            "JOIN instructor_courses ic ON ic.instructor_id = i.id WHERE ic.course_id=? "
                            "ORDER BY i.last_name", (course_id,))
        else:
            rows = []
        if not rows:
            rows = db.query("SELECT id, first_name || ' ' || last_name FROM instructors ORDER BY last_name")
        self.instructor_combo.set_pairs([(None, "— بدون استاد —")] + [(r[0], r[1]) for r in rows], keep=False)

    def _on_course_pick(self):
        cid = self.course_combo.value()
        if cid is None:
            return
        row = db.query_one("SELECT units FROM courses WHERE id=?", (cid,))
        self.units_var.set(str(row["units"]))
        self.refresh_instructors(cid)

    def _on_course_select(self, event=None):
        sel = self.course_tree.selection()
        if not sel:
            return
        self.course_row_id = int(sel[0])
        r = db.query_one("SELECT * FROM transcript_courses WHERE id=?", (self.course_row_id,))
        self.course_combo.set_value(r["course_id"])
        self.refresh_instructors(r["course_id"])
        self.instructor_combo.set_value(r["instructor_id"])
        self.units_var.set(str(r["units"]))
        self.grade_var.set(f"{r['grade']:g}")

    def clear_semester_form(self):
        for v in self.sem_vars.values():
            v.set("")
        self.sem_tree.selection_remove(self.sem_tree.selection())
        self.sem_id = None
        self.course_tree.delete(*self.course_tree.get_children())

    def clear_course_form(self):
        self.course_row_id = None
        self.course_combo.var.set("")
        self.instructor_combo.var.set("")
        self.units_var.set("")
        self.grade_var.set("")
        self.course_tree.selection_remove(self.course_tree.selection())

    def _warn(self, message):
        messagebox.showwarning("خطا در اطلاعات", message, parent=self.winfo_toplevel())

    def _need_student(self):
        if self.student_id is None:
            self._warn("ابتدا یک دانشجو را انتخاب کنید.")
            return False
        return True

    def _semester_values(self, new):
        title = self.sem_vars["title"].get().strip()
        if not title:
            raise ValueError("عنوان نیمسال را وارد کنید.")
        try:
            number = int(self.sem_vars["number"].get())
        except ValueError:
            raise ValueError("شماره ترم باید عدد صحیح باشد.")
        if number < 1:
            raise ValueError("شماره ترم باید بزرگ‌تر از صفر باشد.")
        stats = []
        for key in ("gpa_total", "passed_units", "taken_units", "gpa_semester"):
            text = self.sem_vars[key].get().strip() or "0"
            try:
                stats.append(float(text))
            except ValueError:
                raise ValueError("آمار ترم باید عددی باشد.")
        if not (0 <= stats[0] <= 20 and 0 <= stats[3] <= 20):
            raise ValueError("معدل باید بین ۰ تا ۲۰ باشد.")
        return [title, number] + stats

    def add_semester(self):
        if not self._need_student():
            return
        try:
            v = self._semester_values(True)
            with db.transaction() as conn:
                cur = conn.execute(
                    "INSERT INTO transcript_semesters(student_id, title, number, gpa_total, passed_units, "
                    "taken_units, gpa_semester) VALUES(?,?,?,?,?,?,?)", [self.student_id] + v)
                if self.auto_var.get():
                    recalc_student_stats(conn, self.student_id)
            self.sem_id = cur.lastrowid
        except ValueError as exc:
            self._warn(str(exc))
            return
        except sqlite3.IntegrityError:
            self._warn("ترمی با این شماره برای دانشجو قبلاً ثبت شده است.")
            return
        self.status_var.set("ترم جدید ثبت شد ✅")
        self.load_semesters()

    def save_semester(self):
        if self.sem_id is None:
            self._warn("ابتدا یک ترم را از فهرست انتخاب کنید.")
            return
        try:
            v = self._semester_values(False)
            with db.transaction() as conn:
                conn.execute("UPDATE transcript_semesters SET title=?, number=?, gpa_total=?, passed_units=?, "
                             "taken_units=?, gpa_semester=? WHERE id=?", v + [self.sem_id])
        except ValueError as exc:
            self._warn(str(exc))
            return
        except sqlite3.IntegrityError:
            self._warn("ترمی با این شماره برای دانشجو قبلاً ثبت شده است.")
            return
        self.status_var.set("تغییرات ترم ذخیره شد ✅")
        self.load_semesters()

    def delete_semester(self):
        if self.sem_id is None:
            return
        if not messagebox.askyesno("تأیید حذف", "این ترم و تمام دروس آن حذف شود؟", parent=self.winfo_toplevel()):
            return
        with db.transaction() as conn:
            conn.execute("DELETE FROM transcript_semesters WHERE id=?", (self.sem_id,))
            if self.auto_var.get():
                recalc_student_stats(conn, self.student_id)
        self.clear_semester_form()
        self.status_var.set("ترم حذف شد 🗑")
        self.load_semesters()

    def recalc_clicked(self):
        if not self._need_student():
            return
        with db.transaction() as conn:
            recalc_student_stats(conn, self.student_id)
        self.status_var.set("آمار همه ترم‌ها محاسبه شد ✅")
        self.load_semesters()
        if self.sem_id is not None:
            self._on_sem_select()

    def _course_values(self):
        if self.sem_id is None:
            raise ValueError("ابتدا یک ترم را انتخاب کنید یا ترم جدید ثبت کنید.")
        course_id = self.course_combo.value()
        if course_id is None:
            raise ValueError("درس را انتخاب کنید.")
        try:
            units = int(self.units_var.get())
            grade = float(self.grade_var.get())
        except ValueError:
            raise ValueError("تعداد واحد و نمره باید عدد باشند.")
        if not 1 <= units <= 6:
            raise ValueError("تعداد واحد باید بین ۱ تا ۶ باشد.")
        if not 0 <= grade <= 20:
            raise ValueError("نمره باید بین ۰ تا ۲۰ باشد.")
        return course_id, units, grade, self.instructor_combo.value()

    def add_course(self):
        try:
            course_id, units, grade, inst = self._course_values()
            with db.transaction() as conn:
                conn.execute("INSERT INTO transcript_courses(transcript_semester_id, course_id, units, grade, "
                             "instructor_id) VALUES(?,?,?,?,?)", (self.sem_id, course_id, units, grade, inst))
                if self.auto_var.get():
                    recalc_student_stats(conn, self.student_id)
        except ValueError as exc:
            self._warn(str(exc))
            return
        except sqlite3.IntegrityError:
            self._warn("این درس قبلاً در همین ترم ثبت شده است.")
            return
        self.status_var.set("درس به کارنامه افزوده شد ✅")
        self._refresh_after_course_change()

    def save_course(self):
        if self.course_row_id is None:
            self._warn("ابتدا یک درس را از فهرست انتخاب کنید.")
            return
        try:
            course_id, units, grade, inst = self._course_values()
            with db.transaction() as conn:
                conn.execute("UPDATE transcript_courses SET course_id=?, units=?, grade=?, instructor_id=? "
                             "WHERE id=?", (course_id, units, grade, inst, self.course_row_id))
                if self.auto_var.get():
                    recalc_student_stats(conn, self.student_id)
        except ValueError as exc:
            self._warn(str(exc))
            return
        except sqlite3.IntegrityError:
            self._warn("این درس قبلاً در همین ترم ثبت شده است.")
            return
        self.status_var.set("تغییرات درس ذخیره شد ✅")
        self._refresh_after_course_change()

    def delete_course(self):
        if self.course_row_id is None:
            return
        if not messagebox.askyesno("تأیید حذف", "این درس از کارنامه حذف شود؟", parent=self.winfo_toplevel()):
            return
        with db.transaction() as conn:
            conn.execute("DELETE FROM transcript_courses WHERE id=?", (self.course_row_id,))
            if self.auto_var.get():
                recalc_student_stats(conn, self.student_id)
        self.status_var.set("درس حذف شد 🗑")
        self._refresh_after_course_change()

    def _refresh_after_course_change(self):
        keep = self.sem_id
        self.load_semesters()
        self.sem_id = keep
        if keep is not None and self.sem_tree.exists(str(keep)):
            self.sem_tree.selection_set(str(keep))
        self.clear_course_form()
