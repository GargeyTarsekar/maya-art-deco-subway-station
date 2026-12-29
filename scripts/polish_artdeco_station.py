"""Targeted Polish & Lookdev Upgrade Pass on Existing 1930s Art Deco Grand Subway Station.

Opens ``ArtDecoStation_Textured_Final.ma`` without rebuilding the station from scratch,
applies geometry, shader, lighting, and hero-camera upgrades, runs the full audit, saves
``ArtDecoStation_Polished_v02.ma``, and renders verification views for all 3 cameras.
"""

from __future__ import annotations

import math
import os
import sys

try:
    import maya.standalone

    maya.standalone.initialize(name="python")
except Exception:
    pass

import maya.cmds as cmds

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import _artdeco_config as cfg
import _artdeco_lookdev as ld
import _artdeco_materials as mats


SRC_SCENE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scenes", "ArtDecoStation_Textured_Final.ma")
DST_SCENE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scenes", "ArtDecoStation_Polished_v02.ma")
RENDER_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "renders", "polish_v02")

TRAIN_SHIFT_Z = -240.0  # Nose shifts from Z=+160.0 -> Z=-80.0


# ---------------------------------------------------------------------------
# Shader Graph Primitives (for Polish Shaders)
# ---------------------------------------------------------------------------


def _rebuild_surface_and_sg(mat_name: str, sg_name: str) -> tuple[str, str]:
    """Ensure shader + shadingEngine exist cleanly."""
    if cmds.objExists(sg_name):
        cmds.delete(sg_name)
    if cmds.objExists(mat_name):
        cmds.delete(mat_name)
    mat = cmds.shadingNode("aiStandardSurface", asShader=True, name=mat_name)
    sg = cmds.sets(renderable=True, noSurfaceShader=True, empty=True, name=sg_name)
    cmds.connectAttr(f"{mat}.outColor", f"{sg}.surfaceShader", force=True)
    return mat, sg


def _set_ramp_float_points(ramp_node: str, points: list[tuple[float, float, int]]) -> None:
    """Populate Maya/Arnold aiRampFloat curve points [(pos, val, interp), ...] and set type=custom."""
    cfg.safe_set_attr(ramp_node, "type", 0)  # 0='custom' so Arnold reads .input plug instead of UV v!
    for idx, (pos, val, interp) in enumerate(points):
        cmds.setAttr(f"{ramp_node}.ramp[{idx}].ramp_Position", pos)
        cmds.setAttr(f"{ramp_node}.ramp[{idx}].ramp_FloatValue", val)
        cmds.setAttr(f"{ramp_node}.ramp[{idx}].ramp_Interp", interp)


def _world_noise(
    name: str,
    scale: tuple[float, float, float],
    octaves: int = 4,
    distortion: float = 0.3,
    lacunarity: float = 2.0,
    color1: tuple[float, float, float] = (0.0, 0.0, 0.0),
    color2: tuple[float, float, float] = (1.0, 1.0, 1.0),
) -> str:
    if cmds.objExists(name):
        cmds.delete(name)
    n = cmds.shadingNode("aiNoise", asTexture=True, name=name)
    cfg.safe_set_attr(n, "coordSpace", 0)
    cfg.safe_set_attr(n, "octaves", octaves)
    cfg.safe_set_attr(n, "distortion", distortion)
    cfg.safe_set_attr(n, "lacunarity", lacunarity)
    cfg.safe_set_attr(n, "scale", scale[0], scale[1], scale[2], type="double3")
    cfg.safe_set_attr(n, "color1", color1[0], color1[1], color1[2], type="double3")
    cfg.safe_set_attr(n, "color2", color2[0], color2[1], color2[2], type="double3")
    return n


def _remap(name: str, plug: str, in0: float, in1: float, out0: float, out1: float) -> str:
    if cmds.objExists(name):
        cmds.delete(name)
    rv = cmds.shadingNode("remapValue", asUtility=True, name=name)
    cfg.safe_set_attr(rv, "inputMin", in0)
    cfg.safe_set_attr(rv, "inputMax", in1)
    cfg.safe_set_attr(rv, "outputMin", out0)
    cfg.safe_set_attr(rv, "outputMax", out1)
    cmds.connectAttr(plug, f"{rv}.inputValue", force=True)
    return rv


# ---------------------------------------------------------------------------
# Section 1 & 2: Train Shift, Retracted Visor, Cab Interior & Concourse Arch
# ---------------------------------------------------------------------------


def _shift_train_back() -> None:
    """Shift the entire 2-car express train and its attached lights by -240 cm along Z."""
    for node in ("LeadCoach", "Coupler_Gangway_GRP", "SecondCoach"):
        if cmds.objExists(node):
            cur_z = cmds.getAttr(f"{node}.translateZ")
            cmds.setAttr(f"{node}.translateZ", cur_z + TRAIN_SHIFT_Z)

    for lnode in (
        "Light_TrainCabin_00",
        "Light_TrainCabin_01",
        "Light_TrainHeadlight",
        "Light_TrainNose_SpecFill",
        "Light_TrainNose_TrackChand",
    ):
        if cmds.objExists(lnode):
            cur_z = cmds.getAttr(f"{lnode}.translateZ")
            cmds.setAttr(f"{lnode}.translateZ", cur_z + TRAIN_SHIFT_Z)

    cfg.log(f"[Polish 1] Shifted 2-car express train & train lights by {TRAIN_SHIFT_Z} cm (nose at Z=-80.0).")


