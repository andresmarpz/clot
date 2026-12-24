"""The word CLOT as a colossal build that slams together, is flown through, and shatters. Drawn by Clot.

    python wordmark.py still OUT.png [--size 1920x1080]      the finished word
    python wordmark.py slam|orbit|shatter [--size WxH] [--frames 0,21,62] [--out FOLDER] [--sub 3]
    python wordmark.py sheet FOLDER OUT.png                  a contact sheet, with the sky keyed to black

Every picture is one edit and one look through `clot mcp`. Needs numpy and Pillow, and CLOT in the environment.
"""
import argparse
import io
import json
import math
import os
import pathlib
import statistics
import sys
import time

import numpy as np
from PIL import Image, ImageDraw

import live
import voxel

HERE = pathlib.Path(__file__).resolve().parent

# The box of the build. Its corners carry an unseen block each, so that coordinates never move.
X, Y, Z = 260, 160, 230
BACK, DEPTH = 60, 14
FRONT = BACK + DEPTH - 1        # the z of the front face
CAP = 60
BASE = 46                       # the y of the foot of the letters

CAPPED = "red_mushroom_block[up=true,down=true,north=true,south=true,east=true,west=true]"
NAMES = ["air", "redstone_block", "red_concrete", "red_wool", "nether_wart_block", "red_nether_bricks",
         "magma_block", "shroomlight", CAPPED, "lava", "ochre_froglight", "blackstone",
         "light[level=15]", "light[level=14]", "light[level=13]", "light[level=12]", "light[level=11]",
         "light[level=10]", "light[level=9]", "light[level=8]", "light[level=0]"]
ID = {n: i for i, n in enumerate(NAMES)}
MARK = ID["light[level=0]"]


def light(level):
    return ID[f"light[level={int(max(8, min(15, level)))}]"]


# ------------------------------------------------------------------ the letters

WIDTHS = {"C": 31, "L": 28, "O": 33, "T": 32}
GAP = 5
# Where each letter begins: the C has a wider gap after it, so that the L never closes its mouth.
STARTS = [0, 39, 72, 110]
WORD = STARTS[3] + WIDTHS["T"]
LEFT = (X - WORD) // 2


def glyph(letter, s=8):
    """A heavy condensed capital, `CAP` high, drawn large and shrunk to blocks."""
    w = WIDTHS[letter]
    im = Image.new("L", (w * s, CAP * s), 0)
    d = ImageDraw.Draw(im)

    def poly(points, fill=255):
        d.polygon([(x * s, y * s) for x, y in points], fill=fill)

    def round_box(x0, y0, x1, y1, r, fill=255):
        d.rounded_rectangle([x0 * s, y0 * s, x1 * s - 1, y1 * s - 1], r * s, fill=fill)

    if letter == "L":
        poly([(0, 0), (15, 0), (15, 46), (28, 46), (28, 60), (0, 60)])
    elif letter == "T":
        poly([(0, 0), (32, 0), (32, 14), (24, 14), (23.6, 60), (8.4, 60), (8, 14), (0, 14)])
    elif letter == "O":
        round_box(0, 0, 33, 60, 14)
        round_box(11.5, 12.5, 21.5, 47.5, 5, 0)
    else:
        round_box(0, 0, 31, 60, 14)
        round_box(12, 12.5, 20, 47.5, 4.5, 0)
        poly([(16, 23), (32, 21.5), (32, 39.5), (16, 38)], 0)
    return np.asarray(im.resize((w, CAP), Image.BOX)) > 127


def letters():
    """The front face as a mask (row 0 at the foot), and which letter each column belongs to."""
    mask = np.zeros((CAP + 4, X), bool)
    who = np.full(X, -1)
    for i, letter in enumerate("CLOT"):
        at = LEFT + STARTS[i]
        g = glyph(letter)[::-1]
        w = g.shape[1]
        mask[2:CAP + 2, at:at + w] = g
        who[max(at - 2, 0):at + w + 2] = i
    return mask, who


def rough(mask):
    """Edges as cut with a knife: pushed in and out a little, then long thin wedges gouged from the outline.
    Returns the mask and, for each cell, how deep a gouge is there."""
    h, w = mask.shape
    y, x = np.mgrid[0:h, 0:w]
    zero = np.zeros_like(x)
    nx = (voxel.noise((x, y, zero), 2.3, 3) - .5) * 1.9 + (voxel.noise((x, y, zero), 7, 4) - .5) * 1.2
    ny = (voxel.noise((x, y, zero), 2.3, 5) - .5) * 1.9 + (voxel.noise((x, y, zero), 7, 6) - .5) * 1.2
    out = mask[np.clip(np.rint(y + ny), 0, h - 1).astype(int), np.clip(np.rint(x + nx), 0, w - 1).astype(int)]
    edge = out & ~(np.roll(out, 1, 0) & np.roll(out, -1, 0) & np.roll(out, 1, 1) & np.roll(out, -1, 1))
    deep = np.zeros((h, w), np.uint8)
    rs = np.random.default_rng(11)
    ey, ex = np.nonzero(edge)
    s = 6
    for n, i in enumerate(rs.permutation(len(ex))[:34]):
        px, py = ex[i], ey[i]
        # Towards the inside of the letter, mostly along one slant, as the strokes of a gouge run.
        ang = math.radians(rs.choice([18, 198]) + rs.uniform(-9, 9))
        dx, dy = math.cos(ang), math.sin(ang)
        ahead = (int(np.clip(py + dy * 3, 0, h - 1)), int(np.clip(px + dx * 3, 0, w - 1)))
        if not out[ahead]:
            dx, dy = -dx, -dy
        long, wide = rs.uniform(5, 12), rs.uniform(1.2, 2.8)
        im = Image.new("L", (w * s, h * s), 0)
        d = ImageDraw.Draw(im)
        a = (px - dx * 2, py - dy * 2)
        d.polygon([((a[0] - dy * wide / 2 + .5) * s, (a[1] + dx * wide / 2 + .5) * s),
                   ((a[0] + dy * wide / 2 + .5) * s, (a[1] - dx * wide / 2 + .5) * s),
                   ((px + dx * long + .5) * s, (py + dy * long + .5) * s)], fill=255)
        cut = (np.asarray(im.resize((w, h), Image.BOX)) > 90) & out
        deep[cut] = np.maximum(deep[cut], 3 if n % 3 else 5)
    return out, deep


