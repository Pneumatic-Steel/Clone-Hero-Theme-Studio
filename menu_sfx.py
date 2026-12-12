"""Menu & Song List SFX manager, synthesizer, previewer, and .opus patcher for Clone Hero."""
from __future__ import annotations

import hashlib
import io
import json
import math
import os
import shutil
import sys
import subprocess
import threading
import time
import wave
from pathlib import Path

import numpy as np

try:
    import winsound
except ImportError:
    winsound = None

SFX_SLOTS = (
    ("sfx_scroll_up", "UIScrollUp.opus", "Scroll Up"),
    ("sfx_scroll_down", "UIScrollDown.opus", "Scroll Down"),
    ("sfx_confirm", "UIConfirm.opus", "Confirm"),
    ("sfx_cancel", "UICancel.opus", "Back / Cancel"),
)

SFX_PACKS = (
    "Stock",
    "Cyber Synth",
    "Retro Arcade",
    "Heavy Metal",
    "Tactile Click",
    "Laser Sci-Fi",
    "Custom",
)

SR = 48000
_CREATE_NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)
_PREVIEW_LOCK = threading.Lock()


def _get_sfx_cache_dir() -> Path:
    if getattr(sys, "frozen", False):
        base = Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "CH_Theme_Studio"
    else:
        base = Path(__file__).resolve().parent
    d = base / "_sfx_cache"
    d.mkdir(parents=True, exist_ok=True)
    return d


def _find_ffmpeg_fallback(ffmpeg_path: str | None = None) -> str | None:
    if ffmpeg_path and Path(ffmpeg_path).is_file():
        return str(ffmpeg_path)
    w = shutil.which("ffmpeg")
    if w:
        return w
    return None


def _run_ffmpeg(cmd: list[str]) -> None:
    res = subprocess.run(
        cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        creationflags=_CREATE_NO_WINDOW,
    )
    if res.returncode != 0:
        err = res.stderr.decode("utf-8", errors="ignore").strip().splitlines()
        tail = err[-1] if err else f"exit code {res.returncode}"
        raise RuntimeError(f"ffmpeg failed: {tail}")


