"""A colossal red dragon coiled around a broken gothic tower on a floating crag, roaring fire."""
import sys

import numpy as np

import voxel
from voxel import AIR

SIZE = (224, 288, 224)
CX, CZ = 112.0, 104.0           # the axis of the tower
TOP = 52                        # the plateau of the crag


def unit(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


# ---------------------------------------------------------------- crag

def crag(w):
    where, p = w.near((CX - 76, 0, CZ - 76), (CX + 76, TOP + 6, CZ + 76))
    x, y, z = p
    dx, dz = x - CX, z - CZ
    a = np.arctan2(dz, dx)
    r = np.hypot(dx, dz)
    # Rim radius by height: a point below, broad shoulders, a ragged plateau.
    rim = np.interp(y, [0, 8, 18, 28, 38, 46, 52, 58], [3, 14, 27, 40, 56, 62, 54, 40])
    n1 = voxel.noise(p, 19, 1)
    n2 = voxel.noise(p, 8, 2)
    ribs = voxel.noise((x, y * 0.22, z), 7, 3)
    rim = rim * (1 + 0.16 * np.sin(3 * a + 1.3) + 0.08 * np.sin(7 * a)) + (n1 - 0.5) * 26 + (ribs - 0.5) * 16 + (n2 - 0.5) * 6
    height = TOP + (voxel.noise((x, z * 1.0, z), 16, 4) - 0.5) * 9 - np.clip(r - 40, 0, 99) * 0.25
    solid = (r < rim) & (y <= height)
    strata = (y / TOP) * 0.62 + (voxel.noise((x, y * 3, z), 11, 5) - 0.5) * 0.55 + (ribs - 0.5) * 0.5 + 0.12
    w.ramp(where, solid, strata, ["blackstone", "blackstone", "deepslate", "cobbled_deepslate", "tuff", "tuff",
                                  "andesite", "stone"], rough=0.05, seed=6)
    # Scorched ground on top.
    top = w.top()[where] & solid & (y > 40)
    w.ramp(where, top, voxel.noise(p, 9, 7) * 1.5 - 0.25, ["blackstone", "basalt", "tuff", "coarse_dirt", "gravel",
                                                        "andesite"], rough=0.1, seed=8)
    rs = np.random.default_rng(9)
    for i in range(16):
        t, d = rs.uniform(0, 2 * np.pi), rs.uniform(6, 40)
        bx, bz = CX + d * np.cos(t), CZ + d * np.sin(t)
        root = 34 - d * .35
        end = max(1, root - rs.uniform(20, 34))
        w.tube([(bx, root, bz, rs.uniform(5, 8)), (bx + rs.uniform(-3, 3), (root + end) / 2, bz + rs.uniform(-3, 3), 2.6),
                (bx + rs.uniform(-5, 5), end, bz + rs.uniform(-5, 5), .3)],
               [(3, "blackstone"), (3, "deepslate"), (2, "cobbled_deepslate"), (1, "tuff")], seed=200 + i, only="air")
    # Crags standing round the rim, and rocks that float free.
    rs = np.random.default_rng(3)
    for i in range(17):
        t = i / 17 * 2 * np.pi + rs.uniform(-.15, .15)
        if 1.2 < t < 2.0:
            continue
        d = rs.uniform(40, 52)
        bx, bz = CX + d * np.cos(t), CZ + d * np.sin(t)
        h = rs.uniform(9, 24)
        w.tube([(bx, TOP - 10, bz, rs.uniform(5, 8)), (bx + 3 * np.cos(t), TOP + h * .4, bz + 3 * np.sin(t), 3.2),
                (bx + 7 * np.cos(t), TOP + h, bz + 7 * np.sin(t), .3)],
               [(5, "deepslate"), (3, "cobbled_deepslate"), (2, "tuff")], seed=20 + i, only="air")
    for i, (bx, by, bz, s) in enumerate([(36, 22, 140, 9), (196, 30, 128, 8), (180, 10, 60, 6), (52, 8, 66, 6),
                                        (160, 14, 180, 5), (26, 44, 88, 4), (204, 52, 92, 4), (70, 6, 172, 4)]):
        wh, q = w.near((bx - s - 3, by - s * 2, bz - s - 3), (bx + s + 3, by + s, bz + s + 3))
        d = np.hypot(q[0] - bx, q[2] - bz)
        under = np.where(q[1] < by, (by - q[1]) / (s * 1.7), (q[1] - by) / (s * .35))
        inside = d + (voxel.noise(q, 4, 30 + i) - .5) * 6 < s * (1 - under)
        w.ramp(wh, inside, (q[1] - by) / (s * 1.6) + .7,
               ["blackstone", "deepslate", "cobbled_deepslate", "tuff", "andesite"], seed=31)


# ---------------------------------------------------------------- tower

STONE = ["tuff_bricks", "polished_tuff", "stone_bricks", "stone_bricks", "andesite", "polished_andesite",
         "light_gray_concrete_powder", "smooth_stone"]


def tower(w):
    base, R0 = TOP - 6, 19.0
    where, p = w.near((CX - 30, base, CZ - 30), (CX + 30, 214, CZ + 30))
    x, y, z = p
    dx, dz = x - CX, z - CZ
    r = np.hypot(dx, dz)
    a = np.arctan2(dz, dx)
    R = np.interp(y, [base, TOP + 8, 100, 140, 176], [22, 19, 17, 15.5, 15])
    bays = 8
    step = 2 * np.pi / bays
    loc = ((a + step / 2) % step) - step / 2      # angle from the middle of a bay
    arc = loc * R
    edge = (step / 2 - np.abs(loc)) * R            # blocks to the buttress line

    # The broken top: high at the north-east, torn down at the front.
    jag = (voxel.noise((x, y * .25, z), 6, 11) - .5) * 26 + (voxel.noise(p, 3, 12) - .5) * 7
    crown = 160 + 20 * np.cos(a - np.radians(300)) + 8 * np.sin(3 * a) + jag
    wall = (r <= R) & (r > R - 3.6) & (y <= crown) & (y >= base)

    value = np.clip((y - base) / 150, 0, 1) * .6 + .38 + (voxel.noise(p, 7, 13) - .5) * .55
    w.ramp(where, wall, value, STONE, rough=.06, seed=14)
    w.put(where, wall & (voxel.noise(p, 5, 15) > .72), [(1, "cracked_stone_bricks"), (1, "cobblestone")], seed=16)

    # Pointed windows, recessed, with a fire behind them.
    levels = [(62, 14, 2.6), (90, 17, 3.0), (120, 17, 3.0), (148, 13, 2.6)]
    for y0, h, half in levels:
        spring = y0 + h - half * 1.7

        def arch(grow):
            hw = half + grow
            above = np.clip(y - spring, 0, None)
            lim = np.where(y > spring, np.sqrt(np.clip((2 * hw) ** 2 - above ** 2, 0, None)) - hw, hw)
            return (np.abs(arc) <= lim) & (y >= y0 - grow) & (y <= spring + hw * 1.8)

        w.put(where, arch(1.4) & (r <= R + .9) & (r > R - 1.2) & (y <= crown) & ~arch(0), "polished_deepslate")
        hole = arch(0) & (r > R - 2.2) & (r <= R + 1.5) & (y <= crown)
        w.cells[where][hole] = AIR
        glass = arch(0) & (r <= R - 2.2) & (r > R - 3.3) & (y <= crown)
        w.put(where, glass, "orange_stained_glass")
        w.put(where, glass & ((y - y0) > h * .55), "yellow_stained_glass")
        mullion = glass & ((np.abs(arc) < .6) | ((y - y0) % 6 == 0))
        w.put(where, mullion, "polished_blackstone")
        w.put(where, arch(0) & (r <= R - 3.3) & (r > R - 4.6) & (y <= crown), "shroomlight")
        # Sill and hood.
        w.put(where, (np.abs(arc) <= half + 1.6) & (y == y0 - 1) & (r <= R + 1.7) & (r > R - 1) & (y <= crown),
              "polished_andesite")

    # Buttresses that step in as they climb.
    out = np.interp(y, [base, 70, 71, 105, 106, 135, 136, 165], [8, 6, 5, 4.2, 3.4, 3, 2.2, 2])
    butt = (edge < 2.1) & (r > R - 1) & (r <= R + out) & (y <= crown - 3)
    w.ramp(where, butt, value + .12, STONE, rough=.06, seed=17)
    for yy in (70, 105, 135):
        w.put(where, (edge < 2.6) & (r > R - 1) & (r <= R + np.interp(yy - 1, [base, 70, 105, 135], [8, 6, 4.2, 3]) + .8)
              & (y >= yy) & (y <= yy + 1) & (y <= crown), "polished_deepslate")
    # Cornices.
    for yy in (58, 84, 114, 143, 165):
        w.put(where, (y == yy) & (r > R - 1) & (r <= R + 1.2) & (y <= crown), "polished_deepslate")
        w.put(where, (y == yy + 1) & (r > R - 1) & (r <= R + 2.2) & (y <= crown), "smooth_stone")
        w.put(where, (y == yy - 1) & (r > R) & (r <= R + 1.3) & (y <= crown) & ((np.floor(a * R / 2) % 2) == 0),
              "stone_bricks")
    # Inner floor with embers, seen from above.
    w.put(where, (y >= 138) & (y <= 139) & (r < R - 3) & (voxel.noise(p, 6, 18) > .38),
          [(5, "blackstone"), (2, "magma_block"), (1, "shroomlight")], seed=19)

    # Pinnacles on the buttresses that still stand, and one tall turret.
    for i in range(bays):
        t = i * step + step / 2
        px, pz = CX + 17.5 * np.cos(t), CZ + 17.5 * np.sin(t)
        h = 160 + 20 * np.cos(t - np.radians(300))
        if i in (1, 2):
            continue
        w.tube([(px, h - 16, pz, 2.4), (px, h - 2, pz, 2.2)], "stone_bricks")
        w.tube([(px, h - 2, pz, 3.0), (px, h, pz, 3.0)], "polished_deepslate")
        if i != 4:
            w.tube([(px, h, pz, 2.4), (px, h + 13, pz, .3)], "deepslate_tiles")
    t = np.radians(315)
    tx, tz = CX + 13 * np.cos(t), CZ + 13 * np.sin(t)
    wh, q = w.near((tx - 11, 140, tz - 11), (tx + 11, 228, tz + 11))
    rr = np.hypot(q[0] - tx, q[2] - tz)
    yy = q[1]
    body = (rr <= 7) & (rr > 4.6) & (yy >= 140) & (yy < 196)
    w.ramp(wh, body, .55 + (voxel.noise(q, 6, 21) - .5) * .5, STONE, seed=22)
    ang = np.arctan2(q[2] - tz, q[0] - tx)
    slot = (np.abs(((ang + np.pi / 4) % (np.pi / 2)) - np.pi / 4) < .2) & (yy >= 179) & (yy <= 190)
    w.cells[wh][body & slot] = AIR
    w.put(wh, (rr <= 4.6) & (yy >= 179) & (yy <= 190), "shroomlight")
    for c in (176, 195, 196):
        w.put(wh, (rr <= 8.3) & (rr > 4) & (yy == c), "polished_deepslate")
    cone = (yy >= 197) & (yy <= 224) & (rr <= 8 * (1 - (yy - 197) / 28)) & \
        ((voxel.noise(q, 4, 23) < .66) | (yy < 204))
    w.put(wh, cone, [(5, "deepslate_tiles"), (2, "deepslate_bricks"), (1, "cracked_deepslate_tiles")], seed=24)

    # Rubble at the foot.
    rs = np.random.default_rng(7)
    for i in range(70):
        t = rs.uniform(0, 2 * np.pi)
        d = rs.uniform(23, 42)
        bx, bz = int(CX + d * np.cos(t)), int(CZ + d * np.sin(t))
        col = np.nonzero(w.cells[:TOP + 8, bz, bx])[0]
        if not len(col):
            continue
        by = col.max()
        s = rs.integers(1, 4)
        wh, q = w.near((bx - s, by, bz - s), (bx + s, by + s, bz + s))
        w.put(wh, (np.abs(q[0] - bx) + np.abs(q[1] - by) + np.abs(q[2] - bz)) <= s + 1,
              [(3, "stone_bricks"), (2, "cracked_stone_bricks"), (2, "cobblestone"), (1, "tuff_bricks")], seed=25 + i)


# ---------------------------------------------------------------- dragon

SCALES = ["red_nether_bricks", "nether_wart_block", "red_concrete", "red_wool", "red_wool", "red_concrete_powder",
          "orange_terracotta", "orange_concrete"]
RIM_GREY = ["light_gray_concrete", "light_gray_concrete_powder"]


def spine():
    """Points x, y, z, radius and the direction of the back, from the tip of the tail to the skull."""
    pts = []

    def coil(deg, y, R, r, up=1.0, out=-.25):
        t = np.radians(deg)
        rad = np.array([np.cos(t), 0, np.sin(t)])
        b = unit(rad * out + np.array([0, up, 0]))
        pts.append((CX + R * np.cos(t), y, CZ + R * np.sin(t), r, *b))

    coil(30, 100, 64, .8, out=0)
    coil(8, 82, 60, 1.8, out=0)
    coil(-22, 66, 46, 2.8)
    coil(-70, 63, 33, 3.8)
    coil(-125, 68, 28, 4.8)
    coil(-180, 76, 27, 5.8)
    coil(-235, 86, 27, 6.6)
    coil(-290, 97, 27, 7.4)
    coil(-345, 108, 28, 8.4)
    coil(-400, 120, 29, 9.6, out=.1)     # the hips, front right
    coil(-440, 135, 28, 10.2, out=.2)
    for x, y, z, r, back in [
        (110, 150, 132, 11.6, (0, .8, -.5)),
        (95, 159, 133, 12.4, (.3, .9, -.2)),    # chest
        (83, 171, 134, 10.6, (.8, .6, -.1)),
        (79, 186, 135, 9.2, (1, .05, -.1)),
        (83, 200, 137, 8.4, (.95, .3, -.1)),
        (83, 213, 140, 8.0, (.6, .8, 0)),
        (75, 219, 144, 7.6, (0, 1, 0)),
        (66, 216, 149, 7.4, (-.2, 1, .1)),
    ]:
        pts.append((x, y, z, r, *unit(back)))
    return np.array(pts, float)


HEAD = np.array([68.0, 215.0, 148.0])
FWD = unit((-.82, -.17, .55))


def body(w):
    q = voxel.curve(spine(), 60)
    step = np.r_[0, np.linalg.norm(np.diff(q[:, :3], axis=0), axis=1)]
    s = np.cumsum(step)
    at = np.arange(0, s[-1], .6)
    q = np.stack([np.interp(at, s, q[:, i]) for i in range(7)], 1)
    q[:, 4:] /= np.linalg.norm(q[:, 4:], axis=1)[:, None]

    Y, Z, X = w.cells.shape
    best = np.full(w.cells.shape, 9.0, np.float32)
    idx = np.zeros(w.cells.shape, np.int32)
    for i, (x, y, z, r) in enumerate(q[:, :4]):
        where, p = w.near((x - r - 2, y - r - 2, z - r - 2), (x + r + 2, y + r + 2, z + r + 2))
        d = np.sqrt((p[0] - x) ** 2 + (p[1] - y) ** 2 + (p[2] - z) ** 2) - max(r, .9)
        near = d < best[where]
        best[where][near] = d[near]
        idx[where][near] = i
    yy, zz, xx = np.nonzero(best <= .25)
    k = idx[yy, zz, xx]
    c = q[k]
    o = np.stack([xx - c[:, 0], yy - c[:, 1], zz - c[:, 2]], 1)
    r = np.maximum(c[:, 3], 1)
    back = c[:, 4:7]
    tang = np.gradient(q[:, :3], axis=0)
    tang /= np.linalg.norm(tang, axis=1)[:, None]
    side = np.cross(tang[k], back)
    side /= np.linalg.norm(side, axis=1)[:, None]
    du = (o * back).sum(1) / r
    ds = (o * side).sum(1) / r
    theta = np.arctan2(ds, du)
    arc = at[k]

    # Scales: rows of overlapping plates, lit from above, darker towards the back edge of each.
    rows = (arc / 3.6 + .5 * (np.floor(theta * r / 3.4) % 2)) % 1
    up = o[:, 1] / r
    value = .53 + .29 * up + .16 * (rows - .5) - .2 * np.clip(du - .75, 0, 1) * 3 + \
        (voxel.noise((xx, yy, zz), 9, 40) - .5) * .22
    value += (voxel.grain((xx, yy, zz), 41) - .5) * .07
    ids = np.array([w.id(b) for b in SCALES], np.uint16)
    cells = ids[np.clip((value * len(SCALES)).astype(int), 0, len(SCALES) - 1)]

    # Pale edges on some of the scales that look up.
    edge = (rows < .2) & (up > .15) & (voxel.noise((xx, yy, zz), 6, 43) > .57) & (r > 3)
    cells[edge] = w.id(RIM_GREY[0])
    cells[edge & (up > .6)] = w.id(RIM_GREY[1])

    # Belly plates, lighter, with dark seams; fire glows through the seams of chest and throat.
    belly = du < -.45
    plate = (arc / 3.4) % 1
    bv = .55 + .3 * up + (voxel.noise((xx, yy, zz), 7, 42) - .5) * .4
    bids = np.array([w.id(b) for b in ["brown_terracotta", "terracotta", "orange_terracotta", "cut_sandstone",
                                       "smooth_sandstone"]], np.uint16)
    pale = bids[np.clip((bv * 2.2 + 2.2).astype(int), 0, 4)]
    pale[plate < .22] = w.id("brown_terracotta")
    hot = (plate < .24) & (arc > s[-1] - 100) & (du < -.62)
    pale[hot] = w.id("magma_block")
    pale[hot & (arc > s[-1] - 75) & (np.abs(ds) < .55)] = w.id("shroomlight")
    cells[belly] = pale[belly]
    cells[(np.abs(du + .45) < .07) & (r > 3)] = w.id("black_terracotta")
    w.cells[yy, zz, xx] = cells

    # Spines down the back.
    next_ = 6.0
    for i in range(len(q)):
        if at[i] < next_ or at[i] > s[-1] - 6:
            continue
        x, y, z, r = q[i, :4]
        b, t = q[i, 4:7], tang[i]
        L = 1.5 + r * .72
        next_ = at[i] + 2.6 + r * .42
        root = np.array([x, y, z]) + b * (r - .8)
        mid = root + b * L * .65 - t * L * .25
        tip = root + b * L - t * L * .8
        w.tube([(*root, .9 + r * .17), (*mid, .5 + r * .07), (*mid, .5 + r * .07)], "polished_blackstone", only="air")
        w.tube([(*mid, .5 + r * .07), (*tip, .25)], "bone_block", only="air")

    # The barbed blade at the end of the tail.
    tip, t = q[0, :3], unit(q[0, :3] - q[14, :3])
    n = unit(np.cross(t, (CX - tip[0], 0, CZ - tip[2])))
    m = unit(np.cross(n, t))
    where, p = w.near(tip - 20, tip + 20)
    rel = [p[i] - tip[i] for i in range(3)]
    f = sum(rel[i] * t[i] for i in range(3))
    g = sum(rel[i] * m[i] for i in range(3))
    h = sum(rel[i] * n[i] for i in range(3))
    wide = np.interp(f, [-3, 1, 3, 16], [0, 7.5, 6, 0])
    blade = (np.abs(g) <= wide) & (np.abs(h) <= 1.1) & (f > -3) & (f < 16)
    w.put(where, blade, "polished_blackstone")
    w.put(where, blade & (np.abs(g) > wide - 1.3), "bone_block")


# ---------------------------------------------------------------- legs

def limb(w, joints, seed=50):
    """A muscled leg through joints (x, y, z, radius), shaded from above."""
    q = np.array(joints, float)
    lo, hi = q[:, :3].min(0) - 12, q[:, :3].max(0) + 12
    where, p = w.near(lo, hi)
    d = np.full(p[0].shape, 1e9)
    for a, b in zip(q, q[1:]):
        d = voxel.blend(d, voxel.rod(p, a[:3], b[:3], a[3], b[3]), 2.0) if d.min() < 1e8 else voxel.rod(p, a[:3], b[:3], a[3], b[3])
    inside = d <= .2
    up = np.zeros(d.shape)
    up[:] = np.gradient(d, axis=0) if d.shape[0] > 1 else 0
    value = .55 + .3 * up + (voxel.noise(p, 3.4, seed) - .5) * .4
    w.ramp(where, inside, value, SCALES, rough=.04, seed=seed + 1)


def grip(w, deg, y, turn, size=1.0):
    """A hand on the face of the tower at `deg`, its toes reaching round it towards `turn`, each with a hooked claw."""
    def wall(d, yy, out):
        t = np.radians(d)
        R = np.interp(yy, [46, 60, 100, 140, 176], [22, 19, 17, 15.5, 15]) + out
        return np.array((CX + R * np.cos(t), yy, CZ + R * np.sin(t)))

    palm = wall(deg, y, 5.5)
    skin = [(2, "red_nether_bricks"), (2, "nether_wart_block"), (1, "red_terracotta")]
    for i, (dy, reach) in enumerate([(10, 17), (0, 25), (-10, 19)]):
        dy, reach = dy * size, reach * size * turn
        k = wall(deg + reach * .5, y + dy, 6.0)
        m = wall(deg + reach, y + dy * 1.1 - .5, 5.6)
        e = wall(deg + reach * 1.32, y + dy * 1.1 - 6, 2.0)
        w.tube([(*palm, 3.0), (*k, 2.2), (*m, 1.8)], skin, seed=63 + i)
        w.tube([(*k, 2.6), (*k, 2.6)], "red_terracotta")
        hook = wall(deg + reach * 1.3, y + dy * 1.1 - 1, 5.6)
        w.tube([(*m, 2.2), (*hook, 1.6), (*e, .35)], "smooth_quartz")
    # The thumb, under the palm.
    k = wall(deg - 3 * turn, y - 10 * size, 5.5)
    e = wall(deg + 6 * turn, y - 17 * size, 1.5)
    w.tube([(*palm, 3.0), (*k, 2.0)], skin, seed=66)
    w.tube([(*k, 2.1), (*((k + e) / 2 + (0, -1.5, 1.5)), 1.5), (*e, .35)], "smooth_quartz")


def frame_of(deg):
    t = np.radians(deg)
    return np.array((np.cos(t), 0, np.sin(t))), np.array((-np.sin(t), 0, np.cos(t))), np.array((CX, 0.0, CZ))


def perch(w, deg, y, reach):
    """A balcony on corbels that juts out of the tower, its end broken. Gives the place of the wrist above it."""
    out, along, axis = frame_of(deg)
    mid = axis + out * reach * .7 + (0, y, 0)
    where, p = w.near(mid - (reach, 14, reach), mid + (reach, 4, reach))
    r = (p[0] - CX) * out[0] + (p[2] - CZ) * out[2]
    a = (p[0] - CX) * along[0] + (p[2] - CZ) * along[2]
    slab = (r > 14) & (r <= reach) & (np.abs(a) <= 7.5) & (p[1] <= y) & (p[1] >= y - 2)
    w.ramp(where, slab, .55 + (p[1] - y) * .12, STONE, seed=160)
    w.put(where, slab & (p[1] == y) & ((r > reach - 1.5) | (np.abs(a) > 6)), "smooth_stone")
    depth = y - 2 - p[1]
    corbel = (r > 14) & (depth > 0) & (depth <= 10) & (r <= reach - 3 - depth * 1.5) & (np.abs(np.abs(a) - 5) <= 1.3)
    w.put(where, corbel, [(2, "stone_bricks"), (1, "polished_tuff")], seed=161)
    return axis + out * (reach - 8) + (0, y + 4, 0)


def talons(w, deg, y, reach):
    """Three thick fingers from the wrist, over the lip and hooked under it, with claws of quartz."""
    out, along, axis = frame_of(deg)

    def at(r, up, a):
        return axis + out * r + along * a + (0, y + up, 0)

    skin = [(2, "red_wool"), (2, "red_concrete"), (1, "red_concrete_powder")]
    wrist = at(reach - 8, 4, 0)
    for i, a in enumerate((-8, 0, 8)):
        k = at(reach - 2, 5, a * .85)
        m = at(reach + 3.5, 2, a)
        e = at(reach + 2.5, -4, a)
        tip = at(reach - 2.5, -8.5, a)
        w.tube([(*wrist, 3.4), (*k, 2.6), (*m, 2.1)], skin, seed=162 + i)
        w.tube([(*k, 3.0), (*k, 3.0)], "red_concrete_powder")
        w.tube([(*m, 2.1), (*e, 1.6), (*tip, .3)], "smooth_quartz")


def muscle(w, c, r, seed):
    where, p = w.near(np.array(c) - max(r) - 2, np.array(c) + max(r) + 2)
    value = .54 + .32 * (p[1] - c[1]) / r[1] + (voxel.noise(p, 3.4, seed) - .5) * .4
    w.ramp(where, voxel.egg(p, c, r) <= 0, value, SCALES, rough=.04, seed=seed + 1)


def spur(w, a, b, r=2.0):
    a, b = np.array(a, float), np.array(b, float)
    b = a + (b - a) * .72
    mid = (a + b) / 2 + (0, 1.0, 0)
    w.tube([(*a, r * 1.5), (*mid, r * .9)], "nether_bricks", only="air")
    w.tube([(*mid, r * .9), (*b, .25)], "bone_block", only="air")


def wall_point(deg, y, R):
    t = np.radians(deg)
    return np.array((CX + R * np.cos(t), y, CZ + R * np.sin(t)))


def legs(w):
    # Fore legs: each hand hooks over the edge of a broken balcony, where it stands free against the sky.
    a = perch(w, 104, 130, 33)
    limb(w, [(94, 156, 138, 8.5), (73, 147, 140, 5.6), (*a, 4.2)])
    muscle(w, (90, 153, 137), (10, 11, 9), 50)
    spur(w, (73, 147, 140), (60, 148, 138), 2.4)
    talons(w, 104, 130, 33)
    b = perch(w, 18, 135, 33)
    limb(w, [(108, 154, 130, 8), (139, 158, 136, 5.6), (*b, 4.2)])
    muscle(w, (112, 153, 131), (10, 11, 9), 51)
    spur(w, (139, 158, 136), (152, 162, 141), 2.4)
    talons(w, 18, 135, 33)
    # Hind legs, one on each side of the coil where it passes the east face: knee up and forward, hock back.
    a = wall_point(58, 78, 24)
    limb(w, [(134, 107, 119, 9.5), (155, 112, 142, 6), (146, 90, 143, 3.8), (*a, 3.6)], 52)
    muscle(w, (139, 105, 123), (10, 12, 10), 52)
    spur(w, (155, 112, 142), (166, 119, 150), 2.2)
    grip(w, 58, 78, 1, 1.15)
    a = wall_point(-12, 84, 24)
    limb(w, [(136, 107, 105, 9), (166, 114, 93, 5.6), (159, 92, 84, 3.6), (*a, 3.4)], 54)
    muscle(w, (142, 106, 101), (11, 12, 10), 54)
    spur(w, (166, 114, 93), (178, 121, 87), 2.0)
    grip(w, -12, 84, -1, 1.1)


# ---------------------------------------------------------------- wings

MEMBRANE = ["red_nether_bricks", "nether_wart_block", "red_concrete", "red_wool", "red_terracotta",
            "orange_terracotta", "orange_concrete", "orange_concrete"]


def sample(line, u):
    q = voxel.curve(line, 30)
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]
    return np.stack([np.interp(u * d[-1], d, q[:, i]) for i in range(3)], 1), d[-1]


