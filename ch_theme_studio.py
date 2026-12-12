import copy
import gc
import hashlib
import inspect
import json
import os
import random
import shutil
import struct
import subprocess
import sys
import threading
import time
from pathlib import Path
import tkinter as tk
from tkinter import colorchooser, filedialog, messagebox, simpledialog, ttk

from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps, ImageTk
import splash_vfx
import logo_vfx
import theme_pack
import menu_sfx
import dark_dialogs
messagebox = dark_dialogs
simpledialog = dark_dialogs
import ui_theme
import song_bg
import UnityPy
from UnityPy.enums import TextureFormat

APP_TITLE = "Clone Hero v1.1 — Theme Studio"
APP_DIR = (
    Path(sys.executable).resolve().parent
    if getattr(sys, "frozen", False)
    else Path(__file__).resolve().parent
)
if getattr(sys, "frozen", False):
    import os as _os, shutil as _shutil
    APP_DIR = Path(_os.environ.get("LOCALAPPDATA", str(Path.home()))) / "CH_Theme_Studio"
    APP_DIR.mkdir(parents=True, exist_ok=True)
    RESOURCE_DIR = Path(getattr(sys, "_MEIPASS", Path(sys.executable).resolve().parent))
    if not (APP_DIR / "stock_logo.png").is_file() and (RESOURCE_DIR / "stock_logo.png").is_file():
        try:
            _shutil.copy2(RESOURCE_DIR / "stock_logo.png", APP_DIR / "stock_logo.png")
        except Exception:
            pass
else:
    RESOURCE_DIR = APP_DIR
PRESETS_FILE = APP_DIR / "presets.json"
CYCLE_FILE = APP_DIR / "cycle_config.json"
STOCK_LOGO_FILE = APP_DIR / "stock_logo.png"

ASSETS_TO_BACKUP = (
    "sharedassets1.assets",
    "resources.assets",
    "globalgamemanagers.assets",
    "globalgamemanagers",
    "sharedassets0.assets",
    "level1",
)

BG_TEXTURES = ("Classic", "Dark", "Surfer", "surfer-static", "SurferAlt")

VIDEO_FIT_MODES = {
    "Fill": 4,      # FitOutside
    "Fit": 2,       # FitInside
    "Stretch": 5,   # Stretch
}

MAX_SPLASH_TEXTS = 5
CANVAS_W, CANVAS_H = 1920, 1080
LOGO_BASE_W, LOGO_BASE_H = 553, 360
LOGO_MENU_Y_OFF = 45
LOGO_TITLE_Y_OFF = 99
LOGO_TITLE_SCALE = 1.25
PREV_W, PREV_H = 544, 306
PREV_FPS = 20
PREV_FRAME_MS = int(1000 / PREV_FPS)

BUILTIN_PRESETS = {
    "Crimson Metal": {
        "bg_top": "#09080b",
        "bg_bot": "#24080e",
        "panel": "#14090c",
        "accent": "#e11d48",
        "smoke": 45,
        "bg_dim": 20,
        "panel_op": 55,
        "logo_glow": 80,
        "logo_x": 0,
        "logo_y": 0,
        "logo_scale": 100,
        "logo_mode": "tint",
        "bg_image": "",
        "logo_image": "",
        "splash_mode": "hide",
        "splash_text": "",
        "splash_texts": [""],
        "splash_colors": ["#ffffff"],
        "splash_color": "#ffffff",
        "splash_x": 0,
        "splash_y": 0,
        "splash_scale": 100,
        "splash_vfx_list": ["None"],
        "bg_video": "",
        "video_fit": "Fill",
    },
    "Synthwave Neon": {
        "bg_top": "#120624",
        "bg_bot": "#2c0b4e",
        "panel": "#1b0b2e",
        "accent": "#ff2a85",
        "smoke": 55,
        "bg_dim": 15,
        "panel_op": 55,
        "logo_glow": 75,
        "logo_x": 0,
        "logo_y": 0,
        "logo_scale": 100,
        "logo_mode": "tint",
        "bg_image": "",
        "logo_image": "",
        "splash_mode": "hide",
        "splash_text": "",
        "splash_texts": [""],
        "splash_colors": ["#ffffff"],
        "splash_color": "#ffffff",
        "splash_x": 0,
        "splash_y": 0,
        "splash_scale": 100,
        "splash_vfx_list": ["None"],
        "bg_video": "",
        "video_fit": "Fill",
    },
    "Orange & Gunmetal": {
        "bg_top": "#101216",
        "bg_bot": "#1f242c",
        "panel": "#161920",
        "accent": "#ff6b00",
        "smoke": 35,
        "bg_dim": 15,
        "panel_op": 60,
        "logo_glow": 75,
        "logo_x": 0,
        "logo_y": 0,
        "logo_scale": 100,
        "logo_mode": "tint",
        "bg_image": "",
        "logo_image": "",
        "splash_mode": "hide",
        "splash_text": "",
        "splash_texts": [""],
        "splash_colors": ["#ffffff"],
        "splash_color": "#ffffff",
        "splash_x": 0,
        "splash_y": 0,
        "splash_scale": 100,
        "splash_vfx_list": ["None"],
        "bg_video": "",
        "video_fit": "Fill",
    },
    "Toxic Emerald": {
        "bg_top": "#07110c",
        "bg_bot": "#0e291c",
        "panel": "#0b1c14",
        "accent": "#22c55e",
        "smoke": 40,
        "bg_dim": 15,
        "panel_op": 55,
        "logo_glow": 75,
        "logo_x": 0,
        "logo_y": 0,
        "logo_scale": 100,
        "logo_mode": "tint",
        "bg_image": "",
        "logo_image": "",
        "splash_mode": "hide",
        "splash_text": "",
        "splash_texts": [""],
        "splash_colors": ["#ffffff"],
        "splash_color": "#ffffff",
        "splash_x": 0,
        "splash_y": 0,
        "splash_scale": 100,
        "splash_vfx_list": ["None"],
        "bg_video": "",
        "video_fit": "Fill",
    },
    "Midnight Ice": {
        "bg_top": "#070d19",
        "bg_bot": "#0f2342",
        "panel": "#0b172a",
        "accent": "#38bdf8",
        "smoke": 40,
        "bg_dim": 15,
        "panel_op": 55,
        "logo_glow": 75,
        "logo_x": 0,
        "logo_y": 0,
        "logo_scale": 100,
        "logo_mode": "tint",
        "bg_image": "",
        "logo_image": "",
        "splash_mode": "hide",
        "splash_text": "",
        "splash_texts": [""],
        "splash_colors": ["#ffffff"],
        "splash_color": "#ffffff",
        "splash_x": 0,
        "splash_y": 0,
        "splash_scale": 100,
        "splash_vfx_list": ["None"],
        "bg_video": "",
        "video_fit": "Fill",
    },
}


# ---------------------------------------------------------------------------
# Color & Image Utilities
# ---------------------------------------------------------------------------
def clean_hex(h: str, default: str = "#ffffff") -> str:
    s = (h or "").strip().lstrip("#")
    if len(s) == 6:
        try:
            int(s, 16)
            return "#" + s.lower()
        except ValueError:
            pass
    return default


def hex_to_rgb(h: str) -> tuple[int, int, int]:
    h = (h or "").strip().lstrip("#")
    if len(h) == 6:
        try:
            return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))
        except ValueError:
            pass
    return (255, 255, 255)


def rgb01(h: str) -> tuple[float, float, float]:
    r, g, b = hex_to_rgb(h)
    return (r / 255.0, g / 255.0, b / 255.0)


