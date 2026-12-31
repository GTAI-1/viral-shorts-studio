"""Draws one frame at a time on the graphics card, without a window: 540x960 for drafts, 1080x1920 for finals."""

from pathlib import Path

import cv2 as cv
import moderngl as gl
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import gaussian_filter1d

from .camera import project
from .characters import pack_palette, register_material, skull
from .core import Mesh, V, ease, unit
from .lighting import LIGHT_PRESETS, sunlight
from .textures import build_decal_atlas, build_pbr_atlases, font_file

_QUAD_VERT = """
out vec2 uv;
void main() {
    uv = vec2((gl_VertexID << 1) & 2, gl_VertexID & 2);
    gl_Position = vec4(uv * 2.0 - 1.0, 0.0, 1.0);
}
"""

_SKY_FRAG = """
in vec2 uv;
out vec4 color;
void main() {
    color = vec4(eval_sky(cam_ray(uv)), 360.0);
}
"""

_DEPTH_VERT = """
in vec3 a_pos;
in vec3 a_uv;
in float a_mat;
in float a_seed;
out vec3 d_uv;
flat out int d_mat;
flat out float d_seed;
void main() {
    int m = int(round(a_mat));
    d_uv = a_uv;
    d_mat = m;
    d_seed = a_seed;
    bool skip = (m == 3) || (m == 62 && a_uv.z < 2.5);
    gl_Position = skip ? vec4(0.0, 0.0, 2.0, 1.0) : (u_vp * vec4(a_pos, 1.0));
}
"""

_DEPTH_FRAG = """
in vec3 d_uv;
flat in int d_mat;
flat in float d_seed;
void main() {
    if (d_mat == 61 || d_mat == 62) {
        int did = clamp(int(round(d_seed)), 0, 15);
        vec2 d_org = vec2(float(did % 4), float(did / 4)) * 0.25;
        vec2 duv = (d_mat == 62)
                 ? (d_org + 0.004 + 0.242 * clamp(vec2(d_uv.x, 1.0 - d_uv.y), 0.0, 1.0))
                 : (d_org + 0.006 + 0.238 * clamp(vec2(d_uv.x, 1.0 - d_uv.y), 0.0, 1.0));
        if (texture(u_decals, duv).a < 0.35) discard;
    }
}
"""


def _load_shader(name):
    return (Path(__file__).parent / "shaders" / name).read_text(encoding="utf-8")


def _set_uniforms(prog, **kwargs):
    for k, v in kwargs.items():
        if k not in prog:
            continue
        if isinstance(v, np.ndarray):
            prog[k].write(np.ascontiguousarray(v, dtype=np.float32).tobytes())
        else:
            prog[k].value = v


def _build_noise_texture(ctx):
    rng = np.random.default_rng(2026)
    noise = rng.random((1024, 1024, 3), dtype=np.float32)
    for ch, sig in ((0, 13.0), (1, 4.0), (2, 1.3)):
        f = gaussian_filter1d(gaussian_filter1d(noise[:, :, ch], sig, axis=0, mode="wrap"), sig, axis=1, mode="wrap")
        noise[:, :, ch] = 0.5 + (f - 0.5) * 0.177 / max(1e-5, float(f.std()))
    arr = np.clip(noise * 255.0, 0, 255).astype(np.uint8)
    tex = ctx.texture((1024, 1024), 3, np.ascontiguousarray(arr).tobytes())
    tex.repeat_x = tex.repeat_y = True
    tex.filter = (gl.LINEAR_MIPMAP_LINEAR, gl.LINEAR)
    tex.build_mipmaps()
    return tex


def _build_signs_texture(ctx, signs):
    items = list(signs) if signs else [""]
    n_bands = max(1, len(items))
    im = Image.new("L", (2048, 256 * n_bands), 0)
    draw = ImageDraw.Draw(im)
    font_path = font_file("rounded")
    for idx, label in enumerate(items):
        if not label:
            continue
        size = 156
        font = ImageFont.truetype(font_path, size)
        while font.getlength(label) > 1880 and size > 40:
            size -= 8
            font = ImageFont.truetype(font_path, size)
        draw.text((1024, idx * 256 + 128), label, font=font, fill=255, anchor="mm")
    arr = np.asarray(im, dtype=np.uint8)
    tex = ctx.texture((2048, 256 * n_bands), 1, np.ascontiguousarray(arr).tobytes())
    tex.repeat_x = tex.repeat_y = False
    tex.filter = (gl.LINEAR_MIPMAP_LINEAR, gl.LINEAR)
    tex.build_mipmaps()
    return tex


