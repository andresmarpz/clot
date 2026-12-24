"""Cuts the launch film to its music: python cut.py FOLDER OUT.mp4 --fonts F [--music M.wav]. 37 bars at 174 beats a minute.

FOLDER holds what `live.py` and `dive.py` recorded, `slam`, `orbit` and `shatter` of `wordmark.py`, and `race.json`.
`film.py` draws the pages; here a graphics card adds what moves: blur, glow, shake, ink that floods. `--from` and `--to` in
beats render a part, and `--sheet` a sheet of stills.
"""
import argparse
import bisect
import json
import math
import pathlib
import statistics
import subprocess

import moderngl
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import castle
import film as p
from film import EDGE, FPS, GREY, GROUND, H, RED, W, WHITE

BEAT = 60 / 174
LENGTH = 148
SCENES = [("dragon", "dragon"), ("angel", "guardian"), ("falls", "skyfalls"), ("citadel", "citadel"), ("nightcity", "harbour")]

QUAD = "#version 330\nin vec2 at; out vec2 uv; void main() { uv = at * .5 + .5; gl_Position = vec4(at, 0, 1); }"
COMMON = """#version 330
in vec2 uv; out vec4 color; uniform float time;
float hash(vec2 q) { q = fract(q * vec2(123.34, 456.21)); q += dot(q, q + 45.32); return fract(q.x * q.y); }
float noise(vec2 q) { vec2 i = floor(q), f = fract(q), u = f * f * (3. - 2. * f);
  return mix(mix(hash(i), hash(i + vec2(1, 0)), u.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), u.x), u.y); }
"""
# Moves a picture, with the way it goes while the shutter is open, and lets ink flood from one into the other.
MOVE = COMMON + """
uniform sampler2D one, two; uniform vec4 pose, was; uniform float flood, key, split, expose; uniform vec3 ink; uniform float inked;
vec2 put(vec2 q, vec4 m) { q = (q - .5) * vec2(16. / 9., 1); float c = cos(m.w), s = sin(m.w);
  q = mat2(c, -s, s, c) * q / m.z; return q / vec2(16. / 9., 1) + .5 - m.xy; }
vec3 line(vec3 c) { return pow(c, vec3(2.2)); }
vec3 keyed(vec3 c) { float k = smoothstep(.012, .06, c.b - c.r); return mix(c, line(vec3(10. / 255.)), k * key); }
vec3 shot(vec2 q) {
  vec2 r = (q - .5) * split;
  vec3 a = keyed(vec3(line(texture(one, q + r).rgb).r, line(texture(one, q).rgb).g, line(texture(one, q - r).rgb).b));
  if (flood <= 0.) return a;
  vec3 b = keyed(line(texture(two, q).rgb));
  float far = length((q - .5) * vec2(1, .8)) / .64;
  float t = far * .55 + noise(q * vec2(21, 12)) * .27 + noise(q * vec2(112, 63)) * .18, f = flood * 1.15;
  return t < f ? b : t < f + .02 ? vec3(1.6, .06, .1) : a; }
void main() {
  vec3 sum = vec3(0); float jitter = hash(gl_FragCoord.xy + time);
  for (int i = 0; i < 20; i++) { float k = (float(i) + jitter) / 20.; sum += shot(put(uv, mix(was, pose, k))); }
  vec3 c = sum / 20. * expose;
  if (inked > 0.) { float l = dot(c, vec3(.3, .55, .15)); c = mix(c, mix(line(vec3(10. / 255.)), ink * 1.2, smoothstep(.02, .5, l)), inked); }
  color = vec4(c, 1); }"""
DOWN = """#version 330
in vec2 uv; out vec4 color; uniform sampler2D one; uniform float from_; uniform vec2 px;
void main() { vec3 s = vec3(0); for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++) s += texture(one, uv + vec2(x, y) * px).rgb * float((2 - abs(x)) * (2 - abs(y)));
  s /= 16.; float m = max(s.r, max(s.g, s.b)); color = vec4(from_ > 0. ? s * smoothstep(from_, from_ + .35, m) : s, 1); }"""
