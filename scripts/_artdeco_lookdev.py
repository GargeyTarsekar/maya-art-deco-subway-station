"""Passes 16-18: Golden Art Deco Architectural Lighting, Tunnel Depth Atmosphere, AOVs, Hero Cameras & Audit."""

from __future__ import annotations

import os
import maya.cmds as cmds

import _artdeco_config as cfg


# ---------------------------------------------------------------------------
# Pass 16: Practical Architectural Lighting Rig (Warm Gold vs. Tunnel Depths)
# ---------------------------------------------------------------------------


def _hide_light_from_camera(shape: str) -> None:
    if not cfg.safe_set_attr(shape, "camera", 0.0):
        cfg.safe_set_attr(shape, "aiCamera", 0.0)


def build_pass16_lighting_and_atmosphere(root: str) -> str:
    """Create concealed vault coves, pylon/chandelier point lights, train cabin & headlight, and tunnel fill."""
    cmds.loadPlugin("mtoa", quiet=True)
    import mtoa.core as core
    core.createOptions()

    with cfg.suspend_refresh():
        cmds.colorManagementPrefs(edit=True, cmEnabled=True)
        try:
            cmds.colorManagementPrefs(edit=True, renderingSpaceName="ACEScg")
            cmds.colorManagementPrefs(edit=True, viewTransformName="ACES 1.0 SDR-video (sRGB)")
        except RuntimeError:
            pass

        grp = cfg.ensure_group("Pass16_Lighting_GRP", root)

        # 1. Concealed Ceiling Cove Uplight Strips tucked at Y=554 along cornice ledges (shadowless fast bounce)
        cove_grp = cfg.ensure_group("CoveUplights_GRP", grp)
        c_cove = cfg.srgb_to_acescg(1.0, 0.80, 0.48)
        # Paired along center track vault, right concourse vault & left platform vault in 3 zones along Z
        cove_rows = (
            ("LeftVault", -742.5, 220.0),
            ("TrackVault", cfg.TRACK_X, 420.0),
            ("RightVault", 362.5, 380.0),
        )
        for vname, vx, sw in cove_rows:
            for bi, bz in enumerate((-1880.0, -780.0, 320.0)):
                ax, a_s = cfg.create_light_node("aiAreaLight", f"Light_Cove_{vname}_{bi:02d}", cove_grp)
                cfg.set_srt(ax, pos=(vx, 558.0, bz), rot=(90.0, 0.0, 0.0), scale=(sw, 440.0, 1.0))
                cfg.safe_set_attr(a_s, "color", c_cove[0], c_cove[1], c_cove[2], type="double3")
                cfg.safe_set_attr(a_s, "intensity", 1.8)
                cfg.safe_set_attr(a_s, "exposure", 17.6)
                cfg.safe_set_attr(a_s, "aiSpread", 0.90)
                cfg.safe_set_attr(a_s, "aiNormalize", 1)
                cfg.safe_set_attr(a_s, "aiCastShadows", 0)
                cfg.safe_set_attr(a_s, "aiSamples", 1)
                _hide_light_from_camera(a_s)

        # 2. Art Deco Pylon, Chandelier & Concourse Golden Point Lights (aiNormalize=1, calibrated cm exposure)
        prac_grp = cfg.ensure_group("Practical_GoldLights_GRP", grp)
        c_pylon = cfg.srgb_to_acescg(1.0, 0.78, 0.44)
        c_sconce = cfg.srgb_to_acescg(1.0, 0.76, 0.42)

        def _add_point(name: str, pos: tuple[float, float, float], col: tuple[float, float, float], radius: float, exposure: float, samples: int = 2) -> None:
            px, ps = cfg.create_light_node("pointLight", name, prac_grp)
            cfg.set_srt(px, pos=pos)
            cfg.safe_set_attr(ps, "color", col[0], col[1], col[2], type="double3")
            cfg.safe_set_attr(ps, "intensity", 1.0)
            cfg.safe_set_attr(ps, "decayRate", 2)
            cfg.safe_set_attr(ps, "aiNormalize", 1)
            cfg.safe_set_attr(ps, "aiRadius", radius)
            cfg.safe_set_attr(ps, "aiSamples", samples)
            cfg.safe_set_attr(ps, "aiExposure", exposure)
            _hide_light_from_camera(ps)

        # Right-row & Left-row Pylon practicals (positioned cleanly just outside brass cage / above lantern top)
        for bi, cz in enumerate(cfg.COL_Z[:-1]):
            pz = cz + cfg.PYLON_Z_OFFSET
            _add_point(f"Light_Pylon_R_{bi:02d}", (cfg.PYLON_X_R, 215.0, pz), c_pylon, radius=26.0, exposure=16.5)
            _add_point(f"Light_Pylon_L_{bi:02d}", (cfg.PYLON_X_L, 215.0, pz), c_pylon, radius=26.0, exposure=16.2)

        # Track Vault Chandelier Pools above express train
        for ci, cz in enumerate((-2160.0, -1680.0, -1200.0, -720.0, -240.0, 240.0)):
            _add_point(f"Light_Chand_{ci:02d}", (cfg.TRACK_X, 520.0, cz), c_pylon, radius=28.0, exposure=16.9)

        # East & West Wall Sconces positioned away from glazed tiles so warm halos wash broadly without sharp hotspot dots
        for si, cz in enumerate(cfg.COL_Z[:-1]):
            _add_point(f"Light_Sconce_E_{si:02d}", (cfg.WALL_X_R - 68.0, 245.0, cz), c_sconce, radius=26.0, exposure=14.2, samples=1)
            _add_point(f"Light_Sconce_W_{si:02d}", (cfg.WALL_X_L + 68.0, 245.0, cz), c_sconce, radius=26.0, exposure=14.0, samples=1)

        # Grand Station Clock & South Vault Concourse Wash (shadowless overhead warm fill so marble floor gleams!)
        for bi, bz in enumerate((-1200.0, -680.0, -120.0, 420.0)):
            _add_point(f"Light_ConcourseWash_{bi:02d}", (362.5, 480.0, bz), c_pylon, radius=42.0, exposure=16.5, samples=1)

        # Soft chandelier accent highlighting streamlined front train nose & platform pit rails
        _add_point("Light_TrainNose_TrackChand", (cfg.TRACK_X, 340.0, 140.0), c_pylon, radius=32.0, exposure=16.6, samples=2)

        # Subtle Pit Rail & Bogie Inspection Specular Grazing Fill (reveals bogie wheels seated on steel rails)
        pit_x, pit_s = cfg.create_light_node("aiAreaLight", "Light_Pit_BogieGrazing", grp)
        p_pos = (-135.0, -62.0, 240.0)
        p_tgt = (cfg.TRACK_X, -76.0, -110.0)
        cfg.set_srt(pit_x, pos=p_pos, rot=cfg.aim_rotation(p_pos, p_tgt), scale=(120.0, 48.0, 1.0))
        cfg.safe_set_attr(pit_s, "color", c_pylon[0], c_pylon[1], c_pylon[2], type="double3")
        cfg.safe_set_attr(pit_s, "intensity", 1.6)
        cfg.safe_set_attr(pit_s, "exposure", 16.0)
        cfg.safe_set_attr(pit_s, "aiSpread", 0.85)
        cfg.safe_set_attr(pit_s, "aiNormalize", 1)
        cfg.safe_set_attr(pit_s, "aiCastShadows", 0)
        cfg.safe_set_attr(pit_s, "aiSamples", 1)
        _hide_light_from_camera(pit_s)

        # 3. Express Train Interior Cabin Lights & Forward Headlight Beam
        train_grp = cfg.ensure_group("Train_Lights_GRP", grp)
        c_cabin = cfg.srgb_to_acescg(1.0, 0.76, 0.42)
        for ci, cz_mid in enumerate((-680.0, -1950.0)):
            tx, ts = cfg.create_light_node("aiAreaLight", f"Light_TrainCabin_{ci:02d}", train_grp)
            cfg.set_srt(tx, pos=(cfg.TRACK_X, 165.0, cz_mid), rot=(-90.0, 0.0, 0.0), scale=(90.0, 450.0, 1.0))
            cfg.safe_set_attr(ts, "color", c_cabin[0], c_cabin[1], c_cabin[2], type="double3")
            cfg.safe_set_attr(ts, "intensity", 2.0)
            cfg.safe_set_attr(ts, "exposure", 16.4)
            cfg.safe_set_attr(ts, "aiSpread", 0.90)
            cfg.safe_set_attr(ts, "aiNormalize", 1)
            cfg.safe_set_attr(ts, "aiCastShadows", 0)
            cfg.safe_set_attr(ts, "aiSamples", 1)
            _hide_light_from_camera(ts)

        # Forward Express Train Headlight Spot projecting South (+Z) from nose lens onto steel tracks!
        c_head = cfg.srgb_to_acescg(1.0, 0.88, 0.65)
        hx, hs = cfg.create_light_node("spotLight", "Light_TrainHeadlight", train_grp)
        h_pos = (cfg.TRACK_X, 12.0, cfg.TRAIN_NOSE_Z + 18.0)
        h_tgt = (cfg.TRACK_X, -98.0, 820.0)
        cfg.set_srt(hx, pos=h_pos, rot=cfg.aim_rotation(h_pos, h_tgt))
        cfg.safe_set_attr(hs, "color", c_head[0], c_head[1], c_head[2], type="double3")
        cfg.safe_set_attr(hs, "intensity", 1.5)
        cfg.safe_set_attr(hs, "decayRate", 2)
        cfg.safe_set_attr(hs, "coneAngle", 36.0)
        cfg.safe_set_attr(hs, "penumbraAngle", 14.0)
        cfg.safe_set_attr(hs, "aiNormalize", 1)
        cfg.safe_set_attr(hs, "aiRadius", 12.0)
        cfg.safe_set_attr(hs, "aiExposure", 18.5)
        cfg.safe_set_attr(hs, "aiSamples", 2)
        _hide_light_from_camera(hs)

        # 4. Subtle Cool Deep Tunnel Fill at Z = -3400 for Warm-Gold vs. Cool-Underground Depth
        c_tun = cfg.srgb_to_acescg(0.45, 0.60, 0.84)
        tun_x, tun_s = cfg.create_light_node("aiAreaLight", "Light_Tunnel_CoolDepth", grp)
        cfg.set_srt(tun_x, pos=(cfg.TRACK_X, 175.0, -3400.0), rot=(0.0, 180.0, 0.0), scale=(180.0, 140.0, 1.0))
        cfg.safe_set_attr(tun_s, "color", c_tun[0], c_tun[1], c_tun[2], type="double3")
        cfg.safe_set_attr(tun_s, "intensity", 1.6)
        cfg.safe_set_attr(tun_s, "exposure", 16.0)
        cfg.safe_set_attr(tun_s, "aiSpread", 0.90)
        cfg.safe_set_attr(tun_s, "aiNormalize", 1)
        cfg.safe_set_attr(tun_s, "aiCastShadows", 0)
        cfg.safe_set_attr(tun_s, "aiSamples", 1)
        _hide_light_from_camera(tun_s)

        # Soft shadowless warm key fill near Train Front Nose so corrugated chrome flutes & emerald armor glint cleanly
        nf_x, nf_s = cfg.create_light_node("aiAreaLight", "Light_TrainNose_SpecFill", train_grp)
        nf_pos = (-40.0, 140.0, 440.0)
        nf_tgt = (cfg.TRACK_X, 50.0, 80.0)
        cfg.set_srt(nf_x, pos=nf_pos, rot=cfg.aim_rotation(nf_pos, nf_tgt), scale=(140.0, 110.0, 1.0))
        cfg.safe_set_attr(nf_s, "color", c_pylon[0], c_pylon[1], c_pylon[2], type="double3")
        cfg.safe_set_attr(nf_s, "intensity", 1.2)
        cfg.safe_set_attr(nf_s, "exposure", 15.8)
        cfg.safe_set_attr(nf_s, "aiSpread", 0.85)
        cfg.safe_set_attr(nf_s, "aiNormalize", 1)
        cfg.safe_set_attr(nf_s, "aiCastShadows", 0)
        cfg.safe_set_attr(nf_s, "aiSamples", 1)
        _hide_light_from_camera(nf_s)

        # Pass 17: Controlled Subtle Atmospheric Volume Haze (depth fade into tunnel & headlight beam)
        for old_atmo in cmds.ls(type="aiAtmosphereVolume") or []:
            cmds.delete(old_atmo)
        atmo = cmds.shadingNode("aiAtmosphereVolume", asUtility=True, name="Station_AtmosphereVolume")
        c_atmo = cfg.srgb_to_acescg(0.86, 0.84, 0.80)
        cfg.safe_set_attr(atmo, "density", 0.00014)
        cfg.safe_set_attr(atmo, "attenuation", 0.00004)
        cfg.safe_set_attr(atmo, "rgbDensity", c_atmo[0], c_atmo[1], c_atmo[2], type="double3")
        cfg.safe_set_attr(atmo, "samples", 3)
        try:
            cmds.connectAttr(f"{atmo}.message", "defaultArnoldRenderOptions.atmosphere", force=True)
        except RuntimeError:
            pass

        cfg.log("[Passes 16-17] Architectural Golden Lighting Rig & Subtle Tunnel Volume built.")
        return grp


