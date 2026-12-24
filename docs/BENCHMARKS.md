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

An edit of the open build and its picture on the same Mac, in milliseconds. `c067d9c` comes after 0.1.0 and is in no release
yet. It was measured in a run of its own, the oldest version directly after it, 0.1.0 some time before:

| Build | 768 x 512: `a4559e5` | 0.1.0 | `c067d9c` | 1600 x 900: `a4559e5` | `c067d9c` |
|---|---|---|---|---|---|
| house-20 | 6 | 5 | **4** | 11 | **9** |
| hills-64 | 11 | 6 | **5** | 17 | **10** |
| village-128 | 24 | 14 | **10** | 33 | **17** |
| city-200 | 73 | 30 | **20** | 88 | **28** |

Since `a4559e5` only what is near an edit gets new shadows, and hidden faces are skipped early; since 0.1.0 an edit changes
the build where it is instead of a copy. In the run of `c067d9c` Blockscope took 45 ms for the city at 768 x 512. After three
edits, and after 12 harder ones with lamps, holes and roofs, the picture was that of a fresh process, pixel for pixel.

## Drawing over the last picture, on the processor

After an edit with the same camera and size only what may have changed is drawn again. On a busy Windows computer without
the card, from the edit of a few blocks to the new picture, 768 x 512, in milliseconds, medians before and after:

| Build | With light | `--flat` |
|---|---|---|
| house | 31 to 20 | 17 to 6 |
| village-128 | 77 to 18 | 49 to 14 |
| city-200 | 155 to 57 | 114 to 35 |

The drawing alone went from 14 to 1 ms for the house and from 105 to 10 for the city; shrinking, from 3 to 4 ms down to
half a millisecond. The first picture and new views took as long as before. It holds about 12 MB more at 768 x 512
after one view and 30 MB after many, and 50 MB at 1600 x 900. Not measured on the Mac, and the tables above are from
before this.
