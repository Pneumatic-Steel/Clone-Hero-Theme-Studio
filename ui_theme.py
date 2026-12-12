import ctypes
import gc
import sys
from pathlib import Path
import tkinter as tk
from tkinter import messagebox, ttk

import splash_vfx
import logo_vfx
import menu_sfx
import dark_dialogs
messagebox = dark_dialogs
simpledialog = dark_dialogs

PALETTE = {
    "bg": "#0b0e14",
    "surface": "#121620",
    "card": "#171c28",
    "input": "#0d1018",
    "border": "#242c3d",
    "border_hi": "#344059",
    "fg": "#f1f5f9",
    "muted": "#94a3b8",
    "dim": "#64748b",
    "accent": "#ff6b00",
    "accent_hi": "#ff8224",
    "green": "#15803d",
    "green_hi": "#16a34a",
    "violet": "#5b21b6",
    "violet_hi": "#6d28d9",
    "danger_bg": "#2b1920",
    "danger_hi": "#3e222d",
    "danger_fg": "#fca5a5",
    "btn": "#1f2636",
    "btn_hi": "#2a3347",
    "disabled_bg": "#181d28",
    "disabled_fg": "#525d73",
}


def _clean_hex(h: str, default: str = "#ffffff") -> str:
    s = (h or "").strip().lstrip("#")
    if len(s) == 6:
        try:
            int(s, 16)
            return "#" + s.lower()
        except ValueError:
            pass
    return default


def apply_dark_titlebar(win: tk.Misc) -> None:
    if sys.platform != "win32":
        return
    try:
        win.update_idletasks()
        hwnd = ctypes.windll.user32.GetParent(win.winfo_id())
        val = ctypes.c_int(1)
        for attr in (20, 19):
            ctypes.windll.dwmapi.DwmSetWindowAttribute(
                hwnd, attr, ctypes.byref(val), ctypes.sizeof(val)
            )
    except Exception:
        pass


def configure_ttk_theme(root: tk.Tk) -> None:
    p = PALETTE
    style = ttk.Style(root)
    try:
        style.theme_use("clam")
    except Exception:
        pass

    style.configure(
        "Dark.TCombobox",
        fieldbackground=p["input"],
        background=p["btn"],
        foreground=p["fg"],
        arrowcolor=p["muted"],
        bordercolor=p["border"],
        lightcolor=p["border"],
        darkcolor=p["border"],
        selectbackground=p["input"],
        selectforeground=p["fg"],
        padding=(6, 3),
    )
    style.map(
        "Dark.TCombobox",
        fieldbackground=[("readonly", p["input"]), ("disabled", p["disabled_bg"])],
        foreground=[("readonly", p["fg"]), ("disabled", p["disabled_fg"])],
        background=[("active", p["btn_hi"]), ("pressed", p["btn_hi"])],
        bordercolor=[("focus", p["accent"]), ("hover", p["border_hi"])],
        arrowcolor=[("hover", p["fg"]), ("active", p["fg"])],
    )
    style.configure(
        "Dark.Vertical.TScrollbar",
        background=p["btn_hi"],
        troughcolor=p["input"],
        bordercolor=p["input"],
        arrowcolor=p["muted"],
        lightcolor=p["btn_hi"],
        darkcolor=p["btn_hi"],
        gripcount=0,
        relief="flat",
        width=9,
    )
    style.map(
        "Dark.Vertical.TScrollbar",
        background=[("active", "#3e4b66"), ("pressed", "#4f5e80")],
    )

    root.option_add("*TCombobox*Listbox.background", p["surface"])
    root.option_add("*TCombobox*Listbox.foreground", p["fg"])
    root.option_add("*TCombobox*Listbox.selectBackground", p["accent"])
    root.option_add("*TCombobox*Listbox.selectForeground", "#ffffff")
    root.option_add("*TCombobox*Listbox.font", ("Segoe UI", 9))


def add_hover(btn: tk.Button, normal_bg: str, hover_bg: str) -> None:
    btn._norm_bg = normal_bg
    btn._hov_bg = hover_bg

    def _enter(_e):
        if str(btn.cget("state")) != "disabled":
            btn.configure(bg=btn._hov_bg)

    def _leave(_e):
        if str(btn.cget("state")) != "disabled":
            btn.configure(bg=btn._norm_bg)

    btn.bind("<Enter>", _enter, add="+")
    btn.bind("<Leave>", _leave, add="+")


def make_button(
    parent,
    text: str,
    command,
    bg: str | None = None,
    hover: str | None = None,
    fg: str | None = None,
    font=("Segoe UI", 8, "bold"),
    padx: int = 10,
    pady: int = 4,
    border: str | None = None,
) -> tk.Button:
    p = PALETTE
    nbg = bg or p["btn"]
    hbg = hover or p["btn_hi"]
    nfg = fg or p["fg"]
    btn = tk.Button(
        parent,
        text=text,
        command=command,
        bg=nbg,
        fg=nfg,
        activebackground=hbg,
        activeforeground=nfg,
        disabledforeground=p["disabled_fg"],
        relief="flat",
        bd=0,
        highlightthickness=1 if border else 0,
        highlightbackground=border or nbg,
        highlightcolor=border or nbg,
        font=font,
        padx=padx,
        pady=pady,
        cursor="hand2",
    )
    add_hover(btn, nbg, hbg)
    return btn


def make_entry(parent, textvariable, width: int = 14, justify: str = "left", font=("Segoe UI", 8)) -> tk.Entry:
    p = PALETTE
    return tk.Entry(
        parent,
        textvariable=textvariable,
        bg=p["input"],
        fg=p["fg"],
        insertbackground=p["fg"],
        selectbackground=p["accent"],
        selectforeground="#ffffff",
        relief="flat",
        bd=0,
        highlightthickness=1,
        highlightbackground=p["border"],
        highlightcolor=p["accent"],
        width=width,
        justify=justify,
        font=font,
    )


def make_swatch(parent, color_hex: str, command, width: int = 26, height: int = 18) -> tuple[tk.Frame, tk.Button]:
    wrap = tk.Frame(parent, bg=PALETTE["border_hi"], padx=1, pady=1)
    btn = tk.Button(
        wrap,
        bg=_clean_hex(color_hex),
        activebackground=_clean_hex(color_hex),
        relief="flat",
        bd=0,
        cursor="hand2",
        command=command,
    )
    wrap.configure(width=width, height=height)
    wrap.pack_propagate(False)
    btn.pack(fill="both", expand=True)
    return wrap, btn


def make_card(parent, title: str, right_builder=None) -> tk.Frame:
    p = PALETTE
    outer = tk.Frame(
        parent,
        bg=p["card"],
        highlightbackground=p["border"],
        highlightthickness=1,
        padx=11,
        pady=7,
    )
    outer.pack(fill="x", pady=(0, 7))
    hdr = tk.Frame(outer, bg=p["card"])
    hdr.pack(fill="x", pady=(0, 5))
    tk.Label(
        hdr,
        text=title.upper(),
        bg=p["card"],
        fg=p["dim"],
        font=("Segoe UI", 7, "bold"),
    ).pack(side="left")
    if right_builder is not None:
        right_builder(hdr)
    body = tk.Frame(outer, bg=p["card"])
    body.pack(fill="x")
    return body