# ---------------------------------------------------------------------------
# Pass 18: Hero Cameras, Arnold AOVs/OIDN, Viewport Polish & Audit
# ---------------------------------------------------------------------------


def _setup_arnold_options_and_aovs() -> None:
    """Configure 1920x1080 PNG, sampling, OIDN/OptiX denoiser & polygon-edge wireframe AOV."""
    cmds.loadPlugin("mtoa", quiet=True)
    import mtoa.aovs as aovs
    import mtoa.core as core

    core.createOptions()
    cmds.setAttr("defaultRenderGlobals.currentRenderer", "arnold", type="string")
    cmds.setAttr("defaultResolution.width", 1920)
    cmds.setAttr("defaultResolution.height", 1080)
    cmds.setAttr("defaultResolution.deviceAspectRatio", 16.0 / 9.0)
    cmds.setAttr("defaultResolution.pixelAspect", 1.0)

    cfg.safe_set_attr("defaultArnoldDriver", "ai_translator", "png", type="string")
    cfg.safe_set_attr("defaultArnoldDriver", "mergeAOVs", 0)
    cmds.setAttr("defaultRenderGlobals.imageFilePrefix", "ArtDecoStation/<Camera>_<RenderPass>", type="string")

    cfg.safe_set_attr("defaultArnoldRenderOptions", "AASamples", 5)
    cfg.safe_set_attr("defaultArnoldRenderOptions", "GIDiffuseSamples", 3)
    cfg.safe_set_attr("defaultArnoldRenderOptions", "GIDiffuseDepth", 3)
    cfg.safe_set_attr("defaultArnoldRenderOptions", "GISpecularSamples", 2)
    cfg.safe_set_attr("defaultArnoldRenderOptions", "GISpecularDepth", 2)

    for old_imager in cmds.ls(type=["aiImagerDenoiserOidn", "aiImagerDenoiserOptix"]) or []:
        cmds.delete(old_imager)
    imager = None
    for itype in ("aiImagerDenoiserOidn", "aiImagerDenoiserOptix"):
        try:
            imager = cmds.shadingNode(itype, asUtility=True, name="Arnold_Denoiser_Imager")
            break
        except RuntimeError:
            continue
    if imager:
        cmds.connectAttr(f"{imager}.message", "defaultArnoldRenderOptions.imagers[0]", force=True)

    if cmds.objExists("Wireframe_AOV_Shader"):
        cmds.delete("Wireframe_AOV_Shader")
    wf = cmds.shadingNode("aiWireframe", asShader=True, name="Wireframe_AOV_Shader")
    cfg.safe_set_attr(wf, "edgeType", 1)
    cfg.safe_set_attr(wf, "lineWidth", 0.75)
    cfg.safe_set_attr(wf, "lineColor", 0.12, 0.11, 0.10, type="double3")
    cfg.safe_set_attr(wf, "fillColor", 0.88, 0.87, 0.85, type="double3")

    aov_iface = aovs.AOVInterface()
    existing_aov = aov_iface.getAOVNode("wireframe")
    aov_node = existing_aov if existing_aov else aov_iface.addAOV("wireframe").node
    cmds.connectAttr(f"{wf}.outColor", f"{aov_node}.defaultValue", force=True)


