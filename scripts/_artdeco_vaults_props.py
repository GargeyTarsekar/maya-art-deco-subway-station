"""Passes 05-10 & 14: Vaulted Ceilings, Subway-Tile Walls & Friezes, Tunnel Bore,
Tiered Light Pylons, Chandeliers & Station Clock, Benches & Step Lights."""

from __future__ import annotations

import math

import maya.cmds as cmds

import _artdeco_config as cfg


# ---------------------------------------------------------------------------
# Pass 05: Three-Bay Vaulted Geometric Art Deco Ceilings
# ---------------------------------------------------------------------------


def _build_vault_bay_template(name: str, a: float, b: float, bay_len: float, parent: str) -> str:
    """Create a 480 cm modular elliptical barrel vault bay with transverse ribs, coffers & medallions."""
    tmpl = cfg.ensure_group(name, parent)
    cmds.setAttr(f"{tmpl}.visibility", 0)
    hz = bay_len * 0.5  # 240.0

    # 1. Outer closed barrel shell (22 arc segments from theta = 0..180 deg, local origin (0, SPRING_Y, 0))
    segs = 22
    t_shell = 24.0
    shell_prof: list[tuple[float, float]] = []
    # Inner arc (right +a to left -a, counterclockwise in XY viewed from +Z)
    for i in range(segs + 1):
        ang = math.pi * (i / float(segs))
        shell_prof.append((a * math.cos(ang), b * math.sin(ang)))
    # Outer arc back from left to right
    for i in range(segs, -1, -1):
        ang = math.pi * (i / float(segs))
        shell_prof.append(((a + t_shell) * math.cos(ang), (b + t_shell) * math.sin(ang)))
    cfg.create_prism_extrude_z(f"{name}_Shell_M_ArtDecoPlaster_GEO", shell_prof, -hz, hz, parent=tmpl, soft_angle=55.0)

    # 2. Heavy Molded Transverse Arch Ribs at bay boundaries (Z = -hz+14 and +hz-14) + Brass highlight strip
    rib_in = 14.0
    rib_prof: list[tuple[float, float]] = []
    brass_prof: list[tuple[float, float]] = []
    for i in range(segs + 1):
        ang = math.pi * (i / float(segs))
        rib_prof.append(((a - rib_in) * math.cos(ang), (b - rib_in) * math.sin(ang)))
        brass_prof.append(((a - rib_in - 2.5) * math.cos(ang), (b - rib_in - 2.5) * math.sin(ang)))
    for i in range(segs, -1, -1):
        ang = math.pi * (i / float(segs))
        rib_prof.append(((a + 2.0) * math.cos(ang), (b + 2.0) * math.sin(ang)))
        brass_prof.append(((a - rib_in + 1.5) * math.cos(ang), (b - rib_in + 1.5) * math.sin(ang)))

    for z_rib, rlbl in ((-hz + 14.0, "N"), (0.0, "Mid"), (hz - 14.0, "S")):
        rw = 28.0 if rlbl != "Mid" else 16.0
        cfg.create_prism_extrude_z(f"{name}_ArchRib_{rlbl}_M_ArtDecoPlaster_GEO", rib_prof, z_rib - rw * 0.5, z_rib + rw * 0.5, parent=tmpl, soft_angle=35.0)
        cfg.create_prism_extrude_z(f"{name}_ArchBrass_{rlbl}_M_Brass_GEO", brass_prof, z_rib - 4.0, z_rib + 4.0, parent=tmpl, soft_angle=30.0)

    # 3. 3D Stepped Geometric Art Deco Diamond Coffers, Chevron Ribs & Crown Medallions in both sub-bays
    for sub_z in (-120.0, 120.0):
        # Place 5 radial geometric coffer panels along the vault arc (28, 56, 90, 124, 152 deg)
        for tidx, theta_deg in enumerate((28.0, 58.0, 90.0, 122.0, 152.0)):
            ang = math.radians(theta_deg)
            px = (a - 3.0) * math.cos(ang)
            py = (b - 3.0) * math.sin(ang)
            # Ellipse tangent (dx, dy) = (-a sin, b cos); surface normal inward faces curve center
            tx_v = -a * math.sin(ang)
            ty_v = b * math.cos(ang)
            tilt_z = math.degrees(math.atan2(ty_v, tx_v)) - 180.0
            cg = cfg.ensure_group(f"Coffer_{abs(int(sub_z))}_{tidx}_GRP", tmpl)
            cfg.set_srt(cg, pos=(px, py, sub_z), rot=(0.0, 0.0, tilt_z))
            w_p = min(98.0, a * 0.34)
            # Outer stepped plaster coffer ring & inner Deco chevron diamond with brass medallion
            cfg.poly_box(f"CofferStep_{tidx}_{abs(int(sub_z))}_M_ArtDecoPlaster_GEO", (0.0, -3.5, 0.0), (w_p, 7.0, 175.0), parent=cg, bevel=0.8)
            cfg.poly_box(f"CofferBrass_{tidx}_{abs(int(sub_z))}_M_Brass_GEO", (0.0, -6.5, 0.0), (w_p * 0.56, 3.0, 128.0), parent=cg, bevel=0.35)
            cfg.poly_box(f"CofferDiamond_{tidx}_{abs(int(sub_z))}_M_Brass_GEO", (0.0, -8.0, 0.0), (w_p * 0.44, 3.2, w_p * 0.44), parent=cg, rot=(0.0, 45.0, 0.0), bevel=0.3)

    return tmpl