def _pcm_to_wav_bytes(samples: np.ndarray) -> bytes:
    x = np.asarray(samples, dtype=np.float32)
    if x.size == 0:
        x = np.zeros(128, dtype=np.float32)
    fade = min(int(SR * 0.003), x.size // 4)
    if fade > 1:
        ramp = np.linspace(0.0, 1.0, fade, dtype=np.float32)
        x = x.copy()
        x[:fade] *= ramp
        x[-fade:] *= ramp[::-1]
    peak = float(np.max(np.abs(x)))
    if peak > 0.92:
        x = x * (0.92 / peak)
    pcm = np.clip(x * 32767.0, -32767, 32767).astype("<i2")
    stereo = np.column_stack((pcm, pcm)).ravel()
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(stereo.tobytes())
    return buf.getvalue()


def _sweep(f0: float, f1: float, dur: float, wave_type: str = "sine") -> np.ndarray:
    n = max(1, int(SR * dur))
    t = np.linspace(0.0, dur, n, endpoint=False, dtype=np.float32)
    freqs = np.linspace(f0, f1, n, dtype=np.float32)
    phase = 2.0 * math.pi * np.cumsum(freqs) / float(SR)
    if wave_type == "square":
        return np.sign(np.sin(phase)).astype(np.float32)
    if wave_type == "saw":
        p = (phase / (2.0 * math.pi)) % 1.0
        return (2.0 * p - 1.0).astype(np.float32)
    if wave_type == "tri":
        p = (phase / (2.0 * math.pi)) % 1.0
        return (4.0 * np.abs(p - 0.5) - 1.0).astype(np.float32)
    return np.sin(phase).astype(np.float32)


def _tone(freq: float, dur: float, wave_type: str = "sine") -> np.ndarray:
    return _sweep(freq, freq, dur, wave_type)


def _exp_env(n: int, decay: float) -> np.ndarray:
    t = np.linspace(0.0, 1.0, n, dtype=np.float32)
    return np.exp(-decay * t).astype(np.float32)


def synthesize_pack_wav(pack: str, slot_key: str, vol_pct: int = 100) -> bytes:
    """Generate clean 48 kHz stereo WAV bytes for a built-in SFX pack and slot."""
    gain = max(0.05, min(2.0, float(vol_pct) / 100.0)) * 0.65
    rng = np.random.default_rng(abs(hash((pack, slot_key))) % (2**32))

    if pack == "Cyber Synth":
        if slot_key == "sfx_scroll_up":
            dur = 0.062
            s = 0.55 * _sweep(520, 760, dur, "tri") + 0.35 * _sweep(1040, 1520, dur, "sine")
            sig = s * _exp_env(s.size, 6.5)
        elif slot_key == "sfx_scroll_down":
            dur = 0.062
            s = 0.55 * _sweep(500, 340, dur, "tri") + 0.30 * _sweep(1000, 680, dur, "sine")
            sig = s * _exp_env(s.size, 6.5)
        elif slot_key == "sfx_confirm":
            parts = []
            for f, d in ((523.25, 0.045), (659.25, 0.045), (783.99, 0.115)):
                s = 0.6 * _tone(f, d, "tri") + 0.35 * _tone(f * 2.0, d, "sine") + 0.15 * _tone(f * 1.006, d, "saw")
                parts.append(s * _exp_env(s.size, 4.2))
            sig = np.concatenate(parts)
        else:
            dur = 0.135
            s = 0.6 * _sweep(460, 175, dur, "tri") + 0.3 * _sweep(230, 95, dur, "saw")
            sig = s * _exp_env(s.size, 5.0)

    elif pack == "Retro Arcade":
        if slot_key == "sfx_scroll_up":
            dur = 0.048
            s = _sweep(640, 920, dur, "square") * 0.45
            sig = s * _exp_env(s.size, 4.5)
        elif slot_key == "sfx_scroll_down":
            dur = 0.048
            s = _sweep(540, 360, dur, "square") * 0.45
            sig = s * _exp_env(s.size, 4.5)
        elif slot_key == "sfx_confirm":
            p1 = _tone(987.77, 0.055, "square") * 0.42
            p2 = _tone(1318.51, 0.135, "square") * 0.42 * _exp_env(int(SR * 0.135), 4.2)
            sig = np.concatenate((p1, p2))
        else:
            p1 = _tone(320, 0.045, "square") * 0.42
            p2 = _tone(220, 0.045, "square") * 0.42
            p3 = _tone(140, 0.075, "square") * 0.42 * _exp_env(int(SR * 0.075), 4.0)
            sig = np.concatenate((p1, p2, p3))

    elif pack == "Heavy Metal":
        if slot_key == "sfx_scroll_up":
            dur = 0.070
            n = int(SR * dur)
            body = _sweep(185, 165, dur, "saw") + 0.6 * _sweep(370, 330, dur, "tri")
            pick = rng.normal(0.0, 0.7, n).astype(np.float32) * _exp_env(n, 28.0)
            sig = np.tanh((body * _exp_env(n, 8.5) + pick) * 2.4) * 0.72
        elif slot_key == "sfx_scroll_down":
            dur = 0.070
            n = int(SR * dur)
            body = _sweep(140, 115, dur, "saw") + 0.6 * _sweep(280, 230, dur, "tri")
            pick = rng.normal(0.0, 0.65, n).astype(np.float32) * _exp_env(n, 28.0)
            sig = np.tanh((body * _exp_env(n, 8.5) + pick) * 2.4) * 0.72
        elif slot_key == "sfx_confirm":
            dur = 0.220
            n = int(SR * dur)
            chord = (
                0.55 * _tone(164.81, dur, "saw")
                + 0.45 * _tone(246.94, dur, "saw")
                + 0.35 * _tone(329.63, dur, "saw")
                + 0.20 * _tone(166.1, dur, "saw")
            )
            pick = rng.normal(0.0, 0.9, n).astype(np.float32) * _exp_env(n, 36.0)
            sig = np.tanh((chord * _exp_env(n, 4.8) + pick) * 2.6) * 0.78
        else:
            dur = 0.165
            n = int(SR * dur)
            slide = 0.65 * _sweep(155, 82, dur, "saw") + 0.4 * _sweep(232, 123, dur, "saw")
            sig = np.tanh(slide * _exp_env(n, 6.2) * 2.5) * 0.75

    elif pack == "Tactile Click":
        if slot_key == "sfx_scroll_up":
            dur = 0.034
            n = int(SR * dur)
            click = rng.normal(0.0, 0.55, n).astype(np.float32) * _exp_env(n, 38.0)
            ping = _tone(1480, dur, "sine") * 0.55 * _exp_env(n, 16.0)
            sig = click + ping
        elif slot_key == "sfx_scroll_down":
            dur = 0.034
            n = int(SR * dur)
            click = rng.normal(0.0, 0.55, n).astype(np.float32) * _exp_env(n, 38.0)
            ping = _tone(1080, dur, "sine") * 0.55 * _exp_env(n, 16.0)
            sig = click + ping
        elif slot_key == "sfx_confirm":
            dur = 0.135
            n = int(SR * dur)
            s = 0.60 * _tone(880, dur, "sine") + 0.40 * _tone(1320, dur, "sine") + 0.18 * _tone(2640, dur, "sine")
            sig = s * _exp_env(n, 7.5)
        else:
            dur = 0.085
            n = int(SR * dur)
            s = 0.75 * _sweep(360, 185, dur, "sine") + 0.25 * rng.normal(0.0, 0.4, n).astype(np.float32) * _exp_env(n, 32.0)
            sig = s * _exp_env(n, 10.0)

    else:  # Laser Sci-Fi
        if slot_key == "sfx_scroll_up":
            dur = 0.055
            n = int(SR * dur)
            s = _sweep(880, 1620, dur, "sine") * (0.75 + 0.25 * _tone(120, dur, "sine"))
            sig = s * _exp_env(n, 7.5)
        elif slot_key == "sfx_scroll_down":
            dur = 0.055
            n = int(SR * dur)
            s = _sweep(1180, 620, dur, "sine") * (0.75 + 0.25 * _tone(95, dur, "sine"))
            sig = s * _exp_env(n, 7.5)
        elif slot_key == "sfx_confirm":
            p1 = _sweep(680, 1360, 0.065, "sine") * _exp_env(int(SR * 0.065), 4.0)
            gap = np.zeros(int(SR * 0.015), dtype=np.float32)
            d2 = 0.115
            p2 = (0.65 * _tone(1360, d2, "sine") + 0.35 * _tone(2040, d2, "tri")) * _exp_env(int(SR * d2), 6.0)
            sig = np.concatenate((p1, gap, p2))
        else:
            dur = 0.165
            n = int(SR * dur)
            s = _sweep(780, 190, dur, "sine") * (0.7 + 0.3 * _tone(42, dur, "sine"))
            sig = s * _exp_env(n, 5.2)

    return _pcm_to_wav_bytes(sig * gain)


def ensure_stock_sfx_backup(data_dir: Path, bdir: Path) -> Path | None:
    sa = data_dir / "StreamingAssets"
    if not sa.is_dir():
        return None
    sb = bdir / "StreamingAssets"
    sb.mkdir(parents=True, exist_ok=True)
    for _, fname, _ in SFX_SLOTS:
        src = sa / fname
        dst = sb / fname
        if src.is_file() and not dst.is_file():
            shutil.copy2(src, dst)
    return sb


def _atomic_copy(src: Path, dst: Path) -> None:
    tmp = dst.with_suffix(dst.suffix + ".tmp")
    shutil.copy2(src, tmp)
    for attempt in range(4):
        try:
            os.replace(tmp, dst)
            return
        except PermissionError:
            if attempt == 3:
                raise
            time.sleep(0.25)


def restore_stock_sfx(data_dir: Path, bdir: Path) -> bool:
    sa = data_dir / "StreamingAssets"
    sb = bdir / "StreamingAssets"
    if not sa.is_dir() or not sb.is_dir():
        return False
    restored = False
    for _, fname, _ in SFX_SLOTS:
        src = sb / fname
        dst = sa / fname
        if src.is_file():
            _atomic_copy(src, dst)
            restored = True
    state_p = bdir / "_sfx_state.json"
    if state_p.is_file():
        try:
            state_p.unlink()
        except Exception:
            pass
    return restored


def _file_sig(p_str: str) -> str:
    if not p_str:
        return ""
    p = Path(p_str)
    if not p.is_file():
        return ""
    st = p.stat()
    return f"{p.resolve()}|{st.st_size}|{st.st_mtime_ns}"


def _encode_wav_bytes_to_opus(wav_bytes: bytes, out_opus: Path, ff: str) -> None:
    tmp_wav = out_opus.with_suffix(".in.wav")
    tmp_out = out_opus.with_name(out_opus.stem + ".tmp.opus")
    try:
        tmp_wav.write_bytes(wav_bytes)
        _run_ffmpeg(
            [
                ff, "-y", "-hide_banner", "-loglevel", "error",
                "-i", str(tmp_wav),
                "-vn", "-c:a", "libopus", "-b:a", "96k", "-ar", "48000", "-ac", "2", "-f", "opus",
                str(tmp_out),
            ]
        )
        os.replace(tmp_out, out_opus)
    finally:
        for t in (tmp_wav, tmp_out):
            if t.is_file():
                try:
                    t.unlink()
                except Exception:
                    pass


def _encode_audio_file_to_opus(src_file: Path, out_opus: Path, vol_pct: int, ff: str | None) -> None:
    if src_file.suffix.lower() == ".opus" and int(vol_pct) == 100:
        _atomic_copy(src_file, out_opus)
        return
    if not ff:
        raise RuntimeError("FFmpeg is required to convert custom audio files to Clone Hero .opus format.")
    vol = max(0.05, min(2.5, float(vol_pct) / 100.0))
    tmp_out = out_opus.with_name(out_opus.stem + ".tmp.opus")
    try:
        cmd = [
            ff, "-y", "-hide_banner", "-loglevel", "error",
            "-i", str(src_file),
            "-t", "4.0",
            "-af", f"volume={vol:.3f}",
            "-vn", "-c:a", "libopus", "-b:a", "96k", "-ar", "48000", "-ac", "2", "-f", "opus",
            str(tmp_out),
        ]
        _run_ffmpeg(cmd)
        os.replace(tmp_out, out_opus)
    finally:
        if tmp_out.is_file():
            try:
                tmp_out.unlink()
            except Exception:
                pass


def apply_menu_sfx(
    data_dir: Path,
    bdir: Path,
    cfg: dict,
    ffmpeg_path: str | None = None,
    status_cb=None,
) -> bool:
    sa = data_dir / "StreamingAssets"
    if not sa.is_dir():
        return False
    sb = ensure_stock_sfx_backup(data_dir, bdir)
    if sb is None:
        return False

    pack = str(cfg.get("sfx_pack", "Stock") or "Stock").strip()
    if pack not in SFX_PACKS:
        pack = "Stock"
    vol = max(25, min(150, int(cfg.get("sfx_volume", 100))))
    customs = {k: str(cfg.get(k, "") or "").strip() for k, _, _ in SFX_SLOTS}

    sig_payload = {
        "v": 1,
        "pack": pack,
        "vol": vol,
        "customs": {k: _file_sig(v) for k, v in customs.items()},
    }
    sig = hashlib.sha256(json.dumps(sig_payload, sort_keys=True).encode("utf-8")).hexdigest()[:24]
    state_p = bdir / "_sfx_state.json"
    if state_p.is_file():
        try:
            prev = json.loads(state_p.read_text(encoding="utf-8"))
            if prev.get("sig") == sig and all((sa / fn).is_file() for _, fn, _ in SFX_SLOTS):
                return False
        except Exception:
            pass

    if status_cb:
        status_cb("Applying Menu SFX...")

    ff = _find_ffmpeg_fallback(ffmpeg_path)
    cache_dir = _get_sfx_cache_dir()

    for slot_key, fname, _ in SFX_SLOTS:
        dst = sa / fname
        cpath = Path(customs[slot_key]) if customs[slot_key] else None
        if cpath and cpath.is_file():
            _encode_audio_file_to_opus(cpath, dst, vol, ff)
        elif pack not in ("Stock", "Custom"):
            if not ff:
                raise RuntimeError("FFmpeg is required to encode synthesized Menu SFX packs to .opus.")
            ck = hashlib.sha1(f"v1|{pack}|{slot_key}|{vol}".encode("utf-8")).hexdigest()[:16]
            cached_opus = cache_dir / f"{ck}.opus"
            if not cached_opus.is_file():
                wav_b = synthesize_pack_wav(pack, slot_key, vol)
                _encode_wav_bytes_to_opus(wav_b, cached_opus, ff)
            _atomic_copy(cached_opus, dst)
        else:
            stock_src = sb / fname
            if stock_src.is_file():
                _atomic_copy(stock_src, dst)

    try:
        state_p.write_text(json.dumps({"sig": sig}), encoding="utf-8")
    except Exception:
        pass
    return True


_PREVIEW_GEN = 0
_PREVIEW_SLOT = 0


def _write_preview_wav(
    pack: str,
    slot_key: str,
    custom_path: str,
    vol_pct: int,
    data_dir: Path | None,
    ffmpeg_path: str | None,
) -> Path | None:
    global _PREVIEW_SLOT
    cache_dir = _get_sfx_cache_dir()
    _PREVIEW_SLOT = (_PREVIEW_SLOT + 1) & 7
    out_wav = cache_dir / f"_preview_{_PREVIEW_SLOT}.wav"
    ff = _find_ffmpeg_fallback(ffmpeg_path)
    cp = Path(custom_path) if custom_path else None

    if cp and cp.is_file():
        if not ff:
            if cp.suffix.lower() == ".wav":
                shutil.copy2(cp, out_wav)
                return out_wav
            print("SFX preview skipped: FFmpeg not found for", cp.name)
            return None
        vol = max(0.05, min(2.5, float(vol_pct) / 100.0))
        res = subprocess.run(
            [
                ff, "-y", "-hide_banner", "-loglevel", "error",
                "-i", str(cp), "-t", "3.0", "-vn",
                "-af", f"volume={vol:.3f}",
                "-c:a", "pcm_s16le", "-ar", "48000", "-ac", "2",
                str(out_wav),
            ],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            creationflags=_CREATE_NO_WINDOW,
        )
        if res.returncode != 0 or not out_wav.is_file():
            err = res.stderr.decode("utf-8", errors="ignore").strip()
            print("SFX preview ffmpeg error:", err or res.returncode)
            return None
        return out_wav

    if pack not in ("Stock", "Custom"):
        out_wav.write_bytes(synthesize_pack_wav(pack, slot_key, vol_pct))
        return out_wav

    if data_dir and ff:
        fname = next((fn for k, fn, _ in SFX_SLOTS if k == slot_key), "")
        if fname:
            cand = data_dir / "_stock_backup" / "StreamingAssets" / fname
            if not cand.is_file():
                cand = data_dir / "StreamingAssets" / fname
            if cand.is_file():
                res = subprocess.run(
                    [
                        ff, "-y", "-hide_banner", "-loglevel", "error",
                        "-i", str(cand), "-t", "3.0", "-vn",
                        "-c:a", "pcm_s16le", "-ar", "48000", "-ac", "2",
                        str(out_wav),
                    ],
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    creationflags=_CREATE_NO_WINDOW,
                )
                if res.returncode == 0 and out_wav.is_file():
                    return out_wav
    return None


def preview_slot_async(
    pack: str,
    slot_key: str,
    custom_path: str,
    vol_pct: int,
    data_dir: Path | None,
    ffmpeg_path: str | None,
) -> None:
    global _PREVIEW_GEN
    if winsound is None:
        return
    _PREVIEW_GEN += 1
    my_gen = _PREVIEW_GEN

    def _run():
        try:
            winsound.PlaySound(None, 0)
        except Exception:
            pass
        with _PREVIEW_LOCK:
            if my_gen != _PREVIEW_GEN:
                return
            try:
                wav_p = _write_preview_wav(pack, slot_key, custom_path, vol_pct, data_dir, ffmpeg_path)
                if wav_p and my_gen == _PREVIEW_GEN:
                    winsound.PlaySound(str(wav_p), winsound.SND_FILENAME | winsound.SND_ASYNC)
            except Exception as exc:
                print("SFX preview error:", exc)

    threading.Thread(target=_run, daemon=True).start()


def preview_pack_sequence_async(
    pack: str,
    customs: dict[str, str],
    vol_pct: int,
    data_dir: Path | None,
    ffmpeg_path: str | None,
) -> None:
    global _PREVIEW_GEN
    if winsound is None:
        return
    _PREVIEW_GEN += 1
    my_gen = _PREVIEW_GEN

    def _run():
        try:
            winsound.PlaySound(None, 0)
        except Exception:
            pass
        with _PREVIEW_LOCK:
            for slot_key, _, _ in SFX_SLOTS:
                if my_gen != _PREVIEW_GEN:
                    return
                try:
                    wav_p = _write_preview_wav(
                        pack, slot_key, customs.get(slot_key, ""), vol_pct, data_dir, ffmpeg_path
                    )
                    if wav_p and my_gen == _PREVIEW_GEN:
                        winsound.PlaySound(str(wav_p), winsound.SND_FILENAME)
                except Exception as exc:
                    print("SFX pack preview error:", exc)
                if my_gen != _PREVIEW_GEN:
                    return
                time.sleep(0.08)

    threading.Thread(target=_run, daemon=True).start()
