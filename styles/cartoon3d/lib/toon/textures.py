"""Painterly 4x4 PBR material atlas (albedo + height/roughness/AO/metallic) and vintage decal atlas."""

from pathlib import Path

import moderngl as gl
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from scipy.ndimage import gaussian_filter

TILE = 512
GRID = 4
ATLAS_SIZE = TILE * GRID  # 2048x2048

# Signs and labels use a font that is already on the computer when there is one, and the bundled one everywhere else.
_MAC, _WIN = "/System/Library/Fonts/Supplemental/", "C:/Windows/Fonts/"
_FONTS = {
    "slab": (_MAC + "Rockwell.ttc", _WIN + "ROCKB.TTF"),
    "serif": (_MAC + "Georgia Bold.ttf", _WIN + "georgiab.ttf"),
    "condensed": (_MAC + "DIN Condensed Bold.ttf", _WIN + "impact.ttf"),
    "copper": (_MAC + "Copperplate.ttc", _WIN + "COPRGTB.TTF"),
    "typewriter": (_MAC + "AmericanTypewriter.ttc", _WIN + "courbd.ttf"),
    "rounded": (_MAC + "Arial Rounded Bold.ttf", _WIN + "ARLRDBD.TTF"),
}
_BUNDLED = Path(__file__).resolve().parents[4] / "assets" / "fonts" / "Montserrat-Black.otf"


def font_file(kind):
    return next((f for f in _FONTS.get(kind, ()) if Path(f).exists()), str(_BUNDLED))


def _load_font(kind, size):
    return ImageFont.truetype(font_file(kind), size)


def _fbm(rng, h=TILE, w=TILE, sigmas=(26.0, 9.0, 3.0, 1.1), weights=(0.45, 0.28, 0.17, 0.10)):
    out = np.zeros((h, w), dtype=np.float32)
    for s, wt in zip(sigmas, weights):
        n = rng.random((h, w), dtype=np.float32)
        f = gaussian_filter(n, sigma=s, mode="wrap")
        f = (f - f.min()) / max(1e-5, f.max() - f.min())
        out += f * wt
    return np.clip(out, 0.0, 1.0)


def _streak(rng, axis=0, sigma_along=36.0, sigma_across=1.6):
    n = rng.random((TILE, TILE), dtype=np.float32)
    sig = (sigma_along, sigma_across) if axis == 0 else (sigma_across, sigma_along)
    f = gaussian_filter(n, sigma=sig, mode="wrap")
    return (f - f.min()) / max(1e-5, f.max() - f.min())