def build_pass05_vaulted_ceilings(root: str) -> str:
    """Create all 3 parallel vaulted geometric Art Deco ceilings spanning Y=545 up to Y=720."""
    with cfg.suspend_refresh():
        grp = cfg.ensure_group("Pass05_VaultedCeilings_GRP", root)

        vault_specs = (
            ("LeftPlat", -742.5, 152.5, cfg.VAULT_CROWN_LEFT_Y - cfg.SPRING_Y),     # a=152.5, b=120 -> Y=665
            ("TrackCenter", cfg.TRACK_X, 335.0, cfg.VAULT_CROWN_TRACK_Y - cfg.SPRING_Y),  # a=335, b=175 -> Y=720
            ("RightConcourse", 362.5, 287.5, cfg.VAULT_CROWN_RIGHT_Y - cfg.SPRING_Y),     # a=287.5, b=165 -> Y=710
        )

        # 7 Main full-length 480 cm bays (Z_mid = -2160, -1680, -1200, -720, -240, +240, +720)
        for vname, vx, va, vb in vault_specs:
            v_tmpl = _build_vault_bay_template(f"Vault_{vname}_TMPL", va, vb, cfg.BAY_PITCH, grp)
            v_grp = cfg.ensure_group(f"Vault_{vname}_Bays_GRP", grp)
            for bi in range(len(cfg.COL_Z) - 1):
                bz_mid = 0.5 * (cfg.COL_Z[bi] + cfg.COL_Z[bi + 1])
                cfg.instance_template(v_tmpl, f"Vault_{vname}_{bi:02d}_INST", v_grp, pos=(vx, cfg.SPRING_Y, bz_mid))

            # North end bay cap (-2600..-2400 -> 200 cm slice) & South end cap (+960..+1000 -> 40 cm slice)
            n_tmpl = _build_vault_bay_template(f"Vault_{vname}_EndN_TMPL", va, vb, 200.0, grp)
            cfg.instance_template(n_tmpl, f"Vault_{vname}_EndN_INST", v_grp, pos=(vx, cfg.SPRING_Y, -2500.0))
            cfg.instance_template(n_tmpl, f"Vault_{vname}_EndS_INST", v_grp, pos=(vx, cfg.SPRING_Y, 980.0), scale=(1.0, 1.0, 0.22))

        cfg.log("[Pass 05] 3 Parallel Geometric Vaulted Art Deco Ceilings built (crowns Y=665..720).")
        return grp


# ---------------------------------------------------------------------------
# Pass 06: Glazed Subway-Tile Walls, Sculpted Gold Friezes & South Bulkhead
# ---------------------------------------------------------------------------


def _build_frieze_bay_template(parent: str) -> str:
    """Create a 410 cm wide 3D sculpted gold Art Deco bas-relief frieze panel (Y=400..495)."""
    tmpl = cfg.ensure_group("GoldFrieze_Template_GRP", parent)
    cmds.setAttr(f"{tmpl}.visibility", 0)

    # Recessed dark-bronze ground panel (face aligned locally along Z, rotated +/-90 deg at East/West walls)
    cfg.poly_box("FriezeBack_M_NeroMarble_GEO", (0.0, 447.5, -2.0), (406.0, 92.0, 6.0), parent=tmpl, bevel=0.5)
    # Top & bottom horizontal antique brass cornice borders
    for fy in (403.0, 492.0):
        cfg.poly_box(f"FriezeMold_{int(fy)}_M_Brass_GEO", (0.0, fy, 1.0), (410.0, 8.0, 6.0), parent=tmpl, bevel=0.4)

    # 3 Repeating sculpted geometric Art Deco rising sunburst medallions + fluted chevron fins
    for cx in (-130.0, 0.0, 130.0):
        # Stepped diamond frame
        cfg.poly_box(f"FriezeDia_{int(cx+200)}_M_Brass_GEO", (cx, 447.5, 2.0), (48.0, 48.0, 4.0), parent=tmpl, rot=(0.0, 0.0, 45.0), bevel=0.4)
        cfg.poly_box(f"FriezeBoss_{int(cx+200)}_M_Brass_GEO", (cx, 447.5, 3.8), (22.0, 22.0, 3.0), parent=tmpl, rot=(0.0, 0.0, 45.0), bevel=0.3)
        # 5 Fan-shaped sunburst rays projecting upward & outward
        for ang_deg in (-52.0, -26.0, 0.0, 26.0, 52.0):
            ang = math.radians(ang_deg)
            rx = cx + math.sin(ang) * 26.0
            ry = 447.5 + math.cos(ang) * 24.0
            cfg.poly_box(f"FriezeRay_{int(cx+200)}_{int(ang_deg+90)}_M_Brass_GEO", (rx, ry, 2.4), (5.5, 36.0, 3.2), parent=tmpl, rot=(0.0, 0.0, -ang_deg), bevel=0.2)
        # Separating tall stepped vertical gold flutes
        for sx in (-64.0, 64.0):
            cfg.poly_box(f"FriezeBar_{int(cx+sx+300)}_M_Brass_GEO", (cx + sx, 447.5, 2.2), (6.0, 74.0, 4.5), parent=tmpl, bevel=0.3)

    return tmpl


