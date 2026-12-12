import json
import copy
import colorsys
import inspect
import math
import random
import struct
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter
import UnityPy
from UnityPy.enums import TextureFormat

SPLASH_VFX_MODES = (
    "None",
    "RGB",
    "Fire",
    "Lightning",
    "Toxic Gas",
    "Frost",
    "Synthwave",
)

VFX_SLUGS = {
    "RGB": ("ch_vfx_rgb", 910100),
    "Fire": ("ch_vfx_fire", 910102),
    "Lightning": ("ch_vfx_lightning", 910104),
    "Toxic Gas": ("ch_vfx_toxic", 910106),
    "Frost": ("ch_vfx_frost", 910108),
    "Synthwave": ("ch_vfx_synthwave", 910110),
}

VFX_SPECS = {
    "RGB": {
        "speed": (-0.48, 0.06),
        "scale": (0.85, 0.85),
        "glow": (180, 90, 255, 215),
        "flicker": False,
    },
    "Fire": {
        "speed": (0.10, -0.88),
        "scale": (1.15, 0.95),
        "glow": (255, 92, 18, 235),
        "flicker": False,
    },
    "Lightning": {
        "speed": (1.45, -0.92),
        "scale": (1.35, 1.15),
        "glow": (70, 210, 255, 240),
        "flicker": True,
    },
    "Toxic Gas": {
        "speed": (0.24, -0.46),
        "scale": (1.05, 1.05),
        "glow": (74, 255, 42, 225),
        "flicker": False,
    },
    "Frost": {
        "speed": (0.28, 0.16),
        "scale": (1.10, 1.10),
        "glow": (95, 215, 255, 220),
        "flicker": False,
    },
    "Synthwave": {
        "speed": (-0.52, -0.24),
        "scale": (1.00, 1.00),
        "glow": (255, 42, 165, 230),
        "flicker": False,
    },
}

_TEX_CACHE: dict[str, Image.Image] = {}
_TILE2X_CACHE: dict[str, Image.Image] = {}
_GLYPH_CACHE: dict[tuple, tuple] = {}
_VFX_CTX: dict = {"speed_pct": 100, "glow_pct": 100}


def vfx_material_name(mode: str) -> str:
    return VFX_SLUGS[mode][0]


def _lerp_palette(t: float, stops: list[tuple[float, tuple[int, int, int]]]) -> tuple[int, int, int]:
    t = max(0.0, min(1.0, t))
    for i in range(len(stops) - 1):
        p0, c0 = stops[i]
        p1, c1 = stops[i + 1]
        if p0 <= t <= p1:
            u = (t - p0) / max(1e-6, p1 - p0)
            return (
                int(c0[0] + (c1[0] - c0[0]) * u),
                int(c0[1] + (c1[1] - c0[1]) * u),
                int(c0[2] + (c1[2] - c0[2]) * u),
            )
    return stops[-1][1]


def _make_plasma_tile(size: int, stops, freq_x: int, freq_y: int, contrast: float = 1.0) -> Image.Image:
    im = Image.new("RGB", (size, size))
    px = im.load()
    tau = math.tau
    inv = 1.0 / size
    for y in range(size):
        vy = y * inv * tau
        sy1 = math.sin(vy * freq_y)
        cy2 = math.cos(vy * (freq_y * 2) + 0.7)
        for x in range(size):
            vx = x * inv * tau
            v = (
                0.34 * math.sin(vx * freq_x + sy1 * 1.4)
                + 0.28 * math.cos(vy * freq_y - math.sin(vx * freq_x) * 1.2)
                + 0.22 * math.sin((vx * freq_x + vy * freq_y) * 2.0 + cy2)
                + 0.16 * math.cos((vx * 3 - vy * 2) + 1.1)
            )
            t = max(0.0, min(1.0, 0.5 + 0.5 * v * contrast))
            px[x, y] = _lerp_palette(t, stops)
    return im


def get_vfx_texture(mode: str, size: int = 256) -> Image.Image:
    if mode == "RGB":
        ck = f"RGB_seamless_{size}"
        if ck in _TEX_CACHE: return _TEX_CACHE[ck]
        buf, idx, inv, tau = bytearray(size * size * 3), 0, 1.0 / float(size), 2.0 * math.pi
        for y in range(size):
            v = y * inv
            wob = 0.04 * math.sin(tau * v)
            for x in range(size):
                h = x * inv + v + wob
                h -= math.floor(h)
                r, g, b = colorsys.hsv_to_rgb(h, 0.96, 1.0)
                buf[idx], buf[idx + 1], buf[idx + 2] = int(r * 255.0), int(g * 255.0), int(b * 255.0)
                idx += 3
        img = Image.frombytes("RGB", (size, size), bytes(buf))
        _TEX_CACHE[ck] = img
        return img
    key = f"{mode}_{size}"
    if key in _TEX_CACHE:
        return _TEX_CACHE[key]

    if mode == "RGB":
        im = Image.new("RGB", (size, size))
        px = im.load()
        for y in range(size):
            vy = y / size
            for x in range(size):
                hue = (x / size + vy * 0.28) % 1.0
                r, g, b = colorsys.hsv_to_rgb(hue, 0.92, 1.0)
                px[x, y] = (int(r * 255), int(g * 255), int(b * 255))
    elif mode == "Fire":
        stops = [
            (0.00, (140, 12, 6)),
            (0.32, (235, 48, 8)),
            (0.62, (255, 138, 12)),
            (0.84, (255, 224, 64)),
            (1.00, (255, 255, 232)),
        ]
        im = _make_plasma_tile(size, stops, freq_x=2, freq_y=1, contrast=1.18)
    elif mode == "Toxic Gas":
        stops = [
            (0.00, (10, 48, 16)),
            (0.35, (28, 135, 32)),
            (0.66, (102, 235, 42)),
            (0.88, (206, 255, 68)),
            (1.00, (242, 255, 190)),
        ]
        im = _make_plasma_tile(size, stops, freq_x=2, freq_y=2, contrast=1.15)
    elif mode == "Frost":
        stops = [
            (0.00, (26, 78, 175)),
            (0.38, (56, 165, 245)),
            (0.72, (152, 232, 255)),
            (1.00, (245, 252, 255)),
        ]
        im = _make_plasma_tile(size, stops, freq_x=3, freq_y=2, contrast=1.2)
    elif mode == "Synthwave":
        stops = [
            (0.00, (98, 22, 210)),
            (0.35, (255, 36, 156)),
            (0.68, (64, 225, 255)),
            (1.00, (255, 195, 245)),
        ]
        im = _make_plasma_tile(size, stops, freq_x=2, freq_y=1, contrast=1.12)
    elif mode == "Lightning":
        stops = [
            (0.00, (18, 42, 118)),
            (0.55, (32, 110, 225)),
            (1.00, (90, 200, 255)),
        ]
        base = _make_plasma_tile(size, stops, freq_x=2, freq_y=2, contrast=1.1).convert("RGBA")
        bolts = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        d = ImageDraw.Draw(bolts)
        rng = random.Random(1337)
        for _ in range(11):
            x = rng.uniform(0, size)
            y = rng.uniform(0, size)
            pts = [(x, y)]
            for _ in range(14):
                x += rng.uniform(10, 26)
                y += rng.uniform(-22, 22)
                pts.append((x, y))
            for ox in (-size, 0, size):
                for oy in (-size, 0, size):
                    sh = [(px_ + ox, py_ + oy) for px_, py_ in pts]
                    d.line(sh, fill=(85, 220, 255, 200), width=5)
                    d.line(sh, fill=(242, 252, 255, 255), width=2)
        glow = bolts.filter(ImageFilter.GaussianBlur(3))
        im = Image.alpha_composite(Image.alpha_composite(base, glow), bolts).convert("RGB")
    else:
        im = Image.new("RGB", (size, size), (255, 255, 255))

    _TEX_CACHE[key] = im
    return im


