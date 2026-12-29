"""Final Micro-Polish Pass (v03) on ArtDecoStation_Polished_v02.ma.

Applies 4 targeted refinements:
1. Moves Cam_Hero_Station_Main forward past Z=+480 bay to (155, 172, 430) -> (-45, 195, -900), focalLength=20.
2. Grounds the train nose under the curved skirt (cast-steel front coupler, vertical anti-climber ribs,
   lower apron cowcatcher flange + rail deflectors) and recesses the 3000K headlight 3 cm inside a
   beveled dark-chrome bezel ring (emission = 14.0).
3. Narrows SG_Tile_SubwayCream mortar grout width ~40%, sets warm mid-taupe grout (0.42, 0.39, 0.34),
   and refines tile glazing (roughness = 0.22-0.32, coat = 0.35).
4. Adds 2 small receding warm ceiling pendant bulbs (Z = -2800, -3500) + subtle cool-slate rim fill inside
   the extended North concourse arch tunnel.

Saves ArtDecoStation_Final_v03.ma and renders verification views for all 3 hero cameras.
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


SRC_SCENE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scenes", "ArtDecoStation_Polished_v02.ma")
DST_SCENE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scenes", "ArtDecoStation_Final_v03.ma")
RENDER_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "renders", "final_v03")


def _set_ramp_float_points(ramp_node: str, points: list[tuple[float, float, int]]) -> None:
    """Update aiRampFloat positions/values/interp with type=custom (0)."""
    cfg.safe_set_attr(ramp_node, "type", 0)
    for idx, (pos, val, interp) in enumerate(points):
        cmds.setAttr(f"{ramp_node}.ramp[{idx}].ramp_Position", pos)
        cmds.setAttr(f"{ramp_node}.ramp[{idx}].ramp_FloatValue", val)
        cmds.setAttr(f"{ramp_node}.ramp[{idx}].ramp_Interp", interp)


# ---------------------------------------------------------------------------
# 1. Unblock Cam_Hero_Station_Main Completely
# ---------------------------------------------------------------------------


def _update_hero_camera() -> None:
    pos = (155.0, 172.0, 430.0)
    tgt = (-45.0, 195.0, -900.0)
    if cmds.objExists("Cam_Hero_Station_Main"):
        cfg.set_srt("Cam_Hero_Station_Main", pos=pos, rot=cfg.aim_rotation(pos, tgt))
        cfg.safe_set_attr("Cam_Hero_Station_MainShape", "focalLength", 20.0)
    cfg.log("[v03-1] Updated Cam_Hero_Station_Main to (155, 172, 430) -> (-45, 195, -900), focal=20.")


# ---------------------------------------------------------------------------
# 2. Ground the Train Nose & Recessed Headlight
# ---------------------------------------------------------------------------


def _ground_train_nose_and_refine_headlight() -> None:
    """Add lower apron flange, front cast-steel coupler, vertical anti-climber ribs & recessed 3000K lamp."""
    lead_grp = "LeadCoach"
    if not cmds.objExists(lead_grp):
        raise RuntimeError("Missing LeadCoach group!")

    # Remove old v03 attachments if re-running idempotently
    for grp_old in ("LeadCoach_FrontPilotAndCoupler_GRP",):
        if cmds.objExists(grp_old):
            cmds.delete(grp_old)

    pc_grp = cfg.ensure_group("LeadCoach_FrontPilotAndCoupler_GRP", lead_grp)

    # Keep lower curved pilot apron flange tucked flush inside tapered skirt (+/-84 cm) and ahead of local Z=-90
    # so zero lip bulges out the sides and Bogie_Fwd wheels (Z_local=-99.8..-400.2) stay 100% clear.
    cfg.poly_cyl(
        "LeadCoach_LowerApronFlange_M_TrackSteel_GEO",
        (0.0, -88.5, -42.0),
        84.0,
        15.0,
        parent=pc_grp,
        sx=28,
        bevel=0.8,
        scale=(1.0, 1.0, 0.56),
    )
    # Recessed lower center steel draft beam apron bridge down to Y=-95.5 (clears Y=-102 rails cleanly)
    cfg.poly_box(
        "LeadCoach_PilotBeamFloor_M_TrackSteel_GEO",
        (0.0, -90.0, -36.0),
        (146.0, 11.0, 56.0),
        parent=pc_grp,
        bevel=1.2,
    )
    # Twin heavy beveled rail-guard deflector plates hovering 4.5 cm above X=+/-72 steel rails
    for sgn, rlbl in ((-1.0, "L"), (1.0, "R")):
        cfg.poly_box(
            f"LeadCoach_RailGuard_{rlbl}_M_TrackSteel_GEO",
            (sgn * 72.0, -91.5, -4.0),
            (18.0, 12.0, 32.0),
            parent=pc_grp,
            rot=(8.0, sgn * 18.0, 0.0),
            bevel=0.8,
        )

    # Vertical anti-climber ribs & flanking cast-steel gusset teeth across front skirt (Y = -86..-50, Z_local ~ +11)
    for idx, rx in enumerate((-38.0, -28.0, -18.0, 18.0, 28.0, 38.0)):
        rz = 12.0 * math.cos(math.radians(rx * 0.9))
        cfg.poly_box(
            f"LeadCoach_AntiClimberRib_{idx:02d}_M_TrackSteel_GEO",
            (rx, -68.0, rz + 2.0),
            (4.8, 34.0, 9.0),
            parent=pc_grp,
            bevel=0.45,
        )
    # Horizontal top & bottom cast-steel anti-climber bolster straps
    for sy in (-53.0, -83.5):
        cfg.poly_box(
            f"LeadCoach_AntiClimberStrap_{abs(int(sy))}_M_TrackSteel_GEO",
            (0.0, sy, 9.5),
            (92.0, 4.5, 11.0),
            parent=pc_grp,
            bevel=0.4,
        )

    # Heavy Cast-Steel Front Janney Coupler Assembly protruding squarely under skirt center (Y = -66)
    cfg.poly_box("LeadCoach_CouplerPocket_M_TrackSteel_GEO", (0.0, -68.0, 9.0), (34.0, 22.0, 16.0), parent=pc_grp, bevel=0.8)
    cfg.poly_box("LeadCoach_CouplerShank_M_TrackSteel_GEO", (0.0, -68.5, 22.0), (14.0, 12.0, 22.0), parent=pc_grp, bevel=0.6)
    cfg.poly_box("LeadCoach_CouplerHead_M_TrackSteel_GEO", (0.0, -68.0, 34.0), (22.0, 18.0, 14.0), parent=pc_grp, bevel=1.0)
    cfg.poly_box("LeadCoach_CouplerKnuckle_M_TrackSteel_GEO", (-8.0, -68.0, 41.0), (11.0, 17.0, 9.0), parent=pc_grp, rot=(0.0, 24.0, 0.0), bevel=0.6)
    cfg.poly_cyl("LeadCoach_CouplerPin_M_BrushedChrome_GEO", (2.0, -58.0, 34.0), 2.5, 22.0, parent=pc_grp, sx=12, bevel=0.3)
    # Twin pneumatic brake-pipe hose valves flanking coupler pocket
    for sgn, hlbl in ((-1.0, "L"), (1.0, "R")):
        cfg.poly_cyl(f"LeadCoach_BrakeCock_{hlbl}_M_Brass_GEO", (sgn * 25.0, -76.0, 14.0), 2.8, 12.0, parent=pc_grp, rot=(35.0, 0.0, 0.0), sx=10, bevel=0.25)
        cfg.poly_box(f"LeadCoach_BrakeHose_{hlbl}_M_DarkBallast_GEO", (sgn * 27.0, -84.0, 18.0), (4.2, 16.0, 4.2), parent=pc_grp, rot=(18.0, 0.0, sgn * -12.0), bevel=0.5)

    # Recessed Front Headlight (push lens 3 cm inside a beveled dark-chrome bezel ring)
    emblem_grp = "LeadCoach_NoseEmblem_GRP"
    if cmds.objExists(emblem_grp):
        # Replace CenterCrestFin so upper/lower crest bars bracket the recessed lamp instead of poking through lens
        if cmds.objExists("LeadCoach_CenterCrestFin_M_BrushedChrome_GEO"):
            cmds.delete("LeadCoach_CenterCrestFin_M_BrushedChrome_GEO")
        for old_fin in ("LeadCoach_CenterCrestUpper_M_BrushedChrome_GEO", "LeadCoach_CenterCrestLower_M_BrushedChrome_GEO"):
            if cmds.objExists(old_fin):
                cmds.delete(old_fin)
        cfg.poly_box("LeadCoach_CenterCrestUpper_M_BrushedChrome_GEO", (0.0, 56.0, -2.5), (14.0, 52.0, 38.0), parent=emblem_grp, bevel=0.8)
        cfg.poly_box("LeadCoach_CenterCrestLower_M_BrushedChrome_GEO", (0.0, -26.0, -2.5), (14.0, 34.0, 38.0), parent=emblem_grp, bevel=0.8)

        # Push solid chrome backing shell backward so it acts strictly as behind-lens reflector housing
        if cmds.objExists("LeadCoach_HeadlightShell_M_BrushedChrome_GEO"):
            cmds.setAttr("LeadCoach_HeadlightShell_M_BrushedChrome_GEO.translateZ", -5.5)
        # Recess glass/emissive lens 3+ cm behind front rim (+11.5..+12.8 -> lens at +8.4)
        if cmds.objExists("LeadCoach_HeadlightLens_M_Headlight_GEO"):
            cmds.setAttr("LeadCoach_HeadlightLens_M_Headlight_GEO.translateZ", 8.4)
            cmds.setAttr("LeadCoach_HeadlightLens_M_Headlight_GEO.scale", 0.92, 0.92, 0.85, type="double3")
        # Outer brass ring slightly proud
        if cmds.objExists("LeadCoach_HeadlightRim_M_Brass_GEO"):
            cmds.setAttr("LeadCoach_HeadlightRim_M_Brass_GEO.translateZ", 11.8)

        # Deep beveled Dark-Chrome bezel ring collar projecting ~3.2 cm in front of the recessed lens
        for old_bz in ("LeadCoach_HeadlightDarkBezel_M_TrackSteel_GEO", "LeadCoach_HeadlightInnerCup_M_TrackSteel_GEO"):
            if cmds.objExists(old_bz):
                cmds.delete(old_bz)
        cfg.poly_torus(
            "LeadCoach_HeadlightDarkBezel_M_TrackSteel_GEO",
            (0.0, 12.0, 11.4),
            19.2,
            3.2,
            parent=emblem_grp,
            axis=(0.0, 0.0, 1.0),
            sx=36,
            sy=12,
        )
        cfg.poly_torus(
            "LeadCoach_HeadlightInnerCup_M_TrackSteel_GEO",
            (0.0, 12.0, 9.6),
            17.6,
            2.4,
            parent=emblem_grp,
            axis=(0.0, 0.0, 1.0),
            sx=36,
            sy=10,
        )

    # Ensure SG_Emissive_TrainHeadlight = warm 3000K emission 14.0 (physical glass lamp, not blown-out white)
    mat_hl = "MAT_Emissive_TrainHeadlight"
    if cmds.objExists(mat_hl):
        c_3000k = cfg.srgb_to_acescg(1.0, 0.78, 0.45)
        c_base = cfg.srgb_to_acescg(0.95, 0.85, 0.65)
        cfg.safe_set_attr(mat_hl, "base", 0.18)
        cfg.safe_set_attr(mat_hl, "baseColor", c_base[0], c_base[1], c_base[2], type="double3")
        cfg.safe_set_attr(mat_hl, "specular", 0.75)
        cfg.safe_set_attr(mat_hl, "specularRoughness", 0.08)
        cfg.safe_set_attr(mat_hl, "coat", 0.45)
        cfg.safe_set_attr(mat_hl, "coatRoughness", 0.05)
        cfg.safe_set_attr(mat_hl, "emission", 14.0)
        cfg.safe_set_attr(mat_hl, "emissionColor", c_3000k[0], c_3000k[1], c_3000k[2], type="double3")

    # Keep bogie wheels cleanly lit from both pit fill and grazing key so Y=-102 rail contact is crystal clear
    if cmds.objExists("Light_Pit_BogieGrazing"):
        bpos = (-116.0, -72.0, -165.0)
        cfg.set_srt("Light_Pit_BogieGrazing", pos=bpos, rot=cfg.aim_rotation(bpos, (-200.0, -88.0, -265.0)))
        cfg.safe_set_attr("Light_Pit_BogieGrazingShape", "exposure", 17.2)
    if cmds.objExists("Light_Pit_LinearFill_Fwd"):
        fpos = (-108.0, -56.0, -180.0)
        cfg.set_srt("Light_Pit_LinearFill_Fwd", pos=fpos, rot=cfg.aim_rotation(fpos, (-210.0, -88.0, -260.0)))
        cfg.safe_set_attr("Light_Pit_LinearFill_FwdShape", "exposure", 16.8)

    cfg.log("[v03-2] Added front apron flange, coupler assembly, anti-climber ribs & recessed 14.0-emit headlight.")


# ---------------------------------------------------------------------------
# 3. Refine Subway Tile Grout & Glazing
# ---------------------------------------------------------------------------


def _refine_subway_tile_grout() -> None:
    """Narrow brick mortar width ~40%, set warm mid-taupe grout (0.42, 0.39, 0.34),
    and tune ceramic glaze (roughness 0.22-0.32, coat = 0.35)."""
    # Narrow U mortar from 0..0.064 -> 0..0.038 (~40% narrower)
    if cmds.objExists("TileGrid_MaskU"):
        _set_ramp_float_points(
            "TileGrid_MaskU",
            [(0.0, 0.0, 1), (0.020, 0.0, 1), (0.038, 1.0, 1), (0.962, 1.0, 1), (0.980, 0.0, 1), (1.0, 0.0, 1)],
        )
    # Narrow V mortar from 0..0.125 -> 0..0.075 (~40% narrower)
    if cmds.objExists("TileGrid_MaskV"):
        _set_ramp_float_points(
            "TileGrid_MaskV",
            [(0.0, 0.0, 1), (0.042, 0.0, 1), (0.075, 1.0, 1), (0.925, 1.0, 1), (0.958, 0.0, 1), (1.0, 0.0, 1)],
        )

    # Warm mid-taupe grout (0.42, 0.39, 0.34)
    if cmds.objExists("TileGrid_ColBlend"):
        c_taupe = cfg.srgb_to_acescg(0.42, 0.39, 0.34)
        cfg.safe_set_attr("TileGrid_ColBlend", "color2", c_taupe[0], c_taupe[1], c_taupe[2], type="double3")

    # Refined glaze roughness 0.22-0.32
    if cmds.objExists("TileGrid_CerRough"):
        cfg.safe_set_attr("TileGrid_CerRough", "outputMin", 0.22)
        cfg.safe_set_attr("TileGrid_CerRough", "outputMax", 0.32)

    # Coat = 0.35 on tile face
    if cmds.objExists("TileGrid_CoatMult"):
        cfg.safe_set_attr("TileGrid_CoatMult", "outputMax", 0.35)

    if cmds.objExists("MAT_Tile_SubwayCream"):
        cfg.safe_set_attr("MAT_Tile_SubwayCream", "coatRoughness", 0.10)
    if cmds.objExists("TileGrid_Bump"):
        cfg.safe_set_attr("TileGrid_Bump", "bumpHeight", 0.18)

    cfg.log("[v03-3] Narrowed subway tile grout ~40% to warm mid-taupe (0.42,0.39,0.34), rough=0.22-0.32, coat=0.35.")


# ---------------------------------------------------------------------------
# 4. Vanishing-Point Depth Inside Far Concourse Arch
# ---------------------------------------------------------------------------


def _add_concourse_arch_depth_lights() -> None:
    """Place 2 small receding warm ceiling pendant bulbs (Z=-2800, -3500) + subtle cool-slate rim fill."""
    conc_grp = "ConcourseNorthArchTunnel_GRP"
    light_root = "Pass16_Lighting_GRP"
    if not cmds.objExists(conc_grp) or not cmds.objExists(light_root):
        return

    # Clear old tunnel pendant fixtures & cool depth lights
    for old in cmds.ls("ConcTunnelPendant_*", "Light_ConcTunnel_Bulb_*", "Light_ConcourseTunnel_Cool*") or []:
        if cmds.objExists(old):
            cmds.delete(old)

    cx = 362.5
    c_warm = cfg.srgb_to_acescg(1.0, 0.72, 0.38)
    c_cool = cfg.srgb_to_acescg(0.45, 0.56, 0.74)

    # 2 small warm ceiling pendant globes inside the vault crown (Y=550 -> pendant hangs at Y=514)
    # Note: In cm quadratic falloff, aiExposure ~ 13.8 (or 9.8 in nominal metric scale; calibrated for
    # subtle warm atmospheric pools on arch ribs & marble tunnel floor without blowing out shadows).
    for idx, pz in enumerate((-2800.0, -3500.0)):
        pg = cfg.ensure_group(f"ConcTunnelPendant_{idx:02d}_GRP", conc_grp)
        cfg.set_srt(pg, pos=(cx, 514.0, pz))
        cfg.poly_cyl(f"ConcPendRod_{idx:02d}_M_Brass_GEO", (0.0, 20.0, 0.0), 1.6, 32.0, parent=pg, sx=10, bevel=0.1)
        cfg.poly_cyl(f"ConcPendCap_{idx:02d}_M_Brass_GEO", (0.0, 7.5, 0.0), 5.5, 4.0, parent=pg, sx=14, bevel=0.25)
        cfg.poly_cyl(f"ConcPendBulb_{idx:02d}_M_PylonFrosted_GEO", (0.0, -2.5, 0.0), 7.5, 11.0, parent=pg, sx=16, bevel=2.5)

        pl_x, pl_s = cfg.create_light_node("pointLight", f"Light_ConcTunnel_Bulb_{idx:02d}", light_root)
        cfg.set_srt(pl_x, pos=(cx, 496.0, pz))
        cfg.safe_set_attr(pl_s, "color", c_warm[0], c_warm[1], c_warm[2], type="double3")
        cfg.safe_set_attr(pl_s, "intensity", 1.0)
        cfg.safe_set_attr(pl_s, "aiNormalize", 1)
        cfg.safe_set_attr(pl_s, "aiRadius", 9.0)
        cfg.safe_set_attr(pl_s, "aiSamples", 2)
        cfg.safe_set_attr(pl_s, "aiExposure", 14.5 if idx == 0 else 14.0)
        cfg.safe_set_attr(pl_s, "aiSpecular", 0.45)

    # Very subtle cool-slate rim fill grazing upward/forward along arch ribs so tunnel reads moodily without crushing black
    ct_x, ct_s = cfg.create_light_node("aiAreaLight", "Light_ConcourseTunnel_CoolRim", light_root)
    c_pos = (cx, 180.0, -2950.0)
    c_tgt = (cx, 440.0, -3700.0)
    cfg.set_srt(ct_x, pos=c_pos, rot=cfg.aim_rotation(c_pos, c_tgt), scale=(180.0, 90.0, 1.0))
    cfg.safe_set_attr(ct_s, "color", c_cool[0], c_cool[1], c_cool[2], type="double3")
    cfg.safe_set_attr(ct_s, "intensity", 1.0)
    cfg.safe_set_attr(ct_s, "exposure", 15.6)
    cfg.safe_set_attr(ct_s, "aiSpread", 0.95)
    cfg.safe_set_attr(ct_s, "camera", 0.0)
    cfg.safe_set_attr(ct_s, "aiCamera", 0.0)

    cfg.log("[v03-4] Added 2 receding concourse arch pendant bulbs (Z=-2800, -3500) & subtle cool-slate rim fill.")


# ---------------------------------------------------------------------------
# Entrypoint
# ---------------------------------------------------------------------------


def _assign_new_nodes_only(root: str) -> None:
    """Assign existing SG_* shaders strictly to newly created meshes via allPaths=True."""
    sg_map = {
        "Brass": "SG_Metal_AntiqueBrass",
        "TrackSteel": "SG_Iron_TrackSteel",
        "BrushedChrome": "SG_Train_BrushedChrome",
        "DarkBallast": "SG_Track_DarkBallast",
        "PylonFrosted": "SG_Emissive_PylonFrosted",
        "Headlight": "SG_Emissive_TrainHeadlight",
        "TrainGlass": "SG_Glass_TrainClear",
    }
    target_prefixes = (
        "LeadCoach_FrontPilotAndCoupler_GRP",
        "ConcTunnelPendant_",
        "LeadCoach_HeadlightDarkBezel",
        "LeadCoach_HeadlightInnerCup",
        "LeadCoach_CenterCrestUpper",
        "LeadCoach_CenterCrestLower",
    )
    for prefix in target_prefixes:
        for grp in cmds.ls(f"{prefix}*", type="transform", long=True) or []:
            for mpath in cmds.ls(grp, dag=True, allPaths=True, type="mesh", noIntermediate=True, long=True) or []:
                xf = mpath.split("|")[-2]
                tag = xf.split("_M_")[-1].split("_")[0] if "_M_" in xf else "TrackSteel"
                sg = sg_map.get(tag, "SG_Iron_TrackSteel")
                if cmds.objExists(sg):
                    cmds.sets(mpath, edit=True, forceElement=sg)
                if tag == "TrainGlass":
                    cfg.safe_set_attr(mpath, "aiOpaque", 0)


def run_final_v03() -> None:
    if not os.path.exists(SRC_SCENE):
        raise FileNotFoundError(f"Source scene not found: {SRC_SCENE}")

    cfg.log(f"Opening {SRC_SCENE} ...")
    cmds.file(SRC_SCENE, open=True, force=True)

    with cfg.suspend_refresh():
        _update_hero_camera()
        _ground_train_nose_and_refine_headlight()
        _refine_subway_tile_grout()
        _add_concourse_arch_depth_lights()
        _assign_new_nodes_only(cfg.SCENE_ROOT_NAME)

    # Confirm 1920x1080 PNG, AA=5 final render settings before saving
    cfg.safe_set_attr("defaultResolution", "width", 1920)
    cfg.safe_set_attr("defaultResolution", "height", 1080)
    cfg.safe_set_attr("defaultArnoldRenderOptions", "AASamples", 5)
    cfg.safe_set_attr("defaultArnoldRenderOptions", "GIDiffuseSamples", 3)
    cfg.safe_set_attr("defaultArnoldRenderOptions", "GIDiffuseDepth", 3)
    cfg.safe_set_attr("defaultArnoldRenderOptions", "GISpecularSamples", 2)
    cfg.safe_set_attr("defaultArnoldRenderOptions", "GISpecularDepth", 2)

    ld.audit_art_deco_station(cfg.SCENE_ROOT_NAME)

    cmds.file(rename=DST_SCENE)
    cmds.file(save=True, type="mayaAscii", force=True)
    cfg.log(f"[Saved] {DST_SCENE}")

    outs = ld.render_verification_views(RENDER_DIR, width=768, height=432, aa_samples=2, include_wireframe=False)
    print(f"Final v03 verification renders: {outs}", flush=True)


if __name__ == "__main__":
    run_final_v03()
