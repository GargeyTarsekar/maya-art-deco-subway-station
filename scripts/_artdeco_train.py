"""Passes 11-13: Hero 1930s Streamlined Art Deco Express Train (Lead Coach + Coupled 2nd Coach)."""

from __future__ import annotations

import math

import maya.cmds as cmds

import _artdeco_config as cfg


# ---------------------------------------------------------------------------
# Bogie Truck & Flanged Wheel Assembly (Exact Wheel Tread = Y = -102.0)
# ---------------------------------------------------------------------------


def _build_bogie_template(parent: str) -> str:
    """Create a 4-wheel cast-steel rail bogie truck with wheel treads resting dead-flat on Y=-102.0."""
    tmpl = cfg.ensure_group("TrainBogie_Template_GRP", parent)
    cmds.setAttr(f"{tmpl}.visibility", 0)

    r_w = cfg.WHEEL_RADIUS    # 42.0 cm
    y_ax = cfg.WHEEL_AXLE_Y   # -60.0 cm -> tread bottom sits at EXACT Y = -102.0!

    # 2 Axles spaced at Z = -105 and +105
    for ax_z, ax_lbl in ((-105.0, "F"), (105.0, "R")):
        # Steel axle shaft & differential bolster collar
        cfg.poly_cyl(f"BogieAxle_{ax_lbl}_M_TrackSteel_GEO", (0.0, y_ax, ax_z), 7.5, 178.0, parent=tmpl, axis=(1.0, 0.0, 0.0), sx=16, bevel=0.3)
        for sgn, side in ((-1.0, "L"), (1.0, "R")):
            wx = sgn * cfg.RAIL_HALF_GAUGE  # +/-72.0 -> aligns centered over rails (-332 and -188)
            # Outer running tread cylinder (R = 42.0 -> minY = -102.000 exactly!)
            cfg.poly_cyl(
                f"WheelTread_{ax_lbl}_{side}_M_TrackSteel_GEO",
                (wx, y_ax, ax_z),
                r_w,
                11.0,
                parent=tmpl,
                axis=(1.0, 0.0, 0.0),
                sx=32,
                bevel=0.4,
            )
            # Inner flanged rail-guide rim tucked safely inside rail gauge (|X|=64.5 < 67.6)
            cfg.poly_cyl(
                f"WheelFlange_{ax_lbl}_{side}_M_TrackSteel_GEO",
                (wx - sgn * 6.5, y_ax, ax_z),
                r_w + 3.2,
                2.4,
                parent=tmpl,
                axis=(1.0, 0.0, 0.0),
                sx=32,
                bevel=0.3,
            )
            # Recessed dish face & outer journal bearing housing
            cfg.poly_cyl(f"WheelHub_{ax_lbl}_{side}_M_TrackSteel_GEO", (wx + sgn * 6.5, y_ax, ax_z), 14.0, 6.0, parent=tmpl, axis=(1.0, 0.0, 0.0), sx=18, bevel=0.4)
            cfg.poly_box(f"JournalBox_{ax_lbl}_{side}_M_TrackSteel_GEO", (wx + sgn * 18.0, y_ax, ax_z), (18.0, 22.0, 22.0), parent=tmpl, bevel=1.0)

    # Twin Cast-Steel Equalizer Side Frames, Coil Spring Packs & Central Bolster
    for sgn, side in ((-1.0, "L"), (1.0, "R")):
        sx = sgn * 90.0
        cfg.poly_box(f"BogieSideFrame_{side}_M_TrackSteel_GEO", (sx, y_ax + 6.0, 0.0), (14.0, 22.0, 264.0), parent=tmpl, bevel=1.0)
        cfg.poly_box(f"BogieTopRail_{side}_M_TrackSteel_GEO", (sx, y_ax + 20.0, 0.0), (16.0, 10.0, 185.0), parent=tmpl, bevel=0.6)
        # Paired helical coil suspension springs in mid-frame bay
        for sp_z in (-16.0, 16.0):
            for sp_y in (-6.0, 0.0, 6.0):
                cfg.poly_torus(f"CoilSpring_{side}_{int(sp_z+20)}_{int(sp_y+10)}_M_TrackSteel_GEO", (sx, y_ax + 2.0 + sp_y, sp_z), 7.0, 2.2, parent=tmpl, sx=16, sy=8)

    # Transverse Bolster Beam carrying Coach Pivot Center
    cfg.poly_box("BogieBolster_M_TrackSteel_GEO", (0.0, y_ax + 12.0, 0.0), (188.0, 18.0, 48.0), parent=tmpl, bevel=1.0)
    cfg.poly_cyl("BogieCenterPin_M_TrackSteel_GEO", (0.0, y_ax + 26.0, 0.0), 20.0, 14.0, parent=tmpl, sx=20, bevel=0.6)
    return tmpl


