"""Animated GPU shader VFX for the Clone Hero Title Logo.

Supports two native Clone Hero shader pipelines inside level1:
  1. tmp_vfx: Exact same TextMeshPro/Distance Field scrolling VFX as Splash text
     (RGB, Fire, Lightning, Toxic Gas, Frost, Synthwave) via a generated 1-glyph SDF logo font.
  2. shimmer: PFC_Mat metallic/neon shimmer sweep directly on SpriteRenderer 3290.
"""
from __future__ import annotations

import copy
import json
import math
import struct
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageFilter, ImageOps
from scipy.ndimage import distance_transform_edt
import UnityPy
from UnityPy.enums import TextureFormat

import splash_vfx

LOGO_VFX_MODES = [
    "None",
    "RGB",
    "Fire",
    "Lightning",
    "Toxic Gas",
    "Frost",
    "Synthwave",
    "Chrome Sheen",
    "Gold Sweep",
    "Fire Gleam",
    "Toxic Sweep",
    "Frost Glint",
    "Electric Cyan",
    "Crimson Slash",
    "Accent Shimmer",
]

LEGACY_MODE_MAP = {
    "Rainbow Prism": "RGB",
    "Hyper RGB": "RGB",
    "Neon Hologram": "Synthwave",
    "Plasma Storm": "Synthwave",
    "Hellfire Surge": "Fire",
    "Accent Lightning": "Lightning",
    "Voltage Gold": "Fire",
    "Cyber Lightning": "Lightning",
    "Custom PNG": "None",
}

LOGO_VFX_SPECS: dict[str, dict] = {
    "RGB": {"kind": "tmp_vfx"},
    "Fire": {"kind": "tmp_vfx"},
    "Lightning": {"kind": "tmp_vfx"},
    "Toxic Gas": {"kind": "tmp_vfx"},
    "Frost": {"kind": "tmp_vfx"},
    "Synthwave": {"kind": "tmp_vfx"},
    "Chrome Sheen": {
        "kind": "shimmer",
        "src_pid": 12,
        "color": (245, 250, 255),
        "angle": 45.0,
        "speed": -2.4,
        "period": 4.4,
        "width": 0.22,
        "intensity": 0.72,
    },
    "Gold Sweep": {
        "kind": "shimmer",
        "src_pid": 12,
        "color": (255, 214, 70),
        "angle": 35.0,
        "speed": -2.1,
        "period": 4.2,
        "width": 0.28,
        "intensity": 0.80,
    },
    "Fire Gleam": {
        "kind": "shimmer",
        "src_pid": 12,
        "color": (255, 96, 18),
        "angle": 20.0,
        "speed": -3.5,
        "period": 3.0,
        "width": 0.34,
        "intensity": 0.90,
    },
    "Toxic Sweep": {
        "kind": "shimmer",
        "src_pid": 12,
        "color": (57, 255, 20),
        "angle": -25.0,
        "speed": -3.0,
        "period": 3.4,
        "width": 0.26,
        "intensity": 0.88,
    },
    "Frost Glint": {
        "kind": "shimmer",
        "src_pid": 12,
        "color": (135, 230, 255),
        "angle": 55.0,
        "speed": -2.0,
        "period": 4.0,
        "width": 0.24,
        "intensity": 0.85,
    },
    "Electric Cyan": {
        "kind": "shimmer",
        "src_pid": 12,
        "color": (0, 240, 255),
        "angle": -40.0,
        "speed": -3.8,
        "period": 2.8,
        "width": 0.20,
        "intensity": 0.92,
    },
    "Crimson Slash": {
        "kind": "shimmer",
        "src_pid": 12,
        "color": (255, 24, 72),
        "angle": -55.0,
        "speed": -4.0,
        "period": 3.1,
        "width": 0.18,
        "intensity": 0.95,
    },
    "Accent Shimmer": {
        "kind": "shimmer",
        "src_pid": 12,
        "color": None,
        "angle": 40.0,
        "speed": -2.6,
        "period": 3.8,
        "width": 0.26,
        "intensity": 0.85,
    },
}

_MAT_CACHE: dict[str, dict] = {}
_FONT_TPL_CACHE: dict[str, tuple[bytes, object, list[str]]] = {}
_PREVIEW_MASK_CACHE: dict[tuple, tuple[Image.Image, Image.Image]] = {}


def resolve_mode(mode: str | None) -> str:
    m = str(mode or "None").strip()
    m = LEGACY_MODE_MAP.get(m, m)
    return m if m in LOGO_VFX_SPECS or m == "None" else "None"


def is_tmp_vfx(mode: str | None) -> bool:
    spec = LOGO_VFX_SPECS.get(resolve_mode(mode))
    return bool(spec and spec.get("kind") == "tmp_vfx")


def _hex_to_rgb(hx: str) -> tuple[int, int, int]:
    hx = str(hx or "#e11d48").strip().lstrip("#")
    if len(hx) != 6:
        return (225, 29, 72)
    try:
        return (int(hx[0:2], 16), int(hx[2:4], 16), int(hx[4:6], 16))
    except ValueError:
        return (225, 29, 72)


def _close_env(env) -> None:
    if env is None:
        return
    try:
        for f in list(getattr(env, "files", {}).values()):
            r = getattr(f, "reader", None)
            if r is not None and hasattr(r, "close"):
                try:
                    r.close()
                except Exception:
                    pass
    except Exception:
        pass


