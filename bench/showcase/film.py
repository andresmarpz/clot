"""The pages of the launch film, for `cut.py`, in the language of https://blood-lang.org, as Clot is written in Blood.

Black paper, one crimson ink, rough stamps, halftone. The bars of the benchmark are the shader of that site (MIT, Anomaly)
in numpy. The fonts, all under the Open Font License, are in site/vendor/landing-base/public/fonts of
https://github.com/anomalyco/blood; `folder_of_fonts` names a copy. It needs numpy, Pillow, fonttools and brotli.
"""
import io
import json
import math

import numpy as np
from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H, FPS = 1920, 1080, 60
GROUND, RED, WET = (10, 10, 10), (220, 31, 58), (244, 104, 118)
WHITE, GREY, DIM, LINE = (242, 242, 242), (162, 162, 162), (104, 104, 104), (52, 50, 48)
EDGE = 96
FACES = {"text": "openmono-kinky-400", "head": "openmono-cond-500", "bold": "openmono-brand-700", "word": "anton"}
fonts, pictures, kept = {}, {}, {}
folder_of_fonts = None


def unpacked(face):
    """A web font as Pillow can read it."""
    f, out = TTFont(folder_of_fonts / (FACES[face] + ".woff2")), io.BytesIO()
    f.flavor = None
    f.save(out)
    return out.getvalue()


def font(face, size):
    if (face, size) not in fonts:
        fonts[face, size] = ImageFont.truetype(io.BytesIO(once(("font", face), lambda: unpacked(face))), size)
    return fonts[face, size]


def once(key, make):
    if key not in kept:
        kept[key] = make()
    return kept[key]


def clamp(x, low=0.0, high=1.0):
    return max(low, min(high, x))


def spring(t, k=170.0):
    """Critically damped, as the bars of the site."""
    w = math.sqrt(k) * max(t, 0.0)
    return 1 - (1 + w) * math.exp(-w)


def noise(w, h, cell, seed):
    """Smooth noise from 0 to 1."""
    r = np.random.default_rng(seed).random((int(h / cell) + 4, int(w / cell) + 4)).astype(np.float32)
    im = Image.fromarray(r).resize((int(r.shape[1] * cell), int(r.shape[0] * cell)), Image.BICUBIC)
    return np.asarray(im)[:h, :w]


def rough(mask, amount, cell, seed):
    """The edge of a print: every point of the plate is a little off."""
    m = np.asarray(mask, np.float32)
    h, w = m.shape
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    dx, dy = (noise(w, h, cell, seed + k) * 0.6 + noise(w, h, max(cell / 3.2, 2.2), seed + 2 + k) * 0.4 - 0.5 for k in (0, 1))
    x = np.clip(x + dx * amount, 0, w - 1.001)
    y = np.clip(y + dy * amount, 0, h - 1.001)
    i, j = y.astype(int), x.astype(int)
    v, u = y - i, x - j
    out = (m[i, j] * (1 - u) + m[i, j + 1] * u) * (1 - v) + (m[i + 1, j] * (1 - u) + m[i + 1, j + 1] * u) * v
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))


def paper():
    """The ground, with a little grain."""
    def make():
        g = (np.random.default_rng(4).random((H, W, 1)) * 5 - 1.5).astype(np.float32)
        return Image.fromarray(np.clip(np.full((H, W, 3), GROUND, np.float32) + g, 0, 255).astype(np.uint8))
    return once("paper", make).copy()


def text(im, xy, s, size=32, fill=WHITE, face="text", anchor="ls"):
    ImageDraw.Draw(im).text(xy, s, font=font(face, size), fill=fill, anchor=anchor)
    return font(face, size).getlength(s)


def plate(s, size, seed=7, ink=0.0):
    """A word of the wordmark's face as a rough mask."""
    def make():
        f = font("word", size)
        box = f.getbbox(s, anchor="ls")
        m = Image.new("L", (box[2] - box[0] + 24, box[3] - box[1] + 24))
        ImageDraw.Draw(m).text((12 - box[0], 12 - box[1]), s, font=f, fill=255, anchor="ls")
        return rough(m, 3 + size / 75, 10 + size / 14, seed)
    return once(("plate", s, size, seed), make)


