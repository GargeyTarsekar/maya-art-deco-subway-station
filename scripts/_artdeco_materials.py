"""Pass 15: UV-Independent World-Space Arnold PBR Material Library for the 1930s Art Deco Station."""

from __future__ import annotations

import maya.cmds as cmds

import _artdeco_config as cfg


# ---------------------------------------------------------------------------
# Shader Graph Primitives (World-Space 3D Procedural, Tight Noise, Zero UV Stretch)
# ---------------------------------------------------------------------------


def _create_surface_and_sg(mat_name: str, sg_name: str) -> tuple[str, str]:
    """Idempotently create an aiStandardSurface shader and matching shadingEngine."""
    for n in (sg_name, mat_name):
        if cmds.objExists(n):
            cmds.delete(n)
    mat = cmds.shadingNode("aiStandardSurface", asShader=True, name=mat_name)
    sg = cmds.sets(renderable=True, noSurfaceShader=True, empty=True, name=sg_name)
    cmds.connectAttr(f"{mat}.outColor", f"{sg}.surfaceShader", force=True)
    return mat, sg


def _world_noise(
    name: str,
    scale: tuple[float, float, float],
    octaves: int = 4,
    distortion: float = 0.35,
    lacunarity: float = 2.1,
    amplitude: float = 1.0,
    color1: tuple[float, float, float] = (0.0, 0.0, 0.0),
    color2: tuple[float, float, float] = (1.0, 1.0, 1.0),
) -> str:
    """Create a world-space 3D aiNoise node (coordSpace = 0)."""
    noise = cmds.shadingNode("aiNoise", asTexture=True, name=name)
    cfg.safe_set_attr(noise, "coordSpace", 0)
    cfg.safe_set_attr(noise, "octaves", octaves)
    cfg.safe_set_attr(noise, "distortion", distortion)
    cfg.safe_set_attr(noise, "lacunarity", lacunarity)
    cfg.safe_set_attr(noise, "amplitude", amplitude)
    cfg.safe_set_attr(noise, "scale", scale[0], scale[1], scale[2], type="double3")
    cfg.safe_set_attr(noise, "color1", color1[0], color1[1], color1[2], type="double3")
    cfg.safe_set_attr(noise, "color2", color2[0], color2[1], color2[2], type="double3")
    return noise


def _remap(name: str, plug: str, in_min: float, in_max: float, out_min: float, out_max: float) -> str:
    """Wire a scalar plug through a Maya remapValue utility."""
    rv = cmds.shadingNode("remapValue", asUtility=True, name=name)
    cfg.safe_set_attr(rv, "inputMin", in_min)
    cfg.safe_set_attr(rv, "inputMax", in_max)
    cfg.safe_set_attr(rv, "outputMin", out_min)
    cfg.safe_set_attr(rv, "outputMax", out_max)
    cmds.connectAttr(plug, f"{rv}.inputValue", force=True)
    return rv


def _attach_bump(mat: str, scalar_plug: str, height: float, name: str) -> str:
    """Attach an aiBump2d node to aiStandardSurface.normalCamera."""
    bump = cmds.shadingNode("aiBump2d", asUtility=True, name=name)
    cfg.safe_set_attr(bump, "bumpHeight", height)
    cmds.connectAttr(scalar_plug, f"{bump}.bumpMap", force=True)
    cmds.connectAttr(f"{bump}.outValue", f"{mat}.normalCamera", force=True)
    return bump


def _ao_multiply(prefix: str, color_plug: str, far_clip: float = 32.0, crevice_dark: float = 0.44) -> str:
    """Multiply color by world-space aiAmbientOcclusion for crisp Art Deco recess shadow."""
    ao = cmds.shadingNode("aiAmbientOcclusion", asShader=True, name=f"{prefix}_AO")
    cfg.safe_set_attr(ao, "samples", 4)
    cfg.safe_set_attr(ao, "spread", 0.85)
    cfg.safe_set_attr(ao, "farClip", far_clip)
    cfg.safe_set_attr(ao, "white", 1.0, 1.0, 1.0, type="double3")
    cfg.safe_set_attr(ao, "black", crevice_dark, crevice_dark, crevice_dark, type="double3")

    mult = cmds.shadingNode("aiMultiply", asUtility=True, name=f"{prefix}_AOMult")
    cmds.connectAttr(color_plug, f"{mult}.input1", force=True)
    cmds.connectAttr(f"{ao}.outColor", f"{mult}.input2", force=True)
    return f"{mult}.outColor"


