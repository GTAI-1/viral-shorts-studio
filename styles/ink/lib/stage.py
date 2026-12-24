'Layer stage: flat ink drawings standing at real depths, filmed by a real camera. Every layer blurs by its own distance from the focus;\nhard window light lies across the whole room, so it slides over people when they or the camera move.'
import moderngl, numpy as np, cv2
VS = '#version 330\nin vec4 a_p; in vec2 a_uv; in vec3 a_w; out vec2 uv; out vec3 w; void main(){uv=a_uv;w=a_w;gl_Position=a_p;}'
FS = '#version 330\nin vec2 uv; in vec3 w; out vec4 o; uniform sampler2D t; uniform vec3 u_mul,u_add,u_cool,u_warm; uniform float u_a,u_lit,u_off,u_pat;\nfloat band(float x,float a,float b,float e){return smoothstep(a-e,a+e,x)*(1.-smoothstep(b-e,b+e,x));}\nvoid main(){vec4 c=texture(t,uv);\n float q=w.x*.80+w.y*.62-w.z*.22+u_off, p=w.y*.95-w.x*.55+w.z*.10; float e=.012; float m=fract(q/2.1)*2.1;\n float l=max(band(m,.30,.72,e),band(m,.80,1.24,e)); l*=1.-band(fract(p/1.15)*1.15,.0,.075,e);\n if(u_pat>.5){float r=w.x*.55+w.y*.80-w.z*.30+u_off; float g=fract(r/3.1)*3.1; l=band(g,.55,2.55,.014);}\n vec3 k=mix(vec3(1.),mix(u_cool,u_warm,l),u_lit); o=vec4(c.rgb*u_mul*k+u_add*c.a,c.a)*u_a;}'
QV = '#version 330\nout vec2 uv; void main(){uv=vec2((gl_VertexID<<1)&2,gl_VertexID&2);gl_Position=vec4(uv*2.-1.,0,1);}'
BL = '#version 330\nin vec2 uv; out vec4 o; uniform sampler2D t; uniform vec2 px; uniform float r;\nvoid main(){vec4 a=texture(t,uv);float w=1.;if(r>.4){float rad=.7,an=0.;for(int i=0;i<200&&rad<r;i++){an+=2.39996323;a+=texture(t,uv+vec2(cos(an),sin(an))*rad*px);w+=1.;rad+=max(.35,r*r/190.)/rad;}}o=a/w;}'


def premul(im):
    f = cv2.cvtColor(im, cv2.COLOR_BGRA2RGBA).astype(np.float32) / 255
    f[..., :3] *= f[..., 3:]
    return f


