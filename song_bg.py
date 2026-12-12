import copy
import inspect
import struct
from pathlib import Path

from PIL import Image, ImageOps
import UnityPy
from UnityPy.enums import TextureFormat

import splash_vfx


def _close_env(env) -> None:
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


def _find_song_select_go_and_rt(f1):
    go = f1.objects.get(258)
    if go is None or go.type.name != "GameObject" or go.read_typetree().get("m_Name") != "Song Select Menu":
        go = next(
            (
                o for o in f1.objects.values()
                if o.type.name == "GameObject" and o.read_typetree().get("m_Name") == "Song Select Menu"
            ),
            None,
        )
    if go is None:
        return None, None

    gt = go.read_typetree()
    rt = f1.objects.get(6170)
    if rt is None or rt.type.name != "RectTransform":
        rt = None
        for c in gt.get("m_Component", []):
            cp = c["component"]["m_PathID"] if isinstance(c, dict) and "component" in c else c["m_PathID"]
            co = f1.objects.get(cp)
            if co is not None and co.type.name == "RectTransform":
                rt = co
                break
    return go, rt


def _find_raw_image_template(f1):
    gfid = next(
        (i + 1 for i, x in enumerate(f1.externals) if Path(x.path).name.lower() == "globalgamemanagers.assets"),
        None,
    )
    if gfid is None:
        return None
    cand = f1.objects.get(10144)
    if cand is not None and cand.type.name == "MonoBehaviour":
        r = cand.get_raw_data()
        if len(r) == 116 and struct.unpack_from("<iq", r, 16) == (gfid, 158):
            return cand
    for o in f1.objects.values():
        if o.type.name == "MonoBehaviour" and getattr(o, "byte_size", 0) == 116:
            r = o.get_raw_data()
            if len(r) == 116 and struct.unpack_from("<iq", r, 16) == (gfid, 158):
                return o
    return None


