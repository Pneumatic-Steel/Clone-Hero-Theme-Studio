import ast
import os
import shutil
import subprocess
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent

APP_MODULES = (
    "ch_theme_studio.py",
    "ui_theme.py",
    "splash_vfx.py",
    "logo_vfx.py",
    "song_bg.py",
    "theme_pack.py",
    "menu_sfx.py",
    "dark_dialogs.py",
)

IMPORT_TO_PIP = {
    "PIL": "Pillow",
    "yaml": "PyYAML",
    "cv2": "opencv-python",
}


def prep_frozen_paths() -> None:
    """Ensure frozen mode copies bundled stock_logo.png and finds bundled ffmpeg."""
    st_path = BASE / "ch_theme_studio.py"
    s = st_path.read_text(encoding="utf-8")

    # Ensure stock_logo.png is copied from RESOURCE_DIR on first frozen run
    logo_hook = '    if not (APP_DIR / "stock_logo.png").is_file() and (RESOURCE_DIR / "stock_logo.png").is_file():'
    if logo_hook not in s:
        anchor = '    RESOURCE_DIR = Path(getattr(sys, "_MEIPASS", Path(sys.executable).resolve().parent))'
        assert anchor in s, "RESOURCE_DIR anchor missing in ch_theme_studio.py"
        inject = (
            anchor
            + "\n"
            + logo_hook
            + "\n"
            + "        try:\n"
            + "            import shutil as _shutil\n"
            + '            _shutil.copy2(RESOURCE_DIR / "stock_logo.png", APP_DIR / "stock_logo.png")\n'
            + "        except Exception:\n"
            + "            pass"
        )
        s = s.replace(anchor, inject, 1)

    if '_bundled = _base /' not in s:
        ff_sig = "def find_ffmpeg() -> str | None:\n"
        assert ff_sig in s, "find_ffmpeg anchor missing in ch_theme_studio.py"
        ff_inject = (
            "def find_ffmpeg() -> str | None:\n"
            '    for _base in (RESOURCE_DIR, APP_DIR):\n'
            '        _bundled = _base / "ffmpeg.exe"\n'
            "        if _bundled.is_file():\n"
            "            return str(_bundled)\n"
        )
        s = s.replace(ff_sig, ff_inject, 1)

    ast.parse(s)
    st_path.write_text(s, encoding="utf-8")
    print("PREPPED ch_theme_studio.py OK")


