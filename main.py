import os
import re
import sys
import random
import shutil
import platform
import subprocess
import threading
import traceback
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

import numpy as np


from course_selector.parsers import parse_courses, parse_transcript
from course_selector.student_profile import StudentProfile
from course_selector.eligibility import EligibilityChecker
from course_selector.genetic_algorithm import GeneticAlgorithm
from course_selector.config import compute_max_units
from course_selector.reporting import (
    print_transcript_analysis,
    print_eligible_candidates,
    print_suggested_selection,
)
from course_selector.visualization import plot_all


class DarkPalette:
    BG_APP        = "#121417"   
    BG_PANEL      = "#191c20"   
    BG_PANEL_ALT  = "#1f2329"   
    BG_INPUT      = "#22262c"   
    BORDER        = "#2b3036"   
    BORDER_SOFT   = "#242830"

    TEXT_PRIMARY  = "#eef1f5"
    TEXT_SECOND   = "#9aa4b2"
    TEXT_MUTED    = "#6b7280"

    ACCENT        = "#5b8cff"   
    ACCENT_HOVER  = "#7aa2ff"
    ACCENT_DARK   = "#3f66cc"

    SUCCESS       = "#3ddc97"
    WARNING       = "#f5b942"
    DANGER        = "#ef5b6b"

    SELECT_BG     = "#28407a"
    ROW_ODD       = "#1a1d22"
    ROW_EVEN      = "#1f2329"


P = DarkPalette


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


class TextWidgetStream:
    def __init__(self, widget: tk.Text):
        self.widget = widget

    def write(self, data):
        def _append():
            self.widget.configure(state="normal")
            self.widget.insert("end", data)
            self.widget.see("end")
            self.widget.configure(state="disabled")
        try:
            self.widget.after(0, _append)
        except Exception:
            pass

    def flush(self):
        pass


