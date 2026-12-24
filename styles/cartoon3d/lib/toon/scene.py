"""Scene container wiring world builder, per-frame animation, camera shots, and audio cues."""

from dataclasses import dataclass, field

from .core import Mesh
from .effects import Air


@dataclass
class Scene:
    length: float
    shots: list
    world: object
    animate: object
    cast: tuple = ()
    cues: tuple = ()
    fps: int = 30
    audio_start: float = 0.0
    music: float = 1.0
    shader: str = ""
    signs: tuple = ()
    decals: tuple = ()
    overlay: object = None
    reflect: bool = False  # opt-in planar mirror of everything above y=0 (sampled as u_reflect)
    _bounds: dict = field(init=False, repr=False, default_factory=dict)

    def __post_init__(self):
        if not self.shots:
            raise ValueError("Scene requires at least one Shot")
        if self.shots[0].start != 0.0:
            raise ValueError("First shot must start at 0.0s")
        total = round(self.length * self.fps)
        seen = set()
        for i, s in enumerate(self.shots):
            if s.name in seen:
                raise ValueError(f"Duplicate shot name: {s.name}")
            seen.add(s.name)
            f0 = round(s.start * self.fps)
            f1 = round(self.shots[i + 1].start * self.fps) if i + 1 < len(self.shots) else total
            self._bounds[s.name] = range(f0, f1)

    def frames(self, shot_name=None):
        if shot_name is None:
            return range(0, round(self.length * self.fps))
        return self._bounds[shot_name]

    def shot(self, frame_idx):
        chosen = self.shots[0]
        for s in self.shots:
            if frame_idx >= self._bounds[s.name].start:
                chosen = s
        return chosen

    def geometry(self, t, eye, active_shot):
        m = Mesh()
        m.glass = Mesh()
        m.air = Air()
        m.eye = eye
        m.shot = active_shot.name
        m.uniforms = dict(flash=0.0, burst=(0.0, 0.0, 0.0), normalBlend=0.98, glint=0.0)
        self.animate(m, t)
        return m
