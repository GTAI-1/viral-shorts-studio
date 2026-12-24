"""Vector math, Gaussian camera splines, and procedural Mesh builder."""

import json
import struct
from functools import lru_cache
from math import cos, pi, sin
from pathlib import Path

import numpy as np
from scipy.interpolate import CubicSpline, PchipInterpolator
from scipy.ndimage import gaussian_filter1d


def V(*args):
    return np.array(args, dtype=float)


up = V(0.0, 1.0, 0.0)
eye3 = np.eye(3, dtype=float)


def rot(a):
    s, c = sin(a), cos(a)
    return np.array([[c, 0.0, s], [0.0, 1.0, 0.0], [-s, 0.0, c]], dtype=float)


def tilt(a):
    s, c = sin(a), cos(a)
    return np.array([[1.0, 0.0, 0.0], [0.0, c, -s], [0.0, s, c]], dtype=float)


def roll(a):
    s, c = sin(a), cos(a)
    return np.array([[c, -s, 0.0], [s, c, 0.0], [0.0, 0.0, 1.0]], dtype=float)


def unit(a):
    a = np.asarray(a, dtype=float)
    return a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-10)


def sat(x):
    return min(1.0, max(0.0, float(x)))


def ease(a, b, x):
    t = sat((x - a) / max(1e-8, b - a))
    return t * t * (3.0 - 2.0 * t)


def lerp(a, b, t):
    return a + (b - a) * t


def align(y):
    """Return orthonormal 3x3 basis whose column 1 (+Y) aligns with vector y."""
    y_u = unit(y)
    ref = np.array([0.0, 0.0, 1.0]) if abs(y_u[2]) < 0.97 else np.array([1.0, 0.0, 0.0])
    x_u = unit(np.cross(y_u, ref))
    z_u = np.cross(x_u, y_u)
    return np.column_stack((x_u, y_u, z_u))


@lru_cache(None)
def triangles(rows, cols):
    v = np.arange(rows * cols, dtype=np.int32).reshape(rows, cols)[:-1, :-1].ravel()
    return (v[:, None] + np.array([0, 1, cols, cols, 1, cols + 1], dtype=np.int32)).flatten()


def lathe(rad, y, n, angle=2.0 * pi):
    a = np.linspace(0.0, angle, n)
    r = np.asarray(rad, dtype=float)[:, None]
    yy = np.broadcast_to(np.asarray(y, dtype=float)[:, None], (len(r), n))
    return np.stack((r * np.sin(a), yy, r * np.cos(a)), axis=2)


@lru_cache(None)
def roundmesh(n, m):
    a = np.linspace(-pi / 2.0, pi / 2.0, m)
    return lathe(np.cos(a), np.sin(a), n)


def normals(p, closed=True):
    h = np.empty_like(p)
    h[:, 1:-1] = p[:, 2:] - p[:, :-2]
    h[:, 0] = p[:, 1] - p[:, -2 if closed else 0]
    h[:, -1] = h[:, 0] if closed else p[:, -1] - p[:, -2]
    d = np.empty_like(p)
    d[1:-1] = p[2:] - p[:-2]
    d[0] = p[1] - p[0]
    d[-1] = p[-1] - p[-2]
    return unit(np.cross(h, d))


def smooth_profile(rad, y, rings=36):
    """PCHIP-upsample a sparse lathe profile (rad, y) into a silky curved profile."""
    r_arr = np.asarray(rad, dtype=float)
    y_arr = np.asarray(y, dtype=float)
    if len(y_arr) < 4:
        return r_arr, y_arr
    s = np.linspace(0.0, 1.0, len(y_arr))
    ss = np.linspace(0.0, 1.0, rings)
    r_out = np.maximum(0.001, PchipInterpolator(s, r_arr)(ss))
    y_out = PchipInterpolator(s, y_arr)(ss)
    return r_out, y_out


