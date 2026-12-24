"""Plays a scene through Clot's server for agents, keeps every picture and says how long each took.

    python live.py steps castle OUT [--runs 5]             one edit and one picture for each step of STEPS
    python live.py grow dragon OUT [--edits 90]            the same for the stages of a sculpture, in so many edits
    python live.py fly dragon OUT --file F [--frames 240] [--turn DEGREES] [--time day,dusk,night]    around a shot

`--size 1280x720`, `--shot hero`, and `--no-pictures`, which only measures. A time is what an agent
waits: from sending the edit until its whole picture is there. OUT gets the pictures and `times.json`.
"""
import argparse
import base64
import importlib
import json
import math
import pathlib
import platform
import re
import statistics
import subprocess
import tempfile
import time

import voxel


class Server:
    def __init__(self, folder):
        self.p = subprocess.Popen([voxel.clot(), "mcp"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, cwd=folder)
        self.n = 0
        self.about = self.ask("initialize", {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "live", "version": "1"}})["serverInfo"]

    def ask(self, method, params):
        self.n += 1
        self.p.stdin.write((json.dumps({"jsonrpc": "2.0", "id": self.n, "method": method, "params": params}) + "\n").encode())
        self.p.stdin.flush()
        r = json.loads(self.p.stdout.readline())
        if "error" in r or r["result"].get("isError"):
            raise SystemExit(str(r)[:1500])
        return r["result"]

    def call(self, tool, **args):
        """The text, the picture and the milliseconds of one call."""
        t = time.perf_counter()
        r = self.ask("tools/call", {"name": tool, "arguments": args})
        ms = (time.perf_counter() - t) * 1000
        pictures = [base64.b64decode(c["data"]) for c in r["content"] if c["type"] == "image"]
        return " ".join(c.get("text", "") for c in r["content"]), pictures[0] if pictures else None, ms

    def close(self):
        self.p.stdin.close()
        self.p.wait()


def eye(options):
    """Options of the command line as the arguments of the tool."""
    out, i = {}, 0
    while i < len(options):
        name = options[i].lstrip("-")
        out[name] = int(options[i + 1]) if name == "cut" else options[i + 1]
        i += 2
    return out


def play(steps, view, ground):
    """One run in a server of its own: for each step when its picture was there, in seconds, and the picture."""
    with tempfile.TemporaryDirectory() as folder:
        s = Server(folder)
        s.call("open", file="live.litematic")
        # The jar is read and, on Windows, the graphics card awake before the clock starts.
        s.call("edit", steps=f"fill {ground} stone")
        s.call("look", **view)
        time.sleep(4)
        s.call("look", **view)
        s.call("edit", steps=f"clear {ground}")
        out, start = [], time.perf_counter()
        for step in steps:
            edit = s.call("edit", steps=step)[2]
            _, picture, look = s.call("look", **view)
            out.append((time.perf_counter() - start, edit, look, picture))
        about = s.about
        s.close()
    return out, about


def chunks(world, count):
    """The way from nothing through the stages of a world, in about `count` edits, each from low to high."""
    parts, old = [], None
    now = world.cells
    for _, cells in world.stages + [("end", now)]:
        world.cells = cells
        lines = world.steps(old)
        if lines:
            parts.append(lines)
        old = cells
    world.cells = now
    total = sum(math.sqrt(len(p)) for p in parts)
    out = []
    for p in parts:
        n = max(1, round(count * math.sqrt(len(p)) / total))
        out += ["\n".join(p[len(p) * i // n:len(p) * (i + 1) // n]) for i in range(n)]
    return [c for c in out if c]


def main():
    a = argparse.ArgumentParser()
    a.add_argument("what", choices=["steps", "grow", "fly"])
    a.add_argument("scene")
    a.add_argument("out", type=pathlib.Path)
    a.add_argument("--size", default="1280x720")
    a.add_argument("--shot", default="hero")
    a.add_argument("--runs", type=int, default=5)
    a.add_argument("--edits", type=int, default=90)
    a.add_argument("--frames", type=int, default=240)
    a.add_argument("--file", type=pathlib.Path)
    a.add_argument("--turn", type=float, default=60)
    a.add_argument("--time")
    a.add_argument("--no-pictures", action="store_true")
    o = a.parse_args()
    o.out.mkdir(parents=True, exist_ok=True)
    scene = importlib.import_module(o.scene)
    view = dict(eye(scene.SHOTS[o.shot]), size=o.size)
    note = {"scene": o.scene, "size": o.size, "system": platform.platform(), "machine": platform.machine()}
    if o.what == "fly":
        s = Server(o.file.resolve().parent)
        blocks = int(re.search(r"([\d,]+) blocks", s.call("open", file=o.file.name)[0])[1].replace(",", ""))
        at, to = ([float(v) for v in view[k].split(",")] for k in ("from", "to"))
        far, start = math.hypot(at[0] - to[0], at[2] - to[2]), math.atan2(at[0] - to[0], at[2] - to[2])
        times = (o.time or view.get("time", "day")).split(",")
        s.call("look", **view)
        ms = []
        for i in range(o.frames):
            part = i / max(o.frames - 1, 1)
            # The shot itself is the middle of the way, and the way begins and ends softly.
            turn = start + math.radians(o.turn) * (part - 0.5 - math.sin(2 * math.pi * part) / (4 * math.pi))
            place = f"{to[0] + far * math.sin(turn):.2f},{at[1]:.2f},{to[2] + far * math.cos(turn):.2f}"
            hour = times[min(int(part * len(times)), len(times) - 1)]
            _, picture, took = s.call("look", **dict(view, **{"from": place, "time": hour}))
            ms.append(took)
            if not o.no_pictures:
                (o.out / f"{i:04}.png").write_bytes(picture)
        note.update(clot=s.about, blocks=blocks, look=ms, median=statistics.median(ms))
        s.close()
        print(f"{o.scene}: {len(ms)} pictures, median {note['median']:.1f} ms each")
    else:
        if o.what == "steps":
            steps, ground = scene.STEPS, "0..111,0,0..111"
        else:
            w = scene.build()
            steps, ground = chunks(w, o.edits), f"0..{w.size[0] - 1},0,0..{w.size[2] - 1}"
        runs = []
        for i in range(o.runs):
            run, about = play(steps, view, ground)
            runs.append(run)
            print(f"run {i + 1}: {len(run)} edits with a picture each in {run[-1][0]:.2f} s", flush=True)
        # The run in the middle is the one to show, not the best.
        run = sorted(runs, key=lambda r: r[-1][0])[(len(runs) - 1) // 2]
        if not o.no_pictures:
            for i, step in enumerate(run):
                (o.out / f"{i:04}.png").write_bytes(step[3])
        note.update(clot=about, lines=[s.count("\n") + 1 for s in steps], totals=[r[-1][0] for r in runs], at=[r[0] for r in run], edit=[r[1] for r in run], look=[r[2] for r in run])
        print(f"shown: {run[-1][0]:.2f} s; median edit {statistics.median(note['edit']):.1f} ms, median picture {statistics.median(note['look']):.1f} ms")
    (o.out / "times.json").write_text(json.dumps(note), encoding="utf-8")


if __name__ == "__main__":
    main()
