import tkinter as tk
from tkinter import ttk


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

FONT = "Segoe UI"
FONT_BOLD = "Segoe UI Semibold"


def apply_style(root):
    style = ttk.Style(root)
    style.theme_use("clam")

    default_font = (FONT, 10)
    title_font = (FONT_BOLD, 13)
    header_font = (FONT_BOLD, 11)

    root.option_add("*TCombobox*Listbox.background", P.BG_INPUT)
    root.option_add("*TCombobox*Listbox.foreground", P.TEXT_PRIMARY)
    root.option_add("*TCombobox*Listbox.selectBackground", P.SELECT_BG)
    root.option_add("*TCombobox*Listbox.selectForeground", P.TEXT_PRIMARY)
    root.option_add("*TCombobox*Listbox.font", default_font)

    style.configure(".", background=P.BG_APP, foreground=P.TEXT_PRIMARY,
                    font=default_font, bordercolor=P.BORDER, focuscolor=P.ACCENT)

    style.configure("TFrame", background=P.BG_APP)
    style.configure("Panel.TFrame", background=P.BG_PANEL)

    style.configure("Title.TLabel", background=P.BG_APP, foreground=P.TEXT_PRIMARY, font=title_font)
    style.configure("Section.TLabel", background=P.BG_PANEL, foreground=P.ACCENT_HOVER, font=header_font)
    style.configure("Body.TLabel", background=P.BG_PANEL, foreground=P.TEXT_SECOND, font=default_font)
    style.configure("Muted.TLabel", background=P.BG_APP, foreground=P.TEXT_MUTED, font=(FONT, 9))
    style.configure("PanelMuted.TLabel", background=P.BG_PANEL, foreground=P.TEXT_MUTED, font=(FONT, 9))
    style.configure("Status.TLabel", background=P.BG_APP, foreground=P.SUCCESS, font=(FONT, 9, "italic"))
    style.configure("Heading.TLabel", background=P.BG_APP, foreground=P.TEXT_PRIMARY, font=(FONT_BOLD, 16))
    style.configure("Value.TLabel", background=P.BG_PANEL, foreground=P.TEXT_PRIMARY, font=(FONT_BOLD, 18))
    style.configure("Error.TLabel", background=P.BG_PANEL, foreground=P.DANGER, font=(FONT, 9))

    style.configure("TButton", background=P.BG_INPUT, foreground=P.TEXT_PRIMARY,
                    padding=(12, 8), borderwidth=0, relief="flat", font=default_font)
    style.map("TButton",
              background=[("active", P.BORDER), ("pressed", P.BORDER)],
              foreground=[("disabled", P.TEXT_MUTED)])

    style.configure("Accent.TButton", background=P.ACCENT, foreground="#0b0d10",
                    padding=(16, 10), borderwidth=0, font=(FONT_BOLD, 11))
    style.map("Accent.TButton",
              background=[("active", P.ACCENT_HOVER), ("pressed", P.ACCENT_DARK), ("disabled", P.BORDER)],
              foreground=[("disabled", P.TEXT_MUTED)])

    style.configure("Success.TButton", background=P.SUCCESS, foreground="#0b0d10",
                    padding=(16, 10), borderwidth=0, font=(FONT_BOLD, 10))
    style.map("Success.TButton",
              background=[("active", "#66e8b0"), ("pressed", "#2fb87d"), ("disabled", P.BORDER)],
              foreground=[("disabled", P.TEXT_MUTED)])

    style.configure("Danger.TButton", background=P.DANGER, foreground="#0b0d10",
                    padding=(14, 9), borderwidth=0, font=(FONT_BOLD, 10))
    style.map("Danger.TButton",
              background=[("active", "#f47886"), ("pressed", "#c94453"), ("disabled", P.BORDER)],
              foreground=[("disabled", P.TEXT_MUTED)])

    style.configure("TEntry", fieldbackground=P.BG_INPUT, background=P.BG_INPUT,
                    foreground=P.TEXT_PRIMARY, insertcolor=P.TEXT_PRIMARY,
                    bordercolor=P.BORDER, lightcolor=P.BORDER, darkcolor=P.BORDER,
                    padding=8, relief="flat")
    style.map("TEntry", bordercolor=[("focus", P.ACCENT)],
              fieldbackground=[("readonly", P.BG_INPUT), ("disabled", P.BG_PANEL_ALT)],
              foreground=[("disabled", P.TEXT_MUTED)])

    style.configure("TCombobox", fieldbackground=P.BG_INPUT, background=P.BG_INPUT,
                    foreground=P.TEXT_PRIMARY, arrowcolor=P.TEXT_SECOND,
                    bordercolor=P.BORDER, lightcolor=P.BORDER, darkcolor=P.BORDER,
                    padding=7, relief="flat", selectbackground=P.BG_INPUT,
                    selectforeground=P.TEXT_PRIMARY)
    style.map("TCombobox", bordercolor=[("focus", P.ACCENT)],
              fieldbackground=[("readonly", P.BG_INPUT), ("disabled", P.BG_PANEL_ALT)],
              foreground=[("readonly", P.TEXT_PRIMARY), ("disabled", P.TEXT_MUTED)],
              selectbackground=[("readonly", P.BG_INPUT)],
              selectforeground=[("readonly", P.TEXT_PRIMARY)],
              background=[("active", P.BORDER)])

    style.configure("TCheckbutton", background=P.BG_PANEL, foreground=P.TEXT_SECOND, font=default_font)
    style.map("TCheckbutton", background=[("active", P.BG_PANEL)],
              foreground=[("active", P.TEXT_PRIMARY)],
              indicatorcolor=[("selected", P.ACCENT), ("!selected", P.BG_INPUT)])
    style.configure("TRadiobutton", background=P.BG_PANEL, foreground=P.TEXT_SECOND, font=default_font)
    style.map("TRadiobutton", background=[("active", P.BG_PANEL)],
              foreground=[("active", P.TEXT_PRIMARY), ("selected", P.ACCENT_HOVER)],
              indicatorcolor=[("selected", P.ACCENT), ("!selected", P.BG_INPUT)])

    style.configure("TProgressbar", background=P.ACCENT, troughcolor=P.BG_INPUT,
                    bordercolor=P.BG_INPUT, lightcolor=P.ACCENT, darkcolor=P.ACCENT, thickness=8)

    style.configure("Treeview", background=P.ROW_EVEN, fieldbackground=P.ROW_EVEN,
                    foreground=P.TEXT_PRIMARY, rowheight=28, borderwidth=0, font=default_font)
    style.map("Treeview", background=[("selected", P.SELECT_BG)],
              foreground=[("selected", P.TEXT_PRIMARY)])
    style.configure("Treeview.Heading", background=P.BG_PANEL_ALT, foreground=P.ACCENT_HOVER,
                    font=(FONT_BOLD, 10), relief="flat", padding=8)
    style.map("Treeview.Heading", background=[("active", P.BG_PANEL_ALT)])

    for orient in ("Vertical", "Horizontal"):
        style.configure(f"{orient}.TScrollbar", background=P.BG_INPUT, troughcolor=P.BG_APP,
                        bordercolor=P.BG_APP, arrowcolor=P.TEXT_SECOND, relief="flat")
        style.map(f"{orient}.TScrollbar", background=[("active", P.BORDER)])

    style.configure("TNotebook", background=P.BG_APP, borderwidth=0, tabmargins=(0, 0, 0, 0))
    style.configure("TNotebook.Tab", background=P.BG_PANEL, foreground=P.TEXT_SECOND,
                    padding=(18, 9), font=(FONT_BOLD, 10), borderwidth=0)
    style.map("TNotebook.Tab",
              background=[("selected", P.BG_PANEL_ALT), ("active", P.BG_INPUT)],
              foreground=[("selected", P.ACCENT_HOVER), ("active", P.TEXT_PRIMARY)])

    style.configure("TSeparator", background=P.BORDER)
    return style