# ---------------------------------------------------------------------------
# Art Deco Material Library Builders (Pass 15 Palette)
# ---------------------------------------------------------------------------


def _build_marble_nero_black() -> str:
    """SG_Marble_NeroBlack: deep polished #0B0D0F marble with crisp distorted gold/ivory mineral veining."""
    mat, sg = _create_surface_and_sg("MAT_Marble_NeroBlack", "SG_Marble_NeroBlack")
    c_base = cfg.hex_to_acescg("#0B0D0F")
    c_vein_gold = cfg.hex_to_acescg("#B5924C")

    n_vein = _world_noise("Nero_VeinNoise", (0.016, 0.022, 0.016), octaves=5, distortion=2.3, lacunarity=2.4)
    n_micro = _world_noise("Nero_Polish", (0.14, 0.14, 0.14), octaves=2, distortion=0.2)
    mask = _remap("Nero_VeinMask", f"{n_vein}.outColorR", 0.72, 0.88, 0.0, 0.45)

    blend = cmds.shadingNode("blendColors", asUtility=True, name="Nero_Blend")
    cmds.connectAttr(f"{mask}.outValue", f"{blend}.blender", force=True)
    cfg.safe_set_attr(blend, "color1", c_vein_gold[0], c_vein_gold[1], c_vein_gold[2], type="double3")
    cfg.safe_set_attr(blend, "color2", c_base[0], c_base[1], c_base[2], type="double3")

    col_out = _ao_multiply("Nero", f"{blend}.output", far_clip=28.0, crevice_dark=0.55)
    cmds.connectAttr(col_out, f"{mat}.baseColor", force=True)

    rv_r = _remap("Nero_Rough", f"{n_micro}.outColorR", 0.0, 1.0, 0.08, 0.22)
    cmds.connectAttr(f"{rv_r}.outValue", f"{mat}.specularRoughness", force=True)

    cfg.safe_set_attr(mat, "base", 1.0)
    cfg.safe_set_attr(mat, "specular", 0.90)
    cfg.safe_set_attr(mat, "specularIOR", 1.56)
    cfg.safe_set_attr(mat, "coat", 0.45)
    cfg.safe_set_attr(mat, "coatRoughness", 0.06)
    _attach_bump(mat, f"{n_vein}.outColorR", 0.008, "Nero_Bump")
    return sg


def _build_marble_cream_vein() -> str:
    """SG_Marble_CreamVein: warm honed ivory/travertine #CFC5B2..#DFD7C6, rough 0.14..0.28, coat=0.30."""
    mat, sg = _create_surface_and_sg("MAT_Marble_CreamVein", "SG_Marble_CreamVein")
    c_warm = cfg.hex_to_acescg("#CFC5B2")
    c_light = cfg.hex_to_acescg("#DFD7C6")
    c_vein = cfg.hex_to_acescg("#A69A84")

    n_base = _world_noise("Cream_Base", (0.014, 0.014, 0.014), octaves=4, distortion=1.2, color1=c_warm, color2=c_light)
    n_vein = _world_noise("Cream_Vein", (0.024, 0.024, 0.024), octaves=5, distortion=2.0)
    mask = _remap("Cream_VeinMask", f"{n_vein}.outColorR", 0.65, 0.85, 0.0, 0.40)

    blend = cmds.shadingNode("blendColors", asUtility=True, name="Cream_Blend")
    cmds.connectAttr(f"{mask}.outValue", f"{blend}.blender", force=True)
    cfg.safe_set_attr(blend, "color1", c_vein[0], c_vein[1], c_vein[2], type="double3")
    cmds.connectAttr(f"{n_base}.outColor", f"{blend}.color2", force=True)

    col_out = _ao_multiply("Cream", f"{blend}.output", far_clip=28.0, crevice_dark=0.52)
    cmds.connectAttr(col_out, f"{mat}.baseColor", force=True)

    rv_r = _remap("Cream_Rough", f"{n_vein}.outColorR", 0.0, 1.0, 0.14, 0.28)
    cmds.connectAttr(f"{rv_r}.outValue", f"{mat}.specularRoughness", force=True)

    cfg.safe_set_attr(mat, "base", 1.0)
    cfg.safe_set_attr(mat, "specular", 0.82)
    cfg.safe_set_attr(mat, "specularIOR", 1.54)
    cfg.safe_set_attr(mat, "coat", 0.30)
    cfg.safe_set_attr(mat, "coatRoughness", 0.10)
    _attach_bump(mat, f"{n_vein}.outColorR", 0.012, "Cream_Bump")
    return sg