UP = """#version 330
in vec2 uv; out vec4 color; uniform sampler2D one, two; uniform vec2 px;
void main() { vec3 s = vec3(0); for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++) s += texture(one, uv + vec2(x, y) * px).rgb * float((2 - abs(x)) * (2 - abs(y)));
  color = vec4(s / 16. + texture(two, uv).rgb, 1); }"""
LAST = COMMON + """
uniform sampler2D one, glow_, over; uniform float glow, edge, invert, own; uniform vec4 flash; uniform vec2 slip;
void main() {
  vec3 g = texture(glow_, uv).rgb;
  // The light of the ink is red, however white what shines; that of a scene has its own colour.
  g = mix(vec3(max(g.r, max(g.g, g.b))) * vec3(1., .012, .016), g, own);
  vec3 c = texture(one, uv).rgb + g * glow;
  c += pow(flash.rgb, vec3(2.2)) * flash.a;
  float v = length((uv - .5) * vec2(1.1, 1)); c *= 1. - edge * smoothstep(.35, .85, v);
  // Rolls off softly instead of clipping.
  c = mix(c, 1. - exp(-c * 1.25), smoothstep(.6, 1.4, max(c.r, max(c.g, c.b))));
  c = pow(max(c, 0.), vec3(1. / 2.2));
  vec4 o = texture(over, uv + slip); c = mix(c, o.rgb, o.a);
  c = mix(c, mix(vec3(224., 32., 54.), vec3(12., 7., 8.), smoothstep(.1, .62, c.r)) / 255., invert);
  c += (hash(gl_FragCoord.xy * .37 + fract(time) * 91.) - .5) * .022;
  color = vec4(c, 1); }"""


class Stage:
    """The graphics card: takes a picture and how it moves, gives the frame."""

    def __init__(self):
        self.c = moderngl.create_standalone_context()
        self.quad = self.c.buffer(np.array([-1, -1, 1, -1, -1, 1, 1, 1], "f4").tobytes())
        self.programs = {}
        for name, source in (("move", MOVE), ("down", DOWN), ("up", UP), ("last", LAST)):
            q = self.c.program(vertex_shader=QUAD, fragment_shader=source)
            self.programs[name] = q, self.c.vertex_array(q, [(self.quad, "2f", "at")])
        self.one, self.two, self.over = self.c.texture((W, H), 3), self.c.texture((W, H), 3), self.c.texture((W, H), 4)
        self.big = self.target(W, H)
        self.small = [self.target(W >> k, H >> k) for k in range(1, 8)]
        self.back = [self.target(W >> k, H >> k) for k in range(1, 7)]
        self.end = self.c.framebuffer([self.c.texture((W, H), 3)])
        self.none = bytes(W * H * 4)

    def target(self, w, h):
        x = self.c.texture((w, h), 3, dtype="f2")
        x.repeat_x = x.repeat_y = False
        return self.c.framebuffer([x])

    def draw(self, name, into, textures, **values):
        q, v = self.programs[name]
        into.use()
        for i, (k, x) in enumerate(textures.items()):
            x.use(i)
            q[k] = i
        for k, x in values.items():
            if k in q:
                q[k] = x
        v.render(moderngl.TRIANGLE_STRIP)

    def frame(self, time, one, two=None, over=None, pose=(0, 0, 1, 0), was=None, flood=0.0, key=0.0, split=0.0, expose=1.0, ink=0.0, glow=0.5, floor=0.35, edge=0.35,
              flash=(1, 1, 1, 0), invert=0.0, slip=(0, 0), own=0.0):
        up = lambda im: im.transpose(Image.FLIP_TOP_BOTTOM).tobytes()
        self.one.write(up(one))
        if two is not None:
            self.two.write(up(two))
        self.over.write(up(over) if over is not None else self.none)
        for x in (self.one, self.two):
            x.repeat_x = x.repeat_y = False
        tones = tuple((v / 255) ** 2.2 for v in RED)
        self.draw("move", self.big, {"one": self.one, "two": self.two}, time=time, pose=tuple(pose), was=tuple(was or pose), flood=flood, key=key, split=split, expose=expose, ink=tones, inked=ink)
        last = self.big
        for i, x in enumerate(self.small):
            self.draw("down", x, {"one": last.color_attachments[0]}, from_=floor if i == 0 else 0.0, px=(1 / last.width, 1 / last.height))
            last = x
        for i in reversed(range(6)):
            self.draw("up", self.back[i], {"one": last.color_attachments[0], "two": self.small[i].color_attachments[0]}, px=(1 / last.width, 1 / last.height))
            last = self.back[i]
        self.draw("last", self.end, {"one": self.big.color_attachments[0], "glow_": last.color_attachments[0], "over": self.over}, time=time, glow=glow, edge=edge, flash=tuple(flash),
                  invert=invert, slip=tuple(slip), own=own)
        return Image.frombytes("RGB", (W, H), self.end.read(components=3, alignment=1)).transpose(Image.FLIP_TOP_BOTTOM)


