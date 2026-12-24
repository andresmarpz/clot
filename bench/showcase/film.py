"""Composes the launch film from what `live.py` recorded: python film.py FOLDER OUT.mp4. Silent, 1920x1080, 60 a second.

FOLDER holds `castle` (from `steps`), and `NAME-grow` and `NAME-fly` for each scene of SCENES, all at 1920x1080. Every time
on the screen comes from their `times.json`, or from `race.json`: {"machine": TEXT, "build": TEXT, "note": TEXT,
"tools": [[NAME, MILLISECONDS], ...]}. Without that file the race is left out. `--clock F` plays the castle by the clock of
another `times.json`: pictures are the same on every system, times aren't. It needs ffmpeg, Pillow and fonts of Windows.
"""
import argparse
import bisect
import json
import pathlib
import subprocess

from PIL import Image, ImageDraw, ImageFont

import castle

W, H, FPS = 1920, 1080, 60
SANS, LIGHT, MONO = (f"C:/Windows/Fonts/{n}.ttf" for n in ("segoeuib", "segoeui", "CascadiaMono"))
WHITE, SOFT, GOLD, DARK = (255, 255, 255), (196, 206, 224), (255, 206, 92), (12, 16, 28)
SCENES = [("angel", "Guardian"), ("falls", "Skyfalls"), ("dragon", "Dragon"), ("citadel", "Citadel"), ("nightcity", "Night harbour")]
fonts, pictures, pictures_dark = {}, {}, {}


def font(face, size):
    return fonts.setdefault((face, size), ImageFont.truetype(face, size))


