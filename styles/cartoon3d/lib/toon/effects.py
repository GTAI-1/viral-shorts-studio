"""GPU-instanced particle builder for snow, breath puffs, sparks, powder, and smoke."""

from functools import lru_cache
from math import cos, pi, sin

import numpy as np

from .core import V, ease, lerp


class Air:
    """Packs particle instances as (N, 7) float32: [cx, cy, cz, radius, alpha, kind, seed]."""

    def __init__(self):
        self._batches = []

    def emit(self, centers, radii, alphas, kind, seeds=0.0):
        c = np.atleast_2d(np.asarray(centers, dtype=np.float32))
        n = c.shape[0]
        r = np.broadcast_to(np.asarray(radii, dtype=np.float32), (n,))
        a = np.broadcast_to(np.asarray(alphas, dtype=np.float32), (n,))
        k = np.full((n,), float(kind), dtype=np.float32)
        s = np.broadcast_to(np.asarray(seeds, dtype=np.float32), (n,))
        batch = np.column_stack((c, r, a, k, s)).astype(np.float32)
        self._batches.append(batch)

    def snow(self, eye, t, count=360, span=15.0):
        rng = np.random.default_rng(7711)
        base = rng.uniform(-0.5, 0.5, (count, 3)).astype(np.float32)
        phase = rng.uniform(0.0, 1.0, count).astype(np.float32)
        size = rng.uniform(0.032, 0.072, count).astype(np.float32)
        drift = np.zeros_like(base)
        drift[:, 0] = (base[:, 0] * span + 0.55 * t + 0.35 * np.sin(t * 1.4 + phase * 6.28)) % span - span * 0.5
        drift[:, 1] = (base[:, 1] * span - 1.35 * t) % span - span * 0.5
        drift[:, 2] = (base[:, 2] * span + 0.25 * t + 0.30 * np.cos(t * 1.1 + phase * 6.28)) % span - span * 0.5
        centers = drift + np.asarray(eye, dtype=np.float32)
        self.emit(centers, size, 0.78, kind=0, seeds=phase)

    def breath(self, head, H, t, period=2.2):
        age = (t % period) / period
        if age > 0.65:
            return
        u = age / 0.65
        forward = np.asarray(H, dtype=float) @ V(0.0, 0.0, 1.0)
        mouth = np.asarray(head, dtype=float) + np.asarray(H, dtype=float) @ V(0.0, -0.18, 0.50)
        for i in range(4):
            lag = max(0.0, u - i * 0.11)
            if lag <= 0.0:
                continue
            pos = mouth + forward * (0.14 + lag * 0.95) + V(0.05 * sin(t * 3.0 + i), lag * 0.38, 0.0)
            self.emit(pos, 0.075 + lag * 0.19, (1.0 - lag) * 0.30, kind=3, seeds=float(i) * 0.27)

    def smoke(self, origin, t, r=1.0, count=14):
        o = np.asarray(origin, dtype=float)
        for i in range(count):
            age = ((t * 0.34 + i / count) % 1.0)
            pos = o + V(
                0.55 * age * (1.2 + 0.35 * sin(t * 0.9 + i)),
                age * 4.8 * r,
                0.28 * age * cos(t * 0.7 + i * 1.7),
            )
            alpha = sin(min(1.0, age) * pi) * 0.42
            self.emit(pos, (0.34 + age * 0.95) * r, alpha, kind=3, seeds=float(i) * 0.19)

    def sparks(self, origin, t, age, count=42, spread=1.0):
        if age < 0.0 or age > 3.5:
            return
        rng = np.random.default_rng(4242)
        o = np.asarray(origin, dtype=float)
        ang = rng.uniform(0.0, 2.0 * pi, count)
        spd = rng.uniform(0.8, 3.8, count) * spread
        vy0 = rng.uniform(2.2, 6.2, count) * spread
        seeds = rng.uniform(0.0, 1.0, count)
        local_age = np.maximum(0.0, age - rng.uniform(0.0, 0.35, count))
        active = (local_age > 0.0) & (local_age < 1.8)
        if not np.any(active):
            return
        la = local_age[active]
        pos = np.column_stack(
            (
                o[0] + np.cos(ang[active]) * spd[active] * la,
                o[1] + vy0[active] * la - 2.6 * (la**2),
                o[2] + np.sin(ang[active]) * spd[active] * la,
            )
        )
        # Keep sparks floating gently near origin on sustained glow
        fade = np.clip(1.0 - la / 1.8, 0.0, 1.0)
        self.emit(pos, 0.055 + 0.045 * fade, fade * 0.95, kind=2, seeds=seeds[active])

    def embers(self, origin, t, count=26):
        rng = np.random.default_rng(9001)
        o = np.asarray(origin, dtype=float)
        phases = rng.uniform(0.0, 1.0, count)
        ang = rng.uniform(0.0, 2.0 * pi, count)
        rad = rng.uniform(0.08, 0.45, count)
        ages = (t * 0.65 + phases) % 1.0
        pos = np.column_stack(
            (
                o[0] + np.cos(ang + ages * 2.5) * (rad + ages * 0.55),
                o[1] + ages * 3.1,
                o[2] + np.sin(ang + ages * 2.5) * (rad + ages * 0.55),
            )
        )
        alpha = np.sin(ages * pi) * 0.92
        self.emit(pos, 0.04 + 0.03 * (1.0 - ages), alpha, kind=2, seeds=phases)

    def powder(self, origin, age, size=1.0, count=24):
        if age < 0.0 or age >= 1.0:
            return
        rng = np.random.default_rng(3141)
        o = np.asarray(origin, dtype=float)
        dirs = rng.normal(size=(count, 3))
        dirs[:, 1] = np.abs(dirs[:, 1]) + 0.4
        dirs = dirs / np.maximum(np.linalg.norm(dirs, axis=1, keepdims=True), 1e-5)
        pos = o + dirs * (age * 2.4 * size)
        alpha = (1.0 - age) * 0.62
        self.emit(pos, (0.18 + age * 0.55) * size, alpha, kind=1, seeds=rng.uniform(0.0, 1.0, count))

    def avalanche_wall(self, front_z, slope_fn, t):
        """Emit 3 layered surging backlit cauliflower avalanche systems across 4.52 < t < 7.85."""
        if not (4.52 < t < 7.85):
            return
        rng = np.random.default_rng(9104)
        growth = ease(4.55, 5.30, t)
        size = growth * (1.0 + 1.85 * ease(5.25, 6.80, t))
        fade_tail = 1.0 - ease(6.90, 7.38, t)
        f = float(front_z)

        # 1. 440 surging volumetric cauliflower clouds erupting ABOVE the deformed snow wave crest
        n_core = 440
        a = rng.random(n_core)
        b = rng.random(n_core)
        c = rng.random(n_core)
        d = rng.random(n_core)
        e = rng.random(n_core)
        j = rng.random(n_core)
        seed_i = rng.random(n_core)
        x = (a - 0.5) * (28.0 + size * 5.0)
        spin = f * 0.36 + j * 6.283
        z = f - size * (b * 6.0 - 0.35) + 1.08 * np.sin(0.58 * x) + size * np.sin(spin) * 0.67
        base_lift = 1.6 + 2.4 * np.clip((z - 15.0) / 36.0, 0.0, 1.0)
        y = np.asarray(slope_fn(z), dtype=float) + base_lift * growth + size * (0.65 + c * 5.4 + np.cos(spin) * 0.8 + 1.2 * np.sin(0.65 * x))
        rad = size * (1.15 + 1.85 * d)
        alpha = (0.42 + 0.46 * e) * growth * fade_tail * np.clip((69.0 - z) / 5.0 + 0.36, 0.0, 1.0)
        self.emit(np.column_stack((x, y, z)), rad, alpha, kind=1, seeds=seed_i)

        # 2. 320 low rolling spindrift puffs ahead of front_z hiding slab emergence
        n_spin = 320
        sa = rng.random(n_spin)
        sb = rng.random(n_spin)
        se = rng.random(n_spin)
        sg = rng.random(n_spin)
        sh = rng.random(n_spin)
        r_sp = 1.45 + size * 0.85
        curl = (f * 0.36 + sg * 6.283) * 1.2
        xx = (sa - 0.5) * 34.0
        zz = f + (0.65 + sb * 2.85 + np.cos(curl) * 0.78) * growth
        yy = np.asarray(slope_fn(zz), dtype=float) + (0.95 + sg * 2.25 + 0.78 * np.sin(curl)) * growth
        a_sp = 0.68 * growth * (1.0 - ease(5.70, 6.35, t))
        if a_sp > 0.002:
            self.emit(np.column_stack((xx, yy, zz)), r_sp * (0.42 + 0.58 * se) * growth, a_sp, kind=1, seeds=sh)

        # 3. 900 crisp flying snow flakes bursting out of the surging wave
        n_fl = 900
        fa = rng.random(n_fl)
        fb = rng.random(n_fl)
        fc = rng.random(n_fl)
        fd = rng.random(n_fl)
        fe = rng.random(n_fl)
        fg = rng.random(n_fl)
        fz = f + size * (fb * 2.7 - 1.0)
        fy = np.asarray(slope_fn(fz), dtype=float) + size * (0.02 + fc * 5.85 + np.cos(fz * 0.54 + fg * 35.0) * 0.86)
        a_fl = 0.76 * growth * (1.0 - ease(6.90, 7.45, t))
        if a_fl > 0.002:
            self.emit(np.column_stack(((fa - 0.5) * 35.0, fy, fz)), size * (0.015 + 0.088 * (fd**4)), a_fl, kind=0, seeds=fe)

    def ski_spray(self, course_fn, slope_fn, t):
        """Emit fine glittering snow carving spray & tail mist behind Skier #77."""
        if not (1.75 < t < 5.90):
            return
        rng = np.random.default_rng(268)
        n = 960
        a, b, c, d, e, g, i, j = rng.random((8, n))
        born = 1.78 + a * 3.92
        age = t - born
        keep = (age > 0.0) & (age < 1.15)
        if not np.any(keep):
            return
        born = born[keep]
        age = age[keep]
        b, c, d, e, g, i, j = b[keep], c[keep], d[keep], e[keep], g[keep], i[keep], j[keep]
        pts = course_fn(born)
        x, z, yaw, speed = pts[:, 0], pts[:, 2], pts[:, 3], pts[:, 4]
        thrust = np.exp(-(((born - 3.24) / 0.48) ** 2))
        side = np.where(b < 0.6, -1.0, 1.0)
        push = side * (0.21 + age * (0.37 + 3.1 * c + 2.7 * thrust))
        lift = age * ((1.5 + 5.0 * d) * (1.0 + 0.54 * thrust) - 12.0 * age)
        zz = z - push * np.sin(yaw) + age * (e * 2.0 - 1.6)
        xx = x + push * np.cos(yaw) + age * (g - 0.5)
        fog = i < 0.24
        edge = j < 0.28
        xx = xx + edge * np.sin(yaw) * 1.03
        zz = zz + edge * np.cos(yaw) * 1.03
        lift = np.where(edge, 0.29 * lift, lift)
        yy = np.asarray(slope_fn(zz), dtype=float) + lift
        rad = (0.018 + 0.048 * j) * np.where(fog, 3.6, 1.0) * np.where(edge, 0.69, 1.0)
        alpha = np.clip(lift * 9.0, 0.0, 1.0) * np.minimum(1.0, speed * 0.18) * np.where(fog, 0.34, 0.92)
        m_ok = alpha > 0.004
        if not np.any(m_ok):
            return
        pos = np.column_stack((xx[m_ok], yy[m_ok], zz[m_ok]))
        is_fog = fog[m_ok]
        if np.any(~is_fog):
            self.emit(pos[~is_fog], rad[m_ok][~is_fog], alpha[m_ok][~is_fog], kind=0, seeds=i[m_ok][~is_fog])
        if np.any(is_fog):
            self.emit(pos[is_fog], rad[m_ok][is_fog], alpha[m_ok][is_fog], kind=1, seeds=i[m_ok][is_fog])

    def chimney_aftermath(self, chim_pos, t):
        """Emit gentle settling snow and soft chimney smoke rising over the buried hotel."""
        if t <= 6.90:
            return
        o = np.asarray(chim_pos, dtype=float)
        rng = np.random.default_rng(7411)
        n_fl = 240
        a, b, c, d, e, g = rng.random((6, n_fl))
        pos_fl = np.column_stack(
            (
                o[0] + (a - 0.5) * 26.0,
                o[1] - 3.2 + 10.0 * b - (t - 7.0) * (1.9 + c * 1.8),
                o[2] + (d - 0.5) * 19.0,
            )
        )
        af = ease(6.92, 7.26, t) * (1.0 - ease(7.53, 9.0, t)) * 0.86
        if af > 0.002:
            self.emit(pos_fl, 0.012 + 0.042 * (e**4), af, kind=0, seeds=g)
        u = (t * 0.61 + np.linspace(0.0, 1.0, 40)) % 1.0
        pos_sm = np.column_stack(
            (
                o[0] + u * 0.64 + 0.07 * np.sin(19.0 * u + t * 7.0),
                o[1] + 0.05 + u * 2.9,
                o[2] + 0.12 * np.cos(11.0 * u),
            )
        )
        self.emit(pos_sm, 0.28 + 0.62 * u, (1.0 - u) * 0.64, kind=3, seeds=np.linspace(0.0, 1.0, 40))

    def rain(self, eye, t, count=420, span=18.0, wind_x=9.0):
        """Emit fast wind-slanted typhoon rain particles around camera eye."""
        rng = np.random.default_rng(8821)
        base = rng.uniform(-0.5, 0.5, (count, 3)).astype(np.float32)
        phase = rng.uniform(0.0, 1.0, count).astype(np.float32)
        size = rng.uniform(0.035, 0.085, count).astype(np.float32)
        drift = np.zeros_like(base)
        drift[:, 0] = (base[:, 0] * span + wind_x * t) % span - span * 0.5
        drift[:, 1] = (base[:, 1] * span - 14.5 * t) % span - span * 0.5
        drift[:, 2] = (base[:, 2] * span + 1.8 * t) % span - span * 0.5
        centers = drift + np.asarray(eye, dtype=np.float32)
        self.emit(centers, size, 0.72, kind=0, seeds=phase)

    def pool_splash(self, origin, sway_val, t):
        """Emit backlit volumetric spray plumes erupting over both rooftop infinity pool rims."""
        amp = abs(float(sway_val))
        if amp < 0.16:
            return
        gain = min(1.0, (amp - 0.16) / 0.45)
        o = np.asarray(origin, dtype=float)
        rng = np.random.default_rng(5519)
        for side in (-1.0, 1.0):
            s_gain = gain * (1.0 if (side * sway_val >= 0.0) else 0.72)
            n_plume = 64
            a, b, c, d, s = rng.random((5, n_plume))
            u = (t * 1.45 + s) % 1.0
            px = o[0] + side * (5.0 + u * 7.6 * (0.65 + 0.55 * s_gain))
            py = o[1] + 0.5 + u * (6.8 + 4.8 * b) * s_gain - 3.6 * (u**2)
            pz = o[2] + (a - 0.5) * 14.0
            rad = (0.85 + 1.55 * c) * (0.60 + 0.65 * u) * s_gain
            alpha = np.sin(u * pi) * 0.82 * s_gain
            self.emit(np.column_stack((px, py, pz)), rad, alpha, kind=1, seeds=d)

            n_drop = 120
            da, db, dc, dd, ds = rng.random((5, n_drop))
            du = (t * 1.85 + ds) % 1.0
            dx = o[0] + side * (4.6 + du * 10.2 * (0.7 + 0.55 * s_gain))
            dy = o[1] + 0.7 + du * (7.8 + 5.6 * db) * s_gain - 5.2 * (du**2)
            dz = o[2] + (da - 0.5) * 15.5
            self.emit(np.column_stack((dx, dy, dz)), 0.09 + 0.17 * dc, np.sin(du * pi) * 0.92 * s_gain, kind=0, seeds=dd)

    def pack(self):
        if not self._batches:
            return None
        return np.concatenate(self._batches, axis=0)