def _get_tiled_2x(mode: str) -> Image.Image:
    if mode not in _TILE2X_CACHE:
        t = get_vfx_texture(mode, 128)
        big = Image.new("RGB", (256, 256))
        for ox in (0, 128):
            for oy in (0, 128):
                big.paste(t, (ox, oy))
        _TILE2X_CACHE[mode] = big
    return _TILE2X_CACHE[mode]


def stamp_vfx_text(
    base_rgb: Image.Image,
    cx: int,
    cy: int,
    font,
    text: str,
    vfx_mode: str,
    elapsed_s: float,
    speed_pct: int = 100,
    glow_pct: int = 100,
) -> None:
    spec = VFX_SPECS.get(vfx_mode)
    if not spec or not text:
        return

    spd_mul = max(0.0, float(speed_pct) / 100.0)
    glw_mul = max(0.0, float(glow_pct) / 100.0)
    gkey = (text, getattr(font, "size", 10), vfx_mode, int(glow_pct))
    cached = _GLYPH_CACHE.get(gkey)
    if cached is None:
        if len(_GLYPH_CACHE) > 32:
            _GLYPH_CACHE.clear()
        pad = 8
        tmp = ImageDraw.Draw(Image.new("L", (4, 4), 0))
        tb = tmp.textbbox((0, 0), text, font=font)
        tw = max(1, tb[2] - tb[0])
        th = max(1, tb[3] - tb[1])
        bw, bh = tw + pad * 2, th + pad * 2

        mask = Image.new("L", (bw, bh), 0)
        ImageDraw.Draw(mask).text((pad - tb[0], pad - tb[1]), text, font=font, fill=255)

        if glw_mul <= 0.01:
            glow_rgba = None
        else:
            gr, gg, gb, ga = spec["glow"]
            rad = max(1, min(6, int(round(3.0 * (0.55 + 0.45 * glw_mul)))))
            scale_a = (ga / 170.0) * glw_mul
            ga_mask = mask.filter(ImageFilter.GaussianBlur(rad)).point(
                lambda v, f=scale_a: min(255, int(v * f))
            )
            glow_rgba = Image.merge(
                "RGBA",
                (
                    Image.new("L", (bw, bh), gr),
                    Image.new("L", (bw, bh), gg),
                    Image.new("L", (bw, bh), gb),
                    ga_mask,
                ),
            )
        cached = (bw, bh, mask, glow_rgba)
        _GLYPH_CACHE[gkey] = cached

    bw, bh, mask, glow_rgba = cached
    tile = _get_tiled_2x(vfx_mode)
    sx_spd, sy_spd = spec["speed"]
    if spec.get("flicker"):
        step = int(elapsed_s * 16.0 * spd_mul)
        ox = (step * 47) % 128
        oy = (step * 31) % 128
    else:
        ox = int((elapsed_s * sx_spd * spd_mul * 96.0) % 128)
        oy = int((elapsed_s * sy_spd * spd_mul * 96.0) % 128)

    if bw <= 128 and bh <= 128:
        tex_crop = tile.crop((ox, oy, ox + bw, oy + bh))
    else:
        tex_crop = Image.new("RGB", (bw, bh))
        for x in range(0, bw, 128):
            w_seg = min(128, bw - x)
            for y in range(0, bh, 128):
                h_seg = min(128, bh - y)
                tex_crop.paste(tile.crop((ox, oy, ox + w_seg, oy + h_seg)), (x, y))

    x0 = cx - bw // 2
    y0 = cy - bh // 2
    if glow_rgba is not None:
        base_rgb.paste(glow_rgba, (x0, y0), glow_rgba)
    base_rgb.paste(tex_crop, (x0, y0), mask)


# ---------------------------------------------------------------------------
# UnityPy Helpers for VFX Materials & ResourceManager Registration
# ---------------------------------------------------------------------------
def _close_unity_env(env) -> None:
    if env is None:
        return
    for f in list(getattr(env, "files", {}).values()):
        for attr in ("reader", "stream"):
            obj = getattr(f, attr, None)
            for h in (obj, getattr(obj, "stream", None)):
                if hasattr(h, "close"):
                    try:
                        h.close()
                    except Exception:
                        pass


def _map_get(container, key):
    if isinstance(container, dict):
        return container.get(key)
    for item in container:
        if isinstance(item, dict) and item.get("first") == key:
            return item.get("second")
        if isinstance(item, (list, tuple)) and len(item) == 2 and item[0] == key:
            return item[1]
    return None


def _map_set(container, key, value) -> None:
    if isinstance(container, dict):
        container[key] = value
        return
    for i, item in enumerate(container):
        if isinstance(item, dict) and item.get("first") == key:
            item["second"] = value
            return
        if isinstance(item, (list, tuple)) and len(item) == 2 and item[0] == key:
            container[i] = [key, value] if isinstance(item, list) else (key, value)
            return
    if container and isinstance(container[0], dict):
        container.append({"first": key, "second": value})
    else:
        container.append((key, value))


def _remap_pptr(pptr: dict, src_file, src_fname: str, dst_file) -> dict:
    if not isinstance(pptr, dict):
        return {"m_FileID": 0, "m_PathID": 0}
    fid = int(pptr.get("m_FileID", 0))
    pid = int(pptr.get("m_PathID", 0))
    if pid == 0:
        return {"m_FileID": 0, "m_PathID": 0}
    target_name = src_fname if fid == 0 else Path(src_file.externals[fid - 1].path).name
    tl = target_name.lower()
    for idx, ext in enumerate(dst_file.externals):
        if Path(ext.path).name.lower() == tl:
            return {"m_FileID": idx + 1, "m_PathID": pid}
    return {"m_FileID": fid, "m_PathID": pid}


def _find_splash_mb_in_l1(f1):
    mb = f1.objects.get(9379)
    if mb is not None and mb.type.name == "MonoBehaviour":
        raw = mb.get_raw_data()
        if len(raw) >= 256:
            gpid = struct.unpack_from("<q", raw, 4)[0]
            go = f1.objects.get(gpid)
            if go is not None and getattr(go.read(), "m_Name", "") == "Tag":
                return mb
    for o in f1.objects.values():
        if o.type.name == "GameObject" and getattr(o.read(), "m_Name", "") == "Tag":
            for c in o.read_typetree().get("m_Component", []):
                cp = c["component"]["m_PathID"] if isinstance(c, dict) and "component" in c else c["m_PathID"]
                co = f1.objects.get(cp)
                if co is not None and co.type.name == "MonoBehaviour" and len(co.get_raw_data()) >= 256:
                    return co
    return None


def _ensure_type_in_file(dst_file, src_file, class_id: int):
    for i, t in enumerate(dst_file.types):
        if t.class_id == class_id:
            return i, t
    st = next((t for t in src_file.types if t.class_id == class_id), None)
    if st is None:
        raise RuntimeError(f"Missing Unity type {class_id}")
    nt = copy.deepcopy(st)
    dst_file.types.append(nt)
    return len(dst_file.types) - 1, nt


