"""Lighting mood presets and snapped orthographic shadow projection."""

import numpy as np

from .core import unit, up

# (sun_dir_to_sky, dawn_factor, storm_factor)
LIGHT_PRESETS = {
    "dawn": ((0.76, 0.36, 0.54), 1.0, 0.0),
    "noon": ((0.52, 0.74, 0.42), 0.0, 0.0),
    "dusk": ((-0.74, 0.28, 0.61), 0.85, 0.15),
    "alpine": ((0.82, 0.44, 0.36), 0.32, 0.0),
    "bay_sun": ((0.78, 0.50, 0.36), 0.22, 0.0),
    "vivid_day": ((0.72, 0.46, 0.48), 0.16, 0.0),
    "golden_bay": ((0.76, 0.34, 0.44), 0.72, 0.0),
    "manhattan_day": ((0.68, 0.58, 0.45), 0.10, 0.0),
    "manhattan_night": ((-0.42, 0.56, 0.71), 0.0, 0.82),
    "paper_day": ((0.46, 0.70, -0.55), 0.12, 0.0),
    "vault": ((0.55, 0.62, -0.56), 0.18, 0.12),
    "typhoon": ((-0.54, 0.40, 0.74), 0.0, 0.88),
    "night": ((-0.38, 0.62, 0.68), 0.0, 0.85),
    "storm": ((-0.45, 0.52, 0.72), 0.0, 0.92),
}


def sunlight(center, half_extent, light_dir, snap=None):
    """Build orthographic shadow view-projection matrix aligned to light_dir."""
    c = np.asarray(center, dtype=float)
    l = unit(light_dir)
    ref = up if abs(float(np.dot(l, up))) < 0.95 else np.array([1.0, 0.0, 0.0])
    right = unit(np.cross(ref, l))
    cam_up = np.cross(l, right)
    basis = np.column_stack((right, cam_up, l))

    target = c.copy()
    if snap:
        texel_world = (2.0 * half_extent) / float(snap)
        local_c = basis.T @ target
        local_c[0] = np.round(local_c[0] / texel_world) * texel_world
        local_c[1] = np.round(local_c[1] / texel_world) * texel_world
        target = basis @ local_c

    eye = target + l * (half_extent * 3.0)
    view = np.eye(4, dtype=float)
    view[:3, :3] = basis.T
    view[:3, 3] = -basis.T @ eye

    s = float(half_extent)
    near, far = 0.2, s * 7.0
    proj = np.array(
        [
            [1.0 / s, 0.0, 0.0, 0.0],
            [0.0, 1.0 / s, 0.0, 0.0],
            [0.0, 0.0, -2.0 / (far - near), -(far + near) / (far - near)],
            [0.0, 0.0, 0.0, 1.0],
        ],
        dtype=float,
    )
    return proj @ view