def _map_get(container, key: str):
    if isinstance(container, dict):
        return container.get(key)
    if isinstance(container, list):
        for item in container:
            if isinstance(item, (list, tuple)) and len(item) == 2 and item[0] == key:
                return item[1]
            if isinstance(item, dict) and item.get("first") == key:
                return item.get("second")
    return None


def _map_set(container, key: str, value) -> None:
    if isinstance(container, dict):
        container[key] = value
        return
    if isinstance(container, list):
        for i, item in enumerate(container):
            if isinstance(item, (list, tuple)) and len(item) == 2 and item[0] == key:
                container[i] = (key, value) if isinstance(item, tuple) else [key, value]
                return
            if isinstance(item, dict) and item.get("first") == key:
                item["second"] = value
                return
        container.append((key, value))


def _clear_tex_envs(tex_envs) -> None:
    zero = {"m_Texture": {"m_FileID": 0, "m_PathID": 0}, "m_Scale": {"x": 1.0, "y": 1.0}, "m_Offset": {"x": 0.0, "y": 0.0}}
    if isinstance(tex_envs, dict):
        for k in list(tex_envs.keys()):
            tex_envs[k] = copy.deepcopy(zero)
    elif isinstance(tex_envs, list):
        for i, item in enumerate(tex_envs):
            if isinstance(item, (list, tuple)) and len(item) == 2:
                tex_envs[i] = (item[0], copy.deepcopy(zero)) if isinstance(item, tuple) else [item[0], copy.deepcopy(zero)]
            elif isinstance(item, dict) and "second" in item:
                item["second"] = copy.deepcopy(zero)


def _ensure_external(sf, target_name: str) -> int:
    tl = target_name.lower()
    for i, ext in enumerate(sf.externals):
        if Path(ext.path).name.lower() == tl:
            return i + 1
    if sf.externals:
        new_ext = copy.copy(sf.externals[0])
        new_ext.path = target_name
        if hasattr(new_ext, "name"):
            new_ext.name = ""
        sf.externals.append(new_ext)
        return len(sf.externals)
    return 0


def _remap_pptr(pptr: dict, src_exts: list[str], src_fname: str, dst_sf) -> dict:
    fid = int(pptr.get("m_FileID", 0))
    pid = int(pptr.get("m_PathID", 0))
    if pid == 0:
        return {"m_FileID": 0, "m_PathID": 0}
    target_name = src_fname if fid == 0 else (src_exts[fid - 1] if 1 <= fid <= len(src_exts) else src_fname)
    return {"m_FileID": _ensure_external(dst_sf, target_name), "m_PathID": pid}


def _ensure_type_in_file(dst_sf, src_sf, class_id: int):
    for idx, t in enumerate(dst_sf.types):
        if getattr(t, "class_id", None) == class_id:
            return idx, t
    for t in src_sf.types:
        if getattr(t, "class_id", None) == class_id:
            nt = copy.deepcopy(t)
            dst_sf.types.append(nt)
            return len(dst_sf.types) - 1, nt
    raise RuntimeError(f"Type {class_id} not found in template asset")


def _ensure_mb_serialized_type(dst_sf, src_st, script_fid: int, script_pid: int):
    src_sid = getattr(src_st, "script_id", None)
    src_hash = getattr(src_st, "old_type_hash", None)
    for idx, t in enumerate(dst_sf.types):
        if getattr(t, "class_id", None) == 114:
            if src_sid is not None and getattr(t, "script_id", None) == src_sid:
                return idx, t
            if src_sid is None and src_hash is not None and getattr(t, "old_type_hash", None) == src_hash:
                return idx, t
    nt = copy.deepcopy(src_st)
    st_list = getattr(dst_sf, "script_types", None)
    if st_list is not None and len(st_list) > 0:
        sti = -1
        for i, item in enumerate(st_list):
            if (
                getattr(item, "local_serialized_file_index", None) == script_fid
                and getattr(item, "local_identifier_in_file", None) == script_pid
            ):
                sti = i
                break
        if sti == -1:
            entry = copy.copy(st_list[0])
            entry.local_serialized_file_index = int(script_fid)
            entry.local_identifier_in_file = int(script_pid)
            sti = len(st_list)
            st_list.append(entry)
        if hasattr(nt, "script_type_index"):
            nt.script_type_index = sti
    dst_sf.types.append(nt)
    return len(dst_sf.types) - 1, nt


def _get_cached_logo_mats(data_dir: Path, bdir: Path) -> dict | None:
    res_path = bdir / "resources.assets"
    if not res_path.is_file():
        res_path = data_dir / "resources.assets"
    if not res_path.is_file():
        return None
    key = str(res_path.resolve())
    if key in _MAT_CACHE and "12" in _MAT_CACHE[key].get("mats", {}):
        return _MAT_CACHE[key]

    cache_file = bdir / "_logo_vfx_mats_cache.json"
    if cache_file.is_file():
        try:
            d = json.loads(cache_file.read_text(encoding="utf-8"))
            if "ext_names" in d and "12" in d.get("mats", {}):
                _MAT_CACHE[key] = d
                return d
        except Exception:
            pass

    env = UnityPy.load(str(res_path))
    try:
        fr = list(env.files.values())[0]
        ext_names = [Path(x.path).name for x in fr.externals]
        mats = {}
        obj = fr.objects.get(12)
        if obj is not None and obj.type.name == "Material":
            mats["12"] = obj.read_typetree()
        if not mats:
            return None
        res = {"mats": mats, "ext_names": ext_names}
        _MAT_CACHE[key] = res
        try:
            cache_file.write_text(json.dumps(res), encoding="utf-8")
        except Exception:
            pass
        return res
    finally:
        _close_env(env)


