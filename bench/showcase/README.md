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

`film.py` composes the launch film from what `live.py` recorded; its head says which folders it needs. It runs on Windows
for its fonts, and needs ffmpeg and Pillow. The clock of the castle runs in real time and counts Clot's work alone, as
the edits were written before. The scenes that grow are sped up, and the film says so.