def build_pass06_walls_and_friezes(root: str) -> str:
    """Build West & East glazed subway-tile perimeter walls, pilasters, sculpted gold friezes & South wall."""
    with cfg.suspend_refresh():
        grp = cfg.ensure_group("Pass06_WallsAndFriezes_GRP", root)

        z_min = cfg.STATION_Z_MIN
        z_max = cfg.STATION_Z_MAX
        hall_len = z_max - z_min
        hall_zc = 0.5 * (z_min + z_max)

        frieze_tmpl = _build_frieze_bay_template(grp)

        # Wall Pilaster Template (width Z = 68 cm, Y = 0..520)
        pil_tmpl = cfg.ensure_group("WallPilaster_TMPL", grp)
        cmds.setAttr(f"{pil_tmpl}.visibility", 0)
        cfg.poly_box("WallPilBase_M_NeroMarble_GEO", (0.0, 27.5, 0.0), (14.0, 55.0, 76.0), parent=pil_tmpl, bevel=0.8)
        cfg.poly_box("WallPilShaft_M_CreamMarble_GEO", (0.0, 285.0, 0.0), (10.0, 465.0, 66.0), parent=pil_tmpl, bevel=0.8)
        cfg.poly_box("WallPilTrim_M_Brass_GEO", (3.5, 285.0, 0.0), (3.0, 455.0, 12.0), parent=pil_tmpl, bevel=0.3)
        cfg.poly_box("WallPilCap_M_Brass_GEO", (1.5, 508.0, 0.0), (14.0, 22.0, 74.0), parent=pil_tmpl, bevel=0.6)

        for wx, sgn_in, side in ((cfg.WALL_X_L, 1.0, "W"), (cfg.WALL_X_R, -1.0, "E")):
            wgrp = cfg.ensure_group(f"PerimeterWall_{side}_GRP", grp)
            rot_in_y = 90.0 if sgn_in > 0 else -90.0

            # Structural wall backing (thickness 36 cm behind interior wall line)
            cfg.poly_box(f"WallBacking_{side}_M_DarkBallast_GEO", (wx - sgn_in * 18.0, 275.0, hall_zc), (36.0, 560.0, hall_len + 40.0), parent=wgrp, bevel=0.0)
            # Continuous Nero Black Marble wainscot dado (Y = 0..55) & cap trim (Y = 55..62)
            cfg.poly_box(f"WallDado_{side}_M_NeroMarble_GEO", (wx + sgn_in * 2.0, 27.5, hall_zc), (8.0, 55.0, hall_len), parent=wgrp, bevel=0.6)
            cfg.poly_box(f"WallDadoTrim_{side}_M_Brass_GEO", (wx + sgn_in * 3.0, 58.0, hall_zc), (8.0, 6.0, hall_len), parent=wgrp, bevel=0.3)
            # Continuous border rail above tile bays (Y = 394..402)
            cfg.poly_box(f"WallFriezeBelt_{side}_M_NeroMarble_GEO", (wx + sgn_in * 2.5, 397.0, hall_zc), (8.0, 10.0, hall_len), parent=wgrp, bevel=0.4)

            # 8 Vertical Wall Pilasters aligned cleanly at COL_Z
            for pi, pz in enumerate(cfg.COL_Z):
                cfg.instance_template(pil_tmpl, f"WallPilaster_{side}_{pi:02d}_INST", wgrp, pos=(wx, 0.0, pz), rot=(0.0, 0.0 if sgn_in > 0 else 180.0, 0.0))

            # 7 Main Tile Bays + Gold Relief Frieze Panels + North bay (-2500)
            for bi in range(len(cfg.COL_Z) - 1):
                bz_mid = 0.5 * (cfg.COL_Z[bi] + cfg.COL_Z[bi + 1])
                # Glazed cream subway tile panel framed slightly proud
                cfg.poly_box(f"TileBay_{side}_{bi:02d}_M_TileCream_GEO", (wx + sgn_in * 1.0, 226.0, bz_mid), (4.0, 326.0, 404.0), parent=wgrp, bevel=0.4)
                # Nero black marble recessed decorative border strips at Y = 95 and Y = 365 inside tile field
                for y_st in (84.0, 368.0):
                    cfg.poly_box(f"TileStripe_{side}_{bi:02d}_{int(y_st)}_M_NeroMarble_GEO", (wx + sgn_in * 2.2, y_st, bz_mid), (3.0, 8.0, 394.0), parent=wgrp, bevel=0.2)
                # Sculpted 3D antique-gold Art Deco frieze panel (Y = 400..495)
                cfg.instance_template(frieze_tmpl, f"GoldFrieze_{side}_{bi:02d}_INST", wgrp, pos=(wx + sgn_in * 2.0, 0.0, bz_mid), rot=(0.0, rot_in_y, 0.0))

            # North end strip (-2580..-2440) tile & frieze filler
            cfg.poly_box(f"TileBay_N_{side}_M_TileCream_GEO", (wx + sgn_in * 1.0, 226.0, -2515.0), (4.0, 326.0, 150.0), parent=wgrp, bevel=0.4)
            cfg.instance_template(frieze_tmpl, f"GoldFrieze_N_{side}_INST", wgrp, pos=(wx + sgn_in * 2.0, 0.0, -2515.0), rot=(0.0, rot_in_y, 0.0), scale=(0.36, 1.0, 1.0))

        # South End Concourse Wall at Z = +1000.0 (closes off behind camera for realistic glass & marble reflections!)
        south_grp = cfg.ensure_group("SouthEndBulkhead_GRP", grp)
        cfg.poly_box("SouthWallMain_M_NeroMarble_GEO", (-120.0, 310.0, cfg.STATION_Z_MAX + 18.0), (1620.0, 860.0, 36.0), parent=south_grp, bevel=1.0)
        cfg.poly_box("SouthWall_TileInset_M_TileCream_GEO", (360.0, 240.0, cfg.STATION_Z_MAX + 2.0), (480.0, 340.0, 8.0), parent=south_grp, bevel=0.6)
        # Ornate bronze concourse exit gate & turnstile archway on South Right Concourse
        for gx in (210.0, 360.0, 510.0):
            cfg.poly_box(f"SouthGatePillar_{int(gx)}_M_Brass_GEO", (gx, 145.0, cfg.STATION_Z_MAX - 8.0), (24.0, 290.0, 24.0), parent=south_grp, bevel=0.8)
        cfg.poly_box("SouthGateHeader_M_Brass_GEO", (360.0, 298.0, cfg.STATION_Z_MAX - 10.0), (350.0, 36.0, 28.0), parent=south_grp, bevel=0.8)

        cfg.log("[Pass 06] Glazed Subway-Tile Walls, Gold Relief Friezes & South Concourse Bulkhead built.")
        return grp


# ---------------------------------------------------------------------------
# Pass 07: Deep Arched Tunnel Portal & Receding Subway Bore (Z = -2600..-5000)
# ---------------------------------------------------------------------------