def _get_font_template(data_dir: Path, bdir: Path):
    res_path = bdir / "resources.assets"
    if not res_path.is_file():
        res_path = data_dir / "resources.assets"
    if not res_path.is_file():
        return None
    key = str(res_path.resolve())
    if key in _FONT_TPL_CACHE:
        return _FONT_TPL_CACHE[key]

    env = UnityPy.load(str(res_path))
    try:
        fr = list(env.files.values())[0]
        fo = fr.objects.get(21965)
        if fo is None:
            return None
        raw = bytes(fo.get_raw_data())
        st = copy.deepcopy(fo.serialized_type)
        ext_names = [Path(x.path).name for x in fr.externals]
        tpl = (raw, st, ext_names)
        _FONT_TPL_CACHE[key] = tpl
        return tpl
    finally:
        _close_env(env)


def _find_logo_sprite_renderer(f1):
    sr = f1.objects.get(3290)
    if sr is not None and sr.type.name == "SpriteRenderer":
        return sr
    for o in f1.objects.values():
        if o.type.name != "SpriteRenderer":
            continue
        tt = o.read_typetree()
        gpid = tt.get("m_GameObject", {}).get("m_PathID", 0)
        go = f1.objects.get(gpid)
        if go is not None and go.read_typetree().get("m_Name", "") == "Logo":
            return o
    return None


def _build_logo_sdf_atlas(logo_src: Path, data_dir: Path, bdir: Path, atlas_sz: int = 1024, gw: int = 960, gh: int = 628, pad: int = 24) -> tuple[Image.Image, bool]:
    im = None
    if logo_src is not None and Path(logo_src).is_file():
        with Image.open(logo_src) as src:
            im = src.convert("RGBA")
    else:
        ggm_p = bdir / "globalgamemanagers.assets"
        if not ggm_p.is_file():
            ggm_p = data_dir / "globalgamemanagers.assets"
        if ggm_p.is_file():
            eg = UnityPy.load(str(ggm_p))
            try:
                fg = list(eg.files.values())[0]
                for o in fg.objects.values():
                    if o.type.name == "Texture2D":
                        td = o.read()
                        if td.m_Name == "Logo_transparent":
                            im = td.image.convert("RGBA")
                            break
            finally:
                _close_env(eg)
    if im is None:
        raise FileNotFoundError("Logo image not found for SDF generation")

    fitted = ImageOps.contain(im, (gw, gh), method=Image.Resampling.LANCZOS)
    canvas = Image.new("RGBA", (atlas_sz, atlas_sz), (0, 0, 0, 0))
    px = (atlas_sz - fitted.width) // 2
    py = (atlas_sz - fitted.height) // 2
    canvas.paste(fitted, (px, py))

    arr = np.asarray(canvas, dtype=np.uint8)
    alpha = arr[:, :, 3] > 128
    lum = (0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2])
    bright = alpha & (lum > 72.0)
    a_cnt = int(alpha.sum())
    has_dark_outline = a_cnt > 0 and int(bright.sum()) >= int(0.20 * a_cnt) and int((alpha & ~bright).sum()) >= int(0.05 * a_cnt)
    mask = bright if (a_cnt > 0 and int(bright.sum()) >= int(0.20 * a_cnt)) else alpha

    d_in = distance_transform_edt(mask)
    d_out = distance_transform_edt(~mask)
    sdf = d_in - d_out
    norm = np.clip(0.5 + sdf / (2.0 * float(pad)), 0.0, 1.0)
    u8 = (norm * 255.0).astype(np.uint8)

    rgba = np.full((atlas_sz, atlas_sz, 4), 255, dtype=np.uint8)
    rgba[:, :, 3] = u8
    return Image.fromarray(rgba, mode="RGBA"), has_dark_outline


