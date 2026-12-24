in vec3 v_pos;
in vec3 v_nrm;
in vec3 v_uv;
flat in int v_mat;
flat in float v_seed;

uniform vec3 u_palette[162];
uniform bool u_trace;
uniform vec3 u_pads[40];
uniform int u_pad_count;
uniform vec2 u_frag_texel;

out vec4 color;

float seg_dist(vec2 p, vec2 a, vec2 b) {
    vec2 d = b - a;
    return length(p - a - d * sat(dot(p - a, d) / max(1e-6, dot(d, d))));
}

float aa_fill(float d, float r) {
    float w = max(fwidth(d), 0.0022);
    return 1.0 - smoothstep(r - w, r + w, d);
}

float aa_band(float v, float half_w) {
    float w = max(fwidth(v), 0.0022);
    return 1.0 - smoothstep(half_w - w, half_w + w, abs(v));
}

float pcf_shadow(sampler2DShadow smap, vec4 light_clip, float spread, float bias) {
    vec3 p = 0.5 + 0.5 * (light_clip.xyz / max(1e-5, light_clip.w));
    p.z -= bias;
    if (p.x <= 0.002 || p.x >= 0.998 || p.y <= 0.002 || p.y >= 0.998 || p.z >= 1.0) {
        return 1.0;
    }
    float lit = 0.0;
    for (int i = -1; i <= 1; i++) {
        for (int j = -1; j <= 1; j++) {
            lit += texture(smap, p + vec3(vec2(float(i), float(j)) * spread, 0.0));
        }
    }
    float edge_fade = smoothstep(0.425, 0.495, max(abs(p.x - 0.5), abs(p.y - 0.5)));
    return mix(lit / 9.0, 1.0, edge_fade);
}

vec3 draw_clock_face(vec2 uv) {
    vec2 p = uv * 2.0;
    float r = length(p);
    vec3 face = vec3(0.97, 0.92, 0.78);
    if (r > 0.96) return vec3(0.18, 0.11, 0.09);
    if (r > 0.88) return vec3(0.84, 0.64, 0.28);
    float ang = atan(p.x, p.y);
    float tick_sector = abs(fract((ang / 6.2831853) * 12.0 + 0.5) - 0.5);
    if (r > 0.68 && r < 0.83 && tick_sector < 0.085) face = INK;
    if (r > 0.63 && r < 0.84 && abs(fract((ang / 6.2831853) * 4.0 + 0.5) - 0.5) < 0.05) face = INK;
    face = mix(face, INK, aa_fill(seg_dist(p, vec2(0.0), vec2(0.04, -0.44)), 0.055));
    face = mix(face, INK, aa_fill(seg_dist(p, vec2(0.0), vec2(-0.08, 0.64)), 0.038));
    face = mix(face, vec3(0.75, 0.46, 0.14), aa_fill(r, 0.085));
    return face;
}

