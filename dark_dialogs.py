"""Dark-themed drop-in replacements for tkinter messagebox and simpledialog."""
from __future__ import annotations

import ctypes
import sys
import os
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog

_FALLBACK_PALETTE = {
    "bg": "#111318",
    "surface": "#171a21",
    "card": "#1f2430",
    "border": "#2d3446",
    "fg": "#eef2f7",
    "muted": "#9aa4b5",
    "dim": "#6e788a",
    "accent": "#ff6a00",
    "accent_hi": "#ff852d",
    "green": "#16a34a",
    "green_hi": "#22c55e",
    "danger_bg": "#3b1820",
    "danger_hi": "#57212d",
    "danger_fg": "#fca5a5",
    "btn_bg": "#252b38",
    "btn_hi": "#323a4b",
}


def _get_palette() -> dict[str, str]:
    pal = dict(_FALLBACK_PALETTE)
    try:
        import ui_theme
        for attr in ("PALETTE", "THEME", "COLORS", "P"):
            cand = getattr(ui_theme, attr, None)
            if isinstance(cand, dict) and "surface" in cand:
                for k, v in cand.items():
                    if isinstance(v, str) and v.startswith("#"):
                        pal[k] = v
                break
    except Exception:
        pass
    return pal


def _hex_to_colorref(h: str) -> int:
    s = h.lstrip("#")
    if len(s) != 6:
        return 0x00211A17
    r, g, b = int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16)
    return (b << 16) | (g << 8) | r


def _style_dark_titlebar(win: tk.Toplevel, p: dict[str, str]) -> None:
    if sys.platform != "win32":
        return
    try:
        win.update_idletasks()
        hwnd = ctypes.windll.user32.GetParent(win.winfo_id()) or win.winfo_id()
        dwm = ctypes.windll.dwmapi.DwmSetWindowAttribute
        dark = ctypes.c_int(1)
        for attr in (20, 19):
            dwm(hwnd, attr, ctypes.byref(dark), ctypes.sizeof(dark))
        cap = ctypes.c_int(_hex_to_colorref(p["surface"]))
        txt = ctypes.c_int(_hex_to_colorref(p["fg"]))
        brd = ctypes.c_int(_hex_to_colorref(p["border"]))
        dwm(hwnd, 35, ctypes.byref(cap), ctypes.sizeof(cap))
        dwm(hwnd, 36, ctypes.byref(txt), ctypes.sizeof(txt))
        dwm(hwnd, 34, ctypes.byref(brd), ctypes.sizeof(brd))
    except Exception:
        pass


def _make_btn(
    parent: tk.Misc,
    text: str,
    command,
    bg: str,
    hover: str,
    fg: str = "#ffffff",
    min_w: int = 9,
) -> tk.Button:
    btn = tk.Button(
        parent,
        text=text,
        command=command,
        bg=bg,
        fg=fg,
        activebackground=hover,
        activeforeground=fg,
        relief="flat",
        bd=0,
        highlightthickness=0,
        cursor="hand2",
        font=("Segoe UI", 9, "bold"),
        padx=14,
        pady=5,
        width=min_w,
    )
    btn.bind("<Enter>", lambda _e: btn.configure(bg=hover))
    btn.bind("<Leave>", lambda _e: btn.configure(bg=bg))
    return btn


def _resolve_master(parent: tk.Misc | None) -> tuple[tk.Misc | None, bool]:
    master = parent if parent is not None else getattr(tk, "_default_root", None)
    if master is None:
        return None, False
    try:
        return master, bool(master.winfo_exists() and master.winfo_viewable())
    except Exception:
        return None, False


def _get_resource_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(getattr(sys, "_MEIPASS", Path(sys.executable).resolve().parent))
    return Path(__file__).resolve().parent


_MODAL_HICON_CACHE: dict[str, tuple[int, int]] = {}