def web(w, a, b, scallop, billow, shade, seed):
    """Skin between two bones (lines of points): pulled in at the free edge and filled out like a sail."""
    U, V = 260, 260
    u = np.linspace(0, 1, U)
    A, la = sample(a, u)
    B, lb = sample(b, u)
    v = np.linspace(0, 1, V)
    bell = np.sin(np.pi * v)
    normal = np.cross(A[-1] - A[0], B[-1] - B[0])
    normal = normal / np.linalg.norm(normal) if np.linalg.norm(normal) > 1 else np.array([0, 0, -1.0])
    if normal[2] > 0:
        normal = -normal
    ids = np.array([w.id(n) for n in MEMBRANE], np.uint16)
    for j in range(V):
        reach = 1 - scallop * bell[j] ** .8
        uu = u * reach
        Aj = np.stack([np.interp(uu, u, A[:, i]) for i in range(3)], 1)
        Bj = np.stack([np.interp(uu, u, B[:, i]) for i in range(3)], 1)
        pt = Aj * (1 - v[j]) + Bj * v[j] + normal * (billow * bell[j] * np.sin(np.pi * u * .85))[:, None]
        c = np.rint(pt).astype(int)
        ok = ((c >= 0) & (c < SIZE)).all(1)
        fold = min(v[j], 1 - v[j])          # 0 at a bone, .5 midway
        val = shade + .50 * u + .42 * fold + .03
        val = val + (voxel.noise((c[:, 0], c[:, 1], c[:, 2]), 13, seed) - .5) * .2
        val = np.where(fold < .05, val - .22, val)
        val = np.where(u > .978, .2, val)
        k = ids[np.clip((val * len(ids)).astype(int), 0, len(ids) - 1)]
        cx, cy, cz = c[ok].T
        free = w.cells[cy, cz, cx] == AIR
        w.cells[cy[free], cz[free], cx[free]] = k[ok][free]


