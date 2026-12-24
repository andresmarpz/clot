"""A small sculpting kit for the showcase: shapes as distances, blocks chosen by noise, water and lava that flow.

A scene is a Python file that makes a `World`, carves and paints it, and calls `save`. The world becomes steps for
`clot edit`, so the scenes also show what Clot takes in one go. Needs numpy. See README.md beside this file.
"""
import os
import pathlib
import shutil
import subprocess
import sys

import numpy as np

AIR = 0


def clot():
    """The program: CLOT, or the one that was built here, or the one on the PATH."""
    root = pathlib.Path(__file__).resolve().parents[2]
    for p in (os.environ.get("CLOT"), root / "clot.exe", root / "clot"):
        if p and pathlib.Path(p).is_file():
            return str(p)
    return shutil.which("clot") or sys.exit("no clot: name it in the variable CLOT")


# Distances: below 0 is inside. `p` are the three grids x, y, z that World.near gives.

def ball(p, c, r):
    return np.sqrt((p[0] - c[0]) ** 2 + (p[1] - c[1]) ** 2 + (p[2] - c[2]) ** 2) - r


def egg(p, c, r):
    """An ellipsoid with three radii."""
    k = np.sqrt(((p[0] - c[0]) / r[0]) ** 2 + ((p[1] - c[1]) / r[1]) ** 2 + ((p[2] - c[2]) / r[2]) ** 2)
    return (k - 1) * min(r)


def rod(p, a, b, ra, rb=None):
    """From a to b, as thick as ra at a and rb at b, with round ends."""
    rb = ra if rb is None else rb
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = b - a
    t = np.clip(((p[0] - a[0]) * d[0] + (p[1] - a[1]) * d[1] + (p[2] - a[2]) * d[2]) / max(d @ d, 1e-9), 0, 1)
    return np.sqrt((p[0] - a[0] - t * d[0]) ** 2 + (p[1] - a[1] - t * d[1]) ** 2 + (p[2] - a[2] - t * d[2]) ** 2) - (ra + (rb - ra) * t)


def sheet(p, a, b, c, thick):
    """A flat triangle with some thickness: skin of a wing, cloth."""
    a, b, c = (np.asarray(v, float) for v in (a, b, c))
    n = np.cross(b - a, c - a)
    n = n / max(np.linalg.norm(n), 1e-9)
    off = (p[0] - a[0]) * n[0] + (p[1] - a[1]) * n[1] + (p[2] - a[2]) * n[2]
    out = np.abs(off) - thick / 2
    for u, v in ((a, b), (b, c), (c, a)):
        m = np.cross(v - u, n)
        m = m / max(np.linalg.norm(m), 1e-9)
        out = np.maximum(out, (p[0] - u[0]) * m[0] + (p[1] - u[1]) * m[1] + (p[2] - u[2]) * m[2])
    return out


def drum(p, c, r, h, top=None):
    """An upright cylinder on c, or a cone if `top`, the radius up there, differs."""
    top = r if top is None else top
    t = np.clip((p[1] - c[1]) / max(h, 1e-9), 0, 1)
    return np.maximum(np.sqrt((p[0] - c[0]) ** 2 + (p[2] - c[2]) ** 2) - (r + (top - r) * t), np.maximum(c[1] - p[1], p[1] - c[1] - h))


def block(p, a, b):
    """A box from corner a to corner b, both within."""
    return np.maximum.reduce([np.maximum(a[i] - p[i], p[i] - b[i]) for i in range(3)])


def blend(a, b, k):
    """Both, melted into each other over about k blocks."""
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1)
    return b + (a - b) * h - k * h * (1 - h)


def curve(points, n=40):
    """Points on a smooth line through the given ones (Catmull-Rom). More than three numbers each are fine: a radius."""
    q = np.asarray(points, float)
    q = np.vstack([2 * q[0] - q[1], q, 2 * q[-1] - q[-2]])
    out = []
    for i in range(1, len(q) - 2):
        for t in np.linspace(0, 1, n, endpoint=False):
            a, b, c, d = q[i - 1:i + 3]
            out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    return np.array(out + [q[-2]])


