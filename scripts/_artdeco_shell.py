"""Passes 01-04: Platforms & Marble Floor Inlays, Track Pit & Rails, Nero Columns & Cove Cornices."""

from __future__ import annotations

import maya.cmds as cmds

import _artdeco_config as cfg


# ---------------------------------------------------------------------------
# Pass 01: Platforms, Recessed Track Pit & Geometric Art Deco Floor Inlays
# ---------------------------------------------------------------------------


def build_pass01_platforms_and_floors(root: str) -> str:
    """Create Left/Right platform slabs, recessed track pit walls, tactile lips & geometric marble inlays."""
    with cfg.suspend_refresh():
        grp = cfg.ensure_group("Pass01_Platforms_GRP", root)

        z_min = cfg.STATION_Z_MIN
        z_max = cfg.STATION_Z_MAX
        hall_len = z_max - z_min  # 3600.0
        hall_zc = 0.5 * (z_min + z_max)  # -800.0

        # 1. Track Pit Base Slab & Retaining Walls (Y = -155..-125, wall up to Y=0.0)
        pit_grp = cfg.ensure_group("TrackPit_Structure_GRP", grp)
        cfg.poly_box("Pit_Subfloor_M_DarkBallast_GEO", (cfg.TRACK_X, -142.0, -1600.0), (420.0, 34.0, 6200.0), parent=pit_grp, bevel=0.5)
        # Left pit retaining wall (X = -460..-430) & Right pit retaining wall (X = -90..-60)
        cfg.poly_box("PitWall_L_M_DarkBallast_GEO", (cfg.PIT_X_L - 18.0, -68.0, hall_zc), (36.0, 136.0, hall_len + 40.0), parent=pit_grp, bevel=0.8)
        cfg.poly_box("PitWall_R_M_DarkBallast_GEO", (cfg.PIT_X_R + 18.0, -68.0, hall_zc), (36.0, 136.0, hall_len + 40.0), parent=pit_grp, bevel=0.8)
        # Molded recessed pit pilasters/drainage ribs every 240 cm along pit walls
        for pz in range(int(z_min + 120), int(z_max), 240):
            for px, side in ((cfg.PIT_X_L + 3.0, "L"), (cfg.PIT_X_R - 3.0, "R")):
                cfg.poly_box(f"PitRib_{side}_{abs(pz)}_M_DarkBallast_GEO", (px, -62.0, float(pz)), (8.0, 120.0, 26.0), parent=pit_grp, bevel=0.5)

        # 2. Left Opposite Platform & Right Main Concourse Base Slabs (Y = -130..0.0)
        # Left platform: X = -890..-430 (460 wide), Right platform: X = -90..+650 (740 wide)
        bay_spans = [(-2600.0, -2400.0)]
        for i in range(len(cfg.COL_Z) - 1):
            bay_spans.append((cfg.COL_Z[i], cfg.COL_Z[i + 1]))
        bay_spans.append((960.0, 1000.0))

        # Continuous structural sub-deck beneath marble bays (prevents cracks between bays)
        cfg.poly_box("PlatSubDeck_L_M_DarkBallast_GEO", (-660.0, -66.0, hall_zc), (460.0, 128.0, hall_len), parent=grp, bevel=0.0)
        cfg.poly_box("PlatSubDeck_R_M_DarkBallast_GEO", (280.0, -66.0, hall_zc), (740.0, 128.0, hall_len), parent=grp, bevel=0.0)

        for idx, (bz0, bz1) in enumerate(bay_spans):
            zc = 0.5 * (bz0 + bz1)
            blen = (bz1 - bz0) - 0.8
            # Cream marble top deck segments flushing cleanly to exact Y = 0.0
            cfg.poly_box(f"PlatTop_L_{idx:02d}_M_CreamMarble_GEO", (-660.0, -6.0, zc), (459.5, 12.0, blen), parent=grp, bevel=0.3)
            cfg.poly_box(f"PlatTop_R_{idx:02d}_M_CreamMarble_GEO", (280.0, -6.0, zc), (739.5, 12.0, blen), parent=grp, bevel=0.3)

        # 3. Grooved Brass Tactile Safety Edge Strips along both track lips (+0.3 cm proud of Y=0.0)
        for sx, side in ((-451.0, "L"), (-69.0, "R")):
            for si in range(15):
                sz = -2480.0 + si * 240.0
                cfg.poly_box(f"TactileEdge_{side}_{si:02d}_M_Brass_GEO", (sx, 0.15, sz), (42.0, 0.30, 238.0), parent=grp, bevel=0.1)
                # Subtle dark Nero border trim immediately behind tactile strip
                nb_x = sx - 25.0 if side == "L" else sx + 25.0
                cfg.poly_box(f"TactileBorder_{side}_{si:02d}_M_NeroMarble_GEO", (nb_x, 0.12, sz), (8.0, 0.24, 238.0), parent=grp, bevel=0.08)

        # 4. Crisp Geometric Art Deco Inlaid Marble Concourse Medallions (7 bays on Right Concourse X=135..565, 7 on Left X=-845..-665)
        inlay_r_tmpl = cfg.ensure_group("ConcourseInlay_R_Template_GRP", grp)
        cmds.setAttr(f"{inlay_r_tmpl}.visibility", 0)
        # Grand Right Concourse medallion (local center at X=0, Y=0, Z=0 -> placed at X=+355.0)
        # Tier 1 (+0.22 cm): Outer Nero Black Marble frame border
        for sx in (-205.0, 205.0):
            cfg.poly_box(f"InlayOutSide_{int(sx+300)}_M_NeroMarble_GEO", (sx, 0.11, 0.0), (20.0, 0.22, 420.0), parent=inlay_r_tmpl, bevel=0.06)
        for sz in (-200.0, 200.0):
            cfg.poly_box(f"InlayOutEnd_{int(sz+300)}_M_NeroMarble_GEO", (0.0, 0.11, sz), (390.0, 0.22, 20.0), parent=inlay_r_tmpl, bevel=0.06)
        # Tier 2 (+0.28 cm): Inset Antique Brass key-frame trim lines
        for sx in (-182.0, 182.0):
            cfg.poly_box(f"InlayBrassSide_{int(sx+300)}_M_Brass_GEO", (sx, 0.14, 0.0), (4.5, 0.28, 376.0), parent=inlay_r_tmpl, bevel=0.05)
        for sz in (-180.0, 180.0):
            cfg.poly_box(f"InlayBrassEnd_{int(sz+300)}_M_Brass_GEO", (0.0, 0.14, sz), (360.0, 0.28, 4.5), parent=inlay_r_tmpl, bevel=0.05)
        # Tier 3 (+0.24 cm): Central Stepped Diamond & Chevron Nero/Cream/Brass Medallion
        cfg.poly_box("InlayDiamond_Outer_M_NeroMarble_GEO", (0.0, 0.12, 0.0), (210.0, 0.24, 210.0), parent=inlay_r_tmpl, rot=(0.0, 45.0, 0.0), bevel=0.08)
        cfg.poly_box("InlayDiamond_MidCream_M_CreamMarble_GEO", (0.0, 0.15, 0.0), (146.0, 0.30, 146.0), parent=inlay_r_tmpl, rot=(0.0, 45.0, 0.0), bevel=0.08)
        cfg.poly_box("InlayDiamond_BrassRing_M_Brass_GEO", (0.0, 0.18, 0.0), (96.0, 0.36, 96.0), parent=inlay_r_tmpl, rot=(0.0, 45.0, 0.0), bevel=0.08)
        cfg.poly_box("InlayDiamond_CoreNero_M_NeroMarble_GEO", (0.0, 0.20, 0.0), (80.0, 0.40, 80.0), parent=inlay_r_tmpl, rot=(0.0, 45.0, 0.0), bevel=0.08)
        cfg.poly_box("InlayDiamond_CenterStar_M_Brass_GEO", (0.0, 0.22, 0.0), (28.0, 0.44, 28.0), parent=inlay_r_tmpl, bevel=0.06)

        # Track-side runner bays (X = +12..+50 or flanking column aisle X=-42..+120 longitudinal Nero marble runners)
        inlay_grp = cfg.ensure_group("Floor_InlayBays_GRP", grp)
        for bi in range(len(cfg.COL_Z) - 1):
            bz_mid = 0.5 * (cfg.COL_Z[bi] + cfg.COL_Z[bi + 1])
            cfg.instance_template(inlay_r_tmpl, f"ConcourseInlay_R_{bi:02d}_INST", inlay_grp, pos=(355.0, 0.0, bz_mid))
            # Stepped diamond runner on Left Opposite Platform (X = -755.0)
            cfg.poly_box(f"LeftPlatDiamond_{bi:02d}_M_NeroMarble_GEO", (-755.0, 0.12, bz_mid), (135.0, 0.24, 135.0), parent=inlay_grp, rot=(0.0, 45.0, 0.0), bevel=0.08)
            cfg.poly_box(f"LeftPlatBrassDia_{bi:02d}_M_Brass_GEO", (-755.0, 0.16, bz_mid), (64.0, 0.32, 64.0), parent=inlay_grp, rot=(0.0, 45.0, 0.0), bevel=0.06)

        # Dark Nero longitudinal carpet runner between Right Column Row (X=75) and Track Pylons (X=-12)
        for bi in range(len(cfg.COL_Z) - 1):
            bz_mid = 0.5 * (cfg.COL_Z[bi] + cfg.COL_Z[bi + 1])
            cfg.poly_box(f"ColAisleRunner_R_{bi:02d}_M_NeroMarble_GEO", (25.0, 0.12, bz_mid), (28.0, 0.24, 340.0), parent=inlay_grp, bevel=0.08)

        cfg.log("[Pass 01] Platforms, Recessed Track Pit & Geometric Marble Inlays built.")
        return grp