class Stage:

    def __init__(s, w, h, ss=1.5):
        s.w, s.h = (w, h)
        s.W, s.H = (int(w * ss), int(h * ss))
        c = s.c = moderngl.create_standalone_context(require=330)
        s.tex = {}
        s.mesh = {}
        s.pq = c.program(vertex_shader=VS, fragment_shader=FS)
        s.pb = c.program(vertex_shader=QV, fragment_shader=BL)
        s.vb = c.vertex_array(s.pb, [])
        mk = lambda: c.texture((s.W, s.H), 4, dtype='f2')
        s.ta, s.to = (mk(), mk())
        for t in (s.ta, s.to):
            t.repeat_x = t.repeat_y = False
        s.fa, s.fo = (c.framebuffer([s.ta]), c.framebuffer([s.to]))
        s.td = c.texture((w, h), 4, dtype='f2')
        s.fd = c.framebuffer([s.td])

    def grid(s, n, m):
        if (n, m) not in s.mesh:
            u, v = np.meshgrid(np.linspace(0, 1, m), np.linspace(0, 1, n))
            i = np.arange((n - 1) * m).reshape(n - 1, m)[:, :-1].ravel()
            ib = s.c.buffer(np.concatenate([np.stack([i, i + 1, i + m + 1], 1), np.stack([i, i + m + 1, i + m], 1)]).astype('i4').tobytes())
            vb = s.c.buffer(reserve=n * m * 36, dynamic=True)
            s.mesh[n, m] = (u.ravel(), v.ravel(), vb, s.c.vertex_array(s.pq, [(vb, '4f 2f 3f', 'a_p', 'a_uv', 'a_w')], ib))
        return s.mesh[n, m]

    def load(s, name, im):
        f = premul(im) if im.dtype == np.uint8 else im
        f = np.ascontiguousarray(f[::-1].astype(np.float16))
        t = s.c.texture((f.shape[1], f.shape[0]), 4, f.tobytes(), dtype='f2')
        t.repeat_x = t.repeat_y = False
        t.build_mipmaps()
        t.filter = (moderngl.LINEAR_MIPMAP_LINEAR, moderngl.LINEAR)
        t.anisotropy = 8
        s.tex[name] = t
        t.extra = f.shape[1] / f.shape[0]

    def layer(s, q, cam):
        """-> clip positions, uv, world. A layer is a standing drawing (x,y,z,h, yaw, fall, rot, warp) or any sheet given by pts(u,v)"""
        n, m = q.get('mesh', (28, 16))
        u, v, vb, va = s.grid(n, m)
        uu, vv = (u, v)
        tex = q['tex']
        if 'pts' in q:
            X, Y, Z, uu, vv = q['pts'](u, v, cam)
        else:
            w = q['h'] * s.tex[tex].extra
            X, Y = ((u - q.get('px', 0.5)) * w * (-1 if q.get('flip') else 1), v * q['h'])
            if q.get('warp'):
                dx, dy = q['warp'](u, v)
                X = X + dx
                Y = Y + dy
            if q.get('rot'):
                a = np.radians(q['rot'])
                py = q.get('pivot', 0) * q['h']
                X, Y = (X * np.cos(a) - (Y - py) * np.sin(a), X * np.sin(a) + (Y - py) * np.cos(a) + py)
            Z = np.zeros_like(X)
            if q.get('yaw'):
                a = np.radians(q['yaw'])
                X, Z = (X * np.cos(a), X * np.sin(a))
            if q.get('fall'):
                a = np.radians(q['fall'])
                Y, Z = (Y * np.cos(a) - Z * np.sin(a), Z * np.cos(a) + Y * np.sin(a))
            X = X + q.get('x', 0)
            Y = Y + q.get('y', 0)
            Z = Z + q['z']
        f = 1 / np.tan(np.radians(cam.get('fov', 40)) / 2)
        asp = s.w / s.h
        d = cam['z'] - Z
        cr, sr = (np.cos(np.radians(cam.get('roll', 0))), np.sin(np.radians(cam.get('roll', 0))))
        px = X - cam.get('x', 0) - cam.get('pan', 0) * d
        py = Y - cam.get('y', 0) - cam.get('tilt', 0) * d
        px, py = (px * cr - py * sr, px * sr + py * cr)
        return (np.stack([px * f / asp, py * f, d - 0.2, d], 1), np.stack([uu, vv], 1), np.stack([X, Y, Z], 1), vb, va, (n, m))

    def render(s, layers, cam):
        c = s.c
        s.fo.use()
        s.fo.clear(0, 0, 0, 1)
        c.blend_func = (moderngl.ONE, moderngl.ONE_MINUS_SRC_ALPHA)
        for q in sorted(layers, key=lambda q: (q.get('ord', 1), q.get('z', 0))):
            P, U, Wd, vb, va, (n, m) = s.layer(q, cam)
            d = P[:, 3]
            if d.max() < 0.12:
                continue
            tex = q['tex']
            if 'back' in q:
                g = (P[:, :2] / np.maximum(d, 0.05)[:, None]).reshape(n, m, 2)
                i, j = (n // 2, m // 2)
                e1 = g[i, j + 1] - g[i, j]
                e2 = g[i + 1, j] - g[i, j]
                tex = tex if (e1[0] * e2[1] - e1[1] * e2[0]) * (-1 if q.get('flip') else 1) > 0 else q['back']
            ok = d > 0.05
            g = P[ok, :2] / d[ok, None]
            dm = float(np.median(d[ok])) if q.get('dof', 1) else cam.get('focus', 1)
            r = min(cam.get('maxr', 40), abs(1 / cam.get('focus', dm) - 1 / max(0.2, dm)) * cam.get('ap', 0)) + q.get('blur', 0)
            r *= s.W / 1080
            r = 0 if r < 0.9 * s.W / 1080 else r
            pad = r * 2 / s.W + 0.01
            x0, y0 = np.clip(g.min(0) - pad, -1, 1)
            x1, y1 = np.clip(g.max(0) + pad, -1, 1)
            if (~ok).any():
                x0, y0, x1, y1 = (-1, -1, 1, 1)
            if x1 - x0 < 0.002 or y1 - y0 < 0.002:
                continue
            sc = (int((x0 + 1) / 2 * s.W), int((y0 + 1) / 2 * s.H), int(np.ceil((x1 - x0) / 2 * s.W)) + 1, int(np.ceil((y1 - y0) / 2 * s.H)) + 1)
            q2 = r * 2.4 / s.W + 0.01
            X0, Y0, X1, Y1 = [float(np.clip(k, -1, 1)) for k in (x0 - q2, y0 - q2, x1 + q2, y1 + q2)]
            sb = (int((X0 + 1) / 2 * s.W), int((Y0 + 1) / 2 * s.H), int(np.ceil((X1 - X0) / 2 * s.W)) + 1, int(np.ceil((Y1 - Y0) / 2 * s.H)) + 1)
            vb.write(np.concatenate([P, U, Wd], 1).astype('f4').tobytes())
            direct = r == 0
            tgt = s.fo if direct else s.fa
            tgt.use()
            if direct:
                c.enable(moderngl.BLEND)
            else:
                c.disable(moderngl.BLEND)
                s.fa.scissor = sb
                s.fa.clear(0, 0, 0, 0)
                s.fa.scissor = None
            s.tex[tex].use(0)
            p = s.pq
            p['u_mul'].value = tuple(q.get('mul', (1, 1, 1)))
            p['u_add'].value = tuple(q.get('add', (0, 0, 0)))
            p['u_a'].value = float(q.get('a', 1))
            p['u_lit'].value = float(q.get('lit', 0))
            p['u_off'].value = float(cam.get('sun', 0))
            p['u_pat'].value = float(cam.get('pat', 0))
            p['u_cool'].value = cam.get('cool', (0.66, 0.65, 1.02))
            p['u_warm'].value = cam.get('warm', (1.1, 1.0, 0.9))
            va.render()
            if not direct:
                c.enable(moderngl.BLEND)
                s.fo.use()
                s.fo.scissor = sc
                s.ta.use(0)
                s.pb['px'].value = (1 / s.W, 1 / s.H)
                s.pb['r'].value = r
                s.vb.render(vertices=3)
                s.fo.scissor = None
        c.disable(moderngl.BLEND)
        s.to.build_mipmaps(0, 1)
        s.to.filter = (moderngl.LINEAR_MIPMAP_LINEAR, moderngl.LINEAR)
        s.fd.use()
        s.to.use(0)
        s.pb['r'].value = 0
        s.vb.render(vertices=3)
        return np.frombuffer(s.td.read(), 'f2').reshape(s.h, s.w, 4)[::-1, :, :3].astype(np.float32)