class SegmentedControl(tk.Frame):
    def __init__(
        self,
        parent,
        variable: tk.StringVar,
        options: list[tuple[str, str]],
        command=None,
        on_reclick=None,
        expand: bool = True,
        active_bg: str | None = None,
        font=("Segoe UI", 8, "bold"),
        pady: int = 4,
    ):
        p = PALETTE
        super().__init__(
            parent,
            bg=p["input"],
            highlightbackground=p["border"],
            highlightthickness=1,
            padx=2,
            pady=2,
        )
        self.var = variable
        self.command = command
        self.on_reclick = on_reclick
        self.active_bg = active_bg or "#252e42"
        self.buttons: dict[str, tk.Button] = {}
        for label, val in options:
            b = tk.Button(
                self,
                text=label,
                relief="flat",
                bd=0,
                font=font,
                padx=10,
                pady=pady,
                cursor="hand2",
                command=lambda v=val: self._select(v),
            )
            b.pack(side="left", fill="x" if expand else "none", expand=expand, padx=1)
            b.bind("<Enter>", lambda _e, v=val: self._hover(v, True))
            b.bind("<Leave>", lambda _e, v=val: self._hover(v, False))
            self.buttons[val] = b

        self._trace_id = self.var.trace_add("write", lambda *_a: self._sync())
        self.bind("<Destroy>", self._cleanup, add="+")
        self._sync()

    def _cleanup(self, _e=None):
        try:
            self.var.trace_remove("write", self._trace_id)
        except Exception:
            pass

    def _select(self, val: str):
        if self.var.get() == val:
            if self.on_reclick:
                self.on_reclick(val)
            return
        self.var.set(val)
        self._sync()
        if self.command:
            self.command()

    def _hover(self, val: str, inside: bool):
        if self.var.get() == val:
            return
        p = PALETTE
        btn = self.buttons[val]
        btn.configure(
            bg="#1a2130" if inside else p["input"],
            fg=p["fg"] if inside else p["muted"],
        )

    def _sync(self):
        if not self.winfo_exists():
            return
        p = PALETTE
        cur = self.var.get()
        for val, btn in self.buttons.items():
            active = val == cur
            btn.configure(
                bg=self.active_bg if active else p["input"],
                fg="#ffffff" if active else p["muted"],
                activebackground=self.active_bg,
                activeforeground="#ffffff",
            )


class ModernSlider(tk.Canvas):
    def __init__(
        self,
        parent,
        variable: tk.IntVar,
        from_: int,
        to: int,
        command=None,
        bg: str | None = None,
        accent: str | None = None,
    ):
        self._bg = bg or PALETTE["card"]
        self._accent = accent or PALETTE["accent"]
        super().__init__(
            parent,
            height=22,
            bg=self._bg,
            highlightthickness=0,
            bd=0,
            cursor="hand2",
        )
        self.var = variable
        self.lo = int(from_)
        self.hi = int(to)
        self.command = command
        self._hover = False
        self._dragging = False
        self._pad = 9

        self.bind("<Configure>", lambda _e: self._draw())
        self.bind("<Button-1>", self._on_press)
        self.bind("<B1-Motion>", self._on_drag)
        self.bind("<ButtonRelease-1>", self._on_release)
        self.bind("<Enter>", lambda _e: self._set_hover(True))
        self.bind("<Leave>", lambda _e: self._set_hover(False))
        self._trace_id = self.var.trace_add("write", lambda *_a: self._draw())
        self.bind("<Destroy>", self._cleanup, add="+")

    def _cleanup(self, _e=None):
        try:
            self.var.trace_remove("write", self._trace_id)
        except Exception:
            pass

    def _set_hover(self, state: bool):
        self._hover = state
        self._draw()

    def _read_val(self) -> int:
        try:
            v = int(self.var.get())
        except (tk.TclError, ValueError):
            return 0 if self.lo <= 0 <= self.hi else self.lo
        return max(self.lo, min(self.hi, v))

    def _x_for_val(self, val: float, w: int) -> float:
        span = max(1, w - self._pad * 2)
        t = (val - self.lo) / max(1, self.hi - self.lo)
        return self._pad + max(0.0, min(1.0, t)) * span

    def _val_for_x(self, x: float) -> int:
        w = max(20, self.winfo_width())
        span = max(1, w - self._pad * 2)
        t = max(0.0, min(1.0, (x - self._pad) / span))
        return int(round(self.lo + t * (self.hi - self.lo)))

    def _update_from_x(self, x: float):
        nv = self._val_for_x(x)
        if nv != self._read_val():
            self.var.set(nv)
            if self.command:
                self.command(nv)
        self._draw()

    def _on_press(self, event):
        self._dragging = True
        self._update_from_x(event.x)

    def _on_drag(self, event):
        if self._dragging:
            self._update_from_x(event.x)

    def _on_release(self, _event):
        self._dragging = False
        self._draw()

    def _draw(self):
        if not self.winfo_exists():
            return
        w = self.winfo_width()
        h = self.winfo_height()
        if w < 10:
            return
        self.delete("all")
        cy = h / 2.0
        x0 = self._pad
        x1 = w - self._pad
        val = self._read_val()
        tx = self._x_for_val(val, w)

        # Base track
        self.create_line(x0, cy, x1, cy, fill="#0b0e15", width=5, capstyle="round")
        self.create_line(x0, cy, x1, cy, fill="#263044", width=3, capstyle="round")

        # Active fill (centered at 0 for negative..positive sliders)
        if self.lo < 0 < self.hi:
            zx = self._x_for_val(0, w)
            self.create_line(zx, cy - 4, zx, cy + 4, fill="#3b4761", width=1)
            if abs(tx - zx) >= 1:
                self.create_line(zx, cy, tx, cy, fill=self._accent, width=3, capstyle="round")
        else:
            if tx > x0 + 1:
                self.create_line(x0, cy, tx, cy, fill=self._accent, width=3, capstyle="round")

        # Thumb
        r = 6.5 if (self._hover or self._dragging) else 5.5
        if self._hover or self._dragging:
            self.create_oval(tx - r - 2.5, cy - r - 2.5, tx + r + 2.5, cy + r + 2.5, fill="#2e231d", outline="")
        self.create_oval(
            tx - r, cy - r, tx + r, cy + r,
            fill="#ffffff" if self._dragging else "#f1f5f9",
            outline=self._accent if (self._hover or self._dragging) else "#475569",
            width=1.5,
        )


