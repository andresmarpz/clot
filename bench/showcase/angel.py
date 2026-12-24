"""A colossal marble angel with a sword and three layers of wings, on a round temple over a floating rock."""
import sys

import numpy as np

import voxel
from voxel import AIR

CX, CZ = 112, 112
Y0 = 52          # where the statue stands
ISLE = 30        # the grass of the island

# White marble from the deepest crease to the brightest crest, in blocks without speckle.
MARBLE = ["light_gray_concrete", "white_concrete", "white_concrete", "smooth_quartz", "smooth_quartz", "snow_block"]


def smooth(a, b, t):
    u = np.clip((t - a) / (b - a), 0, 1)
    return u * u * (3 - 2 * u)


# ------------------------------------------------------------------ island

def island(w):
    where, p = w.near((0, 0, 0), (223, ISLE, 223))
    x, y, z = p
    dx, dz = x - CX, z - CZ
    r = np.sqrt(dx * dx + dz * dz)
    ang = np.arctan2(dx, dz)
    edge = 98 + 9 * (voxel.noise((np.cos(ang) * 60, np.sin(ang) * 60, ang * 0), 17, 3) - 0.5) * 2
    n = voxel.noise(p, 13, 1)
    n2 = voxel.noise((x, y * 0.25, z), 7, 2)
    depth = np.clip((ISLE - y) / ISLE, 0, 1)
    radius = edge * (1 - depth ** 1.5 * 0.82) + (n - 0.5) * 18 * depth + (n2 - 0.5) * 14 * smooth(0, 0.2, depth)
    inside = (r < radius) & (y <= ISLE)
    strata = depth + (voxel.noise((x, y * 3, z), 11, 5) - 0.5) * 0.5
    w.ramp(where, inside, 1 - strata, ["deepslate", "cobbled_deepslate", "tuff", "andesite", "stone", "stone", "andesite"], rough=0.05)
    # Hanging spikes of rock.
    rng = np.random.default_rng(7)
    for i in range(34):
        a, d = rng.uniform(0, 6.283), rng.uniform(5, 74)
        sx, sz = CX + np.sin(a) * d, CZ + np.cos(a) * d
        top = ISLE * (1 - (1 - d / 100) * 0.6) - 3
        low = max(0, top - rng.uniform(10, 24))
        w.tube([(sx, top, sz, rng.uniform(4, 8)), (sx + rng.uniform(-3, 3), low, sz + rng.uniform(-3, 3), 0.3)],
               [(3, "tuff"), (2, "deepslate"), (1, "andesite")], seed=i, only="air")
    top = (y == ISLE) & inside
    w.put(where, top & (r > 68), [(5, "moss_block"), (2, "grass_block"), (1, "mossy_cobblestone")], seed=4)
    w.put(where, top & (r <= 68), "polished_andesite")
    w.put(where, (y >= ISLE - 2) & (y < ISLE) & inside & (r > 68), "dirt", seed=6)
    # Crystals glowing under the rock.
    for i in range(46):
        a, d = rng.uniform(0, 6.283), rng.uniform(18, 86)
        gx, gz = int(CX + np.sin(a) * d), int(CZ + np.cos(a) * d)
        col = np.flatnonzero(w.cells[:ISLE, gz, gx])
        if len(col) == 0 or col[0] < 3:
            continue
        gy = int(col[0])
        long = rng.integers(3, 8)
        w.tube([(gx, gy + 1, gz, 1.8), (gx, gy - long, gz, 0.4)], "amethyst_block")
        w.set(gx, gy - long - 1, gz, "sea_lantern")
        for ox, oz in ((2, 0), (-2, 0), (0, 2)):
            w.set(gx + ox, gy - 1, gz + oz, "pearlescent_froglight")


def gardens(w):
    """Cypresses, bushes and lamps on the rim of the island."""
    rng = np.random.default_rng(11)
    for i in range(46):
        a = i / 46 * 6.283 + rng.uniform(-0.04, 0.04)
        if abs(np.angle(np.exp(1j * a))) < 0.3:
            continue          # the way up stays free
        d = 89 + rng.uniform(-2, 3)
        x, z = int(CX + np.sin(a) * d), int(CZ + np.cos(a) * d)
        if not w.cells[ISLE, z, x]:
            continue
        if i % 3:
            h = int(rng.integers(9, 19))
            w.tube([(x, ISLE, z, 0.6), (x, ISLE + 3, z, 0.6)], "spruce_log")
            w.tube([(x, ISLE + 3, z, 2.2), (x, ISLE + h * 0.5, z, 2.4), (x, ISLE + h, z, 0.3)],
                   [(3, "spruce_leaves[persistent=true]"), (1, "dark_oak_leaves[persistent=true]")], seed=i)
        else:
            where, p = w.near((x - 4, ISLE + 1, z - 4), (x + 4, ISLE + 5, z + 4))
            w.put(where, voxel.egg(p, (x, ISLE + 1, z), (3.5, 3, 3.5)) <= 0,
                  [(3, "azalea_leaves[persistent=true]"), (1, "flowering_azalea_leaves[persistent=true]")], seed=i, only="air")
    for i in range(24):
        a = (i + 0.5) / 24 * 6.283
        x, z = int(round(CX + np.sin(a) * 84)), int(round(CZ + np.cos(a) * 84))
        for k in range(1, 5):
            w.set(x, ISLE + k, z, "diorite_wall")
        w.set(x, ISLE + 5, z, "chiseled_quartz_block")
        w.set(x, ISLE + 6, z, "lantern")


# ------------------------------------------------------------------ temple

