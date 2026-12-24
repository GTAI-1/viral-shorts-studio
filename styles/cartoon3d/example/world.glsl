// 1956 Manhattan avenue at 3 a.m.: materials 90-112, one shared night-light model, real parallax rooms, wet mirror road.
#ifndef TOON_FRAG
void deform(inout vec3 p, inout vec3 n) {}
void paint(inout vec3 col, int k, vec3 p, vec3 n, float nl, float a, float grit) {}
#else
void deform(inout vec3 p, inout vec3 n) {}

uniform float u_neon;        // bar sign gain (0..1), flickers on impact
uniform vec4 u_plane;        // xyz of the wheels, w = height of the belly shadow

const float FACADE = 11.5;
const float LAMP_X = 7.45;
const float LAMP_Y = 6.35;

float h1(float x) { return fract(sin(x * 91.3458) * 47453.5453); }
float line_aa(float v, float w) { float f = max(fwidth(v), 1e-4); return 1.0 - smoothstep(w - f, w + f, abs(v)); }
float grid_fade(float v) { return 1.0 - smoothstep(0.25, 0.9, fwidth(v)); }

vec3 neon_col(float s) {
    if (s < 0.5) return vec3(1.00, 0.16, 0.20);
    if (s < 1.5) return vec3(0.12, 0.86, 1.00);
    if (s < 2.5) return vec3(1.00, 0.62, 0.16);
    if (s < 3.5) return vec3(0.30, 1.00, 0.48);
    return vec3(1.00, 0.34, 0.78);
}

// Warm street lamps repeat every 24 m on both kerbs, so any surface can be lit by its nearest four.
vec3 lamps(vec3 p, vec3 n, vec3 V, float gloss, out vec3 spec) {
    vec3 sum = vec3(0.0);
    spec = vec3(0.0);
    vec3 warm = vec3(1.36, 0.86, 0.44);
    float zc = floor((p.z - 8.0) / 24.0 + 0.5) * 24.0 + 8.0;
    float zn = zc + (p.z > zc ? 24.0 : -24.0);
    for (int i = 0; i < 4; i++) {
        vec3 lp = vec3((i & 1) == 0 ? -LAMP_X : LAMP_X, LAMP_Y, (i < 2) ? zc : zn);
        vec3 l = lp - p;
        float d2 = dot(l, l);
        float d = sqrt(d2);
        l /= d;
        float att = 1.0 / (1.0 + 0.040 * d2) * smoothstep(24.0, 8.0, d) * smoothstep(-0.55, 0.45, l.y + 0.10);
        float df = clamp(dot(n, l) * 0.80 + 0.20, 0.0, 1.0);
        sum += warm * att * df;
        spec += warm * att * pow(max(dot(n, normalize(l + V)), 0.0), gloss) * step(0.0, dot(n, l));
    }
    return sum;
}

vec3 bar_glow(vec3 p, vec3 n) {
    // Neon blade (red) and the warm doorway of the bar at x=-11.5, z=0
    vec3 l1 = vec3(-10.2, 8.0, 0.0) - p;
    vec3 l2 = vec3(-10.9, 2.4, 0.6) - p;
    float d1 = dot(l1, l1), d2 = dot(l2, l2);
    vec3 c = vec3(1.05, 0.20, 0.24) * u_neon * (0.30 + 0.70 * max(0.0, dot(n, normalize(l1)))) * 5.6 / (9.0 + d1);
    c += vec3(1.30, 0.80, 0.36) * (0.25 + 0.75 * max(0.0, dot(n, normalize(l2)))) * 5.0 / (6.5 + d2);
    return c;
}

vec3 night(vec3 alb, vec3 p, vec3 n, vec3 V, float gloss, float ks) {
    float nl = max(0.0, dot(n, u_light));
    vec3 moon = vec3(0.62, 0.76, 1.12) * nl * g_shadow;
    vec3 amb = mix(vec3(0.290, 0.225, 0.255), vec3(0.225, 0.280, 0.480), n.y * 0.5 + 0.5);
    amb += vec3(0.36, 0.205, 0.095) * exp(-max(p.y, 0.0) * 0.085) * (0.70 - 0.30 * n.y);
    vec3 sp;
    vec3 lm = lamps(p, n, V, gloss, sp);
    vec3 c = alb * (amb + moon * 0.95 + lm * 1.45 + bar_glow(p, n));
    float ms = pow(max(0.0, dot(n, normalize(V + u_light))), gloss);
    return c + ks * (sp * 1.5 + vec3(0.65, 0.78, 1.10) * ms * g_shadow);
}

