"""Shared architectural constants, coordinate grid, and safe Maya 2024 geometry helpers
for the 1930s Art Deco Grand Underground Subway Station.

All dimensions in centimeters (Y-up), centered along Z:
    X : -890.0 (West Tile Wall) to +650.0 (East Tile Wall), width = 1540.0 cm
        Left Platform   : -890.0 .. -430.0 (width 460.0 cm)
        Recessed Pit    : -430.0 .. -90.0  (width 340.0 cm, TRACK_X = -260.0)
        Right Concourse :  -90.0 .. +650.0 (width 740.0 cm)
    Y :    0.0 (Platform Top), -125.0 (Pit Ballast), -102.0 (Rail Crown), 545.0 (Cornice), 720.0 (Track Vault)
    Z : +1000.0 (South Wall) to -2600.0 (North Tunnel Mouth) -> -5000.0 (Deep Tunnel End)
"""

from __future__ import annotations

import os
import contextlib
import math
from typing import Sequence

import maya.api.OpenMaya as om
import maya.cmds as cmds


# ---------------------------------------------------------------------------
# Master Architectural Spec & Coordinate Grid (Centimeters, Y-Up)
# ---------------------------------------------------------------------------

HALL_W = 1540.0
WALL_X_L = -890.0
PIT_X_L = -430.0
PIT_X_R = -90.0
TRACK_X = -260.0
WALL_X_R = 650.0

PLAT_Y = 0.0
PIT_Y = -125.0
TIE_TOP_Y = -114.0
RAIL_TOP_Y = -102.0
SPRING_Y = 545.0
VAULT_CROWN_TRACK_Y = 720.0
VAULT_CROWN_RIGHT_Y = 710.0
VAULT_CROWN_LEFT_Y = 665.0

RAIL_HALF_GAUGE = 72.0    # Rails at X = -332.0 and -188.0
THIRD_RAIL_X = -405.0

STATION_Z_MIN = -2600.0   # North Tunnel Portal
STATION_Z_MAX = 1000.0    # South End Bulkhead
TUNNEL_Z_END = -5000.0

COL_Z: tuple[float, ...] = (-2400.0, -1920.0, -1440.0, -960.0, -480.0, 0.0, 480.0, 960.0)
BAY_PITCH = 480.0
COL_W = 84.0
COL_X_L = -595.0
COL_X_R = 75.0

PYLON_W = 68.0
PYLON_H = 310.0
PYLON_X_L = -508.0
PYLON_X_R = -12.0
PYLON_Z_OFFSET = 42.0

CLOCK_POS = (360.0, 465.0, -720.0)
CLOCK_DIAM = 125.0

# Hero 1930s Streamlined Express Train (2-Car Consist)
TRAIN_NOSE_Z = 160.0
COACH_LEN = 1450.0        # Lead coach Z = +160 to -1290
COACH_GAP = 25.0          # Coach 2 Z = -1315 to -2765
TRAIN_W = 310.0           # Half-width 155 -> X = -415..-105 (15 cm boarding gap)
TRAIN_ROOF_Y = 218.0
WHEEL_RADIUS = 42.0
WHEEL_AXLE_Y = RAIL_TOP_Y + WHEEL_RADIUS  # -60.0 cm -> dead-flat on Y = -102.0

SCENE_ROOT_NAME = "ArtDecoStation_GRP"
CHECKPOINT_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scenes")
RENDER_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "renders")


# ---------------------------------------------------------------------------
# Color Space & Math Helpers
# ---------------------------------------------------------------------------


def srgb_to_acescg(r: float, g: float, b: float) -> tuple[float, float, float]:
    """Convert sRGB [0..1] color to linear ACEScg primaries."""
    def _inv_srgb(c: float) -> float:
        c = max(0.0, min(1.0, float(c)))
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

    lr, lg, lb = _inv_srgb(r), _inv_srgb(g), _inv_srgb(b)
    ar = 0.613097 * lr + 0.339523 * lg + 0.047379 * lb
    ag = 0.070194 * lr + 0.916354 * lg + 0.013452 * lb
    ab = 0.020616 * lr + 0.109570 * lg + 0.869815 * lb
    return (max(0.0, ar), max(0.0, ag), max(0.0, ab))