def erode(m, n=1):
    for _ in range(n):
        m = m & np.roll(m, 1, 0) & np.roll(m, -1, 0) & np.roll(m, 1, 1) & np.roll(m, -1, 1)
    return m


def dilate(m, n=1):
    for _ in range(n):
        m = m | np.roll(m, 1, 0) | np.roll(m, -1, 0) | np.roll(m, 1, 1) | np.roll(m, -1, 1)
    return m


def cracks(mask):
    """The borders between plates of crust: cells that are about as near to two of the scattered middles."""
    h, w = mask.shape
    rs = np.random.default_rng(4)
    step = 13
    pts = np.array([(x + rs.uniform(-5, 5), y + rs.uniform(-5, 5))
                    for y in range(-6, h + 12, step) for x in range(LEFT - 8, LEFT + WORD + 14, step)])
    y, x = np.mgrid[0:h, 0:w]
    zero = np.zeros_like(x)
    qx = x + (voxel.noise((x, y, zero), 4, 21) - .5) * 4
    qy = y + (voxel.noise((x, y, zero), 4, 22) - .5) * 4
    d = np.full((h, w), 1e9)
    d2 = d.copy()
    for px, py in pts:
        e = np.hypot(qx - px, qy - py)
        nearer = e < d
        d2 = np.where(nearer, d, np.minimum(d2, e))
        d = np.minimum(d, e)
    open_ = voxel.noise((x, y, zero), 11, 23)
    return mask & (d2 - d < .95) & (open_ > .40), open_


