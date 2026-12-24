in vec2 v_quad;
in float v_alpha;
in float v_kind;
in float v_seed;
flat in vec3 v_world;
flat in float v_rad;

out vec4 color;

void main() {
    float r = dot(v_quad, v_quad);
    if (r > 1.0) discard;
    float d = sqrt(r);
    vec3 col = vec3(1.18, 1.21, 1.23);
    float a = v_alpha;

    if (v_kind < 0.5) {
        // Snowflake / fine spray speck
        col = mix(vec3(1.04, 1.08, 1.14), vec3(1.18, 1.10, 1.00), u_dawn * 0.35);
        a = v_alpha * (1.0 - smoothstep(0.45, 1.0, r));
    } else if (v_kind < 1.5) {
        // Volumetric 3D-lit backlit cauliflower avalanche cloud
        vec2 p = v_quad * 0.137 + vec2(v_seed) + vec2(0.02, 0.11) * u_tm;
        float f = ntex(p) * 0.65 + ntex(p * 2.7) * 0.23 + ntex(p * 5.7) * 0.12;
        float edge = r + 0.84 * (f - 0.47);
        vec3 normal = u_basis * vec3(v_quad, sqrt(max(0.0, 1.0 - r)));
        float sunlit = dot(normal, u_light) * 0.47 + 0.139 + 0.074 * (v_world.y + 0.28 * v_world.z) / max(0.6, v_rad) - 0.81 * (f - 0.5);
        col = mix(vec3(0.287, 0.325, 0.639), vec3(1.276, 1.19, 1.08), sat(sunlit + 0.073));
        col += vec3(0.993, 0.824, 0.652) * smoothstep(0.19, 0.89, edge) * sat(0.77 + dot(normal, u_light));
        a = v_alpha * (1.0 - smoothstep(0.006, 1.0, edge));
    } else if (v_kind < 2.5) {
        // Warm spark / ember
        col = mix(vec3(2.8, 1.45, 0.30), vec3(3.4, 2.8, 1.5), smoothstep(0.65, 0.0, d));
        a = v_alpha * pow(1.0 - d, 1.4);
    } else if (v_kind > 4.5) {
        // Neutral tyre smoke / steam lit by street lamps (ignores the storm tint)
        float f = ntex(v_quad * 0.16 + vec2(v_seed) + vec2(0.03, -0.05) * u_tm) * 0.65 + ntex(v_quad * 0.47 + vec2(v_seed * 1.7)) * 0.35;
        col = mix(vec3(0.30, 0.29, 0.36), vec3(0.98, 0.86, 0.76), sat(0.40 + 0.55 * v_quad.y + 0.9 * (f - 0.45)));
        color = vec4(col, v_alpha * (1.0 - smoothstep(0.10, 1.0, r + 0.75 * (f - 0.45))));
        return;
    } else if (v_kind > 3.5) {
        // Soft light glow (lamps, neon, headlights): v_seed 0 warm, 1 red, 2 cyan, 3 white
        col = (v_seed < 0.5) ? vec3(1.30, 0.78, 0.36) : ((v_seed < 1.5) ? vec3(1.35, 0.20, 0.26)
            : ((v_seed < 2.5) ? vec3(0.25, 0.95, 1.20) : vec3(1.25, 1.18, 1.00)));
        a = v_alpha * pow(1.0 - d, 2.2);
    } else {
        // Soft breath vapor / cozy chimney smoke
        col = mix(vec3(0.36, 0.42, 0.58), vec3(0.84, 0.82, 0.88), sat(0.42 + v_quad.y + 0.2 * v_quad.x));
        col += vec3(0.24, 0.10, 0.02) * u_dawn * sat(0.62 + v_quad.y - v_quad.x);
        a = v_alpha * sq(1.0 - r);
    }
    col *= mix(vec3(1.0), vec3(0.49, 0.647, 0.99), u_storm);
    col += u_flash * vec3(2.23, 1.24, 0.39) * exp(-length(v_world - u_burst) * 0.21);
    color = vec4(col, a);
}