def _build_single_glyph_font_bytes(
    base_raw: bytes,
    src_exts: list[str],
    f1,
    mat_pid: int,
    tex_pid: int,
    atlas_sz: int = 1024,
    gx: int = 32,
    gy: int = 198,
    gw: int = 960,
    gh: int = 628,
    pad: int = 24,
) -> bytes:
    hdr = bytearray(base_raw[:416])
    # Remap m_Script (at 16..27) from resources.assets to level1
    sfid, spid = struct.unpack_from("<iq", hdr, 16)
    rem_sc = _remap_pptr({"m_FileID": sfid, "m_PathID": spid}, src_exts, "resources.assets", f1)
    struct.pack_into("<iq", hdr, 16, rem_sc["m_FileID"], rem_sc["m_PathID"])

    # Keep m_Name at exact 33 ASCII bytes so all subsequent header offsets remain identical
    nm = b"CH_LogoVFX_Dynamic_SDF_FontAsset!"
    struct.pack_into("<i", hdr, 28, len(nm))
    hdr[32:65] = nm
    hdr[65:68] = b"\x00\x00\x00"

    # m_FaceInfo metrics (offsets 104..140)
    struct.pack_into("<i", hdr, 104, gh)            # pointSize
    struct.pack_into("<f", hdr, 108, 1.0)           # scale
    struct.pack_into("<i", hdr, 112, 2000)          # unitsPerEM
    struct.pack_into("<f", hdr, 116, float(gh))     # lineHeight
    struct.pack_into("<f", hdr, 120, float(gh))     # ascentLine
    struct.pack_into("<f", hdr, 124, float(gh))     # capLine
    struct.pack_into("<f", hdr, 128, float(gh) * 0.5)  # meanLine
    struct.pack_into("<f", hdr, 132, 0.0)           # baseline
    struct.pack_into("<f", hdr, 136, 0.0)           # descentLine

    # material PPtr at 176..187
    struct.pack_into("<iq", hdr, 176, 0, mat_pid)

    # creationSettings atlas dimensions
    struct.pack_into("<i", hdr, 272, gh)
    struct.pack_into("<i", hdr, 276, pad)
    struct.pack_into("<i", hdr, 288, atlas_sz)
    struct.pack_into("<i", hdr, 292, atlas_sz)

    # Single Glyph (52 bytes) for index 1
    glyph_table = struct.pack(
        "<iI5f4ifii",
        1,              # array count
        1,              # m_Index
        float(gw), float(gh), 0.0, float(gh), float(gw),  # m_Metrics
        gx, gy, gw, gh, # m_GlyphRect
        1.0,            # m_Scale
        0,              # m_AtlasIndex
        0,              # m_ClassDefinitionType
    )

    # Single TMP_Character (16 bytes) mapping 'A' (65) -> glyph index 1
    char_table = struct.pack("<iiiif", 1, 1, 65, 1, 1.0)

    # m_AtlasTextures (count=1, PPtr(0, tex_pid)) + flags + atlas settings
    atlas_sec = bytearray()
    atlas_sec += struct.pack("<iiq", 1, 0, tex_pid)
    atlas_sec += base_raw[6288:6304]
    atlas_sec += struct.pack("<iiii", atlas_sz, atlas_sz, pad, 4165)

    # m_UsedGlyphRects (count=1) + m_FreeGlyphRects (count=0)
    rects_sec = struct.pack("<iiiii", 1, gx, gy, gw, gh) + struct.pack("<i", 0)

    # Tail after m_FreeGlyphRects: zero out fallback table PPtr so no external refs dangle
    tail_sec = base_raw[8600:8624] + struct.pack("<i", 0) + base_raw[8640:]

    return bytes(hdr) + glyph_table + char_table + bytes(atlas_sec) + rects_sec + tail_sec


def _build_logo_tmp_bytes(base_9379: bytes, go_pid: int, font_pid: int, mat_pid: int, font_size: float = 358.56) -> bytes:
    head = bytearray(base_9379[:88])
    struct.pack_into("<iq", head, 0, 0, go_pid)     # m_GameObject
    head[60] = 0                                    # m_RaycastTarget = False

    text_sec = struct.pack("<i", 1) + b"A\x00\x00\x00"

    tail = bytearray(base_9379[108:])
    # Original offsets shifted by -108
    struct.pack_into("<iq", tail, 112 - 108, 0, font_pid)   # m_fontAsset
    struct.pack_into("<iq", tail, 124 - 108, 0, mat_pid)    # m_sharedMaterial
    struct.pack_into("<f", tail, 300 - 108, font_size)      # m_fontSize
    struct.pack_into("<f", tail, 304 - 108, font_size)      # m_fontSizeBase
    struct.pack_into("<i", tail, 312 - 108, 0)              # m_enableAutoSizing = 0
    struct.pack_into("<f", tail, 316 - 108, font_size)      # m_fontSizeMin
    struct.pack_into("<f", tail, 320 - 108, font_size)      # m_fontSizeMax
    struct.pack_into("<i", tail, 324 - 108, 0)              # m_fontStyle = Normal
    struct.pack_into("<i", tail, 328 - 108, 2)              # m_HorizontalAlignment = Center
    struct.pack_into("<i", tail, 332 - 108, 512)            # m_VerticalAlignment = Middle
    struct.pack_into("<i", tail, 364 - 108, 0)              # m_enableWordWrapping = 0
    struct.pack_into("<i", tail, 372 - 108, 0)              # m_overflowMode = Overflow
    return bytes(head) + text_sec + bytes(tail)