def build_pass07_tunnel_portal_and_bore(root: str) -> str:
    """Build carved North tunnel portal arch (Z=-2600) & 2400 cm deep receding tunnel bore."""
    with cfg.suspend_refresh():
        grp = cfg.ensure_group("Pass07_Tunnel_GRP", root)
        z_port = cfg.STATION_Z_MIN  # -2600.0
        z_end = cfg.TUNNEL_Z_END    # -5000.0

        # 1. Monumental North Portal Bulkhead surrounding the Track Arch (X=-435..-85, crown Y=380)
        #    Left platform end wall (-910..-430) & Right concourse far bulkhead (-90..+670)
        cfg.poly_box("PortalWall_L_M_TileCream_GEO", (-665.0, 295.0, z_port - 16.0), (470.0, 620.0, 36.0), parent=grp, bevel=1.2)
        cfg.poly_box("PortalWall_R_M_TileCream_GEO", (290.0, 295.0, z_port - 16.0), (760.0, 620.0, 36.0), parent=grp, bevel=1.2)
        # Dark marble wainscot & decorative arched service alcove at far Right concourse end (X=+360, Z=-2600)
        cfg.poly_box("PortalDado_L_M_NeroMarble_GEO", (-665.0, 27.5, z_port - 2.0), (460.0, 55.0, 14.0), parent=grp, bevel=0.6)
        cfg.poly_box("PortalDado_R_M_NeroMarble_GEO", (290.0, 27.5, z_port - 2.0), (740.0, 55.0, 14.0), parent=grp, bevel=0.6)
        cfg.poly_box("PortalGateFrame_R_M_Brass_GEO", (360.0, 165.0, z_port + 2.0), (220.0, 310.0, 18.0), parent=grp, bevel=1.0)
        cfg.poly_box("PortalGatePanel_R_M_NeroMarble_GEO", (360.0, 155.0, z_port + 5.0), (186.0, 280.0, 12.0), parent=grp, bevel=0.6)
        # Gold frieze continuation across top of Right & Left North portal walls
        cfg.poly_box("PortalFrieze_R_M_Brass_GEO", (360.0, 448.0, z_port + 2.0), (500.0, 88.0, 12.0), parent=grp, bevel=0.6)
        cfg.poly_box("PortalFrieze_L_M_Brass_GEO", (-740.0, 448.0, z_port + 2.0), (260.0, 88.0, 12.0), parent=grp, bevel=0.6)

        # Arched opening over the track pit (X = -435..-85 -> center TRACK_X=-260, r_in=175, arch starts Y=195 -> crown Y=370!)
        # Build carved portal arch header cleanly from Y=195..735 around semicircular opening
        segs = 20
        r_in = 175.0
        y_spring_t = 195.0
        wall_prof: list[tuple[float, float]] = []
        arch_trim_prof: list[tuple[float, float]] = []
        # Inner cutout from right (+175, 195) counterclockwise to left (-175, 195)
        for i in range(segs + 1):
            ang = math.pi * (i / float(segs))
            wall_prof.append((cfg.TRACK_X + r_in * math.cos(ang), y_spring_t + r_in * math.sin(ang)))
            arch_trim_prof.append((cfg.TRACK_X + (r_in - 6.0) * math.cos(ang), y_spring_t + (r_in - 6.0) * math.sin(ang)))
        for i in range(segs, -1, -1):
            ang = math.pi * (i / float(segs))
            arch_trim_prof.append((cfg.TRACK_X + (r_in + 26.0) * math.cos(ang), y_spring_t + (r_in + 26.0) * math.sin(ang)))

        # Close portal spandrel wall cleanly from arch curve up to ceiling vault (Y=735, X=-440..-80)
        wall_prof.extend([(-440.0, 195.0), (-440.0, 735.0), (-80.0, 735.0), (-80.0, 195.0)])
        cfg.create_prism_extrude_z("Portal_TrackSpandrel_M_ArtDecoPlaster_GEO", wall_prof, z_port - 40.0, z_port + 8.0, parent=grp, soft_angle=35.0)
        cfg.create_prism_extrude_z("Portal_ArchMolding_M_Brass_GEO", arch_trim_prof, z_port - 8.0, z_port + 16.0, parent=grp, soft_angle=35.0)
        # Carved Art Deco Keystone at top of tunnel mouth arch (Y=370..418)
        cfg.poly_box("Portal_Keystone_M_Brass_GEO", (cfg.TRACK_X, 386.0, z_port + 14.0), (48.0, 62.0, 26.0), parent=grp, bevel=1.2)

        # 2. Deep Receding Subway Tunnel Bore (Z = -2600..-5000, arched vault profile over TRACK_X)
        tun_len = abs(z_end - z_port)  # 2400.0
        tun_zc = 0.5 * (z_port + z_end)  # -3800.0
        tun_prof: list[tuple[float, float]] = [
            (cfg.TRACK_X + 180.0, -140.0),
            (cfg.TRACK_X + 180.0, 195.0),
        ]
        for i in range(1, segs):
            ang = math.pi * (i / float(segs))
            tun_prof.append((cfg.TRACK_X + 180.0 * math.cos(ang), 195.0 + 180.0 * math.sin(ang)))
        tun_prof.extend([
            (cfg.TRACK_X - 180.0, 195.0),
            (cfg.TRACK_X - 180.0, -140.0),
            (cfg.TRACK_X - 215.0, -140.0),
            (cfg.TRACK_X - 215.0, 205.0),
        ])
        for i in range(segs, 0, -1):
            ang = math.pi * (i / float(segs))
            tun_prof.append((cfg.TRACK_X + 215.0 * math.cos(ang), 205.0 + 215.0 * math.sin(ang)))
        tun_prof.extend([
            (cfg.TRACK_X + 215.0, 205.0),
            (cfg.TRACK_X + 215.0, -140.0),
        ])
        cfg.create_prism_extrude_z("TunnelBore_Shell_M_DarkBallast_GEO", tun_prof, z_end, z_port, parent=grp, soft_angle=50.0)
        # Black rear end cap sealing deep tunnel at Z = -5000
        cfg.poly_box("Tunnel_EndSeal_M_DarkBallast_GEO", (cfg.TRACK_X, 130.0, z_end - 12.0), (440.0, 560.0, 24.0), parent=grp, bevel=0.5)

        # Instanced Cast-Concrete/Steel Tunnel Liner Arch Ribs spaced every 160 cm down the bore
        rib_tmpl = cfg.ensure_group("TunnelRib_Template_GRP", grp)
        cmds.setAttr(f"{rib_tmpl}.visibility", 0)
        rib_pts = [
            (cfg.TRACK_X + 178.0, -125.0),
            (cfg.TRACK_X + 178.0, 195.0),
        ]
        for i in range(1, 16):
            ang = math.pi * (i / 16.0)
            rib_pts.append((cfg.TRACK_X + 178.0 * math.cos(ang), 195.0 + 178.0 * math.sin(ang)))
        rib_pts.extend([
            (cfg.TRACK_X - 178.0, 195.0),
            (cfg.TRACK_X - 178.0, -125.0),
            (cfg.TRACK_X - 162.0, -125.0),
            (cfg.TRACK_X - 162.0, 195.0),
        ])
        for i in range(15, 0, -1):
            ang = math.pi * (i / 16.0)
            rib_pts.append((cfg.TRACK_X + 162.0 * math.cos(ang), 195.0 + 162.0 * math.sin(ang)))
        rib_pts.extend([
            (cfg.TRACK_X + 162.0, 195.0),
            (cfg.TRACK_X + 162.0, -125.0),
        ])
        cfg.create_prism_extrude_z("TunnelRibMesh_M_TrackSteel_GEO", rib_pts, -12.0, 12.0, parent=rib_tmpl, soft_angle=35.0)
        for ri, rz in enumerate(range(-2720, -4960, -160)):
            cfg.instance_template(rib_tmpl, f"TunnelRib_{ri:02d}_INST", grp, pos=(0.0, 0.0, float(rz)))

        # Longitudinal tunnel utility cables & distant railway signal boxes (glowing red/green aspects)
        for sgn, side in ((-1.0, "L"), (1.0, "R")):
            for cy in (45.0, 75.0, 105.0):
                cfg.poly_cyl(f"TunnelCable_{side}_{int(cy)}_M_TrackSteel_GEO", (cfg.TRACK_X + sgn * 168.0, cy, tun_zc), 2.8, tun_len - 40.0, parent=grp, axis=(0.0, 0.0, 1.0), sx=8, bevel=0.0)

        for sig_idx, (sz, scol) in enumerate(((-3150.0, "EmissiveStep"), (-3950.0, "EmissiveNavRed"), (-4550.0, "EmissiveNavGreen"))):
            sg = cfg.ensure_group(f"TunnelSignal_{sig_idx:02d}_GRP", grp)
            cfg.set_srt(sg, pos=(cfg.TRACK_X + 154.0, 128.0, sz))
            cfg.poly_box(f"SigHead_{sig_idx}_M_TrackSteel_GEO", (0.0, 0.0, 0.0), (14.0, 32.0, 14.0), parent=sg, bevel=0.6)
            cfg.poly_cyl(f"SigLens_{sig_idx}_M_{scol}_GEO", (0.0, 4.0, 7.2), 4.2, 3.0, parent=sg, axis=(0.0, 0.0, 1.0), sx=14, bevel=0.2)

        cfg.log("[Pass 07] Arched Subway Tunnel Portal & 2400 cm Receding Tunnel Bore built.")
        return grp