def hex_to_acescg(hex_color: str) -> tuple[float, float, float]:
    """Convert '#RRGGBB' sRGB hex string to linear ACEScg tuple."""
    h = hex_color.lstrip("#")
    return srgb_to_acescg(
        int(h[0:2], 16) / 255.0,
        int(h[2:4], 16) / 255.0,
        int(h[4:6], 16) / 255.0,
    )


def aim_rotation(pos: tuple[float, float, float], target: tuple[float, float, float]) -> tuple[float, float, float]:
    """Compute Maya (Rx, Ry, 0) aiming local -Z from pos toward target."""
    dx = target[0] - pos[0]
    dy = target[1] - pos[1]
    dz = target[2] - pos[2]
    horiz = math.hypot(dx, dz)
    pitch = math.degrees(math.atan2(dy, max(1e-5, horiz)))
    yaw = math.degrees(math.atan2(-dx, -dz))
    return (pitch, yaw, 0.0)


# ---------------------------------------------------------------------------
# Mandatory Maya 2024 Safe Helpers
# ---------------------------------------------------------------------------


@contextlib.contextmanager
def suspend_refresh():
    """Suspend Maya viewport refresh during a pass and restore cleanly."""
    cmds.refresh(suspend=True)
    try:
        yield
    finally:
        cmds.refresh(suspend=False)


def safe_set_attr(node: str, attr: str, *args, **kwargs) -> bool:
    """Safely set an attribute only if both node and attribute exist."""
    if not cmds.objExists(node):
        return False
    if not cmds.attributeQuery(attr, node=node, exists=True):
        return False
    cmds.setAttr(f"{node}.{attr}", *args, **kwargs)
    return True


def safe_parent(child: str, parent: str) -> str:
    """Parent child under parent in local space (`relative=True`) if not already there."""
    if not parent:
        return child
    current_parents = cmds.listRelatives(child, parent=True, fullPath=True) or []
    target_full = cmds.ls(parent, long=True)[0]
    if current_parents and current_parents[0] == target_full:
        return cmds.ls(child, long=True)[0]
    return cmds.parent(child, parent, relative=True)[0]


def create_light_node(node_type: str, name: str, parent: str | None = None) -> tuple[str, str]:
    """Create a Maya/Arnold light and return (transform, shape) safely by checking nodeType."""
    created = cmds.shadingNode(node_type, asLight=True, name=name)
    if cmds.nodeType(created) == "transform":
        xform = created
    else:
        parents = cmds.listRelatives(created, parent=True, fullPath=True) or []
        xform = parents[0] if parents else created
    if parent:
        xform = safe_parent(xform, parent)
    clean = clean_node_name(name)
    xform = cmds.rename(xform, clean)
    shapes = cmds.listRelatives(xform, shapes=True, fullPath=True) or []
    shape = cmds.rename(shapes[0], f"{clean}Shape") if shapes else xform
    return xform, shape


def clean_node_name(name: str) -> str:
    """Ensure node name starts with a letter and uses only [A-Za-z0-9_]."""
    cleaned = "".join(ch if (ch.isalnum() or ch == "_") else "_" for ch in name)
    if not cleaned or cleaned[0].isdigit():
        cleaned = f"A_{cleaned}"
    return cleaned


def ensure_group(name: str, parent: str | None = None) -> str:
    """Idempotently recreate an empty transform group under parent or world root."""
    name = clean_node_name(name)
    if parent:
        existing = [
            c
            for c in (cmds.listRelatives(parent, children=True, fullPath=True) or [])
            if c.split("|")[-1] == name
        ]
        if existing:
            cmds.delete(existing)
        return cmds.group(empty=True, name=name, parent=parent)
    if cmds.objExists(name):
        cmds.delete(name)
    return cmds.group(empty=True, name=name)


