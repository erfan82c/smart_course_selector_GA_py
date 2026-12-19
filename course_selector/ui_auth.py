import re
import tkinter as tk
from tkinter import ttk, messagebox

from course_selector import db
from course_selector.ui_theme import P, panel, field_label, ComboMap, FONT, FONT_BOLD

MAJOR_SQL = ("SELECT m.id, u.name || ' - ' || m.name || ' (' || m.degree || ')' FROM majors m "
             "JOIN universities u ON u.id = m.university_id ORDER BY u.name, m.name")


class LoginFrame(ttk.Frame):
    def __init__(self, parent, on_login):
        super().__init__(parent)
        self.on_login = on_login
        self.username = tk.StringVar()
        self.password = tk.StringVar()
        self.error = tk.StringVar()

        center = tk.Frame(self, bg=P.BG_APP)
        center.place(relx=0.5, rely=0.5, anchor="center")
        ttk.Label(center, text="🎓", background=P.BG_APP, font=(FONT, 40)).pack()
        ttk.Label(center, text="سامانه هوشمند انتخاب واحد", style="Heading.TLabel").pack(pady=(4, 0))
        ttk.Label(center, text="مبتنی بر الگوریتم ژنتیک", style="Muted.TLabel").pack(pady=(0, 16))

        card = tk.Frame(center, bg=P.BG_PANEL, highlightbackground=P.BORDER, highlightthickness=1)
        card.pack()
        inner = tk.Frame(card, bg=P.BG_PANEL)
        inner.pack(padx=34, pady=28)
        ttk.Label(inner, text="ورود به حساب کاربری", style="Section.TLabel").pack(anchor="e", pady=(0, 12))
        field_label(inner, "نام کاربری (شماره دانشجویی برای دانشجو):").pack(anchor="e", pady=(0, 3))
        user_entry = ttk.Entry(inner, textvariable=self.username, justify="right", width=36)
        user_entry.pack(fill="x")
        field_label(inner, "رمز عبور:").pack(anchor="e", pady=(10, 3))
        pw_entry = ttk.Entry(inner, textvariable=self.password, justify="right", show="•", width=36)
        pw_entry.pack(fill="x")
        ttk.Label(inner, textvariable=self.error, style="Error.TLabel").pack(anchor="e", pady=(8, 0))
        ttk.Button(inner, text="ورود", style="Accent.TButton", command=self.login).pack(fill="x", pady=(10, 6))
        ttk.Button(inner, text="ثبت‌نام دانشجو / مدیر جدید", command=self.open_register).pack(fill="x")
        ttk.Label(inner, text="نمونه ورود مدیر: admin / admin123      نمونه ورود دانشجو: 401220101 / 123456",
                  style="PanelMuted.TLabel").pack(anchor="e", pady=(12, 0))
        user_entry.bind("<Return>", lambda e: pw_entry.focus_set())
        pw_entry.bind("<Return>", lambda e: self.login())
        user_entry.focus_set()

    def login(self):
        if not self.username.get().strip() or not self.password.get():
            self.error.set("نام کاربری و رمز عبور را وارد کنید.")
            return
        session, message = db.authenticate(self.username.get(), self.password.get())
        if session is None:
            self.error.set(message)
            return
        if session.is_admin and session.admin is None or (not session.is_admin and session.student is None):
            self.error.set("اطلاعات پروفایل این حساب کامل نیست.")
            return
        self.error.set("")
        self.password.set("")
        self.on_login(session)

    def open_register(self):
        RegisterDialog(self.winfo_toplevel())


