"""Fast flights for the film, each frame the mean of several pictures of Clot, so that speed blurs: python dive.py FOLDER BUILDS.

BUILDS holds NAME/NAME.litematic of each scene. A flight goes by a shot of the scene: it whips in, slows down where the shot
is, and whips out, so that a cut on the beat falls into the blur. FOLDER gets NN-NAME-SHOT/0000.jpg and so on.
"""
import argparse
import importlib
import io
import math
import pathlib
import time

import numpy as np
from PIL import Image

from live import Server, eye

# Scene, shot, hour, degrees around, how much nearer it comes, climb in blocks, frames.
MAIN = [
    ("dragon", "hero", "day", 60, 0.45, -40, 42), ("dragon", "close", "dusk", -46, 0.3, 24, 42), ("dragon", "coils", "day", 70, 0.35, 50, 42),
    ("angel", "hero", "dusk", -60, 0.45, 60, 42), ("angel", "close", "dusk", 50, 0.35, -30, 42), ("angel", "sword", "day", -50, 0.3, -60, 42),
    ("falls", "hero", "day", 60, 0.4, -60, 42), ("falls", "close", "day", -44, 0.25, 26, 42), ("falls", "volcano", "dusk", 50, 0.3, 24, 42),
    ("citadel", "hero", "dusk", -56, 0.45, 70, 42), ("citadel", "close", "dusk", 54, 0.3, -36, 42), ("citadel", "gate", "night", -34, 0.25, 14, 42),
    ("nightcity", "night", "night", 26, 0.25, 30, 42), ("nightcity", "close", "night", -26, 0.2, 14, 42), ("nightcity", "hero", "dusk", 60, 0.45, -50, 42),
]
LAST = [
    ("dragon", "close", "night", 60, 0.3, -20, 22), ("falls", "lagoon", "dusk", 40, 0.2, 12, 22), ("angel", "low", "dusk", -50, 0.3, 30, 22),
    ("citadel", "falls", "day", 40, 0.25, 20, 22), ("nightcity", "spire", "night", 40, 0.2, 40, 22), ("dragon", "tower", "dusk", -60, 0.3, 40, 22),
    ("falls", "night", "night", 60, 0.4, -40, 22), ("angel", "night", "night", 60, 0.4, 40, 22), ("citadel", "night", "night", -60, 0.4, 60, 22),
    ("nightcity", "harbour", "night", 24, 0.2, 16, 22), ("dragon", "hero_dusk", "dusk", -70, 0.45, 60, 22), ("falls", "dusk", "dusk", -60, 0.4, 50, 22),
]
# The first seconds. They begin where the others are at half, at rest: the very first frame has to be a good picture.
HOOK = [("dragon", "fire", "night", -44, 0.7, -14, 42), ("dragon", "eye", "night", 50, 0.5, 10, 42)]
# The guardian once it stands: past the water, then from the other side.
STANDS = [("angel", "fall", "dusk", -56, 0.35, 34, 83), ("angel", "day", "dusk", 44, 0.35, -50, 83)]


def way(u):
    """Fast, slow, fast: from -1 to 1, near 0 for long."""
    v = 2 * u - 1
    return 0.34 * v + 0.66 * v ** 5


def main():
    a = argparse.ArgumentParser()
    a.add_argument("folder", type=pathlib.Path)
    a.add_argument("builds", type=pathlib.Path)
    a.add_argument("--size", default="1920x1080")
    a.add_argument("--blur", type=int, default=6, help="pictures for each frame")
    a.add_argument("--every", type=int, default=1, help="only each so many frames, to look")
    a.add_argument("--only", help="numbers with commas")
    o = a.parse_args()
    linear = (np.arange(256) / 255.0) ** 2.2
    server, open_ = None, None
    for n, (name, shot, hour, turn, near, climb, frames) in sorted(enumerate(MAIN + LAST + HOOK + STANDS), key=lambda v: v[1][0]):
        if o.only and str(n) not in o.only.split(","):
            continue
        if open_ != name:
            if server:
                server.close()
            server, open_ = Server((o.builds / name).resolve()), name
            server.call("open", file=f"{name}.litematic")
        view = dict(eye(importlib.import_module(name).SHOTS[shot]), size=o.size, time=hour)
        at, to = (np.array([float(v) for v in view[k].split(",")]) for k in ("from", "to"))
        out = o.folder / f"{n:02}-{name}-{shot}"
        out.mkdir(parents=True, exist_ok=True)
        begin, count = time.perf_counter(), 0
        for f in range(0, frames, o.every):
            total = 0
            # The shutter is open for 0.7 of a frame.
            for k in range(o.blur):
                u = min((f + 0.7 * k / o.blur) / (frames - 1), 1)
                w = way(0.5 + u / 2 if 0 <= n - len(MAIN + LAST) < len(HOOK) else u)
                angle = math.radians(turn) * w
                d = at - to
                s = 1 + near * abs(w) if w < 0 else 1 - 0.3 * near * w
                e = to + s * np.array([d[0] * math.cos(angle) + d[2] * math.sin(angle), d[1], d[2] * math.cos(angle) - d[0] * math.sin(angle)])
                e[1] += climb * abs(w)
                picture = server.call("look", **dict(view, **{"from": ",".join(f"{v:.3f}" for v in e)}))[1]
                total = total + linear[np.asarray(Image.open(io.BytesIO(picture)).convert("RGB"))]
                count += 1
            mean = (np.clip(total / o.blur, 0, 1) ** (1 / 2.2) * 255 + 0.5).astype(np.uint8)
            Image.fromarray(mean).save(out / f"{f:04}.jpg", quality=96, subsampling=0)
        print(f"{out.name}: {(time.perf_counter() - begin) / count * 1000:.0f} ms for a picture", flush=True)
    server.close()


if __name__ == "__main__":
    main()