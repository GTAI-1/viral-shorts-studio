"""Numbers that catch what looks cheap: feet that slide on the ground and a camera that jerks. No pictures needed, so it is quick."""
import numpy as np

from .camera import camera_metrics, project


def _pixels(points, vp):
    clip = np.asarray(points, dtype=np.float64) @ vp[:, :3].T + vp[:, 3]
    return (clip[:, :2] / np.maximum(1e-4, clip[:, 3:])) * np.array([540.0, 960.0])


def audit(scene, first, last):
    """first, last = frame numbers. Returns (problems, good news)."""
    notes, good, held, worst = [], [], 0, (0.0, "", 0.0)
    for shot in scene.shots:
        frames = [f for f in scene.frames(shot.name) if first <= f < last]
        if len(frames) < 4:
            continue
        m = camera_metrics(shot, np.array(frames) / scene.fps)
        if m["isolated_jerk_pct"] >= 5 or m["isolated_rotation_deg"] >= .1:
            notes.append(f'camera in "{shot.name}" has a sudden jerk ({m["isolated_jerk_pct"]:.1f} %, {m["isolated_rotation_deg"]:.2f} degrees)')
        planted = {}
        for f in frames:
            t = f / scene.fps
            eye, basis, _, vp, _ = project(shot.spline(t))
            for actor, side, plant, heel, toe in scene.geometry(t, eye, shot).contacts:
                key, now = (actor, side, plant), np.array([heel, toe], dtype=np.float64)
                if key not in planted or f > planted[key][0] + 1:
                    planted[key] = (f, now)
                old, ref = planted[key]
                planted[key] = (f, ref)
                if np.any((ref - eye) @ (-basis[:, 2]) < .06) or np.all(np.any(np.abs(_pixels(ref, vp)) > (600, 1060), axis=1)):
                    continue
                held += old == f - 1
                slip = float(np.linalg.norm(_pixels(now, vp) - _pixels(ref, vp), axis=1).max())
                if slip > worst[0]:
                    worst = (slip, actor, t)
    if worst[0] >= 2:
        notes.append(f"{worst[1]}'s planted foot slides {worst[0]:.1f} pixels at {worst[2]:.2f}s")
    else:
        good.append(f"feet stay planted ({held} checks, {worst[0]:.2f} pixels at most)")
    return notes, good
