import os
import tkinter as tk
from tkinter import ttk

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
os.chdir(BASE_DIR)

from course_selector import db
from course_selector.ui_theme import P, apply_style, FONT, FONT_BOLD
from course_selector.ui_auth import LoginFrame, ChangePasswordDialog
from course_selector.ui_home import HomeFrame
from course_selector.ui_suggestion import SuggestionFrame
from course_selector.ui_registration import RegistrationFrame
from course_selector.ui_transcript import TranscriptFrame
from course_selector.ui_evaluation import EvaluationFrame
from course_selector import ui_forms


class NavButton(tk.Frame):
    def __init__(self, parent, text, command):
        super().__init__(parent, bg=P.BG_PANEL, cursor="hand2")
        self.command = command
        self.active = False
        self.bar = tk.Frame(self, bg=P.BG_PANEL, width=4)
        self.bar.pack(side="right", fill="y")
        self.label = tk.Label(self, text=text, bg=P.BG_PANEL, fg=P.TEXT_SECOND, font=(FONT, 10),
                              anchor="e", padx=14, pady=8)
        self.label.pack(side="right", fill="x", expand=True)
        for w in (self, self.label):
            w.bind("<Enter>", lambda e: self._paint(True))
            w.bind("<Leave>", lambda e: self._paint(False))
            w.bind("<Button-1>", lambda e: self.command())

    def _paint(self, hover):
        if self.active:
            bg, fg, bar = P.BG_PANEL_ALT, P.ACCENT_HOVER, P.ACCENT
        elif hover:
            bg, fg, bar = P.BG_PANEL_ALT, P.TEXT_PRIMARY, P.BG_PANEL_ALT
        else:
            bg, fg, bar = P.BG_PANEL, P.TEXT_SECOND, P.BG_PANEL
        self.configure(bg=bg)
        self.label.configure(bg=bg, fg=fg, font=(FONT_BOLD if self.active else FONT, 10))
        self.bar.configure(bg=bar)

    def set_active(self, active):
        self.active = active
        self._paint(False)


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("سامانه هوشمند پیشنهاد دروس ترم آینده")
        self.geometry("1320x820")
        self.minsize(1100, 720)
        self.configure(bg=P.BG_APP)
        apply_style(self)
        self.session = None
        self.pages = {}
        self.nav_buttons = {}
        self.current_key = None
        self.current_frame = None
        self.show_login()

    def clear_root(self):
        for w in self.winfo_children():
            w.destroy()
        self.pages = {}
        self.nav_buttons = {}
        self.current_key = None
        self.current_frame = None

    def show_login(self):
        self.clear_root()
        self.session = None
        login = LoginFrame(self, self.on_login)
        login.pack(fill="both", expand=True)

    def on_login(self, session):
        self.session = session
        self.build_shell()

    def menu_items(self):
        s = self.session
        items = [("home", "🏠  صفحه اصلی", lambda p: HomeFrame(p, s))]
        if not s.is_admin:
            items += [
                ("suggest", "🧬  پیشنهاد هوشمند دروس", lambda p: SuggestionFrame(p, s)),
                ("register", "📝  ثبت‌نام و انتخاب واحد", lambda p: RegistrationFrame(p, s)),
                ("transcript", "📄  کارنامه من", lambda p: TranscriptFrame(p, s)),
            ]
        else:
            if s.can("registrations"):
                items += [
                    ("suggest", "🧬  پیشنهاد هوشمند دروس", lambda p: SuggestionFrame(p, s)),
                    ("register", "📝  ثبت‌نام و انتخاب واحد", lambda p: RegistrationFrame(p, s)),
                ]
            if s.can("transcripts"):
                items.append(("transcript", "📄  کارنامه دانشجویان", lambda p: TranscriptFrame(p, s)))
        items.append(("evaluation", "⭐  ارزیابی اساتید", lambda p: EvaluationFrame(p, s)))
        if s.is_admin:
            admin_pages = [
                ("offerings", "offerings", "🏫  ارائه دروس در نیمسال", ui_forms.build_offerings),
                ("curriculum", "curriculum", "🗂  چارت درسی", ui_forms.build_curriculum),
                ("courses", "courses", "📚  دروس", ui_forms.build_courses),
                ("semesters", "semesters", "🗓  نیمسال‌ها", ui_forms.build_semesters),
                ("instructors", "instructors", "👨‍🏫  اساتید", ui_forms.build_instructors),
                ("students", "students", "🧑‍🎓  دانشجویان", ui_forms.build_students),
                ("majors", "majors", "🎓  رشته‌ها", ui_forms.build_majors),
                ("universities", "universities", "🏛  دانشگاه‌ها", ui_forms.build_universities),
                ("admins", "admins", "🛡  مدیران سیستم", ui_forms.build_admins),
            ]
            for key, perm, title, factory in admin_pages:
                if s.can(perm):
                    items.append((key, title, lambda p, f=factory: f(p, s)))
            if s.can("admins"):
                items.append(("settings", "⚙️  تنظیمات", lambda p: ui_forms.SettingsFrame(p, s)))
        return items

    def build_shell(self):
        self.clear_root()
        shell = tk.Frame(self, bg=P.BG_APP)
        shell.pack(fill="both", expand=True)

        side = tk.Frame(shell, bg=P.BG_PANEL, width=250, highlightbackground=P.BORDER, highlightthickness=1)
        side.pack(side="right", fill="y")
        side.pack_propagate(False)
        tk.Label(side, text="🎓 سامانه انتخاب واحد", bg=P.BG_PANEL, fg=P.TEXT_PRIMARY,
                 font=(FONT_BOLD, 13), pady=16).pack(fill="x")
        who = tk.Frame(side, bg=P.BG_PANEL_ALT)
        who.pack(fill="x", padx=12, pady=(0, 10))
        tk.Label(who, text=self.session.display_name, bg=P.BG_PANEL_ALT, fg=P.TEXT_PRIMARY,
                 font=(FONT_BOLD, 10), anchor="e", padx=10, pady=(8)).pack(fill="x")
        tk.Label(who, text="مدیر سیستم" if self.session.is_admin else "دانشجو", bg=P.BG_PANEL_ALT,
                 fg=P.TEXT_MUTED, font=(FONT, 9), anchor="e", padx=10).pack(fill="x", pady=(0, 8))

        nav = tk.Frame(side, bg=P.BG_PANEL)
        nav.pack(fill="both", expand=True)
        for key, title, factory in self.menu_items():
            btn = NavButton(nav, title, lambda k=key, f=factory: self.navigate(k, f))
            btn.pack(fill="x")
            self.nav_buttons[key] = btn

        bottom = tk.Frame(side, bg=P.BG_PANEL)
        bottom.pack(fill="x", side="bottom", pady=10, padx=12)
        ttk.Button(bottom, text="🔑  تغییر رمز عبور",
                   command=lambda: ChangePasswordDialog(self, self.session)).pack(fill="x", pady=(0, 6))
        ttk.Button(bottom, text="🚪  خروج از حساب", style="Danger.TButton", command=self.show_login).pack(fill="x")

        self.content = ttk.Frame(shell, padding=18)
        self.content.pack(side="left", fill="both", expand=True)
        first = self.menu_items()[0]
        self.navigate(first[0], first[2])

    def navigate(self, key, factory):
        if self.current_frame is not None:
            self.current_frame.pack_forget()
        if key not in self.pages:
            self.pages[key] = factory(self.content)
        frame = self.pages[key]
        frame.pack(fill="both", expand=True)
        if self.current_key != key and hasattr(frame, "on_show"):
            frame.on_show()
        self.current_frame = frame
        self.current_key = key
        for k, b in self.nav_buttons.items():
            b.set_active(k == key)


if __name__ == "__main__":
    db.init_database()
    App().mainloop()