# ---------------------------------------------------------------------------
# Main Application UI Builder
# ---------------------------------------------------------------------------
def build_studio_ui(app) -> None:
    p = PALETTE
    app.configure(bg=p["bg"])
    configure_ttk_theme(app)
    app.after(10, lambda: apply_dark_titlebar(app))

    # --- Top Bar ---
    top = tk.Frame(
        app,
        bg=p["surface"],
        highlightbackground=p["border"],
        highlightthickness=1,
        padx=14,
        pady=8,
    )
    top.pack(fill="x", padx=12, pady=(10, 8))

    tk.Label(
        top,
        text="CLONE HERO",
        bg=p["surface"],
        fg=p["accent"],
        font=("Segoe UI", 9, "bold"),
    ).pack(side="left")
    tk.Label(
        top,
        text="THEME STUDIO",
        bg=p["surface"],
        fg=p["fg"],
        font=("Segoe UI", 9, "bold"),
    ).pack(side="left", padx=(4, 12))
    tk.Frame(top, bg=p["border"], width=1, height=18).pack(side="left", padx=(0, 12))

    tk.Label(top, text="Game Data:", bg=p["surface"], fg=p["muted"], font=("Segoe UI", 8)).pack(side="left")
    dd_ent = make_entry(top, app.data_dir, width=42, font=("Segoe UI", 8))
    dd_ent.pack(side="left", padx=(6, 6), ipady=3, fill="x", expand=True)
    make_button(top, "Browse", app._browse_data_dir, padx=10, pady=3).pack(side="left")

    app.engine_badge = tk.Label(
        top,
        text="",
        bg="#102a1f",
        fg="#4ade80",
        font=("Segoe UI", 8, "bold"),
        padx=10,
        pady=3,
    )
    app.engine_badge.pack(side="right", padx=(10, 0))

    # --- Main Two-Column Body ---
    body = tk.Frame(app, bg=p["bg"])
    body.pack(fill="both", expand=True, padx=12, pady=(0, 8))

    # --- Left Inspector Panel ---
    left_panel = tk.Frame(
        body,
        bg=p["surface"],
        highlightbackground=p["border"],
        highlightthickness=1,
        width=408,
    )
    left_panel.pack(side="left", fill="y", padx=(0, 10))
    left_panel.pack_propagate(False)

    # Pinned Preset Strip
    preset_strip = tk.Frame(left_panel, bg=p["surface"], padx=12, pady=10)
    preset_strip.pack(fill="x")
    phdr = tk.Frame(preset_strip, bg=p["surface"])
    phdr.pack(fill="x", pady=(0, 4))
    tk.Label(
        phdr,
        text="THEME PRESET",
        bg=p["surface"],
        fg=p["dim"],
        font=("Segoe UI", 7, "bold"),
    ).pack(side="left")
    if hasattr(app, "_export_theme_pack"):
        make_button(phdr, "Export", app._export_theme_pack, padx=7, pady=1, font=("Segoe UI", 7, "bold")).pack(side="right", padx=(3, 0))
    if hasattr(app, "_import_theme_pack"):
        make_button(phdr, "Import", app._import_theme_pack, padx=7, pady=1, font=("Segoe UI", 7, "bold")).pack(side="right")

    prow = tk.Frame(preset_strip, bg=p["surface"])
    prow.pack(fill="x")
    app.preset_cb = ttk.Combobox(
        prow,
        textvariable=app.preset_name,
        values=list(app.presets.keys()),
        state="readonly",
        style="Dark.TCombobox",
        font=("Segoe UI", 9),
    )
    app.preset_cb.pack(side="left", fill="x", expand=True, padx=(0, 6))
    app.preset_cb.bind("<<ComboboxSelected>>", lambda _e: app._apply_preset(app.preset_name.get()))

    save_fn = getattr(app, "_save_preset", app._save_preset_as)
    make_button(prow, "Save", save_fn, bg=p["green"], hover=p["green_hi"], fg="#ffffff", padx=8, pady=4).pack(side="left", padx=(0, 3))
    make_button(prow, "Save As", app._save_preset_as, padx=8, pady=4).pack(side="left", padx=(0, 3))
    make_button(prow, "Del", app._delete_preset, bg=p["danger_bg"], hover=p["danger_hi"], fg=p["danger_fg"], padx=7, pady=4).pack(side="left")

    # Tab Navigation Strip
    app._sidebar_tab = tk.StringVar(value="theme")
    tab_holder = tk.Frame(left_panel, bg=p["surface"], padx=12)
    tab_holder.pack(fill="x", pady=(0, 8))

    pages_host = tk.Frame(left_panel, bg=p["surface"], padx=12)
    pages_host.pack(fill="both", expand=True, pady=(0, 8))

    tab_pages = {
        "theme": tk.Frame(pages_host, bg=p["surface"]),
        "logo": tk.Frame(pages_host, bg=p["surface"]),
        "splash": tk.Frame(pages_host, bg=p["surface"]),
        "sfx": tk.Frame(pages_host, bg=p["surface"]),
    }

    def _switch_tab():
        active = app._sidebar_tab.get()
        for key, frame in tab_pages.items():
            if key == active:
                frame.pack(fill="both", expand=True)
            else:
                frame.pack_forget()

    SegmentedControl(
        tab_holder,
        app._sidebar_tab,
        [("Theme", "theme"), ("Logo", "logo"), ("Splash", "splash"), ("SFX", "sfx")],
        command=_switch_tab,
        active_bg=p["accent"],
        font=("Segoe UI", 8, "bold"),
        pady=5,
    ).pack(fill="x")

    # ==========================================================
    # TAB 1: THEME & MEDIA
    # ==========================================================
    t_theme = tab_pages["theme"]

    def _colors_hdr(hdr):
        app.colors_scope_badge = tk.Label(
            hdr, text="● All Screens", bg=p["card"], fg=p["accent"], font=("Segoe UI", 7, "bold")
        )
        app.colors_scope_badge.pack(side="right")

    c_colors = make_card(t_theme, "Colors", right_builder=_colors_hdr)
    for label, var, field in (
        ("Background Top", app.active_bg_top, "bg_top"),
        ("Background Bottom", app.active_bg_bot, "bg_bot"),
        ("Panel Color", app.active_panel, "panel"),
        ("Accent / Smoke / Logo", app.accent, None),
    ):
        rw = tk.Frame(c_colors, bg=p["card"])
        rw.pack(fill="x", pady=2)
        lbl_w = tk.Label(rw, text=label, bg=p["card"], fg=p["fg"], font=("Segoe UI", 8), anchor="w")
        lbl_w.pack(side="left")
        if field == "panel":
            app.panel_color_lbl = lbl_w
        ent = make_entry(rw, var, width=9, justify="center", font=("Consolas", 8))
        ent.pack(side="right", ipady=2)
        if field:
            ent.bind("<KeyRelease>", lambda _e, f=field: app._on_scoped_entry(f))
            sw_wrap, sw_btn = make_swatch(rw, var.get(), lambda f=field: app._pick_scoped_color(f), width=30, height=20)
        else:
            ent.bind("<KeyRelease>", lambda _e: app._schedule_preview(60))
            sw_wrap, sw_btn = make_swatch(rw, var.get(), lambda v=var: app._pick_color(v), width=30, height=20)
        sw_wrap.pack(side="right", padx=(0, 6))
        app.swatches.append((var, sw_btn))

    c_atmo = make_card(t_theme, "Atmosphere & Opacity")
    for label, var, mx, field in (
        ("BG Dimmer", app.active_bg_dim, 75, "bg_dim"),
        ("Panel Opacity", app.active_panel_op, 100, "panel_op"),
        ("Title Smoke", app.smoke, 100, None),
    ):
        rw = tk.Frame(c_atmo, bg=p["card"])
        rw.pack(fill="x", pady=2)
        lbl_w = tk.Label(rw, text=label, bg=p["card"], fg=p["muted"], font=("Segoe UI", 8), width=13, anchor="w")
        lbl_w.pack(side="left")
        if field == "panel_op":
            app.panel_op_lbl = lbl_w
        cmd = (lambda _v, f=field: app._on_scoped_slider(f)) if field else (lambda _v: app._schedule_preview(20))
        ModernSlider(rw, var, 0, mx, command=cmd).pack(side="left", fill="x", expand=True, padx=(2, 6))
        tk.Label(rw, textvariable=var, bg=p["card"], fg=p["fg"], font=("Consolas", 8), width=4, anchor="e").pack(side="right")

    def _media_hdr(hdr):
        app.media_scope_badge = tk.Label(
            hdr, text="● All Screens", bg=p["card"], fg=p["accent"], font=("Segoe UI", 7, "bold")
        )
        app.media_scope_badge.pack(side="right")

    c_media = make_card(t_theme, "Background Media", right_builder=_media_hdr)
    for label, var, cmd, field in (
        ("Static Image", app.active_bg_image, app._pick_bg_image, "bg_image"),
        ("Looping Video", app.active_bg_video, app._pick_video, "bg_video"),
    ):
        rw = tk.Frame(c_media, bg=p["card"])
        rw.pack(fill="x", pady=2)
        tk.Label(rw, text=label, bg=p["card"], fg=p["muted"], font=("Segoe UI", 8), width=12, anchor="w").pack(side="left")
        ent = make_entry(rw, var, width=16, font=("Segoe UI", 8))
        ent.pack(side="left", fill="x", expand=True, padx=(2, 5), ipady=2)
        ent.bind("<KeyRelease>", lambda _e, f=field: app._on_scoped_entry(f, delay=120))
        make_button(rw, "Pick", cmd, padx=8, pady=2).pack(side="left", padx=(0, 3))
        make_button(
            rw, "×", lambda f=field: app._clear_scoped_media(f),
            bg=p["danger_bg"], hover=p["danger_hi"], fg=p["danger_fg"], padx=6, pady=2
        ).pack(side="left")

    vfr = tk.Frame(c_media, bg=p["card"])
    vfr.pack(fill="x", pady=(4, 0))
    tk.Label(vfr, text="Video Fit", bg=p["card"], fg=p["muted"], font=("Segoe UI", 8), width=12, anchor="w").pack(side="left")
    SegmentedControl(
        vfr,
        app.active_video_fit,
        [("Fill", "Fill"), ("Fit", "Fit"), ("Stretch", "Stretch")],
        command=app._on_scoped_vfit,
        font=("Segoe UI", 8),
        pady=2,
    ).pack(side="left", fill="x", expand=True, padx=(2, 0))

    # ==========================================================
    # TAB 2: TITLE LOGO
    # ==========================================================
    t_logo = tab_pages["logo"]

    c_lstyle = make_card(t_logo, "Logo Style")
    SegmentedControl(
        c_lstyle,
        app.logo_mode,
        [("Stock", "stock"), ("Accent Tint", "tint"), ("Custom PNG", "custom")],
        command=app._refresh_preview,
        font=("Segoe UI", 8, "bold"),
        pady=4,
    ).pack(fill="x", pady=(0, 8))

    lfile = tk.Frame(c_lstyle, bg=p["card"])
    lfile.pack(fill="x", pady=(0, 6))
    tk.Label(lfile, text="Logo PNG", bg=p["card"], fg=p["muted"], font=("Segoe UI", 8), width=11, anchor="w").pack(side="left")
    make_entry(lfile, app.logo_image, width=16, font=("Segoe UI", 8)).pack(side="left", fill="x", expand=True, padx=(2, 5), ipady=2)
    make_button(lfile, "Pick", app._pick_logo_image, padx=8, pady=2).pack(side="left", padx=(0, 3))
    make_button(
        lfile, "×", lambda: (app.logo_image.set(""), app._refresh_preview()),
        bg=p["danger_bg"], hover=p["danger_hi"], fg=p["danger_fg"], padx=6, pady=2
    ).pack(side="left")

    lsh = tk.Frame(c_lstyle, bg=p["card"])
    lsh.pack(fill="x", pady=2)
    tk.Label(lsh, text="Drop Shadow", bg=p["card"], fg=p["muted"], font=("Segoe UI", 8), width=11, anchor="w").pack(side="left")
    ModernSlider(lsh, app.logo_glow, 0, 100, command=lambda _v: app._schedule_preview(20)).pack(side="left", fill="x", expand=True, padx=(2, 6))
    tk.Label(lsh, textvariable=app.logo_glow, bg=p["card"], fg=p["fg"], font=("Consolas", 8), width=4, anchor="e").pack(side="right")

    lv = tk.Frame(c_lstyle, bg=p["card"])
    lv.pack(fill="x", pady=(6, 2))
    tk.Label(lv, text="Logo VFX", bg=p["card"], fg=p["muted"], font=("Segoe UI", 8), width=11, anchor="w").pack(side="left")
    lv_cb = ttk.Combobox(
        lv,
        textvariable=app.logo_vfx,
        values=logo_vfx.LOGO_VFX_MODES,
        state="readonly",
        font=("Segoe UI", 8),
    )
    lv_cb.pack(side="left", fill="x", expand=True, padx=(2, 0))
    lv_cb.bind("<<ComboboxSelected>>", lambda _e: app._refresh_preview())

    if hasattr(app, "logo_vfx_speed"):
        for lbl_tx, v_var, hi in (("VFX Speed", app.logo_vfx_speed, 300), ("VFX Glow", app.logo_vfx_glow, 200)):
            srw = tk.Frame(c_lstyle, bg=p["card"])
            srw.pack(fill="x", pady=1)
            tk.Label(srw, text=lbl_tx, bg=p["card"], fg=p["muted"], font=("Segoe UI", 8), width=11, anchor="w").pack(side="left")
            ModernSlider(srw, v_var, 0, hi, command=lambda _v: app._schedule_preview(20)).pack(side="left", fill="x", expand=True, padx=(2, 6))
            tk.Label(srw, textvariable=v_var, bg=p["card"], fg=p["fg"], font=("Consolas", 8), width=4, anchor="e").pack(side="right")

    c_lpos = make_card(
        t_logo,
        "Position & Scale",
        right_builder=lambda hdr: make_button(hdr, "Reset", app._reset_logo_pos, padx=8, pady=1, font=("Segoe UI", 7, "bold")).pack(side="right"),
    )
    for label, var, lo, hi in (
        ("X Offset (px)", app.logo_x, -960, 960),
        ("Y Offset (px)", app.logo_y, -540, 540),
        ("Scale (%)", app.logo_scale, 25, 500),
    ):
        rw = tk.Frame(c_lpos, bg=p["card"])
        rw.pack(fill="x", pady=3)
        tk.Label(rw, text=label, bg=p["card"], fg=p["muted"], font=("Segoe UI", 8), width=12, anchor="w").pack(side="left")
        ModernSlider(rw, var, lo, hi, command=lambda _v: app._schedule_preview(18)).pack(side="left", fill="x", expand=True, padx=(2, 6))
        ne = make_entry(rw, var, width=5, justify="right", font=("Consolas", 8))
        ne.pack(side="right", ipady=2)
        ne.bind("<KeyRelease>", lambda _e: app._schedule_preview(50))

    tk.Label(
        c_lpos,
        text="Tip: Drag the logo directly inside the Live Preview to place it.",
        bg=p["card"],
        fg=p["dim"],
        font=("Segoe UI", 7),
        anchor="w",
    ).pack(fill="x", pady=(6, 0))

    # ==========================================================
    # TAB 3: SPLASH & VFX
    # ==========================================================
    t_splash = tab_pages["splash"]

    c_smode = make_card(
        t_splash,
        "Splash Placement",
        right_builder=lambda hdr: make_button(hdr, "Reset", app._reset_splash_pos, padx=8, pady=1, font=("Segoe UI", 7, "bold")).pack(side="right"),
    )
    SegmentedControl(
        c_smode,
        app.splash_mode,
        [("Stock", "stock"), ("Hide", "hide"), ("Custom", "custom")],
        command=app._refresh_preview,
        font=("Segoe UI", 8, "bold"),
        pady=4,
    ).pack(fill="x", pady=(0, 7))

    for label, var, lo, hi in (
        ("X Offset (px)", app.splash_x, -960, 960),
        ("Y Offset (px)", app.splash_y, -540, 540),
        ("Scale (%)", app.splash_scale, 25, 250),
    ):
        rw = tk.Frame(c_smode, bg=p["card"])
        rw.pack(fill="x", pady=2)
        tk.Label(rw, text=label, bg=p["card"], fg=p["muted"], font=("Segoe UI", 8), width=12, anchor="w").pack(side="left")
        ModernSlider(rw, var, lo, hi, command=lambda _v: app._schedule_preview(18)).pack(side="left", fill="x", expand=True, padx=(2, 6))
        ne = make_entry(rw, var, width=5, justify="right", font=("Consolas", 8))
        ne.pack(side="right", ipady=2)
        ne.bind("<KeyRelease>", lambda _e: app._schedule_preview(50))

    def _splash_list_hdr(hdr):
        app.add_splash_btn = make_button(hdr, "+ Add", app._add_splash_row, padx=8, pady=1, font=("Segoe UI", 7, "bold"))
        app.add_splash_btn.pack(side="right")
        app.splash_count_lbl = tk.Label(hdr, text="1/5", bg=p["card"], fg=p["muted"], font=("Consolas", 8))
        app.splash_count_lbl.pack(side="right", padx=(0, 6))

    c_slist = make_card(t_splash, "Splash Lines & Shader VFX", right_builder=_splash_list_hdr)
    app.splash_rows_frame = tk.Frame(c_slist, bg=p["card"])
    app.splash_rows_frame.pack(fill="x")
    rebuild_splash_rows(app)

    if hasattr(app, "splash_vfx_speed"):
        tk.Frame(c_slist, bg=p["border"], height=1).pack(fill="x", pady=(6, 5))
        for lbl_tx, v_var, hi in (("VFX Speed", app.splash_vfx_speed, 300), ("VFX Glow", app.splash_vfx_glow, 200)):
            srw = tk.Frame(c_slist, bg=p["card"])
            srw.pack(fill="x", pady=1)
            tk.Label(srw, text=lbl_tx, bg=p["card"], fg=p["muted"], font=("Segoe UI", 8), width=11, anchor="w").pack(side="left")
            ModernSlider(srw, v_var, 0, hi, command=lambda _v: app._schedule_preview(20)).pack(side="left", fill="x", expand=True, padx=(2, 6))
            tk.Label(srw, textvariable=v_var, bg=p["card"], fg=p["fg"], font=("Consolas", 8), width=4, anchor="e").pack(side="right")


    # ==========================================================
    # TAB 4: MENU SFX
    # ==========================================================
    t_sfx = tab_pages["sfx"]

    c_spack = make_card(
        t_sfx,
        "Menu Sound Pack",
        right_builder=lambda hdr: make_button(
            hdr, "▶ Test Pack", app._preview_sfx_pack, bg=p["accent"], hover=p["accent_hi"], fg="#ffffff", padx=8, pady=1, font=("Segoe UI", 7, "bold")
        ).pack(side="right"),
    )
    pk_row = tk.Frame(c_spack, bg=p["card"])
    pk_row.pack(fill="x", pady=(0, 6))
    tk.Label(pk_row, text="Sound Pack", bg=p["card"], fg=p["muted"], font=("Segoe UI", 8), width=11, anchor="w").pack(side="left")
    pk_cb = ttk.Combobox(
        pk_row,
        textvariable=app.sfx_pack,
        values=menu_sfx.SFX_PACKS,
        state="readonly",
        style="Dark.TCombobox",
        font=("Segoe UI", 8),
    )
    pk_cb.pack(side="left", fill="x", expand=True, padx=(2, 0))
    pk_cb.bind("<<ComboboxSelected>>", lambda _e: app._preview_sfx_slot("sfx_confirm"))

    vol_row = tk.Frame(c_spack, bg=p["card"])
    vol_row.pack(fill="x", pady=2)
    tk.Label(vol_row, text="SFX Volume", bg=p["card"], fg=p["muted"], font=("Segoe UI", 8), width=11, anchor="w").pack(side="left")
    ModernSlider(vol_row, app.sfx_volume, 25, 150).pack(side="left", fill="x", expand=True, padx=(2, 6))
    tk.Label(vol_row, textvariable=app.sfx_volume, bg=p["card"], fg=p["fg"], font=("Consolas", 8), width=4, anchor="e").pack(side="right")

    c_sslots = make_card(
        t_sfx,
        "Custom Sound Overrides",
        right_builder=lambda hdr: make_button(
            hdr, "Clear All", app._clear_all_sfx, padx=8, pady=1, font=("Segoe UI", 7, "bold")
        ).pack(side="right"),
    )
    for slot_key, _, slot_label in menu_sfx.SFX_SLOTS:
        var = getattr(app, slot_key)
        rw = tk.Frame(c_sslots, bg=p["card"])
        rw.pack(fill="x", pady=3)
        tk.Label(rw, text=slot_label, bg=p["card"], fg=p["muted"], font=("Segoe UI", 8), width=12, anchor="w").pack(side="left")
        make_entry(rw, var, width=14, font=("Segoe UI", 8)).pack(side="left", fill="x", expand=True, padx=(2, 4), ipady=2)
        make_button(rw, "▶", lambda k=slot_key: app._preview_sfx_slot(k), padx=6, pady=2).pack(side="left", padx=(0, 3))
        make_button(rw, "Pick", lambda k=slot_key: app._pick_sfx_file(k), padx=7, pady=2).pack(side="left", padx=(0, 3))
        make_button(
            rw, "×", lambda v=var: v.set(""),
            bg=p["danger_bg"], hover=p["danger_hi"], fg=p["danger_fg"], padx=6, pady=2
        ).pack(side="left")

    tk.Label(
        c_sslots,
        text="Applies to Main Menu & Song List (UIScrollUp/Down, UIConfirm, UICancel).\nLeave slots blank to use the selected Sound Pack. WAV/MP3/OGG/OPUS/FLAC supported.",
        bg=p["card"],
        fg=p["dim"],
        font=("Segoe UI", 7),
        justify="left",
        anchor="w",
    ).pack(fill="x", pady=(6, 0))

    _switch_tab()

    # --- Right Preview Stage & Action Deck ---
    right = tk.Frame(
        body,
        bg=p["surface"],
        highlightbackground=p["border"],
        highlightthickness=1,
        padx=16,
        pady=12,
    )
    right.pack(side="right", fill="both", expand=True)

    ph = tk.Frame(right, bg=p["surface"])
    ph.pack(fill="x", pady=(0, 10))
    tk.Label(ph, text="LIVE PREVIEW", bg=p["surface"], fg=p["fg"], font=("Segoe UI", 9, "bold")).pack(side="left")
    app.preview_hint_lbl = tk.Label(
        ph,
        text="Editing all screens  •  Drag logo or splash",
        bg=p["surface"],
        fg=p["dim"],
        font=("Segoe UI", 8),
    )
    app.preview_hint_lbl.pack(side="left", padx=(8, 0))

    app.top_view_seg = SegmentedControl(
        ph,
        app.panel_scope,
        [("All", "all"), ("Title / Menu", "menu"), ("Song List", "songs")],
        command=app._on_panel_scope_change,
        on_reclick=app._on_top_tab_reclick,
        expand=False,
        active_bg=p["accent"],
        font=("Segoe UI", 8, "bold"),
        pady=3,
    )
    app.top_view_seg.buttons["menu"].configure(width=12)
    app.top_view_seg.pack(side="right")

    # Centered Viewport Bezel + Aligned Controls
    stage = tk.Frame(right, bg=p["surface"])
    stage.pack(fill="both", expand=True)

    center_col = tk.Frame(stage, bg=p["surface"])
    center_col.pack(anchor="center", expand=True)

    bezel = tk.Frame(
        center_col,
        bg="#080a0f",
        highlightbackground=p["border_hi"],
        highlightthickness=1,
        padx=5,
        pady=5,
    )
    bezel.pack(pady=(0, 14))

    app.preview_lbl = tk.Label(bezel, bg="#080a0f", width=544, height=306, cursor="fleur")
    app.preview_lbl.pack()
    app.preview_lbl.bind("<Button-1>", app._on_prev_press)
    app.preview_lbl.bind("<B1-Motion>", app._on_prev_drag)
    app.preview_lbl.bind("<ButtonRelease-1>", app._on_prev_release)

    # Action Deck (aligned cleanly to preview width)
    deck = tk.Frame(center_col, bg=p["surface"])
    deck.pack(fill="x")

    app.apply_btn = make_button(
        deck,
        "Apply Theme to Clone Hero",
        app._on_apply,
        bg=p["accent"],
        hover=p["accent_hi"],
        fg="#ffffff",
        font=("Segoe UI", 10, "bold"),
        pady=9,
    )
    app.apply_btn.pack(fill="x", pady=(0, 7))

    act = tk.Frame(deck, bg=p["surface"])
    act.pack(fill="x", pady=(0, 7))
    app.launch_btn = make_button(
        act,
        "Launch Clone Hero",
        app._on_launch,
        bg=p["green"],
        hover=p["green_hi"],
        fg="#ffffff",
        font=("Segoe UI", 9, "bold"),
        pady=8,
    )
    app.launch_btn.pack(side="left", fill="x", expand=True, padx=(0, 4))

    app.restore_btn = make_button(
        act,
        "Restore Stock",
        app._on_restore,
        bg=p["danger_bg"],
        hover=p["danger_hi"],
        fg=p["danger_fg"],
        font=("Segoe UI", 9, "bold"),
        pady=8,
        border="#4a2530",
    )
    app.restore_btn.pack(side="right", fill="x", expand=True, padx=(4, 0))

    app.cycle_btn = make_button(
        deck,
        "Theme Cycle: OFF — Select Favorites",
        app._open_cycle_dialog,
        bg=p["btn"],
        hover=p["btn_hi"],
        fg=p["fg"],
        font=("Segoe UI", 9, "bold"),
        pady=8,
        border=p["border_hi"],
    )
    app.cycle_btn.pack(fill="x")

    # --- Minimal Footer Status Bar ---
    sb = tk.Frame(app, bg="#090c11", highlightbackground=p["border"], highlightthickness=1, padx=14, pady=5)
    sb.pack(fill="x", side="bottom")
    tk.Label(sb, text="●", bg="#090c11", fg=p["accent"], font=("Segoe UI", 7)).pack(side="left", padx=(0, 6))
    tk.Label(sb, textvariable=app.status_text, bg="#090c11", fg=p["muted"], font=("Segoe UI", 8), anchor="w").pack(side="left", fill="x", expand=True)


