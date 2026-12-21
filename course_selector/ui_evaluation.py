import tkinter as tk
from tkinter import ttk, messagebox

from course_selector import db
from course_selector.ui_theme import (
    P, panel, make_tree, fill_tree, page_header, ComboMap
)

QUESTIONS = [
    ("orderliness", "نظم و پاسخگویی",
     [(1, "ضعیف"), (2, "متوسط"), (3, "خوب"), (4, "عالی")]),
    ("grading", "سخت‌گیری در نمره‌دهی",
     [(1, "بسیار آسان‌گیر"), (2, "آسان‌گیر"), (3, "سخت‌گیر"), (4, "بسیار سخت‌گیر")]),
    ("workload", "حجم تکالیف",
     [(1, "بسیار کم"), (2, "متعادل"), (3, "زیاد"), (4, "بسیار زیاد")]),
    ("teaching", "کیفیت تدریس",
     [(1, "ضعیف"), (2, "متوسط"), (3, "خوب"), (4, "عالی")]),
]
LABELS = {key: dict(options) for key, _, options in QUESTIONS}
TITLES = {key: title for key, title, _ in QUESTIONS}


def evaluable_pairs(student_id):
    rows = db.query(
        "SELECT DISTINCT i.id AS instructor_id, c.id AS course_id, "
        "i.first_name || ' ' || i.last_name AS instructor, c.code AS code, c.name AS course "
        "FROM (SELECT tc.instructor_id AS iid, tc.course_id AS cid FROM transcript_courses tc "
        "      JOIN transcript_semesters ts ON ts.id = tc.transcript_semester_id "
        "      WHERE ts.student_id = ? AND tc.instructor_id IS NOT NULL "
        "      UNION "
        "      SELECT o.instructor_id, cu.course_id FROM registrations rg "
        "      JOIN offerings o ON o.id = rg.offering_id JOIN curriculum cu ON cu.id = o.curriculum_id "
        "      WHERE rg.student_id = ?) x "
        "JOIN instructors i ON i.id = x.iid JOIN courses c ON c.id = x.cid ORDER BY i.last_name, c.code",
        (student_id, student_id))
    return rows