def _setup_hero_cameras(grp: str) -> list[str]:
    """Create 3 unobstructed Hero Cameras (disable default camera renderability)."""
    for def_cam in ("perspShape", "topShape", "frontShape", "sideShape"):
        cfg.safe_set_attr(def_cam, "renderable", 0)
        cfg.safe_set_attr(def_cam, "nearClipPlane", 2.0)
        cfg.safe_set_attr(def_cam, "farClipPlane", 12000.0)

    cam_specs = (
        ("Cam_Hero_Station_Main", (240.0, 172.0, 415.0), (-85.0, 195.0, -760.0), 20.0),
        ("Cam_Concourse_Vault_Wide", (440.0, 290.0, 860.0), (210.0, 295.0, -1400.0), 20.0),
        ("Cam_Detail_Train_Nose", (-22.0, 68.0, 465.0), (-248.0, 28.0, -35.0), 24.0),
    )
    cams: list[str] = []
    for cname, pos, target, focal in cam_specs:
        cam_xform, _ = cmds.camera(
            focalLength=focal,
            nearClipPlane=2.0,
            farClipPlane=12000.0,
            horizontalFilmAperture=1.417,
            verticalFilmAperture=0.797,
        )
        cam_xform = cfg.safe_parent(cam_xform, grp)
        cam_xform = cmds.rename(cam_xform, cname)
        cam_shape = cmds.listRelatives(cam_xform, shapes=True, fullPath=True)[0]
        cam_shape = cmds.rename(cam_shape, f"{cname}Shape")
        cfg.set_srt(cam_xform, pos=pos, rot=cfg.aim_rotation(pos, target))
        cfg.safe_set_attr(cam_shape, "renderable", 1)
        cfg.safe_set_attr(cam_shape, "displayFilmGate", 0)
        cfg.safe_set_attr(cam_shape, "displayResolution", 1)
        cams.append(cam_xform)
    return cams