vec3 draw_face(vec3 base_skin, int slot, int mood, float style_id) {
    vec2 p = v_uv.xy * vec2(0.51, 0.47);
    vec2 q = vec2(abs(p.x), p.y);
    float side = p.x < 0.0 ? -1.0 : 1.0;

    float hair_shade = smoothstep(0.24, 0.31, p.y + 0.025 * p.x);
    vec3 c = mix(base_skin, base_skin * vec3(0.83, 0.81, 0.93), hair_shade);

    float blush_amt = (mood == 1 || mood == 7 || mood == 2) ? 0.46 : 0.36;
    c = mix(c, u_palette[slot + 6], blush_amt * exp(-sq((q.x - 0.275) * 10.5) - sq((q.y + 0.140) * 18.0)));

    // Skier goggles wrap around the sides of the head!
    if (style_id == 4.0) {
        c = mix(c, INK, aa_band(p.y + 0.020, 0.080));
        c = mix(c, vec3(0.20, 0.24, 0.34), aa_band(p.y + 0.020, 0.050));
        c = mix(c, vec3(0.99, 0.64, 0.16), aa_band(p.y + 0.020, 0.012));
    }

    if (v_uv.z <= 0.05) return c;

    vec3 eye_ink = u_palette[slot + 7];
    vec3 mouth_ink = u_palette[slot + 8];
    vec2 e = q - vec2(0.142, -0.020);

    // Anti-aliased ski goggles for style_id == 4.0 (Skier #77)
    if (style_id == 4.0) {
        vec2 g = q - vec2(0.140, -0.020);
        float gd = length(g * vec2(0.90, 1.0));
        c = mix(c, INK, aa_fill(gd, 0.138));
        vec3 rim_amber = vec3(0.99, 0.60, 0.14) + 0.20 * g.y;
        c = mix(c, rim_amber, aa_fill(gd, 0.118));
        c = mix(c, INK, aa_fill(gd, 0.102));
        float lens_m = aa_fill(gd, 0.090);
        vec3 lens_col = mix(vec3(0.22, 0.78, 0.96), vec3(0.10, 0.36, 0.68), sat(0.42 + g.y * 5.0));
        lens_col += 0.22 * smoothstep(-0.05, 0.05, -g.y);
        float sh_line = g.x * side - 0.44 * g.y + 0.016 * sin(4.0 * u_tm);
        lens_col += vec3(0.38, 0.40, 0.32) * (aa_band(sh_line + 0.042, 0.018) + aa_band(sh_line, 0.007));
        // Animated lens glint sweep
        lens_col += 0.52 * exp(-sq((g.x * side - 0.46 * g.y - u_glint) / 0.040));
        c = mix(c, lens_col, lens_m);
        // Goggle nose bridge
        c = mix(c, INK, float(abs(p.x) < 0.036 && abs(p.y + 0.010) < 0.024));
    }

    // Eyebrows (cleanly AA'd and lifted neatly above goggles/eyes)
    bool worried = (mood == 2 || mood == 6 || mood == 8);
    bool fierce = (mood == 4);
    float brow_y = (style_id == 4.0) ? (worried ? 0.168 : 0.145)
                 : ((mood == 2) ? 0.130 : (mood == 3 ? 0.128 : (worried ? 0.116 : (fierce ? 0.096 : 0.104))));
    float slope = worried ? -0.34 : (mood == 3 ? 0.28 : (fierce ? 0.36 : (mood == 7 ? 0.14 * side : 0.08)));
    float b_d = seg_dist(e, vec2(-0.070, brow_y - 0.070 * slope), vec2(0.070, brow_y + 0.070 * slope));
    c = mix(c, eye_ink, aa_fill(b_d, 0.016));

    // Eyes (AA'd curves; skier wears eyes visibly inside goggles!)
    if (mood == 5) {
        c = mix(c, eye_ink, aa_band(e.y + 0.012 - 2.2 * sq(e.x), 0.015) * (1.0 - smoothstep(0.068, 0.078, abs(e.x))));
    } else if (mood == 3) {
        float ch_d = abs(abs(e.y) - (0.030 + 0.42 * e.x));
        c = mix(c, eye_ink, aa_fill(ch_d, 0.014) * (1.0 - smoothstep(0.062, 0.074, abs(e.x))));
    } else if (style_id == 4.0) {
        // Expressive skier eyes read right through goggles
        if (mood == 2) {
            float d = length(e);
            c = mix(c, INK, aa_fill(d, 0.076));
            c = mix(c, vec3(1.0), aa_fill(d, 0.056));
            c = mix(c, INK, aa_fill(length(e + vec2(0.012 * side, 0.002)), 0.025));
        } else {
            float y_lid = e.y - 0.015 * e.x;
            float pupil_m = aa_fill(length(e * vec2(1.0, 0.62)), 0.036) * (1.0 - smoothstep(0.010, 0.020, y_lid));
            float bar_m = aa_fill(seg_dist(e, vec2(-0.058, 0.008), vec2(0.058, 0.016)), 0.013);
            c = mix(c, eye_ink, max(pupil_m, bar_m));
        }
    } else {
        float sclera_r = (mood == 2) ? 0.096 : ((mood == 8 || mood == 6) ? 0.086 : 0.080);
        float d = length(e * vec2(1.0, (mood == 2) ? 0.90 : 0.94));
        c = mix(c, eye_ink, aa_fill(d, sclera_r));
        c = mix(c, vec3(0.99, 0.99, 1.00), aa_fill(d, sclera_r - 0.019));

        float pupil_r = (mood == 2) ? 0.034 : 0.043;
        vec2 gaze = (mood == 2) ? vec2(-0.008 * side, 0.014) : vec2(-0.010 * side, -0.004);
        vec2 pupil = e + gaze;
        c = mix(c, eye_ink, aa_fill(length(pupil * vec2(1.0, 0.88)), pupil_r));
        c = mix(c, vec3(1.0), aa_fill(length(pupil - vec2(-0.014 * side, 0.018)), 0.015));

        if (mood == 7 || mood == 4 || mood == 1 || mood == 0) {
            float lid_y = (mood == 7) ? 0.013 : ((mood == 4) ? 0.020 : 0.036);
            float lid_tilt = (mood == 4) ? 0.28 : ((mood == 7) ? -0.10 : 0.06);
            float y_line = e.y - lid_y - lid_tilt * e.x;
            float lid_m = smoothstep(-0.003, 0.003, y_line) * aa_fill(d, sclera_r + 0.012);
            c = mix(c, base_skin, lid_m);
            c = mix(c, eye_ink, aa_band(y_line, 0.013) * aa_fill(d, sclera_r + 0.014));
        }
    }

    if (style_id == 1.0) {
        c = mix(c, base_skin * vec3(0.85, 0.62, 0.56), aa_fill(length((p + vec2(0.0, 0.092)) * vec2(0.95, 1.15)), 0.022));
    }

    // Crisp anti-aliased mouths
    if (mood == 2) {
        vec2 md = (p + vec2(0.0, 0.205)) * vec2(1.12, 0.90);
        float mr = length(md);
        c = mix(c, mouth_ink, aa_fill(mr, 0.074));
        c = mix(c, vec3(0.91, 0.29, 0.35), aa_fill(mr, 0.056) * smoothstep(-0.004, -0.020, md.y));
    } else if (mood == 1 || mood == 4 || (style_id == 4.0 && mood == 7)) {
        float mh = p.y + 0.172 - 0.14 * p.x;
        float w_max = (mood == 1) ? 0.136 : 0.122;
        float curve = 4.0 * sq(p.x) - 0.074;
        float w_m = 1.0 - smoothstep(w_max - 0.004, w_max + 0.004, q.x);
        float m_fill = w_m * smoothstep(0.018, 0.012, mh) * smoothstep(curve - 0.004, curve + 0.004, mh);
        float t_fill = (1.0 - smoothstep(w_max - 0.026, w_max - 0.018, q.x)) * smoothstep(-0.002, -0.008, mh) * smoothstep(curve + 0.022, curve + 0.028, mh);
        c = mix(c, mouth_ink, m_fill);
        c = mix(c, vec3(1.0), t_fill);
    } else if (mood == 7) {
        float sm = p.y + 0.190 - 0.24 * p.x;
        float xm = smoothstep(-0.074, -0.064, p.x) * (1.0 - smoothstep(0.098, 0.108, p.x));
        c = mix(c, mouth_ink, aa_band(sm - 2.4 * sq(p.x), 0.014) * xm);
    } else if (mood == 6 || mood == 8) {
        float fr = p.y + 0.214 + 3.2 * sq(q.x);
        c = mix(c, mouth_ink, aa_band(fr, 0.014) * (1.0 - smoothstep(0.084, 0.092, q.x)));
    } else if (mood == 3) {
        vec2 md = (p + vec2(0.0, 0.200)) * vec2(0.70, 1.15);
        float mr = length(md);
        c = mix(c, mouth_ink, aa_fill(mr, 0.066));
        float teeth = aa_fill(mr, 0.049) * step(0.007, abs(p.y + 0.200)) * step(0.009, mod(q.x + 0.025, 0.054));
        c = mix(c, vec3(0.98), teeth);
    } else {
        c = mix(c, mouth_ink, aa_band(p.y + 0.195 - 1.8 * sq(q.x), 0.013) * (1.0 - smoothstep(0.078, 0.086, q.x)));
    }

    return c;
}