class EvaluationFrame(ttk.Frame):
    def __init__(self, parent, session):
        super().__init__(parent)
        self.session = session
        self.answer_vars = {key: tk.IntVar(value=0) for key, _, _ in QUESTIONS}
        self.comment_var = tk.StringVar()
        self.status_var = tk.StringVar()
        self.search_var = tk.StringVar()
        self.detail_rows = []

        page_header(self, "ارزیابی اساتید ⭐", "ثبت نظر دانشجویان و مشاهده نتایج ارزیابی هر استاد")
        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill="both", expand=True)
        if not session.is_admin:
            self.form_tab = ttk.Frame(self.notebook)
            self.notebook.add(self.form_tab, text="  ثبت ارزیابی من  ")
            self._build_form(self.form_tab)
        self.result_tab = ttk.Frame(self.notebook)
        self.notebook.add(self.result_tab, text="  نتایج ارزیابی اساتید  ")
        self._build_results(self.result_tab)
        ttk.Label(self, textvariable=self.status_var, style="Status.TLabel").pack(anchor="e", pady=(6, 0))
        self.on_show()

    def _build_form(self, parent):
        wrap = ttk.Frame(parent, padding=(0, 12, 0, 0))
        wrap.pack(fill="both", expand=True)
        card, body = panel(wrap, "انتخاب استاد و درس")
        card.pack(fill="x", pady=(0, 10))
        row = tk.Frame(body, bg=P.BG_PANEL)
        row.pack(fill="x")
        self.pair_combo = ComboMap(row, width=60)
        self.pair_combo.widget.pack(side="right", fill="x", expand=True)
        self.pair_combo.bind_change(self._on_pair_change)
        ttk.Label(body, text="فقط اساتیدی که با آن‌ها درس گذرانده یا ثبت‌نام کرده‌اید نمایش داده می‌شوند.",
                  style="PanelMuted.TLabel").pack(anchor="e", pady=(6, 0))

        card2, body2 = panel(wrap, "پرسشنامه ارزیابی")
        card2.pack(fill="both", expand=True)
        for key, title, options in QUESTIONS:
            block = tk.Frame(body2, bg=P.BG_PANEL_ALT, highlightbackground=P.BORDER, highlightthickness=1)
            block.pack(fill="x", pady=4)
            ttk.Label(block, text=title, style="Section.TLabel", background=P.BG_PANEL_ALT).pack(
                anchor="e", padx=12, pady=(8, 2))
            opts = tk.Frame(block, bg=P.BG_PANEL_ALT)
            opts.pack(fill="x", padx=12, pady=(0, 8))
            for value, text in reversed(options):
                rb = ttk.Radiobutton(opts, text=text, value=value, variable=self.answer_vars[key])
                rb.pack(side="right", padx=14)
        crow = tk.Frame(body2, bg=P.BG_PANEL)
        crow.pack(fill="x", pady=(8, 0))
        ttk.Label(crow, text=":توضیحات (اختیاری)", style="Body.TLabel").pack(side="right")
        ttk.Entry(crow, textvariable=self.comment_var, justify="right").pack(side="right", fill="x",
                                                                           expand=True, padx=8)
        btns = tk.Frame(body2, bg=P.BG_PANEL)
        btns.pack(fill="x", pady=(10, 0))
        ttk.Button(btns, text="💾  ثبت / به‌روزرسانی ارزیابی", style="Accent.TButton",
                   command=self.submit).pack(side="right")
        ttk.Button(btns, text="🗑  حذف ارزیابی من", style="Danger.TButton",
                   command=self.delete_mine).pack(side="right", padx=8)

    def _build_results(self, parent):
        wrap = ttk.Frame(parent, padding=(0, 12, 0, 0))
        wrap.pack(fill="both", expand=True)
        card, body = panel(wrap, "میانگین ارزیابی اساتید")
        card.pack(fill="both", expand=True, pady=(0, 10))
        row = tk.Frame(body, bg=P.BG_PANEL)
        row.pack(fill="x", pady=(0, 6))
        entry = ttk.Entry(row, textvariable=self.search_var, justify="right")
        entry.pack(side="right", fill="x", expand=True)
        entry.bind("<KeyRelease>", lambda e: self.load_summary())
        ttk.Label(row, text=":جستجوی استاد", style="Body.TLabel").pack(side="right", padx=8)
        cols = ("name", "department", "count", "orderliness", "grading", "workload", "teaching", "overall")
        heads = {"name": "استاد", "department": "گروه", "count": "تعداد ارزیابی", "orderliness": "نظم و پاسخگویی",
                 "grading": "سخت‌گیری نمره", "workload": "حجم تکالیف", "teaching": "کیفیت تدریس",
                 "overall": "امتیاز کلی"}
        widths = {"name": 150, "department": 130, "count": 90, "orderliness": 110, "grading": 110,
                  "workload": 100, "teaching": 100, "overall": 90}
        frame, self.sum_tree = make_tree(body, cols, heads, widths, height=7)
        frame.pack(fill="both", expand=True)
        self.sum_tree.bind("<<TreeviewSelect>>", self._on_summary_select)

        card2, body2 = panel(wrap, "جزئیات ارزیابی‌های استاد انتخاب‌شده")
        card2.pack(fill="both", expand=True)
        cols2 = ("course", "orderliness", "grading", "workload", "teaching", "comment")
        heads2 = {"course": "درس", "orderliness": "نظم و پاسخگویی", "grading": "سخت‌گیری نمره",
                  "workload": "حجم تکالیف", "teaching": "کیفیت تدریس", "comment": "توضیحات"}
        widths2 = {"course": 170, "orderliness": 110, "grading": 120, "workload": 110, "teaching": 110,
                   "comment": 280}
        frame2, self.detail_tree = make_tree(body2, cols2, heads2, widths2, height=5)
        frame2.pack(fill="both", expand=True)
        if self.session.can("evaluations"):
            ttk.Button(body2, text="🗑  حذف ارزیابی انتخاب‌شده", style="Danger.TButton",
                       command=self.admin_delete).pack(anchor="e", pady=(8, 0))

    def on_show(self):
        if not self.session.is_admin:
            rows = evaluable_pairs(self.session.student_id)
            self.pairs = [((r["instructor_id"], r["course_id"]), f"{r['instructor']}  —  {r['code']} {r['course']}")
                          for r in rows]
            self.pair_combo.set_pairs(self.pairs)
        self.load_summary()

    def _on_pair_change(self):
        pair = self.pair_combo.value()
        for var in self.answer_vars.values():
            var.set(0)
        self.comment_var.set("")
        if pair is None:
            return
        row = db.query_one("SELECT * FROM evaluations WHERE student_id=? AND instructor_id=? AND course_id=?",
                           (self.session.student_id, pair[0], pair[1]))
        if row:
            for key in self.answer_vars:
                self.answer_vars[key].set(row[key])
            self.comment_var.set(row["comment"] or "")
            self.status_var.set("شما قبلاً این استاد را ارزیابی کرده‌اید؛ می‌توانید آن را ویرایش کنید.")
        else:
            self.status_var.set("")

    def submit(self):
        pair = self.pair_combo.value()
        if pair is None:
            messagebox.showwarning("خطا", "ابتدا استاد و درس را انتخاب کنید.", parent=self.winfo_toplevel())
            return
        answers = {k: v.get() for k, v in self.answer_vars.items()}
        if any(a == 0 for a in answers.values()):
            messagebox.showwarning("خطا", "لطفاً به همه پرسش‌ها پاسخ دهید.", parent=self.winfo_toplevel())
            return
        db.execute(
            "INSERT INTO evaluations(student_id, instructor_id, course_id, orderliness, grading, workload, "
            "teaching, comment, created_at) VALUES(?,?,?,?,?,?,?,?,?) "
            "ON CONFLICT(student_id, instructor_id, course_id) DO UPDATE SET orderliness=excluded.orderliness, "
            "grading=excluded.grading, workload=excluded.workload, teaching=excluded.teaching, "
            "comment=excluded.comment, created_at=excluded.created_at",
            (self.session.student_id, pair[0], pair[1], answers["orderliness"], answers["grading"],
             answers["workload"], answers["teaching"], self.comment_var.get().strip() or None, db.now_text()))
        self.status_var.set("ارزیابی شما ثبت شد. سپاس از همکاری شما ✅")
        self.load_summary()

    def delete_mine(self):
        pair = self.pair_combo.value()
        if pair is None:
            return
        if not messagebox.askyesno("تأیید حذف", "ارزیابی شما برای این استاد حذف شود؟",
                                   parent=self.winfo_toplevel()):
            return
        db.execute("DELETE FROM evaluations WHERE student_id=? AND instructor_id=? AND course_id=?",
                   (self.session.student_id, pair[0], pair[1]))
        self._on_pair_change()
        self.status_var.set("ارزیابی حذف شد 🗑")
        self.load_summary()

    def load_summary(self):
        text = self.search_var.get().strip()
        sql = ("SELECT i.id, i.first_name || ' ' || i.last_name AS name, COALESCE(i.department, '') AS department, "
               "COUNT(e.id) AS cnt, AVG(e.orderliness) AS o, AVG(e.grading) AS g, AVG(e.workload) AS w, "
               "AVG(e.teaching) AS t FROM instructors i LEFT JOIN evaluations e ON e.instructor_id = i.id ")
        params = []
        if text:
            sql += "WHERE i.first_name || ' ' || i.last_name LIKE ? "
            params.append(f"%{text}%")
        sql += "GROUP BY i.id ORDER BY i.last_name"
        rows = db.query(sql, params)

        def f(x):
            return "—" if x is None else f"{x:.2f}"

        data = []
        for r in rows:
            overall = None if r["cnt"] == 0 else (r["o"] + r["t"]) / 2
            data.append((r["name"], r["department"], r["cnt"], f(r["o"]), f(r["g"]), f(r["w"]), f(r["t"]), f(overall)))
        fill_tree(self.sum_tree, data, ids=[r["id"] for r in rows])
        fill_tree(self.detail_tree, [])

    def _on_summary_select(self, event=None):
        sel = self.sum_tree.selection()
        if not sel:
            return
        rows = db.query(
            "SELECT e.id, c.code || ' ' || c.name AS course, e.orderliness, e.grading, e.workload, e.teaching, "
            "e.comment FROM evaluations e JOIN courses c ON c.id = e.course_id "
            "WHERE e.instructor_id=? ORDER BY e.id DESC", (int(sel[0]),))
        data = [(r["course"], LABELS["orderliness"][r["orderliness"]], LABELS["grading"][r["grading"]],
                 LABELS["workload"][r["workload"]], LABELS["teaching"][r["teaching"]], r["comment"] or "")
                for r in rows]
        fill_tree(self.detail_tree, data, ids=[r["id"] for r in rows])

    def admin_delete(self):
        sel = self.detail_tree.selection()
        if not sel:
            messagebox.showinfo("توجه", "یک ارزیابی را از فهرست پایین انتخاب کنید.", parent=self.winfo_toplevel())
            return
        if not messagebox.askyesno("تأیید حذف", "این ارزیابی حذف شود؟", parent=self.winfo_toplevel()):
            return
        db.execute("DELETE FROM evaluations WHERE id=?", (int(sel[0]),))
        parent_sel = self.sum_tree.selection()
        self.load_summary()
        if parent_sel and self.sum_tree.exists(parent_sel[0]):
            self.sum_tree.selection_set(parent_sel[0])
        self.status_var.set("ارزیابی حذف شد 🗑")