def rebuild_splash_rows(app, focus_idx: int | None = None) -> None:
    p = PALETTE
    app.splash_swatches.clear()
    for w in app.splash_rows_frame.winfo_children():
        w.destroy()

    entries = []
    for idx, (tvar, cvar, vvar) in enumerate(app.splash_entries):
        row = tk.Frame(app.splash_rows_frame, bg=p["card"])
        row.pack(fill="x", pady=2)
        tk.Label(row, text=f"{idx + 1}", bg=p["card"], fg=p["dim"], font=("Consolas", 8), width=2, anchor="w").pack(side="left")
        sw_wrap, sw_btn = make_swatch(row, cvar.get(), lambda v=cvar, i=idx: app._pick_splash_color(v, i), width=22, height=20)
        sw_wrap.pack(side="left", padx=(1, 4))
        app.splash_swatches.append((cvar, sw_btn))

        ent = make_entry(row, tvar, width=14, font=("Segoe UI", 8))
        ent.pack(side="left", fill="x", expand=True, padx=(0, 4), ipady=2)
        ent.bind("<FocusIn>", lambda _e, i=idx: app._on_splash_focus(i))
        ent.bind("<KeyRelease>", lambda _e, i=idx: app._on_splash_edit(i))

        vcb = ttk.Combobox(
            row,
            textvariable=vvar,
            values=list(splash_vfx.SPLASH_VFX_MODES),
            state="readonly",
            style="Dark.TCombobox",
            width=9,
            font=("Segoe UI", 8),
        )
        vcb.pack(side="left", padx=(0, 4))
        vcb.bind("<<ComboboxSelected>>", lambda _e, i=idx: app._on_splash_vfx_change(i))

        make_button(
            row, "×", lambda i=idx: app._remove_splash_row(i),
            bg=p["danger_bg"], hover=p["danger_hi"], fg=p["danger_fg"], padx=5, pady=1, font=("Segoe UI", 8, "bold")
        ).pack(side="right")
        entries.append(ent)

    n = len(app.splash_entries)
    app.splash_count_lbl.configure(text=f"{n}/5")
    can_add = n < 5
    app.add_splash_btn.configure(
        state="normal" if can_add else "disabled",
        bg=p["btn"] if can_add else p["disabled_bg"],
        fg=p["fg"] if can_add else p["disabled_fg"],
    )
    if focus_idx is not None and 0 <= focus_idx < len(entries):
        entries[focus_idx].focus_set()