def bone(w, line, r0, r1, seed=70):
    q = voxel.curve(line, 10)
    r = np.linspace(r0, r1, len(q))
    pts = np.column_stack([q, r])
    w.tube(pts, [(3, "red_concrete"), (2, "red_wool"), (1, "nether_wart_block")], seed=seed)
    # A light ridge along the top, so that each bone reads.
    top = pts.copy()
    top[:, 1] += r * .7
    top[:, 2] += r * .35
    top[:, 3] = np.maximum(r * .45, .55)
    w.tube(top, [(3, "light_gray_concrete"), (2, "light_gray_concrete_powder"), (2, "red_concrete_powder")], seed=seed)
    w.bones.append(q)


def wing(w, shoulder, elbow, wrist, tips, hip, shade, seed):
    S, E, W = (np.array(v, float) for v in (shoulder, elbow, wrist))
    fingers = [[tuple(W), tuple(m), tuple(t)] for m, t in tips]
    for i, (a, b) in enumerate(zip(fingers, fingers[1:])):
        web(w, a, b, .24, 7, shade, seed + i)
    # From the last finger back to the hip.
    mid = (E + np.array(hip)) / 2 + (0, -6, -3)
    inner = [tuple(E), tuple(mid), hip]
    web(w, fingers[-1], [tuple(W), tuple(E), tuple((E + np.array(hip)) / 2 - (0, 14, 4))], .2, 5, shade - .02, seed + 7)
    web(w, [tuple(E), tuple((E + W) / 2 + (0, -20, -3)), fingers[-1][-1]], inner, .22, 6, shade - .04, seed + 8)
    web(w, inner, [tuple(E), tuple(S), tuple(S + (np.array(hip) - S) * .45)], .05, 3, shade - .08, seed + 9)
    # The skin in front of the arm, from shoulder to wrist.
    web(w, [tuple(S), tuple(E), tuple(W)], [tuple(S), tuple((S + W) / 2 + (0, 1, 3)), tuple(W)], .0, 2, shade - .1, seed + 10)

    bone(w, [tuple(S), tuple((S + E) / 2 + (0, 3, 1)), tuple(E)], 6.0, 3.8)
    bone(w, [tuple(E), tuple((E + W) / 2 + (0, 3, 1)), tuple(W)], 4.0, 3.0)
    w.tube([(*E, 5.0), (*E, 5.0)], "red_wool")
    w.tube([(*W, 4.4), (*W, 4.4)], "red_concrete")
    for f in fingers:
        bone(w, f, 2.7, .55)
        end, prev = np.array(f[-1]), np.array(f[-2])
        d = unit(end - prev)
        w.tube([(*end, .8), (*(end + d * 4 + (0, -2, 0)), .2)], "bone_block", only="air")
    # The thumb, hooked, and a spur at the elbow.
    side = np.sign(W[0] - S[0])
    w.tube([(*W, 2.6), (*(W + (side * 1, 11, 6)), 1.8), (*(W + (side * 1, 17, 9)), 1.3)], "polished_blackstone")
    w.tube([(*(W + (side * 1, 17, 9)), 1.3), (*(W + (side * 4, 20, 13)), .8), (*(W + (side * 8, 17, 14)), .3)],
           "bone_block")
    w.tube([(*E, 2.4), (*(E + (-side * 1, 9, -2)), 1.2), (*(E + (-side * 3, 14, -5)), .25)], "bone_block", only="air")