def set_srt(
    node: str,
    pos: tuple[float, float, float] = (0.0, 0.0, 0.0),
    rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    scale: tuple[float, float, float] = (1.0, 1.0, 1.0),
) -> None:
    """Set absolute local transform attributes safely (never uses xform objectSpace)."""
    cmds.setAttr(f"{node}.translate", pos[0], pos[1], pos[2], type="double3")
    cmds.setAttr(f"{node}.rotate", rot[0], rot[1], rot[2], type="double3")
    cmds.setAttr(f"{node}.scale", scale[0], scale[1], scale[2], type="double3")


def instance_template(
    template_grp: str,
    name: str,
    parent: str,
    pos: tuple[float, float, float] = (0.0, 0.0, 0.0),
    rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    scale: tuple[float, float, float] = (1.0, 1.0, 1.0),
) -> str:
    """Instance a template group under parent safely and set absolute local SRT."""
    inst = cmds.instance(template_grp, name=clean_node_name(name))[0]
    inst = safe_parent(inst, parent)
    safe_set_attr(inst, "visibility", 1)
    set_srt(inst, pos=pos, rot=rot, scale=scale)
    return inst


def log(msg: str) -> None:
    """Print log line immediately for headless mayapy execution."""
    print(msg, flush=True)


# ---------------------------------------------------------------------------
# Hard-Surface Geometry Primitives (Clean Topology, Beveled & UV-Mapped)
# ---------------------------------------------------------------------------


def poly_box(
    name: str,
    center: tuple[float, float, float],
    size: tuple[float, float, float],
    parent: str | None = None,
    rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    bevel: float = 0.5,
    segments: int = 1,
    subdivs: tuple[int, int, int] = (1, 1, 1),
    soft_angle: float = 35.0,
    scale: tuple[float, float, float] = (1.0, 1.0, 1.0),
) -> str:
    """Create a chamfered/beveled box mesh centered at `center` with history deleted."""
    name = clean_node_name(name)
    node = cmds.polyCube(
        name=name,
        width=max(0.05, float(size[0])),
        height=max(0.05, float(size[1])),
        depth=max(0.05, float(size[2])),
        subdivisionsX=subdivs[0],
        subdivisionsY=subdivs[1],
        subdivisionsZ=subdivs[2],
        constructionHistory=False,
    )[0]
    if bevel > 0.0:
        min_dim = min(size[0], size[1], size[2])
        offset = min(bevel, min_dim * 0.25)
        if offset > 0.02:
            cmds.polyBevel3(
                node,
                offset=offset,
                offsetAsFraction=False,
                segments=segments,
                chamfer=True,
                constructionHistory=False,
            )
    cmds.polySoftEdge(node, angle=soft_angle, constructionHistory=False)
    set_srt(node, pos=center, rot=rot, scale=scale)
    if parent:
        node = safe_parent(node, parent)
    return node


def poly_cyl(
    name: str,
    center: tuple[float, float, float],
    radius: float,
    height: float,
    parent: str | None = None,
    axis: tuple[float, float, float] = (0.0, 1.0, 0.0),
    sx: int = 24,
    sy: int = 1,
    rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    bevel: float = 0.4,
    segments: int = 1,
    soft_angle: float = 45.0,
    scale: tuple[float, float, float] = (1.0, 1.0, 1.0),
) -> str:
    """Create a chamfered cylinder mesh centered at `center`."""
    name = clean_node_name(name)
    node = cmds.polyCylinder(
        name=name,
        radius=max(0.05, float(radius)),
        height=max(0.05, float(height)),
        subdivisionsX=sx,
        subdivisionsY=sy,
        subdivisionsCaps=1,
        axis=axis,
        constructionHistory=False,
    )[0]
    if bevel > 0.0:
        offset = min(bevel, radius * 0.24, height * 0.24)
        if offset > 0.02:
            cmds.polyBevel3(
                node,
                offset=offset,
                offsetAsFraction=False,
                segments=segments,
                chamfer=True,
                constructionHistory=False,
            )
    cmds.polySoftEdge(node, angle=soft_angle, constructionHistory=False)
    set_srt(node, pos=center, rot=rot, scale=scale)
    if parent:
        node = safe_parent(node, parent)
    return node