def update_scope_ui(app) -> None:
    sc = app.panel_scope.get()
    mv = getattr(app, "menu_view", "menu")
    if sc == "songs":
        c_lbl, o_lbl = "Song Panel Color", "Song Opacity"
        b_txt, b_col = "● Song List", "#4ade80"
    elif sc == "menu":
        c_lbl, o_lbl = "Menu Panel Color", "Menu Opacity"
        b_txt, b_col = "● Title / Menu", "#38bdf8"
    else:
        c_lbl, o_lbl = "Panel Color", "Panel Opacity"
        b_txt, b_col = "● All Screens", PALETTE["accent"]

    if hasattr(app, "panel_color_lbl"):
        app.panel_color_lbl.configure(text=c_lbl)
    if hasattr(app, "panel_op_lbl"):
        app.panel_op_lbl.configure(text=o_lbl)
    for attr in ("colors_scope_badge", "media_scope_badge"):
        if hasattr(app, attr):
            getattr(app, attr).configure(text=b_txt, fg=b_col)

    if hasattr(app, "top_view_seg") and "menu" in app.top_view_seg.buttons:
        m_txt = ("Title ⇄" if mv == "title" else "Main Menu ⇄") if sc == "menu" else "Title / Menu"
        app.top_view_seg.buttons["menu"].configure(text=m_txt)

    if hasattr(app, "preview_hint_lbl"):
        if sc == "menu":
            hint = "Click tab again to toggle Title / Main Menu"
        elif sc == "songs":
            hint = "Editing Song List background & panels independently"
        else:
            hint = "Editing all screens  •  Drag logo or splash"
        app.preview_hint_lbl.configure(text=hint)