def panel(parent, title=None):
    card = tk.Frame(parent, bg=P.BG_PANEL, highlightbackground=P.BORDER, highlightthickness=1, bd=0)
    if title:
        head = tk.Frame(card, bg=P.BG_PANEL)
        head.pack(fill="x", padx=16, pady=(12, 4))
        ttk.Label(head, text=title, style="Section.TLabel").pack(anchor="e")
    body = tk.Frame(card, bg=P.BG_PANEL)
    body.pack(fill="both", expand=True, padx=16, pady=(4 if title else 14, 14))
    return card, body


def make_tree(parent, columns, headings, widths, height=10):
    frame = tk.Frame(parent, bg=P.BG_PANEL)
    vsb = ttk.Scrollbar(frame, orient="vertical")
    hsb = ttk.Scrollbar(frame, orient="horizontal")
    tree = ttk.Treeview(frame, columns=columns, show="headings", height=height,
                        yscrollcommand=vsb.set, xscrollcommand=hsb.set, selectmode="browse")
    for col in columns:
        tree.heading(col, text=headings[col], anchor="center")
        tree.column(col, width=widths.get(col, 110), anchor="center", stretch=True)
    vsb.configure(command=tree.yview)
    hsb.configure(command=tree.xview)
    tree.grid(row=0, column=0, sticky="nsew")
    vsb.grid(row=0, column=1, sticky="ns")
    hsb.grid(row=1, column=0, sticky="ew")
    frame.rowconfigure(0, weight=1)
    frame.columnconfigure(0, weight=1)
    tree.tag_configure("odd", background=P.ROW_ODD)
    tree.tag_configure("even", background=P.ROW_EVEN)
    tree.tag_configure("bad", foreground=P.DANGER)
    tree.tag_configure("good", foreground=P.SUCCESS)
    return frame, tree


def fill_tree(tree, rows, ids=None):
    tree.delete(*tree.get_children())
    for i, row in enumerate(rows):
        tag = "even" if i % 2 == 0 else "odd"
        tree.insert("", "end", iid=str(ids[i]) if ids is not None else None,
                    values=row, tags=(tag,))


def field_label(parent, text):
    return ttk.Label(parent, text=text, style="Body.TLabel")


def page_header(parent, title, subtitle=""):
    header = ttk.Frame(parent)
    header.pack(fill="x", pady=(0, 14))
    ttk.Label(header, text=title, style="Title.TLabel").pack(side="right")
    if subtitle:
        ttk.Label(header, text=subtitle, style="Muted.TLabel").pack(side="right", padx=(0, 12))
    return header


class ComboMap:
    def __init__(self, parent, width=28, **kwargs):
        self.var = tk.StringVar()
        self.widget = ttk.Combobox(parent, textvariable=self.var, state="readonly",
                                   justify="right", width=width, **kwargs)
        self.pairs = []

    def set_pairs(self, pairs, keep=True):
        previous = self.value() if keep else None
        self.pairs = list(pairs)
        self.widget.configure(values=[label for _, label in self.pairs])
        if previous is not None and any(v == previous for v, _ in self.pairs):
            self.set_value(previous)
        elif not keep:
            self.var.set("")

    def value(self):
        label = self.var.get()
        for v, text in self.pairs:
            if text == label:
                return v
        return None

    def set_value(self, value):
        for v, text in self.pairs:
            if v == value:
                self.var.set(text)
                return
        self.var.set("")

    def bind_change(self, callback):
        self.widget.bind("<<ComboboxSelected>>", lambda e: callback())
