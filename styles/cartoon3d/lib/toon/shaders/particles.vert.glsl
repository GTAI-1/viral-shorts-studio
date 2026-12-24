in vec3 a_center;
in vec4 a_settings; // radius, alpha, kind, seed

out vec2 v_quad;
out float v_alpha;
out float v_kind;
out float v_seed;
flat out vec3 v_world;
flat out float v_rad;

void main() {
    vec2 corner = vec2((gl_VertexID & 1) * 2 - 1, ((gl_VertexID >> 1) & 1) * 2 - 1);
    float r = a_settings.x;
    vec3 world = a_center + u_basis * vec3(corner * r, 0.0);
    v_quad = corner;
    v_alpha = a_settings.y;
    v_kind = a_settings.z;
    v_seed = a_settings.w;
    v_world = a_center;
    v_rad = r;
    gl_Position = u_vp * vec4(world, 1.0);
}