def smooth(table, sd):
    """Gaussian-smoothed C2 spline over rows [t, v1, v2, ...]."""
    arr = np.asarray(table, dtype=float)
    dt = 0.002
    t = np.arange(arr[0, 0] - 1.0, arr[-1, 0] + 1.2, dt)
    t_clamped = np.clip(t, arr[0, 0], arr[-1, 0])
    y = PchipInterpolator(arr[:, 0], arr[:, 1:], axis=0)(t_clamped)
    y_smooth = gaussian_filter1d(y, sigma=max(1e-4, sd) / dt, axis=0)
    return CubicSpline(t, y_smooth)


_OUTLINE_MATS = {4, 5, 6, 7, 12, 15}

_CUBE_QUAD = np.array([[-1, -1, 1], [1, -1, 1], [-1, 1, 1], [1, 1, 1]], dtype=float) / 2.0
_CUBE_FACES = [rot(i * pi / 2.0) for i in range(4)] + [tilt(pi / 2.0), tilt(-pi / 2.0)]
_CUBE_VERTS = np.vstack([_CUBE_QUAD @ M.T for M in _CUBE_FACES])
_CUBE_NORMS = np.repeat(np.array([M[:, 2] for M in _CUBE_FACES], dtype=float), 4, axis=0)
_CUBE_IDX = np.concatenate([triangles(2, 2) + i * 4 for i in range(6)])