def _apply_tmp_splash_vfx_to_l1(data_dir: Path, bdir: Path, f1, vfx_mode: str, logo_src: Path | None, speed_pct: int = 100, glow_pct: int = 100) -> bool:
    spec = splash_vfx.VFX_SPECS.get(vfx_mode)
    if not spec:
        return False
    mat15_tpl = splash_vfx._get_cached_res_mat15(data_dir, bdir)
    font_tpl = _get_font_template(data_dir, bdir)
    if mat15_tpl is None or font_tpl is None:
        return False

    go_745 = f1.objects.get(745)
    rt_6699 = f1.objects.get(6699)
    cr_3971 = f1.objects.get(3971)
    tmp_9379 = f1.objects.get(9379)
    rt_411 = f1.objects.get(6685)
    go_3238 = f1.objects.get(3238)
    if not all((go_745, rt_6699, cr_3971, tmp_9379, rt_411)):
        return False

    s1_path = bdir / "sharedassets1.assets"
    if not s1_path.is_file():
        s1_path = data_dir / "sharedassets1.assets"
    if not s1_path.is_file():
        return False

    atlas_sz, gw, gh, pad = 256, 232, 152, 10
    gx, gy = (atlas_sz - gw) // 2, (atlas_sz - gh) // 2
    sdf_im, has_dark_outline = _build_logo_sdf_atlas(logo_src, data_dir, bdir, atlas_sz, gw, gh, pad)
    face_im = splash_vfx.get_vfx_texture(vfx_mode, 256).convert("RGBA")

    mat15_mt, res_exts = mat15_tpl
    font_raw, font_st, font_exts = font_tpl

    e_s1 = UnityPy.load(str(s1_path))
    try:
        f_s1 = list(e_s1.files.values())[0]
        mat_shell = next((o for o in f_s1.objects.values() if o.type.name == "Material"), None)
        tex_shell = next((o for o in f_s1.objects.values() if o.type.name == "Texture2D"), None)
        if mat_shell is None or tex_shell is None:
            return False

        tex_ti, tex_nt = _ensure_type_in_file(f1, f_s1, 28)
        mat_ti, mat_nt = _ensure_type_in_file(f1, f_s1, 21)
        sfid, spid = struct.unpack_from("<iq", font_raw, 16)
        rem_sc = _remap_pptr({"m_FileID": sfid, "m_PathID": spid}, font_exts, "resources.assets", f1)
        font_ti, font_nt = _ensure_mb_serialized_type(f1, font_st, rem_sc["m_FileID"], rem_sc["m_PathID"])

        base_pid = max(f1.objects.keys()) + 1
        sdf_tex_pid = base_pid
        face_tex_pid = base_pid + 1
        mat_pid = base_pid + 2
        font_pid = base_pid + 3
        go_pid = base_pid + 4
        rt_pid = base_pid + 5
        cr_pid = base_pid + 6
        tmp_pid = base_pid + 7

        def _make_tex(pid: int, name: str, img: Image.Image, fmt, wrap: int):
            nt = copy.copy(tex_shell)
            nt.assets_file = f1
            nt.path_id = pid
            nt.type_id = tex_ti
            nt.serialized_type = tex_nt
            f1.objects[pid] = nt
            td = nt.read()
            td.m_Name = name
            if hasattr(td, "m_StreamData") and td.m_StreamData is not None:
                td.m_StreamData.offset = 0
                td.m_StreamData.size = 0
                td.m_StreamData.path = ""
            ts = getattr(td, "m_TextureSettings", None)
            if ts is not None:
                for attr, val in (("m_FilterMode", 1), ("m_Aniso", 1), ("m_WrapU", wrap), ("m_WrapV", wrap), ("m_WrapW", wrap)):
                    if hasattr(ts, attr):
                        setattr(ts, attr, val)
            if hasattr(td, "set_image"):
                td.set_image(img, target_format=fmt, mipmap_count=1)
            else:
                td.m_Width, td.m_Height = img.size
                td.m_TextureFormat = fmt
                if hasattr(td, "m_MipCount"):
                    td.m_MipCount = 1
                td.image = img
            for attr, val in (("m_IsReadable", False), ("m_ColorSpace", 0), ("m_LightmapFormat", 0), ("m_StreamingMipmaps", False), ("m_StreamingMipmapsPriority", 0), ("m_IgnoreMasterTextureLimit", True), ("m_DownscaleFallback", False)):
                if hasattr(td, attr):
                    setattr(td, attr, val)
            td.save()

        slug = vfx_mode.lower().replace(" ", "_")
        _make_tex(sdf_tex_pid, f"ch_logo_sdf_{slug}", sdf_im, TextureFormat.Alpha8, wrap=0)
        _make_tex(face_tex_pid, f"ch_logo_vfx_face_{slug}", face_im, TextureFormat.RGBA32, wrap=0)

        new_mat = copy.copy(mat_shell)
        new_mat.assets_file = f1
        new_mat.path_id = mat_pid
        new_mat.type_id = mat_ti
        new_mat.serialized_type = mat_nt
        f1.objects[mat_pid] = new_mat

        mt = copy.deepcopy(mat15_mt)
        mt["m_Name"] = f"CH_LogoTMPVFX_{slug}"
        mt["m_Shader"] = _remap_pptr(mt["m_Shader"], res_exts, "resources.assets", f1)
        if "m_ValidKeywords" in mt:
            mt["m_ValidKeywords"] = ["UNDERLAY_ON"]
        if "m_InvalidKeywords" in mt:
            mt["m_InvalidKeywords"] = []
        if "m_ShaderKeywords" in mt:
            mt["m_ShaderKeywords"] = "UNDERLAY_ON"

        props = mt["m_SavedProperties"]
        _map_set(
            props["m_TexEnvs"],
            "_MainTex",
            {"m_Texture": {"m_FileID": 0, "m_PathID": sdf_tex_pid}, "m_Scale": {"x": 1.0, "y": 1.0}, "m_Offset": {"x": 0.0, "y": 0.0}},
        )
        sc_x, sc_y = spec["scale"]
        _map_set(
            props["m_TexEnvs"],
            "_FaceTex",
            {"m_Texture": {"m_FileID": 0, "m_PathID": face_tex_pid}, "m_Scale": {"x": float(sc_x) * 1.45, "y": float(sc_y) * 1.45}, "m_Offset": {"x": 0.0, "y": 0.0}},
        )
        for empty_t in ("_OutlineTex", "_BumpMap", "_Cube"):
            if _map_get(props["m_TexEnvs"], empty_t) is not None:
                _map_set(
                    props["m_TexEnvs"],
                    empty_t,
                    {"m_Texture": {"m_FileID": 0, "m_PathID": 0}, "m_Scale": {"x": 1.0, "y": 1.0}, "m_Offset": {"x": 0.0, "y": 0.0}},
                )

        spd_mul = max(0.0, float(speed_pct) / 100.0)
        glw_mul = max(0.0, float(glow_pct) / 100.0)
        sp_x, sp_y = spec["speed"]
        outline_w = 0.18 if has_dark_outline else 0.11
        u_dil = 0.0 if glw_mul <= 0.01 else min(1.0, 0.68 * min(1.35, 0.45 + 0.55 * glw_mul))
        u_sof = 0.0 if glw_mul <= 0.01 else min(1.0, 0.62 * min(1.35, 0.50 + 0.50 * glw_mul))
        for fk, fv in (
            ("_TextureWidth", float(atlas_sz)),
            ("_TextureHeight", float(atlas_sz)),
            ("_GradientScale", float(pad + 1)),
            ("_ScaleRatioA", 0.88),
            ("_ScaleRatioB", 0.72),
            ("_ScaleRatioC", 0.72),
            ("_WeightNormal", 0.0),
            ("_WeightBold", 0.75),
            ("_Sharpness", 0.25),
            ("_ScaleX", 1.0),
            ("_ScaleY", 1.0),
            ("_PerspectiveFilter", 0.875),
            ("_VertexOffsetX", 0.0),
            ("_VertexOffsetY", 0.0),
            ("_FaceUVSpeedX", float(sp_x) * spd_mul),
            ("_FaceUVSpeedY", float(sp_y) * spd_mul),
            ("_FaceDilate", 0.06),
            ("_OutlineWidth", outline_w),
            ("_OutlineSoftness", 0.03),
            ("_GlowPower", 0.0),
            ("_UnderlayOffsetX", 0.0),
            ("_UnderlayOffsetY", 0.0),
            ("_UnderlayDilate", u_dil),
            ("_UnderlaySoftness", u_sof),
        ):
            _map_set(props["m_Floats"], fk, fv)

        gr, gg, gb, ga = spec["glow"]
        ga_f = 0.0 if glw_mul <= 0.01 else min(1.0, (ga / 255.0) * glw_mul)
        _map_set(props["m_Colors"], "_FaceColor", {"r": 1.0, "g": 1.0, "b": 1.0, "a": 1.0})
        _map_set(props["m_Colors"], "_OutlineColor", {"r": 0.0, "g": 0.0, "b": 0.0, "a": 1.0})
        _map_set(props["m_Colors"], "_UnderlayColor", {"r": gr / 255.0, "g": gg / 255.0, "b": gb / 255.0, "a": ga_f})
        new_mat.save_typetree(mt)

        # Create 1-glyph TMP_FontAsset MonoBehaviour in level1
        new_font = copy.copy(tmp_9379)
        new_font.assets_file = f1
        new_font.path_id = font_pid
        new_font.type_id = font_ti
        new_font.serialized_type = font_nt
        f1.objects[font_pid] = new_font
        new_font.set_raw_data(
            _build_single_glyph_font_bytes(
                font_raw, font_exts, f1, mat_pid, sdf_tex_pid, atlas_sz, gx, gy, gw, gh, pad
            )
        )

        # Clone GameObject, RectTransform, CanvasRenderer, and TextMeshProUGUI
        new_go = copy.copy(go_745)
        new_go.assets_file = f1
        new_go.path_id = go_pid
        f1.objects[go_pid] = new_go
        go_tt = copy.deepcopy(go_745.read_typetree())
        go_tt["m_Name"] = "CH_LogoVFX_Text"
        go_tt["m_IsActive"] = True
        go_tt["m_Component"] = [
            {"component": {"m_FileID": 0, "m_PathID": rt_pid}},
            {"component": {"m_FileID": 0, "m_PathID": cr_pid}},
            {"component": {"m_FileID": 0, "m_PathID": tmp_pid}},
        ]
        new_go.save_typetree(go_tt)

        new_rt = copy.copy(rt_6699)
        new_rt.assets_file = f1
        new_rt.path_id = rt_pid
        f1.objects[rt_pid] = new_rt
        rt_tt = copy.deepcopy(rt_6699.read_typetree())
        rt_tt["m_GameObject"] = {"m_FileID": 0, "m_PathID": go_pid}
        rt_tt["m_Father"] = {"m_FileID": 0, "m_PathID": 6685}
        rt_tt["m_Children"] = []
        rt_tt["m_LocalRotation"] = {"x": 0.0, "y": 0.0, "z": 0.0, "w": 1.0}
        rt_tt["m_LocalPosition"] = {"x": 0.0, "y": 0.0, "z": 0.0}
        rt_tt["m_LocalScale"] = {"x": 1.0, "y": 1.0, "z": 1.0}
        rt_tt["m_AnchorMin"] = {"x": 0.5, "y": 0.5}
        rt_tt["m_AnchorMax"] = {"x": 0.5, "y": 0.5}
        rt_tt["m_Pivot"] = {"x": 0.5, "y": 0.5}
        rt_tt["m_AnchoredPosition"] = {"x": 0.0, "y": 46.0}
        rt_tt["m_SizeDelta"] = {"x": 640.0, "y": 420.0}
        new_rt.save_typetree(rt_tt)

        new_cr = copy.copy(cr_3971)
        new_cr.assets_file = f1
        new_cr.path_id = cr_pid
        f1.objects[cr_pid] = new_cr
        cr_tt = copy.deepcopy(cr_3971.read_typetree())
        cr_tt["m_GameObject"] = {"m_FileID": 0, "m_PathID": go_pid}
        new_cr.save_typetree(cr_tt)

        new_tmp = copy.copy(tmp_9379)
        new_tmp.assets_file = f1
        new_tmp.path_id = tmp_pid
        f1.objects[tmp_pid] = new_tmp
        new_tmp.set_raw_data(_build_logo_tmp_bytes(tmp_9379.get_raw_data(), go_pid, font_pid, mat_pid, 358.56))

        # Attach to GO 411 Logos and hide static SpriteRenderer GO 3238
        p_tt = rt_411.read_typetree()
        p_tt.setdefault("m_Children", []).append({"m_FileID": 0, "m_PathID": rt_pid})
        rt_411.save_typetree(p_tt)

        if go_3238 is not None:
            g32 = go_3238.read_typetree()
            g32["m_IsActive"] = False
            go_3238.save_typetree(g32)

        return True
    finally:
        _close_env(e_s1)