def ease(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def text(im, xy, s, size, fill=WHITE, face=SANS, anchor="ls", alpha=1.0):
    """Text with a thin shadow."""
    if alpha <= 0:
        return
    f = font(face, size)
    box = [int(v) for v in ImageDraw.Draw(im).textbbox(xy, s, font=f, anchor=anchor)]
    box = [max(box[0] - 8, 0), max(box[1] - 8, 0), min(box[2] + 8, W), min(box[3] + 8, H)]
    part = im.crop(box)
    d, at = ImageDraw.Draw(part), (xy[0] - box[0], xy[1] - box[1])
    d.text((at[0] + 2, at[1] + 2), s, font=f, fill=DARK, anchor=anchor)
    d.text(at, s, font=f, fill=fill, anchor=anchor)
    im.paste(Image.blend(im.crop(box), part, min(alpha, 1.0)), box[:2])


def dusk(im, top, alpha=0.72):
    """Darkens the upper or the lower part of a picture softly, so that text reads on any sky."""
    if (top, alpha) not in pictures_dark:
        line = Image.new("L", (1, 340))
        line.putdata([round(255 * alpha * ease(1 - y / 339 if top else y / 339)) for y in range(340)])
        pictures_dark[top, alpha] = line.resize((W, 340))
    im.paste(DARK, (0, 0 if top else H - 340), pictures_dark[top, alpha])


def shade(im, box, alpha):
    part = im.crop(box)
    im.paste(Image.blend(part, Image.new("RGB", part.size, DARK), alpha), box[:2])


def picture(path):
    if path not in pictures:
        if len(pictures) > 8:
            pictures.pop(next(iter(pictures)))
        im = Image.open(path).convert("RGB")
        pictures[path] = im if im.size == (W, H) else im.resize((W, H), Image.LANCZOS)
    return pictures[path].copy()


class Film:
    def __init__(self, out):
        self.p = subprocess.Popen(
            ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-"]
            + "-vf scale=out_color_matrix=bt709:out_range=tv -c:v libx264 -profile:v high -pix_fmt yuv420p -crf 17 -preset slow -g 60".split()
            + "-colorspace bt709 -color_primaries bt709 -color_trc bt709 -movflags +faststart".split() + [str(out)], stdin=subprocess.PIPE)
        self.n, self.last = 0, None

    def add(self, im):
        self.last = im
        self.p.stdin.write(im.tobytes())
        self.n += 1

    def hold(self, seconds):
        for _ in range(round(seconds * FPS)):
            self.add(self.last)

    def end(self):
        self.p.stdin.close()
        if self.p.wait():
            raise SystemExit("ffmpeg failed")
        print(f"{self.n / FPS:.1f} seconds")


def read(folder):
    return json.loads((folder / "times.json").read_text(encoding="utf-8"))


def opening(film, folder, seconds):
    """What this is, over the dragon."""
    frames = sorted((folder / "dragon-fly").glob("*.png"))
    for f in range(int(seconds * FPS)):
        im = picture(frames[len(frames) * 3 // 10 + f // 2])
        dusk(im, False, 0.85)
        text(im, (W // 2, H - 122), "Let your AI agent see what it builds", 76, anchor="ms")
        text(im, (W // 2, H - 58), "Clot draws Minecraft builds after every edit", 40, GOLD, LIGHT, "ms")
        film.add(im)


def castle_live(film, folder, clock):
    """In real time: each picture appears when it was there. The edits were written before, which the film says."""
    title = "75 edits, 75 pictures, in real time"
    line = "Edits an AI wrote beforehand, played through Clot"
    at = clock["at"]
    for f in range(int(at[-1] * FPS) + 1):
        now = f / FPS
        done = bisect.bisect_right(at, now)
        im = picture(folder / f"{max(done - 1, 0):04}.png") if done else blank(folder)
        head(im, title, line, f"{now:.1f} s")
        text(im, (W - 72, 178), f"edit {done} of {len(at)}", 34, SOFT, LIGHT, "rs")
        film.add(im)
    im = picture(folder / f"{len(at) - 1:04}.png")
    head(im, title, line, f"{at[-1]:.1f} s", GOLD)
    text(im, (W - 72, 178), f"{clock['where']}", 34, SOFT, LIGHT, "rs")
    film.add(im)
    film.hold(1.8)


def blank(folder):
    """Before the first picture: its sky, without the build."""
    im = picture(folder / "0000.png")
    return im.crop((0, 0, 1, H)).resize((W, H))


def head(im, title, line, right="", colour=WHITE):
    dusk(im, True)
    text(im, (70, 112), title, 58)
    text(im, (72, 164), line, 34, SOFT, LIGHT)
    if right:
        text(im, (W - 70, 130), right, 92, colour, anchor="rs")


def castle_steps(film, folder, seconds):
    """Again, slower, with what the agent wrote."""
    steps = castle.STEPS
    for f in range(int(seconds * FPS)):
        i = min(int(f / (seconds * FPS) * len(steps)), len(steps) - 1)
        im = picture(folder / f"{i:04}.png")
        shade(im, (0, H - 330, W, H), 0.62)
        head(im, "Slower: what the agent writes, and what it sees", f"edit {i + 1} of {len(steps)}")
        lines = [(n, s) for n in range(max(i - 4, 0), i + 1) for s in steps[n].split("\n")][-6:]
        for k, (n, s) in enumerate(lines):
            text(im, (70, H - 272 + k * 46), (s[:92] + " …") if len(s) > 93 else s, 30, WHITE if n == i else (132, 144, 168), MONO)
        film.add(im)


def scene(film, folder, name, title, grow, fly):
    a, b = folder / f"{name}-grow", folder / f"{name}-fly"
    t = read(a)
    count, blocks = len(t["at"]), read(b)["blocks"]
    for f in range(int(grow * FPS)):
        i = min(int(f / (grow * FPS) * count), count - 1)
        im = picture(a / f"{i:04}.png")
        label(im, title, f"{blocks:,} blocks", f"edit {i + 1} of {count}, sped up", ease(f / 12))
        film.add(im)
    film.hold(0.35)
    frames = sorted(b.glob("*.png"))
    for f in range(int(fly * FPS)):
        im = picture(frames[min(int(f / (fly * FPS) * len(frames)), len(frames) - 1)])
        if f < 14:
            im = Image.blend(picture(a / f"{count - 1:04}.png"), im, ease(f / 14))
        label(im, title, f"{blocks:,} blocks", "", 1)
        film.add(im)


def label(im, title, line, right, alpha):
    dusk(im, False)
    text(im, (70, H - 116), title, 64, alpha=alpha)
    text(im, (72, H - 62), line, 38, GOLD, LIGHT, alpha=alpha)
    text(im, (W - 70, H - 62), right, 34, SOFT, LIGHT, "rs", alpha)


def race(film, folder, slower=10):
    r = json.loads((folder / "race.json").read_text(encoding="utf-8"))
    tools = sorted(r["tools"], key=lambda v: v[1])
    top, wide = tools[-1][1], 1060
    # So slow that the first bars can be told apart; the last one is not waited for.
    until = min(top / 1000 * slower, 6.0)
    for f in range(int((until + 2.5) * FPS)):
        now = min(f / FPS, until) / slower * 1000
        im = Image.new("RGB", (W, H), DARK)
        text(im, (110, 170), "From nothing to the finished picture", 64)
        text(im, (112, 226), f"{r['build']}, {slower}x slower than real", 34, SOFT, LIGHT)
        for k, (name, ms) in enumerate(tools):
            y, mine = 340 + k * 128, name.startswith("Clot")
            full = wide * min(now, ms) / (until / slower * 1000)
            text(im, (110, y + 46), name, 40, WHITE if mine else SOFT)
            d = ImageDraw.Draw(im)
            d.rounded_rectangle((470, y, 470 + max(full, 8), y + 62), 8, fill=GOLD if mine else (92, 108, 142))
            if now >= ms:
                text(im, (490 + full, y + 46), f"{ms:,.0f} ms", 40, GOLD if mine else SOFT)
            elif f / FPS >= until:
                text(im, (490 + full, y + 46), f"… {ms:,.0f} ms", 40, SOFT)
        for k, s in enumerate(r["note"].split("\n")):
            text(im, (112, H - 110 + k * 38), s, 27, (150, 162, 186), LIGHT)
        film.add(im)


def card(film, path, seconds):
    back = picture(path)
    shade(back, (0, 0, W, H), 0.55)
    for f in range(int(seconds * FPS)):
        im, a = back.copy(), ease(f / 25)
        text(im, (W // 2, 470), "Clot", 190, anchor="ms", alpha=a)
        text(im, (W // 2, 570), "Your agent builds Minecraft, and sees every step", 52, anchor="ms", alpha=a)
        text(im, (W // 2, 690), "github.com/andresmarpz/clot", 50, GOLD, MONO, "ms", ease((f - 20) / 25))
        text(im, (W // 2, 760), "Free and open source, for Windows, macOS and Linux. Written in Blood", 34, SOFT, LIGHT, "ms", ease((f - 20) / 25))
        film.add(im)


def main():
    a = argparse.ArgumentParser()
    a.add_argument("folder", type=pathlib.Path)
    a.add_argument("out", type=pathlib.Path)
    a.add_argument("--clock", type=pathlib.Path)
    a.add_argument("--where", default="", help="the machine of the times")
    a.add_argument("--only", help="names of scenes with commas, to look at a part")
    o = a.parse_args()
    film = Film(o.out)
    names = o.only.split(",") if o.only else ["opening", "castle"] + [n for n, _ in SCENES] + ["race", "card"]
    if "opening" in names:
        opening(film, o.folder, 2.4)
    if "castle" in names:
        clock = json.loads(o.clock.read_text(encoding="utf-8")) if o.clock else read(o.folder / "castle")
        castle_live(film, o.folder / "castle", dict(clock, where=o.where))
        castle_steps(film, o.folder / "castle", 8)
    for name, title in SCENES:
        if name in names and (o.folder / f"{name}-fly").exists():
            scene(film, o.folder, name, title, 3.4, 2.6)
    if "race" in names and (o.folder / "race.json").exists():
        race(film, o.folder)
    if "card" in names:
        film_end = sorted((o.folder / "angel-fly").glob("*.png"))
        card(film, film_end[len(film_end) // 2], 4)
    film.end()


if __name__ == "__main__":
    main()