def update_env_badges(app) -> None:
    dd = Path(app.data_dir.get().strip()) if app.data_dir.get().strip() else None
    if dd and (dd / "level1").is_file() and (dd / "level2").is_file():
        app.engine_badge.configure(text="● Clone Hero Ready", bg="#102a1f", fg="#4ade80")
    else:
        app.engine_badge.configure(text="● Select Game Folder", bg="#2c2214", fg="#fbbf24")


def update_cycle_btn(app) -> None:
    if app._is_busy:
        return
    p = PALETTE
    mod = sys.modules[app.__class__.__module__]
    favs = mod.valid_cycle_favorites(app.cycle_cfg, app.presets)
    enabled = bool(app.cycle_cfg.get("enabled")) and bool(favs)
    if enabled:
        nxt = mod.peek_next_cycle_preset(app.cycle_cfg, app.presets)
        plural = "Theme" if len(favs) == 1 else "Themes"
        app.cycle_btn._norm_bg = p["violet"]
        app.cycle_btn._hov_bg = p["violet_hi"]
        app.cycle_btn.configure(
            text=f"Theme Cycle: ON ({len(favs)} {plural})  •  Next: {nxt}",
            bg=p["violet"],
            fg="#ffffff",
            highlightbackground="#7c3aed",
        )
    else:
        app.cycle_btn._norm_bg = p["btn"]
        app.cycle_btn._hov_bg = p["btn_hi"]
        lbl = f"Theme Cycle: OFF  •  {len(favs)} Favorites Saved" if favs else "Theme Cycle: OFF  •  Select Favorites"
        app.cycle_btn.configure(
            text=lbl,
            bg=p["btn"],
            fg=p["muted"],
            highlightbackground=p["border_hi"],
        )