def apply_logo_vfx_to_l1(
    data_dir: Path,
    bdir: Path,
    f1,
    vfx_mode: str,
    accent_hex: str = "#e11d48",
    logo_src: Path | None = None,
    speed_pct: int = 100,
    glow_pct: int = 100,
) -> bool:
    vfx_mode = resolve_mode(vfx_mode)
    spec = LOGO_VFX_SPECS.get(vfx_mode)
    if not spec:
        return False

    if spec["kind"] == "tmp_vfx":
        return _apply_tmp_splash_vfx_to_l1(data_dir, bdir, f1, vfx_mode, logo_src, speed_pct, glow_pct)

    sr = _find_logo_sprite_renderer(f1)
    if sr is None:
        return False
    cache = _get_cached_logo_mats(data_dir, bdir)
    if not cache:
        return False
    base_mt = cache["mats"].get(str(spec["src_pid"]))
    if base_mt is None:
        return False

    s1_path = bdir / "sharedassets1.assets"
    if not s1_path.is_file():
        s1_path = data_dir / "sharedassets1.assets"
    if not s1_path.is_file():
        return False

    e_s1 = UnityPy.load(str(s1_path))
    try:
        f_s1 = list(e_s1.files.values())[0]
        mat_shell = next((o for o in f_s1.objects.values() if o.type.name == "Material"), None)
        if mat_shell is None:
            return False

        mat_ti, mat_nt = _ensure_type_in_file(f1, f_s1, 21)
        mat_pid = max(f1.objects.keys()) + 1
        new_mat = copy.copy(mat_shell)
        new_mat.assets_file = f1
        new_mat.path_id = mat_pid
        new_mat.type_id = mat_ti
        new_mat.serialized_type = mat_nt
        f1.objects[mat_pid] = new_mat

        mt = copy.deepcopy(base_mt)
        slug = vfx_mode.lower().replace(" ", "_")
        mt["m_Name"] = f"CH_LogoVFX_{slug}"
        mt["m_Shader"] = _remap_pptr(mt["m_Shader"], cache["ext_names"], "resources.assets", f1)
        if "m_ValidKeywords" in mt:
            mt["m_ValidKeywords"] = []
        if "m_InvalidKeywords" in mt:
            mt["m_InvalidKeywords"] = []
        if "m_ShaderKeywords" in mt:
            mt["m_ShaderKeywords"] = ""

        props = mt["m_SavedProperties"]
        _clear_tex_envs(props.get("m_TexEnvs"))
        white = {"r": 1.0, "g": 1.0, "b": 1.0, "a": 1.0}
        _map_set(props["m_Colors"], "_Color", white)
        _map_set(props["m_Colors"], "_RendererColor", white)
        _map_set(props["m_Colors"], "_Flip", white)

        rgb = _hex_to_rgb(accent_hex) if spec["color"] is None else spec["color"]
        col_f = {"r": rgb[0] / 255.0, "g": rgb[1] / 255.0, "b": rgb[2] / 255.0, "a": 1.0}

        _map_set(props["m_Colors"], "_ShimmerColor", col_f)
        _map_set(props["m_Floats"], "_ShimmerAngle", float(spec["angle"]))
        _map_set(props["m_Floats"], "_ShimmerIntensity", min(1.5, float(spec["intensity"]) * max(0.0, float(glow_pct) / 100.0)))
        _map_set(props["m_Floats"], "_ShimmerPeriod", float(spec["period"]))
        _map_set(props["m_Floats"], "_ShimmerSpeed", float(spec["speed"]) * max(0.0, float(speed_pct) / 100.0))
        _map_set(props["m_Floats"], "_ShimmerWidth", float(spec["width"]))
        _map_set(props["m_Floats"], "_EnableExternalAlpha", 0.0)
        _map_set(props["m_Floats"], "_UseUIAlphaClip", 0.0)

        new_mat.save_typetree(mt)

        sr_tt = sr.read_typetree()
        sr_tt["m_Materials"] = [{"m_FileID": 0, "m_PathID": mat_pid}]
        sr.save_typetree(sr_tt)
        return True
    finally:
        _close_env(e_s1)