def temple(w):
    where, p = w.near((CX - 80, ISLE + 1, CZ - 80), (CX + 80, Y0 - 1, CZ + 80))
    x, y, z = p
    dx, dz = x - CX, z - CZ
    r = np.sqrt(dx * dx + dz * dz)
    ang = np.arctan2(dx, dz)
    bays = 28
    frac = (ang / (2 * np.pi) * bays) % 1.0
    off = np.abs(frac - 0.5) * 2 * np.pi / bays * r          # blocks from the middle of a bay
    # Steps below.
    for k, rad in enumerate((68, 65, 62)):
        w.put(where, (y == ISLE + 1 + k) & (r <= rad), "smooth_quartz" if k == 2 else "smooth_stone")
    low, high = ISLE + 4, Y0 - 6
    # A glowing drum behind the columns.
    drum = (y >= low) & (y <= high) & (r <= 50)
    w.put(where, drum, "calcite")
    arch = off < 3.4 - np.maximum(0, y - (high - 5)) * 0.8
    win = drum & arch & (y >= low + 1) & (y <= high - 1)
    w.put(where, win & (r > 49), AIR_NAME)
    w.put(where, win & (r > 48) & (r <= 49), "orange_stained_glass")
    w.put(where, win & (r > 46.5) & (r <= 48), "ochre_froglight")
    w.put(where, win & (r > 49) & (r <= 50) & (np.abs(off) < 0.6), "diorite_wall")
    # Columns.
    cr = 57
    for i in range(bays):
        a = i / bays * 2 * np.pi - np.pi
        px, pz = CX + np.sin(a) * cr, CZ + np.cos(a) * cr
        wh, q = w.near((px - 4, low, pz - 4), (px + 4, high, pz + 4))
        dist = np.hypot(q[0] - px, q[2] - pz)
        w.put(wh, dist <= 1.9, "quartz_pillar")
        w.put(wh, (dist <= 3.0) & ((q[1] == low) | (q[1] == high)), "chiseled_quartz_block")
        w.put(wh, (dist <= 2.4) & (q[1] == high - 1), "gold_block")
    # Entablature and cornice.
    w.put(where, (y == high + 1) & (r <= 60), "smooth_quartz")
    w.put(where, (y == high + 2) & (r <= 59), "calcite")
    w.put(where, (y == high + 2) & (r > 58) & (r <= 59) & (frac < 0.25), "gold_block")
    w.put(where, (y == high + 3) & (r <= 60), "quartz_bricks")
    w.put(where, (y == high + 4) & (r <= 62), "smooth_quartz")
    w.put(where, (y == high + 5) & (r <= 61), "polished_diorite")
    # A lamp under the cornice before each window.
    for i in range(bays):
        a = (i + 0.5) / bays * 2 * np.pi - np.pi
        x0, z0 = int(round(CX + np.sin(a) * 54)), int(round(CZ + np.cos(a) * 54))
        w.set(x0, high, z0, "lantern[hanging=true]")


AIR_NAME = "air"


def inlay(w):
    """Rings of gold in the floor round her feet, and braziers."""
    where, p = w.near((CX - 52, Y0 - 1, CZ - 52), (CX + 52, Y0 - 1, CZ + 52))
    x, y, z = p
    r = np.hypot(x - CX, z - CZ)
    a = np.arctan2(x - CX, z - CZ)
    w.put(where, np.abs(r - 49) < 0.7, "gold_block")
    w.put(where, np.abs(r - 43) < 0.6, "gold_block")
    w.put(where, (r > 43.5) & (r < 48.5) & (np.cos(a * 36) > 0.8), "polished_diorite")
    for i in range(12):
        b = (i + 0.5) / 12 * 2 * np.pi
        px, pz = int(round(CX + np.sin(b) * 46)), int(round(CZ + np.cos(b) * 46))
        for k in range(4):
            w.set(px, Y0 + k, pz, "diorite_wall")
        for ox in (-1, 0, 1):
            for oz in (-1, 0, 1):
                w.set(px + ox, Y0 + 4, pz + oz, "gold_block" if ox or oz else "ochre_froglight")
        w.set(px, Y0 + 5, pz, "ochre_froglight")
        w.set(px, Y0 + 6, pz, "lantern")


def stairway(w):
    """A broad stair up the front, from the rim of the island to the temple."""
    for k in range(0, Y0 - ISLE - 1):
        y = Y0 - 1 - k
        z = CZ + 61 + int(k * 1.2)
        half = 9 + k // 4
        for x in range(CX - half - 2, CX + half + 3):
            edge = abs(x - CX) > half
            for zz in (z, z + 1):
                if zz > 223:
                    continue
                for yy in range(ISLE + 1, y):
                    w.set(x, yy, zz, "calcite")
                w.set(x, y, zz, "gold_block" if edge and zz == z and k % 6 == 0 else "smooth_quartz")
                if edge:
                    w.set(x, y + 1, zz, "smooth_quartz")
        if k % 5 == 2:
            for s in (-1, 1):
                w.set(CX + s * (half + 2), y + 2, z, "quartz_slab")
                w.set(CX + s * (half + 1), y + 2, z, "lantern")


# ------------------------------------------------------------------ robe

PROFILE_H = [0, 4, 14, 32, 58, 90, 112, 126, 140, 147, 152, 156]
PROFILE_X = [34, 32, 28, 23, 19, 20, 13.5, 16.5, 20, 19, 12, 7]
PROFILE_Z = [27, 26, 23, 19, 15, 14.5, 10.5, 13, 12.5, 10.5, 7.5, 5.5]


def wrap(a):
    return (a + np.pi) % (2 * np.pi) - np.pi


def paint_marble(w, where, inside, v, rough=0.035, seed=0):
    w.ramp(where, inside, v, MARBLE, rough=rough, seed=seed)