def make_gradient_bg(w: int, h: int, top_hex: str, bot_hex: str, accent_hex: str) -> Image.Image:
    tr, tg, tb = hex_to_rgb(top_hex)
    br, bg, bb = hex_to_rgb(bot_hex)
    ar, ag, ab = hex_to_rgb(accent_hex)

    col = Image.new("RGB", (1, h))
    px = col.load()
    denom = max(1, h - 1)
    for y in range(h):
        t = y / denom
        px[0, y] = (
            int(tr + (br - tr) * t),
            int(tg + (bg - tg) * t),
            int(tb + (bb - tb) * t),
        )
    base = col.resize((w, h), Image.Resampling.BILINEAR)

    glow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(glow)
    d.ellipse(
        (int(w * 0.15), int(h * 0.10), int(w * 0.85), int(h * 0.88)),
        fill=(ar, ag, ab, 42),
    )
    glow = glow.filter(ImageFilter.GaussianBlur(max(12, w // 14)))
    base.paste(glow, (0, 0), glow)
    return base


def tint_preserve_alpha(orig: Image.Image, color_hex: str, alpha_scale: float = 1.0) -> Image.Image:
    rgba = orig.convert("RGBA")
    _, _, _, a = rgba.split()
    gray = rgba.convert("L")
    tr, tg, tb = hex_to_rgb(color_hex)
    r = gray.point(lambda v: int(v * tr / 255))
    g = gray.point(lambda v: int(v * tg / 255))
    b = gray.point(lambda v: int(v * tb / 255))
    if alpha_scale < 1.0:
        a = a.point(lambda v: int(v * max(0.0, alpha_scale)))
    return Image.merge("RGBA", (r, g, b, a))


def tint_logo_preserve_alpha(orig: Image.Image, accent_hex: str) -> Image.Image:
    rgba = orig.convert("RGBA")
    _, _, _, a = rgba.split()
    gray = rgba.convert("L")
    colored = ImageOps.colorize(gray, black=(16, 16, 20), white=hex_to_rgb(accent_hex))
    r, g, b = colored.split()
    return Image.merge("RGBA", (r, g, b, a))


def _trim_logo_rgba(rgba: Image.Image) -> Image.Image:
    """Trim faint near-transparent haze and tiny isolated corner specks."""
    a = rgba.split()[3]
    mask = a.point(lambda v: 255 if v >= 24 else 0)
    bbox = mask.getbbox()
    if not bbox:
        rb = rgba.getbbox()
        return rgba.crop(rb) if rb else rgba

    pad_px = max(4, int(max(rgba.width, rgba.height) * 0.004))
    try:
        dw, dh = min(128, rgba.width), min(128, rgba.height)
        small = np.array(mask.resize((dw, dh), Image.Resampling.NEAREST)) > 0
        total = int(small.sum())
        if total > 0:
            visited = np.zeros_like(small, dtype=bool)
            keep = np.zeros_like(small, dtype=bool)
            min_comp = max(3, int(total * 0.003))
            ys, xs = np.where(small)
            for sy, sx in zip(ys.tolist(), xs.tolist()):
                if visited[sy, sx]:
                    continue
                stack = [(sy, sx)]
                visited[sy, sx] = True
                comp = []
                while stack:
                    cy, cx = stack.pop()
                    comp.append((cy, cx))
                    for ny, nx in ((cy - 1, cx), (cy + 1, cx), (cy, cx - 1), (cy, cx + 1)):
                        if 0 <= ny < dh and 0 <= nx < dw and small[ny, nx] and not visited[ny, nx]:
                            visited[ny, nx] = True
                            stack.append((ny, nx))
                if len(comp) >= min_comp:
                    for cy, cx in comp:
                        keep[cy, cx] = True
            kys, kxs = np.where(keep)
            if len(kxs) > 0:
                sx_r = rgba.width / dw
                sy_r = rgba.height / dh
                x0 = max(0, int(kxs.min() * sx_r) - pad_px)
                y0 = max(0, int(kys.min() * sy_r) - pad_px)
                x1 = min(rgba.width, int((kxs.max() + 1) * sx_r) + pad_px)
                y1 = min(rgba.height, int((kys.max() + 1) * sy_r) + pad_px)
                return rgba.crop((x0, y0, x1, y1))
    except Exception:
        pass

    x0 = max(0, bbox[0] - pad_px)
    y0 = max(0, bbox[1] - pad_px)
    x1 = min(rgba.width, bbox[2] + pad_px)
    y1 = min(rgba.height, bbox[3] + pad_px)
    return rgba.crop((x0, y0, x1, y1))


def fit_logo_with_glow(
    src_im: Image.Image,
    target_size: tuple[int, int],
    strength: int,
    fast: bool = False,
) -> Image.Image:
    w, h = target_size
    rgba = _trim_logo_rgba(src_im.convert("RGBA"))

    has_glow = bool(strength and strength > 0)
    radius = max(2 if fast else 4, int(min(w, h) * 0.016))
    pad = (
        (int(min(w, h) * 0.055) if fast else max(int(radius * 2.5) + 3, int(min(w, h) * 0.055)))
        if has_glow
        else max(2 if fast else 3, int(min(w, h) * 0.02))
    )

    resample = Image.Resampling.BILINEAR if fast else Image.Resampling.LANCZOS
    fitted = ImageOps.contain(
        rgba,
        (max(12, w - 2 * pad), max(12, h - 2 * pad)),
        method=resample,
    )
    canvas = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    canvas.paste(fitted, ((w - fitted.width) // 2, (h - fitted.height) // 2), fitted)

    if not has_glow:
        return canvas

    mult = min(1.0, float(strength) / 100.0)
    a = canvas.split()[3]
    shadow = a.filter(ImageFilter.GaussianBlur(radius)).point(
        lambda v: min(255, int(v * 2.1 * mult))
    )
    sd = ImageDraw.Draw(shadow)
    for b in range(min(4, max(1, min(w, h) // 16))):
        sd.rectangle((b, b, w - 1 - b, h - 1 - b), outline=0)

    zero = Image.new("L", (w, h), 0)
    glow = Image.merge("RGBA", (zero, zero, zero, shadow))
    return Image.alpha_composite(Image.alpha_composite(glow, glow), canvas)


# ---------------------------------------------------------------------------
# Presets, Cycle Config & Desktop Shortcut Helpers
# ---------------------------------------------------------------------------
BUNDLED_PRESET_NAMES: set[str] = set()


def load_all_presets() -> dict:
    data = {k: dict(v) for k, v in BUILTIN_PRESETS.items()}
    # __BUNDLED_PRESETS_LOADER__
    _src_bp = RESOURCE_DIR / "bundled_presets"
    _dst_bp = APP_DIR / "bundled_presets"
    if _src_bp.is_dir():
        if _src_bp.resolve() != _dst_bp.resolve():
            try:
                import shutil as _shutil
                for _rf in _src_bp.rglob('*'):
                    if _rf.is_file():
                        _tf = _dst_bp / _rf.relative_to(_src_bp)
                        if not _tf.is_file() or _tf.stat().st_size != _rf.stat().st_size:
                            _tf.parent.mkdir(parents=True, exist_ok=True)
                            _shutil.copy2(_rf, _tf)
            except Exception:
                pass
        _active_bp = _dst_bp if _dst_bp.is_dir() else _src_bp
        _base_root = APP_DIR if _active_bp == _dst_bp else RESOURCE_DIR
        for _bp_json in sorted(_active_bp.glob("*_preset.json")):
            try:
                _raw_bp = json.loads(_bp_json.read_text(encoding="utf-8"))
                if isinstance(_raw_bp, dict):
                    def _resolve_bp(obj):
                        if isinstance(obj, str) and obj.startswith("__BUNDLED__/"):
                            return str(_base_root / obj[len("__BUNDLED__/"):])
                        if isinstance(obj, dict):
                            return {rk: _resolve_bp(rv) for rk, rv in obj.items()}
                        if isinstance(obj, list):
                            return [_resolve_bp(rv) for rv in obj]
                        return obj
                    for _pk, _pv in _raw_bp.items():
                        if isinstance(_pv, dict):
                            BUNDLED_PRESET_NAMES.add(_pk)
                            data[_pk] = _resolve_bp(_pv)
            except Exception:
                pass
    if PRESETS_FILE.is_file():
        try:
            user_p = json.loads(PRESETS_FILE.read_text(encoding="utf-8"))
            if isinstance(user_p, dict):
                data.update(user_p)
        except Exception:
            pass
    return data


def load_cycle_config() -> dict:
    base = {
        "enabled": False,
        "mode": "order",
        "favorites": [],
        "next_index": 0,
        "last_applied": "",
        "data_dir": "",
    }
    if CYCLE_FILE.is_file():
        try:
            raw = json.loads(CYCLE_FILE.read_text(encoding="utf-8"))
            if isinstance(raw, dict):
                base.update(raw)
        except Exception:
            pass
    if not isinstance(base.get("favorites"), list):
        base["favorites"] = []
    if base.get("mode") not in ("order", "random"):
        base["mode"] = "order"
    return base


def save_cycle_config(cfg: dict) -> None:
    try:
        CYCLE_FILE.write_text(json.dumps(cfg, indent=2), encoding="utf-8")
    except Exception:
        pass


def valid_cycle_favorites(cycle_cfg: dict, presets: dict) -> list[str]:
    return [name for name in cycle_cfg.get("favorites", []) if name in presets]


def peek_next_cycle_preset(cycle_cfg: dict, presets: dict) -> str:
    favs = valid_cycle_favorites(cycle_cfg, presets)
    if not favs:
        return ""
    if cycle_cfg.get("mode") == "random":
        return "Random"
    idx = int(cycle_cfg.get("next_index", 0)) % len(favs)
    return favs[idx]


def choose_next_cycle_preset(cycle_cfg: dict, presets: dict) -> tuple[str | None, dict]:
    favs = valid_cycle_favorites(cycle_cfg, presets)
    if not favs:
        return None, cycle_cfg
    updated = dict(cycle_cfg)
    updated["favorites"] = favs
    if updated.get("mode") == "random":
        last = updated.get("last_applied", "")
        pool = [n for n in favs if n != last] if len(favs) > 1 and last in favs else favs
        chosen = random.choice(pool)
        updated["last_applied"] = chosen
        updated["next_index"] = (favs.index(chosen) + 1) % len(favs)
    else:
        idx = int(updated.get("next_index", 0)) % len(favs)
        chosen = favs[idx]
        updated["last_applied"] = chosen
        updated["next_index"] = (idx + 1) % len(favs)
    return chosen, updated


def create_cycle_desktop_shortcut(data_dir: Path) -> str:
    exe = data_dir.parent / "Clone Hero.exe"
    if not exe.is_file():
        raise FileNotFoundError(f"Could not find {exe}")

    if getattr(sys, "frozen", False):
        target = str(Path(sys.executable).resolve())
        args = "--cycle-launch"
    else:
        py = Path(sys.executable).resolve()
        pyw = py.with_name("pythonw.exe")
        target = str(pyw if pyw.is_file() else py)
        args = f'"{Path(__file__).resolve()}" --cycle-launch'

    def ps_q(s: str) -> str:
        return "'" + s.replace("'", "''") + "'"

    ps_script = (
        "$desk = [Environment]::GetFolderPath('Desktop'); "
        "$lnk = Join-Path $desk 'Clone Hero (Theme Cycle).lnk'; "
        "$ws = New-Object -ComObject WScript.Shell; "
        "$s = $ws.CreateShortcut($lnk); "
        f"$s.TargetPath = {ps_q(target)}; "
        f"$s.Arguments = {ps_q(args)}; "
        f"$s.WorkingDirectory = {ps_q(str(APP_DIR))}; "
        f"$s.IconLocation = {ps_q(f'{exe},0')}; "
        "$s.Description = 'Launch Clone Hero with automatic theme cycling'; "
        "$s.Save(); "
        "Write-Output $lnk"
    )
    res = subprocess.run(
        ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", ps_script],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )
    if res.returncode != 0:
        raise RuntimeError((res.stderr or "Could not create Desktop shortcut.").strip())
    return (res.stdout or "Clone Hero (Theme Cycle).lnk").strip()


# ---------------------------------------------------------------------------
# Environment Detection & Process Helpers
# ---------------------------------------------------------------------------
def detect_clone_hero_data() -> str:
    candidates = [
        Path(r"F:\Games\Clone Hero\Clone Hero\Clone Hero_Data"),
        Path(r"C:\Program Files\Clone Hero\Clone Hero_Data"),
        Path(r"C:\Program Files (x86)\Clone Hero\Clone Hero_Data"),
        Path(r"C:\Games\Clone Hero\Clone Hero_Data"),
        Path(r"C:\Games\Clone Hero\Clone Hero\Clone Hero_Data"),
        Path(r"D:\Games\Clone Hero\Clone Hero_Data"),
        Path(r"D:\Games\Clone Hero\Clone Hero\Clone Hero_Data"),
        Path.home() / "Desktop" / "Clone Hero" / "Clone Hero_Data",
        Path.home() / "Documents" / "Clone Hero" / "Clone Hero_Data",
    ]
    for p in candidates:
        if (p / "sharedassets1.assets").is_file():
            return str(p)
    return ""


def is_clone_hero_running() -> bool:
    try:
        out = subprocess.check_output(
            ["tasklist", "/FI", "IMAGENAME eq Clone Hero.exe"],
            text=True,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        return "Clone Hero.exe" in out
    except Exception:
        return False


def find_ffmpeg() -> str | None:
    for _base in (RESOURCE_DIR, APP_DIR):
        _bundled = _base / "ffmpeg.exe"
        if _bundled.is_file():
            return str(_bundled)
    local_bins = [
        APP_DIR / "ffmpeg.exe",
        Path(getattr(sys, "_MEIPASS", APP_DIR)) / "ffmpeg.exe",
    ]
    for p in local_bins:
        if p.is_file():
            return str(p)
    return shutil.which("ffmpeg")


def _file_sig(p: Path | None) -> str:
    if not p or not p.is_file():
        return ""
    st = p.stat()
    return f"{p.resolve()}|{st.st_size}|{st.st_mtime_ns}"


def _hash_obj(obj) -> str:
    return hashlib.sha256(json.dumps(obj, sort_keys=True).encode("utf-8")).hexdigest()[:16]


def _stage_readonly(src: Path, dst: Path) -> None:
    if dst.exists():
        try:
            os.chmod(dst, 0o666)
            dst.unlink()
        except OSError:
            pass
    try:
        os.link(src, dst)
    except OSError:
        shutil.copyfile(src, dst)


def _close_env(env) -> None:
    if env is None:
        return
    for f in list(getattr(env, "files", {}).values()):
        for attr in ("reader", "stream"):
            obj = getattr(f, attr, None)
            for handle in (obj, getattr(obj, "stream", None)):
                if hasattr(handle, "close"):
                    try:
                        handle.close()
                    except Exception:
                        pass


def _cleanup_temp(rc: Path) -> None:
    for _ in range(5):
        try:
            if rc.exists():
                os.chmod(rc, 0o666)
                rc.unlink()
            return
        except OSError:
            time.sleep(0.08)


def extract_stock_logo(data_dir: Path) -> None:
    if STOCK_LOGO_FILE.is_file() or not data_dir.is_dir():
        return
    src = data_dir / "_stock_backup" / "globalgamemanagers.assets"
    if not src.is_file():
        src = data_dir / "globalgamemanagers.assets"
    if not src.is_file():
        return
    rc = data_dir / "_tmp_logo_extract.assets"
    env = None
    try:
        _stage_readonly(src, rc)
        env = UnityPy.load(str(rc))
        for obj in env.objects:
            if obj.type.name == "Texture2D":
                data = obj.read()
                if getattr(data, "m_Name", "") == "Logo_transparent":
                    ImageOps.contain(data.image.convert("RGBA"), (500, 350)).save(STOCK_LOGO_FILE)
                    break
    except Exception:
        pass
    finally:
        _close_env(env)
        env = None
        _cleanup_temp(rc)


# ---------------------------------------------------------------------------
# Fast Patching Engine
# ---------------------------------------------------------------------------
_VERSION_FILE = "_game_version.json"


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _compute_game_fingerprint(data_dir: Path) -> dict[str, str]:
    game_dir = data_dir.parent
    candidates = {
        "Clone Hero.exe": game_dir / "Clone Hero.exe",
        "GameAssembly.dll": game_dir / "GameAssembly.dll",
        "UnityPlayer.dll": game_dir / "UnityPlayer.dll",
        "global-metadata.dat": data_dir / "il2cpp_data" / "Metadata" / "global-metadata.dat",
        "Assembly-CSharp.dll": data_dir / "Managed" / "Assembly-CSharp.dll",
    }
    return {k: _sha256_file(p) for k, p in candidates.items() if p.is_file()}


def _load_backup_fingerprint(bdir: Path) -> dict[str, str] | None:
    vf = bdir / _VERSION_FILE
    if not vf.is_file():
        return None
    try:
        data = json.loads(vf.read_text(encoding="utf-8"))
        if isinstance(data, dict) and isinstance(data.get("core_hashes"), dict):
            return data["core_hashes"]
    except Exception:
        pass
    return None


def _save_backup_fingerprint(bdir: Path, fp: dict[str, str]) -> None:
    try:
        payload = {"schema": 1, "core_hashes": fp}
        (bdir / _VERSION_FILE).write_text(json.dumps(payload, indent=2), encoding="utf-8")
    except Exception:
        pass


def _reset_stale_backup(data_dir: Path, bdir: Path, fp: dict[str, str]) -> None:
    """Clear outdated backups after a Clone Hero update and capture fresh stock files."""
    for fname in ASSETS_TO_BACKUP:
        try:
            (bdir / fname).unlink(missing_ok=True)
        except OSError:
            pass
    for meta_name in ("_patch_state.json", "_sfx_state.json"):
        try:
            (bdir / meta_name).unlink(missing_ok=True)
        except OSError:
            pass
    old_sfx_dir = bdir / "StreamingAssets"
    if old_sfx_dir.is_dir():
        shutil.rmtree(old_sfx_dir, ignore_errors=True)
    for fname in ASSETS_TO_BACKUP:
        src = data_dir / fname
        if src.is_file():
            shutil.copyfile(src, bdir / fname)
    _save_backup_fingerprint(bdir, fp)


def ensure_backups(data_dir: Path, status_cb=None) -> Path:
    bdir = data_dir / "_stock_backup"
    bdir.mkdir(exist_ok=True)

    current_fp = _compute_game_fingerprint(data_dir)
    saved_fp = _load_backup_fingerprint(bdir)

    if saved_fp is not None and current_fp and saved_fp != current_fp:
        if status_cb:
            status_cb("Clone Hero update detected — refreshing clean stock backup...")
        _reset_stale_backup(data_dir, bdir, current_fp)
        return bdir

    for fname in ASSETS_TO_BACKUP:
        src = data_dir / fname
        dst = bdir / fname
        if src.is_file() and not dst.is_file():
            shutil.copyfile(src, dst)

    if saved_fp is None and current_fp:
        _save_backup_fingerprint(bdir, current_fp)

    return bdir


def _load_patch_state(bdir: Path) -> dict:
    sf = bdir / "_patch_state.json"
    if sf.is_file():
        try:
            data = json.loads(sf.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                return data
        except Exception:
            pass
    return {}


def _save_patch_state(bdir: Path, state: dict) -> None:
    try:
        (bdir / "_patch_state.json").write_text(json.dumps(state, indent=2), encoding="utf-8")
    except Exception:
        pass


def _asset_is_current(data_dir: Path, state: dict, fname: str, sig: str) -> bool:
    ent = state.get(fname)
    if not isinstance(ent, dict) or ent.get("sig") != sig:
        return False
    target = data_dir / fname
    return target.is_file() and target.stat().st_size == ent.get("size")


def write_with_retry(target: Path, raw: bytes) -> None:
    last_err = None
    for _ in range(20):
        try:
            if target.exists():
                os.chmod(target, 0o666)
            with open(target, "wb") as f:
                f.write(raw)
                f.flush()
            return
        except PermissionError as e:
            last_err = e
            time.sleep(0.25)
    if last_err:
        raise last_err


def patch_asset(bdir: Path, data_dir: Path, fname: str, patch_fn, state: dict, sig: str) -> bool:
    if _asset_is_current(data_dir, state, fname, sig):
        return False
    src = bdir / fname
    target = data_dir / fname
    if not src.is_file():
        return False
    if patch_fn is None:
        if not target.is_file() or target.stat().st_size != src.stat().st_size:
            write_with_retry(target, src.read_bytes())
        state[fname] = {"sig": sig, "size": src.stat().st_size}
        return True
    rc = data_dir / ("_tmp_" + fname)
    _stage_readonly(src, rc)
    out_bytes = env = sf = None
    try:
        env = UnityPy.load(str(rc))
        sf = list(env.files.values())[0]
        if patch_fn(env, sf):
            out_bytes = sf.save()
    finally:
        _close_env(env)
        sf = env = None
        _cleanup_temp(rc)
    if out_bytes is not None:
        write_with_retry(target, out_bytes)
        state[fname] = {"sig": sig, "size": len(out_bytes)}
        return True
    if not target.is_file() or target.stat().st_size != src.stat().st_size:
        write_with_retry(target, src.read_bytes())
    state[fname] = {"sig": sig, "size": src.stat().st_size}
    return True


def _fast_patch_res_song_rows(data_dir: Path, bdir: Path, song_panel: str, song_panel_op: float) -> bool:
    target = data_dir / "resources.assets"
    if not target.is_file():
        return False
    spr, spg, spb = rgb01(song_panel)
    row_a = min(0.98, 0.55 + 0.43 * song_panel_op)
    exp_a = min(0.98, 0.72 + 0.26 * song_panel_op)
    targets = ((23687, row_a), (22883, exp_a))
    cur_size = target.stat().st_size
    cache_p = bdir / "_res_row_offsets.json"

    def _try_write(meta: dict) -> bool:
        if meta.get("size") != cur_size:
            return False
        entries = meta.get("entries", {})
        with open(target, "r+b") as f:
            for pid, _a in targets:
                ent = entries.get(str(pid))
                if not ent:
                    return False
                f.seek(int(ent["off"]))
                if f.read(44) != bytes.fromhex(ent["hdr"]):
                    return False
            for pid, alpha in targets:
                off = int(entries[str(pid)]["off"])
                f.seek(off + 44)
                f.write(struct.pack("<4f", spr, spg, spb, alpha))
        return True

    if cache_p.is_file():
        try:
            if _try_write(json.loads(cache_p.read_text(encoding="utf-8"))):
                return True
        except Exception:
            pass

    env = UnityPy.load(str(target))
    entries = {}
    try:
        sf = list(env.files.values())[0]
        d_off = int(getattr(getattr(sf, "header", None), "data_offset", 0) or 0)
        with open(target, "rb") as rf:
            for pid, _a in targets:
                obj = sf.objects.get(pid)
                if obj is None or obj.type.name != "MonoBehaviour":
                    continue
                raw = obj.get_raw_data()
                if len(raw) != 136:
                    continue
                found = None
                for cand in (int(obj.byte_start), d_off + int(obj.byte_start)):
                    if cand >= 0:
                        rf.seek(cand)
                        if rf.read(44) == raw[:44]:
                            found = cand
                            break
                if found is not None:
                    entries[str(pid)] = {"off": found, "hdr": raw[:44].hex()}
    finally:
        _close_env(env)

    if len(entries) != len(targets):
        return False
    meta = {"size": cur_size, "entries": entries}
    try:
        cache_p.write_text(json.dumps(meta), encoding="utf-8")
    except Exception:
        pass
    return _try_write(meta)


def replace_tex2d(data, im: Image.Image) -> None:
    from UnityPy.enums import TextureFormat as _TF
    im_rgba = im.convert("RGBA")
    w, h = im_rgba.size
    w4 = max(4, (w + 3) & ~3)
    h4 = max(4, (h + 3) & ~3)
    if (w4, h4) != (w, h):
        padded = Image.new("RGBA", (w4, h4), (0, 0, 0, 0))
        padded.paste(im_rgba, (0, 0))
        im_rgba = padded
    if hasattr(data, "m_StreamData") and data.m_StreamData is not None:
        data.m_StreamData.offset = 0
        data.m_StreamData.size = 0
        data.m_StreamData.path = ""
    if hasattr(data, "set_image"):
        try:
            data.set_image(im_rgba, target_format=_TF.DXT5, mipmap_count=1)
        except Exception:
            data.set_image(im_rgba, target_format=_TF.RGBA32, mipmap_count=1)
    else:
        data.m_Width, data.m_Height = im_rgba.size
        data.m_TextureFormat = _TF.RGBA32
        if hasattr(data, "m_MipCount"):
            data.m_MipCount = 1
        data.image = im_rgba
    data.save()

def _pack_ustr(tx: str) -> bytes:
    b = tx.encode("utf-8")
    return struct.pack("<I", len(b)) + b + bytes((4 - (len(b) & 3)) & 3)


def _find_span_for_hits(raw: bytes, hits: list[int]):
    if not hits:
        return None
    lo, hi, n, best = min(hits), max(hits), len(raw), None
    for off in range(32, lo, 4):
        cnt = struct.unpack_from('<I', raw, off)[0]
        if not (2 <= cnt <= 2000):
            continue
        cur, ok = off + 4, True
        for _ in range(cnt):
            if cur + 4 > n:
                ok = False
                break
            ln = struct.unpack_from('<I', raw, cur)[0]
            pad = (4 - (ln & 3)) & 3
            nxt = cur + 4 + ln + pad
            if ln > 1024 or nxt > n:
                ok = False
                break
            sb = raw[cur + 4 : cur + 4 + ln]
            if 0 in sb or (pad and any(raw[cur + 4 + ln : nxt])):
                ok = False
                break
            try:
                sb.decode('utf-8')
            except Exception:
                ok = False
                break
            cur = nxt
        if ok and off < lo and hi < cur and (best is None or cnt > best[2]):
            best = (off, cur, cnt)
    if best:
        return best
    for off in range(32, lo, 4):
        ln = struct.unpack_from('<I', raw, off)[0]
        pad = (4 - (ln & 3)) & 3
        nxt = off + 4 + ln + pad
        if ln < 20 or nxt > n or not (off + 4 <= lo and hi < off + 4 + ln):
            continue
        sb = raw[off + 4 : off + 4 + ln]
        if 0 in sb or (pad and any(raw[off + 4 + ln : nxt])):
            continue
        try:
            sb.decode('utf-8')
            return (off, nxt, 0)
        except Exception:
            continue
    return None

def _find_all_splash_spans(raw: bytes):
    pats = (b'FRAMERATE INDEPENDENT', b'CHOKE A SOLO', b'SOLOS?! SOLOS!')
    all_hits = [k for pat in pats for k in (raw.find(pat),) if k != -1]
    sp = _find_span_for_hits(raw, all_hits)
    if sp:
        return [sp]
    spans = []
    for group in ((b'FRAMERATE INDEPENDENT', b'CHOKE A SOLO'), (b'SOLOS?! SOLOS!',)):
        gh = [k for pat in group for k in (raw.find(pat),) if k != -1]
        gsp = _find_span_for_hits(raw, gh)
        if gsp and all(not (gsp[0] < e[1] and e[0] < gsp[1]) for e in spans):
            spans.append(gsp)
    return sorted(spans, key=lambda x: x[0], reverse=True)

def _patch_splash_in_env(env, rep_list: list[str]) -> bool:
    pool = [t for t in rep_list if isinstance(t, str)] or [""]
    pats = (b"FRAMERATE INDEPENDENT", b"CHOKE A SOLO", b"SOLOS?! SOLOS!")
    sf = list(env.files.values())[0]

    def _try_mb(o) -> bool:
        if o is None or o.type.name != "MonoBehaviour" or getattr(o, "byte_size", 9999) < 500:
            return False
        raw = o.get_raw_data()
        if not any(pt in raw for pt in pats):
            return False
        spans = _find_all_splash_spans(raw)
        if not spans:
            return False
        buf = raw
        for off, cur, cnt in spans:
            repl = (struct.pack("<I", cnt) + b"".join(_pack_ustr(pool[i % len(pool)]) for i in range(cnt))) if cnt >= 2 else _pack_ustr(pool[0])
            buf = buf[:off] + repl + buf[cur:]
        o.set_raw_data(buf)
        return True

    for fast_pid in (10012, 459):
        if fast_pid in sf.objects and _try_mb(sf.objects[fast_pid]):
            return True

    changed = False
    for o in env.objects:
        if o.type.name == "MonoBehaviour":
            if _try_mb(o):
                changed = True
        elif o.type.name == "TextAsset":
            if getattr(o, "byte_size", 9999) < 100:
                continue
            ta = o.read()
            sc = getattr(ta, "m_Script", "")
            txt = sc.decode("utf-8", "ignore") if isinstance(sc, bytes) else str(sc)
            if any(pt.decode() in txt for pt in pats):
                joined = "\n".join(pool)
                ta.m_Script = joined.encode("utf-8") if isinstance(sc, bytes) else joined
                ta.save()
                changed = True
    return changed


def _find_camera_pid(f1, preferred_pid: int, go_name: str) -> int:
    obj = f1.objects.get(preferred_pid)
    if obj is not None and obj.type.name == "Camera":
        return preferred_pid
    for pid, o in f1.objects.items():
        if o.type.name == "Camera":
            gpid = o.read().m_GameObject.path_id
            go = f1.objects.get(gpid)
            if go is not None and getattr(go.read(), "m_Name", "") == go_name:
                return pid
    raise RuntimeError("Could not locate menu camera.")


def _find_logo_rect_transform(f1):
    obj = f1.objects.get(6685)
    if obj is not None and obj.type.name == "RectTransform":
        return obj
    for o in f1.objects.values():
        if o.type.name == "GameObject" and getattr(o.read(), "m_Name", "") == "CloneHero Logo":
            gt = o.read_typetree()
            for c in gt.get("m_Component", []):
                cp = c["component"]["m_PathID"] if isinstance(c, dict) and "component" in c else c["m_PathID"]
                co = f1.objects.get(cp)
                if co is not None and co.type.name == "RectTransform":
                    return co
    return None


def _find_splash_rect_transform(f1):
    obj = f1.objects.get(6699)
    if obj is not None and obj.type.name == "RectTransform":
        gpid = obj.read_typetree()["m_GameObject"]["m_PathID"]
        go = f1.objects.get(gpid)
        if go is not None and getattr(go.read(), "m_Name", "") == "Tag":
            return obj
    logo_rt = _find_logo_rect_transform(f1)
    if logo_rt is not None:
        for ch in logo_rt.read_typetree().get("m_Children", []):
            ch_rt = f1.objects.get(ch["m_PathID"])
            if ch_rt is None or ch_rt.type.name != "RectTransform":
                continue
            gpid = ch_rt.read_typetree()["m_GameObject"]["m_PathID"]
            go = f1.objects.get(gpid)
            if go is not None and getattr(go.read(), "m_Name", "") == "Tag":
                return ch_rt
    return None


def _find_splash_text_mb(f1):
    mb = f1.objects.get(9379)
    if mb is not None and mb.type.name == "MonoBehaviour":
        raw = mb.get_raw_data()
        if len(raw) >= 256:
            gpid = struct.unpack_from("<q", raw, 4)[0]
            go = f1.objects.get(gpid)
            if go is not None and getattr(go.read(), "m_Name", "") == "Tag":
                return mb
    sp_rt = _find_splash_rect_transform(f1)
    if sp_rt is not None:
        gpid = sp_rt.read_typetree()["m_GameObject"]["m_PathID"]
        go = f1.objects.get(gpid)
        if go is not None:
            for c in go.read_typetree().get("m_Component", []):
                cp = c["component"]["m_PathID"] if isinstance(c, dict) and "component" in c else c["m_PathID"]
                co = f1.objects.get(cp)
                if co is not None and co.type.name == "MonoBehaviour":
                    return co
    return None


def _patch_splash_color_in_l1(f1, color_hex: str) -> bool:
    mb = _find_splash_text_mb(f1)
    if mb is None:
        return False
    raw = mb.get_raw_data()
    if len(raw) < 256:
        return False

    ri, gi, bi = hex_to_rgb(color_hex)
    rf, gf, bf = ri / 255.0, gi / 255.0, bi / 255.0
    buf = bytearray(raw)
    patched = False

    cr, cg, cb, ca = struct.unpack_from("<4f", buf, 44)
    if all(0.0 <= v <= 1.0 for v in (cr, cg, cb, ca)):
        struct.pack_into("<4f", buf, 44, rf, gf, bf, ca if ca > 0.0 else 1.0)
        patched = True

    white4 = (1.0, 1.0, 1.0, 1.0)
    white16 = (1.0,) * 16
    for off in range(64, len(buf) - 88, 4):
        if (
            buf[off - 4 : off] == b"\xff\xff\xff\xff"
            and struct.unpack_from("<4f", buf, off) == white4
            and struct.unpack_from("<16f", buf, off + 24) == white16
        ):
            struct.pack_into("<4B", buf, off - 4, ri, gi, bi, 255)
            struct.pack_into("<4f", buf, off, rf, gf, bf, 1.0)
            for k in range(4):
                struct.pack_into("<4f", buf, off + 24 + k * 16, rf, gf, bf, 1.0)
            patched = True
            break

    if patched:
        mb.set_raw_data(bytes(buf))
    return patched


def inject_native_menu_video(
    data_dir: Path,
    bdir: Path,
    env1,
    f1,
    video_path: Path,
    bg_dim: float,
    aspect_mode: int,
) -> None:
    l2_src = bdir / "level2"
    if not l2_src.is_file():
        l2_src = data_dir / "level2"
    if not l2_src.is_file():
        raise FileNotFoundError("Could not locate game scene files.")

    e2 = UnityPy.load(l2_src.read_bytes())
    f2 = list(e2.files.values())[0]
    vp2 = next((o for o in e2.objects if o.type.value == 328), None)
    vt2 = next((t for t in f2.types if t.class_id == 328), None)
    if vp2 is None or vt2 is None:
        raise RuntimeError("Could not initialize video playback component.")

    main_cam_pid = _find_camera_pid(f1, 3277, "Main Camera")
    blur_cam_pid = _find_camera_pid(f1, 3278, "Blur Camera")

    blur_cam = f1.objects[blur_cam_pid]
    bc_tree = blur_cam.read_typetree()
    bc_tree["m_ClearFlags"] = 3
    blur_cam.save_typetree(bc_tree)

    cg_obj = f1.objects.get(9176)
    if cg_obj is not None and cg_obj.type.name == "CanvasGroup":
        cg_tree = cg_obj.read_typetree()
        cg_tree["m_Alpha"] = 0.0
        cg_obj.save_typetree(cg_tree)

    cam_go_pid = f1.objects[main_cam_pid].read().m_GameObject.path_id
    cam_go = f1.objects[cam_go_pid]

    alpha = round(max(0.2, min(1.0, 1.0 - bg_dim)), 3)
    tr = vp2.read_typetree()
    tr.update(
        {
            "m_GameObject": {"m_FileID": 0, "m_PathID": cam_go_pid},
            "m_Enabled": 1,
            "m_TargetCamera": {"m_FileID": 0, "m_PathID": main_cam_pid},
            "m_TargetCameraAlpha": alpha,
            "m_RenderMode": 0,
            "m_AspectRatio": aspect_mode,
            "m_DataSource": 1,
            "m_Url": video_path.as_uri(),
            "m_AudioOutputMode": 0,
            "m_PlayOnAwake": True,
            "m_Looping": True,
            "m_SkipOnDrop": True,
            "m_WaitForFirstFrame": False,
        }
    )

    ti = next((i for i, t in enumerate(f1.types) if t.class_id == 328), None)
    if ti is None:
        nt = copy.deepcopy(vt2)
        f1.types.append(nt)
        ti = len(f1.types) - 1
    else:
        nt = f1.types[ti]

    evp = next((o.path_id for o in env1.objects if o.type.value == 328), None)
    if evp is not None:
        nvp = f1.objects[evp]
    else:
        npid = max(f1.objects.keys()) + 1
        nvp = copy.copy(vp2)
        nvp.assets_file = f1
        nvp.path_id = npid
        nvp.type_id = ti
        nvp.serialized_type = nt
        f1.objects[npid] = nvp

        gt = cam_go.read_typetree()
        ent = (
            {"component": {"m_FileID": 0, "m_PathID": npid}}
            if gt["m_Component"] and "component" in gt["m_Component"][0]
            else {"m_FileID": 0, "m_PathID": npid}
        )
        gt["m_Component"].append(ent)
        cam_go.save_typetree(gt)

    nvp.save_typetree(tr)


def update_settings_ini(anim_enabled: bool, enable_bg_video: bool = False) -> None:
    ini = Path.home() / "Documents" / "Clone Hero" / "settings.ini"
    if not ini.is_file():
        return
    anim_val = "2" if anim_enabled else "0"
    out = []
    for ln in ini.read_text(encoding="utf-8", errors="ignore").splitlines():
        st = ln.strip()
        if not st:
            continue
        if st.startswith("[") and st.endswith("]") and out:
            out.append("")
        if st.startswith("menu_background_animation"):
            out.append(f"menu_background_animation = {anim_val}")
        elif enable_bg_video and st.startswith("song_videos"):
            out.append("song_videos = 1")
        elif enable_bg_video and st.startswith("background_video") and "-2" in st:
            out.append("background_video = -1")
        else:
            out.append(st)
    with open(ini, "w", encoding="utf-8", newline="\r\n") as f:
        f.write("\n".join(out) + "\n")

def _probe_video_info(ff: str, vp: Path) -> str:
    try:
        res = subprocess.run(
            [ff, "-hide_banner", "-i", str(vp)],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            text=True,
            timeout=5,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        return (res.stderr or "").lower()
    except Exception:
        return ""


def install_video_bg(src_str: str, status_cb) -> tuple[Path | None, str]:
    import hashlib, re, shutil, subprocess
    src = Path(src_str)
    if not src.is_file():
        return None, ""
    dst_dir = Path.home() / "Documents" / "Clone Hero" / "Custom" / "Menu Backgrounds"
    dst_dir.mkdir(parents=True, exist_ok=True)
    st = src.stat()
    tag = hashlib.md5(f"{src.resolve()}|{st.st_size}|{int(st.st_mtime)}|vp8".encode("utf-8", "ignore")).hexdigest()[:8]
    safe = re.sub(r"[^A-Za-z0-9_-]+", "_", src.stem).strip("_") or "menu_bg"
    dst = dst_dir / f"{safe}_vp8_{tag}.webm"
    if dst.is_file() and dst.stat().st_size > 1024:
        return dst, ""
    ffmpeg_exe = shutil.which("ffmpeg")
    if not ffmpeg_exe:
        local_ff = Path(__file__).resolve().parent / "ffmpeg.exe"
        if local_ff.is_file():
            ffmpeg_exe = str(local_ff)
    if not ffmpeg_exe:
        try:
            import imageio_ffmpeg
            ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
        except Exception:
            ffmpeg_exe = None
    if ffmpeg_exe:
        status_cb(f"Converting {src.name} to VP8 WebM...")
        tmp = dst.with_suffix(".tmp.webm")
        vf = "scale='trunc(min(1280,iw)/2)*2':-2:flags=fast_bilinear,fps=30"
        cmd = [ffmpeg_exe, "-y", "-hide_banner", "-loglevel", "error", "-i", str(src), "-map", "0:v:0", "-an", "-sn", "-dn", "-vf", vf, "-c:v", "libvpx", "-b:v", "2500k", "-crf", "24", "-g", "30", "-deadline", "realtime", "-cpu-used", "6", "-auto-alt-ref", "0", "-pix_fmt", "yuv420p", str(tmp)]
        kw = {}
        if hasattr(subprocess, "CREATE_NO_WINDOW"):
            kw["creationflags"] = subprocess.CREATE_NO_WINDOW | 0x00004000
        try:
            res = subprocess.run(cmd, timeout=90, **kw)
            if res.returncode == 0 and tmp.is_file() and tmp.stat().st_size > 1024:
                tmp.replace(dst)
                return dst, ""
        except Exception:
            pass
        try:
            if tmp.is_file():
                tmp.unlink()
        except Exception:
            pass
    fb = dst_dir / src.name
    if fb.resolve() != src.resolve():
        shutil.copy2(src, fb)
    return fb, ""

def apply_theme_to_clone_hero(data_dir: Path, cfg: dict, status_cb) -> str:
    t_start = time.perf_counter()
    bdir = ensure_backups(data_dir, status_cb)
    state = _load_patch_state(bdir)
    t_bak = time.perf_counter() - t_start

    bg_img_path = Path(cfg.get("bg_image", "").strip()) if cfg.get("bg_image") else None
    logo_img_path = Path(cfg.get("logo_image", "").strip()) if cfg.get("logo_image") else None
    bg_vid_str = cfg.get("bg_video", "").strip()
    has_bg_img = bool(bg_img_path and bg_img_path.is_file())
    has_vid = bool(bg_vid_str and Path(bg_vid_str).is_file())

    smoke_alpha = max(0.0, min(1.0, float(cfg.get("smoke", 0)) / 100.0))
    bg_dim = max(0.0, min(0.8, float(cfg.get("bg_dim", 0)) / 100.0))
    panel_op = max(0.0, min(1.0, float(cfg.get("panel_op", 55)) / 100.0))
    song_panel = clean_hex(cfg.get("song_panel") or cfg["panel"], cfg["panel"])
    song_panel_op = max(0.0, min(1.0, float(cfg.get("song_panel_op", cfg.get("panel_op", 55))) / 100.0))
    song_bg_top = clean_hex(cfg.get("song_bg_top") or cfg["bg_top"], cfg["bg_top"])
    song_bg_bot = clean_hex(cfg.get("song_bg_bot") or cfg["bg_bot"], cfg["bg_bot"])
    song_bg_dim = max(0.0, min(0.8, float(cfg.get("song_bg_dim", cfg.get("bg_dim", 0))) / 100.0))
    song_bg_img_str = str(cfg.get("song_bg_image", cfg.get("bg_image", "")) or "").strip()
    song_bg_img_path = Path(song_bg_img_str) if song_bg_img_str else None
    has_song_img = bool(song_bg_img_path and song_bg_img_path.is_file())
    song_bg_vid_str = str(cfg.get("song_bg_video", cfg.get("bg_video", "")) or "").strip()
    has_song_vid = bool(song_bg_vid_str and Path(song_bg_vid_str).is_file())
    song_aspect_mode = VIDEO_FIT_MODES.get(cfg.get("song_video_fit", cfg.get("video_fit", "Fill")), 4)

    logo_glow = int(cfg.get("logo_glow", 75))
    logo_x = max(-960, min(960, int(cfg.get("logo_x", 0))))
    logo_y = max(-540, min(540, int(cfg.get("logo_y", 0))))
    logo_scale = max(25, min(600, int(cfg.get("logo_scale", 100))))
    logo_mode = cfg.get("logo_mode", "stock")
    logo_vfx_mode = logo_vfx.resolve_mode(cfg.get("logo_vfx", "None"))
    logo_vfx_speed = int(cfg.get("logo_vfx_speed", 100))
    logo_vfx_glow = int(cfg.get("logo_vfx_glow", 100))
    splash_vfx_speed = int(cfg.get("splash_vfx_speed", 100))
    splash_vfx_glow = int(cfg.get("splash_vfx_glow", 100))

    splash_mode = cfg.get("splash_mode", "stock")
    raw_splashes = cfg.get("splash_texts")
    if isinstance(raw_splashes, list):
        splash_texts = [str(s).strip() for s in raw_splashes[:MAX_SPLASH_TEXTS]]
    else:
        splash_texts = [str(cfg.get("splash_text", "")).strip()]

    fallback_col = clean_hex(cfg.get("splash_color", "#ffffff"))
    raw_cols = cfg.get("splash_colors")
    if isinstance(raw_cols, list) and raw_cols:
        splash_colors = [clean_hex(str(c), fallback_col) for c in raw_cols[:MAX_SPLASH_TEXTS]]
    else:
        splash_colors = [fallback_col] * len(splash_texts)
    while len(splash_colors) < len(splash_texts):
        splash_colors.append(fallback_col)

    fb_vfx = str(cfg.get("splash_vfx", "None") or "None").strip()
    if fb_vfx not in splash_vfx.SPLASH_VFX_MODES:
        fb_vfx = "None"
    raw_vfxs = cfg.get("splash_vfx_list")
    if isinstance(raw_vfxs, list) and raw_vfxs:
        splash_vfxs = [
            str(v).strip() if str(v).strip() in splash_vfx.SPLASH_VFX_MODES else "None"
            for v in raw_vfxs[:MAX_SPLASH_TEXTS]
        ]
    else:
        splash_vfxs = [fb_vfx] * len(splash_texts)
    while len(splash_vfxs) < len(splash_texts):
        splash_vfxs.append("None")

    splash_x = max(-960, min(960, int(cfg.get("splash_x", 0))))
    splash_y = max(-540, min(540, int(cfg.get("splash_y", 0))))
    splash_scale = max(25, min(250, int(cfg.get("splash_scale", 100))))
    aspect_mode = VIDEO_FIT_MODES.get(cfg.get("video_fit", "Fill"), 4)

    res_vfxs: list[str] = []
    single_l1_vfx = "None"
    if splash_mode == "stock":
        if splash_vfxs and splash_vfxs[0] in splash_vfx.VFX_SPECS:
            single_l1_vfx = splash_vfxs[0]
    elif splash_mode == "custom":
        non_empty_items = [
            (tx, col, vfx)
            for tx, col, vfx in zip(splash_texts, splash_colors, splash_vfxs)
            if tx
        ]
        used_vfx = {v for _, _, v in non_empty_items if v in splash_vfx.VFX_SPECS}
        if len(used_vfx) == 1 and non_empty_items and all(v in splash_vfx.VFX_SPECS for _, _, v in non_empty_items):
            single_l1_vfx = next(iter(used_vfx))
        elif used_vfx:
            res_vfxs = sorted(used_vfx)

    t0 = time.perf_counter()
    menu_vid_path = None
    vid_note = ""
    if has_vid:
        menu_vid_path, vid_note = install_video_bg(bg_vid_str, status_cb)
    song_vid_path = None
    if has_song_vid:
        if menu_vid_path is not None and song_bg_vid_str == bg_vid_str:
            song_vid_path = menu_vid_path
        else:
            song_vid_path, sv_note = install_video_bg(song_bg_vid_str, status_cb)
            if not vid_note:
                vid_note = sv_note
    t_vid = time.perf_counter() - t0

    needs_song_bg = (
        (has_song_vid != has_vid)
        or (has_song_vid and str(song_vid_path) != str(menu_vid_path))
        or (has_song_vid and (song_aspect_mode != aspect_mode or abs(song_bg_dim - bg_dim) > 1e-4))
        or (not has_song_vid and has_song_img and (not has_bg_img or _file_sig(song_bg_img_path) != _file_sig(bg_img_path)))
        or (not has_song_vid and not has_song_img and has_bg_img)
        or (not has_song_vid and not has_song_img and (song_bg_top.lower() != cfg["bg_top"].lower() or song_bg_bot.lower() != cfg["bg_bot"].lower()))
        or (not has_song_vid and abs(song_bg_dim - bg_dim) > 1e-4)
    )

    splash_payload = None
    if splash_mode == "hide":
        splash_payload = [""]
    elif splash_mode == "custom":
        tagged = []
        for tx, col, vfx in zip(splash_texts, splash_colors, splash_vfxs):
            if not tx:
                continue
            if single_l1_vfx != "None":
                tagged.append(tx)
            elif vfx in splash_vfx.VFX_SLUGS:
                mname = splash_vfx.vfx_material_name(vfx)
                tagged.append(f'<material="{mname}">{tx}</material>')
            else:
                hx = clean_hex(col).lstrip("#").upper()
                tagged.append(tx if hx == "FFFFFF" else f"<#{hx}>{tx}")
        splash_payload = tagged or [""]

    s1_sig = _hash_obj(
        {
            "v": 14,
            "has_vid": has_vid,
            "bg_top": cfg["bg_top"],
            "bg_bot": cfg["bg_bot"],
            "accent": cfg["accent"],
            "panel": cfg["panel"],
            "bg_img": "" if has_vid else _file_sig(bg_img_path),
            "bg_dim": 0 if has_vid else cfg.get("bg_dim", 0),
        }
    )
    res_sig = _hash_obj(
        {
            "splash_vfx_speed": splash_vfx_speed,
            "splash_vfx_glow": splash_vfx_glow,
            "v": 17,
            "panel": cfg["panel"],
            "song_panel": song_panel,
            "song_panel_op": cfg.get("song_panel_op", cfg.get("panel_op", 55)),
            "accent": cfg["accent"],
            "smoke": cfg.get("smoke", 0),
            "res_vfxs": res_vfxs,
        }
    )
    ggm_sig = _hash_obj(
        {
            "v": 16,
            "logo_mode": logo_mode,
            "logo_img": _file_sig(logo_img_path) if logo_mode == "custom" else "",
            "accent": cfg["accent"] if logo_mode == "tint" else "",
            "logo_glow": logo_glow if logo_mode != "stock" else 0,
        }
    )
    ggm_root_sig = _hash_obj({"v": 9, "res_vfxs": res_vfxs})
    s0_sig = _hash_obj({"v": 10, "splash": splash_payload})
    l1_sig = _hash_obj(
        {
            "v": 15,
            "panel": cfg["panel"],
            "panel_op": cfg.get("panel_op", 55),
            "song_panel": song_panel,
            "song_panel_op": cfg.get("song_panel_op", cfg.get("panel_op", 55)),
            "needs_song_bg": needs_song_bg,
            "song_vid": str(song_vid_path) if (needs_song_bg and song_vid_path) else "",
            "song_img": _file_sig(song_bg_img_path) if (needs_song_bg and not song_vid_path and has_song_img) else "",
            "song_bg_top": song_bg_top if (needs_song_bg and not song_vid_path and not has_song_img) else "",
            "song_bg_bot": song_bg_bot if (needs_song_bg and not song_vid_path and not has_song_img) else "",
            "song_bg_dim": cfg.get("song_bg_dim", cfg.get("bg_dim", 0)) if needs_song_bg else 0,
            "song_fit": song_aspect_mode if (needs_song_bg and song_vid_path) else 0,
            "accent": cfg["accent"] if (needs_song_bg and not song_vid_path and not has_song_img) else "",
            "splash_mode": splash_mode,
            "splash_texts": splash_texts if splash_mode == "custom" else [],
            "splash_colors": splash_colors if splash_mode != "hide" else [],
            "splash_vfxs": splash_vfxs if splash_mode != "hide" else [],
            "splash_x": splash_x if splash_mode != "hide" else 0,
            "splash_y": splash_y if splash_mode != "hide" else 0,
            "splash_scale": splash_scale if splash_mode != "hide" else 100,
            "logo_x": logo_x,
            "logo_y": logo_y,
            "logo_scale": logo_scale,
            "logo_vfx": logo_vfx_mode,
            "logo_vfx_v": 9,
            "logo_vfx_speed": logo_vfx_speed,
            "logo_vfx_glow": logo_vfx_glow,
            "splash_vfx_speed": splash_vfx_speed,
            "splash_vfx_glow": splash_vfx_glow,
            "logo_vfx_src": (_file_sig(logo_img_path) if logo_mode == "custom" else "stock") if logo_vfx.is_tmp_vfx(logo_vfx_mode) else "",
            "logo_vfx_accent": cfg["accent"] if "Accent" in logo_vfx_mode else "",
            "vid": str(menu_vid_path) if menu_vid_path else "",
            "bg_dim": cfg.get("bg_dim", 0) if menu_vid_path else 0,
            "fit": aspect_mode if menu_vid_path else 0,
        }
    )

    def patch_s1(env, _sf) -> bool:
        changed = False
        cached_bg_im = None
        for obj in env.objects:
            if obj.type.name == "Material":
                m = obj.read()
                if getattr(m, "m_Name", "") == "animatedBackground2":
                    props = getattr(m, "m_SavedProperties", None)
                    cols = getattr(props, "m_Colors", None) if props else None
                    if cols:
                        items = list(cols.items()) if isinstance(cols, dict) else list(cols)
                        tr, tg, tb = rgb01(cfg["bg_top"])
                        br, bgc, bb = rgb01(cfg["bg_bot"])
                        ar, ag, ab = rgb01(cfg["accent"])
                        cmap = {
                            "_BGColor": (tr, tg, tb, 1.0),
                            "_BarColor1": (br, bgc, bb, 1.0),
                            "_BarColor2": (
                                br * 0.55 + ar * 0.45,
                                bgc * 0.55 + ag * 0.45,
                                bb * 0.55 + ab * 0.45,
                                1.0,
                            ),
                        }
                        for k, v in items:
                            kn = getattr(k, "name", k)
                            if kn in cmap:
                                v.r, v.g, v.b, v.a = cmap[kn]
                        m.save()
                        changed = True
            elif obj.type.name == "Texture2D":
                name = obj.peek_name() if hasattr(obj, "peek_name") else None
                if name is not None and name not in BG_TEXTURES and name != "FadedSettingsMenuGradient":
                    continue
                data = obj.read()
                name = getattr(data, "m_Name", "")
                if name in BG_TEXTURES:
                    w, h = data.m_Width, data.m_Height
                    if has_vid:
                        if cached_bg_im is None or cached_bg_im.size != (16, 16):
                            cached_bg_im = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
                        replace_tex2d(data, cached_bg_im)
                        changed = True
                    else:
                        tw = max(4, min(w, 1280) & ~3)
                        th = max(4, min(h, 720) & ~3)
                        if cached_bg_im is None or cached_bg_im.size != (tw, th):
                            if has_bg_img:
                                im = ImageOps.fit(
                                    Image.open(bg_img_path).convert("RGB"),
                                    (tw, th),
                                    method=Image.Resampling.LANCZOS,
                                )
                            else:
                                im = make_gradient_bg(tw, th, cfg["bg_top"], cfg["bg_bot"], cfg["accent"])
                            if bg_dim > 0:
                                im = Image.blend(im, Image.new("RGB", im.size, (0, 0, 0)), bg_dim)
                            cached_bg_im = im
                        replace_tex2d(data, cached_bg_im)
                        changed = True
                elif name == "FadedSettingsMenuGradient":
                    im = data.image.convert("RGBA")
                    if max(im.size) > 512:
                        im.thumbnail((512, 512), Image.Resampling.LANCZOS)
                    replace_tex2d(data, tint_preserve_alpha(im, cfg["panel"], 1.0))
                    changed = True
        return changed

    def patch_res(env, sf) -> bool:
        changed = False
        for obj in env.objects:
            if obj.type.name != "Texture2D":
                continue
            name = obj.peek_name() if hasattr(obj, "peek_name") else None
            if name is not None and name not in ("SettingsMenuGradient", "Smoke15Frames_0"):
                continue
            data = obj.read()
            name = getattr(data, "m_Name", "")
            if name == "SettingsMenuGradient":
                im = data.image.convert("RGBA")
                if max(im.size) > 512:
                    im.thumbnail((512, 512), Image.Resampling.LANCZOS)
                replace_tex2d(data, tint_preserve_alpha(im, cfg["panel"], 1.0))
                changed = True
            elif name == "Smoke15Frames_0":
                im = data.image.convert("RGBA")
                if max(im.size) > 640:
                    im.thumbnail((640, 640), Image.Resampling.LANCZOS)
                replace_tex2d(data, tint_preserve_alpha(im, cfg["accent"], smoke_alpha))
                changed = True
        import copy
        spr, spg, spb = rgb01(song_panel)
        lum = max(spr, spg, spb)
        if lum < 0.02:
            mr, mg, mb = 0.85, 0.85, 0.85
        else:
            mult = max(4.2, 0.85 / lum)
            mr = min(4.8, spr * mult + 0.20)
            mg = min(4.8, spg * mult + 0.20)
            mb = min(4.8, spb * mult + 0.20)
        ma = 0.45 + 1.55 * song_panel_op

        row_mat_pid = 0
        mat11 = sf.objects.get(11)
        if mat11 is not None and mat11.type.name == "Material":
            base_mt = mat11.read_typetree()
            row_mat_pid = max(sf.objects.keys()) + 1
            new_mat = copy.copy(mat11)
            new_mat.assets_file = sf
            new_mat.path_id = row_mat_pid
            sf.objects[row_mat_pid] = new_mat
            mt = copy.deepcopy(base_mt)
            mt["m_Name"] = "UI_Maskable_SongRow"
            cols = mt.get("m_SavedProperties", {}).get("m_Colors")
            new_c = {"r": float(mr), "g": float(mg), "b": float(mb), "a": float(ma)}
            if isinstance(cols, dict):
                cols["_Color"] = new_c
            elif isinstance(cols, list):
                hit = False
                for idx_c, item in enumerate(cols):
                    if isinstance(item, (list, tuple)) and len(item) == 2 and item[0] == "_Color":
                        cols[idx_c] = ("_Color", new_c) if isinstance(item, tuple) else ["_Color", new_c]
                        hit = True
                        break
                    elif isinstance(item, dict) and item.get("first") == "_Color":
                        item["second"] = new_c
                        hit = True
                        break
                if not hit:
                    cols.append(("_Color", new_c))
            new_mat.save_typetree(mt)
            changed = True

        song_a = min(0.98, 0.55 + 0.43 * song_panel_op)
        li = sf.objects.get(23687)
        if li is not None and li.type.name == "MonoBehaviour":
            lr = li.get_raw_data()
            if len(lr) == 136:
                buf = bytearray(lr)
                if row_mat_pid:
                    struct.pack_into("<iq", buf, 32, 0, row_mat_pid)
                struct.pack_into("<4f", buf, 44, spr, spg, spb, song_a)
                li.set_raw_data(bytes(buf))
                changed = True

        ex = sf.objects.get(22883)
        if ex is not None and ex.type.name == "MonoBehaviour":
            er = ex.get_raw_data()
            if len(er) == 136:
                buf = bytearray(er)
                struct.pack_into("<4f", buf, 44, spr, spg, spb, min(0.98, song_a + 0.18))
                ex.set_raw_data(bytes(buf))
                changed = True

        if res_vfxs:
            if splash_vfx.inject_vfx_materials_to_res(data_dir, bdir, sf, res_vfxs, splash_vfx_speed, splash_vfx_glow):
                changed = True
        return changed

    def patch_ggm(env, _sf) -> bool:
        if logo_mode == "stock":
            return False
        for obj in env.objects:
            if obj.type.name != "Texture2D":
                continue
            name = obj.peek_name() if hasattr(obj, "peek_name") else None
            if name is not None and name != "Logo_transparent":
                continue
            data = obj.read()
            if getattr(data, "m_Name", "") == "Logo_transparent":
                w, h = data.m_Width, data.m_Height
                if logo_mode == "custom" and logo_img_path and logo_img_path.is_file():
                    src_im = Image.open(logo_img_path).convert("RGBA")
                else:
                    src_im = tint_logo_preserve_alpha(data.image.convert("RGBA"), cfg["accent"])
                replace_tex2d(data, fit_logo_with_glow(src_im, (w, h), logo_glow))
                return True
        return False

    def patch_ggm_root(_env, sf) -> bool:
        if not res_vfxs:
            return False
        return splash_vfx.register_vfx_in_resource_manager(sf, res_vfxs)

    def patch_s0(env, _sf) -> bool:
        return _patch_splash_in_env(env, splash_payload) if splash_payload is not None else False

    def patch_l1(env, f1) -> bool:
        nm_cache = {}
        pr, pg, pb = rgb01(cfg["panel"])
        spr, spg, spb = rgb01(song_panel)
        gfid = next(
            (i + 1 for i, x in enumerate(f1.externals) if Path(x.path).name.lower() == "globalgamemanagers.assets"),
            1,
        )
        song_ui_cache = {}
        rt_cache = {}
        song_roots = {
            "song select menu", "songoptions", "drum song options",
            "setlist", "sectionbrowser", "exportsonglist",
        }

        def _is_song_ui(gpid: int) -> bool:
            if gpid in song_ui_cache:
                return song_ui_cache[gpid]
            visited_g = []
            cur_g = gpid
            res = False
            for _ in range(16):
                if cur_g in song_ui_cache:
                    res = song_ui_cache[cur_g]
                    break
                visited_g.append(cur_g)
                go = f1.objects.get(cur_g)
                if go is None:
                    break
                gt = go.read_typetree()
                if gt.get("m_Name", "").lower() in song_roots:
                    res = True
                    break
                rt_pid = 0
                for c in gt.get("m_Component", []):
                    cp = c["component"]["m_PathID"] if isinstance(c, dict) and "component" in c else c["m_PathID"]
                    co = f1.objects.get(cp)
                    if co is not None and co.type.name in ("RectTransform", "Transform"):
                        rt_pid = cp
                        break
                if not rt_pid:
                    break
                par_g = rt_cache.get(rt_pid)
                if par_g is None:
                    rt_o = f1.objects.get(rt_pid)
                    f_pid = rt_o.read_typetree().get("m_Father", {}).get("m_PathID", 0) if rt_o else 0
                    f_o = f1.objects.get(f_pid) if f_pid else None
                    par_g = f_o.read_typetree().get("m_GameObject", {}).get("m_PathID", 0) if f_o else 0
                    rt_cache[rt_pid] = par_g
                if not par_g or par_g in visited_g:
                    break
                cur_g = par_g
            for vg in visited_g:
                song_ui_cache[vg] = res
            return res

        changed = False
        skip = ("mask", "check", "logo", "icon", "blurbg", "oval", "text", "scroll", "star", "album", "handle", "knob")
        keep = (
            "background", "panel", "lowerbg", "menu", "item", "box", "song",
            "news", "player", "button", "row", "tab", "header", "footer",
            "info", "detail", "preview",
        )
        for o in env.objects:
            if o.type.name != "MonoBehaviour" or getattr(o, "byte_size", 0) != 136:
                continue
            r = o.get_raw_data()
            if len(r) != 136 or struct.unpack_from("<i", r, 28)[0] != 0:
                continue
            if struct.unpack_from("<iq", r, 16) != (gfid, 1682):
                continue
            cr, cg, cb, ca = struct.unpack_from("<4f", r, 44)
            if not (0.0 <= cr <= 0.85 and abs(cr - cg) < 0.03 and abs(cg - cb) < 0.03 and 0.2 <= ca <= 1.0):
                continue
            gpid = struct.unpack_from("<q", r, 4)[0]
            gn = nm_cache.get(gpid)
            if gn is None:
                go = f1.objects.get(gpid)
                gn = go.read().m_Name.lower() if go is not None else ""
                nm_cache[gpid] = gn
            if any(k in gn for k in skip):
                continue
            is_song = _is_song_ui(gpid)
            if not is_song and not any(k in gn for k in keep):
                continue
            tr, tg, tb = (spr, spg, spb) if is_song else (pr, pg, pb)
            pop = song_panel_op if is_song else panel_op
            sc = 1.0 if cr >= 0.08 else 0.78
            if is_song:
                if ca >= 0.72:
                    nca = min(0.98, 0.65 + 0.33 * pop)
                elif ca < 0.30:
                    nca = min(0.95, 0.35 + 0.50 * pop)
                else:
                    nca = min(0.96, 0.50 + 0.46 * pop)
            else:
                base_a = 0.33 + 0.62 * pop
                if ca >= 0.72:
                    nca = min(0.98, base_a * 1.15)
                elif ca < 0.30:
                    nca = min(0.95, base_a * 0.65)
                else:
                    nca = min(0.96, base_a)
            buf = bytearray(r)
            struct.pack_into("<4f", buf, 44, min(1.0, tr * sc), min(1.0, tg * sc), min(1.0, tb * sc), nca)
            o.set_raw_data(bytes(buf))
            changed = True

        mm_obj = f1.objects.get(10761)
        if mm_obj is not None and mm_obj.type.name == "MonoBehaviour":
            mr = mm_obj.get_raw_data()
            if len(mr) >= 396:
                cr, cg, cb, ca = struct.unpack_from("<4f", mr, 380)
                if 0.05 <= cr <= 0.25 and abs(cr - cg) < 0.02 and abs(cg - cb) < 0.02:
                    mbuf = bytearray(mr)
                    struct.pack_into("<4f", mbuf, 380, pr, pg, pb, 0.33 + 0.62 * panel_op)
                    mm_obj.set_raw_data(bytes(mbuf))
                    changed = True

        # Theme SettingsMenu + General/Audio/Video/Gameplay sub-menu runtime colors
        base_a = 0.33 + 0.62 * panel_op
        settings_ctrl_offsets = (
            (10109, 336, 364),   # SettingsMenu (left tabs)
            (11637, 1940, 1968), # General Settings Menu
            (11169, 992, 1020),  # Audio Settings Menu
            (11296, 1184, 1212), # Video Settings Menu
            (12671, 2556, 2584), # Gameplay Settings Menu
        )
        for spid, dark_off, light_off in settings_ctrl_offsets:
            sobj = f1.objects.get(spid)
            if sobj is None or sobj.type.name != "MonoBehaviour":
                continue
            sraw = sobj.get_raw_data()
            if len(sraw) < light_off + 16:
                continue
            sbuf = bytearray(sraw)
            smod = False
            dr, dg, db, da = struct.unpack_from("<4f", sraw, dark_off)
            if 0.0 <= dr <= 0.15 and abs(dr - dg) < 0.02 and abs(dg - db) < 0.02 and da >= 0.3:
                struct.pack_into(
                    "<4f", sbuf, dark_off,
                    pr * 0.72, pg * 0.72, pb * 0.72, min(0.96, base_a * 1.08),
                )
                smod = True
            lr, lg, lb, la = struct.unpack_from("<4f", sraw, light_off)
            if 0.05 <= lr <= 0.25 and abs(lr - lg) < 0.02 and abs(lg - lb) < 0.02 and la >= 0.2:
                struct.pack_into(
                    "<4f", sbuf, light_off,
                    pr, pg, pb, min(0.96, base_a),
                )
                smod = True
            if smod:
                sobj.set_raw_data(bytes(sbuf))
                changed = True

        if splash_payload is not None:
            if _patch_splash_in_env(env, splash_payload):
                changed = True
        elif splash_mode == "stock":
            c0 = splash_colors[0] if splash_colors else "#ffffff"
            if single_l1_vfx == "None" and c0.lower() != "#ffffff":
                if _patch_splash_color_in_l1(f1, c0):
                    changed = True

        ls = float(logo_scale) / 100.0
        if logo_x != 0 or logo_y != 0 or logo_scale != 100:
            logo_rt = _find_logo_rect_transform(f1)
            if logo_rt is not None:
                rt = logo_rt.read_typetree()
                rt["m_AnchoredPosition"]["x"] = float(rt["m_AnchoredPosition"]["x"]) + float(logo_x)
                rt["m_AnchoredPosition"]["y"] = float(rt["m_AnchoredPosition"]["y"]) + float(logo_y)
                rt["m_LocalScale"]["x"] = ls
                rt["m_LocalScale"]["y"] = ls
                logo_rt.save_typetree(rt)
                changed = True

        if logo_vfx_mode != "None" and logo_vfx_mode in logo_vfx.LOGO_VFX_SPECS:
            logo_src = logo_img_path if (logo_mode == "custom" and logo_img_path and logo_img_path.is_file()) else STOCK_LOGO_FILE
            if logo_vfx.apply_logo_vfx_to_l1(data_dir, bdir, f1, logo_vfx_mode, cfg["accent"], logo_src, logo_vfx_speed, logo_vfx_glow):
                changed = True

        if splash_mode != "hide" and (splash_x != 0 or splash_y != 0 or splash_scale != 100):
            sp_rt = _find_splash_rect_transform(f1)
            if sp_rt is not None:
                srt = sp_rt.read_typetree()
                srt["m_AnchoredPosition"]["x"] = float(srt["m_AnchoredPosition"]["x"]) + float(splash_x) / ls
                srt["m_AnchoredPosition"]["y"] = float(srt["m_AnchoredPosition"]["y"]) + float(splash_y) / ls
                ss = float(splash_scale) / 100.0
                srt["m_LocalScale"]["x"] = float(srt["m_LocalScale"]["x"]) * ss
                srt["m_LocalScale"]["y"] = float(srt["m_LocalScale"]["y"]) * ss
                sp_rt.save_typetree(srt)
                changed = True

        if splash_mode != "hide" and single_l1_vfx != "None":
            if splash_vfx.apply_splash_vfx_to_l1(data_dir, bdir, f1, single_l1_vfx, splash_vfx_speed, splash_vfx_glow):
                changed = True

        if menu_vid_path is not None:
            inject_native_menu_video(data_dir, bdir, env, f1, menu_vid_path, bg_dim, aspect_mode)
            changed = True

        if needs_song_bg:
            if song_bg.inject_song_list_bg(
                data_dir, bdir, env, f1,
                song_vid_path=song_vid_path,
                song_img_path=song_bg_img_path if has_song_img else None,
                song_bg_top=song_bg_top,
                song_bg_bot=song_bg_bot,
                accent=cfg["accent"],
                song_bg_dim=song_bg_dim,
                song_aspect_mode=song_aspect_mode,
                make_gradient_bg_fn=make_gradient_bg,
            ):
                changed = True

        return changed

    timings = [f"bak={t_bak:.2f}s", f"vid={t_vid:.1f}s"]
    for idx, (label, fname, fn, sig) in enumerate(
        (
            ("s1", "sharedassets1.assets", patch_s1, s1_sig),
            ("res", "resources.assets", patch_res, res_sig),
            ("ggm", "globalgamemanagers.assets", None if logo_mode == "stock" else patch_ggm, ggm_sig),
            ("ggmr", "globalgamemanagers", None if not res_vfxs else patch_ggm_root, ggm_root_sig),
            ("s0", "sharedassets0.assets", None if splash_payload is None else patch_s0, s0_sig),
            ("l1", "level1", patch_l1, l1_sig),
        ),
        1,
    ):
        status_cb(f"Applying theme ({idx}/6)...")
        ts = time.perf_counter()
        patch_asset(bdir, data_dir, fname, fn, state, sig)
        timings.append(f"{label}={time.perf_counter() - ts:.2f}s")

    t_io0 = time.perf_counter()
    _save_patch_state(bdir, state)
    update_settings_ini(anim_enabled=not (has_bg_img or has_vid), enable_bg_video=False)
    timings.append(f"io={time.perf_counter() - t_io0:.2f}s")
    elapsed = time.perf_counter() - t_start
    timings.append(f"total={elapsed:.2f}s")
    print("APPLY TIMINGS:", " ".join(timings))
    menu_sfx.apply_menu_sfx(data_dir, bdir, cfg, find_ffmpeg(), status_cb)
    return f"Theme applied in {elapsed:.1f}s! {vid_note}".strip()

def restore_stock_assets(data_dir: Path, status_cb) -> str:
    bdir = data_dir / "_stock_backup"
    if not bdir.is_dir():
        raise FileNotFoundError("No backup folder found. Nothing to restore.")

    current_fp = _compute_game_fingerprint(data_dir)
    saved_fp = _load_backup_fingerprint(bdir)
    if saved_fp is not None and current_fp and saved_fp != current_fp:
        status_cb("Clone Hero update detected — clearing outdated backup...")
        _reset_stale_backup(data_dir, bdir, current_fp)
        return (
            "Clone Hero was updated since your last backup.\n\n"
            "To prevent crashes, your outdated backup was NOT restored over the new game files. "
            "Your backup has been safely refreshed to match the current Clone Hero version."
        )

    status_cb("Restoring stock theme...")
    for fname in ASSETS_TO_BACKUP:
        src = bdir / fname
        if src.is_file():
            write_with_retry(data_dir / fname, src.read_bytes())
    try:
        (bdir / "_patch_state.json").unlink(missing_ok=True)
    except OSError:
        pass
    menu_sfx.restore_stock_sfx(data_dir, data_dir / "_stock_backup")
    update_settings_ini(anim_enabled=True, enable_bg_video=False)
    if saved_fp is None and current_fp:
        _save_backup_fingerprint(bdir, current_fp)
    return ""


# ---------------------------------------------------------------------------
# Headless Cycle Launcher (used by the Desktop Shortcut)
# ---------------------------------------------------------------------------
def run_headless_cycle_launch() -> None:
    presets = load_all_presets()
    cycle_cfg = load_cycle_config()
    dd_str = (cycle_cfg.get("data_dir") or "").strip() or detect_clone_hero_data()
    dd = Path(dd_str) if dd_str else None
    exe = (dd.parent / "Clone Hero.exe") if dd else None

    if not dd or not (dd / "sharedassets1.assets").is_file() or not exe or not exe.is_file():
        r = tk.Tk()
        r.withdraw()
        messagebox.showerror("Clone Hero Not Found", "Open Theme Studio once to select your Clone Hero_Data folder.")
        r.destroy()
        return

    if is_clone_hero_running():
        return

    favs = valid_cycle_favorites(cycle_cfg, presets)
    if not cycle_cfg.get("enabled") or not favs:
        subprocess.Popen([str(exe)], cwd=str(dd.parent))
        return

    chosen, updated_cfg = choose_next_cycle_preset(cycle_cfg, presets)
    if not chosen:
        subprocess.Popen([str(exe)], cwd=str(dd.parent))
        return

    root = tk.Tk()
    root.overrideredirect(True)
    root.configure(bg="#181b22")
    root.attributes("-topmost", True)
    w, h = 340, 82
    x = max(10, (root.winfo_screenwidth() - w) // 2)
    y = max(10, (root.winfo_screenheight() - h) // 2)
    root.geometry(f"{w}x{h}+{x}+{y}")

    box = tk.Frame(root, bg="#181b22", highlightbackground="#4c3b8a", highlightthickness=1, padx=16, pady=12)
    box.pack(fill="both", expand=True)
    tk.Label(box, text=f"Loading theme: {chosen}", bg="#181b22", fg="#eef1f6", font=("Segoe UI", 10, "bold")).pack(anchor="w")
    sub_var = tk.StringVar(value="Preparing Clone Hero...")
    tk.Label(box, textvariable=sub_var, bg="#181b22", fg="#9aa3b2", font=("Segoe UI", 8)).pack(anchor="w", pady=(4, 0))

    def worker():
        try:
            apply_theme_to_clone_hero(dd, presets[chosen], lambda s: root.after(0, lambda m=s: sub_var.set(m)))
            updated_cfg["data_dir"] = str(dd)
            save_cycle_config(updated_cfg)
            subprocess.Popen([str(exe)], cwd=str(dd.parent))
            root.after(0, root.destroy)
        except Exception as e:
            err = str(e)
            def _fail():
                root.withdraw()
                messagebox.showerror("Theme Cycle Failed", err)
                subprocess.Popen([str(exe)], cwd=str(dd.parent))
                root.destroy()
            root.after(0, _fail)

    threading.Thread(target=worker, daemon=True).start()
    root.mainloop()


# ---------------------------------------------------------------------------
# GUI Application
# ---------------------------------------------------------------------------

def _apply_native_taskbar_icon(win) -> None:
    if sys.platform != "win32":
        return
    ico = None
    for base in (RESOURCE_DIR, Path(__file__).resolve().parent):
        cand = base / "app_icon.ico"
        if cand.is_file():
            ico = cand
            break
    if ico is None:
        return
    try:
        import ctypes
        from ctypes import wintypes

        user32 = ctypes.windll.user32
        get_parent = user32.GetParent
        get_parent.argtypes = [wintypes.HWND]
        get_parent.restype = wintypes.HWND

        load_img = user32.LoadImageW
        load_img.argtypes = [
            wintypes.HINSTANCE, wintypes.LPCWSTR, wintypes.UINT,
            ctypes.c_int, ctypes.c_int, wintypes.UINT,
        ]
        load_img.restype = wintypes.HANDLE

        send_msg = user32.SendMessageW
        send_msg.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
        send_msg.restype = ctypes.c_ssize_t

        hwnd = get_parent(win.winfo_id()) or win.winfo_id()
        if not hwnd:
            return
        sm_x = max(32, user32.GetSystemMetrics(49) or 16)
        sm_y = max(32, user32.GetSystemMetrics(50) or 16)
        lg_x = max(64, user32.GetSystemMetrics(11) or 32)
        lg_y = max(64, user32.GetSystemMetrics(12) or 32)
        h_sm = int(load_img(None, str(ico), 1, sm_x, sm_y, 0x0010) or 0)
        h_lg = int(load_img(None, str(ico), 1, lg_x, lg_y, 0x0010) or 0)
        if h_sm:
            send_msg(hwnd, 0x0080, 0, h_sm)
        if h_lg:
            send_msg(hwnd, 0x0080, 1, h_lg)
        win._native_hicons = (h_sm, h_lg)
    except Exception:
        pass


class ThemeStudioApp(tk.Tk):
    def __init__(self):
        try:
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("CHThemeStudio.App.1")
        except Exception:
            pass
        super().__init__()
        self.title(APP_TITLE)
        self.after(20, lambda: _apply_native_taskbar_icon(self))
        self.after(150, lambda: _apply_native_taskbar_icon(self))
        try:
            for _base in (RESOURCE_DIR, APP_DIR):
                _ico = _base / "app_icon.ico"
                if _ico.is_file():
                    self.iconbitmap(str(_ico))
                    break
            for _base in (RESOURCE_DIR, APP_DIR):
                _ipng = _base / "app_icon_256.png"
                if _ipng.is_file():
                    self._app_icon_img = tk.PhotoImage(file=str(_ipng))
                    self.iconphoto(True, self._app_icon_img)
                    break
        except Exception:
            pass
        self.configure(bg="#111318")
        self.resizable(True, True)
        self.protocol("WM_DELETE_WINDOW", self._on_close)

        self._is_busy = False
        self._syncing_scope = False
        self._preview_photo = None
        self._preview_job = None
        self._icache = {}
        self._font_cache = {}
        self._grad_cache = (None, None)
        self._bg_fit_cache = (None, None)
        self._logo_cache = (None, None)
        self._logo_rect = (0, 0, 0, 0)
        self._splash_rect = (0, 0, 0, 0)
        self._drag_target = None
        self._drag_origin = None
        self._vid_key = None
        self._vid_proc = None
        self._vid_frames_raw = []
        self._vid_photo_cache = {}
        self._vid_comp_cache = {}
        self._vfx_job = None
        self._vfx_t0 = time.perf_counter()
        self._vfx_draw_info = None
        self._logo_vfx_draw_info = None
        self._static_bg_cache = None
        self._vid_frame_idx = 0
        self._vid_job = None
        self._vid_loading = False
        self._overlay_cache = None
        self._cur_dim = 0.0
        self._black_frame = Image.new("RGB", (PREV_W, PREV_H), (0, 0, 0))
        self.presets = load_all_presets()
        self.cycle_cfg = load_cycle_config()

        saved_dd = str(self.cycle_cfg.get("data_dir", "") or "").strip()
        if saved_dd and not (Path(saved_dd) / "sharedassets1.assets").is_file():
            saved_dd = ""
        self._first_run_test = "--first-run" in sys.argv
        self._saved_dd_backup = saved_dd
        self._needs_ch_setup = self._first_run_test or not saved_dd
        self.data_dir = tk.StringVar(value="" if self._first_run_test else saved_dd)
        self.preset_name = tk.StringVar(value=next(iter(self.presets)))
        self.bg_top = tk.StringVar(value="#09080b")
        self.song_bg_top = tk.StringVar(value="#09080b")
        self.active_bg_top = tk.StringVar(value="#09080b")
        self.bg_bot = tk.StringVar(value="#24080e")
        self.song_bg_bot = tk.StringVar(value="#24080e")
        self.active_bg_bot = tk.StringVar(value="#24080e")
        self.panel = tk.StringVar(value="#14090c")
        self.song_panel = tk.StringVar(value="#14090c")
        self.active_panel = tk.StringVar(value="#14090c")
        self.accent = tk.StringVar(value="#e11d48")
        self.smoke = tk.IntVar(value=45)
        self.bg_dim = tk.IntVar(value=20)
        self.song_bg_dim = tk.IntVar(value=20)
        self.active_bg_dim = tk.IntVar(value=20)
        self.panel_op = tk.IntVar(value=55)
        self.song_panel_op = tk.IntVar(value=55)
        self.active_panel_op = tk.IntVar(value=55)
        self.logo_glow = tk.IntVar(value=80)
        self.logo_x = tk.IntVar(value=0)
        self.logo_y = tk.IntVar(value=0)
        self.logo_scale = tk.IntVar(value=100)
        self.logo_mode = tk.StringVar(value="tint")
        self.logo_vfx = tk.StringVar(value="None")
        self.logo_vfx_speed = tk.IntVar(value=100)
        self.logo_vfx_glow = tk.IntVar(value=100)
        self.splash_vfx_speed = tk.IntVar(value=100)
        self.splash_vfx_glow = tk.IntVar(value=100)
        self.sfx_pack = tk.StringVar(value="Stock")
        self.sfx_volume = tk.IntVar(value=100)
        self.sfx_scroll_up = tk.StringVar(value="")
        self.sfx_scroll_down = tk.StringVar(value="")
        self.sfx_confirm = tk.StringVar(value="")
        self.sfx_cancel = tk.StringVar(value="")
        self.bg_image = tk.StringVar(value="")
        self.song_bg_image = tk.StringVar(value="")
        self.active_bg_image = tk.StringVar(value="")
        self.logo_image = tk.StringVar(value="")
        self.splash_mode = tk.StringVar(value="hide")
        self.splash_x = tk.IntVar(value=0)
        self.splash_y = tk.IntVar(value=0)
        self.splash_scale = tk.IntVar(value=100)
        self.splash_entries: list[tuple[tk.StringVar, tk.StringVar, tk.StringVar]] = [
            (tk.StringVar(value=""), tk.StringVar(value="#ffffff"), tk.StringVar(value="None"))
        ]
        self._active_splash_idx = 0
        self.bg_video = tk.StringVar(value="")
        self.song_bg_video = tk.StringVar(value="")
        self.active_bg_video = tk.StringVar(value="")
        self.video_fit = tk.StringVar(value="Fill")
        self.song_video_fit = tk.StringVar(value="Fill")
        self.active_video_fit = tk.StringVar(value="Fill")
        self.panel_scope = tk.StringVar(value="all")
        self.menu_view = "menu"
        self.prev_mode = tk.StringVar(value="menu")
        self.status_text = tk.StringVar(value="Ready.")
        self.swatches = []
        self.splash_swatches = []

        self._build_ui()
        self._apply_preset(self.preset_name.get())
        self._update_env_badges()
        self._update_cycle_btn()
        if self.data_dir.get():
            threading.Thread(
                target=self._bg_extract_logo, args=(Path(self.data_dir.get()),), daemon=True
            ).start()
        self.after(60, self._fit_window)
        if self._needs_ch_setup:
            self.after(220, self._prompt_clone_hero_setup)

    def _safe_int(self, var: tk.IntVar, default: int, lo: int, hi: int) -> int:
        try:
            v = int(var.get())
        except (tk.TclError, ValueError):
            return default
        return max(lo, min(hi, v))

    def _get_preview_font(self, size_px: int):
        sz = max(7, min(44, int(round(size_px))))
        if sz not in self._font_cache:
            font = None
            for fname in ("segoeuib.ttf", "segoeui.ttf", "arialbd.ttf", "arial.ttf"):
                try:
                    font = ImageFont.truetype(fname, sz)
                    break
                except OSError:
                    continue
            self._font_cache[sz] = font or ImageFont.load_default()
        return self._font_cache[sz]

    def _kill_vid_proc(self):
        proc = self._vid_proc
        self._vid_proc = None
        if proc is not None:
            try:
                proc.kill()
            except Exception:
                pass

    def _on_close(self):
        self._stop_vid_preview()
        self._stop_vfx_preview()
        self._kill_vid_proc()
        if self._preview_job is not None:
            try:
                self.after_cancel(self._preview_job)
            except Exception:
                pass
        self.destroy()

    def _bg_extract_logo(self, data_dir: Path):
        extract_stock_logo(data_dir)
        self.after(0, self._refresh_preview)

    def _save_presets(self):
        PRESETS_FILE.write_text(json.dumps(self.presets, indent=2), encoding="utf-8")

    def _on_sidebar_wheel(self, event):
        if event.delta:
            self.left_canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

    def _build_ui(self):
        ui_theme.build_studio_ui(self)

    def _update_cycle_btn(self):
        ui_theme.update_cycle_btn(self)

    def _open_cycle_dialog(self):
        ui_theme.open_cycle_dialog(self)

    def _rebuild_splash_rows(self, focus_idx: int | None = None):
        ui_theme.rebuild_splash_rows(self, focus_idx)

    def _pick_splash_color(self, cvar: tk.StringVar, idx: int):
        self._active_splash_idx = idx
        _, hx = colorchooser.askcolor(color=clean_hex(cvar.get()), title=f"Pick Splash #{idx + 1} Color")
        if hx:
            cvar.set(hx)
            self.splash_entries[idx][2].set("None")
            if self.splash_mode.get() == "hide":
                self.splash_mode.set("custom")
            self._refresh_preview()

    def _on_splash_vfx_change(self, idx: int):
        self._active_splash_idx = idx
        if self.splash_entries[idx][2].get() != "None" and self.splash_mode.get() == "hide":
            has_custom = any(tv.get().strip() for tv, _, _ in self.splash_entries)
            self.splash_mode.set("custom" if has_custom else "stock")
        self._refresh_preview()

    def _on_splash_focus(self, idx: int):
        self._active_splash_idx = idx
        self._schedule_preview(25)

    def _on_splash_edit(self, idx: int):
        self._active_splash_idx = idx
        if self.splash_entries[idx][0].get().strip():
            self.splash_mode.set("custom")
        self._schedule_preview(50)

    def _add_splash_row(self):
        if len(self.splash_entries) >= MAX_SPLASH_TEXTS:
            return
        last_col = clean_hex(self.splash_entries[-1][1].get()) if self.splash_entries else "#ffffff"
        self.splash_entries.append((tk.StringVar(value=""), tk.StringVar(value=last_col), tk.StringVar(value="None")))
        self.splash_mode.set("custom")
        self._active_splash_idx = len(self.splash_entries) - 1
        self._rebuild_splash_rows(focus_idx=self._active_splash_idx)
        self._refresh_preview()

    def _remove_splash_row(self, idx: int):
        if len(self.splash_entries) > 1:
            self.splash_entries.pop(idx)
            self._active_splash_idx = min(self._active_splash_idx, len(self.splash_entries) - 1)
            self._rebuild_splash_rows()
        else:
            self.splash_entries[0][0].set("")
            self.splash_entries[0][2].set("None")
        self._refresh_preview()

    def _fit_window(self):
        ui_theme.fit_window(self)

    def _reset_logo_pos(self):
        self.logo_x.set(0)
        self.logo_y.set(0)
        self.logo_scale.set(100)
        self._refresh_preview()

    def _reset_splash_pos(self):
        self.splash_x.set(0)
        self.splash_y.set(0)
        self.splash_scale.set(100)
        self._refresh_preview()

    def _scoped_pair(self, field: str):
        pairs = {
            "bg_top": (self.active_bg_top, self.bg_top, self.song_bg_top),
            "bg_bot": (self.active_bg_bot, self.bg_bot, self.song_bg_bot),
            "panel": (self.active_panel, self.panel, self.song_panel),
            "bg_dim": (self.active_bg_dim, self.bg_dim, self.song_bg_dim),
            "panel_op": (self.active_panel_op, self.panel_op, self.song_panel_op),
            "bg_image": (self.active_bg_image, self.bg_image, self.song_bg_image),
            "bg_video": (self.active_bg_video, self.bg_video, self.song_bg_video),
            "video_fit": (self.active_video_fit, self.video_fit, self.song_video_fit),
        }
        return pairs[field]

    def _sync_scope_vars(self):
        self._syncing_scope = True
        try:
            is_songs = self.panel_scope.get() == "songs"
            for f in ("bg_top", "bg_bot", "panel", "bg_dim", "panel_op", "bg_image", "bg_video", "video_fit"):
                act, mvar, svar = self._scoped_pair(f)
                act.set(svar.get() if is_songs else mvar.get())
        finally:
            self._syncing_scope = False
        if hasattr(ui_theme, "update_scope_ui"):
            ui_theme.update_scope_ui(self)

    def _set_scoped_val(self, field: str, val):
        act, mvar, svar = self._scoped_pair(field)
        act.set(val)
        sc = self.panel_scope.get()
        if sc == "all":
            mvar.set(val)
            svar.set(val)
        elif sc == "songs":
            svar.set(val)
        else:
            mvar.set(val)

    def _on_panel_scope_change(self):
        sc = self.panel_scope.get()
        if sc == "songs":
            self.prev_mode.set("songs")
        else:
            self.prev_mode.set(self.menu_view)
        self._sync_scope_vars()
        self._refresh_preview()

    def _on_top_tab_reclick(self, val: str):
        if val == "menu":
            self.menu_view = "title" if self.menu_view == "menu" else "menu"
            self.prev_mode.set(self.menu_view)
            if hasattr(ui_theme, "update_scope_ui"):
                ui_theme.update_scope_ui(self)
            self._refresh_preview()

    def _on_scoped_entry(self, field: str, delay: int = 60):
        if self._syncing_scope:
            return
        act, mvar, svar = self._scoped_pair(field)
        val = act.get().strip()
        sc = self.panel_scope.get()
        if sc == "all":
            mvar.set(val)
            svar.set(val)
        elif sc == "songs":
            svar.set(val)
        else:
            mvar.set(val)
        self._schedule_preview(delay)

    def _pick_scoped_color(self, field: str):
        act, _, _ = self._scoped_pair(field)
        _, hx = colorchooser.askcolor(color=clean_hex(act.get(), "#14090c"), title="Pick Color")
        if hx:
            self._set_scoped_val(field, hx)
            self._refresh_preview()

    def _on_scoped_slider(self, field: str):
        if self._syncing_scope:
            return
        act, mvar, svar = self._scoped_pair(field)
        mx = 75 if field == "bg_dim" else 100
        val = self._safe_int(act, 20 if field == "bg_dim" else 55, 0, mx)
        sc = self.panel_scope.get()
        if sc == "all":
            mvar.set(val)
            svar.set(val)
        elif sc == "songs":
            svar.set(val)
        else:
            mvar.set(val)
        self._schedule_preview(20)

    def _clear_scoped_media(self, field: str):
        self._set_scoped_val(field, "")
        self._refresh_preview()

    def _on_scoped_vfit(self):
        if self._syncing_scope:
            return
        self._set_scoped_val("video_fit", self.active_video_fit.get())
        self._refresh_preview()

    def _on_prev_press(self, event):
        if self.prev_mode.get() not in ("all", "menu", "title"):
            return
        sx0, sy0, sx1, sy1 = self._splash_rect
        if sx1 > sx0 and (sx0 - 6) <= event.x <= (sx1 + 6) and (sy0 - 6) <= event.y <= (sy1 + 6):
            self._drag_target = "splash"
            self._drag_origin = (
                event.x,
                event.y,
                self._safe_int(self.splash_x, 0, -960, 960),
                self._safe_int(self.splash_y, 0, -540, 540),
            )
            return
        x0, y0, x1, y1 = self._logo_rect
        if x0 <= event.x <= x1 and y0 <= event.y <= y1:
            self._drag_target = "logo"
            self._drag_origin = (
                event.x,
                event.y,
                self._safe_int(self.logo_x, 0, -960, 960),
                self._safe_int(self.logo_y, 0, -540, 540),
            )
        else:
            self._drag_target = None
            self._drag_origin = None

    def _on_prev_drag(self, event):
        if self._drag_origin is None or self.prev_mode.get() not in ("all", "menu", "title"):
            return
        ox, oy, sx, sy = self._drag_origin
        extra_sc = LOGO_TITLE_SCALE if self.prev_mode.get() == "title" else 1.0
        div = extra_sc if self._drag_target == "splash" else 1.0
        nx = max(-960, min(960, sx + int(round((event.x - ox) * (CANVAS_W / PREV_W) / div))))
        ny = max(-540, min(540, sy - int(round((event.y - oy) * (CANVAS_H / PREV_H) / div))))
        if self._drag_target == "splash":
            self.splash_x.set(nx)
            self.splash_y.set(ny)
        else:
            self.logo_x.set(nx)
            self.logo_y.set(ny)
        self._schedule_preview(16)

    def _on_prev_release(self, _event):
        self._drag_target = None
        self._drag_origin = None

    def _update_env_badges(self):
        ui_theme.update_env_badges(self)

    def _prompt_clone_hero_setup(self):
        chosen = dark_dialogs.ask_clone_hero_setup(self)
        if chosen and (chosen / "sharedassets1.assets").is_file():
            self.data_dir.set(str(chosen))
            self.cycle_cfg["data_dir"] = str(chosen)
            save_cycle_config(self.cycle_cfg)
            self._update_env_badges()
            self.status_text.set(f"Clone Hero linked: {chosen}")
            threading.Thread(
                target=self._bg_extract_logo, args=(chosen,), daemon=True
            ).start()
        elif self._first_run_test and self._saved_dd_backup:
            self.data_dir.set(self._saved_dd_backup)
            self._update_env_badges()

    def _browse_data_dir(self):
        folder = filedialog.askdirectory(title="Select Clone Hero_Data Folder")
        if folder:
            self.data_dir.set(folder)
            self.cycle_cfg["data_dir"] = folder
            save_cycle_config(self.cycle_cfg)
            self._update_env_badges()
            threading.Thread(target=self._bg_extract_logo, args=(Path(folder),), daemon=True).start()

    def _pick_color(self, var: tk.StringVar):
        _, hx = colorchooser.askcolor(color=var.get(), title="Pick Color")
        if hx:
            var.set(hx)
            self._refresh_preview()

    def _pick_bg_image(self):
        fn = filedialog.askopenfilename(
            title="Pick Custom Background Image",
            filetypes=[("Images", "*.png *.jpg *.jpeg *.webp *.bmp"), ("All Files", "*.*")],
        )
        if fn:
            self._set_scoped_val("bg_image", fn)
            self._refresh_preview()

    def _pick_logo_image(self):
        fn = filedialog.askopenfilename(
            title="Pick Custom Logo PNG",
            filetypes=[("PNG / Images", "*.png *.webp *.jpg"), ("All Files", "*.*")],
        )
        if fn:
            self.logo_image.set(fn)
            self.logo_mode.set("custom")
            self._refresh_preview()

    def _pick_video(self):
        fn = filedialog.askopenfilename(
            title="Pick Looping Video Background",
            filetypes=[("Video / GIF", "*.mp4 *.webm *.gif *.mov *.mkv *.avi *.ogv"), ("All Files", "*.*")],
        )
        if fn:
            self._set_scoped_val("bg_video", fn)
            self._refresh_preview()

    def _export_theme_pack(self):
        name = self.preset_name.get().strip() or "Custom Theme"
        safe = re.sub(r"[^a-zA-Z0-9._ -]+", "_", name).strip() or "theme"
        out = filedialog.asksaveasfilename(
            title="Export Clone Hero Theme Pack",
            initialfile=f"{safe}.chtheme",
            defaultextension=".chtheme",
            filetypes=[("Clone Hero Theme Pack", "*.chtheme"), ("ZIP Archive", "*.zip")],
        )
        if not out:
            return
        try:
            mcnt, sz = theme_pack.export_theme_pack(Path(out), name, self._current_cfg())
            mb = sz / (1024.0 * 1024.0)
            msg = f"Exported '{name}' ({mcnt} media file(s), {mb:.2f} MB)."
            self.status_text.set(msg)
            messagebox.showinfo("Theme Exported", f"{msg}\n\nSaved to:\n{out}")
        except Exception as exc:
            messagebox.showerror("Export Failed", str(exc))

    def _import_theme_pack(self):
        src = filedialog.askopenfilename(
            title="Import Clone Hero Theme Pack",
            filetypes=[("Clone Hero Theme Pack", "*.chtheme *.zip"), ("All files", "*.*")],
        )
        if not src:
            return
        try:
            name, cfg, mcnt = theme_pack.import_theme_pack(
                Path(src), APP_DIR / "imported_themes", set(self.presets.keys())
            )
            self.presets[name] = cfg
            self._save_presets()
            self.preset_cb.configure(values=list(self.presets.keys()))
            self.preset_name.set(name)
            self._apply_preset(name)
            msg = f"Imported '{name}' ({mcnt} media file(s))."
            self.status_text.set(msg)
            messagebox.showinfo("Theme Imported", f"{msg}\n\nPreset selected and ready to apply.")
        except Exception as exc:
            messagebox.showerror("Import Failed", str(exc))

    def _pick_sfx_file(self, slot_key: str):
        p = filedialog.askopenfilename(
            title="Choose Menu Sound Effect",
            filetypes=[("Audio files", "*.wav *.mp3 *.ogg *.opus *.flac *.m4a"), ("All files", "*.*")],
        )
        if p:
            getattr(self, slot_key).set(p)
            if self.sfx_pack.get() == "Stock":
                self.sfx_pack.set("Custom")
            self._preview_sfx_slot(slot_key)

    def _clear_all_sfx(self):
        for k, _, _ in menu_sfx.SFX_SLOTS:
            getattr(self, k).set("")

    def _preview_sfx_slot(self, slot_key: str):
        dd = Path(self.data_dir.get().strip()) if self.data_dir.get().strip() else None
        menu_sfx.preview_slot_async(
            self.sfx_pack.get(),
            slot_key,
            getattr(self, slot_key).get().strip(),
            self._safe_int(self.sfx_volume, 100, 25, 150),
            dd,
            find_ffmpeg(),
        )

    def _preview_sfx_pack(self):
        dd = Path(self.data_dir.get().strip()) if self.data_dir.get().strip() else None
        customs = {k: getattr(self, k).get().strip() for k, _, _ in menu_sfx.SFX_SLOTS}
        menu_sfx.preview_pack_sequence_async(
            self.sfx_pack.get(),
            customs,
            self._safe_int(self.sfx_volume, 100, 25, 150),
            dd,
            find_ffmpeg(),
        )

    def _current_cfg(self) -> dict:
        texts = [tv.get().strip() for tv, _, _ in self.splash_entries[:MAX_SPLASH_TEXTS]]
        cols = [clean_hex(cv.get()) for _, cv, _ in self.splash_entries[:MAX_SPLASH_TEXTS]]
        vfxs = [vv.get().strip() or "None" for _, _, vv in self.splash_entries[:MAX_SPLASH_TEXTS]]
        return {
            "bg_top": self.bg_top.get().strip(),
            "bg_bot": self.bg_bot.get().strip(),
            "song_bg_top": self.song_bg_top.get().strip() or self.bg_top.get().strip(),
            "song_bg_bot": self.song_bg_bot.get().strip() or self.bg_bot.get().strip(),
            "panel": self.panel.get().strip(),
            "song_panel": self.song_panel.get().strip() or self.panel.get().strip(),
            "accent": self.accent.get().strip(),
            "smoke": self._safe_int(self.smoke, 45, 0, 100),
            "bg_dim": self._safe_int(self.bg_dim, 20, 0, 75),
            "song_bg_dim": self._safe_int(self.song_bg_dim, 20, 0, 75),
            "panel_op": self._safe_int(self.panel_op, 55, 0, 100),
            "song_panel_op": self._safe_int(self.song_panel_op, 55, 0, 100),
            "logo_glow": self._safe_int(self.logo_glow, 80, 0, 100),
            "logo_x": self._safe_int(self.logo_x, 0, -960, 960),
            "logo_y": self._safe_int(self.logo_y, 0, -540, 540),
            "logo_scale": self._safe_int(self.logo_scale, 100, 25, 500),
            "logo_mode": self.logo_mode.get(),
            "logo_vfx": self.logo_vfx.get(),
            "sfx_pack": self.sfx_pack.get().strip() or "Stock",
            "sfx_volume": self._safe_int(self.sfx_volume, 100, 25, 150),
            "sfx_scroll_up": self.sfx_scroll_up.get().strip(),
            "sfx_scroll_down": self.sfx_scroll_down.get().strip(),
            "sfx_confirm": self.sfx_confirm.get().strip(),
            "sfx_cancel": self.sfx_cancel.get().strip(),
            "bg_image": self.bg_image.get().strip(),
            "song_bg_image": self.song_bg_image.get().strip(),
            "logo_image": self.logo_image.get().strip(),
            "splash_mode": self.splash_mode.get(),
            "splash_text": texts[0] if texts else "",
            "splash_texts": texts,
            "splash_colors": cols,
            "splash_color": cols[0] if cols else "#ffffff",
            "splash_vfx_list": vfxs,
            "splash_vfx": vfxs[0] if vfxs else "None",
            "splash_x": self._safe_int(self.splash_x, 0, -960, 960),
            "splash_y": self._safe_int(self.splash_y, 0, -540, 540),
            "splash_scale": self._safe_int(self.splash_scale, 100, 25, 250),
            "bg_video": self.bg_video.get().strip(),
            "video_fit": self.video_fit.get(),
            "song_bg_video": self.song_bg_video.get().strip(),
            "song_video_fit": self.song_video_fit.get(),
        }

    def _apply_preset(self, name: str):
        p = self.presets.get(name)
        if not p:
            return
        self._apply_cfg_dict(p)

    def _reset_ui_to_stock(self):
        self.preset_name.set("")
        self._apply_cfg_dict({
            "bg_top": "#071024",
            "bg_bot": "#122b57",
            "panel": "#0d1b36",
            "accent": "#3b82f6",
            "smoke": 50,
            "bg_dim": 0,
            "panel_op": 55,
            "logo_glow": 0,
            "logo_x": 0,
            "logo_y": 0,
            "logo_scale": 100,
            "logo_mode": "stock",
            "logo_vfx": "None",
            "logo_vfx_speed": 100,
            "logo_vfx_glow": 100,
            "logo_image": "",
            "bg_image": "",
            "bg_video": "",
            "video_fit": "Fill",
            "splash_mode": "stock",
            "splash_text": "",
            "splash_texts": [""],
            "splash_color": "#ffffff",
            "splash_colors": ["#ffffff"],
            "splash_x": 0,
            "splash_y": 0,
            "splash_scale": 100,
            "splash_vfx": "None",
            "splash_vfx_list": ["None"],
            "splash_vfx_speed": 100,
            "splash_vfx_glow": 100,
            "sfx_pack": "Stock",
            "sfx_volume": 100,
            "sfx_scroll_up": "",
            "sfx_scroll_down": "",
            "sfx_confirm": "",
            "sfx_cancel": "",
        })

    def _apply_cfg_dict(self, p: dict):
        bt = p.get("bg_top", "#09080b")
        bb = p.get("bg_bot", "#24080e")
        p_col = p.get("panel", "#14090c")
        p_op = p.get("panel_op", 55)
        bd = p.get("bg_dim", 20)
        self.bg_top.set(bt)
        self.song_bg_top.set(p.get("song_bg_top", bt))
        self.bg_bot.set(bb)
        self.song_bg_bot.set(p.get("song_bg_bot", bb))
        self.panel.set(p_col)
        self.song_panel.set(p.get("song_panel", p_col))
        self.accent.set(p.get("accent", "#e11d48"))
        self.smoke.set(p.get("smoke", 40))
        self.bg_dim.set(bd)
        self.song_bg_dim.set(p.get("song_bg_dim", bd))
        self.panel_op.set(p_op)
        self.song_panel_op.set(p.get("song_panel_op", p_op))
        self.logo_glow.set(p.get("logo_glow", 75))
        self.logo_x.set(p.get("logo_x", 0))
        self.logo_y.set(p.get("logo_y", 0))
        self.logo_scale.set(p.get("logo_scale", 100))
        self.logo_mode.set(p.get("logo_mode", "tint"))
        self.logo_vfx.set(logo_vfx.resolve_mode(p.get("logo_vfx", "None")))
        sp = str(p.get("sfx_pack", "Stock") or "Stock").strip()
        self.sfx_pack.set(sp if sp in menu_sfx.SFX_PACKS else "Stock")
        self.sfx_volume.set(int(p.get("sfx_volume", 100)))
        self.sfx_scroll_up.set(str(p.get("sfx_scroll_up", "") or ""))
        self.sfx_scroll_down.set(str(p.get("sfx_scroll_down", "") or ""))
        self.sfx_confirm.set(str(p.get("sfx_confirm", "") or ""))
        self.sfx_cancel.set(str(p.get("sfx_cancel", "") or ""))
        self.logo_vfx_speed.set(int(p.get("logo_vfx_speed", 100)))
        self.logo_vfx_glow.set(int(p.get("logo_vfx_glow", 100)))
        self.splash_vfx_speed.set(int(p.get("splash_vfx_speed", 100)))
        self.splash_vfx_glow.set(int(p.get("splash_vfx_glow", 100)))
        bi = p.get("bg_image", "")
        self.bg_image.set(bi)
        self.song_bg_image.set(p.get("song_bg_image", bi))
        self.logo_image.set(p.get("logo_image", ""))
        self.splash_mode.set(p.get("splash_mode", "hide"))
        self.splash_x.set(p.get("splash_x", 0))
        self.splash_y.set(p.get("splash_y", 0))
        self.splash_scale.set(p.get("splash_scale", 100))

        saved_texts = p.get("splash_texts")
        if isinstance(saved_texts, list) and saved_texts:
            lines = [str(x) for x in saved_texts[:MAX_SPLASH_TEXTS]]
        else:
            lines = [str(p.get("splash_text", ""))]
        fb_col = clean_hex(p.get("splash_color", "#ffffff"))
        saved_cols = p.get("splash_colors")
        if isinstance(saved_cols, list) and saved_cols:
            cols = [clean_hex(str(c), fb_col) for c in saved_cols[:MAX_SPLASH_TEXTS]]
        else:
            cols = [fb_col] * len(lines)
        while len(cols) < len(lines):
            cols.append(fb_col)

        fb_vfx = str(p.get("splash_vfx", "None") or "None").strip()
        if fb_vfx not in splash_vfx.SPLASH_VFX_MODES:
            fb_vfx = "None"
        saved_vfxs = p.get("splash_vfx_list")
        if isinstance(saved_vfxs, list) and saved_vfxs:
            vfxs = [
                str(v).strip() if str(v).strip() in splash_vfx.SPLASH_VFX_MODES else "None"
                for v in saved_vfxs[:MAX_SPLASH_TEXTS]
            ]
        else:
            vfxs = [fb_vfx] * len(lines)
        while len(vfxs) < len(lines):
            vfxs.append("None")

        self.splash_entries = [
            (tk.StringVar(value=t), tk.StringVar(value=c), tk.StringVar(value=v))
            for t, c, v in zip(lines, cols, vfxs)
        ]
        self._active_splash_idx = 0
        self._rebuild_splash_rows()
        bv = p.get("bg_video", "")
        vf = p.get("video_fit", "Fill")
        self.bg_video.set(bv)
        self.song_bg_video.set(p.get("song_bg_video", bv))
        self.video_fit.set(vf)
        self.song_video_fit.set(p.get("song_video_fit", vf))
        is_split = (
            clean_hex(self.song_panel.get(), "#14090c") != clean_hex(self.panel.get(), "#14090c")
            or self.song_panel_op.get() != self.panel_op.get()
            or clean_hex(self.song_bg_top.get(), "#09080b") != clean_hex(self.bg_top.get(), "#09080b")
            or clean_hex(self.song_bg_bot.get(), "#24080e") != clean_hex(self.bg_bot.get(), "#24080e")
            or self.song_bg_dim.get() != self.bg_dim.get()
            or self.song_bg_image.get().strip() != self.bg_image.get().strip()
            or self.song_bg_video.get().strip() != self.bg_video.get().strip()
            or self.song_video_fit.get() != self.video_fit.get()
        )
        if is_split and self.panel_scope.get() == "all":
            self.panel_scope.set("menu")
            self.prev_mode.set(self.menu_view)
        self._sync_scope_vars()
        self._refresh_preview()

    def _save_preset(self):
        name = self.preset_name.get().strip()
        if not name:
            self._save_preset_as()
            return
        if not messagebox.askyesno("Overwrite Preset", "Overwrite " + name + "?"):
            return
        self.presets[name] = self._current_cfg()
        self._save_presets()
        self.status_text.set("Saved " + name + ".")

    def _save_preset_as(self):
        name = simpledialog.askstring("Save Preset", "Preset name:")
        if not name or not name.strip():
            return
        name = name.strip()
        self.presets[name] = self._current_cfg()
        self._save_presets()
        self.preset_cb.configure(values=list(self.presets.keys()))
        self.preset_name.set(name)
        self.status_text.set(f"Saved preset '{name}'.")

    def _delete_preset(self):
        name = self.preset_name.get()
        if name in BUILTIN_PRESETS or name in BUNDLED_PRESET_NAMES:
            messagebox.showinfo("Built-in Preset", "Built-in presets cannot be deleted.")
            return
        if name in self.presets:
            del self.presets[name]
            self._save_presets()
            if name in self.cycle_cfg.get("favorites", []):
                self.cycle_cfg["favorites"] = [f for f in self.cycle_cfg["favorites"] if f != name]
                if not self.cycle_cfg["favorites"]:
                    self.cycle_cfg["enabled"] = False
                save_cycle_config(self.cycle_cfg)
                self._update_cycle_btn()
            keys = list(self.presets.keys())
            self.preset_cb.configure(values=keys)
            self.preset_name.set(keys[0])
            self._apply_preset(keys[0])
            self.status_text.set(f"Deleted preset '{name}'.")

    def _cimg(self, ps: str, mode: str):
        p = Path(ps) if ps else None
        if not p or not p.is_file():
            return None
        key = (str(p), mode, p.stat().st_mtime)
        if key not in self._icache:
            self._icache[key] = Image.open(p).convert(mode)
        return self._icache[key]

    def _schedule_preview(self, delay_ms: int = 25):
        if self._preview_job is not None:
            try:
                self.after_cancel(self._preview_job)
            except Exception:
                pass
        self._preview_job = self.after(delay_ms, self._refresh_preview)

    def _get_cached_bg(self, cfg: dict, is_songs: bool = False) -> Image.Image:
        img_p = cfg.get("song_bg_image", cfg["bg_image"]) if is_songs else cfg["bg_image"]
        top_c = cfg.get("song_bg_top", cfg["bg_top"]) if is_songs else cfg["bg_top"]
        bot_c = cfg.get("song_bg_bot", cfg["bg_bot"]) if is_songs else cfg["bg_bot"]
        bi = self._cimg(img_p, "RGB")
        if bi is not None:
            key = (img_p, Path(img_p).stat().st_mtime)
            if self._bg_fit_cache[0] != key:
                self._bg_fit_cache = (key, ImageOps.fit(bi, (PREV_W, PREV_H), Image.Resampling.BILINEAR))
            return self._bg_fit_cache[1]
        gkey = (top_c, bot_c, cfg["accent"])
        if self._grad_cache[0] != gkey:
            self._grad_cache = (gkey, make_gradient_bg(PREV_W, PREV_H, top_c, bot_c, cfg["accent"]))
        return self._grad_cache[1]

    def _get_cached_logo(self, cfg: dict, extra_scale: float = 1.0):
        lm = cfg["logo_mode"]
        src_path = cfg["logo_image"] if lm == "custom" else str(STOCK_LOGO_FILE)
        p = Path(src_path) if src_path else None
        if not p or not p.is_file():
            if lm == "custom" and STOCK_LOGO_FILE.is_file():
                p = STOCK_LOGO_FILE
            else:
                return None
        sc = max(0.25, min(6.0, cfg["logo_scale"] / 100.0)) * extra_scale
        bw = max(24, int(round(LOGO_BASE_W * (PREV_W / CANVAS_W) * sc)))
        bh = max(24, int(round(LOGO_BASE_H * (PREV_H / CANVAS_H) * sc)))
        lkey = (
            lm, str(p), p.stat().st_mtime,
            cfg["accent"] if lm == "tint" else "",
            cfg["logo_glow"] if lm != "stock" else 0,
            bw, bh,
        )
        if self._logo_cache[0] != lkey:
            lg = self._cimg(str(p), "RGBA")
            if lg is None:
                return None
            if lm == "tint":
                lg = tint_logo_preserve_alpha(lg, cfg["accent"])
            lc = fit_logo_with_glow(lg, (bw, bh), 0 if lm == "stock" else cfg["logo_glow"], fast=True)
            self._logo_cache = (lkey, lc)
        return self._logo_cache[1]

    def _preview_splash_item(self, cfg: dict) -> tuple[str, str, str]:
        sm = cfg["splash_mode"]
        cols = cfg.get("splash_colors") or ["#ffffff"]
        vfxs = cfg.get("splash_vfx_list") or ["None"]
        if sm == "stock":
            return "STOCK SPLASH MESSAGE", cols[0], vfxs[0]
        if sm == "custom":
            texts = cfg.get("splash_texts") or []
            if 0 <= self._active_splash_idx < len(texts) and texts[self._active_splash_idx]:
                col = cols[self._active_splash_idx] if self._active_splash_idx < len(cols) else "#ffffff"
                vfx = vfxs[self._active_splash_idx] if self._active_splash_idx < len(vfxs) else "None"
                return texts[self._active_splash_idx], col, vfx
            for i, t in enumerate(texts):
                if t:
                    col = cols[i] if i < len(cols) else "#ffffff"
                    vfx = vfxs[i] if i < len(vfxs) else "None"
                    return t, col, vfx
        return "", "#ffffff", "None"

    def _refresh_preview(self):
        if self._preview_job is not None:
            try:
                self.after_cancel(self._preview_job)
            except Exception:
                pass
            self._preview_job = None

        cfg = self._current_cfg()
        for var, btn in list(self.swatches) + list(self.splash_swatches):
            c = var.get().strip()
            if len(c) == 7 and c.startswith("#"):
                try:
                    btn.configure(bg=c)
                except Exception:
                    pass

        w, h = PREV_W, PREV_H
        self._vfx_draw_info = None
        self._logo_vfx_draw_info = None
        is_songs_view = self.prev_mode.get() == "songs"
        dm_raw = cfg.get("song_bg_dim", cfg["bg_dim"]) if is_songs_view else cfg["bg_dim"]
        dm = max(0.0, min(0.8, dm_raw / 100.0))

        ov = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)
        is_songs = self.prev_mode.get() == "songs"
        p_hex = cfg.get("song_panel", cfg["panel"]) if is_songs else cfg["panel"]
        p_op_v = cfg.get("song_panel_op", cfg["panel_op"]) if is_songs else cfg["panel_op"]
        pr, pg, pb = hex_to_rgb(p_hex)
        ar, ag, ab = hex_to_rgb(cfg["accent"])
        pa = int(85 + 155 * max(0.0, min(1.0, p_op_v / 100.0)))
        dk = (max(0, pr - 10), max(0, pg - 10), max(0, pb - 10), min(245, pa + 45))

        if cfg["smoke"] > 0:
            sa = int(cfg["smoke"] * 0.6)
            d.ellipse((18, 155, 305, 350), fill=(ar, ag, ab, sa // 2))
            d.ellipse((235, 125, 555, 330), fill=(ar, ag, ab, sa // 3))

        if self.prev_mode.get() == "songs":
            self._logo_rect = (0, 0, 0, 0)
            self._splash_rect = (0, 0, 0, 0)
            self.preview_lbl.configure(cursor="arrow")
            d.rectangle((26, 12, 382, 30), fill=dk)
            d.text((34, 16), "Select  Back  Sort  Search  Songs: 40", fill=(238, 240, 245, 240))
            rows = [
                ("1 SONG A", 1), ("INCUBUS  Anna Molly", 2), ("4 SONGS B", 1),
                ("DETHKLOK  Black Fire Upon Us", 0), ("SOUNDGARDEN  Black Hole Sun", 0),
                ("DETHKLOK  Bloodlines", 0), ("3 SONGS C", 1), ("CROSSFADE  Cold", 0),
                ("KORN  Coming Undone", 0), ("2 SONGS D", 1), ("DISTURBED  Down with the Sickness", 0),
            ]
            for i, (tx, kind) in enumerate(rows):
                y = 34 + i * 21
                fl = (246, 247, 250, 245) if kind == 2 else (dk if kind == 1 else (pr, pg, pb, pa))
                d.rectangle((26, y, 382, y + 19), fill=fl, outline=(255, 255, 255, 22))
                d.text((64, y + 4), tx, fill=(22, 24, 28, 255) if kind == 2 else (238, 240, 245, 240))
            d.rectangle((394, 20, 518, 144), fill=(35, 38, 44, 225), outline=(255, 255, 255, 55))
            d.text((428, 76), "ALBUM ART", fill=(190, 195, 205, 220))
            d.rectangle((394, 148, 518, 264), fill=(pr, pg, pb, pa), outline=(255, 255, 255, 28))
            d.text((412, 166), "Artist / Album\n2006  03:45\n121,120", fill=(238, 240, 245, 235))
        else:
            pm = self.prev_mode.get()
            self.preview_lbl.configure(cursor="fleur")
            d.rectangle((416, 18, 528, 48), fill=(pr, pg, pb, min(230, pa)), outline=(255, 255, 255, 28))
            d.text((426, 26), "Song Preview", fill=(220, 224, 232, 220))
            if pm in ("menu", "all"):
                for i, tx in enumerate(("QUICKPLAY", "VERSUS", "ONLINE", "PRACTICE", "NEWS", "SETTINGS", "QUIT")):
                    y = 70 + i * 25
                    d.rectangle(
                        (24, y, 152, y + 22),
                        fill=(246, 247, 250, 245) if i == 0 else (pr, pg, pb, pa),
                        outline=(255, 255, 255, 25),
                    )
                    d.text((34, y + 5), tx, fill=(22, 24, 28, 255) if i == 0 else (238, 240, 245, 240))
                d.rectangle((406, 82, 514, 100), fill=dk)
                d.text((444, 86), "NEWS", fill=(238, 240, 245, 240))
                d.rectangle((406, 102, 514, 228), fill=(pr, pg, pb, pa), outline=(255, 255, 255, 25))
                for ry in (112, 140, 168, 196):
                    d.rectangle((414, ry, 506, ry + 16), fill=(255, 255, 255, 22))
            d.rectangle((174, 240, 370, 256), fill=(pr, pg, pb, min(230, pa)))
            d.text((208, 243), "Press Start/Enter to Join", fill=(240, 242, 246, 235))

            y_off = LOGO_TITLE_Y_OFF if pm == "title" else LOGO_MENU_Y_OFF
            extra_sc = LOGO_TITLE_SCALE if pm == "title" else 1.0
            ls = max(0.25, min(6.0, cfg["logo_scale"] / 100.0))
            cx = int(round(w / 2.0 + cfg["logo_x"] * (w / CANVAS_W)))
            cy = int(round(h / 2.0 - (cfg["logo_y"] + y_off) * (h / CANVAS_H)))
            lc = self._get_cached_logo(cfg, extra_sc)
            lvfx = logo_vfx.resolve_mode(cfg.get("logo_vfx", "None"))
            if lc is not None:
                dx, dy = cx - lc.width // 2, cy - lc.height // 2
                logo_bot = dy + lc.height
                self._logo_rect = (dx, dy, dx + lc.width, logo_bot)
                if lvfx != "None" and lvfx in logo_vfx.LOGO_VFX_SPECS:
                    self._logo_vfx_draw_info = (lc, dx, dy, lvfx, cfg["accent"], cfg.get("logo_vfx_speed", 100), cfg.get("logo_vfx_glow", 100))
                else:
                    sx0, sy0 = max(0, -dx), max(0, -dy)
                    sx1, sy1 = min(lc.width, w - dx), min(lc.height, h - dy)
                    if sx1 > sx0 and sy1 > sy0:
                        ov.alpha_composite(lc.crop((sx0, sy0, sx1, sy1)), (max(0, dx), max(0, dy)))
            else:
                sc = ls * extra_sc
                bw = int(round(LOGO_BASE_W * (w / CANVAS_W) * sc))
                bh = int(round(LOGO_BASE_H * (h / CANVAS_H) * sc))
                x0, y0 = cx - bw // 2, cy - bh // 2
                logo_bot = y0 + bh
                self._logo_rect = (x0, y0, x0 + bw, logo_bot)
                lcol = (242, 244, 248, 245) if cfg["logo_mode"] == "stock" else (ar, ag, ab, 245)
                d.rounded_rectangle((x0, y0, x0 + bw, logo_bot), radius=8, fill=(pr, pg, pb, 165), outline=lcol, width=2)
                d.text((cx - 34, cy - 6), "CLONE HERO", fill=lcol)

            stx, scol, svfx = self._preview_splash_item(cfg)
            if stx:
                stx = stx[:60]
                ss = max(0.25, min(2.5, cfg["splash_scale"] / 100.0))
                font = self._get_preview_font(13.5 * ls * ss * extra_sc)
                tb = d.textbbox((0, 0), stx, font=font)
                tw, th = tb[2] - tb[0], tb[3] - tb[1]
                scx = cx + int(round(cfg["splash_x"] * (w / CANVAS_W) * extra_sc))
                scy = logo_bot + int(round(14 * ls * extra_sc)) + th // 2 - int(round(cfg["splash_y"] * (h / CANVAS_H) * extra_sc))
                sx = scx - tw // 2
                sy = scy - th // 2
                self._splash_rect = (sx, sy, sx + tw, sy + th)
                if svfx != "None" and svfx in splash_vfx.VFX_SPECS:
                    self._vfx_draw_info = (scx, scy, font, stx, svfx, cfg.get("splash_vfx_speed", 100), cfg.get("splash_vfx_glow", 100))
                else:
                    sr, sg, sb_c = hex_to_rgb(scol)
                    d.text((sx + 1, sy + 1), stx, font=font, fill=(0, 0, 0, 220))
                    d.text((sx, sy), stx, font=font, fill=(sr, sg, sb_c, 255))
            else:
                self._splash_rect = (0, 0, 0, 0)

        for i, tx in enumerate(("Guest", "Press Start", "Press Start", "Press Start")):
            bx = 22 + i * 127
            d.rectangle((bx, 280, bx + 118, 300), fill=dk)
            d.text((bx + 30, 285), tx, fill=(240, 242, 246, 245))

        self._overlay_cache = ov
        self._cur_dim = dm
        self._vid_photo_cache.clear()
        self._vid_comp_cache.clear()

        vid_str = cfg.get("song_bg_video", cfg["bg_video"]) if is_songs_view else cfg["bg_video"]
        vfit_str = cfg.get("song_video_fit", cfg["video_fit"]) if is_songs_view else cfg["video_fit"]
        vp = Path(vid_str) if vid_str else None
        if vp and vp.is_file():
            vkey = (str(vp), vp.stat().st_mtime, vfit_str)
            if vkey != self._vid_key:
                self._stop_vid_preview()
                self._kill_vid_proc()
                self._vid_key = vkey
                self._vid_frames_raw = []
                self._vid_frame_idx = 0
                self._vid_loading = True
                threading.Thread(
                    target=self._load_video_preview_frames,
                    args=(vp, vkey, vfit_str),
                    daemon=True,
                ).start()
            if self._vid_frames_raw:
                self._stop_vfx_preview()
                self._render_video_frame()
                if self._vid_job is None and len(self._vid_frames_raw) > 1:
                    self._vid_job = self.after(PREV_FRAME_MS, self._tick_video_preview)
                return
            bg_im = self._get_cached_bg(cfg, is_songs_view)
            bg_im = Image.blend(bg_im, self._black_frame, dm) if dm > 0 else bg_im.copy()
            bg_im.paste(ov, (0, 0), ov)
            bg_im = self._composite_logo_vfx(bg_im)
            dw = ImageDraw.Draw(bg_im)
            msg = "Loading video preview..." if self._vid_loading else "Video selected (preview unavailable)"
            dw.rounded_rectangle((12, 10, 236, 30), radius=5, fill=(14, 52, 36), outline=(110, 231, 183))
            dw.text((20, 14), msg, fill=(220, 252, 238))
            self._preview_photo = ImageTk.PhotoImage(bg_im)
            self.preview_lbl.configure(image=self._preview_photo)
            return

        self._stop_vid_preview()
        self._kill_vid_proc()
        self._vid_key = None
        self._vid_frames_raw = []
        self._vid_loading = False
        bg_im = self._get_cached_bg(cfg, is_songs_view)
        bg_im = Image.blend(bg_im, self._black_frame, dm) if dm > 0 else bg_im.copy()
        bg_im.paste(ov, (0, 0), ov)
        self._static_bg_cache = bg_im
        if self._vfx_draw_info is not None or self._logo_vfx_draw_info is not None:
            self._render_static_vfx_frame()
            if self._vfx_job is None:
                self._vfx_job = self.after(60, self._tick_vfx_preview)
        else:
            self._stop_vfx_preview()
            self._preview_photo = ImageTk.PhotoImage(bg_im)
            self.preview_lbl.configure(image=self._preview_photo)

    def _on_vfx_changed(self):
        if self.splash_vfx.get() != "None" and self.splash_mode.get() == "hide":
            has_custom = any(tv.get().strip() for tv, _ in self.splash_entries)
            self.splash_mode.set("custom" if has_custom else "stock")
        self._refresh_preview()

    def _stop_vfx_preview(self):
        if self._vfx_job is not None:
            try:
                self.after_cancel(self._vfx_job)
            except Exception:
                pass
            self._vfx_job = None

    def _render_static_vfx_frame(self):
        if self._static_bg_cache is None or (self._vfx_draw_info is None and self._logo_vfx_draw_info is None):
            return
        frame = self._static_bg_cache.copy()
        frame = self._composite_logo_vfx(frame)
        if self._vfx_draw_info is not None:
            _cx, _cy, _fnt, _stx, _svfx, _sspd, _sglw = self._vfx_draw_info
            splash_vfx.stamp_vfx_text(frame, _cx, _cy, _fnt, _stx, _svfx, time.perf_counter() - self._vfx_t0, _sspd, _sglw)
        photo = ImageTk.PhotoImage(frame)
        self._preview_photo = photo
        self.preview_lbl.configure(image=photo)

    def _composite_logo_vfx(self, frame: Image.Image) -> Image.Image:
        info = getattr(self, "_logo_vfx_draw_info", None)
        if info is None:
            return frame
        lc, dx, dy, lvfx, acc, lspd, lglw = info
        t_sec = time.perf_counter() - getattr(self, "_vfx_t0", 0.0)
        fx_lc = logo_vfx.apply_logo_vfx_pil(lc, lvfx, t_sec, acc, lspd, lglw)
        w, h = frame.size
        sx0, sy0 = max(0, -dx), max(0, -dy)
        sx1, sy1 = min(fx_lc.width, w - dx), min(fx_lc.height, h - dy)
        if sx1 > sx0 and sy1 > sy0:
            crop = fx_lc.crop((sx0, sy0, sx1, sy1))
            if frame.mode == "RGBA":
                frame.alpha_composite(crop, (max(0, dx), max(0, dy)))
            else:
                frame.paste(crop, (max(0, dx), max(0, dy)), crop)
        return frame

    def _tick_vfx_preview(self):
        self._vfx_job = None
        if (self._vfx_draw_info is None and self._logo_vfx_draw_info is None) or self._vid_frames_raw:
            return
        self._render_static_vfx_frame()
        self._vfx_job = self.after(60, self._tick_vfx_preview)

    def _stop_vid_preview(self):
        if self._vid_job is not None:
            try:
                self.after_cancel(self._vid_job)
            except Exception:
                pass
            self._vid_job = None

    def _fit_rgb_frame(self, raw: Image.Image, fit_mode: str) -> Image.Image:
        if fit_mode == "Fit":
            ft = ImageOps.contain(raw, (PREV_W, PREV_H), method=Image.Resampling.BILINEAR)
            bg = Image.new("RGB", (PREV_W, PREV_H), (0, 0, 0))
            bg.paste(ft, ((PREV_W - ft.width) // 2, (PREV_H - ft.height) // 2))
            return bg
        if fit_mode == "Stretch":
            return raw.resize((PREV_W, PREV_H), Image.Resampling.BILINEAR)
        return ImageOps.fit(raw, (PREV_W, PREV_H), method=Image.Resampling.BILINEAR)

    def _load_video_preview_frames(self, vp: Path, vkey, fit_mode: str):
        frames = []
        first_sent = False

        def _push_first(fr: Image.Image):
            if self._vid_key != vkey or self._vid_frames_raw:
                return
            self._vid_frames_raw = [fr]
            self._vid_photo_cache.clear()
            self._vid_frame_idx = 0
            self._render_video_frame()

        try:
            if vp.suffix.lower() == ".gif":
                with Image.open(vp) as gi:
                    n = getattr(gi, "n_frames", 1)
                    step = max(1, n // 45)
                    for idx in range(0, n, step):
                        if self._vid_key != vkey or len(frames) >= 45:
                            break
                        gi.seek(idx)
                        fr = self._fit_rgb_frame(gi.convert("RGB"), fit_mode)
                        frames.append(fr)
                        if not first_sent:
                            first_sent = True
                            self.after(0, lambda f=fr: _push_first(f))
            else:
                ff = find_ffmpeg()
                if ff:
                    if fit_mode == "Fit":
                        vf = f"fps={PREV_FPS},scale={PREV_W}:{PREV_H}:force_original_aspect_ratio=decrease,pad={PREV_W}:{PREV_H}:(ow-iw)/2:(oh-ih)/2:black"
                    elif fit_mode == "Stretch":
                        vf = f"fps={PREV_FPS},scale={PREV_W}:{PREV_H}"
                    else:
                        vf = f"fps={PREV_FPS},scale={PREV_W}:{PREV_H}:force_original_aspect_ratio=increase,crop={PREV_W}:{PREV_H}"

                    cmd = [
                        ff, "-hide_banner", "-loglevel", "error",
                        "-t", "3.0", "-i", str(vp),
                        "-an", "-vf", vf,
                        "-frames:v", "60",
                        "-f", "rawvideo", "-pix_fmt", "rgb24", "-",
                    ]
                    proc = subprocess.Popen(
                        cmd,
                        stdout=subprocess.PIPE,
                        stderr=subprocess.DEVNULL,
                        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                    )
                    self._vid_proc = proc
                    frame_bytes = PREV_W * PREV_H * 3
                    try:
                        while self._vid_key == vkey and len(frames) < 60:
                            chunks = []
                            got = 0
                            while got < frame_bytes:
                                chunk = proc.stdout.read(frame_bytes - got)
                                if not chunk:
                                    break
                                chunks.append(chunk)
                                got += len(chunk)
                            if got < frame_bytes:
                                break
                            raw = b"".join(chunks) if len(chunks) > 1 else chunks[0]
                            fr = Image.frombytes("RGB", (PREV_W, PREV_H), raw)
                            frames.append(fr)
                            if not first_sent:
                                first_sent = True
                                self.after(0, lambda f=fr: _push_first(f))
                    finally:
                        try:
                            proc.stdout.close()
                        except Exception:
                            pass
                        try:
                            proc.kill()
                            proc.wait(timeout=1)
                        except Exception:
                            pass
                        if self._vid_proc is proc:
                            self._vid_proc = None
        except Exception:
            frames = []

        def _done():
            if self._vid_key != vkey:
                return
            self._vid_loading = False
            self._vid_frames_raw = frames
            self._vid_photo_cache.clear()
            self._vid_frame_idx = 0
            if frames:
                self._render_video_frame()
                if len(frames) > 1 and self._vid_job is None:
                    self._vid_job = self.after(PREV_FRAME_MS, self._tick_video_preview)
            else:
                self._refresh_preview()

        self.after(0, _done)

    def _render_video_frame(self):
        if not self._vid_frames_raw or self._overlay_cache is None:
            return
        idx = min(self._vid_frame_idx, len(self._vid_frames_raw) - 1)
        if self._vfx_draw_info is not None or self._logo_vfx_draw_info is not None:
            comp = self._vid_comp_cache.get(idx)
            if comp is None:
                bg = self._vid_frames_raw[idx]
                comp = Image.blend(bg, self._black_frame, self._cur_dim) if self._cur_dim > 0 else bg.copy()
                comp.paste(self._overlay_cache, (0, 0), self._overlay_cache)
                self._vid_comp_cache[idx] = comp
            frame = comp.copy()
            if self._logo_vfx_draw_info is not None:
                frame = self._composite_logo_vfx(frame)
            if self._vfx_draw_info is not None:
                _cx, _cy, _fnt, _stx, _svfx, _sspd, _sglw = self._vfx_draw_info
                splash_vfx.stamp_vfx_text(frame, _cx, _cy, _fnt, _stx, _svfx, time.perf_counter() - self._vfx_t0, _sspd, _sglw)
            photo = ImageTk.PhotoImage(frame)
            self._preview_photo = photo
            self.preview_lbl.configure(image=photo)
            return

        cached = self._vid_photo_cache.get(idx)
        if cached is not None:
            self._preview_photo = cached
            self.preview_lbl.configure(image=cached)
            return

        bg = self._vid_frames_raw[idx]
        bg = Image.blend(bg, self._black_frame, self._cur_dim) if self._cur_dim > 0 else bg.copy()
        bg.paste(self._overlay_cache, (0, 0), self._overlay_cache)
        photo = ImageTk.PhotoImage(bg)
        self._vid_photo_cache[idx] = photo
        self._preview_photo = photo
        self.preview_lbl.configure(image=photo)

    def _tick_video_preview(self):
        self._vid_job = None
        if not self._vid_frames_raw or not self.active_bg_video.get().strip():
            return
        t0 = time.perf_counter()
        nxt = self._vid_frame_idx + 1
        self._vid_frame_idx = 0 if nxt >= len(self._vid_frames_raw) else nxt
        self._render_video_frame()
        elapsed_ms = int((time.perf_counter() - t0) * 1000)
        self._vid_job = self.after(max(16, PREV_FRAME_MS - elapsed_ms), self._tick_video_preview)

    def _set_busy(self, busy: bool):
        ui_theme.set_busy(self, busy)

    def _validate_ready(self) -> Path | None:
        dd = Path(self.data_dir.get().strip())
        if not (dd / "sharedassets1.assets").is_file():
            messagebox.showerror("Invalid Folder", "Please select your valid Clone Hero_Data folder.")
            return None
        if is_clone_hero_running():
            messagebox.showwarning("Clone Hero Running", "Close Clone Hero before applying or restoring a theme.")
            return None
        return dd

    def _on_apply(self):
        dd = self._validate_ready()
        if not dd:
            return
        self.cycle_cfg["data_dir"] = str(dd)
        save_cycle_config(self.cycle_cfg)
        cfg = self._current_cfg()
        self._set_busy(True)

        def worker():
            try:
                msg = apply_theme_to_clone_hero(dd, cfg, lambda s: self.after(0, lambda m=s: self.status_text.set(m)))
                self.after(0, lambda m=msg: self.status_text.set(m))
            except Exception as e:
                import traceback; traceback.print_exc()
                err = (type(e).__name__ + (chr(58) + chr(32) + str(e) if str(e) else chr(0)[:0]))
                self.after(0, lambda m=err: self.status_text.set(f"Error: {m}"))
                self.after(0, lambda m=err: messagebox.showerror("Apply Failed", m))
            finally:
                self.after(0, lambda: self._set_busy(False))

        threading.Thread(target=worker, daemon=True).start()

    def _on_restore(self):
        dd = self._validate_ready()
        if not dd:
            return
        if not messagebox.askyesno("Restore Stock", "Restore Clone Hero's original stock menu theme?"):
            return
        self._set_busy(True)

        def worker():
            try:
                notice = restore_stock_assets(dd, lambda s: self.after(0, lambda m=s: self.status_text.set(m)))
                if notice:
                    self.after(0, lambda: self.status_text.set("Backup refreshed for updated Clone Hero."))
                    self.after(0, lambda m=notice: messagebox.showinfo("Clone Hero Update Detected", m))
                else:
                    self.after(0, self._reset_ui_to_stock)
                    self.after(0, lambda: self.status_text.set("Stock theme restored!"))
            except Exception as e:
                err = str(e)
                self.after(0, lambda m=err: self.status_text.set(f"Error: {m}"))
                self.after(0, lambda m=err: messagebox.showerror("Restore Failed", m))
            finally:
                self.after(0, lambda: self._set_busy(False))

        threading.Thread(target=worker, daemon=True).start()

    def _on_launch(self):
        if self._is_busy:
            return
        dd = Path(self.data_dir.get().strip())
        exe = dd.parent / "Clone Hero.exe"
        if not exe.is_file():
            messagebox.showerror("Not Found", f"Could not find {exe}")
            return

        favs = valid_cycle_favorites(self.cycle_cfg, self.presets)
        if self.cycle_cfg.get("enabled") and favs:
            if is_clone_hero_running():
                messagebox.showwarning("Clone Hero Running", "Close Clone Hero before cycling to the next theme.")
                return
            chosen, updated_cfg = choose_next_cycle_preset(self.cycle_cfg, self.presets)
            if not chosen:
                subprocess.Popen([str(exe)], cwd=str(dd.parent))
                self.status_text.set("Launched Clone Hero.")
                return

            self.preset_name.set(chosen)
            self._apply_preset(chosen)
            self._set_busy(True)
            self.status_text.set(f"Cycling to theme '{chosen}'...")
            cfg = self.presets[chosen]

            def worker():
                try:
                    apply_theme_to_clone_hero(
                        dd, cfg,
                        lambda s: self.after(0, lambda m=f"Cycling '{chosen}': {s}": self.status_text.set(m)),
                    )
                    updated_cfg["data_dir"] = str(dd)
                    self.cycle_cfg = updated_cfg
                    save_cycle_config(self.cycle_cfg)
                    subprocess.Popen([str(exe)], cwd=str(dd.parent))
                    self.after(0, lambda: self.status_text.set(f"Launched Clone Hero with '{chosen}'."))
                except Exception as e:
                    err = str(e)
                    self.after(0, lambda m=err: self.status_text.set(f"Error: {m}"))
                    self.after(0, lambda m=err: messagebox.showerror("Cycle Launch Failed", m))
                finally:
                    self.after(0, lambda: self._set_busy(False))

            threading.Thread(target=worker, daemon=True).start()
            return

        subprocess.Popen([str(exe)], cwd=str(dd.parent))
        self.status_text.set("Launched Clone Hero.")


if __name__ == "__main__":
    if "--cycle-launch" in sys.argv:
        run_headless_cycle_launch()
    else:
        app = ThemeStudioApp()
        app.mainloop()