class Renderer:
    """Renders 9:16 portrait frames at 540x960 (draft) or 1080x1920 (final) with shutter motion blur."""

    def __init__(self, scene, width=540, fast=False):
        if width not in (540, 1080):
            raise ValueError(f"Only 540 and 1080 widths are supported (got {width}).")
        self.scene = scene
        self.fast = fast
        self.w = int(width)
        self.h = (self.w * 16) // 9

        ctx = self.ctx = gl.create_standalone_context(require=330)
        self.gpu_name = ctx.info.get("GL_RENDERER", "Unknown GL")
        self.gl_version = ctx.version_code

        # Mild supersampling internal resolution for crisp anti-aliased outlines & faces
        internal_size = {540: (675, 1200), 1080: (1350, 2400)}[self.w]
        self.internal_size = internal_size

        def make_fbo():
            tex = ctx.texture(internal_size, 4, dtype="f2")
            tex.repeat_x = tex.repeat_y = False
            tex.filter = (gl.LINEAR_MIPMAP_LINEAR, gl.LINEAR)
            return ctx.framebuffer(tex, ctx.depth_renderbuffer(internal_size)), tex

        self.scene_fbo, self.scene_tex = make_fbo()
        self.reflect_fbo = self.reflect_tex = None
        if getattr(scene, "reflect", False):
            r_size = (internal_size[0] // 2, internal_size[1] // 2)
            rtex = ctx.texture(r_size, 4, dtype="f2")
            rtex.repeat_x = rtex.repeat_y = False
            rtex.filter = (gl.LINEAR_MIPMAP_LINEAR, gl.LINEAR)
            self.reflect_fbo = ctx.framebuffer(rtex, ctx.depth_renderbuffer(r_size))
            self.reflect_tex = rtex
        self.accum_fbo, _ = make_fbo()

        scene_hook = scene.shader or (
            "void deform(inout vec3 p, inout vec3 n) {}\n"
            "void paint(inout vec3 col, int k, vec3 p, vec3 n, float nl, float a, float grit) {}\n"
        )
        common_hdr = _load_shader("common.glsl").replace("#scene", scene_hook)

        def compile_prog(vert_src, frag_src):
            lines_v = vert_src.lstrip()
            lines_f = frag_src.lstrip()
            frag_hdr = common_hdr.replace("#version 330 core\n", "#version 330 core\n#define TOON_FRAG 1\n", 1)
            return ctx.program(vertex_shader=common_hdr + lines_v, fragment_shader=frag_hdr + lines_f)

        self.model_prog = compile_prog(_load_shader("model.vert.glsl"), _load_shader("model.frag.glsl"))
        self.post_prog = compile_prog(_QUAD_VERT, _load_shader("post.frag.glsl"))
        self.sky_prog = compile_prog(_QUAD_VERT, _SKY_FRAG)
        self.part_prog = compile_prog(_load_shader("particles.vert.glsl"), _load_shader("particles.frag.glsl"))
        self.depth_prog = compile_prog(_DEPTH_VERT, _DEPTH_FRAG)

        self.sky_vao = ctx.vertex_array(self.sky_prog, [])
        self.post_vao = ctx.vertex_array(self.post_prog, [])
        self.part_vbo = ctx.buffer(reserve=520_000, dynamic=True)
        self.part_vao = ctx.vertex_array(self.part_prog, [(self.part_vbo, "3f 4f /i", "a_center", "a_settings")])

        def make_mesh_vaos(vbo, ibo):
            return (
                ctx.vertex_array(
                    self.model_prog,
                    [(vbo, "3f 3f 3f f f", "a_pos", "a_nrm", "a_uv", "a_mat", "a_seed")],
                    ibo,
                ),
                ctx.vertex_array(self.depth_prog, [(vbo, "3f 12x 3f f f", "a_pos", "a_uv", "a_mat", "a_seed")], ibo),
            )

        world_mesh = Mesh()
        scene.world(world_mesh)
        packed_world = world_mesh.pack()
        if packed_world is not None:
            wv, wi = packed_world
            self.world_vao = make_mesh_vaos(ctx.buffer(wv.tobytes()), ctx.buffer(wi.tobytes()))
        else:
            self.world_vao = None

        self.dyn_vbo = ctx.buffer(reserve=18_000_000, dynamic=True)
        self.dyn_ibo = ctx.buffer(reserve=5_000_000, dynamic=True)
        self.dyn_vao = make_mesh_vaos(self.dyn_vbo, self.dyn_ibo)

        self.glass_vbo = ctx.buffer(reserve=4_000_000, dynamic=True)
        self.glass_ibo = ctx.buffer(reserve=1_500_000, dynamic=True)
        self.glass_vao = make_mesh_vaos(self.glass_vbo, self.glass_ibo)

        # Smooth hardware PCF shadow depth textures (fall back to manual 5x5 PCF if driver quirks)
        def make_shadow(res):
            dtex = ctx.depth_texture((res, res))
            dtex.repeat_x = dtex.repeat_y = False
            dtex.compare_func = "<="
            dtex.filter = (gl.LINEAR, gl.LINEAR)
            return ctx.framebuffer(depth_attachment=dtex), dtex

        self.static_shadow_fbo, self.static_shadow_tex = make_shadow(4096)
        self.dyn_shadow_fbo, self.dyn_shadow_tex = make_shadow(2048)
        self.noise_tex = _build_noise_texture(ctx)
        self.signs_tex = _build_signs_texture(ctx, scene.signs)
        self.pbr_albedo_tex, self.pbr_surf_tex = build_pbr_atlases(ctx)
        self.decal_tex = build_decal_atlas(ctx, getattr(scene, "decals", ()), tile=int(getattr(scene, "decal_tile", 512)))

        # Distinct texture units for every sampler
        texel = (1.0 / internal_size[0], 1.0 / internal_size[1])
        for p in (self.model_prog, self.sky_prog, self.post_prog, self.part_prog):
            _set_uniforms(
                p,
                u_noise=1,
                u_shadow_static=2,
                u_shadow_dynamic=3,
                u_color_buf=4,
                u_signs=5,
                u_tex_atlas=6,
                u_bump_atlas=7,
                u_decals=8,
                u_reflect=9,
                u_frag_texel=texel,
                u_sign_count=float(max(1, len(scene.signs))),
                u_texel=texel,
            )
        _set_uniforms(self.depth_prog, u_decals=8)

        self.current_shot = None
        self.dyn_index_count = 0
        self.glass_index_count = 0

    def _select_shot(self, shot):
        if shot is self.current_shot:
            return
        self.current_shot = shot
        center, extent = shot.shadow
        light_vec, self.dawn, self.storm = LIGHT_PRESETS[shot.light]
        self.light = unit(V(*light_vec))
        self.solar = sunlight(center, extent, self.light, snap=4096)
        self.ctx.enable(gl.DEPTH_TEST)
        self.static_shadow_fbo.use()
        self.static_shadow_fbo.clear()
        self.decal_tex.use(8)
        _set_uniforms(self.depth_prog, u_vp=self.solar.T)
        if self.world_vao is not None:
            self.world_vao[1].render()
        _set_uniforms(self.model_prog, u_solar=self.solar.T)

    def _exposure(self, t, weight):
        eye, basis, lens, vp, focus = project(self.current_shot.spline(t))
        m = self.scene.geometry(t, eye, self.current_shot)
        geom = m.pack()
        particles = m.air.pack()
        soles = m.soles[:20]
        pads = np.zeros((40, 3), dtype=np.float32)
        if soles:
            pads[: 2 * len(soles)] = np.reshape(soles, (-1, 3))
        _set_uniforms(self.model_prog, u_pads=pads, u_pad_count=len(soles))

        if geom is not None:
            v_arr, i_arr = geom
            vb = v_arr.tobytes()
            ib = i_arr.tobytes()
            if len(vb) > self.dyn_vbo.size:
                self.dyn_vbo.orphan(len(vb))
            if len(ib) > self.dyn_ibo.size:
                self.dyn_ibo.orphan(len(ib))
            self.dyn_vbo.write(vb)
            self.dyn_ibo.write(ib)
            self.dyn_index_count = int(i_arr.size)
        else:
            self.dyn_index_count = 0

        glass_mesh = getattr(m, "glass", None)
        glass_geom = glass_mesh.pack() if glass_mesh is not None else None
        if glass_geom is not None:
            gv_arr, gi_arr = glass_geom
            gvb = gv_arr.tobytes()
            gib = gi_arr.tobytes()
            if len(gvb) > self.glass_vbo.size:
                self.glass_vbo.orphan(len(gvb))
            if len(gib) > self.glass_ibo.size:
                self.glass_ibo.orphan(len(gib))
            self.glass_vbo.write(gvb)
            self.glass_ibo.write(gib)
            self.glass_index_count = int(gi_arr.size)
        else:
            self.glass_index_count = 0

        loc_vp = sunlight(eye - basis[:, 2] * focus, 12.0, self.light, snap=2048)
        args = dict(
            u_light=self.light,
            u_eye=eye,
            u_basis=basis.T,
            u_lens=lens,
            u_vp=vp.T,
            u_local_sun=loc_vp.T,
            u_tm=float(t),
            u_sec=float(t + self.scene.audio_start),
            u_storm=float(self.storm),
            u_dawn=float(self.dawn),
            u_wide=ease(12.0, 82.0, focus),
            u_rim_gain=float(self.current_shot.rim),
            u_flash=float(m.uniforms.get("flash", 0.0)),
            u_burst=np.asarray(m.uniforms.get("burst", (0.0, 0.0, 0.0)), dtype=np.float32),
            u_normal_blend=float(m.uniforms.get("normalBlend", 0.98)),
            u_glint=float(m.uniforms.get("glint", 0.0)),
            u_fog_scale=float(m.uniforms.get("fog_scale", 1.0)),
            u_grade_sat=float(m.uniforms.get("grade_sat", 1.0)),
            u_grade_contrast=float(m.uniforms.get("grade_contrast", 1.0)),
            u_bloom_thresh=float(m.uniforms.get("bloom_thresh", 0.86)),
            u_vivid_sky=float(m.uniforms.get("vivid_sky", 0.0)),
            u_dof_gain=float(m.uniforms.get("dof_gain", 1.0)),
            u_ao_gain=float(m.uniforms.get("ao_gain", 1.0)),
            u_ink_edge=float(m.uniforms.get("ink_edge", 0.0)),
            u_glass_pass=0.0,
        )
        # Pack up to 8 dynamic warm practical point lights
        pts = m.lights[:8]
        pt_pos = np.zeros((8, 3), dtype=np.float32)
        pt_col = np.zeros((8, 3), dtype=np.float32)
        pt_rad = np.ones((8,), dtype=np.float32)
        for li, (lp, lc, lr) in enumerate(pts):
            pt_pos[li] = lp
            pt_col[li] = lc
            pt_rad[li] = float(lr)
        args.update(u_pt_pos=pt_pos, u_pt_col=pt_col, u_pt_rad=pt_rad, u_pt_count=int(len(pts)))
        # Forward any custom scene uniforms (e.g., u_front) cleanly
        _reserved = (
            "flash", "burst", "normalBlend", "glint", "fog_scale",
            "grade_sat", "grade_contrast", "bloom_thresh", "vivid_sky",
            "dof_gain", "ao_gain", "shutter_gain", "ink_edge",
        )
        for uk, uv in m.uniforms.items():
            if uk in _reserved:
                continue
            name = uk if uk.startswith("u_") else f"u_{uk}"
            args[name] = float(uv) if isinstance(uv, (int, float)) else np.asarray(uv, dtype=np.float32)
        _set_uniforms(self.model_prog, u_palette=pack_palette(m, self.scene.cast), u_trace=False)

        ctx = self.ctx
        # Dynamic actor shadow pass
        self.dyn_shadow_fbo.use()
        self.dyn_shadow_fbo.clear()
        ctx.enable(gl.DEPTH_TEST)
        self.decal_tex.use(8)
        _set_uniforms(self.depth_prog, u_vp=loc_vp.T)
        if self.dyn_index_count > 0:
            self.dyn_vao[1].render(vertices=self.dyn_index_count)

        # Opt-in planar mirror pass (wet streets): same scene seen from below the y=0 plane
        if self.reflect_fbo is not None:
            flip = np.diag([1.0, -1.0, 1.0, 1.0])
            m_args = dict(args)
            m_args.update(
                u_vp=(vp @ flip).T,
                u_eye=eye * np.array([1.0, -1.0, 1.0]),
                u_basis=(flip[:3, :3] @ basis).T,
                u_mirror=1.0,
            )
            self.reflect_fbo.use()
            self.reflect_fbo.clear()
            for unit_id, tex in ((1, self.noise_tex), (2, self.static_shadow_tex), (3, self.dyn_shadow_tex), (5, self.signs_tex),
                                 (6, self.pbr_albedo_tex), (7, self.pbr_surf_tex), (8, self.decal_tex), (9, self.noise_tex)):
                tex.use(unit_id)
            ctx.disable(gl.DEPTH_TEST)
            _set_uniforms(self.sky_prog, **m_args)
            self.sky_vao.render(vertices=3)
            ctx.enable(gl.DEPTH_TEST)
            _set_uniforms(self.model_prog, **m_args)
            if self.world_vao is not None:
                self.world_vao[0].render()
            if self.dyn_index_count > 0:
                self.dyn_vao[0].render(vertices=self.dyn_index_count)
            self.reflect_tex.build_mipmaps()
            args["u_mirror"] = 0.0
            self.reflect_tex.use(9)

        # Main HDR color + linear depth pass
        self.scene_fbo.use()
        self.scene_fbo.clear()
        self.noise_tex.use(1)
        self.static_shadow_tex.use(2)
        self.dyn_shadow_tex.use(3)
        self.signs_tex.use(5)
        self.pbr_albedo_tex.use(6)
        self.pbr_surf_tex.use(7)
        self.decal_tex.use(8)

        ctx.disable(gl.DEPTH_TEST)
        _set_uniforms(self.sky_prog, **args)
        self.sky_vao.render(vertices=3)

        ctx.enable(gl.DEPTH_TEST)
        _set_uniforms(self.model_prog, **args)
        if self.world_vao is not None:
            self.world_vao[0].render()
        if self.dyn_index_count > 0:
            self.dyn_vao[0].render(vertices=self.dyn_index_count)

        # Opt-in translucent Fresnel glass / X-ray pass (preserves DoF depth in color.a!)
        if self.glass_index_count > 0:
            ctx.enable(gl.BLEND)
            self.scene_fbo.depth_mask = False
            ctx.blend_func = (gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA, gl.ZERO, gl.ONE)
            _set_uniforms(self.model_prog, u_glass_pass=1.0)
            self.glass_vao[0].render(vertices=self.glass_index_count)
            _set_uniforms(self.model_prog, u_glass_pass=0.0)
            self.scene_fbo.depth_mask = True
            ctx.disable(gl.BLEND)

        # Instanced GPU particles
        if particles is not None and len(particles):
            z = (eye - particles[:, :3]) @ basis[:, 2]
            particles[:, 4] *= np.clip((z - 0.30) / (particles[:, 3] * 1.3 + 0.36), 0.0, 1.0)
            order = np.argsort(-z)
            keep = particles[order[(z[order] > 0.08) & (particles[order, 4] > 0.002)]]
            if len(keep):
                pb = np.ascontiguousarray(keep, dtype=np.float32).tobytes()
                if len(pb) > self.part_vbo.size:
                    self.part_vbo.orphan(len(pb))
                self.part_vbo.write(pb)
                ctx.enable(gl.BLEND)
                self.scene_fbo.depth_mask = False
                ctx.blend_func = (gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA, gl.ZERO, gl.ONE)
                _set_uniforms(self.part_prog, **args)
                self.part_vao.render(mode=gl.TRIANGLE_STRIP, vertices=4, instances=len(keep))
                self.scene_fbo.depth_mask = True
                ctx.disable(gl.BLEND)

        # Post-processing + additive shutter accumulation
        ctx.disable(gl.DEPTH_TEST)
        self.accum_fbo.use()
        self.scene_tex.build_mipmaps()
        self.scene_tex.use(4)
        blur = 0.48 + 0.46 * ease(12.0, 3.0, focus)
        _set_uniforms(self.post_prog, u_weight=float(weight), u_focus=float(focus), u_blur=float(blur), **args)
        ctx.enable(gl.BLEND)
        ctx.blend_func = (gl.ONE, gl.ONE)
        self.post_vao.render(vertices=3)
        ctx.disable(gl.BLEND)

    def draw(self, frame_idx, still=False):
        self.accum_fbo.use()
        self.accum_fbo.clear()
        shot = self.scene.shot(frame_idx)
        self._select_shot(shot)

        sec = frame_idx / float(self.scene.fps)
        is_fast = any(a <= sec <= b for a, b in shot.fast)
        is_rush = any(a <= sec <= b for a, b in shot.rush)
        if still:
            samples = 1
        elif self.w == 540:
            samples = 10 if is_rush else (5 if is_fast else 2)
        else:
            samples = 20 if is_rush else (12 if is_fast else 6)
        if self.fast and samples > 2:
            samples = max(2, samples // 2)

        shutter = (0.255 if (is_fast or is_rush) else 0.23) * float(getattr(shot, "shutter_gain", 1.0))
        for i in range(samples):
            t_s = (frame_idx + ((i + 0.5) / samples - 0.5) * shutter) / float(self.scene.fps)
            t_s = max(0.0, min(self.scene.length, t_s))
            self._exposure(t_s, 1.0 / samples)

        raw = self.accum_fbo.read(components=3, alignment=1)
        arr = np.frombuffer(raw, dtype=np.uint8).reshape(self.accum_fbo.height, self.accum_fbo.width, 3)
        frame = cv.resize(arr, (self.w, self.h), interpolation=cv.INTER_AREA)[::-1, :, ::-1].copy()
        if self.scene.overlay is not None:
            self.scene.overlay(frame, sec, self.w, self.h)
        return frame

    def render_trace_mask(self):
        self.scene_fbo.use()
        self.scene_fbo.clear()
        self.ctx.enable(gl.DEPTH_TEST)
        _set_uniforms(self.model_prog, u_trace=True)
        if self.world_vao is not None:
            self.world_vao[0].render()
        if self.dyn_index_count > 0:
            self.dyn_vao[0].render(vertices=self.dyn_index_count)

        # Opt-in translucent Fresnel glass / X-ray pass (preserves DoF depth in color.a!)
        if self.glass_index_count > 0:
            self.ctx.enable(gl.BLEND)
            self.scene_fbo.depth_mask = False
            self.ctx.blend_func = (gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA, gl.ZERO, gl.ONE)
            _set_uniforms(self.model_prog, u_glass_pass=1.0)
            self.glass_vao[0].render(vertices=self.glass_index_count)
            _set_uniforms(self.model_prog, u_glass_pass=0.0)
            self.scene_fbo.depth_mask = True
            self.ctx.disable(gl.BLEND)
        raw = self.scene_fbo.read(components=3, alignment=1)
        arr = np.frombuffer(raw, dtype=np.uint8).reshape(self.scene_fbo.height, self.scene_fbo.width, 3)
        return cv.resize(arr, (self.w, self.h), interpolation=cv.INTER_NEAREST)[::-1].copy()

    def render_head_mask(self, spec):
        m = Mesh()
        m.eye = V(0.0, 0.0, 9.0)
        style_idx, slot = register_material(m, spec, spec.expression)
        skull(m, V(0.0, 0.0, 0.0), np.eye(3), style_idx, spec, slot, flat_check=True)
        v_arr, i_arr = m.pack()
        # Exclude outline shell (mat == 3) via u_trace mask check (only mat == 4 emits color!)
        self.dyn_vbo.write(v_arr.tobytes())
        self.dyn_ibo.write(i_arr.tobytes())
        vp = project(np.r_[m.eye, 0.0, 0.0, -1.0, 9.0, 16.0, 0.0])[3]
        _set_uniforms(
            self.model_prog,
            u_trace=True,
            u_eye=m.eye,
            u_vp=vp.T,
            u_palette=pack_palette(m, (spec,)),
        )
        self.scene_fbo.use()
        self.scene_fbo.clear()
        self.noise_tex.use(1)
        self.static_shadow_tex.use(2)
        self.dyn_shadow_tex.use(3)
        self.signs_tex.use(5)
        self.pbr_albedo_tex.use(6)
        self.pbr_surf_tex.use(7)
        self.decal_tex.use(8)
        self.ctx.enable(gl.DEPTH_TEST)
        self.dyn_vao[0].render(vertices=int(i_arr.size))
        raw = self.scene_fbo.read(components=3, alignment=1)
        arr = np.frombuffer(raw, dtype=np.uint8).reshape(self.scene_fbo.height, self.scene_fbo.width, 3)
        return arr[::-1, :, 0] > 0

    def close(self):
        self.ctx.release()
