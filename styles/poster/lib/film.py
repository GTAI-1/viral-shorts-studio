"""A film set for painted pictures. Every picture is a real card standing in a real room: it throws a soft shadow, goes out of focus and blurs
when it moves, because one picture of the film is many quick exposures added up, each with the lamp, the lens and the time moved a little.

Units: 1 = one pixel of a 1080x1920 picture on the plane z = 0 with the camera at its place (z = 2400). x right, y up, z towards us."""
import cv2
import moderngl as gl
import numpy as np

FAR = 2400.
VERT = """#version 330
in vec3 a_p; in vec3 a_n; in vec2 a_u; in vec4 a_c;
uniform mat4 VP; out vec3 w; out vec3 n; out vec2 u; out vec4 c;
void main(){w=a_p;n=a_n;u=a_u;c=a_c;gl_Position=VP*vec4(a_p,1.);}"""
PIC = """
uniform sampler2D pic; uniform int kind; uniform vec4 lens0,size0; uniform float thr;
vec4 colour(vec3 w, vec2 u){
 if(kind==0)return vec4(1.);
 vec2 q=u; if(kind>1){float k=(lens0.z-lens0.w)/(lens0.z-w.z); q=vec2(.5+((w.x-lens0.x)*k+lens0.x-size0.z)/size0.x,.5-((w.y-lens0.y)*k+lens0.y-size0.w)/size0.y);}
 if(kind==3)q=1.-abs(mod(q,2.)-1.);
 vec4 t=texture(pic,q); return vec4(t.rgb/max(t.a,.004),t.a);}"""
FRAG = """#version 330
in vec3 w; in vec3 n; in vec2 u; in vec4 c; out vec4 o;
uniform vec3 L,tint,aim,eye; uniform vec4 clock; uniform int side; uniform mat4 LM; uniform sampler2DShadow sh; uniform float dome,cone,soft,reach,sm,wl,we,own,face;""" + PIC + """
float lit(vec3 p){vec4 q=LM*vec4(p,1.);vec3 s=q.xyz/q.w*.5+.5;if(q.w<0.||any(lessThan(s,vec3(0.)))||any(greaterThan(s,vec3(1.))))return 1.;
 float r=0.;for(int i=-1;i<=1;i++)for(int j=-1;j<=1;j++)r+=texture(sh,vec3(s.xy+vec2(i,j)*1.4/sm,s.z));r/=9.;
 if(dome>.5){vec2 b=min(s.xy,1.-s.xy);r=mix(1.,r,smoothstep(0.,.35,min(b.x,b.y)));}return r;}      // the shadow of the room fades out: its edge must never be seen on a plain sky
void main(){
 if(side>0){vec3 q=eye+(w-eye)*((clock.z-eye.z)/(w.z-eye.z)); float a=fract(atan(q.x-clock.x,q.y-clock.y)/6.2831853+1.); if((a<clock.w)!=(side==1))discard;}
 vec4 t=colour(w,u); t.a*=c.a; if(t.a<=thr)discard;
 vec3 a=t.rgb*c.rgb, N=normalize(n); if(!gl_FrontFacing)N=-N;
 vec3 l=L-w; float d=length(l); l/=d; float q=mix(abs(dot(N,l)),1.,face), s=lit(w+l*3.+N*1.5);
 float e=dome>.5?1.:(reach*reach/(d*d))*smoothstep(cone-soft,cone+soft,dot(-l,normalize(aim-L)));
 o=vec4(a*(tint*q*s*e*wl*(1.-own)+own*we),we);
}"""
DARKV = "#version 330\nin vec3 a_p; in vec2 a_u; in vec4 a_c; uniform mat4 VP; out vec3 w; out vec2 u; out float c; void main(){w=a_p;u=a_u;c=a_c.a;gl_Position=VP*vec4(a_p,1.);}"
DARKF = "#version 330\nin vec3 w; in vec2 u; in float c;" + PIC + "\nvoid main(){if(colour(w,u).a*c<=thr)discard;}"
ADDF = "#version 330\nin vec3 w; in vec3 n; in vec2 u; in vec4 c; out vec4 o; uniform float we;" + PIC + "\nvoid main(){vec4 t=colour(w,u);o=vec4(t.rgb*c.rgb*t.a*c.a*we,0.);}"