def inject_song_list_bg(
    data_dir: Path,
    bdir: Path,
    _env1,
    f1,
    *,
    song_vid_path: Path | None,
    song_img_path: Path | None,
    song_bg_top: str,
    song_bg_bot: str,
    accent: str,
    song_bg_dim: float,
    song_aspect_mode: int,
    make_gradient_bg_fn,
) -> bool:
    song_go, song_rt = _find_song_select_go_and_rt(f1)
    if song_go is None or song_rt is None:
        return False

    raw_src = _find_raw_image_template(f1)
    cr_src = f1.objects.get(3985)
    if cr_src is None or cr_src.type.name != "CanvasRenderer":
        cr_src = next((o for o in f1.objects.values() if o.type.name == "CanvasRenderer"), None)
    if raw_src is None or cr_src is None:
        return False

    next_pid = max(f1.objects.keys()) + 1
    go_pid = next_pid
    rt_pid = next_pid + 1
    cr_pid = next_pid + 2
    raw_pid = next_pid + 3
    next_pid += 4

    e_res = e2 = None
    try:
        comp_pids = [rt_pid, cr_pid, raw_pid]

        if song_vid_path is not None:
            rtex_src = f1.objects.get(1)
            if rtex_src is None or rtex_src.type.name != "RenderTexture":
                rtex_src = next((o for o in f1.objects.values() if o.type.name == "RenderTexture"), None)
            if rtex_src is None:
                return False

            l2_src = bdir / "level2"
            if not l2_src.is_file():
                l2_src = data_dir / "level2"
            if not l2_src.is_file():
                return False

            e2 = UnityPy.load(l2_src.read_bytes())
            f2 = list(e2.files.values())[0]
            vp2 = next((o for o in e2.objects if o.type.value == 328), None)
            vt2 = next((t for t in f2.types if t.class_id == 328), None)
            if vp2 is None or vt2 is None:
                return False

            # 1. Clone RenderTexture for Song List video
            rtex_pid = next_pid
            next_pid += 1
            new_rtex = copy.copy(rtex_src)
            new_rtex.assets_file = f1
            new_rtex.path_id = rtex_pid
            f1.objects[rtex_pid] = new_rtex
            rt_t = rtex_src.read_typetree()
            rt_t["m_Name"] = "CH_SongBG_RT"
            rt_t["m_Width"] = 1280
            rt_t["m_Height"] = 720
            rt_t["m_MipMap"] = False
            rt_t["m_GenerateMips"] = False
            new_rtex.save_typetree(rt_t)

            # 2. Clone dedicated VideoPlayer attached to CH_SongSelect_BG
            ti = next((i for i, t in enumerate(f1.types) if t.class_id == 328), None)
            if ti is None:
                nt = copy.deepcopy(vt2)
                f1.types.append(nt)
                ti = len(f1.types) - 1
            else:
                nt = f1.types[ti]

            vp_pid = next_pid
            next_pid += 1
            nvp = copy.copy(vp2)
            nvp.assets_file = f1
            nvp.path_id = vp_pid
            nvp.type_id = ti
            nvp.serialized_type = nt
            f1.objects[vp_pid] = nvp

            vtr = vp2.read_typetree()
            vtr.update(
                {
                    "m_GameObject": {"m_FileID": 0, "m_PathID": go_pid},
                    "m_Enabled": 1,
                    "m_TargetCamera": {"m_FileID": 0, "m_PathID": 0},
                    "m_TargetCameraAlpha": 1.0,
                    "m_RenderMode": 2,
                    "m_TargetTexture": {"m_FileID": 0, "m_PathID": rtex_pid},
                    "m_AspectRatio": song_aspect_mode,
                    "m_DataSource": 1,
                    "m_Url": song_vid_path.as_uri(),
                    "m_AudioOutputMode": 0,
                    "m_PlayOnAwake": True,
                    "m_Looping": True,
                    "m_SkipOnDrop": True,
                    "m_WaitForFirstFrame": False,
                }
            )
            nvp.save_typetree(vtr)

            tex_pid = rtex_pid
            comp_pids.append(vp_pid)
        else:
            # Static image or gradient Texture2D embedded into level1
            res_path = bdir / "globalgamemanagers.assets"
            if not res_path.is_file():
                res_path = data_dir / "globalgamemanagers.assets"
            if not res_path.is_file():
                res_path = bdir / "resources.assets"
            if not res_path.is_file():
                res_path = data_dir / "resources.assets"
            if not res_path.is_file():
                return False

            e_res = UnityPy.load(res_path.read_bytes())
            f_res = list(e_res.files.values())[0]
            tex_src = next((o for o in f_res.objects.values() if o.type.name == "Texture2D"), None)
            if tex_src is None:
                return False

            tex_ti, tex_nt = splash_vfx._ensure_type_in_file(f1, f_res, 28)
            tex_pid = next_pid
            next_pid += 1
            new_tex = copy.copy(tex_src)
            new_tex.assets_file = f1
            new_tex.path_id = tex_pid
            new_tex.type_id = tex_ti
            new_tex.serialized_type = tex_nt
            f1.objects[tex_pid] = new_tex

            if song_img_path and song_img_path.is_file():
                im = ImageOps.fit(
                    Image.open(song_img_path).convert("RGB"),
                    (1280, 720),
                    method=Image.Resampling.LANCZOS,
                ).convert("RGBA")
            else:
                im = make_gradient_bg_fn(1280, 720, song_bg_top, song_bg_bot, accent).convert("RGBA")

            td = new_tex.read()
            td.m_Name = "CH_SongBG_Tex"
            if hasattr(td, "m_StreamData") and td.m_StreamData is not None:
                td.m_StreamData.offset = 0
                td.m_StreamData.size = 0
                td.m_StreamData.path = ""
            ts = getattr(td, "m_TextureSettings", None)
            if ts is not None:
                for attr, val in (("m_FilterMode", 1), ("m_WrapU", 1), ("m_WrapV", 1), ("m_WrapW", 1)):
                    if hasattr(ts, attr):
                        setattr(ts, attr, val)
            if hasattr(td, "set_image"):
                sig = inspect.signature(td.set_image)
                kw = {}
                if "target_format" in sig.parameters:
                    kw["target_format"] = TextureFormat.DXT5
                if "mipmap_count" in sig.parameters:
                    kw["mipmap_count"] = 1
                td.set_image(im, **kw)
            else:
                td.m_Width, td.m_Height = im.size
                td.m_TextureFormat = TextureFormat.DXT5
                if hasattr(td, "m_MipCount"):
                    td.m_MipCount = 1
                td.image = im
            td.save()

        # 3. Create fullscreen child GameObject
        ss_gt = song_go.read_typetree()
        wrapped = bool(
            ss_gt.get("m_Component")
            and isinstance(ss_gt["m_Component"][0], dict)
            and "component" in ss_gt["m_Component"][0]
        )

        new_go = copy.copy(song_go)
        new_go.assets_file = f1
        new_go.path_id = go_pid
        f1.objects[go_pid] = new_go
        go_t = copy.deepcopy(ss_gt)
        go_t["m_Name"] = "CH_SongSelect_BG"
        go_t["m_IsActive"] = True
        go_t["m_Component"] = [
            {"component": {"m_FileID": 0, "m_PathID": pid}} if wrapped else {"m_FileID": 0, "m_PathID": pid}
            for pid in comp_pids
        ]
        new_go.save_typetree(go_t)

        # 4. Create stretched fullscreen RectTransform at index 0 of Song Select Menu
        ss_rt_t = song_rt.read_typetree()
        new_rt = copy.copy(song_rt)
        new_rt.assets_file = f1
        new_rt.path_id = rt_pid
        f1.objects[rt_pid] = new_rt
        rt_tree = copy.deepcopy(ss_rt_t)
        rt_tree["m_GameObject"] = {"m_FileID": 0, "m_PathID": go_pid}
        rt_tree["m_Father"] = {"m_FileID": 0, "m_PathID": song_rt.path_id}
        rt_tree["m_Children"] = []
        rt_tree["m_AnchorMin"] = {"x": 0.0, "y": 0.0}
        rt_tree["m_AnchorMax"] = {"x": 1.0, "y": 1.0}
        rt_tree["m_AnchoredPosition"] = {"x": 0.0, "y": 0.0}
        rt_tree["m_SizeDelta"] = {"x": 0.0, "y": 0.0}
        rt_tree["m_Pivot"] = {"x": 0.5, "y": 0.5}
        rt_tree["m_LocalRotation"] = {"x": 0.0, "y": 0.0, "z": 0.0, "w": 1.0}
        rt_tree["m_LocalPosition"] = {"x": 0.0, "y": 0.0, "z": 0.0}
        rt_tree["m_LocalScale"] = {"x": 1.0, "y": 1.0, "z": 1.0}
        new_rt.save_typetree(rt_tree)

        ss_rt_t["m_Children"].insert(0, {"m_FileID": 0, "m_PathID": rt_pid})
        song_rt.save_typetree(ss_rt_t)

        # 5. Create CanvasRenderer
        new_cr = copy.copy(cr_src)
        new_cr.assets_file = f1
        new_cr.path_id = cr_pid
        f1.objects[cr_pid] = new_cr
        cr_t = cr_src.read_typetree()
        cr_t["m_GameObject"] = {"m_FileID": 0, "m_PathID": go_pid}
        if "m_CullTransparentMesh" in cr_t:
            cr_t["m_CullTransparentMesh"] = False
        new_cr.save_typetree(cr_t)

        # 6. Create RawImage (opaque with RGB brightness = 1 - song_bg_dim, raycast off)
        new_raw = copy.copy(raw_src)
        new_raw.assets_file = f1
        new_raw.path_id = raw_pid
        f1.objects[raw_pid] = new_raw
        bright = max(0.15, min(1.0, 1.0 - float(song_bg_dim)))
        buf = bytearray(raw_src.get_raw_data())
        struct.pack_into("<iq", buf, 0, 0, go_pid)
        struct.pack_into("<i", buf, 12, 1)
        struct.pack_into("<iq", buf, 32, 0, 0)
        struct.pack_into("<4f", buf, 44, bright, bright, bright, 1.0)
        struct.pack_into("<i", buf, 60, 0)
        struct.pack_into("<4f", buf, 64, 0.0, 0.0, 0.0, 0.0)
        struct.pack_into("<i", buf, 80, 1)
        struct.pack_into("<iq", buf, 88, 0, tex_pid)
        struct.pack_into("<4f", buf, 100, 0.0, 0.0, 1.0, 1.0)
        new_raw.set_raw_data(bytes(buf))
        return True
    finally:
        _close_env(e_res)
        _close_env(e2)