def _find_app_ico() -> Path | None:
    res = _get_resource_dir()
    for base in (res, Path(__file__).resolve().parent):
        ico = base / "app_icon.ico"
        if ico.is_file():
            return ico
    return None


def _get_win32_hicons(ico_path: Path) -> tuple[int, int]:
    key = str(ico_path).lower()
    if key in _MODAL_HICON_CACHE:
        return _MODAL_HICON_CACHE[key]
    from ctypes import wintypes

    user32 = ctypes.windll.user32
    load_img = user32.LoadImageW
    load_img.argtypes = [
        wintypes.HINSTANCE,
        wintypes.LPCWSTR,
        wintypes.UINT,
        ctypes.c_int,
        ctypes.c_int,
        wintypes.UINT,
    ]
    load_img.restype = wintypes.HANDLE

    sm_x = max(32, user32.GetSystemMetrics(49) or 16)
    sm_y = max(32, user32.GetSystemMetrics(50) or 16)
    lg_x = max(64, user32.GetSystemMetrics(11) or 32)
    lg_y = max(64, user32.GetSystemMetrics(12) or 32)

    IMAGE_ICON = 1
    LR_LOADFROMFILE = 0x0010
    h_sm = int(load_img(None, str(ico_path), IMAGE_ICON, sm_x, sm_y, LR_LOADFROMFILE) or 0)
    h_lg = int(load_img(None, str(ico_path), IMAGE_ICON, lg_x, lg_y, LR_LOADFROMFILE) or 0)
    _MODAL_HICON_CACHE[key] = (h_sm, h_lg)
    return h_sm, h_lg


def _apply_modal_icon(win: tk.Toplevel, master: tk.Misc | None = None) -> None:
    try:
        if not win.winfo_exists():
            return
    except Exception:
        return

    ico = _find_app_ico()
    if ico is not None:
        try:
            win.iconbitmap(str(ico))
        except Exception:
            pass

    if sys.platform == "win32":
        try:
            from ctypes import wintypes

            user32 = ctypes.windll.user32
            get_parent = user32.GetParent
            get_parent.argtypes = [wintypes.HWND]
            get_parent.restype = wintypes.HWND

            send_msg = user32.SendMessageW
            send_msg.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
            send_msg.restype = ctypes.c_ssize_t

            hwnd = get_parent(win.winfo_id()) or win.winfo_id()
            if hwnd:
                WM_SETICON = 0x0080
                if ico is not None:
                    h_sm, h_lg = _get_win32_hicons(ico)
                    if h_sm:
                        send_msg(hwnd, WM_SETICON, 0, h_sm)
                    if h_lg:
                        send_msg(hwnd, WM_SETICON, 1, h_lg)
                else:
                    send_msg(hwnd, WM_SETICON, 0, 0)
                    send_msg(hwnd, WM_SETICON, 1, 0)
        except Exception:
            pass



def _create_modal(title: str, parent: tk.Misc | None, p: dict[str, str]):
    master, viewable = _resolve_master(parent)
    win = tk.Toplevel(master) if master is not None else tk.Toplevel()
    win.withdraw()
    win.title(str(title or "Theme Studio"))
    win.configure(bg=p["surface"])
    win.resizable(False, False)
    if viewable and master is not None:
        win.transient(master)
    return win, master, viewable


def _show_modal_centered(
    win: tk.Toplevel,
    master: tk.Misc | None,
    viewable: bool,
    p: dict[str, str],
    min_w: int = 420,
    min_h: int = 135,
) -> None:
    win.update_idletasks()
    w = max(min_w, win.winfo_reqwidth() + 10)
    h = max(min_h, win.winfo_reqheight() + 14)
    sw = win.winfo_screenwidth()
    sh = win.winfo_screenheight()
    if viewable and master is not None:
        try:
            mx, my = master.winfo_rootx(), master.winfo_rooty()
            mw, mh = master.winfo_width(), master.winfo_height()
            x = mx + (mw - w) // 2
            y = my + (mh - h) // 2
        except Exception:
            x, y = (sw - w) // 2, (sh - h) // 2
    else:
        x, y = (sw - w) // 2, (sh - h) // 2
    x = max(20, min(x, sw - w - 20))
    y = max(20, min(y, sh - h - 40))
    win.geometry(f"{w}x{h}+{x}+{y}")
    _style_dark_titlebar(win, p)
    win.deiconify()
    _apply_modal_icon(win, master)
    win.after(15, lambda: _apply_modal_icon(win, master))
    _style_dark_titlebar(win, p)
    try:
        win.grab_set()
    except Exception:
        pass
    win.focus_force()


