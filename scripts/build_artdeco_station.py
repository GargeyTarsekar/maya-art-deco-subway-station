"""Main 18-pass procedural builder for the 1930s Art Deco Grand Underground Subway Station.

Usage in Maya 2024 (mayapy / Script Editor / script.execute):
    import sys
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import build_artdeco_station
    build_artdeco_station.build_all()
"""

from __future__ import annotations

import os
import sys

import maya.cmds as cmds

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
if _THIS_DIR not in sys.path:
    sys.path.insert(0, _THIS_DIR)

import _artdeco_config as cfg
import _artdeco_shell as sh
import _artdeco_vaults_props as vp
import _artdeco_train as tr
import _artdeco_materials as mats
import _artdeco_lookdev as ld


def save_checkpoint(filename: str, checkpoint_dir: str = cfg.CHECKPOINT_DIR) -> str:
    """Save a Maya ASCII (.ma) checkpoint cleanly."""
    os.makedirs(checkpoint_dir, exist_ok=True)
    path = os.path.join(checkpoint_dir, filename)
    cmds.file(rename=path)
    cmds.file(save=True, type="mayaAscii", force=True)
    cfg.log(f"=== CHECKPOINT SAVED: {path} ===")
    return path


def build_all(
    clear_scene: bool = True,
    save_checkpoints: bool = True,
    checkpoint_dir: str = cfg.CHECKPOINT_DIR,
    verify_dir: str | None = None,
) -> tuple[str, dict[str, object]]:
    """Execute all 18 modular passes inside ArtDecoStation_GRP, audit scene & save checkpoints."""
    if clear_scene:
        cmds.file(new=True, force=True)

    cmds.currentUnit(linear="cm")
    cmds.upAxis(axis="y", rotateView=True)
    cmds.loadPlugin("mtoa", quiet=True)

    root = cfg.ensure_group(cfg.SCENE_ROOT_NAME)

    # Passes 01-08 -> Checkpoint 1: ArtDecoStation_v01_Structure.ma
    sh.build_pass01_platforms_and_floors(root)
    sh.build_pass02_track_and_rails(root)
    sh.build_pass03_columns(root)
    sh.build_pass04_cornice_and_coves(root)
    vp.build_pass05_vaulted_ceilings(root)
    vp.build_pass06_walls_and_friezes(root)
    vp.build_pass07_tunnel_portal_and_bore(root)
    vp.build_pass08_art_deco_pylons(root)
    if save_checkpoints:
        save_checkpoint("ArtDecoStation_v01_Structure.ma", checkpoint_dir)

    # Passes 09-14 -> Checkpoint 2: ArtDecoStation_v02_Detailed.ma
    vp.build_pass09_chandeliers_and_clock(root)
    vp.build_pass10_concourse_props(root)
    tr.build_pass11_to_13_express_train(root)
    vp.build_pass14_step_lights_and_pit_details(root)
    if save_checkpoints:
        save_checkpoint("ArtDecoStation_v02_Detailed.ma", checkpoint_dir)

    # Passes 15-18 -> Checkpoint 3: ArtDecoStation_v03_Final.ma & ArtDecoStation_Textured_Final.ma
    lib = mats.build_pass15_materials(root)
    ld.build_pass16_lighting_and_atmosphere(root)
    ld.build_pass18_cameras_and_aovs(root)
    mats.assign_pbr_materials_to_all_instances(root, lib)

    audit = ld.audit_art_deco_station(root)

    if save_checkpoints:
        save_checkpoint("ArtDecoStation_v03_Final.ma", checkpoint_dir)
        save_checkpoint("ArtDecoStation_Textured_Final.ma", checkpoint_dir)

    if verify_dir:
        ld.render_verification_views(verify_dir, width=768, height=432, aa_samples=2, include_wireframe=False)

    return root, audit


if __name__ == "__main__":
    import maya.standalone

    try:
        maya.standalone.initialize(name="python")
    except RuntimeError:
        pass

    vdir = os.environ.get("ARTDECO_VERIFY_DIR")
    root_node, audit_report = build_all(clear_scene=True, save_checkpoints=True, verify_dir=vdir)
    if audit_report.get("errors"):
        cfg.log(f"WARNING: Audit reported {len(audit_report['errors'])} errors!")
