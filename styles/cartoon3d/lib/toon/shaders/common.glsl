#version 330 core

uniform mat4 u_vp;
uniform mat4 u_solar;
uniform mat4 u_local_sun;
uniform mat3 u_basis;
uniform vec3 u_eye;
uniform float u_lens;
uniform float u_tm;
uniform float u_sec;
uniform float u_dawn;
uniform float u_storm;
uniform float u_flash;
uniform float u_wide;
uniform vec3 u_light;
uniform vec3 u_burst;
uniform float u_rim_gain;
uniform float u_normal_blend;
uniform float u_glint;
uniform float u_fog_scale;
uniform float u_grade_sat;
uniform float u_grade_contrast;
uniform float u_bloom_thresh;
uniform float u_vivid_sky;
uniform float u_dof_gain;
uniform float u_ao_gain;
uniform float u_ink_edge;
uniform vec3 u_pt_pos[8];
uniform vec3 u_pt_col[8];
uniform float u_pt_rad[8];
uniform int u_pt_count;
uniform sampler2D u_noise;
uniform sampler2D u_signs;
uniform sampler2D u_tex_atlas;
uniform sampler2D u_bump_atlas;
uniform sampler2D u_decals;
uniform float u_sign_count;
uniform sampler2DShadow u_shadow_static;
uniform sampler2DShadow u_shadow_dynamic;
// Opt-in extras (all default to off): planar street mirror + moon disc
uniform float u_mirror;
uniform sampler2D u_reflect;
uniform vec4 u_moon;
uniform float u_dof_soft;

const vec3 AIR_DAY = vec3(0.76, 0.87, 1.00);
const vec3 GOLD = vec3(1.00, 0.82, 0.50);
const vec3 INK = vec3(0.11, 0.07, 0.14);

float sat(float x) { return clamp(x, 0.0, 1.0); }
float sq(float x) { return x * x; }

vec3 cam_ray(vec2 uv) {
    return normalize(u_basis * vec3((uv * 2.0 - 1.0) * vec2(0.5625, 1.0) * u_lens, -1.0));
}

float ntex(vec2 p) { return textureLod(u_noise, p, 0.0).r; }

float hash21(vec2 p) {
    vec3 q = fract(p.xyx * 0.1031);
    q += dot(q, q.yzx + 33.33);
    return fract((q.x + q.y) * q.z);
}

