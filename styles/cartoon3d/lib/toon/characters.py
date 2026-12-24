"""True 3D sculpted bean characters with view-dependent cheeks, headwear, and curved tube limbs."""

from dataclasses import dataclass
from functools import lru_cache
from math import cos, pi, sin

import numpy as np
from PIL import ImageColor
from scipy.interpolate import PchipInterpolator

from .core import V, align, eye3, lathe, lerp, roll, rot, smooth_profile, tilt, unit

STYLES = ("beanie", "swept", "cap", "plain", "skier")
EXPRESSIONS = ("neutral", "smile", "surprised", "squint", "determined", "blink", "sad", "smug", "worried")


@dataclass(frozen=True)
class CharacterSpec:
    name: str
    style: str = "beanie"
    skin: str = "#fbf4ea"
    body: str = "#1f7a8c"
    clothes: str = "#f4d35e"
    hair: str = "#3b2318"
    hat: str = "#d63b2f"
    cheek: str = "#ef7d72"
    eyes: str = "#160f22"
    mouth: str = "#241122"
    ratio: float = 1.06
    band: tuple = (1.02, 1.12)
    expression: str = "smile"


kip = CharacterSpec(
    name="Kip",
    style="beanie",
    skin="#fbf3e8",
    body="#1c6e7d",
    clothes="#f4c95d",
    hair="#3b2318",
    hat="#d93829",
    cheek="#f08074",
    eyes="#171022",
    mouth="#281224",
    ratio=1.06,
    band=(1.02, 1.12),
    expression="smile",
)

mira = CharacterSpec(
    name="Mira",
    style="swept",
    skin="#fde6d0",
    body="#c86b2d",
    clothes="#fce3a4",
    hair="#4a281d",
    hat="#e69f4c",
    cheek="#eb7a70",
    eyes="#171022",
    mouth="#281224",
    ratio=1.05,
    band=(1.01, 1.11),
    expression="smug",
)

bram = CharacterSpec(
    name="Bram",
    style="cap",
    skin="#fbf2e6",
    body="#1c2a44",
    clothes="#1e6f78",
    hair="#2e211b",
    hat="#6e3d28",
    cheek="#ec7e74",
    eyes="#150e20",
    mouth="#241120",
    ratio=1.06,
    band=(1.02, 1.12),
    expression="determined",
)

skier = CharacterSpec(
    name="Skier",
    style="skier",
    skin="#fbf3e8",
    body="#df2834",
    clothes="#fbf1d6",
    hair="#3b2318",
    hat="#d92b36",
    cheek="#f08074",
    eyes="#150e20",
    mouth="#241120",
    ratio=1.05,
    band=(1.01, 1.11),
    expression="smug",
)

guest = CharacterSpec(
    name="Guest",
    style="swept",
    skin="#fde7d2",
    body="#16928f",
    clothes="#fdf0d5",
    hair="#c85f2c",
    hat="#c85f2c",
    cheek="#ee8276",
    eyes="#150e20",
    mouth="#241120",
    ratio=1.06,
    band=(1.02, 1.12),
    expression="neutral",
)

guest_coat = CharacterSpec(
    name="GuestCoat",
    style="swept",
    skin="#fbe4ce",
    body="#703d9e",
    clothes="#f6d88b",
    hair="#2d1a22",
    hat="#2d1a22",
    cheek="#ec7d72",
    eyes="#150e20",
    mouth="#241120",
    ratio=1.06,
    band=(1.02, 1.12),
    expression="neutral",
)

engineer = CharacterSpec(
    name="Engineer",
    style="cap",
    skin="#fde8d4",
    body="#1d4473",
    clothes="#f5a623",
    hair="#3a2318",
    hat="#f5b82e",
    cheek="#ee7e74",
    eyes="#150e20",
    mouth="#241120",
    ratio=1.06,
    band=(1.02, 1.12),
    expression="smile",
)

inspector = CharacterSpec(
    name="Inspector",
    style="swept",
    skin="#fbf0e4",
    body="#6e4b3a",
    clothes="#e8d4b2",
    hair="#2a1e1a",
    hat="#2a1e1a",
    cheek="#ec7d72",
    eyes="#150e20",
    mouth="#241120",
    ratio=1.06,
    band=(1.02, 1.12),
    expression="worried",
)