def robe(w):
    where, p = w.near((CX - 44, Y0, CZ - 36), (CX + 44, Y0 + 157, CZ + 40))
    x, y, z = p
    h = (y - Y0).astype(float)
    dx = (x - CX).astype(float)
    rx = np.interp(h, PROFILE_H, PROFILE_X)
    rz = np.interp(h, PROFILE_H, PROFILE_Z)
    sway = 2.2 * np.sin(np.clip((h - 20) / 130, 0, 1) * np.pi * 1.5)        # contrapposto
    dxs = dx - sway
    dz = (z - CZ).astype(float)
    th = np.arctan2(dxs, dz)
    rad = np.sqrt((dxs / rx) ** 2 + (dz / rz) ** 2)
    base = (rad - 1) * np.minimum(rx, rz)

    # Skirt: tall ridges that bend, fan out to the floor and swing around the bent knee.
    knee_t, knee_h = 0.55, 52.0
    d_t = wrap(th - knee_t)
    bend = np.exp(-((h - knee_h) / 34) ** 2)
    s = th + 0.22 * np.sin(h / 23 + th * 2) - 0.42 * np.tanh(d_t * 4) * bend * np.exp(-(d_t / 0.9) ** 2)
    s = s + 0.0022 * (90 - h) * np.sign(th - 0.1)
    a1 = np.cos(s * 9 + 0.6 * np.sin(s * 3))
    a2 = np.cos(s * 19 + h / 17)
    crest = ((a1 + 1) / 2) ** 1.6
    lower = crest * 1.0 + 0.18 * (a2 + 1) / 2 * smooth(60, 5, h)
    knee = np.exp(-(wrap(th - knee_t) / 0.28) ** 2) * np.exp(-((h - 46) / 22) ** 2)
    lower = lower * (1 - 0.6 * knee) + knee * 0.5
    amp_low = np.interp(h, [0, 30, 70, 100, 112], [7.5, 6.0, 4.2, 2.2, 0.8])

    # Bodice: folds that hang in curves from the shoulders, a deep V at the neck.
    cur = h - 0.028 * dxs ** 2 - 0.25 * np.abs(dxs)
    up = ((np.cos(cur * 2 * np.pi / 9.5) + 1) / 2) ** 1.4
    pleat = ((np.cos(th * 17) + 1) / 2) ** 1.3
    gather = smooth(130, 114, h)
    upper = up * (1 - gather) + pleat * gather
    amp_up = 2.0

    t = smooth(106, 116, h)
    fold = lower * (1 - t) + upper * t
    amp = amp_low * (1 - t) + amp_up * t

    d = base - amp * (fold - 0.45)
    d = d - knee * 2.5
    inside = (d <= 0) & (h >= 0) & (h <= 156)
    v = 0.14 + 0.86 * fold
    v = v - 0.12 * smooth(12, 0, h) - 0.1 * smooth(122, 112, h) * smooth(98, 112, h)
    paint_marble(w, where, inside, v)

    shell = (d <= 0) & (d > -2.5)
    # Hem of gold.
    w.put(where, shell & (h == 4), "gold_block")
    w.put(where, shell & (h == 7) & (np.floor(th * 20) % 2 == 0), "gold_block")
    # Neckline.
    neck = 154 - 14 * np.clip(1 - np.abs(dx) / 9, 0, 1)
    w.put(where, shell & (dz > 0) & (np.abs(h - neck) < 0.9) & (np.abs(dx) < 10), "gold_block")

    # The mantle: from her right shoulder across to the left hip, proud of the dress, with its own folds.
    line = 122 - 1.35 * dxs - 0.016 * dxs ** 2
    off = h - line
    width = 11 + 0.12 * np.abs(dxs)
    mf = ((np.cos(off * 2 * np.pi / 7.2 + np.sin(dxs / 7)) + 1) / 2) ** 1.3
    md = base - 2.6 - 2.2 * mf - (amp * 0.35)
    m = (md <= 0) & (md > -5) & (np.abs(off) < width) & (h < 151) & (h > 80) & ((dz > 0) | (h < 100))
    paint_marble(w, where, m, 0.2 + 0.72 * mf - 0.1 * (off < -width + 3), seed=3)
    w.put(where, m & (md > -2) & (off < -width + 1.6), "gold_block")
    w.put(where, m & (md > -2) & (off > width - 1.4), "gold_block")

    # Girdle of gold under the breast.
    belt = (np.abs(h - 113) < 1.6) & (d <= 1.2) & (d > -2)
    w.put(where, belt, "gold_block")
    w.put(where, belt & (h == 113) & (np.floor(th * 14) % 2 == 0), "raw_gold_block")

    # A fall of the mantle down her left side, in zigzag pleats.
    where, p = w.near((CX - 36, Y0 + 18, CZ - 8), (CX - 8, Y0 + 98, CZ + 26))
    x, y, z = p
    h = (y - Y0).astype(float)
    k = np.clip((95 - h) / 72, 0, 1)
    mid = CX - 18 - 9 * k - 1.5 * np.sin(h / 11)
    half = 4 + 5 * k
    u = (x - mid) / half
    zig = np.cos(u * np.pi * 2.6 + h / 30)
    zc = CZ + 14 + 8 * k + 2.6 * zig
    hem = 26 + 16 * np.abs(((u * 1.3) % 1) - 0.5) + 10 * (u + 1) / 2
    cloth = (np.abs(u) <= 1) & (np.abs(z - zc) <= 2) & (h <= 95) & (h >= hem)
    paint_marble(w, where, cloth, 0.25 + 0.68 * (zig + 1) / 2, seed=5)
    w.put(where, cloth & (h < hem + 1.5), "gold_block")


def arms(w):
    for s in (-1, 1):
        sh = (CX + s * 18, Y0 + 145, CZ - 1)
        el = (CX + s * 29, Y0 + 118 + (s > 0) * 1, CZ + 9)
        wr = wrist(s)
        # Upper arm in a soft sleeve, forearm bare.
        upper = voxel.curve([(*sh, 7.2), (CX + s * 25, Y0 + 133, CZ + 2, 6.2), (*el, 5.2)], 14)
        where, pt, d = w.tube(upper, "smooth_quartz")
        x, y, z = pt
        ridge = np.cos((y - Y0 + 0.5 * s * (x - CX) + 0.5 * z) * 2 * np.pi / 7)
        paint_marble(w, where, d <= 0, 0.62 + 0.33 * ridge, seed=8)

        # The long sleeve that hangs from the forearm.
        n = 90
        for i in range(n + 1):
            t = i / n
            px = el[0] + (wr[0] - el[0]) * t * 0.9
            py = el[1] + (wr[1] - el[1]) * t * 0.9
            pz = el[2] + (wr[2] - el[2]) * t * 0.9
            drop = 46 * (1 - t) ** 1.3 + 9
            wav = np.cos(t * np.pi * 7)
            for k in range(int(drop) + 1):
                f = k / drop
                ox = s * (2.6 * wav * smooth(0.05, 0.7, f) + 3 * np.sin(f * 2.4) * (1 - t))
                oz = 1.2 * wav * f - 4 * f * (1 - t)
                xx, yy, zz = int(round(px + ox)), int(round(py - k)), int(round(pz + oz))
                v = 0.55 + 0.4 * wav - 0.12 * smooth(0.6, 0, f)
                name = MARBLE[int(np.clip(v * 6, 0, 5))]
                if k > drop - 2:
                    name = "gold_block"
                for a in (0, -s):
                    for b in (0, -1):
                        w.set(xx + a, yy, zz + b, name)
        # Forearm over the sleeve.
        fore = voxel.curve([(*el, 5.0), ((el[0] + wr[0]) / 2 + s * 2, (el[1] + wr[1]) / 2 - 0.5, (el[2] + wr[2]) / 2 + 2, 4.2),
                            (*wr, 2.7)], 14)
        w.tube(fore, "smooth_quartz")
        w.tube([(el[0], el[1], el[2], 5.8), tuple(fore[9][:3]) + (5.4,)], "white_concrete")
        c = fore[24]
        w.tube([(c[0], c[1], c[2], 3.6), (fore[24][0] - s * 0.3, fore[24][1], fore[24][2] + 0.3, 3.6)], "gold_block")
        # A clasp of gold on the shoulder.
        wh, q = w.near((sh[0] - 4, sh[1] - 4, CZ), (sh[0] + 4, sh[1] + 4, CZ + 12))
        w.put(wh, voxel.ball(q, (CX + s * 17, Y0 + 147, CZ + 7), 2.6) <= 0, "gold_block")


