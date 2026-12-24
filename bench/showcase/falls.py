"""Ten floating islands with a hundred waterfalls: a lost palace of green copper, a volcano and a glowing lagoon."""
import sys

import numpy as np

import voxel
from voxel import AIR, noise, grain

X, Y, Z = 224, 240, 224

# name: centre x, ground y, centre z, radius, depth
ISLES = {
    "palace": (100, 148, 92, 45, 52),
    "crown": (44, 186, 78, 23, 36),
    "spring": (128, 210, 40, 13, 24),
    "volcano": (178, 164, 56, 26, 38),
    "terraces": (170, 108, 128, 30, 34),
    "elder": (40, 112, 152, 28, 38),
    "lagoon": (110, 56, 136, 50, 40),
    "ember": (196, 82, 84, 15, 26),
    "hermit": (34, 70, 84, 15, 28),
    "pebble": (150, 84, 196, 12, 22),
}

ROCK = ["deepslate", "cobbled_deepslate", "tuff", "tuff", "andesite", "stone", "stone", "diorite"]


class Scene:
    def __init__(self):
        self.w = voxel.World(X, Y, Z)
        self.rng = np.random.default_rng(7)
        self.water = []
        self.lava = []
        self.masks = {}
        self.keep_lava = np.zeros((Z, X), bool)
        self.falls = []  # island, angle, width, its springs
        self.ledges = []
        self.decks = {}  # the highest block of a bridge in each column
        self.thin = set()  # lips of the falls that are meant to be a thread
        self.keep = np.zeros((Z, X), bool)  # where no tree may stand

    def spike(self, pts):
        """The box around a tube of (x, y, z, radius) points, its grids, and the distance to it."""
        q = np.asarray(pts, float)
        r = q[:, 3].max() + 1
        where, p = self.w.near(q[:, :3].min(0) - r, q[:, :3].max(0) + r)
        d = np.full(p[0].shape, 1e9)
        for a, b in zip(q, q[1:]):
            d = np.minimum(d, voxel.rod(p, a[:3], b[:3], a[3], b[3]))
        return where, p, d

    # ---- rock ----

    def island(self, name, seed):
        w = self.w
        cx, T, cz, R, D = ISLES[name]
        where, p = w.near((cx - R * 1.4, T - D * 1.5, cz - R * 1.4), (cx + R * 1.4, T, cz + R * 1.4))
        x, y, z = p
        dx, dz = x - cx, z - cz
        ang = np.arctan2(dz, dx)
        rim = noise((np.cos(ang) * R, np.zeros_like(ang), np.sin(ang) * R), max(7, R * 0.42), seed)
        rn = np.sqrt(dx ** 2 + dz ** 2) / (R * (0.82 + 0.36 * rim))
        col = noise((x, np.zeros_like(x), z), 7, seed + 1)
        spike = noise((x, np.zeros_like(x), z), 3.2, seed + 2)
        deep = D * (0.45 + 1.0 * col + 0.35 * np.maximum(spike - 0.55, 0) * 2)
        f = (T - y) / deep
        allowed = np.where(f < 3.5 / D, 1.0, 0.93 * np.clip(1 - f, 0, 1) ** 0.8)
        ragged = np.minimum(1, f * 5)
        n = (noise(p, 10, seed + 3) - 0.5) * 0.55 + (noise(p, 4, seed + 4) - 0.5) * 0.22
        inside = (rn + n * ragged < allowed) & (f < 1) & (y <= T)
        warp = noise(p, 14, seed + 5) * 7
        band = (y + warp).astype(int)
        value = 0.93 - f * 1.0 + np.sin(band * 1.25) * 0.11 + (noise(p, 6, seed + 6) - 0.5) * 0.25
        w.ramp(where, inside, value, ROCK, rough=0.05, seed=seed)
        w.put(where, inside & (band % 13 == 4) & (f < 0.7), [(3, "dripstone_block"), (1, "terracotta")], seed=seed + 7)
        w.put(where, inside & (band % 13 == 10) & (f < 0.5), [(3, "calcite"), (2, "diorite")], seed=seed + 8)
        full = np.zeros((Y, Z, X), bool)
        full[where] = inside
        self.masks[name] = full
        # Stalactites.
        for _ in range(int(R * 0.6)):
            a, r = self.rng.uniform(0, 6.28), R * np.sqrt(self.rng.uniform(0, 0.45))
            sx, sz = int(cx + r * np.cos(a)), int(cz + r * np.sin(a))
            ys = np.flatnonzero(full[:, sz, sx])
            if not len(ys):
                continue
            low = ys[0]
            ln = self.rng.uniform(5, 8 + D * 0.3) * (1 - r / R * 0.6)
            rad = self.rng.uniform(1.3, 1.6 + R * 0.06)
            wh, q, d = self.spike([(sx, low + 4, sz, rad), (sx, low - ln * 0.4, sz, rad * 0.6), (sx, low - ln, sz, 0.3)])
            m = d <= 0
            w.ramp(wh, m & (w.cells[wh] == AIR), np.clip((q[1] - (low - ln)) / (ln + 4), 0, 1) * 0.5, ROCK, seed=seed)
            full[wh] |= m

    def soil(self, name, seed):
        w = self.w
        cx, T, cz, R, D = ISLES[name]
        where, p = w.near((cx - R * 1.4, T - 3, cz - R * 1.4), (cx + R * 1.4, T, cz + R * 1.4))
        m = self.masks[name][where]
        x, y, z = p
        ragged = noise(p, 3, seed) > 0.45
        w.put(where, m & (y >= T - 2) & ((y > T - 2) | ragged), [(3, "dirt"), (1, "coarse_dirt"), (1, "rooted_dirt")], seed=seed)
        green = noise(p, 9, seed + 1)
        top = m & (y == T)
        w.ramp(where, top, green, ["grass_block", "grass_block", "moss_block", "grass_block"], rough=0.04, seed=seed)
        if T < 200:
            # Turf that hangs over the edge.
            w.put(where, m & (y == T - 1) & (noise(p, 4, seed + 2) > 0.52), "moss_block")

    # ---- water courses ----

    def ground(self, x, y, z):
        return 0 <= x < X and 0 <= z < Z and self.w.cells[y, z, x] != AIR

    def river(self, T, pts, width, kind="water", bed=None, deep=1):
        """A channel one block deep along the points, whose water stands at T."""
        w = self.w
        q = voxel.curve([(a, b) for a, b in pts], 30) if len(pts) > 2 else np.array(pts, float)
        half = width / 2
        xs, zs = q[:, 0], q[:, 1]
        x0, x1 = int(xs.min() - half - 2), int(xs.max() + half + 3)
        z0, z1 = int(zs.min() - half - 2), int(zs.max() + half + 3)
        gx, gz = np.meshgrid(np.arange(max(0, x0), min(X, x1)), np.arange(max(0, z0), min(Z, z1)))
        d = np.full(gx.shape, 1e9)
        for a, b in zip(q, q[1:]):
            v = b - a
            t = np.clip(((gx - a[0]) * v[0] + (gz - a[1]) * v[1]) / max(v @ v, 1e-9), 0, 1)
            d = np.minimum(d, np.hypot(gx - a[0] - t * v[0], gz - a[1] - t * v[1]))
        spr = self.water if kind == "water" else self.lava
        for x, z in zip(gx[d <= half], gz[d <= half]):
            x, z = int(x), int(z)
            if not self.ground(x, T - 1, z):
                continue
            w.cells[T + 1:T + 4, z, x] = AIR
            w.cells[T, z, x] = AIR
            if bed:
                w.set(x, T - 1, z, bed[int(grain((x, T, z), 3) * len(bed))])
            elif kind == "water":
                w.set(x, T - 1, z, ["prismarine", "prismarine_bricks", "mossy_cobblestone", "tuff"][int(grain((x, T, z), 3) * 4)])
                if grain((x, T, z), 9) < 0.04:
                    w.set(x, T - 1, z, "sea_lantern")
            else:
                w.set(x, T - 1, z, "magma_block")
            spr.append((x, T, z))
            self.keep[z, x] = True
        for x, z in zip(gx[(d > half) & (d <= half + 1.3)], gz[(d > half) & (d <= half + 1.3)]):
            x, z = int(x), int(z)
            self.keep[z, x] = True
            if (x, T, z) not in spr and self.ground(x, T, z):
                if kind == "water":
                    if grain((x, T, z), 4) < 0.6:
                        w.set(x, T, z, ["mossy_stone_bricks", "stone_bricks", "mossy_cobblestone", "andesite"][int(grain((x, T, z), 5) * 4)])
                else:
                    w.set(x, T, z, "blackstone" if grain((x, T, z), 5) < 0.5 else "basalt")

    def out(self, name, deg, width, start=None, bend=8):
        """A river from near the middle of an island over its edge, towards the angle (0 east, 90 south)."""
        cx, T, cz, R, D = ISLES[name]
        a = np.radians(deg)
        c, s = np.cos(a), np.sin(a)
        r0 = R * 0.35 if start is None else start
        p0 = (cx + c * r0, cz + s * r0)
        p1 = (cx + c * (r0 + R * 1.3) / 2 - s * bend * 0.6, cz + s * (r0 + R * 1.3) / 2 + c * bend * 0.6)
        p2 = (cx + c * R * 0.95, cz + s * R * 0.95)
        p3 = (cx + c * R * 1.4, cz + s * R * 1.4)
        first = len(self.water)
        self.river(T, [p0, p1, p2, p3], width)
        self.falls.append((name, deg, width, self.water[first:]))

    def shape_lips(self):
        """Uneven lips for the broad falls, and a rock that splits the broadest."""
        w = self.w
        for name, deg, width, springs in self.falls:
            T = ISLES[name][1]
            lips = self.lips(springs)
            if not lips:
                continue
            if width < 2:
                self.thin.update(lips)
                continue
            for (a, y, b), (x, z) in lips.items():
                if noise((np.array(a), np.array(0), np.array(b)), 2.5, 91) > 0.56:
                    w.set(a, y - 1, b, "mossy_cobblestone")
                    w.set(a, y - 2, b, "andesite")
                    w.cells[y, b, a] = AIR
                    self.water.append((a, y, b))
                    springs.append((a, y, b))
            lips = self.lips(springs)
            if width >= 6 and lips:
                mid = np.mean([(a, b) for a, _, b in lips], axis=0)
                a, y, b = min(lips, key=lambda k: (k[0] - mid[0]) ** 2 + (k[2] - mid[1]) ** 2)
                x, z = lips[a, y, b]
                for u, v, h in ((a, b, 2), (x, z, 2), (2 * x - a, 2 * z - b, 1)):
                    if (u, T, v) in self.water:
                        self.water.remove((u, T, v))
                    for k in range(-1, h):
                        w.set(u, T + k, v, "mossy_cobblestone" if k < 1 else "andesite")

    def surface_below(self, x, z, y):
        """The highest block under y around x, z, or 0."""
        x, z = int(np.clip(x, 2, X - 3)), int(np.clip(z, 2, Z - 3))
        ys = np.flatnonzero((self.w.cells[:max(0, y - 2), z - 2:z + 3, x - 2:x + 3] != AIR).any((1, 2)))
        return int(ys[-1]) if len(ys) else 0

    def ledge(self, lx, ly, lz, deg, half, basin, kind="water", root=None, seed=0):
        """A rock under a fall: a rough spur that the water runs across, or a basin that pours on through a notch."""
        w = self.w
        a = np.radians(deg)
        c, s = np.cos(a), np.sin(a)
        ru, rv = 5.5, half + 3
        r = max(ru, rv) + 2
        where, p = w.near((lx - r - 2, ly - 24, lz - r - 2), (lx + r + 2, ly, lz + r + 2))
        x, y, z = p
        u = (x - lx) * c + (z - lz) * s
        v = -(x - lx) * s + (z - lz) * c
        e = np.sqrt((u / ru) ** 2 + (v / rv) ** 2) + (noise((x, np.zeros_like(x), z), 3, seed) - 0.5) * 0.55
        depth = (1.15 - np.clip(e, 0, 1.15)) ** 1.3 * 15 * (0.35 + 1.3 * noise((x, np.zeros_like(x), z), 2.5, seed + 1)) + 1
        rock = (e + (noise(p, 3, seed + 4) - 0.5) * 0.4 * np.minimum(1, (ly - y) / 3) <= 1) & (ly - y <= depth)
        pal = ["blackstone", "basalt[axis=y]", "deepslate", "tuff"] if kind == "lava" else ROCK
        fresh = rock & (w.cells[where] == AIR)
        self.ledges.append((where, fresh, ly))
        w.ramp(where, rock, 0.85 - (ly - y) / 10 + (noise(p, 4, seed + 2) - 0.5) * 0.3, pal, rough=0.08, seed=seed)
        top = rock & (y == ly)
        if kind == "water":
            w.put(where, top, [(3, "moss_block"), (2, "mossy_cobblestone"), (2, "mossy_stone_bricks"), (1, "andesite")], seed=seed)
        if basin:
            spr = self.water if kind == "water" else self.lava
            notch = (u > 0) & (np.abs(v) <= max(1.2, half - 0.5)) & (e <= 1.25) & (y == ly)
            pool = (top & (e <= 0.72)) | notch
            for yy, zz, xx in zip(*np.nonzero(pool)):
                px, pz = int(xx + where[2].start), int(zz + where[1].start)
                w.set(px, ly - 1, pz, "magma_block" if kind == "lava" else
                      "sea_lantern" if grain((px, ly, pz), seed + 3) < 0.35 else "prismarine")
                w.cells[ly, pz, px] = AIR
                spr.append((px, ly, pz))
        if root is not None:
            rx, rz = root
            pts = voxel.curve([(rx, ly - 9, rz, 3.2), ((rx + lx) / 2, ly - 8, (rz + lz) / 2, 2.0),
                               (lx - c * 2, ly - 4, lz - s * 2, 2.2)], 10)
            w.tube(pts, [(2, "tuff"), (2, "cobbled_deepslate"), (1, "andesite")], seed=seed, only="air")
        # What hangs under it.
        rng = np.random.default_rng(seed)
        for _ in range(7):
            px, pz = int(lx + rng.uniform(-3, 3)), int(lz + rng.uniform(-3, 3))
            ys = np.flatnonzero(w.cells[ly - 22:ly, pz, px] != AIR)
            if len(ys):
                low = ly - 22 + int(ys[0])
                for k in range(1, int(rng.integers(3, 9))):
                    if kind == "water" and w.cells[low - k, pz, px] == AIR:
                        w.set(px, low - k, pz, f"cave_vines_plant[berries={'true' if rng.random() < 0.4 else 'false'}]")

    def cascades(self, falls, kind="water"):
        """Ledges under each long drop, so that it steps, spreads and falls again."""
        for i, (name, deg, width, springs) in enumerate(falls):
            cx, T, cz, R, D = ISLES[name]
            lips = self.lips(springs)
            if not lips:
                continue
            lx, lz = np.mean([(a, b) for a, _, b in lips], axis=0)
            top = min(k[1] for k in lips)
            a = np.radians(deg)
            c, s = np.cos(a), np.sin(a)
            thin = width < 2
            if name in ("lagoon", "hermit", "pebble"):
                continue
            y = top
            step = 0
            while step < (1 if thin or y - self.surface_below(lx, lz, y - 8) < 100 else 2) and (step == 0 or y - self.surface_below(lx, lz, y - 8) >= 55):
                land = self.surface_below(lx, lz, y - 8)
                drop = y - land
                if drop < (95 if thin else 55):
                    break
                gap = [27, 36, 31, 41, 33][(i * 3 + step) % 5] if land or step == 0 else 30
                ly = int(y - min(gap, drop * 0.55))
                if ly < 26:
                    break
                lx, lz = lx + c * 1.5, lz + s * 1.5
                if not (10 < lx < X - 11 and 10 < lz < Z - 11):
                    break
                basin = not thin and (step + i) % 2 == 1
                root = None
                if ly > T - D * 0.8 and step == 0:
                    root = (cx + c * R * 0.4, cz + s * R * 0.4)
                half = 1.5 if thin else width / 2 + step * 1.2
                self.ledge(int(round(lx)), ly, int(round(lz)), deg, half, basin, kind, root, 100 + i * 7 + step)
                lx, lz = lx + c * 4.5, lz + s * 4.5
                y = ly
                step += 1

    def drop_dry(self):
        w = self.w
        # Water that stands or spreads there, not water that only passes by.
        wet = [i for i, n in enumerate(w.names) if n.startswith(("water", "lava")) and not n.endswith("level=8]")]
        dry = 0
        for where, fresh, ly in self.ledges:
            part = w.cells[where]
            above = w.cells[ly : ly + 2, where[1], where[2]]
            used = np.isin(above, wet).any(0) & fresh[ly - where[0].start]
            # Anything that lands or stands on it keeps the rock.
            every = [i for i, n in enumerate(w.names) if n.startswith(("water", "lava"))]
            if (used | (np.isin(above[1], every) & fresh[ly - where[0].start])).any():
                continue
            dry += 1
            # The rock, and what hung from it.
            part[fresh] = AIR
            vines = [i for i, n in enumerate(w.names) if n.startswith("cave_vines")]
            part[np.isin(part, vines)] = AIR
        return dry

    def dam(self):
        """Keeps water and lava off the bridges: a curb where a channel meets one."""
        w = self.w
        # A deck just below a channel counts too: the way up is cleared through its bed.
        near = lambda x, y, z, r: any(-8 <= self.decks.get((x + i, z + j), -99) - y <= 2 for i in range(-r, r + 1) for j in range(-r, r + 1))
        for springs in (self.water, self.lava):
            for x, y, z in [s for s in springs if near(*s, 1)]:
                springs.remove((x, y, z))
                w.set(x, y, z, "mossy_stone_bricks")
            wet = set(springs)
            for x, y, z in wet:
                for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    a, b = x + i, z + j
                    if (a, y, b) not in wet and w.cells[y, b, a] == AIR and near(a, y, b, 2):
                        w.set(a, y, b, "mossy_stone_bricks")

    def plug_dribbles(self):
        """Stops the stray threads where a channel or a basin merely grazes an edge."""
        lips = self.lips(self.water)
        left = set(lips)
        plugged = 0
        while left:
            group = [left.pop()]
            for a, y, b in group:
                for n in ((a + i, y, b + j) for i in (-1, 0, 1) for j in (-1, 0, 1)):
                    if n in left:
                        left.remove(n)
                        group.append(n)
            if len(group) < 3 and not any(g in self.thin for g in group):
                for a, y, b in group:
                    self.w.set(a, y, b, "mossy_cobblestone")
                    plugged += 1
        return plugged

    def lamps(self):
        """Lamps that nobody sees: invisible lights behind the broad falls and over the basins."""
        w = self.w
        c = w.cells
        fall = c == w.id("water[level=8]")
        near = sum(np.roll(fall, k, axis) for axis in (1, 2) for k in (-2, -1, 1, 2))
        lit = w.id("light[level=14]")
        y, z, x = np.nonzero(fall & (near >= 2))
        for yy, zz, xx in zip(y.tolist(), z.tolist(), x.tolist()):
            if (yy + 2 * ((xx + zz) // 3)) % 6 or grain((xx, yy, zz), 95) > 0.6:
                continue
            for dx, dz in ((0, -1), (-1, 0), (1, 0), (0, 1), (0, -2)):
                u, v = xx + dx, zz + dz
                if 0 <= u < X and 0 <= v < Z and c[yy, v, u] == AIR:
                    c[yy, v, u] = lit
                    break
        pools = np.zeros_like(fall)
        pools[1:] = c[:-1] == w.id("water")
        y, z, x = np.nonzero(pools & (c == AIR))
        for yy, zz, xx in zip(y.tolist(), z.tolist(), x.tolist()):
            if grain((xx, yy, zz), 96) < 0.025:
                c[yy, zz, xx] = lit

    def lips(self, springs):
        """The columns beside springs at an edge, where the water or lava will drop."""
        c = self.w.cells
        found = {}
        spr = set(springs)
        for x, y, z in springs:
            for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                a, b = x + i, z + j
                if 0 <= a < X and 0 <= b < Z and (a, y, b) not in spr and c[y, b, a] == AIR and c[y - 1, b, a] == AIR:
                    found[(a, y, b)] = (x, z)
        return found

    def light_lips(self):
        for (a, y, b), (x, z) in self.lips(self.water).items():
            if grain((x, y, z), 61) < 0.85:
                self.w.set(x, y - 1, z, "sea_lantern")

    def clear_lips(self, springs):
        """Cuts the own rock away below each lip, so the fall hangs free."""
        for (a, y, b) in self.lips(springs):
            for name, (cx, T, cz, R, D) in ISLES.items():
                if not 0 <= T - y <= 1:
                    continue
                m = self.masks[name]
                for dx in (-1, 0, 1):
                    for dz in (-1, 0, 1):
                        u, v = a + dx, b + dz
                        if 0 <= u < X and 0 <= v < Z and (u - cx) ** 2 + (v - cz) ** 2 >= (a - cx) ** 2 + (b - cz) ** 2:
                            col = m[:y - 1, v, u]
                            self.w.cells[:y - 1, v, u][col] = AIR
                            col[:] = False

    def catch(self, springs, kind):
        """A basin in the ground below each fall, so that it lands in a pool and spreads no sheet."""
        w = self.w
        c = w.cells
        done = set()
        for _ in range(3):
            spr = self.water if kind == "water" else self.lava
            for (a, y, b) in list(self.lips(spr)):
                if (a, y, b) in done:
                    continue
                done.add((a, y, b))
                below = np.flatnonzero(c[:y - 1, b, a] != AIR)
                if not len(below):
                    continue
                L = int(below[-1])
                if L not in [v[1] - (kind == "lava" and n == "volcano") for n, v in ISLES.items()]:
                    continue
                r = 3.6 + grain((a, y, b), 2) * 1.6 if kind == "water" else 2.6
                for x in range(int(a - r), int(a + r) + 1):
                    for z in range(int(b - r), int(b + r) + 1):
                        if (x - a) ** 2 + (z - b) ** 2 <= r * r and self.ground(x, L, z) and self.ground(x, L - 1, z):
                            if (x, L, z) in spr:
                                continue
                            c[L:L + 3, z, x] = AIR
                            w.set(x, L - 1, z, "magma_block" if kind == "lava" else "sea_lantern" if grain((x, L, z), 6) < 0.3 else "prismarine")
                            spr.append((x, L, z))
                            self.keep[z, x] = True
                for x in range(int(a - r - 2), int(a + r + 3)):
                    for z in range(int(b - r - 2), int(b + r + 3)):
                        d = np.hypot(x - a, z - b)
                        if r < d <= r + 1.5 and (x, L, z) not in spr and self.ground(x, L, z):
                            w.set(x, L, z, "mossy_stone_bricks" if grain((x, L, z), 7) < 0.6 else "mossy_cobblestone")
                            self.keep[z, x] = True

    # ---- architecture ----

    def disc(self, cx, cz, y0, y1, r, what, inner=None, only=None):
        where, p = self.w.near((cx - r - 1, y0, cz - r - 1), (cx + r + 1, y1, cz + r + 1))
        d = np.hypot(p[0] - cx, p[2] - cz)
        m = d <= r + 0.3
        if inner is not None:
            m &= d > inner + 0.3
        self.w.put(where, m, what, only=only)

    def dome(self, cx, y, cz, r, tall=1.1, ribs=8):
        """A copper dome with ribs, a lantern on top and a golden tip."""
        w = self.w
        h = r * tall
        where, p = w.near((cx - r - 2, y, cz - r - 2), (cx + r + 2, y + h + 2, cz + r + 2))
        d = np.hypot(p[0] - cx, p[2] - cz)
        t = (p[1] - y) / h
        k = np.sqrt((d / (r + 0.35)) ** 2 + np.clip(t, 0, 2) ** 2)
        shell = (k <= 1) & (k > 1 - 1.7 / r)
        value = t * 0.75 + (noise(p, 3.5, 11) - 0.5) * 0.45 + 0.2
        w.ramp(where, shell, value, ["waxed_weathered_cut_copper", "waxed_weathered_copper", "waxed_oxidized_cut_copper",
                                     "waxed_oxidized_copper", "waxed_oxidized_copper"], rough=0.06)
        ang = np.arctan2(p[2] - cz, p[0] - cx)
        arc = np.abs((ang * ribs / (2 * np.pi)) % 1 - 0.5) * 2 * np.pi / ribs * d
        rib = (arc < 0.75) & (k <= 1 + 1.0 / r) & (k > 1 - 1.2 / r)
        w.put(where, rib & (d > 1.5), "waxed_weathered_cut_copper")
        self.disc(cx, cz, y, y, r + 1, "smooth_sandstone", inner=r - 1)
        self.disc(cx, cz, y + 1, y + 1, r + 0.6, "waxed_cut_copper", inner=r - 0.8)
        top = int(y + h)
        if r >= 6:
            self.disc(cx, cz, top, top, 3, "smooth_sandstone")
            for a in range(8):
                px, pz = round(cx + 2.4 * np.cos(a * np.pi / 4)), round(cz + 2.4 * np.sin(a * np.pi / 4))
                for yy in range(top + 1, top + 4):
                    w.set(px, yy, pz, "sandstone_wall")
            for yy in range(top + 1, top + 4):
                w.set(cx, yy, cz, "ochre_froglight")
            self.disc(cx, cz, top + 4, top + 4, 3, "waxed_oxidized_cut_copper")
            self.disc(cx, cz, top + 5, top + 5, 2, "waxed_oxidized_copper")
            self.disc(cx, cz, top + 6, top + 6, 1, "waxed_oxidized_copper")
            top += 6
        for yy, b in enumerate(["gold_block", "gold_block", "lightning_rod", "end_rod"], 1):
            w.set(cx, top + yy, cz, b)

    def rotunda(self, cx, y, cz, r, h, bays, seed=0):
        """A round hall: piers, tall arched windows lit from within, a cornice."""
        w = self.w
        where, p = w.near((cx - r - 3, y, cz - r - 3), (cx + r + 3, y + h + 3, cz + r + 3))
        d = np.hypot(p[0] - cx, p[2] - cz)
        yy = p[1] - y
        ang = np.arctan2(p[2] - cz, p[0] - cx)
        u = (ang * bays / (2 * np.pi)) % 1
        side = np.abs(u - 0.5) * 2 * np.pi / bays * r  # blocks from the middle of a bay
        half = min(2.2, np.pi * r / bays - 1.2)
        spring = h - 3 - half
        arch = (side <= half) & ((yy <= spring) | ((yy - spring) ** 2 + side ** 2 <= (half + 0.3) ** 2)) & (yy >= 2)
        wall = (d <= r + 0.3) & (d > r - 1.2) & (yy <= h)
        value = 0.35 + yy / h * 0.6
        w.ramp(where, wall, value, ["sandstone", "cut_sandstone", "smooth_sandstone", "smooth_sandstone"], rough=0.05)
        w.put(where, wall & arch, "air")
        glass = (d <= r - 0.8) & (d > r - 1.9) & (yy <= h) & arch
        w.put(where, glass, "orange_stained_glass")
        w.put(where, glass & ((side < 0.5) | (yy == int(spring))), "dark_oak_fence")
        core = (d <= r - 1.9) & (d > r - 3.0) & (yy >= 2) & (yy <= h - 2)
        w.put(where, core, [(2, "ochre_froglight"), (1, "shroomlight")], seed=seed)
        self.disc(cx, cz, y, y + 1, r + 1.6, "cut_sandstone", inner=r - 2)
        self.disc(cx, cz, y + h, y + h, r + 1, "chiseled_sandstone", inner=r - 2)
        self.disc(cx, cz, y + h + 1, y + h + 1, r + 2, "smooth_sandstone_slab[type=top]", inner=r + 0.4)
        self.disc(cx, cz, y + h + 1, y + h + 1, r + 0.4, "smooth_sandstone", inner=r - 2)
        for i in range(bays):
            a = i * 2 * np.pi / bays
            px, pz = cx + (r + 0.9) * np.cos(a), cz + (r + 0.9) * np.sin(a)
            for k in range(h + 1):
                w.set(round(px), y + k, round(pz), "cut_sandstone" if k < 3 else "smooth_sandstone")
            w.set(round(px), y + h + 2, round(pz), "sandstone_wall")
            w.set(round(px), y + h + 3, round(pz), "lantern")

    def column(self, x, y, z, h, broken=False):
        w = self.w
        w.set(x, y, z, "chiseled_sandstone")
        for k in range(1, h):
            w.set(x, y + k, z, "quartz_pillar")
        if not broken:
            w.set(x, y + h, z, "chiseled_quartz_block")

    def arcade(self, cx, cz, y, r, a0, a1, n, h, broken=()):
        """A curved row of columns that carry arches."""
        w = self.w
        angs = np.linspace(np.radians(a0), np.radians(a1), n)
        pts = [(cx + r * np.cos(a), cz + r * np.sin(a)) for a in angs]
        for i, (px, pz) in enumerate(pts):
            self.column(round(px), y, round(pz), h if i not in broken else h // 2, i in broken)
        for i, (a, b) in enumerate(zip(pts, pts[1:])):
            if i in broken or i + 1 in broken:
                continue
            for t in np.linspace(0, 1, 24):
                x, z = round(a[0] + (b[0] - a[0]) * t), round(a[1] + (b[1] - a[1]) * t)
                rise = int(round(2.6 * np.sqrt(max(0, 1 - (2 * t - 1) ** 2))))
                for k in range(rise, 4):
                    w.set(x, y + h - 2 + k + 1, z, "smooth_sandstone" if k > rise else "cut_sandstone")
                w.set(x, y + h + 3, z, "waxed_oxidized_cut_copper_slab")

    def palace(self):
        w = self.w
        cx, T, cz, R, D = ISLES["palace"]
        cz -= 4
        self.keep |= np.hypot(*np.meshgrid(np.arange(X) - cx, np.arange(Z) - cz)) < 22
        for k, r in enumerate((21, 19, 17)):
            self.disc(cx, cz, T + 1 + k, T + 1 + k, r, "smooth_sandstone" if k == 2 else "cut_sandstone")
            self.disc(cx, cz, T + 1 + k, T + 1 + k, r, "stone_bricks", inner=r - 1)
        y = T + 4
        self.disc(cx, cz, y - 1, y - 1, 12, "waxed_oxidized_cut_copper", inner=10)
        self.rotunda(cx, y, cz, 13, 14, 12, 1)
        self.disc(cx, cz, y + 16, y + 17, 11, "smooth_sandstone", inner=8)
        self.rotunda(cx, y + 17, cz, 10, 9, 10, 2)
        self.dome(cx, y + 28, cz, 12, 1.15, 10)
        # Four towers with domes of their own.
        for i, (sx, sz) in enumerate(((1, 1), (-1, 1), (1, -1), (-1, -1))):
            tx, tz = cx + sx * 13, cz + sz * 13
            h = 22 if sz > 0 else 27
            self.disc(tx, tz, T + 1, y, 6, "stone_bricks")
            self.rotunda(tx, y, tz, 5, h - 8, 6, 3 + i)
            self.rotunda(tx, y + h - 6, tz, 4, 7, 6, 8 + i)
            self.dome(tx, y + h + 3, tz, 5, 1.3, 6)
        # Stairs down on the south and east.
        for k in range(6):
            yy = y - 1 - k if k < 3 else None
            for s in range(-4, 5):
                if yy is None:
                    continue
                w.set(cx + s, yy, cz + 17 + k * 2 + 1, "sandstone_stairs[facing=north]")
                w.set(cx + s, yy, cz + 17 + k * 2, "cut_sandstone")
                w.set(cx + 17 + k * 2 + 1, yy, cz + s, "sandstone_stairs[facing=west]")
                w.set(cx + 17 + k * 2, yy, cz + s, "cut_sandstone")
        # Ruined arcades around the garden.
        self.arcade(cx, cz, T + 1, 29, 100, 170, 7, 9, broken=(5,))
        self.arcade(cx, cz, T + 1, 29, 190, 260, 7, 9, broken=(2, 3))
        self.arcade(cx, cz, T + 1, 29, 10, 75, 6, 9, broken=(0,))

    def pavilion(self, cx, T, cz, r, h, base=True):
        w = self.w
        self.disc(cx, cz, T + 1, T + 1, r + 1.5 if base else r + 1, "cut_sandstone")
        for i in range(8):
            a = i * np.pi / 4 + 0.39
            self.column(round(cx + r * np.cos(a)), T + 2, round(cz + r * np.sin(a)), h)
        self.disc(cx, cz, T + h + 3, T + h + 3, r + 1, "smooth_sandstone", inner=r - 1.5)
        for yy in range(T + h, T + h + 3):
            w.set(cx, yy, cz, "iron_chain")
        w.set(cx, T + h - 1, cz, "lantern[hanging=true]")
        self.dome(cx, T + h + 4, cz, r, 1.0, 8)
        for yy in range(T + h + 3, T + h + 5 + r):
            if w.get(cx, yy, cz) == "air":
                w.set(cx, yy, cz, "iron_chain")
        self.keep |= np.hypot(*np.meshgrid(np.arange(X) - cx, np.arange(Z) - cz)) < r + 3

    def bridge(self, start, bends, end, sag=0.6, half=2.2):
        """A stone bridge along a bent way: stairs or slabs on a smooth climb, parapets, arches below, lanterns."""
        w = self.w
        way = [(start[0], start[2])] + bends + [(end[0], end[2])]
        q = voxel.curve(way, 80) if len(way) > 2 else np.array([np.array(way[0]) + (np.array(way[1]) - way[0]) * k for k in np.linspace(0, 1, 160)])
        s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]
        ln = s[-1]
        spans = max(1, round(ln / 30))

        def height(t):
            return start[1] + (end[1] - start[1]) * t + sag * 4 * t * (1 - t)

        lo, hi = q.min(0) - half - 1, q.max(0) + half + 1
        deck = {}
        for x in range(int(lo[0]), int(hi[0]) + 1):
            for z in range(int(lo[1]), int(hi[1]) + 1):
                d = np.hypot(q[:, 0] - x, q[:, 1] - z)
                i = int(d.argmin())
                if d[i] <= half:
                    deck[x, z] = (s[i] / ln, d[i], q[min(i + 1, len(q) - 1)] - q[max(i - 1, 0)])
        walls = []
        stone = lambda x, y, z: ("mossy_stone_bricks" if grain((x, y, z), 8) < 0.2 else "stone_bricks")
        for (x, z), (t, off, tan) in deck.items():
            h = height(t)
            slope = (height(min(1, t + 0.02)) - height(max(0, t - 0.02))) / (0.04 * ln)
            edge = any((x + i, z + j) not in deck for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1)))
            # The end of a bridge is open.
            edge &= 0.03 < t < 0.97
            if abs(slope) > 0.4:
                y = int(np.floor(h + 0.5))
                up = tan * np.sign(slope)
                face = ("east" if up[0] > 0 else "west") if abs(up[0]) > abs(up[1]) else ("south" if up[1] > 0 else "north")
                surface = f"smooth_sandstone_stairs[facing={face}]"
            else:
                half_steps = int(np.floor(h * 2 + 0.5))
                y = half_steps // 2 + half_steps % 2
                surface = "smooth_sandstone_slab" if half_steps % 2 else "smooth_sandstone"
            k = (t * spans) % 1
            under = int(np.floor(h - 2 - 7.5 * abs(2 * k - 1) ** 2.4))
            for yy in range(under, y):
                w.set(x, yy, z, "cut_sandstone" if yy == under else stone(x, yy, z))
            w.set(x, y, z, surface)
            self.decks[x, z] = y
            for yy in range(y + 1, y + 5):
                w.set(x, yy, z, "air")
            if edge:
                w.set(x, y, z, "cut_sandstone")
                walls.append((x, y + 1, z, int(t * ln)))
            if min(k, 1 - k) * ln / spans < 1.6 and 0.06 < t < 0.94:
                for yy in range(under - 9 + int(off * 2), under):
                    if w.get(x, yy, z) == "air":
                        w.set(x, yy, z, "cobbled_deepslate" if yy < under - 4 else "stone_bricks")
            elif abs(k - 0.5) * ln / spans < 0.8 and off < 0.8:
                w.set(x, under - 1, z, "iron_chain")
                w.set(x, under - 2, z, "lantern[hanging=true]")
        tops = {(x, z): y for x, y, z, _ in walls}
        lit = []
        for x, y, z, along in walls:
            links = []
            for side, i, j in (("east", 1, 0), ("west", -1, 0), ("south", 0, 1), ("north", 0, -1)):
                v = tops.get((x + i, z + j))
                if v is not None and v >= y - 1:
                    links.append(f"{side}={'tall' if v > y else 'low'}")
            w.set(x, y, z, f"mud_brick_wall[{','.join(links + ['up=true'])}]")
            if along % 9 == 4 and all(abs(x - u) + abs(z - v) > 3 for u, v in lit):
                lit.append((x, z))
                w.set(x, y + 1, z, "mud_brick_wall[up=true]")
                w.set(x, y + 2, z, "lantern")

    def terraces(self):
        """A stepped water garden: each tier holds a ring of water that spills into the ring below."""
        w = self.w
        cx, T, cz = 170, 108, 122
        self.keep |= np.hypot(*np.meshgrid(np.arange(X) - cx, np.arange(Z) - cz)) < 20.5
        self.disc(cx, cz, T + 1, T + 3, 14.5, [(3, "stone_bricks"), (2, "mossy_stone_bricks"), (1, "tuff_bricks")])
        self.disc(cx, cz, T + 4, T + 4, 15, "cut_sandstone", inner=13)
        self.disc(cx, cz, T + 4, T + 4, 13, "moss_block")
        self.disc(cx, cz, T + 5, T + 7, 8.5, [(3, "stone_bricks"), (2, "mossy_stone_bricks"), (1, "tuff_bricks")])
        self.disc(cx, cz, T + 8, T + 8, 9, "cut_sandstone")
        gx, gz = np.meshgrid(np.arange(cx - 22, cx + 23), np.arange(cz - 22, cz + 23))
        d = np.hypot(gx - cx, gz - cz)
        ang = np.degrees(np.arctan2(gz - cz, gx - cx))
        for y, inner, outer, edge, notches in ((T, 15.3, 17.8, None, ()), (T + 4, 9.3, 12, 15.3, (15, 55, 95, 135, 175, -35)),
                                               (T + 8, 4.8, 6.6, 9.3, (35, 75, 115, 155, -5))):
            m = (d > inner) & (d <= outer)
            for deg in notches:
                off = np.abs((ang - deg + 180) % 360 - 180) * np.pi / 180 * d
                m |= (off <= 1.5) & (d > outer - 0.5) & (d <= edge)
            for x, z in zip(gx[m], gz[m]):
                x, z = int(x), int(z)
                if not self.ground(x, y - 1, z):
                    continue
                w.set(x, y, z, "air")
                w.set(x, y - 1, z, "sea_lantern" if grain((x, y, z), 71) < 0.12 else "prismarine")
                self.water.append((x, y, z))
                self.keep[z, x] = True
        self.pavilion(cx, T + 8, cz, 3, 5, base=False)

    def crystal_spire(self, x, y, z):
        """Crystals that grow up out of the lagoon."""
        w = self.w
        for i, (dx, dz, h, r) in enumerate(((0, 0, 19, 2.6), (4, 2, 11, 1.7), (-4, 1, 13, 1.8), (1, -4, 9, 1.5), (-2, 4, 7, 1.4), (5, -3, 6, 1.2))):
            end = (x + dx * 1.7, y + h, z + dz * 1.7)
            where, p, d = self.spike([(x + dx, y - 1, z + dz, r), (x + dx * 1.45, y + h * 0.65, z + dz * 1.45, r * 0.85), (*end, 0.2)])
            w.put(where, d <= 0, [(2, "light_blue_stained_glass"), (1, "amethyst_block") if i % 2 else (1, "sea_lantern")], seed=i)
            w.put(where, d <= -0.7, "sea_lantern")
            w.set(*np.round(end).astype(int), "sea_lantern")
        self.keep[z - 8:z + 9, x - 8:x + 9] = True

    # ---- growth ----

    def leaves(self, c, r, kind, seed):
        w = self.w
        where, p = w.near((c[0] - r[0] - 2, c[1] - r[1] - 2, c[2] - r[2] - 2), (c[0] + r[0] + 2, c[1] + r[1] + 2, c[2] + r[2] + 2))
        d = voxel.egg(p, c, r) + (noise(p, 3, seed) - 0.5) * 4.5
        m = (d <= 0) & (grain(p, seed + 1) > 0.07)
        value = np.clip((p[1] - c[1]) / r[1] * 0.5 + 0.5 + (noise(p, 2.5, seed + 2) - 0.5) * 0.5, 0, 0.999)
        pal = {
            "cherry": ["cherry_leaves", "cherry_leaves", "cherry_leaves", "pink_wool", "cherry_leaves"],
            "green": ["dark_oak_leaves", "spruce_leaves", "oak_leaves", "azalea_leaves", "flowering_azalea_leaves"],
            "deep": ["spruce_leaves", "dark_oak_leaves", "dark_oak_leaves", "oak_leaves", "moss_block"],
        }[kind]
        pal = [b + "[persistent=true]" if b.endswith("leaves") else b for b in pal]
        if kind == "cherry":
            pal = [pal[0], pal[0], pal[0], pal[0], pal[0]]
        w.ramp(where, m, value, pal, rough=0.08, seed=seed, only="air")

    def tree(self, x, T, z, h, kind="green", seed=1, lean=(0, 0), limbs=5, spread=1.0):
        w = self.w
        rng = np.random.default_rng(seed)
        bark = "cherry_wood" if kind == "cherry" else "dark_oak_wood"
        R = max(0.8, h * 0.11)
        top = np.array([x + lean[0], T + h * 0.62, z + lean[1]], float)
        mid = np.array([x + lean[0] * 0.3 + rng.uniform(-2, 2), T + h * 0.32, z + lean[1] * 0.3 + rng.uniform(-2, 2)])
        pts = voxel.curve([(x, T, z, R * 1.5), (*mid, R), (*top, R * 0.7)], 8)
        w.tube(pts, bark)
        for i in range(limbs):
            a0 = i * 2 * np.pi / limbs + rng.uniform(-0.4, 0.4)
            d = np.array([np.cos(a0), np.sin(a0)])
            if h > 14:
                w.tube([(x, T + 2, z, R * 0.8), (x + d[0] * R * 2.2, T + 0.5, z + d[1] * R * 2.2, R * 0.45),
                        (x + d[0] * R * 3.6, T - 0.5, z + d[1] * R * 3.6, 0.5)], bark)
            start = pts[int(len(pts) * rng.uniform(0.6, 0.98))][:3]
            reach = h * rng.uniform(0.3, 0.5) * spread
            elbow = start + [d[0] * reach * 0.55, h * rng.uniform(0.02, 0.16), d[1] * reach * 0.55]
            end = start + [d[0] * reach, h * rng.uniform(0.12, 0.34), d[1] * reach]
            w.tube(voxel.curve([(*start, R * 0.55), (*elbow, R * 0.4), (*end, 0.5)], 6), bark)
            tw = elbow + [-d[1] * reach * 0.35, h * 0.2, d[0] * reach * 0.35]
            w.tube([(*elbow, R * 0.3), (*tw, 0.5)], bark)
            s = h * 0.17
            self.leaves(end + [0, 1, 0], (s * 1.35, s * 0.75, s * 1.35), kind, seed * 31 + i)
            self.leaves(tw + [0, 1, 0], (s, s * 0.65, s), kind, seed * 37 + i)
        crown = top + [0, h * 0.3, 0]
        w.tube([(*top, R * 0.5), (*crown, 0.5)], bark)
        self.leaves(crown, (h * 0.24, h * 0.17, h * 0.24), kind, seed * 41)
        where, p = w.near((x - h, T + h * 0.3, z - h), (x + h, T + h * 1.3, z + h))
        part = w.cells[where]
        leaf = [i for i, n in enumerate(w.names) if "_leaves" in n]
        ys, zs, xs = np.nonzero(np.isin(part[1:], leaf) & (part[:-1] == AIR))
        for i in rng.permutation(len(ys))[: int(h * 0.45)]:
            yy, zz, xx, ln = ys[i], zs[i], xs[i], int(rng.integers(0, 4))
            if yy - ln >= 0 and (part[yy - ln:yy + 1, zz, xx] == AIR).all():
                part[yy - ln + 1:yy + 1, zz, xx] = w.id("iron_chain")
                part[yy - ln, zz, xx] = w.id("lantern[hanging=true]")
        if kind == "cherry":
            # Strings of blossom that hang.
            where, p = w.near((x - h, T + h * 0.3, z - h), (x + h, T + h * 1.2, z + h))
            part = w.cells[where]
            leaf = w.id("cherry_leaves[persistent=true]")
            ys, zs, xs = np.nonzero((part[1:] == leaf) & (part[:-1] == AIR))
            for yy, zz, xx in zip(ys, zs, xs):
                if rng.random() < 0.13:
                    for k in range(int(rng.integers(1, 6))):
                        if yy - k >= 0 and part[yy - k, zz, xx] == AIR:
                            part[yy - k, zz, xx] = leaf

    def plants(self, name, seed):
        w = self.w
        cx, T, cz, R, D = ISLES[name]
        c = w.cells
        g = {w.id("grass_block"), w.id("moss_block")}
        for x in range(max(0, int(cx - R * 1.3)), min(X, int(cx + R * 1.3))):
            for z in range(max(0, int(cz - R * 1.3)), min(Z, int(cz + R * 1.3))):
                if int(c[T, z, x]) not in g or c[T + 1, z, x] != AIR or self.keep[z, x]:
                    continue
                r = grain((x, T, z), seed)
                if r < 0.16:
                    w.set(x, T + 1, z, "short_grass")
                elif r < 0.19:
                    w.set(x, T + 1, z, "fern")
                elif r < 0.215:
                    w.set(x, T + 1, z, "azalea" if r < 0.205 else "flowering_azalea")
                elif r < 0.235:
                    w.set(x, T + 1, z, "pink_petals[flower_amount=4]")
                elif r < 0.239:
                    w.set(x, T + 1, z, "torchflower")
                elif r < 0.243:
                    w.set(x, T + 1, z, "lantern")
        # Bushes and mossy boulders.
        for i in range(int(R * R / 45)):
            a, rr = self.rng.uniform(0, 6.28), R * np.sqrt(self.rng.uniform(0.1, 0.85))
            x, z = int(cx + rr * np.cos(a)), int(cz + rr * np.sin(a))
            if not (3 < x < X - 3 and 3 < z < Z - 3) or self.keep[z - 2:z + 3, x - 2:x + 3].any() or not self.masks[name][T, z, x]:
                continue
            s = self.rng.uniform(1.6, 3.2)
            if self.rng.random() < 0.7:
                self.leaves((x, T + s * 0.6, z), (s, s * 0.8, s), "green" if self.rng.random() < 0.7 else "deep", seed + i)
            else:
                where, p = w.near((x - 4, T + 1, z - 4), (x + 4, T + 5, z + 4))
                w.put(where, voxel.egg(p, (x, T, z), (s, s * 1.2, s)) + noise(p, 2, i) - 0.5 <= 0,
                      [(2, "mossy_cobblestone"), (2, "andesite"), (1, "moss_block")], seed=i, only="air")

    def hang(self, name, seed):
        """Vines from the rim, roots and glowing berries under the island."""
        w = self.w
        cx, T, cz, R, D = ISLES[name]
        rng = np.random.default_rng(seed)
        c = w.cells
        m = self.masks[name]
        x0, x1 = max(1, int(cx - R * 1.3)), min(X - 1, int(cx + R * 1.3))
        z0, z1 = max(1, int(cz - R * 1.3)), min(Z - 1, int(cz + R * 1.3))
        for x in range(x0, x1):
            for z in range(z0, z1):
                if self.keep[z, x]:
                    continue
                # Vines down the sides.
                if not m[T - 3:T + 1, z, x].any():
                    for dx, dz, face in ((1, 0, "east"), (-1, 0, "west"), (0, 1, "south"), (0, -1, "north")):
                        u, v = x + dx, z + dz
                        if m[T, v, u] and rng.random() < 0.28 and noise((np.array(x), np.array(0), np.array(z)), 5, seed) > 0.42:
                            for k in range(int(rng.integers(3, 16))):
                                if c[T - k, z, x] != AIR:
                                    break
                                w.set(x, T - k, z, f"vine[{face}=true]")
                            break
                ys = np.flatnonzero(m[:T - 3, z, x])
                if len(ys):
                    low = ys[0]
                    if low > 2 and c[low - 1, z, x] == AIR:
                        r = rng.random()
                        if r < 0.055:
                            ln = int(rng.integers(3, 12))
                            for k in range(1, ln):
                                if low - k < 1 or c[low - k, z, x] != AIR:
                                    break
                                lit = "true" if rng.random() < 0.65 else "false"
                                w.set(x, low - k, z, f"cave_vines[berries={lit}]" if k == ln - 1 else f"cave_vines_plant[berries={lit}]")
                        elif r < 0.08:
                            w.set(x, low - 1, z, "hanging_roots")
        # Great roots that curl down.
        for i in range(int(R / 5) + 1):
            a = rng.uniform(0, 6.28)
            r = R * rng.uniform(0.45, 0.75)
            x, z = cx + r * np.cos(a), cz + r * np.sin(a)
            if self.keep[int(np.clip(z, 0, Z - 1)), int(np.clip(x, 0, X - 1))]:
                continue
            ln = rng.uniform(D * 0.45, D * 0.95)
            sw = rng.uniform(-6, 6)
            pts = voxel.curve([(x, T - 3, z, 1.7), (x + np.cos(a) * 4, T - ln * 0.3, z + np.sin(a) * 4, 1.2),
                               (x + sw, T - ln * 0.65, z - sw, 0.8), (x + sw * 0.4, T - ln, z - sw * 0.2, 0.3)], 10)
            w.tube(pts, [(3, "mangrove_wood"), (2, "dark_oak_wood"), (1, "muddy_mangrove_roots")], seed=i, only="air")

    def crystals(self, name, seed):
        w = self.w
        cx, T, cz, R, D = ISLES[name]
        rng = np.random.default_rng(seed + 100)
        m = self.masks[name]
        done = 0
        for _ in range(200):
            if done >= max(2, int(R / 6)):
                break
            a = rng.uniform(0, 6.28) if rng.random() < 0.3 else rng.uniform(-0.3, 1.9)  # more on the side we see
            r = R * rng.uniform(0.45, 0.85)
            x, z = int(cx + r * np.cos(a)), int(cz + r * np.sin(a))
            if not (8 < x < X - 8 and 8 < z < Z - 8):
                continue
            ys = np.flatnonzero(m[:, z, x])
            if not len(ys) or ys[0] > T - 6:
                continue
            base = np.array([x, ys[0] + 3, z], float)
            done += 1
            warm = False
            aqua = name in ("lagoon", "spring", "hermit") or done % 3 == 0
            shell, core, glass = (("orange_stained_glass", "shroomlight", "orange_stained_glass") if warm else
                                  ("light_blue_stained_glass", "sea_lantern", "light_blue_stained_glass") if aqua else
                                  ("amethyst_block", "pearlescent_froglight", "purple_stained_glass"))
            big = R / 30
            for k in range(int(rng.integers(3, 6))):
                main = k == 0
                d = np.array([np.cos(a) * 0.5 + rng.uniform(-0.7, 0.7), -1, np.sin(a) * 0.5 + rng.uniform(-0.7, 0.7)])
                d /= np.linalg.norm(d)
                ln = (rng.uniform(10, 13) if main else rng.uniform(5, 8)) * (0.55 + big * 0.4)
                rad = (1.9 if main else 1.2) * (0.7 + big * 0.35)
                end = base + d * ln
                pts = [(*base, rad), (*(base + d * ln * 0.7), rad * 0.85), (*end, 0.2)]
                wh, p, dist = self.spike(pts)
                w.put(wh, (dist <= 0), [(1, glass), (1, shell)], seed=k)
                w.put(wh, dist <= -0.75, core)
                w.set(*np.round(end).astype(int), core)

    # ---- fire ----

    def volcano(self):
        w = self.w
        cx, T, cz, R, D = ISLES["volcano"]
        where, p = w.near((cx - 24, T + 1, cz - 24), (cx + 24, T + 36, cz + 24))
        x, y, z = p
        dx, dz = x - cx + 3, z - cz + 3
        d = np.hypot(dx, dz)
        ang = np.arctan2(dz, dx)
        h = (y - T) / 30
        gully = noise((np.cos(ang) * 14, np.zeros_like(d), np.sin(ang) * 14), 4, 5)
        rad = 8 + 14 * np.clip(1 - h, 0, 1) ** 1.6 + (gully - 0.5) * 3.5 * np.clip(1.3 - h, 0, 1) + (noise(p, 4, 6) - 0.5) * 2.5
        lip = 31 + (noise((np.cos(ang) * 9, np.zeros_like(d), np.sin(ang) * 9), 4, 7) - 0.5) * 6
        cone = (d <= rad) & (y - T <= lip)
        w.ramp(where, cone, h * 0.3 + (gully - 0.5) * 1.3 + 0.35,
               ["blackstone", "blackstone", "basalt[axis=y]", "smooth_basalt", "tuff", "deepslate"], rough=0.08)
        crater = (d <= 4.6 + (y - T - 22) * 0.2) & (y - T > 23)
        w.put(where, crater, "air")
        glowing = cone & ~crater & (y - T > 26) & (d <= 7.0 + (y - T - 22) * 0.2)
        w.put(where, glowing, [(1, "magma_block"), (3, "blackstone")], seed=8)
        crack = cone & (np.abs(noise((np.cos(ang) * 20, y * 0.35, np.sin(ang) * 20), 5, 9) - 0.5) < 0.014) & (d > rad - 1.4)
        w.put(where, crack, "magma_block")
        ox, oz = cx - 3, cz - 3
        # The lake, held by the crater wall.
        lake = {(u, v) for u in range(ox - 6, ox + 7) for v in range(oz - 6, oz + 7) if np.hypot(u - ox, v - oz) <= 5.2}
        for u, v in lake:
            for yy in range(T + 24, T + 45):
                w.set(u, yy, v, "air")
            w.set(u, T + 23, v, "magma_block")
            for yy in (T + 24, T + 25):
                w.set(u, yy, v, "lava")
                self.lava.append((u, yy, v))
        for u, v in lake:
            for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                if (u + i, v + j) not in lake:
                    for yy in range(T + 23, T + 27):
                        if w.get(u + i, yy, v + j) == "air":
                            w.set(u + i, yy, v + j, "smooth_basalt")
        # Streams in channels, each a flight of steps that never climbs.
        channel = {}
        for i, (deg, wide) in enumerate(((28, 1.0), (80, 1.3), (112, 0.8), (-20, 0.8))):
            a = np.radians(deg)
            h = T + 25
            first = len(self.lava)
            end = []
            for r in np.arange(4.5, 40, 0.5):
                aa = a + np.sin(r * 0.33 + i * 2) * 0.12 * min(1, (r - 4) / 6)
                px, pz = ox + r * np.cos(aa), oz + r * np.sin(aa)
                u, v = int(round(px)), int(round(pz))
                if not self.ground(u, T - 1, v):
                    break
                ys = np.flatnonzero(w.cells[T - 1:T + 45, v, u] != AIR)
                surface = T - 1 + int(ys[-1])
                h = max(T - 1, min(h, surface - 1))
                half = wide
                for x in range(int(px - half), int(px + half) + 2):
                    for z in range(int(pz - half), int(pz + half) + 2):
                        if np.hypot(x - px, z - pz) <= half and (x, z) not in lake and (x, z) not in channel and self.ground(x, T - 2, z):
                            channel[x, z] = h
                            end.append((x, z, h))
            self.falls.append(("volcano", deg, wide * 2, [(x, hh, z) for x, z, hh in end if hh == T - 1]))
        for (x, z), h in channel.items():
            for yy in range(h + 1, T + 45):
                w.set(x, yy, z, "air")
            w.set(x, h, z, "air")
            for yy in range(T - 2, h):
                if yy == h - 1 or w.get(x, yy, z) == "air":
                    w.set(x, yy, z, "magma_block" if grain((x, yy, z), 33) < 0.3 else "blackstone")
            self.lava.append((x, h, z))
            self.keep_lava[z, x] = True
        for (x, z), h in channel.items():
            for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)):
                u, v = x + i, z + j
                if (u, v) in channel or (u, v) in lake or not self.ground(u, T - 2, v):
                    continue
                for yy in range(T - 1, h + 2):
                    if w.get(u, yy, v) == "air" or (yy == h + 1 and h < T + 2):
                        w.set(u, yy, v, "blackstone" if grain((u, yy, v), 34) < 0.5 else "basalt[axis=y]")
        self.keep |= np.hypot(*np.meshgrid(np.arange(X) - ox, np.arange(Z) - oz)) < 21
        # Columns of basalt on the skirt, clear of the streams.
        rng = np.random.default_rng(17)
        for _ in range(70):
            a, r = rng.uniform(0, 6.28), rng.uniform(19, 27)
            u, v = int(cx + r * np.cos(a)), int(cz + r * np.sin(a))
            top = int(rng.integers(2, 7))
            for du, dv, less in ((0, 0, 0), (1, 0, 2), (0, 1, 1)):
                x, z = u + du, v + dv
                if self.masks["volcano"][T, z, x] and not self.keep_lava[z - 2:z + 3, x - 2:x + 3].any():
                    for yy in range(T + 1, T + 1 + max(1, top - less)):
                        if w.get(x, yy, z) == "air":
                            w.set(x, yy, z, "polished_basalt[axis=y]" if yy == T + top - less else "basalt[axis=y]")
        # Ash and embers around.
        where, p = w.near((cx - 36, T, cz - 36), (cx + 36, T, cz + 36))
        m = self.masks["volcano"][where] & (w.cells[where] != AIR)
        w.ramp(where, m, noise(p, 6, 12), ["blackstone", "basalt", "gravel", "tuff", "coarse_dirt"], rough=0.15)