def _apply_viewport_polish() -> None:
    cfg.safe_set_attr("hardwareRenderingGlobals", "multiSampleEnable", 1)
    cfg.safe_set_attr("hardwareRenderingGlobals", "multiSampleCount", 8)
    cfg.safe_set_attr("hardwareRenderingGlobals", "ssaoEnable", 1)
    cfg.safe_set_attr("hardwareRenderingGlobals", "ssaoRadius", 32.0)
    cfg.safe_set_attr("hardwareRenderingGlobals", "ssaoAmount", 1.15)
    cfg.safe_set_attr("hardwareRenderingGlobals", "lineAAEnable", 1)

    try:
        for pnl in cmds.getPanel(type="modelPanel") or []:
            cmds.modelEditor(pnl, edit=True, lights=False, displayLights="default", shadows=False)
    except RuntimeError:
        pass


def build_pass18_cameras_and_aovs(root: str) -> str:
    """Run Pass 18: 3 hero cameras, Arnold AOVs/OIDN & viewport polish."""
    with cfg.suspend_refresh():
        grp = cfg.ensure_group("Pass18_Cameras_GRP", root)
        _setup_arnold_options_and_aovs()
        _setup_hero_cameras(grp)
        _apply_viewport_polish()
        cfg.log("[Pass 18] Hero Cameras, Arnold AOVs/OIDN & Viewport Polish complete.")
        return grp