def place(x=0., y=0., z=0., rot=0., size=1., sx=1., sy=1., turn=0., lean=0., about=(0., 0.)):
    """-> 4x4. rot: degrees in the picture, turn: like a door, lean: like a falling card, all around the point `about`."""
    a, b, c = np.radians((rot, turn, lean))
    ca, sa, cb, sb, cc, sc = np.cos(a), np.sin(a), np.cos(b), np.sin(b), np.cos(c), np.sin(c)
    R = np.array([[ca, -sa, 0], [sa, ca, 0], [0, 0, 1.]]) @ np.array([[1, 0, 0], [0, cc, -sc], [0, sc, cc]]) @ np.array([[cb, 0, sb], [0, 1, 0], [-sb, 0, cb]])
    M = np.eye(4)
    M[:3, :3] = R * (size * sx, size * sy, size)
    M[:3, 3] = np.array([x + about[0], y + about[1], z]) - M[:3, :3] @ (about[0], about[1], 0)
    return M


def lens(cam, W, H, dx=0., dy=0., jx=0., jy=0.):
    """-> view-projection. cam: x, y, z, yaw, pitch, roll, zoom, focus (a distance), ap (how big the lens is)."""
    yaw, pitch, roll = np.radians((cam.get("yaw", 0.), cam.get("pitch", 0.), cam.get("roll", 0.)))
    f = np.array([np.sin(yaw) * np.cos(pitch), np.sin(pitch), -np.cos(yaw) * np.cos(pitch)])
    eye = np.array([cam.get("x", 0.), cam.get("y", 0.), cam.get("z", FAR)], float)
    s = np.cross(f, (0, 1, 0))
    s /= np.linalg.norm(s)
    u = np.cross(s, f)
    s, u = s * np.cos(roll) + u * np.sin(roll), u * np.cos(roll) - s * np.sin(roll)
    a, F = cam.get("ap", 0.), cam.get("focus", eye[2])
    eye = eye + s * dx * a + u * dy * a
    V = np.eye(4)
    V[0, :3], V[1, :3], V[2, :3] = s, u, -f
    V[:3, 3] = -V[:3, :3] @ eye
    q, near, far = FAR / 960 * cam.get("zoom", 1.), 12., 40000.
    P = np.zeros((4, 4))
    P[0, 0], P[1, 1] = q * H / W, q
    P[0, 2], P[1, 2] = -P[0, 0] * dx * a / F - jx * 2 / W, -q * dy * a / F - jy * 2 / H
    P[2, 2], P[2, 3], P[3, 2] = -(far + near) / (far - near), -2 * far * near / (far - near), -1
    return P @ V


class Pile:
    """Everything that stands on the set at one moment, in the order it was put there."""
    def __init__(self):
        self.v, self.i, self.n, self.items, self.m = [], [], 0, [], 0

    def put(self, mesh, M=None, pic=None, tint=(1, 1, 1), alpha=1., own=0., face=0., shadow=True, add=False, kind=None, proj=None, sees=True, side=0, mirror=False):
        """mesh: (points 3, place on the picture 2, triangles). own: how much it shines by itself. face 1: always lit as if it faced the lamp.
        add: light, not paint. proj: (camera x, y, z, width, height[, middle x, y, z]) throws the picture onto the mesh like a slide projector: seen from that
        camera the place looks exactly as it was painted, and it has real depth as soon as the camera travels.
        side: with a clock on the set (shot -> clock=(x, y, z, how far round 0..1)), 1 is only there where the hand has already been, 2 only where it has not."""
        p, u, tri = mesh
        v = np.empty((len(p), 12), np.float32)
        M = np.eye(4) if M is None else M
        v[:, :3] = p @ M[:3, :3].T + M[:3, 3]
        a, b, c = (v[tri[:, k], :3] for k in range(3))
        nn = np.cross(b - a, c - a).sum(0)
        v[:, 3:6] = nn / max(np.linalg.norm(nn), 1e-9)
        v[:, 6:8], v[:, 8:11], v[:, 11] = u, tint, alpha
        self.v.append(v)
        self.i.append(tri + self.n)
        self.items.append((pic, self.m, tri.size, own, face, shadow, add, (3 if proj and mirror else 2 if proj else 1) if pic is not None else 0, proj, sees, side))
        self.n += len(v)
        self.m += tri.size

    def pack(self):
        return np.concatenate(self.v), np.concatenate(self.i).astype(np.int32)