def _build_retracted_roof_dome(lead_grp: str) -> None:
    """Retract the overhanging front roof brow ~16 cm, bevel leading lip & light cab interior."""
    old_roof = "LeadCoach_RoofDome_M_BrushedChrome_GEO"
    if cmds.objExists(old_roof):
        cmds.delete(old_roof)

    hw = cfg.TRAIN_W * 0.5  # 155.0
    y_base = 158.0
    y_crown = cfg.TRAIN_ROOF_Y  # 218.0
    z_end = -(cfg.COACH_LEN - 2.0)

    # Retracted front brow z_stations (-74.0 instead of -58.0; smooth 3-step chamfered leading lip)
    z_stations = (-74.0, -75.0, -77.5, -86.0, -110.0, -148.0, -198.0, -250.0, -640.0, -1040.0, z_end)
    w_scales = (0.74, 0.76, 0.79, 0.83, 0.90, 0.96, 0.99, 1.0, 1.0, 1.0, 1.0)
    h_scales = (0.58, 0.63, 0.70, 0.77, 0.87, 0.95, 0.99, 1.0, 1.0, 1.0, 1.0)

    arc_segs = 14
    rings: list[list[tuple[float, float, float]]] = []
    for zs, ws, hs in zip(z_stations, w_scales, h_scales):
        rx = hw * ws
        ry = (y_crown - y_base) * hs
        ring: list[tuple[float, float, float]] = []
        # Left (-rx) -> Crown (+Y) -> Right (+rx) so outward normals face +Y along -Z stations
        for i in range(arc_segs + 1):
            ang = math.pi * (1.0 - i / float(arc_segs))
            ring.append((rx * math.cos(ang), y_base + ry * math.sin(ang), zs))
        rings.append(ring)

    cfg.create_faceted_loft(
        "LeadCoach_RoofDome_M_BrushedChrome_GEO",
        rings,
        parent=lead_grp,
        cap_start=True,
        cap_end=True,
        soft_angle=55.0,
    )

    # Tuck chrome header bridge seamlessly into brow behind mullions & soften leading lip
    old_hdr = "LeadCoach_CabHeaderBridge_M_BrushedChrome_GEO"
    if cmds.objExists(old_hdr):
        cmds.delete(old_hdr)
    cfg.poly_box(
        "LeadCoach_CabHeaderBridge_M_BrushedChrome_GEO",
        (0.0, 150.5, -73.0),
        (152.0, 7.0, 20.0),
        parent=lead_grp,
        rot=(14.0, 0.0, 0.0),
        bevel=0.6,
    )

    # Align UpperBeaconPod & Lens cleanly onto retracted dome (-96 -> -102 local Z)
    for bnode in ("LeadCoach_UpperBeaconPod_M_BrushedChrome_GEO", "LeadCoach_UpperBeaconLens_M_Headlight_GEO"):
        if cmds.objExists(bnode):
            cur_z = cmds.getAttr(f"{bnode}.translateZ")
            cmds.setAttr(f"{bnode}.translateZ", cur_z - 6.0)

    # Sculpted illuminated Driver Cab Console visible clearly through 3-pane front windshield
    int_grp = "LeadCoach_InteriorCabin_GRP"
    if cmds.objExists(int_grp):
        for old in (
            "LeadCoach_CabDash_M_DarkBallast_GEO",
            "LeadCoach_CabDialPanel_M_EmissiveStep_GEO",
            "LeadCoach_CabLightDiffuser_M_PylonFrosted_GEO",
        ):
            if cmds.objExists(old):
                cmds.delete(old)
        cfg.poly_box("LeadCoach_CabDash_M_DarkBallast_GEO", (0.0, 86.0, -78.0), (144.0, 28.0, 28.0), parent=int_grp, bevel=0.8)
        cfg.poly_box("LeadCoach_CabDialPanel_M_EmissiveStep_GEO", (0.0, 102.0, -72.0), (96.0, 10.0, 6.0), parent=int_grp, rot=(-25.0, 0.0, 0.0), bevel=0.3)
        cfg.poly_box("LeadCoach_CabLightDiffuser_M_PylonFrosted_GEO", (0.0, 152.0, -112.0), (98.0, 4.0, 62.0), parent=int_grp, bevel=0.3)

    cfg.log("[Polish 2] Retracted LeadCoach front roof brow ~16 cm, bridged header & built glowing cab console.")