def out(x, k=5.0):
    """Arrives fast and settles."""
    return 1 - math.exp(-k * max(x, 0.0))


def shake(t, since, much):
    """A blow that dies away: shift and turn."""
    a = much * math.exp(-since * 9) if since >= 0 else 0.0
    return a * math.sin(t * 91), a * math.cos(t * 77), a * 1.1 * math.sin(t * 63)


class Cut:
    def __init__(self, folder, clock, where):
        self.d, self.clock, self.where = folder, clock, where
        self.race = json.loads((folder / "race.json").read_text(encoding="utf-8"))
        self.dives = {int(x.name[:2]): sorted(x.glob("*.jpg")) for x in (folder / "dive").iterdir()}
        self.shots = {n: sorted((folder / n).glob("*.png")) + sorted((folder / n).glob("*.jpg")) for n in ("slam", "orbit", "shatter")}
        self.grown = {n: sorted((folder / f"{n}-grow").glob("*.png")) for n, _ in SCENES}
        self.blocks = {n: p.read(folder / f"{n}-fly")["blocks"] for n, _ in SCENES}
        self.ground = Image.new("RGB", (W, H), GROUND)

    # Helpers. `b` is the beat since the part began.

    def dive(self, n, b, beats):
        g = self.dives[n]
        return p.picture(g[min(int(b / beats * len(g)), len(g) - 1)])

    def words(self, lines, size=None):
        def make():
            s = size or 900
            # Two lines leave room for a caption under them.
            room, up = (1010, 0) if len(lines) == 1 else (880, 58)
            while max(p.font("word", s).getlength(x) for x in lines) > W - 130 or s * 1.0 * len(lines) > room:
                s -= 6
            im = Image.new("L", (W, H))
            for i, x in enumerate(lines):
                m = p.plate(x, s, 7 + len(x))
                im.paste(255, (int(W / 2 - m.width / 2), int(H / 2 + (i - (len(lines) - 1) / 2) * s * 0.95 - m.height / 2 - up)), m)
            return im
        return p.once(("words", tuple(lines), size), make)

    def card(self, lines, size=None, fill=RED):
        def make():
            im = self.ground.copy()
            im.paste(fill, (0, 0), self.words(lines, size))
            return im
        return p.once(("card", tuple(lines), size, fill), make)

    def slam(self, b, big=1.9, creep=0.035):
        """How large a word is: it falls onto the paper within a tenth of a second, then creeps on."""
        s = b * BEAT
        return 1 + (big - 1) * math.exp(-s * 42) + creep * s

    def word_shot(self, t, b, lines, invert=0.0, size=None, base=None, glow=0.42, much=0.02):
        s = b * BEAT
        x, y, r = shake(t, s, much)
        z, z0 = self.slam(b), self.slam(max(b - 0.045, 0))
        return dict(one=base or self.card(lines, size), pose=(x, y, z, r), was=(x * 0.5, y * 0.5, z0, r), glow=(glow if not invert else 0.06) * (1 + 2.0 * math.exp(-s * 14)), floor=0.05, invert=invert,
                    split=0.03 * math.exp(-s * 14), flash=(1, 0.12, 0.14, 0.55 * math.exp(-s * 30)))

    def window(self, lines, shot):
        """A shot seen through the letters."""
        im = self.ground.copy()
        im.paste(shot, (0, 0), self.words(lines))
        return im

    # The parts.

    def hook(self, t, b):
        """Whoever scrolls by decides within a second: fire, and what it is about, from the first frame on."""
        n, at, beats, line = [v for v in ((27, 0, 2, "AN AI BUILT THIS."), (28, 2, 2, f"{self.blocks['dragon']:,} BLOCKS."), (22, 4, 1, "AND THIS."), (26, 5, 1, "AND THIS."),
                                          (23, 6, 1, "AND THIS."), (24, 7, 1, "AND THIS.")) if v[1] <= b][-1]
        q = b - at
        s = q * BEAT
        im = self.dive(n, q, beats)
        dark = np.asarray(im.resize((32, 18))).mean() < 75

        def make():
            size = 340
            while p.font("word", size).getlength(line) > W - 130:
                size -= 4
            m = p.plate(line, size, 7 + len(line))
            letters = Image.new("L", (W, H))
            letters.paste(255, ((W - m.width) // 2, H - 60 - (m.height + size) // 2), m)
            o = Image.new("RGBA", (W, H))
            o.paste((0, 0, 0, 255), (0, 0), letters.filter(ImageFilter.GaussianBlur(22)).point(lambda v: int(v * 0.8)))
            o.paste((*WHITE, 255), (0, 0), letters)
            return o
        x, y, a = shake(t, s, 0.03 if b >= 2 else 0.0)
        first = b < 2
        return dict(one=Image.composite(im, self.ground, self.fade()), over=p.once(("hook", line), make), pose=(x, y, 1.02 if not first else 1.0, a), glow=0.6 if dark else 0.08, floor=0.42 if dark else 0.85,
                    own=1.0, expose=2.0 if dark else 1.05, split=0 if first else 0.02 * math.exp(-s * 9), flash=(1, 0.35, 0.2, 0 if first else 0.16 * math.exp(-s * 24)),
                    slip=(0, 0 if first else 0.03 * math.exp(-s * 26)))

    def fade(self):
        """Darker towards the lower edge, for the words there."""
        def make():
            y = np.clip((np.linspace(0, 1, H) - 0.6) / 0.4, 0, 1)
            return Image.fromarray(np.repeat((255 * (1 - 0.72 * y)).astype("uint8")[:, None], W, 1))
        return p.once("fade", make)

    def intro(self, t, b):
        if b < 8:
            return self.hook(t, b)
        cues = [(8, ["NOW"], 0), (9, ["LET IT"], 1), (10, ["SEE."], 2), (12, ["LET"], 1), (13, ["IT"], 0), (14, ["SEE."], 2), (15.5, None, 0)]
        at, lines, how = [c for c in cues if c[0] <= b][-1]
        if lines is None:
            return dict(one=self.ground)
        base = None
        if how == 2:
            n = [1, 4, 7, 10, 13, 15][int((b - at) * 3) % 6]
            base = self.window(lines, self.dive(n, 0.3 + (b - at) % 1 * 0.4, 1))
        return self.word_shot(t, b - at, lines, float(how == 1), base=base, much=0.012 + 0.012 * b / 16)

    def drop(self, t, b):
        s = b * BEAT
        x, y, r = shake(t, s, 0.045)
        if b < 8:
            g = self.shots["slam"]
            im = p.picture(g[min(int(s * FPS + 0.5), len(g) - 1)])
            beat = b % 1 * BEAT
            z = 1 + 0.12 * math.exp(-s * 8) + 0.02 * math.exp(-beat * 10)
            return dict(one=im, pose=(x, y, z, r), was=(-x, -y, z + 0.05 * math.exp(-s * 10), -r), key=1.0, glow=0.9 + 2.2 * math.exp(-s * 5), floor=0.12, own=1.0, expose=1.35 + 1.5 * math.exp(-s * 9),
                        split=0.02 * math.exp(-s * 5), flash=(1, 0.35, 0.2, 0.9 * math.exp(-s * 16)), edge=0.5)
        b -= 8
        # At double speed, so only the even frames.
        g = [x for x in self.shots["orbit"] if int(x.stem) % 2 == 0]
        im = p.picture(g[min(int(b / 8 * len(g)), len(g) - 1)])
        o = Image.new("RGBA", (W, H))
        rows = [("a ", "[stupidly fast]", " minecraft"), ("renderer for ai agents.",), ("real ", "[light]", ". real ", "[shadows]", "."), ("a picture after ", "[every edit]", ".")]
        for i, parts in enumerate(rows):
            if b >= i:
                go = (1 - out((b - i) * BEAT, 22)) * 160
                p.rich(o, (EDGE - go, 640 + i * 92), list(parts), 60)
        q = b % 1 * BEAT
        return dict(one=im, over=o, pose=(0, 0, 1.0 + 0.015 * math.exp(-q * 10), 0), key=1.0, expose=0.62, glow=0.8, floor=0.1, edge=0.8, own=1.0)

    def caption(self, s, y=H - 56):
        o = Image.new("RGBA", (W, H))
        p.text(o, (W / 2, y), s, 42, WHITE, anchor="ms")
        return o

    def castle(self, t, b):
        """The same recorded times twice: as they were, then at half their speed, as nobody can follow the first."""
        total = self.clock["at"][-1]
        if b < 4:
            return self.build(t, b * BEAT, 1)
        if b < 7:
            look = self.word_shot(t, b - 4, [f"{total:.1f}", "SECONDS"], 1.0 if b < 5 else 0.0, much=0.045)
            return dict(look, over=self.caption("75 edits, 75 pictures at 1080p." + (f" {self.where}." if self.where else "")) if b >= 4.5 else None)
        return self.build(t, (b - 7) * BEAT, 2)

    def build(self, t, s, slow):
        at = self.clock["at"]
        total, real = at[-1], s / slow
        now = min(real, total)
        done = bisect.bisect_right(at, now)
        im = p.page("real time" if slow == 1 else "half speed")
        shot = p.picture(self.d / "castle" / f"{max(done - 1, 0):04}.png")
        p.frame(im, shot if done else self.ground, 570, 200, 1254)
        for k, x in enumerate(["an agent wrote these", "75 edits beforehand.", "this is clot at work."] if slow == 1 else ["too fast to see?", "the same run again,", "at half its speed."]):
            p.text(im, (EDGE, 262 + 46 * k), x, 32, GREY)
        over = (real - total) * slow
        p.word(im, (EDGE, 640), f"{now:.2f}", 230, WHITE if over < 0 else RED)
        p.text(im, (EDGE, 704), "seconds", 38)
        p.text(im, (EDGE, 822), f"{done} edits", 38)
        p.text(im, (EDGE, 872), f"{done} pictures", 38)
        p.bar(im, (570, 940), 1254, 26, now / total, s, 1, 0.6 if over < 0 else 0.0)
        if self.where:
            p.text(im, (1824, 1012), self.where, 30, GREY, anchor="rs")
        z = 1 + 0.018 * s / 2.5
        x, y, r = shake(t, over, 0.012)
        q = s if slow == 2 else 9
        return dict(one=im, pose=(x, y, z, r * 0.3), was=(x + 0.08 * math.exp(-q * 30), y, z, r * 0.3), glow=0.03 + (0.6 * math.exp(-over * 6) if over >= 0 else 0), floor=0.5, edge=0.25,
                    flash=(1, 0.12, 0.14, 0.5 * math.exp(-over * 14) if over >= 0 else 0.4 * math.exp(-q * 20)))

    def each(self, t, b):
        if b < 4:
            # From one picture to the next, so what lies between the calls counts too.
            at = self.clock["at"]
            ms = statistics.median(y - x for x, y in zip([0] + at, at)) * 1000
            look = self.word_shot(t, b, [f"{ms:.0f} MS"], 1.0 if b < 2 else 0.0, much=0.05)
            # A line that a screen explains better than a number.
            say = "one edit and its picture, light and shadows included." if b < 2 else "about one frame of your 60 hz screen." if 16 < ms < 17.5 else "the median of the 75."
            return dict(look, over=self.caption(say) if b > 0.5 else None)
        # What the agent writes, a word on each half beat, over the picture that it made.
        k = min(int((b - 4) * 2), 7)
        n, verb = [(2, "CYL"), (7, "WALLS"), (14, "CONE"), (17, "COPY"), (24, "ROOF"), (31, "FILL"), (43, "CONE"), (74, "LOOK.")][k]
        base = p.once(("under", n), lambda: p.printed(p.picture(self.d / "castle" / f"{n:04}.png"), self.d / "castle" / "0074.png").point(lambda v: int(v * 0.8)))
        im = base.copy()
        im.paste(WHITE, (0, 0), self.words([verb], 430))
        step = next((s for s in castle.STEPS[n].split("\n") if s.upper().startswith(verb)), "")
        o = Image.new("RGBA", (W, H))
        if step:
            p.text(o, (W / 2, H - 70), step[:60], 38, WHITE, anchor="ms")
        q = (b - 4) % 0.5
        return dict(self.word_shot(t, q, [verb], base=im, glow=0.16, much=0.015), over=o)

    def builds(self, t, b):
        i, b = int(b // 8), b % 8
        name, title = SCENES[i]
        s = b * BEAT
        g = self.grown[name]
        if b < 2:
            u = b / 2
            k = min(int(u ** 0.8 * len(g)), len(g) - 1)
            im = p.once(("print", name, k), lambda: p.printed(p.picture(g[k]), g[-1]))
            p.kept.pop(("print", name, k - 1), None)
            o = Image.new("RGBA", (W, H))
            p.text(o, (EDGE, H - 70), f"edit {k + 1} of {len(g)}, sped up", 36, GREY)
            z = 1.0 + 0.1 * u * u
            return dict(one=im, over=o, pose=(0, 0, z, 0), was=(0, 0, z - 0.004, 0), glow=0.5, floor=0.05, edge=0.5, flash=(1, 0.1, 0.1, 0.3 * math.exp(-s * 30)))
        cut = int((b - 2) // 2)
        q = (b - 2) % 2
        im = self.dive(i * 3 + cut, q, 2)
        o = Image.new("RGBA", (W, H))
        r = b - 2
        size, go = 150, (1 - out(r * BEAT, 16)) * 500
        m = p.plate(title.upper(), size, 11)
        # The name as black letters in a red patch, as large as a poster.
        box = Image.new("L", (m.width + 60, m.height + 30))
        ImageDraw.Draw(box).rectangle((12, 12, box.width - 12, box.height - 12), fill=255)
        patch = p.once(("patch", title), lambda: p.rough(box, 12, 34, 5))
        y = H - 110 - box.height
        o.paste((*RED, 255), (int(EDGE - go), y), patch)
        o.paste((*GROUND, 255), (int(EDGE - go) + 30, y + 15), m)
        n = int(self.blocks[name] * out(r * BEAT, 5)) if r < 4 else self.blocks[name]
        p.stamp(o, (EDGE - go * 1.4, H - 52), f"{n:,} BLOCKS", 40, 3)
        x, y, a = shake(t, q * BEAT, 0.03 if cut == 0 else 0.012)
        dark = np.asarray(im.resize((32, 18))).mean() < 60
        night = 1.55 if dark else 1.0
        look = dict(one=im, over=o, pose=(x, y, 1.015, a), was=(-x, -y, 1.015, -a), glow=0.45 if dark else 0.05, floor=0.5 if dark else 0.85, own=1.0, expose=night, edge=0.3, split=0.012 * math.exp(-q * BEAT * 12))
        if cut == 0:
            f = q * BEAT / 0.2
            if f < 1:
                look.update(one=p.once(("print", name, len(g) - 1), lambda: p.printed(p.picture(g[-1]), g[-1])), two=im, flood=f)
            look["flash"] = (1, 0.35, 0.3, 0.3 * math.exp(-q * BEAT * 18))
        return look

    def chart(self, t, b):
        r = self.race
        n, b = int(b // 8), b % 8
        tab = r["tabs"][n]
        _, mine, other = next(v for v in tab["rows"] if v[0] == r["headline"])
        x = other / mine
        x = f"{x:.1f}×" if x < 10 else f"{x:.0f}×"
        s = b * BEAT
        if b < 2:
            o = Image.new("RGBA", (W, H))
            look = self.word_shot(t, b, [x, "FASTER"], 1.0 if b < 1 else 0.0, much=0.03)
            if b >= 0.5:
                p.text(o, (W / 2, H - 42), f"than {tab['rival']} at drawing a {r['headline']}", 40, WHITE, anchor="ms")
            return dict(look, over=o)
        im = p.race_page(r, n, (b - 2) * BEAT, t)
        z = 1 + 0.02 * (b - 2) / 6
        q = (b - 2) * BEAT
        return dict(one=im, pose=(0, 0, z, 0), was=(0.10 * math.exp(-q * 30), 0, z, 0), glow=0.05 + 0.5 * math.exp(-q * 7), floor=0.12, edge=0.2, flash=(1, 0.12, 0.14, 0.4 * math.exp(-q * 25)))

    def finale(self, t, b):
        if b < 12:
            k, q = int(b), b % 1
            x, y, a = shake(t, q * BEAT, 0.02)
            im = self.dive(15 + k, q, 1)
            dark = np.asarray(im.resize((32, 18))).mean() < 60
            look = dict(one=im, pose=(x, y, 1.02, a), was=(-x, -y, 1.02 + 0.06 * math.exp(-q * 9), -a), glow=0.45 if dark else 0.05, floor=0.5 if dark else 0.85, own=1.0, expose=1.6 if dark else 1.0, split=0.02 * math.exp(-q * 5),
                        flash=(1, 0.3, 0.3, 0.35 * math.exp(-q * BEAT * 28)))
            say = {0: "BUILD.", 2: "LOOK.", 4: "BUILD.", 6: "LOOK.", 8: "FASTER.", 9: "FASTER.", 10: "FASTER.", 11: "FASTER."}.get(k)
            if say:
                o = Image.new("RGBA", (W, H))
                m = self.words([say], 560)
                o.paste((*(WHITE if k < 8 else RED), 255), (0, 0), m)
                look.update(over=o, slip=(0, 0.02 * math.exp(-q * BEAT * 30)))
            return look
        if b < 14:
            k, q = int((b - 12) * 2), (b - 12) % 0.5
            name = SCENES[k][0]
            im = p.once(("print", name, len(self.grown[name]) - 1), lambda: p.printed(p.picture(self.grown[name][-1]), self.grown[name][-1]))
            z = 1.25 - 0.2 * out(q * BEAT, 14)
            return dict(one=im, pose=(0, 0, z, 0), was=(0, 0, z + 0.06, 0), glow=0.05 if k % 2 else 0.5, floor=0.05, invert=float(k % 2), flash=(1, 0.2, 0.2, 0.4 * math.exp(-q * 20)))
        q = b - 14
        if q > 1.75:
            return dict(one=self.ground)
        g = self.shots["shatter"]
        im = p.picture(g[min(int(q / 1.75 * len(g)), len(g) - 1)])
        s = q * BEAT
        x, y, a = shake(t, s, 0.06)
        return dict(one=im, pose=(x, y, 1.02 + 0.1 * q, a), was=(-x, -y, 1.02 + 0.1 * q - 0.02, -a), key=1.0, expose=1.4 + 2 * math.exp(-s * 10), glow=1.1 + 2 * math.exp(-s * 7), floor=0.1, own=1.0,
                    split=0.03 * math.exp(-s * 6), flash=(1, 0.4, 0.35, 0.85 * math.exp(-s * 18)))

    def ending(self, t, b):
        s = b * BEAT
        im = p.once("ending", p.ending_page)
        x, y, a = shake(t, s, 0.03)
        z = 1 + 0.35 * math.exp(-s * 20) + 0.006 * s
        dark = min(max((b - 11) / 1, 0), 1)
        return dict(one=im, pose=(x, y, z, a), was=(0, 0, z + 0.3 * math.exp(-s * 26), 0), glow=0.045 + 2.0 * math.exp(-s * 5), floor=0.1, edge=0.25, flash=(1, 0.14, 0.14, 0.9 * math.exp(-s * 13)),
                    expose=1 - 0.9 * dark)

    def look(self, t):
        b = t / BEAT + 1e-6
        for begin, end, part in ((0, 16, self.intro), (16, 32, self.drop), (32, 48, self.castle), (48, 56, self.each), (56, 96, self.builds), (96, 120, self.chart), (120, 136, self.finale), (136, LENGTH, self.ending)):
            if begin <= b < end:
                return part(t, b - begin)
        return dict(one=self.ground)


def main():
    a = argparse.ArgumentParser()
    a.add_argument("folder", type=pathlib.Path)
    a.add_argument("out", type=pathlib.Path)
    a.add_argument("--fonts", type=pathlib.Path, required=True)
    a.add_argument("--music", type=pathlib.Path)
    a.add_argument("--clock", type=pathlib.Path)
    a.add_argument("--where", default="")
    a.add_argument("--from", dest="first", type=float, default=0)
    a.add_argument("--to", type=float, default=LENGTH)
    a.add_argument("--sheet", type=float, help="a sheet with a picture each so many beats, instead of a film")
    o = a.parse_args()
    p.folder_of_fonts = o.fonts
    clock = json.loads(o.clock.read_text(encoding="utf-8")) if o.clock else p.read(o.folder / "castle")
    cut, stage = Cut(o.folder, clock, o.where), Stage()
    if o.sheet:
        beats = np.arange(o.first, o.to, o.sheet)
        wide = 5
        sheet = Image.new("RGB", (wide * 384, math.ceil(len(beats) / wide) * 216))
        for i, b in enumerate(beats):
            im = stage.frame(b * BEAT, **cut.look(b * BEAT)).resize((384, 216), Image.LANCZOS)
            ImageDraw.Draw(im).text((4, 2), f"{b:g}", fill=(120, 255, 120))
            sheet.paste(im, (i % wide * 384, i // wide * 216))
        sheet.save(o.out)
        return
    first, last = round(o.first * BEAT * FPS), round(o.to * BEAT * FPS)
    sound = ["-ss", str(first / FPS), "-i", str(o.music)] if o.music else []
    run = subprocess.Popen(
        ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-"] + sound
        + "-vf scale=out_color_matrix=bt709:out_range=tv -c:v libx264 -profile:v high -pix_fmt yuv420p -crf 16 -preset medium -g 60".split()
        + "-colorspace bt709 -color_primaries bt709 -color_trc bt709 -c:a aac -b:a 256k -ar 48000 -movflags +faststart -t".split() + [str((last - first) / FPS), str(o.out)], stdin=subprocess.PIPE)
    for n in range(first, last):
        run.stdin.write(stage.frame(n / FPS, **cut.look(n / FPS)).tobytes())
    run.stdin.close()
    if run.wait():
        raise SystemExit("ffmpeg failed")
    print(f"{(last - first) / FPS:.2f} seconds")


if __name__ == "__main__":
    main()