class CourseSelectorApp(tk.Tk):

    def __init__(self):
        super().__init__()
        self.title("سامانه هوشمند پیشنهاد دروس ترم آینده")
        self.geometry("1180x760")
        self.minsize(1020, 680)
        self.configure(bg=P.BG_APP)

        
        self.karname_path = tk.StringVar()
        self.courses_path = tk.StringVar()
        self.project_course_id = tk.StringVar()
        self.internship_course_id = tk.StringVar()
        self.status_text = tk.StringVar(value="آماده")

        self._build_style()
        self._build_layout()

    
    def _build_style(self):
        style = ttk.Style(self)
        style.theme_use("clam")

        default_font = ("Segoe UI", 10)
        title_font = ("Segoe UI Semibold", 13)
        header_font = ("Segoe UI Semibold", 11)

        style.configure(".", background=P.BG_APP, foreground=P.TEXT_PRIMARY,
                         font=default_font, bordercolor=P.BORDER, focuscolor=P.ACCENT)

        style.configure("TFrame", background=P.BG_APP)
        style.configure("Panel.TFrame", background=P.BG_PANEL)

        style.configure("Title.TLabel", background=P.BG_APP, foreground=P.TEXT_PRIMARY,
                         font=title_font)
        style.configure("Section.TLabel", background=P.BG_PANEL, foreground=P.ACCENT_HOVER,
                         font=header_font)
        style.configure("Body.TLabel", background=P.BG_PANEL, foreground=P.TEXT_SECOND,
                         font=default_font)
        style.configure("Muted.TLabel", background=P.BG_APP, foreground=P.TEXT_MUTED,
                         font=("Segoe UI", 9))
        style.configure("Status.TLabel", background=P.BG_APP, foreground=P.SUCCESS,
                         font=("Segoe UI", 9, "italic"))

        
        style.configure("TButton", background=P.BG_INPUT, foreground=P.TEXT_PRIMARY,
                         padding=(12, 8), borderwidth=0, relief="flat", font=default_font)
        style.map("TButton",
                  background=[("active", P.BORDER), ("pressed", P.BORDER)],
                  foreground=[("disabled", P.TEXT_MUTED)])

        style.configure("Accent.TButton", background=P.ACCENT, foreground="#0b0d10",
                         padding=(16, 10), borderwidth=0, font=("Segoe UI Semibold", 11))
        style.map("Accent.TButton",
                  background=[("active", P.ACCENT_HOVER), ("pressed", P.ACCENT_DARK),
                              ("disabled", P.BORDER)],
                  foreground=[("disabled", P.TEXT_MUTED)])

        
        style.configure("TEntry", fieldbackground=P.BG_INPUT, background=P.BG_INPUT,
                         foreground=P.TEXT_PRIMARY, insertcolor=P.TEXT_PRIMARY,
                         bordercolor=P.BORDER, lightcolor=P.BORDER, darkcolor=P.BORDER,
                         padding=8, relief="flat")
        style.map("TEntry", bordercolor=[("focus", P.ACCENT)])

        
        style.configure("TProgressbar", background=P.ACCENT, troughcolor=P.BG_INPUT,
                         bordercolor=P.BG_INPUT, lightcolor=P.ACCENT, darkcolor=P.ACCENT,
                         thickness=8)

        
        style.configure("Treeview",
                         background=P.ROW_EVEN,
                         fieldbackground=P.ROW_EVEN,
                         foreground=P.TEXT_PRIMARY,
                         rowheight=28,
                         borderwidth=0,
                         font=default_font)
        style.map("Treeview",
                  background=[("selected", P.SELECT_BG)],
                  foreground=[("selected", P.TEXT_PRIMARY)])

        style.configure("Treeview.Heading",
                         background=P.BG_PANEL_ALT,
                         foreground=P.ACCENT_HOVER,
                         font=("Segoe UI Semibold", 10),
                         relief="flat",
                         padding=8)
        style.map("Treeview.Heading", background=[("active", P.BG_PANEL_ALT)])

        
        style.configure("Vertical.TScrollbar", background=P.BG_INPUT, troughcolor=P.BG_APP,
                         bordercolor=P.BG_APP, arrowcolor=P.TEXT_SECOND, relief="flat")
        style.map("Vertical.TScrollbar", background=[("active", P.BORDER)])

        style.configure("Horizontal.TScrollbar", background=P.BG_INPUT, troughcolor=P.BG_APP,
                         bordercolor=P.BG_APP, arrowcolor=P.TEXT_SECOND, relief="flat")

    
    def _build_layout(self):
        outer = ttk.Frame(self, padding=18)
        outer.pack(fill="both", expand=True)

        
        header = ttk.Frame(outer)
        header.pack(fill="x", pady=(0, 14))
        ttk.Label(header, text="سامانه هوشمند پیشنهاد دروس ترم آینده 🎓",
                  style="Title.TLabel").pack(side="right")
        ttk.Label(header, text="مبتنی بر الگوریتم ژنتیک", style="Muted.TLabel").pack(
            side="right", padx=(0, 12))

        
        body = ttk.Frame(outer)
        body.pack(fill="both", expand=True)

        self._build_input_panel(body)
        self._build_action_bar(body)
        self._build_table_panel(body)
        self._build_log_panel(body)
        self._build_status_bar(outer)

    
    def _panel(self, parent, title):
        card = tk.Frame(parent, bg=P.BG_PANEL, highlightbackground=P.BORDER,
                         highlightthickness=1, bd=0)
        head = tk.Frame(card, bg=P.BG_PANEL)
        head.pack(fill="x", padx=16, pady=(12, 4))
        ttk.Label(head, text=title, style="Section.TLabel").pack(anchor="e")
        body = tk.Frame(card, bg=P.BG_PANEL)
        body.pack(fill="both", expand=True, padx=16, pady=(0, 14))
        return card, body

    
    def _build_input_panel(self, parent):
        grid = ttk.Frame(parent)
        grid.pack(fill="x", pady=(0, 12))
        grid.columnconfigure(0, weight=1)
        grid.columnconfigure(1, weight=1)

        
        card1, body1 = self._panel(grid, "فایل کارنامه دانشجو (.txt) 📄")
        card1.grid(row=0, column=1, sticky="nsew", padx=(0, 8), pady=4)
        self._build_file_row(body1, self.karname_path, self._browse_karname)

        
        card2, body2 = self._panel(grid, "فایل کل دروس رشته (.txt) 📚")
        card2.grid(row=0, column=0, sticky="nsew", padx=(8, 0), pady=4)
        self._build_file_row(body2, self.courses_path, self._browse_courses)

        
        card3, body3 = self._panel(grid, "شناسه دروس ویژه 🔢")
        card3.grid(row=1, column=0, columnspan=2, sticky="nsew", pady=4)

        row = ttk.Frame(body3, style="Panel.TFrame")
        row.pack(fill="x")
        row.columnconfigure(0, weight=1)
        row.columnconfigure(1, weight=1)

        
        project_col = tk.Frame(row, bg=P.BG_PANEL)
        project_col.grid(row=0, column=1, sticky="ew", padx=(8, 0), pady=6)
        ttk.Label(project_col, text=":شناسه درس پروژه", style="Body.TLabel").pack(
            anchor="e", pady=(0, 4))
        ttk.Entry(project_col, textvariable=self.project_course_id,
                  justify="center").pack(fill="x")

        
        internship_col = tk.Frame(row, bg=P.BG_PANEL)
        internship_col.grid(row=0, column=0, sticky="ew", padx=(0, 8), pady=6)
        ttk.Label(internship_col, text=":شناسه درس کارآموزی", style="Body.TLabel").pack(
            anchor="e", pady=(0, 4))
        ttk.Entry(internship_col, textvariable=self.internship_course_id,
                  justify="center").pack(fill="x")

    def _build_file_row(self, parent, var, command):
        row = tk.Frame(parent, bg=P.BG_PANEL)
        row.pack(fill="x")
        entry = ttk.Entry(row, textvariable=var, state="readonly")
        entry.pack(side="right", fill="x", expand=True, padx=(0, 8))
        ttk.Button(row, text="انتخاب فایل...", command=command).pack(side="right")

    
    def _build_action_bar(self, parent):
        bar = ttk.Frame(parent)
        bar.pack(fill="x", pady=(4, 14))

        self.run_button = ttk.Button(bar, text="▶  اجرای پیشنهاد دروس",
                                      style="Accent.TButton", command=self._on_run_clicked)
        self.run_button.pack(side="right")

        self.open_folder_button = ttk.Button(bar, text="📂  باز کردن پوشه خروجی",
                                              command=self._on_open_output_clicked,
                                              state="disabled")
        self.open_folder_button.pack(side="right", padx=(0, 10))

        self.clear_button = ttk.Button(bar, text="🗑  پاک کردن همه",
                                        command=self._on_clear_all_clicked)
        self.clear_button.pack(side="right", padx=(0, 10))

        self.progress = ttk.Progressbar(bar, mode="indeterminate", length=200)
        self.progress.pack(side="left", padx=(0, 14))

        self.total_units_var = tk.StringVar(value="مجموع واحدهای انتخاب‌شده: —")
        total_units_badge = tk.Frame(bar, bg=P.BG_INPUT, highlightbackground=P.BORDER,
                                      highlightthickness=1)
        total_units_badge.pack(side="left")
        ttk.Label(total_units_badge, textvariable=self.total_units_var,
                  background=P.BG_INPUT, foreground=P.SUCCESS,
                  font=("Segoe UI Semibold", 10), padding=(12, 6)).pack()

    
    def _build_table_panel(self, parent):
        card, body = self._panel(parent, "✅  دروس پیشنهادی برای ترم آینده")
        card.pack(fill="both", expand=True, pady=(0, 12))

        columns = ("code", "name", "units", "ctype", "avg")
        headings = {
            "code": "کد درس",
            "name": "نام درس",
            "units": "تعداد واحد",
            "ctype": "نوع درس",
            "avg": "میانگین دروس مشابه قبلی",
        }
        widths = {"code": 100, "name": 320, "units": 90, "ctype": 140, "avg": 220}

        table_frame = tk.Frame(body, bg=P.BG_PANEL)
        table_frame.pack(fill="both", expand=True)

        vsb = ttk.Scrollbar(table_frame, orient="vertical")
        hsb = ttk.Scrollbar(table_frame, orient="horizontal")

        self.tree = ttk.Treeview(table_frame, columns=columns, show="headings",
                                  yscrollcommand=vsb.set, xscrollcommand=hsb.set, height=10)
        for col in columns:
            self.tree.heading(col, text=headings[col], anchor="center")
            self.tree.column(col, width=widths[col], anchor="center")

        vsb.configure(command=self.tree.yview)
        hsb.configure(command=self.tree.xview)

        self.tree.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")
        hsb.grid(row=1, column=0, sticky="ew")
        table_frame.rowconfigure(0, weight=1)
        table_frame.columnconfigure(0, weight=1)

        self.tree.tag_configure("odd", background=P.ROW_ODD)
        self.tree.tag_configure("even", background=P.ROW_EVEN)

        
        self.summary_label = ttk.Label(body, text="مجموع واحدهای پیشنهادی: —",
                                        style="Body.TLabel")
        self.summary_label.pack(anchor="e", pady=(8, 0))

    
    def _build_log_panel(self, parent):
        card, body = self._panel(parent, "🖥️  گزارش اجرای برنامه")
        card.pack(fill="both", expand=False, pady=(0, 4))

        self.log_widget = tk.Text(body, height=8, bg="#0e1013", fg="#a9e5b8",
                                   insertbackground=P.TEXT_PRIMARY, relief="flat",
                                   font=("Consolas", 9), wrap="word", state="disabled")
        self.log_widget.pack(fill="both", expand=True)

    
    def _build_status_bar(self, parent):
        bar = ttk.Frame(parent)
        bar.pack(fill="x", pady=(10, 0))
        ttk.Label(bar, textvariable=self.status_text, style="Status.TLabel").pack(side="right")

    
    def _browse_karname(self):
        path = filedialog.askopenfilename(
            title="انتخاب فایل کارنامه دانشجو",
            filetypes=[("Text Files", "*.txt"), ("All Files", "*.*")])
        if path:
            self.karname_path.set(path)

    def _browse_courses(self):
        path = filedialog.askopenfilename(
            title="انتخاب فایل کل دروس رشته",
            filetypes=[("Text Files", "*.txt"), ("All Files", "*.*")])
        if path:
            self.courses_path.set(path)

    
    def _on_run_clicked(self):
        if not self.karname_path.get():
            messagebox.showwarning("خطا", "لطفاً فایل کارنامه دانشجو را انتخاب کنید.")
            return
        if not self.courses_path.get():
            messagebox.showwarning("خطا", "لطفاً فایل کل دروس رشته را انتخاب کنید.")
            return

        self.run_button.configure(state="disabled")
        self.open_folder_button.configure(state="disabled")
        self._clear_log()
        self._clear_table()
        self.progress.start(12)
        self.status_text.set("در حال پردازش... لطفاً صبر کنید")

        thread = threading.Thread(target=self._run_pipeline_safe, daemon=True)
        thread.start()

    def _run_pipeline_safe(self):
        try:
            self._run_pipeline()
        except Exception as exc:
            err_text = f"خطا در اجرای پردازش:\n{exc}\n\n{traceback.format_exc()}"
            self.after(0, lambda: self._on_run_failed(err_text))
        else:
            self.after(0, self._on_run_finished)

    
    def _run_pipeline(self):
        stream = TextWidgetStream(self.log_widget)
        old_stdout = sys.stdout
        sys.stdout = Tee(old_stdout, stream)
        try:
            base_dir = os.path.dirname(os.path.abspath(__file__))

            courses = parse_courses(self.courses_path.get())
            student_id, semesters = parse_transcript(self.karname_path.get())
            profile = StudentProfile(student_id, semesters, courses)

            
            profile.project_course_id = self.project_course_id.get().strip() or None
            profile.internship_course_id = self.internship_course_id.get().strip() or None

            status = print_transcript_analysis(profile, student_id)
            checker = EligibilityChecker(courses, profile)
            candidates, required_map, maaref_set = checker.build()
            print_eligible_candidates(courses, candidates, required_map, student_id)

            max_units = compute_max_units(profile.gpa_total)
            near_grad = profile.progress_percent >= 75

            random.seed(42)
            np.random.seed(42)
            ga = GeneticAlgorithm(courses, candidates, required_map, maaref_set,
                                   max_units, profile.current_term, near_grad)
            best, best_hist, avg_hist, best_chrom_hist = ga.run()

            selected_codes = print_suggested_selection(profile, courses, candidates, best, student_id)

            self.output_dir = os.path.join(base_dir, str(student_id))
            output_png_path = os.path.join(self.output_dir, "داشبورد.png")
            plot_all(profile, courses, best_hist, avg_hist, best_chrom_hist, candidates, output_png_path)

            
            suggested_file = os.path.join(self.output_dir, "انتخاب_واحد_نهایی.txt")
            rows, total_units, term_index = self._parse_suggested_file(suggested_file)
            self.after(0, lambda: self._populate_table(rows, total_units, term_index))
        finally:
            sys.stdout = old_stdout

    
    @staticmethod
    def _parse_suggested_file(file_path):
        rows = []
        total_units = None
        term_index = None
        if not os.path.exists(file_path):
            return rows, total_units, term_index

        line_re = re.compile(
            r"^\s*(?P<code>\S+)\s*\|\s*(?P<name>.*?)\s*\|\s*(?P<units>[\d.]+)\s*units\s*\|"
            r"\s*(?P<ctype>.*?)\s*\|\s*Previous Similar Course Average:\s*(?P<avg>\S+)\s*$"
        )
        with open(file_path, "r", encoding="utf-8") as f:
            for raw_line in f:
                line = raw_line.rstrip("\n")
                m = line_re.match(line)
                if m:
                    rows.append((
                        m.group("code"),
                        m.group("name"),
                        m.group("units"),
                        m.group("ctype"),
                        m.group("avg"),
                    ))
                elif line.startswith("Total Suggested Units:"):
                    total_units = line.split(":", 1)[1].strip()
                elif line.startswith("Suggested Term Index:"):
                    term_index = line.split(":", 1)[1].strip()
        return rows, total_units, term_index

    
    def _populate_table(self, rows, total_units, term_index):
        self._clear_table()
        for i, row in enumerate(rows):
            tag = "even" if i % 2 == 0 else "odd"
            self.tree.insert("", "end", values=row, tags=(tag,))

        summary = f"مجموع واحدهای پیشنهادی: {total_units or '—'}"
        if term_index:
            summary += f"   |   شماره ترم پیشنهادی: {term_index}"
        self.summary_label.configure(text=summary)
        self.total_units_var.set(f"مجموع واحدهای انتخاب‌شده: {total_units or '—'}")

        if not rows:
            self.summary_label.configure(
                text="هیچ درس واجد شرایطی برای پیشنهاد یافت نشد.")
            self.total_units_var.set("مجموع واحدهای انتخاب‌شده: 0")

    def _clear_table(self):
        for item in self.tree.get_children():
            self.tree.delete(item)
        self.summary_label.configure(text="مجموع واحدهای پیشنهادی: —")
        self.total_units_var.set("مجموع واحدهای انتخاب‌شده: —")

    def _clear_log(self):
        self.log_widget.configure(state="normal")
        self.log_widget.delete("1.0", "end")
        self.log_widget.configure(state="disabled")

    def _on_clear_all_clicked(self):
        self.karname_path.set("")
        self.courses_path.set("")
        self.project_course_id.set("")
        self.internship_course_id.set("")
        self._clear_table()
        self._clear_log()
        self.output_dir = None
        self.open_folder_button.configure(state="disabled")
        self.status_text.set("همه قسمت‌ها پاک شدند")

    
    def _on_run_finished(self):
        self.progress.stop()
        self.run_button.configure(state="normal")
        self.open_folder_button.configure(state="normal")
        self.status_text.set("پردازش با موفقیت به پایان رسید ✅")

        
        self._open_output_folder()

    def _on_run_failed(self, error_text):
        self.progress.stop()
        self.run_button.configure(state="normal")
        self.status_text.set("خطا در اجرای پردازش ❌")
        messagebox.showerror("خطا", error_text)

    
    def _on_open_output_clicked(self):
        self._open_output_folder()

    def _open_output_folder(self):
        output_dir = getattr(self, "output_dir", None)
        if not output_dir or not os.path.isdir(output_dir):
            messagebox.showinfo("توجه", "پوشهٔ خروجی هنوز ایجاد نشده است.")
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
            messagebox.showerror("خطا", f"امکان باز کردن پوشه وجود نداشت:\n{exc}")


if __name__ == "__main__":
    app = CourseSelectorApp()
    app.mainloop()