def detect_required_packages() -> list[str]:
    """Scan local app modules so the clean venv installs ONLY what Theme Studio imports."""
    local_stems = {Path(m).stem for m in APP_MODULES}
    stdlib = set(getattr(sys, "stdlib_module_names", set())) | {
        "tkinter",
        "winreg",
        "_winreg",
        "winsound",
        "msvcrt",
    }
    found: set[str] = {"pyinstaller", "UnityPy", "Pillow", "numpy"}

    for fname in APP_MODULES:
        fp = BASE / fname
        if not fp.is_file():
            continue
        tree = ast.parse(fp.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    top = alias.name.split(".")[0]
                    if top not in stdlib and top not in local_stems:
                        found.add(IMPORT_TO_PIP.get(top, top))
            elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                top = node.module.split(".")[0]
                if top not in stdlib and top not in local_stems:
                    found.add(IMPORT_TO_PIP.get(top, top))

    return sorted(found, key=str.lower)


def ensure_clean_venv(pkgs: list[str]) -> Path:
    venv_dir = BASE / "_build_venv"
    venv_py = venv_dir / "Scripts" / "python.exe"
    if not venv_py.is_file():
        print(f"Creating clean isolated build venv: {venv_dir}")
        subprocess.check_call([sys.executable, "-m", "venv", str(venv_dir)])

    print("Installing minimal dependencies into _build_venv:", ", ".join(pkgs))
    subprocess.check_call(
        [str(venv_py), "-m", "pip", "install", "--disable-pip-version-check", "--upgrade", *pkgs]
    )
    return venv_py


def venv_has_module(venv_py: Path, mod: str) -> bool:
    res = subprocess.run(
        [str(venv_py), "-c", f"import importlib.util, sys; sys.exit(0 if importlib.util.find_spec({mod!r}) else 1)"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    return res.returncode == 0


def locate_real_ffmpeg() -> tuple[Path | None, list[Path]]:
    """Resolve WinGet shims/symlinks to the actual ffmpeg.exe binary (and any sibling DLLs)."""
    cands: list[Path] = []
    w = shutil.which("ffmpeg")
    if w:
        cands.append(Path(w))

    la = Path(os.environ.get("LOCALAPPDATA", str(Path.home())))
    winget_pkgs = la / "Microsoft" / "WinGet" / "Packages"
    if winget_pkgs.is_dir():
        for p in winget_pkgs.rglob("ffmpeg.exe"):
            cands.append(p)

    best: Path | None = None
    best_sz = 0
    for c in cands:
        try:
            r = c.resolve()
            if r.is_file():
                sz = r.stat().st_size
                if sz > best_sz:
                    best, best_sz = r, sz
        except OSError:
            pass

    if not best or best_sz < 1_000_000:
        return None, []

    extra_dlls = [
        d for d in best.parent.glob("*.dll")
        if d.name.lower().startswith(("av", "sw", "postproc"))
    ]
    return best, extra_dlls


def build() -> None:
    prep_frozen_paths()
    pkgs = detect_required_packages()
    venv_py = ensure_clean_venv(pkgs)

    ico = BASE / "app_icon.ico"
    ipng = BASE / "app_icon_256.png"
    stock_logo = BASE / "stock_logo.png"
    assert ico.is_file(), f"Missing {ico}"

    out_dir = BASE / "release"
    work_dir = BASE / "_pyi_build"
    if out_dir.exists():
        shutil.rmtree(out_dir, ignore_errors=True)
    if work_dir.exists():
        shutil.rmtree(work_dir, ignore_errors=True)
    out_dir.mkdir(parents=True, exist_ok=True)

    cmd = [
        str(venv_py), "-m", "PyInstaller",
        "--noconfirm",
        "--clean",
        "--onefile",
        "--windowed",
        "--name", "Clone Hero Theme Studio",
        "--icon", str(ico), "--version-file", str(BASE / "version_info.txt"),
        "--distpath", str(out_dir),
        "--workpath", str(work_dir),
        "--specpath", str(work_dir),
        "--add-data", f"{ico};.",
        "--collect-all", "UnityPy",
        "--hidden-import", "PIL._tkinter_finder",
        "--hidden-import", "ui_theme",
        "--hidden-import", "splash_vfx",
        "--hidden-import", "logo_vfx",
        "--hidden-import", "song_bg",
        "--hidden-import", "theme_pack",
        "--hidden-import", "menu_sfx",
        "--hidden-import", "dark_dialogs",
    ]

    if ipng.is_file():
        cmd.extend(["--add-data", f"{ipng};."])
    if stock_logo.is_file():
        cmd.extend(["--add-data", f"{stock_logo};."])
    bundled_presets = BASE / "bundled_presets"
    if bundled_presets.is_dir():
        print(f"Bundling built-in bonus presets from: {bundled_presets}")
        cmd.extend(["--add-data", f"{bundled_presets};bundled_presets"])

    # Collect UnityPy's native helper packages (especially fmod_toolkit for fmod.dll)
    for helper_mod in ("fmod_toolkit", "texture2ddecoder", "etcpak", "archspec", "brotli", "lz4"):
        if venv_has_module(venv_py, helper_mod):
            print(f"Collecting native UnityPy helper: {helper_mod}")
            cmd.extend(["--collect-all", helper_mod])

    ff, ff_dlls = locate_real_ffmpeg()
    if ff:
        print(f"Bundling real FFmpeg: {ff} ({ff.stat().st_size / (1024 * 1024):.1f} MB)")
        cmd.extend(["--add-binary", f"{ff};."])
        for dll in ff_dlls:
            cmd.extend(["--add-binary", f"{dll};."])
    else:
        print("WARNING: Real ffmpeg.exe not found; video/SFX encoding will require system FFmpeg.")

    cmd.append(str(BASE / "ch_theme_studio.py"))

    print("Building lean Clone Hero Theme Studio.exe...")
    subprocess.check_call(cmd, cwd=str(BASE))
    shutil.rmtree(work_dir, ignore_errors=True)

    exe_path = out_dir / "Clone Hero Theme Studio.exe"
    assert exe_path.is_file(), "Build finished but Clone Hero Theme Studio.exe was not found."
    mb = exe_path.stat().st_size / (1024 * 1024)
    print(f"\nBUILD SUCCESS: {exe_path} ({mb:.1f} MB)")
    print("Only stock presets are included; your personal presets.json was NOT bundled.")


if __name__ == "__main__":
    build()
