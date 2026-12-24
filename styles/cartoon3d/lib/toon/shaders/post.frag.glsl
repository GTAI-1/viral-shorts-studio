in vec2 uv;
out vec4 color;

uniform sampler2D u_color_buf;
uniform float u_focus;
uniform float u_blur;
uniform float u_weight;
uniform vec2 u_texel;

void main() {
    vec4 center = textureLod(u_color_buf, uv, 0.0);
    vec3 c = center.rgb;
    float depth = max(0.05, center.a);

    // 16-tap golden-angle bokeh Depth of Field locked to camera aim distance
    float dof_cap = (u_dof_gain > 1.01) ? 0.036 : 0.019;
    float R = u_blur * min(dof_cap, 0.0062 * max(1.0, u_dof_gain) * abs(1.0 - u_focus / depth)) * (1.0 - u_dof_soft);
    vec2 bokeh = vec2(1.777778, 1.0) * R;
    vec2 rotv = vec2(0.761, 0.649);
    if (R > 0.00055) {
        float sum = 1.0;
        for (int i = 0; i < 16; i++) {
            rotv = mat2(-0.73737, 0.67549, -0.67549, -0.73737) * rotv;
            vec2 o = rotv * sqrt((float(i) + 0.5) / 16.0) * bokeh;
            vec4 s = textureLod(u_color_buf, uv + o, max(0.0, log2(R / u_texel.y * 0.42 + 0.01)));
            float w = mix(0.06, 1.0, smoothstep(0.85, 0.98, s.a / depth)) * (1.0 + dot(s.rgb, s.rgb) * 0.55);
            c += s.rgb * w;
            sum += w;
        }
        c /= sum;
    }

    // 12-tap short depth-limited ambient occlusion (scaled smoothly by u_ao_gain)
    float occ = 0.0;
    float ao_amt = sat(u_ao_gain - 1.0);
    if (depth < 65.0) {
        float ao_step = mix(1.45, 2.25, ao_amt);
        float ao_fade = mix(0.62, 1.15, ao_amt);
        for (int i = 0; i < 12; i++) {
            rotv = mat2(-0.73737, 0.67549, -0.67549, -0.73737) * rotv;
            vec2 off = rotv * u_texel * (3.0 + float(i) * ao_step);
            float dz = depth - textureLod(u_color_buf, uv + off, 0.0).a;
            float radius = depth * u_lens * length(off) * 2.0;
            occ += smoothstep(0.32, 1.85, dz / max(0.001, radius)) * (1.0 - smoothstep(0.11, ao_fade, dz));
        }
        c *= 1.0 - min(vec3(0.72), vec3(0.30, 0.27, 0.21) * u_ao_gain) * (occ / 12.0);
    }

    // Multi-mip warm bloom
    vec3 bloom = vec3(0.0);
    for (int i = 2; i <= 6; i++) {
        vec3 glow = textureLod(u_color_buf, uv, float(i)).rgb;
        bloom += max(vec3(0.0), glow - u_bloom_thresh) * 0.058;
        bloom += vec3(1.0, 0.48, 0.12) * max(0.0, glow.r - (u_bloom_thresh + 0.39)) * 0.16;
    }
    c += bloom * vec3(1.0, 0.94, 0.86);

    // Subtle dawn sun halo & light shafts
    vec3 d = cam_ray(uv);
    float l = length(d - u_light);
    c += GOLD * (0.11 * exp(-l * 5.0) + 0.07 * exp(-abs(d.y - u_light.y) * 90.0 - l * 4.0));
    if (u_dawn > 0.5 && depth > 3.0) {
        float shafts = 0.0;
        vec3 ls = transpose(u_basis) * u_light;
        vec2 shift = normalize(ls.xy + vec2(0.001, 0.0)) * vec2(0.18, 0.10);
        for (int i = 1; i <= 10; i++) {
            vec2 sp = uv + shift * (float(i) / 10.0);
            vec4 mask = textureLod(u_color_buf, sp, 3.0);
            shafts += smoothstep(0.82, 1.08, mask.r) * smoothstep(14.0, 52.0, mask.a);
        }
        c += vec3(1.0, 0.72, 0.39) * shafts * 0.009 * smoothstep(3.0, 18.0, depth) * smoothstep(-0.5, 0.6, -ls.z);
    }

    c += u_flash * GOLD * 0.022;
    c += u_dawn * vec3(1.0, 0.48, 0.16) * 0.095 * exp(-abs(d.y - 0.05) * 4.0);

    // Opt-in screen-space comic architectural ink outlines (off unless u_ink_edge is set)
    if (u_ink_edge > 0.01 && depth < 90.0) {
        vec2 jit = (ntex(uv * 24.0) - 0.5) * u_texel * 0.36;
        vec2 step_uv = u_texel * 1.45;
        float dL = max(0.05, textureLod(u_color_buf, uv - vec2(step_uv.x, 0.0) + jit, 0.0).a);
        float dR = max(0.05, textureLod(u_color_buf, uv + vec2(step_uv.x, 0.0) + jit, 0.0).a);
        float dU = max(0.05, textureLod(u_color_buf, uv + vec2(0.0, step_uv.y) + jit, 0.0).a);
        float dD = max(0.05, textureLod(u_color_buf, uv - vec2(0.0, step_uv.y) + jit, 0.0).a);
        float inv_d = 1.0 / max(0.35, depth);
        float d_diff = max(abs(dL - dR), abs(dU - dD)) * inv_d;
        float d_lap = abs(dL + dR + dU + dD - 4.0 * depth) * inv_d;
        float edge = clamp(smoothstep(0.042, 0.095, d_diff) + 0.85 * smoothstep(0.018, 0.048, d_lap), 0.0, 1.0);
        edge *= u_ink_edge * (1.0 - smoothstep(24.0, 68.0, depth)) * (1.0 - smoothstep(0.0035, 0.013, R));
        c = mix(c, vec3(0.055, 0.050, 0.075), edge);
    }

    // Punchy contrast, saturation & soft shoulder highlight compression
    c = (c - 0.44) * (1.06 * u_grade_contrast) + 0.44;
    float lum = dot(c, vec3(0.2126, 0.7152, 0.0722));
    c = mix(vec3(lum), c, u_grade_sat);
    c += vec3(0.012, 0.018, 0.038) * (1.0 - smoothstep(0.10, 0.40, c.r));
    c = min(c, vec3(0.89)) + 0.13 * (1.0 - exp(-max(c - 0.89, 0.0) * 7.5));

    // Gentle vignette & fine dither grain
    vec2 m = (uv - 0.5) * vec2(1.22, 1.0);
    c *= 1.0 - 0.28 * pow(dot(m, m), 1.5);
    c += (hash21(gl_FragCoord.xy + fract(u_tm) * 111.0) - 0.5) * 0.012;

    color = vec4(max(c, vec3(0.0)), 1.0) * u_weight;
}