def tear(w, c, rx, ry, seed):
    where, p = w.near((c[0] - rx - 3, c[1] - ry - 3, 60), (c[0] + rx + 3, c[1] + ry + 3, 130))
    skin = np.isin(w.cells[where], [w.id(n) for n in MEMBRANE])
    d = np.sqrt(((p[0] - c[0]) / rx) ** 2 + ((p[1] - c[1]) / ry) ** 2) + (voxel.noise((p[0], p[1], p[0] * 0), 3, seed) - .5) * 1.1
    w.cells[where][skin & (d < 1)] = AIR
    rim = skin & (d >= 1) & (d < 1.3)
    w.put(where, rim, "nether_wart_block")


def wings(w):
    # The wing to the east, seen nearly open.
    wing(w, (116, 162, 128), (142, 193, 108), (163, 241, 106),
         [((188, 272, 96), (214, 278, 82)),
          ((200, 246, 88), (221, 214, 80)),
          ((188, 222, 88), (204, 170, 86)),
          ((168, 208, 94), (166, 146, 100))],
         (130, 134, 114), .26, 80)
    # The wing to the west, behind the neck, raised higher.
    wing(w, (96, 165, 124), (72, 200, 100), (51, 249, 96),
         [((30, 275, 90), (10, 281, 84)),
          ((20, 248, 82), (3, 217, 84)),
          ((30, 225, 82), (16, 175, 90)),
          ((48, 212, 88), (50, 151, 96))],
         (84, 140, 100), .22, 90)
    for i, (x, y, rx, ry) in enumerate([(197, 196, 4, 9), (181, 232, 3, 5), (151, 172, 4, 6), (28, 205, 4, 8),
                                        (37, 245, 3, 5), (66, 168, 3, 6)]):
        tear(w, (x, y), rx, ry, 120 + i)