def _replace_concourse_portal_with_vault_tunnel(root: str) -> None:
    """Replace flat North concourse door at Z=-2600 with a deep vaulted stone arch tunnel (-2600..-4400)."""
    tun_grp = "Pass07_Tunnel_GRP"
    for victim in (
        "PortalWall_R_M_TileCream_GEO",
        "PortalDado_R_M_NeroMarble_GEO",
        "PortalGateFrame_R_M_Brass_GEO",
        "PortalGatePanel_R_M_NeroMarble_GEO",
        "PortalFrieze_R_M_Brass_GEO",
    ):
        if cmds.objExists(victim):
            cmds.delete(victim)

    conc_grp = cfg.ensure_group("ConcourseNorthArchTunnel_GRP", tun_grp)

    cx = 362.5            # Exact centerline of Vault_RightConcourse (X = +75..+650)
    a_arch = 212.0        # Opening X = +150.5 .. +574.5 (clear span 424 cm)
    y_spring = 340.0      # Vertical jamb top
    b_arch = 210.0        # Crown Y = 550.0 (fits cleanly beneath 710 vault)
    z_port = cfg.STATION_Z_MIN  # -2600.0
    z_end = -4400.0       # 1800 cm receding tunnel depth
    tun_len = abs(z_end - z_port)
    tun_zc = 0.5 * (z_port + z_end)

    # 1. Portal Masonry Flanking Piers & Upper Spandrel Wall sealing -78..+665 across Y=0..720
    # Track-side thick pier (X = -78 .. +150.5 -> seals cleanly outside TunnelBore inner wall X=-80!)
    cfg.poly_box("ConcPortalPier_L_M_CreamMarble_GEO", (36.25, 360.0, z_port - 22.0), (228.5, 720.0, 44.0), parent=conc_grp, bevel=0.8)
    cfg.poly_box("ConcPortalDado_L_M_NeroMarble_GEO", (36.75, 27.5, z_port - 20.0), (229.5, 55.0, 48.0), parent=conc_grp, bevel=0.6)
    # East wall flanking pier (X = +574.5 .. +665.0)
    cfg.poly_box("ConcPortalPier_R_M_CreamMarble_GEO", (620.0, 360.0, z_port - 22.0), (91.0, 720.0, 44.0), parent=conc_grp, bevel=0.8)
    cfg.poly_box("ConcPortalDado_R_M_NeroMarble_GEO", (620.0, 27.5, z_port - 20.0), (93.0, 55.0, 48.0), parent=conc_grp, bevel=0.6)

    # Curved Arch Spandrel filling X = +150.5..+574.5 above the arch up to Y = 720
    segs = 18
    sp_pts: list[tuple[float, float]] = [(cx + a_arch, 720.0), (cx - a_arch, 720.0)]
    for i in range(segs + 1):
        ang = math.pi * (1.0 - i / float(segs))
        sp_pts.append((cx + a_arch * math.cos(ang), y_spring + b_arch * math.sin(ang)))
    cfg.create_prism_extrude_z("Portal_ConcourseSpandrel_M_ArtDecoPlaster_GEO", sp_pts, z_port - 44.0, z_port, parent=conc_grp, soft_angle=35.0)

    # Sculpted Antique-Brass Portal Arch Molding & Art Deco Keystone
    arch_ring_pts: list[tuple[float, float]] = []
    for i in range(segs + 1):
        ang = math.pi * (i / float(segs))
        arch_ring_pts.append(((cx + a_arch * math.cos(ang)), y_spring + b_arch * math.sin(ang)))
    for i in range(segs, -1, -1):
        ang = math.pi * (i / float(segs))
        arch_ring_pts.append(((cx + (a_arch + 18.0) * math.cos(ang)), y_spring + (b_arch + 18.0) * math.sin(ang)))
    cfg.create_prism_extrude_z("Portal_ConcourseArchMold_M_Brass_GEO", arch_ring_pts, z_port - 6.0, z_port + 6.0, parent=conc_grp, soft_angle=32.0)
    cfg.poly_box("Portal_ConcourseKeystone_M_Brass_GEO", (cx, y_spring + b_arch + 8.0, z_port + 2.0), (34.0, 38.0, 14.0), parent=conc_grp, bevel=0.8)

    # Jamb upright brass pilasters & cornice frieze returns at Z=-2600
    for px in (cx - a_arch - 9.0, cx + a_arch + 9.0):
        cfg.poly_box(f"ConcPortalJambBrass_{int(px)}_M_Brass_GEO", (px, y_spring * 0.5, z_port + 3.0), (18.0, y_spring, 10.0), parent=conc_grp, bevel=0.5)
    for fx, fw in ((36.25, 228.0), (620.0, 90.0)):
        cfg.poly_box(f"ConcPortalFrieze_{int(fx)}_M_Brass_GEO", (fx, 447.5, z_port + 2.0), (fw, 88.0, 8.0), parent=conc_grp, bevel=0.4)

    # 2. Deep Receding Concourse Vaulted Tunnel Shell (Z = -2600 .. -4400)
    shell_pts: list[tuple[float, float]] = [
        (cx + a_arch, -15.0),
        (cx + a_arch, y_spring),
    ]
    for i in range(1, segs):
        ang = math.pi * (i / float(segs))
        shell_pts.append((cx + a_arch * math.cos(ang), y_spring + b_arch * math.sin(ang)))
    shell_pts.extend([
        (cx - a_arch, y_spring),
        (cx - a_arch, -15.0),
        (cx - a_arch - 32.0, -15.0),
        (cx - a_arch - 32.0, y_spring + 8.0),
    ])
    for i in range(segs, 0, -1):
        ang = math.pi * (i / float(segs))
        shell_pts.append((cx + (a_arch + 32.0) * math.cos(ang), y_spring + (b_arch + 32.0) * math.sin(ang)))
    shell_pts.extend([
        (cx + a_arch + 32.0, y_spring + 8.0),
        (cx + a_arch + 32.0, -15.0),
    ])
    cfg.create_prism_extrude_z("ConcTunnel_Shell_M_ArtDecoPlaster_GEO", shell_pts, z_end, z_port, parent=conc_grp, soft_angle=48.0)

    # Sealed dark stone bulkhead closing deep end at Z = -4400
    cfg.poly_box("ConcTunnel_EndSeal_M_DarkBallast_GEO", (cx, 280.0, z_end - 12.0), (490.0, 620.0, 24.0), parent=conc_grp, bevel=0.5)

    # Continuing Marble Floor & Dark Dado Bases inside receding concourse tunnel
    cfg.poly_box("ConcTunnel_Floor_M_CreamMarble_GEO", (cx, -6.0, tun_zc), (440.0, 12.0, tun_len), parent=conc_grp, bevel=0.2)
    for sx in (cx - a_arch + 24.0, cx + a_arch - 24.0):
        cfg.poly_box(f"ConcTunnel_FloorBorder_{int(sx)}_M_NeroMarble_GEO", (sx, 0.12, tun_zc), (22.0, 0.24, tun_len - 20.0), parent=conc_grp, bevel=0.05)
        cfg.poly_box(f"ConcTunnel_Dado_{int(sx)}_M_NeroMarble_GEO", (sx + (18.0 if sx > cx else -18.0), 27.5, tun_zc), (12.0, 55.0, tun_len), parent=conc_grp, bevel=0.4)
        cfg.poly_box(f"ConcTunnel_SpringMold_{int(sx)}_M_Brass_GEO", (sx + (14.0 if sx > cx else -14.0), y_spring, tun_zc), (10.0, 12.0, tun_len), parent=conc_grp, bevel=0.3)

    for di, dz in enumerate((-2880.0, -3360.0, -3840.0, -4240.0)):
        cfg.poly_box(f"ConcTunnel_Dia_{di}_M_NeroMarble_GEO", (cx, 0.13, dz), (170.0, 0.26, 170.0), parent=conc_grp, rot=(0.0, 45.0, 0.0), bevel=0.06)
        cfg.poly_box(f"ConcTunnel_DiaBrass_{di}_M_Brass_GEO", (cx, 0.17, dz), (86.0, 0.34, 86.0), parent=conc_grp, rot=(0.0, 45.0, 0.0), bevel=0.05)

    # Repeating Dark Ribbed Archways every 180 cm down the concourse bore
    rib_tmpl = cfg.ensure_group("ConcTunnelRib_TMPL", conc_grp)
    cmds.setAttr(f"{rib_tmpl}.visibility", 0)
    rpts: list[tuple[float, float]] = [(cx + a_arch, 0.0), (cx + a_arch, y_spring)]
    for i in range(1, 14):
        ang = math.pi * (i / 14.0)
        rpts.append((cx + a_arch * math.cos(ang), y_spring + b_arch * math.sin(ang)))
    rpts.extend([
        (cx - a_arch, y_spring),
        (cx - a_arch, 0.0),
        (cx - a_arch + 14.0, 0.0),
        (cx - a_arch + 14.0, y_spring),
    ])
    for i in range(13, 0, -1):
        ang = math.pi * (i / 14.0)
        rpts.append((cx + (a_arch - 14.0) * math.cos(ang), y_spring + (b_arch - 14.0) * math.sin(ang)))
    rpts.extend([(cx + a_arch - 14.0, y_spring), (cx + a_arch - 14.0, 0.0)])
    cfg.create_prism_extrude_z("ConcTunRibMesh_M_TrackSteel_GEO", rpts, -10.0, 10.0, parent=rib_tmpl, soft_angle=35.0)
    for ri, rz in enumerate(range(-2720, -4380, -180)):
        cfg.instance_template(rib_tmpl, f"ConcTunnelRib_{ri:02d}_INST", conc_grp, pos=(0.0, 0.0, float(rz)))

    cfg.log("[Polish 3] Replaced North concourse wall with 1800 cm deep vaulted arch tunnel (-2600..-4400).")