# ---------------------------------------------------------------------------
# Pass 08: Tiered Frosted-Glass & Brass Art Deco Light Pylons (310 cm High)
# ---------------------------------------------------------------------------


def build_pass08_art_deco_pylons(root: str) -> str:
    """Create 14 staggered 310 cm Art Deco frosted-glass & brushed-brass ziggurat pylons."""
    with cfg.suspend_refresh():
        grp = cfg.ensure_group("Pass08_LightPylons_GRP", root)
        tmpl = cfg.ensure_group("ArtDeco_LightPylon_TMPL", grp)
        cmds.setAttr(f"{tmpl}.visibility", 0)

        # 1. Heavy 3-step Cast-Brass Plinth Base (65 x 65 cm footprint, Y = 0..42, cleanly separate from col AABB)
        cfg.poly_box("PylonPlinth1_M_Brass_GEO", (0.0, 9.0, 0.0), (65.0, 18.0, 65.0), parent=tmpl, bevel=0.8)
        cfg.poly_box("PylonPlinth2_M_Brass_GEO", (0.0, 24.0, 0.0), (58.0, 14.0, 58.0), parent=tmpl, bevel=0.7)
        cfg.poly_box("PylonPlinth3_M_Brass_GEO", (0.0, 36.5, 0.0), (52.0, 11.0, 52.0), parent=tmpl, bevel=0.6)

        # 2. Three Progressively Stepped Frosted-Glass Light Tiers Caged in Brushed Brass (Y = 42..294)
        tiers = (
            (42.0, 154.0, 44.0, 4),   # Tier 1: w=44, 4 horizontal cage bands
            (158.0, 236.0, 34.0, 3),  # Tier 2: w=34, 3 bands
            (240.0, 294.0, 24.0, 2),  # Tier 3: w=24, 2 bands
        )
        for tidx, (y0, y1, tw, n_rings) in enumerate(tiers):
            th = y1 - y0
            ym = 0.5 * (y0 + y1)
            # Glowing frosted glass core box
            cfg.poly_box(f"PylonGlass_T{tidx+1}_M_PylonFrosted_GEO", (0.0, ym, 0.0), (tw, th, tw), parent=tmpl, bevel=0.4)
            # Stepped separating brass collar hood atop tier
            cfg.poly_box(f"PylonCollar_T{tidx+1}_M_Brass_GEO", (0.0, y1 + 2.0, 0.0), (tw + 9.0, 6.0, tw + 9.0), parent=tmpl, bevel=0.4)
            # 4 Vertical corner Deco fin piers framing frosted panes
            c_off = tw * 0.5 + 0.5
            for sx in (-1.0, 1.0):
                for sz in (-1.0, 1.0):
                    cfg.poly_box(f"PylonCorner_T{tidx+1}_{int(sx+1)}_{int(sz+1)}_M_Brass_GEO", (sx * c_off, ym, sz * c_off), (5.5, th + 2.0, 5.5), parent=tmpl, bevel=0.35)
            # Center face mullions & horizontal cage bars
            for mpos in ((0.0, ym, c_off), (0.0, ym, -c_off)):
                cfg.poly_box(f"PylonMidMullZ_T{tidx+1}_{int(mpos[2]+50)}_M_Brass_GEO", mpos, (3.2, th, 2.5), parent=tmpl, bevel=0.2)
            for mpos in ((c_off, ym, 0.0), (-c_off, ym, 0.0)):
                cfg.poly_box(f"PylonMidMullX_T{tidx+1}_{int(mpos[0]+50)}_M_Brass_GEO", mpos, (2.5, th, 3.2), parent=tmpl, bevel=0.2)
            for ri in range(n_rings):
                ry = y0 + th * ((ri + 1.0) / float(n_rings + 1.0))
                cfg.poly_box(f"PylonRing_T{tidx+1}_{ri}_M_Brass_GEO", (0.0, ry, 0.0), (tw + 3.2, 3.2, tw + 3.2), parent=tmpl, bevel=0.2)

        # 3. Crown Finial Spire (Y = 294..310.0 cm)
        cfg.poly_box("PylonCrown1_M_Brass_GEO", (0.0, 300.0, 0.0), (18.0, 8.0, 18.0), parent=tmpl, bevel=0.4)
        cfg.poly_box("PylonCrown2_M_Brass_GEO", (0.0, 307.0, 0.0), (10.0, 6.0, 10.0), parent=tmpl, bevel=0.3)

        # Place staggered rows: COL_Z[:-1] ensures +960+42 doesn't clip into South wall (+1000)
        for px, row_lbl in ((cfg.PYLON_X_L, "L"), (cfg.PYLON_X_R, "R")):
            for bi, cz in enumerate(cfg.COL_Z[:-1]):
                cfg.instance_template(tmpl, f"LightPylon_{row_lbl}_{bi:02d}_INST", grp, pos=(px, 0.0, cz + cfg.PYLON_Z_OFFSET))

        cfg.log("[Pass 08] 14 Staggered Tiered Frosted-Glass & Brass Art Deco Pylons (H=310 cm) built.")
        return grp


