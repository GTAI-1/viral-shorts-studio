"""Dinner: a farmer, thirty chickens, one bad idea. One shot, about five seconds.

What to learn from it: a big face close to the lens first, then the camera lifts over it to show the whole joke.
Everything is a flat drawing from art/. Only the camera moves smoothly; the animals move on twos, like a hand-drawn film."""
import numpy as np

from kit import alive, card, clamp, ease, ease_in, mix, shadow, smooth, spring, tiles, twos

LIFT, STARE, GULP = 1.15, 3.88, 4.30                 # seconds, taken from words.json: "Dinner." is said at 3.92


def flock():
    """Rows of chickens, close ones first, with a gap where the farmer stands."""
    r, out = np.random.default_rng(12), []
    for z, n, gap in ((.55, 3, .62), (-.05, 4, .60), (-.75, 5, .66), (-1.6, 6, .72), (-2.6, 7, .80), (-3.8, 8, .95), (-5.2, 8, 1.2)):
        for i in range(n):
            x = (i - (n - 1) / 2) * gap + r.uniform(-.14, .14)
            if abs(x) < .34 and -.9 < z < 1:
                x += .42 * np.sign(x + .01)
            out.append(dict(x=x, z=z + r.uniform(-.2, .2), kind=int(r.integers(0, 3)), phase=r.uniform(0, 6.28), h=r.uniform(.40, .52), flip=bool(r.integers(0, 2)), late=r.uniform(0, .10)))
    # his drawing stops at the shins, so four hens always stand in front of them
    for i, (x, z, kind, h, flip) in enumerate([(-.27, .30, 0, .52, False), (.03, .30, 1, .63, True), (.33, .28, 2, .60, False), (-.05, .20, 2, .58, True)]):
        out.append(dict(x=x, z=z, kind=kind, phase=i * 1.7, h=h, flip=flip, late=.02 * i))
    return out


SIDE, FRONT = ("hen1", "hs1", "hs2"), ("hf0", "hf1", "hf2")


def setup(stage):
    hens = flock()
    ratio = {k: t.extra for k, t in stage.tex.items()}            # width / height of every drawing

    def frame(t, hold):
        """t runs inside the shutter and drives the camera; hold stays put for one frame and drives the drawings."""
        step = twos(hold)
        k = ease((t - LIFT) / 1.10, 2.6)
        push = smooth((t - STARE) / 1.3)
        cam = dict(x=0, y=mix(.60, 1.62, k) - .10 * push, z=mix(2.06 - .10 * t, 3.40 - .05 * t, k) - .55 * push, tilt=mix(0, -.235, k) + .06 * push, fov=mix(40, 44, k),
                   roll=mix(1.5, 0, k), ap=24, sun=.9 + .06 * t, pat=1, cool=(.70, .62, .98), warm=(1.10, .98, .88))
        cam["focus"] = mix(cam["z"] - 1.05, cam["z"], smooth((t - LIFT - .08) / .5))

        layers = [dict(tex="farm", ord=0, z=-30, pts=card(.25, -2.13, -6.4, 6.0, 7.1, -.25, 1.25), mesh=(8, 8), blur=1)] + tiles("dirt", 4.2, -10.5, -6.4, 5, 3)
        if t < LIFT + .55:                                        # the hen that stares into the lens, then sinks out of the way
            shut = .86 < hold < 1.0
            layers.append(dict(tex="henface_shut" if shut else "henface", x=0, y=.08 - 1.05 * ease_in((t - LIFT - .02) / .50), z=1.05, h=.80, lit=.35,
                               warp=alive(.80, ratio["henface"], t, .35, tilt=4 * np.sign(np.sin(step * 7)) * (step > .3), breath=.002)))
        for h in hens:
            if h["z"] > 1.0 and t < LIFT + .8:
                continue
            on = hold > STARE + h["late"]                         # they all turn on the same word
            peck = max(0, np.sin(step * 5 + h["phase"])) ** 3 * (not on)
            pop = 1 + .10 * np.exp(-(hold - STARE - h["late"]) * 14) * on
            flip = h["flip"] and not on
            lean = -1 if flip != (h["kind"] == 1) else 1
            layers += [dict(tex=(FRONT if on else SIDE)[h["kind"]], x=h["x"], y=0, z=h["z"], h=h["h"] * pop, lit=1, flip=flip, rot=lean * 16 * peck), shadow(h["x"], h["z"] + .04, .55, .34)]
        up = hold > GULP
        nod = -.012 * (1 - spring(hold - GULP + .03, 3, 8)) if up else 0
        layers += [dict(tex="farmer_up" if up else "farmer", x=0, y=.10, z=0, h=1.72, lit=.7, mesh=(48, 24), warp=alive(1.72, ratio["farmer"], t, .58, tilt=1.2 * np.sin(t * 2.0), nod=nod, breath=.003)), shadow(0, .05, 1.0, .5)]
        return layers, cam, 18 if LIFT < t < LIFT + 1.1 else 4

    return frame