# ---------------------------------------------------------------- head

def head(w):
    f = FWD
    s = unit(np.cross(f, (0, 1, 0)))        # to the dragon's right
    u = np.cross(s, f)
    O = HEAD

    K = 1.22

    def P(a, b, c):
        return O + (f * a + u * b + s * c) * K

    where, p = w.near(O - 58, O + 58)
    rel = [p[i] - O[i] for i in range(3)]
    a = sum(rel[i] * f[i] for i in range(3)) / K
    b = sum(rel[i] * u[i] for i in range(3)) / K
    c = sum(rel[i] * s[i] for i in range(3)) / K
    L = (a, b, c)

    # Upper head: skull, a long snout with a nose boss, heavy brows and cheeks.
    skull = voxel.egg(L, (4, 2.5, 0), (10, 8, 8.5))
    snout = voxel.rod((a, b * 1.35, c * .95), (8, 3.2, 0), (32, 0.6, 0), 6.2, 3.3)
    nose = voxel.egg(L, (31, 1.6, 0), (4.5, 3.6, 4.3))
    d = voxel.blend(voxel.blend(skull, snout, 3), nose, 2)
    for k in (-1, 1):
        d = voxel.blend(d, voxel.rod(L, (13, 6.6, k * 4.6), (2, 8.4, k * 7.0), 2.0, 2.6), 1.5)   # brow
        d = voxel.blend(d, voxel.rod(L, (14, -1, k * 5), (0, -2, k * 7.6), 1.8, 3.2), 1.5)        # cheek
    # The roof of the mouth rises to the front.
    d = np.maximum(d, -(b - np.interp(a, [0, 8, 34], [-7, -2.6, -.6])) * np.where(a > 5, 1.0, 0))
    upper = d <= .2
    n = voxel.noise(p, 3, 45)
    val = .52 + .045 * b + (n - .5) * .34
    w.ramp(where, upper, val, SCALES, rough=.04, seed=46)
    ridge = upper & (np.abs(c) < 1.3) & (b > 3) & (a > 9)
    w.put(where, ridge, "polished_blackstone")

    # Lower jaw, dropped wide.
    ja = np.radians(31)
    hinge = (2.0, -4.5)
    ga = np.cos(ja) * (a - hinge[0]) - np.sin(ja) * (b - hinge[1])
    gb = np.sin(ja) * (a - hinge[0]) + np.cos(ja) * (b - hinge[1])
    J = (ga, gb, c)
    jaw = voxel.rod((ga, gb * 1.55, c), (0, -1, 0), (27, 0, 0), 5.8, 2.7)
    for k in (-1, 1):
        jaw = voxel.blend(jaw, voxel.rod(J, (0, 0, k * 5.4), (24, .2, k * 2.2), 2.6, 1.5), 1.5)
    jaw = np.maximum(jaw, gb - 1.2)
    low = jaw <= .2
    w.ramp(where, low, .47 + .06 * gb + (n - .5) * .34, SCALES, rough=.04, seed=47)
    w.put(where, low & (gb < -2) & (np.abs(c) < 3.2), [(1, "orange_terracotta"), (1, "terracotta")], seed=48)
    w.put(where, low & (gb < -2.2) & (np.abs(c) < 3) & ((ga % 4) < 1), "magma_block")
    # Mouth: a red palate and tongue, the throat ablaze.
    w.put(where, low & (gb > -.3) & (np.abs(c) < 3.4), "red_concrete")
    floor = np.interp(a, [0, 8, 34], [-7, -2.6, -.6])
    w.put(where, upper & (b < floor + 1.6) & (np.abs(c) < 3.6) & (a > 6), "red_concrete")
    throat = (voxel.egg(L, (7, -5, 0), (6, 4.5, 4.2)) < 0)
    w.put(where, throat, [(3, "shroomlight"), (1, "ochre_froglight[axis=y]"), (1, "orange_stained_glass")], seed=49)
    tongue = voxel.rod(J, (3, 1.2, 0), (17, 2.0, 0), 2.0, 1.3)
    w.put(where, tongue <= .1, "magma_block", only="air")

    # Teeth.
    def tooth(root, tip, r):
        w.tube([(*root, r * K), (*(root * .5 + tip * .5), r * .6 * K), (*tip, .2)], "bone_block")

    def J2W(x, y, z):
        return P(hinge[0] + np.cos(ja) * x + np.sin(ja) * y, hinge[1] - np.sin(ja) * x + np.cos(ja) * y, z)

    for k in (-1, 1):
        for x, ln, r in [(31.5, 8, 1.35), (27, 4.5, .95), (23, 7, 1.2), (19, 4, .9), (15, 5, 1.0), (11.5, 3.5, .8)]:
            y0 = np.interp(x, [0, 8, 34], [-7, -2.6, -.6]) + .6
            wide = np.interp(x, [8, 20, 31], [5.6, 4.2, 3.0])
            tooth(P(x, y0, k * wide), P(x - ln * .15, y0 - ln, k * (wide + .5)), r)
        for x, ln, r in [(25.5, 7, 1.3), (21, 3.8, .9), (17, 5.2, 1.0), (13, 3.2, .8), (9.5, 3.8, .8)]:
            wide = np.interp(x, [0, 24], [5.6, 2.6])
            tooth(J2W(x, .6, k * wide), J2W(x + .4, .6 + ln, k * (wide + .5)), r)

    # Eyes: a blaze under the brow, with a slit.
    for k in (-1, 1):
        sock = voxel.egg(L, (10.5, 4.6, k * 7.0), (3.8, 2.4, 2.4)) < 0
        w.put(where, sock, "black_concrete")
        iris = (voxel.egg(L, (10.8, 4.5, k * 7.6), (2.8, 1.6, 2.2)) < 0)
        w.put(where, iris, "ochre_froglight[axis=y]")
        w.put(where, iris & (np.abs(a - 10.9) < .45), "black_concrete")
        w.tube([(*P(15, 5.2, k * 5.4), 1.0), (*P(10, 7.6, k * 7.6), 1.6), (*P(4, 9, k * 7.8), 1.5)],
               "polished_blackstone", only="air")
        # Nostrils.
        nos = voxel.egg(L, (33.2, 3.2, k * 2.4), (1.6, 1.4, 1.3)) < 0
        w.put(where, nos, "black_concrete")
        w.put(where, voxel.egg(L, (32.6, 3.0, k * 2.3), (.9, .9, .9)) < 0, "magma_block")

        # Horns: a great pair sweeping back and up, a lesser pair below, spikes on cheek and chin.
        def horn(pts, dark=2):
            q = voxel.curve([(*P(x, y, k * z), r) for x, y, z, r in pts], 8)
            cut = len(q) // dark
            w.tube(q[:cut + 1], "brown_terracotta")
            tipn = int(len(q) * .72)
            w.tube(q[cut:tipn + 1], "bone_block")
            w.tube(q[tipn:], "smooth_quartz")

        horn([(2, 7, 4.5, 3.2), (-8, 13, 7.5, 2.5), (-19, 16, 10, 1.8), (-30, 22, 11, .25)], 4)
        horn([(-1, 2.5, 7, 2.3), (-10, 3.5, 11, 1.6), (-19, 8, 13, .25)])
        horn([(2, -2, 7, 1.6), (-6, -5, 11, 1.0), (-12, -4, 13.5, .2)])
        horn([(8, -2.5, 6.4, 1.2), (2, -7, 8.5, .7), (-2, -9, 9.5, .2)])
        horn([(11, 7.4, 3.4, 1.4), (6, 12, 4.2, .2)])
    for x, ln in [(29, 5.5), (25, 3.5), (21, 3), (17, 2.5)]:
        y0 = np.interp(x, [17, 30], [6.2, 4.2])
        w.tube([(*P(x, y0, 0), 1.2), (*P(x - ln * .7, y0 + ln, 0), .2)], "bone_block")
    for x, ln in [(22, 4), (16, 5), (10, 4.5), (4, 4)]:
        w.tube([(*J2W(x, -3.2, 0), 1.3), (*J2W(x - ln * .8, -3.2 - ln, 0), .2)], "bone_block", only="air")