# ---------------------------------------------------------------------------
# Section 3 & 4: Subway-Tile Grid, Clock Dial, Polished Rails & Lighting Rig
# ---------------------------------------------------------------------------


def _upgrade_shaders() -> dict[str, str]:
    """Upgrade SG_Tile_SubwayCream (running-bond 22x10), SG_Emissive_ClockDial,
    SG_Glass_TrainClear, SG_Emissive_TrainHeadlight, and add SG_Rail_PolishedCrown."""
    cmds.loadPlugin("mtoa", quiet=True)

    # 1. Pure-Arnold World-Space Running-Bond 22 x 10 cm Procedural Brick Grid on SG_Tile_SubwayCream
    for old_node in cmds.ls("TileGrid_*", "SubwayTile_*") or []:
        if cmds.objExists(old_node):
            cmds.delete(old_node)
    mat_t, sg_t = _rebuild_surface_and_sg("MAT_Tile_SubwayCream", "SG_Tile_SubwayCream")

    # aiStateVector variable=3 outputs World Shading Point P=(X, Y, Z) natively in Arnold
    sv = cmds.shadingNode("aiStateVector", asUtility=True, name="TileGrid_WorldP")
    cfg.safe_set_attr(sv, "variable", 3)

    # xz = X + Z (works seamlessly across both Y-Z East/West walls and X-Y portal faces)
    add_xz_raw = cmds.shadingNode("aiAdd", asUtility=True, name="TileGrid_XZRaw")
    cmds.connectAttr(f"{sv}.outValueX", f"{add_xz_raw}.input1R", force=True)
    cmds.connectAttr(f"{sv}.outValueZ", f"{add_xz_raw}.input2R", force=True)

    # Offset coordinates cleanly positive (+20000 cm) so modulo never crosses zero sign flip
    add_pos = cmds.shadingNode("aiAdd", asUtility=True, name="TileGrid_PosShift")
    cmds.connectAttr(f"{add_xz_raw}.outColorR", f"{add_pos}.input1R", force=True)
    cmds.setAttr(f"{add_pos}.input2R", 20000.0)
    cmds.connectAttr(f"{sv}.outValueY", f"{add_pos}.input1G", force=True)
    cmds.setAttr(f"{add_pos}.input2G", 10000.0)

    # Row parity period: Y mod 20.0 cm -> [0..10) even row (+0), [10..20) odd row (+11.0 cm)
    mod_par = cmds.shadingNode("aiModulo", asUtility=True, name="TileGrid_ParityMod")
    cmds.connectAttr(f"{add_pos}.outColorG", f"{mod_par}.inputR", force=True)
    cmds.setAttr(f"{mod_par}.divisorR", 20.0)

    par_norm = cmds.shadingNode("aiMultiply", asUtility=True, name="TileGrid_ParityNorm")
    cmds.connectAttr(f"{mod_par}.outColorR", f"{par_norm}.input1R", force=True)
    cmds.setAttr(f"{par_norm}.input2R", 1.0 / 20.0)

    ramp_odd = cmds.shadingNode("aiRampFloat", asUtility=True, name="TileGrid_OddOffset")
    cmds.connectAttr(f"{par_norm}.outColorR", f"{ramp_odd}.input", force=True)
    _set_ramp_float_points(ramp_odd, [(0.0, 0.0, 0), (0.495, 0.0, 0), (0.50, 11.0, 0), (0.995, 11.0, 0)])

    add_u_stag = cmds.shadingNode("aiAdd", asUtility=True, name="TileGrid_UStaggered")
    cmds.connectAttr(f"{add_pos}.outColorR", f"{add_u_stag}.input1R", force=True)
    cmds.connectAttr(f"{ramp_odd}.outValue", f"{add_u_stag}.input2R", force=True)

    # Tile cell modulo: U mod 22.0 cm, V mod 10.0 cm -> normalized [0..1]
    mod_tile = cmds.shadingNode("aiModulo", asUtility=True, name="TileGrid_CellMod")
    cmds.connectAttr(f"{add_u_stag}.outColorR", f"{mod_tile}.inputR", force=True)
    cmds.connectAttr(f"{add_pos}.outColorG", f"{mod_tile}.inputG", force=True)
    cmds.setAttr(f"{mod_tile}.divisorR", 22.0)
    cmds.setAttr(f"{mod_tile}.divisorG", 10.0)

    norm_uv = cmds.shadingNode("aiMultiply", asUtility=True, name="TileGrid_CellNorm")
    cmds.connectAttr(f"{mod_tile}.outColorR", f"{norm_uv}.input1R", force=True)
    cmds.connectAttr(f"{mod_tile}.outColorG", f"{norm_uv}.input1G", force=True)
    cmds.setAttr(f"{norm_uv}.input2R", 1.0 / 22.0)
    cmds.setAttr(f"{norm_uv}.input2G", 1.0 / 10.0)

    mask_u = cmds.shadingNode("aiRampFloat", asUtility=True, name="TileGrid_MaskU")
    cmds.connectAttr(f"{norm_uv}.outColorR", f"{mask_u}.input", force=True)
    _set_ramp_float_points(
        mask_u,
        [(0.0, 0.0, 1), (0.036, 0.0, 1), (0.064, 1.0, 1), (0.936, 1.0, 1), (0.964, 0.0, 1), (1.0, 0.0, 1)],
    )

    mask_v = cmds.shadingNode("aiRampFloat", asUtility=True, name="TileGrid_MaskV")
    cmds.connectAttr(f"{norm_uv}.outColorG", f"{mask_v}.input", force=True)
    _set_ramp_float_points(
        mask_v,
        [(0.0, 0.0, 1), (0.075, 0.0, 1), (0.125, 1.0, 1), (0.875, 1.0, 1), (0.925, 0.0, 1), (1.0, 0.0, 1)],
    )

    tile_mask = cmds.shadingNode("aiMultiply", asUtility=True, name="TileGrid_FaceMask")
    cmds.connectAttr(f"{mask_u}.outValue", f"{tile_mask}.input1R", force=True)
    cmds.connectAttr(f"{mask_v}.outValue", f"{tile_mask}.input2R", force=True)

    # Ceramic face variation #CFC6B0 .. #E0D8C6 + darker warm-grey mortar grout #5A544A
    c_cer1 = cfg.hex_to_acescg("#CFC6B0")
    c_cer2 = cfg.hex_to_acescg("#E0D8C6")
    c_grout = cfg.hex_to_acescg("#5A544A")

    n_var = _world_noise("TileGrid_CerVar", (0.04, 0.08, 0.04), octaves=3, distortion=0.18, color1=c_cer1, color2=c_cer2)
    blend_col = cmds.shadingNode("blendColors", asUtility=True, name="TileGrid_ColBlend")
    cmds.connectAttr(f"{tile_mask}.outColorR", f"{blend_col}.blender", force=True)
    cmds.connectAttr(f"{n_var}.outColor", f"{blend_col}.color1", force=True)
    cfg.safe_set_attr(blend_col, "color2", c_grout[0], c_grout[1], c_grout[2], type="double3")

    ao = cmds.shadingNode("aiAmbientOcclusion", asShader=True, name="TileGrid_AO")
    cfg.safe_set_attr(ao, "samples", 4)
    cfg.safe_set_attr(ao, "farClip", 22.0)
    cfg.safe_set_attr(ao, "black", 0.66, 0.66, 0.66, type="double3")
    ao_m = cmds.shadingNode("aiMultiply", asUtility=True, name="TileGrid_AOMult")
    cmds.connectAttr(f"{blend_col}.output", f"{ao_m}.input1", force=True)
    cmds.connectAttr(f"{ao}.outColor", f"{ao_m}.input2", force=True)
    cmds.connectAttr(f"{ao_m}.outColor", f"{mat_t}.baseColor", force=True)

    # Roughness: grout=0.84, ceramic glaze=0.26..0.38
    rv_cer = _remap("TileGrid_CerRough", f"{n_var}.outColorR", 0.0, 1.0, 0.26, 0.38)
    blend_r = cmds.shadingNode("blendColors", asUtility=True, name="TileGrid_RoughBlend")
    cmds.connectAttr(f"{tile_mask}.outColorR", f"{blend_r}.blender", force=True)
    cmds.connectAttr(f"{rv_cer}.outValue", f"{blend_r}.color1R", force=True)
    cmds.setAttr(f"{blend_r}.color2R", 0.84)
    cmds.connectAttr(f"{blend_r}.outputR", f"{mat_t}.specularRoughness", force=True)

    # Coat only on ceramic tiles (0.25), zero on grout
    rv_coat = _remap("TileGrid_CoatMult", f"{tile_mask}.outColorR", 0.0, 1.0, 0.0, 0.25)
    cmds.connectAttr(f"{rv_coat}.outValue", f"{mat_t}.coat", force=True)
    cfg.safe_set_attr(mat_t, "base", 1.0)
    cfg.safe_set_attr(mat_t, "specular", 0.72)
    cfg.safe_set_attr(mat_t, "coatRoughness", 0.14)

    # Crisp recessed grout relief bump
    bump = cmds.shadingNode("aiBump2d", asUtility=True, name="TileGrid_Bump")
    cfg.safe_set_attr(bump, "bumpHeight", 0.34)
    cmds.connectAttr(f"{tile_mask}.outColorR", f"{bump}.bumpMap", force=True)
    cmds.connectAttr(f"{bump}.outValue", f"{mat_t}.normalCamera", force=True)

    # 2. Sharpen Station Clock Dial (SG_Emissive_ClockDial)
    mat_clk = "MAT_Emissive_ClockDial"
    if cmds.objExists(mat_clk):
        c_b = cfg.srgb_to_acescg(0.84, 0.75, 0.56)
        c_e = cfg.srgb_to_acescg(1.0, 0.90, 0.70)
        cfg.safe_set_attr(mat_clk, "base", 0.22)
        cfg.safe_set_attr(mat_clk, "baseColor", c_b[0], c_b[1], c_b[2], type="double3")
        cfg.safe_set_attr(mat_clk, "specular", 0.10)
        cfg.safe_set_attr(mat_clk, "specularRoughness", 0.60)
        cfg.safe_set_attr(mat_clk, "emission", 0.95)
        cfg.safe_set_attr(mat_clk, "emissionColor", c_e[0], c_e[1], c_e[2], type="double3")

    # 3. Clearer Cab/Coach Glass & Brighter Headlight/Roof Marker (emission = 22.0)
    mat_gl = "MAT_Glass_TrainClear"
    if cmds.objExists(mat_gl):
        c_t = cfg.srgb_to_acescg(0.86, 0.94, 0.90)
        cfg.safe_set_attr(mat_gl, "transmission", 0.90)
        cfg.safe_set_attr(mat_gl, "transmissionColor", c_t[0], c_t[1], c_t[2], type="double3")
        cfg.safe_set_attr(mat_gl, "opacity", 0.22, 0.22, 0.22, type="double3")
        cfg.safe_set_attr(mat_gl, "specular", 0.85)
        cfg.safe_set_attr(mat_gl, "coat", 0.25)

    mat_hl = "MAT_Emissive_TrainHeadlight"
    if cmds.objExists(mat_hl):
        c_hl = cfg.srgb_to_acescg(1.0, 0.90, 0.68)
        cfg.safe_set_attr(mat_hl, "emission", 22.0)
        cfg.safe_set_attr(mat_hl, "emissionColor", c_hl[0], c_hl[1], c_hl[2], type="double3")

    # 4. Dedicated Polished Running Surface Steel Shader for Track Rails
    mat_rl, sg_rl = _rebuild_surface_and_sg("MAT_Rail_PolishedCrown", "SG_Rail_PolishedCrown")
    c_r1 = cfg.hex_to_acescg("#5A626A")
    c_r2 = cfg.hex_to_acescg("#8C96A0")
    n_rl = _world_noise("RailCrown_Grain", (0.45, 0.45, 0.03), octaves=4, distortion=0.12, color1=c_r1, color2=c_r2)
    cmds.connectAttr(f"{n_rl}.outColor", f"{mat_rl}.baseColor", force=True)
    rv_rl = _remap("RailCrown_Rough", f"{n_rl}.outColorR", 0.0, 1.0, 0.18, 0.28)
    cmds.connectAttr(f"{rv_rl}.outValue", f"{mat_rl}.specularRoughness", force=True)
    cfg.safe_set_attr(mat_rl, "base", 1.0)
    cfg.safe_set_attr(mat_rl, "metalness", 0.92)
    cfg.safe_set_attr(mat_rl, "specular", 1.0)

    cfg.log("[Polish 4] Upgraded SG_Tile_SubwayCream (22x10 running-bond brick), ClockDial, TrainGlass, Headlight (22.0) & RailCrown.")
    return {"TileCream": sg_t, "RailCrown": sg_rl}


