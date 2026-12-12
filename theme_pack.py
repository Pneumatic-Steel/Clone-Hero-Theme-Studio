"""Portable .chtheme preset packager (Export / Import)."""
from __future__ import annotations

import json
import re
import zipfile
from pathlib import Path

PACK_FORMAT = "ch_theme_studio_pack"
PACK_VERSION = 1

MEDIA_FIELDS = (
    "bg_image",
    "song_bg_image",
    "bg_video",
    "song_bg_video",
    "logo_image",
    "highway_image",
    "highway_video",
    "sfx_scroll_up",
    "sfx_scroll_down",
    "sfx_confirm",
    "sfx_cancel",
)

_NO_COMPRESS_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".mp4", ".webm", ".mkv", ".mov", ".opus", ".ogg", ".mp3"}


def _slugify(name: str) -> str:
    s = re.sub(r"[^a-zA-Z0-9._-]+", "_", str(name or "theme").strip()).strip("._-")
    return s[:48] or "theme"


def export_theme_pack(out_path: Path, preset_name: str, cfg: dict) -> tuple[int, int]:
    """Bundle preset config and all referenced local media into a .chtheme archive."""
    packed_cfg = dict(cfg)
    file_map: dict[str, str] = {}
    to_write: list[tuple[Path, str]] = []
    idx = 0

    for field in MEDIA_FIELDS:
        raw_val = str(packed_cfg.get(field, "") or "").strip()
        if not raw_val:
            continue
        src = Path(raw_val)
        if not src.is_file():
            continue
        rkey = str(src.resolve()).lower()
        arc = file_map.get(rkey)
        if arc is None:
            idx += 1
            ext = src.suffix.lower() or ".bin"
            arc = f"media/{idx:02d}_{field}_{_slugify(src.stem)}{ext}"
            file_map[rkey] = arc
            to_write.append((src, arc))
        packed_cfg[field] = f"@pack/{arc}"

    manifest = {
        "format": PACK_FORMAT,
        "version": PACK_VERSION,
        "name": str(preset_name or "Custom Theme").strip() or "Custom Theme",
        "cfg": packed_cfg,
    }

    out_path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("theme.json", json.dumps(manifest, indent=2))
        for src, arc in to_write:
            comp = zipfile.ZIP_STORED if src.suffix.lower() in _NO_COMPRESS_EXTS else zipfile.ZIP_DEFLATED
            zf.write(src, arcname=arc, compress_type=comp)

    return len(to_write), out_path.stat().st_size


def import_theme_pack(
    pack_path: Path,
    import_root: Path,
    existing_names: set[str],
) -> tuple[str, dict, int]:
    """Unpack a .chtheme archive into import_root and return (preset_name, cfg, media_count)."""
    with zipfile.ZipFile(pack_path, "r") as zf:
        if "theme.json" not in zf.namelist():
            raise ValueError("Invalid .chtheme file (missing theme.json).")
        manifest = json.loads(zf.read("theme.json").decode("utf-8"))
        if manifest.get("format") != PACK_FORMAT or not isinstance(manifest.get("cfg"), dict):
            raise ValueError("Unrecognized theme pack format.")

        base_name = str(manifest.get("name") or pack_path.stem).strip() or "Imported Theme"
        final_name = base_name
        n = 2
        while final_name in existing_names:
            final_name = f"{base_name} ({n})"
            n += 1

        dest_dir = import_root / _slugify(final_name)
        dest_dir.mkdir(parents=True, exist_ok=True)
        root_res = dest_dir.resolve()

        extracted: dict[str, Path] = {}
        media_count = 0
        for member in zf.namelist():
            if not member.startswith("media/") or member.endswith("/"):
                continue
            rel_name = Path(member).name
            if not rel_name:
                continue
            out_file = (dest_dir / rel_name).resolve()
            if root_res not in out_file.parents:
                continue
            out_file.write_bytes(zf.read(member))
            extracted[f"@pack/{member}"] = out_file
            media_count += 1

        cfg = dict(manifest["cfg"])
        for field in MEDIA_FIELDS:
            val = str(cfg.get(field, "") or "").strip()
            if val in extracted:
                cfg[field] = str(extracted[val])
            elif val.startswith("@pack/"):
                cfg[field] = ""

    return final_name, cfg, media_count
