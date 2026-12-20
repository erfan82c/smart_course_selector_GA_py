import os
import sys
import platform
import subprocess
import queue
import threading
import traceback
import tkinter as tk
from tkinter import ttk, messagebox

from course_selector import db, registration
from course_selector.db import DAYS
from course_selector.models import minutes_to_time
from course_selector.pipeline import run_suggestion, offering_row
from course_selector.ui_theme import (
    P, panel, make_tree, fill_tree, page_header, ComboMap, FONT, FONT_BOLD
)

BLOCK_COLORS = ["#5b8cff", "#3ddc97", "#f5b942", "#ef5b6b", "#b48cff", "#4fd1e8", "#ff9f6b", "#a3e05a",
                "#ff7bbd", "#8fa8ff"]


class Tee:
    def __init__(self, *streams):
        self.streams = streams

    def write(self, data):
        for s in self.streams:
            try:
                s.write(data)
                s.flush()
            except Exception:
                pass

    def flush(self):
        for s in self.streams:
            try:
                s.flush()
            except Exception:
                pass


class QueueStream:
    def __init__(self, q):
        self.q = q

    def write(self, data):
        self.q.put(("log", data))

    def flush(self):
        pass


class TimetableCanvas(tk.Canvas):
    def __init__(self, parent):
        super().__init__(parent, bg=P.BG_PANEL, highlightthickness=0, height=330)
        self.items = []
        self.bind("<Configure>", lambda e: self.redraw())

    def set_items(self, items):
        self.items = list(items)
        self.redraw()

    def redraw(self):
        self.delete("all")
        width = max(self.winfo_width(), 600)
        height = max(self.winfo_height(), 300)
        if self.items:
            first = min(o.start for o in self.items) // 60
            last = (max(o.end for o in self.items) + 59) // 60
        else:
            first, last = 8, 18
        first = min(first, 8)
        last = max(last, 18)
        hours = last - first
        left, right, top = 10, 70, 32
        col_w = (width - left - right) / len(DAYS)
        row_h = (height - top - 8) / hours

        def x_of(day):
            return width - right - (day + 1) * col_w

        for d, name in enumerate(DAYS):
            x = x_of(d)
            self.create_rectangle(x, 4, x + col_w, top - 4, fill=P.BG_PANEL_ALT, outline=P.BORDER)
            self.create_text(x + col_w / 2, top / 2, text=name, fill=P.ACCENT_HOVER, font=(FONT_BOLD, 10))
        for h in range(hours + 1):
            y = top + h * row_h
            self.create_line(left, y, width - right, y, fill=P.BORDER_SOFT)
            self.create_text(width - right + 34, y, text=f"{first + h:02d}:00", fill=P.TEXT_MUTED, font=(FONT, 9))
        for d in range(len(DAYS) + 1):
            x = width - right - d * col_w
            self.create_line(x, top, x, top + hours * row_h, fill=P.BORDER_SOFT)
        colors = {}
        for o in self.items:
            color = colors.setdefault(o.code, BLOCK_COLORS[len(colors) % len(BLOCK_COLORS)])
            x = x_of(o.day)
            y1 = top + (o.start - first * 60) / 60 * row_h
            y2 = top + (o.end - first * 60) / 60 * row_h
            self.create_rectangle(x + 3, y1 + 1, x + col_w - 3, y2 - 1, fill=color, outline="")
            label = f"{o.name}\n{minutes_to_time(o.start)} - {minutes_to_time(o.end)}"
            self.create_text(x + col_w / 2, (y1 + y2) / 2, text=label, fill="#0b0d10",
                             font=(FONT_BOLD, 9), width=col_w - 14, justify="center")


class SearchCombo:
    def __init__(self, parent):
        self.var = tk.StringVar()
        self.widget = ttk.Combobox(parent, textvariable=self.var, justify="center")
        self.pairs = []
        self.widget.bind("<KeyRelease>", self._filter)

    def set_pairs(self, pairs):
        self.pairs = list(pairs)
        self.widget.configure(values=[label for _, label in self.pairs])

    def _filter(self, event):
        if event.keysym in ("Up", "Down", "Return", "Escape", "Tab"):
            return
        text = self.var.get().strip()
        labels = [label for _, label in self.pairs if not text or text in label]
        self.widget.configure(values=labels)

    def set_code(self, code):
        for c, label in self.pairs:
            if c == code:
                self.var.set(label)
                return
        self.var.set("")

    def code(self):
        text = self.var.get().strip()
        if not text:
            return None
        for c, label in self.pairs:
            if text == label or text == c:
                return c
        raise ValueError("درس واردشده در چارت درسی رشته این دانشجو یافت نشد.")