def _assign_upgraded_meshes(root: str, rail_sg: str) -> None:
    """Re-assign full PBR material library across any new meshes, then apply SG_Rail_PolishedCrown to steel rails."""
    lib = mats.build_pbr_material_library() if False else None  # noqa: E501 - preserve existing tuned shaders
    # Map existing SGs directly by _M_<Tag>_ naming convention so we don't overwrite upgraded TileCream / ClockDial
    sg_map: dict[str, str] = {
        "NeroMarble": "SG_Marble_NeroBlack",
        "CreamMarble": "SG_Marble_CreamVein",
        "Brass": "SG_Metal_AntiqueBrass",
        "ArtDecoPlaster": "SG_Ceiling_ArtDecoPlaster",
        "TileCream": "SG_Tile_SubwayCream",
        "BrushedChrome": "SG_Train_BrushedChrome",
        "EmeraldEnamel": "SG_Train_EmeraldEnamel",
        "Walnut": "SG_Wood_Walnut",
        "TrackSteel": "SG_Iron_TrackSteel",
        "DarkBallast": "SG_Track_DarkBallast",
        "TrainGlass": "SG_Glass_TrainClear",
        "PylonFrosted": "SG_Emissive_PylonFrosted",
        "ClockDial": "SG_Emissive_ClockDial",
        "Headlight": "SG_Emissive_TrainHeadlight",
        "EmissiveStep": "SG_Emissive_StepLight",
        "EmissiveNavRed": "SG_Emissive_SignalRed",
        "EmissiveNavGreen": "SG_Emissive_SignalGreen",
    }
    valid_sgs = {k: v for k, v in sg_map.items() if cmds.objExists(v)}
    mats.assign_pbr_materials_to_all_instances(root, valid_sgs)

    # Override SteelRail_* running rails onto polished crown steel
    rail_paths = [
        p
        for p in (cmds.ls(root, dag=True, allPaths=True, type="mesh", noIntermediate=True, long=True) or [])
        if "SteelRail_" in p.split("|")[-2]
    ]
    if rail_paths and cmds.objExists(rail_sg):
        cmds.sets(rail_paths, edit=True, forceElement=rail_sg)
        cfg.log(f"[Polish 4b] Assigned {rail_sg} across {len(rail_paths)} rail mesh paths.")