# ---------------------------------------------------------------------------
# Pass 09: Suspended Track Chandeliers & Grand Double-Sided Brass Clock
# ---------------------------------------------------------------------------


def build_pass09_chandeliers_and_clock(root: str) -> str:
    """Create 6 suspended Track Vault chandeliers & hero double-sided circular station clock."""
    with cfg.suspend_refresh():
        grp = cfg.ensure_group("Pass09_ChandeliersClock_GRP", root)

        # 1. Suspended Stepped Art Deco Track Vault Chandelier Template (centered at Y=560)
        chand_tmpl = cfg.ensure_group("ArtDeco_Chandelier_TMPL", grp)
        cmds.setAttr(f"{chand_tmpl}.visibility", 0)
        # Ceiling anchor rosette & fluted down-rod from Y=720 vault crown down to 596 (local +160 down to +36)
        cfg.poly_cyl("ChandCanopy_M_Brass_GEO", (0.0, 155.0, 0.0), 16.0, 10.0, parent=chand_tmpl, sx=18, bevel=0.6)
        cfg.poly_cyl("ChandStem_M_Brass_GEO", (0.0, 96.0, 0.0), 4.0, 120.0, parent=chand_tmpl, sx=12, bevel=0.2)
        # 3-tier inverted frosted-glass Art Deco drum bowl + brass cage fins
        for r_ring, y_off, h_ring, lbl in ((42.0, 26.0, 20.0, "Top"), (30.0, 8.0, 16.0, "Mid"), (18.0, -7.0, 14.0, "Bot")):
            cfg.poly_cyl(f"ChandShade_{lbl}_M_PylonFrosted_GEO", (0.0, y_off, 0.0), r_ring, h_ring, parent=chand_tmpl, sx=20, bevel=0.4)
            cfg.poly_torus(f"ChandRim_{lbl}_M_Brass_GEO", (0.0, y_off + h_ring * 0.45, 0.0), r_ring + 1.5, 2.2, parent=chand_tmpl, sx=24, sy=8)
        for fi in range(6):
            fang = fi * 60.0
            cfg.poly_box(f"ChandFin_{fi}_M_Brass_GEO", (0.0, 12.0, 0.0), (92.0, 38.0, 3.5), parent=chand_tmpl, rot=(0.0, fang, 0.0), bevel=0.3)

        for ci, cz in enumerate((-2160.0, -1680.0, -1200.0, -720.0, -240.0, 240.0)):
            cfg.instance_template(chand_tmpl, f"TrackChandelier_{ci:02d}_INST", grp, pos=(cfg.TRACK_X, 560.0, cz))

        # 2. Hero Double-Sided Circular Grand Art Deco Station Clock (D=125 cm at (360, 465, -720))
        clk_grp = cfg.ensure_group("GrandStationClock_GRP", grp)
        cx, cy, cz = cfg.CLOCK_POS
        cfg.set_srt(clk_grp, pos=(cx, cy, cz))

        rad = cfg.CLOCK_DIAM * 0.5  # 62.5 cm
        # Twin vertical brass suspension hanger rods rising cleanly into the Right Vault crown (Y=710 -> relY=+245)
        for hx_off, hlbl in ((-34.0, "L"), (34.0, "R")):
            cfg.poly_cyl(f"ClockHanger_{hlbl}_M_Brass_GEO", (hx_off, 148.0, 0.0), 3.6, 198.0, parent=clk_grp, sx=12, bevel=0.2)
            cfg.poly_cyl(f"ClockCeilingBoss_{hlbl}_M_Brass_GEO", (hx_off, 240.0, 0.0), 10.0, 12.0, parent=clk_grp, sx=16, bevel=0.5)
        # Decorative stepped Deco scroll header bracket joining rods at Y=+74 above clock crown
        cfg.poly_box("ClockTieHeader_M_Brass_GEO", (0.0, 74.0, 0.0), (84.0, 10.0, 12.0), parent=clk_grp, bevel=0.5)
        cfg.poly_box("ClockTopCrest_M_Brass_GEO", (0.0, 65.0, 0.0), (36.0, 18.0, 18.0), parent=clk_grp, rot=(0.0, 0.0, 45.0), bevel=0.6)

        # Stepped heavy circular antique-brass clock housing drum (axis = Z)
        cfg.poly_cyl("ClockCase_Outer_M_Brass_GEO", (0.0, 0.0, 0.0), rad, 24.0, parent=clk_grp, axis=(0.0, 0.0, 1.0), sx=40, bevel=1.2)
        cfg.poly_torus("ClockBezel_S_M_Brass_GEO", (0.0, 0.0, 12.0), rad - 3.0, 3.8, parent=clk_grp, axis=(0.0, 0.0, 1.0), sx=40, sy=10)
        cfg.poly_torus("ClockBezel_N_M_Brass_GEO", (0.0, 0.0, -12.0), rad - 3.0, 3.8, parent=clk_grp, axis=(0.0, 0.0, 1.0), sx=40, sy=10)

        # Warm glowing frosted glass dials on BOTH North (-Z) and South (+Z) faces + crisp dark 10:10 hands
        for sgn, flbl in ((1.0, "S"), (-1.0, "N")):
            z_face = sgn * 12.2
            cfg.poly_cyl(f"ClockDial_{flbl}_M_ClockDial_GEO", (0.0, 0.0, z_face), rad - 6.0, 2.0, parent=clk_grp, axis=(0.0, 0.0, 1.0), sx=36, bevel=0.2)
            # 12 Hour Markers (thick brass/black bars radially oriented)
            for hi in range(12):
                h_ang_deg = hi * 30.0
                h_ang = math.radians(h_ang_deg)
                r_m = rad - 14.0
                mx = r_m * math.sin(h_ang)
                my = r_m * math.cos(h_ang)
                m_len = 11.0 if hi % 3 == 0 else 7.5
                m_w = 3.2 if hi % 3 == 0 else 2.0
                cfg.poly_box(f"ClockMark_{flbl}_{hi:02d}_M_NeroMarble_GEO", (mx, my, z_face + sgn * 1.4), (m_w, m_len, 1.5), parent=clk_grp, rot=(0.0, 0.0, -h_ang_deg), bevel=0.15)
            # Outer minute chapter brass wire ring
            cfg.poly_torus(f"ClockInnerRing_{flbl}_M_Brass_GEO", (0.0, 0.0, z_face + sgn * 1.2), rad - 22.0, 1.0, parent=clk_grp, axis=(0.0, 0.0, 1.0), sx=32, sy=6)
            # Center hub & sculpted 10:10 Deco hour/minute hands
            cfg.poly_cyl(f"ClockHub_{flbl}_M_Brass_GEO", (0.0, 0.0, z_face + sgn * 2.4), 5.0, 3.0, parent=clk_grp, axis=(0.0, 0.0, 1.0), sx=16, bevel=0.3)
            # Hour hand (~10 o'clock = +60 deg CCW on +Z face)
            cfg.poly_box(f"ClockHourHand_{flbl}_M_NeroMarble_GEO", (-14.0, 8.5, z_face + sgn * 2.0), (4.0, 32.0, 1.5), parent=clk_grp, rot=(0.0, 0.0, 58.0 * sgn), bevel=0.2)
            # Minute hand (~2 o'clock = -60 deg CW on +Z face)
            cfg.poly_box(f"ClockMinHand_{flbl}_M_NeroMarble_GEO", (18.5, 11.0, z_face + sgn * 2.5), (2.8, 44.0, 1.5), parent=clk_grp, rot=(0.0, 0.0, -60.0 * sgn), bevel=0.15)

        cfg.log("[Pass 09] 6 Track Chandeliers & Grand Double-Sided Art Deco Clock built.")
        return grp