def poly_torus(
    name: str,
    center: tuple[float, float, float],
    radius: float,
    section_radius: float,
    parent: str | None = None,
    axis: tuple[float, float, float] = (0.0, 1.0, 0.0),
    sx: int = 36,
    sy: int = 10,
    rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    scale: tuple[float, float, float] = (1.0, 1.0, 1.0),
) -> str:
    """Create a smooth torus mesh."""
    name = clean_node_name(name)
    node = cmds.polyTorus(
        name=name,
        radius=max(0.1, float(radius)),
        sectionRadius=max(0.05, float(section_radius)),
        subdivisionsX=sx,
        subdivisionsY=sy,
        axis=axis,
        constructionHistory=False,
    )[0]
    cmds.polySoftEdge(node, angle=60.0, constructionHistory=False)
    set_srt(node, pos=center, rot=rot, scale=scale)
    if parent:
        node = safe_parent(node, parent)
    return node


def create_mesh_openmaya(
    name: str,
    vertices: Sequence[tuple[float, float, float]],
    faces: Sequence[Sequence[int]],
    parent: str | None = None,
    soft_angle: float = 35.0,
) -> str:
    """Create a closed polygon mesh via OpenMaya MFnMesh with outward normals & clean map1 UVs."""
    name = clean_node_name(name)
    pts = om.MPointArray([om.MPoint(float(v[0]), float(v[1]), float(v[2])) for v in vertices])
    counts = om.MIntArray([len(f) for f in faces])
    connects = om.MIntArray([int(idx) for f in faces for idx in f])

    fn = om.MFnMesh()
    created = fn.create(pts, counts, connects)
    u_arr = om.MFloatArray([float(v[0] + v[2]) * 0.01 for v in vertices])
    v_arr = om.MFloatArray([float(v[1]) * 0.01 for v in vertices])
    fn.setUVs(u_arr, v_arr, "map1")
    fn.assignUVs(counts, connects, "map1")

    xform_obj = created if created.hasFn(om.MFn.kTransform) else om.MFnDagNode(created).parent(0)
    dag = om.MDagPath.getAPathTo(xform_obj)
    node = cmds.rename(dag.fullPathName(), name)
    if parent:
        node = safe_parent(node, parent)
    shapes = cmds.listRelatives(node, shapes=True, fullPath=True) or []
    if shapes:
        shp = cmds.rename(shapes[0], f"{name}Shape")
        cmds.sets(shp, edit=True, forceElement="initialShadingGroup")
    cmds.polyNormal(node, normalMode=2, userNormalMode=0, constructionHistory=False)
    cmds.polySoftEdge(node, angle=soft_angle, constructionHistory=False)
    return node


def create_prism_extrude_z(
    name: str,
    profile_xy: Sequence[tuple[float, float]],
    z0: float,
    z1: float,
    parent: str | None = None,
    bevel: float = 0.0,
    segments: int = 1,
    soft_angle: float = 35.0,
) -> str:
    """Extrude a closed 2D (x, y) polygon along Z from z0 to z1 cleanly."""
    n = len(profile_xy)
    verts: list[tuple[float, float, float]] = []
    faces: list[list[int]] = []
    for x, y in profile_xy:
        verts.append((float(x), float(y), float(z0)))
    for x, y in profile_xy:
        verts.append((float(x), float(y), float(z1)))

    area = 0.0
    for i in range(n):
        x0, y0 = profile_xy[i]
        x1, y1 = profile_xy[(i + 1) % n]
        area += x0 * y1 - x1 * y0

    ccw = list(range(n)) if area >= 0 else list(reversed(range(n)))
    z_sign = 1.0 if z1 >= z0 else -1.0
    for i in range(n):
        a = ccw[i]
        b = ccw[(i + 1) % n]
        if z_sign > 0:
            faces.append([a, b, n + b, n + a])
        else:
            faces.append([b, a, n + a, n + b])

    if z_sign > 0:
        faces.append(list(reversed(ccw)))
        faces.append([n + idx for idx in ccw])
    else:
        faces.append(ccw)
        faces.append([n + idx for idx in reversed(ccw)])

    node = create_mesh_openmaya(name, verts, faces, parent=parent, soft_angle=soft_angle)
    if bevel > 0.05:
        try:
            cmds.polyBevel3(node, offset=bevel, offsetAsFraction=False, segments=segments, chamfer=True, constructionHistory=False)
            cmds.polySoftEdge(node, angle=soft_angle, constructionHistory=False)
        except RuntimeError:
            pass
    return node