# ---------------------------------------------------------------- fire and lava

JET = unit((-.66, -.29, .70))


def fire(w):
    s = unit(np.cross(JET, (0, 1, 0)))
    u = np.cross(s, JET)
    start = HEAD + FWD * 17 + np.cross(unit(np.cross(FWD, (0, 1, 0))), FWD) * -9
    length = 79.0
    lo = np.minimum(start, start + JET * length) - 16
    hi = np.maximum(start, start + JET * length) + 16
    where, p = w.near(lo, hi)
    rel = [p[i] - start[i] for i in range(3)]
    f = sum(rel[i] * JET[i] for i in range(3))
    g = sum(rel[i] * s[i] for i in range(3))
    h = sum(rel[i] * u[i] for i in range(3))
    t = np.clip(f / length, 0, 1)
    R = np.interp(t, [0, .15, .45, .8, 1], [3.0, 5.0, 9.5, 14.5, 13.0])
    # Three tongues towards the end.
    R = R * (1 + .32 * t * np.sin(3 * np.arctan2(h, g) + f * .09))
    radial = np.hypot(g, h) / R
    # Noise drawn out along the jet, so that it has streaks and tongues.
    n = voxel.noise((f * .42, g + 40, h + 40), 4.2, 100) * .65 + voxel.noise((f * .6, g, h), 2.6, 101) * .35
    tip = np.clip((t - .72) / .28, 0, 1)
    flame = (f > -3) & (f < length) & (radial + (n - .5) * (.8 + 2.4 * t) + tip * .62 < 1.0)
    v = t * 1.04 + radial * .2 + (n - .5) * .6
    shell = radial + (n - .5) * 1.2 > .84
    # Lamps inside, which shine by themselves, and a thin skin of glass around them.
    layers = [(.40, [(3, "ochre_froglight[axis=y]"), (1, "pearlescent_froglight[axis=y]")], "yellow_stained_glass"),
              (.62, [(3, "ochre_froglight[axis=y]"), (2, "yellow_concrete"), (1, "glowstone")], "yellow_stained_glass"),
              (.88, [(3, "shroomlight"), (2, "orange_concrete"), (1, "yellow_concrete")], "orange_stained_glass"),
              (.99, [(3, "orange_concrete"), (2, "red_concrete"), (1, "shroomlight")], "orange_stained_glass"),
              (9, [(2, "magma_block"), (2, "red_concrete"), (2, "nether_wart_block")], "red_stained_glass")]
    low = -9
    for k, (high, inner, skin) in enumerate(layers):
        band = flame & (v >= low) & (v < high)
        w.put(where, band & ~shell, inner, seed=130 + k, only="air")
        w.put(where, band & shell, [(2, skin), (1, inner[0][1])], seed=135 + k, only="air")
        low = high
    rs = np.random.default_rng(5)
    for _ in range(26):
        t = rs.uniform(.6, 1.05)
        a = rs.uniform(0, 2 * np.pi)
        d = np.interp(t, [0, .45, .8, 1], [3, 7, 11, 11]) * rs.uniform(1.0, 1.35)
        x, y, z = (start + JET * length * t + (s * np.cos(a) + u * np.sin(a)) * d).astype(int)
        if 2 < x < SIZE[0] - 3 and w.get(x, y, z) == "air":
            w.set(x, y, z, ["magma_block", "shroomlight", "orange_stained_glass"][rs.integers(3)])
    firelight(w, start)