tourist_sun = CharacterSpec(
    name="TouristSun",
    style="swept",
    skin="#fde4cb",
    body="#e6534b",
    clothes="#fff1c4",
    hair="#4b2a19",
    hat="#4b2a19",
    cheek="#f08276",
    eyes="#150e20",
    mouth="#241120",
    ratio=1.06,
    band=(1.02, 1.12),
    expression="smile",
)

boss = CharacterSpec(
    name="Boss",
    style="swept",
    skin="#fde8d4",
    body="#1e2438",
    clothes="#d92630",
    hair="#1c1418",
    hat="#1c1418",
    cheek="#ec7d72",
    eyes="#150e20",
    mouth="#241120",
    ratio=1.06,
    band=(1.02, 1.12),
    expression="smug",
)


def local_pt_world(origin, yaw, pt):
    """Transform a character-local offset (lx, ly, lz) into world space."""
    return np.asarray(origin, dtype=float) + rot(yaw) @ np.asarray(pt, dtype=float)


@lru_cache(None)
def _rgb(hex_color):
    return np.array(ImageColor.getrgb(hex_color), dtype=np.float32) / 255.0


def register_material(m, spec, expression):
    expr = expression or spec.expression
    style_idx = STYLES.index(spec.style)
    key = (spec, expr)
    if key not in m.materials:
        m.materials.append(key)
    return style_idx, m.materials.index(key)


def pack_palette(m, cast):
    """Return (18, 9, 3) float32 uniform array for GLSL shader palette slots."""
    data = np.zeros((18, 9, 3), dtype=np.float32)
    if len(m.materials) > len(data):
        raise ValueError("Exceeded 18 distinct character/expression material slots in one frame")
    for idx, (spec, expr) in enumerate(m.materials):
        cast_id = cast.index(spec) + 1 if spec in cast else 0
        data[idx, 0] = (
            float(STYLES.index(spec.style)),
            float(EXPRESSIONS.index(expr)),
            float(cast_id),
        )
        data[idx, 1:] = [
            _rgb(c)
            for c in (
                spec.skin,
                spec.body,
                spec.clothes,
                spec.hair,
                spec.hat,
                spec.cheek,
                spec.eyes,
                spec.mouth,
            )
        ]
    return data


@lru_cache(None)
def head_form():
    """Sculpted 47x73 3D bean skull with rolling jaw, gently flattened chin, and inset temples."""
    a = np.linspace(0.0, pi, 47)
    y = -0.508 * np.cos(a)
    r_sq = PchipInterpolator(
        [-0.508, -0.502, -0.48, -0.435, -0.36, -0.25, -0.145, -0.06, 0.04, 0.16, 0.29, 0.43, 0.509],
        np.square([0.0, 0.094, 0.192, 0.287, 0.375, 0.455, 0.501, 0.513, 0.496, 0.464, 0.401, 0.262, 0.0]),
    )(y)
    r = np.sqrt(np.maximum(0.0, r_sq))
    q = lathe(r, y, 73)
    q[:, :, 2] *= 0.972
    uv = q / V(0.51, 0.47, 0.49)
    cheek = np.exp(-(((y[:, None] + 0.205) / 0.155) ** 2))
    return q, uv, cheek


def skull(m, head, H, style_idx, spec, slot, flat_check=False):
    """Add sculpted 3D bean head mesh with automatic inverted-hull outline shell."""
    q, uv, cheek = head_form()
    if flat_check:
        p = q.copy()
    else:
        view = H.T @ unit(m.eye - head)
        across = unit(V(view[2], 0.0, -view[0]))
        if np.linalg.norm(across) < 1e-5:
            across = V(1.0, 0.0, 0.0)
        side = q @ across
        turn_amt = -float(view[0])
        bulge = (
            cheek * (0.022 * turn_amt + 0.010 * side + 0.032 * side * (turn_amt**2))
            + 0.006 * np.sin(8.0 * q[:, :, 1] + style_idx) * np.abs(side)
        )
        p = q + bulge[:, :, None] * across
        p[:, :, 1] += 0.016 * q[:, :, 0] * sin(style_idx * 2.0 + 0.6)

    p = p * V(0.962 * spec.ratio / 1.05, 0.935, 0.962)
    m.add(p @ H.T + head, 4, seed=float(slot), uv=uv)