// Cheap picture of the whole street for shiny things (car paint, aluminium, chrome, glass)
vec3 street_env(vec3 p, vec3 d) {
    if (d.y < -0.02) {
        vec3 h = p - d * (p.y / d.y);
        float z = abs(fract((h.z - 8.0) / 24.0 + 0.5) - 0.5) * 24.0;
        float pool = 1.0 / (1.0 + 0.05 * (z * z + sq(abs(h.x) - LAMP_X)));
        vec3 g = vec3(0.075, 0.075, 0.100) + vec3(0.50, 0.30, 0.14) * pool;
        g += vec3(0.60, 0.07, 0.09) * u_neon / (1.0 + 0.06 * (h.z * h.z + sq(h.x + 9.0)));
        return g * (abs(h.x) > 7.0 ? 1.5 : 1.0);
    }
    float s = d.x < 0.0 ? -1.0 : 1.0;
    float t = (s * FACADE - p.x) / (abs(d.x) < 1e-3 ? s * 1e-3 : d.x);
    vec3 h = p + d * t;
    float top = 18.0 + 6.0 * h1(floor(h.z / 12.0) + s * 7.0);
    vec3 sky = eval_sky(d);
    if (h.y > top || t > 160.0) return sky;
    vec2 q = vec2(h.z / 2.7, (h.y - 4.4) / 3.5);
    vec2 f = fract(q);
    float lit = step(0.52, hash21(floor(q) + s * 3.0));
    float win = smoothstep(0.18, 0.36, f.x) * smoothstep(0.82, 0.64, f.x) * smoothstep(0.14, 0.34, f.y) * smoothstep(0.90, 0.70, f.y);
    vec3 wall = mix(vec3(0.17, 0.10, 0.10), vec3(0.24, 0.16, 0.13), h1(floor(h.z / 12.0))) ;
    wall += vec3(0.30, 0.17, 0.08) * exp(-abs(h.y - 5.0) * 0.30);
    vec3 c = mix(wall, mix(vec3(0.10, 0.14, 0.24), vec3(1.10, 0.72, 0.32), lit), win);
    if (h.y < 4.2) c = mix(vec3(0.18, 0.12, 0.10), mix(vec3(1.10, 0.76, 0.40), vec3(0.62, 0.90, 0.95), step(0.7, h1(floor(h.z / 6.0) + 4.0 * s))), smoothstep(0.05, 0.2, fract(h.z / 6.0)) * smoothstep(0.98, 0.85, fract(h.z / 6.0)) * smoothstep(0.4, 1.0, h.y) * smoothstep(4.2, 3.4, h.y));
    float zl = abs(fract((h.z - 8.0) / 24.0 + 0.5) - 0.5) * 24.0;
    c += vec3(2.4, 1.5, 0.75) * smoothstep(0.9, 0.2, length(vec2(zl, h.y - LAMP_Y)));
    if (s < 0.0) c += vec3(1.7, 0.20, 0.26) * u_neon * smoothstep(1.6, 0.6, abs(h.z)) * step(5.0, h.y) * step(h.y, 12.6);
    return mix(c, sky, smoothstep(50.0, 160.0, t));
}

// A furnished room behind a flat pane. q = metres on the pane, size = pane size, r = ray (right, up, inwards)
vec3 room(vec2 q, vec2 size, vec3 r, float depth, float seed) {
    vec3 lo = vec3(-0.9, -0.75, 0.0), hi = vec3(size.x + 0.9, size.y + 0.55, depth);
    vec3 o = vec3(q, 0.0);
    vec3 inv = 1.0 / (abs(r) + 1e-4) * sign(r + 1e-6);
    vec3 t3 = max((lo - o) * inv, (hi - o) * inv);
    float t = min(t3.x, min(t3.y, t3.z));
    vec3 h = o + r * t;
    float hs = h1(seed * 3.1);
    vec3 paper = hs < 0.25 ? vec3(0.86, 0.62, 0.36) : (hs < 0.5 ? vec3(0.56, 0.70, 0.52) : (hs < 0.75 ? vec3(0.84, 0.50, 0.42) : vec3(0.88, 0.74, 0.48)));
    vec3 c = paper * 0.80;
    if (t == t3.z) {
        c = paper * (0.92 + 0.10 * step(0.5, fract(h.x * 2.2)));
        vec2 pf = abs(h.xy - vec2(size.x * (0.25 + 0.5 * h1(seed * 5.7)), size.y * 0.52));
        if (pf.x < 0.34 && pf.y < 0.26) c = (pf.x > 0.28 || pf.y > 0.20) ? vec3(0.28, 0.16, 0.10) : vec3(0.32, 0.46, 0.52);
        if (h.y < 0.10 && h1(seed * 9.1) > 0.4) c = vec3(0.34, 0.13, 0.12);
    } else if (t == t3.y) c = r.y > 0.0 ? vec3(0.96, 0.88, 0.70) : vec3(0.36, 0.20, 0.12);
    vec3 lampp = vec3(size.x * (0.3 + 0.4 * h1(seed * 7.7)), size.y * 0.92, depth * 0.55);
    float ld = length(h - lampp);
    c *= vec3(1.55, 1.12, 0.66) * (0.30 + 1.25 / (1.0 + 0.55 * ld * ld));
    // hanging shade
    vec3 tl = lampp - o;
    float along = dot(tl, normalize(r));
    float miss = length(tl - normalize(r) * along);
    c = mix(c, vec3(1.75, 1.35, 0.80), smoothstep(0.24, 0.20, miss) * step(0.0, along));
    return c;
}