def set_busy(app, busy: bool) -> None:
    p = PALETTE
    app._is_busy = busy
    if busy:
        app._stop_vid_preview()
        if hasattr(app, "_stop_vfx_preview"):
            app._stop_vfx_preview()
        app._kill_vid_proc()
        app._vid_photo_cache.clear()
        if hasattr(app, "_vid_comp_cache"):
            app._vid_comp_cache.clear()
        gc.collect()
    elif app._vid_frames_raw and app.active_bg_video.get().strip() and app._vid_job is None:
        app._vid_job = app.after(50, app._tick_video_preview)
    elif getattr(app, "_vfx_draw_info", None) is not None and not app._vid_frames_raw and getattr(app, "_vfx_job", None) is None:
        app._vfx_job = app.after(60, app._tick_vfx_preview)

    st = "disabled" if busy else "normal"
    cur = "arrow" if busy else "hand2"
    app.apply_btn.configure(state=st, cursor=cur, bg=p["disabled_bg"] if busy else p["accent"], fg=p["disabled_fg"] if busy else "#ffffff")
    app.launch_btn.configure(state=st, cursor=cur, bg=p["disabled_bg"] if busy else p["green"], fg=p["disabled_fg"] if busy else "#ffffff")
    app.restore_btn.configure(state=st, cursor=cur, bg=p["disabled_bg"] if busy else p["danger_bg"], fg=p["disabled_fg"] if busy else p["danger_fg"])
    if busy:
        app.cycle_btn.configure(state="disabled", cursor="arrow", bg=p["disabled_bg"], fg=p["disabled_fg"], highlightbackground=p["border"])
    else:
        app.cycle_btn.configure(state="normal", cursor="hand2")
        update_cycle_btn(app)