def askstring(
    title: str,
    prompt: str,
    initialvalue: str | None = "",
    parent: tk.Misc | None = None,
    show: str | None = None,
    **_kwargs,
) -> str | None:
    p = _get_palette()
    win, master, viewable = _create_modal(title, parent, p)
    result: dict[str, str | None] = {"val": None}

    body = tk.Frame(win, bg=p["surface"], padx=20, pady=16)
    body.pack(fill="both", expand=True)

    tk.Label(
        body,
        text=str(prompt or ""),
        bg=p["surface"],
        fg=p["fg"],
        font=("Segoe UI", 9, "bold"),
        anchor="w",
        justify="left",
        wraplength=390,
    ).pack(fill="x", pady=(0, 8))

    var = tk.StringVar(value="" if initialvalue is None else str(initialvalue))
    eframe = tk.Frame(
        body,
        bg=p["bg"],
        highlightbackground=p["border"],
        highlightcolor=p["accent"],
        highlightthickness=1,
        padx=8,
        pady=5,
    )
    eframe.pack(fill="x", pady=(0, 16))

    ent_kw = dict(
        textvariable=var,
        bg=p["bg"],
        fg=p["fg"],
        insertbackground=p["fg"],
        selectbackground=p["accent"],
        selectforeground="#ffffff",
        relief="flat",
        bd=0,
        highlightthickness=0,
        font=("Segoe UI", 10),
    )
    if show:
        ent_kw["show"] = show
    ent = tk.Entry(eframe, **ent_kw)
    ent.pack(fill="x")
    ent.bind("<FocusIn>", lambda _e: eframe.configure(highlightbackground=p["accent"]))
    ent.bind("<FocusOut>", lambda _e: eframe.configure(highlightbackground=p["border"]))

    def _ok(_e=None):
        result["val"] = var.get()
        win.destroy()

    def _cancel(_e=None):
        result["val"] = None
        win.destroy()

    btns = tk.Frame(body, bg=p["surface"])
    btns.pack(fill="x")
    low_t = str(title or "").lower()
    ok_bg = p["green"] if "save" in low_t else p["accent"]
    ok_hi = p["green_hi"] if "save" in low_t else p["accent_hi"]
    ok_lbl = "Save" if "save" in low_t else "OK"

    _make_btn(btns, "Cancel", _cancel, bg=p["btn_bg"], hover=p["btn_hi"], fg=p["fg"]).pack(side="right")
    _make_btn(btns, ok_lbl, _ok, bg=ok_bg, hover=ok_hi, fg="#ffffff").pack(side="right", padx=(0, 8))

    win.bind("<Return>", _ok)
    win.bind("<Escape>", _cancel)
    win.protocol("WM_DELETE_WINDOW", _cancel)

    _show_modal_centered(win, master, viewable, p, min_w=430, min_h=145)
    ent.focus_set()
    ent.select_range(0, "end")
    ent.icursor("end")
    win.wait_window()
    return result["val"]