class Mesh:
    """Interleaved vertex buffer builder: pos(3), nrm(3), uv3(3), mat_id(1), seed(1)."""

    def __init__(self):
        self.v = []
        self.i = []
        self.count = 0
        self.soles = []
        self.contacts = []
        self.limbs = []
        self.lights = []
        self.materials = []
        self.uniforms = {}
        self.air = None
        self.eye = V(0.0, 2.0, 8.0)
        self.shot = ""

    def add(self, p, mat_id, seed=0.0, n=None, uv=None, closed=True):
        p = np.asarray(p, dtype=float)
        if n is None:
            n = normals(p, closed=closed)
        else:
            n = np.asarray(n, dtype=float)
        ar = np.empty((*p.shape[:2], 11), dtype=np.float32)
        ar[:, :, :3] = p
        ar[:, :, 3:6] = n
        ar[:, :, 6:9] = p if uv is None else uv
        ar[:, :, 9] = float(mat_id)
        ar[:, :, 10] = float(seed)
        self.v.append(ar.reshape(-1, 11))
        self.i.append(triangles(*p.shape[:2]) + self.count)
        self.count += p.shape[0] * p.shape[1]

        if int(mat_id) in _OUTLINE_MATS:
            if int(mat_id) == 4:
                width = 0.036 - 0.015 * n[:, :, 1:2] + 0.010 * n[:, :, 0:1]
            elif int(mat_id) in (6, 7):
                width = 0.023
            else:
                width = 0.030
            shell = p + width * n
            self.add(shell, 3, seed=0.0, n=n, closed=closed)

    def pack(self):
        if not self.count:
            return None
        return np.concatenate(self.v, axis=0), np.concatenate(self.i, axis=0)

    def ball(self, pos, size, mat_id, seed=0.0, R=eye3, n=28, m=18):
        pos = np.asarray(pos, dtype=float)
        sz = np.asarray(size, dtype=float)
        q = roundmesh(n, m)
        self.add((q * sz) @ R.T + pos, mat_id, seed=seed, n=unit(q / sz) @ R.T, uv=q)

    def rod(self, a, b, r, mat_id, seed=0.0, n=18):
        a = np.asarray(a, dtype=float)
        b = np.asarray(b, dtype=float)
        direction = b - a
        length = float(np.linalg.norm(direction))
        if length < 1e-6:
            return
        p = lathe([r, r], [0.0, length], n)
        self.add(p @ align(direction).T + a, mat_id, seed=seed)

    def limb(self, a, joint, b, side, r=0.032, mat_id=8):
        """Smooth 25-segment x 20-col quadratic Bezier curved tube limb with safe tangent frame."""
        a = np.asarray(a, dtype=float)
        joint = np.asarray(joint, dtype=float)
        b = np.asarray(b, dtype=float)
        t = np.linspace(0.0, 1.0, 25)[:, None]
        bend = joint - (a + b) * 0.5
        path = a + t * (b - a) + 4.0 * t * (1.0 - t) * bend
        axis = unit((b - a) + 4.0 * (1.0 - 2.0 * t) * bend)
        ref = np.where(np.abs(axis[:, 2:3]) < 0.92, np.array([[0.0, 0.0, 1.0]]), np.array([[1.0, 0.0, 0.0]]))
        x = unit(np.cross(axis, ref))
        z = np.cross(x, axis)
        ang = np.linspace(0.0, 2.0 * pi, 20)[None, :, None]
        n = x[:, None, :] * np.sin(ang) + z[:, None, :] * np.cos(ang)
        self.add(path[:, None, :] + r * n, mat_id, seed=float(side), n=n)

    def box(self, pos, size, mat_id, seed=0.0, R=eye3):
        pos = np.asarray(pos, dtype=float)
        sz = np.asarray(size, dtype=float)
        q = _CUBE_VERTS * sz
        n = _CUBE_NORMS @ R.T
        a = np.empty((24, 11), dtype=np.float32)
        a[:, :3] = q @ R.T + pos
        a[:, 3:6] = n
        mid = int(mat_id)
        if mid == 61:
            unit_uv = np.tile(np.array([[0.0, 0.0, 1.0], [1.0, 0.0, 1.0], [0.0, 1.0, 1.0], [1.0, 1.0, 1.0]], dtype=np.float32), (6, 1))
            a[:, 6:9] = unit_uv
        elif mid == 60:
            uvs = np.empty((24, 3), dtype=np.float32)
            base_q = np.array([[0.0, 0.0], [1.0, 0.0], [0.0, 1.0], [1.0, 1.0]], dtype=np.float32)
            for fi, M in enumerate(_CUBE_FACES):
                fw = float(np.abs(M[:, 0]) @ sz)
                fh = float(np.abs(M[:, 1]) @ sz)
                uvs[fi * 4 : fi * 4 + 4, 0] = base_q[:, 0] * fw * 0.38
                uvs[fi * 4 : fi * 4 + 4, 1] = base_q[:, 1] * fh * 0.38
                uvs[fi * 4 : fi * 4 + 4, 2] = 1.0
            a[:, 6:9] = uvs
        else:
            a[:, 6:9] = _CUBE_VERTS if mid in (37, 50, 51) else q
        a[:, 9] = float(mat_id)
        a[:, 10] = float(seed)
        self.v.append(a)
        self.i.append(_CUBE_IDX + self.count)
        self.count += 24

    def trimesh(self, verts, norms, uvs, indices, mat_id, seed=0.0):
        """Append an arbitrary indexed triangle mesh (pos, nrm, uv3, indices)."""
        v = np.asarray(verts, dtype=np.float32)
        n = np.asarray(norms, dtype=np.float32)
        u = np.asarray(uvs, dtype=np.float32)
        if u.shape[1] == 2:
            u = np.column_stack((u, np.ones((len(u), 1), dtype=np.float32)))
        ar = np.empty((len(v), 11), dtype=np.float32)
        ar[:, :3] = v
        ar[:, 3:6] = n
        ar[:, 6:9] = u
        ar[:, 9] = float(mat_id)
        ar[:, 10] = float(seed)
        self.v.append(ar)
        self.i.append(np.asarray(indices, dtype=np.int32).ravel() + self.count)
        self.count += len(v)

    def load_obj(self, path, pos=(0.0, 0.0, 0.0), scale=1.0, R=eye3, mat_id=60, seed=0.0):
        """Pure-Python Wavefront .obj loader with positions, normals, and UVs."""
        p_obj = Path(path)
        vs, vts, vns = [], [], []
        out_v, out_n, out_u, idx = [], [], [], []
        cache = {}
        for line in p_obj.read_text(encoding="utf-8", errors="ignore").splitlines():
            parts = line.split()
            if not parts:
                continue
            tag = parts[0]
            if tag == "v" and len(parts) >= 4:
                vs.append((float(parts[1]), float(parts[2]), float(parts[3])))
            elif tag == "vt" and len(parts) >= 3:
                vts.append((float(parts[1]), float(parts[2])))
            elif tag == "vn" and len(parts) >= 4:
                vns.append((float(parts[1]), float(parts[2]), float(parts[3])))
            elif tag == "f" and len(parts) >= 4:
                f_ids = []
                for tok in parts[1:]:
                    if tok not in cache:
                        sp = tok.split("/")
                        iv = int(sp[0]) - 1
                        it = int(sp[1]) - 1 if len(sp) > 1 and sp[1] else -1
                        inn = int(sp[2]) - 1 if len(sp) > 2 and sp[2] else -1
                        cache[tok] = len(out_v)
                        out_v.append(vs[iv])
                        out_u.append(vts[it] if 0 <= it < len(vts) else (0.0, 0.0))
                        out_n.append(vns[inn] if 0 <= inn < len(vns) else (0.0, 1.0, 0.0))
                    f_ids.append(cache[tok])
                for k in range(1, len(f_ids) - 1):
                    idx.extend((f_ids[0], f_ids[k], f_ids[k + 1]))
        if not idx:
            return
        va = (np.asarray(out_v, dtype=float) * float(scale)) @ np.asarray(R, dtype=float).T + np.asarray(pos, dtype=float)
        na = unit(np.asarray(out_n, dtype=float) @ np.asarray(R, dtype=float).T)
        self.trimesh(va, na, out_u, idx, mat_id=mat_id, seed=seed)

    def load_glb(self, path, pos=(0.0, 0.0, 0.0), scale=1.0, R=eye3, mat_id=60, seed=0.0):
        """Pure-Python minimal glTF 2.0 binary (.glb) loader (positions, normals, UVs, indices)."""
        raw = Path(path).read_bytes()
        magic, _ver, _length = struct.unpack_from("<4sII", raw, 0)
        if magic != b"glTF":
            raise ValueError(f"Not a valid GLB file: {path}")
        off = 12
        jdata = None
        bdata = b""
        while off < len(raw):
            clen, ctype = struct.unpack_from("<II", raw, off)
            off += 8
            chunk = raw[off : off + clen]
            off += clen
            if ctype == 0x4E4F534A:
                jdata = json.loads(chunk.decode("utf-8"))
            elif ctype == 0x004E4942:
                bdata = chunk
        if not jdata:
            return

        dtypes = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
        comps = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}

        def read_acc(ai):
            acc = jdata["accessors"][ai]
            bv = jdata["bufferViews"][acc["bufferView"]]
            start = bv.get("byteOffset", 0) + acc.get("byteOffset", 0)
            nc = comps[acc["type"]]
            dt = dtypes[acc["componentType"]]
            cnt = acc["count"]
            arr = np.frombuffer(bdata, dtype=dt, count=cnt * nc, offset=start).reshape(cnt, nc)
            return arr.copy()

        R_a = np.asarray(R, dtype=float)
        p_a = np.asarray(pos, dtype=float)
        for mesh in jdata.get("meshes", []):
            for prim in mesh.get("primitives", []):
                attrs = prim.get("attributes", {})
                if "POSITION" not in attrs:
                    continue
                vp = read_acc(attrs["POSITION"]).astype(float) * float(scale)
                vp = vp @ R_a.T + p_a
                if "NORMAL" in attrs:
                    vn = unit(read_acc(attrs["NORMAL"]).astype(float) @ R_a.T)
                else:
                    vn = np.tile(np.array([[0.0, 1.0, 0.0]]), (len(vp), 1))
                vu = read_acc(attrs["TEXCOORD_0"]).astype(np.float32) if "TEXCOORD_0" in attrs else np.zeros((len(vp), 2), dtype=np.float32)
                idx = read_acc(prim["indices"]).ravel().astype(np.int32) if "indices" in prim else np.arange(len(vp), dtype=np.int32)
                self.trimesh(vp, vn, vu, idx, mat_id=mat_id, seed=seed)

    def shape(self, pos, rad, y, mat_id, seed=0.0, R=eye3, n=55, depth=1.0):
        pos = np.asarray(pos, dtype=float)
        q = lathe(rad, y, n)
        q[:, :, 2] *= depth
        self.add(q @ R.T + pos, mat_id, seed=seed, uv=q)
