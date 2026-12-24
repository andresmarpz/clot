# Benchmarks

Measured on 24 December 2026 with `bench/compare.py` on a MacBook Pro (Apple M5, 10 cores, 24 GB, macOS 27.2.1): the
median of 10 runs after 2 to warm up, all tools in turn. [bench/README.md](../bench/README.md) says how to repeat it,
what the builds are, and which other programs were looked at.

**The tools don't do the same work.** Clot works out block light, sky light and shadows of the sun, which none of the
others does. `clot-flat` is Clot without light and shadows, and the closest to them. On a Mac, Clot draws on the
processor.

| Tool | Version | Light and shadows | Smooth edges | Drew on |
|---|---|---|---|---|
| Clot | 0.1.0 | light, soft corners, sun | 2x | processor |
| Clot `--flat` | 0.1.0 | none | 2x | processor |
| [Blockscope](https://github.com/Linvin-1233/Blockscope) | 0.5.2 | soft corners | 2x | processor, its own choice |
| [Nucleation](https://github.com/Schem-at/Nucleation) | 0.22.0 | one fixed light | no | graphics card, most likely |
| [deepslate-mcp](https://github.com/Philogag/deepslate-mcp) | `2f99c4f` | fixed shade | no | graphics card |

## A new process, 1600 x 900

Milliseconds from the start of the program until the picture is on the disk.

| Build | Clot | Clot `--flat` | Blockscope | Nucleation | deepslate-mcp |
|---|---|---|---|---|---|
| house-20, 923 blocks | 22 | **20** | 68 | 210 | 261 |
| hills-64, 60,202 | 29 | **23** | 84 | 225 | 586 |
| village-128, 237,637 | 45 | **32** | 99 | 255 | 1379 |
| city-200, 271,225 | 94 | **54** | 140 | 385 | 3941 |

Nucleation gets a pack with only the assets of blocks. With the game's whole jar it takes about a second more for each
picture.

## An edit in an open process, 768 x 512

Milliseconds from the change of one block to the new picture: what counts when an agent builds.

| Build | Clot | Clot `--flat` | Blockscope | Nucleation | deepslate-mcp |
|---|---|---|---|---|---|
| house-20 | 5 | **3** | 7 | 182 | 33 |
| hills-64 | 6 | **5** | 9 | 200 | 284 |
| village-128 | 14 | **12** | 17 | 219 | 1024 |
| city-200 | 30 | **28** | 45 | 320 | 3495 |

## An agent that builds

`python bench/showcase/live.py steps castle OUT` plays 75 edits written beforehand through `clot mcp`, each followed by a
picture. The clock counts the edits and the pictures; it leaves out the start of the server, the reading of the game and
one picture to warm up. The median of 15 runs:

| Picture | All 75 | Fastest to slowest | An edit | A picture |
|---|---|---|---|---|
| 1280 x 720 | 0.88 s | 0.87 to 0.90 s | 1.3 ms | 9.9 ms |
| 1920 x 1080 | 1.29 s | 1.27 to 1.33 s | 1.3 ms | 15.0 ms |

All 75 pictures were the same, pixel for pixel, as those of a new process for each edit.

## Where others are better

- **Blockscope needs less memory** for large builds. For one picture of the city at 1600 x 900 it takes 227 MB and Clot
  325; at 768 x 512, 116 against 289, and for the village 87 against 103. A process kept open needs less with Blockscope
  in seven of the eight cases.
- **Blockscope comes close** on large builds in small pictures: the city at 768 x 512 takes it 101 ms from nothing, and
  Clot 88. Told to use the graphics card, it takes 92, and Clot took 86 in that run. Edits weren't timed that way.

## Where the comparison isn't fair

- To Blockscope and deepslate-mcp: they can't edit and get a new file each time, which they have to read. The time of
  making that file isn't counted, which is in their favour.
- To Clot: it fills more of the frame, so it draws more pixels, and its open process sends pictures as text through a
  pipe while the others write files.

## From one version to the next

An edit of the open build and its picture on the same Mac, in milliseconds, with light and shadows. Each version was measured
in a run of its own, at different times of the same day. Commit `74bb96b` draws as release 0.2.0 does:

| Build | 768 x 512: `a4559e5` | 0.1.0 | `c067d9c` | `74bb96b` | Blockscope | 1600 x 900: `a4559e5` | `c067d9c` | `74bb96b` | Blockscope |
|---|---|---|---|---|---|---|---|---|---|
| house-20 | 6 | 5 | 4 | **3** | 6 | 11 | 9 | **5** | 20 |
| hills-64 | 11 | 6 | 5 | **2** | 9 | 17 | 10 | **5** | 24 |
| village-128 | 24 | 14 | 10 | **5** | 16 | 33 | 18 | **8** | 35 |
| city-200 | 73 | 30 | 20 | **8** | 45 | 88 | 27 | **11** | 74 |

- `0.1.0`: only what is near an edit gets new shadows, and hidden faces are skipped early.
- `c067d9c`: an edit changes the build where it is instead of a copy.
- `74bb96b`: with the same camera and size, only what an edit can have changed is drawn again. An edit that makes the build
  larger moves the camera, and then all is drawn.

What the last step costs: a first picture of the city takes 1.0 to 1.4 ms longer, and a new view in an open process up to
0.8 ms. An open process takes up to 16 MB more. It brings nothing at 1920 x 1080 in 0.2.0, where the picture is too large to be
kept; that came later. It brings nothing on the graphics card either.

The pictures of `74bb96b` were those of `c067d9c`, pixel for pixel: 2,548 pairs from two open processes side by side, 1,328
of them right after an edit, with lamps, water, glass, undo, and changes of time, view and cut.
