# Showcase

Large builds that show what Clot draws, and how fast. Each scene is a script: `voxel.py` is the kit that they are
sculpted with, `live.py` plays them through the server for agents and measures. No file here holds anything of Mojang's;
the pictures need your own game, as always.

    python -m venv /tmp/showcase && /tmp/showcase/bin/pip install numpy
    cd bench/showcase
    /tmp/showcase/bin/python live.py steps castle /tmp/castle

`CLOT` names the program if it isn't in the folder of the project. A time counts from sending an edit until the whole
picture is back, as an agent sees it. Of several runs the one in the middle is shown, not the best.

| Scene | What it is | Blocks |
|---|---|---|
| `castle.py` | A castle on an island, in 75 edits as an agent writes them | |
| `angel.py` | A marble angel with a sword and a halo, on a fountain | 1,062,440 |
| `falls.py` | Floating islands with a palace and a volcano, water and lava that flow | 541,684 |
| `dragon.py` | A dragon around a broken tower, breathing fire | 553,985 |
| `citadel.py` | A castle that climbs a mountain | 1,322,272 |
| `nightcity.py` | A harbour with ships and a spire, by night | 1,508,503 |

The large ones were sculpted by AI agents that looked at Clot's pictures. None was tried in the game: a block without
support may drop there.

## The film

51 seconds, 37 bars at 174 beats a minute, and every cut on a beat. Clot drew every 3D shot, and the music is a program in
Blood.

| File | What it does |
|---|---|
| `live.py` | Plays a build as it goes up, records and measures it |
| `dive.py` | Flies the camera through the builds, six pictures for each frame of the film, for the blur |
| `wordmark.py` | CLOT in blocks, which come together, are flown around and shatter |
| `film.py` | The pages: words, stamps and the charts, in the style of [blood-lang.org](https://blood-lang.org) |
| `cut.py` | Cuts everything to the music, with glow, shake and floods of ink on the graphics card |
| `music/` | The soundtrack, made with `pkg/audio` of Blood |

    python cut.py FOLDER film.mp4 --fonts FONTS --music film.wav --clock times.json --where "MacBook Pro, Apple M5"

It needs ffmpeg, Pillow, fonttools, brotli and moderngl, and the fonts of blood-lang.org, which aren't here. The head of
each file says what it reads.

What it claims, and how that was measured:

- **The guardian** goes up in the times of a real run on a MacBook Pro (M5), the middle one of 15. Its 59 edits were written
  beforehand, some thousand lines each; the clock counts Clot's work, and leaves out the start of the server and one picture
  to warm up. The pictures themselves were drawn on another computer.
- **The milliseconds** of the opening are those of the charts: a new process, from its start until the picture is on the
  disk.
- **The charts** show [docs/BENCHMARKS.md](../../docs/BENCHMARKS.md), and the large number is always that of the dragon:
  chosen before its times were known.
- **The builds that grow in red** are sped up, and the film says so. The flights weren't drawn in real time.