vec3 shop(vec2 q, vec2 size, vec3 r, float seed) {
    float depth = 2.6;
    vec3 o = vec3(q, 0.0);
    vec3 lo = vec3(-0.2, -0.1, 0.0), hi = vec3(size.x + 0.2, size.y + 0.5, depth);
    vec3 inv = 1.0 / (abs(r) + 1e-4) * sign(r + 1e-6);
    vec3 t3 = max((lo - o) * inv, (hi - o) * inv);
    float t = min(t3.x, min(t3.y, t3.z));
    vec3 h = o + r * t;
    bool bar = seed > 40.0;
    vec3 tint = bar ? vec3(1.45, 0.86, 0.36) : (h1(seed) < 0.6 ? vec3(1.40, 1.08, 0.70) : vec3(0.92, 1.14, 1.10));
    vec3 wall = bar ? vec3(0.62, 0.30, 0.13) : mix(vec3(0.72, 0.64, 0.50), vec3(0.48, 0.62, 0.58), h1(seed + 2.0));
    vec3 c = wall;
    if (t != t3.y) {
        // shelves full of goods (bottles in the bar)
        vec2 g = vec2(t == t3.z ? h.x : h.z, h.y) * vec2(bar ? 4.4 : 2.7, bar ? 1.35 : 1.25);
        vec2 id = floor(g), f = fract(g);
        float hh = hash21(id + seed);
        float tall = 0.42 + 0.42 * hh;
        float wd = bar ? mix(0.30, 0.12, smoothstep(tall * 0.62, tall * 0.74, f.y)) : 0.38;
        float goods = step(abs(f.x - 0.5), wd) * step(0.08, f.y) * step(f.y, tall);
        vec3 gc = 0.5 + 0.5 * cos(6.283 * (hh + vec3(0.0, 0.33, 0.62)));
        gc = bar ? (hh < 0.45 ? vec3(0.86, 0.44, 0.10) : (hh < 0.75 ? vec3(0.20, 0.34, 0.16) : vec3(0.92, 0.80, 0.58))) * (0.75 + 0.8 * smoothstep(0.08, 0.0, abs(f.x - 0.43)))
                 : mix(vec3(dot(gc, vec3(0.33))), gc, 0.55) * 0.72 + vec3(0.16, 0.12, 0.07);
        c = mix(c, gc, goods);
        c = mix(c, vec3(0.30, 0.17, 0.10), step(f.y, 0.08));
    } else c = r.y > 0.0 ? vec3(1.05, 0.98, 0.84) : vec3(0.32, 0.20, 0.14);
    float ld = length(h - vec3(size.x * 0.5, size.y, depth * 0.5));
    return c * tint * (0.42 + 1.05 / (1.0 + 0.30 * ld * ld));
}

vec4 sign_text(vec2 uv, float row) {
    float cnt = max(1.0, u_sign_count);
    float v = clamp(uv.y, 0.004, 0.996);
    float txt = texture(u_signs, vec2(uv.x, (row + 1.0 - v) / cnt)).r;
    return vec4(vec3(txt), txt);
}