# ---------------------------------------------------------------------------
# Streamlined 1930s Curve Math Helpers (Bullet Nose Plan: Z = 0..-210)
# ---------------------------------------------------------------------------


def _nose_plan_xz(phi: float, hw: float = 155.0, nose_l: float = 210.0) -> tuple[float, float]:
    """Parametric C1 elliptical nose contour for phi in [-pi/2 .. +pi/2], tip at (0, 0)."""
    return (hw * math.sin(phi), -nose_l * (1.0 - math.cos(phi)))


def _create_streamlined_nose_belt(
    name: str,
    y0: float,
    y1: float,
    hw: float,
    nose_l: float,
    z_end: float,
    z0_tilt: float,
    z1_tilt: float,
    parent: str,
) -> str:
    """Build a thick closed hollow-or-solid streamlined coach band curving smoothly around nose tip."""
    # Contour along side & nose: right rear (-1450) -> right side (-210) -> curve -> tip -> left side -> left rear
    n_arc = 16
    wall_t = 12.0
    outer_pts: list[tuple[float, float]] = [(hw, z_end)]
    for i in range(n_arc + 1):
        phi = math.pi * 0.5 - math.pi * (i / float(n_arc))
        x_p, z_p = _nose_plan_xz(phi, hw, nose_l)
        outer_pts.append((x_p, z_p))
    outer_pts.append((-hw, z_end))

    # Build thick inner wall 12 cm inside outer wall so window openings reveal real interior coach cabin!
    inner_pts: list[tuple[float, float]] = [(-(hw - wall_t), z_end)]
    for i in range(n_arc, -1, -1):
        phi = math.pi * 0.5 - math.pi * (i / float(n_arc))
        x_p, z_p = _nose_plan_xz(phi, hw - wall_t, max(20.0, nose_l - wall_t))
        inner_pts.append((x_p, z_p - wall_t * 0.85))
    inner_pts.append((hw - wall_t, z_end))

    ring_bot: list[tuple[float, float, float]] = []
    ring_top: list[tuple[float, float, float]] = []
    for x_p, z_p in outer_pts + inner_pts:
        # Optional slight nose aerodynamic rake on forward nose only (proportionally tapers near z=0)
        nose_w = max(0.0, 1.0 + z_p / max(1.0, nose_l))
        ring_bot.append((x_p, y0, z_p + z0_tilt * nose_w))
        ring_top.append((x_p, y1, z_p + z1_tilt * nose_w))

    # Loft bottom->top and cap bottom & top rings identically
    n = len(ring_bot)
    verts: list[tuple[float, float, float]] = ring_bot + ring_top
    faces: list[list[int]] = []
    for i in range(n):
        j = (i + 1) % n
        faces.append([i, j, n + j, n + i])
    # Top/bottom ring quads between outer_pts[k] and matching inner_pts[m-1-k]
    m = len(outer_pts)
    for k in range(m - 1):
        ok0, ok1 = k, k + 1
        ik0, ik1 = 2 * m - 1 - k, 2 * m - 1 - (k + 1)
        faces.append([ok1, ok0, ik0, ik1])               # bottom face
        faces.append([n + ok0, n + ok1, n + ik1, n + ik0])  # top face
    # Cap both rear ends at z_end
    faces.append([0, m + m - 1, n + m + m - 1, n + 0])
    faces.append([m, m - 1, n + m - 1, n + m])
    return cfg.create_mesh_openmaya(name, verts, faces, parent=parent, soft_angle=45.0)