class SuggestionFrame(ttk.Frame):
    def __init__(self, parent, session):
        super().__init__(parent)
        self.session = session
        self.student_id = session.student_id
        self.output_dir = None
        self.result = None
        self.only_offered = tk.IntVar(value=1)
        self.status_text = tk.StringVar(value="آماده")
        self.total_units_var = tk.StringVar(value="مجموع واحدهای انتخاب‌شده: —")
        self.events = queue.Queue()

        page_header(self, "سامانه هوشمند پیشنهاد دروس ترم آینده 🎓", "مبتنی بر الگوریتم ژنتیک دو مرحله‌ای")
        self._build_input_panel()
        self._build_action_bar()
        self._build_table_panel()
        self._build_log_panel()
        ttk.Label(self, textvariable=self.status_text, style="Status.TLabel").pack(anchor="e", pady=(6, 0))
        self.on_show()
        self.after(100, self._poll_events)

    def _poll_events(self):
        try:
            while True:
                kind, payload = self.events.get_nowait()
                if kind == "log":
                    self.log_widget.configure(state="normal")
                    self.log_widget.insert("end", payload)
                    self.log_widget.see("end")
                    self.log_widget.configure(state="disabled")
                elif kind == "done":
                    self._on_run_finished(payload)
                elif kind == "fail":
                    self._on_run_failed(payload)
        except queue.Empty:
            pass
        self.after(100, self._poll_events)

    def _build_input_panel(self):
        grid = ttk.Frame(self)
        grid.pack(fill="x", pady=(0, 8))
        grid.columnconfigure(0, weight=1)
        grid.columnconfigure(1, weight=1)

        card1, body1 = panel(grid, "دانشجو 🧑‍🎓")
        card1.grid(row=0, column=1, sticky="nsew", padx=(0, 8), pady=4)
        if self.session.is_admin:
            self.student_combo = ComboMap(body1, width=40)
            self.student_combo.widget.pack(fill="x")
            self.student_combo.bind_change(self.refresh_special_courses)
        else:
            self.student_combo = None
            ttk.Label(body1, text=f"{self.session.display_name}  —  {self.session.student['student_no']}",
                      style="Body.TLabel").pack(anchor="e", pady=6)

        card2, body2 = panel(grid, "نیمسال هدف 🗓")
        card2.grid(row=0, column=0, sticky="nsew", padx=(8, 0), pady=4)
        self.semester_combo = ComboMap(body2, width=40)
        self.semester_combo.widget.pack(fill="x")

        card3, body3 = panel(grid, "شناسه دروس ویژه 🔢")
        card3.grid(row=1, column=0, columnspan=2, sticky="nsew", pady=4)
        row = ttk.Frame(body3, style="Panel.TFrame")
        row.pack(fill="x")
        row.columnconfigure(0, weight=1)
        row.columnconfigure(1, weight=1)
        project_col = tk.Frame(row, bg=P.BG_PANEL)
        project_col.grid(row=0, column=1, sticky="ew", padx=(8, 0), pady=6)
        ttk.Label(project_col, text=":شناسه درس پروژه (جستجو در چارت درسی دانشجو)", style="Body.TLabel").pack(anchor="e", pady=(0, 4))
        self.project_combo = SearchCombo(project_col)
        self.project_combo.widget.pack(fill="x")
        internship_col = tk.Frame(row, bg=P.BG_PANEL)
        internship_col.grid(row=0, column=0, sticky="ew", padx=(0, 8), pady=6)
        ttk.Label(internship_col, text=":شناسه درس کارآموزی (جستجو در چارت درسی دانشجو)", style="Body.TLabel").pack(anchor="e", pady=(0, 4))
        self.internship_combo = SearchCombo(internship_col)
        self.internship_combo.widget.pack(fill="x")
        ttk.Checkbutton(body3, text="در مرحله اول فقط دروسی که در این نیمسال کلاس دارند در نظر گرفته شوند",
                        variable=self.only_offered).pack(anchor="e", pady=(4, 0))

    def _build_action_bar(self):
        bar = ttk.Frame(self)
        bar.pack(fill="x", pady=(4, 10))
        self.run_button = ttk.Button(bar, text="▶  اجرای پیشنهاد دروس", style="Accent.TButton",
                                     command=self._on_run_clicked)
        self.run_button.pack(side="right")
        self.register_button = ttk.Button(bar, text="✅  ثبت‌نام نهایی انتخاب‌ها", style="Success.TButton",
                                          command=self._on_register_clicked, state="disabled")
        self.register_button.pack(side="right", padx=(0, 10))
        self.open_folder_button = ttk.Button(bar, text="📂  باز کردن پوشه خروجی",
                                             command=self._open_output_folder, state="disabled")
        self.open_folder_button.pack(side="right", padx=(0, 10))
        self.clear_button = ttk.Button(bar, text="🗑  پاک کردن همه", command=self._on_clear_all_clicked)
        self.clear_button.pack(side="right", padx=(0, 10))
        self.progress = ttk.Progressbar(bar, mode="indeterminate", length=160)
        self.progress.pack(side="left", padx=(0, 14))
        badge = tk.Frame(bar, bg=P.BG_INPUT, highlightbackground=P.BORDER, highlightthickness=1)
        badge.pack(side="left")
        ttk.Label(badge, textvariable=self.total_units_var, background=P.BG_INPUT, foreground=P.SUCCESS,
                  font=(FONT_BOLD, 10), padding=(12, 6)).pack()

    def _build_table_panel(self):
        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill="both", expand=True, pady=(0, 8))

        tab1 = ttk.Frame(self.notebook)
        self.notebook.add(tab1, text="  ۱) دروس پیشنهادی چارت درسی  ")
        card, body = panel(tab1, "✅  دروس پیشنهادی مرحله اول برای ترم آینده")
        card.pack(fill="both", expand=True, pady=(8, 0))
        cols = ("code", "name", "units", "ctype", "avg")
        heads = {"code": "کد درس", "name": "نام درس", "units": "تعداد واحد", "ctype": "نوع درس",
                 "avg": "میانگین دروس مشابه قبلی"}
        widths = {"code": 100, "name": 320, "units": 90, "ctype": 140, "avg": 220}
        frame, self.tree = make_tree(body, cols, heads, widths, height=6)
        frame.pack(fill="both", expand=True)
        self.summary_label = ttk.Label(body, text="مجموع واحدهای پیشنهادی: —", style="Body.TLabel")
        self.summary_label.pack(anchor="e", pady=(8, 0))

        tab2 = ttk.Frame(self.notebook)
        self.notebook.add(tab2, text="  ۲) انتخاب نهایی کلاس‌ها  ")
        card2, body2 = panel(tab2, "📌  کلاس‌های انتخاب‌شده مرحله دوم (کمترین روز حضور، بدون تداخل، بیشترین ظرفیت آزاد)")
        card2.pack(fill="both", expand=True, pady=(8, 0))
        cols2 = ("code", "name", "units", "instructor", "group", "day", "time", "exam", "free", "room")
        heads2 = {"code": "کد درس", "name": "نام درس", "units": "واحد", "instructor": "استاد", "group": "گروه",
                  "day": "روز", "time": "ساعت کلاس", "exam": "زمان امتحان", "free": "ظرفیت آزاد", "room": "کلاس"}
        widths2 = {"code": 75, "name": 190, "units": 50, "instructor": 120, "group": 55, "day": 80,
                   "time": 105, "exam": 140, "free": 85, "room": 85}
        frame2, self.tree2 = make_tree(body2, cols2, heads2, widths2, height=6)
        frame2.pack(fill="both", expand=True)
        self.summary2 = ttk.Label(body2, text="", style="Body.TLabel")
        self.summary2.pack(anchor="e", pady=(8, 0))
        self.notes_label = ttk.Label(body2, text="", style="Error.TLabel", justify="right", wraplength=900)
        self.notes_label.pack(anchor="e")

        tab3 = ttk.Frame(self.notebook)
        self.notebook.add(tab3, text="  ۳) برنامه هفتگی  ")
        card3, body3 = panel(tab3, "🗓  برنامه هفتگی نهایی")
        card3.pack(fill="both", expand=True, pady=(8, 0))
        self.timetable = TimetableCanvas(body3)
        self.timetable.pack(fill="both", expand=True)

    def _build_log_panel(self):
        card, body = panel(self, "🖥️  گزارش اجرای برنامه")
        card.pack(fill="x", pady=(0, 4))
        self.log_widget = tk.Text(body, height=5, bg="#0e1013", fg="#a9e5b8", insertbackground=P.TEXT_PRIMARY,
                                  relief="flat", font=("Consolas", 9), wrap="word", state="disabled")
        self.log_widget.pack(fill="both", expand=True)

    def on_show(self):
        if self.student_combo is not None:
            rows = db.query("SELECT id, student_no || ' - ' || first_name || ' ' || last_name FROM students "
                            "ORDER BY student_no")
            self.student_combo.set_pairs([(r[0], r[1]) for r in rows])
            if self.student_combo.value() is None and rows:
                self.student_combo.set_value(rows[0][0])
        sems = db.query("SELECT id, title FROM semesters ORDER BY year DESC, term DESC")
        self.semester_combo.set_pairs([(r[0], r[1]) for r in sems])
        if self.semester_combo.value() is None:
            cur = db.current_semester()
            if cur:
                self.semester_combo.set_value(cur["id"])
        self.refresh_special_courses()

    def refresh_special_courses(self):
        student_id = self._selected_student_id()
        student = db.query_one("SELECT major_id FROM students WHERE id=?", (student_id,)) if student_id else None
        if student is None:
            self.project_combo.set_pairs([])
            self.internship_combo.set_pairs([])
            self.project_combo.set_code(None)
            self.internship_combo.set_code(None)
            return
        major = db.query_one(
            "SELECT pc.code AS pcode, ic.code AS icode FROM majors m LEFT JOIN courses pc ON pc.id = m.project_course_id "
            "LEFT JOIN courses ic ON ic.id = m.internship_course_id WHERE m.id=?", (student["major_id"],))
        rows = db.query("SELECT c.code, c.code || ' - ' || c.name FROM curriculum cu JOIN courses c ON c.id = cu.course_id "
                        "WHERE cu.major_id=? ORDER BY c.code", (student["major_id"],))
        pairs = [(r[0], r[1]) for r in rows]
        self.project_combo.set_pairs(pairs)
        self.internship_combo.set_pairs(pairs)
        self.project_combo.set_code(major["pcode"] if major else None)
        self.internship_combo.set_code(major["icode"] if major else None)

    def _selected_student_id(self):
        if self.student_combo is not None:
            return self.student_combo.value()
        return self.student_id

    def _on_run_clicked(self):
        student_id = self._selected_student_id()
        semester_id = self.semester_combo.value()
        if student_id is None:
            messagebox.showwarning("خطا", "لطفاً دانشجو را انتخاب کنید.", parent=self.winfo_toplevel())
            return
        if semester_id is None:
            messagebox.showwarning("خطا", "لطفاً نیمسال هدف را انتخاب کنید.", parent=self.winfo_toplevel())
            return
        try:
            project_code = self.project_combo.code()
            internship_code = self.internship_combo.code()
        except ValueError as exc:
            messagebox.showwarning("خطا", str(exc), parent=self.winfo_toplevel())
            return
        self.run_button.configure(state="disabled")
        self.register_button.configure(state="disabled")
        self.open_folder_button.configure(state="disabled")
        self._clear_log()
        self._clear_table()
        self.progress.start(12)
        self.status_text.set("در حال پردازش... لطفاً صبر کنید")
        student = db.query_one("SELECT * FROM students WHERE id=?", (student_id,))
        semester = db.query_one("SELECT * FROM semesters WHERE id=?", (semester_id,))
        args = (student, semester, project_code, internship_code, bool(self.only_offered.get()))
        threading.Thread(target=self._run_pipeline_safe, args=args, daemon=True).start()

    def _run_pipeline_safe(self, *args):
        old_stdout = sys.stdout
        sys.stdout = Tee(old_stdout, QueueStream(self.events))
        try:
            result = run_suggestion(*args)
        except Exception as exc:
            self.events.put(("fail", f"خطا در اجرای پردازش:\n{exc}\n\n{traceback.format_exc()}"))
        else:
            result["student_id"] = args[0]["id"]
            result["semester_id"] = args[1]["id"]
            self.events.put(("done", result))
        finally:
            sys.stdout = old_stdout

    def _on_run_finished(self, result):
        self.result = result
        self.output_dir = result["output_dir"]
        self._populate(result)
        self.progress.stop()
        self.run_button.configure(state="normal")
        self.open_folder_button.configure(state="normal")
        if result["chosen"]:
            self.register_button.configure(state="normal")
        self.status_text.set("پردازش با موفقیت به پایان رسید ✅")
        self.notebook.select(1)

    def _on_run_failed(self, error_text):
        self.progress.stop()
        self.run_button.configure(state="normal")
        self.status_text.set("خطا در اجرای پردازش ❌")
        messagebox.showerror("خطا", error_text, parent=self.winfo_toplevel())

    def _populate(self, result):
        self._clear_table()
        fill_tree(self.tree, result["stage1_rows"])
        self.summary_label.configure(
            text=f"مجموع واحدهای پیشنهادی: {result['stage1_units']}   |   شماره ترم پیشنهادی: {result['term_index']}")
        pool = sorted(result["chosen"] + result["registered"], key=lambda o: (o.day, o.start))
        fill_tree(self.tree2, [offering_row(o) for o in pool])
        stats = result["stats"]
        self.total_units_var.set(f"مجموع واحدهای انتخاب‌شده: {stats['units']}")
        self.summary2.configure(
            text=f"مجموع واحد: {stats['units']}   |   تعداد روزهای حضور: {stats['days']}   |   "
                 f"تعداد تداخل: {stats['conflicts']}   |   حداکثر واحد مجاز: {stats['max_units']}")
        notes = []
        for name, reason in result["dropped"]:
            notes.append(f"حذف شد: {name} ({reason})")
        notes.extend(f"ناموجود: {n}" for n in result["unoffered"])
        self.notes_label.configure(text="\n".join(notes))
        self.timetable.set_items(pool)
        if not result["stage1_rows"]:
            self.summary_label.configure(text="هیچ درس واجد شرایطی برای پیشنهاد یافت نشد.")
            self.total_units_var.set("مجموع واحدهای انتخاب‌شده: 0")

    def _on_register_clicked(self):
        if not self.result or not self.result["chosen"]:
            return
        if not messagebox.askyesno("تأیید ثبت‌نام", "کلاس‌های پیشنهادی برای دانشجو ثبت‌نام شوند؟",
                                   parent=self.winfo_toplevel()):
            return
        student_id = self.result["student_id"]
        errors = []
        done = []
        for o in self.result["chosen"]:
            try:
                registration.register(student_id, o.id, enforce_permissions=not self.session.is_admin)
                done.append(o)
            except ValueError as exc:
                errors.append(f"{o.name}: {exc}")
        if done:
            stats = self.result["stats"]
            registration.save_plan(student_id, self.result["semester_id"], done,
                                   sum(o.units for o in done), stats["days"], stats["fitness"])
        message = f"{len(done)} درس ثبت‌نام شد."
        if errors:
            message += "\n\nموارد ناموفق:\n" + "\n".join(errors)
            messagebox.showwarning("نتیجه ثبت‌نام", message, parent=self.winfo_toplevel())
        else:
            messagebox.showinfo("نتیجه ثبت‌نام", message, parent=self.winfo_toplevel())
        self.register_button.configure(state="disabled")
        self.status_text.set("ثبت‌نام نهایی انجام شد ✅")

    def _clear_table(self):
        self.tree.delete(*self.tree.get_children())
        self.tree2.delete(*self.tree2.get_children())
        self.summary_label.configure(text="مجموع واحدهای پیشنهادی: —")
        self.summary2.configure(text="")
        self.notes_label.configure(text="")
        self.total_units_var.set("مجموع واحدهای انتخاب‌شده: —")
        self.timetable.set_items([])

    def _clear_log(self):
        self.log_widget.configure(state="normal")
        self.log_widget.delete("1.0", "end")
        self.log_widget.configure(state="disabled")

    def _on_clear_all_clicked(self):
        self.refresh_special_courses()
        self._clear_table()
        self._clear_log()
        self.result = None
        self.output_dir = None
        self.register_button.configure(state="disabled")
        self.open_folder_button.configure(state="disabled")
        self.status_text.set("همه قسمت‌ها پاک شدند")

    def _open_output_folder(self):
        output_dir = self.output_dir
        if not output_dir or not os.path.isdir(output_dir):
            messagebox.showinfo("توجه", "پوشهٔ خروجی هنوز ایجاد نشده است.", parent=self.winfo_toplevel())
            return
        try:
            system_name = platform.system()
            if system_name == "Windows":
                os.startfile(output_dir)
            elif system_name == "Darwin":
                subprocess.Popen(["open", output_dir])
            else:
                subprocess.Popen(["xdg-open", output_dir])
        except Exception as exc:
            messagebox.showerror("خطا", f"امکان باز کردن پوشه وجود نداشت:\n{exc}", parent=self.winfo_toplevel())