vec3 eval_sky(vec3 d) {
    float h = d.y;
    if (u_vivid_sky > 2.5) {
        // Cream paper sky with slowly turning mustard sunbeams
        vec3 cream = vec3(0.955, 0.928, 0.875);
        vec3 horizon = vec3(0.920, 0.862, 0.755);
        vec3 zenith = vec3(0.895, 0.858, 0.785);
        vec3 col = mix(horizon, cream, smoothstep(-0.04, 0.22, h));
        col = mix(col, zenith, smoothstep(0.32, 0.92, h));
        // Radiating graphic Bauhaus sunbeams rising behind the +Z skyline horizon
        vec3 sref = normalize(vec3(0.30, 0.14, 0.94));
        vec3 r_axis = normalize(cross(vec3(0.0, 1.0, 0.0), sref));
        vec3 u_axis = cross(sref, r_axis);
        vec2 sd = vec2(dot(d, r_axis), dot(d, u_axis));
        float ang = atan(sd.y, sd.x) + u_tm * 0.025;
        float rays = smoothstep(-0.02, 0.02, sin(ang * 8.0));
        float ray_mask = smoothstep(-0.02, 0.10, h) * smoothstep(0.05, 0.55, abs(dot(d, sref)));
        vec3 mustard = vec3(0.905, 0.665, 0.185);
        col = mix(col, mustard, rays * ray_mask * 0.48);
        // Subtle geometric pale clouds & dry-brush paper tooth
        vec2 cp = d.xz / max(h, 0.10);
        float c = ntex(cp * 0.075 + u_tm * 0.0012);
        col = mix(col, vec3(0.985, 0.968, 0.935), smoothstep(0.57, 0.63, c) * smoothstep(0.04, 0.22, h) * 0.42);
        float tooth = (ntex(d.xy * 18.0 + d.z * 9.0) - 0.5) * 0.045;
        return clamp(col + tooth, 0.0, 1.05);
    }
    if (u_vivid_sky > 1.5) {
        // Starry Manhattan Night Sky (crisp indigo zenith, warm skyline horizon glow & twinkling stars)
        vec3 col = mix(vec3(0.085, 0.095, 0.175), vec3(0.032, 0.056, 0.145), smoothstep(-0.02, 0.36, h));
        col = mix(col, vec3(0.016, 0.028, 0.082), smoothstep(0.32, 0.90, h));
        vec2 cp = d.xz / max(h, 0.075);
        float c = ntex(cp * 0.085 + u_tm * 0.0018) * 0.65 + ntex(cp * 0.19 - u_tm * 0.0008) * 0.35;
        col = mix(col, vec3(0.09, 0.11, 0.22), smoothstep(0.56, 0.72, c) * smoothstep(0.04, 0.22, h) * 0.45);
        if (h > 0.06) {
            vec2 sp = floor((d.xz / max(h + 0.18, 0.12)) * 92.0);
            float sh = hash21(sp);
            vec2 sf = fract((d.xz / max(h + 0.18, 0.12)) * 92.0) - 0.5;
            float star = step(0.986, sh) * smoothstep(0.34, 0.04, length(sf)) * smoothstep(0.06, 0.22, h);
            float tw = 0.68 + 0.32 * sin(u_tm * 3.4 + sh * 90.0);
            col += mix(vec3(0.78, 0.88, 1.00), vec3(1.00, 0.92, 0.74), fract(sh * 17.3)) * star * tw * 1.15;
        }
        if (u_moon.w > 0.0) {
            // Big cratered moon with a soft halo and lit cloud edges (opt-in through u_moon)
            vec3 md = normalize(u_moon.xyz);
            float ml = length(d - md);
            vec3 mr = normalize(cross(vec3(0.0, 1.0, 0.0), md));
            vec2 mq = vec2(dot(d, mr), dot(d, cross(md, mr))) / u_moon.w;
            float crater = ntex(mq * 0.055 + 0.31) * 0.62 + ntex(mq * 0.14 + 0.7) * 0.38;
            vec3 disc = mix(vec3(0.80, 0.72, 0.56), vec3(1.05, 0.98, 0.80), smoothstep(0.38, 0.60, crater));
            disc *= 0.90 + 0.10 * sqrt(max(0.0, 1.0 - dot(mq, mq)));
            col += vec3(0.30, 0.36, 0.56) * (0.62 * exp(-ml * 4.2) + 0.55 * exp(-ml * 13.0));
            col += vec3(0.20, 0.23, 0.34) * smoothstep(0.52, 0.66, c) * exp(-ml * 3.0) * smoothstep(0.02, 0.14, h);
            col = mix(col, disc, 1.0 - smoothstep(u_moon.w * 0.985, u_moon.w * 1.015, ml));
        }
        return col;
    }
    if (u_vivid_sky > 0.5) {
        vec3 col = mix(vec3(0.54, 0.78, 0.99), vec3(0.14, 0.48, 0.94), smoothstep(-0.02, 0.38, h));
        col = mix(col, vec3(0.08, 0.30, 0.78), smoothstep(0.32, 0.92, h));
        vec2 cp = d.xz / max(h, 0.06);
        float c = ntex(cp * 0.092 + u_tm * 0.0022) * 0.65
                + ntex(cp * 0.20 - u_tm * 0.0010) * 0.25
                + ntex(cp * 0.44) * 0.10;
        vec3 cloud_col = mix(vec3(0.76, 0.84, 0.96), vec3(1.06, 1.04, 1.00), smoothstep(0.52, 0.64, c));
        col = mix(col, cloud_col, smoothstep(0.52, 0.58, c) * smoothstep(0.02, 0.16, h) * 0.90);
        float l = length(d - u_light);
        vec3 sun_glow = GOLD * (0.16 * exp(-l * 3.0) + 0.72 * exp(-l * 10.0) + 1.25 * (1.0 - smoothstep(0.048, 0.056, l)));
        return col + (1.0 - u_storm) * sun_glow;
    }
    vec3 col = mix(vec3(0.95, 0.90, 0.98), vec3(0.32, 0.56, 0.92), smoothstep(-0.04, 0.42, h));
    col = mix(col, vec3(0.14, 0.24, 0.62), smoothstep(0.30, 0.95, h));

    vec2 cp = d.xz / max(h, 0.055);
    float c = ntex(cp * 0.095 + u_tm * 0.0020) * 0.65
            + ntex(cp * 0.22 - u_tm * 0.0009) * 0.25
            + ntex(cp * 0.46) * 0.10;
    vec3 cloud_col = mix(vec3(0.66, 0.68, 0.88), vec3(1.10, 0.95, 0.86), smoothstep(0.56, 0.72, c));
    cloud_col = mix(cloud_col, vec3(1.14, 0.74, 0.56), u_dawn * 0.55);
    col = mix(col, cloud_col, smoothstep(0.56, 0.64, c) * smoothstep(0.03, 0.19, h) * 0.84);

    vec3 dawn_sky = mix(vec3(1.14, 0.62, 0.36), vec3(0.32, 0.30, 0.62), smoothstep(0.02, 0.56, h));
    col = mix(col, dawn_sky, u_dawn * 0.80);
    col = mix(col, vec3(0.05, 0.09, 0.24) + 0.16 * c, u_storm);

    float l = length(d - u_light);
    vec3 sun_glow = GOLD * (0.20 * exp(-l * 2.5) + 0.92 * exp(-l * 9.5) + 1.38 * (1.0 - smoothstep(0.054, 0.062, l)));
    return col + (1.0 - u_storm) * sun_glow;
}

// Per-fragment values a scene's paint() hook may read (set by model.frag.glsl)
vec3 g_uv = vec3(0.0);
float g_seed = 0.0;
float g_shadow = 1.0;
float g_dist = 1.0;
uniform float u_glass_pass;
vec2 g_screen = vec2(0.5);
float g_alpha = 1.0;

#scene