def _swept_hair(m, head, H, style_idx, slot):
    a = np.linspace(0.0, 2.0 * pi, 73)
    side = 1.0 if style_idx in (1, 5) else -1.0
    line = (
        0.295
        + 0.026 * np.cos(4.0 * a + 0.8 * side)
        - 0.295 * (1.0 - np.cos(a))
        - 0.11 * np.exp(-(((np.cos(a) - 0.34) / 0.14) ** 2))
    )
    line = np.clip(line, -0.45, 0.49)
    angle = np.linspace(0.0, 1.0, 16)[:, None] * np.arccos(line / 0.525)
    q = np.stack(
        (0.542 * np.sin(angle) * np.sin(a), 0.528 * np.cos(angle), 0.520 * np.sin(angle) * np.cos(a)),
        axis=2,
    )[::-1]
    q = np.concatenate((q[:1] * 0.86, q), axis=0)
    m.add(q @ H.T + head, 6, seed=float(slot), uv=q)


def _draw_headwear(m, head, H, style, style_idx, slot, t):
    if style in ("beanie", "skier"):
        r_d, y_d = smooth_profile(
            [0.01, 0.505, 0.535, 0.515, 0.455, 0.345, 0.185, 0.01],
            [0.168, 0.172, 0.255, 0.365, 0.475, 0.555, 0.605, 0.620],
            rings=28,
        )
        m.shape(head, r_d, y_d, 6, seed=float(slot), R=H, n=61, depth=0.97)
        r_c, y_c = smooth_profile(
            [0.01, 0.512, 0.562, 0.564, 0.528, 0.01],
            [0.142, 0.148, 0.192, 0.258, 0.278, 0.280],
            rings=20,
        )
        m.shape(head, r_c, y_c, 7, seed=float(slot), R=H, n=61, depth=0.98)
        pom_pos = head + H @ V(0.024 * sin(t * 5.0), 0.668, -0.035)
        m.ball(pom_pos, 0.115, 7, seed=float(slot), R=H, n=26, m=16)
    elif style == "swept":
        _swept_hair(m, head, H, style_idx, slot)
        for d in (-1.0, 1.0):
            m.ball(
                head + H @ V(d * 0.18 + 0.04, 0.34 - 0.03 * d, 0.23),
                (0.27 - 0.04 * d, 0.125, 0.215),
                6,
                seed=float(slot),
                R=H @ roll(-d * 0.35),
                n=28,
                m=16,
            )
    elif style == "cap":
        r_d, y_d = smooth_profile(
            [0.02, 0.492, 0.525, 0.505, 0.435, 0.315, 0.145, 0.008],
            [0.158, 0.162, 0.275, 0.405, 0.510, 0.585, 0.630, 0.642],
            rings=28,
        )
        m.shape(head, r_d, y_d, 6, seed=float(slot), R=H, n=61, depth=0.97)
        r_c, y_c = smooth_profile(
            [0.01, 0.512, 0.548, 0.548, 0.522, 0.01],
            [0.145, 0.150, 0.195, 0.268, 0.285, 0.288],
            rings=20,
        )
        m.shape(head, r_c, y_c, 7, seed=float(slot), R=H, n=61, depth=0.98)
        m.ball(head + H @ V(0.0, 0.205, 0.355), (0.37, 0.042, 0.24), 7, seed=float(slot), R=H @ tilt(0.10), n=32, m=14)
        for d in (-1.0, 1.0):
            m.ball(head + H @ V(d * 0.485, 0.035, -0.02), (0.075, 0.215, 0.195), 6, seed=float(slot), R=H, n=22, m=14)