def _build_metal_antique_brass() -> str:
    """SG_Metal_AntiqueBrass: brushed gold #BA9244 to dark bronze #4A3716 in AO crevices, fine scale."""
    mat, sg = _create_surface_and_sg("MAT_Metal_AntiqueBrass", "SG_Metal_AntiqueBrass")
    c_gold = cfg.hex_to_acescg("#BA9244")
    c_mid = cfg.hex_to_acescg("#9A7530")
    c_patina = cfg.hex_to_acescg("#4A3716")

    # Fine-scale metal noise (zero blotches!) + AO bronze crevice patina
    n_grain = _world_noise("Brass_FineNoise", (0.18, 0.18, 0.18), octaves=4, distortion=0.25, color1=c_mid, color2=c_gold)
    ao = cmds.shadingNode("aiAmbientOcclusion", asShader=True, name="Brass_AO")
    cfg.safe_set_attr(ao, "samples", 4)
    cfg.safe_set_attr(ao, "spread", 0.85)
    cfg.safe_set_attr(ao, "farClip", 18.0)
    cfg.safe_set_attr(ao, "white", 1.0, 1.0, 1.0, type="double3")
    cfg.safe_set_attr(ao, "black", c_patina[0] / max(1e-4, c_gold[0]), c_patina[1] / max(1e-4, c_gold[1]), c_patina[2] / max(1e-4, c_gold[2]), type="double3")

    mult = cmds.shadingNode("aiMultiply", asUtility=True, name="Brass_AOMult")
    cmds.connectAttr(f"{n_grain}.outColor", f"{mult}.input1", force=True)
    cmds.connectAttr(f"{ao}.outColor", f"{mult}.input2", force=True)
    cmds.connectAttr(f"{mult}.outColor", f"{mat}.baseColor", force=True)

    rv_r = _remap("Brass_Rough", f"{n_grain}.outColorR", 0.0, 1.0, 0.18, 0.36)
    cmds.connectAttr(f"{rv_r}.outValue", f"{mat}.specularRoughness", force=True)

    cfg.safe_set_attr(mat, "base", 1.0)
    cfg.safe_set_attr(mat, "metalness", 0.96)
    cfg.safe_set_attr(mat, "specular", 1.0)
    _attach_bump(mat, f"{n_grain}.outColorR", 0.012, "Brass_Bump")
    return sg


def _build_ceiling_art_deco_plaster() -> str:
    """SG_Ceiling_ArtDecoPlaster: warm aged stone-ivory plaster #B8AE9A..#CFC5B2, strong AO, rough 0.62..0.80."""
    mat, sg = _create_surface_and_sg("MAT_Ceiling_ArtDecoPlaster", "SG_Ceiling_ArtDecoPlaster")
    c_dark = cfg.hex_to_acescg("#B8AE9A")
    c_light = cfg.hex_to_acescg("#CFC5B2")

    n_pl = _world_noise("Plaster_Tone", (0.04, 0.04, 0.04), octaves=4, distortion=0.45, color1=c_dark, color2=c_light)
    n_gr = _world_noise("Plaster_Grain", (0.28, 0.28, 0.28), octaves=3, distortion=0.25)
    col_out = _ao_multiply("Plaster", f"{n_pl}.outColor", far_clip=45.0, crevice_dark=0.38)
    cmds.connectAttr(col_out, f"{mat}.baseColor", force=True)

    rv_r = _remap("Plaster_Rough", f"{n_gr}.outColorR", 0.0, 1.0, 0.62, 0.80)
    cmds.connectAttr(f"{rv_r}.outValue", f"{mat}.specularRoughness", force=True)

    cfg.safe_set_attr(mat, "base", 1.0)
    cfg.safe_set_attr(mat, "specular", 0.35)
    _attach_bump(mat, f"{n_gr}.outColorR", 0.035, "Plaster_Bump")
    return sg