# ---------------------------------------------------------------------------
# Pass 10: Art Deco Wall Sconces, Station Sign Plaques & Concourse Benches
# ---------------------------------------------------------------------------


def build_pass10_concourse_props(root: str) -> str:
    """Create wall sconces on pilasters, gold-framed station sign plaques & East benches/trash bins."""
    with cfg.suspend_refresh():
        grp = cfg.ensure_group("Pass10_ConcourseProps_GRP", root)

        # 1. Stepped Art Deco Wall Sconce Template (facing +X on local model)
        sc_tmpl = cfg.ensure_group("ArtDeco_WallSconce_TMPL", grp)
        cmds.setAttr(f"{sc_tmpl}.visibility", 0)
        cfg.poly_box("SconceBackplate_M_Brass_GEO", (2.0, 0.0, 0.0), (4.0, 42.0, 22.0), parent=sc_tmpl, bevel=0.5)
        cfg.poly_box("SconceGlass_M_PylonFrosted_GEO", (7.5, 6.0, 0.0), (10.0, 34.0, 16.0), parent=sc_tmpl, bevel=0.4)
        for ry in (-6.0, 6.0, 18.0):
            cfg.poly_box(f"SconceFin_{int(ry+20)}_M_Brass_GEO", (8.0, ry, 0.0), (12.0, 2.5, 19.0), parent=sc_tmpl, bevel=0.2)
        cfg.poly_box("SconceSpire_M_Brass_GEO", (6.0, -18.0, 0.0), (6.0, 12.0, 8.0), parent=sc_tmpl, bevel=0.3)

        for pi, pz in enumerate(cfg.COL_Z):
            cfg.instance_template(sc_tmpl, f"WallSconce_W_{pi:02d}_INST", grp, pos=(cfg.WALL_X_L + 8.0, 235.0, pz), rot=(0.0, 0.0, 0.0))
            cfg.instance_template(sc_tmpl, f"WallSconce_E_{pi:02d}_INST", grp, pos=(cfg.WALL_X_R - 8.0, 235.0, pz), rot=(0.0, 180.0, 0.0))

        # 2. Stepped Brass Station Name Sign Plaques centered in tile bays
        plq_tmpl = cfg.ensure_group("StationPlaque_TMPL", grp)
        cmds.setAttr(f"{plq_tmpl}.visibility", 0)
        cfg.poly_box("PlaqueFrame_M_Brass_GEO", (2.5, 0.0, 0.0), (5.0, 52.0, 196.0), parent=plq_tmpl, bevel=0.8)
        cfg.poly_box("PlaqueBoard_M_NeroMarble_GEO", (4.2, 0.0, 0.0), (3.5, 38.0, 182.0), parent=plq_tmpl, bevel=0.4)
        for sz in (-86.0, 86.0):
            cfg.poly_box(f"PlaqueCrest_{int(sz+100)}_M_Brass_GEO", (5.5, 0.0, sz), (4.0, 44.0, 8.0), parent=plq_tmpl, bevel=0.3)

        for idx, bz in enumerate((-2160.0, -1200.0, -240.0, 720.0)):
            cfg.instance_template(plq_tmpl, f"StationPlaque_W_{idx:02d}_INST", grp, pos=(cfg.WALL_X_L + 2.0, 245.0, bz), rot=(0.0, 0.0, 0.0))
            cfg.instance_template(plq_tmpl, f"StationPlaque_E_{idx:02d}_INST", grp, pos=(cfg.WALL_X_R - 2.0, 245.0, bz), rot=(0.0, 180.0, 0.0))

        # 3. Carved Walnut & Brass Benches + Fluted Cylindrical Trash Bins tucked cleanly along East wall (X=+596)
        bench_tmpl = cfg.ensure_group("ArtDeco_Bench_TMPL", grp)
        cmds.setAttr(f"{bench_tmpl}.visibility", 0)
        # Grounded solidly on Y = 0.0! Facing -X into concourse
        for bz_leg in (-92.0, 0.0, 92.0):
            cfg.poly_box(f"BenchLeg_{int(bz_leg+100)}_M_Brass_GEO", (0.0, 21.0, bz_leg), (54.0, 42.0, 8.0), parent=bench_tmpl, bevel=0.6)
        cfg.poly_box("BenchSeat_M_Walnut_GEO", (-2.0, 44.0, 0.0), (54.0, 8.0, 218.0), parent=bench_tmpl, bevel=0.8)
        cfg.poly_box("BenchBack_M_Walnut_GEO", (22.0, 74.0, 0.0), (8.0, 48.0, 216.0), parent=bench_tmpl, rot=(0.0, 0.0, -8.0), bevel=0.8)
        cfg.poly_box("BenchCrest_M_Brass_GEO", (24.0, 100.0, 0.0), (9.5, 6.0, 222.0), parent=bench_tmpl, bevel=0.4)
        for sz_arm in (-104.0, 104.0):
            cfg.poly_box(f"BenchArm_{int(sz_arm+120)}_M_Brass_GEO", (-4.0, 58.0, sz_arm), (52.0, 6.0, 8.0), parent=bench_tmpl, bevel=0.5)

        bin_tmpl = cfg.ensure_group("FlutedTrashBin_TMPL", grp)
        cmds.setAttr(f"{bin_tmpl}.visibility", 0)
        cfg.poly_cyl("BinBody_M_Brass_GEO", (0.0, 44.0, 0.0), 22.0, 88.0, parent=bin_tmpl, sx=20, bevel=0.8)
        cfg.poly_torus("BinRim_M_NeroMarble_GEO", (0.0, 86.0, 0.0), 22.5, 2.5, parent=bin_tmpl, sx=20, sy=8)
        cfg.poly_cyl("BinBase_M_NeroMarble_GEO", (0.0, 4.0, 0.0), 24.0, 8.0, parent=bin_tmpl, sx=20, bevel=0.5)

        for bi in range(len(cfg.COL_Z) - 1):
            bz_mid = 0.5 * (cfg.COL_Z[bi] + cfg.COL_Z[bi + 1])
            cfg.instance_template(bench_tmpl, f"StationBench_{bi:02d}_INST", grp, pos=(cfg.WALL_X_R - 54.0, 0.0, bz_mid))
            cfg.instance_template(bin_tmpl, f"TrashBin_{bi:02d}_INST", grp, pos=(cfg.WALL_X_R - 44.0, 0.0, bz_mid + 145.0))

        cfg.log("[Pass 10] Wall Sconces, Station Plaques, 7 Benches & 7 Fluted Brass Bins built.")
        return grp