def _find_full_tmp_mat(f_res):
    mat_src = f_res.objects.get(15)
    if mat_src is not None and mat_src.type.name == "Material":
        return mat_src
    return next(
        (
            o for o in f_res.objects.values()
            if o.type.name == "Material"
            and _map_get(o.read_typetree().get("m_SavedProperties", {}).get("m_TexEnvs", []), "_FaceTex") is not None
        ),
        None,
    )


def _create_vfx_tex_and_mat(
    dst_file,
    f_res,
    mat_src,
    tex_src,
    orig_mt: dict,
    remapped_main: dict,
    vfx_mode: str,
    tex_pid: int,
    mat_pid: int,
    mat_name: str,
) -> None:
    spec = VFX_SPECS[vfx_mode]

    # 1. Embed seamless 256x256 repeating VFX Texture2D
    tex_ti, tex_nt = _ensure_type_in_file(dst_file, f_res, 28)
    new_tex = copy.copy(tex_src)
    new_tex.assets_file = dst_file
    new_tex.path_id = tex_pid
    new_tex.type_id = tex_ti
    new_tex.serialized_type = tex_nt
    dst_file.objects[tex_pid] = new_tex

    vfx_img = get_vfx_texture(vfx_mode, 256).convert("RGBA")
    td = new_tex.read()
    td.m_Name = f"{mat_name}_tex"
    if hasattr(td, "m_StreamData") and td.m_StreamData is not None:
        td.m_StreamData.offset = 0
        td.m_StreamData.size = 0
        td.m_StreamData.path = ""
    ts = getattr(td, "m_TextureSettings", None)
    if ts is not None:
        for attr, val in (("m_FilterMode", 1), ("m_WrapU", 0), ("m_WrapV", 0), ("m_WrapW", 0)):
            if hasattr(ts, attr):
                setattr(ts, attr, val)
    if hasattr(td, "set_image"):
        sig = inspect.signature(td.set_image)
        kw = {}
        if "target_format" in sig.parameters:
            kw["target_format"] = TextureFormat.RGBA32
        if "mipmap_count" in sig.parameters:
            kw["mipmap_count"] = 1
        td.set_image(vfx_img, **kw)
    else:
        td.m_Width, td.m_Height = vfx_img.size
        td.m_TextureFormat = TextureFormat.RGBA32
        if hasattr(td, "m_MipCount"):
            td.m_MipCount = 1
        td.image = vfx_img
    td.save()

    # 2. Clone full TextMeshPro/Distance Field Material
    mat_ti, mat_nt = _ensure_type_in_file(dst_file, f_res, 21)
    new_mat = copy.copy(mat_src)
    new_mat.assets_file = dst_file
    new_mat.path_id = mat_pid
    new_mat.type_id = mat_ti
    new_mat.serialized_type = mat_nt
    dst_file.objects[mat_pid] = new_mat

    mt = mat_src.read_typetree()
    mt["m_Name"] = mat_name
    if dst_file is not f_res:
        mt["m_Shader"] = _remap_pptr(mt["m_Shader"], f_res, "resources.assets", dst_file)
    if "m_ValidKeywords" in mt:
        mt["m_ValidKeywords"] = ["UNDERLAY_ON"]
    if "m_InvalidKeywords" in mt:
        mt["m_InvalidKeywords"] = []
    if "m_ShaderKeywords" in mt:
        mt["m_ShaderKeywords"] = "UNDERLAY_ON"

    props = mt["m_SavedProperties"]
    orig_props = orig_mt["m_SavedProperties"]

    _map_set(
        props["m_TexEnvs"],
        "_MainTex",
        {"m_Texture": remapped_main, "m_Scale": {"x": 1.0, "y": 1.0}, "m_Offset": {"x": 0.0, "y": 0.0}},
    )
    sc_x, sc_y = spec["scale"]
    _map_set(
        props["m_TexEnvs"],
        "_FaceTex",
        {
            "m_Texture": {"m_FileID": 0, "m_PathID": tex_pid},
            "m_Scale": {"x": float(sc_x), "y": float(sc_y)},
            "m_Offset": {"x": 0.0, "y": 0.0},
        },
    )
    for empty_t in ("_OutlineTex", "_BumpMap", "_Cube"):
        if _map_get(props["m_TexEnvs"], empty_t) is not None:
            _map_set(
                props["m_TexEnvs"],
                empty_t,
                {"m_Texture": {"m_FileID": 0, "m_PathID": 0}, "m_Scale": {"x": 1.0, "y": 1.0}, "m_Offset": {"x": 0.0, "y": 0.0}},
            )

    for metric in (
        "_GradientScale", "_TextureWidth", "_TextureHeight",
        "_ScaleRatioA", "_ScaleRatioB", "_ScaleRatioC",
        "_WeightNormal", "_WeightBold", "_Sharpness",
        "_ScaleX", "_ScaleY", "_PerspectiveFilter",
        "_VertexOffsetX", "_VertexOffsetY",
    ):
        mv = _map_get(orig_props["m_Floats"], metric)
        if mv is not None:
            _map_set(props["m_Floats"], metric, float(mv))

    spd_mul = max(0.0, float(_VFX_CTX.get("speed_pct", 100)) / 100.0)
    glw_mul = max(0.0, float(_VFX_CTX.get("glow_pct", 100)) / 100.0)
    sp_x, sp_y = spec["speed"]
    u_dil = 0.0 if glw_mul <= 0.01 else min(1.0, 0.72 * min(1.35, 0.45 + 0.55 * glw_mul))
    u_sof = 0.0 if glw_mul <= 0.01 else min(1.0, 0.65 * min(1.35, 0.50 + 0.50 * glw_mul))
    for fk, fv in (
        ("_FaceUVSpeedX", float(sp_x) * spd_mul),
        ("_FaceUVSpeedY", float(sp_y) * spd_mul),
        ("_FaceDilate", 0.08),
        ("_OutlineWidth", 0.0),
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
    _map_set(
        props["m_Colors"],
        "_UnderlayColor",
        {"r": gr / 255.0, "g": gg / 255.0, "b": gb / 255.0, "a": ga_f},
    )
    new_mat.save_typetree(mt)


_S0_MAT_CACHE: dict[tuple, tuple] = {}
_RES_TPL_CACHE: dict[str, tuple] = {}


def _get_cached_res_mat15(data_dir: Path, bdir: Path):
    res_path = bdir / "resources.assets"
    if not res_path.is_file():
        res_path = data_dir / "resources.assets"
    if not res_path.is_file():
        return None
    key = str(res_path.resolve())
    if key in _RES_TPL_CACHE:
        return _RES_TPL_CACHE[key]

    meta_file = bdir / "_vfx_mat15_cache.json"
    if meta_file.is_file():
        try:
            d = json.loads(meta_file.read_text(encoding="utf-8"))
            res = (d["mt"], d["ext_names"])
            _RES_TPL_CACHE[key] = res
            return res
        except Exception:
            pass

    env = UnityPy.load(str(res_path))
    try:
        f_res = list(env.files.values())[0]
        mat_src = _find_full_tmp_mat(f_res)
        if mat_src is None:
            return None
        mt = mat_src.read_typetree()
        ext_names = [Path(x.path).name for x in f_res.externals]
        res = (mt, ext_names)
        _RES_TPL_CACHE[key] = res
        try:
            meta_file.write_text(json.dumps({"mt": mt, "ext_names": ext_names}), encoding="utf-8")
        except Exception:
            pass
        return res
    finally:
        _close_unity_env(env)


def _get_cached_s0_mat(data_dir: Path, bdir: Path, fname: str, pid: int):
    s0_path = bdir / fname
    if not s0_path.is_file():
        s0_path = data_dir / fname
    if not s0_path.is_file():
        return None
    key = (str(s0_path.resolve()), pid)
    if key in _S0_MAT_CACHE:
        return _S0_MAT_CACHE[key]

    meta_file = bdir / f"_vfx_meta_{fname}_{pid}.json"
    if meta_file.is_file():
        try:
            d = json.loads(meta_file.read_text(encoding="utf-8"))
            res = (d["mt"], d["main_t"], d["ext_names"])
            _S0_MAT_CACHE[key] = res
            return res
        except Exception:
            pass

    env = UnityPy.load(str(s0_path))
    try:
        f_s0 = list(env.files.values())[0]
        obj = f_s0.objects.get(pid)
        if obj is None or obj.type.name != "Material":
            obj = next(
                (o for o in f_s0.objects.values() if o.type.name == "Material" and getattr(o.read(), "m_Name", "") == "Lato-Regular SDF Material"),
                None,
            )
        if obj is None:
            return None
        mt = obj.read_typetree()
        main_t = _map_get(mt["m_SavedProperties"]["m_TexEnvs"], "_MainTex")["m_Texture"]
        ext_names = [Path(x.path).name for x in f_s0.externals]
        res = (mt, main_t, ext_names)
        _S0_MAT_CACHE[key] = res
        try:
            meta_file.write_text(
                json.dumps({"mt": mt, "main_t": main_t, "ext_names": ext_names}),
                encoding="utf-8",
            )
        except Exception:
            pass
        return res
    finally:
        _close_unity_env(env)


def _remap_cached_pptr(pptr: dict, ext_names: list[str], src_fname: str, dst_file) -> dict:
    fid = int(pptr.get("m_FileID", 0))
    pid = int(pptr.get("m_PathID", 0))
    if pid == 0:
        return {"m_FileID": 0, "m_PathID": 0}
    target_name = src_fname if fid == 0 else ext_names[fid - 1]
    tl = target_name.lower()
    for idx, ext in enumerate(dst_file.externals):
        if Path(ext.path).name.lower() == tl:
            return {"m_FileID": idx + 1, "m_PathID": pid}
    return {"m_FileID": fid, "m_PathID": pid}


def apply_splash_vfx_to_l1(
    data_dir: Path,
    bdir: Path,
    f1,
    vfx_mode: str,
    speed_pct: int = 100,
    glow_pct: int = 100,
) -> bool:
    prev = dict(_VFX_CTX)
    _VFX_CTX.update({"speed_pct": int(speed_pct), "glow_pct": int(glow_pct)})
    try:
        return _apply_splash_vfx_to_l1_impl(data_dir, bdir, f1, vfx_mode)
    finally:
        _VFX_CTX.update(prev)


def _apply_splash_vfx_to_l1_impl(data_dir: Path, bdir: Path, f1, vfx_mode: str) -> bool:
    if vfx_mode not in VFX_SPECS:
        return False
    mb = _find_splash_mb_in_l1(f1)
    if mb is None:
        return False

    raw = mb.get_raw_data()
    mat_off = 124
    orig_fid, orig_pid = struct.unpack_from("<iq", raw, mat_off)
    if orig_fid <= 0 or orig_fid > len(f1.externals):
        return False
    orig_mat_fname = Path(f1.externals[orig_fid - 1].path).name

    mat15_tpl = _get_cached_res_mat15(data_dir, bdir)
    s0_tpl = _get_cached_s0_mat(data_dir, bdir, orig_mat_fname, orig_pid)
    if mat15_tpl is None or s0_tpl is None:
        return False

    s1_path = bdir / "sharedassets1.assets"
    if not s1_path.is_file():
        s1_path = data_dir / "sharedassets1.assets"
    if not s1_path.is_file():
        return False

    mat15_mt, res_exts = mat15_tpl
    orig_mt, orig_main_tex, s0_exts = s0_tpl
    remapped_main = _remap_cached_pptr(orig_main_tex, s0_exts, orig_mat_fname, f1)

    e_s1 = UnityPy.load(str(s1_path))
    try:
        f_s1 = list(e_s1.files.values())[0]
        mat_shell = next((o for o in f_s1.objects.values() if o.type.name == "Material"), None)
        tex_shell = next((o for o in f_s1.objects.values() if o.type.name == "Texture2D"), None)
        if mat_shell is None or tex_shell is None:
            return False

        tex_pid = max(f1.objects.keys()) + 1
        mat_pid = tex_pid + 1
        spec = VFX_SPECS[vfx_mode]
        mat_name = vfx_material_name(vfx_mode)

        tex_ti, tex_nt = _ensure_type_in_file(f1, f_s1, 28)
        new_tex = copy.copy(tex_shell)
        new_tex.assets_file = f1
        new_tex.path_id = tex_pid
        new_tex.type_id = tex_ti
        new_tex.serialized_type = tex_nt
        f1.objects[tex_pid] = new_tex

        vfx_img = get_vfx_texture(vfx_mode, 256).convert("RGBA")
        td = new_tex.read()
        td.m_Name = f"{mat_name}_tex"
        if hasattr(td, "m_StreamData") and td.m_StreamData is not None:
            td.m_StreamData.offset = 0
            td.m_StreamData.size = 0
            td.m_StreamData.path = ""
        ts = getattr(td, "m_TextureSettings", None)
        if ts is not None:
            for attr, val in (("m_FilterMode", 1), ("m_WrapU", 0), ("m_WrapV", 0), ("m_WrapW", 0)):
                if hasattr(ts, attr):
                    setattr(ts, attr, val)
        if hasattr(td, "set_image"):
            td.set_image(vfx_img, target_format=TextureFormat.RGBA32, mipmap_count=1)
        else:
            td.m_Width, td.m_Height = vfx_img.size
            td.m_TextureFormat = TextureFormat.RGBA32
            if hasattr(td, "m_MipCount"):
                td.m_MipCount = 1
            td.image = vfx_img
        td.save()

        mat_ti, mat_nt = _ensure_type_in_file(f1, f_s1, 21)
        new_mat = copy.copy(mat_shell)
        new_mat.assets_file = f1
        new_mat.path_id = mat_pid
        new_mat.type_id = mat_ti
        new_mat.serialized_type = mat_nt
        f1.objects[mat_pid] = new_mat

        mt = copy.deepcopy(mat15_mt)
        mt["m_Name"] = mat_name
        mt["m_Shader"] = _remap_cached_pptr(mt["m_Shader"], res_exts, "resources.assets", f1)
        if "m_ValidKeywords" in mt:
            mt["m_ValidKeywords"] = ["UNDERLAY_ON"]
        if "m_InvalidKeywords" in mt:
            mt["m_InvalidKeywords"] = []
        if "m_ShaderKeywords" in mt:
            mt["m_ShaderKeywords"] = "UNDERLAY_ON"

        props = mt["m_SavedProperties"]
        orig_props = orig_mt["m_SavedProperties"]
        _map_set(
            props["m_TexEnvs"],
            "_MainTex",
            {"m_Texture": remapped_main, "m_Scale": {"x": 1.0, "y": 1.0}, "m_Offset": {"x": 0.0, "y": 0.0}},
        )
        sc_x, sc_y = spec["scale"]
        _map_set(
            props["m_TexEnvs"],
            "_FaceTex",
            {"m_Texture": {"m_FileID": 0, "m_PathID": tex_pid}, "m_Scale": {"x": float(sc_x), "y": float(sc_y)}, "m_Offset": {"x": 0.0, "y": 0.0}},
        )
        for empty_t in ("_OutlineTex", "_BumpMap", "_Cube"):
            if _map_get(props["m_TexEnvs"], empty_t) is not None:
                _map_set(
                    props["m_TexEnvs"],
                    empty_t,
                    {"m_Texture": {"m_FileID": 0, "m_PathID": 0}, "m_Scale": {"x": 1.0, "y": 1.0}, "m_Offset": {"x": 0.0, "y": 0.0}},
                )
        for metric in (
            "_GradientScale", "_TextureWidth", "_TextureHeight",
            "_ScaleRatioA", "_ScaleRatioB", "_ScaleRatioC",
            "_WeightNormal", "_WeightBold", "_Sharpness",
            "_ScaleX", "_ScaleY", "_PerspectiveFilter",
            "_VertexOffsetX", "_VertexOffsetY",
        ):
            mv = _map_get(orig_props["m_Floats"], metric)
            if mv is not None:
                _map_set(props["m_Floats"], metric, float(mv))
        spd_mul = max(0.0, float(_VFX_CTX.get("speed_pct", 100)) / 100.0)
        glw_mul = max(0.0, float(_VFX_CTX.get("glow_pct", 100)) / 100.0)
        sp_x, sp_y = spec["speed"]
        u_dil = 0.0 if glw_mul <= 0.01 else min(1.0, 0.72 * min(1.35, 0.45 + 0.55 * glw_mul))
        u_sof = 0.0 if glw_mul <= 0.01 else min(1.0, 0.65 * min(1.35, 0.50 + 0.50 * glw_mul))
        for fk, fv in (
            ("_FaceUVSpeedX", float(sp_x) * spd_mul),
            ("_FaceUVSpeedY", float(sp_y) * spd_mul),
            ("_FaceDilate", 0.08),
            ("_OutlineWidth", 0.0),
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
        _map_set(props["m_Colors"], "_UnderlayColor", {"r": gr / 255.0, "g": gg / 255.0, "b": gb / 255.0, "a": ga_f})
        new_mat.save_typetree(mt)

        buf = bytearray(raw)
        struct.pack_into("<iq", buf, mat_off, 0, mat_pid)
        mb.set_raw_data(bytes(buf))
        return True
    finally:
        _close_unity_env(e_s1)


def inject_vfx_materials_to_res(
    data_dir: Path,
    bdir: Path,
    f_res,
    vfx_modes: list[str],
    speed_pct: int = 100,
    glow_pct: int = 100,
) -> bool:
    modes = [m for m in vfx_modes if m in VFX_SLUGS]
    if not modes:
        return False

    mat_src = _find_full_tmp_mat(f_res)
    tex_src = next((o for o in f_res.objects.values() if o.type.name == "Texture2D"), None)
    s0_tpl = _get_cached_s0_mat(data_dir, bdir, "sharedassets0.assets", 71)
    if mat_src is None or tex_src is None or s0_tpl is None:
        return False

    orig_mt, orig_main_tex, s0_exts = s0_tpl
    remapped_main = _remap_cached_pptr(orig_main_tex, s0_exts, "sharedassets0.assets", f_res)

    prev = dict(_VFX_CTX)
    _VFX_CTX.update({"speed_pct": int(speed_pct), "glow_pct": int(glow_pct)})
    try:
        for mode in modes:
            slug, base_pid = VFX_SLUGS[mode]
            _create_vfx_tex_and_mat(
                f_res, f_res, mat_src, tex_src, orig_mt, remapped_main,
                mode, base_pid, base_pid + 1, slug,
            )
    finally:
        _VFX_CTX.update(prev)
    return True


def register_vfx_in_resource_manager(f_ggm, vfx_modes: list[str]) -> bool:
    modes = [m for m in vfx_modes if m in VFX_SLUGS]
    if not modes:
        return False

    rm_obj = next((o for o in f_ggm.objects.values() if o.type.name == "ResourceManager"), None)
    if rm_obj is None:
        return False

    res_fid = next(
        (i + 1 for i, x in enumerate(f_ggm.externals) if Path(x.path).name.lower() == "resources.assets"),
        4,
    )

    t = rm_obj.read_typetree()
    container = t.get("m_Container")
    if not isinstance(container, list) or not container:
        return False

    sample = container[0]

    def get_k(item) -> str:
        return str(item["first"] if isinstance(item, dict) else item[0])

    def make_entry(k: str, v: dict):
        if isinstance(sample, dict):
            return {"first": k, "second": v}
        if isinstance(sample, list):
            return [k, v]
        return (k, v)

    cleaned = [it for it in container if not get_k(it).startswith("fonts & materials/ch_vfx_")]
    for mode in modes:
        slug, base_pid = VFX_SLUGS[mode]
        cleaned.append(make_entry(f"fonts & materials/{slug}", {"m_FileID": res_fid, "m_PathID": base_pid + 1}))

    # Keep ResourceManager multimap strictly sorted for Unity binary lookup
    cleaned.sort(key=get_k)
    t["m_Container"] = cleaned
    rm_obj.save_typetree(t)
    return True


# ---------------------------------------------------------------------------
# Automatic Patcher into ch_theme_studio.py (supports pre-VFX & v1-VFX)
# ---------------------------------------------------------------------------
NEW_APPLY_FN = '''def apply_theme_to_clone_hero(data_dir: Path, cfg: dict, status_cb) -> str:
    t_start = time.perf_counter()
    bdir = ensure_backups(data_dir)
    state = _load_patch_state(bdir)

    bg_img_path = Path(cfg.get("bg_image", "").strip()) if cfg.get("bg_image") else None
    logo_img_path = Path(cfg.get("logo_image", "").strip()) if cfg.get("logo_image") else None
    bg_vid_str = cfg.get("bg_video", "").strip()
    has_bg_img = bool(bg_img_path and bg_img_path.is_file())
    has_vid = bool(bg_vid_str and Path(bg_vid_str).is_file())

    smoke_alpha = max(0.0, min(1.0, float(cfg.get("smoke", 0)) / 100.0))
    bg_dim = max(0.0, min(0.8, float(cfg.get("bg_dim", 0)) / 100.0))
    panel_op = max(0.0, min(1.0, float(cfg.get("panel_op", 55)) / 100.0))
    logo_glow = int(cfg.get("logo_glow", 75))
    logo_x = max(-960, min(960, int(cfg.get("logo_x", 0))))
    logo_y = max(-540, min(540, int(cfg.get("logo_y", 0))))
    logo_scale = max(25, min(200, int(cfg.get("logo_scale", 100))))
    logo_mode = cfg.get("logo_mode", "stock")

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

    menu_vid_path = None
    vid_note = ""
    if has_vid:
        menu_vid_path, vid_note = install_video_bg(bg_vid_str, status_cb)

    s1_sig = _hash_obj(
        {
            "v": 9,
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
            "v": 9,
            "panel": cfg["panel"],
            "accent": cfg["accent"],
            "smoke": cfg.get("smoke", 0),
            "res_vfxs": res_vfxs,
        }
    )
    ggm_sig = _hash_obj(
        {
            "v": 9,
            "logo_mode": logo_mode,
            "logo_img": _file_sig(logo_img_path) if logo_mode == "custom" else "",
            "accent": cfg["accent"] if logo_mode == "tint" else "",
            "logo_glow": logo_glow if logo_mode != "stock" else 0,
        }
    )
    ggm_root_sig = _hash_obj({"v": 9, "res_vfxs": res_vfxs})
    l1_sig = _hash_obj(
        {
            "v": 9,
            "panel": cfg["panel"],
            "panel_op": cfg.get("panel_op", 55),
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
                data = obj.read()
                name = getattr(data, "m_Name", "")
                if name in BG_TEXTURES:
                    w, h = data.m_Width, data.m_Height
                    if has_vid:
                        if cached_bg_im is None or cached_bg_im.size != (w, h):
                            cached_bg_im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
                        replace_tex2d(data, cached_bg_im)
                        changed = True
                    else:
                        if cached_bg_im is None or cached_bg_im.size != (w, h):
                            if has_bg_img:
                                im = ImageOps.fit(
                                    Image.open(bg_img_path).convert("RGB"),
                                    (w, h),
                                    method=Image.Resampling.LANCZOS,
                                )
                            else:
                                im = make_gradient_bg(w, h, cfg["bg_top"], cfg["bg_bot"], cfg["accent"])
                            if bg_dim > 0:
                                im = Image.blend(im, Image.new("RGB", im.size, (0, 0, 0)), bg_dim)
                            cached_bg_im = im
                        replace_tex2d(data, cached_bg_im)
                        changed = True
                elif name == "FadedSettingsMenuGradient":
                    replace_tex2d(data, tint_preserve_alpha(data.image.convert("RGBA"), cfg["panel"], 1.0))
                    changed = True
        return changed

    def patch_res(env, sf) -> bool:
        changed = False
        for obj in env.objects:
            if obj.type.name != "Texture2D":
                continue
            data = obj.read()
            name = getattr(data, "m_Name", "")
            if name in ("SettingsMenuGradient", "gradientBox"):
                replace_tex2d(data, tint_preserve_alpha(data.image.convert("RGBA"), cfg["panel"], 1.0))
                changed = True
            elif name == "Smoke15Frames_0":
                replace_tex2d(data, tint_preserve_alpha(data.image.convert("RGBA"), cfg["accent"], smoke_alpha))
                changed = True
        if res_vfxs:
            if splash_vfx.inject_vfx_materials_to_res(data_dir, bdir, sf, res_vfxs):
                changed = True
        return changed

    def patch_ggm(env, _sf) -> bool:
        if logo_mode == "stock":
            return False
        for obj in env.objects:
            if obj.type.name != "Texture2D":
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

    def patch_l1(env, f1) -> bool:
        nm_cache = {}
        pr, pg, pb = rgb01(cfg["panel"])
        changed = False
        skip = ("mask", "check", "logo", "icon", "blurbg", "oval", "text", "scroll")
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
            gpid = struct.unpack_from("<q", r, 4)[0]
            gn = nm_cache.get(gpid)
            if gn is None:
                go = f1.objects.get(gpid)
                gn = go.read().m_Name.lower() if go is not None else ""
                nm_cache[gpid] = gn
            if any(k in gn for k in skip) or not any(k in gn for k in keep):
                continue
            cr, cg, cb, ca = struct.unpack_from("<4f", r, 44)
            if not (0.0 <= cr <= 0.85 and abs(cr - cg) < 0.03 and abs(cg - cb) < 0.03 and 0.2 <= ca <= 1.0):
                continue
            sc = max(0.6, min(1.5, cr / 0.5))
            nca = min(0.95, ca + (0.95 - ca) * panel_op) if ca < 0.92 else ca
            buf = bytearray(r)
            struct.pack_into("<4f", buf, 44, min(1.0, pr * sc), min(1.0, pg * sc), min(1.0, pb * sc), nca)
            o.set_raw_data(bytes(buf))
            changed = True

        if splash_mode == "hide":
            if _patch_splash_in_env(env, [""]):
                changed = True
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
            if _patch_splash_in_env(env, tagged or [""]):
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
                rt["m_AnchoredPosition"]["x"] = float(logo_x)
                rt["m_AnchoredPosition"]["y"] = float(logo_y)
                rt["m_LocalScale"]["x"] = ls
                rt["m_LocalScale"]["y"] = ls
                logo_rt.save_typetree(rt)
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
            if splash_vfx.apply_splash_vfx_to_l1(data_dir, bdir, f1, single_l1_vfx):
                changed = True

        if menu_vid_path is not None:
            inject_native_menu_video(data_dir, bdir, env, f1, menu_vid_path, bg_dim, aspect_mode)
            changed = True

        return changed

    status_cb("Applying theme (1/5)...")
    patch_asset(bdir, data_dir, "sharedassets1.assets", patch_s1, state, s1_sig)

    status_cb("Applying theme (2/5)...")
    patch_asset(bdir, data_dir, "resources.assets", patch_res, state, res_sig)

    status_cb("Applying theme (3/5)...")
    patch_asset(bdir, data_dir, "globalgamemanagers.assets", patch_ggm, state, ggm_sig)

    status_cb("Applying theme (4/5)...")
    patch_asset(bdir, data_dir, "globalgamemanagers", patch_ggm_root, state, ggm_root_sig)

    status_cb("Applying theme (5/5)...")
    patch_asset(bdir, data_dir, "level1", patch_l1, state, l1_sig)

    _save_patch_state(bdir, state)
    update_settings_ini(anim_enabled=not (has_bg_img or has_vid), enable_bg_video=has_vid)
    elapsed = time.perf_counter() - t_start
    return f"Theme applied in {elapsed:.1f}s! {vid_note}".strip()
'''

NEW_SPLASH_ROW_METHODS = '''    def _rebuild_splash_rows(self, focus_idx: int | None = None):
        card = "#181b22"
        fg = "#eef1f6"
        muted = "#9aa3b2"
        self.splash_swatches.clear()
        for w in self.splash_rows_frame.winfo_children():
            w.destroy()
        entries = []
        for idx, (tvar, cvar, vvar) in enumerate(self.splash_entries):
            row = tk.Frame(self.splash_rows_frame, bg=card)
            row.pack(fill="x", pady=1)
            tk.Label(row, text=f"#{idx + 1}", bg=card, fg=muted, font=("Segoe UI", 8), width=2, anchor="w").pack(side="left")
            sw = tk.Button(
                row, width=2, relief="flat", bg=clean_hex(cvar.get()),
                command=lambda v=cvar, i=idx: self._pick_splash_color(v, i)
            )
            sw.pack(side="left", padx=(2, 3))
            self.splash_swatches.append((cvar, sw))
            ent = tk.Entry(row, textvariable=tvar, bg="#0e1015", fg=fg, insertbackground=fg, relief="flat", font=("Segoe UI", 8))
            ent.pack(side="left", fill="x", expand=True, padx=(0, 3), ipady=1)
            ent.bind("<FocusIn>", lambda _e, i=idx: self._on_splash_focus(i))
            ent.bind("<KeyRelease>", lambda _e, i=idx: self._on_splash_edit(i))
            vcb = ttk.Combobox(
                row, textvariable=vvar, values=list(splash_vfx.SPLASH_VFX_MODES),
                state="readonly", width=9, font=("Segoe UI", 7)
            )
            vcb.pack(side="left", padx=(0, 3))
            vcb.bind("<<ComboboxSelected>>", lambda _e, i=idx: self._on_splash_vfx_change(i))
            tk.Button(
                row, text="X", bg="#3b2328", fg=fg, relief="flat",
                font=("Segoe UI", 7), padx=4, command=lambda i=idx: self._remove_splash_row(i)
            ).pack(side="right")
            entries.append(ent)

        n = len(self.splash_entries)
        self.splash_count_lbl.configure(text=f"{n}/{MAX_SPLASH_TEXTS}")
        can_add = n < MAX_SPLASH_TEXTS
        self.add_splash_btn.configure(
            state="normal" if can_add else "disabled",
            bg="#2b303b" if can_add else "#20242c",
            fg=fg if can_add else "#5c6473",
            disabledforeground="#5c6473",
        )
        if focus_idx is not None and 0 <= focus_idx < len(entries):
            entries[focus_idx].focus_set()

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
        self.left_canvas.update_idletasks()
        self.left_canvas.yview_moveto(1.0)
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

'''

NEW_CFG_AND_PRESET_METHODS = '''    def _current_cfg(self) -> dict:
        texts = [tv.get().strip() for tv, _, _ in self.splash_entries[:MAX_SPLASH_TEXTS]]
        cols = [clean_hex(cv.get()) for _, cv, _ in self.splash_entries[:MAX_SPLASH_TEXTS]]
        vfxs = [vv.get().strip() or "None" for _, _, vv in self.splash_entries[:MAX_SPLASH_TEXTS]]
        return {
            "bg_top": self.bg_top.get().strip(),
            "bg_bot": self.bg_bot.get().strip(),
            "panel": self.panel.get().strip(),
            "accent": self.accent.get().strip(),
            "smoke": self._safe_int(self.smoke, 45, 0, 100),
            "bg_dim": self._safe_int(self.bg_dim, 20, 0, 75),
            "panel_op": self._safe_int(self.panel_op, 55, 0, 100),
            "logo_glow": self._safe_int(self.logo_glow, 80, 0, 100),
            "logo_x": self._safe_int(self.logo_x, 0, -960, 960),
            "logo_y": self._safe_int(self.logo_y, 0, -540, 540),
            "logo_scale": self._safe_int(self.logo_scale, 100, 25, 500),
            "logo_mode": self.logo_mode.get(),
            "bg_image": self.bg_image.get().strip(),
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
        }

    def _apply_preset(self, name: str):
        p = self.presets.get(name)
        if not p:
            return
        self.bg_top.set(p.get("bg_top", "#09080b"))
        self.bg_bot.set(p.get("bg_bot", "#24080e"))
        self.panel.set(p.get("panel", "#14090c"))
        self.accent.set(p.get("accent", "#e11d48"))
        self.smoke.set(p.get("smoke", 40))
        self.bg_dim.set(p.get("bg_dim", 20))
        self.panel_op.set(p.get("panel_op", 55))
        self.logo_glow.set(p.get("logo_glow", 75))
        self.logo_x.set(p.get("logo_x", 0))
        self.logo_y.set(p.get("logo_y", 0))
        self.logo_scale.set(p.get("logo_scale", 100))
        self.logo_mode.set(p.get("logo_mode", "tint"))
        self.bg_image.set(p.get("bg_image", ""))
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
        self.bg_video.set(p.get("bg_video", ""))
        self.video_fit.set(p.get("video_fit", "Fill"))
        self._refresh_preview()

'''

NEW_PREVIEW_SPLASH_ITEM = '''    def _preview_splash_item(self, cfg: dict) -> tuple[str, str, str]:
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

'''

NEW_PREVIEW_SPLASH_DRAW = '''            stx, scol, svfx = self._preview_splash_item(cfg)
            if stx:
                stx = stx[:60]
                ss = max(0.25, min(2.5, cfg["splash_scale"] / 100.0))
                font = self._get_preview_font(10.0 * ls * ss * extra_sc)
                tb = d.textbbox((0, 0), stx, font=font)
                tw, th = tb[2] - tb[0], tb[3] - tb[1]
                scx = cx + int(round(cfg["splash_x"] * (w / CANVAS_W) * extra_sc))
                scy = logo_bot + int(round(5 * ls * extra_sc)) + th // 2 - int(round(cfg["splash_y"] * (h / CANVAS_H) * extra_sc))
                sx = scx - tw // 2
                sy = scy - th // 2
                self._splash_rect = (sx, sy, sx + tw, sy + th)
                if svfx != "None" and svfx in splash_vfx.VFX_SPECS:
                    self._vfx_draw_info = (scx, scy, font, stx, svfx)
                else:
                    sr, sg, sb_c = hex_to_rgb(scol)
                    d.text((sx + 1, sy + 1), stx, font=font, fill=(0, 0, 0, 220))
                    d.text((sx, sy), stx, font=font, fill=(sr, sg, sb_c, 255))
            else:
                self._splash_rect = (0, 0, 0, 0)
'''


def _replace_slice(src: str, start_marker: str, end_marker: str, replacement: str, label: str) -> str:
    i1 = src.find(start_marker)
    if i1 == -1:
        raise RuntimeError(f"Start anchor not found: {label}")
    i2 = src.find(end_marker, i1)
    if i2 == -1:
        raise RuntimeError(f"End anchor not found: {label}")
    return src[:i1] + replacement + src[i2:]


def install_into_studio() -> None:
    target = Path(__file__).resolve().parent / "ch_theme_studio.py"
    if not target.is_file():
        raise FileNotFoundError(f"Could not find {target}")
    s = target.read_text(encoding="utf-8")

    # 1. Import splash_vfx
    if "import splash_vfx" not in s:
        s = s.replace(
            "from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps, ImageTk\n",
            "from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps, ImageTk\nimport splash_vfx\n",
            1,
        )

    # 2. Back up globalgamemanagers for ResourceManager registration
    if '"globalgamemanagers",' not in s:
        s = s.replace(
            '    "globalgamemanagers.assets",\n',
            '    "globalgamemanagers.assets",\n    "globalgamemanagers",\n',
            1,
        )

    # 3. Update built-in presets to per-row splash_vfx_list
    s = s.replace('        "splash_vfx": "None",\n', "")
    if '"splash_vfx_list": ["None"],' not in s:
        s = s.replace(
            '        "splash_scale": 100,\n',
            '        "splash_scale": 100,\n        "splash_vfx_list": ["None"],\n',
        )

    # 4. Replace apply_theme_to_clone_hero with per-row VFX engine
    s = _replace_slice(s, "def apply_theme_to_clone_hero(", "\ndef restore_stock_assets(", NEW_APPLY_FN, "apply_fn")

    # 5. Init state & splash_entries 3-tuple
    if "self._vid_comp_cache = {}" not in s:
        s = s.replace(
            "        self._vid_photo_cache = {}\n",
            "        self._vid_photo_cache = {}\n        self._vid_comp_cache = {}\n        self._vfx_job = None\n        self._vfx_t0 = time.perf_counter()\n        self._vfx_draw_info = None\n        self._static_bg_cache = None\n",
            1,
        )
    s = s.replace('        self.splash_vfx = tk.StringVar(value="None")\n', "")
    s = s.replace(
        '        self.splash_entries: list[tuple[tk.StringVar, tk.StringVar]] = [\n            (tk.StringVar(value=""), tk.StringVar(value="#ffffff"))\n        ]\n',
        '        self.splash_entries: list[tuple[tk.StringVar, tk.StringVar, tk.StringVar]] = [\n            (tk.StringVar(value=""), tk.StringVar(value="#ffffff"), tk.StringVar(value="None"))\n        ]\n',
        1,
    )

    # 6. Close cleanup & remove old global VFX dropdown if v1 installed it
    if "self._stop_vfx_preview()" not in s:
        s = s.replace(
            "    def _on_close(self):\n        self._stop_vid_preview()\n",
            "    def _on_close(self):\n        self._stop_vid_preview()\n        self._stop_vfx_preview()\n",
            1,
        )
    if "svfx_row = tk.Frame(left, bg=card)" in s:
        s = _replace_slice(
            s,
            "        svfx_row = tk.Frame(left, bg=card)\n",
            "        self.splash_rows_frame = tk.Frame(left, bg=card)\n",
            "",
            "remove_global_vfx_row",
        )

    # 7. Per-row Splash UI & preset save/load
    s = _replace_slice(s, "    def _rebuild_splash_rows(", "    def _fit_window(", NEW_SPLASH_ROW_METHODS, "splash_rows")
    s = _replace_slice(s, "    def _current_cfg(", "    def _save_preset_as(", NEW_CFG_AND_PRESET_METHODS, "cfg_preset")
    s = _replace_slice(s, "    def _preview_splash_item(", "    def _refresh_preview(", NEW_PREVIEW_SPLASH_ITEM, "preview_item")

    # 8. Preview rendering & animation hooks
    if "self._vfx_draw_info = None" not in s.split("def _refresh_preview(")[1].split("def _stop_")[0]:
        s = s.replace("        w, h = PREV_W, PREV_H\n", "        w, h = PREV_W, PREV_H\n        self._vfx_draw_info = None\n", 1)

    draw_start = (
        "            stx, scol, svfx = self._preview_splash_item(cfg)\n"
        if "stx, scol, svfx = self._preview_splash_item(cfg)" in s
        else "            stx, scol = self._preview_splash_item(cfg)\n"
    )
    s = _replace_slice(
        s,
        draw_start,
        '        for i, tx in enumerate(("Guest",',
        NEW_PREVIEW_SPLASH_DRAW + "\n",
        "preview_draw",
    )

    if "self._vid_comp_cache.clear()" not in s:
        s = s.replace("        self._vid_photo_cache.clear()\n", "        self._vid_photo_cache.clear()\n        self._vid_comp_cache.clear()\n", 1)
    if "self._stop_vfx_preview()\n                self._render_video_frame()" not in s:
        s = s.replace(
            "            if self._vid_frames_raw:\n                self._render_video_frame()\n",
            "            if self._vid_frames_raw:\n                self._stop_vfx_preview()\n                self._render_video_frame()\n",
            1,
        )
    if "self._static_bg_cache = bg_im" not in s:
        s = s.replace(
            "        bg_im = self._get_cached_bg(cfg)\n        bg_im = Image.blend(bg_im, self._black_frame, dm) if dm > 0 else bg_im.copy()\n        bg_im.paste(ov, (0, 0), ov)\n        self._preview_photo = ImageTk.PhotoImage(bg_im)\n        self.preview_lbl.configure(image=self._preview_photo)\n",
            "        bg_im = self._get_cached_bg(cfg)\n        bg_im = Image.blend(bg_im, self._black_frame, dm) if dm > 0 else bg_im.copy()\n        bg_im.paste(ov, (0, 0), ov)\n        self._static_bg_cache = bg_im\n        if self._vfx_draw_info is not None:\n            self._render_static_vfx_frame()\n            if self._vfx_job is None:\n                self._vfx_job = self.after(60, self._tick_vfx_preview)\n        else:\n            self._stop_vfx_preview()\n            self._preview_photo = ImageTk.PhotoImage(bg_im)\n            self.preview_lbl.configure(image=self._preview_photo)\n",
            1,
        )
    if "def _stop_vfx_preview(self):" not in s:
        s = s.replace(
            "    def _stop_vid_preview(self):\n",
            (
                "    def _stop_vfx_preview(self):\n"
                "        if self._vfx_job is not None:\n"
                "            try:\n"
                "                self.after_cancel(self._vfx_job)\n"
                "            except Exception:\n"
                "                pass\n"
                "            self._vfx_job = None\n\n"
                "    def _render_static_vfx_frame(self):\n"
                "        if self._static_bg_cache is None or self._vfx_draw_info is None:\n"
                "            return\n"
                "        frame = self._static_bg_cache.copy()\n"
                "        splash_vfx.stamp_vfx_text(frame, *self._vfx_draw_info, time.perf_counter() - self._vfx_t0)\n"
                "        photo = ImageTk.PhotoImage(frame)\n"
                "        self._preview_photo = photo\n"
                "        self.preview_lbl.configure(image=photo)\n\n"
                "    def _tick_vfx_preview(self):\n"
                "        self._vfx_job = None\n"
                "        if self._vfx_draw_info is None or self._vid_frames_raw:\n"
                "            return\n"
                "        self._render_static_vfx_frame()\n"
                "        self._vfx_job = self.after(60, self._tick_vfx_preview)\n\n"
                "    def _stop_vid_preview(self):\n"
            ),
            1,
        )
    if "comp = self._vid_comp_cache.get(idx)" not in s:
        s = s.replace(
            "        idx = min(self._vid_frame_idx, len(self._vid_frames_raw) - 1)\n        cached = self._vid_photo_cache.get(idx)\n",
            (
                "        idx = min(self._vid_frame_idx, len(self._vid_frames_raw) - 1)\n"
                "        if self._vfx_draw_info is not None:\n"
                "            comp = self._vid_comp_cache.get(idx)\n"
                "            if comp is None:\n"
                "                bg = self._vid_frames_raw[idx]\n"
                "                comp = Image.blend(bg, self._black_frame, self._cur_dim) if self._cur_dim > 0 else bg.copy()\n"
                "                comp.paste(self._overlay_cache, (0, 0), self._overlay_cache)\n"
                "                self._vid_comp_cache[idx] = comp\n"
                "            frame = comp.copy()\n"
                "            splash_vfx.stamp_vfx_text(frame, *self._vfx_draw_info, time.perf_counter() - self._vfx_t0)\n"
                "            photo = ImageTk.PhotoImage(frame)\n"
                "            self._preview_photo = photo\n"
                "            self.preview_lbl.configure(image=photo)\n"
                "            return\n\n"
                "        cached = self._vid_photo_cache.get(idx)\n"
            ),
            1,
        )
    if "elif self._vfx_draw_info is not None and not self._vid_frames_raw and self._vfx_job is None:" not in s:
        s = s.replace(
            "        if busy:\n            self._stop_vid_preview()\n            self._kill_vid_proc()\n            self._vid_photo_cache.clear()\n            gc.collect()\n        elif self._vid_frames_raw and self.bg_video.get().strip() and self._vid_job is None:\n            self._vid_job = self.after(PREV_FRAME_MS, self._tick_video_preview)\n",
            "        if busy:\n            self._stop_vid_preview()\n            self._stop_vfx_preview()\n            self._kill_vid_proc()\n            self._vid_photo_cache.clear()\n            self._vid_comp_cache.clear()\n            gc.collect()\n        elif self._vid_frames_raw and self.bg_video.get().strip() and self._vid_job is None:\n            self._vid_job = self.after(PREV_FRAME_MS, self._tick_video_preview)\n        elif self._vfx_draw_info is not None and not self._vid_frames_raw and self._vfx_job is None:\n            self._vfx_job = self.after(60, self._tick_vfx_preview)\n",
            1,
        )

    target.write_text(s, encoding="utf-8")
    print("UPGRADED ch_theme_studio.py WITH PER-SPLASH VFX OK")


if __name__ == "__main__":
    install_into_studio()