def _build_tile_subway_cream() -> str:
    """SG_Tile_SubwayCream: glazed warm cream ceramic #C8BFA8 with subtle running-bond glaze & coat."""
    mat, sg = _create_surface_and_sg("MAT_Tile_SubwayCream", "SG_Tile_SubwayCream")
    c_base = cfg.hex_to_acescg("#C8BFA8")
    c_warm = cfg.hex_to_acescg("#D6CEBA")

    n_glaze = _world_noise("SubwayTile_Glaze", (0.08, 0.22, 0.08), octaves=3, distortion=0.25, color1=c_base, color2=c_warm)
    n_grout = _world_noise("SubwayTile_Fine", (0.20, 0.55, 0.20), octaves=3, distortion=0.15)
    col_out = _ao_multiply("SubwayTile", f"{n_glaze}.outColor", far_clip=28.0, crevice_dark=0.45)
    cmds.connectAttr(col_out, f"{mat}.baseColor", force=True)

    rv_r = _remap("SubwayTile_Rough", f"{n_grout}.outColorR", 0.0, 1.0, 0.18, 0.32)
    cmds.connectAttr(f"{rv_r}.outValue", f"{mat}.specularRoughness", force=True)

    cfg.safe_set_attr(mat, "base", 1.0)
    cfg.safe_set_attr(mat, "specular", 0.78)
    cfg.safe_set_attr(mat, "coat", 0.42)
    cfg.safe_set_attr(mat, "coatRoughness", 0.08)
    _attach_bump(mat, f"{n_grout}.outColorR", 0.014, "SubwayTile_Bump")
    return sg


def _build_train_brushed_chrome() -> str:
    """SG_Train_BrushedChrome: tight fine brushed stainless #B8BEC4..#D4D8DC, metalness=0.98, ZERO blotches."""
    mat, sg = _create_surface_and_sg("MAT_Train_BrushedChrome", "SG_Train_BrushedChrome")
    c_d = cfg.hex_to_acescg("#B8BEC4")
    c_l = cfg.hex_to_acescg("#D4D8DC")

    n_brush = _world_noise("Chrome_FineGrain", (0.22, 0.22, 0.22), octaves=4, distortion=0.18, color1=c_d, color2=c_l)
    col_out = _ao_multiply("TrainChrome", f"{n_brush}.outColor", far_clip=20.0, crevice_dark=0.48)
    cmds.connectAttr(col_out, f"{mat}.baseColor", force=True)

    rv_r = _remap("TrainChrome_Rough", f"{n_brush}.outColorR", 0.0, 1.0, 0.14, 0.28)
    cmds.connectAttr(f"{rv_r}.outValue", f"{mat}.specularRoughness", force=True)

    cfg.safe_set_attr(mat, "base", 1.0)
    cfg.safe_set_attr(mat, "metalness", 0.98)
    cfg.safe_set_attr(mat, "specular", 1.0)
    _attach_bump(mat, f"{n_brush}.outColorR", 0.008, "TrainChrome_Bump")
    return sg