# ---------------------------------------------------------------------------
# Automatic Installer into ui_theme.py and ch_theme_studio.py
# ---------------------------------------------------------------------------
def _sub_once(src: str, old: str, new: str, label: str) -> str:
    if old not in src:
        raise RuntimeError(f"Anchor not found: {label}")
    return src.replace(old, new, 1)


def _replace_slice(src: str, start_m: str, end_m: str, rep: str, label: str) -> str:
    i1 = src.find(start_m)
    if i1 == -1:
        raise RuntimeError(f"Start anchor not found: {label}")
    i2 = src.find(end_m, i1)
    if i2 == -1:
        raise RuntimeError(f"End anchor not found: {label}")
    return src[:i1] + rep + src[i2:]


def _upgrade_ui_theme(base: Path) -> None:
    p = base / "ui_theme.py"
    s = p.read_text(encoding="utf-8")
    if "app.active_bg_video" in s:
        print("ui_theme.py ALREADY UPGRADED")
        return

    new_theme_tab = '''    t_theme = tab_pages["theme"]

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

'''
    s = _replace_slice(
        s,
        '    t_theme = tab_pages["theme"]\n',
        "    # ==========================================================\n    # TAB 2: TITLE LOGO\n",
        new_theme_tab,
        "ui_theme_tab",
    )

    new_scope_fn = '''def update_scope_ui(app) -> None:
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


'''
    s = _replace_slice(s, "def update_scope_ui(app) -> None:\n", "def update_env_badges(app) -> None:\n", new_scope_fn, "ui_scope_fn")
    s = s.replace(
        "elif app._vid_frames_raw and app.bg_video.get().strip() and app._vid_job is None:",
        "elif app._vid_frames_raw and app.active_bg_video.get().strip() and app._vid_job is None:",
        1,
    )
    p.write_text(s, encoding="utf-8")
    print("UPGRADED ui_theme.py FOR PER-SCREEN BG & VIDEO OK")