vec3 draw_garment(int mat, int slot, float style_id) {
    vec3 body_col = u_palette[slot + 2];
    vec3 trim_col = u_palette[slot + 3];
    vec3 hat_col = u_palette[slot + 5];
    vec3 hair_col = u_palette[slot + 4];
    vec3 cream = vec3(0.99, 0.94, 0.78);
    vec3 navy = vec3(0.12, 0.15, 0.29);
    vec3 red = vec3(0.92, 0.12, 0.17);

    if (mat == 5) {
        if (style_id == 4.0) {
            // Alpine racing skier suit with crisp navy shoulders, cream chevron stripes & bib "77"
            vec3 c = red;
            float y = v_uv.y - 0.44 * abs(v_uv.x);
            if (y > 0.517) c = navy;
            c = mix(c, cream, aa_band(y - 0.546, 0.048));
            c = mix(c, cream, aa_band(y - 0.409, 0.014));
            if (v_uv.z > 0.0) c = mix(c, INK, aa_band(v_uv.x, 0.013));
            if (v_uv.y < 0.199) c = navy;
            if (v_uv.y < 0.056) c = red;
            if (v_uv.y > 0.858) c = vec3(1.0, 0.58, 0.08);
            // White racing bib "77" centered on chest!
            if (v_uv.z > 0.0 && abs(v_uv.x) < 0.228 && v_uv.y > 0.285 && v_uv.y < 0.815) {
                vec2 b = vec2(abs(v_uv.x), v_uv.y - 0.550);
                c = (max(b.x / 0.218, abs(b.y) / 0.256) > 0.94) ? red : cream;
                if (abs(b.y) > 0.200 && abs(b.y) < 0.220) c = red;
                if (abs(v_uv.x) < 0.165) {
                    vec2 d7 = vec2(mod(v_uv.x + 0.17, 0.17) - 0.085, v_uv.y - 0.550);
                    float seven = min(seg_dist(d7, vec2(-0.048, 0.095), vec2(0.048, 0.095)),
                                      seg_dist(d7, vec2(0.048, 0.095), vec2(-0.028, -0.105)));
                    c = mix(c, navy, aa_fill(seven, 0.024));
                }
            }
            c *= 0.96 + 0.04 * sin(v_uv.y * 92.0) * cos(v_uv.x * 78.0);
            return c;
        }
        vec3 c = body_col;
        if (style_id == 2.0) {
            if (v_uv.y < 0.18) c = mix(c, INK, 0.55);
            if (v_uv.y > 0.18 && v_uv.y < 0.24) c = vec3(0.18, 0.11, 0.10);
            if (v_uv.z > 0.05) {
                if (abs(v_uv.x) < 0.19 && v_uv.y > 0.22 && v_uv.y < 0.94) c = trim_col;
                c = mix(c, INK, aa_band(v_uv.x, 0.014) * float(v_uv.y > 0.22 && v_uv.y < 0.94));
                for (int row = 0; row < 4; row++) {
                    float ry = 0.34 + float(row) * 0.15;
                    c = mix(c, GOLD, aa_fill(length(vec2(abs(v_uv.x) - 0.09, v_uv.y - ry)), 0.025));
                }
                if (abs(v_uv.x) < 0.065 && abs(v_uv.y - 0.21) < 0.036) c = GOLD;
            }
        } else if (style_id == 1.0) {
            // Cozy hotel balcony guest teal sweater with cream chevron stripe & collar
            if (v_uv.y > 0.58 + 0.80 * abs(v_uv.x)) c = cream;
            if (v_uv.y < 0.19) c = navy;
            if (v_uv.y < 0.08) c = trim_col;
            if (v_uv.z > 0.05) {
                c = mix(c, INK, aa_band(v_uv.x, 0.012));
                c = mix(c, GOLD, aa_fill(length(vec2(v_uv.x - 0.16, v_uv.y - 0.72)), 0.048));
            }
        } else {
            if (v_uv.y < 0.16) c = mix(c, INK, 0.65);
            if (v_uv.y > 0.17 && v_uv.y < 0.22) c = trim_col;
            if (v_uv.z > 0.05) {
                c = mix(c, INK, aa_band(v_uv.x, 0.018) * float(v_uv.y > 0.18 && v_uv.y < 0.96));
                float btn = length(vec2(v_uv.x - 0.065, mod(v_uv.y + 0.05, 0.22) - 0.11));
                c = mix(c, GOLD, aa_fill(btn, 0.030) * float(v_uv.y > 0.25 && v_uv.y < 0.88));
                c = mix(c, trim_col, aa_fill(length(v_uv.xy - vec2(-0.145, 0.66)), 0.075));
            }
        }
        c *= 0.96 + 0.04 * sin(v_uv.y * 92.0) * cos(v_uv.x * 78.0);
        return c;
    }
    if (mat == 6) {
        if (style_id == 0.0 || style_id == 4.0) {
            float stripe = step(0.45, fract((v_uv.y - 0.16) * 7.2));
            vec3 c = mix(hat_col, cream, stripe * 0.88);
            c *= 0.94 + 0.06 * sin(atan(v_uv.x, v_uv.z) * 28.0);
            return c;
        }
        if (style_id == 2.0) {
            return hat_col * (0.94 + 0.06 * sin(atan(v_uv.x, v_uv.z) * 18.0));
        }
        return hair_col + vec3(0.16, 0.10, 0.07) * smoothstep(0.16, 0.45, v_uv.y) * smoothstep(0.10, 0.45, v_uv.z);
    }
    if (mat == 7) {
        if (style_id == 0.0 || style_id == 4.0) {
            vec3 c = mix(cream, hat_col, smoothstep(0.175, 0.185, v_uv.y) * (1.0 - smoothstep(0.245, 0.255, v_uv.y)));
            c *= 0.90 + 0.10 * sin(atan(v_uv.x, v_uv.z) * 32.0);
            // Tiny Alpine cross emblem on skier beanie cuff!
            if (style_id == 4.0 && v_uv.z > 0.25 && abs(v_uv.x) < 0.075 && abs(v_uv.y - 0.215) < 0.055) {
                c = red;
                if (abs(v_uv.x) < 0.017 || abs(v_uv.y - 0.215) < 0.014) c = cream;
            }
            return c;
        }
        if (style_id == 2.0) {
            vec3 c = hat_col * 0.72;
            if (v_uv.z > 0.22 && length(v_uv.xy - vec2(0.0, 0.26)) < 0.068) c = GOLD;
            if (v_uv.z > 0.24 && length(v_uv.xy - vec2(0.0, 0.26)) < 0.042) c = vec3(0.16, 0.42, 0.56);
            return c;
        }
        return hat_col;
    }
    if (mat == 12) {
        // Gold-and-cream striped skier scarf
        return mod(abs(v_uv.z), 0.26) < 0.065 ? cream : vec3(1.0, 0.56, 0.06);
    }
    if (style_id == 2.0) {
        return vec3(0.84, 0.14, 0.16) * (0.94 + 0.06 * sin((v_pos.x + v_pos.z) * 18.0));
    }
    float s = step(0.42, fract((v_pos.x + v_pos.y + v_pos.z) * 3.8));
    return mix(hat_col, cream, s * 0.82);
}