# ------------------------------------------------------------------ sword and hands

SZ = CZ + 29


def sword(w):
    top = Y0 + 115
    for y in range(Y0, top):
        h = y - Y0
        half = min(5, 0.6 + h * 0.45) if h < 16 else 5 - 0.8 * smooth(20, 60, h) * smooth(100, 60, h)
        half = int(round(half))
        for dx in range(-half, half + 1):
            edge = abs(dx) == half
            x = CX + dx
            name = "smooth_quartz" if edge else "light_gray_concrete" if abs(dx) >= half - 2 and half > 3 else "smooth_stone"
            w.set(x, y, SZ, name)
            if not edge:
                w.set(x, y, SZ - 1, "light_gray_concrete")
                w.set(x, y, SZ + 1, name)
        if 7 < h < 110:
            w.set(CX, y, SZ + 1, "ochre_froglight" if h % 9 < 6 else "gold_block")
            w.set(CX, y, SZ + 2, "air")
    # Crossguard: two arms that curl down.
    for s in (-1, 1):
        pts = voxel.curve([(CX, top + 1, SZ, 3.2), (CX + s * 9, top, SZ, 2.4), (CX + s * 15, top - 1, SZ, 1.8),
                           (CX + s * 18, top - 4, SZ, 1.6), (CX + s * 16, top - 6, SZ, 1.0)], 12)
        w.tube(pts, "gold_block")
    wh, q = w.near((CX - 6, top - 5, SZ - 5), (CX + 6, top + 7, SZ + 5))
    w.put(wh, voxel.egg(q, (CX, top + 1, SZ), (4.5, 5, 3.5)) <= 0, "gold_block")
    w.put(wh, voxel.ball(q, (CX, top + 1, SZ + 3), 2.0) <= 0, "sea_lantern")
    # Grip and pommel.
    w.tube([(CX, top + 4, SZ, 2.1), (CX, top + 29, SZ, 2.1)], "stripped_dark_oak_wood")
    for y in range(top + 5, top + 29, 3):
        w.tube([(CX, y, SZ, 2.2), (CX, y, SZ, 2.2)], "raw_gold_block")
    wh, q = w.near((CX - 6, top + 26, SZ - 6), (CX + 6, top + 38, SZ + 6))
    w.put(wh, voxel.egg(q, (CX, top + 32, SZ), (3.4, 3.4, 3.4)) <= 0, "gold_block")
    w.put(wh, voxel.ball(q, (CX, top + 32, SZ + 2.8), 1.2) <= 0, "sea_lantern")


def wrist(s):
    return (CX + s * 11, Y0 + (137 if s > 0 else 123), CZ + 24)


def fist():
    """A closed hand seen from the front, from the top row down; the wrist is on the left, the finger tips on the right.
    T the thumb, # and o skin further and less far out, - the shadow between two fingers, which runs down aslant."""
    rows = []
    for r in range(14):
        line = ""
        for c in range(14):
            thumb = abs(r - (4.2 - 0.55 * (c - 1))) if 1 <= c <= 8 else 9
            # Rounded at the four corners, the finger tips each a little shorter or longer.
            end = (8, 10, 11, 12, 13, 12, 13, 13, 12, 13, 12, 11, 10, 8)[r]
            start = (9, 6, 4, 2, 1, 0, 0, 0, 0, 0, 1, 2, 3, 5)[r]
            if thumb <= 1.3:
                line += "T"
            elif not start <= c <= end or r < 2:
                line += " "
            elif (c >= 3 and int(np.floor(r - 0.36 * (c - 3) + 0.5)) in (5, 8, 11)) or thumb <= 2.2:
                # The finger tips part at their ends; further in the line lies flush.
                line += " " if c >= end - 1 else "-"
            else:
                line += "o" if c in (0, 1, end) or r in (2, 13) else "#"
        rows.append(line)
    return rows


def hands(w):
    """Her left hand (to the east) above, the right one below, both closed round the grip: the back of the hand on the
    side of its wrist, four fingers slanting down across the front, the thumb on top."""
    look = {"T": (6, "snow_block"), "#": (5, "smooth_quartz"), "o": (4, "smooth_quartz"), ".": (3, "smooth_quartz"),
            "-": (5, "light_gray_concrete")}
    for s, low in ((1, 131), (-1, 117)):
        base = Y0 + low
        wr = wrist(s)
        for x in range(-6, 9):
            for y in range(base - 3, base + 14):
                for z in range(SZ + 2, SZ + 8):
                    if w.get(CX + s * x, y, z) != "air":
                        w.set(CX + s * x, y, z, "air")
        w.tube([(wr[0], wr[1], wr[2], 2.6), (CX + s * 6, base + 6, SZ, 3.2)], "smooth_quartz")
        shape = fist()
        for row, line in enumerate(shape):
            for col, ch in enumerate(line):
                if ch == " ":
                    continue
                u = 7 - col
                y = base + len(shape) - 1 - row - 1
                out, name = look[ch]
                for z in range(SZ + 1, SZ + out + 1):
                    w.set(CX + s * u, y, z, name)


# ------------------------------------------------------------------ head

HY = Y0 + 172       # the middle of the head
# Half the width of the face, row by row from the chin up.
FACE = {-10: 2, -9: 3, -8: 4, -7: 5, -6: 6, -5: 6, -4: 7, -3: 7, -2: 7, -1: 7, 0: 7, 1: 7, 2: 7, 3: 7, 4: 7, 5: 6, 6: 5,
        7: 3}
HZ = CZ + 2


