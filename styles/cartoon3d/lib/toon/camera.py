"""Gaussian-smoothed continuous 9:16 camera rig and smoothness metrics."""

from dataclasses import dataclass, field

import numpy as np
from scipy.spatial.transform import Rotation

from .core import roll, smooth, unit, up
from .lighting import LIGHT_PRESETS


@dataclass
class Shot:
    name: str
    start: float
    keys: list
    light: str = "dawn"
    shadow: tuple = ((0.0, 0.0, 0.0), 26.0)
    sd: float = 0.145
    fast: tuple = ()
    rush: tuple = ()
    rim: float = 1.0
    shutter_gain: float = 1.0
    spline: object = field(init=False, repr=False)

    def __post_init__(self):
        if self.light not in LIGHT_PRESETS or self.shadow[1] <= 0 or self.sd <= 0:
            raise ValueError(f"{self.name}: invalid light preset, shadow extent, or smoothing sd")
        if len(self.keys) < 2:
            raise ValueError(f"{self.name}: need at least 2 camera keys")
        rows = []
        prev_t = -1e9
        for entry in self.keys:
            t, p, q, fov, *rest = entry
            if t <= prev_t:
                raise ValueError(f"{self.name}: camera key times must strictly increase ({t} <= {prev_t})")
            prev_t = t
            p_arr = np.asarray(p, dtype=float)
            q_arr = np.asarray(q, dtype=float)
            d = q_arr - p_arr
            if np.linalg.norm(d[[0, 2]]) < 1e-6 or not (0.0 < float(fov) < 180.0):
                raise ValueError(f"{self.name}: aim away from vertical axis and keep 0 < fov < 180")
            bank = float(rest[0]) if rest else 0.0
            rows.append([float(t), *p_arr, *unit(d), float(np.linalg.norm(d)), float(fov), bank])
        self.spline = smooth(rows, self.sd)


def project(sample):
    """Build camera basis, lens tan(vfov/2), 9:16 VP matrix, and focus distance."""
    eye = np.asarray(sample[:3], dtype=float)
    direction = unit(sample[3:6])
    focus = float(sample[6])
    fov = float(sample[7])
    bank = float(sample[8])
    right = unit(np.cross(direction, up))
    cam_up = np.cross(right, direction)
    basis = np.column_stack((right, cam_up, -direction)) @ roll(np.deg2rad(bank))

    view = np.eye(4, dtype=float)
    view[:3, :3] = basis.T
    view[:3, 3] = -basis.T @ eye

    lens = float(np.tan(np.deg2rad(fov * 0.5)))
    near, far = 0.06, 900.0
    proj = np.array(
        [
            [(16.0 / 9.0) / lens, 0.0, 0.0, 0.0],
            [0.0, 1.0 / lens, 0.0, 0.0],
            [0.0, 0.0, -(far + near) / (far - near), -2.0 * near * far / (far - near)],
            [0.0, 0.0, -1.0, 0.0],
        ],
        dtype=float,
    )
    return eye, basis, lens, proj @ view, focus


def camera_metrics(shot, times):
    """Measure speed, acceleration, jerk, and per-frame rotation spikes."""
    t = np.asarray(times, dtype=float)
    data = shot.spline(t)
    vel = np.linalg.norm(shot.spline(t, 1)[:, :3], axis=1)
    acc = np.linalg.norm(shot.spline(t, 2)[:, :3], axis=1)
    jerk = np.linalg.norm(shot.spline(t, 3)[:, :3], axis=1)
    rots = Rotation.from_matrix(np.stack([project(a)[1] for a in data]))
    steps_deg = np.rad2deg((rots[1:] * rots[:-1].inv()).magnitude()) if len(t) > 1 else np.zeros(1)

    def isolated(x):
        if len(x) <= 2:
            return 0.0
        return float(max(0.0, np.max(x[1:-1] - np.maximum(x[2:], x[:-2]))))

    peak_jerk = float(np.max(jerk)) if len(jerk) else 0.0
    return dict(
        distance=float(np.linalg.norm(np.diff(data[:, :3], axis=0), axis=1).sum()),
        speed=float(np.max(vel)) if len(vel) else 0.0,
        acceleration=float(np.max(acc)) if len(acc) else 0.0,
        jerk=peak_jerk,
        rotation_step_deg=float(np.max(steps_deg)) if len(steps_deg) else 0.0,
        isolated_rotation_deg=isolated(steps_deg),
        isolated_jerk_pct=100.0 * isolated(jerk) / max(1e-8, peak_jerk),
    )