def _build_train_emerald_enamel() -> str:
    """SG_Train_EmeraldEnamel: crisp Art Deco racing emerald #115237..#186B48, coat=0.75, fine grain."""
    mat, sg = _create_surface_and_sg("MAT_Train_EmeraldEnamel", "SG_Train_EmeraldEnamel")
    c_d = cfg.hex_to_acescg("#115237")
    c_l = cfg.hex_to_acescg("#186B48")

    n_em = _world_noise("Emerald_FineGrain", (0.20, 0.20, 0.20), octaves=4, distortion=0.18, color1=c_d, color2=c_l)
    col_out = _ao_multiply("TrainEmerald", f"{n_em}.outColor", far_clip=22.0, crevice_dark=0.42)
    cmds.connectAttr(col_out, f"{mat}.baseColor", force=True)

    rv_r = _remap("TrainEmerald_Rough", f"{n_em}.outColorR", 0.0, 1.0, 0.16, 0.26)
    cmds.connectAttr(f"{rv_r}.outValue", f"{mat}.specularRoughness", force=True)

    cfg.safe_set_attr(mat, "base", 1.0)
    cfg.safe_set_attr(mat, "metalness", 0.25)
    cfg.safe_set_attr(mat, "specular", 0.85)
    cfg.safe_set_attr(mat, "coat", 0.75)
    cfg.safe_set_attr(mat, "coatRoughness", 0.08)
    _attach_bump(mat, f"{n_em}.outColorR", 0.006, "TrainEmerald_Bump")
    return sg


def _build_wood_walnut() -> str:
    """SG_Wood_Walnut: rich carved Art Deco walnut for concourse benches & interior train seat backs."""
    mat, sg = _create_surface_and_sg("MAT_Wood_Walnut", "SG_Wood_Walnut")
    c_d = cfg.hex_to_acescg("#2C150A")
    c_l = cfg.hex_to_acescg("#522A15")
    n_gr = _world_noise("Walnut_Grain", (0.04, 0.24, 0.04), octaves=4, distortion=0.7, color1=c_d, color2=c_l)
    col_out = _ao_multiply("Walnut", f"{n_gr}.outColor", far_clip=20.0, crevice_dark=0.45)
    cmds.connectAttr(col_out, f"{mat}.baseColor", force=True)
    rv_r = _remap("Walnut_Rough", f"{n_gr}.outColorR", 0.0, 1.0, 0.22, 0.38)
    cmds.connectAttr(f"{rv_r}.outValue", f"{mat}.specularRoughness", force=True)
    cfg.safe_set_attr(mat, "base", 1.0)
    cfg.safe_set_attr(mat, "coat", 0.30)
    cfg.safe_set_attr(mat, "coatRoughness", 0.14)
    _attach_bump(mat, f"{n_gr}.outColorR", 0.018, "Walnut_Bump")
    return sg


def _build_iron_and_ballast() -> tuple[str, str]:
    """SG_Iron_TrackSteel & SG_Track_DarkBallast: weathered rail steel + matte tunnel pit concrete."""
    # Steel Rails & Bogies
    mat_s, sg_s = _create_surface_and_sg("MAT_Iron_TrackSteel", "SG_Iron_TrackSteel")
    c_sd = cfg.hex_to_acescg("#22262A")
    c_sl = cfg.hex_to_acescg("#383E44")
    n_st = _world_noise("TrackSteel_Fine", (0.16, 0.16, 0.16), octaves=4, distortion=0.35, color1=c_sd, color2=c_sl)
    col_s = _ao_multiply("TrackSteel", f"{n_st}.outColor", far_clip=24.0, crevice_dark=0.40)
    cmds.connectAttr(col_s, f"{mat_s}.baseColor", force=True)
    rv_sr = _remap("TrackSteel_Rough", f"{n_st}.outColorR", 0.0, 1.0, 0.24, 0.44)
    cmds.connectAttr(f"{rv_sr}.outValue", f"{mat_s}.specularRoughness", force=True)
    cfg.safe_set_attr(mat_s, "base", 1.0)
    cfg.safe_set_attr(mat_s, "metalness", 0.86)
    cfg.safe_set_attr(mat_s, "specular", 0.90)
    _attach_bump(mat_s, f"{n_st}.outColorR", 0.018, "TrackSteel_Bump")

    # Dark Ballast / Pit Retaining Concrete / Crossties
    mat_b, sg_b = _create_surface_and_sg("MAT_Track_DarkBallast", "SG_Track_DarkBallast")
    c_bd = cfg.hex_to_acescg("#101214")
    c_bl = cfg.hex_to_acescg("#1F2326")
    n_ba = _world_noise("Ballast_Noise", (0.18, 0.18, 0.18), octaves=4, distortion=0.7, color1=c_bd, color2=c_bl)
    col_b = _ao_multiply("Ballast", f"{n_ba}.outColor", far_clip=32.0, crevice_dark=0.35)
    cmds.connectAttr(col_b, f"{mat_b}.baseColor", force=True)
    cfg.safe_set_attr(mat_b, "base", 1.0)
    cfg.safe_set_attr(mat_b, "specular", 0.20)
    cfg.safe_set_attr(mat_b, "specularRoughness", 0.85)
    _attach_bump(mat_b, f"{n_ba}.outColorR", 0.055, "Ballast_Bump")
    return sg_s, sg_b