# ---------------------------------------------------------------------------
# Automated Geometry, Rail Grounding, Clearance & Shader Audit
# ---------------------------------------------------------------------------


def _bbox_overlap(bb_a: list[float], bb_b: list[float], tol: float = 0.2) -> bool:
    ox = min(bb_a[3], bb_b[3]) - max(bb_a[0], bb_b[0])
    oy = min(bb_a[4], bb_b[4]) - max(bb_a[1], bb_b[1])
    oz = min(bb_a[5], bb_b[5]) - max(bb_a[2], bb_b[2])
    return ox > tol and oy > tol and oz > tol


def audit_art_deco_station(root: str = cfg.SCENE_ROOT_NAME) -> dict[str, object]:
    """Verify world-root hygiene, shaders across all instances, rail wheel grounding, boarding gap & collisions."""
    errors: list[str] = []

    # 1. Zero orphaned transforms at world root outside ArtDecoStation_GRP
    allowed = {"persp", "top", "front", "side", root}
    orphans = [t for t in (cmds.ls(assemblies=True) or []) if t not in allowed]
    if orphans:
        errors.append(f"Orphaned world root assemblies: {orphans}")

    # 2. Zero visible meshes on initialShadingGroup or missing SG_* (allPaths=True)
    all_mesh_paths = cmds.ls(root, dag=True, allPaths=True, type="mesh", noIntermediate=True, long=True) or []
    init_members = set(cmds.sets("initialShadingGroup", query=True) or [])
    unshaded: list[str] = []
    missing_sg: list[str] = []
    for m in all_mesh_paths:
        if m.split("|")[-1] in init_members or m in init_members:
            unshaded.append(m)
        sgs = cmds.listSets(type=1, object=m) or []
        if not any(s.startswith("SG_") for s in sgs):
            missing_sg.append(m)
    if unshaded:
        errors.append(f"{len(unshaded)} mesh paths on initialShadingGroup: {unshaded[:4]}")
    if missing_sg:
        errors.append(f"{len(missing_sg)} mesh paths missing SG_* shader: {missing_sg[:4]}")

    # 3. Train wheels rest cleanly on RAIL_TOP_Y = -102.0 +/- 1.5 cm
    wheel_treads = cmds.ls("WheelTread_*", type="transform", allPaths=True, long=True) or []
    wheel_treads = [w for w in wheel_treads if "_Template_" not in w and "_TMPL" not in w]
    wheel_min_y = 999.0
    wheel_max_err = 0.0
    if wheel_treads:
        for w in wheel_treads:
            wbb = cmds.exactWorldBoundingBox(w)
            wheel_min_y = min(wheel_min_y, wbb[1])
            wheel_max_err = max(wheel_max_err, abs(wbb[1] - cfg.RAIL_TOP_Y))
        if wheel_max_err > 1.5:
            errors.append(f"Wheel tread minY deviation {wheel_max_err:.2f} cm > 1.5 cm from {cfg.RAIL_TOP_Y}!")
    else:
        errors.append("Missing train wheel tread meshes!")

    # 4. Train sides clear both platform lips (10-20 cm boarding gap, zero clipping)
    train_body_parts = cmds.ls("LeadCoach_LowerHull_*", "SecondCoach_SkirtPanel_*", type="transform", long=True) or []
    if train_body_parts:
        min_x = min(cmds.exactWorldBoundingBox(p)[0] for p in train_body_parts)
        max_x = max(cmds.exactWorldBoundingBox(p)[3] for p in train_body_parts)
        gap_l = round(min_x - cfg.PIT_X_L, 2)
        gap_r = round(cfg.PIT_X_R - max_x, 2)
        if not (10.0 <= gap_l <= 20.0) or not (10.0 <= gap_r <= 20.0):
            errors.append(f"Boarding gaps (L={gap_l} cm, R={gap_r} cm) outside 10-20 cm range!")
    else:
        gap_l, gap_r = 0.0, 0.0
        errors.append("Missing train hull body bounds for platform gap check.")

    # 5. All 16 columns connect solidly from Y=0.0 to Y=545.0, zero pylons clip columns or overhang pit lips
    cols = cmds.ls("Column_*_INST", type="transform", long=True) or []
    if len(cols) != 16:
        errors.append(f"Expected 16 columns, found {len(cols)}")
    for col in cols:
        cbb = cmds.exactWorldBoundingBox(col)
        if abs(cbb[1] - 0.0) > 1.0 or abs(cbb[4] - cfg.SPRING_Y) > 1.5:
            errors.append(f"Column {col} span Y=[{cbb[1]:.1f}, {cbb[4]:.1f}] expected [0.0, {cfg.SPRING_Y}]")

    pylons = cmds.ls("LightPylon_*_INST", type="transform", long=True) or []
    for pyl in pylons:
        pbb = cmds.exactWorldBoundingBox(pyl)
        # Check pit lip overhang (-430 and -90)
        if pbb[0] > -432.0 and pbb[3] < -88.0:
            errors.append(f"Pylon {pyl} overhangs pit!")
        if pbb[0] < cfg.PIT_X_L < pbb[3] or pbb[0] < cfg.PIT_X_R < pbb[3]:
            errors.append(f"Pylon {pyl} crosses platform edge X!")
        for col in cols:
            if _bbox_overlap(pbb, cmds.exactWorldBoundingBox(col), tol=0.5):
                errors.append(f"Pylon {pyl} overlaps column {col}!")

    # 6. Unique shapes & visible instance counts
    unique_shapes: list[str] = []
    seen_uuids: set[str] = set()
    for m in all_mesh_paths:
        uid = cmds.ls(m, uuid=True)[0]
        if uid not in seen_uuids:
            seen_uuids.add(uid)
            unique_shapes.append(m)

    visible_paths = [m for m in all_mesh_paths if "_Template" not in m and "_TMPL" not in m]
    unique_faces = cmds.polyEvaluate(unique_shapes, face=True) if unique_shapes else 0
    unique_tris = cmds.polyEvaluate(unique_shapes, triangle=True) if unique_shapes else 0
    instanced_faces = sum(cmds.polyEvaluate(m, face=True) for m in visible_paths)
    instanced_tris = sum(cmds.polyEvaluate(m, triangle=True) for m in visible_paths)

    report = {
        "errors": errors,
        "unique_mesh_shapes": len(unique_shapes),
        "visible_mesh_instances": len(visible_paths),
        "unique_faces": unique_faces,
        "unique_tris": unique_tris,
        "instanced_faces": instanced_faces,
        "instanced_tris": instanced_tris,
        "wheel_min_y_cm": round(wheel_min_y, 3),
        "boarding_gap_l_cm": gap_l,
        "boarding_gap_r_cm": gap_r,
    }

    print("=== ART DECO SUBWAY STATION AUDIT ===", flush=True)
    print(f"  Unique Mesh Shapes       : {report['unique_mesh_shapes']}", flush=True)
    print(f"  Visible Mesh Instances   : {report['visible_mesh_instances']}", flush=True)
    print(f"  Unique Faces / Tris      : {unique_faces} / {unique_tris}", flush=True)
    print(f"  Scene Instanced Faces    : {instanced_faces} / Tris: {instanced_tris}", flush=True)
    print(f"  Wheel Tread minY (-102.0): {report['wheel_min_y_cm']} cm", flush=True)
    print(f"  Boarding Gaps (10..20 cm): L={gap_l} cm, R={gap_r} cm", flush=True)
    print(f"  Audit Errors ({len(errors)})       : {errors if errors else 'NONE - ALL CHECKS PASSED'}", flush=True)
    return report