class RegisterDialog(tk.Toplevel):
    def __init__(self, parent):
        super().__init__(parent)
        self.title("ثبت‌نام در سامانه")
        self.configure(bg=P.BG_APP)
        self.geometry("560x640")
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()
        self.vars = {k: tk.StringVar() for k in (
            "first", "last", "student_no", "national_id", "phone", "entry_year", "s_pass", "s_pass2",
            "full_name", "username", "a_pass", "a_pass2", "code")}
        self.vars["entry_year"].set("1405")

        wrap = ttk.Frame(self, padding=16)
        wrap.pack(fill="both", expand=True)
        ttk.Label(wrap, text="ثبت‌نام کاربر جدید", style="Title.TLabel").pack(anchor="e", pady=(0, 10))
        nb = ttk.Notebook(wrap)
        nb.pack(fill="both", expand=True)
        self._student_tab(nb)
        self._admin_tab(nb)

    def _entry(self, parent, label, key, secret=False):
        field_label(parent, label + ":").pack(anchor="e", pady=(8, 2))
        ttk.Entry(parent, textvariable=self.vars[key], justify="right", show="•" if secret else "").pack(fill="x")

    def _student_tab(self, nb):
        tab = tk.Frame(nb, bg=P.BG_PANEL)
        nb.add(tab, text="  دانشجو  ")
        inner = tk.Frame(tab, bg=P.BG_PANEL)
        inner.pack(fill="both", expand=True, padx=20, pady=10)
        self._entry(inner, "نام", "first")
        self._entry(inner, "نام خانوادگی", "last")
        self._entry(inner, "شماره دانشجویی (نام کاربری)", "student_no")
        self._entry(inner, "کد ملی", "national_id")
        self._entry(inner, "سال ورود", "entry_year")
        field_label(inner, "رشته:").pack(anchor="e", pady=(8, 2))
        self.major_combo = ComboMap(inner, width=40)
        self.major_combo.widget.pack(fill="x")
        self.major_combo.set_pairs([(r[0], r[1]) for r in db.query(MAJOR_SQL)])
        self._entry(inner, "رمز عبور", "s_pass", True)
        self._entry(inner, "تکرار رمز عبور", "s_pass2", True)
        ttk.Button(inner, text="ثبت‌نام دانشجو", style="Accent.TButton", command=self.register_student).pack(
            fill="x", pady=(14, 0))
        ttk.Label(inner, text="پس از ثبت‌نام، دسترسی انتخاب واحد باید توسط مدیر فعال شود.",
                  style="PanelMuted.TLabel").pack(anchor="e", pady=(6, 0))

    def _admin_tab(self, nb):
        tab = tk.Frame(nb, bg=P.BG_PANEL)
        nb.add(tab, text="  مدیر سیستم  ")
        inner = tk.Frame(tab, bg=P.BG_PANEL)
        inner.pack(fill="both", expand=True, padx=20, pady=10)
        self._entry(inner, "نام و نام خانوادگی", "full_name")
        self._entry(inner, "نام کاربری", "username")
        self._entry(inner, "رمز عبور", "a_pass", True)
        self._entry(inner, "تکرار رمز عبور", "a_pass2", True)
        self._entry(inner, "کد ثبت‌نام مدیر", "code", True)
        ttk.Button(inner, text="ثبت‌نام مدیر", style="Accent.TButton", command=self.register_admin).pack(
            fill="x", pady=(14, 0))
        ttk.Label(inner, text="سطح دسترسی مدیر جدید توسط مدیر ارشد تعیین می‌شود.",
                  style="PanelMuted.TLabel").pack(anchor="e", pady=(6, 0))

    def _warn(self, text):
        messagebox.showwarning("خطا", text, parent=self)

    def register_student(self):
        v = {k: x.get().strip() for k, x in self.vars.items()}
        if not (v["first"] and v["last"] and v["student_no"]):
            return self._warn("نام، نام خانوادگی و شماره دانشجویی الزامی است.")
        if self.major_combo.value() is None:
            return self._warn("رشته را انتخاب کنید.")
        if v["national_id"] and not re.fullmatch(r"\d{10}", v["national_id"]):
            return self._warn("کد ملی باید ۱۰ رقم باشد.")
        if not v["entry_year"].isdigit():
            return self._warn("سال ورود باید عدد باشد.")
        if len(self.vars["s_pass"].get()) < 4:
            return self._warn("رمز عبور باید حداقل ۴ کاراکتر باشد.")
        if self.vars["s_pass"].get() != self.vars["s_pass2"].get():
            return self._warn("رمز عبور و تکرار آن یکسان نیستند.")
        try:
            with db.transaction() as conn:
                uid = db.create_user(conn, v["student_no"], self.vars["s_pass"].get(), "student")
                conn.execute(
                    "INSERT INTO students(user_id, student_no, first_name, last_name, national_id, major_id, "
                    "entry_year, registration_allowed) VALUES(?,?,?,?,?,?,?,0)",
                    (uid, v["student_no"], v["first"], v["last"], v["national_id"] or None,
                     self.major_combo.value(), int(v["entry_year"])))
        except Exception as exc:
            if "UNIQUE" in str(exc):
                return self._warn("این شماره دانشجویی قبلاً ثبت‌نام شده است.")
            return self._warn(f"خطا در ثبت‌نام: {exc}")
        messagebox.showinfo("موفق", "ثبت‌نام انجام شد. اکنون می‌توانید وارد شوید.\n"
                                    "برای انتخاب واحد، مدیر باید دسترسی شما را فعال کند.", parent=self)
        self.destroy()

    def register_admin(self):
        v = {k: x.get().strip() for k, x in self.vars.items()}
        if not (v["full_name"] and v["username"]):
            return self._warn("نام و نام کاربری الزامی است.")
        if len(self.vars["a_pass"].get()) < 4:
            return self._warn("رمز عبور باید حداقل ۴ کاراکتر باشد.")
        if self.vars["a_pass"].get() != self.vars["a_pass2"].get():
            return self._warn("رمز عبور و تکرار آن یکسان نیستند.")
        if self.vars["code"].get() != db.get_setting("admin_register_code"):
            return self._warn("کد ثبت‌نام مدیر صحیح نیست.")
        try:
            with db.transaction() as conn:
                uid = db.create_user(conn, v["username"], self.vars["a_pass"].get(), "admin")
                conn.execute("INSERT INTO admins(user_id, full_name) VALUES(?,?)", (uid, v["full_name"]))
        except Exception as exc:
            if "UNIQUE" in str(exc):
                return self._warn("این نام کاربری قبلاً استفاده شده است.")
            return self._warn(f"خطا در ثبت‌نام: {exc}")
        messagebox.showinfo("موفق", "ثبت‌نام مدیر انجام شد. سطح دسترسی شما باید توسط مدیر ارشد تعیین شود.",
                            parent=self)
        self.destroy()