def _refine_lighting_rig() -> None:
    """Fix wall sconce hotspots, soften cove uplights, reveal cab/pit rails & cool concourse tunnel."""
    c_gold_interior = cfg.srgb_to_acescg(1.0, 0.78, 0.44)
    c_pit = cfg.srgb_to_acescg(0.85, 0.78, 0.65)
    c_cool = cfg.srgb_to_acescg(0.48, 0.60, 0.78)

    # 1. Eliminate Circular Sconce Reflection Blobs (inward 10 cm, aiRadius=16, aiSpecular=0.25, lower exposure)
    for sc in cmds.ls("Light_Sconce_*", type="transform") or []:
        shp = (cmds.listRelatives(sc, shapes=True, fullPath=True) or [None])[0]
        cur_x = cmds.getAttr(f"{sc}.translateX")
        if "_E_" in sc:
            cmds.setAttr(f"{sc}.translateX", cur_x - 10.0)
        elif "_W_" in sc:
            cmds.setAttr(f"{sc}.translateX", cur_x + 10.0)
        if shp:
            cfg.safe_set_attr(shp, "aiRadius", 16.0)
            cfg.safe_set_attr(shp, "aiSpecular", 0.25)
            cur_exp = cmds.getAttr(f"{shp}.aiExposure")
            cfg.safe_set_attr(shp, "aiExposure", max(13.1, cur_exp - 0.6))

    # 2. Clean Up Ceiling Coffer Hotspots (lift cleanly to Y=564 above Y=555 beam, soft spread=1.0, camera=0)
    for cv in cmds.ls("Light_Cove_*", type="transform") or []:
        shp = (cmds.listRelatives(cv, shapes=True, fullPath=True) or [None])[0]
        if "LeftVault" in cv:
            w_scale = 85.0
        elif "RightVault" in cv:
            w_scale = 140.0
        else:
            w_scale = 165.0
        cmds.setAttr(f"{cv}.translateY", 564.0)
        cmds.setAttr(f"{cv}.scaleX", w_scale)
        cmds.setAttr(f"{cv}.scaleY", 400.0)
        if shp:
            cfg.safe_set_attr(shp, "exposure", 15.6)
            cfg.safe_set_attr(shp, "aiSpread", 1.0)
            cfg.safe_set_attr(shp, "camera", 0.0)
            cfg.safe_set_attr(shp, "aiCamera", 0.0)

    # 3. Ensure Grand Station Clock doesn't get washed out by nearby Light_ConcourseWash_01
    if cmds.objExists("Light_ConcourseWash_01"):
        cmds.setAttr("Light_ConcourseWash_01.translateZ", -540.0)
        cfg.safe_set_attr("Light_ConcourseWash_01Shape", "aiExposure", 13.8)
    for wc in cmds.ls("Light_ConcourseWash_*", type="transform") or []:
        shp = (cmds.listRelatives(wc, shapes=True, fullPath=True) or [None])[0]
        if shp:
            cfg.safe_set_attr(shp, "aiSpecular", 0.35)

    # 4. Brighten Train Interior Cabin & Add Warm Driver Cab Key Light (glowing through windshield & side windows)
    for cl in cmds.ls("Light_TrainCabin_*", type="transform") or []:
        shp = (cmds.listRelatives(cl, shapes=True, fullPath=True) or [None])[0]
        if shp:
            cfg.safe_set_attr(shp, "color", c_gold_interior[0], c_gold_interior[1], c_gold_interior[2], type="double3")
            cfg.safe_set_attr(shp, "exposure", 17.3)
            cfg.safe_set_attr(shp, "camera", 0.0)
            cfg.safe_set_attr(shp, "aiCamera", 0.0)

    train_lights_grp = "Train_Lights_GRP"
    if cmds.objExists(train_lights_grp):
        if cmds.objExists("Light_TrainCab_Interior"):
            cmds.delete("Light_TrainCab_Interior")
        cab_x, cab_s = cfg.create_light_node("aiAreaLight", "Light_TrainCab_Interior", train_lights_grp)
        cfg.set_srt(cab_x, pos=(-260.0, 146.0, -178.0), rot=(-75.0, 0.0, 0.0), scale=(105.0, 62.0, 1.0))
        cfg.safe_set_attr(cab_s, "color", c_gold_interior[0], c_gold_interior[1], c_gold_interior[2], type="double3")
        cfg.safe_set_attr(cab_s, "intensity", 1.0)
        cfg.safe_set_attr(cab_s, "exposure", 17.6)
        cfg.safe_set_attr(cab_s, "aiSpread", 0.90)
        cfg.safe_set_attr(cab_s, "camera", 0.0)
        cfg.safe_set_attr(cab_s, "aiCamera", 0.0)

    # 5. Train Headlight spotLight pitch -12 deg across rails & crossties
    if cmds.objExists("Light_TrainHeadlight"):
        cfg.set_srt("Light_TrainHeadlight", pos=(-260.0, 12.0, -62.0), rot=(-12.0, 180.0, 0.0))
        cfg.safe_set_attr("Light_TrainHeadlightShape", "coneAngle", 48.0)
        cfg.safe_set_attr("Light_TrainHeadlightShape", "penumbraAngle", 22.0)
        cfg.safe_set_attr("Light_TrainHeadlightShape", "aiExposure", 18.8)

    # Shift Light_TrainNose_SpecFill to illuminate shifted nose Z=-80 cleanly
    if cmds.objExists("Light_TrainNose_SpecFill"):
        pos_sf = (-40.0, 140.0, 210.0)
        cfg.set_srt("Light_TrainNose_SpecFill", pos=pos_sf, rot=cfg.aim_rotation(pos_sf, (-255.0, 72.0, -105.0)))

    # 6. Reveal Bogie Wheels & Steel Crossties with Pit Linear Fills + Shifted Bogie Grazing Light
    if cmds.objExists("Light_Pit_BogieGrazing"):
        cfg.set_srt("Light_Pit_BogieGrazing", pos=(-135.0, -62.0, -155.0), rot=cfg.aim_rotation((-135.0, -62.0, -155.0), (-260.0, -82.0, -320.0)))
        cfg.safe_set_attr("Light_Pit_BogieGrazingShape", "exposure", 16.4)
        cfg.safe_set_attr("Light_Pit_BogieGrazingShape", "camera", 0.0)
        cfg.safe_set_attr("Light_Pit_BogieGrazingShape", "aiCamera", 0.0)

    light_root = "Pass16_Lighting_GRP"
    if cmds.objExists(light_root):
        for name, pos, target, exp_v in (
            ("Light_Pit_LinearFill_Fwd", (-118.0, -48.0, -120.0), (-260.0, -90.0, -290.0), 15.9),
            ("Light_Pit_LinearFill_Mid", (-118.0, -48.0, -560.0), (-260.0, -90.0, -560.0), 15.2),
        ):
            if cmds.objExists(name):
                cmds.delete(name)
            ax, ashp = cfg.create_light_node("aiAreaLight", name, light_root)
            cfg.set_srt(ax, pos=pos, rot=cfg.aim_rotation(pos, target), scale=(280.0, 42.0, 1.0))
            cfg.safe_set_attr(ashp, "color", c_pit[0], c_pit[1], c_pit[2], type="double3")
            cfg.safe_set_attr(ashp, "intensity", 1.0)
            cfg.safe_set_attr(ashp, "exposure", exp_v)
            cfg.safe_set_attr(ashp, "aiSpread", 0.90)
            cfg.safe_set_attr(ashp, "camera", 0.0)
            cfg.safe_set_attr(ashp, "aiCamera", 0.0)

        # Dual cool-slate depth lights inside the receding Right Concourse Arch Tunnel (Z=-2600..-4400)
        for old_ct in cmds.ls("Light_ConcourseTunnel_Cool*", "Light_Col5_BrassRim*") or []:
            if cmds.objExists(old_ct):
                cmds.delete(old_ct)
        for cl_name, cpos, ctgt, cexp in (
            ("Light_ConcourseTunnel_Cool_00", (362.5, 360.0, -2810.0), (362.5, 80.0, -3280.0), 18.1),
            ("Light_ConcourseTunnel_Cool_01", (362.5, 360.0, -3530.0), (362.5, 80.0, -4020.0), 17.8),
        ):
            ct_x, ct_s = cfg.create_light_node("aiAreaLight", cl_name, light_root)
            cfg.set_srt(ct_x, pos=cpos, rot=cfg.aim_rotation(cpos, ctgt), scale=(140.0, 90.0, 1.0))
            cfg.safe_set_attr(ct_s, "color", c_cool[0], c_cool[1], c_cool[2], type="double3")
            cfg.safe_set_attr(ct_s, "intensity", 1.0)
            cfg.safe_set_attr(ct_s, "exposure", cexp)
            cfg.safe_set_attr(ct_s, "aiSpread", 0.95)
            cfg.safe_set_attr(ct_s, "camera", 0.0)
            cfg.safe_set_attr(ct_s, "aiCamera", 0.0)

        # Soft warm gold rim bounce catching Column_R_05 inlaid brass flutes
        c5_x, c5_s = cfg.create_light_node("aiAreaLight", "Light_Col5_BrassRim", light_root)
        cfg.set_srt(c5_x, pos=(250.0, 220.0, 190.0), rot=cfg.aim_rotation((250.0, 220.0, 190.0), (75.0, 210.0, 0.0)), scale=(120.0, 160.0, 1.0))
        cfg.safe_set_attr(c5_s, "color", c_gold_interior[0], c_gold_interior[1], c_gold_interior[2], type="double3")
        cfg.safe_set_attr(c5_s, "intensity", 1.0)
        cfg.safe_set_attr(c5_s, "exposure", 14.8)
        cfg.safe_set_attr(c5_s, "aiSpread", 0.85)
        cfg.safe_set_attr(c5_s, "camera", 0.0)
        cfg.safe_set_attr(c5_s, "aiCamera", 0.0)

        if cmds.objExists("Light_Tunnel_CoolDepth"):
            cfg.safe_set_attr("Light_Tunnel_CoolDepthShape", "exposure", 16.8)

    # Confirm camera=0 on ALL aiAreaLights
    for al in cmds.ls(type="aiAreaLight") or []:
        cfg.safe_set_attr(al, "camera", 0.0)
        cfg.safe_set_attr(al, "aiCamera", 0.0)

    cfg.log("[Polish 5] Refined Sconce speculars, Cove hotspots, Train Cab/Headlight, Pit Linear Fills & Concourse Tunnel light.")