# ---------------------------------------------------------------------------
# Fast Arnold Verification Renderer (3 Hero Views)
# ---------------------------------------------------------------------------


def render_verification_views(
    output_dir: str,
    width: int = 768,
    height: int = 432,
    aa_samples: int = 2,
    include_wireframe: bool = False,
) -> dict[str, str]:
    """Render all 3 hero views with Arnold for fast visual verification & iteration."""
    os.makedirs(output_dir, exist_ok=True)
    cmds.loadPlugin("mtoa", quiet=True)
    cmds.setAttr("defaultRenderGlobals.currentRenderer", "arnold", type="string")

    prev_aa = cmds.getAttr("defaultArnoldRenderOptions.AASamples")
    prev_gi = cmds.getAttr("defaultArnoldRenderOptions.GIDiffuseSamples")
    prev_gi_d = cmds.getAttr("defaultArnoldRenderOptions.GIDiffuseDepth")
    prev_sp = cmds.getAttr("defaultArnoldRenderOptions.GISpecularSamples")
    prev_sp_d = cmds.getAttr("defaultArnoldRenderOptions.GISpecularDepth")
    prev_prefix = cmds.getAttr("defaultRenderGlobals.imageFilePrefix") or ""

    cfg.safe_set_attr("defaultArnoldRenderOptions", "AASamples", aa_samples)
    cfg.safe_set_attr("defaultArnoldRenderOptions", "GIDiffuseSamples", 1)
    cfg.safe_set_attr("defaultArnoldRenderOptions", "GIDiffuseDepth", 1)
    cfg.safe_set_attr("defaultArnoldRenderOptions", "GISpecularSamples", 1)
    cfg.safe_set_attr("defaultArnoldRenderOptions", "GISpecularDepth", 1)

    wf_aov = "aiAOV_wireframe"
    if not include_wireframe and cmds.objExists(wf_aov):
        cfg.safe_set_attr(wf_aov, "enabled", 0)

    cams = (
        ("Cam_Hero_Station_Main", "hero_station_main"),
        ("Cam_Concourse_Vault_Wide", "concourse_vault_wide"),
        ("Cam_Detail_Train_Nose", "detail_train_nose"),
    )
    outputs: dict[str, str] = {}
    for cam_name, tag in cams:
        for cn, _ in cams:
            cfg.safe_set_attr(f"{cn}Shape", "renderable", 1 if cn == cam_name else 0)
        prefix = os.path.join(output_dir, f"{tag}_<RenderPass>").replace("\\", "/")
        cmds.setAttr("defaultRenderGlobals.imageFilePrefix", prefix, type="string")
        cmds.arnoldRender(w=width, h=height, cam=cam_name)
        for rpass in ("beauty", "wireframe") if include_wireframe else ("beauty",):
            img_path = os.path.join(output_dir, f"{tag}_{rpass}.png")
            if os.path.exists(img_path):
                outputs[f"{tag}_{rpass}"] = img_path
                cfg.log(f"[Render] {cam_name} ({rpass}) -> {img_path}")

    for cn, _ in cams:
        cfg.safe_set_attr(f"{cn}Shape", "renderable", 1)
    if cmds.objExists(wf_aov):
        cfg.safe_set_attr(wf_aov, "enabled", 1)
    cfg.safe_set_attr("defaultArnoldRenderOptions", "AASamples", prev_aa)
    cfg.safe_set_attr("defaultArnoldRenderOptions", "GIDiffuseSamples", prev_gi)
    cfg.safe_set_attr("defaultArnoldRenderOptions", "GIDiffuseDepth", prev_gi_d)
    cfg.safe_set_attr("defaultArnoldRenderOptions", "GISpecularSamples", prev_sp)
    cfg.safe_set_attr("defaultArnoldRenderOptions", "GISpecularDepth", prev_sp_d)
    cmds.setAttr("defaultRenderGlobals.imageFilePrefix", prev_prefix, type="string")
    return outputs
