"""A gothic mountain citadel: a spiral of ramparts climbs a needle of rock to a cathedral hall and a crown of spires.
Waterfalls drop into a moat around the foot of a floating land."""
import sys

import numpy as np

import voxel

C = 112                     # the middle of everything, in x and z
G = 40                      # the ground
TOP = 142                   # the summit plateau
WATER = G - 2
LAMP = "ochre_froglight"      # behind all the coloured glass
FEET = []                     # where towers stand, for the lamps at their feet

DIRS = {"east": (1, 0), "west": (-1, 0), "south": (0, 1), "north": (0, -1)}
BACK = {"east": "west", "west": "east", "south": "north", "north": "south"}

ROOF = [("dark_prismarine", "dark_prismarine_stairs"), ("prismarine_bricks", "prismarine_brick_stairs"),
        ("oxidized_cut_copper", "oxidized_cut_copper_stairs"), ("oxidized_cut_copper", "oxidized_cut_copper_stairs")]
WALL = ["stone_bricks", "stone_bricks", "polished_andesite", "polished_andesite", "polished_diorite"]
PALE = ["polished_andesite", "polished_diorite", "polished_diorite", "calcite"]


def inward(dx, dz):
    """The facing of a stair at this offset from an axis whose high side looks at the axis."""
    if abs(dx) > abs(dz):
        return "west" if dx > 0 else "east"
    return "north" if dz > 0 else "south"


M = (1 << 64) - 1


def g1(x, y, z, seed=0):
    """`voxel.grain` for one block, without the cost of numpy."""
    h = (int(x) * 0x9E3779B97F4A7C15 ^ int(y) * 0xBF58476D1CE4E5B9 ^ int(z) * 0x94D049BB133111EB ^ (seed * 7919 + 1)) & M
    h = ((h ^ (h >> 30)) * 0xBF58476D1CE4E5B9) & M
    h = ((h ^ (h >> 27)) * 0x94D049BB133111EB) & M
    return ((h ^ (h >> 31)) >> 11) / 2.0 ** 53


def noise(p, size, seed=0):
    """`voxel.noise`, with each point of the lattice worked out once."""
    q = [np.asarray(v, float) / size for v in p]
    i = [np.floor(v).astype(np.int64) for v in q]
    f = [v - w for v, w in zip(q, i)]
    f = [v * v * (3 - 2 * v) for v in f]
    low = [int(v.min()) for v in i]
    n = [int(v.max()) - l + 2 for v, l in zip(i, low)]
    table = voxel.grain(np.meshgrid(*[np.arange(l, l + m) for l, m in zip(low, n)], indexing="ij"), seed).ravel()
    at = ((i[0] - low[0]) * n[1] + (i[1] - low[1])) * n[2] + (i[2] - low[2])
    c = [table.take(at + (a * n[1] + b) * n[2] + d) for a in (0, 1) for b in (0, 1) for d in (0, 1)]
    c = [c[k] + (c[k + 1] - c[k]) * f[2] for k in (0, 2, 4, 6)]
    c = [c[k] + (c[k + 1] - c[k]) * f[1] for k in (0, 2)]
    return c[0] + (c[1] - c[0]) * f[0]