def create_faceted_loft(
    name: str,
    rings: Sequence[Sequence[tuple[float, float, float]]],
    parent: str | None = None,
    cap_start: bool = True,
    cap_end: bool = True,
    soft_angle: float = 42.0,
) -> str:
    """Loft equal-length 3D rings into a watertight manifold shell."""
    verts: list[tuple[float, float, float]] = []
    faces: list[list[int]] = []
    ring_len = len(rings[0])
    ring_ids: list[list[int]] = []
    for r in rings:
        ids = []
        for v in r:
            verts.append((float(v[0]), float(v[1]), float(v[2])))
            ids.append(len(verts) - 1)
        ring_ids.append(ids)

    for ri in range(len(ring_ids) - 1):
        r0, r1 = ring_ids[ri], ring_ids[ri + 1]
        for s in range(ring_len):
            sn = (s + 1) % ring_len
            faces.append([r0[s], r0[sn], r1[sn], r1[s]])

    if cap_start and ring_ids:
        faces.append(list(reversed(ring_ids[0])))
    if cap_end and ring_ids:
        faces.append(list(ring_ids[-1]))

    return create_mesh_openmaya(name, verts, faces, parent=parent, soft_angle=soft_angle)


def create_extruded_beam(
    name: str,
    p0: tuple[float, float, float],
    p1: tuple[float, float, float],
    width: float,
    height: float,
    parent: str | None = None,
    bevel: float = 0.4,
) -> str:
    """Create a chamfered rectangular beam aligned from p0 to p1."""
    dx = p1[0] - p0[0]
    dy = p1[1] - p0[1]
    dz = p1[2] - p0[2]
    horiz = math.hypot(dx, dz)
    length = math.sqrt(dx * dx + dy * dy + dz * dz)
    mid = ((p0[0] + p1[0]) * 0.5, (p0[1] + p1[1]) * 0.5, (p0[2] + p1[2]) * 0.5)
    yaw_deg = math.degrees(math.atan2(dx, dz))
    pitch_deg = -math.degrees(math.atan2(dy, horiz)) if horiz > 1e-5 else (-90.0 if dy > 0 else 90.0)
    return poly_box(name=name, center=mid, size=(width, height, length), parent=parent, rot=(pitch_deg, yaw_deg, 0.0), bevel=bevel)