def firelight(w, start):
    """What the jet shines on is painted warmer and paler, so that the glow shows by day too."""
    where, p = w.near(start - 46, start + 46)
    d = np.full(p[0].shape, 1e9)
    for k in (0, 7, 14, 22, 30, 40):
        d = np.minimum(d, voxel.ball(p, start + JET * k, 0))
    part = w.cells[where]
    glow = np.clip((40 - d) / 30, 0, 1) + (voxel.grain(p, 140) - .5) * .5
    warm = {a: b for a, b in zip(SCALES[:-1], SCALES[1:])}
    warm.update({a: b for a, b in zip(MEMBRANE[:-1], MEMBRANE[1:]) if a != b and a not in warm})
    warm.update({"brown_terracotta": "orange_terracotta", "terracotta": "orange_concrete",
                 "orange_terracotta": "orange_concrete", "cut_sandstone": "yellow_terracotta",
                 "smooth_sandstone": "yellow_concrete_powder", "light_gray_concrete": "orange_terracotta"})
    for threshold in (.45, .9):
        old = part.copy()
        for a, b in warm.items():
            if a in w.names:
                part[(old == w.id(a)) & (glow > threshold)] = w.id(b)


def river(w, deg, half, ledge, seed):
    """Lava wells out of a crack at the foot of the tower, runs down a channel, drops to a ledge of rock and on."""
    t0 = np.radians(deg)
    level, d = None, 24.0
    end = None
    while d < 80:
        t = t0 + .11 * np.sin(d * .17 + seed * 2.1)
        ux, uz = np.cos(t), np.sin(t)
        x, z = int(round(CX + d * ux)), int(round(CZ + d * uz))
        col = np.nonzero(w.cells[:TOP + 6, z, x])[0]
        top = col.max() if len(col) else -1
        if level is not None and d > 36 and (top < level - 7 or d > 62):
            end = (d, t)
            break
        level = min(top - 1, TOP - 1) if level is None else max(min(level, top - 1), level - 1, 40)
        wide = max(1, int(round(half * min(1, .35 + (d - 22) / 30) + np.sin(d * .6 + seed) * .8)))
        for k in np.arange(-wide - 1, wide + 1.5, .5):
            qx, qz = int(round(x - uz * k)), int(round(z + ux * k))
            above = w.cells[level + 1:level + 14, qz, qx]
            if abs(k) <= wide:
                above[:] = AIR
                w.set(qx, level, qz, "lava")
                w.set(qx, level - 1, qz, "magma_block")
                w.set(qx, level - 2, qz, "blackstone")
            elif w.get(qx, level, qz) != "lava":
                w.set(qx, level, qz, "blackstone" if (int(d) + seed) % 5 else "magma_block")
                w.set(qx, level - 1, qz, "blackstone")
        d += .5
    if end is None:
        return
    d, t = end
    ux, uz = np.cos(t), np.sin(t)
    # Ledges of rock under the lip, each catching only one side of the curtain: it pours on unevenly.
    for n, (h, side, far) in enumerate([(ledge, .75, d + 2.0), (ledge - 17, -.7, d + 3.0)]):
        s = half * .55 + 2.5
        lx, lz = CX + far * ux - uz * half * side, CZ + far * uz + ux * half * side
        where, q = w.near((lx - s - 4, h - 14, lz - s - 4), (lx + s + 4, h, lz + s + 4))
        under = (h - q[1]) / 12
        rock = (np.hypot(q[0] - lx, q[2] - lz) + (voxel.noise(q, 4, 150 + seed) - .5) * 4 < s * (1 - under)) & (q[1] <= h)
        w.ramp(where, rock, (q[1] - h) / 12 + .85, ["blackstone", "deepslate", "cobbled_deepslate", "tuff"], seed=151 + n)
    # The curtain: in each column of its width the lava runs out until nothing but air is under it, and drops there.
    springs = []
    for k in np.arange(-half, half + .5, .7):
        if (int(k + 20) + seed * 2) % 8 == 5:
            continue
        cell = lambda out: (int(round(CX + out * ux - uz * k)), int(round(CZ + out * uz + ux * k)))
        out = d - 3
        while out < d + 9:
            qx, qz = cell(out)
            if not (w.cells[ledge + 2:level + 1, qz, qx] != AIR).any():
                break
            out += .5
        for back in np.arange(d - 3, out, .5):
            bx, bz = cell(back)
            w.cells[level + 1:level + 6, bz, bx] = AIR
            w.set(bx, level, bz, "lava")
            w.set(bx, level - 1, bz, "magma_block")
        deep = 2 if abs(k) < half * .5 else 1
        for more in range(deep):
            qx, qz = cell(out + more)
            w.cells[level, qz, qx] = AIR
            springs.append((qx, level, qz))
    w.flow(springs, "lava")