def draw_skis(m, root, R, width=0.207):
    """Add sleek curved-tip red-and-gold 3D alpine skis + bindings."""
    for side in (-1.0, 1.0):
        origin = np.asarray(root, dtype=float) + R @ V(width * side, 0.015, 0.068 * side)
        z_pts = np.linspace(-1.12, 1.45, 22)
        y_pts = np.where(z_pts > 0.72, 0.44 * ((z_pts - 0.72) ** 2), 0.0)
        hw = 0.092 - 0.028 * np.clip((z_pts - 0.90) / 0.55, 0.0, 1.0)
        # Top curved plank strip
        rows = len(z_pts)
        top = np.zeros((rows, 4, 3), dtype=float)
        uv_ski = np.zeros((rows, 4, 3), dtype=float)
        for ri, (z, y, w) in enumerate(zip(z_pts, y_pts, hw)):
            top[ri, 0] = (-w, y, z)
            top[ri, 1] = (-w, y + 0.042, z)
            top[ri, 2] = (w, y + 0.042, z)
            top[ri, 3] = (w, y, z)
            uv_ski[ri, 0] = (-0.09, 0.0, z / 1.45)
            uv_ski[ri, 1] = (-0.09, 0.042, z / 1.45)
            uv_ski[ri, 2] = (0.09, 0.042, z / 1.45)
            uv_ski[ri, 3] = (0.09, 0.0, z / 1.45)
        m.add(top @ R.T + origin, 9, seed=float(side), uv=uv_ski, closed=False)
        # Binding block
        m.box(origin + R @ V(0.0, 0.065, -0.02), (0.14, 0.055, 0.34), 45, R=R)


def _draw_scarf(m, hip, B, t, slot, wave_gain=1.0, scarf_dir=None, mat_id=15):
    r_col, y_col = smooth_profile(
        [0.01, 0.41, 0.468, 0.455, 0.382, 0.01],
        [0.95, 0.96, 1.02, 1.13, 1.18, 1.20],
        rings=18,
    )
    m.shape(hip, r_col, y_col, mat_id, seed=float(slot), R=B, n=49, depth=0.91)
    if scarf_dir is None:
        d_local = V(-0.56, -0.22, -0.58)
    else:
        d_local = np.asarray(scarf_dir, dtype=float)
    segs = 14
    ribbon = np.zeros((segs, 2, 3), dtype=float)
    uv_rib = np.zeros((segs, 2, 3), dtype=float)
    for j in range(segs):
        u = j / (segs - 1)
        wx = -0.18 + d_local[0] * u
        wy = 1.02 + d_local[1] * u + 0.088 * sin(t * 8.5 - u * 4.2) * wave_gain * u
        wz = -0.18 + d_local[2] * u + 0.082 * cos(t * 6.2 - u * 3.5) * wave_gain * u
        half_w = 0.102 + 0.030 * u
        ribbon[j, 0] = hip + B @ V(wx, wy + half_w, wz)
        ribbon[j, 1] = hip + B @ V(wx, wy - half_w, wz - 0.03)
        uv_rib[j, 0] = (0.0, 1.0, u * 1.4)
        uv_rib[j, 1] = (0.0, 0.0, u * 1.4)
    m.add(ribbon, mat_id, seed=float(slot), uv=uv_rib, closed=False)
    for k in range(5):
        a = lerp(ribbon[-1, 0], ribbon[-1, 1], (k + 0.5) / 5.0)
        b = a + unit(a - lerp(ribbon[-2, 0], ribbon[-2, 1], (k + 0.5) / 5.0)) * (0.095 + 0.020 * sin(k * 2.1))
        m.rod(a, b, 0.013, mat_id, seed=float(slot), n=10)


def _draw_mitten(m, hand, elbow, side, B):
    arm_dir = unit(hand - elbow)
    m.ball(hand, 0.086, 8, seed=2.0, n=14, m=10)
    thumb_pos = hand + B[:, 0] * (-0.062 * side) + B[:, 2] * 0.038
    m.ball(thumb_pos, 0.043, 8, seed=2.0, n=10, m=8)
    m.ball(hand - 0.072 * arm_dir, (0.070, 0.026, 0.070), 11, seed=1.0, R=align(arm_dir), n=12, m=8)