# ---------------------------------------------------------------------------
# Pass 14: Platform Tactile Step-Lights & Pit Track Signal/Junction Boxes
# ---------------------------------------------------------------------------


def build_pass14_step_lights_and_pit_details(root: str) -> str:
    """Inset glowing circular brass deck step-lights every 240 cm along tactile edges & track relay boxes."""
    with cfg.suspend_refresh():
        grp = cfg.ensure_group("Pass14_StepLights_GRP", root)

        step_tmpl = cfg.ensure_group("StepLight_TMPL", grp)
        cmds.setAttr(f"{step_tmpl}.visibility", 0)
        cfg.poly_cyl("StepBezel_M_Brass_GEO", (0.0, 0.25, 0.0), 7.2, 0.45, parent=step_tmpl, sx=18, bevel=0.1)
        cfg.poly_cyl("StepLens_M_EmissiveStep_GEO", (0.0, 0.36, 0.0), 5.0, 0.35, parent=step_tmpl, sx=16, bevel=0.05)

        for side, sx in (("L", -451.0), ("R", -69.0)):
            for idx, sz in enumerate(range(-2480, 960, 240)):
                cfg.instance_template(step_tmpl, f"DeckStepLight_{side}_{idx:02d}_INST", grp, pos=(sx, 0.0, float(sz)))

        # Cast-iron signal/relay junction boxes along East track pit apron (X = -104, sitting cleanly on Y=-125)
        box_tmpl = cfg.ensure_group("TrackRelayBox_TMPL", grp)
        cmds.setAttr(f"{box_tmpl}.visibility", 0)
        cfg.poly_box("RelayHousing_M_TrackSteel_GEO", (0.0, 14.0, 0.0), (16.0, 28.0, 24.0), parent=box_tmpl, bevel=0.6)
        cfg.poly_box("RelayLatch_M_Brass_GEO", (-8.5, 16.0, 0.0), (2.0, 6.0, 8.0), parent=box_tmpl, bevel=0.2)
        for bi, bz in enumerate(range(-2400, 960, 480)):
            cfg.instance_template(box_tmpl, f"TrackRelay_{bi:02d}_INST", grp, pos=(cfg.PIT_X_R - 14.0, cfg.PIT_Y, float(bz)))

        cfg.log("[Pass 14] 30 Platform Deck Step-Lights & Pit Relay Boxes built.")
        return grp