# ---------------------------------------------------------------------------
# Pass 02: Track Ballast, Crossties, Swept Steel Rails & Third Rail
# ---------------------------------------------------------------------------


def build_pass02_track_and_rails(root: str) -> str:
    """Build track ballast bed, 98 instanced crossties, steel I-rails (top=-102.0) & third rail."""
    with cfg.suspend_refresh():
        grp = cfg.ensure_group("Pass02_Track_GRP", root)
        z_start = 940.0
        z_end = -4940.0
        track_len = z_start - z_end
        track_zc = 0.5 * (z_start + z_end)

        # 1. Ballast bed inside recessed trough (Y = -128..-122)
        cfg.poly_box("TrackBallast_Bed_M_DarkBallast_GEO", (cfg.TRACK_X, -125.0, track_zc), (295.0, 6.0, track_len), parent=grp, bevel=0.5)

        # 2. Reusable Crosstie + Twin Tie Plates Template (Tie top exact Y = -114.0)
        tie_tmpl = cfg.ensure_group("Crosstie_Template_GRP", grp)
        cmds.setAttr(f"{tie_tmpl}.visibility", 0)
        # Main creosote/concrete tie (Y = -126..-114 -> height 12, center -120)
        cfg.poly_box("CrosstieBody_M_DarkBallast_GEO", (0.0, -120.0, 0.0), (236.0, 12.0, 22.0), parent=tie_tmpl, bevel=0.6)
        for rx_o, rlbl in ((-cfg.RAIL_HALF_GAUGE, "L"), (cfg.RAIL_HALF_GAUGE, "R")):
            cfg.poly_box(f"TiePlate_{rlbl}_M_TrackSteel_GEO", (rx_o, -113.0, 0.0), (22.0, 2.0, 24.0), parent=tie_tmpl, bevel=0.2)
            # Clip bolts flanking rail foot
            for bx in (-8.0, 8.0):
                cfg.poly_box(f"TieClip_{rlbl}_{int(bx+20)}_M_TrackSteel_GEO", (rx_o + bx, -111.5, 0.0), (3.5, 2.5, 8.0), parent=tie_tmpl, bevel=0.1)

        ties_grp = cfg.ensure_group("Crossties_GRP", grp)
        z_cur = z_start
        ti = 0
        while z_cur >= z_end:
            cfg.instance_template(tie_tmpl, f"Crosstie_{ti:03d}_INST", ties_grp, pos=(cfg.TRACK_X, 0.0, z_cur))
            z_cur -= 60.0
            ti += 1

        # 3. Standard-Gauge Swept I-Profile Steel Rails (Base=-112.0, Crown TOP = EXACT -102.0!)
        # 2D profile in (x, y) around local (0, 0):
        rail_prof = [
            (-6.5, -112.0),
            (6.5, -112.0),
            (6.5, -110.2),
            (2.2, -109.2),
            (2.2, -105.0),
            (4.4, -104.2),
            (4.4, -102.0),
            (-4.4, -102.0),
            (-4.4, -104.2),
            (-2.2, -105.0),
            (-2.2, -109.2),
            (-6.5, -110.2),
        ]
        for sgn, side in ((-1.0, "L"), (1.0, "R")):
            rx = cfg.TRACK_X + sgn * cfg.RAIL_HALF_GAUGE
            cfg.create_prism_extrude_z(f"SteelRail_{side}_M_TrackSteel_GEO", rail_prof, z_end, z_start, parent=grp, soft_angle=25.0)
            cmds.setAttr(f"SteelRail_{side}_M_TrackSteel_GEO.translateX", rx)

        # 4. Elevated Insulated Third Rail along West pit wall (X = -405.0, Y = -98..-88)
        third_prof = [
            (-5.0, -98.0),
            (5.0, -98.0),
            (5.0, -88.0),
            (-5.0, -88.0),
        ]
        cfg.create_prism_extrude_z("ThirdRail_Bar_M_TrackSteel_GEO", third_prof, z_end, z_start, parent=grp, bevel=0.3)
        cmds.setAttr("ThirdRail_Bar_M_TrackSteel_GEO.translateX", cfg.THIRD_RAIL_X)
        # Overhead protective wooden/steel third-rail cover board + insulator pots every 240 cm
        cfg.poly_box("ThirdRail_Cover_M_DarkBallast_GEO", (cfg.THIRD_RAIL_X - 2.0, -84.0, track_zc), (18.0, 3.0, track_len), parent=grp, bevel=0.4)
        ins_tmpl = cfg.ensure_group("ThirdRailInsulator_TMPL", grp)
        cmds.setAttr(f"{ins_tmpl}.visibility", 0)
        cfg.poly_cyl("InsPot_M_CreamMarble_GEO", (0.0, -112.0, 0.0), 6.0, 22.0, parent=ins_tmpl, sx=12, bevel=0.5)
        cfg.poly_box("InsBracket_M_TrackSteel_GEO", (0.0, -99.5, 0.0), (14.0, 4.0, 12.0), parent=ins_tmpl, bevel=0.2)
        for ii, iz in enumerate(range(int(z_end + 120), int(z_start), 240)):
            cfg.instance_template(ins_tmpl, f"ThirdRailIns_{ii:02d}_INST", grp, pos=(cfg.THIRD_RAIL_X, 0.0, float(iz)))

        cfg.log(f"[Pass 02] Ballast, {ti} Crossties, Standard-Gauge Steel Rails (top=-102.0) & Third Rail built.")
        return grp