def noise(p, size, seed=0):
    """Smooth noise, 0 to 1, whose lumps are about `size` blocks wide."""
    out = 0
    q = [np.asarray(v, float) / size for v in p]
    i = [np.floor(v).astype(np.int64) for v in q]
    f = [(v - w) for v, w in zip(q, i)]
    f = [v * v * (3 - 2 * v) for v in f]
    for k in range(8):
        d = (k & 1, k >> 1 & 1, k >> 2)
        w = 1
        for a in range(3):
            w = w * (f[a] if d[a] else 1 - f[a])
        out = out + w * grain([i[a] + d[a] for a in range(3)], seed)
    return out


def grain(p, seed=0):
    """A number from 0 to 1 for each block, the same on every run and unrelated to its neighbours."""
    with np.errstate(over="ignore"):
        h = (np.asarray(p[0]).astype(np.int64).astype(np.uint64) * np.uint64(0x9E3779B97F4A7C15)) ^ (np.asarray(p[1]).astype(np.int64).astype(np.uint64) * np.uint64(0xBF58476D1CE4E5B9)) ^ (np.asarray(p[2]).astype(np.int64).astype(np.uint64) * np.uint64(0x94D049BB133111EB)) ^ np.uint64(seed * 7919 + 1)
        h = (h ^ (h >> np.uint64(30))) * np.uint64(0xBF58476D1CE4E5B9)
        h = (h ^ (h >> np.uint64(27))) * np.uint64(0x94D049BB133111EB)
        return ((h ^ (h >> np.uint64(31))) >> np.uint64(11)).astype(float) / 2.0 ** 53


