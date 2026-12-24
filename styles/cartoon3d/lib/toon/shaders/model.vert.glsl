in vec3 a_pos;
in vec3 a_nrm;
in vec3 a_uv;
in float a_mat;
in float a_seed;

out vec3 v_pos;
out vec3 v_nrm;
out vec3 v_uv;
flat out int v_mat;
flat out float v_seed;

void main() {
    vec3 p = a_pos;
    vec3 n = a_nrm;
    int m = int(round(a_mat));
    if (m == 20) {
        deform(p, n);
    }
    v_pos = p;
    v_nrm = n;
    v_uv = a_uv;
    v_mat = m;
    v_seed = a_seed;
    gl_Position = u_vp * vec4(p, 1.0);
}