def head(w):
    # Neck.
    w.tube([(CX, Y0 + 150, CZ, 5.6), (CX, Y0 + 163, CZ + 1, 4.8)], "smooth_quartz")
    for s in (-1, 1):
        w.tube([(CX + s * 4, Y0 + 162, CZ + 2, 1.0), (CX + s * 1, Y0 + 153, CZ + 5, 0.9)], "white_concrete")
    # A collar of gold.
    where, p = w.near((CX - 9, Y0 + 151, CZ - 9), (CX + 9, Y0 + 155, CZ + 9))
    r = np.hypot(p[0] - CX, p[2] - CZ)
    w.put(where, (np.abs(p[1] - (Y0 + 154 - np.maximum(0, p[2] - CZ) * 0.35)) < 0.8) & (r < 6.8) & (r > 4.8), "gold_block")

    # Skull and jaw.
    where, p = w.near((CX - 12, HY - 14, HZ - 12), (CX + 12, HY + 13, HZ + 14))
    x, y, z = p
    skull = voxel.egg(p, (CX, HY + 1, HZ - 1), (9.3, 11, 10))
    jaw = voxel.egg(p, (CX, HY - 4, HZ + 1), (7.4, 8, 8.4))
    w.put(where, voxel.blend(skull, jaw, 2) <= 0, "smooth_quartz")

    # The face, a map of depth: for each column and row, how far forward the skin reaches. The forehead is flat from
    # row to row, so that no bars cross it.
    for dy in range(-10, 9):
        for dx in range(-FACE.get(dy, 0), FACE.get(dy, 0) + 1):
            if dy not in FACE:
                continue
            a = abs(dx)
            z = 10.0 - 0.062 * a * a - max(0, -5 - dy) * 0.45 - max(0, dy - 6) * 0.8
            name = "smooth_quartz"
            # Lowered lids: the lid swells, and the lashes hang under it as a curve.
            if 2 <= a <= 5 and dy == 1:
                z -= 0.5
            if (dy == -1 and a in (3, 4)) or (dy == 0 and a in (2, 5)):
                name = "light_gray_concrete"
            if dy == -2 and 2 <= a <= 5:
                z -= 0.2
            # A small mouth.
            if dy == -6 and a <= 1:
                name = "white_terracotta"
                z += 0.2
            if dy == -7 and a == 0:
                z += 0.6                                  # the lower lip
            front = int(round(HZ + z))
            for zz in range(HZ - 1, HZ + 15):
                if zz <= front:
                    if zz >= front - 2 or not w.cells[HY + dy, zz, CX + dx]:
                        w.set(CX + dx, HY + dy, zz, name)
                else:
                    w.set(CX + dx, HY + dy, zz, "air")
    # A narrow nose, one block wide.
    for dy, out in ((1, 0), (0, 1), (-1, 1), (-2, 1), (-3, 2)):
        for k in range(out + 1):
            w.set(CX, HY + dy, HZ + 10 + k, "smooth_quartz")


def hair(w):
    rng = np.random.default_rng(3)
    where, p = w.near((CX - 16, HY - 12, HZ - 16), (CX + 16, HY + 17, HZ + 13))
    x, y, z = p
    dx, dy, dz = x - CX, y - HY, z - HZ
    cap = voxel.egg(p, (CX, HY + 2, HZ - 1.5), (11, 12.5, 11.5))
    face = (dz > 1) & (dy < 7.6 - 0.1 * dx * dx) & (np.abs(dx) <= 7)
    ang = np.arctan2(dx, dz + 0.0001)
    strand = np.cos(ang * 17 + dy * 0.45 * np.sign(dx))
    d = cap - 0.8 * (strand > 0.3)
    inside = (d <= 0) & ~face & (dy > -10)
    w.ramp(where, inside, 0.5 + 0.45 * strand, ["light_gray_concrete", "white_concrete", "white_concrete", "smooth_quartz", "smooth_quartz"], rough=0.02)
    # The parting.
    w.put(where, inside & (dx == 0) & (dy > 7) & (dz > -4), "light_gray_concrete")

    tones = ["smooth_quartz", "white_concrete", "smooth_quartz", "white_concrete", "smooth_quartz"]
    for s in (-1, 1):
        for i in range(11):
            a = 1.15 + i * 0.19          # from the temple to the back
            sx, sz = CX + s * np.sin(a) * 9.6, HZ - 1 + np.cos(a) * 9.6
            front = i < 4
            end_h = 128 + rng.uniform(-6, 8) if front else 132 + rng.uniform(-8, 6)
            ex = CX + s * (13 + i * 1.3 if front else 17 - (i - 4) * 2)
            ez = CZ + (13 - i * 1.5 if front else -6 - (i - 4) * 0.6)
            ph = rng.uniform(0, 6)
            pts = [(sx, HY + 6, sz, 2.2),
                   (CX + s * (np.sin(a) * 11 + 1), HY - 6, HZ - 1 + np.cos(a) * 10.5, 2.4),
                   (CX + s * (np.sin(a) * 11.5 + 2 + np.sin(ph)), HY - 15, (sz + ez) / 2 + np.cos(ph), 2.2),
                   ((sx + ex) / 2 + s * 3, Y0 + 147, ez + 1, 2.0),
                   (ex, Y0 + end_h, ez, 0.7)]
            q = voxel.curve(pts, 14)
            t = np.arange(len(q))
            q[:, 0] += s * 1.1 * np.sin(t / 5 + ph) * np.clip(t / 25, 0, 1)
            w.tube(q, tones[i % len(tones)])
    # A diadem.
    where, p = w.near((CX - 14, HY + 3, HZ - 16), (CX + 14, HY + 14, HZ + 14))
    x, y, z = p
    band = np.abs((y - HY) - (7.5 + 0.12 * (z - HZ))) < 0.9
    cap = voxel.egg(p, (CX, HY + 2, HZ - 1.5), (12, 13.5, 12.8))
    inner = voxel.egg(p, (CX, HY + 2, HZ - 1.5), (9.5, 11, 10))
    w.put(where, band & (cap <= 0) & (inner > 0) & (w.cells[where] != AIR), "gold_block")
    zf = HZ + 10
    for dx, up in ((0, 6), (-1, 3), (1, 3), (-3, 2), (3, 2), (-5, 1), (5, 1)):
        zz = int(round(zf - 0.08 * dx * dx))
        for k in range(up + 1):
            w.set(CX + dx, HY + 8 + k, zz, "gold_block")
    w.set(CX, HY + 9, zf + 1, "sea_lantern")
    w.set(CX, HY + 10, zf + 1, "gold_block")


# ------------------------------------------------------------------ wings

def wing_z(u):
    return CZ - 17 - 7 * np.sin(np.pi * np.clip(u / 70, 0, 1)) + 0.0065 * np.maximum(0, u - 60) ** 2


