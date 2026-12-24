# Benchmarks

Measured on 24 December 2026 with `bench/compare.py` on a MacBook Pro (Apple M5, 10 cores, 24 GB, macOS 27.2.1): the
median of 10 runs after 2 to warm up, all tools in turn. [bench/README.md](../bench/README.md) says how to repeat it,
what the builds are, and which other programs were looked at.

**The tools don't do the same work.** Clot works out block light, sky light and shadows of the sun, which none of the
others does. `clot-flat` is Clot without light and shadows, and the closest to them. On a Mac, Clot draws on the
processor.

| Tool | Version | Light and shadows | Smooth edges | Drew on |
|---|---|---|---|---|
| Clot | `a4559e5` | light, soft corners, sun | 2x | processor |
| Clot `--flat` | `a4559e5` | none | 2x | processor |
| [Blockscope](https://github.com/Linvin-1233/Blockscope) | 0.5.2 | soft corners | 2x | processor, its own choice |
| [Nucleation](https://github.com/Schem-at/Nucleation) | 0.22.0 | one fixed light | no | graphics card, most likely |
| [deepslate-mcp](https://github.com/Philogag/deepslate-mcp) | `2f99c4f` | fixed shade | no | graphics card |

Nucleation and deepslate-mcp were measured minutes before the others, in a run of the same kind.

## A new process, 1600 x 900

Milliseconds from the start of the program until the picture is on the disk.

| Build | Clot | Clot `--flat` | Blockscope | Nucleation | deepslate-mcp |
|---|---|---|---|---|---|
| house-20, 923 blocks | 23 | **20** | 70 | 209 | 260 |
| hills-64, 60,202 | 32 | **23** | 84 | 225 | 586 |
| village-128, 237,637 | 52 | **34** | 97 | 255 | 1368 |
| city-200, 271,225 | 133 | **71** | 138 | 371 | 3881 |

Nucleation gets a pack with only the assets of blocks. With the game's whole jar it takes about a second more for each
picture.

## An edit in an open process, 768 x 512

Milliseconds from the change of one block to the new picture: what counts when an agent builds.

| Build | Clot | Clot `--flat` | Blockscope | Nucleation | deepslate-mcp |
|---|---|---|---|---|---|
| house-20 | 6 | **3** | 6 | 182 | 32 |
| hills-64 | 11 | **5** | 9 | 197 | 279 |
| village-128 | 23 | **14** | 16 | 219 | 1033 |
| city-200 | 71 | **38** | 44 | 324 | 3497 |

## Where others are better

- **Blockscope is faster than Clot with light** for edits at 768 x 512 of hills, the village and the city, by up to
  27 ms, and for edits of the city at 1600 x 900: 75 ms against 87. At 768 x 512 it also draws the city faster from
  nothing, 100 ms against 119, and again when it is open, 25 against 33. Beside `clot-flat`, the closer match, it is
  ahead only there, by 2 ms.
- **Blockscope needs less memory** for large builds: 227 MB for the city at 1600 x 900, where Clot takes 521.

## Where the comparison isn't fair

- To Blockscope and deepslate-mcp: they can't edit and get a new file each time, which they have to read. The time of
  making that file isn't counted, which is in their favour.
- To Clot: it fills more of the frame, so it draws more pixels, and its open process sends pictures as text through a
  pipe while the others write files.

## What faster edits brought

An edit renews light and faces only where the change can reach. On a Core i5-9600K with a GeForce RTX 2070 SUPER, the
picture after an edit, without the edit itself, in milliseconds, the medians of two series of 10 each:

| Build | Before | Now |
|---|---|---|
| House | 8.1 and 8.3 | 7.1 and 7.1 |
| village-128 | 79 and 78 | 24 and 28 |
| city-200 | 411 and 317 | 48 and 50 |

The edit itself takes 5, 10 and 19 ms more. On the Mac, where the processor draws, an edit of the city with its picture
went from 103 to 71 ms, with the same pictures.
