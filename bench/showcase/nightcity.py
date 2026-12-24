"""A floating harbour city at night: canals, tall ships, steep roofs, pagodas, a lighthouse and a great arcane spire.
Warm lamps in the streets, cold light on the spire, and waterfalls off the edge of the island."""
import math
import sys

import numpy as np

import voxel as v

X, Y, Z = 224, 288, 224
CX, CZ = 112, 106          # the spire
WL = 39                    # top block of the sea
BED = 33                   # top block of the seabed
QUAY = 40                  # top block of the lowest ground

PI = math.pi


class City:
    def __init__(self):
        self.w = v.World(X, Y, Z)
        self.rng = np.random.default_rng(7)
        gz, gx = np.mgrid[0:Z, 0:X]
        self.gx, self.gz = gx, gz
        self.plan()

    def s(self, x, y, z, name):
        self.w.set(x, y, z, name)

    def air(self, x, y, z):
        return 0 <= x < X and 0 <= y < Y and 0 <= z < Z and self.w.cells[y, z, x] == 0

    def r(self, a, b):
        return int(self.rng.integers(a, b + 1))

    def pick(self, items):
        return items[int(self.rng.integers(len(items)))]

    # ---------------------------------------------------------------- the plan

    def plan(self):
        gx, gz = self.gx, self.gz
        zero = np.zeros_like(gx)
        th = np.arctan2(gz - 112, gx - 112)
        ring = (np.cos(th) * 40, zero, np.sin(th) * 40)
        R = 101 + 16 * (v.noise(ring, 17, 3) - 0.5) + 6 * (v.noise(ring, 6, 4) - 0.5)
        # A squarish circle fills the box better.
        sq = ((np.abs(gx - 112) ** 3.2 + np.abs(gz - 112) ** 3.2) ** (1 / 3.2))
        self.d = np.minimum(R - sq, np.minimum(np.minimum(gx - 2, 221 - gx), np.minimum(gz - 2, 221 - gz)))
        wob = (v.noise((gx, zero, gz), 14, 5) - 0.5) * 12
        dc = np.hypot(gx - CX, gz - CZ)
        north = (gz + wob < 108) & (dc + wob * 0.4 > 40)
        west = (gx + wob < 50) & (gz + wob < 164)
        east = (gx + wob > 174) & (gz + wob < 168)
        islet = dc < 27
        lh = np.hypot(gx - 40, gz - 181) + wob * 0.5 < 19
        se = np.hypot(gx - 180, gz - 175) + wob * 0.5 < 20
        land = (north | west | east | islet | lh | se) & (self.d > 0)
        sea = (self.d > 0) & ~land

        # Steps from the water, for the terraces.
        dw = np.where(sea, 0, 99)
        for _ in range(70):
            p = np.pad(dw, 1, constant_values=99)
            near = np.minimum.reduce([p[:-2, 1:-1], p[2:, 1:-1], p[1:-1, :-2], p[1:-1, 2:]]) + 1
            dw = np.minimum(dw, near)
        back = np.clip((110 - gz) / 40, 0, 1)
        rise = np.clip((dw - 12) * (0.55 + 0.55 * back), 0, 16 + 28 * back)
        rise += (v.noise((gx, zero, gz), 22, 9) - 0.5) * 8 * (rise > 0)
        h = QUAY + (np.clip(rise, 0, 60) // 4).astype(int) * 4
        h[islet] = QUAY
        h[lh] = 44 + (np.clip(19 - np.hypot(gx - 40, gz - 181), 0, 8)[lh] // 3 * 3).astype(int)
        h[se] = QUAY + 4 * (np.hypot(gx - 180, gz - 175)[se] < 14)
        h = np.where(land, h, -1)

        # Canals.
        canal = np.zeros_like(land)
        self.canals = []
        for ang, length in ((-90, 62), (-137, 78), (-43, 78), (178, 90), (3, 90)):
            a = math.radians(ang)
            ux, uz = math.cos(a), math.sin(a)
            t = (gx - CX) * ux + (gz - CZ) * uz
            off = -(gx - CX) * uz + (gz - CZ) * ux + np.sin(t / 11.0) * 2.5
            m = (np.abs(off) <= 3.2) & (t > 28) & (t < length) & land & (h <= QUAY + 8) & ~islet
            canal |= m
            self.canals.append((ux, uz, m, t))
        h[canal] = -1
        self.land = land & ~canal
        self.sea = sea | canal
        self.canal = canal
        self.h = h
        self.occ = ~self.land.copy()
        self.occ |= self.d < 3
        self.paved = np.zeros_like(land)

        self.streets = [
            # The market street behind the ring canal, the two quays and lanes up the hill.
            [(52, 100), (60, 80), (76, 66), (96, 59), (112, 57), (130, 59), (148, 66), (164, 80), (172, 100)],
            [(14, 66), (40, 58), (70, 44), (112, 36), (154, 44), (184, 58), (210, 70)],
            [(38, 150), (40, 130), (38, 108), (34, 90), (30, 70)],
            [(184, 156), (184, 130), (186, 108), (190, 90), (196, 70)],
            [(88, 58), (86, 40), (84, 22)],
            [(138, 58), (142, 40), (140, 20)],
            [(16, 120), (44, 120)],
            [(178, 124), (210, 122)],
        ]

    # ---------------------------------------------------------------- ground

    def rock(self):
        w = self.w
        gx, gz = self.gx, self.gz
        zero = np.zeros_like(gx)
        n1 = v.noise((gx, zero, gz), 12, 11)
        n2 = v.noise((gx, zero, gz), 5, 12)
        spike = np.clip(v.noise((gx, zero, gz), 9, 13) - 0.55, 0, 1) * 55
        depth = np.minimum(24, self.d * 0.8) + (n1 - 0.5) * 16 + (n2 - 0.5) * 8 + spike * np.clip(self.d / 14, 0, 1)
        bottom = np.clip(BED - depth, 2, BED - 1).astype(int)
        self.bottom = np.where(self.d > 0, bottom, 999)
        where, p = w.near((0, 0, 0), (X - 1, BED, Z - 1))
        x, y, z = p
        inside = (self.d[z, x] > 0) & (y >= bottom[z, x])
        value = y / 36.0 + (v.noise((x, y * 2, z), 7, 14) - 0.5) * 0.5
        w.ramp(where, inside, value, ["deepslate", "deepslate", "tuff", "cobbled_deepslate", "tuff", "andesite", "stone", "stone"], rough=0.07, seed=1)
        # Ores of light in the underside.
        g = v.grain((x, y, z), 41)
        surf = inside & (y - bottom[z, x] < 3) & (self.d[z, x] > 6)
        w.put(where, surf & (g > 0.985), "amethyst_block")
        w.put(where, surf & (g > 0.9965), "sea_lantern")

    def water_and_quays(self):
        w = self.w
        where, p = w.near((0, BED - 3, 0), (X - 1, 90, Z - 1))
        x, y, z = p
        sea = self.sea[z, x]
        w.put(where, sea & (y > BED) & (y <= WL), "water")
        w.put(where, sea & (y == BED), [(5, "gravel"), (3, "sand"), (2, "prismarine")], seed=3)
        h = self.h[z, x]
        land = self.land[z, x]
        w.put(where, land & (y > BED - 1) & (y <= h), [(6, "stone_bricks"), (2, "cracked_stone_bricks"), (2, "andesite"), (1, "mossy_stone_bricks")], seed=4)
        w.put(where, land & (y == h), [(5, "stone_bricks"), (3, "andesite"), (2, "cobblestone"), (1, "gravel")], seed=5)
        # A darker band at the foot, and a lighter lip on top of every wall.
        edge = self.edge_of_land()
        w.put(where, edge[z, x] & land & (y >= BED) & (y <= WL - 1), [(2, "deepslate_bricks"), (1, "mossy_stone_bricks")], seed=6)
        w.put(where, edge[z, x] & land & (y == h), "smooth_stone")
        # Reef round the rim holds the sea.
        rim = (self.d > 0) & (self.d <= 2.6) & self.sea
        self.notch = np.zeros_like(rim)
        th = np.degrees(np.arctan2(self.gz - 112, self.gx - 112))
        for a, half in ((66, 2.6), (74, 1.0), (92, 1.8), (113, 1.0), (120, 2.2), (45, 1.4), (140, 1.6)):
            self.notch |= (np.abs(th - a) < half) & rim
        top = WL - 1 + (v.grain((self.gx, self.gz, self.gx), 8) * 2.6).astype(int)
        r = rim[z, x] & (y >= BED) & (y <= top[z, x]) & ~self.notch[z, x]
        w.put(where, r, [(3, "andesite"), (3, "stone"), (2, "mossy_cobblestone"), (2, "tuff")], seed=9)
        # Lamps in the quay walls, just under the water.
        cand = np.argwhere(edge)
        self.rng.shuffle(cand)
        chosen = []
        for zz, xx in cand:
            if all(abs(xx - a) + abs(zz - b) > 5 for a, b in chosen):
                chosen.append((int(xx), int(zz)))
        for xx, zz in chosen:
            cold = math.hypot(xx - CX, zz - CZ) < 46
            self.s(xx, WL - 1, zz, "sea_lantern" if cold else "shroomlight")
            self.s(xx, int(self.h[zz, xx]), zz, "shroomlight")
            self.s(xx, WL + 1, zz, "stone_brick_wall")
            self.s(xx, WL + 2, zz, "lantern")
            if self.h[zz, xx] != QUAY:
                self.s(xx, WL + 1, zz, "stone_bricks")
        # Lamps on the seabed, far from each other: pools of light in the bay.
        for _ in range(130):
            xx, zz = self.r(8, 215), self.r(8, 215)
            if self.sea[zz, xx] and self.d[zz, xx] > 5:
                cold = math.hypot(xx - CX, zz - CZ) < 50
                self.s(xx, BED + 1, zz, "sea_lantern" if cold else "ochre_froglight")

    def crags(self):
        """Breaks the outer walls of the island into rock, with a parapet on top."""
        w = self.w
        where, p = w.near((0, 0, 0), (X - 1, 90, Z - 1))
        x, y, z = p
        d = self.d[z, x]
        h = self.h[z, x]
        outer = (d > 0) & (d < 10) & self.land[z, x] & (y < h - 2)
        part = w.cells[where]
        rough = v.noise((x, y * 0.35, z), 7, 90) * 9 + v.noise((x, y, z), 3, 91) * 3 - 3
        taper = np.clip((h - y) / 22.0, 0, 1) * 4
        rock = outer & (part != 0)
        value = y / 64.0 + (v.noise((x, y * 3, z), 6, 92) - 0.5) * 0.5
        w.ramp(where, rock, value, ["deepslate", "tuff", "cobbled_deepslate", "tuff", "andesite", "stone", "andesite", "stone"], rough=0.07, seed=93)
        part[rock & (d < rough + taper - 1.5) & (y > BED - 8)] = 0
        g = v.grain((x, y, z), 94)
        w.put(where, outer & (part != 0) & (y > BED) & (g > 0.996) & (d < 5), "sea_lantern")
        edge = (d > 0) & (d <= 1.6) & self.land[z, x]
        w.put(where, edge & (y == h + 1), "stone_brick_wall", only="air")
        w.put(where, edge & (y == h + 2) & (((x + z) % 7) == 0), "lantern", only="air")

    def edge_of_land(self):
        s = np.pad(self.sea, 1)
        return self.land & (s[:-2, 1:-1] | s[2:, 1:-1] | s[1:-1, :-2] | s[1:-1, 2:])

    # ---------------------------------------------------------------- streets

    def street_points(self, pts, step=1.0):
        out = []
        for (ax, az), (bx, bz) in zip(pts, pts[1:]):
            n = max(1, int(math.hypot(bx - ax, bz - az) / step))
            for i in range(n):
                t = i / n
                out.append((ax + (bx - ax) * t, az + (bz - az) * t, bx - ax, bz - az))
        return out

    def pave(self):
        for pts in self.streets:
            for x, z, _, _ in self.street_points(pts, 0.5):
                for dx in range(-3, 4):
                    for dz in range(-3, 4):
                        a, b = int(x) + dx, int(z) + dz
                        if 0 <= a < X and 0 <= b < Z and self.land[b, a] and dx * dx + dz * dz <= 7:
                            self.paved[b, a] = True
                            self.occ[b, a] = True
        for b, a in np.argwhere(self.paved):
            g = v.grain((a, 0, b), 21)
            name = "polished_andesite" if g < 0.45 else "bricks" if g < 0.6 else "stone_bricks" if g < 0.85 else "cobblestone"
            self.s(int(a), int(self.h[b, a]), int(b), name)

    def keep_out(self):
        """Ground that the big buildings take."""
        gx, gz = self.gx, self.gz
        self.occ |= np.hypot(gx - CX, gz - CZ) < 29
        for px, pz, size, _ in PAGODAS:
            self.occ |= (np.abs(gx - px) <= size + 4) & (np.abs(gz - pz) <= size + 4)
        self.occ |= np.hypot(gx - 40, gz - 181) < 17

    # ---------------------------------------------------------------- houses

    def houses(self):
        spots = []
        # First along the streets, then wherever room is left, lowest ground first.
        for pts in self.streets:
            line = self.street_points(pts, 1.0)
            for i in range(0, len(line), 3):
                x, z, dx, dz = line[i]
                n = math.hypot(dx, dz)
                for side in (-1, 1):
                    spots.append((x - dz / n * side * 8, z + dx / n * side * 8))
        for p in spots:
            self.try_house(int(p[0]), int(p[1]))
        for _ in range(9000):
            self.try_house(self.r(6, 217), self.r(6, 217))
        for _ in range(9000):
            self.try_house(self.r(6, 217), self.r(6, 217), small=True)

    def try_house(self, cx, cz, small=False):
        if small:
            wx, wz = self.pick([4, 5]), self.pick([4, 5])
        else:
            a, b = self.pick([5, 7, 7]), self.pick([7, 8, 9, 10])
            wx, wz = (a, b) if self.rng.random() < 0.5 else (b, a)
        x0, z0 = cx - wx // 2, cz - wz // 2
        x1, z1 = x0 + wx - 1, z0 + wz - 1
        if x0 < 3 or z0 < 3 or x1 > X - 4 or z1 > Z - 4:
            return
        if self.occ[z0 - 1:z1 + 2, x0 - 1:x1 + 2].any():
            if self.occ[z0:z1 + 1, x0:x1 + 1].any() or not small:
                return
        hs = self.h[z0:z1 + 1, x0:x1 + 1]
        base = int(hs.max())
        if base - int(hs.min()) > 8:
            return
        self.occ[z0:z1 + 1, x0:x1 + 1] = True
        self.house(x0, z0, x1, z1, base, small)

    def house(self, x0, z0, x1, z1, base, small):
        w = self.w
        wall = self.pick(["white_terracotta", "white_terracotta", "calcite", "calcite", "smooth_sandstone", "smooth_sandstone", "diorite", "terracotta", "bricks", "orange_terracotta", "stripped_oak_wood"])
        wood = self.pick(["dark_oak", "dark_oak", "spruce"])
        roof = self.pick(["deepslate_tile", "deepslate_tile", "dark_prismarine", "dark_prismarine", "mangrove", "nether_brick", "waxed_oxidized_cut_copper", "spruce"])
        # Taller by the water and at the back.
        floors = 1 if small else self.pick([2, 2, 2, 3, 3, 4])
        if base > QUAY + 16:
            floors = min(floors, 3)
        fh = 4
        # Foundation.
        for x in range(x0, x1 + 1):
            for z in range(z0, z1 + 1):
                for y in range(int(self.h[z, x]) + 1, base + 1):
                    self.s(x, y, z, "cobblestone" if y < base else "stone_bricks")
        y = base + 1
        top = y + floors * fh
        for yy in range(y, top):
            level = (yy - y) % fh
            floor = (yy - y) // fh
            for x in range(x0, x1 + 1):
                for z in range(z0, z1 + 1):
                    ex, ez = x in (x0, x1), z in (z0, z1)
                    if not (ex or ez):
                        continue
                    if ex and ez:
                        name = f"{wood}_log"
                    elif level == fh - 1:
                        name = f"stripped_{wood}_log[axis={'x' if ez else 'z'}]"
                    elif floor == 0 and level == 0:
                        name = "stone_bricks"
                    else:
                        name = wall
                    self.s(x, yy, z, name)
        # Windows.
        faces = (("north", [(x, z0) for x in range(x0 + 1, x1)], 0, -1), ("south", [(x, z1) for x in range(x0 + 1, x1)], 0, 1),
                 ("west", [(x0, z) for z in range(z0 + 1, z1)], -1, 0), ("east", [(x1, z) for z in range(z0 + 1, z1)], 1, 0))
        door_face = self.pick([1, 1, 2, 3])
        for fi, (face, cells, ox, oz) in enumerate(faces):
            n = len(cells)
            cols = list(range(n % 2 == 0 and 0 or 0, n, 2)) if n % 2 else [1, n - 2]
            if n % 2 and n >= 5:
                cols = list(range(0, n, 2))
            elif n % 2:
                cols = [n // 2]
            for f in range(floors):
                for c in cols:
                    x, z = cells[c]
                    if not self.air(x + ox, y + f * fh + 1, z + oz):
                        continue
                    lit = self.rng.random()
                    glass = ("redstone_lamp[lit=true]" if lit < 0.16 else "shroomlight" if lit < 0.60 else
                             "ochre_froglight" if lit < 0.91 else "black_stained_glass")
                    self.s(x, y + f * fh + 1, z, glass)
                    if wood == "spruce" or f == floors - 1:
                        self.s(x, y + f * fh + 2, z, glass)
                    else:
                        self.s(x + ox, y + f * fh + 2, z + oz, f"{wood}_slab[type=bottom]")
                    if f > 0 and self.rng.random() < 0.35 and self.air(x + ox, y + f * fh, z + oz):
                        self.s(x + ox, y + f * fh, z + oz, f"{wood}_trapdoor[half=top,facing={face}]")
            if fi == door_face:
                x, z = cells[n // 2]
                if self.air(x + ox, y, z + oz):
                    self.s(x, y, z, f"{wood}_door[half=lower,facing={face}]")
                    self.s(x, y + 2, z, "shroomlight")
                    if self.air(x + ox, y + 2, z + oz):
                        self.s(x + ox, y + 2, z + oz, f"{wood}_trapdoor[half=top,facing={face}]")
                    a, b = cells[min(n - 1, n // 2 + 1)]
                    if self.air(a + ox, y + 2, b + oz):
                        self.s(a + ox, y + 2, b + oz, f"{wood}_fence")
                        self.s(a + ox, y + 1, b + oz, "lantern[hanging=true]")
        self.shopfront(faces[door_face], y, wood, small)
        self.roof(x0, z0, x1, z1, top, roof, wall, wood)
        # Lanterns in the shade of the eaves, all round.
        for face, cells, ox, oz in faces:
            for i in range(self.r(0, 1), len(cells), 3):
                x, z = cells[i][0] + ox, cells[i][1] + oz
                if self.rng.random() < 0.75 and self.air(x, top - 1, z) and not self.air(x, top, z):
                    self.s(x, top - 1, z, "lantern[hanging=true]")

    def shopfront(self, face, y, wood, small):
        """Wide panes on the ground floor with a lamp behind, and a narrow awning."""
        side, cells, ox, oz = face
        if small:
            return
        awning = self.pick(["red", "orange", "yellow", "cyan", "white"])
        for i, (x, z) in enumerate(cells):
            if i == len(cells) // 2 or not self.air(x + ox, y + 1, z + oz):
                continue
            self.s(x, y + 1, z, "orange_stained_glass_pane" if i % 3 else "yellow_stained_glass_pane")
            self.s(x - ox, y + 1, z - oz, "shroomlight" if i % 2 else "ochre_froglight")
            if self.air(x + ox, y + 2, z + oz):
                self.s(x + ox, y + 2, z + oz, f"{wood}_trapdoor[half=top,facing={side}]" if i % 2 else f"{awning}_carpet" if False else f"{wood}_slab[type=top]")

    def roof(self, x0, z0, x1, z1, y, roof, wall, wood):
        stair = roof + "_stairs"
        slab = roof + "_slab"
        full = {"deepslate_tile": "deepslate_tiles", "dark_prismarine": "dark_prismarine", "mangrove": "mangrove_planks",
                "nether_brick": "nether_bricks", "waxed_oxidized_cut_copper": "waxed_oxidized_cut_copper",
                "spruce": "spruce_planks"}[roof]
        wx, wz = x1 - x0 + 1, z1 - z0 + 1
        along_x = wx >= wz
        a0, a1, c0, c1 = (x0, x1, z0, z1) if along_x else (z0, z1, x0, x1)

        def put(a, yy, c, name, weak=False):
            x, z = (a, c) if along_x else (c, a)
            if not weak or self.air(x, yy, z):
                self.s(x, yy, z, name)

        low, high = ("south", "north") if along_x else ("east", "west")
        lo, hi = c0 - 1, c1 + 1
        k = 0
        while lo < hi:
            for a in range(a0 - 1, a1 + 2):
                put(a, y + k, lo, f"{stair}[facing={low}]", weak=True)
                put(a, y + k, hi, f"{stair}[facing={high}]", weak=True)
            for a in (a0, a1):
                for c in range(lo + 1, hi):
                    put(a, y + k, c, wall)
            lo += 1
            hi -= 1
            k += 1
        if lo == hi:
            for a in range(a0 - 1, a1 + 2):
                put(a, y + k, lo, full)
                put(a, y + k + 1, lo, f"{slab}[type=bottom]", weak=True)
        else:
            for a in range(a0 - 1, a1 + 2):
                put(a, y + k, lo, f"{slab}[type=bottom]", weak=True)
                put(a, y + k, hi, f"{slab}[type=bottom]", weak=True)
        mid = (c0 + c1) // 2
        for a, out in ((a0, -1), (a1, 1)):
            if k >= 3:
                put(a, y + 1, mid, "shroomlight" if self.rng.random() < 0.9 else "black_stained_glass")
            put(a + out, y + k - 1, mid, f"{wood}_fence", weak=True)
        # A chimney.
        if self.rng.random() < 0.6 and a1 - a0 > 3:
            a = self.r(a0 + 1, a1 - 1)
            c = c0 + 1
            for yy in range(y, y + k + 2):
                put(a, yy, c, "bricks")
            put(a, y + k + 2, c, "flower_pot")
        # A lantern under one corner of the eaves.
        if self.rng.random() < 0.5:
            a, c = self.pick([a0 - 1, a1 + 1]), self.pick([c0 - 1, c1 + 1])
            x, z = (a, c) if along_x else (c, a)
            if self.air(x, y - 1, z):
                self.s(x, y - 1, z, "lantern[hanging=true]")

    def terraces(self):
        """Flights of stairs up the terrace walls, lamps on brackets below the edges and posts on top."""
        ways = ((1, 0, "east"), (-1, 0, "west"), (0, 1, "south"), (0, -1, "north"))
        flights, brackets, posts = [], [], []

        def far(found, x, z, gap):
            return all(abs(x - a) + abs(z - b) >= gap for a, b in found)

        cells = [(x, z) for z in range(8, Z - 8) for x in range(8, X - 8) if self.land[z, x]]
        self.rng.shuffle(cells)
        for x, z in cells:
            y = int(self.h[z, x])
            for dx, dz, face in ways:
                up = int(self.h[z + dz, x + dx]) if self.land[z + dz, x + dx] else -1
                if up < y + 4:
                    continue
                # A flight that runs along the foot of the wall.
                ax, az = abs(dz), abs(dx)
                run = [(x + ax * i, z + az * i) for i in range(5)]
                if (far(flights, x, z, 14) and all(self.h[b, a] == y and self.h[b + dz, a + dx] == up and self.air(a, y + 1, b)
                        and self.air(a, y + 2, b) and self.air(a, y + 3, b) for a, b in run[:4]) and up == y + 4):
                    flights.append((x, z))
                    along = "east" if ax else "south"
                    for i, (a, b) in enumerate(run[:4]):
                        for yy in range(y + 1, y + 1 + i):
                            self.s(a, yy, b, "stone_bricks")
                        self.s(a, y + 1 + i, b, f"stone_brick_stairs[facing={along}]")
                    for a, b in (run[0], run[3]):
                        a, b = a - dx, b - dz
                        if 0 <= a < X and self.land[b, a] and self.h[b, a] == y and self.air(a, y + 1, b):
                            self.s(a, y + 1, b, "stone_brick_wall")
                            self.s(a, y + 2, b, "stone_brick_wall")
                            self.s(a, y + 3, b, "lantern")
                elif far(brackets, x, z, 7) and self.air(x, up, z) and self.air(x, up - 1, z) and self.air(x, up - 2, z):
                    brackets.append((x, z))
                    self.s(x, up, z, "stone_brick_slab[type=top]")
                    self.s(x, up - 1, z, "lantern[hanging=true]")
                if far(posts, x + dx, z + dz, 8) and self.air(x + dx, up + 1, z + dz) and self.air(x + dx, up + 2, z + dz):
                    posts.append((x + dx, z + dz))
                    self.s(x + dx, up + 1, z + dz, "stone_brick_wall")
                    self.s(x + dx, up + 2, z + dz, "lantern")
                break

    def cellars(self):
        """Lit windows in the walls of the terraces: the hill is lived in."""
        found = []
        ways = ((0, 1, "south"), (1, 0, "east"), (-1, 0, "west"))
        cells = [(x, z) for z in range(8, Z - 8) for x in range(8, X - 8) if self.land[z, x] and self.d[z, x] > 9]
        self.rng.shuffle(cells)
        for x, z in cells:
            y = int(self.h[z, x])
            for dx, dz, face in ways:
                low = int(self.h[z + dz, x + dx]) if self.land[z + dz, x + dx] else WL
                if low > y - 4 or any(abs(x - a) + abs(z - b) < 5 for a, b in found):
                    continue
                wy = max(low + 2, y - 3)
                if not (self.air(x + dx, wy, z + dz) and self.air(x + dx, wy - 1, z + dz)) or self.air(x, wy, z):
                    continue
                found.append((x, z))
                glass = self.pick(["shroomlight", "ochre_froglight", "shroomlight", "redstone_lamp[lit=true]"])
                self.s(x, wy, z, glass)
                self.s(x, wy - 1, z, glass)
                if self.air(x + dx, wy + 1, z + dz):
                    self.s(x + dx, wy + 1, z + dz, "stone_brick_slab[type=top]")
                break

    # ---------------------------------------------------------------- the life of the streets

    def street_life(self):
        for si, pts in enumerate(self.streets):
            line = self.street_points(pts, 1.0)
            for i in range(3, len(line) - 1, 6):
                x, z, dx, dz = line[i]
                x, z = int(round(x)), int(round(z))
                across_x = abs(dz) >= abs(dx)
                ends = [(x - 4, z), (x + 4, z)] if across_x else [(x, z - 4), (x, z + 4)]
                if not all(0 <= a < X and 0 <= b < Z and self.land[b, a] for a, b in ends + [(x, z)]):
                    continue
                y = int(max(self.h[b, a] for a, b in ends + [(x, z)]))
                if si < 2 or si > 5 or i % 12 == 3:
                    for a, b in ends:
                        for yy in range(int(self.h[b, a]) + 1, y + 7):
                            if self.air(a, yy, b):
                                self.s(a, yy, b, "dark_oak_fence")
                    for t in range(-3, 4):
                        a, b = (x + t, z) if across_x else (x, z + t)
                        if self.air(a, y + 6, b):
                            self.s(a, y + 6, b, f"iron_chain[axis={'x' if across_x else 'z'}]")
                        if t % 2 == 0 and self.air(a, y + 5, b):
                            if t == 0 and si < 2:
                                self.s(a, y + 5, b, "shroomlight")
                                self.s(a, y + 4, b, "spruce_trapdoor[half=top]")
                            else:
                                self.s(a, y + 5, b, "lantern[hanging=true]")
                # A stall under an awning.
                if si < 4 and i % 12 == 9:
                    a, b = (x - 3, z) if across_x else (x, z - 3)
                    yy = int(self.h[b, a]) + 1
                    colour = self.pick(["red", "orange", "yellow", "cyan", "purple"])
                    for t in range(-1, 2):
                        p, q = (a, b + t) if across_x else (a + t, b)
                        if self.air(p, yy, q):
                            self.s(p, yy, q, self.pick(["barrel", "melon", "pumpkin", "hay_block"]))
                        if self.air(p, yy + 3, q):
                            self.s(p, yy + 3, q, f"{colour if t else 'white'}_wool")

    def trees(self):
        count = 0
        for _ in range(16000):
            x, z = self.r(5, 218), self.r(5, 218)
            if self.occ[z - 2:z + 3, x - 2:x + 3].any():
                continue
            self.occ[z - 1:z + 2, x - 1:x + 2] = True
            y = int(self.h[z, x]) + 1
            pink = math.hypot(x - 180, z - 175) < 26 or math.hypot(x - 196, z - 88) < 22 or self.rng.random() < 0.08
            leaf = "cherry_leaves" if pink else self.pick(["spruce_leaves", "dark_oak_leaves", "azalea_leaves"])
            tall = self.r(3, 6)
            for yy in range(y, y + tall):
                self.s(x, yy, z, "cherry_log" if pink else "spruce_log")
            rad = self.r(2, 3)
            where, p = self.w.near((x - rad, y + tall - 3, z - rad), (x + rad, y + tall + rad, z + rad))
            d = v.egg(p, (x, y + tall, z), (rad + 0.3, rad * (1.5 if "spruce" in leaf else 0.9), rad + 0.3))
            self.w.put(where, (d <= 0) & (v.grain(p, 50) < 0.92), leaf + "[persistent=true]", only="air")
            count += 1
            if count > 260:
                break

    # ---------------------------------------------------------------- landmarks

    def pagoda(self, cx, cz, size, tiers):
        base = int(self.h[cz, cx])
        if base < 0:
            base = QUAY
        w = self.w
        for y in range(BED, base + 3):
            for x in range(cx - size - 2, cx + size + 3):
                for z in range(cz - size - 2, cz + size + 3):
                    rim = max(abs(x - cx), abs(z - cz)) == size + 2
                    if y <= base and self.d[z, x] <= 0:
                        continue
                    self.s(x, y, z, "polished_andesite" if y == base + 2 else "stone_bricks")
                    if y == base + 2 and rim and (x + z) % 3 == 0:
                        self.s(x, y + 1, z, "stone_brick_wall")
                        if (x + z) % 2 == 0:
                            self.s(x, y + 2, z, "lantern")
        y = base + 3
        s = size - 1
        for yy in range(y, y + tiers * 7 + 4):
            self.s(cx, yy, cz, "stripped_dark_oak_log")
            if yy - y >= tiers * 6:
                break
        for t in range(tiers):
            tall = 6 if t == 0 else 5
            for yy in range(y, y + tall):
                for x in range(cx - s, cx + s + 1):
                    for z in range(cz - s, cz + s + 1):
                        ax, az = abs(x - cx), abs(z - cz)
                        if max(ax, az) != s:
                            continue
                        if ax == s and az == s or (min(ax, az) == s - 3 and s >= 5):
                            name = "stripped_dark_oak_log"
                        elif yy == y + tall - 1:
                            name = "dark_oak_planks"
                        elif min(ax, az) <= max(1, s - 4) and y + 1 <= yy <= y + 3:
                            name = "shroomlight" if (ax + az + yy) % 2 == 0 else "redstone_lamp[lit=true]"
                            if yy == y + 3 or min(ax, az) == 0:
                                name = "stripped_dark_oak_log" if min(ax, az) == 0 else "dark_oak_planks"
                        else:
                            name = "red_terracotta" if yy > y else "dark_oak_planks"
                        self.s(x, yy, z, name)
            y += tall
            # A floor that holds the roof and the tier above.
            for x in range(cx - s - 2, cx + s + 3):
                for z in range(cz - s - 2, cz + s + 3):
                    if self.air(x, y, z):
                        self.s(x, y, z, "dark_oak_planks")
            # The roof: a wide flat skirt, then steeper, with corners that lift.
            for k, rad in enumerate((s + 4, s + 3, s + 2, s + 1, s)):
                if k >= 3 and t < tiers - 1:
                    break
                yk = y + (0, 0, 1, 1, 2)[k]
                for x in range(cx - rad, cx + rad + 1):
                    for z in range(cz - rad, cz + rad + 1):
                        ax, az = abs(x - cx), abs(z - cz)
                        if max(ax, az) != rad:
                            continue
                        if k in (0, 2):
                            name = "dark_prismarine_slab[type=bottom]"
                        else:
                            face = ("west" if x > cx else "east") if ax > az else ("north" if z > cz else "south")
                            name = f"dark_prismarine_stairs[facing={face}]"
                        self.s(x, yk, z, name)
                        if k == 0 and ax == az:
                            self.s(x, yk, z, "dark_prismarine")
                            self.s(x, yk + 1, z, "dark_prismarine_slab[type=bottom]")
                            dx, dz = int(np.sign(x - cx)), int(np.sign(z - cz))
                            self.s(x + dx, yk + 1, z + dz, "dark_prismarine_slab[type=bottom]")
                            self.s(x + dx, yk + 1, z, "dark_prismarine_slab[type=bottom]")
                            self.s(x + dx, yk + 2, z + dz, "end_rod[facing=up]")
                            self.s(x, yk - 1, z, "iron_chain")
                            self.s(x, yk - 2, z, "lantern[hanging=true]")
            for x in range(cx - s - 3, cx + s + 4):
                for z in range(cz - s - 3, cz + s + 4):
                    ax, az = abs(x - cx), abs(z - cz)
                    if max(ax, az) == s + 3 and min(ax, az) % 3 == 0 and self.air(x, y - 1, z) and not self.air(x, y, z):
                        self.s(x, y - 1, z, "lantern[hanging=true]")
                    if max(ax, az) == s + 1 and min(ax, az) % 3 == 1 and self.air(x, y - 1, z) and not self.air(x, y, z):
                        self.s(x, y - 1, z, "shroomlight")
            y += 1
            s = max(2, s - 1)
        y += 2
        for i in range(3 + s):
            for x in range(cx - 1, cx + 2):
                for z in range(cz - 1, cz + 2):
                    if i == 0:
                        self.s(x, y - 1, z, "dark_prismarine")
        for i, name in enumerate(["dark_prismarine", "gold_block", "prismarine_wall", "gold_block", "iron_chain", "iron_chain", "shroomlight", "end_rod", "end_rod"]):
            self.s(cx, y + i, cz, name)

    def lighthouse(self):
        cx, cz = 40, 181
        base = int(self.h[cz, cx])
        w = self.w
        # Craggy rock under it.
        where, p = w.near((cx - 22, BED, cz - 22), (cx + 22, base + 8, cz + 22))
        d = v.drum(p, (cx, BED, cz), 19, base + 1 - BED, 10) + (v.noise(p, 5, 60) - 0.5) * 8
        ok = self.d[p[2], p[0]] > 0
        w.ramp(where, (d <= 0) & ok, (p[1] - BED) / 24, ["tuff", "andesite", "stone", "andesite", "stone"], rough=0.15, seed=61)
        tall = 74
        where, p = w.near((cx - 13, base, cz - 13), (cx + 13, base + tall + 24, cz + 13))
        x, y, z = p
        rr = np.hypot(x - cx, z - cz)
        hgt = y - base
        rad = 9.3 - 4.2 * np.clip(hgt / tall, 0, 1) ** 0.8
        shell = (rr <= rad) & (hgt >= 1) & (hgt <= tall)
        w.put(where, shell, [(5, "calcite"), (2, "diorite"), (2, "white_concrete")], seed=62)
        for lo, hi in ((16, 26), (42, 52)):
            w.put(where, shell & (hgt >= lo) & (hgt <= hi), "red_concrete")
            w.put(where, shell & ((hgt == lo) | (hgt == hi)), "red_nether_bricks")
        for band in (1, 2, 3, 15, 27, 41, 53, 68):
            w.put(where, (rr <= rad + 0.9) & (hgt == band), "polished_deepslate")
        for i, hh in enumerate(range(8, 66, 9)):
            for k in (0, 1):
                a = i * PI / 2 + k * PI + 0.4 * 0
                for dy in (0, 1, 2):
                    r_ = 9.3 - 4.2 * ((hh + dy) / tall) ** 0.8
                    xx, zz = int(round(cx + math.cos(a) * r_ * 0.93)), int(round(cz + math.sin(a) * r_ * 0.93))
                    self.s(xx, base + hh + dy, zz, "shroomlight")
        # Gallery.
        w.put(where, (rr <= 6.5) & (hgt == tall - 1), "deepslate_tiles")
        w.put(where, (rr <= 8.6) & (hgt == tall), "polished_deepslate")
        w.put(where, (rr <= 8.6) & (rr > 7.5) & (hgt == tall + 1), "iron_bars")
        w.put(where, (rr <= 8.4) & (rr > 7.2) & (hgt == tall - 1), "polished_deepslate_slab[type=top]")
        for k in range(16):
            a = k * PI / 8
            xx, zz = int(round(cx + math.cos(a) * 8)), int(round(cz + math.sin(a) * 8))
            if self.air(xx, base + tall - 2, zz) and not self.air(xx, base + tall - 1, zz):
                self.s(xx, base + tall - 2, zz, "lantern[hanging=true]")
        # The lantern room: a great lamp behind clear panes.
        lamp = (hgt > tall) & (hgt <= tall + 10)
        ang = np.degrees(np.arctan2(z - cz, x - cx)) % 45
        w.put(where, lamp & (rr <= 5.8) & (rr > 4.7), "glass")
        w.put(where, lamp & (rr <= 6.2) & (rr > 4.7) & ((ang < 5) | (ang > 40)), "polished_blackstone_wall")
        w.put(where, lamp & (rr <= 4.0) & (hgt >= tall + 2) & (hgt <= tall + 9), "ochre_froglight")
        w.put(where, lamp & (rr <= 2.6) & (hgt >= tall + 3) & (hgt <= tall + 8), "glowstone")
        w.put(where, lamp & (rr <= 1.5) & (hgt < tall + 2), "polished_blackstone")
        for i, r_ in enumerate((7.4, 6.6, 6.0, 5.0, 3.8, 2.4, 1.2)):
            w.put(where, (rr <= r_) & (hgt == tall + 11 + i), "waxed_oxidized_cut_copper")
        for i, name in enumerate(["polished_blackstone_wall", "gold_block", "end_rod", "end_rod", "end_rod"]):
            self.s(cx, base + tall + 18 + i, cz, name)
        # Lanterns under the string courses, and lamps in the rock that light the tower from below.
        for band in (15, 27, 41, 53, 68):
            for k in range(12):
                a = k * PI / 6 + band
                r_ = 9.3 - 4.2 * (band / tall) ** 0.8 + 0.5
                xx, zz = int(round(cx + math.cos(a) * r_)), int(round(cz + math.sin(a) * r_))
                if self.air(xx, base + band - 1, zz) and not self.air(xx, base + band, zz):
                    self.s(xx, base + band - 1, zz, "lantern[hanging=true]")
        for k in range(14):
            a = k * PI / 7
            xx, zz = int(round(cx + math.cos(a) * 11.5)), int(round(cz + math.sin(a) * 11.5))
            for yy in range(base + 10, BED, -1):
                if not self.air(xx, yy, zz):
                    if self.air(xx, yy + 1, zz):
                        self.s(xx, yy, zz, "shroomlight")
                        self.s(xx, yy + 1, zz, "spruce_trapdoor[half=bottom]")
                    break

    def bridges(self):
        for ang in (-90, 180, 0, -137, -43):
            a = math.radians(ang)
            ux, uz = math.cos(a), math.sin(a)
            start = 24
            end = start
            while end < 70:
                end += 1
                x, z = int(round(CX + ux * end)), int(round(CZ + uz * end))
                if end > 30 and self.land[z, x]:
                    break
            end += 1
            span = end - start
            for i in range(span * 3 + 1):
                t = i / (span * 3)
                rise = math.sin(t * PI) * 5
                top = QUAY + int(round(rise))
                px, pz = CX + ux * (start + span * t), CZ + uz * (start + span * t)
                for off in (-3, -2, -1, 0, 1, 2, 3):
                    x, z = int(round(px - uz * off)), int(round(pz + ux * off))
                    under = top - 1 if 0.18 < t < 0.82 else WL - 4
                    if 0.45 < abs(t - 0.5) * 2 * 0.9 < 0.6:
                        under = WL - 4
                    arch = max(under, BED + 1)
                    for y in range(arch, top + 1):
                        self.s(x, y, z, "polished_blackstone_bricks" if y < top else "stone_bricks")
                    if abs(off) == 3:
                        self.s(x, top + 1, z, "stone_brick_wall")
                        if i % 9 == 4:
                            self.s(x, top + 2, z, "stone_brick_wall")
                            self.s(x, top + 3, z, "lantern")
                        if i % 9 == 8:
                            ox, oz = int(round(x - uz * np.sign(off))), int(round(z + ux * np.sign(off)))
                            if self.air(ox, top, oz) and self.air(ox, top - 1, oz):
                                self.s(ox, top, oz, "stone_brick_slab[type=top]")
                                self.s(ox, top - 1, oz, "lantern[hanging=true]")

    def piers(self):
        for x0, z0, dx, dz, n in ((48, 128, 1, 0, 20), (48, 150, 1, 0, 14), (176, 128, -1, 0, 18), (176, 150, -1, 0, 22),
                                  (58, 176, 1, 0, 16), (164, 180, -1, 0, 14)):
            # Start on the shore.
            x = x0
            while 0 < x < X - 1 and self.land[z0, x]:
                x += dx
            while 0 < x < X - 1 and not self.land[z0, x - dx]:
                x -= dx
            for i in range(n):
                a = x + dx * i
                if not (self.sea[z0, a] and self.d[z0, a] > 3):
                    break
                for b in (z0 - 1, z0, z0 + 1):
                    self.s(a, QUAY, b, "spruce_slab[type=bottom]" if b != z0 else "spruce_planks")
                if i % 5 == 4:
                    for b in (z0 - 2, z0 + 2):
                        for y in range(BED, QUAY + 2):
                            self.s(a, y, b, "spruce_log")
                        self.s(a, QUAY + 2, b, "spruce_fence")
                        self.s(a, QUAY + 3, b, "lantern")

    # ---------------------------------------------------------------- ships

    def ship(self, cx, cz, deg, length, masts, sails=True, sail="white"):
        a = math.radians(deg)
        ux, uz = math.cos(a), math.sin(a)
        half = length / 2
        beam = length * 0.14 + 1
        w = self.w
        where, p = w.near((cx - half - 6, WL - 3, cz - half - 6), (cx + half + 6, WL + 16, cz + half + 6))
        x, y, z = p
        u = (x - cx) * ux + (z - cz) * uz
        s = -(x - cx) * uz + (z - cz) * ux
        t = u / half
        width = beam * np.clip(1 - np.abs(t) ** np.where(t > 0, 2.0, 3.6), 0, 1) ** 0.8
        sheer = WL + 3 + np.round(2.2 * t ** 2 + np.where(t < -0.55, 3, 0) + np.where(t > 0.75, 1, 0))
        prof = np.clip((y - (WL - 3)) / 4.0, 0, 1) ** 0.5
        hull = (np.abs(t) <= 1) & (np.abs(s) <= width * prof + 0.2) & (y >= WL - 2) & (y <= sheer)
        w.put(where, hull & (y <= sheer - 1), "dark_oak_planks")
        w.put(where, hull & (y == WL + 1), "stripped_spruce_wood")
        w.put(where, hull & (y == sheer - 2), "spruce_planks")
        w.put(where, hull & (y == sheer), "spruce_planks")
        inner = np.abs(s) <= width - 1.1
        w.put(where, hull & (y == sheer) & ~inner, "dark_oak_fence")
        w.put(where, hull & (y == sheer) & inner, "air")
        w.put(where, hull & (y == sheer - 1) & inner, "spruce_planks")
        # Windows of the stern cabin and the ports.
        side = hull & (np.abs(s) > width * prof - 0.9)
        w.put(where, side & (t < -0.6) & (y == sheer - 2) & ((np.floor(u) % 3) != 0), "shroomlight")
        w.put(where, side & (t >= -0.55) & (t < 0.6) & (y == WL + 2) & ((np.floor(u) % 5) == 0), "redstone_lamp[lit=true]")

        def at(uu, ss, yy):
            return int(round(cx + ux * uu - uz * ss)), int(yy), int(round(cz + uz * uu + ux * ss))

        line = self.link

        deck = WL + 3
        for uu in np.arange(-half * 0.55, half * 0.6, 5.0):
            for side_ in (-1, 1):
                ww = beam * (1 - abs(uu / half) ** (2.0 if uu > 0 else 3.6)) ** 0.8
                q = at(uu, side_ * (ww + 1), deck - 1)
                if self.air(*q) and self.air(q[0], q[1] + 1, q[2]):
                    inner_q = at(uu, side_ * ww, deck)
                    self.s(q[0], q[1] + 1, q[2], "spruce_slab[type=top]")
                    self.s(*q, "lantern[hanging=true]")
        # Stern and bow lanterns, bowsprit.
        for ss in (-2, 0, 2):
            q = at(-half + 1.5, ss, deck + 6)
            line(at(-half + 1.5, ss, deck + 3), q, "dark_oak_fence")
            self.s(q[0], q[1] + 1, q[2], "lantern")
        line(at(half - 2, 0, deck + 2), at(half + 6, 0, deck + 7), "dark_oak_fence")
        self.s(*at(half + 6, 0, deck + 6), "lantern[hanging=true]")
        spots = {1: [0.0], 2: [0.32, -0.3], 3: [0.45, 0.0, -0.45]}[masts]
        tops = []
        for i, m in enumerate(spots):
            mu = m * half
            hgt = int(length * (1.0 if m == 0.0 or masts == 2 and i == 0 else 0.82))
            top = deck + hgt
            for yy in range(deck - 1, top + 1):
                self.s(*at(mu, 0, yy), "stripped_dark_oak_log")
            tops.append(at(mu, 0, top))
            self.s(*at(mu, 0, top + 1), "dark_oak_fence")
            self.s(*at(mu, 0, top + 2), "lantern")
            levels = [(deck + 5, deck + int(hgt * 0.52), beam + 4), (deck + int(hgt * 0.6), deck + int(hgt * 0.88), beam + 1.5)]
            for low, up, sw in levels:
                for yy, ww in ((low, sw), (up, sw - 1)):
                    line(at(mu + 1, -ww, yy), at(mu + 1, ww, yy), "dark_oak_fence")
                    line(at(mu, 0, yy), at(mu + 1, 0, yy), "dark_oak_fence")
                    for ss in (-ww, ww):
                        q = at(mu + 1, ss, yy - 1)
                        self.s(*q, "lantern[hanging=true]")
                if sails:
                    where_s, q = w.near((cx - half - 8, low - 1, cz - half - 8), (cx + half + 8, up, cz + half + 8))
                    qx, qy, qz = q
                    uu = (qx - cx) * ux + (qz - cz) * uz - mu - 1
                    ss = -(qx - cx) * uz + (qz - cz) * ux
                    ff = np.clip((qy - low) / max(up - low, 1), 0, 1)
                    across = np.clip(ss / (sw + 0.6), -1, 1) ** 2
                    ww = sw - 0.4 - ff * 1.4 + np.sin(ff * PI) * 0.5
                    belly = min(4.2, (up - low) * 0.3) * np.sin(PI * 0.72 * (1 - ff)) * (1 - 0.6 * across)
                    # The foot is cut in an arch.
                    foot = low + 0.6 + np.clip(1 - across * 2.2, 0, 1) * 1.1
                    skin = (qy >= foot) & (qy < up) & (np.abs(ss) <= ww) & (np.abs(uu - belly) <= 0.62)
                    cloth, shade, deep = (("red_wool", "red_terracotta", "red_nether_bricks") if sail == "red"
                                          else ("white_wool", "white_terracotta", "light_gray_wool"))
                    w.put(where_s, skin, cloth, only="air")
                    w.put(where_s, skin & (qy - foot < 2.6), shade)
                    w.put(where_s, skin & (qy - foot < 1.0), deep)
                else:
                    # Furled: a thin roll under the yard.
                    for ss in np.arange(-sw + 1.5, sw - 1.4, 0.4):
                        q = at(mu + 1, ss, up - 1)
                        self.s(*q, "sandstone_wall")
            # Crow's nest.
            for du in (-1, 0, 1):
                for ds in (-1, 0, 1):
                    if du or ds:
                        q = at(mu + du, ds, deck + int(hgt * 0.56))
                        self.s(*q, "spruce_slab[type=top]")
        # Stays.
        line((tops[0][0], tops[0][1], tops[0][2]), at(half + 5, 0, deck + 7), "iron_chain")
        line(tops[-1], at(-half + 2, 0, deck + 6), "iron_chain")
        for p0, p1 in zip(tops, tops[1:]):
            line(p0, p1, "iron_chain")
        for tp, m in zip(tops, spots):
            for ss in (-1, 1):
                line(tp, at(m * half - 4, ss * beam * 0.8, deck + 1), "iron_chain")

    def boat(self, cx, cz, along_x):
        for i in range(-3, 4):
            for j in (-1, 0, 1):
                if abs(i) == 3 and j:
                    continue
                x, z = (cx + i, cz + j) if along_x else (cx + j, cz + i)
                if not (0 <= x < X and 0 <= z < Z) or not self.sea[z, x]:
                    return
        for i in range(-3, 4):
            for j in (-1, 0, 1):
                if abs(i) == 3 and j:
                    continue
                x, z = (cx + i, cz + j) if along_x else (cx + j, cz + i)
                rim = j or abs(i) == 3
                self.s(x, WL + 1, z, "spruce_slab[type=bottom]" if rim else "spruce_trapdoor[half=bottom]")
                if abs(i) == 3:
                    self.s(x, WL + 1, z, "spruce_planks")
                    self.s(x, WL + 2, z, "lantern" if i > 0 else "spruce_fence")

    def harbour(self):
        self.piers()
        self.ship(82, 157, 62, 40, 3)
        self.ship(146, 156, 108, 36, 3, sail="red")
        self.ship(112, 192, 60, 32, 2)
        self.ship(67, 122, 80, 24, 2, sails=False)
        self.ship(158, 122, 96, 24, 2, sails=False)
        self.ship(150, 194, 250, 20, 1)
        for x, z, a in ((96, 136, True), (128, 140, False), (68, 190, True), (176, 144, False), (112, 72, True),
                        (88, 178, False), (132, 180, True), (60, 141, True), (124, 208, True), (86, 106, False),
                        (140, 106, False), (112, 142, True)):
            self.boat(x, z, a)

    # ---------------------------------------------------------------- the spire

    def spire_radius(self, y):
        return np.interp(y, [41, 52, 62, 100, 150, 200, 228, 240], [19, 15.5, 13, 11, 8.6, 6.2, 4.6, 3.5])

    def octa(self, x, z):
        ax, az = np.abs(x - CX), np.abs(z - CZ)
        return np.maximum(np.maximum(ax, az), (ax + az) * 0.7071)

    def spire(self):
        w = self.w
        dark = ["deepslate_tiles", "deepslate_bricks", "polished_deepslate", "polished_deepslate", "tuff_bricks", "tuff_bricks", "polished_tuff", "polished_andesite"]
        # Plinth: three eight-sided steps.
        where, p = w.near((CX - 26, QUAY + 1, CZ - 26), (CX + 26, QUAY + 10, CZ + 26))
        x, y, z = p
        o = self.octa(x, z)
        for lo, hi, rad in ((41, 42, 25), (43, 44, 22), (45, 47, 19.5)):
            m = (y >= lo) & (y <= hi) & (o <= rad)
            w.put(where, m, [(3, "deepslate_tiles"), (2, "deepslate_bricks")], seed=70)
            w.put(where, m & (y == hi) & (o > rad - 1.2), "polished_andesite")
            w.put(where, (y == hi) & (o <= rad - 1.5) & (o > rad - 2.6), "sea_lantern")
            w.put(where, (y == hi) & (o <= rad - 1.5) & (o > rad - 2.6), "cyan_stained_glass")
            w.put(where, (y == hi - 1) & (o <= rad - 1.5) & (o > rad - 2.6), "sea_lantern")
        for k in range(8):
            a = k * PI / 4 + PI / 8
            px, pz = int(round(CX + math.cos(a) * 23)), int(round(CZ + math.sin(a) * 23))
            for yy in range(41, 52):
                self.s(px, yy, pz, "polished_blackstone_wall" if yy > 48 else "polished_blackstone_bricks")
            self.s(px, 52, pz, "soul_lantern")
            for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                self.s(px + dx, 48, pz + dz, "polished_blackstone_brick_slab[type=top]")
                self.s(px + dx, 47, pz + dz, "soul_lantern[hanging=true]")
        # Shaft.
        where, p = w.near((CX - 20, 46, CZ - 20), (CX + 20, 238, CZ + 20))
        x, y, z = p
        o = self.octa(x, z)
        R = self.spire_radius(y)
        body = o <= R
        val = (y - 46) / 190 + (v.noise((x, y, z), 9, 71) - 0.5) * 0.18
        w.ramp(where, body, val, dark, rough=0.04, seed=72)
        ax, az = np.abs(x - CX), np.abs(z - CZ)
        across = np.minimum(ax, az)
        # Corner ribs stand out.
        ang = np.arctan2(z - CZ, x - CX)
        rib = (o <= R + 1.0) & (o > R - 0.8) & (np.abs(((ang - PI / 8) % (PI / 4)) - PI / 8) > PI / 8 - 0.9 / np.maximum(R, 4))
        w.put(where, rib, "tuff_bricks")
        w.put(where, rib & ((y % 24) < 3) & (y > 56), "amethyst_block")
        # Lancet windows of glass with light behind them, on the four faces.
        for lo, hi, half, glass, core in ((58, 92, 4, "purple_stained_glass", "pearlescent_froglight"),
                                          (108, 142, 3.3, "light_blue_stained_glass", "sea_lantern"),
                                          (156, 190, 2.6, "cyan_stained_glass", "sea_lantern"),
                                          (202, 226, 1.8, "magenta_stained_glass", "pearlescent_froglight")):
            point = half * np.clip((hi - y) / 9.0, 0, 1) + 0.3
            win = (y >= lo) & (y <= hi) & (across <= np.minimum(half, point))
            face = win & (o <= R) & (o > R - 1.3)
            w.put(where, win & (o > R - 0.3), "air")
            w.put(where, win & (o <= R - 1.3) & (o > R - 2.6) & (((y - lo) % 5) != 4), core)
            w.put(where, face, glass)
            w.put(where, face & ((across < 0.5) | ((y - lo) % 8 == 0)), "deepslate_tile_wall" if half > 1.5 else glass)
            # A pointed hood above.
            hood = (np.abs(y - (hi - 9 * (across - 0.3) / max(half, 1) + 2)) <= 1) & (across <= half + 1) & (y > hi - 9)
            w.put(where, hood & (o <= R + 1) & (o > R - 1), "polished_andesite")
        # Curtains of glass on the slanted faces, violet at the foot and cold blue above.
        wide = np.maximum(R * 0.34, 1.2)
        curtain = (np.abs(ax - az) <= wide) & (ax > 1) & (az > 1) & (y >= 58) & (y <= 228)
        for lo, hi, glass, core in ((58, 96, "purple_stained_glass", "pearlescent_froglight"), (97, 146, "light_blue_stained_glass", "sea_lantern"),
                                    (147, 193, "cyan_stained_glass", "sea_lantern"), (194, 228, "white_stained_glass", "verdant_froglight")):
            part = curtain & (y >= lo) & (y <= hi)
            face = part & (o <= R + 0.2) & (o > R - 1.3)
            w.put(where, part & (o <= R - 1.3) & (o > R - 2.6), core)
            w.put(where, face, glass)
            w.put(where, face & (((y - lo) % 11 == 0) | (np.abs(ax - az) < 0.6) | (np.abs(np.abs(ax - az) - wide) < 0.6)), "deepslate_tiles")
        # Galleries.
        for gy, extra in ((52, 3.5), (99, 4.5), (149, 4.0), (196, 3.5), (231, 4.0)):
            base_r = float(self.spire_radius(gy))
            where2, q = w.near((CX - 24, gy - 5, CZ - 24), (CX + 24, gy + 7, CZ + 24))
            x2, y2, z2 = q
            o2 = self.octa(x2, z2)
            out = base_r + extra
            for k in range(4):
                m = (y2 == gy - 3 + k) & (o2 <= base_r + extra * (k + 1) / 4) & (o2 > base_r - 1)
                w.put(where2, m, "deepslate_tiles" if k < 3 else "polished_andesite")
            w.put(where2, (y2 == gy + 1) & (o2 <= out) & (o2 > out - 1.1), "polished_blackstone_wall")
            w.put(where2, (y2 == gy - 1) & (o2 <= out - 1.8) & (o2 > out - 3.0), "verdant_froglight" if gy in (99, 196) else "sea_lantern")
            for k in range(16):
                a = k * PI / 8
                c = max(abs(math.cos(a)), abs(math.sin(a)), (abs(math.cos(a)) + abs(math.sin(a))) * 0.7071)
                rr = (out - 0.5) / c
                px, pz = int(round(CX + math.cos(a) * rr)), int(round(CZ + math.sin(a) * rr))
                if k % 2 == 0:
                    self.s(px, gy + 2, pz, "polished_blackstone_wall")
                    self.s(px, gy + 3, pz, "polished_blackstone_wall")
                    self.s(px, gy + 4, pz, "end_rod")
                else:
                    self.s(px, gy - 1, pz, "iron_chain")
                    self.s(px, gy - 2, pz, "soul_lantern[hanging=true]")
        # Flying buttresses that sweep up from the plinth.
        for k in range(8):
            a = k * PI / 4 + PI / 8
            ca, sa = math.cos(a), math.sin(a)
            major = True

            def at(r_, yy, rad):
                return (CX + ca * r_, yy, CZ + sa * r_, rad)

            pts = v.curve([at(23, 43, 2.4), at(21.5, 62, 2.0), at(17.5, 80, 1.6), at(13.5, 94, 1.2), at(11, 108, 1.0)], 14)
            w.tube(pts, "polished_deepslate")
            # A web between buttress and shaft, with a slot of light.
            for yy in range(46, 84):
                r_out = np.interp(yy, pts[:, 1], np.hypot(pts[:, 0] - CX, pts[:, 2] - CZ))
                r_in = float(self.spire_radius(yy)) - 0.5
                for r_ in np.arange(r_in, r_out, 0.5):
                    hole = (r_ > r_in + 2) and (r_ < r_out - 1.5) and yy < 72 - (r_ - r_in) * 2
                    px, pz = int(round(CX + ca * r_)), int(round(CZ + sa * r_))
                    if not hole and yy > 68 and self.air(px, yy, pz):
                        self.s(px, yy, pz, "deepslate_tiles")
            # Pinnacle.
            px, pz = int(round(CX + ca * 21.5)), int(round(CZ + sa * 21.5))
            for yy in range(62, 76):
                self.s(px, yy, pz, "polished_blackstone_wall" if yy > 68 else "polished_blackstone_bricks")
            self.s(px, 76, pz, "end_rod")
            self.s(px, 66, pz, "sea_lantern")
            if k % 2 == 0:
                pts = v.curve([at(14, 120, 1.6), at(16.5, 140, 1.3), at(13, 162, 1.0), at(7, 182, 0.8)], 12)
                w.tube(pts, "polished_deepslate")
                px, pz = int(round(CX + ca * 16.5)), int(round(CZ + sa * 16.5))
                for yy, name in enumerate(["polished_blackstone", "polished_blackstone_wall", "polished_blackstone_wall", "end_rod", "end_rod"]):
                    self.s(px, 141 + yy, pz, name)
        # Cold light behind glass: round the foot, under every cornice and under every ring.
        for y0, high, glass in ((48, 3, "light_blue_stained_glass"), (92, 3, "light_blue_stained_glass"), (116, 3, "cyan_stained_glass"),
                                (142, 3, "light_blue_stained_glass"), (166, 3, "purple_stained_glass"), (189, 3, "light_blue_stained_glass"),
                                (208, 3, "cyan_stained_glass"), (224, 3, "light_blue_stained_glass")):
            where3, q = w.near((CX - 20, y0, CZ - 20), (CX + 20, y0 + high - 1, CZ + 20))
            x3, y3, z3 = q
            o3 = self.octa(x3, z3)
            R3 = self.spire_radius(y3)
            w.put(where3, (o3 <= R3 + 0.2) & (o3 > R3 - 1.0), "sea_lantern")
            w.put(where3, (o3 <= R3 + 1.3) & (o3 > R3 + 0.2), glass)
            w.put(where3, (o3 <= R3 + 1.3) & (o3 > R3 + 0.2) & (np.abs(np.abs(x3 - CX) - np.abs(z3 - CZ)) < 0.6), "deepslate_tiles")
        for k in range(24):
            a = k * PI / 12
            px, pz = int(round(CX + math.cos(a) * 17.5)), int(round(CZ + math.sin(a) * 17.5))
            top = self.solid_top(px, pz, 50)
            self.s(px, top + 1, pz, "soul_lantern")
        self.veins()

    def veins(self):
        """Lines of light that wind up the shaft, set into its skin, two or three blocks wide."""
        for k in range(4):
            a0 = k * PI / 2 + PI / 4
            for y10 in range(520, 2320, 3):
                yy = y10 / 10
                turn = a0 + (yy - 47) * 0.028 * (1 if k % 2 == 0 else -1) + 0.05 * math.sin(yy * 0.19 + k * 2)
                name = "sea_lantern" if k % 2 == 0 else "pearlescent_froglight" if yy < 130 or yy > 196 else "verdant_froglight"
                wide = 3 if yy < 170 else 2
                for side in range(wide):
                    a = turn + (side - (wide - 1) / 2) * 0.8 / max(float(self.spire_radius(yy)), 3)
                    c = max(abs(math.cos(a)), abs(math.sin(a)), (abs(math.cos(a)) + abs(math.sin(a))) * 0.7071)
                    r_ = float(self.spire_radius(yy)) / c
                    # The outermost block of the shaft along this way, so the line never floats.
                    for step in range(8):
                        q = (int(round(CX + math.cos(a) * (r_ + 0.6 - step * 0.5))), int(yy), int(round(CZ + math.sin(a) * (r_ + 0.6 - step * 0.5))))
                        if not self.air(*q):
                            if self.w.get(*q).startswith(("polished", "deepslate", "tuff")):
                                self.s(*q, name)
                            break
        # Branches.
        rng = np.random.default_rng(5)
        for i in range(34):
            yy = float(rng.uniform(52, 205))
            a = float(rng.uniform(0, 2 * PI))
            for step in range(int(rng.integers(5, 14))):
                c = max(abs(math.cos(a)), abs(math.sin(a)), (abs(math.cos(a)) + abs(math.sin(a))) * 0.7071)
                r_ = (float(self.spire_radius(yy)) + 0.1) / c
                x, z = int(round(CX + math.cos(a) * r_)), int(round(CZ + math.sin(a) * r_))
                if self.w.get(x, int(yy), z).startswith(("polished", "deepslate")):
                    self.s(x, int(yy), z, "amethyst_block" if step % 3 == 2 else "verdant_froglight" if i % 3 == 0 else "pearlescent_froglight")
                yy += 1
                a += float(rng.uniform(-0.6, 0.6)) / max(float(self.spire_radius(yy)), 4)

    # ---------------------------------------------------------------- rings and crown

    def ring(self, cy, radius, thick, tilt, turn, light, glass):
        w = self.w
        where, p = w.near((CX - radius - 5, cy - 16, CZ - radius - 5), (CX + radius + 5, cy + 16, CZ + radius + 5))
        x, y, z = p
        dx, dy, dz = x - CX, y - cy, z - CZ
        ct, st = math.cos(math.radians(turn)), math.sin(math.radians(turn))
        a, b = dx * ct + dz * st, -dx * st + dz * ct
        cl, sl = math.cos(math.radians(tilt)), math.sin(math.radians(tilt))
        u = a * cl + dy * sl
        up = -a * sl + dy * cl
        rr = np.hypot(u, b)
        ang = np.degrees(np.arctan2(b, u)) % 360
        # A flat band, deeper than it is wide, with a track of light on its outer face.
        band = (np.abs(rr - radius) <= thick) & (np.abs(up) <= 1.6)
        w.put(where, band, [(3, "deepslate_tiles"), (2, "deepslate_bricks"), (1, "crying_obsidian")], seed=80)
        w.put(where, band & (np.abs(up) > 0.9) & (np.abs(rr - radius) > thick - 0.8), "polished_deepslate")
        w.put(where, band & (up < -0.7) & (np.abs(rr - radius) <= 0.9), "sea_lantern")
        track = band & (np.abs(up) <= 1.0) & ((ang % 30) > 7)
        w.put(where, track & (rr > radius + thick - 2.2), light)
        w.put(where, track & (rr > radius + thick - 1.1), glass)
        w.put(where, band & (np.abs(up) > 0.9) & (np.abs(rr - radius) < 0.7) & ((ang % 30) > 10) & ((ang % 30) < 20), light)
        w.put(where, (np.abs(rr - radius + thick + 0.5) <= 0.6) & (np.abs(up) <= 0.6), glass)
        # Jewels around it.
        for k in range(12):
            t = math.radians(k * 30 + 3)
            for lift, name in ((0, "polished_blackstone"), (1, "polished_blackstone"), (2, "polished_blackstone_wall"), (3, "end_rod"),
                               (-1, "polished_blackstone"), (-2, "polished_blackstone_wall"), (-3, "end_rod[facing=down]")):
                if k % 2 and abs(lift) > 1:
                    continue
                uu, bb = math.cos(t) * radius, math.sin(t) * radius
                aa = uu * cl - lift * sl
                yy = uu * sl + lift * cl
                px = CX + aa * ct - bb * st
                pz = CZ + aa * st + bb * ct
                self.s(int(round(px)), int(round(cy + yy)), int(round(pz)), name if abs(lift) > 1 else light if lift == 0 else name)

    def crystal(self, cx, cy, cz, r, h, core="sea_lantern", shell=("light_blue_stained_glass", "amethyst_block")):
        w = self.w
        where, p = w.near((cx - r - 1, cy - h - 1, cz - r - 1), (cx + r + 1, cy + h + 1, cz + r + 1))
        x, y, z = p
        dx, dz = np.abs(x - cx), np.abs(z - cz)
        q = np.maximum(dx + dz * 0.45, dz + dx * 0.45) / r + np.abs(y - cy) / h
        w.put(where, q <= 1.05, shell[0])
        edge = (q <= 1.05) & ((dx == 0) | (dz == 0) | (dx == dz) | (y == cy))
        w.put(where, edge & (q > 0.78), shell[1])
        w.put(where, edge & (q > 0.78) & ((dx == dz) | (y == cy)), core)
        w.put(where, q <= 0.62, core)

    def crown(self):
        w = self.w
        # Prongs that cradle the crystal.
        for k in range(8):
            a = k * PI / 4
            ca, sa = math.cos(a), math.sin(a)
            long = k % 2 == 0

            def at(r_, yy, rad):
                return (CX + ca * r_, yy, CZ + sa * r_, rad)

            if long:
                pts = [at(4, 224, 1.6), at(10, 234, 1.5), at(14, 248, 1.2), at(12.5, 262, 0.9), at(7, 274, 0.6)]
            else:
                pts = [at(4, 228, 1.2), at(8, 236, 1.1), at(10, 244, 0.8), at(9, 251, 0.5)]
            q = v.curve(pts, 16)
            w.tube(q, "polished_deepslate")
            for j in range(6, len(q) - 4, 9):
                px, py, pz = q[j, 0] + ca * 1.7, q[j, 1], q[j, 2] + sa * 1.7
                self.s(int(round(px)), int(round(py)), int(round(pz)), "sea_lantern")
            tip = q[-1]
            self.s(int(round(tip[0])), int(round(tip[1])) + 1, int(round(tip[2])), "end_rod")
            mid = q[len(q) // 2]
            self.s(int(round(CX + ca * (math.hypot(mid[0] - CX, mid[2] - CZ) - 1.6))), int(mid[1]), int(round(CZ + sa * (math.hypot(mid[0] - CX, mid[2] - CZ) - 1.6))), "sea_lantern")
        for yy in range(236, 241):
            self.s(CX, yy, CZ, "sea_lantern")
        self.crystal(CX, 254, CZ, 8, 18)
        for yy, name in zip(range(272, 285), ["sea_lantern", "amethyst_block"] + ["end_rod"] * 4):
            self.s(CX, yy, CZ, name)
        rng = np.random.default_rng(9)
        for i in range(15):
            a = i * 2.399
            r_ = float(rng.uniform(17, 27))
            yy = int(rng.uniform(226, 272))
            x, z = int(round(CX + math.cos(a) * r_)), int(round(CZ + math.sin(a) * r_))
            self.crystal(x, yy, z, int(rng.integers(2, 4)), int(rng.integers(5, 9)), core="pearlescent_froglight" if i % 3 else "sea_lantern",
                         shell=("purple_stained_glass", "amethyst_block"))

    def rings(self):
        self.ring(122, 33, 2.3, 13, 20, "sea_lantern", "light_blue_stained_glass")
        self.ring(172, 27, 2.0, -17, 75, "pearlescent_froglight", "purple_stained_glass")
        self.ring(214, 21, 1.8, 15, 140, "sea_lantern", "cyan_stained_glass")
        self.crown()

    def path(self, a, b, sag=0):
        """The blocks of a line from a to b, sagging in the middle, each against the next by a face."""
        a, b = np.array(a, float), np.array(b, float)
        n = int(np.linalg.norm(b - a) * 4) + 1
        out = [[int(round(c)) for c in a]]
        for i in range(1, n + 1):
            t = i / n
            p = a + (b - a) * t
            p[1] -= sag * 4 * t * (1 - t)
            want = [int(round(c)) for c in p]
            while out[-1] != want:
                here = out[-1][:]
                axis = max(range(3), key=lambda k: abs(want[k] - here[k]))
                here[axis] += 1 if want[axis] > here[axis] else -1
                out.append(here)
        return out

    def link(self, p0, p1, name):
        """A line of chain or fence without a gap."""
        last = None
        for q in self.path(p0, p1):
            if self.air(*q):
                axis = "y" if last is None or last[1] != q[1] else "x" if last[0] != q[0] else "z"
                self.s(*q, f"{name}[axis={axis}]" if name == "iron_chain" else name)
            last = q

    def garland(self, a, b, sag, every=5):
        """A sagging chain of paper lanterns from a to b, each link against the next."""
        path = self.path(a, b, sag)
        hung = 0
        for i, (x, y, z) in enumerate(path):
            if not self.air(x, y, z):
                continue
            prev = path[max(i - 1, 0)]
            axis = "x" if prev[0] != x else "z" if prev[2] != z else "y"
            self.s(x, y, z, f"iron_chain[axis={axis}]")
            if i - hung >= every + 2 and axis != "y" and self.air(x, y - 1, z) and self.air(x, y - 2, z):
                hung = i
                self.s(x, y - 1, z, "shroomlight" if i % 3 else "ochre_froglight")
                self.s(x, y - 2, z, "dark_oak_trapdoor[half=top]")

    def solid_top(self, x, z, upto):
        for y in range(upto, 0, -1):
            if not self.air(x, y, z):
                return y
        return 0

    def garlands(self):
        for px, pz, size, tiers in PAGODAS:
            top = self.solid_top(px, pz, 120)
            ux, uz = px - CX, pz - CZ
            n = math.hypot(ux, uz)
            self.garland((CX + ux / n * 8, 100, CZ + uz / n * 8), (px, top - 5, pz), 14, 4)
        self.garland((CX - 5, 101, CZ + 6), (40, int(self.h[181, 40]) + 68, 181), 16, 4)
        # Short strings over the canals and lanes, between two masts that stand on the ground.
        for a, b, sag in (((60, 66, 78), (80, 62, 60), 5), ((144, 62, 60), (166, 68, 80), 5), ((34, 62, 100), (34, 60, 134), 6),
                          ((188, 62, 108), (184, 58, 146), 6), ((96, 66, 56), (130, 66, 56), 7)):
            for x, y, z in (a, b):
                ground = self.solid_top(x, z, y - 1)
                for yy in range(ground + 1, y + 1):
                    self.s(x, yy, z, "dark_oak_fence")
            self.garland(a, b, sag, 3)

    # ---------------------------------------------------------------- last lights and falls

    def falls(self):
        w = self.w
        springs = []
        p = np.pad(self.notch, 1)
        beside = (self.d <= 0) & (p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:])
        for b, a in np.argwhere(beside):
            springs.append((int(a), WL, int(b)))
        # Gutters spouting from the cliffs at the back.
        for ang, wide in ((-100, 3), (-62, 2), (-150, 2), (-28, 2), (162, 2)):
            ux, uz = math.cos(math.radians(ang)), math.sin(math.radians(ang))
            for off in range(wide):
                for t in range(60, 150):
                    x = int(round(112 + ux * t - uz * off))
                    z = int(round(112 + uz * t + ux * off))
                    if not (1 <= x < X - 1 and 1 <= z < Z - 1):
                        break
                    if self.d[z, x] <= 0:
                        top = int(self.h[int(round(z - uz * 4)), int(round(x - ux * 4))])
                        if top > QUAY:
                            springs.append((x, top - 2, z))
                            self.inlay(x - ux * 2, top - 6, z - uz * 2, -ux, -uz, "sea_lantern")
                        break
        # Down the terraces into the canals.
        for ux, uz, m, t in self.canals[:3]:
            if not m.any():
                continue
            far = t[m].max()
            cells = [(int(a), int(b)) for b, a in np.argwhere(m & (t > far - 1.2))]
            for a, b in cells:
                px, pz = int(round(a + ux)), int(round(b + uz))
                top = int(self.h[pz, px]) if self.h[pz, px] > 0 else QUAY
                if top > QUAY + 2:
                    for yy in range(top + 1, top + 4):
                        self.s(a, yy, b, "air")
                    springs.append((a, top + 1, b))
                    self.s(px, top + 1, pz, "sea_lantern")
        w.flow(springs, "water", limit=600000)
        # Spray takes the falls before the bottom, each column at its own height, lit from beside.
        where, p = w.near((0, 0, 0), (X - 1, 24, Z - 1))
        x, y, z = p
        water = np.isin(w.cells[where], [w.id("water")] + [w.id(f"water[level={n}]") for n in range(1, 9)])
        gone = water & (self.d[z, x] <= 0) & (y < 3 + v.grain((x, x, z), 95) * 14)
        w.cells[where][gone] = 0
        for a, b, c in springs:
            if self.d[c, a] <= 0 and b == WL and (a + c) % 3 == 0:
                n = math.hypot(a - 112, c - 112)
                for yy in (32, 24):
                    self.inlay(a, yy, c, -(a - 112) / n, -(c - 112) / n, "sea_lantern")

    def inlay(self, x, y, z, ux, uz, name):
        """Sets a lamp into the first block from here along (ux, uz)."""
        for t in range(14):
            a, b = int(round(x + ux * t)), int(round(z + uz * t))
            if 0 <= a < X and 0 <= b < Z and not self.air(a, int(y), b) and not self.w.get(a, int(y), b).startswith("water"):
                self.s(a, int(y), b, name)
                return

    def tidy(self):
        """Takes away lanterns that have nothing to stand on or hang from, and a chip of rock left in the air."""
        self.w.cells[36:41, 15:17, 69:71] = 0
        for name in [n for n in self.w.names if n.split("[")[0] in ("lantern", "soul_lantern")]:
            for y, z, x in np.argwhere(self.w.cells == self.w.id(name)):
                if self.w.get(x, y + (1 if "hanging=true" in name else -1), z).split("[")[0] in ("air", "water"):
                    self.s(x, y, z, "air")

    def lights(self):
        """Lamps under trapdoors in the ground, lantern posts, floating lanterns and the glow under the island."""
        rng = np.random.default_rng(33)
        for _ in range(9000):
            x, z = int(rng.integers(5, 219)), int(rng.integers(5, 219))
            if not self.land[z, x]:
                continue
            y = int(self.h[z, x])
            if self.air(x, y + 1, z) and self.air(x, y + 2, z):
                g = rng.random()
                if g < 0.6:
                    self.s(x, y, z, "shroomlight")
                    self.s(x, y + 1, z, "spruce_trapdoor[half=bottom]")
                elif g < 0.66:
                    self.s(x, y + 1, z, "dark_oak_fence")
                    self.s(x, y + 2, z, "lantern")
        # Lanterns on little rafts, drifting in shoals.
        for _ in range(80):
            x, z = int(rng.integers(20, 204)), int(rng.integers(100, 212))
            for _ in range(int(rng.integers(3, 9))):
                x += int(rng.integers(-3, 4))
                z += int(rng.integers(-2, 3))
                if 3 < x < X - 3 and 3 < z < Z - 3 and self.sea[z, x] and self.d[z, x] > 4 and self.air(x, WL + 1, z) and self.air(x, WL + 2, z):
                    if rng.random() < 0.4:
                        self.s(x, WL, z, "spruce_slab[type=top,waterlogged=true]")
                        self.s(x, WL + 1, z, "lantern")
                    else:
                        self.s(x, WL + 1, z, "lily_pad")
        # Under the island: glowing veins in the rock, and hanging crystals.
        for _ in range(900):
            x, z = int(rng.integers(15, 209)), int(rng.integers(15, 209))
            if self.d[z, x] > 2:
                y = int(self.bottom[z, x])
                if not self.air(x, y, z):
                    self.s(x, y, z, "pearlescent_froglight" if rng.random() < 0.3 else "shroomlight")
        for _ in range(60):
            x, z = int(rng.integers(20, 204)), int(rng.integers(20, 204))
            if self.d[z, x] > 8:
                y = int(self.bottom[z, x])
                n = int(rng.integers(3, 9))
                for i in range(n):
                    if y - 1 - i >= 0:
                        self.s(x, y - 1 - i, z, "amethyst_block" if i < n - 2 else "pearlescent_froglight")
                        if i < n // 2:
                            self.s(x + 1, y - 1 - i, z, "amethyst_block")
                            self.s(x, y - 1 - i, z + 1, "purple_stained_glass")


PAGODAS = [(200, 92, 9, 6), (24, 82, 8, 5), (180, 176, 8, 5), (158, 30, 9, 6), (62, 30, 7, 4)]


def build():
    c = City()
    w = c.w
    c.rock()
    w.stage("island")
    c.water_and_quays()
    c.pave()
    w.stage("sea, quays and streets")
    c.keep_out()
    c.houses()
    c.terraces()
    c.cellars()
    c.crags()
    w.stage("houses")
    for p in PAGODAS:
        c.pagoda(*p)
    c.lighthouse()
    c.trees()
    w.stage("pagodas and lighthouse")
    c.bridges()
    c.harbour()
    w.stage("harbour")
    c.spire()
    w.stage("spire")
    c.rings()
    w.stage("rings and crystal")
    c.street_life()
    c.garlands()
    c.falls()
    c.lights()
    c.tidy()
    w.stage("lamps and falls")
    return w


SHOTS = {
    "hero": ["--from", "196,205,462", "--to", "111,126,106", "--time", "dusk", "--fov", "50"],
    "night": ["--from", "34,68,270", "--to", "121,122,100", "--time", "night", "--fov", "74"],
    "close": ["--from", "188,76,146", "--to", "96,62,84", "--time", "night", "--fov", "66"],
    "market": ["--from", "54,80,104", "--to", "132,52,40", "--time", "night", "--fov", "65"],
    "spire": ["--from", "196,112,214", "--to", "112,176,106", "--time", "night", "--fov", "72"],
    "harbour": ["--from", "202,90,276", "--to", "101,130,100", "--time", "night", "--fov", "74"],
}


if __name__ == "__main__":
    build().save(sys.argv[1])