class Wing:
    def __init__(self, w, side):
        self.w, self.side = w, side

    def blade(self, pts, half, layer, ramp, flip=1, tip=None, shaft=None):
        """A curved feather: a flat blade along `pts` (u outward, h up). One edge is in shade and set back."""
        q = voxel.curve([(u, v, 0) for u, v in pts], 24)[:, :2]
        seg = np.diff(q, axis=0)
        ln = np.hypot(seg[:, 0], seg[:, 1])
        acc = np.r_[0, np.cumsum(ln)]
        total = acc[-1]
        lo, hi = q.min(0) - half - 1, q.max(0) + half + 1
        uu, hh = np.meshgrid(np.arange(int(lo[0]), int(hi[0]) + 2), np.arange(int(lo[1]), int(hi[1]) + 2))
        best = np.full(uu.shape, 1e9)
        along = np.zeros(uu.shape)
        side = np.zeros(uu.shape)
        for i in range(len(seg)):
            a, d = q[i], seg[i]
            l2 = max(d @ d, 1e-9)
            t = np.clip(((uu - a[0]) * d[0] + (hh - a[1]) * d[1]) / l2, 0, 1)
            ex, ey = uu - a[0] - t * d[0], hh - a[1] - t * d[1]
            dist = np.hypot(ex, ey)
            m = dist < best
            best = np.where(m, dist, best)
            along = np.where(m, (acc[i] + t * ln[i]) / total, along)
            side = np.where(m, np.sign(d[0] * ey - d[1] * ex) * dist, side)
        width = half * np.minimum(1, 0.55 + along * 2.2) * np.sqrt(np.clip((1 - along) / 0.28, 0, 1))
        width = np.maximum(width, 0.55)
        inside = best <= width + 0.15
        off = side / np.maximum(width, 0.8) * flip          # -1 one edge, 1 the other
        for j, i in zip(*np.nonzero(inside)):
            u, h, o, t = int(uu[j, i]), int(hh[j, i]), off[j, i], along[j, i]
            x = CX + self.side * u
            y = Y0 + h
            zf = wing_z(u) + layer + o * 0.5 + t * 0.8
            z = int(round(zf))
            if o < -0.62:
                name = ramp[0]
            elif o < -0.25:
                name = ramp[1]
            elif o < 0.45:
                name = ramp[2]
            else:
                name = ramp[3]
            if shaft and abs(o) < 0.6 / max(width[j, i], 1) + 0.05 and t < 0.8:
                name = shaft
            if tip and t > 0.91:
                name = tip
            for k in range(3):
                self.w.set(x, y, z - k, name)

    def build(self):
        S, E, Wr, T = (8.0, 140.0), (30.0, 178.0), (50.0, 206.0), (68.0, 216.0)
        self.arm = [S, (17, 164), E, (40, 196), Wr, (59, 214), T]
        line = "light_gray_concrete"          # only where one feather lies over the next
        bright = [line, "smooth_quartz", "snow_block", "snow_block"]
        soft = [line, "smooth_quartz", "smooth_quartz", "snow_block"]
        mid = [line, "white_concrete", "smooth_quartz", "smooth_quartz"]
        white = [line, "smooth_quartz", "snow_block", "snow_block"]

        def lerp(a, b, t):
            return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)

        def feather(base, angle, length, bend):
            a, m = np.radians(angle), np.radians(angle + bend)
            return [base, (base[0] + np.cos(m) * length * 0.52, base[1] + np.sin(m) * length * 0.52),
                    (base[0] + np.cos(a) * length, base[1] + np.sin(a) * length)]

        # Primaries: a great fan from the hand.
        angles = [38, 24, 10, -4, -18, -32, -44, -55, -65, -73]
        lens = [32, 39, 45, 52, 60, 70, 78, 83, 85, 84]
        for i in range(9, -1, -1):
            t = 1 - i / 9
            base = lerp((52, 201), T, t)
            self.blade(feather(base, angles[i], lens[i], 9 if angles[i] < 20 else -6), 4.6,
                       -1.0 - 0.35 * i + 2.5, soft if i % 2 else bright, flip=1)
        # Secondaries along the arm, hanging.
        n = 10
        for i in range(n):
            t = i / (n - 1)
            base = lerp((13, 160), E, t * 2) if t < 0.5 else lerp(E, (52, 204), t * 2 - 1)
            ang = -96 + 19 * t
            self.blade(feather(base, ang, 48 + 38 * t, -7), 4.4, -1.5 + 0.22 * i, soft if i % 2 else bright)
        # Middle coverts.
        n = 13
        for i in range(n - 1, -1, -1):
            t = i / (n - 1)
            base = lerp((12, 158), E, t * 2.6) if t < 0.385 else lerp(E, T, (t - 0.385) / 0.615)
            ang = -95 + 55 * smooth(0.45, 1.0, t) + 16 * min(t, 0.6)
            self.blade(feather(base, ang, 27 + 15 * np.sin(t * 2.6), -10), 3.5, 4.5 + 0.12 * (n - i),
                       mid if i % 2 else soft)
        # Small coverts in two rows.
        for row, (length, layer, drop) in enumerate(((19, 7.5, 7), (12, 9.5, 1))):
            n = 17 + row * 2
            for i in range(n - 1, -1, -1):
                t = i / (n - 1)
                base = lerp((11, 154), E, t * 2.6) if t < 0.385 else lerp(E, T, (t - 0.385) / 0.615)
                base = (base[0] + drop * 0.25, base[1] - drop)
                ang = -92 + 62 * smooth(0.45, 1.0, t) + 20 * min(t, 0.6)
                self.blade(feather(base, ang, length, -12), 2.6, layer + 0.08 * (n - i),
                           white if (i + row) % 2 else soft)
        # The backs have their rows of coverts too.
        for length, layer, drop, n in ((40, -5.0, 4, 13), (22, -7.0, 2, 17)):
            for i in range(n - 1, -1, -1):
                t = i / (n - 1)
                base = lerp((12, 156), E, t * 2.6) if t < 0.385 else lerp(E, T, (t - 0.385) / 0.615)
                ang = -93 + 58 * smooth(0.45, 1.0, t) + 17 * min(t, 0.6)
                self.blade(feather((base[0], base[1] - drop), ang, length, -10), 3.2, layer - 0.1 * (n - i),
                           mid if i % 2 else white, flip=-1)
        # The bone along the top, edged with gold.
        arm = [(u, h) for u, h in self.arm]
        q = voxel.curve([(CX + self.side * u, Y0 + h, wing_z(u) + 8, r) for (u, h), r in
                         zip(arm, (4.5, 5.0, 5.2, 4.4, 4.2, 3.0, 1.2))], 20)
        self.w.tube(q, "smooth_quartz")
        gold = q.copy()
        gold[:, 0] -= self.side * 1.6
        gold[:, 1] += gold[:, 3] * 0.8
        gold[:, 2] += 1.5
        gold[:, 3] = 1.1
        self.w.tube(gold, "gold_block")
        for u, h in (E, Wr):
            x, y, z = CX + self.side * u, Y0 + h, wing_z(u) + 13
            wh, p = self.w.near((x - 4, y - 4, z - 4), (x + 4, y + 4, z + 4))
            self.w.put(wh, voxel.ball(p, (x, y, z), 2.3) <= 0, "gold_block")
            self.w.put(wh, voxel.ball(p, (x, y, z + 1.6), 1.2) <= 0, "sea_lantern")


