# Benchmarks

Measured on 24 December 2026 with `bench/compare.py` on a MacBook Pro (Apple M5, 10 cores, 24 GB, macOS 27.2.1): the
median of 10 runs after 2 to warm up, all tools in turn. [bench/README.md](../bench/README.md) says how to repeat it,
what the builds are, and which other programs were looked at.

**The tools don't do the same work.** Clot works out block light, sky light and shadows of the sun, which none of the
others does. `clot-flat` is Clot without light and shadows, and the closest to them. On a Mac, Clot draws on the
processor.

| Tool | Version | Light and shadows | Smooth edges | Drew on |
|---|---|---|---|---|
| Clot | `b99ab92` | light, soft corners, sun | 2x | processor |
| Clot `--flat` | `b99ab92` | none | 2x | processor |
| [Blockscope](https://github.com/Linvin-1233/Blockscope) | 0.5.2 | soft corners | 2x | processor, its own choice |
| [Nucleation](https://github.com/Schem-at/Nucleation) | 0.22.0 | one fixed light | no | graphics card, most likely |
| [deepslate-mcp](https://github.com/Philogag/deepslate-mcp) | `2f99c4f` | fixed shade | no | graphics card |

## A new process, 1600 x 900

Milliseconds from the start of the program until the picture is on the disk.

| Build | Clot | Clot `--flat` | Blockscope | Nucleation | deepslate-mcp |
|---|---|---|---|---|---|
| house-20, 923 blocks | **25** | **20** | 70 | 1138 (214) | 265 |
| hills-64, 60,202 | **32** | **25** | 84 | 1174 | 585 |
| village-128, 237,637 | **53** | **37** | 98 | 1207 | 1361 |
| city-200, 271,225 | 141 | **85** | 137 | 1324 (361) | 3758 |

Nucleation packs the whole jar again for each picture, which takes about a second. In brackets are its times with only
the assets of blocks, 5 runs, which gave the same pictures. That is the fair number, and the harness does it so since.

## An edit in an open process, 768 x 512

Milliseconds from the change of one block to the new picture: what counts when an agent builds.

| Build | Clot | Clot `--flat` | Blockscope | Nucleation | deepslate-mcp |
|---|---|---|---|---|---|
| house-20 | 6 | **3** | 6 | 1118 | 32 |
| hills-64 | 13 | **6** | 9 | 1131 | 285 |
| village-128 | 28 | **16** | **16** | 1158 | 1010 |
| city-200 | 100 | 50 | **44** | 1254 | 3378 |

Nucleation's column has the whole jar in it, so it is about 0.9 s too high.

## Where others are better

- **Blockscope is faster than Clot with light** for edits of larger builds, and from nothing for the city. Beside
  `clot-flat`, the closer match, it wins only for the city at 768 x 512. With its `--backend gpu` it drew the city from
  nothing in 108 ms instead of 137.
- **Blockscope needs less memory** for large builds: 227 MB for the city at 1600 x 900, where Clot takes 588.

## Where the comparison isn't fair

- To Blockscope and deepslate-mcp: they can't edit and get a new file each time, which they have to read. The time of
  making that file isn't counted, which is in their favour.
- To Clot: it fills more of the frame, so it draws more pixels, and its open process sends pictures as text through a
  pipe while the others write files.

## Since then

An edit now renews light and faces only where the change can reach. On a Core i5-9600K with a GeForce RTX 2070 SUPER, the
picture after an edit, without the edit itself, in milliseconds, the medians of two series of 10 each:

| Build | Before | Now |
|---|---|---|
| House | 8.1 and 8.3 | 7.1 and 7.1 |
| village-128 | 79 and 78 | 24 and 28 |
| city-200 | 411 and 317 | 48 and 50 |

The edit itself takes 5, 10 and 19 ms more. The Mac wasn't measured with this version yet.
