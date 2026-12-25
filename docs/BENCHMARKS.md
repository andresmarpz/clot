# Benchmarks

Measured on 25 December 2026 with `bench/compare.py` on a MacBook Pro (Apple M5, 10 cores, 24 GB, macOS 27.2.1): the
median of 10 runs after 2 to warm up, all tools in turn. [bench/README.md](../bench/README.md) says how to repeat it,
what the builds are, and which other programs were looked at.

**The tools don't do the same work.** Clot works out block light, sky light and shadows of the sun, which none of the
others does. `clot-flat` is Clot without light and shadows, and the closest to them. On a Mac, Clot draws on the
processor.

| Tool | Version | Light and shadows | Smooth edges | Drew on |
|---|---|---|---|---|
| Clot | `b67e091` | light, soft corners, sun | 2x | processor |
| Clot `--flat` | `b67e091` | none | 2x | processor |
| [Blockscope](https://github.com/Linvin-1233/Blockscope) | 0.5.2 | soft corners | 2x | processor, its own choice |
| [Nucleation](https://github.com/Schem-at/Nucleation) | 0.22.0 | one fixed light | no | graphics card, most likely |
| [deepslate-mcp](https://github.com/Philogag/deepslate-mcp) | `2f99c4f` | fixed shade | no | graphics card |

Release 0.4.0 is as fast as commit `b67e091` here, and release 0.2.1 slower: see [below](#from-021-to-b67e091). Nucleation and
deepslate-mcp were measured a day earlier on the same Mac with the same builds, and not again.

The builds are the large scenes of [bench/showcase](../bench/showcase/README.md):

| Build | Box | Blocks |
|---|---|---|
| guardian, a marble angel | 224 x 288 x 201 | 1,062,440 |
| dragon, around a broken tower | 224 x 282 x 187 | 553,985 |
| citadel, on a mountain | 206 x 287 x 216 | 1,322,272 |
| skyfalls, floating islands | 207 x 230 x 185 | 541,684 |
| harbour, with ships and pagodas | 204 x 280 x 212 | 1,508,503 |

## An edit in an open process

Milliseconds from the change of one block to the new picture: what counts while you build. At 1600 x 900:

| Build | Clot | Clot `--flat` | Blockscope | Nucleation | deepslate-mcp |
|---|---|---|---|---|---|
| guardian | 3.2 | **2.8** | 77.8 | 309 | 4578 |
| dragon | 3.4 | **2.9** | 67.9 | 284 | 2508 |
| citadel | 4.3 | **3.4** | 88.3 | 355 | 6461 |
| skyfalls | 5.3 | **4.4** | 73.8 | 324 | 3922 |
| harbour | 4.2 | **3.5** | 96.0 | 372 | 6951 |

At 768 x 512:

| Build | Clot | Clot `--flat` | Blockscope | Nucleation | deepslate-mcp |
|---|---|---|---|---|---|
| guardian | 2.1 | **1.6** | 69.7 | 303 | 4565 |
| dragon | 2.3 | **1.8** | 57.4 | 277 | 2513 |
| citadel | 3.1 | **2.1** | 76.5 | 356 | 6420 |
| skyfalls | 3.3 | **2.6** | 60.1 | 312 | 3873 |
| harbour | 2.9 | **2.1** | 80.1 | 372 | 6857 |

## A new process

Milliseconds from the start of the program until the picture is on the disk. At 1600 x 900:

| Build | Clot | Clot `--flat` | Blockscope | Nucleation | deepslate-mcp |
|---|---|---|---|---|---|
| guardian | 106 | **63** | 170 | 342 | 5170 |
| dragon | 96 | **55** | 167 | 319 | 2768 |
| citadel | 118 | **68** | 192 | 397 | 6586 |
| skyfalls | 106 | **59** | 195 | 361 | 4176 |
| harbour | 131 | **81** | 229 | 422 | 7089 |

At 768 x 512:

| Build | Clot | Clot `--flat` | Blockscope | Nucleation | deepslate-mcp |
|---|---|---|---|---|---|
| guardian | 101 | **59** | 149 | 340 | 5144 |
| dragon | 93 | **52** | 148 | 315 | 2721 |
| citadel | 113 | **64** | 170 | 399 | 6742 |
| skyfalls | 101 | **55** | 171 | 356 | 4159 |
| harbour | 126 | **77** | 206 | 423 | 7082 |

Nucleation gets a pack with only the assets of blocks. With the game's whole jar it takes about a second more for each
picture.

## A new angle in an open process

Milliseconds for a picture of the same build from another side. At 1600 x 900:

| Build | Clot | Clot `--flat` | Blockscope | Nucleation | deepslate-mcp |
|---|---|---|---|---|---|
| guardian | 13.8 | **11.9** | 26.6 | 289 | 4631 |
| dragon | 11.1 | **9.7** | 22.2 | 268 | 2494 |
| citadel | 17.2 | **15.2** | 30.6 | 333 | 6441 |
| skyfalls | 19.9 | **17.7** | 32.3 | 307 | 3902 |
| harbour | 20.8 | **16.0** | 34.3 | 347 | 6999 |

At 768 x 512:

| Build | Clot | Clot `--flat` | Blockscope | Nucleation | deepslate-mcp |
|---|---|---|---|---|---|
| guardian | 9.0 | **8.0** | 16.3 | 282 | 4596 |
| dragon | 7.3 | **6.5** | 11.6 | 258 | 2508 |
| citadel | 12.0 | **10.7** | 19.0 | 325 | 6382 |
| skyfalls | 13.9 | **12.3** | 18.8 | 296 | 3856 |
| harbour | 13.3 | **12.4** | 20.9 | 342 | 6903 |

## Memory

The most that a process held, in MB. One picture at 1600 x 900:

| Build | Clot | Clot `--flat` | Blockscope | Nucleation | deepslate-mcp |
|---|---|---|---|---|---|
| guardian | 248 | **200** | 248 | 602 | 2694 |
| dragon | 223 | **179** | 231 | 477 | 1413 |
| citadel | 280 | **234** | 254 | 893 | 3095 |
| skyfalls | 247 | **196** | 246 | 771 | 1971 |
| harbour | 268 | **237** | 266 | 930 | 3062 |

One picture at 768 x 512:

| Build | Clot | Clot `--flat` | Blockscope | Nucleation | deepslate-mcp |
|---|---|---|---|---|---|
| guardian | 212 | 167 | **135** | 606 | 2676 |
| dragon | 190 | 149 | **118** | 467 | 1397 |
| citadel | 246 | 196 | **139** | 870 | 3038 |
| skyfalls | 214 | 163 | **133** | 760 | 1946 |
| harbour | 232 | 199 | **151** | 948 | 3064 |

A process kept open at 1600 x 900, over all its pictures and edits:

| Build | Clot | Clot `--flat` | Blockscope | Nucleation | deepslate-mcp |
|---|---|---|---|---|---|
| guardian | 280 | **241** | 362 | 1730 | 2639 |
| dragon | 256 | **221** | 334 | 1381 | 2218 |
| citadel | 328 | **282** | 699 | 2161 | 3014 |
| skyfalls | 278 | **233** | 381 | 1554 | 3247 |
| harbour | 316 | **282** | 690 | 2372 | 3134 |

A process kept open at 768 x 512:

| Build | Clot | Clot `--flat` | Blockscope | Nucleation | deepslate-mcp |
|---|---|---|---|---|---|
| guardian | 257 | **214** | 333 | 1733 | 2653 |
| dragon | 236 | **194** | 292 | 1366 | 2201 |
| citadel | 292 | **244** | 390 | 2154 | 2994 |
| skyfalls | 254 | **204** | 436 | 1546 | 3193 |
| harbour | 277 | **246** | 423 | 2362 | 3116 |

## A build that goes up

`python bench/showcase/live.py grow angel OUT --size 1920x1080 --edits 60` sets the guardian, 1,062,440 blocks, in 59 large
edits written beforehand, through `clot mcp`, with a picture after each. By release 0.4.0, 15 runs: **2.38 s**
in the median, 2.35 to 2.42 s. The clock counts the edits and the pictures; it leaves out the start of the server, the
reading of the game and one picture to warm up.

The large scenes in the same way, the three releases in turn, in seconds; 5 runs of the guardian and 2 of the others:

| Build | 0.2.1 | 0.3.0 | 0.4.0 |
|---|---|---|---|
| guardian | 3.47 | 3.78 | **2.41** |
| dragon | 3.47 | 3.45 | **2.29** |
| citadel | 3.76 | 3.60 | **2.77** |
| skyfalls | 4.00 | 3.65 | **2.82** |
| harbour | 3.52 | 3.78 | **2.81** |

0.3.0 looked through all changed layers again at each step down a column, which cost large, tall edits dearly.

The last picture isn't quite that of a new process: 0.6 % of the pixels differ, 42 of them visibly, along the edges of
shadows. The blocks are the same.

## The numbers of the launch film

Release 0.4.0 at 1600 x 900, all five tools in one run, measured as above. An edit of one block in an open process:

| Build | Clot | Clot `--flat` | Blockscope | Nucleation | deepslate-mcp |
|---|---|---|---|---|---|
| dragon | 3.4 | **2.9** | 70 | 283 | 2462 |
| guardian | 3.4 | **2.8** | 80 | 306 | 4603 |
| skyfalls | 5.3 | **4.2** | 74 | 324 | 3911 |
| citadel | 4.2 | **3.3** | 88 | 356 | 6472 |
| harbour | 4.0 | **3.5** | 95 | 378 | 6943 |

A new process, from its start to the picture on the disk:

| Build | Clot | Clot `--flat` | Blockscope | Nucleation | deepslate-mcp |
|---|---|---|---|---|---|
| dragon | 98 | **56** | 169 | 323 | 2796 |
| guardian | 107 | **64** | 176 | 351 | 5266 |
| skyfalls | 108 | **60** | 197 | 367 | 4244 |
| citadel | 118 | **68** | 193 | 407 | 6924 |
| harbour | 133 | **81** | 230 | 428 | 7084 |

For that one picture Blockscope needed 10 % less memory than Clot on the citadel and 1 % less on the harbour.

The guardian goes up in the film at the times of the Mac, but its pictures were drawn on another computer, and the camera
flights weren't drawn in real time.

## Where others are better

- **Blockscope needs less memory for one small picture**: at 768 x 512 35 to 43 % less than Clot, and 19 to 29 % less than
  `clot-flat`. At 1600 x 900 it needs 9 % less on the citadel, and the others are within 3 %. A process kept open needs
  less with Clot, by 19 to 60 %.
- **Blockscope is closest in time** when only the angle changes: skyfalls at 768 x 512 takes it 18.8 ms, and Clot 13.9.

## From 0.2.1 to `b67e091`

The same builds on the same Mac, with light and shadows, at 768 x 512. Release 0.2.1 was measured some hours before, in a run of
its own:

| Build | An edit, ms | From nothing, ms | One picture, MB | Kept open, MB |
|---|---|---|---|---|
| guardian | 21.4 → 2.1 | 123 → 101 | 363 → 212 | 553 → 257 |
| dragon | 17.6 → 2.3 | 114 → 93 | 325 → 190 | 392 → 236 |
| citadel | 22.2 → 3.1 | 135 → 113 | 392 → 246 | 588 → 292 |
| skyfalls | 20.0 → 3.3 | 125 → 101 | 337 → 214 | 732 → 254 |
| harbour | 22.5 → 2.9 | 150 → 126 | 366 → 232 | 508 → 277 |

An edit now looks again only at what it can have changed: light, faces, shadows, the aim of the camera, faces that one can look
through, and the strips of the PNG. The pictures are those of 0.2.1, pixel for pixel: over 1,200 were compared with
`2b34008`, and 860 of that one with `b67e091`, which differs from it in a single change.

## Where the comparison isn't fair

- To Blockscope and deepslate-mcp: they can't edit and get a new file each time, which they have to read. The time of
  making that file isn't counted, which is in their favour.
- To Clot: it fills more of the frame, so it draws more pixels, and its open process sends pictures as text through a
  pipe while the others write files.
- To the others: the builds come from Clot's own project and were sculpted by looking at its pictures. All five are large;
  small builds aren't covered.
- To the others: each edit is a single block, which suits Clot, as it draws only the changed part again.
- To Clot: its new angle of the harbour at 1600 x 900 had a noisy run. Repeated, it took 18.1 ms instead of 20.8.
- To Nucleation and deepslate-mcp: their numbers are from an earlier day than those beside them.