def wings(w):
    for side in (-1, 1):
        Wing(w, side).build()


# ------------------------------------------------------------------ halo

def halo(w):
    hz = CZ - 13
    cy = HY + 7
    where, p = w.near((CX - 42, cy - 42, hz - 2), (CX + 42, cy + 42, hz + 1))
    x, y, z = p
    dx, dy = x - CX, y - cy
    r = np.hypot(dx, dy)
    a = np.arctan2(dx, dy)
    plane = z >= hz - 1
    empty = w.cells[where] == AIR
    ring = plane & empty
    w.put(where, ring & (np.abs(r - 26) < 1.7), "gold_block")
    w.put(where, ring & (np.abs(r - 26) < 0.6) & (z == hz + 1), "ochre_froglight")
    w.put(where, plane & empty & (np.abs(r - 22) < 1.0), "ochre_froglight")
    w.put(where, plane & empty & (np.abs(r - 30) < 0.6) & (z == hz), "ochre_froglight")
    rays = 24
    k = np.round(a / (2 * np.pi) * rays)
    off = np.abs(a - k / rays * 2 * np.pi) * r
    length = np.where(k % 2 == 0, 40, 34)
    m = plane & empty & (r > 30) & (r < length) & (off < 1.4 * (1 - (r - 30) / (length - 29)) + 0.25)
    w.put(where, m, "gold_block")
    w.put(where, m & (off < 0.6) & (r < length - 4) & (z == hz + 1), "shroomlight")


# ------------------------------------------------------------------ water

def basin(w, r_in, r_out, y, name="smooth_quartz"):
    """A round trough of water with a rim of gold and quartz."""
    where, p = w.near((CX - r_out - 2, y - 2, CZ - r_out - 2), (CX + r_out + 2, y + 1, CZ + r_out + 2))
    x, yy, z = p
    r = np.hypot(x - CX, z - CZ)
    w.put(where, (yy == y - 1) & (r >= r_in) & (r <= r_out + 0.5), name)
    w.put(where, (yy == y) & (r > r_out - 1.5) & (r <= r_out + 0.5), name)
    w.put(where, (yy == y - 2) & (r > r_out - 3) & (r <= r_out - 1), "polished_diorite")
    return where, p, r


def water(w):
    springs = []

    def ring(r_in, r_out, y, spouts, wide, front_gap):
        where, p, r = basin(w, r_in, r_out, y)
        x, yy, z = p
        part = (yy == y) & (r >= r_in) & (r <= r_out - 1.5)
        stair = (np.abs(x - CX) < front_gap) & (z > CZ)
        w.put(where, stair & ((yy == y) | (yy == y - 1)) & (r >= r_in) & (r <= r_out + 1), "air")
        w.put(where, part & ~stair, "water", only="air")
        a = np.arctan2(x - CX, z - CZ)
        k = a / (2 * np.pi) * spouts
        near = (np.abs(k - np.floor(k) - 0.5) * 2 * np.pi / spouts * r_out) < wide
        notch = (yy == y) & near & (r > r_out - 1.5) & (r <= r_out + 0.5) & ~stair
        w.put(where, notch, "water")
        lip = (yy == y) & near & (r > r_out + 0.5) & (r <= r_out + 1.7) & ~stair
        for j, i, l in zip(*np.nonzero(lip)):
            springs.append((int(x[j, i, l]), y, int(z[j, i, l])))
        for i in range(spouts):
            b = i / spouts * 2 * np.pi
            for d in (-1, 1):
                c = b + d * (wide + 1.2) / r_out
                px, pz = int(round(CX + np.sin(c) * r_out)), int(round(CZ + np.cos(c) * r_out))
                if not (abs(px - CX) < front_gap + 1 and pz > CZ):
                    w.set(px, y + 1, pz, "gold_block")
                    w.set(px, y + 2, pz, "lantern")

    # The crown of the temple, then a basin on the steps, then one round the island.
    ring(52, 62, Y0, 14, 4.5, 16)
    ring(65, 74, ISLE + 6, 14, 5.5, 20)
    ring(74, 82, ISLE + 1, 18, 4.0, 22)
    where, p = w.near((CX - 80, ISLE + 1, CZ - 80), (CX + 80, ISLE + 5, CZ + 80))
    x, y, z = p
    r = np.hypot(x - CX, z - CZ)
    # The wall under the middle basin.
    wall = (r > 68) & (r <= 72) & ~((np.abs(x - CX) < 20) & (z > CZ)) & (y <= ISLE + 4)
    w.put(where, wall, [(3, "quartz_bricks"), (1, "calcite")], seed=9, only="air")
    # Over the edge of the island: a channel cut to the brink, eight times.
    brink = []
    for i in range(8):
        a = (i + 0.5) / 8 * 2 * np.pi
        for off in range(-3, 4):
            b = a + off / 90
            d = 82
            while True:
                x0, z0 = int(round(CX + np.sin(b) * d)), int(round(CZ + np.cos(b) * d))
                if not (0 < x0 < 223 and 0 < z0 < 223) or not w.cells[ISLE, z0, x0] and d > 86:
                    break
                for yy in range(ISLE + 1, ISLE + 4):
                    if not (d < 84):
                        w.set(x0, yy, z0, "air")
                w.set(x0, ISLE, z0, "water")
                w.set(x0, ISLE - 1, z0, "sea_lantern" if d % 7 == 0 else "stone")
                d += 1
            if 0 < x0 < 223 and 0 < z0 < 223:
                brink.append((x0, ISLE, z0))
    for i in range(8):
        a = (i + 0.5) / 8 * 2 * np.pi
        mine = [b for b in brink if abs(np.angle(np.exp(1j * (np.arctan2(b[0] - CX, b[2] - CZ) - a)))) < 0.3]
        if not mine:
            continue
        mx, mz = np.mean([b[0] for b in mine]), np.mean([b[2] for b in mine])
        top = (7, 13, 4, 10)[i % 4]
        where, p = w.near((mx - 10, 0, mz - 10), (mx + 10, top + 1, mz + 10))
        x, y, z = p
        r = np.hypot(x - mx, z - mz) + (voxel.noise(p, 4, 30 + i) - 0.5) * 4
        deep = np.clip((top - y) / min(top, 9), 0, 1)
        rock = (y <= top) & (r <= 8.5 * (1 - deep ** 1.3 * 0.8)) & (deep < 1)
        w.put(where, rock, [(2, "stone"), (2, "andesite"), (1, "tuff")], seed=i, only="air")
        w.put(where, rock & (y == top) & (r > 4), "moss_block")
        w.put(where, rock & (y == top) & (r <= 4), "sea_lantern")
        w.put(where, (y == top + 1) & (np.abs(r - 7) < 0.8), "mossy_cobblestone_wall", only="air")
    # Lanterns on the rims of the rocks that catch the falls.
    for y in range(3, 16):
        zz, xx = np.nonzero(w.cells[y] == w.id("mossy_cobblestone_wall"))
        for x, z in zip(xx[::6], zz[::6]):
            w.set(x, y + 1, z, "lantern")
    w.flow(springs + brink)


