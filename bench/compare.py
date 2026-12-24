#!/usr/bin/env python3
"""Times Clot beside other programs that draw a .litematic without a window. See README.md in this folder.

    python3 compare.py setup [--tools DIR]
    python3 compare.py run --clot PATH [--jar PATH] [--builds DIR] [--out DIR]

Standard library only; Pillow, if installed, makes the check of the pictures faster and a sheet of them.
"""

import argparse
import atexit
import base64
import ctypes
import gzip
import hashlib
import io
import json
import math
import os
import platform
import queue
import random
import shutil
import statistics
import struct
import subprocess
import sys
import tarfile
import tempfile
import threading
import time
import urllib.request
import zipfile
import zlib
from pathlib import Path

WINDOWS = os.name == "nt"
MAC = sys.platform == "darwin"
EXE = ".exe" if WINDOWS else ""
SKY = "#99c9f0"
# How steeply all look down, in degrees.
PITCH = 35

# ---------------------------------------------------------------------------------------------------------------------
# The rivals, pinned. The hashes are the ones that GitHub lists for the assets of the releases.

BLOCKSCOPE = "0.5.2"
BLOCKSCOPE_ASSETS = {
    ("Windows", "x86_64"): ("x86_64-pc-windows-msvc.zip", "6d93af421d957c6acbbeece433695967e3a98e318c7d151ebe8aa36e8ef19106"),
    ("Darwin", "arm64"): ("aarch64-apple-darwin.tar.gz", "29a9016cd7c49ae98af3fdf4f6c61118dab380ba2b2887b7f06210914498247c"),
    ("Darwin", "x86_64"): ("x86_64-apple-darwin.tar.gz", "d90026a26833b76d23801f0e04072e7f0abf74881b4f0324db5172fe0b52ee29"),
    ("Linux", "x86_64"): ("x86_64-unknown-linux-gnu.tar.gz", "d1fa0ae4c85d48abdf2b1aa1f67bdd02b605c4b30a0436d62342dadbd1658098"),
    ("Linux", "arm64"): ("aarch64-unknown-linux-musl.tar.gz", "b23d91dd393de17b302b41618b1fac76a1d7a8f57b603e21d405ca248531bfcf"),
}
NUCLEATION = "0.22.0"
NUCLEATION_ASSETS = {
    ("Windows", "x86_64"): ("windows-x86_64.zip", "cf10cda49987832b45fdca280b2879d3b6fb76b7a0586c05242dd23e3a6fe612"),
    ("Darwin", "arm64"): ("macos-aarch64.tar.gz", "e6893947cfbe184ffa024588cd63bff076cb667b07daebab64b84ddee60b2929"),
    ("Linux", "x86_64"): ("linux-x86_64.tar.gz", "c4b9061dabb79f8422a045c9389332e3bea13edcd744708aa8a57c2057871611"),
}
DEEPSLATE_REPO = "https://github.com/Philogag/deepslate-mcp.git"
DEEPSLATE_COMMIT = "2f99c4f586753d2a60a343186aec813e34a78b90"


def machine():
    m = platform.machine().lower()
    return "arm64" if m in ("arm64", "aarch64") else "x86_64"


def default_tools():
    return Path(tempfile.gettempdir()) / "clot-bench-rivals"


# ---------------------------------------------------------------------------------------------------------------------
# NBT, enough to read a .litematic and to write a structure file, which deepslate-mcp can read.


class Nbt:
    def __init__(self, data):
        self.d = data
        self.i = 0

    def take(self, fmt):
        size = struct.calcsize(fmt)
        v = struct.unpack_from(fmt, self.d, self.i)[0]
        self.i += size
        return v

    def text(self):
        n = self.take(">H")
        s = self.d[self.i:self.i + n].decode("utf-8", "replace")
        self.i += n
        return s

    def value(self, kind):
        if kind in (1, 2, 3, 4, 5, 6):
            return self.take([">b", ">h", ">i", ">q", ">f", ">d"][kind - 1])
        if kind == 8:
            return self.text()
        if kind == 9:
            of, n = self.take(">b"), self.take(">i")
            return [self.value(of) for _ in range(n)]
        if kind == 10:
            out = {}
            while True:
                k = self.take(">b")
                if k == 0:
                    return out
                name = self.text()
                out[name] = self.value(k)
        if kind in (7, 11, 12):
            n = self.take(">i")
            letter = {7: "b", 11: "i", 12: "q"}[kind]
            v = struct.unpack_from(">%d%s" % (n, letter), self.d, self.i)
            self.i += n * struct.calcsize(letter)
            return v
        raise ValueError("unknown NBT tag %d" % kind)