def _build_glass_train_clear() -> str:
    """SG_Glass_TrainClear: reflective clear tinted train window glass revealing warm illuminated interior."""
    mat, sg = _create_surface_and_sg("MAT_Glass_TrainClear", "SG_Glass_TrainClear")
    c_tint = cfg.srgb_to_acescg(0.84, 0.92, 0.88)
    cfg.safe_set_attr(mat, "base", 0.04)
    cfg.safe_set_attr(mat, "baseColor", 0.04, 0.06, 0.05, type="double3")
    cfg.safe_set_attr(mat, "specular", 1.0)
    cfg.safe_set_attr(mat, "specularRoughness", 0.04)
    cfg.safe_set_attr(mat, "specularIOR", 1.52)
    cfg.safe_set_attr(mat, "coat", 0.35)
    cfg.safe_set_attr(mat, "coatRoughness", 0.03)
    cfg.safe_set_attr(mat, "transmission", 0.86)
    cfg.safe_set_attr(mat, "transmissionColor", c_tint[0], c_tint[1], c_tint[2], type="double3")
    cfg.safe_set_attr(mat, "opacity", 0.34, 0.34, 0.34, type="double3")
    return sg


def _build_pylon_frosted_glass() -> str:
    """SG_Emissive_PylonFrosted: rich warm amber-cream frosted glow (emission=2.4 without white blowout)."""
    mat, sg = _create_surface_and_sg("MAT_Emissive_PylonFrosted", "SG_Emissive_PylonFrosted")
    c_base = cfg.srgb_to_acescg(0.98, 0.88, 0.68)
    c_emit = cfg.srgb_to_acescg(1.0, 0.78, 0.42)
    cfg.safe_set_attr(mat, "base", 0.65)
    cfg.safe_set_attr(mat, "baseColor", c_base[0], c_base[1], c_base[2], type="double3")
    cfg.safe_set_attr(mat, "specular", 0.45)
    cfg.safe_set_attr(mat, "specularRoughness", 0.35)
    cfg.safe_set_attr(mat, "emission", 2.4)
    cfg.safe_set_attr(mat, "emissionColor", c_emit[0], c_emit[1], c_emit[2], type="double3")
    return sg


def _build_clock_dial_glass() -> str:
    """SG_Emissive_ClockDial: warm cream backlit dial keeping dark clock markers & 10:10 hands razor-sharp."""
    mat, sg = _create_surface_and_sg("MAT_Emissive_ClockDial", "SG_Emissive_ClockDial")
    c_base = cfg.srgb_to_acescg(0.95, 0.89, 0.75)
    c_emit = cfg.srgb_to_acescg(1.0, 0.86, 0.60)
    cfg.safe_set_attr(mat, "base", 0.75)
    cfg.safe_set_attr(mat, "baseColor", c_base[0], c_base[1], c_base[2], type="double3")
    cfg.safe_set_attr(mat, "specular", 0.30)
    cfg.safe_set_attr(mat, "specularRoughness", 0.42)
    cfg.safe_set_attr(mat, "emission", 1.15)
    cfg.safe_set_attr(mat, "emissionColor", c_emit[0], c_emit[1], c_emit[2], type="double3")
    return sg


