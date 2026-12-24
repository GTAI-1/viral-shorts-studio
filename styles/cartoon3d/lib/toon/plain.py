"""Paint by colour, for scenes that need no shader of their own.

    from toon.plain import SHADER, flat, glow, paint, shiny
    m.box(V(0, 1, 0), (2, 2, 2), *paint("#E8262F"))            # matte. shiny = plastic or metal, glow = lamps, flat = exactly this colour, no light on it
    m.ball(V(0, 3, 0), (.5, .5, .5), *paint("#FFD23F"))
    scene = Scene(..., shader=SHADER)                          # or shader(...) with your own light and shadow colours"""


def _rgb(colour):
    return [int(colour.lstrip("#")[i:i + 2], 16) / 255 for i in (0, 2, 4)]


def _seed(colour):
    r, g, b = (round(v * 63) for v in _rgb(colour))
    return r * 4096 + g * 64 + b + .25


paint = lambda colour: (100, _seed(colour))
glow = lambda colour: (101, _seed(colour))
shiny = lambda colour: (102, _seed(colour))
flat = lambda colour: (103, _seed(colour))

_GLSL = """
#ifndef TOON_FRAG
void deform(inout vec3 p, inout vec3 n) {}
void paint(inout vec3 col, int k, vec3 p, vec3 n, float nl, float a, float grit) {}
#else
//PEOPLE
void deform(inout vec3 p, inout vec3 n) {}
void paint(inout vec3 col, int k, vec3 p, vec3 n, float nl, float a, float grit) {
    if (k < 100 || k > 103) return;
    float s = floor(g_seed + 0.1);
    vec3 c = vec3(floor(s / 4096.0), mod(floor(s / 64.0), 64.0), mod(s, 64.0)) / 63.0;
    if (k == 103) { col = c; return; }
    if (k == 101) { col = c * 1.45; return; }
    vec3 eye = normalize(u_eye - p);
    float lit = smoothstep(-0.10, 0.45, nl) * g_shadow;
    col = c * mix(SHADE, LIGHT, lit) * (0.88 + 0.12 * n.y);
    col += c * vec3(0.55, 0.60, 0.80) * pow(1.0 - max(0.0, dot(n, eye)), 3.0) * 0.35;
    if (k == 102) col += vec3(1.0, 0.96, 0.88) * pow(max(0.0, dot(normalize(eye + u_light), n)), 60.0) * 0.8 * g_shadow;
}
#endif
"""
_vec = lambda colour, k=1.0: "vec3({:.3f}, {:.3f}, {:.3f})".format(*(v * k for v in _rgb(colour)))
_BY_HOUR = ("mix(vec3(0.50, 0.47, 0.72), vec3(0.34, 0.40, 0.66), u_storm)", "mix(mix(vec3(1.06, 1.02, 0.95), vec3(1.16, 0.92, 0.74), u_dawn), vec3(0.72, 0.80, 1.04), u_storm)")


def shader(shade=None, light=None, hands_and_shoes=None, limbs="#241F38", buttons=None):
    """shade: the colour of everything the sun does not reach. light: the colour of the sun. Both are colours over the paint, white = no change.
    hands_and_shoes, limbs, buttons: the same for everybody in the video."""
    people = f"#define HANDS_AND_SHOES {_vec(hands_and_shoes)}\n#define LIMBS {_vec(limbs)}" if hands_and_shoes else ""
    people += f"\n#define GOLD {_vec(buttons)}" if buttons else ""
    if shade:                                                                       # people stand in the same shade as the place, but half as colourful: green skin looks ill
        r, g, b = _rgb(shade)
        grey = .3 * r + .59 * g + .11 * b
        people += "\n#define PEOPLE_DARK vec3({:.3f}, {:.3f}, {:.3f})".format(*(grey + .45 * (v - grey) for v in (r, g, b)))
    return _GLSL.replace("//PEOPLE", people).replace("SHADE", _vec(shade) if shade else _BY_HOUR[0]).replace("LIGHT", _vec(light, 1.08) if light else _BY_HOUR[1])


SHADER = shader()