void main() {
    if (u_mirror > 0.5) {
        if (v_pos.y < 0.03) discard;
        if (v_mat == 3 && !gl_FrontFacing) discard;
    } else if (v_mat == 3 && gl_FrontFacing) discard;

    bool is_char_mat = (v_mat >= 4 && v_mat <= 7) || v_mat == 12 || v_mat == 15;
    int slot = is_char_mat ? 9 * int(round(v_seed)) : 0;
    float style_id = is_char_mat ? u_palette[slot].x : 0.0;
    int mood = is_char_mat ? int(round(u_palette[slot].y)) : 0;

    vec3 V = normalize(u_eye - v_pos);
    vec3 n = normalize(v_nrm);
    if (v_mat == 20 || v_mat == 21) {
        vec3 fn = normalize(cross(dFdx(v_pos), dFdy(v_pos)));
        n = (v_mat == 20) ? normalize(mix(fn, n, u_normal_blend)) : normalize(mix(fn, n, 0.40));
    }

    float dist = length(u_eye - v_pos);
    float nv = sat(dot(n, V));
    float nl = dot(n, u_light);
    float spec = pow(sat(dot(normalize(V + u_light), n)), 44.0);

    vec3 side_vec = u_light - V * dot(u_light, V);
    float sweep = dot(n, normalize(side_vec + vec3(0.0, 0.001, 0.0)));
    float kicker = smoothstep(0.02, 0.56, -sweep + 0.24 * n.y);
    float rim_band = kicker * (1.0 - smoothstep(0.30 + 0.06 * u_storm, 0.48 + 0.04 * u_storm, nv));

    vec3 edge_tint = mix(mix(vec3(0.84, 0.94, 1.18), vec3(1.36, 1.00, 0.58), u_dawn), vec3(0.45, 0.80, 1.50), u_storm);
    vec3 col = INK;
    float snow_shade = 0.0;

    if (u_trace) {
        color = vec4(0.0);
        if (v_mat == 4) {
            bool cheek = v_uv.y < -0.10 && v_uv.y > -0.84 && sweep < -0.35;
            float is_rim = float(cheek && nv > 0.17 && nv < 0.32);
            float is_inner = float(cheek && nv > 0.50 && nv < 0.74);
            color = vec4(u_palette[slot].z / 255.0, is_rim, is_inner, 1.0);
        }
        return;
    }

    if (v_mat == 3) {
        col = INK;
    } else if (v_mat < 20) {
        if (v_mat == 4) {
            col = draw_face(u_palette[slot + 1], slot, mood, style_id);
            float key_f = smoothstep(-0.48, 0.32, sweep + 0.06);
            vec3 shadow_t = mix(vec3(0.32, 0.33, 0.56), vec3(0.39, 0.30, 0.48), u_dawn);
#ifdef PEOPLE_DARK
            shadow_t = PEOPLE_DARK;
#endif
            vec3 key_t = mix(vec3(1.06, 1.01, 0.94), vec3(1.16, 0.99, 0.82), u_dawn);
            float brim_band = smoothstep(0.10, 0.46, v_uv.y + 0.04 * v_uv.x);
            float chin_band = smoothstep(0.18, 0.52, -v_uv.y);
            col *= mix(shadow_t, key_t, key_f)
                 * mix(vec3(1.0), vec3(0.72, 0.70, 0.88), brim_band * 0.52)
                 * mix(vec3(1.0), vec3(0.80, 0.78, 0.92), chin_band * 0.46);
            float sheen = pow(sat(dot(normalize(V + normalize(side_vec + vec3(0.0, 0.2, 0.0))), n)), 18.0);
            col += vec3(0.14, 0.14, 0.16) * sheen * key_f;
            col += vec3(0.079, 0.081, 0.123) * sat(-n.y) * col;
            col = mix(col, INK, 1.0 - smoothstep(0.044, 0.095, nv));
        } else if (v_mat == 5 || v_mat == 6 || v_mat == 7 || v_mat == 12 || v_mat == 15) {
            col = draw_garment(v_mat, slot, style_id);
#ifdef PEOPLE_DARK
            col *= mix(PEOPLE_DARK, vec3(1.12, 1.04, 0.95), smoothstep(-0.60, 0.42, sweep));
#else
            col *= mix(vec3(0.46, 0.44, 0.64), vec3(1.12, 1.04, 0.95), smoothstep(-0.60, 0.42, sweep));
#endif
        } else if (v_mat == 8) {
#ifdef HANDS_AND_SHOES
            col = (v_seed > 1.5) ? HANDS_AND_SHOES : LIMBS;
#else
            col = (v_seed > 1.5) ? vec3(0.24, 0.11, 0.14) : vec3(0.14, 0.12, 0.22);
#endif
            col = col * (0.85 + 0.22 * nl) + 0.16 * spec * GOLD;
        } else if (v_mat == 9) {
            // Curved red-and-gold racing skis!
            col = vec3(0.12, 0.15, 0.28);
            if (v_uv.y > 0.025) {
                col = vec3(0.92, 0.13, 0.17);
                if (abs(v_uv.x) < 0.015 || abs(v_uv.z - 0.86) < 0.04) col = vec3(0.99, 0.94, 0.78);
                if (abs(v_uv.x) > 0.068) col = GOLD;
            }
            col = col * (0.78 + 0.28 * nl) + 0.62 * spec;
        } else if (v_mat == 10) {
#ifdef HANDS_AND_SHOES
            col = HANDS_AND_SHOES * (0.80 + 0.28 * nl) + 0.12 * spec;
#else
            col = vec3(0.24, 0.11, 0.09) * (0.80 + 0.28 * nl) + 0.22 * spec * GOLD;
#endif
        } else if (v_mat == 11) {
#ifdef HANDS_AND_SHOES
            col = HANDS_AND_SHOES * (0.85 + 0.20 * nl);
#else
            col = vec3(0.92, 0.72, 0.32) * (0.85 + 0.20 * nl);
#endif
        } else if (v_mat == 13) {
            // Clean white ceramic coffee mug
            col = vec3(0.98, 0.96, 0.92) * (0.78 + 0.25 * nl) + 0.35 * spec;
        }
        col *= mix(vec3(1.0), vec3(1.04, 0.96, 0.88), u_dawn * 0.55);
        vec3 rim_base = mix(mix(vec3(1.26, 1.14, 0.88), vec3(1.50, 1.00, 0.48), u_dawn), vec3(0.55, 1.15, 1.75), u_storm);
        vec3 rim_face = mix(mix(vec3(1.56, 1.60, 1.82), vec3(1.86, 1.18, 0.54), u_dawn), vec3(0.58, 1.22, 1.88), u_storm);
        vec3 rim_col = (v_mat == 4) ? rim_face : rim_base;
        float rim_vis = (v_mat == 4) ? smoothstep(0.085, 0.165, nv) : 1.0;
        col = mix(col, rim_col, sat(u_rim_gain * rim_band * rim_vis * ((v_mat == 4) ? 0.86 : 0.68)));
    } else {
        vec2 st = (v_pos.xz + 0.45 * v_pos.yy) * 0.032;
        float a = textureLod(u_noise, st, 0.0).r;
        float grit = textureLod(u_noise, st * 5.1, 0.0).b - 0.5;

        float sh = 1.0;
        if (v_mat != 21 && v_mat != 43) {
            sh = pcf_shadow(u_shadow_static, u_solar * vec4(v_pos, 1.0), 0.00055, 0.0009);
            if (v_mat == 20 || v_mat == 24 || v_mat == 30 || v_mat == 44 || v_mat == 38 || v_mat == 32 || v_mat == 60 || v_mat == 61 || v_mat == 62 || v_mat >= 90) {
                float dyn = pcf_shadow(u_shadow_dynamic, u_local_sun * vec4(v_pos, 1.0), 0.0016, 0.0013);
                sh = min(sh, dyn);
            }
        }

        if (v_mat == 20 || v_mat == 24 || v_mat == 43) {
            vec3 cool = mix(vec3(0.42, 0.40, 0.68), vec3(0.36, 0.34, 0.62), u_dawn);
            float lit = smoothstep(-0.08, 0.48, nl);
            snow_shade = 1.0 - lit * sh;
            vec3 warm_snow = mix(vec3(1.10, 1.02, 0.90), vec3(1.18, 0.95, 0.76), u_dawn);
            col = mix(cool, warm_snow, mix(0.08, lit, sh));
            col += 0.07 * pow(1.0 - nv, 3.0) * edge_tint + 0.065 * (a - 0.5) + 0.055 * grit;
            if (v_mat == 20) {
                vec2 flow = vec2(v_pos.x + 0.56 * v_pos.z, v_pos.z) * vec2(0.032, 0.085);
                col -= vec3(0.075, 0.058, 0.025) * smoothstep(0.48, 0.84, textureLod(u_noise, flow * 0.42, 0.0).r);
                vec2 dp = v_pos.xz * 16.0;
                vec2 df = fract(dp) - 0.5;
                float g = hash21(floor(dp));
                float tw = pow(max(0.0, sin(g * 412.0 + u_sec * 3.0 + V.x * 8.0)), 6.0);
                float star = exp(-20.0 * dot(df, df));
                if (g > 0.89) col += star * (tw + 0.12) * 0.78 * (1.0 - smoothstep(4.0, 20.0, dist));
            }
        } else if (v_mat == 21 || v_mat == 25) {
            vec3 rock = mix(vec3(0.24, 0.27, 0.44), vec3(0.52, 0.52, 0.64), sat(nl + 0.26));
            vec3 cap = mix(vec3(0.48, 0.60, 0.86), vec3(1.12, 0.98, 0.86), smoothstep(-0.18, 0.62, nl));
            col = mix(rock, cap, smoothstep(0.38, 0.56, n.y + 0.42 * (a - 0.5) + grit * 0.30));
            if (v_mat == 25) col = mix(rock * 0.65, rock * 1.15, smoothstep(-0.2, 0.65, nl) * sh);
        } else if (v_mat == 22) {
            col = vec3(0.30, 0.17, 0.16) * (0.62 + 0.42 * nl) * (0.55 + 0.45 * sh);
        } else if (v_mat == 23) {
            col = mix(vec3(0.06, 0.16, 0.28), vec3(0.11, 0.42, 0.38), sat(nl + 0.22) * (0.45 + 0.55 * sh));
        } else if (v_mat == 26) {
            // Smooth trilinear-filtered coastal ocean (v_seed <= 0.5) & rooftop infinity pool (v_seed > 0.5)
            float is_pool = step(0.5, v_seed);
            vec2 wp = v_pos.xz * (is_pool > 0.5 ? 0.24 : 0.018);
            float w1 = texture(u_noise, wp + vec2(u_tm * 0.028, -u_tm * 0.018)).r;
            float w2 = texture(u_noise, wp * 1.75 - vec2(u_tm * 0.022, u_tm * 0.032)).r;
            float wave = w1 * 0.60 + w2 * 0.40;
            vec3 wn = normalize(n + vec3((w1 - 0.5) * 0.26, 0.0, (w2 - 0.5) * 0.26));
            float wspec = pow(sat(dot(normalize(V + u_light), wn)), 52.0);
            float fres = pow(1.0 - sat(dot(wn, V)), 3.0);
            vec3 deep_sea = mix(vec3(0.03, 0.22, 0.42), vec3(0.02, 0.09, 0.18), u_storm);
            vec3 shal_sea = mix(vec3(0.08, 0.54, 0.68), vec3(0.06, 0.22, 0.36), u_storm);
            vec3 pool_col = mix(vec3(0.08, 0.68, 0.84), vec3(0.32, 0.92, 0.98), wave);
            col = mix(mix(deep_sea, shal_sea, 0.32 + 0.68 * fres), pool_col, is_pool);
            float foam = smoothstep(0.68 - 0.08 * u_storm - 0.06 * is_pool, 0.88 - 0.04 * u_storm, wave);
            col = mix(col, vec3(0.92, 0.97, 1.00), foam * (0.20 + 0.28 * u_storm + 0.20 * is_pool));
            col += (0.72 * wspec + 0.16 * fres * edge_tint) * (1.0 - 0.42 * u_storm);
        } else if (v_mat == 27) {
            // Sleek AA coastal skyscraper curtain-wall glass; v_seed > 0.45 uses local curved UVs for bending towers
            float gx = (v_seed > 0.45) ? (v_uv.x * 0.42) : ((v_pos.x + v_pos.z) * 0.42);
            float gy = (v_seed > 0.45) ? (v_uv.y * 0.28) : (v_pos.y * 0.28);
            float mul_x = 1.0 - smoothstep(0.0, max(fwidth(gx), 0.032), 0.45 - abs(fract(gx) - 0.5));
            float mul_y = 1.0 - smoothstep(0.0, max(fwidth(gy), 0.028), 0.45 - abs(fract(gy) - 0.5));
            float fres = pow(1.0 - nv, 2.2);
            vec3 sky_r = mix(vec3(0.18, 0.56, 0.92), vec3(0.12, 0.28, 0.48), u_storm);
            vec3 base_g = mix(vec3(0.05, 0.24, 0.48), vec3(0.03, 0.12, 0.26), u_storm);
            float room_rnd = hash21(floor(vec2(gx, gy)));
            float lit_room = step(0.60, room_rnd) * smoothstep(0.14, 0.86, fract(gy));
            col = mix(base_g, sky_r, 0.34 + 0.58 * fres);
            col = mix(col, vec3(1.08, 0.78, 0.32) * (0.76 + 0.24 * fract(gy)), lit_room * (0.24 + 0.48 * u_storm + 0.26 * u_dawn));
            col += 0.56 * spec;
            col = mix(col, vec3(0.09, 0.14, 0.24), max(mul_x, mul_y) * 0.84);
        } else if (v_mat == 28) {
            // Striped resort umbrellas & coastal shuttle bus accents keyed by v_seed
            float stripe = step(0.5, fract((v_uv.x + v_uv.z) * 3.5 + v_seed * 2.0));
            vec3 accent = (v_seed < 0.35) ? vec3(0.92, 0.20, 0.20)
                        : ((v_seed < 0.68) ? vec3(0.05, 0.66, 0.64) : vec3(0.98, 0.68, 0.10));
            col = mix(vec3(0.99, 0.96, 0.88), accent, stripe);
            col *= mix(vec3(0.42, 0.40, 0.62), vec3(1.16, 1.06, 0.94), smoothstep(-0.20, 0.62, nl) * sh);
        } else if (v_mat == 29) {
            if (v_seed < 0.35) {
                // Electric glowing cyan 3D physics wind arrows
                col = vec3(0.08, 0.86, 1.12) * (0.86 + 0.28 * nl) + 0.38 * spec;
            } else if (v_seed < 0.70) {
                // Saturated cobalt transit bus upholstery fabric
                float weave = 0.93 + 0.07 * sin(v_pos.x * 42.0) * cos(v_pos.z * 42.0);
                col = vec3(0.10, 0.32, 0.72) * weave * mix(vec3(0.55, 0.55, 0.74), vec3(1.15, 1.08, 0.98), smoothstep(-0.25, 0.65, nl));
            } else {
                // Warm terracotta/ochre brick facade with crisp white-framed multi-pane windows
                float bx = (abs(n.x) > 0.5 ? v_pos.z : v_pos.x) * 0.34;
                float by = v_pos.y * 0.26;
                float tone = fract(v_seed * 13.7);
                vec3 brick = mix(vec3(0.68, 0.24, 0.16), vec3(0.84, 0.44, 0.20), tone);
                float course = step(0.46, abs(fract(v_pos.y * 2.2) - 0.5)) + step(0.46, abs(fract(bx * 5.0 + 0.5 * mod(floor(v_pos.y * 2.2), 2.0)) - 0.5));
                brick *= mix(0.95, 0.78, sat(course) * 0.45);
                vec2 wf = fract(vec2(bx, by)) - 0.5;
                float in_win = step(abs(wf.x), 0.28) * step(abs(wf.y), 0.32);
                float in_pane = step(abs(wf.x), 0.22) * step(abs(wf.y), 0.26);
                float cross_bar = step(abs(wf.x), 0.024) + step(abs(wf.y - 0.02), 0.024);
                vec3 glass_c = mix(vec3(0.14, 0.32, 0.52), vec3(1.06, 0.76, 0.34), step(0.55, hash21(floor(vec2(bx, by)))) * (0.28 + 0.62 * u_storm + 0.32 * u_dawn));
                col = brick;
                col = mix(col, vec3(0.98, 0.96, 0.90), in_win);
                col = mix(col, glass_c, in_pane * (1.0 - sat(cross_bar)));
                col *= mix(vec3(0.42, 0.36, 0.58), vec3(1.18, 1.04, 0.90), smoothstep(-0.20, 0.62, nl) * sh);
            }
        } else if (v_mat == 30) {
            // Warm terracotta herringbone brick plaza paving with deep cool plum-violet shadows
            vec2 bp = v_pos.xz * 1.45;
            vec2 cell = floor(bp);
            vec2 f = fract(bp);
            float alt = mod(cell.x + cell.y, 2.0);
            vec2 uv_b = (alt > 0.5) ? vec2(f.x * 2.0, f.y) : vec2(f.y * 2.0, f.x);
            vec2 bf = abs(fract(uv_b) - 0.5);
            float mortar = smoothstep(0.42, 0.49, max(bf.x, bf.y));
            float h_tile = hash21(cell * 2.0 + floor(uv_b));
            vec3 brick_p = mix(vec3(0.58, 0.26, 0.20), vec3(0.78, 0.40, 0.28), h_tile * 0.72 + 0.28 * a);
            brick_p = mix(brick_p, vec3(0.28, 0.16, 0.18), mortar * 0.58);
            col = brick_p * mix(vec3(0.36, 0.28, 0.54), vec3(1.18, 1.02, 0.86), (0.18 + 0.82 * smoothstep(-0.14, 0.60, nl)) * sh);
        } else if (v_mat == 31) {
            col = vec3(0.98, 0.91, 0.76) * mix(vec3(0.44, 0.38, 0.58), vec3(1.20, 1.04, 0.86), smoothstep(-0.15, 0.62, nl) * sh);
        } else if (v_mat == 32) {
            vec3 red_w = vec3(0.66, 0.12, 0.16) * (0.92 + 0.08 * sin(v_pos.x * 38.0 + v_pos.y * 18.0) + 0.06 * a);
            col = red_w * mix(vec3(0.42, 0.34, 0.52), vec3(1.18, 1.04, 0.90), (0.20 + 0.80 * smoothstep(-0.15, 0.62, nl)) * sh) + 0.16 * spec * GOLD;
        } else if (v_mat == 34) {
            col = mix(vec3(0.28, 0.18, 0.26), vec3(1.06, 0.64, 0.24), sat(0.55 - v_uv.y * 0.30));
            col += vec3(1.24, 0.68, 0.16) * (0.72 + 0.26 * u_dawn);
        } else if (v_mat == 37) {
            col = draw_clock_face(v_uv.xy) * mix(vec3(0.55, 0.48, 0.64), vec3(1.16, 1.06, 0.94), smoothstep(-0.22, 0.55, nl));
        } else if (v_mat == 38) {
            vec2 tile = vec2(atan(v_pos.x, v_pos.z) * 4.5 + v_pos.x * 0.25, v_pos.y * 2.2);
            tile.x += 0.5 * mod(floor(tile.y), 2.0);
            vec2 r = abs(fract(tile) - 0.5);
            vec3 stone = mix(vec3(0.54, 0.38, 0.30), vec3(0.90, 0.70, 0.48), hash21(floor(tile)) * 0.65 + 0.35 * a);
            stone = mix(stone, vec3(0.96, 0.86, 0.72), smoothstep(0.43, 0.49, max(r.x, r.y)) * 0.38);
            col = stone * mix(vec3(0.42, 0.35, 0.54), vec3(1.20, 1.04, 0.86), (0.20 + 0.80 * smoothstep(-0.15, 0.64, nl)) * sh);
        } else if (v_mat == 42) {
            col = vec3(0.92, 1.12, 1.32) * (0.76 + 0.36 * spec);
        } else if (v_mat == 44) {
            float g = v_pos.y + 0.08 * v_pos.z + 0.04 * a;
            float seam = 1.0;
            if (abs(n.y) > 0.70) {
                g = v_pos.z * 1.15 + 0.05 * a;
                seam = 0.80 + 0.20 * smoothstep(0.02, 0.09, abs(fract(v_pos.x * 2.4) - 0.5));
            }
            vec3 wood = mix(vec3(0.24, 0.10, 0.07), vec3(0.62, 0.34, 0.16), 0.28 + 0.38 * v_seed + 0.28 * a);
            wood *= (0.93 + 0.07 * sin(g * 54.0)) * seam;
            col = wood * mix(vec3(0.40, 0.34, 0.52), vec3(1.18, 1.04, 0.88), (0.20 + 0.80 * smoothstep(-0.16, 0.62, nl)) * sh);
        } else if (v_mat == 45) {
            col = vec3(0.14, 0.15, 0.24) * (0.65 + 0.45 * nl) + 0.32 * spec;
        } else if (v_mat == 46) {
            col = mix(vec3(1.22, 0.38, 0.06), vec3(1.68, 0.94, 0.22), sat(0.25 + v_uv.y * 0.50));
        } else if (v_mat == 50) {
            // Multi-band marquee sign texture sampled from u_signs (row selected by v_seed)
            float s_cnt = max(1.0, u_sign_count);
            float s_row = clamp(floor(v_seed + 0.5), 0.0, s_cnt - 1.0);
            vec2 suv = vec2(v_uv.x + 0.5, (s_row + (0.5 - v_uv.y)) / s_cnt);
            float txt = texture(u_signs, suv).r;
            vec3 bg_sign = (s_row < 0.5) ? vec3(0.32, 0.08, 0.12)
                         : ((s_row < 1.5) ? vec3(0.05, 0.22, 0.38)
                         : ((s_row < 2.5) ? vec3(0.66, 0.06, 0.08)
                         : ((s_row < 3.5) ? vec3(0.05, 0.16, 0.38) : vec3(0.07, 0.10, 0.20))));
            col = mix(bg_sign, vec3(1.00, 0.94, 0.72), txt) + vec3(0.46, 0.36, 0.14) * txt;
        } else if (v_mat == 52) {
            col = vec3(2.8, 1.95, 0.72);
        } else if (v_mat == 48) {
            col = mix(vec3(0.30, 0.11, 0.04), vec3(0.94, 0.56, 0.12), smoothstep(-0.55, 0.62, nl));
            col += 0.30 * GOLD * smoothstep(0.76, 0.94, n.y) + 0.85 * spec;
            if (nv < 0.175) col = INK;
        } else if (v_mat == 60) {
            // Painterly 4x4 PBR Material Atlas (bump height, roughness, micro-AO, metallic)
            int tid = clamp(int(round(v_seed)), 0, 15);
            vec2 t_org = vec2(float(tid % 4), float(tid / 4)) * 0.25;
            vec2 raw_uv = (v_uv.z > 0.5)
                        ? v_uv.xy
                        : ((abs(n.y) > 0.72) ? (v_pos.xz * 0.38) : ((abs(n.x) > 0.72) ? (v_pos.zy * 0.38) : (v_pos.xy * 0.38)));
            vec2 tile_uv = t_org + 0.005 + 0.240 * fract(raw_uv);
            vec2 dux = dFdx(raw_uv) * 0.240;
            vec2 duy = dFdy(raw_uv) * 0.240;
            vec3 alb = textureGrad(u_tex_atlas, tile_uv, dux, duy).rgb;
            vec4 srf = textureGrad(u_bump_atlas, tile_uv, dux, duy);

            vec3 dpdx = dFdx(v_pos);
            vec3 dpdy = dFdy(v_pos);
            float dhdx = dFdx(srf.r);
            float dhdy = dFdy(srf.r);
            vec3 r1 = cross(dpdy, n);
            vec3 r2 = cross(n, dpdx);
            float det = dot(dpdx, r1);
            vec3 b_grad = (abs(det) > 1e-6) ? ((r1 * dhdx + r2 * dhdy) / det) : vec3(0.0);
            float b_len = length(b_grad);
            if (b_len > 6.0) b_grad *= (6.0 / b_len);
            vec3 n_pbr = normalize(n - b_grad * 0.055);

            float rough = clamp(srf.g, 0.10, 0.95);
            float mao = mix(0.42, 1.0, srf.b);
            float met = srf.a;
            float nl_p = dot(n_pbr, u_light);
            float diff_lit = smoothstep(-0.18, 0.62, nl_p) * sh;
            vec3 cool_fill = mix(vec3(0.32, 0.36, 0.56), vec3(0.24, 0.28, 0.48), u_storm);
            vec3 warm_sun = mix(vec3(1.18, 1.04, 0.90), vec3(1.26, 0.96, 0.72), u_dawn);
            float nh_p = sat(dot(normalize(V + u_light), n_pbr));
            float p_spec = pow(nh_p, mix(96.0, 10.0, rough)) * mix(0.85, 0.08, rough) * (0.28 + 0.72 * sh);
            vec3 spec_tint = mix(vec3(1.0), alb * 1.15, met);
            float fres_p = pow(1.0 - sat(dot(n_pbr, V)), 3.2) * mix(0.14, 0.44, 1.0 - rough);
            float bounce_up = sat(-n_pbr.y) * 0.16;

            col = alb * (mix(cool_fill, warm_sun, 0.14 + 0.86 * diff_lit) + vec3(0.48, 0.42, 0.48) * bounce_up) * mao;
            col += spec_tint * p_spec * mix(warm_sun, vec3(0.75, 0.88, 1.12), u_storm * 0.55);
            col += edge_tint * fres_p * (0.45 + 0.55 * (1.0 - rough));
            if (tid == 8) {
                col = mix(col * 0.68, mix(vec3(0.09, 0.16, 0.36), vec3(0.96, 0.48, 0.18), u_dawn * 0.65), 0.32 + 0.44 * fres_p);
                col += vec3(1.0, 0.86, 0.66) * p_spec * 0.95;
            } else if (tid == 12) {
                col += vec3(0.22, 0.42, 0.62) * fres_p + 0.35 * p_spec;
            }
        } else if (v_mat == 61) {
            // Crisp full-color RGBA vintage decal / poster / gauge / plaque atlas
            int did = clamp(int(round(v_seed)), 0, 15);
            vec2 d_org = vec2(float(did % 4), float(did / 4)) * 0.25;
            vec2 duv = d_org + 0.006 + 0.238 * clamp(vec2(v_uv.x, 1.0 - v_uv.y), 0.0, 1.0);
            vec4 dcol = texture(u_decals, duv);
            if (dcol.a < 0.08) discard;
            vec3 d_light = mix(vec3(0.44, 0.42, 0.60), mix(vec3(1.14, 1.04, 0.94), vec3(1.22, 1.00, 0.80), u_dawn), 0.22 + 0.78 * smoothstep(-0.22, 0.58, nl) * sh);
            col = dcol.rgb * d_light + 0.10 * spec * (0.3 + 0.7 * sh);
        } else if (v_mat == 62) {
            // 3D Illustrated Diorama Mode: pure gouache art plates, shadow-receiving folded rooms, shadow-casting standees
            int did = clamp(int(round(v_seed)), 0, 15);
            vec2 d_org = vec2(float(did % 4), float(did / 4)) * 0.25;
            vec2 duv = d_org + 0.004 + 0.242 * clamp(vec2(v_uv.x, 1.0 - v_uv.y), 0.0, 1.0);
            vec4 dcol = texture(u_decals, duv);
            if (dcol.a < 0.10) discard;
            if (v_uv.z <= 1.5) {
                col = dcol.rgb;
            } else if (v_uv.z <= 2.5) {
                col = dcol.rgb * mix(vec3(0.42, 0.48, 0.68), vec3(1.00, 0.99, 0.97), sh);
            } else {
                col = dcol.rgb * mix(vec3(0.76, 0.80, 0.90), vec3(1.01, 1.00, 0.98), sh);
            }
        } else {
            col = vec3(0.7, 0.7, 0.75) * (0.5 + 0.5 * nl);
        }
        g_uv = v_uv;
        g_seed = v_seed;
        g_shadow = sh;
        g_dist = dist;
        g_screen = gl_FragCoord.xy * u_frag_texel;
        paint(col, v_mat, v_pos, n, nl, a, grit);
    }

    float r_b = length(v_pos - u_burst);
    float spill = u_flash * exp(-r_b * 0.26) * (0.68 + 0.55 * sat(dot(n, normalize(u_burst - v_pos + vec3(0.0, 0.001, 0.0)))));
    col += vec3(1.85, 0.88, 0.20) * spill * ((v_mat == 3) ? 0.03 : (v_mat == 4 ? 0.26 : ((v_mat < 20) ? 0.30 : 0.65)));

    // Local warm practical point lights (headlights, depot lanterns, forge glow)
    for (int li = 0; li < u_pt_count; li++) {
        vec3 lv = u_pt_pos[li] - v_pos;
        float ld = length(lv);
        float rad = max(0.5, u_pt_rad[li]);
        if (ld < rad) {
            vec3 ldir = lv / max(1e-4, ld);
            float att = sq(1.0 - ld / rad) / (1.0 + 0.22 * ld * ld);
            float ldiff = 0.25 + 0.75 * sat(dot(n, ldir));
            float lspec = pow(sat(dot(normalize(V + ldir), n)), 28.0) * 0.35;
            float scale_l = (v_mat == 3) ? 0.04 : ((v_mat == 4) ? 0.35 : 0.85);
            col += u_pt_col[li] * att * (ldiff + lspec) * scale_l;
        }
    }

    if ((v_mat == 20 || v_mat == 30 || v_mat == 44 || v_mat == 38 || v_mat >= 90) && n.y > 0.55 && dist < 80.0) {
        float occ = 0.0;
        for (int i = 0; i < u_pad_count; i++) {
            vec3 a = u_pads[2 * i];
            vec3 d = u_pads[2 * i + 1] - a;
            vec3 delta = v_pos - a;
            if (dot(delta, delta) > 6.0) continue;
            delta -= d * sat(dot(delta, d) / max(0.001, dot(d, d)));
            float r2 = dot(delta, delta) + 2.2 * sq(delta.y);
            occ = max(occ, 0.52 * exp(-r2 * 56.0) + 0.30 * exp(-r2 * 9.5));
        }
        col *= 1.0 - vec3(0.72, 0.68, 0.42) * occ;
    }

    float fog = 1.0 - exp(-mix(0.0110, 0.0024, u_wide) * u_fog_scale * max(0.0, dist - 7.5));
    if (v_mat == 21) fog = (0.34 + 0.36 * smoothstep(54.0, 150.0, dist)) * u_fog_scale;
    vec3 haze = mix(mix(AIR_DAY, vec3(0.96, 0.72, 0.66), u_dawn * 0.68), vec3(0.16, 0.26, 0.48), u_storm);
    haze = mix(haze, vec3(0.58, 0.58, 0.86), snow_shade * 0.62);
    col = mix(col, haze, fog);

    color = (u_glass_pass > 0.5) ? vec4(col, clamp(g_alpha, 0.0, 1.0)) : vec4(col, dist);
}