def word():
    """All cells of the finished word as `cells[y, x, z]` over the face (z from the back), and the lamps before it."""
    mask0, who = letters()
    mask, deep = rough(mask0)
    h, w = mask.shape
    y, x = np.mgrid[0:h, 0:w]
    zero = np.zeros_like(x)
    cube = np.zeros((h, w, DEPTH), np.uint8)
    z3 = np.arange(DEPTH)
    cx, cy, cz = x[:, :, None] + 0 * z3, y[:, :, None] + 0 * z3, z3[None, None, :] + 0 * x[:, :, None]

    g = voxel.grain((cx, cy, cz), 2)
    # The core: what shows through chips, cracks and breaks.
    core = np.where(g < .50, ID["magma_block"], np.where(g < .80, ID["shroomlight"], ID["nether_wart_block"]))
    # The flanks: dark, so that the face stands out.
    n3 = voxel.noise((cx, cy, cz), 4, 8)
    flank = np.where(n3 + (g - .5) * .35 > .52, ID["nether_wart_block"], ID["red_nether_bricks"])
    flank = np.where((np.abs(voxel.noise((cx, cy * 1.6, cz), 6, 9) - .5) < .022), ID["magma_block"], flank)
    solid = mask[:, :, None] & np.ones(DEPTH, bool)
    border = mask & ~erode(mask, 1)
    skin = border[:, :, None] & solid
    cube[:, :, :DEPTH] = np.where(solid, core, 0)
    cube[skin] = flank[skin]

    # The face: plates of crimson, hatched in the shade on the right and at the foot as a woodcut would.
    tone = voxel.noise((x, y, zero), 8, 31) * .75 + voxel.grain((x, y, zero), 32) * .25
    face = np.where(tone > .49, ID["redstone_block"], np.where(tone > .36, ID["red_wool"], ID["red_concrete"]))
    shade = mask & (~np.roll(mask, -4, 1) | ~np.roll(mask, 4, 0))
    hatch = shade & (((x - y) % 4) < 2)
    face = np.where(hatch, ID["nether_wart_block"], face)
    face = np.where(shade & ~hatch, ID["red_concrete"], face)
    # A lit rim along the top and left, which draws the outline.
    rim = border & (~np.roll(mask, -1, 0) | ~np.roll(mask, 1, 1))
    face = np.where(rim, ID[CAPPED], face)
    cube[:, :, -1] = np.where(mask, face, 0)
    cube[:, :, -2] = np.where(mask & ~border, face, cube[:, :, -2])
    cube[:, :, 0] = np.where(mask, np.where(hatch, ID["red_nether_bricks"], face), 0)
    # A ragged molten edge along the foot of each letter, and drops that hang from it.
    foot = mask & ~np.roll(mask, 1, 0)
    molten = foot & (voxel.noise((x, y, zero), 3, 35) > .42)
    cube[:, :, -1][molten] = ID["magma_block"]
    cube[:, :, -2][molten] = ID["shroomlight"]
    # Chamfer: some of the outline does not come all the way to the front.
    soft = border & (voxel.grain((x, y, zero), 33) < .28)
    cube[:, :, -1][soft] = 0

    # Some plates of the crust stand a block proud, which gives each a shadowed edge.
    crack, hot = cracks(mask)
    proud = erode(mask & ~crack, 2) & (voxel.noise((x, y, zero), 6, 36) > .57) & (deep == 0)
    front = np.zeros((h, w), np.uint8)
    front[proud] = face[proud]

    # Cracks with molten rock in them.
    crack &= erode(mask, 1)
    g2 = voxel.grain((x, y, zero), 34)
    fill = np.where(hot > .66, ID["shroomlight"], ID["magma_block"])
    cube[:, :, -1][crack] = 0
    cube[:, :, -2][crack] = fill[crack]

    # Gouges: deeper, and the core glows at their bottom.
    for d in (3, 5):
        here = deep == d
        for k in range(d):
            cube[:, :, DEPTH - 1 - k][here] = 0
        bottom = np.where(g2 < (.35 if d == 3 else .75), ID["shroomlight"], ID["magma_block"])
        cube[:, :, DEPTH - 1 - d][here & mask] = bottom[here & mask]

    drops = []
    cube = np.concatenate([cube, front[:, :, None]], 2)

    # Drops of blood under the letters.
    rs = np.random.default_rng(12)
    for letter in range(4):
        cols = np.flatnonzero((who == letter) & mask.any(0))
        low = {c: int(np.argmax(mask[:, c])) for c in cols}
        flat = [c for c in cols[2:-2] if low[c] <= 7]
        for n, c in enumerate(rs.choice(flat, 2, replace=False)):
            long = int(rs.integers(5, 8) if n == 0 else rs.integers(2, 5))
            top = low[c] + BASE - 2
            z = DEPTH - 3
            for k in range(0, long + 1):
                wide = 3 if k < 2 else 2 if k < long - 1 else 1
                for dx in range(wide):
                    for dz in range(2):
                        drops.append((c + dx - wide // 2, top - k, z + dz, ID["redstone_block"] if k >= long - 2 else ID["red_concrete"]))
            if n == 0:
                drops.append((c, top - long - 3, z + 1, ID["redstone_block"]))
                drops.append((c, top - long - 4, z + 1, ID["redstone_block"]))

    # Lamps before the face, not seen themselves: on a loose grid, stronger towards the top left of each letter.
    lamps = []
    rs = np.random.default_rng(6)
    near = dilate(mask, 1)
    for row, yy in enumerate(range(4, h, 7)):
        for xx in range(LEFT - 2 + (row % 2) * 3, LEFT + WORD + 3, 7):
            px, py = xx + rs.integers(-1, 2), yy + rs.integers(-1, 2)
            if 0 <= py < h and near[py, px]:
                lamps.append((px, py, FRONT + 2 + int(front[py, px] > 0), 12 + int(rs.integers(0, 3)) + (1 if py > CAP * .6 else 0)))
    # Weaker ones behind, and in the gaps and counters, so that the flanks and the back are seen in flight.
    for yy in range(5, h, 8):
        for xx in range(LEFT, LEFT + WORD, 8):
            if near[yy, xx]:
                lamps.append((xx, yy, BACK - 3, 13))
    for yy in range(8, h - 4, 12):
        for xx in np.flatnonzero(~dilate(mask, 2)[yy] & dilate(mask, 6)[yy]):
            if xx % 4 == 0:
                lamps.append((xx, yy, BACK + DEPTH // 2, 10))
    for yy in (18, 32, 46):
        for zz in (BACK - 2, BACK + 4, BACK + 10):
            lamps.append((LEFT + STARTS[2] + 13 + (zz % 3) * 2, yy, zz, 13))
    return cube, mask, who, lamps, drops


class Word:
    """The finished word as a list of blocks: their places, what they are, and which of them can be seen."""

    def __init__(self):
        cube, mask, who, lamps, drops = word()
        y, x, z = np.nonzero(cube)
        self.kind = cube[y, x, z]
        self.at = np.stack([x, y + BASE - 2, z + BACK], 1).astype(np.int32)
        self.who = who[x]
        core_who = self.who
        full = np.pad(cube != 0, 1)
        closed = full[2:, 1:-1, 1:-1] & full[:-2, 1:-1, 1:-1] & full[1:-1, 2:, 1:-1] & full[1:-1, :-2, 1:-1] & full[1:-1, 1:-1, 2:] & full[1:-1, 1:-1, :-2]
        self.skin = ~closed[y, x, z]
        extra = np.array([(a, b, c + BACK) for a, b, c, _ in drops], np.int32)
        self.at = np.vstack([self.at, extra])
        self.kind = np.r_[self.kind, np.array([d[3] for d in drops], np.uint8)]
        self.who = np.r_[core_who, who[extra[:, 0]]]
        self.skin = np.r_[self.skin, np.ones(len(drops), bool)]
        self.lamps = np.array([(x, y + BASE - 2, z, v) for x, y, z, v in lamps])
        self.middle = np.array([LEFT + WORD / 2, BASE + CAP / 2, BACK + DEPTH / 2])


# ------------------------------------------------------------------ the pictures

def put(grid, at, kind, only_air=False):
    """Blocks at rounded places, those outside the box left out."""
    p = np.rint(at).astype(np.int64)
    ok = (p[:, 0] >= 1) & (p[:, 0] < X - 1) & (p[:, 1] >= 1) & (p[:, 1] < Y - 1) & (p[:, 2] >= 1) & (p[:, 2] < Z - 1)
    p = p[ok]
    k = np.broadcast_to(kind, len(ok))[ok]
    if only_air:
        free = grid[p[:, 1], p[:, 2], p[:, 0]] == 0
        p, k = p[free], k[free]
    grid[p[:, 1], p[:, 2], p[:, 0]] = k


def empty():
    g = np.zeros((Y, Z, X), np.uint8)
    g[0, 0, 0] = g[Y - 1, Z - 1, X - 1] = MARK
    return g


class Screen:
    """Clot's server with the build as it is now; each picture is told only what changed."""

    def __init__(self, size):
        self.folder = HERE / "work"
        self.folder.mkdir(exist_ok=True)
        self.server = live.Server(self.folder)
        self.server.call("open", file="wordmark.litematic", discard=True)
        self.grid = np.zeros((Y, Z, X), np.uint8)
        self.size = size
        self.edits, self.looks, self.lines = [], [], []

    def steps(self, grid):
        flat, old = grid.reshape(-1), self.grid.reshape(-1)
        i = np.flatnonzero(flat != old)
        if not len(i):
            return []
        v = flat[i]
        start = np.flatnonzero(np.r_[True, (np.diff(i) != 1) | (np.diff(v) != 0) | (i[1:] % X == 0)])
        n = np.diff(np.r_[start, len(i)])
        a, v = i[start], v[start]
        x, z, y = a % X, a // X % Z, a // X // Z
        # Equal runs side by side along z become one.
        order = np.lexsort((z, n, x, v, y))
        x, y, z, n, v = x[order], y[order], z[order], n[order], v[order]
        first = np.flatnonzero(np.r_[True, (np.diff(y) != 0) | (np.diff(v.astype(int)) != 0) | (np.diff(x) != 0) | (np.diff(n) != 0) | (np.diff(z) != 1)])
        deep = np.diff(np.r_[first, len(x)])
        out = []
        for x0, y0, z0, w, d, k in zip(x[first].tolist(), y[first].tolist(), z[first].tolist(), n[first].tolist(), deep.tolist(), v[first].tolist()):
            sx = x0 if w == 1 else f"{x0}..{x0 + w - 1}"
            sz = z0 if d == 1 else f"{z0}..{z0 + d - 1}"
            out.append(f"fill {sx},{y0},{sz} {NAMES[k]}")
        return out

    def picture(self, grid, eye, to, fov):
        lines = self.steps(grid)
        if lines:
            self.edits.append(self.server.call("edit", steps="\n".join(lines))[2])
            self.grid = grid.copy()
        self.lines.append(len(lines))
        args = {"from": "%.2f,%.2f,%.2f" % tuple(eye), "to": "%.2f,%.2f,%.2f" % tuple(to), "fov": "%.2f" % fov,
                "time": "night", "size": self.size}
        _, png, ms = self.server.call("look", **args)
        self.looks.append(ms)
        return png

    def close(self):
        self.server.close()


# ------------------------------------------------------------------ cameras

def smooth(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)


def ease_out(x, k=3.0):
    x = min(max(x, 0.0), 1.0)
    return 1 - (1 - x) ** k


def path(keys, t):
    """Through keys (time, numbers) on a smooth line with no stop in between (monotone in time, Catmull-Rom)."""
    ts = [k[0] for k in keys]
    v = np.array([k[1] for k in keys], float)
    if t <= ts[0]:
        return v[0]
    if t >= ts[-1]:
        return v[-1]
    i = int(np.searchsorted(ts, t, "right")) - 1
    h = ts[i + 1] - ts[i]

    def slope(j):
        if j == 0:
            return (v[1] - v[0]) / (ts[1] - ts[0])
        if j == len(ts) - 1:
            return np.zeros_like(v[0])
        return (v[j + 1] - v[j - 1]) / (ts[j + 1] - ts[j - 1])

    s = (t - ts[i]) / h
    s2, s3 = s * s, s * s * s
    return (2 * s3 - 3 * s2 + 1) * v[i] + (s3 - 2 * s2 + s) * h * slope(i) + (-2 * s3 + 3 * s2) * v[i + 1] + (s3 - s2) * h * slope(i + 1)


def full_view(w, dist=1.0, dx=0.0, dy=0.0):
    """The eye and the point for the whole word from the front, filling about 82 % of the width."""
    fov = 30.0
    half_w = math.tan(math.radians(fov / 2)) * 16 / 9
    d = (WORD / .82) / 2 / half_w * dist
    to = np.array([w.middle[0], w.middle[1], FRONT])
    return to + np.array([dx, dy - 10, d]), to, fov


# ------------------------------------------------------------------ the finished word

def finished(w, grid=None, lamps=1.0):
    grid = empty() if grid is None else grid
    put(grid, w.at, w.kind)
    put_lamps(grid, w, lamps)
    return grid


def put_lamps(grid, w, strength=1.0, only=None):
    l = w.lamps if only is None else w.lamps[only]
    if len(l):
        kinds = np.array([light(v * strength) for v in l[:, 3]])
        put(grid, l[:, :3], kinds, only_air=True)


# ------------------------------------------------------------------ flying things

def rotate(rel, axis, angle):
    """Each row of `rel` turned by its angle about its axis."""
    c, sn = np.cos(angle)[:, None], np.sin(angle)[:, None]
    return rel * c + np.cross(axis, rel) * sn + axis * (axis * rel).sum(1)[:, None] * (1 - c)


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=1), 1e-9)[:, None]


def pieces(w, seed, grid, single):
    """Cuts the word into chunks of about `grid` blocks and, for a share of the seen blocks, single ones.
    Returns the piece of each block and the middle of each piece."""
    rs = np.random.default_rng(seed)
    x, y, z = w.at.T
    q = np.stack([x + (voxel.noise((x, y, z), 4, seed) - .5) * 5, y + (voxel.noise((x, y, z), 4, seed + 1) - .5) * 5,
                  z + (voxel.noise((x, y, z), 4, seed + 2) - .5) * 4], 1)
    key = np.floor(q / grid).astype(np.int64)
    key = key[:, 0] * 1_000_000 + key[:, 1] * 1000 + key[:, 2]
    alone = w.skin & (rs.random(len(x)) < single)
    key[alone] = -1 - np.flatnonzero(alone)
    _, piece = np.unique(key, return_inverse=True)
    n = piece.max() + 1
    middle = np.stack([np.bincount(piece, w.at[:, i], n) for i in range(3)], 1) / np.bincount(piece, minlength=n)[:, None]
    return piece, middle, alone


def volume_lamps(w):
    """Unseen lamps in the air around and before the word, so that what flies is seen."""
    out = []
    for z in range(14, Z - 3, 12):
        for y in range(10, Y - 4, 12):
            for x in range(8, X - 4, 12):
                near = BACK - 12 < z < FRONT + 11 and LEFT - 8 < x < LEFT + WORD + 8 and BASE - 8 < y < BASE + CAP + 8
                if not near:
                    out.append((x + (y // 12) % 2 * 5, y, z + (x // 12) % 3 * 3))
    out = np.array(out)
    return out[(out[:, 0] < X - 1) & (out[:, 2] < Z - 1)]


class Embers:
    """Sparks that rise slowly and waver, and beads that drop from under the letters."""

    def __init__(self, w, n, seed):
        rs = np.random.default_rng(seed)
        self.at = np.stack([rs.uniform(LEFT - 30, LEFT + WORD + 30, n), rs.uniform(BASE - 20, BASE + CAP + 25, n),
                            rs.uniform(BACK - 16, FRONT + 45, n)], 1)
        self.rise = rs.uniform(.08, .3, n)
        self.phase = rs.uniform(0, 7, n)
        self.born = rs.uniform(0, 1, n)
        self.kind = np.where(rs.random(n) < .65, ID["magma_block"], ID["shroomlight"]).astype(np.uint8)
        low = np.flatnonzero((w.at[:, 2] == FRONT - 2) & (w.at[:, 1] < BASE + 1))
        self.drip = w.at[rs.choice(low, 10, replace=False)].astype(float)
        self.when = rs.uniform(0, 90, 10)

    def draw(self, grid, t, start=0.0, span=1.0):
        here = self.born * span + start < t
        p = self.at.copy()
        p[:, 1] += self.rise * t
        p[:, 0] += np.sin(t * .045 + self.phase) * 2.2
        p[:, 2] += np.cos(t * .037 + self.phase * 1.7) * 2.2
        put(grid, p[here], self.kind[here], only_air=True)

    def drops(self, grid, t, start):
        if t < start:
            return
        fall = (t - start + self.when) % 90
        q = self.drip.copy()
        q[:, 1] -= 1 + .012 * fall * fall
        put(grid, q, ID["redstone_block"], only_air=True)
        q[:, 1] += 1
        put(grid, q[fall > 12], ID["magma_block"], only_air=True)


class Ring:
    """A shock of debris that runs out from a point."""

    def __init__(self, centre, start, n, r0, r1, seed, squash=.62):
        rs = np.random.default_rng(seed)
        self.centre, self.start, self.r0, self.r1, self.squash = np.array(centre, float), start, r0, r1, squash
        self.angle = rs.uniform(0, 2 * np.pi, n)
        self.speed = rs.normal(1, .11, n)
        self.z = rs.normal(0, 3, n)
        self.life = rs.uniform(14, 36, n)
        self.kind = np.array([ID["magma_block"], ID["shroomlight"], ID["redstone_block"], ID["nether_wart_block"]], np.uint8)[
            rs.choice(4, n, p=[.3, .08, .48, .14])]

    def draw(self, grid, t):
        age = t - self.start
        if age < 0 or age > 36:
            return
        for k, back in enumerate((0, .45, .9)):
            a = max(age - back, 0)
            r = (self.r0 + (self.r1 - self.r0) * ease_out(a / 34, 3)) * self.speed
            p = np.stack([self.centre[0] + r * np.cos(self.angle), self.centre[1] + r * self.squash * np.sin(self.angle),
                          self.centre[2] + self.z + a * .25], 1)
            here = self.life > age + k * 5
            put(grid, p[here], self.kind[here], only_air=True)


def lamp_times(w, arrive):
    """When the blocks behind each lamp are there."""
    out = []
    front = w.at[:, 2] >= FRONT - 1
    at, when = w.at[front], arrive[front]
    for x, y, z, _ in w.lamps:
        near = (np.abs(at[:, 0] - x) <= 4) & (np.abs(at[:, 1] - y) <= 4)
        out.append(np.median(when[near]) if near.any() else np.median(arrive))
    return np.array(out)


class Slam:
    frames = 166
    hits = (21, 41, 62)

    def __init__(self, w):
        self.w = w
        rs = np.random.default_rng(41)
        piece, middle, alone = pieces(w, 50, 5.5, .25)
        # Great slabs that are held back for the second and third hit.
        slabs = {41: [(LEFT + 17, 55), (LEFT + 39 + 22, 7), (LEFT + 72 + 27, 31), (LEFT + 110 + 26, 54)],
                 62: [(LEFT + 6, 17), (LEFT + 39 + 7, 47), (LEFT + 72 + 9, 50), (LEFT + 110 + 16, 12)]}
        late = {}
        n = piece.max() + 1
        for when, places in slabs.items():
            for x, y in places:
                wobble = (voxel.noise((w.at[:, 0], w.at[:, 1], w.at[:, 2] * 0), 4, when) - .5) * 6
                m = np.hypot(w.at[:, 0] - x, w.at[:, 1] - (BASE + y)) + wobble < 8.2
                piece[m] = n
                late[n] = when
                middle = np.vstack([middle, w.at[m].mean(0)])
                n += 1
        self.piece, self.middle = piece, middle
        out = (middle - w.middle) * (1, 1, 0)
        far = np.hypot(out[:, 0] / (WORD / 2), out[:, 1] / (CAP / 2))
        T = 7 + 9 * np.clip(far, 0, 1.3) + rs.uniform(0, 9, n)
        T[rs.random(n) < .3] = 21
        T = np.clip(np.rint(T), 7, 26)
        dur = rs.uniform(20, 42, n)
        d = unit(np.stack([out[:, 0] / 60 + rs.normal(0, .55, n), out[:, 1] / 40 + rs.normal(0, .5, n), rs.uniform(-.25, 1.7, n)], 1))
        D = d * rs.uniform(55, 165, n)[:, None]
        arc = unit(np.cross(d, unit(rs.normal(0, 1, (n, 3))))) * rs.uniform(4, 30, n)[:, None]
        spin = rs.uniform(-3.5, 3.5, n)
        for i, when in late.items():
            T[i] = when
            dur[i] = 27
            side = unit(np.array([[(middle[i, 0] - w.middle[0]) / 90, rs.uniform(-.5, .5), 1.0]]))[0]
            D[i] = side * 140
            arc[i] = (0, 14, 0)
            spin[i] = rs.choice([-1, 1]) * 2.2
        self.T, self.t0, self.D, self.arc, self.spin = T, T - dur, D, arc, spin
        self.axis = unit(rs.normal(0, 1, (n, 3)))
        self.arrive = T[piece]
        self.slab = np.isin(piece, list(late))
        # What flies: all that can be seen, and some of the inside for the glow in the broken faces.
        self.flies = w.skin | (rs.random(len(piece)) < .12) | self.slab
        self.trail = alone & (rs.random(len(piece)) < .8)
        hot = rs.random(len(piece))
        self.trail_kind = np.where(hot < .4, ID["magma_block"], np.where(hot < .75, ID["redstone_block"], ID["red_concrete"])).astype(np.uint8)
        self.lamp_at = lamp_times(w, self.arrive)
        self.cracks = (w.at[:, 2] == FRONT - 1) & np.isin(w.kind, [ID["magma_block"], ID["shroomlight"]])
        self.air = volume_lamps(w)
        self.embers = Embers(w, 420, 61)
        c = w.middle
        self.rings = [Ring((c[0], c[1], FRONT - 5), 19, 2200, 34, 150, 62),
                      Ring((LEFT + 17, BASE + 55, FRONT + 2), 41, 260, 7, 50, 63, .9),
                      Ring((LEFT + 136, BASE + 54, FRONT + 2), 41, 260, 7, 50, 64, .9),
                      Ring((LEFT + 6, BASE + 17, FRONT + 2), 62, 320, 7, 55, 65, .9),
                      Ring((LEFT + 126, BASE + 12, FRONT + 2), 62, 320, 7, 55, 66, .9),
                      Ring((LEFT + 81, BASE + 50, FRONT + 2), 62, 220, 7, 40, 67, .9)]

    def places(self, i, t):
        """Where the blocks `i` are at time t."""
        p = self.piece[i]
        u = np.clip((t - self.t0[p]) / (self.T[p] - self.t0[p]), 0, 1)
        e = u ** 1.75
        centre = self.middle[p] + self.D[p] * (1 - e)[:, None] + self.arc[p] * (np.sin(np.pi * u) * (1 - u))[:, None]
        return centre + rotate(self.w.at[i] - self.middle[p], self.axis[p], self.spin[p] * (1 - e))

    def grid(self, t):
        w, g = self.w, empty()
        there = t >= self.arrive
        flare = there & self.cracks & (t < self.arrive + 9)
        beat = any(0 <= t - h < 5 for h in self.hits)
        kind = w.kind.copy()
        kind[flare | (self.cracks & there & beat)] = ID["shroomlight"]
        # The cracks breathe once all is still.
        flick = self.cracks & (voxel.grain((w.at[:, 0] // 3, w.at[:, 1] // 3, w.at[:, 2] * 0 + int(t // 7)), 5) > .9) & (t > 70)
        kind[flick] = ID["shroomlight"]
        put(g, w.at[there], kind[there])
        fly = np.flatnonzero(~there & self.flies & (t >= self.t0[self.piece]))
        put(g, self.places(fly, t), w.kind[fly], only_air=True)
        tr = fly[self.trail[fly]]
        for back in (.3, .6, .95):
            tt = tr[t - back >= self.t0[self.piece[tr]]]
            put(g, self.places(tt, t - back), self.trail_kind[tt], only_air=True)
        for r in self.rings:
            r.draw(g, t)
        self.embers.draw(g, t, 20, 60)
        self.embers.drops(g, t, 70)
        since = t - self.lamp_at
        level = w.lamps[:, 3] + 3.5 * np.clip(1 - since / 16, 0, 1)
        for h in self.hits:
            if t >= h:
                level = level + 2.5 * max(0.0, 1 - (t - h) / 12)
        for i in np.flatnonzero(since >= -1):
            put(g, w.lamps[i:i + 1, :3], light(round(level[i])), only_air=True)
        put(g, self.air, light(13), only_air=True)
        return g

    def camera(self, t):
        c = self.w.middle
        near = ease_out(t / 68, 2.6)
        yaw = math.radians(-27 + 22 * ease_out(t / 80, 2.2) + 13 * smooth((t - 40) / 150))
        dist = 66 + 101 * near - 10 * smooth((t - 70) / 100)
        fov = 64 - 32 * near
        eye = np.array([c[0] + dist * math.sin(yaw) - 6 * (1 - near), BASE - 4 + 22 * near - 5 * smooth((t - 80) / 90), FRONT + dist * math.cos(yaw)])
        to = np.array([c[0] - 8 * (1 - near), BASE + 36 - 9 * near, FRONT - 3])
        for h, amp in zip(self.hits, (2.4, 1.3, 1.7)):
            a = t - h
            if 0 <= a < 16:
                k = amp * math.exp(-a / 4.0)
                shake = np.array([math.sin(a * 2.3), math.cos(a * 3.1), 0]) * k
                eye, to = eye + shake, to + shake * .6
        return eye, to, fov

    def sub(self, f):
        return f < 74


class Shatter:
    frames = 83

    def __init__(self, w):
        self.w = w
        rs = np.random.default_rng(71)
        piece, middle, alone = pieces(w, 80, 6.0, .3)
        n = piece.max() + 1
        lumps = []
        for k, (x, y) in enumerate([(12, 46), (8, 12), (45, 30), (58, 7), (87, 52), (96, 14), (118, 53), (126, 22), (76, 6), (136, 55)]):
            wobble = (voxel.noise((w.at[:, 0], w.at[:, 1], w.at[:, 2] * 0), 3, 40 + k) - .5) * 5
            m = np.hypot(w.at[:, 0] - (LEFT + x), w.at[:, 1] - (BASE + y)) + wobble < 6.5
            piece[m] = n
            lumps.append(n)
            middle = np.vstack([middle, w.at[m].mean(0)])
            alone = alone & ~m
            n += 1
        out = middle - w.middle
        rad = np.hypot(out[:, 0], out[:, 1])
        d = unit(np.stack([out[:, 0] / 70, out[:, 1] / 35, np.zeros(n)], 1))
        v = d * rs.uniform(.5, 3.8, n)[:, None] * np.clip(1.4 - rad / 130, .6, 1.4)[:, None]
        v += rs.normal(0, .45, (n, 3))
        v[:, 1] += rs.uniform(-.2, 1.5, n)
        v[:, 2] = rs.gamma(2.0, 1.0, n) * np.clip(1.5 - rad / 80, .35, 1.5) + rs.normal(0, .5, n)
        v[rs.random(n) < .12, 2] *= -.8
        self.v, self.t0 = v, np.clip(rad / 17 + rs.uniform(-.8, 1.2, n), 0, 9)
        self.spin, self.axis = rs.uniform(-.22, .22, n), unit(rs.normal(0, 1, (n, 3)))
        for k, i in enumerate(lumps):
            # Each passes the eye at a time of its own, a little beside it.
            when = 18 + k * 5.5
            aim = np.array([w.middle[0] + rs.uniform(14, 40) * (-1) ** k, BASE + 20 + rs.uniform(-18, 24), FRONT + 100])
            v[i] = (aim - middle[i]) / when
            v[i, 1] += .5 * .065 * when
            self.spin[i] = rs.choice([-1, 1]) * rs.uniform(.05, .12)
        self.piece, self.middle = piece, middle
        self.flies = w.skin | (rs.random(len(piece)) < .22) | np.isin(piece, lumps)
        self.trail = alone
        hot = rs.random(len(piece))
        self.trail_kind = np.where(hot < .25, ID["magma_block"], np.where(hot < .8, ID["redstone_block"], ID["red_concrete"])).astype(np.uint8)
        self.lamp_at = np.array([math.hypot(l[0] - w.middle[0], l[1] - w.middle[1]) / 17 + .5 for l in w.lamps])
        self.cracks = np.isin(w.kind, [ID["magma_block"], ID["shroomlight"]])
        self.air = volume_lamps(w)
        self.embers = Embers(w, 260, 72)
        # Sparks from the middle that hang in the air when all else is gone.
        m = 650
        dirs = unit(rs.normal(0, 1, (m, 3)) * (1.6, 1, .9))
        self.spark_v = dirs * rs.uniform(.6, 4.2, m)[:, None]
        self.spark_at = w.middle + rs.normal(0, 1, (m, 3)) * (36, 16, 4)
        self.spark_life = rs.uniform(30, 120, m)
        self.spark_kind = np.where(rs.random(m) < .6, ID["magma_block"], ID["shroomlight"]).astype(np.uint8)
        self.rings = [Ring((w.middle[0], w.middle[1], FRONT + 3), 1, 1800, 6, 140, 73)]

    def places(self, i, t):
        p = self.piece[i]
        dt = np.maximum(t - self.t0[p], 0)
        centre = self.middle[p] + self.v[p] * dt[:, None]
        centre[:, 1] -= .5 * .065 * dt * dt
        return centre + rotate(self.w.at[i] - self.middle[p], self.axis[p], self.spin[p] * dt)

    def grid(self, t):
        w, g = self.w, empty()
        t0 = self.t0[self.piece]
        still = t <= t0
        kind = w.kind.copy()
        kind[self.cracks & still & (w.at[:, 2] >= FRONT - 2)] = ID["shroomlight"]
        if t <= 0:
            kind = w.kind
        put(g, w.at[still], kind[still])
        fly = np.flatnonzero(~still & self.flies)
        put(g, self.places(fly, t), w.kind[fly], only_air=True)
        tr = fly[self.trail[fly]]
        for back in (.35, .7):
            put(g, self.places(tr, t - back), self.trail_kind[tr], only_air=True)
        for r in self.rings:
            r.draw(g, t)
        if t > 0:
            for back in (0, .6):
                a = max(t - back, 0)
                drag = (1 - math.exp(-a / 17)) * 17
                q = self.spark_at + self.spark_v * drag
                q[:, 1] += -.009 * a * a * .5 + .05 * a
                here = self.spark_life > a
                put(g, q[here], self.spark_kind[here], only_air=True)
        self.embers.draw(g, t, 8, 30)
        for i in np.flatnonzero(t <= self.lamp_at):
            put(g, w.lamps[i:i + 1, :3], light(w.lamps[i, 3] + (2 if t > 0 else 0)), only_air=True)
        put(g, self.air, light(13), only_air=True)
        return g

    def camera(self, t):
        c = self.w.middle
        a = ease_out(t / 82, 2.4)
        yaw = math.radians(-9 * a)
        dist = 116 + 17 * a - 9 * math.exp(-t / 5.0) * min(t / 2, 1)
        eye = np.array([c[0] + dist * math.sin(yaw), BASE + 20 - 6 * a, FRONT + dist * math.cos(yaw)])
        to = np.array([c[0], BASE + 29 - 7 * a, FRONT])
        if 0 < t < 22:
            k = 2.2 * math.exp(-t / 6.0)
            shake = np.array([math.sin(t * 2.6), math.cos(t * 3.4), 0]) * k
            eye, to = eye + shake, to + shake * .5
        return eye, to, 45.0

    def sub(self, f):
        return f < 48


class Orbit:
    frames = 332

    def __init__(self, w):
        self.w = w
        self.embers = Embers(w, 520, 91)
        self.cracks = (np.isin(w.kind, [ID["magma_block"], ID["shroomlight"]]) & (w.at[:, 2] == FRONT - 1))
        o = LEFT + 72          # the west side of the O
        hole = (o + 16.5, BASE + 30)
        mx, my = float(w.middle[0]), BASE
        # frame, eye, the point looked at, angle of the lens
        keys = [(0, (LEFT - 4, my + 47, FRONT + 27), (LEFT + 30, my + 33, FRONT - 3), 70),
                (38, (LEFT + 20, my + 40, FRONT + 15), (LEFT + 56, my + 26, FRONT - 3), 72),
                (78, (LEFT + 52, my + 13, FRONT + 15), (LEFT + 86, my + 27, FRONT - 6), 74),
                (112, (hole[0] - 8, my + 27, FRONT + 25), (hole[0] + 1, my + 30, FRONT - 16), 72),
                (132, (hole[0], hole[1], FRONT + 5), (hole[0] - 2, hole[1], FRONT - 40), 78),
                (148, (hole[0] + 1, hole[1], BACK - 4), (hole[0] - 30, hole[1] - 2, BACK - 14), 82),
                (168, (hole[0] + 18, my + 34, BACK - 28), (LEFT + 70, my + 30, BACK + 10), 76),
                (208, (LEFT + 138, my + 50, BACK - 44), (LEFT + 94, my + 28, BACK + 8), 66),
                (244, (LEFT + 190, my + 66, FRONT + 24), (LEFT + 106, my + 30, FRONT - 10), 56),
                (280, (LEFT + 138, my + 24, FRONT + 86), (mx + 6, my + 30, FRONT), 46),
                (331, (mx - 4, my + 12, FRONT + 170), (mx, my + 28, FRONT), 32)]
        rows, last = [], 0.0
        for f, eye, to, fov in keys:
            d = np.subtract(to, eye)
            yaw = math.atan2(d[0], -d[2])
            yaw += 2 * math.pi * round((last - yaw) / (2 * math.pi))
            last = yaw
            rows.append((f, [*eye, yaw, math.atan2(d[1], math.hypot(d[0], d[2])), fov]))
        self.keys = rows

    def camera(self, t):
        # Past the end of the way the eye comes to rest: the last key has no speed.
        v = path(self.keys, t)
        eye, yaw, pitch = v[:3], v[3], v[4]
        ahead = np.array([math.sin(yaw) * math.cos(pitch), math.sin(pitch), -math.cos(yaw) * math.cos(pitch)])
        return eye, eye + ahead * 60, v[5]

    def grid(self, t):
        w, g = self.w, empty()
        kind = w.kind.copy()
        wave = voxel.grain((w.at[:, 0] // 3, w.at[:, 1] // 3, w.at[:, 2] * 0 + int(t // 6)), 5)
        kind[self.cracks & (wave > .86)] = ID["ochre_froglight"]
        put(g, w.at, kind)
        self.embers.draw(g, t + 60, 0, 1)
        self.embers.drops(g, t, 0)
        put_lamps(g, w)
        return g

    def sub(self, f):
        a, b = self.camera(f), self.camera(f + 1)
        d0, d1 = unit((a[1] - a[0])[None])[0], unit((b[1] - b[0])[None])[0]
        return np.linalg.norm(b[0] - a[0]) > .45 or math.acos(min(1.0, float(d0 @ d1))) > .006


# ------------------------------------------------------------------ rendering

HEAVEN = np.array([(4, 6, 14), (9, 14, 32), (30, 42, 82), (14, 21, 50), (5, 8, 22)], np.float32)
HEIGHTS = [-1.0, -.45, .02, .3, 1.0]


def sky(eye, to, fov, h):
    """The colour of the sky in each row, as `Hour.behind` of Clot reckons it for the night."""
    ahead = np.subtract(to, eye)
    ahead = ahead / np.linalg.norm(ahead)
    right = np.cross(ahead, (0, 1, 0))
    up = np.cross(right / np.linalg.norm(right), ahead)
    y = ahead[1] + up[1] * (1 - (np.arange(h) + .5) * 2 / h) * math.tan(math.radians(fov) / 2)
    ly = ahead[1] ** 2 + (up[1] ** 2 - ahead[1] ** 2) * 0
    way = y / np.sqrt(1 + ((1 - (np.arange(h) + .5) * 2 / h) * math.tan(math.radians(fov) / 2)) ** 2)
    pace = np.zeros((5, 3))
    for i in (1, 3):
        pace[i] = (HEAVEN[i + 1] - HEAVEN[i - 1]) / (HEIGHTS[i + 1] - HEIGHTS[i - 1])
    i = np.clip(np.searchsorted(HEIGHTS, way, "left") - 1, 0, 3)
    hs = np.array(HEIGHTS)
    step = (hs[i + 1] - hs[i])[:, None]
    part = np.clip((way[:, None] - hs[i][:, None]) / step, 0, 1)
    rest = 1 - part
    k = HEAVEN[i] + (HEAVEN[i + 1] - HEAVEN[i]) * (part * part * (3 - 2 * part)) + pace[i] * (part * rest * rest * step) - pace[i + 1] * (part * part * rest * step)
    return np.rint(k).astype(np.uint8)


LINEAR = (((np.arange(256) / 255 + .055) / 1.055) ** 2.4).astype(np.float32)
LINEAR[:11] = np.arange(11) / 255 / 12.92


def srgb(v):
    return np.rint(np.where(v <= .0031308, v * 12.92, 1.055 * np.maximum(v, 0) ** (1 / 2.4) - .055) * 255).clip(0, 255).astype(np.uint8)


def decode(png):
    return np.asarray(Image.open(io.BytesIO(png)).convert("RGB"))


def is_sky(img, rows):
    return (np.abs(img.astype(np.int16) - rows[:, None, :].astype(np.int16)) <= 1).all(2)


def exact_rows(img, rows):
    """The sky of each row as it is in the picture: the reckoned colour may be one step off."""
    out, near = rows.copy(), is_sky(img, rows)
    for y in np.flatnonzero(near.any(1)):
        found, count = np.unique(img[y, near[y]], axis=0, return_counts=True)
        out[y] = found[count.argmax()]
    return out


def blend(shots):
    """Pictures of one frame, averaged in linear light. The sky counts as black, so that what is half there does
    not carry its blue; where nothing is in any picture, the sky is as it was, to be keyed out later."""
    total, covered, first = 0, False, None
    for img, rows in shots:
        rows = exact_rows(img, rows)
        first = rows if first is None else first
        solid = ~(img == rows[:, None, :]).all(2)
        total = total + LINEAR[img] * solid[:, :, None]
        covered = covered | solid
    out = srgb(total / len(shots))
    return np.where(covered[:, :, None], out, first[:, None, :])


SCENES = {"slam": Slam, "orbit": Orbit, "shatter": Shatter}


def render(o, w, screen):
    scene = SCENES[o.what](w)
    out = o.out or HERE / o.what
    out.mkdir(parents=True, exist_ok=True)
    frames = range(scene.frames) if not o.frames else [int(f) for f in o.frames.split(",")]
    began, took, worst = time.time(), [], 0
    for f in frames:
        n = o.sub if o.sub > 1 and scene.sub(f) else 1
        shots = []
        for k in range(n):
            t = f + k / n
            eye, to, fov = scene.camera(t)
            png = screen.picture(scene.grid(t), eye, to, fov)
            img = decode(png)
            shots.append((img, sky(eye, to, fov, img.shape[0])))
        if n == 1:
            (out / f"{f:04}.png").write_bytes(png)
        else:
            Image.fromarray(blend(shots)).save(out / f"{f:04}.png", compress_level=3)
        if f % 20 == 0:
            print(f"frame {f}: {time.time() - began:.0f} s, edit {screen.edits[-1] if screen.edits else 0:.0f} ms, look {screen.looks[-1]:.0f} ms", flush=True)
    note = {"frames": len(list(frames)), "size": o.size, "pictures": len(screen.looks), "wall_s": time.time() - began,
            "edit_ms_median": statistics.median(screen.edits), "edit_ms_max": max(screen.edits),
            "look_ms_median": statistics.median(screen.looks), "look_ms_max": max(screen.looks),
            "clot_ms_per_picture": (sum(screen.edits) + sum(screen.looks)) / len(screen.looks),
            "lines_median": statistics.median(screen.lines), "lines_max": max(screen.lines), "clot": screen.server.about}
    (HERE / "work" / f"times-{out.name}.json").write_text(json.dumps(note, indent=1), encoding="utf-8")
    print(json.dumps(note))


def sheet(folder, out, step=None, cols=5):
    """Frames in rows, the blue of the night keyed to black as the film does it."""
    files = sorted(folder.glob("[0-9]*.png"))
    pick = files if len(files) <= 30 else [files[round(i * (len(files) - 1) / 29)] for i in range(30)]
    cw, ch = 384, 216
    img = Image.new("RGB", (cols * cw, (len(pick) + cols - 1) // cols * ch), (60, 60, 60))
    d = ImageDraw.Draw(img)
    for i, f in enumerate(pick):
        a = np.array(Image.open(f).convert("RGB"))
        r, g, b = (a[:, :, k].astype(np.int16) for k in range(3))
        a[(b * 2 > r * 3 + 8) & (b >= g)] = 0
        at = (i % cols * cw, i // cols * ch)
        img.paste(Image.fromarray(a).resize((cw - 2, ch - 2), Image.LANCZOS), at)
        d.text((at[0] + 4, at[1] + 3), f.stem, fill=(255, 255, 255))
    img.save(out)


# ------------------------------------------------------------------ main

def main():
    a = argparse.ArgumentParser()
    a.add_argument("what", choices=["still", "slam", "orbit", "shatter", "sheet"])
    a.add_argument("args", nargs="*")
    a.add_argument("--size", default="1920x1080")
    a.add_argument("--frames")
    a.add_argument("--out", type=pathlib.Path)
    a.add_argument("--sub", type=int, default=3)
    a.add_argument("--view", default="")
    o = a.parse_args()
    if o.what == "sheet":
        sheet(pathlib.Path(o.args[0]), pathlib.Path(o.args[1]))
        return
    w = Word()
    screen = Screen(o.size)
    if o.what == "still":
        eye, to, fov = full_view(w)
        if o.view:
            v = [float(v) for v in o.view.split(",")]
            eye, to, fov = np.array(v[:3]), np.array(v[3:6]), v[6]
        png = screen.picture(finished(w), eye, to, fov)
        pathlib.Path(o.args[0]).write_bytes(png)
        print(f"{len(w.kind):,} blocks, {int(w.skin.sum()):,} seen, {len(w.lamps)} lamps; edit {screen.edits[0]:.0f} ms, look {screen.looks[0]:.0f} ms")
    else:
        render(o, w, screen)
    screen.close()


if __name__ == "__main__":
    main()