def create_swept_profile(
    name: str,
    path_pts: Sequence[tuple[float, float, float]],
    profile_xy: Sequence[tuple[float, float]],
    parent: str | None = None,
    cap_ends: bool = True,
    soft_angle: float = 42.0,
) -> str:
    """Sweep an arbitrary closed 2D cross-section profile along a 3D polyline smoothly."""
    verts: list[tuple[float, float, float]] = []
    faces: list[list[int]] = []
    rings: list[list[int]] = []
    n_pts = len(path_pts)
    n_prof = len(profile_xy)
    up_ref = om.MVector(0.0, 1.0, 0.0)

    for i, pt in enumerate(path_pts):
        if i == 0:
            tan = om.MVector(path_pts[1][0] - pt[0], path_pts[1][1] - pt[1], path_pts[1][2] - pt[2])
        elif i == n_pts - 1:
            tan = om.MVector(pt[0] - path_pts[-2][0], pt[1] - path_pts[-2][1], pt[2] - path_pts[-2][2])
        else:
            tan = om.MVector(path_pts[i + 1][0] - path_pts[i - 1][0], path_pts[i + 1][1] - path_pts[i - 1][1], path_pts[i + 1][2] - path_pts[i - 1][2])
        tan.normalize()
        right = (tan ^ up_ref)
        if right.length() < 1e-5:
            right = om.MVector(1.0, 0.0, 0.0)
        else:
            right.normalize()
        up = (right ^ tan).normal()

        ring: list[int] = []
        for px, py in profile_xy:
            world_p = om.MVector(*pt) + right * px + up * py
            verts.append((world_p.x, world_p.y, world_p.z))
            ring.append(len(verts) - 1)
        rings.append(ring)

    for ri in range(len(rings) - 1):
        r0, r1 = rings[ri], rings[ri + 1]
        for s in range(n_prof):
            sn = (s + 1) % n_prof
            faces.append([r0[s], r0[sn], r1[sn], r1[s]])

    if cap_ends and rings:
        faces.append(list(reversed(rings[0])))
        faces.append(list(rings[-1]))

    return create_mesh_openmaya(name, verts, faces, parent=parent, soft_angle=soft_angle)


def create_swept_tube(
    name: str,
    path_pts: Sequence[tuple[float, float, float]],
    radius: float,
    radial_segs: int = 10,
    parent: str | None = None,
    cap_ends: bool = True,
) -> str:
    """Sweep a smooth circular cross-section along a 3D polyline using parallel transport."""
    verts: list[tuple[float, float, float]] = []
    faces: list[list[int]] = []
    rings: list[list[int]] = []
    n_pts = len(path_pts)
    prev_norm: om.MVector | None = None

    for i, pt in enumerate(path_pts):
        if i == 0:
            tan = om.MVector(path_pts[1][0] - pt[0], path_pts[1][1] - pt[1], path_pts[1][2] - pt[2])
        elif i == n_pts - 1:
            tan = om.MVector(pt[0] - path_pts[-2][0], pt[1] - path_pts[-2][1], pt[2] - path_pts[-2][2])
        else:
            tan = om.MVector(path_pts[i + 1][0] - path_pts[i - 1][0], path_pts[i + 1][1] - path_pts[i - 1][1], path_pts[i + 1][2] - path_pts[i - 1][2])
        tan.normalize()
        if prev_norm is None:
            up = om.MVector(0.0, 1.0, 0.0) if abs(tan.y) < 0.85 else om.MVector(1.0, 0.0, 0.0)
            binorm = (tan ^ up).normal()
            norm = (binorm ^ tan).normal()
        else:
            proj = prev_norm - tan * (prev_norm * tan)
            if proj.length() < 1e-5:
                up = om.MVector(0.0, 1.0, 0.0) if abs(tan.y) < 0.85 else om.MVector(1.0, 0.0, 0.0)
                norm = ((tan ^ up) ^ tan).normal()
            else:
                norm = proj.normal()
            binorm = (tan ^ norm).normal()
        prev_norm = norm

        ring: list[int] = []
        for s in range(radial_segs):
            ang = 2.0 * math.pi * s / radial_segs
            off = norm * (radius * math.cos(ang)) + binorm * (radius * math.sin(ang))
            verts.append((pt[0] + off.x, pt[1] + off.y, pt[2] + off.z))
            ring.append(len(verts) - 1)
        rings.append(ring)

    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for s in range(radial_segs):
            sn = (s + 1) % radial_segs
            faces.append([r0[s], r0[sn], r1[sn], r1[s]])

    if cap_ends and rings:
        cb = len(verts)
        verts.append(path_pts[0])
        for s in range(radial_segs):
            sn = (s + 1) % radial_segs
            faces.append([cb, rings[0][sn], rings[0][s]])
        ct = len(verts)
        verts.append(path_pts[-1])
        for s in range(radial_segs):
            sn = (s + 1) % radial_segs
            faces.append([ct, rings[-1][s], rings[-1][sn]])

    return create_mesh_openmaya(name, verts, faces, parent=parent, soft_angle=60.0)