def _build_streamlined_roof(name: str, hw: float, nose_l: float, z_end: float, y_base: float, y_crown: float, parent: str) -> str:
    """Create sleek curved stainless steel arched roof dome tapering cleanly down forward brow."""
    # Loft Z cross-sections from tip z=-58 back to z_end=-1450 with elliptical arched roof cross section
    z_stations = (-58.0, -90.0, -135.0, -185.0, -240.0, -640.0, -1040.0, z_end)
    n_arc = 14
    rise = y_crown - y_base
    rings: list[list[tuple[float, float, float]]] = []

    for zs in z_stations:
        # Smooth nose taper width & rise for forward section Z > -210
        if zs > -210.0:
            # Map z from -58..-210 to nose curve scale
            t = max(0.08, (-zs + 45.0) / 165.0)
            t = min(1.0, t)
            w_cur = hw * math.sqrt(t)
            r_cur = rise * (0.45 + 0.55 * math.sqrt(t))
        else:
            w_cur = hw
            r_cur = rise
        ring: list[tuple[float, float, float]] = []
        # Outer arch from right (+w_cur, y_base) to left (-w_cur, y_base)
        for i in range(n_arc + 1):
            ang = math.pi * (i / float(n_arc))
            ring.append((w_cur * math.cos(ang), y_base + r_cur * math.sin(ang), zs))
        # Flat/hollow ceiling soffit slightly recessed inside roof edge
        for i in range(n_arc - 1, 0, -1):
            ang = math.pi * (i / float(n_arc))
            ring.append(((w_cur - 12.0) * math.cos(ang), y_base + (r_cur - 12.0) * math.sin(ang), zs))
        rings.append(ring)

    return cfg.create_faceted_loft(name, rings, parent=parent, cap_start=True, cap_end=True, soft_angle=52.0)


# ---------------------------------------------------------------------------
# Reusable Coach Builder (Lead Nose Coach OR Flat-End 2nd Coupled Coach)
# ---------------------------------------------------------------------------