def word(im, xy, s, size, fill=RED, middle=False):
    m = plate(s, size, 7 + len(s))
    x, y = (xy[0] - m.width // 2, xy[1] - m.height // 2) if middle else (xy[0] - 12, xy[1] - m.height + 12)
    im.paste(fill, (int(x), int(y)), m)
    return m.width - 24


def stamp(im, xy, s, size=32, seed=0):
    """Black capitals on a rough patch of red. Returns how wide it is."""
    f = font("bold", size)
    pad, wide = size * 0.3, f.getlength(s)
    w, h = int(wide + 2 * pad), int(size * 1.36)

    def make():
        m = Image.new("L", (w + 16, h + 16))
        ImageDraw.Draw(m).rounded_rectangle((8, 8, w + 8, h + 8), 3, fill=255)
        return rough(m, size * 0.2, size * 0.42, seed + len(s) * 5)
    im.paste(RED, (int(xy[0]) - 8, int(xy[1] - size * 1.02) - 8), once(("stamp", s, size, seed), make))
    ImageDraw.Draw(im).text((xy[0] + pad, xy[1]), s, font=f, fill=GROUND, anchor="ls")
    return w


def rich(im, xy, parts, size=32, fill=WHITE):
    """Text in which a part in brackets is a stamp."""
    x = xy[0]
    for i, p in enumerate(parts):
        if p.startswith("["):
            x += stamp(im, (x, xy[1]), p[1:-1].upper(), size, i)
        else:
            x += text(im, (x, xy[1]), p, size, fill)
    return x


def cube(im, at, r):
    """Clot's own mark: a block, its three sides as three tones of one ink."""
    def make():
        layers = []
        c, s = r * math.cos(math.pi / 6), r / 2
        o = r + 12
        for k, shape in enumerate([[(0, -r), (c, -s), (0, 0), (-c, -s)], [(-c, -s), (0, 0), (0, r), (-c, s)], [(c, -s), (0, 0), (0, r), (c, s)]]):
            m = Image.new("L", (int(2 * o), int(2 * o)))
            ImageDraw.Draw(m).polygon([(x + o, y + o) for x, y in shape], fill=255)
            m = np.asarray(rough(m, 2 + r / 45, 10 + r / 8, 3))
            tone = [1.0, 0.62, 0.3][k]
            layers.append(m * (screen(m.shape[1], m.shape[0], 3) < tone))
        return Image.fromarray(np.maximum.reduce(layers).astype(np.uint8))
    m = once(("cube", r), make)
    im.paste(RED, (int(at[0] - m.width / 2), int(at[1] - m.height / 2)), m)


def screen(w, h, cell):
    """The dither of the site: interleaved gradient noise, `cell` pixels to the dot."""
    def make():
        y, x = np.mgrid[0:(h + cell - 1) // cell, 0:(w + cell - 1) // cell].astype(np.float64)
        d = np.modf(52.9829189 * np.modf(0.06711056 * x + 0.00583715 * y)[0])[0]
        return d.repeat(cell, 0).repeat(cell, 1)[:h, :w].astype(np.float32)
    return once(("screen", w, h, cell), make)


def bar(im, xy, w, h, part, t, seed, moving, lost=False):
    """A bar of the benchmark: ink in light that moves, and hatching for what the other still has to run."""
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    end = max(4.0, clamp(part) * w)
    if lost:
        out = np.where((((x + y) % 9) < 2.8)[..., None], 71, 23).repeat(3, 2).astype(np.uint8)
        out[:, int(end):] = GROUND
    else:
        def field():
            return noise(w * 2 + 900, h + 20, 34, 40 + seed), noise(w * 2 + 900, h + 20, 21, 60 + seed)
        a, b = once(("field", w, h, seed), field)
        k = int(t * 26) % 800
        n1, n2 = a[:h, k:k + w], b[:h, 800 - k:800 - k + w]
        light = np.clip(0.5 + 0.5 * np.sin(x / 48 * 2.1 - t * 0.9 + n1 * 6) * np.sin(y / 22 * 2.8 + t * 0.7 + n2 * 6), 0, 1) ** 1.3
        along = np.clip(x / end, 0, 1)
        tip = np.clip((along - 0.68) / 0.32, 0, 1)
        tip = tip * tip * (3 - 2 * tip)
        lit = 0.44 + 0.6 * light + tip * (0.28 + moving * 0.6) + moving * 0.36
        ink = np.array(RED) + (np.array(WET) - RED) * (np.clip((along - 0.55) / 0.45, 0, 1) * moving)[..., None]
        out = np.where((screen(w, h, 2) < lit)[..., None], ink, GROUND)
        rest = np.where((((x + y) % 10) < 1.9)[..., None], 38, 10).repeat(3, 2)
        rest[:1], rest[-1:], rest[:, -1:] = 44, 44, 44
        out = np.where((x <= end)[..., None], out, rest).astype(np.uint8)
    im.paste(Image.fromarray(out), (int(xy[0]), int(xy[1])))


def picture(path):
    if path not in pictures:
        if len(pictures) > 6:
            pictures.pop(next(iter(pictures)))
        im = Image.open(path).convert("RGB")
        pictures[path] = im if im.size == (W, H) else im.resize((W, H), Image.LANCZOS)
    return pictures[path]


def tones(im, cell):
    """The light of a picture in small, and where its sky is. The edge beside the sky has some of it, so it is left out."""
    small = np.asarray(im.resize((W // cell, H // cell), Image.BOX), np.float32)
    # The sky has one colour in each row.
    sky = Image.fromarray(((np.abs(small - small[:, :1]).max(2) < 5) * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(3))
    return small @ np.array([0.35, 0.5, 0.15], np.float32) / 255, np.asarray(sky) > 0


def printed(im, whole, cell=3):
    """A picture as a print in one ink on black paper, from the darkest to the brightest of the `whole` build."""
    def range_():
        light, sky = tones(picture(whole), cell)
        return np.percentile(light[~sky], (3, 97))
    dark, bright = once(("range", whole), range_)
    light, sky = tones(im, cell)
    light = np.clip((light - dark) / (bright - dark), 0, 1)
    light = np.where(sky, 0, 0.06 + 0.94 * light ** 0.85)
    dots = screen(W // cell, H // cell, 1) < light
    out = np.full((*dots.shape, 3), GROUND, np.uint8)
    out[dots] = RED
    out[dots & (light > 0.97)] = WET
    return Image.fromarray(out).resize((W, H), Image.NEAREST)


def read(folder):
    return json.loads((folder / "times.json").read_text(encoding="utf-8"))


def lockup(im, x, y, size):
    """The mark and the name, from the left edge."""
    cap = font("word", size).getbbox("C", anchor="ls")
    high = -cap[1]
    cube(im, (x + high * 0.45, y - high / 2), int(high * 0.53))
    word(im, (x + high * 1.08, y), "CLOT", size)


def page(name, tabs=None, at=0, glide=1.0, was=0):
    """The page that all else stands on: a heading in the rail, tabs over the body."""
    im = paper()
    text(im, (EDGE, 150), name.upper(), 46, WHITE, "head")
    if tabs:
        d, x, places = ImageDraw.Draw(im), 570, []
        for i, s in enumerate(tabs):
            w = text(im, (x, 150), s.upper(), 34, WHITE if i == at else GREY)
            d.line((x, 172, x + w, 172), fill=(80, 80, 80))
            places.append((x, w))
            x += w + 44
        a, b = places[was], places[at]
        x, w = a[0] + (b[0] - a[0]) * glide, a[1] + (b[1] - a[1]) * glide
        m = Image.new("L", (int(w) + 16, 22))
        ImageDraw.Draw(m).rectangle((8, 8, w + 8, 13), fill=255)
        im.paste(RED, (int(x) - 8, 161), rough(m, 6, 11, 5))
    return im


def frame(im, shot, x, y, w):
    h = round(w * H / W)
    im.paste(shot.resize((w, h), Image.LANCZOS), (x, y))
    ImageDraw.Draw(im).rectangle((x - 1, y - 1, x + w, y + h), outline=LINE)


def times(x):
    """How many times as fast, as the film writes it."""
    return f"{x:.1f}\u00d7" if x < 10 else f"{x:.0f}\u00d7"


def ms(x):
    return f"{x:.1f} ms" if x < 10 else f"{x:,.0f} ms"


def race_page(r, n, t, seconds):
    """The benchmark in three steps: from zero to a picture, one edit, and then both for all builds."""
    im = page("really fast", [v["name"] for v in r["parts"]] + ["all five builds"], n, spring(t, 420), max(n - 1, 0))
    text(im, (EDGE, 984), r["machine"], 28, DIM)
    if n == 2:
        return all_page(im, r["all"], t)
    part = r["parts"][n]
    mine, (rival, other) = part["clot"], part["others"][0]
    # The multiplier with the two times it comes from.
    w = stamp(im, (EDGE, 262), times(other / mine), 34)
    text(im, (EDGE + w + 14, 262), "faster", 32, GREY)
    for k, s in enumerate(["means", f"{ms(mine)}", "instead of", f"{ms(other)}."]):
        text(im, (EDGE, 312 + k * 50), s, 32, WHITE if k % 2 else GREY)
    text(im, (570, 262), r["build"], 30, DIM)
    text(im, (1500, 262), "time", 30, GREY, anchor="rs")
    text(im, (1824, 262), "Clot is", 30, GREY, anchor="rs")
    # A tool that takes far longer than the rest gets a bar that is cut, or the others couldn't be seen.
    whole = part["others"][1][1]
    for k, (label, x) in enumerate([("Clot", mine), *part["others"]]):
        y, m = 350 + k * 106, spring(t - 0.03 * k)
        text(im, (570, y), label, 34, RED if k == 0 else WHITE)
        bar(im, (850, y - 30), 450, 40, min(x / whole, 1.0) * m, seconds, k, clamp(4 * m * (1 - m)), k > 0)
        if x > whole:
            ImageDraw.Draw(im).polygon([(1236, y + 14), (1252, y - 34), (1268, y - 34), (1252, y + 14)], fill=GROUND)
        text(im, (1500, y), ms(x), 34, anchor="rs")
        if k:
            text(im, (1824, y), times(x / mine) + " faster", 34, RED, anchor="rs")
    for k, s in enumerate(part["notes"]):
        text(im, (570, 816 + k * 42), s, 27, GREY)
    return im


def all_page(im, r, t):
    """All builds beside the closest rival, first from zero and then for an edit."""
    for k, s in enumerate(["against", r["rival"] + ",", "the closest", "of the three."]):
        text(im, (EDGE, 262 + k * 50), s, 32, WHITE if k == 1 else GREY)
    for x, s in ((1230, r["heads"][0]), (1824, r["heads"][1])):
        text(im, (x, 262), s, 30, WHITE, anchor="rs")
    for x, s in ((930, "Clot"), (1080, r["rival"]), (1524, "Clot"), (1674, r["rival"])):
        text(im, (x, 316), s, 22, RED if s == "Clot" else GREY, anchor="rs")
    for k, (label, *both) in enumerate(r["rows"]):
        y = 382 + k * 84
        ImageDraw.Draw(im).line((570, y + 28, 1824, y + 28), fill=LINE)
        text(im, (570, y), label, 32)
        if t < 0.03 * k:
            continue
        for x, (mine, other) in zip((0, 594), (both[:2], both[2:])):
            text(im, (930 + x, y), ms(mine), 32, anchor="rs")
            text(im, (1080 + x, y), ms(other), 32, GREY, anchor="rs")
            text(im, (1230 + x, y), times(other / mine), 34, RED, anchor="rs")
    for k, s in enumerate(r["notes"]):
        text(im, (570, 858 + k * 42), s, 27, GREY)
    return im


def ending_page():
    im = paper()
    lockup(im, EDGE, 420, 270)
    rich(im, (EDGE, 540), ["your minecraft builds. ", "[in milliseconds]", "."], 46)
    x = EDGE
    for s, on in (("TERMINAL", True), ("BROWSER", False), ("AGENT", False)):
        w = text(im, (x, 672), s, 34, WHITE if on else GREY)
        ImageDraw.Draw(im).line((x, 694, x + w, 694), fill=RED if on else (80, 80, 80), width=5 if on else 1)
        x += w + 44
    ImageDraw.Draw(im).rectangle((EDGE, 726, W - EDGE, 846), fill=(19, 18, 17), outline=LINE)
    x = EDGE + 40 + text(im, (EDGE + 40, 798), "clot look ", 36, (255, 66, 88))
    text(im, (x, 798), "castle.litematic castle.png", 36)
    text(im, (EDGE, 930), "github.com/andresmarpz/clot", 40, WHITE)
    text(im, (EDGE, 984), "free and open source. written in blood. windows, macos, linux.", 32, GREY)
    text(im, (EDGE, 1030), "needs your own copy of minecraft for the textures. not affiliated with mojang or anomaly.", 26, DIM)
    return im