def read_litematic(path):
    """The lowest corner, the size, {(x, y, z): state} from that corner, and the data version."""
    r = Nbt(gzip.decompress(Path(path).read_bytes()))
    r.take(">b")
    r.text()
    root = r.value(10)
    regions = []
    for region in root["Regions"].values():
        size = [region["Size"][a] for a in "xyz"]
        at = [region["Position"][a] for a in "xyz"]
        low = [at[k] + (size[k] + 1 if size[k] < 0 else 0) for k in range(3)]
        regions.append((low, [abs(s) for s in size], region))
    corner = [min(l[k] for l, _, _ in regions) for k in range(3)]
    far = [max(l[k] + s[k] for l, s, _ in regions) for k in range(3)]
    blocks = {}
    for low, (sx, sy, sz), region in regions:
        palette = []
        for entry in region["BlockStatePalette"]:
            palette.append((entry["Name"], tuple(sorted(entry.get("Properties", {}).items()))))
        longs = [v & 0xFFFFFFFFFFFFFFFF for v in region["BlockStates"]]
        bits = max(2, (len(palette) - 1).bit_length())
        mask = (1 << bits) - 1
        bx, by, bz = (low[k] - corner[k] for k in range(3))
        for i in range(sx * sy * sz):
            word, shift = divmod(i * bits, 64)
            v = longs[word] >> shift
            if shift + bits > 64:
                v |= longs[word + 1] << (64 - shift)
            state = palette[v & mask]
            if state[0] not in ("minecraft:air", "minecraft:cave_air", "minecraft:void_air", "minecraft:structure_void"):
                x, z, y = i % sx, (i // sx) % sz, i // (sx * sz)
                blocks[(bx + x, by + y, bz + z)] = state
    return corner, [far[k] - corner[k] for k in range(3)], blocks, root.get("MinecraftDataVersion", 3953)


def _name(s):
    b = s.encode("utf-8")
    return struct.pack(">H", len(b)) + b


def write_structure(path, size, blocks, version):
    """A vanilla structure file (.nbt), which holds the same blocks."""
    states = {}
    body = io.BytesIO()
    for (x, y, z), state in blocks.items():
        number = states.setdefault(state, len(states))
        body.write(b"\x09" + _name("pos") + b"\x03" + struct.pack(">iiii", 3, x, y, z))
        body.write(b"\x03" + _name("state") + struct.pack(">i", number) + b"\x00")
    out = io.BytesIO()
    out.write(b"\x0a" + _name(""))
    out.write(b"\x03" + _name("DataVersion") + struct.pack(">i", version))
    out.write(b"\x09" + _name("size") + b"\x03" + struct.pack(">iiii", 3, *size))
    out.write(b"\x09" + _name("palette") + b"\x0a" + struct.pack(">i", len(states)))
    for (name, properties) in states:
        out.write(b"\x08" + _name("Name") + _name(name))
        if properties:
            out.write(b"\x0a" + _name("Properties"))
            for k, v in properties:
                out.write(b"\x08" + _name(k) + _name(v))
            out.write(b"\x00")
        out.write(b"\x00")
    out.write(b"\x09" + _name("blocks") + b"\x0a" + struct.pack(">i", len(blocks)))
    out.write(body.getvalue())
    out.write(b"\x09" + _name("entities") + b"\x0a" + struct.pack(">i", 0))
    out.write(b"\x00")
    Path(path).write_bytes(gzip.compress(out.getvalue(), 6, mtime=0))


# ---------------------------------------------------------------------------------------------------------------------
# The test builds. Full blocks, stairs, slabs, glass, water, logs and leaves only, and always the same.


class Dice:
    """A generator of its own, so that the builds are the same with every Python."""

    def __init__(self, seed):
        self.s = seed & 0xFFFFFFFF

    def __call__(self, n):
        self.s = (self.s * 1664525 + 1013904223) & 0xFFFFFFFF
        return (self.s >> 16) % n


WALLS = ["oak_planks", "spruce_planks", "birch_planks", "bricks", "stone_bricks", "sandstone", "cobblestone"]
ROOFS = ["oak_stairs", "spruce_stairs", "stone_brick_stairs", "brick_stairs"]


def tree(steps, x, y, z):
    steps.append("fill %d,%d..%d,%d oak_log" % (x, y, y + 4, z))
    steps.append("ball %d,%d,%d 2 oak_leaves[persistent=true]" % (x, y + 6, z))


def house(steps, dice, x, y, z, w, h, d):
    """A hollow house with windows and a roof of stairs, from x, z to x+w-1, z+d-1."""
    wall = WALLS[dice(len(WALLS))]
    steps.append("walls %d..%d,%d..%d,%d..%d %s" % (x, x + w - 1, y, y + h - 1, z, z + d - 1, wall))
    for row in range(y + 1, y + h - 1, 3):
        steps.append("fill %d..%d,%d..%d,%d glass" % (x + 2, x + w - 3, row, min(row + 1, y + h - 2), z + d - 1))
        steps.append("fill %d,%d..%d,%d..%d glass" % (x + w - 1, row, min(row + 1, y + h - 2), z + 2, z + d - 3))
    steps.append("roof %d..%d,%d,%d..%d %s x ends=%s" % (x, x + w - 1, y + h, z, z + d - 1, ROOFS[dice(len(ROOFS))], wall))


def build_house():
    steps = ["fill 0..19,0,0..19 moss_block"]
    dice = Dice(1)
    house(steps, dice, 4, 1, 4, 12, 5, 10)
    steps.append("fill 0..2,1,0..19 stone_slab")
    steps.append("fill 15..19,0,15..19 water")
    tree(steps, 2, 1, 17)
    steps.append("fill 19,0..19,0 stone_bricks")
    return (20, 20, 20), steps


def terrain(steps, dice, w, d, cell, low, high):
    """Hills in squares of a few blocks, with water in the hollows."""
    coarse = 16
    nx, nz = w // coarse + 2, d // coarse + 2
    knots = [[low + dice(high - low) for _ in range(nz)] for _ in range(nx)]
    level = low + (high - low) * 2 // 5
    for x in range(0, w, cell):
        for z in range(0, d, cell):
            i, j = x // coarse, z // coarse
            fx, fz = (x % coarse) / coarse, (z % coarse) / coarse
            a = knots[i][j] * (1 - fx) + knots[i + 1][j] * fx
            b = knots[i][j + 1] * (1 - fx) + knots[i + 1][j + 1] * fx
            top = int(a * (1 - fz) + b * fz)
            x1, z1 = min(x + cell, w) - 1, min(z + cell, d) - 1
            if top > 2:
                steps.append("fill %d..%d,0..%d,%d..%d stone" % (x, x1, top - 2, z, z1))
            surface = "sandstone" if top <= level else "moss_block"
            steps.append("fill %d..%d,%d..%d,%d..%d %s" % (x, x1, max(0, top - 1), top, z, z1, surface))
            if top < level:
                steps.append("fill %d..%d,%d..%d,%d..%d water" % (x, x1, top + 1, level, z, z1))
    return level


def build_land(w, h, d, seed, houses, trees):
    dice = Dice(seed)
    steps = []
    level = terrain(steps, dice, w, d, 4, 2, max(6, h // 3))
    ground = max(6, h // 3)
    cols = int(math.ceil(math.sqrt(houses)))
    for n in range(houses):
        x = 3 + (n % cols) * ((w - 6) // cols)
        z = 3 + (n // cols) * ((d - 6) // cols)
        width, depth = 8 + dice(5), 8 + dice(5)
        steps.append("fill %d..%d,0..%d,%d..%d cobblestone" % (x, x + width - 1, ground, z, z + depth - 1))
        house(steps, dice, x, ground + 1, z, width, 5 + dice(5), depth)
    for _ in range(trees):
        x, z = 2 + dice(w - 4), 2 + dice(d - 4)
        tree(steps, x, level + dice(max(1, ground - level)), z)
    # One tower to the full height, and a block at the far corner: every tool frames the same box.
    steps.append("walls %d..%d,0..%d,%d..%d stone_bricks" % (w // 2, w // 2 + 5, h - 1, d // 2, d // 2 + 5))
    steps.append("fill %d,0,%d stone" % (w - 1, d - 1))
    steps.append("fill 0,0,0 stone")
    return (w, h, d), steps


def build_city():
    """Towers with windows, ledges and roofs: much surface to see."""
    w, h, d = 200, 80, 200
    dice = Dice(4)
    steps = ["fill 0..%d,0,0..%d stone_bricks" % (w - 1, d - 1)]
    for i in range(10):
        for j in range(10):
            x, z = i * 20 + 2, j * 20 + 2
            tall = 8 + dice(58)
            wall = WALLS[dice(len(WALLS))]
            steps.append("walls %d..%d,1..%d,%d..%d %s" % (x, x + 13, tall, z, z + 13, wall))
            for row in range(3, tall - 1, 4):
                steps.append("fill %d..%d,%d..%d,%d glass" % (x + 2, x + 4, row, row + 1, z + 13))
                steps.append("fill %d..%d,%d..%d,%d glass" % (x + 8, x + 11, row, row + 1, z + 13))
                steps.append("fill %d,%d..%d,%d..%d glass" % (x + 13, row, row + 1, z + 2, z + 4))
                steps.append("fill %d,%d..%d,%d..%d glass" % (x + 13, row, row + 1, z + 8, z + 11))
                steps.append("fill %d..%d,%d,%d stone_slab" % (x, x + 13, row - 1, z + 14))
                steps.append("fill %d,%d,%d..%d stone_slab" % (x + 14, row - 1, z, z + 13))
            steps.append("roof %d..%d,%d,%d..%d %s hip" % (x, x + 13, tall + 1, z, z + 13, ROOFS[dice(len(ROOFS))]))
            if dice(3) == 0:
                tree(steps, x + 15, 1, z + 15)
    for i in range(1, 10, 3):
        steps.append("fill %d..%d,0,0..%d water" % (i * 20 - 2, i * 20 - 1, d - 1))
    steps.append("fill 0,1..%d,0 stone_bricks" % (h - 1))
    steps.append("fill %d,0,%d stone" % (w - 1, d - 1))
    return (w, h, d), steps


BUILDS = {
    "house-20": build_house,
    "hills-64": lambda: build_land(64, 64, 64, 2, 4, 30),
    "village-128": lambda: build_land(128, 64, 128, 3, 16, 120),
    "city-200": build_city,
}


# ---------------------------------------------------------------------------------------------------------------------
# Processes: how long, and how much memory at most.

SPAWNED = []


def spawn(args, **kw):
    if WINDOWS:
        kw["creationflags"] = subprocess.CREATE_NO_WINDOW
    p = subprocess.Popen([str(a) for a in args], **kw)
    SPAWNED.append(p)
    return p


@atexit.register
def kill_all():
    """Nothing that was started here stays. Each is ended by its own handle, never by a name."""
    for p in SPAWNED:
        if p.returncode is None and p.poll() is None:
            p.kill()


def peak_windows(p):
    class Counters(ctypes.Structure):
        _fields_ = [("cb", ctypes.c_ulong), ("faults", ctypes.c_ulong)] + [
            (n, ctypes.c_size_t) for n in ("peak", "working", "a", "b", "c", "d", "page", "peak_page")]

    c = Counters()
    c.cb = ctypes.sizeof(c)
    ok = ctypes.windll.psapi.GetProcessMemoryInfo(ctypes.c_void_p(int(p._handle)), ctypes.byref(c), c.cb)
    return c.peak if ok else None


def finish(p, timeout):
    """Waits for the end. Returns the peak of the memory in bytes, or None."""
    timer = threading.Timer(timeout, p.kill)
    timer.start()
    try:
        if WINDOWS:
            p.wait()
            return peak_windows(p)
        _, status, usage = os.wait4(p.pid, 0)
        p.returncode = os.waitstatus_to_exitcode(status)
        return usage.ru_maxrss * (1 if MAC else 1024)
    finally:
        timer.cancel()


def run_once(args, env, cwd, timeout):
    with tempfile.TemporaryFile() as log:
        t = time.perf_counter()
        p = spawn(args, env=env, cwd=str(cwd), stdin=subprocess.DEVNULL, stdout=log, stderr=log)
        peak = finish(p, timeout)
        seconds = time.perf_counter() - t
        if p.returncode != 0:
            log.seek(0)
            raise RuntimeError("exit %s: %s" % (p.returncode, log.read()[-600:].decode("utf-8", "replace")))
    return seconds, peak


class Lines:
    """A program that stays open and speaks JSON, one message in a line."""

    def __init__(self, args, env, cwd, timeout):
        self.timeout = timeout
        self.log = tempfile.TemporaryFile()
        self.p = spawn(args, env=env, cwd=str(cwd), stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=self.log)
        self.got = queue.Queue()
        threading.Thread(target=self._read, daemon=True).start()
        self.number = 0

    def _read(self):
        for line in self.p.stdout:
            self.got.put(line)
        self.got.put(None)

    def send(self, message):
        self.p.stdin.write((json.dumps(message) + "\n").encode("utf-8"))
        self.p.stdin.flush()

    def next(self):
        try:
            line = self.got.get(timeout=self.timeout)
        except queue.Empty:
            raise RuntimeError("no answer in %s s" % self.timeout)
        if line is None:
            self.log.seek(0)
            raise RuntimeError("it ended: " + self.log.read()[-600:].decode("utf-8", "replace"))
        return json.loads(line)

    def request(self, method, params):
        self.number += 1
        self.send({"jsonrpc": "2.0", "id": self.number, "method": method, "params": params})
        while True:
            d = self.next()
            if d.get("id") == self.number:
                if "error" in d:
                    raise RuntimeError(str(d["error"]))
                return d["result"]

    def hello(self):
        self.request("initialize", {"protocolVersion": "2025-06-18", "capabilities": {},
                                    "clientInfo": {"name": "bench", "version": "1"}})
        self.send({"jsonrpc": "2.0", "method": "notifications/initialized"})

    def tool(self, name, arguments):
        r = self.request("tools/call", {"name": name, "arguments": arguments})
        if r.get("isError"):
            raise RuntimeError("%s: %s" % (name, r["content"][-1].get("text", "")[:400]))
        return r["content"]

    def close(self):
        if self.p.returncode is not None:
            return None
        try:
            self.p.stdin.close()
        except OSError:
            pass
        peak = finish(self.p, 20)
        self.log.close()
        return peak


# ---------------------------------------------------------------------------------------------------------------------
# The adapters. `cold` runs a whole process that leaves a picture at `out`. `open` returns a session with
# `warm(out, pitch)`, `edit(i, out)` and `close()`. An edit is seen from `PITCH`.


class Tool:
    name = ""
    leaves_out = ""
    camera = ""
    edit_is = ""

    def __init__(self, ctx):
        self.ctx = ctx

    def missing(self):
        """Why it can't run here, or None."""
        return None

    def version(self):
        return ""


class Clot(Tool):
    name = "clot"
    flags = []
    fields = {}
    cold_only = False
    camera = "perspective, 40 degrees"
    leaves_out = ("Draws block light, sky light, soft corners and sun shadows; 2x supersampling. Water flat, no animation. "
                  "`draw` uses the processor; `mcp` takes the graphics card on Windows if there is one.")
    edit_is = "`edit` in the open MCP process: applies the step, relights and draws"

    def version(self):
        return "sha256 %s, commit %s" % (self.ctx.clot_hash[:16], self.ctx.clot_commit)

    def cold(self, build, w, h, out):
        return run_once([self.ctx.clot, "draw", self.ctx.jar, build.file, out, "--size", "%dx%d" % (w, h)] + self.flags,
                        self.ctx.env, self.ctx.work, self.ctx.timeout)

    def open(self, build, w, h):
        return ClotSession(self, build, w, h)


class ClotSession:
    def __init__(self, tool, build, w, h):
        self.c = Lines([tool.ctx.clot, "mcp"], tool.ctx.env, tool.ctx.work, tool.ctx.timeout)
        self.build = build
        self.c.hello()
        self.c.tool("open", {"file": str(build.file)})
        self.look = dict(tool.fields, view="south-east", size="%dx%d" % (w, h))

    def _save(self, content, out):
        for part in content:
            if part["type"] == "image":
                Path(out).write_bytes(base64.b64decode(part["data"]))
                return
        raise RuntimeError("no picture: " + content[-1].get("text", "")[:400])

    def warm(self, out, pitch=PITCH):
        self._save(self.c.tool("look", dict(self.look, pitch=pitch)), out)

    def edit(self, i, out):
        # Positions are counted from the corner of the build, or in the world's coordinates if the file names them.
        x, y, z = self.build.edit_world(i)
        self._save(self.c.tool("edit", {"steps": "fill %d,%d,%d gold_block" % (x, y, z), "view": "same"}), out)

    def close(self):
        return self.c.close()


class ClotFlat(Clot):
    name = "clot-flat"
    flags = ["--flat"]
    fields = {"flat": True}
    leaves_out = "As clot, but without all light and shadow: the closest to what the others draw."


class ClotGpu(Clot):
    name = "clot-gpu"
    flags = ["--gpu"]
    cold_only = True
    leaves_out = "As clot, on the graphics card (Direct3D 11). Cold only: `mcp` takes the card by itself."

    def missing(self):
        return None if WINDOWS else "Clot draws on the card only on Windows"


class Blockscope(Tool):
    name = "blockscope"
    camera = "orthographic"
    leaves_out = ("No sun or block light, no shadows; corner shading only (simple-ao). 2x supersampling. CPU unless its "
                  "own policy picks the card.")
    edit_is = "a changed file given to the open `serve` process: reads, meshes and draws it"

    def binary(self):
        found = sorted((self.ctx.tools / "blockscope").rglob("blockscope" + EXE))
        return found[0] if found else None

    def missing(self):
        return None if self.binary() else "not installed; run setup"

    def version(self):
        return "release v%s" % BLOCKSCOPE

    def cold(self, build, w, h, out):
        return run_once([self.binary(), "render", build.file, "--output", out, "--width", w, "--height", h,
                         "--yaw", "315", "--elevation", "35", "--background", SKY, "--client-jar", self.ctx.jar],
                        self.ctx.env, self.ctx.work, self.ctx.timeout)

    def open(self, build, w, h):
        return BlockscopeSession(self, build, w, h)


class BlockscopeSession:
    def __init__(self, tool, build, w, h):
        self.build, self.size = build, (w, h)
        self.c = Lines([tool.binary(), "serve", "--client-jar", tool.ctx.jar], tool.ctx.env, tool.ctx.work,
                       tool.ctx.timeout)
        self.dir = tool.ctx.work / "blockscope"
        self.n = 0
        if self.c.next().get("type") != "hello":
            raise RuntimeError("no hello")

    def _render(self, file, out, pitch=PITCH):
        self.n += 1
        job = "j%d" % self.n
        self.c.send({"type": "render", "id": job, "input": {"path": str(file)}, "width": self.size[0],
                     "height": self.size[1], "views": [315], "elevation": pitch, "background": SKY,
                     "outputDir": str(self.dir)})
        r = self.c.next()
        if not r.get("ok"):
            raise RuntimeError(str(r)[:500])
        os.replace(r["outputs"][0]["path"], out)

    def warm(self, out, pitch=PITCH):
        self._render(self.build.file, out, pitch)

    def edit(self, i, out):
        self._render(self.build.variants[i], out)

    def close(self):
        return self.c.close()


class Nucleation(Tool):
    name = "nucleation"
    camera = "orthographic (its isometric preset)"
    leaves_out = ("A fixed directional light; no sun shadows, no block light. Grass and leaves get another tint. Draws "
                  "on the graphics card (wgpu). It gets a pack with only the assets of blocks, as it would read the whole "
                  "jar again for each picture, which takes a second more.")
    edit_is = "`schematic_set_blocks` and `render_screenshot` in the open MCP process"

    def binary(self, name):
        found = sorted((self.ctx.tools / "nucleation").rglob(name + EXE))
        return found[0] if found else None

    def missing(self):
        if (platform.system(), machine()) not in NUCLEATION_ASSETS:
            return "no release for this machine"
        return None if self.binary("nucleation") and self.binary("nucleation-mcp") else "not installed; run setup"

    def version(self):
        return "release v%s" % NUCLEATION

    def cold(self, build, w, h, out):
        return run_once([self.binary("nucleation"), "render", build.file, "-o", out, "--width", w, "--height", h,
                         "--yaw", "45", "--pitch", "35", "--tight", "--pack", self.ctx.pack],
                        self.ctx.env, self.ctx.work, self.ctx.timeout)

    def open(self, build, w, h):
        return NucleationSession(self, build, w, h)


class NucleationSession:
    def __init__(self, tool, build, w, h):
        self.build, self.size = build, (w, h)
        self.state = Path(tempfile.mkdtemp(dir=str(tool.ctx.work)))
        self.c = Lines([tool.binary("nucleation-mcp"), "--exposure", "flat", "--state-dir", self.state,
                        "--pack", tool.ctx.pack], tool.ctx.env, tool.ctx.work, tool.ctx.timeout)
        self.c.hello()
        self.c.tool("workspace", {"action": "create", "id": "default", "kind": "schematic"})
        self.c.tool("schematic_load", {"path": str(build.file)})

    def warm(self, out, pitch=PITCH):
        self.c.tool("render_screenshot", {"width": self.size[0], "height": self.size[1], "yaw": 45, "pitch": pitch,
                                          "zoom": 1.0, "path": str(out), "inline_png": False})

    def edit(self, i, out):
        x, y, z = self.build.edit_world(i)
        self.c.tool("schematic_set_blocks", {"blocks": [{"pos": [x, y, z], "state": "minecraft:gold_block"}]})
        self.warm(out)

    def close(self):
        return self.c.close()


class Deepslate(Tool):
    name = "deepslate-mcp"
    camera = "perspective, 70 degrees"
    leaves_out = ("No light at all beyond a fixed shade of faces, no shadows, no supersampling (jagged edges). It gets a "
                  "structure .nbt with the same blocks, as its reader rejects .litematic files. WebGL through "
                  "headless-gl. Patched by setup not to draw lines around all air, which it otherwise does.")
    edit_is = "a changed structure file given to the open MCP process"

    def server(self):
        return self.ctx.tools / "deepslate-mcp" / "dist" / "server.js"

    def missing(self):
        if not shutil.which("node"):
            return "node is not on the PATH"
        return None if self.server().is_file() else "not installed; run setup"

    def version(self):
        node = subprocess.run(["node", "--version"], capture_output=True, text=True).stdout.strip()
        return "commit %s, node %s" % (DEEPSLATE_COMMIT[:12], node)

    def _start(self):
        env = dict(self.ctx.env, DEEPSLATE_JAR_PATH=str(self.ctx.jar),
                   DEEPSLATE_CACHE_DIR=str(self.ctx.work / "deepslate-cache"))
        c = Lines([shutil.which("node"), self.server()], env, self.ctx.work, self.ctx.timeout)
        c.hello()
        return c

    def _render(self, c, build, file, w, h, out, pitch=PITCH):
        c.tool("render_structure", {
            "nbt_path": str(file), "output_path": str(out), "angle": "custom", "rotation_x": math.radians(pitch),
            "rotation_y": math.radians(-45), "zoom": fit_zoom(build, w / h), "width": w, "height": h,
            "background": SKY, "show_outline": False})

    def cold(self, build, w, h, out):
        """It has no command line: start the server, ask once, and take the time to the answer."""
        t = time.perf_counter()
        c = self._start()
        self._render(c, build, build.nbt, w, h, out)
        seconds = time.perf_counter() - t
        return seconds, c.close()

    def open(self, build, w, h):
        return DeepslateSession(self, build, w, h)


class DeepslateSession:
    def __init__(self, tool, build, w, h):
        self.tool, self.build, self.size = tool, build, (w, h)
        self.c = tool._start()

    def warm(self, out, pitch=PITCH):
        self.tool._render(self.c, self.build, self.build.nbt, *self.size, out, pitch)

    def edit(self, i, out):
        self.tool._render(self.c, self.build, self.build.variant_nbts[i], *self.size, out)

    def close(self):
        return self.c.close()


def fit_zoom(build, aspect):
    """deepslate frames badly by itself. This puts its eye just far enough to see every block, as the others do."""
    sx, sy, sz = build.size
    pitch, yaw = math.radians(35), math.radians(-45)
    t = math.tan(math.radians(35))
    need = 0.0
    for px, py, pz in build.hull:
        dx, dy, dz = px - sx / 2, py - sy / 2, pz - sz / 2
        x = dx * math.cos(yaw) + dz * math.sin(yaw)
        z = -dx * math.sin(yaw) + dz * math.cos(yaw)
        y = dy * math.cos(pitch) - z * math.sin(pitch)
        z = dy * math.sin(pitch) + z * math.cos(pitch)
        need = max(need, z + abs(x) / (t * aspect), z + abs(y) / t)
    return max(sx, sy, sz) * 2.5 / (need * 1.03)


def hull(blocks):
    """The corners of the lowest and highest block of each column: nothing else can stick out of a picture."""
    columns = {}
    for x, y, z in blocks:
        low, high = columns.get((x, z), (y, y))
        columns[(x, z)] = (min(low, y), max(high, y))
    return [(x + a, y, z + b) for (x, z), (low, high) in columns.items() for y in (low, high + 1)
            for a in (0, 1) for b in (0, 1)]


TOOLS = [Clot, ClotFlat, ClotGpu, Blockscope, Nucleation, Deepslate]


# ---------------------------------------------------------------------------------------------------------------------
# Setup: fetch and build the rivals. Nothing here is timed.


def fetch(url, sha, into):
    print("fetch", url)
    into.parent.mkdir(parents=True, exist_ok=True)
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "bench"})) as r:
        data = r.read()
    got = hashlib.sha256(data).hexdigest()
    if got != sha:
        raise SystemExit("%s has the hash %s, not %s" % (url, got, sha))
    into.write_bytes(data)


def unpack(archive, into):
    shutil.rmtree(into, ignore_errors=True)
    into.mkdir(parents=True)
    if archive.name.endswith(".zip"):
        with zipfile.ZipFile(archive) as z:
            z.extractall(into)
    else:
        with tarfile.open(archive) as t:
            for member in t.getmembers():
                if not (member.isfile() or member.isdir()) or member.name.startswith(("/", "..")) or ".." in member.name:
                    continue
                t.extract(member, into)
    for p in into.rglob("*"):
        if p.is_file() and p.suffix in ("", ".exe"):
            p.chmod(0o755)


def command(args, cwd):
    print(" ".join(map(str, args)))
    subprocess.run([str(a) for a in args], cwd=str(cwd), check=True)


def setup(tools, only):
    key = (platform.system(), machine())
    tools.mkdir(parents=True, exist_ok=True)
    downloads = tools / "downloads"
    if "blockscope" in only and key in BLOCKSCOPE_ASSETS:
        suffix, sha = BLOCKSCOPE_ASSETS[key]
        name = "blockscope-v%s-%s" % (BLOCKSCOPE, suffix)
        fetch("https://github.com/Linvin-1233/Blockscope/releases/download/v%s/%s" % (BLOCKSCOPE, name), sha,
              downloads / name)
        unpack(downloads / name, tools / "blockscope")
    if "nucleation" in only and key in NUCLEATION_ASSETS:
        suffix, sha = NUCLEATION_ASSETS[key]
        name = "nucleation-mcp-" + suffix
        fetch("https://github.com/Schem-at/Nucleation/releases/download/v%s/%s" % (NUCLEATION, name), sha,
              downloads / name)
        unpack(downloads / name, tools / "nucleation")
    if "deepslate-mcp" in only:
        npm, git = shutil.which("npm"), shutil.which("git")
        if not (npm and git and shutil.which("node")):
            print("deepslate-mcp skipped: needs git, node and npm")
            return
        repo = tools / "deepslate-mcp"
        if not (repo / "package.json").is_file():
            repo.mkdir(parents=True, exist_ok=True)
            command([git, "init", "--quiet"], repo)
            command([git, "fetch", "--quiet", "--depth", "1", DEEPSLATE_REPO, DEEPSLATE_COMMIT], repo)
            command([git, "checkout", "--quiet", DEEPSLATE_COMMIT], repo)
        # No scripts of any package, but for the one that fetches or compiles the native part of headless-gl.
        try:
            command([npm, "ci", "--ignore-scripts", "--no-audit", "--no-fund"], repo)
            command([npm, "rebuild", "gl", "--foreground-scripts"], repo)
            command([npm, "run", "build"], repo)
        except subprocess.CalledProcessError as e:
            print("deepslate-mcp skipped: %s. `gl` needs Node 22 and a command named python" % e)
            return
        patch_deepslate(repo)


def patch_deepslate(repo):
    """As it ships, it draws red lines around every block of air, outlines off or not. That hides the build and costs
    time, so it is switched off: the one change that is made to a rival, and it is in the rival's favour."""
    file = repo / "dist" / "tools" / "render_structure.js"
    text = file.read_text(encoding="utf-8")
    old = "new StructureRenderer(gl, structure, resources);"
    if text.count(old) != 1:
        raise SystemExit("deepslate-mcp is not as expected; the patch for it does not fit")
    new = "new StructureRenderer(gl, structure, resources, { useInvisibleBlockBuffer: false });"
    file.write_text(text.replace(old, new), encoding="utf-8")


# ---------------------------------------------------------------------------------------------------------------------
# Pictures.


def png_pixels(path):
    """Width, height and the pixels as a list of tuples, of an 8 bit PNG without interlace."""
    data = Path(path).read_bytes()
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("no PNG")
    i, idat, head = 8, [], None
    while i < len(data):
        n, kind = struct.unpack_from(">I4s", data, i)
        chunk = data[i + 8:i + 8 + n]
        if kind == b"IHDR":
            head = struct.unpack(">IIBBBBB", chunk)
        elif kind == b"IDAT":
            idat.append(chunk)
        i += 12 + n
    w, h, depth, colour, _, _, interlace = head
    step = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}[colour]
    if depth != 8 or interlace:
        raise ValueError("unusual PNG")
    raw = zlib.decompress(b"".join(idat))
    line = w * step
    above = bytearray(line)
    pixels = []
    for y in range(h):
        start = y * (line + 1)
        kind, row = raw[start], bytearray(raw[start + 1:start + 1 + line])
        if kind:
            for x in range(line):
                left = row[x - step] if x >= step else 0
                up = above[x]
                corner = above[x - step] if x >= step else 0
                if kind == 1:
                    add = left
                elif kind == 2:
                    add = up
                elif kind == 3:
                    add = (left + up) >> 1
                else:
                    p = left + up - corner
                    a, b, c = abs(p - left), abs(p - up), abs(p - corner)
                    add = left if a <= b and a <= c else up if b <= c else corner
                row[x] = (row[x] + add) & 255
        above = row
        if y % 3 == 0:
            pixels.extend(bytes(row[x:x + step]) for x in range(0, line, step * 3))
    return w, h, pixels


def check_picture(path, w, h):
    """Says what is wrong with a picture, or how much of it is not background."""
    try:
        from PIL import Image
        with Image.open(path) as im:
            gw, gh = im.size
            small = im.convert("RGB").resize((w // 3, h // 3), Image.NEAREST)
            raw = small.tobytes()
            pixels = [raw[i:i + 3] for i in range(0, len(raw), 3)]
    except ImportError:
        gw, gh, pixels = png_pixels(path)
    if (gw, gh) != (w, h):
        return {"ok": False, "why": "size %dx%d" % (gw, gh)}
    share = sum(1 for p in pixels if p != pixels[0]) / len(pixels)
    colours = len(set(pixels))
    ok = share > 0.03 and colours > 16
    return {"ok": ok, "drawn": round(share, 3), "colours": colours, "why": "" if ok else "blank or nearly so"}


def sheets(out, results):
    """All pictures of one build and size side by side, to be judged by a person."""
    try:
        from PIL import Image, ImageDraw
    except ImportError:
        return []
    made = []
    for build in results["builds"]:
        for size in results["sizes"]:
            found = sorted(out.glob("pictures/%s_%s_*.png" % (build, size)))
            if not found:
                continue
            w, h = 640, 360 if size == "1600x900" else 427
            sheet = Image.new("RGB", (w * min(3, len(found)), (h + 20) * ((len(found) + 2) // 3)), "white")
            for n, path in enumerate(found):
                with Image.open(path) as im:
                    im = im.convert("RGB")
                    im.thumbnail((w, h))
                    x, y = (n % 3) * w, (n // 3) * (h + 20)
                    sheet.paste(im, (x, y + 20))
                    ImageDraw.Draw(sheet).text((x + 4, y + 4), path.stem.split("_", 2)[2], fill="black")
            name = out / ("sheet_%s_%s.png" % (build, size))
            sheet.save(name)
            made.append(name)
    return made


# ---------------------------------------------------------------------------------------------------------------------
# The run.


class Build:
    def __init__(self, name, file):
        self.name, self.file = name, file

    def prepare(self, ctx, count):
        """The structure file, and the changed files that stand for `count` edits."""
        self.corner, self.size, blocks, version = read_litematic(self.file)
        self.blocks = len(blocks)
        self.hull = hull(blocks)
        self.nbt = ctx.work / (self.name + ".nbt")
        write_structure(self.nbt, self.size, blocks, version)
        self.variants, self.variant_nbts = [], []
        before = self.file
        for i in range(count):
            after = ctx.work / ("%s.edit%d.litematic" % (self.name, i))
            x, y, z = self.edit_world(i)
            run_once([ctx.clot, "edit", before, "fill %d,%d,%d gold_block" % (x, y, z), "--out", after], ctx.env,
                     ctx.work, ctx.timeout)
            before = after
            self.variants.append(after)
            blocks[self.edit_at(i)] = ("minecraft:gold_block", ())
            nbt = ctx.work / ("%s.edit%d.nbt" % (self.name, i))
            write_structure(nbt, self.size, blocks, version)
            self.variant_nbts.append(nbt)

    def edit_at(self, i):
        """The i-th edit: a block of the ground row nearest to the eye, so that it is seen and the box stays."""
        return (self.size[0] - 2 - i % (self.size[0] - 2), 0, self.size[2] - 1)

    def edit_world(self, i):
        x, y, z = self.edit_at(i)
        return x + self.corner[0], y + self.corner[1], z + self.corner[2]


class Context:
    pass


def find_jar():
    """The newest release that the launcher has."""
    if os.environ.get("CLOT_JAR"):
        return Path(os.environ["CLOT_JAR"])
    if WINDOWS:
        game = Path(os.environ.get("APPDATA", "")) / ".minecraft"
    elif MAC:
        game = Path.home() / "Library" / "Application Support" / "minecraft"
    else:
        game = Path.home() / ".minecraft"
    best, found = None, None
    for p in (game / "versions").glob("*"):
        parts = p.name.split(".")
        if all(s.isdigit() for s in parts):
            v = [int(s) for s in parts] + [0, 0]
            jar = p / (p.name + ".jar")
            if jar.is_file() and (best is None or v > best):
                best, found = v, jar
    if not found:
        raise SystemExit("no Minecraft found; give --jar")
    return found


def assets_only(jar, pack):
    """The part of the jar that a drawing of blocks needs, as a resource pack."""
    wanted = tuple("assets/minecraft/%s/" % d for d in ("atlases", "blockstates", "models", "textures"))
    with zipfile.ZipFile(jar) as old, zipfile.ZipFile(pack, "w", zipfile.ZIP_DEFLATED) as new:
        for name in old.namelist():
            if name.startswith(wanted) and not name.endswith("/"):
                new.writestr(name, old.read(name))


def numbers(times):
    t = sorted(times)
    return {"n": len(t), "median": statistics.median(t), "min": t[0], "p90": t[max(0, math.ceil(0.9 * len(t)) - 1)],
            "all": [round(v, 5) for v in times]}


def repeat(ctx, step):
    """Warm-up runs that are thrown away, then the runs that count. Slow ones get fewer, and `n` says so."""
    times, peaks = [], []
    spent = 0.0
    for i in range(ctx.warmup + ctx.runs):
        t = time.perf_counter()
        value = step(i)
        spent += time.perf_counter() - t
        if i >= ctx.warmup:
            seconds, peak = value
            times.append(seconds)
            peaks.append(peak)
            if spent > ctx.budget and len(times) >= 3:
                break
    out = numbers(times)
    peaks = [p for p in peaks if p]
    if peaks:
        out["peak_mb"] = round(max(peaks) / 1048576, 1)
    return out


def timed(f, *args):
    t = time.perf_counter()
    f(*args)
    return time.perf_counter() - t, None


def measure_cold(ctx, results, tools, build, w, h, rng):
    """One run of every tool in each round, in a new order each time, so that drift of the machine hits all."""
    key = "%s %dx%d" % (build.name, w, h)
    times = {t.name: [] for t in tools}
    peaks = {t.name: [] for t in tools}
    spent = {t.name: 0.0 for t in tools}
    for round_ in range(ctx.warmup + ctx.runs):
        order = list(tools)
        rng.shuffle(order)
        for tool in order:
            if spent[tool.name] > ctx.budget and len(times[tool.name]) >= 3:
                continue
            if spent[tool.name] < 0:
                continue
            out = ctx.out / "pictures" / ("%s_%dx%d_%s.png" % (build.name, w, h, tool.name))
            if out.exists():
                out.unlink()
            try:
                seconds, peak = tool.cold(build, w, h, out)
                if not out.is_file():
                    raise RuntimeError("no picture was written")
            except Exception as e:
                results["errors"].append("%s cold %s: %s" % (tool.name, key, e))
                print("  %s FAILED: %s" % (tool.name, e))
                spent[tool.name] = -1e9
                continue
            spent[tool.name] += seconds
            if round_ >= ctx.warmup:
                times[tool.name].append(seconds)
                peaks[tool.name].append(peak)
        print("  cold round %d/%d" % (round_ + 1, ctx.warmup + ctx.runs))
    for tool in tools:
        if times[tool.name]:
            r = numbers(times[tool.name])
            p = [v for v in peaks[tool.name] if v]
            if p:
                r["peak_mb"] = round(max(p) / 1048576, 1)
            row = results["rows"].setdefault(key, {}).setdefault(tool.name, {})
            row["cold"] = r
            path = ctx.out / "pictures" / ("%s_%dx%d_%s.png" % (build.name, w, h, tool.name))
            row["picture"] = check_picture(path, w, h)
            if not row["picture"]["ok"]:
                results["errors"].append("%s %s: picture %s" % (tool.name, key, row["picture"]["why"]))


def measure_open(ctx, results, tool, build, w, h):
    key = "%s %dx%d" % (build.name, w, h)
    out = ctx.work / "open.png"
    session = None
    try:
        session = tool.open(build, w, h)
        # Each from another angle, or a program that keeps its last picture would have nothing to draw.
        warm = repeat(ctx, lambda i: timed(session.warm, out, PITCH + 1 + i % 40))
        session.warm(out)
        shutil.copyfile(out, ctx.out / "pictures" / ("%s_%dx%d_%s-open.png" % (build.name, w, h, tool.name)))
        picture = check_picture(out, w, h)
        edit = repeat(ctx, lambda i: timed(session.edit, i, out))
        peak = session.close()
        session = None
        row = results["rows"].setdefault(key, {}).setdefault(tool.name, {})
        row.update(warm=warm, edit=edit, open_picture=picture)
        if peak:
            row["open_peak_mb"] = round(peak / 1048576, 1)
        if not picture["ok"]:
            results["errors"].append("%s %s: warm picture %s" % (tool.name, key, picture["why"]))
    except Exception as e:
        results["errors"].append("%s open %s: %s" % (tool.name, key, e))
        print("  %s FAILED: %s" % (tool.name, e))
    finally:
        if session:
            try:
                session.close()
            except Exception:
                pass


def about_machine():
    info = {"os": platform.platform(), "arch": platform.machine(), "cores": os.cpu_count(),
            "python": platform.python_version()}
    try:
        if MAC:
            def sysctl(n):
                return subprocess.check_output(["sysctl", "-n", n], text=True).strip()
            info["cpu"] = sysctl("machdep.cpu.brand_string")
            info["ram_gb"] = round(int(sysctl("hw.memsize")) / 2 ** 30)
            shown = subprocess.check_output(["system_profiler", "SPDisplaysDataType"], text=True)
            info["gpu"] = ", ".join(l.split(":", 1)[1].strip() for l in shown.splitlines() if "Chipset Model" in l)
        elif WINDOWS:
            ask = ("$c=Get-CimInstance Win32_Processor;$s=Get-CimInstance Win32_ComputerSystem;"
                   "$g=Get-CimInstance Win32_VideoController;"
                   "@{cpu=$c.Name;ram=$s.TotalPhysicalMemory;gpu=($g.Name -join ', ')}|ConvertTo-Json")
            d = json.loads(subprocess.check_output(["powershell", "-NoProfile", "-Command", ask], text=True))
            info.update(cpu=d["cpu"].strip(), ram_gb=round(d["ram"] / 2 ** 30), gpu=d["gpu"])
        else:
            for line in Path("/proc/cpuinfo").read_text().splitlines():
                if line.startswith("model name"):
                    info["cpu"] = line.split(":", 1)[1].strip()
                    break
    except Exception as e:
        info["note"] = "not all could be asked: %s" % e
    return info


def report(results):
    lines = ["# Clot beside its rivals", "", "## Machine and versions", ""]
    for k, v in results["machine"].items():
        lines.append("- %s: %s" % (k, v))
    lines += ["- game jar: %s" % results["jar"], "- harness commit: %s" % results["harness_commit"],
              "- runs: %d after %d warm-up, fewer where `n` says so; order seed %d"
              % (results["runs"], results["warmup"], results["seed"]), "",
              "| Tool | Version | Camera |", "|---|---|---|"]
    for name, t in results["tools"].items():
        lines.append("| %s | %s | %s |" % (name, t.get("version", t.get("skipped", "")), t.get("camera", "")))
    lines += ["", "## What is not the same work", "",
              "A faster tool that does less is not faster at the same task. Look at the pictures.", ""]
    for name, t in results["tools"].items():
        if "leaves_out" in t:
            lines.append("- **%s**: %s Edit: %s." % (name, t["leaves_out"], t["edit_is"]))
    lines += ["", "## Times", "",
              "Milliseconds, median / min / p90. Cold: a new process until the picture is on the disk. Warm: a "
              "picture from another angle, from a process that stays open. Edit: from a change to its picture. MB: peak memory of the "
              "cold process.", ""]

    def cell(r):
        if not r:
            return "-"
        note = "" if r["n"] >= results["runs"] else " (n=%d)" % r["n"]
        return "%.0f / %.0f / %.0f%s" % (r["median"] * 1000, r["min"] * 1000, r["p90"] * 1000, note)

    for key, rows in results["rows"].items():
        name = key.rsplit(" ", 1)[0]
        b = results["builds"][name]
        lines += ["### %s (%s, %d blocks)" % (key, "x".join(map(str, b["size"])), b["blocks"]), "",
                  "| Tool | Cold | Warm | Edit | MB |", "|---|---|---|---|---|"]
        for tool in results["tools"]:
            r = rows.get(tool)
            if r:
                lines.append("| %s | %s | %s | %s | %s |" % (tool, cell(r.get("cold")), cell(r.get("warm")),
                                                             cell(r.get("edit")),
                                                             r.get("cold", {}).get("peak_mb", "-")))
        lines.append("")
    if results["errors"]:
        lines += ["## Failures", ""] + ["- %s" % e.replace("\n", " ") for e in results["errors"]]
    return "\n".join(lines) + "\n"


def scrub(text, ctx):
    """No paths of this computer in what is handed on."""
    for path, word in ((ctx.work, "WORK"), (ctx.out, "OUT"), (ctx.tools, "TOOLS"), (ctx.clot.parent, "CLOT"),
                       (Path.home(), "HOME")):
        for form in (str(path), str(path).replace("\\", "/"), str(path).replace("\\", "\\\\")):
            text = text.replace(form, word)
    return text


def run(a):
    ctx = Context()
    here = Path(__file__).resolve().parent
    ctx.clot = Path(a.clot).resolve()
    ctx.tools = Path(a.tools).resolve()
    ctx.out = Path(a.out).resolve()
    ctx.runs, ctx.warmup, ctx.budget, ctx.timeout = a.runs, a.warmup, a.budget, a.timeout
    if not ctx.clot.is_file():
        raise SystemExit("no clot at " + str(ctx.clot))
    jar = Path(a.jar) if a.jar else find_jar()
    ctx.clot_hash = hashlib.sha256(ctx.clot.read_bytes()).hexdigest()
    ctx.clot_commit = a.clot_commit
    (ctx.out / "pictures").mkdir(parents=True, exist_ok=True)
    ctx.work = Path(tempfile.mkdtemp(prefix="clot-bench-"))
    try:
        # A copy, as some programs write beside the jar that they are given, and the game's folder is only for reading.
        ctx.jar = ctx.work / "client.jar"
        shutil.copyfile(jar, ctx.jar)
        ctx.pack = ctx.work / "pack.zip"
        assets_only(ctx.jar, ctx.pack)
        ctx.env = dict(os.environ, CLOT_JAR=str(ctx.jar))
        ctx.env.pop("NUCLEATION_PACK", None)
        ctx.env.pop("NUCLEATION_RESOURCE_PACK", None)

        only = a.only.split(",") if a.only else [t.name for t in TOOLS]
        seed = a.seed if a.seed is not None else random.SystemRandom().randrange(1 << 30)
        rng = random.Random(seed)
        results = {"machine": about_machine(), "jar": jar.name, "runs": a.runs, "warmup": a.warmup, "seed": seed,
                   "sizes": a.sizes.split(","), "tools": {}, "builds": {}, "rows": {}, "errors": []}
        git = subprocess.run(["git", "-C", str(here), "rev-parse", "--short", "HEAD"], capture_output=True, text=True)
        results["harness_commit"] = git.stdout.strip() or "unknown"

        tools = []
        for cls in TOOLS:
            tool = cls(ctx)
            if tool.name not in only:
                continue
            why = tool.missing()
            if why:
                print("skip %s: %s" % (tool.name, why))
                results["tools"][tool.name] = {"skipped": "skipped: " + why}
                continue
            tools.append(tool)
            results["tools"][tool.name] = {"version": tool.version(), "camera": tool.camera,
                                           "leaves_out": tool.leaves_out, "edit_is": tool.edit_is}

        builds = []
        wanted = [n for n in a.generate.split(",") if n]
        for name in wanted:
            size, steps = BUILDS[name]()
            (ctx.work / (name + ".steps")).write_text("\n".join(steps) + "\n", encoding="ascii")
            file = ctx.work / (name + ".litematic")
            run_once([ctx.clot, "edit", file, "@" + str(ctx.work / (name + ".steps"))], ctx.env, ctx.work, ctx.timeout)
            builds.append(Build(name, file))
        if a.builds:
            for path in sorted(Path(a.builds).glob("*.litematic")):
                name = path.stem if a.named else "own%d" % len(builds)
                file = ctx.work / (name + ".litematic")
                shutil.copyfile(path, file)
                builds.append(Build(name, file))
        for build in builds:
            print("prepare", build.name)
            build.prepare(ctx, a.warmup + a.runs)
            results["builds"][build.name] = {"size": build.size, "blocks": build.blocks}

        for build in builds:
            for size in results["sizes"]:
                w, h = map(int, size.split("x"))
                print(build.name, size)
                measure_cold(ctx, results, tools, build, w, h, rng)
                order = [t for t in tools if not getattr(t, "cold_only", False)]
                rng.shuffle(order)
                for tool in order:
                    print("  open", tool.name)
                    measure_open(ctx, results, tool, build, w, h)
                (ctx.out / "results.json").write_text(scrub(json.dumps(results, indent=1), ctx), encoding="utf-8")
                (ctx.out / "report.md").write_text(scrub(report(results), ctx), encoding="utf-8")
        for name in sheets(ctx.out, results):
            print("wrote", name.name)
        print("results in", ctx.out)
        for e in results["errors"]:
            print("FAILED:", scrub(e, ctx)[:300])
        return 1 if results["errors"] else 0
    finally:
        kill_all()
        shutil.rmtree(ctx.work, ignore_errors=True)


def main():
    p = argparse.ArgumentParser(description="Times Clot beside other headless renderers of .litematic files.")
    sub = p.add_subparsers(dest="what", required=True)
    s = sub.add_parser("setup", help="fetch and build the rivals")
    r = sub.add_parser("run", help="measure")
    for q in (s, r):
        q.add_argument("--tools", default=str(default_tools()), help="where the rivals are (default: %(default)s)")
        q.add_argument("--only", default="", help="names with commas")
    r.add_argument("--clot", required=True, help="the clot program")
    r.add_argument("--clot-commit", default="unknown", help="written into the report")
    r.add_argument("--jar", help="the game's jar (default: CLOT_JAR, or the newest release of the launcher)")
    r.add_argument("--builds", help="a folder of .litematic files to measure too")
    r.add_argument("--named", action="store_true", help="call those by their file names, which the report then shows")
    r.add_argument("--generate", default=",".join(BUILDS), help="test builds to make (default: %(default)s)")
    r.add_argument("--sizes", default="1600x900,768x512")
    r.add_argument("--runs", type=int, default=10)
    r.add_argument("--warmup", type=int, default=2)
    r.add_argument("--budget", type=float, default=240, help="seconds after which a slow one stops at 3 runs")
    r.add_argument("--timeout", type=float, default=600, help="seconds for one run")
    r.add_argument("--seed", type=int, help="of the order of the tools")
    r.add_argument("--out", default=str(Path(__file__).resolve().parent / "out"))
    a = p.parse_args()
    if a.what == "setup":
        setup(Path(a.tools), a.only.split(",") if a.only else ["blockscope", "nucleation", "deepslate-mcp"])
        return 0
    return run(a)


if __name__ == "__main__":
    sys.exit(main())