def _run_message(
    title: str,
    message: str,
    kind: str,
    buttons: tuple[tuple[str, object, str], ...],
    default_val,
    parent: tk.Misc | None = None,
):
    p = _get_palette()
    win, master, viewable = _create_modal(title, parent, p)
    result = {"val": default_val}

    badge_map = {
        "info": ("i", p["accent"], "#ffffff"),
        "warning": ("!", "#d97706", "#ffffff"),
        "error": ("×", "#dc2626", "#ffffff"),
        "question": ("?", p["accent"], "#ffffff"),
    }
    sym, b_bg, b_fg = badge_map.get(kind, ("i", p["accent"], "#ffffff"))

    body = tk.Frame(win, bg=p["surface"], padx=20, pady=18)
    body.pack(fill="both", expand=True)

    btns = tk.Frame(body, bg=p["surface"])
    btns.pack(side="bottom", fill="x", pady=(14, 0))

    top = tk.Frame(body, bg=p["surface"])
    top.pack(fill="both", expand=True)

    badge = tk.Label(
        top,
        text=sym,
        bg=b_bg,
        fg=b_fg,
        font=("Segoe UI", 12, "bold"),
        width=2,
        height=1,
    )
    badge.pack(side="left", anchor="n", padx=(0, 12), pady=(1, 0))

    tk.Label(
        top,
        text=str(message or ""),
        bg=p["surface"],
        fg=p["fg"],
        font=("Segoe UI", 9),
        anchor="w",
        justify="left",
        wraplength=350,
    ).pack(side="left", fill="both", expand=True)

    style_map = {
        "primary": (p["accent"], p["accent_hi"], "#ffffff"),
        "green": (p["green"], p["green_hi"], "#ffffff"),
        "danger": ("#dc2626", "#ef4444", "#ffffff"),
        "secondary": (p["btn_bg"], p["btn_hi"], p["fg"]),
    }

    def _choose(val):
        result["val"] = val
        win.destroy()

    for lbl, val, style_key in reversed(buttons):
        bg, hi, fg = style_map.get(style_key, style_map["secondary"])
        _make_btn(btns, lbl, lambda v=val: _choose(v), bg=bg, hover=hi, fg=fg).pack(side="right", padx=(8, 0))

    first_val = buttons[0][1]
    win.bind("<Return>", lambda _e: _choose(first_val))
    win.bind("<Escape>", lambda _e: _choose(default_val))
    win.protocol("WM_DELETE_WINDOW", lambda: _choose(default_val))

    _show_modal_centered(win, master, viewable, p, min_w=430, min_h=138)
    win.wait_window()
    return result["val"]


def askyesno(title: str, message: str, parent: tk.Misc | None = None, **_kwargs) -> bool:
    low = f"{title} {message}".lower()
    if any(w in low for w in ("delete", "remove", "restore")):
        yes_style, kind = "danger", "warning"
    elif "overwrite" in low or "replace" in low:
        yes_style, kind = "primary", "warning"
    else:
        yes_style, kind = "green", "question"
    return bool(
        _run_message(
            title,
            message,
            kind=kind,
            buttons=(("Yes", True, yes_style), ("No", False, "secondary")),
            default_val=False,
            parent=parent,
        )
    )


def askokcancel(title: str, message: str, parent: tk.Misc | None = None, **_kwargs) -> bool:
    low = f"{title} {message}".lower()
    ok_style = "danger" if any(w in low for w in ("delete", "restore")) else "primary"
    return bool(
        _run_message(
            title,
            message,
            kind="question",
            buttons=(("OK", True, ok_style), ("Cancel", False, "secondary")),
            default_val=False,
            parent=parent,
        )
    )


def showinfo(title: str, message: str, parent: tk.Misc | None = None, **_kwargs) -> str:
    _run_message(
        title,
        message,
        kind="info",
        buttons=(("OK", "ok", "primary"),),
        default_val="ok",
        parent=parent,
    )
    return "ok"


def showwarning(title: str, message: str, parent: tk.Misc | None = None, **_kwargs) -> str:
    _run_message(
        title,
        message,
        kind="warning",
        buttons=(("OK", "ok", "primary"),),
        default_val="ok",
        parent=parent,
    )
    return "ok"