def wall_block(x, y, z, pale=False):
    """Stone of the castle: darker low down, lighter high up, in small patches."""
    v = (y - 45) / 220 + (g1(x // 2, y, z // 2, 5) - 0.5) * 0.35
    set_ = PALE if pale or y > 190 else WALL
    return set_[int(np.clip(v * len(set_), 0, len(set_) - 1))]


def stone(w, x, y, z, pale=False):
    w.set(x, y, z, wall_block(x, y, z, pale))


def is_air(w, x, y, z):
    X, Y, Z = w.size
    return 0 <= x < X and 0 <= y < Y and 0 <= z < Z and w.cells[y, z, x] == 0


def disk(cx, cz, r):
    """The blocks of a round layer."""
    n = int(r) + 1
    for dz in range(-n, n + 1):
        for dx in range(-n, n + 1):
            if dx * dx + dz * dz <= (r + 0.4) ** 2:
                yield cx + dx, cz + dz, dx, dz


def ring(cx, cz, r):
    for x, z, dx, dz in disk(cx, cz, r):
        if any((dx + a) ** 2 + (dz + b) ** 2 > (r + 0.4) ** 2 for a, b in DIRS.values()):
            yield x, z, dx, dz


# ---------------------------------------------------------------- the land and the rock

def land(w):
    where, p = w.near((0, 0, 0), (223, G, 223))
    x, y, z = p
    dx, dz = x - C, z - C
    flat = (x[0] * 1.0, np.zeros_like(x[0]) * 1.0, z[0] * 1.0)
    d = np.sqrt(dx * dx + dz * dz)
    edge = 96 + (noise(flat, 34, 1) - 0.5) * 26 + (noise(flat, 9, 2) - 0.5) * 8
    # A tongue of land to the south, where the road arrives.
    edge = edge + 17 * np.exp(-((x - C) / 26.0) ** 2) * (z > C)
    depth = np.clip((edge - d) / edge, 0, 1)
    bottom = G - 4 - 36 * depth ** 0.8 - (noise(flat, 11, 3) ** 3) * 26 * np.clip(depth * 3, 0, 1)
    bottom = bottom + (noise(p, 6, 4) - 0.5) * 5
    hill = np.round(np.clip((d - 82) / 10, 0, 1) * noise(flat, 22, 6) * 6)
    inside = (d <= edge) & (y >= bottom) & (y <= G + hill - 6 * (d > edge - 3) * (noise(flat, 5, 9) > 0.5))
    band = y + (noise(p, 13, 7) - 0.5) * 9
    w.ramp(where, inside, (band - 2) / 38, ["blackstone", "deepslate", "deepslate", "cobbled_deepslate", "tuff", "tuff",
                                           "stone", "andesite"], rough=0.05)
    part = w.cells[where]
    up = np.zeros_like(inside)
    up[:-1] = inside[1:]
    topm = inside & ~up & (y >= G - 7)
    g = noise(p, 7, 11)
    w.put(where, topm, "grass_block")
    w.put(where, topm & (g > 0.62), "moss_block")
    w.put(where, topm & (g < 0.32), "podzol")
    w.put(where, topm & (g > 0.52) & (y >= G) & (d > 84) & (noise(p, 15, 12) > 0.5), "snow_block")
    for k in (1, 2):
        under = np.zeros_like(inside)
        under[:-k] = topm[k:]
        w.put(where, under & inside, "dirt")
    # The moat.
    mid = 72 + (noise(flat, 26, 13) - 0.5) * 9
    half = 8.5 + (noise(flat, 14, 14) - 0.5) * 5
    south = np.clip((dz / np.maximum(d, 1) - 0.62) / 0.3, 0, 1)
    mid = mid + 7 * south
    half = half + 8 * south
    off = np.abs(d - mid)
    floor = WATER - 5 + np.clip(off - half + 4, 0, 4)
    moat = (off <= half) & (y >= floor) & (d < edge - 2)
    w.put(where, (off <= half + 2) & (y >= floor - 2) & (y <= G) & (part != 0), [(3, "stone"), (2, "andesite"), (2, "gravel"), (1, "mossy_cobblestone")])
    part[moat] = 0
    w.put(where, moat & (y <= WATER), "water")
    part[(off <= half + 1) & (y > G)] = 0


def angle_bulge(th, y):
    """How far the needle sticks out at an angle, as a part of its radius: a few big ribs that wander upwards."""
    return (0.085 * np.sin(5 * th + y * 0.030 + 1.0) + 0.05 * np.sin(9 * th - y * 0.051 + 2.0)
            + 0.03 * np.sin(17 * th + y * 0.11))


def radius(y):
    return np.interp(y, [30, 40, 52, 70, 96, 122, 134, TOP], [62, 56, 47, 40, 32, 28, 31, 37])


def rock(w):
    where, p = w.near((C - 72, G - 6, C - 72), (C + 72, TOP, C + 72))
    x, y, z = p
    dx, dz = x - C, z - C
    d = np.sqrt(dx * dx + dz * dz)
    th = np.arctan2(dz, dx)
    rr = radius(y) * (1 + angle_bulge(th, y))
    # Crags: noise that is stretched upwards, a finer one, and ledges every dozen blocks or so.
    q = (x, y * 0.28, z)
    crag = (np.abs(noise(q, 9, 21) - 0.5) * 2) * 11 - 4.5 + (noise(p, 5, 22) - 0.5) * 3
    step = (y / 13.0 + noise((x, y * 0.0, z), 17, 25) * 1.6) % 1
    crag = crag + 5.0 * step - 2.5
    inside = d <= rr + crag * np.clip((TOP - y) / 14, 0.15, 1)
    # Two shoulders of bare rock to the south, on both sides of the gatehouse.
    for th0, rad, h, r0 in ((2.36, 47, 50, 13), (0.74, 45, 44, 14)):
        for k, (out, up, thick) in enumerate(((0, 0.45, 1.0), (-7, 0.75, 0.75), (-11, 1.0, 0.5))):
            bx, bz = C + (rad + out) * np.cos(th0), C + (rad + out) * np.sin(th0)
            top_ = G + h * up + (noise(p, 8, 26) - 0.5) * 5
            r = r0 * thick + (noise(q, 6, 27) - 0.5) * 8 + (top_ - y) * 0.09
            inside = inside | ((np.hypot(x - bx, z - bz) <= r) & (y <= top_))
    # How open each block is: edges stand in the light, clefts are dark.
    k = 3
    pad = np.pad(inside.astype(np.int32), k + 1, mode="edge")
    for axis in range(3):
        c = np.cumsum(pad, axis=axis)
        a = [slice(None)] * 3
        b = [slice(None)] * 3
        a[axis], b[axis] = slice(2 * k + 1, None), slice(None, -(2 * k + 1))
        pad = c[tuple(a)] - c[tuple(b)]
    n0, n1, n2 = inside.shape
    openness = 1 - pad[:n0, :n1, :n2] / (2 * k + 1) ** 3
    band = 0.33 + (openness - 0.47) * 1.9 + (y - 90) / 600 + (noise(q, 7, 23) - 0.5) * 0.25 + 0.09 * np.sin((y + noise(p, 20, 24) * 14) * 0.6)
    w.ramp(where, inside, band, ["deepslate", "deepslate", "cobbled_deepslate", "tuff", "tuff", "stone", "andesite"], rough=0.035, seed=3)
    # Three spurs of rock that lean on the needle.
    for th0, rad, h, r0 in ((3.45, 52, 46, 13), (-0.35, 50, 62, 12), (4.55, 46, 80, 13)):
        bx, bz = C + rad * np.cos(th0), C + rad * np.sin(th0)
        pts = [(bx, G - 4, bz, r0), (C + (rad - 8) * np.cos(th0), G + h * 0.55, C + (rad - 8) * np.sin(th0), r0 * 0.6),
               (C + (rad - 12) * np.cos(th0 + 0.05), G + h, C + (rad - 12) * np.sin(th0 + 0.05), 1.5)]
        wh, q2, dist = w.tube(pts, "tuff", only="air")
        rough = dist + (noise((q2[0], q2[1] * 0.3, q2[2]), 5, 31) - 0.5) * 6
        w.ramp(wh, (rough <= 0) & (q2[1] >= G - 4), (q2[1] - G) / 90 + 0.2 + (noise(q2, 6, 32) - 0.5) * 0.6,
               ["deepslate", "cobbled_deepslate", "tuff", "tuff", "stone", "andesite"], seed=4)


# ---------------------------------------------------------------- pieces of architecture

def window(w, x, z, y, face, h=3, width=1, glass="orange_stained_glass", frame=True):
    """A lit window in a wall that looks to `face`; x,z is the middle of it in the outer layer."""
    ox, oz = DIRS[face]
    tx, tz = -oz, ox
    half = width // 2
    for i in range(-half, half + 1):
        top = h + (1 if (width > 1 and i == 0) else 0)
        for k in range(top):
            a, b = x + tx * i, z + tz * i
            w.set(a, y + k, b, LAMP if k == 1 and g1(a, y, b, 61) < 0.6 else glass if (k + i) % 4 else "yellow_stained_glass")
            w.set(a - ox, y + k, b - oz, LAMP)
            w.set(a + ox, y + k, b + oz, "air")
        if frame:
            w.set(x + tx * i + ox, y - 1, z + tz * i + oz, f"stone_brick_slab[type=top]")
            w.set(x + tx * i, y + top, z + tz * i, "calcite")
    if frame:
        for i in range(-half, half + 1):
            top = h + (1 if (width > 1 and i == 0) else 0)
            w.set(x + tx * i + ox, y + top, z + tz * i + oz, f"stone_brick_stairs[facing={BACK[face]},half=top]")
        for k in range(h):
            for s in (-half - 1, half + 1):
                w.set(x + tx * s, y + k, z + tz * s, "calcite" if k in (0, h - 1) else wall_block(x, y + k, z))


def cone(w, cx, cz, y0, r, h, dormers=0, turn=0):
    """A steep, slightly hollow roof with a flared eave, and a finial."""
    def rad(k):
        t = k / h
        return r * (1 - t) ** 1.22 + (1.0 if k == 0 else 0)
    for k in range(h):
        a, above = rad(k), rad(k + 1) if k + 1 < h else -1
        v = k / h * 0.95 + (g1(cx, y0 + k, cz, 8) - 0.5) * 0.3
        full, stair = ROOF[int(np.clip(v * len(ROOF), 0, len(ROOF) - 1))]
        if k == 0:
            full, stair = "deepslate_tiles", "deepslate_tile_stairs"
        for x, z, dx, dz in disk(cx, cz, a):
            d2 = dx * dx + dz * dz
            if d2 > (above + 0.4) ** 2 or above < 0:
                w.set(x, y0 + k, z, f"{stair}[facing={inward(dx, dz)}]" if d2 > 0 else full)
            elif a < 3 or d2 > (a - 2.5) ** 2:
                w.set(x, y0 + k, z, full)
    # Under the eave.
    for x, z, dx, dz in ring(cx, cz, rad(0)):
        if is_air(w, x, y0 - 1, z):
            w.set(x, y0 - 1, z, f"deepslate_tile_stairs[facing={inward(dx, dz)},half=top]")
    if r >= 4:
        out = int(rad(0))
        for dx, dz, side in [(a, b, c) for a, b in DIRS.values() for c in (-2, 2)]:
            x, z = cx + dx * out + dz * side, cz + dz * out - dx * side
            if is_air(w, x, y0 - 2, z) and not is_air(w, x, y0 - 1, z):
                w.set(x, y0 - 2, z, "lantern[hanging=true]")
    top = y0 + h
    if dormers and r >= 5:
        for n, face in enumerate(("south", "west", "east", "north")):
            if n >= dormers:
                break
            dormer(w, cx, cz, y0 + max(2, h // 9), int(round(rad(max(2, h // 9)))), face)
    for k in range(2):
        w.set(cx, top + k, cz, "prismarine_wall")
    w.set(cx, top + 2, cz, LAMP)
    w.set(cx, top + 3, cz, "lightning_rod")


def dormer(w, cx, cz, y, r, face):
    ox, oz = DIRS[face]
    tx, tz = -oz, ox
    fx, fz = cx + ox * (r + 1), cz + oz * (r + 1)
    for back in range(0, 4):
        for i in (-1, 0, 1):
            for k in range(-1, 3):
                stone(w, fx - ox * back + tx * i, y + k, fz - oz * back + tz * i, True)
        for i, facing in ((-2, inward(-tx, -tz)), (2, inward(tx, tz))):
            w.set(fx - ox * back + tx * i, y + 2, fz - oz * back + tz * i, f"deepslate_tile_stairs[facing={facing}]")
        for i, facing in ((-1, inward(-tx, -tz)), (1, inward(tx, tz))):
            w.set(fx - ox * back + tx * i, y + 3, fz - oz * back + tz * i, f"deepslate_tile_stairs[facing={facing}]")
        w.set(fx - ox * back, y + 3, fz - oz * back, "deepslate_tiles")
        w.set(fx - ox * back, y + 4, fz - oz * back, "deepslate_tile_slab")
    for k in (0, 1):
        w.set(fx, y + k, fz, "yellow_stained_glass")
        w.set(fx - ox, y + k, fz - oz, LAMP)
    w.set(fx + ox, y - 1, fz + oz, "stone_brick_slab[type=top]")


def flag(w, x, y, z, length=9, colour="red"):
    """A pole on a finial, with cloth that waves to the east."""
    for k in range(7):
        w.set(x, y + k, z, "dark_oak_fence")
    w.set(x, y + 7, z, "gold_block")
    for i in range(1, length + 1):
        wave = int(round(np.sin(i * 0.75) * 1.3))
        high = 4 if i < length * 0.45 else 3 if i < length * 0.8 else 2
        sag = i // 4
        for k in range(high):
            w.set(x + i, y + 6 - k - sag, z + wave, f"{colour}_wool" if k != 1 or i > length * 0.7 else "yellow_wool")


def corbel(w, cx, cz, y, r):
    """Steps outwards under a gallery: two rows of upside-down stairs."""
    for k in (0, 1):
        for x, z, dx, dz in ring(cx, cz, r + 1 + k):
            if (x + z) % 3 == 0 and k == 0:
                stone(w, x, y + k, z)
            else:
                w.set(x, y + k, z, f"stone_brick_stairs[facing={inward(dx, dz)},half=top]")


def tower(w, cx, cz, y0, y1, r, roof=None, gallery=True, ribs=True, dormers=0, foot=0, pale=False, flagged=None):
    """A round tower from y0 to the eave at y1, with its roof. `foot` rows below y0 taper to a point (a turret)."""
    if r >= 3:
        FEET.append((cx, cz, y0, r))
    for k in range(1, foot + 1):
        rr = r * (1 - k / (foot + 1)) + 0.2
        for x, z, dx, dz in disk(cx, cz, rr):
            if (dx * dx + dz * dz) > (r * (1 - (k + 1) / (foot + 1)) + 0.6) ** 2:
                if is_air(w, x, y0 - k, z):
                    w.set(x, y0 - k, z, f"stone_brick_stairs[facing={inward(dx, dz)},half=top]")
            else:
                stone(w, x, y0 - k, z)
    for y in range(y0, y1):
        for x, z, dx, dz in disk(cx, cz, r):
            if dx * dx + dz * dz > max(r - 2.6, 0) ** 2:
                stone(w, x, y, z, pale)
    # Pilasters between the windows.
    if ribs and r >= 4:
        m = int(round((r + 0.9) * 0.7071))
        for sx in (-1, 1):
            for sz in (-1, 1):
                for y in range(y0, y1 - 3):
                    stone(w, cx + sx * m, y, cz + sz * m, pale)
                    if r >= 7:
                        stone(w, cx + sx * (m - 1), y, cz + sz * m, pale)
                        stone(w, cx + sx * m, y, cz + sz * (m - 1), pale)
                w.set(cx + sx * m, y1 - 3, cz + sz * m, f"stone_brick_stairs[facing={inward(sx, 0)}]")
    # Cornices.
    cornices = list(range(y1 - 15, y0 + 6, -17))
    for y in cornices:
        for x, z, dx, dz in ring(cx, cz, r + 1):
            if is_air(w, x, y, z):
                w.set(x, y, z, "calcite" if r >= 4 else "stone_brick_slab[type=top]")
            if is_air(w, x, y - 1, z):
                w.set(x, y - 1, z, f"stone_brick_stairs[facing={inward(dx, dz)},half=top]")
    if r >= 4:
        for j, y in enumerate(cornices):
            for a in range(6):
                th = a * np.pi / 3 + 0.45 + j * 0.8
                x, z = int(round(cx + (r + 1) * np.cos(th))), int(round(cz + (r + 1) * np.sin(th)))
                if is_air(w, x, y + 1, z) and not is_air(w, x, y, z):
                    w.set(x, y + 1, z, "lantern")
    # Windows: tall under the eave, small ones below, in turning order.
    wide = 3 if r >= 6 else 1
    if y1 - y0 > 9:
        for face in DIRS:
            ox, oz = DIRS[face]
            window(w, cx + ox * r, cz + oz * r, y1 - 8, face, h=5 if r >= 4 else 3, width=wide)
    faces = ["south", "west", "north", "east"]
    n = 0
    for y in range(y1 - 14, y0 + 3, -6):
        if any(abs(y + 1 - c) < 3 for c in cornices):
            continue
        for face in (faces if r >= 5 else [faces[n % 4], faces[(n + 2) % 4]]):
            ox, oz = DIRS[face]
            x, z = cx + ox * r, cz + oz * r
            if is_air(w, x + ox * 2, y, z + oz * 2):
                window(w, x, z, y, face, h=3, width=1)
        n += 1
    eave = y1
    if gallery and r >= 4:
        corbel(w, cx, cz, y1 - 2, r)
        for a in range(6):
            x = int(round(cx + (r + 2) * np.cos(a * np.pi / 3 + 0.5)))
            z = int(round(cz + (r + 2) * np.sin(a * np.pi / 3 + 0.5)))
            if is_air(w, x, y1 - 1, z):
                stone(w, x, y1 - 1, z)
            if is_air(w, x, y1 - 2, z) and is_air(w, x, y1 - 3, z):
                w.set(x, y1 - 2, z, "lantern[hanging=true]")
        for x, z, dx, dz in disk(cx, cz, r + 2):
            if dx * dx + dz * dz > r * r:
                w.set(x, y1, z, "stone_bricks")
        for x, z, dx, dz in ring(cx, cz, r + 2):
            a = int(round(np.degrees(np.arctan2(dz, dx)) / 12))
            w.set(x, y1 + 1, z, "stone_brick_wall")
            if a % 3 == 0 and r >= 6:
                w.set(x, y1 + 2, z, "lantern")
        # The drum above the gallery, a little narrower, with its own windows.
        r2 = r - 1
        high = 9 if r >= 6 else 7
        for y in range(y1, y1 + high):
            for x, z, dx, dz in disk(cx, cz, r2):
                if dx * dx + dz * dz > max(r2 - 2.6, 0) ** 2:
                    stone(w, x, y, z, True)
        for face in DIRS:
            ox, oz = DIRS[face]
            window(w, cx + ox * r2, cz + oz * r2, y1 + 2, face, h=high - 4, width=3 if r >= 7 else 1)
        eave = y1 + high
        r = r2
    h = roof or int(r * 4.2)
    cone(w, cx, cz, eave, r + 2 if r >= 4 else r + 1, h, dormers=dormers)
    if flagged:
        flag(w, cx, eave + h + 3, cz, colour=flagged, length=max(7, r + 4))
    return eave


# ---------------------------------------------------------------- the ramparts

def spiral(t):
    """The way of the rampart: angle and height for t from 0 at the gate to 1 at the summit."""
    th = np.pi / 2 + 0.33 + t * 2 * np.pi * 1.62
    y = 51 + t ** 0.7 * (132 - 51)
    return th, y


def spiral_point(t, out=0.0):
    th, y = spiral(t)
    r = radius(y) * (1 + max(angle_bulge(th, y), 0.0)) + 4.5 + out
    return C + r * np.cos(th), y, C + r * np.sin(th)


SPIRAL_TOWERS = [(0.085, 4, 13), (0.25, 4, 15), (0.43, 4, 17), (0.69, 3, 13), (0.84, 4, 14), (0.975, 5, 22)]


def before_wall(x, y, z, h):
    """Whether a pine of height h here would hide the rampart."""
    th = np.arctan2(z - C, x - C)
    s = np.hypot(x - C, z - C)
    if s < 70 and any(abs((th - a + np.pi) % (2 * np.pi) - np.pi) < 0.13 for a in (2.36, 0.74)):
        return True                  # nor before the great falls
    for turn in range(3):
        t = (th - np.pi / 2 - 0.33 + turn * 2 * np.pi) / (2 * np.pi * 1.62)
        if 0 <= t <= 1:
            wx, wy, wz = spiral_point(t)
            if -3 < s - np.hypot(wx - C, wz - C) < 16 and y + h > wy - 7 and y < wy + 4:
                return True
    return False


def ramparts(w):
    n = 2600
    cells = {}
    way, last = 0.0, None
    for i in range(n + 1):
        t = i / n
        th, y = spiral(t)
        x, _, z = spiral_point(t)
        if last:
            way += float(np.hypot(x - last[0], z - last[1]))
        last = (x, z)
        for s in np.arange(-4.0, 1.81, 0.4):
            key = (int(round(x + s * np.cos(th))), int(round(z + s * np.sin(th))), int(y // 14))
            old = cells.get(key)
            if old is None or abs(s) < abs(old[1]):
                cells[key] = (int(y), s, way, th)
    rocks = {w.id(n) for n in ("deepslate", "cobbled_deepslate", "tuff", "stone", "andesite", "diorite")}
    # A cut into the mountain outside the wall, so that nothing stands before it.
    for (x, z, _), (y, s, way, th) in cells.items():
        if s > 0.9:
            for out in np.arange(0.6, 9, 0.7):
                a, b = int(round(x + out * np.cos(th))), int(round(z + out * np.sin(th)))
                for yy in range(y - 10, y + 9):
                    if int(w.cells[yy, b, a]) in rocks:
                        w.cells[yy, b, a] = 0
    for (x, z, _), (y, s, way, th) in cells.items():
        if s > 0.3:                       # the outer wall, pale, with merlons two wide
            for yy in range(y - 6, y + 2):
                w.set(x, yy, z, "smooth_quartz" if g1(x, yy, z, 81) < 0.3 else "calcite")
            w.set(x, y - 1, z, "calcite")
            w.set(x, y - 7, z, "deepslate_bricks")
            w.set(x, y - 8, z, f"deepslate_brick_stairs[facing={inward(x - C, z - C)},half=top]")
            if way % 5 < 1.2:
                for yy in range(y - 5, y - 2):
                    w.set(x, yy, z, "deepslate_tiles")
            if way % 5 < 2.4:
                for yy in (y + 2, y + 3):
                    w.set(x, yy, z, "calcite")
        else:                             # the walk behind it
            for yy in range(y - 6, y):
                stone(w, x, yy, z)
            w.set(x, y, z, "stone_bricks" if (x + z) % 5 else "cracked_stone_bricks")
            for yy in range(y + 1, y + 6):
                w.set(x, yy, z, "air")
    for (x, z, _), (y, s, way, th) in cells.items():
        if s > 0.9:
            for out in np.arange(0.6, 5, 0.7):
                a, b = int(round(x + out * np.cos(th))), int(round(z + out * np.sin(th)))
                for yy in range(y - 22, y - 8):
                    if int(w.cells[yy, b, a]) in rocks:
                        w.set(a, yy, b, "deepslate" if g1(a, yy, b, 96) < 0.6 else "cobbled_deepslate")
    # Lanterns on the merlons and windows under the walk, at even steps.
    step, win = 0.0, 0.0
    way, last = 0.0, None
    for i in range(n + 1):
        t = i / n
        th, y = spiral(t)
        x, _, z = spiral_point(t, 1.2)
        if last:
            way += float(np.hypot(x - last[0], z - last[1]))
        last = (x, z)
        a, b, y = int(round(x)), int(round(z)), int(y)
        if way >= step:
            step += 5.0
            w.set(a, y + 2, b, "calcite")
            w.set(a, y + 3, b, "calcite")
            w.set(a, y + 4, b, "lantern")
        if way >= win + 11:
            win = way
            xo, _, zo = spiral_point(t, 1.6)
            xi, _, zi = spiral_point(t, 0.6)
            for k in (0, 1):
                w.set(int(round(xo)), y - 3 + k, int(round(zo)), "orange_stained_glass")
                w.set(int(round(xi)), y - 3 + k, int(round(zi)), LAMP)
    for k, (t, r, h) in enumerate(SPIRAL_TOWERS):
        x, y, z = spiral_point(t, 0.6)
        x, y, z = int(round(x)), int(y), int(round(z))
        tower(w, x, z, y - 8, y + h, r, gallery=r >= 5, foot=int(r * 2.2), flagged=None, roof=int(r * 3.8))


def outworks(w):
    """Three great towers that stand out from the needle and give it a broad foot, each with a bridge back to it."""
    for th, rad, top, r, roof in ((3.02, 55, 134, 7, 36), (0.12, 57, 112, 6, 32), (4.3, 52, 152, 6, 34)):
        x, z = int(round(C + rad * np.cos(th))), int(round(C + rad * np.sin(th)))
        tower(w, x, z, G - 6, top, r, roof=roof, dormers=2, flagged="red" if th > 3 and th < 4 else None)
        y = top - 22
        inner = radius(y) - 3
        a = (int(round(C + (rad - r) * np.cos(th))), int(round(C + (rad - r) * np.sin(th))))
        b = (int(round(C + inner * np.cos(th))), int(round(C + inner * np.sin(th))))
        skybridge(w, a, b, y, sag=12)
        # A turret on its shoulder.
        tx, tz = int(round(x + (r + 1) * np.cos(th + 1.7))), int(round(z + (r + 1) * np.sin(th + 1.7)))
        tower(w, tx, tz, top - 16, top + 6, 3, gallery=False, ribs=False, foot=10, roof=20)


def hanging(w):
    """Turrets that cling to the rim of the summit."""
    for th, y, h, r in ((2.75, TOP - 8, 24, 3), (3.55, TOP - 14, 34, 4), (5.0, TOP - 10, 30, 3), (6.1, TOP - 10, 28, 3)):
        x, z = int(round(C + 42 * np.cos(th))), int(round(C + 42 * np.sin(th)))
        tower(w, x, z, y, y + h, r, gallery=False, foot=16, roof=r * 6)


def terraces(w):
    """Houses with gables on the flanks of the needle, between the turns of the rampart."""
    houses = [(4.05, 82), (5.6, 92), (2.9, 116), (4.9, 116)]
    for n, (th, y) in enumerate(houses):
        r = radius(y) * (1 + angle_bulge(th, y)) + 1
        cx, cz = int(round(C + r * np.cos(th))), int(round(C + r * np.sin(th)))
        face = inward(-np.cos(th), -np.sin(th))
        house(w, cx, cz, y, face, 4 + n % 2, 9 + (n % 3) * 2)


def house(w, cx, cz, y, face, half, high):
    """A tall narrow house on corbels whose gable looks to `face`."""
    ox, oz = DIRS[face]
    tx, tz = -oz, ox

    def at(i, back):
        return cx - ox * back + tx * i, cz - oz * back + tz * i
    for back in range(-3, 8):
        for i in range(-half, half + 1):
            x, z = at(i, back)
            for yy in range(y, y + high):
                if abs(i) == half or back in (-3, 7):
                    w.set(x, yy, z, "dark_oak_log" if (abs(i) == half and back in (-3, 2, 7)) else
                          wall_block(x, yy, z, True))
                else:
                    w.set(x, yy, z, "stone_bricks")
            for k in range(1, 8):
                if abs(i) <= half - k // 2 and back <= 7 - k // 2 + 1:
                    stone(w, x, y - k, z)
            w.set(x, y, z, "calcite")
        for k in range(half + 2):
            for s in (-1, 1):
                i = s * (half + 1 - k)
                for j in (0, 1):
                    x, z = at(i, back)
                    w.set(x, y + high - 1 + 2 * k + j, z, "deepslate_tiles" if j == 0 else
                          f"deepslate_tile_stairs[facing={inward(s * tx, s * tz)}]")
                    if back in (-3, 7):
                        for gi in range(-abs(i) + 1, abs(i)):
                            gx, gz = at(gi, back)
                            stone(w, gx, y + high - 1 + 2 * k + j, gz, True)
        x, z = at(0, back)
        for j in range(3):
            w.set(x, y + high + 2 * half + 1 + j, z, "dark_prismarine" if j < 2 else "dark_prismarine_slab")
    for yy in (y + 3, y + high - 4):
        for i in (-2, 0, 2):
            x, z = at(i, -3)
            window(w, x, z, yy, face, h=3 if i == 0 else 2, frame=False)
            w.set(x + ox, yy - 1, z + oz, "dark_oak_slab[type=top]")
    x, z = at(0, -3)
    window(w, x, z, y + high + 2, face, h=3, frame=False)


# ---------------------------------------------------------------- the summit

def plateau(w):
    R = 42
    for x, z, dx, dz in disk(C, C, R):
        d = (dx * dx + dz * dz) ** 0.5
        th = np.arctan2(dz, dx)
        for y in range(TOP - 4, TOP + 1):
            if d > R - 2 or y >= TOP - 1:
                stone(w, x, y, z)
        w.set(x, TOP, z, "polished_andesite" if (int(d) % 7) else "deepslate_tiles")
        if d > R - 1.6:
            w.set(x, TOP - 1, z, "calcite")
            a = int(np.degrees(th) * R / 57.3)
            w.set(x, TOP + 1, z, "stone_bricks")
            if a % 3:
                w.set(x, TOP + 2, z, "stone_brick_wall")
    # Great corbels and piers under the rim, with blind arches between them.
    for k in range(14):
        th = 2 * np.pi * (k + 0.5) / 14
        ux, uz = np.cos(th), np.sin(th)
        for y in range(TOP - 11, TOP - 3):
            reach = R - 1 - max(0, (TOP - 8 - y)) * 0.9
            for s in np.arange(radius(y) - 3, reach, 0.6):
                for off in (-0.45, 0.45):
                    stone(w, int(round(C + s * ux - off * uz)), y, int(round(C + s * uz + off * ux)))
        for side in (-1, 1):
            for j, y in ((1, TOP - 7), (2, TOP - 6), (3, TOP - 5)):
                t2 = th + side * j * 0.027
                stone(w, int(round(C + (R - 1.5) * np.cos(t2))), y, int(round(C + (R - 1.5) * np.sin(t2))))
                stone(w, int(round(C + (R - 1.5) * np.cos(t2))), TOP - 5, int(round(C + (R - 1.5) * np.sin(t2))))
        tm = th + np.pi / 14
        mx, mz = C + (radius(TOP - 9) + 3) * np.cos(tm), C + (radius(TOP - 9) + 3) * np.sin(tm)
        for y in range(TOP - 12, TOP - 6):
            for off in (-1, 0, 1):
                w.set(int(round(mx - off * np.sin(tm))), y, int(round(mz + off * np.cos(tm))), "orange_stained_glass" if off or y % 3 else "stone_brick_wall")
                w.set(int(round(mx - np.cos(tm) - off * np.sin(tm))), y, int(round(mz - np.sin(tm) + off * np.cos(tm))), LAMP)
        w.set(int(round(C + (R - 1) * ux)), TOP + 2, int(round(C + (R - 1) * uz)), "stone_bricks")
        w.set(int(round(C + (R - 1) * ux)), TOP + 3, int(round(C + (R - 1) * uz)), "lantern")


HW = 13                                  # half the width of the hall
Z0, Z1 = 108, 148                        # its north and south ends
EAVE = TOP + 30


def hall(w):
    for z in range(Z0, Z1 + 1):
        for x in range(C - HW, C + HW + 1):
            for y in range(TOP + 1, EAVE):
                if abs(x - C) >= HW - 1 or z >= Z1 - 1 or z <= Z0 + 1:
                    stone(w, x, y, z, True)
                else:
                    w.set(x, y, z, "air")
    # The steep roof, with a ridge crest.
    rise = 27
    for k in range(rise):
        half = (HW + 1) * (1 - k / rise)
        nxt = (HW + 1) * (1 - (k + 1) / rise)
        v = k / rise + (g1(1, k, 3, 9) - 0.5) * 0.25
        full, stair = ROOF[int(np.clip(v * 4, 0, 3))]
        for z in range(Z0, Z1 + 2):
            for dx in range(-int(half + 0.5), int(half + 0.5) + 1):
                if z >= Z1 - 1 and z <= Z1:
                    if abs(dx) <= half - 1.5:
                        stone(w, C + dx, EAVE + k, z, True)
                        continue
                if abs(dx) > nxt + 0.5:
                    w.set(C + dx, EAVE + k, z, f"{stair}[facing={'east' if dx < 0 else 'west'}]")
                elif abs(dx) > half - 2.5:
                    w.set(C + dx, EAVE + k, z, full)
        # The rim of the front gable stands up above the roof.
        for dx in (-int(half + 0.5), int(half + 0.5)):
            for z in (Z1 - 1, Z1):
                w.set(C + dx, EAVE + k, z, "calcite")
                w.set(C + dx, EAVE + k + 1, z, "calcite")
            if k % 4 == 1:
                w.set(C + dx, EAVE + k + 2, Z1, "calcite")
                w.set(C + dx, EAVE + k + 3, Z1, "stone_brick_wall")
    for z in range(Z0, Z1):
        w.set(C, EAVE + rise, z, "deepslate_tiles")
        w.set(C, EAVE + rise + 1, z, "prismarine_wall" if z % 2 else "lightning_rod")
    for k in range(6):
        w.set(C, EAVE + rise + k, Z1, "calcite" if k < 4 else "gold_block")
    for dx in (-1, 1):
        w.set(C + dx, EAVE + rise + 3, Z1, "calcite")
    # Cornice under the eaves.
    for z in range(Z0, Z1 + 1):
        for s, face in ((-1, "east"), (1, "west")):
            w.set(C + s * (HW + 1), EAVE - 1, z, f"stone_brick_stairs[facing={face},half=top]")
            w.set(C + s * (HW + 1), TOP + 12, z, "calcite")
    # Bays of tall windows, and flying buttresses.
    for z in range(Z0 + 5, Z1 - 3, 8):
        for s, face in ((-1, "west"), (1, "east")):
            window(w, C + s * HW, z, TOP + 15, face, h=11, width=3, glass="orange_stained_glass")
            window(w, C + s * HW, z, TOP + 4, face, h=5, width=3)
        for s in (-1, 1):
            zz = z + 4
            px = C + s * (HW + 9)
            for dz in (0, 1):
                for y in range(TOP + 1, TOP + 21):
                    stone(w, px, y, zz + dz, True)
                    stone(w, px - s, y, zz + dz, True)
                    if y < TOP + 9:
                        stone(w, px + s, y, zz + dz, True)
                w.set(px + s, TOP + 9, zz + dz, f"stone_brick_stairs[facing={'west' if s > 0 else 'east'}]")
                # The flying arch.
                for j in range(0, 9):
                    x = px - s * j
                    y = TOP + 19 + int(round(9 * np.sin(j / 9 * np.pi / 2)))
                    w.set(x, y, zz + dz, "calcite")
                    stone(w, x, y - 1, zz + dz)
                    w.set(x, y + 1, zz + dz, f"stone_brick_stairs[facing={'west' if s > 0 else 'east'}]")
                for y in range(TOP + 21, EAVE):
                    stone(w, C + s * (HW + 1), y, zz + dz, True)
            # Pinnacle.
            for y in range(TOP + 21, TOP + 26):
                stone(w, px, y, zz, True)
            for k, b in enumerate(("deepslate_tiles", "deepslate_tiles", "deepslate_tile_wall", "deepslate_tile_wall", "lightning_rod")):
                w.set(px, TOP + 26 + k, zz, b)
            for fx, fz, face in ((1, 0, "west"), (-1, 0, "east"), (0, 1, "north"), (0, -1, "south")):
                w.set(px + fx, TOP + 25, zz + fz, f"deepslate_tile_stairs[facing={face}]")
            w.set(px + s * 2, TOP + 8, zz, "lantern")
    facade(w)
    for z in range(Z0 + 2, Z1 - 2, 4):
        for s in (-1, 1):
            w.set(C + s * (HW + 1), TOP + 13, z, "lantern")


def facade(w):
    """The south front: a porch with a pointed door, and the rose window above it."""
    z = Z1
    cy, R = TOP + 27, 10
    for y in range(cy - R - 3, cy + R + 4):
        for x in range(C - R - 3, C + R + 4):
            dx, dy = x - C, y - cy
            d = (dx * dx + dy * dy) ** 0.5
            if d > R + 2.4:
                continue
            if d > R + 0.4:                                  # the stone ring around it
                w.set(x, y, z + 1, "calcite")
                stone(w, x, y, z, True)
                continue
            a = np.arctan2(dy, dx)
            spoke = abs(((a / (np.pi / 6)) + 0.5) % 1 - 0.5) * (np.pi / 6) * d < 0.55
            w.set(x, y, z + 1, "air")
            stone(w, x, y, z - 2, True)
            back = "shroomlight" if d > 3 else LAMP
            if (spoke and d > 2.5 and d < 7) or abs(d - 7) < 0.5 or abs(d - 2.6) < 0.5:
                w.set(x, y, z, "calcite")
                w.set(x, y, z - 1, back)
            else:
                glass = "yellow" if d < 2.5 else ("red" if int((a + np.pi) / (np.pi / 6)) % 2 else "orange") if d < 7 else ("blue" if int((a + np.pi) / (np.pi / 12)) % 2 else "purple")
                w.set(x, y, z, f"{glass}_stained_glass")
                w.set(x, y, z - 1, back)
    # The door: three arches, one behind the other.
    for depth, half, top in ((3, 8, 13), (2, 6, 11), (1, 5, 10)):
        for x in range(C - half - 1, C + half + 2):
            for y in range(TOP + 1, TOP + top + 2):
                dx = abs(x - C)
                arch = TOP + top - max(0, dx - 1) ** 2 * 0.22
                if dx <= half and y <= arch + 1:
                    if y > arch - 1 or dx > half - 1:
                        w.set(x, y, z + depth, "calcite" if depth % 2 else wall_block(x, y, z, True))
                    else:
                        w.set(x, y, z + depth, "air")
    for x in range(C - 4, C + 5):
        for y in range(TOP + 1, TOP + 10):
            if y <= TOP + 9 - max(0, abs(x - C) - 1) ** 2 * 0.35:
                w.set(x, y, z, "dark_oak_planks" if (x - C) % 3 else "dark_oak_log")
                if (x - C) % 4 and y > TOP + 1:
                    w.set(x, y, z, "orange_stained_glass" if y < TOP + 6 else "yellow_stained_glass")
                    w.set(x, y, z - 1, LAMP)
    for s in (-1, 1):
        w.set(C + s * 6, TOP + 5, z + 4, "lantern")
        w.set(C + s * 6, TOP + 4, z + 4, "stone_brick_wall")
        for y in range(TOP + 1, TOP + 4):
            w.set(C + s * 6, y, z + 4, "stone_bricks")
    for dx in (-3, 0, 3):
        window(w, C + dx, z, EAVE + 11 - abs(dx) // 3 * 3, "south", h=5 if dx == 0 else 4, frame=False)


def summit_towers(w):
    # The two that hold the front of the hall.
    for s in (-1, 1):
        tower(w, C + s * 18, Z1 - 2, TOP - 8, TOP + 30 + (s < 0) * 14, 4, roof=26 + (s < 0) * 4, foot=12, pale=True, gallery=s < 0)
    # The crown, behind: the king of them in the middle.
    tower(w, C - 2, 91, TOP, 217, 10, roof=50, dormers=4, pale=False, flagged="red")
    tower(w, C - 26, 108, TOP, 197, 6, roof=34, dormers=3, flagged="red")
    tower(w, C + 25, 93, TOP, 209, 5, roof=34, dormers=3)
    tower(w, C - 17, 74, TOP, 178, 5, roof=26, dormers=2)
    tower(w, C + 29, 120, TOP, 170, 4, roof=26, flagged="red")
    tower(w, C - 31, 129, TOP - 6, 158, 3, roof=20, foot=10, gallery=False)
    tower(w, C + 14, 72, TOP, 168, 4, roof=22)
    # Turrets that cling to the great ones.
    for x, z, y, h, r in ((C + 8, 98, 196, 20, 3), (C - 12, 84, 202, 22, 3), (C - 32, 104, 176, 13, 2),
                          (C + 31, 90, 188, 16, 2), (C + 5, 83, 221, 12, 2)):
        tower(w, x, z, y, y + h, r, gallery=False, ribs=False, foot=10, pale=True, roof=r * 6 + 2)


def skybridge(w, a, b, y, sag=7):
    """A slender bridge between two towers on a flat arch, with rails and lamps."""
    ax, az = a
    bx, bz = b
    n = int(max(abs(bx - ax), abs(bz - az)))
    L = np.hypot(bx - ax, bz - az)
    px, pz = -(bz - az) / L, (bx - ax) / L
    for i in range(n * 3 + 1):
        t = i / (n * 3)
        for off in (-1.0, 0.0, 1.0):
            x, z = int(round(ax + (bx - ax) * t + px * off)), int(round(az + (bz - az) * t + pz * off))
            if is_air(w, x, y, z):
                stone(w, x, y, z, True)
            low = int(round(sag * (2 * t - 1) ** 4))
            if off == 0.0:
                for k in range(1, 2 + low):
                    if is_air(w, x, y - k, z):
                        stone(w, x, y - k, z)
        for s in (-1.7, 1.7):
            x, z = int(round(ax + (bx - ax) * t + px * s)), int(round(az + (bz - az) * t + pz * s))
            if is_air(w, x, y + 1, z) and is_air(w, x, y, z):
                stone(w, x, y, z, True)
                w.set(x, y + 1, z, "stone_brick_wall")
                if i % 15 == 7:
                    w.set(x, y + 2, z, "lantern")


def bridges(w):
    skybridge(w, (C - 9, 94), (C - 22, 106), 176)
    skybridge(w, (C + 7, 92), (C + 22, 93), 190)
    skybridge(w, (C - 7, 84), (C - 15, 76), 162)
    skybridge(w, (C + 26, 97), (C + 29, 117), 160)


# ---------------------------------------------------------------- the gate and the bridge

GZ = C + 56                              # where the gate stands


def gate(w):
    y0 = G + 5
    # A court behind the gate, climbing to the rampart.
    for x in range(C - 17, C + 18):
        for z in range(C + 40, GZ + 5):
            for y in range(G - 3, G + 9):
                stone(w, x, y, z)
    for x in range(C - 11, C + 12):
        for z in range(GZ - 5, GZ + 4):
            for y in range(y0 + 1, y0 + 28):
                stone(w, x, y, z)
    # The passage, with a pointed arch, lit inside.
    for x in range(C - 5, C + 6):
        for y in range(y0 + 4, y0 + 19):
            if y <= y0 + 18 - max(0, abs(x - C) - 1) ** 2 * 0.45:
                for z in range(GZ - 5, GZ + 4):
                    w.set(x, y, z, "air")
                w.set(x, y, GZ - 6, "orange_stained_glass")
                w.set(x, y, GZ - 7, LAMP)
                if y > y0 + 11 or (x - C) % 3 == 0:
                    w.set(x, y, GZ + 1, "iron_bars")
    for x in range(C - 7, C + 8):
        arch = y0 + 20 - int(max(0, abs(x - C) - 1) ** 2 * 0.3)
        for y in (arch, arch + 1):
            w.set(x, y, GZ + 4, "calcite")
    for s in (-1, 1):
        for y in range(y0 + 4, y0 + 13):
            w.set(C + s * 6, y, GZ + 4, "calcite" if y in (y0 + 4, y0 + 12) else "stone_brick_wall")
        w.set(C + s * 6, y0 + 13, GZ + 4, "lantern")
    for x in (C - 4, C, C + 4):
        window(w, x, GZ + 3, y0 + 22, "south", h=3, frame=False)
    # Gable roof over the gate.
    for k in range(16):
        half = 12 - k * 0.8
        for x in range(C - int(half), C + int(half) + 1):
            for z in range(GZ - 6, GZ + 5):
                if abs(x - C) > half - 2:
                    w.set(x, y0 + 28 + k, z, f"dark_prismarine_stairs[facing={'east' if x < C else 'west'}]")
                elif z in (GZ - 5, GZ + 3):
                    stone(w, x, y0 + 28 + k, z, True)
    for k in range(5):
        w.set(C, y0 + 43 + k, GZ + 4, "stone_brick_wall" if k < 4 else "lightning_rod")
    window(w, C, GZ + 3, y0 + 31, "south", h=4, frame=False)
    for s in (-1, 1):
        tower(w, C + s * 15, GZ + 1, G - 8, G + 40, 7, roof=32, dormers=1, flagged=None)


def bridge(w):
    """Five pointed arches over the moat, from the gate to a barbican on the far shore."""
    z0, z1 = GZ + 4, C + 98
    deck = G + 8
    for z in range(z0, z1 + 1):
        t = (z - z0) % 11
        pier = t < 3
        rise = 0 if pier else int(round(8 * np.sqrt(max(0, 1 - ((t - 6.5) / 4.4) ** 2))))
        for x in range(C - 5, C + 6):
            bottom = WATER - 6 if pier else WATER + rise
            for y in range(bottom, deck + 1):
                stone(w, x, y, z)
            if not pier:
                for y in range(WATER + 1, bottom):
                    if WATER + rise > y:
                        w.set(x, y, z, "air")
            w.set(x, deck, z, "polished_andesite" if abs(x - C) < 3 else "tuff_bricks")
            for y in range(deck + 1, deck + 10):
                w.set(x, y, z, "air")
        for x in (C - 6, C + 6):
            stone(w, x, deck, z)
            w.set(x, deck - 1, z, f"stone_brick_stairs[facing={'east' if x < C else 'west'},half=top]")
            w.set(x, deck + 1, z, "stone_brick_wall")
            if t == 1:
                for y in range(WATER - 5, deck + 3):
                    stone(w, x, y, z)
                for k, b in enumerate(("calcite", "stone_brick_wall", "lantern")):
                    w.set(x, deck + 3 + k, z, b)
                for y in range(WATER - 5, WATER + 3):
                    stone(w, x + (1 if x > C else -1), y, z)
    for s in (-1, 1):
        tower(w, C + s * 9, z1 + 3, G - 4, G + 20, 3, roof=16, gallery=False, ribs=False)
    for x in range(C - 7, C + 8):
        for z in range(z1 + 1, z1 + 6):
            for y in range(deck + 11, deck + 15):
                if abs(x - C) <= 6:
                    stone(w, x, y, z)
            if x % 2 == 0 and abs(x - C) <= 6 and z in (z1 + 1, z1 + 5):
                w.set(x, deck + 15, z, "stone_brick_wall")
    for x in (C - 3, C + 3):
        w.set(x, deck + 10, z1 + 3, "lantern[hanging=true]")
    for k in range(1, 9):
        z = z1 + k
        for x in range(C - 5, C + 6):
            for y in range(G - 3, deck - (k - 1) + 1):
                if k > 0:
                    stone(w, x, y, z)
    # The road.
    for z in range(z1 + 6, 224):
        cx = C + int(round(5 * np.sin((z - z1) * 0.12)))
        for x in range(cx - 4, cx + 5):
            for y in range(G + 4, G - 3, -1):
                if w.cells[y, z, x] != 0 and w.get(x, y, z) in ("grass_block", "moss_block", "podzol", "snow_block"):
                    w.set(x, y, z, ["dirt_path", "gravel", "coarse_dirt"][int(g1(x, y, z) * 3)])
                    break
        if z % 9 == 0 and w.cells[G, z, cx + 5] != 0:
            w.set(cx + 5, G + 1, z, "spruce_fence")
            w.set(cx + 5, G + 2, z, "spruce_fence")
            w.set(cx + 5, G + 3, z, "lantern")


# ---------------------------------------------------------------- snow and trees

def snow(w):
    s = w.cells != 0
    up = np.zeros_like(s)
    up[:-1] = s[1:]
    topm = s & ~up
    rocks = [w.id(n) for n in ("deepslate", "cobbled_deepslate", "tuff", "stone", "andesite", "diorite", "blackstone")]
    isrock = np.isin(w.cells, rocks)
    ys, zs, xs = np.nonzero(topm & isrock)
    n = noise((xs, ys, zs), 9, 41) * 30
    keep = ys > 60 + n
    ys, zs, xs = ys[keep], zs[keep], xs[keep]
    w.cells[ys, zs, xs] = w.id("snow_block")
    for k in (1, 2):
        sel = (ys - k >= 0) & (ys > 78 + noise((xs, ys, zs), 6, 42) * 30)
        a, b, c = ys[sel] - k, zs[sel], xs[sel]
        m = isrock[a, b, c] & (voxel.grain((c, a, b), 43) < (0.7 if k == 1 else 0.35))
        w.cells[a[m], b[m], c[m]] = w.id("snow_block")
    # Gullies full of snow down the faces of the upper cliffs.
    gy, gz, gx = np.nonzero(w.surface() & isrock)
    streak = noise((gx, gy * 0.22, gz), 5, 45) + (gy - 128) / 150 + (noise((gx, gy, gz), 3, 46) - 0.5) * 0.25
    m = (gy > 72) & (streak > 0.53)
    w.cells[gy[m], gz[m], gx[m]] = w.id("snow_block")
    ledges = [w.id(n) for n in ("calcite", "stone_bricks", "polished_andesite", "polished_diorite")]
    ly, lz, lx = np.nonzero(topm & np.isin(w.cells, ledges))
    m = (ly > 96) & (ly + 1 < w.size[1]) & (noise((lx, ly, lz), 6, 47) > 0.5)
    ly, lz, lx = ly[m], lz[m], lx[m]
    m = w.cells[ly + 1, lz, lx] == 0
    w.cells[ly[m] + 1, lz[m], lx[m]] = w.id("snow[layers=2]")
    # Caps: a second block of snow along the edges of the high ledges.
    cy, cz, cx = np.nonzero((w.cells == w.id("snow_block")))
    m = (cy > 76) & (cy < TOP - 2) & (noise((cx, cy, cz), 7, 48) > 0.47)
    cy, cz, cx = cy[m], cz[m], cx[m]
    m = (w.cells[cy + 1, cz, cx] == 0) & (w.cells[cy + 2, cz, cx] == 0) & (voxel.grain((cx, cy, cz), 49) < 0.6)
    w.cells[cy[m] + 1, cz[m], cx[m]] = w.id("snow_block")
    # A dusting on top of the crags.
    free = (ys + 1 < w.size[1]) & (voxel.grain((xs, ys, zs), 44) < 0.4)
    a, b, c = ys[free] + 1, zs[free], xs[free]
    m = w.cells[a, b, c] == 0
    w.cells[a[m], b[m], c[m]] = w.id("snow[layers=2]")


def pine(w, x, y, z, h, snowy):
    for k in range(h):
        w.set(x, y + k, z, "spruce_log")
    leaf = "spruce_leaves[persistent=true]"
    start = max(1, h // 4)
    for k in range(start, h + 2):
        t = (k - start) / (h + 1 - start)
        r = (1 - t) * (h * 0.27 + 0.6) + (0.7 if (h - k) % 2 == 0 else -0.2)
        r = max(r, 0.4)
        for a, b, dx, dz in disk(x, z, r):
            if is_air(w, a, y + k, b):
                w.set(a, y + k, b, leaf)
                if snowy and (k > h * 0.55) and (dx or dz) and is_air(w, a, y + k + 1, b) and g1(a, y + k, b, 51) < 0.3:
                    w.set(a, y + k + 1, b, "snow[layers=2]")
    w.set(x, y + h + 2, z, leaf)


def ledge_pines(w):
    """Small pines that hold on to the ledges of the needle."""
    rocks = {w.id(n) for n in ("snow_block", "deepslate", "cobbled_deepslate", "tuff", "stone", "andesite", "diorite")}
    rng = np.random.default_rng(17)
    planted = []
    for _ in range(30000):
        th = rng.random() * 2 * np.pi
        y = int(rng.integers(G + 4, 112))
        s = radius(y) * (1 + angle_bulge(th, y)) + rng.uniform(-3, 9)
        x, z = int(round(C + s * np.cos(th))), int(round(C + s * np.sin(th)))
        if int(w.cells[y, z, x]) not in rocks or w.cells[y + 1:y + 9, z, x].any():
            continue
        h = int(rng.integers(4, 9))
        if w.cells[y + 3:y + h + 3, z - 1:z + 2, x - 1:x + 2].any() or before_wall(x, y, z, h):
            continue
        if any((x - a) ** 2 + (z - b) ** 2 < 14 and abs(y - c) < 6 for a, b, c in planted):
            continue
        planted.append((x, z, y))
        pine(w, x, y + 1, z, h, True)
        if len(planted) >= 110:
            break


def pines(w):
    rng = np.random.default_rng(7)
    ground = {w.id(n) for n in ("grass_block", "moss_block", "podzol", "snow_block", "deepslate", "cobbled_deepslate",
                                 "tuff", "stone", "andesite", "snow[layers=2]")}
    planted = []
    for _ in range(9000):
        if rng.random() < 0.7:
            x, z = int(rng.integers(8, 216)), int(rng.integers(8, 216))
        else:
            a, r = rng.random() * 2 * np.pi, rng.uniform(36, 66)
            x, z = int(C + r * np.cos(a)), int(C + r * np.sin(a))
        d = np.hypot(x - C, z - C)
        col = np.nonzero(w.cells[:150, z, x])[0]
        if not len(col):
            continue
        y = int(col[-1])
        if y < G - 3 or y > 100 or int(w.cells[y, z, x]) not in ground:
            continue
        if (abs(x - C) < 14 and z > C + 40) or (z > C + 44 and abs(x - C) < 46):
            continue
        if d > 56 and noise((np.array(x), np.array(0), np.array(z)), 20, 52) < 0.42:
            continue
        h = int(rng.integers(5, 12) if d > 80 else rng.integers(4, 9))
        if w.cells[y + 3:y + h + 3, z - 1:z + 2, x - 1:x + 2].any() or before_wall(x, y, z, h):
            continue
        if any((x - a) ** 2 + (z - b) ** 2 < 18 and abs(y - c) < 6 for a, b, c in planted):
            continue
        planted.append((x, z, y))
        pine(w, x, y + 1, z, h, y > 56 or d > 84)
        if len(planted) > 300:
            break


# ---------------------------------------------------------------- lamps and water

def rock_windows(w):
    """Little lit windows cut into the cliffs: there are halls inside the needle."""
    rocks = [w.id(n) for n in ("deepslate", "cobbled_deepslate", "tuff", "stone", "andesite", "diorite")]
    made = 0
    for i in range(2400):
        th = g1(i, 1, 0, 71) * 2 * np.pi
        y = int(56 + g1(i, 2, 0, 72) * 66)
        face = inward(-np.cos(th), -np.sin(th))
        ox, oz = DIRS[face]
        for s in np.arange(radius(y) * (1 + angle_bulge(th, y)) + 8, 12, -0.5):
            x, z = int(round(C + s * np.cos(th))), int(round(C + s * np.sin(th)))
            if w.cells[y, z, x] != 0:
                break
        if all(w.cells[y + k, z, x] in rocks and w.cells[y + k, z + oz, x + ox] == 0 for k in (0, 1)):
            window(w, x, z, y, face, h=2, frame=False)
            w.set(x + ox, y - 1, z + oz, "stone_brick_slab[type=top]")
            made += 1
            if made >= 70:
                break


def lamp_post(w, x, y, z):
    w.set(x, y + 1, z, "cobblestone_wall")
    w.set(x, y + 2, z, "lantern")


def night_lights(w):
    """Lamps sunk where one does not see them and light goes up the walls, and lanterns along water and bridge."""
    lit = {w.id(n) for n in ("grass_block", "moss_block", "podzol", "coarse_dirt", "stone", "andesite", "tuff", "diorite",
                             "deepslate", "cobbled_deepslate", "snow_block", "stone_bricks", "polished_andesite",
                             "polished_diorite", "calcite")}
    for cx, cz, y0, r in FEET:
        for a in range(8):
            th = a * np.pi / 4 + 0.2
            x, z = int(round(cx + (r + 2.3) * np.cos(th))), int(round(cz + (r + 2.3) * np.sin(th)))
            for y in range(min(y0 + 20, 283), max(y0 - 14, 1), -1):
                if int(w.cells[y, z, x]) in lit and w.cells[y + 1, z, x] == 0:
                    w.set(x, y, z, LAMP)
                    break
    # Under the snow of the ledges: a lamp with a thin cover.
    rocks = [w.id(n) for n in ("snow_block", "deepslate", "cobbled_deepslate", "tuff", "stone", "andesite", "diorite")]
    part = w.cells[G + 8:TOP, C - 68:C + 69, C - 68:C + 69]
    above = w.cells[G + 9:TOP + 1, C - 68:C + 69, C - 68:C + 69]
    ys, zs, xs = np.nonzero(np.isin(part, rocks) & ((above == 0) | (above == w.id("snow[layers=2]"))))
    ys, zs, xs = ys + G + 8, zs + C - 68, xs + C - 68
    m = voxel.grain((xs, ys, zs), 95) < 0.013
    w.cells[ys[m], zs[m], xs[m]] = w.id(LAMP)
    w.cells[ys[m] + 1, zs[m], xs[m]] = w.id("snow[layers=1]")
    # Lanterns on both banks of the moat and along the shore.
    water_ = w.id("water")
    ground = {w.id(n) for n in ("grass_block", "moss_block", "podzol", "coarse_dirt", "snow_block", "stone", "andesite", "gravel", "mossy_cobblestone", "dirt")}
    for k in range(150):
        th = 2 * np.pi * (k + 0.5) / 150
        wet, edge = False, None
        for s in np.arange(56, 125, 0.7):
            x, z = int(round(C + s * np.cos(th))), int(round(C + s * np.sin(th)))
            if not (2 <= x < 222 and 2 <= z < 222):
                break
            now = int(w.cells[WATER, z, x]) == water_
            if now != wet:
                a, b = (int(round(C + (s + d) * np.cos(th))) for d in (0,)), None
                back = s + 1.5 if wet else s - 2.2
                a, b = int(round(C + back * np.cos(th))), int(round(C + back * np.sin(th)))
                col = np.nonzero(w.cells[:G + 8, b, a])[0]
                if k % 3 == 0 and len(col) and int(w.cells[col[-1], b, a]) in ground:
                    lamp_post(w, a, int(col[-1]), b)
            wet = now
            col = np.nonzero(w.cells[:G + 8, z, x])[0]
            if len(col) and int(col[-1]) >= G - 3 and int(w.cells[col[-1], z, x]) in ground:
                edge = (x, int(col[-1]), z)
        if edge and k % 2 == 1:
            lamp_post(w, *edge)
    # The bridge.
    for z in range(GZ + 6, C + 98, 4):
        for x in (C - 6, C + 6):
            if w.get(x, G + 9, z) == "stone_brick_wall":
                w.set(x, G + 10, z, "lantern")


def lamps(w):
    """Small lights where they give depth: under the plateau, on the piers of the bridge and by the moat."""
    for k in range(56):
        th = 2 * np.pi * k / 56
        x, z = int(round(C + 41 * np.cos(th))), int(round(C + 41 * np.sin(th)))
        if k % 2 and is_air(w, x, TOP - 6, z) and not is_air(w, x, TOP - 4, z):
            w.set(x, TOP - 5, z, "iron_chain")
            w.set(x, TOP - 6, z, "lantern[hanging=true]")
    # Floodlights sunk into the bank, that light the foot of the needle and the towers.
    for k in range(72):
        th = 2 * np.pi * (k + 0.5) / 72
        x, z = int(round(C + (62 - k % 2 * 3) * np.cos(th))), int(round(C + (62 - k % 2 * 3) * np.sin(th)))
        col = np.nonzero(w.cells[:G + 10, z, x])[0]
        if len(col) and w.get(x, int(col[-1]), z) in ("grass_block", "moss_block", "podzol", "stone", "andesite", "tuff", "snow_block"):
            w.set(x, int(col[-1]), z, LAMP)
    # Lamps in the trees by the road and along the inner bank.
    for k in range(40):
        th = 2 * np.pi * (k + 0.3) / 40
        x, z = int(round(C + 61 * np.cos(th))), int(round(C + 61 * np.sin(th)))
        col = np.nonzero(w.cells[:G + 12, z, x])[0]
        if len(col):
            y = int(col[-1])
            if G - 2 <= y <= G + 6 and w.get(x, y, z) in ("grass_block", "moss_block", "podzol", "stone", "andesite", "tuff"):
                w.set(x, y + 1, z, "cobblestone_wall")
                w.set(x, y + 2, z, "lantern")


def cascade(w, th, y0, seed):
    """A stream that leaves the rock and comes down in steps: each with its own width and ragged lip, over basins that
    jut out and spill again. Lamps stand in the rock behind it and under the pools."""
    ux, uz = np.cos(th), np.sin(th)
    tx, tz = -uz, ux
    rng = np.random.default_rng(seed)

    def at(s, off):
        return int(round(C + s * ux + off * tx)), int(round(C + s * uz + off * tz))

    def solid(x, y, z):
        v = w.cells[y, z, x]
        return v != 0 and not w.names[v].startswith(("water", "white_stained"))
    reach = radius(y0) * (1 + angle_bulge(th, y0)) - 3
    for s in np.arange(reach, reach + 14, 0.5):
        x, z = at(s, 0)
        if solid(x, y0 - 1, z):
            reach = s
    reach += 0.5
    y, mid, half = y0, 0.0, 3.0
    # The mouth: a low dark arch with a lamp deep in it.
    for off in np.arange(-half - 1.5, half + 2, 0.5):
        for k in range(-1, 5):
            for s in np.arange(reach - 3, reach + 0.1, 0.5):
                x, z = at(s, off)
                if abs(off) <= half and 0 <= k <= 3 - max(0, abs(off) - 1):
                    w.set(x, y0 + k, z, "water" if k == 0 else LAMP if s < reach - 2.4 and k == 2 else "air")
                elif s > reach - 1.2:
                    w.set(x, y0 + k, z, "cobbled_deepslate" if g1(x, y0 + k, z, 82) < 0.5 else "tuff")
    step = 0
    while y > WATER:
        floor = max(WATER, y - int(rng.integers(11, 18)))
        if floor - WATER < 8:
            floor = WATER
        offs = np.arange(mid - half, mid + half + 0.1, 0.5)
        for off in offs:
            col = int(round(off))
            lip = int(g1(col, step, seed, 83) * 5) if g1(col, step, seed, 84) < 0.45 else 0
            out = reach
            for yy in range(y, floor, -1):
                for s in np.arange(out, min(out + 14, 72), 0.5):
                    x, z = at(s, off)
                    if solid(x, yy - 1, z) and yy - 1 > floor:
                        out = s + 0.8
                x, z = at(out, off)
                if yy > y - lip:
                    continue
                white = g1(col, yy // 5, step + seed, 85) < 0.42 or yy <= floor + 2 and g1(col, yy, seed, 86) < 0.6
                w.set(x, yy, z, "white_stained_glass" if white else "water[level=8]")
                if g1(col, yy // 3, seed, 87) < 0.4:
                    a, b = at(out + 1, off)
                    if w.cells[yy, b, a] == 0:
                        w.set(a, yy, b, "water[level=8]")
                if (yy + col * 2) % 6 == 0:
                    a, b = at(out - 1.3, off)
                    if solid(a, yy, b):
                        w.set(a, yy, b, LAMP)
            x, z = at(out, off)
            w.set(x, floor + 1, z, "white_stained_glass" if g1(col, step, seed, 88) < 0.6 else "water[level=8]")
        # How far out it lands.
        land_ = reach
        for off in offs:
            for s in np.arange(reach, 72, 0.5):
                x, z = at(s, off)
                if w.get(x, floor + 1, z).startswith(("water", "white")):
                    land_ = max(land_, s)
        if floor == WATER:
            for off in np.arange(mid - half - 1, mid + half + 1.5, 0.5):
                x, z = at(land_, off)
                if g1(x, step, z, 89) < 0.5:
                    w.set(x, WATER + 1, z, "white_stained_glass")
            break
        # A basin on a spur of rock, open to the front where it spills on.
        wide = half + 1.5
        front = min(land_ + 3.5, 68)
        for off in np.arange(mid - wide - 1, mid + wide + 1.5, 0.5):
            edge = front - ((off - mid) / (wide + 1)) ** 2 * 3 - g1(int(round(off)), step, seed, 90) * 1.2
            for s in np.arange(reach - 4, edge + 0.1, 0.5):
                x, z = at(s, off)
                thick = 2 + int(max(0, edge - s) * 0.8 + g1(x, 0, z, 91) * 2)
                for k in range(0, min(thick, 9)):
                    if not solid(x, floor - k, z):
                        w.set(x, floor - k, z, "tuff" if k == 0 else "cobbled_deepslate" if k < 4 else "deepslate")
                if abs(off - mid) < wide - 0.6 and s < edge - 0.7:
                    w.set(x, floor, z, "water")
                    if g1(x, 1, z, 92) < 0.18:
                        w.set(x, floor - 1, z, "sea_lantern")
                elif s >= edge - 0.7 and abs(off - mid) > half - 0.5:
                    w.set(x, floor + 1, z, "stone" if g1(x, 2, z, 93) < 0.5 else "mossy_cobblestone")
                elif s >= edge - 0.7:
                    w.set(x, floor, z, "water")
        step += 1
        y, reach = floor, front + 0.3
        mid += float(rng.uniform(-2.2, 2.2))
        half = float(rng.uniform(2.5, 4.0))


def water(w):
    # Lamps on the bed of the moat.
    for k in range(64):
        th = 2 * np.pi * k / 64
        for d in (68 + (k % 3) * 3, 80 + (k % 2) * 4):
            x, z = int(round(C + d * np.cos(th))), int(round(C + d * np.sin(th)))
            col = np.nonzero(w.cells[WATER - 7:WATER, z, x] == 0)[0]
            if w.get(x, WATER, z) == "water" and len(col) == 0:
                for y in range(WATER - 1, WATER - 7, -1):
                    if w.get(x, y, z) != "water":
                        w.set(x, y, z, "sea_lantern")
                        break
    cascade(w, 2.36, 100, 5)
    cascade(w, 0.74, 90, 11)
    cascade(w, 3.6, 82, 3)
    cascade(w, 4.6, 104, 4)
    cascade(w, 5.75, 74, 9)
    cascade(w, 0.36, 74, 21)
    # The moat spills over the edge of the land.
    over = []
    for th in (0.55, 2.68, 4.0, 5.55):
        ux, uz = np.cos(th), np.sin(th)
        for off in range(-4, 5):
            last = None
            for s in np.arange(74, 125, 0.5):
                x, z = int(round(C + s * ux - off * uz)), int(round(C + s * uz + off * ux))
                if not (1 <= x < 223 and 1 <= z < 223) or not w.cells[:G + 1, z, x].any():
                    break
                w.cells[WATER + 1:G + 10, z, x] = 0
                w.set(x, WATER - 1, z, "stone")
                w.set(x, WATER, z, "water")
                last = s
            if last is not None and g1(off, int(th * 10), 0, 94) < 0.72:
                x, z = int(round(C + (last + 1) * ux - off * uz)), int(round(C + (last + 1) * uz + off * ux))
                if 0 <= x < 224 and 0 <= z < 224:
                    over.append((x, WATER, z))
    w.flow(over)


def build():
    FEET.clear()
    w = voxel.World(224, 288, 224)
    land(w)
    w.stage("a land in the sky")
    rock(w)
    w.stage("the needle")
    ramparts(w)
    outworks(w)
    terraces(w)
    w.stage("the spiral rampart")
    gate(w)
    bridge(w)
    w.stage("gate and bridge")
    plateau(w)
    hall(w)
    w.stage("the great hall")
    summit_towers(w)
    bridges(w)
    hanging(w)
    w.stage("the crown of spires")
    snow(w)
    pines(w)
    ledge_pines(w)
    w.stage("snow and pines")
    rock_windows(w)
    lamps(w)
    water(w)
    night_lights(w)
    w.stage("waterfalls and lamps")
    return w


SHOTS = {
    "hero": ["--from", "-40,116,492", "--to", "112,139,112", "--fov", "39", "--time", "dusk"],
    "close": ["--from", "190,240,262", "--to", "108,194,108", "--fov", "47", "--time", "dusk"],
    "night": ["--from", "-40,116,492", "--to", "112,139,112", "--fov", "39", "--time", "night"],
    "gate": ["--from", "58,60,262", "--to", "114,80,160", "--fov", "54", "--time", "dusk"],
    "falls": ["--from", "10,120,270", "--to", "105,92,120", "--fov", "45", "--time", "dusk"],
}

if __name__ == "__main__":
    build().save(sys.argv[1])