class ChangePasswordDialog(tk.Toplevel):
    def __init__(self, parent, session):
        super().__init__(parent)
        self.session = session
        self.title("تغییر رمز عبور")
        self.configure(bg=P.BG_APP)
        self.geometry("400x360")
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()
        self.vars = {k: tk.StringVar() for k in ("old", "new", "new2")}
        card, body = panel(self, "تغییر رمز عبور")
        card.pack(fill="both", expand=True, padx=16, pady=16)
        for key, label in (("old", "رمز فعلی"), ("new", "رمز جدید"), ("new2", "تکرار رمز جدید")):
            field_label(body, label + ":").pack(anchor="e", pady=(8, 2))
            ttk.Entry(body, textvariable=self.vars[key], show="•", justify="right").pack(fill="x")
        ttk.Button(body, text="ذخیره رمز جدید", style="Accent.TButton", command=self.save).pack(fill="x", pady=(16, 0))

    def save(self):
        session, _ = db.authenticate(self.session.username, self.vars["old"].get())
        if session is None:
            return messagebox.showwarning("خطا", "رمز فعلی صحیح نیست.", parent=self)
        if len(self.vars["new"].get()) < 4:
            return messagebox.showwarning("خطا", "رمز جدید باید حداقل ۴ کاراکتر باشد.", parent=self)
        if self.vars["new"].get() != self.vars["new2"].get():
            return messagebox.showwarning("خطا", "رمز جدید و تکرار آن یکسان نیستند.", parent=self)
        with db.transaction() as conn:
            db.set_password(conn, self.session.user_id, self.vars["new"].get())
        messagebox.showinfo("موفق", "رمز عبور تغییر کرد.", parent=self)
        self.destroy()