# ---------------------------------------------------------------------------
# Pass 03: Monumental Nero Black Marble & Fluted Brass Art Deco Columns
# ---------------------------------------------------------------------------


def build_pass03_columns(root: str) -> str:
    """Build 16 monumental Nero black marble & fluted antique brass Art Deco columns (Y=0..545)."""
    with cfg.suspend_refresh():
        grp = cfg.ensure_group("Pass03_Columns_GRP", root)
        col_tmpl = cfg.ensure_group("ArtDecoColumn_Template_GRP", grp)
        cmds.setAttr(f"{col_tmpl}.visibility", 0)

        w = cfg.COL_W  # 84.0 cm

        # 1. Stepped Cast-Brass Plinth (Y = 0..45)
        cfg.poly_box("ColPlinth_Low_M_Brass_GEO", (0.0, 10.0, 0.0), (w + 14.0, 20.0, w + 14.0), parent=col_tmpl, bevel=1.0)
        cfg.poly_box("ColPlinth_Mid_M_Brass_GEO", (0.0, 26.0, 0.0), (w + 8.0, 14.0, w + 8.0), parent=col_tmpl, bevel=0.8)
        cfg.poly_box("ColPlinth_Top_M_Brass_GEO", (0.0, 39.0, 0.0), (w + 3.0, 12.0, w + 3.0), parent=col_tmpl, bevel=0.6)

        # 2. Glossy Nero Black Marble Core Shaft (Y = 45..485, 84 x 84 cm)
        cfg.poly_box("ColShaft_Core_M_NeroMarble_GEO", (0.0, 265.0, 0.0), (w, 440.0, w), parent=col_tmpl, bevel=1.2)

        # Stepped corner Deco chamfer ribs in Brass up the edges of the marble shaft
        for sx in (-1.0, 1.0):
            for sz in (-1.0, 1.0):
                cfg.poly_box(
                    f"ColCornerBead_{int(sx+1)}_{int(sz+1)}_M_Brass_GEO",
                    (sx * (w * 0.5 - 1.5), 265.0, sz * (w * 0.5 - 1.5)),
                    (5.5, 434.0, 5.5),
                    parent=col_tmpl,
                    bevel=0.35,
                )

        # On all 4 shaft faces: 3 slender vertical fluted brass trim inlays + Art Deco chevron collar (Y=435..480)
        face_specs = (
            ("N", (0.0, 0.0, -(w * 0.5 + 0.6)), (0.0, 180.0, 0.0)),
            ("S", (0.0, 0.0, (w * 0.5 + 0.6)), (0.0, 0.0, 0.0)),
            ("E", ((w * 0.5 + 0.6), 0.0, 0.0), (0.0, 90.0, 0.0)),
            ("W", (-(w * 0.5 + 0.6), 0.0, 0.0), (0.0, -90.0, 0.0)),
        )
        for flbl, fpos, frot in face_specs:
            fgrp = cfg.ensure_group(f"ColFace_{flbl}_GRP", col_tmpl)
            cfg.set_srt(fgrp, pos=fpos, rot=frot)
            # 3 slender vertical brass ribs projecting 1.4 cm proud of marble face
            for rx_b in (-16.0, 0.0, 16.0):
                cfg.poly_box(f"ColFlute_{flbl}_{int(rx_b+30)}_M_Brass_GEO", (rx_b, 260.0, 0.4), (3.8, 410.0, 2.2), parent=fgrp, bevel=0.3)
            # Lower and upper Deco chevron/stepped frieze plaques
            cfg.poly_box(f"ColCollarBar_{flbl}_M_Brass_GEO", (0.0, 442.0, 0.8), (68.0, 8.0, 3.0), parent=fgrp, bevel=0.3)
            cfg.poly_box(f"ColCollarChev_{flbl}_M_Brass_GEO", (0.0, 460.0, 1.0), (26.0, 26.0, 2.8), parent=fgrp, rot=(0.0, 0.0, 45.0), bevel=0.3)
            cfg.poly_box(f"ColBaseChev_{flbl}_M_Brass_GEO", (0.0, 62.0, 0.8), (62.0, 6.0, 2.5), parent=fgrp, bevel=0.3)

        # 3. Grand Multi-Stepped Fluted Brass Capital (Y = 485..545.0, max half-w <= 48.5 cm clear of pylons!)
        cfg.poly_box("ColCap_Neck_M_Brass_GEO", (0.0, 492.0, 0.0), (w + 4.0, 14.0, w + 4.0), parent=col_tmpl, bevel=0.7)
        cfg.poly_box("ColCap_Bell_M_Brass_GEO", (0.0, 510.0, 0.0), (w + 9.0, 22.0, w + 9.0), parent=col_tmpl, bevel=1.0)
        cfg.poly_box("ColCap_Abacus_M_Brass_GEO", (0.0, 533.0, 0.0), (w + 13.0, 24.0, w + 13.0), parent=col_tmpl, bevel=1.2)
        # Capital flute ribs stepping up all 4 faces
        for flbl, fpos, frot in face_specs:
            cf = cfg.ensure_group(f"ColCapFlute_{flbl}_GRP", col_tmpl)
            cfg.set_srt(cf, pos=(fpos[0] * 1.05, 0.0, fpos[2] * 1.05), rot=frot)
            for cx_f in (-28.0, -14.0, 0.0, 14.0, 28.0):
                cfg.poly_box(f"CapFin_{flbl}_{int(cx_f+30)}_M_Brass_GEO", (cx_f, 515.0, 3.5), (4.5, 40.0, 6.0), parent=cf, bevel=0.3)

        # Instance across all 16 structural column coordinates (COL_X_L/R x 8 COL_Z bays)
        for col_x, row_lbl in ((cfg.COL_X_L, "L"), (cfg.COL_X_R, "R")):
            for bi, cz in enumerate(cfg.COL_Z):
                cfg.instance_template(col_tmpl, f"Column_{row_lbl}_{bi:02d}_INST", grp, pos=(col_x, 0.0, cz))

        cfg.log("[Pass 03] 16 Monumental Nero Marble & Fluted Brass Columns built (Y=0..545).")
        return grp