def _draw_boot(m, heel, foot_R, side):
    sole_center = heel + foot_R @ V(0.0, 0.045, 0.14)
    m.ball(sole_center, (0.105, 0.052, 0.205), 10, seed=float(side), R=foot_R, n=16, m=10)
    ankle_pos = heel + foot_R @ V(0.0, 0.105, 0.02)
    m.ball(ankle_pos, (0.082, 0.075, 0.090), 10, seed=float(side), R=foot_R, n=14, m=8)


def pose(
    m,
    t,
    spec,
    origin,
    yaw=0.0,
    turn=0.0,
    nod=0.0,
    lean=0.0,
    bank=0.0,
    feet=None,
    bob=0.0,
    hands=None,
    actor_id=None,
    expression=None,
    scarf_wave=1.0,
    scarf_dir=None,
    torso_yaw=0.0,
    local_hands=None,
    local_feet=None,
    elbow_out=None,
    posture="stand",
    idle_sway=1.0,
):
    """Build articulated 3D bean character at ground position origin and return (head_pos, H)."""
    style_idx, slot = register_material(m, spec, expression)
    o = np.asarray(origin, dtype=float)
    A = rot(yaw)

    if posture == "swim":
        hip_h = 0.06
        lean_use = lean
    elif posture == "lounge":
        hip_h = 0.42
        lean_use = -0.92 if lean == 0.0 else lean
    elif posture == "sit":
        hip_h = 0.56
        lean_use = lean
    elif posture == "dive":
        hip_h = 0.48
        lean_use = 1.12 if lean == 0.0 else lean
    else:
        hip_h = 1.14
        lean_use = lean

    B = rot(yaw + torso_yaw) @ roll(bank) @ tilt(lean_use)
    phase = float(style_idx)
    H = rot(yaw + torso_yaw + turn) @ roll(bank * 1.1 + 0.030 * idle_sway * sin(t * 3.8 + phase)) @ tilt(nod)

    # Stockier, bouncier proportions (no stilty thin legs!)
    torso_w = 0.388
    hip = o + A @ V(0.016 * idle_sway * sin(t * 3.2 + phase), hip_h + 0.012 * idle_sway * sin(t * 5.0 + phase) + bob, 0.0)
    head = hip + B @ V(0.0, 1.46, 0.072)

    # Silky 36-ring PCHIP-upsampled 3D capsule torso
    rt, yt = smooth_profile(
        torso_w * np.array([0.01, 0.58, 0.82, 0.97, 1.06, 1.02, 0.95, 0.88, 0.64, 0.01]),
        [0.0, 0.004, 0.028, 0.072, 0.26, 0.55, 0.90, 1.02, 1.10, 1.14],
        rings=36,
    )
    m.shape(hip, rt, yt, 5, seed=float(slot), R=B, n=61, depth=0.85)

    skull(m, head, H, style_idx, spec, slot)
    _draw_headwear(m, head, H, spec.style, style_idx, slot, t)
    if spec.style in ("beanie", "cap", "skier"):
        _draw_scarf(m, hip, B, t, slot, wave_gain=scarf_wave, scarf_dir=scarf_dir, mat_id=12 if spec.style == "skier" else 15)

    if local_feet is not None:
        feet = [
            (o + A @ V(float(lx), float(ly), float(lz)), pid, A)
            for lx, ly, lz, pid in local_feet
        ]
    elif feet is None:
        if posture == "lounge":
            feet = [
                (o + A @ V(-0.18, 0.36, 1.05), None, A),
                (o + A @ V(0.18, 0.36, 1.05), None, A),
            ]
        elif posture == "sit":
            feet = [
                (o + A @ V(-0.18, 0.0, 0.46), None, A),
                (o + A @ V(0.18, 0.0, 0.46), None, A),
            ]
        elif posture == "dive":
            feet = [
                (o + A @ V(-0.20, 0.14, -0.92), None, A),
                (o + A @ V(0.20, 0.22, -1.04), None, A),
            ]
        else:
            feet = [
                (o + A @ V(-0.18, 0.0, 0.0), 0, A),
                (o + A @ V(0.18, 0.0, 0.0), 1, A),
            ]

    name_key = actor_id or spec.name
    foot_pts = []
    if posture != "swim":
        for idx, side in enumerate((-1.0, 1.0)):
            entry = feet[idx]
            heel = np.asarray(entry[0], dtype=float)
            plant_id = entry[1]
            foot_R = entry[2] if len(entry) > 2 else A

            hip_socket = hip + B @ V(0.175 * side, 0.06, 0.0)
            ankle = heel + foot_R @ V(0.0, 0.095, 0.01)
            mid = lerp(hip_socket, ankle, 0.48)
            if posture == "sit":
                knee = mid + foot_R @ V(0.04 * side, 0.16, 0.34)
            elif posture == "lounge":
                knee = mid + foot_R @ V(0.04 * side, 0.16, 0.06)
            elif posture == "dive":
                knee = mid + foot_R @ V(0.04 * side, 0.08, -0.06)
            else:
                knee = mid + foot_R @ V(0.04 * side, 0.06, 0.24)
            m.limb(hip_socket, knee, ankle, side, r=0.036, mat_id=8)
            _draw_boot(m, heel, foot_R, side)

            toe = heel + foot_R @ V(0.0, 0.0, 0.30)
            m.soles.append((heel.tolist(), toe.tolist()))
            if plant_id is not None:
                m.contacts.append((name_key, int(side), int(plant_id), heel.tolist(), toe.tolist()))
            foot_pts.append(heel.tolist())

    if local_hands is not None:
        hands = [
            o + A @ V(float(lx), float(ly), float(lz))
            for lx, ly, lz in local_hands
        ]
    elif hands is None:
        if posture == "swim":
            hands = [
                o + A @ V(-0.62, 0.52 + 0.10 * sin(t * 5.0 + phase), 0.28),
                o + A @ V(0.62, 0.52 + 0.10 * cos(t * 5.0 + phase), 0.28),
            ]
        elif posture == "lounge":
            hands = [
                o + A @ V(-0.56, 0.72, -0.22),
                o + A @ V(0.56, 0.72, -0.22),
            ]
        elif posture == "dive":
            hands = [
                o + A @ V(-0.46, 0.66, 1.38),
                o + A @ V(0.46, 0.66, 1.38),
            ]
        elif posture == "sit":
            hands = [
                o + A @ V(-0.50, 0.90, 0.26),
                o + A @ V(0.50, 0.90, 0.26),
            ]
        else:
            hands = [
                o + A @ V(-0.56, 1.38, 0.16),
                o + A @ V(0.56, 1.38, 0.16),
            ]

    shoulders = []
    elbows = []
    hand_pts = []
    for idx, side in enumerate((-1.0, 1.0)):
        shoulder = hip + B @ V(0.34 * side, 0.88, 0.02)
        hand = np.asarray(hands[idx], dtype=float)
        out_x = (float(elbow_out[idx]) if elbow_out is not None else 0.28) * side
        elbow = lerp(shoulder, hand, 0.50) + B @ V(out_x, -0.14, 0.12)
        # Torso-clearance elbow solver: keep elbows cleanly outside bean torso radius
        el = B.T @ (elbow - hip)
        if -0.05 <= el[1] <= 1.20:
            r_el = float(np.hypot(el[0], el[2]))
            if r_el < 0.54:
                if el[0] * side < 0.44:
                    el[0] = side * 0.44
                r_el = float(np.hypot(el[0], el[2]))
                if r_el < 0.54:
                    sc = 0.54 / max(1e-5, r_el)
                    el[0] *= sc
                    el[2] *= sc
            elbow = hip + B @ el
        m.limb(shoulder, elbow, hand, side, r=0.032, mat_id=8)
        _draw_mitten(m, hand, elbow, side, B)
        shoulders.append(shoulder.tolist())
        elbows.append(elbow.tolist())
        hand_pts.append(hand.tolist())

    m.limbs.append((name_key, hip.tolist(), B.tolist(), shoulders, elbows, hand_pts, foot_pts))
    return head, H