@lru_cache(None)
def _slab_chunks():
    """Generate 96 irregular 6-sided beveled planar-capped fractured snow blocks."""
    rng = np.random.default_rng(42)
    pieces = []
    for _ in range(96):
        r = rng.uniform
        a = np.arange(6) * (pi / 3.0) + r(-0.2, 0.2, 6)
        corner = np.stack((np.sin(a), np.zeros(6), np.cos(a)), axis=1) * r(0.78, 1.22, (6, 1))
        ring = np.stack([lerp(corner, np.roll(corner, -d, axis=0), 0.087) for d in (-1, 1)], axis=1).reshape(-1, 3)
        p = ring[None] * np.array([0.0, 0.81, 0.94, 1.0, 0.946, 0.83, 0.0])[:, None, None]
        p[:, :, 1] = np.array([-0.97, -0.97, -0.79, 0.72, 0.93, 1.0, 1.0])[:, None]
        p[2:4] += r(-0.057, 0.057, p[2:4].shape)
        p = np.concatenate((p, p[:, :1]), axis=1)
        pieces.append(p)
    return pieces


def slab(m, center, radii, R, seed=0.0, idx=0):
    """Tumbling irregular fractured snow slab chunk for avalanche debris (mat_id=43)."""
    q = _slab_chunks()[int(idx) % 96] * np.asarray(radii, dtype=float)
    m.add(q @ R.T + np.asarray(center, dtype=float), 43, seed=seed, uv=q)