# ---------------------------------------------------------------------------
# Section 1 & 5: Camera Refinements, Clearance Audit & Render Verification
# ---------------------------------------------------------------------------


def _refine_cameras() -> None:
    """Reposition Cam_Hero_Station_Main (unobstructed past Bay 06) and Cam_Detail_Train_Nose (showing tracks & bogie)."""
    # Place Cam_Hero_Station_Main cleanly ahead of Column_R_06 (Z=480) & Pylon_R_06 (Z=522) along the
    # concourse line (X=205) so the full shifted train nose (Z=-80) and steel tracks occupy the left half,
    # pylons & Nero columns march cleanly down center-left, and the unobstructed suspended Clock + diamond
    # marble concourse + receding vaulted archway shine across the right half.
    hero_pos = (232.0, 175.0, 422.0)
    hero_tgt = (-16.0, 168.0, -820.0)
    if cmds.objExists("Cam_Hero_Station_Main"):
        cfg.set_srt("Cam_Hero_Station_Main", pos=hero_pos, rot=cfg.aim_rotation(hero_pos, hero_tgt))
        cfg.safe_set_attr("Cam_Hero_Station_MainShape", "focalLength", 18.0)

    # Detail close-up pulled back & lower at focalLength = 30 to frame full streamlined nose + steel rails/ties + front bogie
    det_pos = (-78.0, 50.0, 448.0)
    det_tgt = (-255.0, 24.0, -230.0)
    if cmds.objExists("Cam_Detail_Train_Nose"):
        cfg.set_srt("Cam_Detail_Train_Nose", pos=det_pos, rot=cfg.aim_rotation(det_pos, det_tgt))
        cfg.safe_set_attr("Cam_Detail_Train_NoseShape", "focalLength", 30.0)

    cfg.log("[Polish 6] Updated Cam_Hero_Station_Main & Cam_Detail_Train_Nose framing.")