def showerror(title: str, message: str, parent: tk.Misc | None = None, **_kwargs) -> str:
    _run_message(
        title,
        message,
        kind="error",
        buttons=(("OK", "ok", "danger"),),
        default_val="ok",
        parent=parent,
    )
    return "ok"


def _normalize_ch_data_dir(raw_path: Path) -> Path | None:
    """Resolve either a Clone Hero root folder or Clone Hero_Data folder."""
    if not raw_path or not raw_path.is_dir():
        return None
    for cand in (
        raw_path,
        raw_path / "Clone Hero_Data",
        raw_path / "Clone Hero" / "Clone Hero_Data",
    ):
        if cand.is_dir() and (cand / "sharedassets1.assets").is_file():
            return cand
    return None


def _list_scan_drives() -> list[Path]:
    if sys.platform != "win32":
        return [Path("/")]
    drives: list[Path] = []
    try:
        k32 = ctypes.windll.kernel32
        mask = k32.GetLogicalDrives()
        for idx in range(26):
            if mask & (1 << idx):
                root = f"{chr(65 + idx)}:\\"
                dtype = k32.GetDriveTypeW(root)
                # 2 = removable, 3 = fixed local disk (skip CD-ROM / offline network drives)
                if dtype in (2, 3) and os.path.isdir(root):
                    drives.append(Path(root))
    except Exception:
        pass
    if not drives:
        for ch in "CDEFGHIJKLMNOPQRSTUVWXYZ":
            r = Path(f"{ch}:\\")
            if r.is_dir():
                drives.append(r)
    return drives


_SKIP_SCAN_DIRS = {
    "windows",
    "$recycle.bin",
    "system volume information",
    "programdata",
    "recovery",
    "perflogs",
    "msocache",
    "config.msi",
    "boot",
    "efi",
    "winsxs",
    "intel",
    "amd",
    "nvidia",
    "drivers",
    "node_modules",
    ".git",
    ".venv",
    "venv",
    "__pycache__",
    "appdata",
    "onedrivetemp",
}


def _scan_drives_for_ch(cancel_ev: threading.Event, progress_cb) -> Path | None:
    drives = _list_scan_drives()

    # Phase 1: fast check of common install folders on every drive
    home = Path.home()
    quick_bases = [
        home / "Desktop",
        home / "Downloads",
        home / "Documents",
        home / "Games",
    ]
    for drv in drives:
        quick_bases.extend(
            [
                drv / "Clone Hero",
                drv / "Clone Hero" / "Clone Hero",
                drv / "Games",
                drv / "Games" / "Clone Hero",
                drv / "Games" / "Clone Hero" / "Clone Hero",
                drv / "Program Files" / "Clone Hero",
                drv / "Program Files (x86)" / "Clone Hero",
            ]
        )

    seen_quick: set[str] = set()
    for base in quick_bases:
        if cancel_ev.is_set():
            return None
        key = str(base).lower()
        if key in seen_quick or not base.is_dir():
            continue
        seen_quick.add(key)
        progress_cb(f"Quick scan: {base}")
        hit = _normalize_ch_data_dir(base)
        if hit:
            return hit
        # Check one level down inside common parent folders (e.g. F:\Games\<anything>)
        try:
            with os.scandir(base) as it:
                for entry in it:
                    if cancel_ev.is_set():
                        return None
                    try:
                        if entry.is_dir(follow_symlinks=False):
                            hit = _normalize_ch_data_dir(Path(entry.path))
                            if hit:
                                return hit
                    except OSError:
                        pass
        except OSError:
            pass

    # Phase 2: full drive walk (non-blocking, skips Windows/system directories & junctions)
    import time as _time

    last_tick = 0.0
    for drv in drives:
        if cancel_ev.is_set():
            return None
        stack = [str(drv)]
        while stack:
            if cancel_ev.is_set():
                return None
            cur = stack.pop()
            now = _time.monotonic()
            if now - last_tick >= 0.12:
                last_tick = now
                progress_cb(f"Scanning {cur}")
            try:
                with os.scandir(cur) as it:
                    for entry in it:
                        if cancel_ev.is_set():
                            return None
                        try:
                            if not entry.is_dir(follow_symlinks=False):
                                continue
                        except OSError:
                            continue
                        low = entry.name.lower()
                        if low == "clone hero_data":
                            cand = Path(entry.path)
                            if (cand / "sharedassets1.assets").is_file():
                                return cand
                            continue
                        if low in _SKIP_SCAN_DIRS or low.startswith("$"):
                            continue
                        stack.append(entry.path)
            except OSError:
                continue
    return None