def _build_coach_body(name: str, is_lead: bool, bogie_tmpl: str, parent: str) -> str:
    """Build one complete 1450 cm Art Deco express train coach (local origin = front tip Z=0, back=-1450)."""
    coach_grp = cfg.ensure_group(name, parent)
    z_end = -cfg.COACH_LEN  # -1450.0
    hw = cfg.TRAIN_W * 0.5  # 155.0
    nose_l = 210.0 if is_lead else 12.0

    # 1. Heavy Steel Underframe Chassis + Twin 4-Wheel Bogie Trucks (wheels on RAIL_TOP_Y = -102.0)
    cfg.poly_box(f"{name}_ChassisFrame_M_TrackSteel_GEO", (0.0, -48.0, z_end * 0.5), (hw * 1.82, 18.0, cfg.COACH_LEN - 130.0), parent=coach_grp, bevel=1.0)
    # Under-car battery & compressor boxes tucked cleanly between bogies (-520..-920)
    for uz, uw in ((-540.0, 95.0), (-720.0, 110.0), (-910.0, 88.0)):
        cfg.poly_box(f"{name}_UnderEqBox_{abs(int(uz))}_M_TrackSteel_GEO", (0.0, -68.0, uz), (uw * 1.8, 28.0, 125.0), parent=coach_grp, bevel=1.0)

    cfg.instance_template(bogie_tmpl, f"{name}_Bogie_Fwd_INST", coach_grp, pos=(0.0, 0.0, -250.0))
    cfg.instance_template(bogie_tmpl, f"{name}_Bogie_Aft_INST", coach_grp, pos=(0.0, 0.0, -1240.0))

    # 2. Lower Skirt / Fluted Cowcatcher Bumper (Y = -86..-50) & Corrugated Chrome Belt (Y = -50..+54)
    if is_lead:
        # Angled forward-raked streamlined cowcatcher skirt apron clearing rails (Y=-86)
        _create_streamlined_nose_belt(f"{name}_Cowcatcher_M_BrushedChrome_GEO", -84.0, -50.0, hw * 0.96, 215.0, -235.0, 14.0, 0.0, coach_grp)
        _create_streamlined_nose_belt(f"{name}_LowerHull_M_BrushedChrome_GEO", -50.0, 54.0, hw, nose_l, z_end, 0.0, -16.0, coach_grp)

        # 10 Crisp Swept Horizontal Corrugated Brushed-Chrome Fluting Ribs wrapping continuously around nose!
        n_arc = 22
        for ri in range(10):
            ry = -43.0 + ri * 10.1
            rake_z = -16.0 * max(0.0, (ry + 50.0) / 104.0)
            path_pts: list[tuple[float, float, float]] = [(hw + 1.4, ry, z_end + 10.0)]
            for s in range(n_arc + 1):
                phi = math.pi * 0.5 - math.pi * (s / float(n_arc))
                px, pz = _nose_plan_xz(phi, hw + 1.4, nose_l + 1.4)
                nw = max(0.0, 1.0 + pz / nose_l)
                path_pts.append((px, ry, pz + rake_z * nw))
            path_pts.append((-(hw + 1.4), ry, z_end + 10.0))
            cfg.create_swept_tube(f"{name}_FluteRib_{ri:02d}_M_BrushedChrome_GEO", path_pts, radius=2.1, radial_segs=8, parent=coach_grp, cap_ends=True)

        # Upper Nose Hood Shield (Y = +54..+156, raked back into cab windshield) in Emerald Enamel
        _create_streamlined_nose_belt(f"{name}_NoseEmeraldBelt_M_EmeraldEnamel_GEO", 54.0, 92.0, hw, nose_l, -235.0, -16.0, -30.0, coach_grp)
        _create_streamlined_nose_belt(f"{name}_CabFrontAFrame_M_EmeraldEnamel_GEO", 92.0, 158.0, hw * 0.99, nose_l, -235.0, -30.0, -56.0, coach_grp)

        # Iconic Art Deco Center Nose Crest, Headlight Pod & Chrome Speed Wings
        crest_grp = cfg.ensure_group(f"{name}_NoseEmblem_GRP", coach_grp)
        # Tapered central stainless prow crest blade (-46 to +86)
        cfg.poly_box(f"{name}_CenterCrestFin_M_BrushedChrome_GEO", (0.0, 22.0, -2.0), (14.0, 128.0, 22.0), parent=crest_grp, rot=(-8.0, 0.0, 0.0), bevel=1.4)
        # Center protruding circular brass/chrome Art Deco Headlight housing (Y=+14, Z=+4)
        cfg.poly_cyl(f"{name}_HeadlightShell_M_BrushedChrome_GEO", (0.0, 12.0, -2.0), 19.5, 26.0, parent=crest_grp, axis=(0.0, 0.0, 1.0), sx=24, bevel=1.2)
        cfg.poly_torus(f"{name}_HeadlightRim_M_Brass_GEO", (0.0, 12.0, 10.5), 18.2, 2.2, parent=crest_grp, axis=(0.0, 0.0, 1.0), sx=24, sy=8)
        cfg.poly_cyl(f"{name}_HeadlightLens_M_Headlight_GEO", (0.0, 12.0, 11.2), 16.0, 2.5, parent=crest_grp, axis=(0.0, 0.0, 1.0), sx=22, bevel=0.3)

        # 3 Tapered horizontal Chrome Speed-Wing Trim Bars flanking the upper emerald shield
        for wi, wy in enumerate((58.0, 72.0, 86.0)):
            w_pts = []
            for s in range(13):
                phi = math.radians(-52.0 + s * (104.0 / 12.0))
                px, pz = _nose_plan_xz(phi, hw + 2.0, nose_l + 2.0)
                w_pts.append((px, wy, pz - 20.0 * max(0.0, 1.0 + pz / nose_l)))
            cfg.create_swept_tube(f"{name}_SpeedWing_{wi:02d}_M_BrushedChrome_GEO", w_pts, radius=2.4 - wi * 0.35, radial_segs=8, parent=crest_grp)

        # Sloped 3-Pane Front Cab Windshield Window Glazing + Center Mullions (Z = -26..-58, Y = 96..150)
        cfg.poly_box(f"{name}_CabWindshield_M_TrainGlass_GEO", (0.0, 124.0, -40.0), (144.0, 50.0, 4.0), parent=crest_grp, rot=(-28.0, 0.0, 0.0), bevel=0.2)
        for mx in (-38.0, 0.0, 38.0):
            cfg.poly_box(f"{name}_CabMullion_{int(mx+50)}_M_BrushedChrome_GEO", (mx, 124.0, -37.0), (4.5, 56.0, 6.0), parent=crest_grp, rot=(-28.0, 0.0, 0.0), bevel=0.3)

        # Curved Brushed-Chrome Streamlined Roof Dome + Upper Marker Headlight
        _build_streamlined_roof(f"{name}_RoofDome_M_BrushedChrome_GEO", hw, nose_l, z_end, 158.0, cfg.TRAIN_ROOF_Y, coach_grp)
        cfg.poly_cyl(f"{name}_UpperBeaconPod_M_BrushedChrome_GEO", (0.0, 206.0, -96.0), 11.5, 44.0, parent=crest_grp, axis=(0.0, 0.0, 1.0), rot=(-12.0, 0.0, 0.0), sx=18, bevel=1.5)
        cfg.poly_cyl(f"{name}_UpperBeaconLens_M_Headlight_GEO", (0.0, 210.0, -73.0), 8.5, 3.0, parent=crest_grp, axis=(0.0, 0.0, 1.0), rot=(-12.0, 0.0, 0.0), sx=16, bevel=0.2)

    else:
        # 2nd Coupled Coach: Straight body skirt & 10 continuous corrugated flutes from Z=0..-1450
        for sgn, side in ((-1.0, "L"), (1.0, "R")):
            cfg.poly_box(f"{name}_SkirtPanel_{side}_M_BrushedChrome_GEO", (sgn * (hw - 5.0), 2.0, z_end * 0.5), (10.0, 106.0, cfg.COACH_LEN), parent=coach_grp, bevel=0.8)
            for ri in range(10):
                ry = -43.0 + ri * 10.1
                cfg.poly_cyl(f"{name}_C2Flute_{side}_{ri:02d}_M_BrushedChrome_GEO", (sgn * (hw + 1.2), ry, z_end * 0.5), 2.1, cfg.COACH_LEN, parent=coach_grp, axis=(0.0, 0.0, 1.0), sx=8, bevel=0.2)
        # Straight arched brushed-chrome roof crown Y=158..218
        _build_streamlined_roof(f"{name}_C2RoofDome_M_BrushedChrome_GEO", hw, 24.0, z_end, 158.0, cfg.TRAIN_ROOF_Y, coach_grp)
        # End vestibule bulkhead plates at Z=0 and Z=z_end
        cfg.poly_box(f"{name}_EndWallF_M_BrushedChrome_GEO", (0.0, 75.0, -6.0), (hw * 1.9, 230.0, 12.0), parent=coach_grp, bevel=1.0)

    # 3. Coach Passenger Window Belt (Emphasized Pier Framing + Glass + Interior Cabin Seats & Warm Lights!)
    #    Main window wall span Z = -230 down to -1440 (Lead) or -10 down to -1440 (Coach 2)
    z_body_f = -230.0 if is_lead else -10.0
    z_body_b = z_end + 10.0
    body_len = abs(z_body_b - z_body_f)
    body_zc = 0.5 * (z_body_f + z_body_b)

    for sgn, side in ((-1.0, "L"), (1.0, "R")):
        wx_o = sgn * (hw - 4.0)  # X = +/-151 (15 cm from platform!)
        # Emerald lower window sill band (Y = 54..72) & header letterboard (Y = 138..158)
        cfg.poly_box(f"{name}_SillBand_{side}_M_EmeraldEnamel_GEO", (wx_o, 63.0, body_zc), (10.0, 18.0, body_len), parent=coach_grp, bevel=0.5)
        cfg.poly_box(f"{name}_HeadBand_{side}_M_EmeraldEnamel_GEO", (wx_o, 148.0, body_zc), (10.0, 20.0, body_len), parent=coach_grp, bevel=0.5)
        # Continuous crisp brushed-chrome beltline & cornice drip moldings bracketing emerald zone
        cfg.poly_box(f"{name}_BeltTrim_{side}_M_BrushedChrome_GEO", (sgn * (hw + 1.0), 54.0, body_zc), (3.5, 4.5, body_len), parent=coach_grp, bevel=0.3)
        cfg.poly_box(f"{name}_CorniceTrim_{side}_M_BrushedChrome_GEO", (sgn * (hw + 1.2), 158.0, body_zc), (4.0, 5.0, body_len), parent=coach_grp, bevel=0.3)

        # Recessed continuous clear tinted glass window band + vertical emerald piers & twin passenger doors
        cfg.poly_box(f"{name}_GlassStrip_{side}_M_TrainGlass_GEO", (sgn * (hw - 6.0), 105.0, body_zc), (2.2, 66.0, body_len - 16.0), parent=coach_grp, bevel=0.1)

        # Evenly spaced vertical emerald window piers & twin sliding passenger doors (every ~128 cm)
        pier_zs = []
        n_bays = 10
        for pi in range(n_bays + 1):
            pz = z_body_f - pi * (body_len / float(n_bays))
            pier_zs.append(pz)
            p_w = 24.0 if pi in (2, 7) else 34.0
            cfg.poly_box(f"{name}_WinPier_{side}_{pi:02d}_M_EmeraldEnamel_GEO", (wx_o, 105.0, pz), (10.5, 68.0, p_w), parent=coach_grp, bevel=0.6)
            cfg.poly_box(f"{name}_PierChrome_{side}_{pi:02d}_M_BrushedChrome_GEO", (sgn * (hw + 0.8), 105.0, pz), (2.2, 66.0, 5.5), parent=coach_grp, bevel=0.2)

        # Recessed brushed-steel & emerald sliding passenger doors at bays 2 and 7 (flush with platform height)
        for d_idx in (2, 7):
            dz = 0.5 * (pier_zs[d_idx] + pier_zs[d_idx + 1])
            cfg.poly_box(f"{name}_DoorLeaf_{side}_{d_idx}_M_BrushedChrome_GEO", (sgn * (hw - 7.0), 54.0, dz), (4.5, 198.0, 88.0), parent=coach_grp, bevel=0.5)
            cfg.poly_box(f"{name}_DoorMullion_{side}_{d_idx}_M_DarkBallast_GEO", (sgn * (hw - 4.2), 54.0, dz), (2.5, 194.0, 4.0), parent=coach_grp, bevel=0.2)

    # 4. Warm Illuminated Interior Passenger Cabin (visible cleanly through TrainGlass!)
    int_grp = cfg.ensure_group(f"{name}_InteriorCabin_GRP", coach_grp)
    cfg.poly_box(f"{name}_CabFloor_M_DarkBallast_GEO", (0.0, -34.0, z_end * 0.5), (275.0, 6.0, cfg.COACH_LEN - 120.0), parent=int_grp, bevel=0.2)
    cfg.poly_box(f"{name}_CabCeiling_M_CreamMarble_GEO", (0.0, 184.0, body_zc), (255.0, 6.0, body_len - 20.0), parent=int_grp, bevel=0.3)
    # Continuous glowing warm frosted ceiling strip luminaire running full length of car
    cfg.poly_box(f"{name}_CabLightStrip_M_PylonFrosted_GEO", (0.0, 180.0, body_zc), (24.0, 4.0, body_len - 80.0), parent=int_grp, bevel=0.2)
    # Paired rows of vintage walnut & emerald plush passenger benches facing each other along aisle
    seat_tmpl = cfg.ensure_group(f"{name}_SeatRow_TMPL", int_grp)
    cmds.setAttr(f"{seat_tmpl}.visibility", 0)
    for sx in (-86.0, 86.0):
        cfg.poly_box(f"SeatCushion_{int(sx+100)}_M_EmeraldEnamel_GEO", (sx, 14.0, 0.0), (84.0, 16.0, 42.0), parent=seat_tmpl, bevel=1.2)
        cfg.poly_box(f"SeatBack_{int(sx+100)}_M_Walnut_GEO", (sx, 48.0, 18.0), (84.0, 56.0, 10.0), parent=seat_tmpl, bevel=1.0)
    for si in range(9):
        sz = z_body_f - 70.0 - si * 128.0
        cfg.instance_template(seat_tmpl, f"{name}_SeatRow_{si:02d}_INST", int_grp, pos=(0.0, 0.0, sz))

    # Rear end diaphragm wall closing Coach 1 cleanly
    cfg.poly_box(f"{name}_RearWall_M_BrushedChrome_GEO", (0.0, 75.0, z_end + 6.0), (hw * 1.9, 230.0, 12.0), parent=coach_grp, bevel=1.0)
    return coach_grp