def _upgrade_studio(base: Path) -> None:
    p = base / "ch_theme_studio.py"
    s = p.read_text(encoding="utf-8")
    if "import song_bg" in s:
        print("ch_theme_studio.py ALREADY UPGRADED")
        return

    s = _sub_once(s, "import ui_theme\n", "import ui_theme\nimport song_bg\n", "import_song_bg")

    s = _sub_once(
        s,
        '    song_panel_op = max(0.0, min(1.0, float(cfg.get("song_panel_op", cfg.get("panel_op", 55))) / 100.0))\n',
        (
            '    song_panel_op = max(0.0, min(1.0, float(cfg.get("song_panel_op", cfg.get("panel_op", 55))) / 100.0))\n'
            '    song_bg_top = clean_hex(cfg.get("song_bg_top") or cfg["bg_top"], cfg["bg_top"])\n'
            '    song_bg_bot = clean_hex(cfg.get("song_bg_bot") or cfg["bg_bot"], cfg["bg_bot"])\n'
            '    song_bg_dim = max(0.0, min(0.8, float(cfg.get("song_bg_dim", cfg.get("bg_dim", 0))) / 100.0))\n'
            '    song_bg_img_str = str(cfg.get("song_bg_image", cfg.get("bg_image", "")) or "").strip()\n'
            '    song_bg_img_path = Path(song_bg_img_str) if song_bg_img_str else None\n'
            '    has_song_img = bool(song_bg_img_path and song_bg_img_path.is_file())\n'
            '    song_bg_vid_str = str(cfg.get("song_bg_video", cfg.get("bg_video", "")) or "").strip()\n'
            '    has_song_vid = bool(song_bg_vid_str and Path(song_bg_vid_str).is_file())\n'
            '    song_aspect_mode = VIDEO_FIT_MODES.get(cfg.get("song_video_fit", cfg.get("video_fit", "Fill")), 4)\n'
        ),
        "apply_song_bg_vars",
    )

    s = _sub_once(
        s,
        '    if has_vid:\n        menu_vid_path, vid_note = install_video_bg(bg_vid_str, status_cb)\n',
        (
            '    if has_vid:\n'
            '        menu_vid_path, vid_note = install_video_bg(bg_vid_str, status_cb)\n'
            '    song_vid_path = None\n'
            '    if has_song_vid:\n'
            '        if menu_vid_path is not None and song_bg_vid_str == bg_vid_str:\n'
            '            song_vid_path = menu_vid_path\n'
            '        else:\n'
            '            song_vid_path, sv_note = install_video_bg(song_bg_vid_str, status_cb)\n'
            '            if not vid_note:\n'
            '                vid_note = sv_note\n'
            '    needs_song_bg = (\n'
            '        (has_song_vid != has_vid)\n'
            '        or (has_song_vid and str(song_vid_path) != str(menu_vid_path))\n'
            '        or (has_song_vid and (song_aspect_mode != aspect_mode or abs(song_bg_dim - bg_dim) > 1e-4))\n'
            '        or (not has_song_vid and has_song_img and (not has_bg_img or _file_sig(song_bg_img_path) != _file_sig(bg_img_path)))\n'
            '        or (not has_song_vid and not has_song_img and has_bg_img)\n'
            '        or (not has_song_vid and not has_song_img and (song_bg_top.lower() != cfg["bg_top"].lower() or song_bg_bot.lower() != cfg["bg_bot"].lower()))\n'
            '        or (not has_song_vid and abs(song_bg_dim - bg_dim) > 1e-4)\n'
            '    )\n'
        ),
        "apply_song_vid_install",
    )

    s = _sub_once(
        s,
        '            "v": 11,\n            "panel": cfg["panel"],\n            "panel_op": cfg.get("panel_op", 55),\n            "song_panel": song_panel,\n            "song_panel_op": cfg.get("song_panel_op", cfg.get("panel_op", 55)),\n',
        (
            '            "v": 12,\n'
            '            "panel": cfg["panel"],\n'
            '            "panel_op": cfg.get("panel_op", 55),\n'
            '            "song_panel": song_panel,\n'
            '            "song_panel_op": cfg.get("song_panel_op", cfg.get("panel_op", 55)),\n'
            '            "needs_song_bg": needs_song_bg,\n'
            '            "song_vid": str(song_vid_path) if (needs_song_bg and song_vid_path) else "",\n'
            '            "song_img": _file_sig(song_bg_img_path) if (needs_song_bg and not song_vid_path and has_song_img) else "",\n'
            '            "song_bg_top": song_bg_top if (needs_song_bg and not song_vid_path and not has_song_img) else "",\n'
            '            "song_bg_bot": song_bg_bot if (needs_song_bg and not song_vid_path and not has_song_img) else "",\n'
            '            "song_bg_dim": cfg.get("song_bg_dim", cfg.get("bg_dim", 0)) if needs_song_bg else 0,\n'
            '            "song_fit": song_aspect_mode if (needs_song_bg and song_vid_path) else 0,\n'
            '            "accent": cfg["accent"] if (needs_song_bg and not song_vid_path and not has_song_img) else "",\n'
        ),
        "l1_sig_song_bg",
    )

    s = _sub_once(
        s,
        "        if menu_vid_path is not None:\n            inject_native_menu_video(data_dir, bdir, env, f1, menu_vid_path, bg_dim, aspect_mode)\n            changed = True\n",
        (
            "        if menu_vid_path is not None:\n"
            "            inject_native_menu_video(data_dir, bdir, env, f1, menu_vid_path, bg_dim, aspect_mode)\n"
            "            changed = True\n\n"
            "        if needs_song_bg:\n"
            "            if song_bg.inject_song_list_bg(\n"
            "                data_dir, bdir, env, f1,\n"
            "                song_vid_path=song_vid_path,\n"
            "                song_img_path=song_bg_img_path if has_song_img else None,\n"
            "                song_bg_top=song_bg_top,\n"
            "                song_bg_bot=song_bg_bot,\n"
            '                accent=cfg["accent"],\n'
            "                song_bg_dim=song_bg_dim,\n"
            "                song_aspect_mode=song_aspect_mode,\n"
            "                make_gradient_bg_fn=make_gradient_bg,\n"
            "            ):\n"
            "                changed = True\n"
        ),
        "patch_l1_inject_song_bg",
    )

    s = _sub_once(
        s,
        "    update_settings_ini(anim_enabled=not (has_bg_img or has_vid), enable_bg_video=has_vid)\n",
        "    update_settings_ini(anim_enabled=not (has_bg_img or has_vid), enable_bg_video=(has_vid or has_song_vid))\n",
        "settings_ini_song_vid",
    )

    # Add scoped Tk variables
    s = _sub_once(
        s,
        '        self.bg_top = tk.StringVar(value="#09080b")\n        self.bg_bot = tk.StringVar(value="#24080e")\n',
        (
            '        self.bg_top = tk.StringVar(value="#09080b")\n'
            '        self.song_bg_top = tk.StringVar(value="#09080b")\n'
            '        self.active_bg_top = tk.StringVar(value="#09080b")\n'
            '        self.bg_bot = tk.StringVar(value="#24080e")\n'
            '        self.song_bg_bot = tk.StringVar(value="#24080e")\n'
            '        self.active_bg_bot = tk.StringVar(value="#24080e")\n'
        ),
        "init_bg_top_bot",
    )
    s = _sub_once(
        s,
        "        self.bg_dim = tk.IntVar(value=20)\n",
        (
            "        self.bg_dim = tk.IntVar(value=20)\n"
            "        self.song_bg_dim = tk.IntVar(value=20)\n"
            "        self.active_bg_dim = tk.IntVar(value=20)\n"
        ),
        "init_bg_dim",
    )
    s = _sub_once(
        s,
        '        self.bg_image = tk.StringVar(value="")\n',
        (
            '        self.bg_image = tk.StringVar(value="")\n'
            '        self.song_bg_image = tk.StringVar(value="")\n'
            '        self.active_bg_image = tk.StringVar(value="")\n'
        ),
        "init_bg_img",
    )
    s = _sub_once(
        s,
        '        self.bg_video = tk.StringVar(value="")\n        self.video_fit = tk.StringVar(value="Fill")\n',
        (
            '        self.bg_video = tk.StringVar(value="")\n'
            '        self.song_bg_video = tk.StringVar(value="")\n'
            '        self.active_bg_video = tk.StringVar(value="")\n'
            '        self.video_fit = tk.StringVar(value="Fill")\n'
            '        self.song_video_fit = tk.StringVar(value="Fill")\n'
            '        self.active_video_fit = tk.StringVar(value="Fill")\n'
        ),
        "init_bg_vid",
    )

    new_scope_block = '''    def _scoped_pair(self, field: str):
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

'''
    s = _replace_slice(s, "    def _sync_scope_vars(self):\n", "    def _on_prev_press(self, event):\n", new_scope_block, "scope_block")

    s = _sub_once(
        s,
        "        if fn:\n            self.bg_image.set(fn)\n            self._refresh_preview()\n",
        '        if fn:\n            self._set_scoped_val("bg_image", fn)\n            self._refresh_preview()\n',
        "pick_bg_img",
    )
    s = _sub_once(
        s,
        "        if fn:\n            self.bg_video.set(fn)\n            self._refresh_preview()\n",
        '        if fn:\n            self._set_scoped_val("bg_video", fn)\n            self._refresh_preview()\n',
        "pick_bg_vid",
    )

    # Save & load song_* fields in presets
    s = _sub_once(
        s,
        '            "bg_top": self.bg_top.get().strip(),\n            "bg_bot": self.bg_bot.get().strip(),\n',
        (
            '            "bg_top": self.bg_top.get().strip(),\n'
            '            "bg_bot": self.bg_bot.get().strip(),\n'
            '            "song_bg_top": self.song_bg_top.get().strip() or self.bg_top.get().strip(),\n'
            '            "song_bg_bot": self.song_bg_bot.get().strip() or self.bg_bot.get().strip(),\n'
        ),
        "cfg_song_top_bot",
    )
    s = _sub_once(
        s,
        '            "bg_dim": self._safe_int(self.bg_dim, 20, 0, 75),\n',
        (
            '            "bg_dim": self._safe_int(self.bg_dim, 20, 0, 75),\n'
            '            "song_bg_dim": self._safe_int(self.song_bg_dim, 20, 0, 75),\n'
        ),
        "cfg_song_dim",
    )
    s = _sub_once(
        s,
        '            "bg_image": self.bg_image.get().strip(),\n',
        (
            '            "bg_image": self.bg_image.get().strip(),\n'
            '            "song_bg_image": self.song_bg_image.get().strip(),\n'
        ),
        "cfg_song_img",
    )
    s = _sub_once(
        s,
        '            "bg_video": self.bg_video.get().strip(),\n            "video_fit": self.video_fit.get(),\n',
        (
            '            "bg_video": self.bg_video.get().strip(),\n'
            '            "video_fit": self.video_fit.get(),\n'
            '            "song_bg_video": self.song_bg_video.get().strip(),\n'
            '            "song_video_fit": self.song_video_fit.get(),\n'
        ),
        "cfg_song_vid",
    )

    s = _sub_once(
        s,
        '''        self.bg_top.set(p.get("bg_top", "#09080b"))
        self.bg_bot.set(p.get("bg_bot", "#24080e"))
        p_col = p.get("panel", "#14090c")
        p_op = p.get("panel_op", 55)
        self.panel.set(p_col)
        self.song_panel.set(p.get("song_panel", p_col))
        self.accent.set(p.get("accent", "#e11d48"))
        self.smoke.set(p.get("smoke", 40))
        self.bg_dim.set(p.get("bg_dim", 20))
        self.panel_op.set(p_op)
        self.song_panel_op.set(p.get("song_panel_op", p_op))''',
        '''        bt = p.get("bg_top", "#09080b")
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
        self.song_panel_op.set(p.get("song_panel_op", p_op))''',
        "preset_load_colors_dim",
    )
    s = _sub_once(
        s,
        '        self.bg_image.set(p.get("bg_image", ""))\n',
        '        bi = p.get("bg_image", "")\n        self.bg_image.set(bi)\n        self.song_bg_image.set(p.get("song_bg_image", bi))\n',
        "preset_load_img",
    )
    s = _sub_once(
        s,
        '''        self.bg_video.set(p.get("bg_video", ""))
        self.video_fit.set(p.get("video_fit", "Fill"))
        is_split = (
            clean_hex(self.song_panel.get(), "#14090c") != clean_hex(self.panel.get(), "#14090c")
            or self.song_panel_op.get() != self.panel_op.get()
        )''',
        '''        bv = p.get("bg_video", "")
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
        )''',
        "preset_load_vid_split",
    )

    # Preview rendering uses Song List's own BG, video, dimmer, and video fit when viewing Song List
    s = _sub_once(
        s,
        '''    def _get_cached_bg(self, cfg: dict) -> Image.Image:
        bi = self._cimg(cfg["bg_image"], "RGB")
        if bi is not None:
            key = (cfg["bg_image"], Path(cfg["bg_image"]).stat().st_mtime)
            if self._bg_fit_cache[0] != key:
                self._bg_fit_cache = (key, ImageOps.fit(bi, (PREV_W, PREV_H), Image.Resampling.BILINEAR))
            return self._bg_fit_cache[1]
        gkey = (cfg["bg_top"], cfg["bg_bot"], cfg["accent"])
        if self._grad_cache[0] != gkey:
            self._grad_cache = (gkey, make_gradient_bg(PREV_W, PREV_H, cfg["bg_top"], cfg["bg_bot"], cfg["accent"]))
        return self._grad_cache[1]''',
        '''    def _get_cached_bg(self, cfg: dict, is_songs: bool = False) -> Image.Image:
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
        return self._grad_cache[1]''',
        "cached_bg_split",
    )

    s = _sub_once(
        s,
        '        dm = max(0.0, min(0.8, cfg["bg_dim"] / 100.0))\n',
        '        is_songs_view = self.prev_mode.get() == "songs"\n        dm_raw = cfg.get("song_bg_dim", cfg["bg_dim"]) if is_songs_view else cfg["bg_dim"]\n        dm = max(0.0, min(0.8, dm_raw / 100.0))\n',
        "preview_dm_split",
    )
    s = _sub_once(
        s,
        '''        vp = Path(cfg["bg_video"]) if cfg["bg_video"] else None
        if vp and vp.is_file():
            vkey = (str(vp), vp.stat().st_mtime, cfg["video_fit"])
            if vkey != self._vid_key:
                self._stop_vid_preview()
                self._kill_vid_proc()
                self._vid_key = vkey
                self._vid_frames_raw = []
                self._vid_frame_idx = 0
                self._vid_loading = True
                threading.Thread(
                    target=self._load_video_preview_frames,
                    args=(vp, vkey, cfg["video_fit"]),
                    daemon=True,
                ).start()''',
        '''        vid_str = cfg.get("song_bg_video", cfg["bg_video"]) if is_songs_view else cfg["bg_video"]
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
                ).start()''',
        "preview_vid_split",
    )
    s = s.replace("bg_im = self._get_cached_bg(cfg)", "bg_im = self._get_cached_bg(cfg, is_songs_view)")
    s = _sub_once(
        s,
        "        if not self._vid_frames_raw or not self.bg_video.get().strip():\n",
        "        if not self._vid_frames_raw or not self.active_bg_video.get().strip():\n",
        "tick_vid_active",
    )

    p.write_text(s, encoding="utf-8")
    print("UPGRADED ch_theme_studio.py FOR PER-SCREEN BG & VIDEO OK")


def install_all() -> None:
    base = Path(__file__).resolve().parent
    _upgrade_ui_theme(base)
    _upgrade_studio(base)


if __name__ == "__main__":
    install_all()