def _get_preview_fill_and_outline(logo_img: Image.Image) -> tuple[Image.Image, Image.Image]:
    key = (id(logo_img), logo_img.size)
    cached = _PREVIEW_MASK_CACHE.get(key)
    if cached is not None:
        return cached
    rgba = logo_img if logo_img.mode == "RGBA" else logo_img.convert("RGBA")
    arr = np.asarray(rgba, dtype=np.uint8)
    a = arr[:, :, 3]
    lum = (0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2])
    opaque = a > 100
    bright = opaque & (lum > 70.0)
    if int(bright.sum()) >= int(0.18 * max(1, int(opaque.sum()))):
        fill_u8 = np.where(bright, a, 0).astype(np.uint8)
    else:
        fill_u8 = a
    fill_m = Image.fromarray(fill_u8, mode="L")
    glow_m = fill_m.filter(ImageFilter.GaussianBlur(3))
    if len(_PREVIEW_MASK_CACHE) > 24:
        _PREVIEW_MASK_CACHE.clear()
    _PREVIEW_MASK_CACHE[key] = (fill_m, glow_m)
    return fill_m, glow_m


def apply_logo_vfx_pil(
    logo_img: Image.Image,
    vfx_mode: str,
    t_sec: float,
    accent_hex: str = "#e11d48",
    speed_pct: int = 100,
    glow_pct: int = 100,
) -> Image.Image:
    vfx_mode = resolve_mode(vfx_mode)
    spec = LOGO_VFX_SPECS.get(vfx_mode)
    if not spec:
        return logo_img
    rgba = logo_img if logo_img.mode == "RGBA" else logo_img.convert("RGBA")
    w, h = rgba.size
    alpha = rgba.getchannel("A")
    rgb = rgba.convert("RGB")
    spd_mul = max(0.0, float(speed_pct) / 100.0)
    glw_mul = max(0.0, float(glow_pct) / 100.0)

    if spec["kind"] == "tmp_vfx":
        sp = splash_vfx.VFX_SPECS[vfx_mode]
        tile2x = splash_vfx._get_tiled_2x(vfx_mode)
        tw = max(1, tile2x.width // 2)
        th = max(1, tile2x.height // 2)
        sx, sy = sp["speed"]
        ox = int((t_sec * sx * spd_mul * tw * 0.42) % tw)
        oy = int((t_sec * sy * spd_mul * th * 0.42) % th)
        crop = tile2x.crop((ox, oy, ox + tw, oy + th)).resize((w, h), Image.Resampling.BILINEAR)
        fill_m, glow_m = _get_preview_fill_and_outline(rgba)

        dark_base = Image.new("RGB", (w, h), (10, 10, 14))
        lit = Image.composite(crop, dark_base, fill_m)
        fg = lit.convert("RGBA")
        fg.putalpha(alpha)
        if glw_mul <= 0.01:
            return fg
        gr, gg, gb, ga = sp["glow"]
        glow_col = Image.new("RGBA", (w, h), (gr, gg, gb, 0))
        glow_a = glow_m.point(lambda v, f=(ga / 255.0) * 0.75 * glw_mul: min(255, int(v * f)))
        glow_col.putalpha(glow_a)
        return Image.alpha_composite(glow_col, fg)

    # Shimmer sweep preview
    col = _hex_to_rgb(accent_hex) if spec["color"] is None else spec["color"]
    period = max(1.0, float(spec["period"]))
    phase = ((t_sec * abs(float(spec["speed"])) * spd_mul * 0.42) % period) / period
    pos = phase * 2.4 - 0.7
    half_w = max(0.06, float(spec["width"]) * 0.85)
    inten = min(1.35, float(spec["intensity"]) * glw_mul)
    vals = bytearray(64)
    for i in range(64):
        u = i / 63.0
        d = abs(u - pos) / half_w
        if d < 1.0:
            v = (1.0 - d * d) ** 1.5
            vals[i] = min(255, int(v * inten * 230))
    diag = int(math.hypot(w, h)) + 4
    stripe = Image.frombytes("L", (64, 1), bytes(vals)).resize((diag, diag), Image.Resampling.BILINEAR)
    rot = stripe.rotate(-float(spec["angle"]), resample=Image.Resampling.BILINEAR)
    cx, cy = rot.width // 2, rot.height // 2
    mask = rot.crop((cx - w // 2, cy - h // 2, cx - w // 2 + w, cy - h // 2 + h))
    mask = ImageChops.multiply(mask, alpha)
    sheen = Image.new("RGB", (w, h), col)
    lit = Image.composite(sheen, rgb, mask)
    out = lit.convert("RGBA")
    out.putalpha(alpha)
    return out