# ---------------------------------------------------------------------------
# Pass 04: Continuous Architrave Cornice Beams & Concealed Cove Uplight Ledges
# ---------------------------------------------------------------------------


def build_pass04_cornice_and_coves(root: str) -> str:
    """Build stepped longitudinal cornice girders & concealed upward cove ledges along Y=515..562."""
    with cfg.suspend_refresh():
        grp = cfg.ensure_group("Pass04_Cornice_GRP", root)

        z_min = cfg.STATION_Z_MIN - 20.0
        z_max = cfg.STATION_Z_MAX + 20.0
        beam_len = z_max - z_min
        beam_zc = 0.5 * (z_min + z_max)

        # Continuous stepped architrave beams spanning over Left/Right Columns + Outer Walls
        cornice_lines = (
            ("LeftWall", cfg.WALL_X_L + 22.0, 48.0, False),
            ("LeftCols", cfg.COL_X_L, 96.0, True),
            ("RightCols", cfg.COL_X_R, 96.0, True),
            ("RightWall", cfg.WALL_X_R - 22.0, 48.0, False),
        )
        for cname, cx, cw, two_sided in cornice_lines:
            # Lower architrave soffit resting squarely on column capitals Y = 545.0
            cfg.poly_box(f"CorniceBeam_{cname}_M_CreamMarble_GEO", (cx, 536.0, beam_zc), (cw, 36.0, beam_len), parent=grp, bevel=1.0)
            # Continuous antique-brass frieze trim band along lower cornice edge
            cfg.poly_box(f"CorniceBrassTrim_{cname}_M_Brass_GEO", (cx, 523.0, beam_zc), (cw + 8.0, 10.0, beam_len), parent=grp, bevel=0.5)
            # Upper cornice cap ledge + upward-facing cove trough lip masking lights from eye level!
            cfg.poly_box(f"CorniceTopCap_{cname}_M_ArtDecoPlaster_GEO", (cx, 558.0, beam_zc), (cw + 20.0, 12.0, beam_len), parent=grp, bevel=0.8)

            if two_sided:
                for sgn, sdir in ((-1.0, "W"), (1.0, "E")):
                    lip_x = cx + sgn * (cw * 0.5 + 16.0)
                    cfg.poly_box(f"CoveLip_{cname}_{sdir}_M_ArtDecoPlaster_GEO", (lip_x, 560.0, beam_zc), (10.0, 16.0, beam_len), parent=grp, bevel=0.6)
                    cfg.poly_box(f"CoveFloor_{cname}_{sdir}_M_Brass_GEO", (lip_x - sgn * 8.0, 553.0, beam_zc), (18.0, 4.0, beam_len), parent=grp, bevel=0.2)
            else:
                sgn = 1.0 if cx < 0 else -1.0
                lip_x = cx + sgn * (cw * 0.5 + 16.0)
                cfg.poly_box(f"CoveLip_{cname}_In_M_ArtDecoPlaster_GEO", (lip_x, 560.0, beam_zc), (10.0, 16.0, beam_len), parent=grp, bevel=0.6)
                cfg.poly_box(f"CoveFloor_{cname}_In_M_Brass_GEO", (lip_x - sgn * 8.0, 553.0, beam_zc), (18.0, 4.0, beam_len), parent=grp, bevel=0.2)

        cfg.log("[Pass 04] Stepped Cornice Girders & Concealed Uplight Cove Ledges built.")
        return grp