void paint(inout vec3 col, int k, vec3 p, vec3 n, float nl, float a, float grit) {
    if (k < 90) return;
    vec3 V = normalize(u_eye - p);
    float nv = max(0.0, dot(n, V));
    vec3 R = reflect(-V, n);

    if (k == 90) {
        // Brick with real courses up close, soot runs, and a softer painted look far away
        float u = abs(n.x) > 0.5 ? p.z : p.x;
        vec2 q = vec2(u * 2.05, p.y * 5.4);
        float row = floor(q.y);
        vec2 b = vec2(q.x + 0.5 * mod(row, 2.0), q.y);
        vec2 f = fract(b);
        float fade = grid_fade(q.y);
        float rnd = hash21(floor(b));
        float joint = max(1.0 - smoothstep(0.0, 0.055, min(f.x, 1.0 - f.x)), 1.0 - smoothstep(0.02, 0.16, min(f.y, 1.0 - f.y)));
        int pal = int(floor(g_seed * 7.999));
        vec3 base = pal == 0 ? vec3(0.62, 0.23, 0.17) : pal == 1 ? vec3(0.74, 0.40, 0.22) : pal == 2 ? vec3(0.47, 0.19, 0.18) :
                    pal == 3 ? vec3(0.78, 0.60, 0.42) : pal == 4 ? vec3(0.55, 0.30, 0.24) : pal == 5 ? vec3(0.68, 0.31, 0.21) :
                    pal == 6 ? vec3(0.40, 0.27, 0.27) : vec3(0.72, 0.50, 0.34);
        vec3 alb = base * mix(1.0, 0.74 + 0.52 * rnd, fade * 0.85) * (0.90 + 0.30 * (a - 0.5) + 0.20 * grit);
        alb = mix(alb, base * 0.55 + 0.10, joint * fade * 0.62);
        alb *= 0.80 + 0.20 * smoothstep(0.25, 0.70, ntex(vec2(u * 0.21, p.y * 0.022)));
        vec3 nb = normalize(n + vec3(0.0, (f.y < 0.16 ? 0.5 : (f.y > 0.84 ? -0.5 : 0.0)) * fade, 0.0));
        col = night(alb, p, nb, V, 14.0, 0.03);
    } else if (k == 91) {
        // Stone trim, cornices, painted wood trim (seed picks the colour)
        vec3 base = g_seed < 0.5 ? vec3(0.80, 0.71, 0.57) : (g_seed < 1.5 ? vec3(0.50, 0.33, 0.27) : (g_seed < 2.5 ? vec3(0.22, 0.42, 0.36) : (g_seed < 3.5 ? vec3(0.86, 0.82, 0.74) : (g_seed < 4.5 ? vec3(0.60, 0.14, 0.13) : vec3(0.15, 0.22, 0.34)))));
        col = night(base * (0.92 + 0.22 * (a - 0.5) + 0.16 * grit), p, n, V, 20.0, 0.05);
    } else if (k == 92) {
        // Apartment windows: lit rooms you can look into, or dark glass that mirrors the street
        vec2 size = vec2(g_uv.z * 1.95, 1.95);
        vec2 q = g_uv.xy * size;
        vec3 rt = normalize(cross(vec3(0.0, 1.0, 0.0), n));
        vec3 rr = vec3(dot(-V, rt), -V.y, dot(V, n));
        float lit = step(0.50, h1(g_seed * 1.37 + 0.21));
        vec3 env = street_env(p, R);
        float fr = 0.10 + 0.80 * pow(1.0 - nv, 3.5);
        vec3 c = mix(vec3(0.035, 0.050, 0.095), room(q, size, rr, 3.2, g_seed), lit);
        float cw = 0.12 + 0.14 * h1(g_seed * 4.4);
        float cx = min(g_uv.x, 1.0 - g_uv.x);
        vec3 cc = mix(vec3(0.86, 0.70, 0.48), vec3(0.74, 0.34, 0.26), h1(g_seed * 6.1));
        float fold = 0.75 + 0.25 * sin(cx * 90.0);
        c = mix(c, cc * fold * mix(0.16, 1.05, lit), smoothstep(cw + 0.01, cw, cx));
        float bl = 1.0 - 0.55 * step(0.45, h1(g_seed * 2.9)) * h1(g_seed * 8.8);
        c = mix(c, vec3(1.02, 0.78, 0.42) * mix(0.16, 1.05, lit) * (0.86 + 0.14 * g_uv.y), step(bl, g_uv.y));
        col = mix(c, env * 0.85, fr * mix(1.0, 0.45, lit));
    } else if (k == 93) {
        // Painted iron
        vec3 base = g_seed < 0.5 ? vec3(0.115, 0.125, 0.155) : (g_seed < 1.5 ? vec3(0.10, 0.25, 0.20) : vec3(0.34, 0.08, 0.07));
        col = night(base * (1.0 + 0.3 * grit), p, n, V, 26.0, 0.22) + vec3(0.16, 0.22, 0.38) * pow(1.0 - nv, 3.0) * 0.5;
    } else if (k == 94) {
        // Wet asphalt: worn paint, tar seams, puddles and a true mirror of the street
        vec2 q = p.xz;
        float f1 = texture(u_noise, q * 0.030).r, f2 = texture(u_noise, q * 0.11 + 0.3).g, f3 = texture(u_noise, q * 0.75).b;
        vec3 alb = mix(vec3(0.120, 0.122, 0.145), vec3(0.205, 0.195, 0.205), 0.55 * f1 + 0.45 * f2) * (0.72 + 0.56 * f3);
        float patchy = step(0.62, texture(u_noise, floor(q * vec2(0.30, 0.16)) * 0.137).r);
        alb *= 1.0 - 0.18 * patchy;
        float seam = min(abs(fract(q.y / 9.0 + 0.04 * sin(q.x * 1.3)) - 0.5) * 9.0, abs(q.x + 3.55 + 0.05 * sin(q.y * 0.9)));
        alb *= 1.0 - 0.42 * (1.0 - smoothstep(0.02, 0.05 + fwidth(seam), seam));
        float wear = smoothstep(0.30, 0.52, f2 * 0.6 + f3 * 0.4);
        bool cross_zone = q.y > 84.0 && q.y < 98.0;
        float paintm = 0.0;
        if (!cross_zone) paintm = line_aa(abs(q.x) - 0.17, 0.065);
        float cz = min(abs(q.y - 81.6), abs(q.y - 100.4));
        if (cz < 1.7 && abs(q.x) < 6.6) paintm = smoothstep(0.0, fwidth(q.x) + 0.01, 0.30 - abs(fract(q.x / 1.24) - 0.5) + 0.02) * step(cz, 1.45);
        if (cz > 1.7 && cz < 3.0) paintm = 0.0;
        vec3 pc = cz < 1.7 ? vec3(0.80, 0.78, 0.72) : vec3(0.88, 0.62, 0.16);
        alb = mix(alb, pc, paintm * wear * 0.92);
        // manhole covers
        vec2 mh = vec2(q.x - 1.9, mod(q.y + 6.0, 31.0) - 15.5);
        float md = length(mh);
        if (md < 0.62) alb = mix(vec3(0.17, 0.16, 0.17), vec3(0.07), step(0.5, fract(md * 7.0)) * 0.6 + 0.5 * step(0.55, md));
        float puddle = smoothstep(0.50, 0.60, f1 * 0.66 + f2 * 0.34 + 0.05 * smoothstep(4.5, 7.0, abs(q.x)));
        puddle = max(puddle, smoothstep(6.55, 6.9, abs(q.x)) * 0.8 * step(abs(q.y - 91.0), 200.0));
        vec2 wob = (vec2(texture(u_noise, q * 0.55 + u_tm * 0.012).g, texture(u_noise, q * 0.55 + 0.4 - u_tm * 0.010).g) - 0.5);
        vec2 mic = (vec2(texture(u_noise, q * 1.9).b, texture(u_noise, q * 1.9 + 0.5).b) - 0.5);
        vec2 off = (wob * 0.030 + mic * 0.035) * mix(1.0, 0.16, puddle) * min(1.0, 7.0 / g_dist + 0.25);
        float lod = mix(3.0, 0.6, puddle);
        vec3 refl = vec3(0.0);
        float ws = 0.0;
        for (int i = -3; i <= 3; i++) {
            float w = exp(-0.18 * float(i * i));
            refl += min(textureLod(u_reflect, g_screen + off + vec2(0.0, float(i) * mix(0.016, 0.0022, puddle)), lod).rgb, vec3(2.6)) * w;
            ws += w;
        }
        refl /= ws;
        float fr = mix(0.20, 0.36, puddle) + 0.62 * pow(1.0 - nv, 3.2);
        col = night(alb * mix(1.0, 0.48, puddle), p, n, V, 30.0, 0.10) * (1.0 - 0.55 * fr) + refl * fr * mix(0.86, 1.0, puddle);
    } else if (k == 95) {
        // Pavement slabs and granite kerb, damp
        vec2 q = p.xz / 1.5;
        vec2 f = fract(q);
        float e = min(min(f.x, 1.0 - f.x), min(f.y, 1.0 - f.y));
        float rnd = hash21(floor(q) + 3.0);
        vec3 alb = mix(vec3(0.40, 0.38, 0.38), vec3(0.52, 0.48, 0.45), rnd) * (0.88 + 0.30 * (texture(u_noise, p.xz * 0.6).b - 0.5) + 0.25 * (a - 0.5));
        if (g_seed < 0.5) alb *= 1.0 - 0.55 * (1.0 - smoothstep(0.008, 0.02 + fwidth(q.x) + fwidth(q.y), e));
        else alb = vec3(0.50, 0.49, 0.51) * (0.86 + 0.28 * texture(u_noise, p.xz * 1.4 + p.y).b) * (1.0 - 0.5 * step(0.985, fract(p.z / 2.4)));
        float gum = smoothstep(0.74, 0.76, texture(u_noise, p.xz * 0.9 + 0.2).b);
        alb *= 1.0 - 0.35 * gum;
        col = night(alb, p, n, V, 22.0, 0.10);
        float shine = smoothstep(6.0, 0.0, FACADE - abs(p.x)) * (0.55 + 0.45 * h1(floor(p.z / 6.0) + sign(p.x)));
        col += alb * vec3(0.62, 0.42, 0.22) * shine * step(0.5, n.y);
    } else if (k == 96) {
        // Shop windows with stocked shelves behind the glass
        vec2 size = vec2(g_uv.z * 2.5, 2.5);
        vec3 rt = normalize(cross(vec3(0.0, 1.0, 0.0), n));
        vec3 rr = vec3(dot(-V, rt), -V.y, dot(V, n));
        bool open = g_seed > 40.0 || h1(g_seed * 1.9) > 0.30;
        vec3 c = open ? shop(g_uv.xy * size, size, rr, g_seed) : shop(g_uv.xy * size, size, rr, g_seed) * vec3(0.10, 0.13, 0.22);
        float fr = 0.07 + 0.80 * pow(1.0 - nv, 3.5);
        col = mix(c, street_env(p, R), fr * (open ? 0.55 : 1.0));
        float gl = smoothstep(0.03, 0.0, abs(fract(g_uv.x * g_uv.z * 0.5 + g_uv.y * 0.35 + 0.2) - 0.5) - 0.045);
        col += vec3(0.10, 0.12, 0.16) * gl;
    } else if (k == 97) {
        // Neon tube (seed = colour, +10 = belongs to the bar sign and follows u_neon)
        float s = g_seed > 9.5 ? g_seed - 10.0 : g_seed;
        float gain = g_seed > 9.5 ? u_neon : 1.0;
        vec3 c = neon_col(s);
        col = mix(c * 0.20, c * 1.9 + vec3(0.75) * pow(nv, 2.0), gain);
    } else if (k == 98) {
        // Car lacquer: seams and trim drawn from the car's own coordinates, reflections from the street
        vec3 L = g_uv;
        float ax = abs(L.x);
        int c0 = int(floor(mod(g_seed, 20.0) + 0.5));
        vec3 body = c0 == 0 ? vec3(1.00, 0.68, 0.06) : c0 == 1 ? vec3(0.07, 0.075, 0.10) : c0 == 2 ? vec3(0.08, 0.46, 0.48) : c0 == 3 ? vec3(0.84, 0.76, 0.60) :
                    c0 == 4 ? vec3(0.48, 0.05, 0.08) : c0 == 5 ? vec3(0.30, 0.52, 0.76) : c0 == 7 ? vec3(0.90, 0.08, 0.07) : vec3(0.16, 0.36, 0.22);
        vec3 roof = (c0 == 0 || c0 == 7) ? body : (c0 == 3 ? vec3(0.46, 0.16, 0.12) : (c0 == 1 ? body : vec3(0.90, 0.84, 0.70)));
        bool inside = g_seed > 15.0;
        if (inside) {
            col = night(vec3(0.30, 0.17, 0.12), p, n, V, 10.0, 0.02) * 0.75;
        } else {
            vec3 alb = L.y > 1.16 ? roof : body;
            if (c0 == 0 && L.y > 0.965 && L.y < 1.105 && L.z > -2.2 && L.z < 1.05 && ax > 0.72) {
                vec2 ck = floor(vec2(L.z, L.y - 0.965) / 0.07);
                alb = mod(ck.x + ck.y, 2.0) < 0.5 ? vec3(0.05, 0.05, 0.06) : vec3(0.95, 0.92, 0.84);
            }
            float seam = min(min(abs(L.z + 0.27), abs(L.z - 0.98)), abs(L.z + 1.42));
            float side = step(0.74, ax) * step(0.40, L.y) * step(L.y, 1.16);
            float dk = side * (1.0 - smoothstep(0.008, 0.012 + fwidth(L.z), seam));
            float hood = step(1.0, L.z) * step(1.0, L.y) * (1.0 - smoothstep(0.007, 0.011 + fwidth(L.x), abs(ax - 0.52)));
            alb *= 1.0 - 0.75 * max(dk, hood);
            if (L.y < 0.42 && ax < 0.98) alb *= 0.45;
            float fr = 0.055 + 0.75 * pow(1.0 - nv, 4.0);
            vec3 env = street_env(p, R);
            col = night(alb, p, n, V, 70.0, 0.55) * 1.05 + env * fr + max(env - 0.9, 0.0) * 0.35;
        }
    } else if (k == 99) {
        // The plane: polished aluminium, crimson cowl, sweeping stripe, seams, rivets
        vec3 L = g_uv;
        float ax = abs(L.x);
        vec3 red = vec3(0.86, 0.075, 0.075), alu = vec3(0.74, 0.76, 0.80), cream = vec3(0.96, 0.90, 0.76);
        float metal = 1.0;
        vec3 alb = alu;
        float seam = 0.0, riv = 0.0;
        bool inside = g_seed > 15.0;
        if (g_seed < 0.5 || inside) {
            float cowl = step(1.32 + 0.10 * (L.y - 1.4), L.z);
            float yc = 1.56 + 0.055 * max(0.0, -L.z - 1.0) * max(0.0, -L.z - 1.0) * 0.55;
            float wst = 0.155 * smoothstep(-5.6, -1.0, L.z) + 0.02;
            float stripe = 1.0 - smoothstep(wst - 0.008, wst + 0.008, abs(L.y - yc));
            float edge = 1.0 - smoothstep(0.018, 0.028, abs(abs(L.y - yc) - wst - 0.055));
            alb = mix(alb, red, max(cowl, stripe * step(0.2, ax)));
            alb = mix(alb, cream, edge * (1.0 - cowl) * step(0.15, ax));
            alb = mix(alb, cream, 1.0 - smoothstep(0.022, 0.030, abs(L.z - 1.32 - 0.10 * (L.y - 1.4) + 0.035)));
            metal = 1.0 - max(cowl, stripe) * 0.85;
            float zs = min(min(abs(L.z + 1.95), abs(L.z + 2.95)), min(abs(L.z + 3.95), abs(L.z - 1.02)));
            seam = 1.0 - smoothstep(0.006, 0.010 + fwidth(L.z), zs);
            float door = min(abs(L.z + 0.46), abs(L.z - 0.94));
            seam = max(seam, step(L.y, 1.80) * step(0.98, L.y) * step(0.6, ax) * (1.0 - smoothstep(0.006, 0.010 + fwidth(L.z), door)));
            riv = step(zs, 0.06) * step(0.03, zs) * step(0.6, fract(L.y * 14.0));
            vec2 tuv = vec2((L.x > 0.0 ? -1.0 : 1.0) * (L.z + 2.95) / 1.9 + 0.5, (L.y - 1.98) / 0.34 + 0.5);
            if (tuv.x > 0.0 && tuv.x < 1.0 && tuv.y > 0.0 && tuv.y < 1.0 && ax > 0.2) {
                float tx = sign_text(tuv, 8.0).r;
                alb = mix(alb, vec3(0.07, 0.07, 0.10), tx);
                metal *= 1.0 - tx;
            }
        } else if (g_seed < 1.5) {
            float tipm = step(4.70, ax);
            alb = mix(alb, red, tipm);
            alb = mix(alb, cream, 1.0 - smoothstep(0.030, 0.042, abs(ax - 4.62)));
            metal = 1.0 - tipm * 0.85;
            float rib = abs(fract(ax / 0.62) - 0.5) * 0.62;
            seam = 0.45 * (1.0 - smoothstep(0.006, 0.012 + fwidth(L.x), 0.31 - rib));
            seam = max(seam, step(0.95, ax) * (1.0 - smoothstep(0.010, 0.016 + fwidth(L.z), abs(L.z + 0.42))));
            seam = max(seam, step(L.z, -0.42) * (1.0 - smoothstep(0.010, 0.016 + fwidth(L.x), min(abs(ax - 2.9), abs(ax - 5.0)))));
        } else {
            float rz = g_seed < 2.5 ? step(1.45, ax) : step(2.75, L.y);
            alb = mix(alb, red, rz);
            metal = 1.0 - rz * 0.85;
            seam = 1.0 - smoothstep(0.008, 0.014 + fwidth(L.z), abs(L.z + (g_seed < 2.5 ? 5.02 : 5.05)));
        }
        if (inside) {
            col = night(vec3(0.46, 0.27, 0.16), p, n, V, 10.0, 0.02) * 0.95 + vec3(0.10, 0.06, 0.03);
        } else {
            vec2 br = vec2(ntex(vec2(L.z * 0.16, L.y * 0.12 + L.x * 0.07)), ntex(vec2(L.x * 0.10, L.z * 0.13) + 0.4)) - 0.5;
            vec3 nn = normalize(n + 0.028 * metal * vec3(br.x, br.y, -br.x));
            vec3 env = street_env(p, reflect(-V, nn));
            float fr = pow(1.0 - nv, 4.0);
            alb *= 1.0 - 0.62 * seam - 0.18 * riv;
            vec3 lit = night(alb, p, nn, V, mix(80.0, 34.0, metal), mix(0.65, 0.50, metal));
            col = mix(lit + env * (0.06 + 0.7 * fr), lit * 0.62 + env * alb * 0.85, metal);
        }
    } else if (k == 100) {
        vec3 env = street_env(p, R);
        col = env * 1.05 * vec3(0.95, 0.97, 1.0) + night(vec3(0.42, 0.43, 0.46), p, n, V, 90.0, 0.8) * 0.55;
    } else if (k == 101) {
        col = night(vec3(0.075, 0.075, 0.085), p, n, V, 16.0, 0.10);
        float wr = length(g_uv.yz);
        if (g_seed > 0.5 && abs(g_uv.x) > 0.095 && wr > 0.262 && wr < 0.325) col = night(vec3(0.84, 0.80, 0.72), p, n, V, 12.0, 0.04);
    } else if (k == 103) {
        // Bulbs: seed int = colour (0 warm, 1 headlamp, 2 tail red, 3 amber chaser), fract = chase phase
        float s = floor(g_seed);
        float ph = fract(g_seed);
        if (s < 0.5) col = vec3(2.7, 1.85, 0.95);
        else if (s < 1.5) col = vec3(2.9, 2.55, 1.75);
        else if (s < 2.5) col = vec3(1.9, 0.10, 0.08);
        else {
            float on = smoothstep(0.35, 0.75, 0.5 + 0.5 * cos(6.2832 * (ph * 1.0 - u_tm * 1.35)));
            col = mix(vec3(0.42, 0.20, 0.06), vec3(2.7, 1.75, 0.70), on * u_neon);
        }
    } else if (k == 104) {
        // Awning canvas
        float st = step(0.5, fract(g_uv.x * 1.35));
        int c0 = int(floor(g_seed + 0.5));
        vec3 c = c0 == 0 ? vec3(0.72, 0.12, 0.12) : c0 == 1 ? vec3(0.10, 0.40, 0.32) : c0 == 2 ? vec3(0.12, 0.26, 0.50) : vec3(0.78, 0.50, 0.12);
        vec3 alb = mix(c, vec3(0.92, 0.86, 0.72), st);
        vec3 nn = dot(n, V) < 0.0 ? -n : n;
        col = night(alb, p, nn, V, 8.0, 0.0) + (dot(n, V) < 0.0 ? alb * vec3(0.40, 0.27, 0.14) : vec3(0.0));
    } else if (k == 106) {
        // Lettered signs: seed = row + 32 * style
        float style = floor(g_seed / 32.0);
        float row = g_seed - style * 32.0;
        float tx = sign_text(g_uv.xy, row).r;
        vec2 e = min(g_uv.xy, 1.0 - g_uv.xy) * vec2(g_uv.z, 1.0);
        float bd = min(e.x, e.y);
        if (style < 0.5) {
            float hh = h1(row * 2.3 + 0.7);
            vec3 bg = hh < 0.25 ? vec3(0.09, 0.28, 0.24) : (hh < 0.5 ? vec3(0.50, 0.09, 0.10) : (hh < 0.75 ? vec3(0.09, 0.17, 0.36) : vec3(0.18, 0.12, 0.10)));
            vec3 alb = mix(bg, vec3(0.98, 0.86, 0.56), max(tx, line_aa(bd - 0.09, 0.022)));
            col = night(alb, p, n, V, 30.0, 0.15) * 1.25 + alb * vec3(0.55, 0.38, 0.20) * (0.5 + 0.5 * g_uv.y);
        } else if (style < 3.5) {
            vec3 nc = neon_col(style < 1.5 ? 0.0 : (style < 2.5 ? 1.0 : 2.0));
            float ed = line_aa(bd - 0.08, 0.030);
            col = night(vec3(0.05, 0.055, 0.075), p, n, V, 40.0, 0.2) + nc * (tx * 2.1 + ed * 1.5) + vec3(0.5) * tx * tx;
        } else if (style < 4.5) {
            vec3 alb = mix(vec3(0.05, 0.20, 0.42), vec3(0.96, 0.95, 0.90), max(tx, line_aa(bd - 0.07, 0.03)));
            col = night(alb, p, n, V, 30.0, 0.12) * 1.35 + alb * 0.16;
        } else if (style < 5.5) {
            vec3 alb = mix(vec3(0.95, 0.90, 0.76), vec3(0.72, 0.08, 0.08), max(tx, line_aa(bd - 0.07, 0.035)));
            col = night(alb, p, n, V, 20.0, 0.05) * 1.2 + alb * 0.14;
        } else if (style > 6.5) {
            // The summons: red header, one huge number
            vec2 q = g_uv.xy;
            float big = sign_text(vec2(0.5 + (q.x - 0.5) * 0.232, (q.y - 0.355) / 0.80 + 0.5), row).r * step(q.y, 0.70);
            float hd = sign_text(vec2(0.5 + (q.x - 0.5) * 0.60, (q.y - 0.845) / 0.34 + 0.5), row + 3.0).r * step(0.71, q.y);
            vec3 alb = q.y > 0.715 ? mix(vec3(0.78, 0.09, 0.09), vec3(1.0, 0.95, 0.85), hd) : mix(vec3(0.98, 0.94, 0.82), vec3(0.10, 0.08, 0.10), big);
            alb = mix(alb, vec3(0.78, 0.09, 0.09), 1.0 - smoothstep(0.020, 0.028, bd));
            col = alb * 1.02;
        } else {
            tx = sign_text(vec2(0.5 + (g_uv.x - 0.5) * 0.26, 0.5 + (g_uv.y - 0.5) * 0.66), row).r;
            col = mix(vec3(1.75, 1.20, 0.42), vec3(0.08, 0.05, 0.04), tx);
        }
    } else if (k == 109) {
        // Painted timber (shop fronts, doors, water towers)
        int c0 = int(floor(g_seed + 0.5));
        vec3 base = c0 == 0 ? vec3(0.13, 0.30, 0.24) : c0 == 1 ? vec3(0.42, 0.10, 0.10) : c0 == 2 ? vec3(0.13, 0.19, 0.34) : c0 == 3 ? vec3(0.44, 0.27, 0.16) : vec3(0.30, 0.19, 0.13);
        float gr = texture(u_noise, vec2((p.x + p.z) * 0.9, p.y * 0.06)).g;
        if (c0 == 4) base *= 1.0 - 0.45 * step(0.93, fract((atan(g_uv.x, g_uv.z)) * 4.8));
        col = night(base * (0.78 + 0.44 * gr), p, n, V, 34.0, 0.16);
    } else if (k == 110) {
        // Cloth, hair, felt, leather for custom costume pieces; palette by seed
        int c0 = int(floor(g_seed + 0.5));
        vec3 base = c0 == 0 ? vec3(0.93, 0.90, 0.82) : c0 == 1 ? vec3(0.80, 0.12, 0.12) : c0 == 2 ? vec3(0.96, 0.74, 0.30) : c0 == 3 ? vec3(0.17, 0.34, 0.24) :
                    c0 == 4 ? vec3(0.10, 0.09, 0.11) : c0 == 5 ? vec3(0.36, 0.20, 0.12) : c0 == 6 ? vec3(0.28, 0.44, 0.70) : c0 == 7 ? vec3(0.62, 0.62, 0.66) :
                    c0 == 8 ? vec3(0.07, 0.14, 0.30) : c0 == 9 ? vec3(0.90, 0.62, 0.16) : vec3(0.98, 0.94, 0.80);
        vec3 nn = dot(n, V) < 0.0 ? -n : n;
        float wrap = 0.5 + 0.5 * dot(nn, normalize(vec3(0.25, 0.75, 0.0) + V * 0.6));
        col = base * mix(vec3(0.42, 0.40, 0.58), vec3(1.10, 1.02, 0.92), smoothstep(0.15, 0.85, wrap));
        col += base * (bar_glow(p, nn) * 0.35) + vec3(0.45, 0.80, 1.30) * pow(1.0 - max(0.0, dot(nn, V)), 3.5) * 0.35;
    } else if (k == 111) {
        // Lager: gold with a bright core
        col = mix(vec3(0.85, 0.42, 0.05), vec3(1.35, 0.85, 0.22), 0.35 + 0.65 * nv);
    } else if (k == 112) {
        // Rubber laid on the road by the tyres
        col = night(vec3(0.030, 0.030, 0.036), p, n, V, 20.0, 0.05);
        vec3 refl = textureLod(u_reflect, g_screen, 2.0).rgb;
        col += refl * (0.10 + 0.5 * pow(1.0 - nv, 3.2));
    } else if (k == 114) {
        // Newspaper: masthead, headline blocks, photo, columns
        vec2 q = vec2(g_uv.x, 1.0 - g_uv.y);
        vec3 alb = vec3(0.86, 0.82, 0.72);
        float ink = 0.0;
        if (q.y > 0.88 && q.y < 0.95) ink = step(0.12, q.x) * step(q.x, 0.88) * step(0.25, fract(q.x * 7.0));
        if (q.y > 0.70 && q.y < 0.84) ink = step(0.07, q.x) * step(q.x, 0.93) * step(0.18, fract(q.x * 5.0 + 0.1));
        if (q.y > 0.36 && q.y < 0.66 && q.x > 0.08 && q.x < 0.56) ink = 0.62;
        else if (q.y < 0.66 && q.y > 0.06) ink = max(ink, 0.55 * step(0.45, fract(q.y * 22.0)) * step(0.10, fract(q.x * 3.0)) * step(0.05, q.x) * step(q.x, 0.95));
        alb = mix(alb, vec3(0.16, 0.15, 0.17), ink);
        vec3 nn = dot(n, V) < 0.0 ? -n : n;
        col = night(alb, p, nn, V, 8.0, 0.0) * 1.1;
    } else if (k == 113) {
        // Far skyline and bridge: flat shapes with pinprick windows
        vec2 q = vec2((p.x + p.z * 0.3) * 0.42, p.y * 0.30);
        float w = step(0.70, hash21(floor(q) + g_seed)) * step(0.25, fract(q.x)) * step(fract(q.x), 0.72) * step(0.3, fract(q.y)) * step(fract(q.y), 0.75);
        col = mix(vec3(0.060, 0.080, 0.165), vec3(1.0, 0.70, 0.34), g_seed > 50.0 ? 0.0 : w);
    }
}
#endif