def _build_emissive(mat_name: str, sg_name: str, srgb: tuple[float, float, float], emit: float) -> str:
    mat, sg = _create_surface_and_sg(mat_name, sg_name)
    c_e = cfg.srgb_to_acescg(*srgb)
    cfg.safe_set_attr(mat, "base", 0.0)
    cfg.safe_set_attr(mat, "specular", 0.0)
    cfg.safe_set_attr(mat, "emission", emit)
    cfg.safe_set_attr(mat, "emissionColor", c_e[0], c_e[1], c_e[2], type="double3")
    return sg


# ---------------------------------------------------------------------------
# Master Material Library Builder & Full-Instance Assignment
# ---------------------------------------------------------------------------


def build_pbr_material_library() -> dict[str, str]:
    """Build complete UV-free 1930s Art Deco Station PBR material library."""
    cmds.loadPlugin("mtoa", quiet=True)
    sg_steel, sg_ballast = _build_iron_and_ballast()
    lib: dict[str, str] = {
        "NeroMarble": _build_marble_nero_black(),
        "CreamMarble": _build_marble_cream_vein(),
        "Brass": _build_metal_antique_brass(),
        "ArtDecoPlaster": _build_ceiling_art_deco_plaster(),
        "TileCream": _build_tile_subway_cream(),
        "BrushedChrome": _build_train_brushed_chrome(),
        "EmeraldEnamel": _build_train_emerald_enamel(),
        "Walnut": _build_wood_walnut(),
        "TrackSteel": sg_steel,
        "DarkBallast": sg_ballast,
        "TrainGlass": _build_glass_train_clear(),
        "PylonFrosted": _build_pylon_frosted_glass(),
        "ClockDial": _build_clock_dial_glass(),
        "Headlight": _build_emissive("MAT_Emissive_TrainHeadlight", "SG_Emissive_TrainHeadlight", (1.0, 0.88, 0.65), 18.0),
        "EmissiveStep": _build_emissive("MAT_Emissive_StepLight", "SG_Emissive_StepLight", (1.0, 0.78, 0.38), 10.0),
        "EmissiveNavRed": _build_emissive("MAT_Emissive_SignalRed", "SG_Emissive_SignalRed", (1.0, 0.14, 0.10), 10.0),
        "EmissiveNavGreen": _build_emissive("MAT_Emissive_SignalGreen", "SG_Emissive_SignalGreen", (0.12, 1.0, 0.36), 10.0),
    }
    cfg.log(f"[Pass 15] Built {len(lib)} UV-free Art Deco Arnold PBR shading groups.")
    return lib


def assign_pbr_materials_to_all_instances(root: str, lib: dict[str, str]) -> dict[str, int]:
    """Assign shaders across EVERY visible mesh instance via cmds.ls(type='mesh', allPaths=True, long=True)."""
    all_mesh_paths = cmds.ls(type="mesh", allPaths=True, long=True) or []
    root_prefix = f"|{root}|"

    buckets: dict[str, list[str]] = {}
    assigned_count = 0

    for mpath in all_mesh_paths:
        if not (mpath.startswith(root_prefix) or f"|{root}|" in mpath):
            continue
        if cmds.getAttr(f"{mpath}.intermediateObject"):
            continue

        xform_name = mpath.split("|")[-2]
        tag = None
        if "_M_" in xform_name:
            tag = xform_name.split("_M_")[-1].split("_")[0]

        sg = lib.get(tag) if tag else None
        if not sg:
            sg = lib["TrackSteel"]

        buckets.setdefault(sg, []).append(mpath)
        assigned_count += 1

        if tag == "TrainGlass":
            cfg.safe_set_attr(mpath, "aiOpaque", 0)

    for sg, paths in buckets.items():
        cmds.sets(paths, edit=True, forceElement=sg)

    cfg.log(f"[Pass 15] Assigned PBR shaders across {assigned_count} visible mesh instance paths ({len(buckets)} SGs).")
    return {sg: len(paths) for sg, paths in buckets.items()}


def build_pass15_materials(root: str) -> dict[str, str]:
    """Run Pass 15: build complete Art Deco material library and assign all instances."""
    with cfg.suspend_refresh():
        lib = build_pbr_material_library()
        assign_pbr_materials_to_all_instances(root, lib)
        return lib