def lava(w):
    # Glowing cracks over the crag.
    where, p = w.near((CX - 80, 0, CZ - 80), (CX + 80, TOP + 3, CZ + 80))
    surf = w.surface()[where]
    n = voxel.noise((p[0], p[1] * .5, p[2]), 17, 110) + (voxel.noise(p, 5, 111) - .5) * .25
    zone = voxel.noise(p, 30, 112)
    crack = surf & (np.abs(n - .5) < .016) & (zone > .43)
    w.put(where, crack, [(3, "magma_block"), (2, "shroomlight")], seed=113, only="solid")

    for i, (deg, half, ledge) in enumerate([(80, 6, 30), (128, 3, 32), (24, 4, 28)]):
        river(w, deg, half, ledge, i)
    # A thin spill from a crack in the flank.
    for deg, y in [(52, 30)]:
        t = np.radians(deg)
        for d in range(70, 10, -1):
            x, z = int(CX + d * np.cos(t)), int(CZ + d * np.sin(t))
            if w.cells[y, z, x] != AIR:
                qx, qz = int(round(CX + (d + 1) * np.cos(t))), int(round(CZ + (d + 1) * np.sin(t)))
                w.cells[y - 1:y + 2, z, x] = w.id("magma_block")
                w.set(x, y, z, "lava")
                w.flow([(qx, y, qz)], "lava")
                break
    # Embers in the cracked underside.
    under = surf & (p[1] < 34) & (voxel.noise(p, 4, 114) > .76)
    w.put(where, under, [(2, "magma_block"), (1, "shroomlight")], seed=115, only="solid")


def hide(w, at, way):
    """A shroomlight set into the surface that one meets going `way` from `at`, behind a trapdoor that lets it out."""
    step = {"down": (0, -1, 0), "south": (0, 0, 1), "east": (1, 0, 0)}[way]
    grate = {"down": "mangrove_trapdoor[half=top]", "south": "mangrove_trapdoor[open=true,facing=south]",
             "east": "mangrove_trapdoor[open=true,facing=east]"}[way]
    x, y, z = (int(round(v)) for v in at)
    seen = False
    for _ in range(24):
        if not all(1 <= v < SIZE[i] - 1 for i, v in enumerate((x, y, z))):
            return
        if w.cells[y, z, x] != AIR:
            seen = True
        elif seen:
            w.set(x - step[0], y - step[1], z - step[2], "shroomlight")
            w.set(x, y, z, grate)
            return
        x, y, z = x + step[0], y + step[1], z + step[2]


def lamps(w):
    """Lamps for the night, in the wing bones, under the coils and under the cornices."""
    for q in w.bones:
        d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]
        for k, at in enumerate(np.arange(4, d[-1] - 3, 7.5)):
            pt = [np.interp(at, d, q[:, i]) for i in range(3)]
            hide(w, pt, "south" if k % 3 else "down")
    q = voxel.curve(spine(), 60)
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q[:, :3], axis=0), axis=1))]
    for k, at in enumerate(np.arange(20, d[-1] - 8, 9)):
        pt = [np.interp(at, d, q[:, i]) for i in range(3)]
        hide(w, pt, "down")
        if k % 2:
            hide(w, pt, "south")
    for y in (58, 84, 114, 143):
        for deg in range(10, 360, 30):
            t = np.radians(deg)
            hide(w, (CX + 17.5 * np.cos(t), y + 1, CZ + 17.5 * np.sin(t)), "down")
    for pt in [(75, 214, 146), (92, 160, 136), (104, 156, 132), (66, 210, 150), (141, 108, 122), (146, 108, 98),
               (80, 150, 134), (137, 150, 128)]:
        hide(w, pt, "down")
        hide(w, pt, "south")


def build():
    w = voxel.World(*SIZE)
    w.bones = []
    crag(w)
    w.stage("crag")
    tower(w)
    w.stage("tower")
    body(w)
    w.stage("coils")
    legs(w)
    w.stage("claws")
    wings(w)
    w.stage("wings")
    head(w)
    w.stage("head")
    lava(w)
    w.stage("lava")
    fire(w)
    lamps(w)
    w.stage("fire")
    return w


SHOTS = {
    "hero": ["--from", "185,70,545", "--to", "108,141,125", "--fov", "40", "--time", "day"],
    "hero_dusk": ["--from", "55,28,500", "--to", "110,139,125", "--fov", "43", "--time", "dusk"],
    "close": ["--from", "95,190,290", "--to", "54,205,160", "--fov", "40", "--time", "dusk"],
    "fire": ["--from", "88,186,296", "--to", "47,184,160", "--fov", "42", "--time", "night"],
    "eye": ["--from", "70,200,238", "--to", "58,203,160", "--fov", "40", "--time", "night"],
    "coils": ["--from", "255,115,240", "--to", "118,120,112", "--fov", "42", "--time", "day"],
    "tower": ["--from", "-205,235,-175", "--to", "108,140,115", "--fov", "42", "--time", "dusk"],
    "night": ["--from", "150,75,495", "--to", "108,142,120", "--fov", "42", "--time", "night"],
}


if __name__ == "__main__":
    build().save(sys.argv[1])