def ask_clone_hero_setup(parent: tk.Misc | None = None) -> Path | None:
    """First-run dark dialog asking whether to scan drives for Clone Hero_Data or browse manually."""
    p = _get_palette()
    win, master, viewable = _create_modal("Locate Clone Hero", parent, p)
    result: dict[str, Path | None] = {"path": None}
    cancel_ev = threading.Event()
    scanning = {"active": False}
    found_holder: dict[str, Path | None] = {"path": None}

    body = tk.Frame(win, bg=p["surface"], padx=22, pady=18)
    body.pack(fill="both", expand=True)

    head = tk.Frame(body, bg=p["surface"])
    head.pack(fill="x", pady=(0, 10))
    tk.Label(
        head,
        text="CH",
        bg=p["accent"],
        fg="#ffffff",
        font=("Segoe UI", 10, "bold"),
        padx=7,
        pady=3,
    ).pack(side="left", padx=(0, 10))
    tk.Label(
        head,
        text="Clone Hero Folder Setup",
        bg=p["surface"],
        fg=p["fg"],
        font=("Segoe UI", 11, "bold"),
        anchor="w",
    ).pack(side="left", fill="x", expand=True)

    tk.Label(
        body,
        text=(
            "Theme Studio needs your Clone Hero_Data folder before it can apply themes.\n"
            "Would you like to scan your drives automatically, or point to the folder manually?"
        ),
        bg=p["surface"],
        fg=p["muted"],
        font=("Segoe UI", 9),
        anchor="w",
        justify="left",
        wraplength=425,
    ).pack(fill="x", pady=(0, 12))

    btn_bar = tk.Frame(body, bg=p["surface"])
    btn_bar.pack(side="bottom", fill="x", pady=(14, 0))

    status_box = tk.Frame(
        body,
        bg=p["card"],
        highlightbackground=p["border"],
        highlightthickness=1,
        padx=10,
        pady=8,
    )
    status_box.pack(fill="both", expand=True)
    status_var = tk.StringVar(value="Ready — choose Scan Drives or Select Manually below.")
    status_lbl = tk.Label(
        status_box,
        textvariable=status_var,
        bg=p["card"],
        fg=p["fg"],
        font=("Consolas", 8),
        anchor="nw",
        justify="left",
        wraplength=445,
    )
    status_lbl.pack(fill="both", expand=True)

    def _refit():
        try:
            if not win.winfo_exists():
                return
            win.update_idletasks()
            cur_w = win.winfo_width()
            cur_h = win.winfo_height()
            req_w = max(510, cur_w, win.winfo_reqwidth() + 10)
            req_h = max(255, cur_h, win.winfo_reqheight() + 16)
            max_h = max(320, win.winfo_screenheight() - 80)
            req_h = min(req_h, max_h)
            if req_w > cur_w or req_h > cur_h:
                win.geometry(f"{req_w}x{req_h}")
        except Exception:
            pass

    def _clear_btns():
        for child in btn_bar.winfo_children():
            child.destroy()

    def _set_status(msg: str, fg: str | None = None):
        status_var.set(msg)
        status_lbl.configure(fg=fg or p["fg"])
        _refit()

    def _close_skip(_e=None):
        cancel_ev.set()
        result["path"] = None
        win.destroy()

    def _use_found():
        result["path"] = found_holder["path"]
        win.destroy()

    def _browse_manual():
        cancel_ev.set()
        scanning["active"] = False
        chosen = filedialog.askdirectory(
            parent=win,
            title="Select your Clone Hero or Clone Hero_Data folder",
        )
        if not chosen:
            if found_holder["path"] is None:
                _show_initial_buttons()
            return
        resolved = _normalize_ch_data_dir(Path(chosen))
        if resolved is None:
            _set_status(
                "Could not find sharedassets1.assets in that folder.\n"
                "Please select either your 'Clone Hero' folder or 'Clone Hero_Data'.",
                p["danger_fg"],
            )
            _show_initial_buttons()
            return
        result["path"] = resolved
        win.destroy()

    def _show_initial_buttons(scan_label: str = "Scan Drives"):
        _clear_btns()
        _make_btn(btn_bar, "Skip", _close_skip, bg=p["btn_bg"], hover=p["btn_hi"], fg=p["muted"], min_w=7).pack(side="right")
        _make_btn(btn_bar, "Select Manually", _browse_manual, bg=p["btn_bg"], hover=p["btn_hi"], fg=p["fg"], min_w=13).pack(side="right", padx=(0, 8))
        _make_btn(btn_bar, scan_label, _start_scan, bg=p["accent"], hover=p["accent_hi"], fg="#ffffff", min_w=12).pack(side="right", padx=(0, 8))

    def _cancel_scan():
        cancel_ev.set()
        scanning["active"] = False
        _set_status("Scan cancelled. You can select the folder manually or scan again.", p["muted"])
        _show_initial_buttons("Scan Again")

    def _start_scan():
        if scanning["active"]:
            return
        cancel_ev.clear()
        found_holder["path"] = None
        scanning["active"] = True
        _set_status("Scanning your drives for Clone Hero_Data...", p["accent_hi"])
        _clear_btns()
        _make_btn(btn_bar, "Cancel Scan", _cancel_scan, bg=p["danger_bg"], hover=p["danger_hi"], fg=p["danger_fg"], min_w=11).pack(side="right")
        _make_btn(btn_bar, "Select Manually", _browse_manual, bg=p["btn_bg"], hover=p["btn_hi"], fg=p["fg"], min_w=13).pack(side="right", padx=(0, 8))

        def _prog(msg: str):
            short = msg if len(msg) <= 58 else msg[:26] + "..." + msg[-29:]
            try:
                if win.winfo_exists():
                    win.after(0, lambda m=short: scanning["active"] and _set_status(m, p["muted"]))
            except Exception:
                pass

        def _worker():
            hit = _scan_drives_for_ch(cancel_ev, _prog)

            def _finish():
                if not win.winfo_exists():
                    return
                scanning["active"] = False
                if cancel_ev.is_set():
                    return
                if hit is not None:
                    found_holder["path"] = hit
                    _set_status(f"Found Clone Hero_Data:\n{hit}", "#4ade80")
                    _clear_btns()
                    _make_btn(btn_bar, "Select Manually", _browse_manual, bg=p["btn_bg"], hover=p["btn_hi"], fg=p["fg"], min_w=13).pack(side="right")
                    _make_btn(btn_bar, "Use This Folder", _use_found, bg=p["green"], hover=p["green_hi"], fg="#ffffff", min_w=14).pack(side="right", padx=(0, 8))
                    _refit()
                else:
                    _set_status(
                        "Clone Hero_Data was not found automatically.\nClick 'Select Manually' to point to your Clone Hero folder.",
                        p["danger_fg"],
                    )
                    _show_initial_buttons("Scan Again")

            try:
                if win.winfo_exists():
                    win.after(0, _finish)
            except Exception:
                pass

        threading.Thread(target=_worker, daemon=True).start()

    _show_initial_buttons()
    win.bind("<Escape>", _close_skip)
    win.protocol("WM_DELETE_WINDOW", _close_skip)
    _show_modal_centered(win, master, viewable, p, min_w=510, min_h=255)
    win.wait_window()
    return result["path"]