def _rivet_dots(mask_h, mask_ao, edge=22, step=64, r=5.5):
    yy, xx = np.mgrid[0:TILE, 0:TILE].astype(np.float32)
    for c in range(step // 2, TILE, step):
        for px, py in ((c, edge), (c, TILE - edge), (edge, c), (TILE - edge, c)):
            d = np.hypot(xx - px, yy - py)
            dome = np.clip(1.0 - (d / r) ** 2, 0.0, 1.0)
            ring = np.exp(-((d - r * 1.15) / 2.4) ** 2)
            mask_h = np.maximum(mask_h, 0.50 + 0.48 * dome)
            mask_ao = np.minimum(mask_ao, 1.0 - 0.44 * ring)
    return mask_h, mask_ao


def _panel_seams(alb, h, ao, border=8, grime=0.22):
    yy, xx = np.mgrid[0:TILE, 0:TILE].astype(np.float32)
    dx = np.minimum(xx, TILE - 1 - xx)
    dy = np.minimum(yy, TILE - 1 - yy)
    edge_d = np.minimum(dx, dy)
    seam = 1.0 - np.clip(edge_d / border, 0.0, 1.0)
    corner_grime = np.exp(-edge_d / 38.0) * grime
    h = np.clip(h - 0.42 * seam, 0.0, 1.0)
    ao = np.clip(ao * (1.0 - 0.55 * seam - corner_grime), 0.35, 1.0)
    alb = np.clip(alb * (1.0 - 0.30 * seam - 0.45 * corner_grime)[..., None], 0.0, 1.0)
    return alb, h, ao


def _make_tile(tid, rng):
    yy, xx = np.mgrid[0:TILE, 0:TILE].astype(np.float32)
    u = xx / float(TILE)
    v = yy / float(TILE)
    n1 = _fbm(rng)
    n2 = _fbm(rng, sigmas=(14.0, 4.5, 1.4), weights=(0.5, 0.3, 0.2))
    vs = _streak(rng, axis=0, sigma_along=44.0, sigma_across=2.2)
    hs = _streak(rng, axis=1, sigma_along=44.0, sigma_across=1.8)

    ao = np.full((TILE, TILE), 0.96, dtype=np.float32)
    rough = np.full((TILE, TILE), 0.50, dtype=np.float32)
    met = np.full((TILE, TILE), 0.0, dtype=np.float32)
    h = 0.5 + 0.16 * (n1 - 0.5)

    if tid == 0:
        # Weathered crimson locomotive steel with rivet seams & oil streaks
        base = np.array([0.58, 0.105, 0.115], dtype=np.float32)
        wear = 0.08 * (vs - 0.5) + 0.10 * (n1 - 0.5)
        alb = base * (1.0 + wear)[..., None]
        alb = alb * (1.0 - 0.18 * (n2 > 0.72))[..., None]
        h, ao = _rivet_dots(h, ao, edge=22, step=64, r=5.8)
        alb, h, ao = _panel_seams(alb, h, ao, border=8, grime=0.28)
        rough = np.clip(0.36 + 0.22 * vs + 0.14 * (n2 - 0.5), 0.20, 0.72)
        met = np.full_like(rough, 0.55)
    elif tid == 1:
        # Weathered deep forest-green locomotive steel
        base = np.array([0.085, 0.275, 0.155], dtype=np.float32)
        alb = base * (1.0 + 0.10 * (vs - 0.5) + 0.12 * (n1 - 0.5))[..., None]
        h, ao = _rivet_dots(h, ao, edge=22, step=64, r=5.8)
        alb, h, ao = _panel_seams(alb, h, ao, border=8, grime=0.28)
        rough = np.clip(0.38 + 0.20 * vs + 0.12 * (n2 - 0.5), 0.22, 0.74)
        met = np.full_like(rough, 0.50)
    elif tid == 2:
        # Aged warm timber planks with wood grain fibers & plank seams
        grain = 0.5 + 0.5 * np.sin((v * 42.0 + n1 * 4.2 + hs * 2.4) * np.pi)
        plank = (yy // 64).astype(np.int32)
        tone = 0.84 + 0.28 * (((plank * 73 + 19) % 11) / 10.0)
        seam = np.exp(-np.minimum(yy % 64, 64 - (yy % 64)) / 2.2)
        base = np.array([0.46, 0.26, 0.135], dtype=np.float32)
        alb = base * (tone * (0.76 + 0.34 * grain) * (0.86 + 0.24 * n2))[..., None]
        alb *= (1.0 - 0.52 * seam)[..., None]
        h = np.clip(0.55 + 0.16 * grain - 0.45 * seam + 0.10 * (n2 - 0.5), 0.0, 1.0)
        ao = np.clip(0.95 - 0.55 * seam - 0.12 * (1.0 - grain), 0.36, 1.0)
        rough = np.clip(0.76 + 0.16 * (1.0 - grain) + 0.08 * (n1 - 0.5), 0.58, 0.94)
        met = np.zeros_like(rough)
    elif tid == 3:
        # Dark weathered cast iron / bogie steel
        base = np.array([0.145, 0.155, 0.185], dtype=np.float32)
        alb = base * (0.82 + 0.36 * n2)[..., None]
        alb += np.array([0.06, 0.04, 0.02], dtype=np.float32) * (n1 > 0.70)[..., None] * 0.45
        h = np.clip(0.45 + 0.32 * (n2 - 0.5), 0.0, 1.0)
        ao = np.clip(0.86 + 0.18 * (n1 - 0.5), 0.42, 1.0)
        rough = np.clip(0.40 + 0.24 * n2, 0.24, 0.78)
        met = np.full_like(rough, 0.85)
    elif tid == 4:
        # Hand-painted red-ochre station brick masonry
        bw, bh = 128.0, 64.0
        row = np.floor(yy / bh)
        ox = (xx + (row % 2.0) * (bw * 0.5)) % TILE
        oy = yy % bh
        lx = np.minimum(ox % bw, bw - (ox % bw))
        ly = np.minimum(oy, bh - oy)
        mortar = np.clip(1.0 - np.minimum(lx, ly) / 5.5, 0.0, 1.0)
        cid = (np.floor((xx + (row % 2.0) * 64.0) / bw) * 31 + row * 17).astype(np.int32)
        cvar = (((cid * 1103515245 + 12345) >> 16) & 255) / 255.0
        b1 = np.array([0.52, 0.175, 0.125], dtype=np.float32)
        b2 = np.array([0.66, 0.295, 0.175], dtype=np.float32)
        alb = b1 * (1.0 - cvar)[..., None] + b2 * cvar[..., None]
        alb *= (0.85 + 0.28 * n2)[..., None]
        mortar_col = np.array([0.66, 0.61, 0.54], dtype=np.float32) * (0.80 + 0.25 * n1)[..., None]
        alb = alb * (1.0 - mortar)[..., None] + mortar_col * mortar[..., None]
        h = np.clip(0.70 - 0.52 * mortar + 0.18 * (n2 - 0.5), 0.0, 1.0)
        ao = np.clip(0.95 - 0.52 * mortar, 0.35, 1.0)
        rough = np.clip(0.84 + 0.12 * (n1 - 0.5), 0.68, 0.96)
    elif tid == 5:
        # Brushed aged brass / bronze
        base = np.array([0.78, 0.56, 0.21], dtype=np.float32)
        patina = np.clip((n1 - 0.62) * 2.2, 0.0, 1.0)
        alb = base * (0.86 + 0.28 * hs)[..., None] * (1.0 - 0.32 * patina)[..., None]
        h = np.clip(0.50 + 0.14 * (hs - 0.5), 0.0, 1.0)
        ao = np.clip(0.96 - 0.24 * patina, 0.55, 1.0)
        rough = np.clip(0.24 + 0.20 * patina + 0.10 * hs, 0.14, 0.56)
        met = np.full_like(rough, 0.90)
    elif tid == 6:
        # Dark steel ventilation louvers (strong horizontal angled slats)
        slat_f = (yy % 32.0) / 32.0
        slat_lit = np.clip(1.0 - np.abs(slat_f - 0.35) * 2.2, 0.0, 1.0)
        gap = (slat_f > 0.62).astype(np.float32)
        base = np.array([0.12, 0.135, 0.155], dtype=np.float32)
        alb = base * (0.45 + 0.95 * slat_lit * (1.0 - 0.72 * gap))[..., None]
        alb *= (0.90 + 0.16 * n2)[..., None]
        h = np.clip(0.18 + 0.78 * (1.0 - slat_f) * (1.0 - gap), 0.0, 1.0)
        ao = np.clip(0.94 - 0.62 * gap, 0.32, 1.0)
        rough = np.clip(0.42 + 0.18 * n2, 0.28, 0.68)
        met = np.full_like(rough, 0.65)
    elif tid == 7:
        # Aged painted cream enamel stripe
        base = np.array([0.92, 0.82, 0.58], dtype=np.float32)
        alb = base * (0.90 + 0.16 * n1 - 0.08 * vs)[..., None]
        alb, h, ao = _panel_seams(alb, h, ao, border=5, grime=0.14)
        rough = np.clip(0.46 + 0.18 * vs, 0.30, 0.72)
        met = np.full_like(rough, 0.15)
    elif tid == 8:
        # Frosted sunset-reflective cab glass with warm horizon glow & frost rim crystals
        top = np.array([0.16, 0.24, 0.44], dtype=np.float32)
        mid = np.array([0.92, 0.56, 0.26], dtype=np.float32)
        bot = np.array([0.18, 0.16, 0.24], dtype=np.float32)
        t_m = np.clip(1.0 - np.abs(v - 0.56) * 2.4, 0.0, 1.0)
        alb = top * (1.0 - v)[..., None] + bot * v[..., None]
        alb = alb * (1.0 - t_m * 0.82)[..., None] + mid * (t_m * 0.82)[..., None]
        sil = ((v > 0.58) & (np.sin(u * 14.0 + 0.5) * 0.10 + 0.68 < v)).astype(np.float32)
        alb *= (1.0 - 0.45 * sil)[..., None]
        edge = np.minimum(np.minimum(u, 1.0 - u), np.minimum(v, 1.0 - v))
        frost = np.clip((0.18 + 0.14 * n2 - edge) / 0.14, 0.0, 1.0)
        frost_col = np.array([0.84, 0.90, 0.97], dtype=np.float32)
        alb = alb * (1.0 - 0.72 * frost)[..., None] + frost_col * (0.72 * frost)[..., None]
        h = np.clip(0.5 + 0.25 * frost * n2, 0.0, 1.0)
        rough = np.clip(0.12 + 0.55 * frost, 0.10, 0.72)
        met = np.clip(0.28 * (1.0 - frost), 0.0, 0.30)
    elif tid == 9:
        # Weathered cobblestone / stone platform
        cw, ch = 64.0, 64.0
        row = np.floor(yy / ch)
        ox = (xx + (row % 2.0) * 32.0 + 10.0 * (n1 - 0.5)) % cw
        oy = (yy + 10.0 * (n2 - 0.5)) % ch
        dx = np.abs(ox - cw * 0.5) / (cw * 0.5)
        dy = np.abs(oy - ch * 0.5) / (ch * 0.5)
        stone = np.clip(1.0 - (dx ** 2.6 + dy ** 2.6), 0.0, 1.0)
        joint = 1.0 - np.clip(stone * 3.5, 0.0, 1.0)
        base = np.array([0.40, 0.38, 0.37], dtype=np.float32)
        alb = base * (0.78 + 0.38 * n1)[..., None] * (1.0 - 0.45 * joint)[..., None]
        h = np.clip(0.20 + 0.72 * np.sqrt(stone), 0.0, 1.0)
        ao = np.clip(0.96 - 0.58 * joint, 0.35, 1.0)
        rough = np.clip(0.78 + 0.16 * n2, 0.62, 0.94)
    elif tid == 10:
        # Riveted brushed aerospace aluminum
        base = np.array([0.74, 0.77, 0.81], dtype=np.float32)
        alb = base * (0.88 + 0.22 * hs)[..., None]
        h, ao = _rivet_dots(h, ao, edge=20, step=64, r=4.8)
        alb, h, ao = _panel_seams(alb, h, ao, border=6, grime=0.18)
        rough = np.clip(0.26 + 0.16 * hs, 0.16, 0.52)
        met = np.full_like(rough, 0.88)
    elif tid == 11:
        # Weathered asphalt / tarmac
        base = np.array([0.20, 0.21, 0.23], dtype=np.float32)
        grit = rng.random((TILE, TILE), dtype=np.float32)
        alb = base * (0.74 + 0.44 * grit * 0.5 + 0.35 * n1)[..., None]
        h = np.clip(0.5 + 0.35 * (grit - 0.5), 0.0, 1.0)
        ao = np.clip(0.90 + 0.12 * (n1 - 0.5), 0.55, 1.0)
        rough = np.clip(0.86 + 0.10 * grit, 0.74, 0.96)
    elif tid == 12:
        # Translucent glacial ice / frost veins
        veins = np.exp(-((np.abs(n2 - 0.5)) / 0.045) ** 2)
        base = np.array([0.52, 0.78, 0.94], dtype=np.float32)
        alb = base * (0.85 + 0.22 * n1)[..., None] + np.array([0.42, 0.45, 0.48], dtype=np.float32) * veins[..., None] * 0.72
        h = np.clip(0.55 + 0.28 * veins + 0.15 * (n1 - 0.5), 0.0, 1.0)
        ao = np.clip(0.94 - 0.18 * (1.0 - n1), 0.65, 1.0)
        rough = np.clip(0.12 + 0.14 * veins, 0.08, 0.36)
        met = np.full_like(rough, 0.12)
    elif tid == 13:
        # Aged copper pipe metal with faint patina bands
        base = np.array([0.74, 0.42, 0.24], dtype=np.float32)
        ox = np.clip((n1 - 0.68) * 3.0, 0.0, 1.0)
        ox_col = np.array([0.30, 0.52, 0.44], dtype=np.float32)
        alb = base * (0.86 + 0.24 * hs)[..., None] * (1.0 - 0.55 * ox)[..., None] + ox_col * (0.55 * ox)[..., None]
        rough = np.clip(0.28 + 0.30 * ox, 0.18, 0.68)
        met = np.clip(0.88 - 0.45 * ox, 0.35, 0.90)
    elif tid == 14:
        # Snow-dusted dark slate roof shingles
        row = np.floor(yy / 48.0)
        ox = (xx + (row % 2.0) * 32.0) % 64.0
        oy = (yy % 48.0) / 48.0
        scallop = np.clip(1.0 - oy - 0.18 * np.abs(ox - 32.0) / 32.0, 0.0, 1.0)
        lip = (oy > 0.86).astype(np.float32)
        snow = np.clip((n1 - 0.58) * 2.2 * (1.0 - oy * 0.8), 0.0, 1.0)
        slate = np.array([0.16, 0.19, 0.24], dtype=np.float32) * (0.78 + 0.32 * n2)[..., None]
        alb = slate * (1.0 - 0.45 * lip)[..., None]
        alb = alb * (1.0 - snow * 0.72)[..., None] + np.array([0.92, 0.95, 0.99], dtype=np.float32) * (snow * 0.72)[..., None]
        h = np.clip(0.30 + 0.55 * scallop, 0.0, 1.0)
        ao = np.clip(0.95 - 0.55 * lip, 0.35, 1.0)
        rough = np.clip(0.72 + 0.16 * snow, 0.55, 0.92)
    else:
        # 15: Painted red station clapboard wood siding
        oy = (yy % 42.0) / 42.0
        lip = (oy > 0.84).astype(np.float32)
        base = np.array([0.52, 0.14, 0.13], dtype=np.float32)
        grain = 0.88 + 0.22 * hs
        alb = base * grain[..., None] * (0.90 + 0.18 * n2)[..., None]
        alb *= (1.0 - 0.52 * lip)[..., None]
        h = np.clip(0.25 + 0.65 * (1.0 - oy), 0.0, 1.0)
        ao = np.clip(0.96 - 0.55 * lip, 0.35, 1.0)
        rough = np.clip(0.68 + 0.18 * (n1 - 0.5), 0.50, 0.88)

    alb_u8 = np.clip(alb * 255.0, 0, 255).astype(np.uint8)
    alpha_u8 = np.full((TILE, TILE, 1), 255, dtype=np.uint8)
    alb_rgba = np.concatenate((alb_u8, alpha_u8), axis=2)

    srf = np.stack((np.clip(h, 0.0, 1.0), np.clip(rough, 0.08, 0.96), np.clip(ao, 0.30, 1.0), np.clip(met, 0.0, 0.95)), axis=2)
    srf_u8 = np.clip(srf * 255.0, 0, 255).astype(np.uint8)
    return alb_rgba, srf_u8


def build_pbr_atlases(ctx):
    """Build and upload 2048x2048 4x4 painterly PBR albedo + surface (bump, rough, ao, metal) atlases."""
    rng = np.random.default_rng(52026)
    alb_atlas = np.zeros((ATLAS_SIZE, ATLAS_SIZE, 4), dtype=np.uint8)
    srf_atlas = np.zeros((ATLAS_SIZE, ATLAS_SIZE, 4), dtype=np.uint8)
    for tid in range(16):
        row, col = divmod(tid, GRID)
        y0, x0 = row * TILE, col * TILE
        a, s = _make_tile(tid, rng)
        alb_atlas[y0 : y0 + TILE, x0 : x0 + TILE] = a
        srf_atlas[y0 : y0 + TILE, x0 : x0 + TILE] = s

    def upload(arr):
        tex = ctx.texture((ATLAS_SIZE, ATLAS_SIZE), 4, np.ascontiguousarray(arr).tobytes())
        tex.repeat_x = tex.repeat_y = False
        tex.filter = (gl.LINEAR_MIPMAP_LINEAR, gl.LINEAR)
        try:
            tex.anisotropy = 8.0
        except Exception:
            pass
        tex.build_mipmaps()
        return tex

    return upload(alb_atlas), upload(srf_atlas)


def build_decal_atlas(ctx, decals, tile=TILE):
    """Upload up to 16 full-color RGBA decals into a 4x4 atlas at tile x tile per slot."""
    if not decals:
        dummy = np.zeros((16, 16, 4), dtype=np.uint8)
        t = ctx.texture((16, 16), 4, dummy.tobytes())
        t.repeat_x = t.repeat_y = False
        t.filter = (gl.LINEAR, gl.LINEAR)
        return t

    tile = int(tile)
    atlas_size = tile * GRID
    atlas = np.zeros((atlas_size, atlas_size, 4), dtype=np.uint8)
    for did, item in enumerate(decals[:16]):
        if callable(item):
            im = item(tile)
        elif isinstance(item, (str, Path)):
            im = Image.open(item)
        else:
            im = item
        im = im.convert("RGBA").resize((tile, tile), Image.Resampling.LANCZOS)
        row, col = divmod(did, GRID)
        y0, x0 = row * tile, col * tile
        atlas[y0 : y0 + tile, x0 : x0 + tile] = np.asarray(im, dtype=np.uint8)

    tex = ctx.texture((atlas_size, atlas_size), 4, np.ascontiguousarray(atlas).tobytes())
    tex.repeat_x = tex.repeat_y = False
    tex.filter = (gl.LINEAR_MIPMAP_LINEAR, gl.LINEAR)
    try:
        tex.anisotropy = 8.0
    except Exception:
        pass
    tex.build_mipmaps()
    return tex


# --- Vintage Printed Graphic Generators (512x512 RGBA) ---

def make_dial_decal(vmin=-50, vmax=30, step=10, unit_str="°C", subtitle="NORTH • 1951", red_below=-20, custom_labels=None):
    """Aged cream circular thermometer/pressure dial with crisp serif ticks & warm paper grain."""
    def _gen(size=TILE):
        rng = np.random.default_rng(1951)
        im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        cx = cy = size // 2
        r_outer = int(size * 0.48)
        d.ellipse((cx - r_outer, cy - r_outer, cx + r_outer, cy + r_outer), fill=(238, 224, 190, 255), outline=(44, 32, 22, 255), width=8)
        d.ellipse((cx - r_outer + 14, cy - r_outer + 14, cx + r_outer - 14, cy + r_outer - 14), outline=(128, 98, 62, 160), width=3)

        a0, a1 = -225.0, 45.0  # clockwise sweep from bottom-left to bottom-right
        span = float(vmax - vmin)
        n_minor = int(span / max(1, step)) * 5
        import math
        for i in range(n_minor + 1):
            frac = i / float(max(1, n_minor))
            ang = math.radians(a0 + frac * (a1 - a0))
            is_maj = (i % 5 == 0)
            r0 = r_outer * (0.76 if is_maj else 0.82)
            r1 = r_outer * 0.90
            x0, y0 = cx + math.cos(ang) * r0, cy + math.sin(ang) * r0
            x1, y1 = cx + math.cos(ang) * r1, cy + math.sin(ang) * r1
            val = vmin + frac * span
            col = (164, 32, 26, 255) if (red_below is not None and val <= red_below) else (32, 24, 18, 255)
            d.line((x0, y0, x1, y1), fill=col, width=5 if is_maj else 2)

        f_num = _load_font("serif", int(size * 0.082))
        f_unit = _load_font("serif", int(size * 0.070))
        f_sub = _load_font("copper", int(size * 0.040))
        labels = custom_labels if custom_labels is not None else list(range(vmin, vmax + 1, step))
        for val in labels:
            frac = (val - vmin) / span if isinstance(val, (int, float)) else 0.0
            ang = math.radians(a0 + frac * (a1 - a0))
            rn = r_outer * 0.62
            tx, ty = cx + math.cos(ang) * rn, cy + math.sin(ang) * rn
            d.text((tx, ty), str(val), font=f_num, fill=(32, 24, 18, 255), anchor="mm")

        d.text((cx, cy + int(size * 0.14)), unit_str, font=f_unit, fill=(36, 28, 20, 255), anchor="mm")
        d.text((cx, cy + int(size * 0.27)), subtitle, font=f_sub, fill=(84, 62, 42, 230), anchor="mm")

        # Subtle vintage speckles & radial grime
        arr = np.asarray(im, dtype=np.float32)
        yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
        rr = np.hypot(xx - cx, yy - cy) / float(r_outer)
        vig = np.clip(1.0 - 0.18 * (rr ** 2.4), 0.72, 1.0)
        speck = 1.0 - 0.06 * (rng.random((size, size)) > 0.94)
        arr[..., :3] *= (vig * speck)[..., None]
        return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA")
    return _gen


def make_poster_decal(eyebrow="NORTH RIDGE • DISPATCH", line1="CHRISTMAS", line2="EXPRESS", footer1="FIRST ENGINE", footer2="AT DAWN"):
    """Creased vintage parchment dispatch poster with train silhouette & decorative border."""
    def _gen(size=TILE):
        rng = np.random.default_rng(1952)
        im = Image.new("RGBA", (size, size), (236, 206, 146, 255))
        d = ImageDraw.Draw(im)
        m = 18
        d.rectangle((m, m, size - m, size - m), outline=(146, 44, 30, 255), width=6)
        d.rectangle((m + 10, m + 10, size - m - 10, size - m - 10), outline=(28, 66, 52, 255), width=3)

        f_eye = _load_font("copper", 24)
        f_h1 = _load_font("slab", 66)
        f_h2 = _load_font("slab", 74)
        f_ft1 = _load_font("slab", 40)
        f_ft2 = _load_font("slab", 44)

        d.text((size // 2, 54), eyebrow, font=f_eye, fill=(32, 60, 48, 255), anchor="mm")
        d.text((size // 2, 126), line1, font=f_h1, fill=(148, 30, 26, 255), anchor="mm")
        d.text((size // 2, 204), line2, font=f_h2, fill=(22, 64, 54, 255), anchor="mm")

        # Tiny vintage pine forest + red locomotive silhouette band
        band_y = 290
        d.line((40, band_y + 18, size - 40, band_y + 18), fill=(36, 30, 24, 255), width=4)
        for tx in range(52, size - 52, 28):
            if 170 <= tx <= 355:
                continue
            d.polygon([(tx, band_y - 16), (tx - 11, band_y + 18), (tx + 11, band_y + 18)], fill=(26, 68, 52, 255))
        d.rectangle((186, band_y - 12, 316, band_y + 14), fill=(166, 36, 28, 255))
        d.polygon([(316, band_y - 12), (344, band_y + 14), (316, band_y + 14)], fill=(166, 36, 28, 255))
        for wx in range(198, 314, 20):
            d.rectangle((wx, band_y - 6, wx + 11, band_y + 3), fill=(242, 214, 152, 255))

        d.text((size // 2, 358), footer1, font=f_ft1, fill=(24, 66, 54, 255), anchor="mm")
        d.rectangle((70, 396, size - 70, 456), fill=(154, 34, 28, 255))
        d.text((size // 2, 426), footer2, font=f_ft2, fill=(246, 224, 172, 255), anchor="mm")

        # Soft vertical & horizontal paper fold creases + vintage noise
        arr = np.asarray(im, dtype=np.float32)
        yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
        fold_v = 1.0 - 0.14 * np.exp(-((xx - size * 0.50) / 7.0) ** 2)
        fold_h = 1.0 - 0.12 * np.exp(-((yy - size * 0.52) / 6.0) ** 2)
        grain = 0.94 + 0.10 * gaussian_filter(rng.random((size, size)).astype(np.float32), sigma=3.5)
        arr[..., :3] *= (fold_v * fold_h * grain)[..., None]
        return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA")
    return _gen


def make_plaque_decal(text, subtext="", bg=(24, 28, 34), fg=(244, 214, 134), border=(200, 152, 68), aspect=1.0):
    """Crisp dark enamel or brass riveted locomotive/station plate, pre-compensated for non-square quads."""
    def _gen(size=TILE):
        # Render at matching w:h ratio then resize into 512x512 atlas slot so letters never stretch on wide plaques!
        if aspect >= 1.5:
            rw, rh = size * 2, max(128, int(round((size * 2) / aspect)))
        else:
            rw, rh = size, size
        im = Image.new("RGBA", (rw, rh), (*bg, 255))
        d = ImageDraw.Draw(im)
        m = max(10, int(rh * 0.06))
        d.rectangle((m, m, rw - m, rh - m), outline=(*border, 255), width=max(6, int(rh * 0.04)))
        d.rectangle((m + 10, m + 10, rw - m - 10, rh - m - 10), outline=(*fg, 110), width=max(2, int(rh * 0.012)))
        for rx in (m + 22, rw - m - 22):
            for ry in (m + 22, rh - m - 22):
                d.ellipse((rx - 6, ry - 6, rx + 6, ry + 6), fill=(*border, 255), outline=(20, 16, 12, 255), width=2)
        fsize = int(rh * (0.64 if not subtext else 0.48))
        font = _load_font("slab", fsize)
        while font.getlength(text) > rw - 96 and fsize > 24:
            fsize -= 4
            font = _load_font("slab", fsize)
        cy = rh // 2 - (int(rh * 0.12) if subtext else 0)
        d.text((rw // 2, cy), text, font=font, fill=(*fg, 255), anchor="mm")
        if subtext:
            fs = _load_font("copper", int(rh * 0.18))
            d.text((rw // 2, rh // 2 + int(rh * 0.24)), subtext, font=fs, fill=(*border, 255), anchor="mm")
        return im.resize((size, size), Image.Resampling.LANCZOS)
    return _gen


def make_envelope_decal(title="WINTER", title2="BONUS", top_note="NORTH RIDGE • PAY OFFICE"):
    """Creased kraft paper envelope stamped with bold crimson double-frame letters."""
    def _gen(size=TILE):
        rng = np.random.default_rng(1955)
        im = Image.new("RGBA", (size, size), (222, 174, 102, 255))
        d = ImageDraw.Draw(im)
        d.text((size // 2, 74), top_note, font=_load_font("typewriter", 24), fill=(96, 62, 34, 220), anchor="mm")
        d.rectangle((38, 124, size - 38, size - 48), outline=(168, 42, 30, 235), width=10)
        d.rectangle((56, 142, size - 56, size - 66), outline=(168, 42, 30, 210), width=4)
        d.text((size // 2, 240), title, font=_load_font("slab", 92), fill=(168, 42, 30, 235), anchor="mm")
        d.text((size // 2, 348), title2, font=_load_font("slab", 96), fill=(168, 42, 30, 235), anchor="mm")
        arr = np.asarray(im, dtype=np.float32)
        g = 0.92 + 0.12 * gaussian_filter(rng.random((size, size)).astype(np.float32), sigma=3.0)
        arr[..., :3] *= g[..., None]
        return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA")
    return _gen