# ---------------------------------------------------------------------------
# Passes 11-13 Master Entrypoints
# ---------------------------------------------------------------------------


def build_pass11_to_13_express_train(root: str) -> str:
    """Build Hero Lead Coach (Z=+160..-1290) & Coupled 2nd Coach (Z=-1315..-2765) on X=-260 rails."""
    with cfg.suspend_refresh():
        train_grp = cfg.ensure_group("Pass11_13_ExpressTrain_GRP", root)
        bogie_tmpl = _build_bogie_template(train_grp)

        # Lead Streamlined Coach placed at (TRACK_X=-260.0, 0.0, +160.0)
        lead = _build_coach_body("LeadCoach", is_lead=True, bogie_tmpl=bogie_tmpl, parent=train_grp)
        cfg.set_srt(lead, pos=(cfg.TRACK_X, 0.0, cfg.TRAIN_NOSE_Z))

        # Flexible Ribbed Rubber Accordion Vestibule Diaphragm connecting Coach 1 & Coach 2 (Z = -1290..-1315)
        gang_grp = cfg.ensure_group("Coupler_Gangway_GRP", train_grp)
        for gi in range(4):
            gz = -1293.0 - gi * 6.5
            cfg.poly_box(f"VestibuleFold_{gi}_M_DarkBallast_GEO", (cfg.TRACK_X, 65.0, gz), (144.0, 210.0, 4.5), parent=gang_grp, bevel=0.6)
        cfg.poly_cyl("CouplerBar_M_TrackSteel_GEO", (cfg.TRACK_X, -52.0, -1302.5), 9.0, 32.0, parent=gang_grp, axis=(0.0, 0.0, 1.0), sx=12, bevel=0.4)

        # Second Coupled Coach extending smoothly into North tunnel (Z = -1315..-2765)
        c2_z_start = cfg.TRAIN_NOSE_Z - cfg.COACH_LEN - cfg.COACH_GAP  # -1315.0
        coach2 = _build_coach_body("SecondCoach", is_lead=False, bogie_tmpl=bogie_tmpl, parent=train_grp)
        cfg.set_srt(coach2, pos=(cfg.TRACK_X, 0.0, c2_z_start))

        cfg.log("[Passes 11-13] 2-Car 1930s Streamlined Chrome & Emerald Express Train built (wheels=-102.0).")
        return train_grp