class World:
    """Blocks in a box of x by y by z. `cells[y, z, x]` holds numbers into `names`."""

    def __init__(self, x, y, z):
        self.size = (x, y, z)
        self.cells = np.zeros((y, z, x), np.uint16)
        self.names = ["air"]
        self.stages = []

    def id(self, name):
        if name not in self.names:
            self.names.append(name)
        return self.names.index(name)

    def near(self, low, high):
        """The part between two corners: its slices, and the grids x, y, z of its blocks."""
        a = [max(0, int(np.floor(v))) for v in low]
        b = [min(self.size[i], int(np.ceil(high[i])) + 1) for i in range(3)]
        b = [max(a[i], b[i]) for i in range(3)]
        y, z, x = np.meshgrid(np.arange(a[1], b[1]), np.arange(a[2], b[2]), np.arange(a[0], b[0]), indexing="ij")
        return (slice(a[1], b[1]), slice(a[2], b[2]), slice(a[0], b[0])), (x, y, z)

    def put(self, where, inside, what, p=None, seed=0, only=None):
        """Fills where `inside` is true. `what` is a block, or a list of (share, block) that grain mixes, or a list with
        `by`: see `ramp`. `only="air"` keeps what is there, `only="solid"` paints only over blocks."""
        part = self.cells[where]
        m = np.asarray(inside, bool)
        if only == "air":
            m = m & (part == AIR)
        if only == "solid":
            m = m & (part != AIR)
        if isinstance(what, str):
            part[m] = self.id(what)
            return
        y, z, x = np.nonzero(m)
        g = grain((x + where[2].start, y + where[0].start, z + where[1].start), seed)
        self._mix(part, (y, z, x), g, what)

    def ramp(self, where, inside, value, blocks, rough=0.12, seed=0, only=None):
        """Fills where `inside` is true with blocks from the first (value 0) to the last (value 1), a little mixed at
        the borders: shading, layers of rock, a glow that fades."""
        part = self.cells[where]
        m = np.asarray(inside, bool)
        if only == "air":
            m = m & (part == AIR)
        if only == "solid":
            m = m & (part != AIR)
        y, z, x = np.nonzero(m)
        g = grain((x + where[2].start, y + where[0].start, z + where[1].start), seed) - 0.5
        v = np.broadcast_to(value, m.shape)[m] + g * rough * 2
        ids = np.array([self.id(b) for b in blocks], np.uint16)
        part[y, z, x] = ids[np.clip((v * len(blocks)).astype(int), 0, len(blocks) - 1)]

    def _mix(self, part, at, g, what):
        total, sum_ = sum(s for s, _ in what), 0
        out = np.zeros(len(g), np.uint16)
        for share, name in what:
            out[(g >= sum_ / total)] = self.id(name)
            sum_ += share
        part[at] = out

    def tube(self, points, what, seed=0, only=None, grow=0):
        """A thick line through points (x, y, z, radius)."""
        q = np.asarray(points, float)
        r = q[:, 3].max() + grow + 1
        where, p = self.near(q[:, :3].min(0) - r, q[:, :3].max(0) + r)
        d = np.full(p[0].shape, 1e9)
        for a, b in zip(q, q[1:]):
            # Only the blocks around this piece.
            lo = np.minimum(a[:3], b[:3]) - r - [where[2].start, where[0].start, where[1].start]
            hi = np.maximum(a[:3], b[:3]) + r + 1 - [where[2].start, where[0].start, where[1].start]
            s = tuple(slice(max(0, int(lo[i])), max(0, int(np.ceil(hi[i])) + 1)) for i in (1, 2, 0))
            d[s] = np.minimum(d[s], rod([v[s] for v in p], a[:3], b[:3], a[3] + grow, b[3] + grow))
        self.put(where, d <= 0, what, seed=seed, only=only)
        return where, p, d

    def surface(self):
        """Whether each block is solid with air on one of its sides at least."""
        s = self.cells != AIR
        full = np.pad(s, 1)
        closed = full[2:, 1:-1, 1:-1] & full[:-2, 1:-1, 1:-1] & full[1:-1, 2:, 1:-1] & full[1:-1, :-2, 1:-1] & full[1:-1, 1:-1, 2:] & full[1:-1, 1:-1, :-2]
        return s & ~closed

    def top(self):
        """Whether each block is solid with air above it: grass, snow and moss belong there."""
        s = self.cells != AIR
        up = np.zeros_like(s)
        up[:-1] = s[1:]
        return s & ~up

    def set(self, x, y, z, name):
        if 0 <= x < self.size[0] and 0 <= y < self.size[1] and 0 <= z < self.size[2]:
            self.cells[int(y), int(z), int(x)] = self.id(name)

    def get(self, x, y, z):
        return self.names[self.cells[int(y), int(z), int(x)]]

    def flow(self, springs, kind="water", limit=4_000_000):
        """Lets water or lava run from springs (x, y, z) as in the game: down where it can, else outwards, 7 blocks for
        water and 3 for lava, and first towards the nearest edge that it finds within 4 blocks (2 for lava)."""
        X, Y, Z = self.size
        step, reach = (1, 4) if kind == "water" else (2, 2)
        own = [self.id(kind)] + [self.id(f"{kind}[level={n}]") for n in range(1, 9)]
        level_of = {v: n for n, v in enumerate(own)}
        around = ((1, 0), (-1, 0), (0, 1), (0, -1))
        c = self.cells

        def free(x, y, z):
            return 0 <= x < X and 0 <= z < Z and 0 <= y and (c[y, z, x] == AIR or int(c[y, z, x]) in level_of)

        def falls(x, y, z):
            return y > 0 and free(x, y - 1, z)

        def far(x, y, z):
            """Steps from here to the nearest edge, or more than `reach`."""
            seen, ring = {(x, z)}, [(x, z)]
            for n in range(reach + 1):
                if any(falls(a, y, b) for a, b in ring):
                    return n
                ring = [(a + i, b + j) for a, b in ring for i, j in around if (a + i, b + j) not in seen and free(a + i, y, b + j)]
                seen.update(ring)
            return reach + 1

        todo = []
        for x, y, z in springs:
            c[y, z, x] = own[0]
            todo.append((x, y, z))
        done = 0
        while todo and done < limit:
            later = []
            for x, y, z in todo:
                done += 1
                n = level_of.get(int(c[y, z, x]))
                if n is None:
                    continue
                if falls(x, y, z):
                    if c[y - 1, z, x] == AIR:
                        c[y - 1, z, x] = own[8]
                        later.append((x, y - 1, z))
                    if n != 0:
                        continue
                    # A spring over a hole only falls.
                    continue
                if y == 0:
                    continue
                # A column that lands spreads like a spring.
                here = 0 if n in (0, 8) else n
                nxt = here + step
                if nxt > 7:
                    continue
                ways = [(x + i, z + j) for i, j in around if free(x + i, y, z + j)]
                d = {w: far(w[0], y, w[1]) for w in ways}
                best = min(d.values(), default=0)
                for (a, b), v in d.items():
                    if v > best:
                        continue
                    old = level_of.get(int(c[y, b, a]))
                    if old is None or (old not in (0, 8) and old > nxt):
                        c[y, b, a] = own[nxt]
                        later.append((a, y, b))
            todo = later

    def stage(self, name):
        """Remembers the world as it is now, for a film of how it grows."""
        self.stages.append((name, self.cells.copy()))

    def steps(self, old=None):
        """The lines for `clot edit` that lead from `old`, or from nothing, to this."""
        cells = self.cells
        change = cells != (np.zeros_like(cells) if old is None else old)
        Y, Z, X = cells.shape
        # Runs along x, then equal runs side by side along z, then equal plates along y.
        key = np.where(change, cells.astype(np.int32) + 1, 0)
        flat = np.pad(key, ((0, 0), (0, 0), (1, 1))).reshape(-1)
        edge = np.flatnonzero(flat[1:] != flat[:-1]) + 1
        value = flat[edge]
        start = edge[value > 0]
        end = np.append(edge[1:], len(flat))[value > 0]
        w = X + 2
        runs = np.stack([flat[start], start % w - 1, end - start, start // w // Z, start // w % Z], 1)
        runs = runs[np.lexsort((runs[:, 4], runs[:, 3], runs[:, 2], runs[:, 1], runs[:, 0]))]
        same = (np.diff(runs[:, :4], axis=0) == 0).all(1) & (np.diff(runs[:, 4]) == 1)
        first = np.flatnonzero(np.r_[True, ~same]) if len(runs) else np.zeros(0, int)
        deep = np.diff(np.r_[first, len(runs)])
        r = np.column_stack([runs[first], deep]) if len(runs) else np.zeros((0, 6), int)
        r = r[np.lexsort((r[:, 3], r[:, 5], r[:, 4], r[:, 2], r[:, 1], r[:, 0]))]
        same = (np.diff(r[:, [0, 1, 2, 4, 5]], axis=0) == 0).all(1) & (np.diff(r[:, 3]) == 1) if len(r) else np.zeros(0, bool)
        first = np.flatnonzero(np.r_[True, ~same]) if len(r) else np.zeros(0, int)
        high = np.diff(np.r_[first, len(r)])
        r = np.column_stack([r[first], high]) if len(r) else np.zeros((0, 7), int)
        # What is lower comes first, and what leans on others last.
        r = r[np.argsort(r[:, 3], kind="stable")]

        def span(a, n):
            return str(a) if n == 1 else f"{a}..{a + n - 1}"
        return [f"fill {span(x, n)},{span(y, h)},{span(z, d)} {self.names[k - 1]}" for k, x, n, y, z, d, h in r.tolist()]

    def save(self, path, keep_steps=False):
        """Writes the .litematic through `clot edit`, and says what it is."""
        path = pathlib.Path(path)
        path.unlink(missing_ok=True)
        lines = self.steps()
        text = path.with_suffix(".steps")
        text.write_text("\n".join(lines), encoding="utf-8")
        done = subprocess.run([clot(), "edit", str(path), "@" + str(text)], capture_output=True, text=True, encoding="utf-8")
        if not keep_steps:
            text.unlink()
        if done.returncode:
            sys.exit(done.stderr[:2000])
        print(f"{path.name}: {'x'.join(map(str, self.size))}, {int((self.cells != AIR).sum()):,} blocks of {len(self.names) - 1} kinds, {len(lines):,} steps")


def look(file, out, *args, size="1280x720"):
    """A picture of a file, with the options of `clot look`."""
    done = subprocess.run([clot(), "look", str(file), str(out), "--size", size, *args], capture_output=True, text=True, encoding="utf-8")
    if done.returncode:
        sys.exit(done.stderr[:2000])