def spread(n):
    """n points spread evenly in seven directions at once: lamp, lens, pixel, and what counts as solid, for each exposure."""
    g = 1.1347241384015194
    return (.5 + np.arange(1, n + 1)[:, None] * g ** -np.arange(1., 8.)[None]) % 1


def disc(a, b):
    r, t = np.sqrt(a), 2 * np.pi * b
    return r * np.cos(t), r * np.sin(t)


def look(eye, at, up=(0, 1, .013)):
    f = np.asarray(at, float) - eye
    f /= np.linalg.norm(f)
    s = np.cross(f, up)
    s /= np.linalg.norm(s)
    V = np.eye(4)
    V[0, :3], V[1, :3], V[2, :3] = s, np.cross(s, f), -f
    V[:3, 3] = -V[:3, :3] @ eye
    return V


class Set:
    """Draws one picture of shot(t) -> dict(pile, cam, lamps)."""
    def __init__(self, width=1080, samples=64):
        self.W, self.H, self.N = width, width * 16 // 9, samples
        c = self.c = gl.create_standalone_context(require=330)
        self.prog, self.dark, self.glow = c.program(VERT, FRAG), c.program(DARKV, DARKF), c.program(VERT, ADDF)
        self.col, self.sum = c.texture((self.W, self.H), 4, dtype="f4"), c.texture((self.W, self.H), 4, dtype="f4")
        self.depth = c.depth_renderbuffer((self.W, self.H))
        self.one, self.acc = c.framebuffer([self.col], self.depth), c.framebuffer([self.sum])
        self.addp = c.program("#version 330\nout vec2 q;void main(){q=vec2((gl_VertexID<<1)&2,gl_VertexID&2);gl_Position=vec4(q*2.-1.,0,1);}",
                              "#version 330\nin vec2 q;uniform sampler2D t;out vec4 o;void main(){o=texture(t,q);}")
        self.quad = c.vertex_array(self.addp, [])
        self.S = 2048 if width >= 1000 else 1280
        self.map = c.depth_texture((self.S, self.S))
        self.map.compare_func, self.map.filter, self.map.repeat_x, self.map.repeat_y = "<=", (gl.LINEAR, gl.LINEAR), False, False
        self.shade = c.framebuffer(depth_attachment=self.map)
        self.vb, self.ib = c.buffer(reserve=6_000_000, dynamic=True), c.buffer(reserve=3_000_000, dynamic=True)
        self.tex, self.none, self.empty = {}, c.texture((1, 1), 4, b"\xff" * 4), (0., 0., 0., 0.)           # empty: the colour where nothing stands
        self._arrays()

    def _arrays(self):
        self.va = self.c.vertex_array(self.prog, [(self.vb, "3f 3f 2f 4f", "a_p", "a_n", "a_u", "a_c")], self.ib)
        self.vd = self.c.vertex_array(self.dark, [(self.vb, "3f 12x 2f 4f", "a_p", "a_u", "a_c")], self.ib)
        self.vg = self.c.vertex_array(self.glow, [(self.vb, "3f 3f 2f 4f", "a_p", "a_n", "a_u", "a_c")], self.ib)

    def texture(self, pic):
        """pic: a Picture (it has .rgba, 8 bit, straight alpha). Kept on the card; the least used ones leave when it gets full."""
        k = id(pic)
        if k not in self.tex:
            if len(self.tex) > 60:
                self.tex.pop(next(iter(self.tex)))[0].release()
            h, w = pic.rgba.shape[:2]
            a = pic.rgba[..., 3:].astype(np.float32) / 255
            q = np.concatenate([(pic.rgba[..., :3].astype(np.float32) / 255) ** 2.2 * a, a], 2)               # light, already weighed with how solid it is
            t = self.c.texture((w, h), 4, q.astype(np.float16).tobytes(), dtype="f2")
            t.build_mipmaps()
            t.filter, t.anisotropy, t.repeat_x, t.repeat_y = (gl.LINEAR_MIPMAP_LINEAR, gl.LINEAR), 8, False, False
            self.tex[k] = t, pic
        t = self.tex.pop(k)
        self.tex[k] = t
        return t[0]

    def _send(self, pile):
        v, i = pile.pack()
        a, b = v.tobytes(), i.tobytes()
        if len(a) > self.vb.size or len(b) > self.ib.size:
            self.vb, self.ib = self.c.buffer(reserve=max(self.vb.size, len(a) * 2), dynamic=True), self.c.buffer(reserve=max(self.ib.size, len(b) * 2), dynamic=True)
            self._arrays()
        self.vb.write(a)
        self.ib.write(b)
        self.items = [(self.texture(p) if p is not None else self.none, *r) for p, *r in pile.items]
        return v

    def draw(self, shot, t, dt=.5 / 30, still=False):
        first = shot(t)
        N, lamps, moves = first.get("samples", self.N), first["lamps"], 1
        a = self._send(first["pile"])
        if not still and dt:
            b = shot(t + dt * .98)
            c = b["pile"].pack()[0]
            if len(a) == len(c):
                p, q = (np.c_[x[:, :3], np.ones(len(x))] @ lens(m["cam"], self.W, self.H).T for x, m in ((a, first), (c, b)))
                ok = (p[:, 3] > 60) & (q[:, 3] > 60)
                g = np.abs(p[ok, :2] / p[ok, 3:] - q[ok, :2] / q[ok, 3:]) * (self.W / 2, self.H / 2)
                on = (np.minimum(np.abs(p[ok, :2] / p[ok, 3:]), np.abs(q[ok, :2] / q[ok, 3:])) < 3.5).all(1)
                far = np.hypot(*g[on].T).max() if on.any() else 0
                moves = int(np.clip(np.ceil(far / (4 * self.W / 1080)), 1, 150))
            else:                                                              # something comes or goes while the shutter is open: play safe
                moves = 40
            N = max(N, moves * 3 if moves < 45 else moves + 90)
        part = np.array([l.get("share", 1.) for l in lamps])
        n = np.maximum(1, np.round(N * part / part.sum())).astype(int)
        N, order, seen, now, last = n.sum(), np.concatenate([np.linspace(0, 1, k, endpoint=False) + .5 / k for k in n]).argsort(kind="stable"), {}, first, 0
        which, s = np.repeat(np.arange(len(n)), n)[order], spread(n.sum())
        self.acc.clear()
        for k, l in enumerate(which):
            m = int(k * moves / N)
            if m != last:                                                      # the next moment while the shutter is open
                last, now = m, shot(t + dt * m / moves)
                self._send(now["pile"])
            self._expose(now["cam"], now["lamps"][l], 1 / n[l], 1 / N, s[k], (seen.setdefault(l, 0) + .5) / n[l], now.get("clock", (0., 0., 0., 0.)))
            seen[l] += 1
        return np.frombuffer(self.acc.read(components=4, dtype="f4"), np.float32).reshape(self.H, self.W, 4)[::-1, :, :3]

    def _use(self, prog, it):
        t, m, count, own, face, shadow, add, kind, proj, sees, side = it
        prog["kind"].value = kind
        if kind > 1:
            x, y, z, w, h, cx, cy, cz = (*proj, 0., 0., 0.)[:8]
            prog["lens0"].value, prog["size0"].value = (x, y, z, cz), (w, h, cx, cy)
        t.use(2)

    def _expose(self, cam, lamp, wl, we, r, turn, clock):
        dome, aim = lamp.get("dome", False), np.asarray(lamp.get("aim", (0, 0, 0)), float)
        if dome:                                                               # light from the whole room: darkens the corners and where things meet
            z = turn * .92 + .06
            a, q = 2 * np.pi * r[0], np.sqrt(1 - z * z)
            pos = aim + np.array([q * np.cos(a), q * np.sin(a) + lamp.get("lift", 0.), z]) * 6000
        else:
            pos = np.asarray(lamp["at"], float)
            f = (aim - pos) / np.linalg.norm(aim - pos)
            s = np.cross(f, (0, 1, .01))
            s /= np.linalg.norm(s)
            a, b = disc(turn, r[0])
            pos = pos + (s * a + np.cross(s, f) * b) * lamp.get("size", 160.)
        far = np.linalg.norm(aim - pos)
        q, near, back = far / lamp.get("cover", 1600.), max(40., far * lamp.get("near", .12)), far * 2.6 + 4000
        P = np.zeros((4, 4))
        P[0, 0] = P[1, 1] = q
        P[2, 2], P[2, 3], P[3, 2] = -(back + near) / (back - near), -2 * back * near / (back - near), -1
        LM = P @ look(pos, aim)
        c, p, d, thr = self.c, self.prog, self.dark, float(.02 + .96 * r[5])
        c.enable(gl.DEPTH_TEST)
        c.disable(gl.BLEND)
        self.shade.use()
        self.shade.clear(depth=1.)
        d["VP"].write(LM.T.astype("f4").tobytes())
        d["thr"].value, d["pic"].value = thr, 2
        for it in self.items:
            if it[5] and not it[6]:
                self._use(d, it)
                self.vd.render(vertices=it[2], first=it[1])
        self.one.use()
        self.one.clear(*(e * we for e in self.empty))
        dx, dy = disc(r[1], r[2])
        VP = lens(cam, self.W, self.H, dx, dy, r[3] - .5, r[4] - .5).T.astype("f4").tobytes()
        p["VP"].write(VP)
        p["clock"].value, p["eye"].value = tuple(float(q) for q in clock), (float(cam.get("x", 0.)), float(cam.get("y", 0.)), float(cam.get("z", FAR)))
        p["LM"].write(LM.T.astype("f4").tobytes())
        reach = np.linalg.norm(np.asarray(lamp["at"], float) - aim) if not dome else far
        for name, v in dict(L=tuple(pos), aim=tuple(aim), tint=tuple(np.asarray(lamp.get("tint", (1, 1, 1)), float) * lamp.get("power", 1.)), dome=float(dome), cone=float(np.cos(np.radians(lamp.get("wide", 89.)))),
                            reach=float(reach), soft=float(lamp.get("soft", .02)), sm=float(self.S), wl=float(wl), we=float(we), sh=1, pic=2, thr=thr).items():
            p[name].value = v
        self.map.use(1)
        late = []
        for it in self.items:
            if not it[9]:
                continue
            if it[6]:
                late.append(it)
                continue
            self._use(p, it)
            p["own"].value, p["face"].value, p["side"].value = float(it[3]), float(it[4]), it[10]
            self.va.render(vertices=it[2], first=it[1])
        if late:
            g = self.glow
            g["VP"].write(VP)
            g["we"].value, g["pic"].value = float(we), 2
            c.enable(gl.BLEND)
            c.blend_func = gl.ONE, gl.ONE
            self.one.depth_mask = False
            for it in late:
                self._use(g, it)
                self.vg.render(vertices=it[2], first=it[1])
            self.one.depth_mask = True
        self.acc.use()
        c.disable(gl.DEPTH_TEST)
        c.enable(gl.BLEND)
        c.blend_func = gl.ONE, gl.ONE
        self.col.use(0)
        self.addp["t"].value = 0
        self.quad.render(vertices=3)


