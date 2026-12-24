"""Planted-foot locomotion and character gesture envelopes."""

from math import cos, pi, sin

import numpy as np

from .characters import pose
from .core import V, ease, lerp, rot, up


def steps(phase, at_fn, heading_fn=None, contact=1.0):
    """Return left/right foot states where stance feet lock to discrete plant_id coordinates."""
    feet = []
    for side in (-1, 1):
        offset = (side + 1) // 2
        step_idx = 2 * int(np.floor((phase - offset) / 2.0)) + offset
        w = ease(contact, 2.0, phase - step_idx)
        a = at_fn(step_idx, side)
        b = at_fn(step_idx + 2, side)
        lift_h = 0.24 if contact == 1.0 else 0.46
        pos = lerp(a, b, w) + up * (lift_h * sin(w * pi))
        plant_id = step_idx if (phase - step_idx) <= contact else None
        if heading_fn is None:
            feet.append((pos, plant_id))
        else:
            feet.append((pos, plant_id, rot(lerp(heading_fn(step_idx), heading_fn(step_idx + 2), w))))
    return feet


def turn(t, start, end, a0, a1):
    return lerp(a0, a1, ease(start, end, t))


def gesture(t, start, end):
    return sin(pi * ease(start, end, t))


def walk(
    m,
    t,
    spec,
    origin,
    yaw=0.0,
    stride=0.82,
    cadence=2.3,
    running=False,
    wave=0.0,
    point_target=None,
    height_fn=None,
    **pose_args,
):
    """Grounded walking/running cycle with zero planted-foot slip."""
    phase = float(t) * cadence
    A = rot(yaw)
    origin = np.asarray(origin, dtype=float)

    def ground_pt(p):
        p = np.array(p, dtype=float)
        if height_fn is not None:
            p[1] = float(height_fn(p[0], p[2]))
        return p

    def at(j, side):
        raw = origin + A @ V(0.18 * side, 0.0, (j + 0.5) * stride)
        return ground_pt(raw)

    feet = steps(phase, at, heading_fn=lambda _: yaw, contact=0.69 if running else 1.0)
    center = ground_pt(origin + A[:, 2] * (phase * stride))
    swing = cos(phase * pi)
    hands = [
        center + A @ V(0.50 * side, 1.54 + 0.18 * running + 0.10 * (swing**2), 0.12 + side * swing * 0.44)
        for side in (-1, 1)
    ]
    if wave > 0.0:
        wave_hand = center + A @ V(0.76 + 0.16 * sin(t * 15.0), 2.70, 0.34)
        hands[1] = lerp(hands[1], wave_hand, wave)
    if point_target is not None:
        hands[1] = lerp(hands[1], np.asarray(point_target, dtype=float), float(pose_args.pop("point_w", 1.0)))

    return pose(
        m,
        t,
        spec,
        center,
        yaw=yaw,
        feet=feet,
        hands=hands,
        bob=(0.12 if running else 0.065) * (sin(phase * pi) ** 2),
        lean=0.14 if running else 0.045,
        bank=0.05 * swing,
        **pose_args,
    )