def fit_window(app) -> None:
    app.update_idletasks()
    rw = min(max(app.winfo_reqwidth() + 18, 1020), app.winfo_screenwidth() - 40)
    rh = min(max(app.winfo_reqheight() + 18, 630), app.winfo_screenheight() - 68)
    app.minsize(980, 600)
    x = max(10, (app.winfo_screenwidth() - rw) // 2)
    y = max(8, (app.winfo_screenheight() - rh - 36) // 2)
    app.geometry(f"{rw}x{rh}+{x}+{y}")


def open_cycle_dialog(app) -> None:
    if app._is_busy:
        return
    p = PALETTE
    mod = sys.modules[app.__class__.__module__]

    dlg = tk.Toplevel(app)
    dlg.title("Theme Cycle — Favorite Themes")
    dlg.configure(bg=p["bg"])
    dlg.resizable(False, False)
    dlg.transient(app)
    dlg.grab_set()

    w, h = 430, 515
    x = app.winfo_x() + max(20, (app.winfo_width() - w) // 2)
    y = app.winfo_y() + max(20, (app.winfo_height() - h) // 2)
    dlg.geometry(f"{w}x{h}+{x}+{y}")
    dlg.after(10, lambda: apply_dark_titlebar(dlg))

    wrap = tk.Frame(dlg, bg=p["bg"], padx=16, pady=14)
    wrap.pack(fill="both", expand=True)

    enabled_var = tk.BooleanVar(value=bool(app.cycle_cfg.get("enabled")))
    mode_var = tk.StringVar(value=app.cycle_cfg.get("mode", "order"))
    saved_favs = set(mod.valid_cycle_favorites(app.cycle_cfg, app.presets))

    tk.Checkbutton(
        wrap,
        text="Cycle favorite themes every time Clone Hero opens",
        variable=enabled_var,
        bg=p["bg"], fg=p["fg"], selectcolor=p["input"],
        activebackground=p["bg"], activeforeground=p["fg"],
        font=("Segoe UI", 9, "bold"),
    ).pack(anchor="w")

    mrow = tk.Frame(wrap, bg=p["bg"])
    mrow.pack(fill="x", pady=(8, 10))
    tk.Label(mrow, text="Order:", bg=p["bg"], fg=p["muted"], font=("Segoe UI", 8)).pack(side="left", padx=(0, 8))
    SegmentedControl(
        mrow,
        mode_var,
        [("In Order", "order"), ("Random", "random")],
        expand=True,
        font=("Segoe UI", 8, "bold"),
        pady=3,
    ).pack(side="left", fill="x", expand=True)

    hdr = tk.Frame(wrap, bg=p["bg"])
    hdr.pack(fill="x", pady=(2, 5))
    tk.Label(hdr, text="FAVORITE THEMES", bg=p["bg"], fg=p["dim"], font=("Segoe UI", 7, "bold")).pack(side="left")

    list_outer = tk.Frame(wrap, bg=p["surface"], highlightbackground=p["border"], highlightthickness=1)
    list_outer.pack(fill="both", expand=True, pady=(0, 12))

    cv = tk.Canvas(list_outer, bg=p["surface"], highlightthickness=0, height=185)
    sb = ttk.Scrollbar(list_outer, orient="vertical", command=cv.yview, style="Dark.Vertical.TScrollbar")
    cv.configure(yscrollcommand=sb.set)
    sb.pack(side="right", fill="y", padx=(0, 2), pady=2)
    cv.pack(side="left", fill="both", expand=True)

    inner = tk.Frame(cv, bg=p["surface"], padx=10, pady=8)
    win_id = cv.create_window((0, 0), window=inner, anchor="nw")
    inner.bind("<Configure>", lambda _e: cv.configure(scrollregion=cv.bbox("all")))
    cv.bind("<Configure>", lambda e: cv.itemconfigure(win_id, width=e.width))

    check_vars: list[tuple[str, tk.BooleanVar]] = []

    def _on_fav_toggle():
        if any(v.get() for _, v in check_vars) and not saved_favs and not enabled_var.get():
            enabled_var.set(True)

    for pname, pcfg in app.presets.items():
        var = tk.BooleanVar(value=pname in saved_favs)
        row = tk.Frame(inner, bg=p["card"], highlightbackground=p["border"], highlightthickness=1, padx=8, pady=4)
        row.pack(fill="x", pady=2)
        acc = _clean_hex(pcfg.get("accent", "#e11d48"))
        tk.Frame(row, bg=acc, width=4, height=16).pack(side="left", padx=(0, 8))
        tk.Checkbutton(
            row, text=pname, variable=var, bg=p["card"], fg=p["fg"],
            selectcolor=p["input"], activebackground=p["card"], activeforeground=p["fg"],
            font=("Segoe UI", 9), command=_on_fav_toggle,
        ).pack(side="left", anchor="w")
        check_vars.append((pname, var))

    def _set_all(val: bool):
        for _, v in check_vars:
            v.set(val)
        if val:
            enabled_var.set(True)

    make_button(hdr, "Clear", lambda: _set_all(False), bg=p["danger_bg"], hover=p["danger_hi"], fg=p["danger_fg"], padx=8, pady=1, font=("Segoe UI", 7, "bold")).pack(side="right")
    make_button(hdr, "Select All", lambda: _set_all(True), padx=8, pady=1, font=("Segoe UI", 7, "bold")).pack(side="right", padx=(0, 4))

    def _save_and_close(close: bool = True):
        chosen_favs = [name for name, v in check_vars if v.get()]
        app.cycle_cfg["favorites"] = chosen_favs
        app.cycle_cfg["enabled"] = bool(enabled_var.get()) and bool(chosen_favs)
        app.cycle_cfg["mode"] = mode_var.get()
        app.cycle_cfg["data_dir"] = app.data_dir.get().strip()
        if app.cycle_cfg["favorites"]:
            app.cycle_cfg["next_index"] = int(app.cycle_cfg.get("next_index", 0)) % len(app.cycle_cfg["favorites"])
        else:
            app.cycle_cfg["next_index"] = 0
        mod.save_cycle_config(app.cycle_cfg)
        update_cycle_btn(app)
        if close:
            dlg.destroy()

    def _make_shortcut():
        dd = Path(app.data_dir.get().strip())
        if not (dd / "sharedassets1.assets").is_file():
            messagebox.showerror("Invalid Folder", "Select your Clone Hero_Data folder first.", parent=dlg)
            return
        _save_and_close(close=False)
        try:
            lnk_path = mod.create_cycle_desktop_shortcut(dd)
            messagebox.showinfo(
                "Desktop Shortcut Created",
                f"Created shortcut on your Desktop:\n{Path(lnk_path).name}\n\nOpen Clone Hero using that shortcut anytime to automatically cycle through your favorite themes.",
                parent=dlg,
            )
        except Exception as e:
            messagebox.showerror("Shortcut Failed", str(e), parent=dlg)

    make_button(
        wrap,
        "Create Desktop Shortcut (Auto-Cycle Launcher)",
        _make_shortcut,
        bg="#1e293b",
        hover="#29364d",
        fg=p["fg"],
        font=("Segoe UI", 8, "bold"),
        pady=7,
        border=p["border_hi"],
    ).pack(fill="x", pady=(0, 10))

    btns = tk.Frame(wrap, bg=p["bg"])
    btns.pack(fill="x")
    make_button(
        btns, "Save", lambda: _save_and_close(True),
        bg=p["violet"], hover=p["violet_hi"], fg="#ffffff",
        font=("Segoe UI", 9, "bold"), pady=9,
    ).pack(side="left", fill="x", expand=True, padx=(0, 5))
    make_button(
        btns, "Cancel", dlg.destroy,
        bg=p["btn"], hover=p["btn_hi"], fg=p["fg"],
        font=("Segoe UI", 9), pady=9,
    ).pack(side="right", fill="x", expand=True, padx=(5, 0))


# ---------------------------------------------------------------------------
# Installer into ch_theme_studio.py
# ---------------------------------------------------------------------------
def _replace_method(src: str, start_sig: str, end_sig: str, new_body: str, label: str) -> str:
    i1 = src.find(start_sig)
    if i1 == -1:
        raise RuntimeError(f"Start anchor not found: {label}")
    i2 = src.find(end_sig, i1)
    if i2 == -1:
        raise RuntimeError(f"End anchor not found: {label}")
    return src[:i1] + new_body + src[i2:]


def install_into_studio() -> None:
    target = Path(__file__).resolve().parent / "ch_theme_studio.py"
    if not target.is_file():
        raise FileNotFoundError(f"Could not find {target}")
    s = target.read_text(encoding="utf-8")

    if "import ui_theme" not in s:
        s = s.replace("import splash_vfx\n", "import splash_vfx\nimport ui_theme\n", 1)

    s = _replace_method(
        s,
        "    def _build_ui(self):\n",
        "    def _pick_splash_color(",
        (
            "    def _build_ui(self):\n"
            "        ui_theme.build_studio_ui(self)\n\n"
            "    def _update_cycle_btn(self):\n"
            "        ui_theme.update_cycle_btn(self)\n\n"
            "    def _open_cycle_dialog(self):\n"
            "        ui_theme.open_cycle_dialog(self)\n\n"
            "    def _rebuild_splash_rows(self, focus_idx: int | None = None):\n"
            "        ui_theme.rebuild_splash_rows(self, focus_idx)\n\n"
        ),
        "ui_core",
    )

    s = s.replace("        self.left_canvas.update_idletasks()\n        self.left_canvas.yview_moveto(1.0)\n", "")

    s = _replace_method(
        s,
        "    def _fit_window(self):\n",
        "    def _reset_logo_pos(self):\n",
        "    def _fit_window(self):\n        ui_theme.fit_window(self)\n\n",
        "fit_window",
    )
    s = _replace_method(
        s,
        "    def _update_env_badges(self):\n",
        "    def _browse_data_dir(self):\n",
        "    def _update_env_badges(self):\n        ui_theme.update_env_badges(self)\n\n",
        "env_badges",
    )
    s = _replace_method(
        s,
        "    def _set_busy(self, busy: bool):\n",
        "    def _validate_ready(self)",
        "    def _set_busy(self, busy: bool):\n        ui_theme.set_busy(self, busy)\n\n",
        "set_busy",
    )

    target.write_text(s, encoding="utf-8")
    print("UPGRADED UI TO SLEEK STUDIO THEME OK")


if __name__ == "__main__":
    install_into_studio()