def _check_hero_camera_clearance() -> list[str]:
    """Verify Cam_Hero_Station_Main does not intersect or get blocked by foreground columns or pylons."""
    issues: list[str] = []
    if not cmds.objExists("Cam_Hero_Station_Main"):
        return ["Missing Cam_Hero_Station_Main"]

    cpos = cmds.xform("Cam_Hero_Station_Main", query=True, worldSpace=True, translation=True)
    # Vector toward target (-16, 168, -820)
    dx, dz = -16.0 - cpos[0], -820.0 - cpos[2]
    dlen = math.hypot(dx, dz) or 1.0
    fx, fz = dx / dlen, dz / dlen

    for node in (cmds.ls("Column_*_INST", "LightPylon_*_INST", type="transform", long=True) or []):
        bb = cmds.exactWorldBoundingBox(node)
        cx = 0.5 * (bb[0] + bb[3])
        cz = 0.5 * (bb[2] + bb[5])
        vx, vz = cx - cpos[0], cz - cpos[2]
        along = vx * fx + vz * fz
        perp = abs(vx * (-fz) + vz * fx)
        # Flag only foreground obstructions right in front of the lens (0 < along < 360 cm and within central cone)
        if 0.0 < along < 360.0 and perp < 95.0:
            issues.append(f"Hero camera obstructed by {node} at dist={along:.1f} cm, perp={perp:.1f} cm")
    return issues


def run_polish() -> None:
    if not os.path.exists(SRC_SCENE):
        raise FileNotFoundError(f"Source scene not found: {SRC_SCENE}")

    cfg.log(f"Opening {SRC_SCENE} ...")
    cmds.file(SRC_SCENE, open=True, force=True)

    with cfg.suspend_refresh():
        _shift_train_back()
        _build_retracted_roof_dome("LeadCoach")
        _replace_concourse_portal_with_vault_tunnel(cfg.SCENE_ROOT_NAME)
        up_sgs = _upgrade_shaders()
        _assign_upgraded_meshes(cfg.SCENE_ROOT_NAME, up_sgs["RailCrown"])
        _refine_lighting_rig()
        _refine_cameras()

    # Reset Arnold final save settings (1920x1080 PNG, AA=5) before saving ArtDecoStation_Polished_v02.ma
    cfg.safe_set_attr("defaultResolution", "width", 1920)
    cfg.safe_set_attr("defaultResolution", "height", 1080)
    cfg.safe_set_attr("defaultArnoldRenderOptions", "AASamples", 5)
    cfg.safe_set_attr("defaultArnoldRenderOptions", "GIDiffuseSamples", 3)
    cfg.safe_set_attr("defaultArnoldRenderOptions", "GIDiffuseDepth", 3)
    cfg.safe_set_attr("defaultArnoldRenderOptions", "GISpecularSamples", 2)
    cfg.safe_set_attr("defaultArnoldRenderOptions", "GISpecularDepth", 2)

    report = ld.audit_art_deco_station(cfg.SCENE_ROOT_NAME)
    cam_issues = _check_hero_camera_clearance()
    if cam_issues:
        print(f"HERO CAMERA ISSUES: {cam_issues}", flush=True)
    else:
        print("  Hero Camera Clearance    : PASS (zero foreground obstructions)", flush=True)

    cmds.file(rename=DST_SCENE)
    cmds.file(save=True, type="mayaAscii", force=True)
    cfg.log(f"[Saved] {DST_SCENE}")

    # Render fast verification views at half-res AA=2 for visual inspection
    outs = ld.render_verification_views(RENDER_DIR, width=768, height=432, aa_samples=2, include_wireframe=False)
    print(f"Verification renders completed: {outs}", flush=True)


if __name__ == "__main__":
    run_polish()