# What a lamp may take the place of, so that nobody sees the change.
HIDE_IN = MARBLE + ["smooth_stone", "quartz_pillar", "quartz_bricks", "polished_diorite", "polished_andesite", "white_terracotta"]
FROG = "pearlescent_froglight[axis=y]"


def lamps(w):
    """Real lamps that nobody sees: each takes the place of a block of a ledge and lies under a white carpet, which
    light passes, as in the game."""
    c = w.cells
    air = c == AIR
    stone = np.isin(c, [w.id(n) for n in HIDE_IN])
    solid = ~air
    inner = np.zeros_like(air)
    inner[1:-1, 1:-1, 1:-1] = True
    closed = {}
    for name, axis, step in (("down", 0, -1), ("up", 0, 1), ("north", 1, -1), ("south", 1, 1), ("west", 2, -1), ("east", 2, 1)):
        closed[name] = np.roll(solid, -step, axis)
    sides = closed["down"] & closed["west"] & closed["east"] & closed["north"]
    # A ledge: open above. Where its front or a side is open too, one more block of marble goes there as a lip.
    ledge = stone & inner & closed["down"] & closed["north"] & np.roll(air, -1, 0)
    # Round the face only where the marble already hides the lamp on every side.
    natural = ledge & closed["south"] & closed["west"] & closed["east"]
    # No lips on the face, the neck or the hands.
    for x0, x1, y0, y1 in ((CX - 12, CX + 13, HY - 16, HY + 16), (CX - 13, CX + 14, Y0 + 110, Y0 + 150)):
        ledge[y0:y1, CZ:, x0:x1] = False

    taken = np.zeros((0, 3))

    def place(mask, y0, y1, x0, x1, gap, front_only=True):
        nonlocal taken
        ys, zs, xs = np.nonzero(mask[y0:y1, :, x0:x1])
        ys, xs = ys + y0, xs + x0
        order = np.lexsort((xs, ys, -zs))          # what is nearest to the eye first
        count = 0
        for i in order:
            x, y, z = int(xs[i]), int(ys[i]), int(zs[i])
            # Only what the front sees: nothing solid further out than a few blocks.
            if front_only and solid[y, z + 4:z + 40, x].any():
                continue
            if len(taken) and (np.abs(taken - (x, y, z)).max(1) < gap).any():
                continue
            taken = np.vstack([taken, (x, y, z)])
            count += 1
            lip = w.get(x, y, z)
            w.set(x, y, z, FROG)
            w.set(x, y + 1, z, "white_carpet")
            for a, b in ((x, z + 1), (x - 1, z), (x + 1, z)):
                if w.get(a, y, b) == "air":
                    w.set(a, y, b, lip)
        return count

    # The statue: close together at the body and the face, wider out to the tips of the wings.
    place(natural, Y0 + 118, HY + 14, CX - 18, CX + 19, 5, front_only=False)
    place(ledge, Y0 + 1, Y0 + 186, CX - 34, CX + 35, 7)
    place(ledge, Y0 + 60, 286, CX - 72, CX - 34, 8)
    place(ledge, Y0 + 60, 286, CX + 35, CX + 73, 8)
    place(ledge, Y0 + 60, 286, 3, CX - 72, 9)
    place(ledge, Y0 + 60, 286, CX + 73, 221, 9)
    # The floor round her feet, the steps of the temple and the lawn.
    for r, n, y in ((39, 36, Y0 - 1), (47, 30, Y0 - 1)):
        for i in range(n):
            a = (i + 0.5) / n * 2 * np.pi
            x, z = int(round(CX + np.sin(a) * r)), int(round(CZ + np.cos(a) * r))
            if solid[y, z, x] and air[y + 1, z, x]:
                w.set(x, y, z, FROG)
                w.set(x, y + 1, z, "white_carpet")
    for i in range(40):
        a = (i + 0.25) / 40 * 2 * np.pi
        x, z = int(round(CX + np.sin(a) * 86)), int(round(CZ + np.cos(a) * 86))
        if w.get(x, ISLE, z) in ("moss_block", "grass_block") and w.get(x, ISLE + 1, z) == "air":
            w.set(x, ISLE, z, FROG)
            w.set(x, ISLE + 1, z, "moss_carpet")
    # Lanterns under the rock of the island.
    for i in range(48):
        a = (i + 0.5) / 48 * 2 * np.pi
        d = 80 if i % 2 else 52
        x, z = int(CX + np.sin(a) * d), int(CZ + np.cos(a) * d)
        col = np.flatnonzero(w.cells[:ISLE, z, x])
        if len(col) and col[0] > 2 and w.get(x, col[0], z) != "water":
            w.set(x, col[0] - 1, z, "lantern[hanging=true]")


def build():
    w = voxel.World(224, 288, 224)
    island(w)
    w.stage("island")
    temple(w)
    inlay(w)
    stairway(w)
    w.stage("temple")
    robe(w)
    w.stage("robes")
    arms(w)
    head(w)
    hair(w)
    w.stage("figure")
    sword(w)
    hands(w)
    w.stage("sword")
    wings(w)
    w.stage("wings")
    halo(w)
    w.stage("halo")
    gardens(w)
    w.stage("gardens")
    water(w)
    lamps(w)
    w.stage("water and light")
    return w


SHOTS = {
    "hero": ["--from", "22,76,552", "--to", "112,137,112", "--fov", "40", "--time", "dusk"],
    "night": ["--from", "205,82,525", "--to", "112,139,112", "--fov", "40", "--time", "night"],
    "day": ["--from", "395,150,465", "--to", "112,139,112", "--fov", "40", "--time", "day"],
    "fall": ["--from", "196,52,250", "--to", "144,30,184", "--fov", "50", "--time", "day"],
    "close": ["--from", "150,208,262", "--to", "112,212,112", "--fov", "40", "--time", "dusk"],
    "low": ["--from", "40,22,360", "--to", "112,135,112", "--fov", "60", "--time", "dusk"],
    "sword": ["--from", "185,190,285", "--to", "112,178,125", "--fov", "40", "--time", "day"],
}

if __name__ == "__main__":
    build().save(sys.argv[1])