def build():
    s = Scene()
    w = s.w
    for i, name in enumerate(ISLES):
        s.island(name, 20 + i * 11)
    w.stage("rock")

    for i, name in enumerate(ISLES):
        if name not in ("volcano", "ember"):
            s.soil(name, 300 + i)

    where, p = w.near((170, 82, 58), (222, 82, 110))
    m = s.masks["ember"][where]
    w.ramp(where, m, noise(p, 5, 13), ["blackstone", "blackstone", "basalt", "tuff", "blackstone", "magma_block"], rough=0.12)

    # ---- river beds ----
    px, PT, pz = 100, 148, 92
    ring = [(px + 25 * np.cos(a), pz - 4 + 25 * np.sin(a)) for a in np.linspace(0, 2 * np.pi, 120)]
    s.river(PT, ring, 3.6)
    for deg, wide, bend in ((54, 9, 5), (93, 6, -6), (126, 8, 6), (-52, 4, -4), (250, 4, 4), (72, 1.4, 3)):
        a = np.radians(deg)
        p0 = (px + 25 * np.cos(a), pz - 4 + 25 * np.sin(a))
        p1 = (px + 36 * np.cos(a) - bend * 0.5 * np.sin(a), pz - 2 + 36 * np.sin(a) + bend * 0.5 * np.cos(a))
        p2 = (px + 46 * np.cos(a), pz + 46 * np.sin(a))
        p3 = (px + 64 * np.cos(a), pz + 64 * np.sin(a))
        first = len(s.water)
        s.river(PT, [p0, p1, p2, p3], wide)
        s.falls.append(("palace", deg, wide, s.water[first:]))

    for deg, wide in ((42, 8), (108, 5), (175, 3)):
        s.out("crown", deg, wide, start=5, bend=4)
    crown = ISLES["crown"]
    s.disc(crown[0], crown[2], crown[1], crown[1], 7, "air")
    s.river(crown[1], [(crown[0] - 1, crown[2]), (crown[0] + 1, crown[2])], 13)

    for deg, wide in ((112, 5), (30, 1.4)):
        s.out("spring", deg, wide, start=0, bend=2)
    s.river(210, [(127, 40), (129, 40)], 8)

    for deg, wide in ((48, 8), (112, 6), (170, 3), (80, 1.4)):
        s.out("elder", deg, wide, start=14, bend=5)
    ex, ET, ez = 40, 112, 152
    s.river(ET, [(ex + 13 * np.cos(a), ez + 13 * np.sin(a)) for a in np.linspace(-0.4, 3.6, 60)], 3)

    for deg, wide in ((58, 8), (105, 5), (8, 5), (-30, 1.4)):
        s.out("terraces", deg, wide, start=18, bend=3)
    s.out("hermit", 66, 4, start=2, bend=2)
    s.river(70, [(31, 83), (37, 85)], 8)
    s.out("pebble", 80, 3, start=1, bend=2)
    s.river(84, [(148, 196), (152, 196)], 7)

    # The lagoon: a wide irregular pool with islets.
    lx, LT, lz = 110, 56, 136
    where, p = w.near((lx - 60, LT, lz - 60), (lx + 60, LT, lz + 60))
    d = np.hypot(p[0] - lx, (p[2] - lz) * 1.05) + (noise(p, 14, 77) - 0.5) * 22
    islet = np.zeros(d.shape, bool)
    for ix, iz, ir in ((98, 146, 9), (130, 126, 6), (112, 164, 4)):
        islet |= np.hypot(p[0] - ix, p[2] - iz) + (noise(p, 5, 78) - 0.5) * 6 < ir
    pool = (d < 36) & ~islet & s.masks["lagoon"][where] & s.masks["lagoon"][LT - 1][where[1], where[2]][None]
    for _, zz, xx in zip(*np.nonzero(pool)):
        x, z = xx + where[2].start, zz + where[1].start
        depth = 1
        for k in range(depth):
            w.set(x, LT - k, z, "air")
            s.water.append((int(x), LT - k, int(z)))
        g = grain((x, 0, z), 31)
        glow = noise((np.array(x), np.array(0), np.array(z)), 8, 32) + (g - 0.5) * 0.3
        w.set(x, LT - depth, z, "sea_lantern" if glow > 0.48 else "verdant_froglight" if glow > 0.4 else
              "prismarine_bricks" if glow > 0.32 else "prismarine")
        s.keep[z, x] = True
    beach = (d >= 36) & (d < 39) & s.masks["lagoon"][where]
    w.put(where, beach, [(3, "sand"), (1, "mossy_cobblestone"), (1, "moss_block")], seed=5)
    for deg, wide in ((38, 7), (104, 6), (163, 4), (-14, 4)):
        a = np.radians(deg)
        first = len(s.water)
        s.river(LT, [(lx + 32 * np.cos(a), lz + 32 * np.sin(a)), (lx + 47 * np.cos(a + 0.05), lz + 47 * np.sin(a + 0.05)), (lx + 72 * np.cos(a), lz + 72 * np.sin(a))], wide)
        s.falls.append(("lagoon", deg, wide, s.water[first:]))

    s.shape_lips()
    s.clear_lips(s.water)
    s.cascades(s.falls)
    w.stage("ground")

    s.palace()
    s.pavilion(124, 210, 34, 5, 6)
    s.terraces()
    s.pavilion(34, 70, 78, 5, 6)
    s.crystal_spire(98, 56, 152)
    s.arcade(170, 122, 109, 22, 190, 290, 6, 8, broken=(1,))
    w.stage("palace")

    s.bridge((64, 148, 108), [(51, 127)], (60, 112, 148))
    s.bridge((134, 148, 110), [(155, 119)], (149, 108, 139))
    s.bridge((138, 148, 76), [], (157, 163, 63), sag=0.4)
    s.bridge((70, 148, 68), [(76, 48), (62, 41)], (52, 186, 66))
    s.bridge((46, 112, 134), [(62, 112)], (40, 70, 91))
    s.bridge((166, 108, 106), [(186, 101)], (195, 82, 88))
    w.stage("bridges")

    water_falls = len(s.falls)
    s.volcano()
    s.clear_lips(s.lava)
    s.cascades(s.falls[water_falls:], "lava")
    w.stage("volcano")

    # Below each fall a basin.
    s.catch(s.water, "water")
    s.catch(s.lava, "lava")
    print(f"dribbles plugged: {s.plug_dribbles()}", file=sys.stderr)

    s.tree(30, 186, 68, 30, "cherry", 3, lean=(-3, -2), limbs=6)
    s.tree(30, 112, 146, 40, "green", 5, lean=(-4, 4), limbs=7, spread=1.05)
    s.tree(52, 112, 164, 17, "cherry", 6, lean=(3, 3))
    s.tree(128, 57, 126, 13, "cherry", 7, lean=(-2, 2), limbs=5)
    s.tree(146, 56, 150, 9, "cherry", 8, limbs=4)
    s.tree(68, 148, 104, 18, "cherry", 9, lean=(-3, 2))
    s.tree(130, 148, 66, 20, "green", 10, lean=(3, -2))
    s.tree(70, 148, 62, 24, "deep", 11, lean=(-2, -3), limbs=6)
    s.tree(122, 148, 114, 13, "cherry", 12)
    s.tree(194, 108, 130, 17, "cherry", 13, lean=(3, 1))
    s.tree(146, 108, 144, 11, "green", 14, lean=(-2, 2))
    s.tree(70, 56, 120, 18, "deep", 15, lean=(-3, -1))
    s.tree(140, 56, 160, 15, "green", 16, lean=(2, 2))
    s.tree(27, 70, 90, 13, "green", 17, lean=(-3, 0))
    s.tree(147, 84, 192, 12, "cherry", 18)
    s.tree(122, 210, 46, 9, "cherry", 19, limbs=4)
    for i, name in enumerate(ISLES):
        if name not in ("volcano", "ember"):
            s.plants(name, 500 + i)
    for x, y, z in s.water:
        if y == 56 and grain((x, y, z), 81) < 0.035 and w.get(x, y + 1, z) == "air" and (x - 110) ** 2 + (z - 136) ** 2 < 900:
            w.set(x, y + 1, z, "lily_pad")
    for i, name in enumerate(ISLES):
        s.hang(name, 700 + i)
    w.stage("trees")

    for i, name in enumerate(ISLES):
        if name not in ("volcano", "ember"):
            s.crystals(name, 900 + i)
    w.stage("crystals")

    s.light_lips()
    edges = len(s.lips(s.water)), len(s.lips(s.lava))
    s.dam()
    w.flow(s.water, "water")
    w.stage("water")
    w.flow(s.lava, "lava")
    print(f"dry ledges taken away: {s.drop_dry()} of {len(s.ledges)}", file=sys.stderr)
    s.lamps()
    w.stage("lava")
    print(f"springs that run over an edge: {edges[0]} water, {edges[1]} lava", file=sys.stderr)
    return w


SHOTS = {
    "hero": ["--from", "190,200,436", "--to", "109,108,104", "--fov", "41", "--time", "day"],
    "dusk": ["--from", "312,205,348", "--to", "108,116,108", "--fov", "40", "--time", "dusk"],
    "close": ["--from", "170,178,210", "--to", "100,158,86", "--fov", "52", "--time", "day"],
    "night": ["--from", "190,150,420", "--to", "109,116,104", "--fov", "39", "--time", "night"],
    "lagoon": ["--from", "66,116,238", "--to", "110,56,136", "--fov", "55", "--time", "dusk"],
    "volcano": ["--from", "226,208,128", "--to", "178,166,56", "--fov", "55", "--time", "dusk"],
}

if __name__ == "__main__":
    build().save(sys.argv[1])