def develop(im, t=0., grain=.010, glow=.12, dark=.22, warm=(1.01, 1., .98), knee=.82):
    """Light -> picture: a soft shoulder for the brightest parts, a little glow, darker corners, film grain."""
    h, w = im.shape[:2]
    x = im * np.array(warm, np.float32)
    if glow:
        s = cv2.resize(np.maximum(x - .62, 0), (w // 8, h // 8), interpolation=cv2.INTER_AREA)
        x = x + glow * cv2.resize(cv2.GaussianBlur(s, (0, 0), w / 110), (w, h), interpolation=cv2.INTER_LINEAR)
    r = 1.02 - knee
    x = np.where(x > knee, knee + r * (1 - np.exp(-(x - knee) / r)), x)
    yy, xx = np.mgrid[-1:1:h * 1j, -1:1:w * 1j].astype(np.float32)
    x = x * (1 - dark * np.clip(np.hypot(xx * .82, yy) - .6, 0, 1) ** 1.6)[..., None]
    y = np.clip(x, 0, 1) ** (1 / 2.2)
    if grain:
        g = np.random.default_rng(int(round(t * 1000)) + 5).normal(0, 1, (h, w)).astype(np.float32)
        y = y + (g * grain * (1 - .6 * y.mean(2)))[..., None]
    return (np.clip(y, 0, 1)[..., ::-1] * 255 + .5).astype(np.uint8)
