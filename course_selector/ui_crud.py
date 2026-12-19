import re
import sqlite3
import tkinter as tk
from tkinter import ttk, messagebox

from course_selector import db
from course_selector.ui_theme import (
    P, panel, make_tree, fill_tree, field_label, page_header, ComboMap
)

TIME_RE = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")
DATE_RE = re.compile(r"^\d{4}/(0[1-9]|1[0-2])/(0[1-9]|[12]\d|3[01])$")


class Field:
    def __init__(self, name, label, kind="text", options=None, sql=None, required=True,
                 virtual=False, hint="", default=None, span=1):
        self.name = name
        self.label = label
        self.kind = kind
        self.options = options or []
        self.sql = sql
        self.required = required
        self.virtual = virtual
        self.hint = hint
        self.default = default
        self.span = span


def normalize_options(options):
    pairs = []
    for o in options:
        if isinstance(o, (tuple, list)):
            pairs.append((o[0], o[1]))
        else:
            pairs.append((o, o))
    return pairs


class CrudFrame(ttk.Frame):
    def __init__(self, parent, session, table, title, subtitle, fields, list_sql, columns,
                 order_by="id DESC", form_columns=3, validate=None, pre_save=None, post_save=None,
                 post_delete=None, load_extra=None, can_delete=True, can_insert=True):
        super().__init__(parent)
        self.session = session
        self.table = table
        self.fields = fields
        self.list_sql = list_sql
        self.columns = columns
        self.order_by = order_by
        self.form_columns = form_columns
        self.validate = validate
        self.pre_save = pre_save
        self.post_save = post_save
        self.post_delete = post_delete
        self.load_extra = load_extra
        self.can_delete = can_delete
        self.can_insert = can_insert
        self.selected_id = None
        self.widgets = {}
        self.fk_maps = {}
        self.search_var = tk.StringVar()
        self.status_var = tk.StringVar(value="")

        page_header(self, title, subtitle)
        self._build_search()
        self._build_table()
        self._build_form()
        self.on_show()
        self.clear_form()

    def _build_search(self):
        card, body = panel(self, "جستجو 🔎")
        card.pack(fill="x", pady=(0, 10))
        row = tk.Frame(body, bg=P.BG_PANEL)
        row.pack(fill="x")
        self.search_col = ComboMap(row, width=20)
        self.search_col.widget.pack(side="right", padx=(8, 0))
        self.search_col.set_pairs([(None, "همه ستون‌ها")] + [(c[0], c[1]) for c in self.columns])
        self.search_col.set_value(None)
        ttk.Button(row, text="جستجو", style="Accent.TButton", command=self.load_list).pack(side="right", padx=(8, 0))
        entry = ttk.Entry(row, textvariable=self.search_var, justify="right")
        entry.pack(side="right", fill="x", expand=True, padx=(8, 0))
        entry.bind("<Return>", lambda e: self.load_list())
        ttk.Button(row, text="نمایش همه", command=self._clear_search).pack(side="right")

    def _clear_search(self):
        self.search_var.set("")
        self.search_col.set_value(None)
        self.load_list()

    def _build_table(self):
        card, body = panel(self, "فهرست اطلاعات 📋")
        card.pack(fill="both", expand=True, pady=(0, 10))
        keys = [c[0] for c in self.columns]
        headings = {c[0]: c[1] for c in self.columns}
        widths = {c[0]: c[2] for c in self.columns}
        frame, self.tree = make_tree(body, keys, headings, widths, height=8)
        frame.pack(fill="both", expand=True)
        self.tree.bind("<<TreeviewSelect>>", self._on_select)
        self.count_label = ttk.Label(body, text="", style="PanelMuted.TLabel")
        self.count_label.pack(anchor="e", pady=(6, 0))

    def _build_form(self):
        card, body = panel(self, "فرم ثبت و ویرایش ✏️")
        card.pack(fill="x")
        grid = tk.Frame(body, bg=P.BG_PANEL)
        grid.pack(fill="x")
        n = self.form_columns
        for c in range(n):
            grid.columnconfigure(c, weight=1, uniform="f")
        row = 0
        slot = 0
        for f in self.fields:
            span = n if f.kind == "multi" else min(f.span, n)
            if slot + span > n:
                row += 1
                slot = 0
            col = n - slot - span
            cell = tk.Frame(grid, bg=P.BG_PANEL)
            cell.grid(row=row, column=col, columnspan=span, sticky="ew", padx=6, pady=4)
            label_text = f.label + (" *" if f.required and f.kind not in ("bool", "multi") else "")
            if f.hint:
                label_text += f"  ({f.hint})"
            if f.kind != "bool":
                field_label(cell, label_text + ":").pack(anchor="e", pady=(0, 3))
            self._make_widget(cell, f)
            slot += span
            if slot >= n:
                row += 1
                slot = 0

        buttons = tk.Frame(body, bg=P.BG_PANEL)
        buttons.pack(fill="x", pady=(10, 0))
        if self.can_insert:
            ttk.Button(buttons, text="➕  ثبت رکورد جدید", style="Accent.TButton",
                       command=self.insert).pack(side="right")
        self.save_btn = ttk.Button(buttons, text="💾  ذخیره تغییرات", style="Success.TButton",
                                   command=self.update, state="disabled")
        self.save_btn.pack(side="right", padx=(0, 8))
        if self.can_delete:
            self.delete_btn = ttk.Button(buttons, text="🗑  حذف", style="Danger.TButton",
                                         command=self.delete, state="disabled")
            self.delete_btn.pack(side="right", padx=(0, 8))
        ttk.Button(buttons, text="✖  پاک کردن فرم", command=self.clear_form).pack(side="right", padx=(0, 8))
        ttk.Label(buttons, textvariable=self.status_var, style="Body.TLabel").pack(side="left")

    def _make_widget(self, cell, f):
        if f.kind in ("text", "int", "float", "time", "date", "password"):
            var = tk.StringVar()
            entry = ttk.Entry(cell, textvariable=var, justify="right",
                              show="•" if f.kind == "password" else "")
            entry.pack(fill="x")
            self.widgets[f.name] = (f.kind, var)
        elif f.kind in ("choice", "fk"):
            cm = ComboMap(cell, width=10)
            cm.widget.pack(fill="x")
            if f.kind == "choice":
                cm.set_pairs(normalize_options(f.options))
            else:
                self.fk_maps[f.name] = cm
            self.widgets[f.name] = (f.kind, cm)
        elif f.kind == "bool":
            var = tk.IntVar(value=1 if f.default else 0)
            ttk.Checkbutton(cell, text=f.label, variable=var).pack(anchor="e", pady=(18, 0))
            self.widgets[f.name] = ("bool", var)
        elif f.kind == "multi":
            wrap = tk.Frame(cell, bg=P.BG_PANEL_ALT, highlightbackground=P.BORDER, highlightthickness=1)
            wrap.pack(fill="x")
            vars_ = {}
            cols = 3
            for i, (key, text) in enumerate(normalize_options(f.options)):
                v = tk.IntVar(value=0)
                cb = ttk.Checkbutton(wrap, text=text, variable=v)
                cb.configure(style="TCheckbutton")
                cb.grid(row=i // cols, column=cols - 1 - (i % cols), sticky="e", padx=14, pady=4)
                vars_[key] = v
            for c in range(cols):
                wrap.columnconfigure(c, weight=1)
            self.widgets[f.name] = ("multi", vars_)

    def on_show(self):
        for f in self.fields:
            if f.kind == "fk" and f.sql:
                rows = db.query(f.sql)
                self.fk_maps[f.name].set_pairs([(r[0], r[1]) for r in rows])
        self.load_list()

    def load_list(self):
        sql = f"SELECT * FROM ({self.list_sql})"
        params = []
        text = self.search_var.get().strip()
        if text:
            target = self.search_col.value()
            keys = [target] if target else [c[0] for c in self.columns]
            clauses = [f"COALESCE(CAST({k} AS TEXT), '') LIKE ?" for k in keys]
            sql += " WHERE " + " OR ".join(clauses)
            params = [f"%{text}%"] * len(keys)
        sql += f" ORDER BY {self.order_by}"
        rows = db.query(sql, params)
        keys = [c[0] for c in self.columns]
        fill_tree(self.tree, [[("" if r[k] is None else r[k]) for k in keys] for r in rows],
                  ids=[r["id"] for r in rows])
        self.count_label.configure(text=f"تعداد رکوردها: {len(rows)}")
        if self.selected_id is not None and not self.tree.exists(str(self.selected_id)):
            self.clear_form(keep_status=True)

    def _on_select(self, event=None):
        sel = self.tree.selection()
        if not sel:
            return
        self.selected_id = int(sel[0])
        row = db.query_one(f"SELECT * FROM {self.table} WHERE id=?", (self.selected_id,))
        if row is None:
            return
        extra = {}
        if self.load_extra:
            with db.transaction() as conn:
                extra = self.load_extra(conn, self.selected_id) or {}
        for f in self.fields:
            value = extra.get(f.name) if f.virtual else row[f.name]
            self._set_value(f, value)
        self.save_btn.configure(state="normal")
        if self.can_delete:
            self.delete_btn.configure(state="normal")
        self.status_var.set(f"در حال ویرایش رکورد شماره {self.selected_id}")

    def _set_value(self, f, value):
        kind, w = self.widgets[f.name]
        if kind in ("text", "int", "float", "time", "date", "password"):
            w.set("" if value is None or kind == "password" else str(value))
        elif kind in ("choice", "fk"):
            w.set_value(value)
        elif kind == "bool":
            w.set(1 if value else 0)
        elif kind == "multi":
            chosen = set(value or [])
            for key, var in w.items():
                var.set(1 if key in chosen else 0)

    def clear_form(self, keep_status=False):
        self.selected_id = None
        for f in self.fields:
            kind, w = self.widgets[f.name]
            if kind == "bool":
                w.set(1 if f.default else 0)
            elif kind in ("choice", "fk"):
                if f.default is not None:
                    w.set_value(f.default)
                else:
                    w.var.set("")
            elif kind == "multi":
                for var in w.values():
                    var.set(0)
            else:
                w.set("" if f.default is None else str(f.default))
        self.tree.selection_remove(self.tree.selection())
        self.save_btn.configure(state="disabled")
        if self.can_delete:
            self.delete_btn.configure(state="disabled")
        if not keep_status:
            self.status_var.set("")

    def collect(self):
        values = {}
        for f in self.fields:
            kind, w = self.widgets[f.name]
            if kind == "bool":
                values[f.name] = int(w.get())
                continue
            if kind == "multi":
                values[f.name] = [k for k, v in w.items() if v.get()]
                continue
            if kind in ("choice", "fk"):
                raw = w.value()
                if raw is None:
                    if f.required:
                        raise ValueError(f"لطفاً مقدار «{f.label}» را انتخاب کنید.")
                    values[f.name] = None
                else:
                    values[f.name] = raw
                continue
            raw = w.get().strip()
            if raw == "":
                needs = f.required and not (kind == "password" and self.selected_id is not None)
                if needs:
                    raise ValueError(f"فیلد «{f.label}» الزامی است.")
                values[f.name] = None
                continue
            try:
                if kind == "int":
                    raw = int(raw)
                elif kind == "float":
                    raw = float(raw)
            except ValueError:
                raise ValueError(f"مقدار «{f.label}» باید عدد باشد.")
            if kind == "time" and not TIME_RE.match(raw):
                raise ValueError(f"قالب «{f.label}» باید به صورت 08:30 باشد.")
            if kind == "date" and not DATE_RE.match(raw):
                raise ValueError(f"قالب «{f.label}» باید به صورت 1405/10/15 باشد.")
            values[f.name] = raw
        return values

    def _save(self, is_new):
        try:
            values = self.collect()
            row_id = None if is_new else self.selected_id
            if self.validate:
                self.validate(values, row_id)
            virtual = {f.name for f in self.fields if f.virtual}
            with db.transaction() as conn:
                if self.pre_save:
                    self.pre_save(conn, values, row_id)
                cols = [k for k in values if k not in virtual]
                if is_new:
                    sql = f"INSERT INTO {self.table}({', '.join(cols)}) VALUES({', '.join('?' * len(cols))})"
                    row_id = conn.execute(sql, [values[c] for c in cols]).lastrowid
                else:
                    sql = f"UPDATE {self.table} SET {', '.join(c + '=?' for c in cols)} WHERE id=?"
                    conn.execute(sql, [values[c] for c in cols] + [row_id])
                if self.post_save:
                    self.post_save(conn, row_id, values, is_new)
        except ValueError as exc:
            messagebox.showwarning("خطا در اطلاعات", str(exc), parent=self.winfo_toplevel())
            return
        except sqlite3.IntegrityError as exc:
            messagebox.showerror("خطا", self._integrity_message(exc), parent=self.winfo_toplevel())
            return
        self.status_var.set("رکورد جدید با موفقیت ثبت شد ✅" if is_new else "تغییرات با موفقیت ذخیره شد ✅")
        self.load_list()
        if is_new:
            self.clear_form(keep_status=True)
        elif self.tree.exists(str(row_id)):
            self.tree.selection_set(str(row_id))

    @staticmethod
    def _integrity_message(exc):
        text = str(exc)
        if "UNIQUE" in text:
            return "این اطلاعات قبلاً ثبت شده است (مقدار تکراری)."
        if "FOREIGN KEY" in text:
            return "این رکورد به اطلاعات دیگری وابسته است و عملیات انجام نشد."
        if "CHECK" in text:
            return "مقادیر واردشده مجاز نیستند."
        if "NOT NULL" in text:
            return "برخی فیلدهای ضروری خالی هستند."
        return f"خطای پایگاه داده: {text}"

    def insert(self):
        self._save(True)

    def update(self):
        if self.selected_id is None:
            messagebox.showinfo("توجه", "ابتدا یک رکورد را از فهرست انتخاب کنید.", parent=self.winfo_toplevel())
            return
        self._save(False)

    def delete(self):
        if self.selected_id is None:
            return
        if not messagebox.askyesno("تأیید حذف", "آیا از حذف این رکورد مطمئن هستید؟", parent=self.winfo_toplevel()):
            return
        try:
            with db.transaction() as conn:
                row = conn.execute(f"SELECT * FROM {self.table} WHERE id=?", (self.selected_id,)).fetchone()
                conn.execute(f"DELETE FROM {self.table} WHERE id=?", (self.selected_id,))
                if self.post_delete and row is not None:
                    self.post_delete(conn, row)
        except ValueError as exc:
            messagebox.showwarning("خطا", str(exc), parent=self.winfo_toplevel())
            return
        except sqlite3.IntegrityError as exc:
            messagebox.showerror("خطا", self._integrity_message(exc), parent=self.winfo_toplevel())
            return
        self.status_var.set("رکورد حذف شد 🗑")
        self.clear_form(keep_status=True)
        self.load_list()
