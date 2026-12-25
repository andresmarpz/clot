# Benchmarks

Measured on 25 December 2026 with `bench/compare.py` on a MacBook Pro (Apple M5, 10 cores, 24 GB, macOS 27.2.1): the
median of 10 runs after 2 to warm up, all tools in turn. [bench/README.md](../bench/README.md) says how to repeat it,
what the builds are, and which other programs were looked at.

**The tools don't do the same work.** Clot works out block light, sky light and shadows of the sun, which none of the
others does. `clot-flat` is Clot without light and shadows, and the closest to them. On a Mac, Clot draws on the
processor.

| Tool | Version | Light and shadows | Smooth edges | Drew on |
|---|---|---|---|---|
| Clot | `a991ef5` | light, soft corners, sun | 2x | processor |
| Clot `--flat` | `a991ef5` | none | 2x | processor |
| [Blockscope](https://github.com/Linvin-1233/Blockscope) | 0.5.2 | soft corners | 2x | processor, its own choice |
| [Nucleation](https://github.com/Schem-at/Nucleation) | 0.22.0 | one fixed light | no | graphics card, most likely |
| [deepslate-mcp](https://github.com/Philogag/deepslate-mcp) | `2f99c4f` | fixed shade | no | graphics card |

Commit `a991ef5` is newer than release 0.4.0, which takes longer for a first picture and more memory: see
[below](#from-040-to-a991ef5). Nucleation and deepslate-mcp were measured a day earlier on the same Mac with the same
builds, and not again.

The builds are the large scenes of [bench/showcase](../bench/showcase/README.md):

| Build | Box | Blocks |
|---|---|---|
| guardian, a marble angel | 224 x 288 x 201 | 1,062,440 |
| dragon, around a broken tower | 224 x 282 x 187 | 553,985 |
| citadel, on a mountain | 206 x 287 x 216 | 1,322,272 |
| skyfalls, floating islands | 207 x 230 x 185 | 541,684 |
| harbour, with ships and pagodas | 204 x 280 x 212 | 1,508,503 |

## How to read the numbers

- **From zero to a picture**: the program starts, reads the build, draws it and saves the picture. That is what one picture
  costs.
- **An edit**: the build is open already, one block changes, and the clock stops when the new picture is there. That is what
  you wait for while you build. Clot and Nucleation keep the build open; Blockscope and deepslate-mcp can't edit, and
  read the whole file again.
- **1.7x faster** means the time of the other divided by that of Clot: 169 ms / 98 ms = 1.7. Twice as fast is half the time.
  A multiplier holds for one build and one kind of work: the 21x of the film is for an edit, not for a first picture.

## From zero to a picture

Milliseconds from the start of the program until it has written the picture and ended. At 1600 x 900:

| Build | Clot | Clot `--flat` | Blockscope | Nucleation | deepslate-mcp |
|---|---|---|---|---|---|
| guardian | 56 | **35** | 169 | 342 | 5170 |
| dragon | 48 | **31** | 167 | 319 | 2768 |
| citadel | 73 | **44** | 192 | 397 | 6586 |
| skyfalls | 67 | **41** | 198 | 361 | 4176 |
| harbour | 80 | **50** | 230 | 422 | 7089 |

At 768 x 512:

| Build | Clot | Clot `--flat` | Blockscope | Nucleation | deepslate-mcp |
|---|---|---|---|---|---|
| guardian | 52 | **33** | 149 | 340 | 5144 |
| dragon | 45 | **28** | 146 | 315 | 2721 |
| citadel | 72 | **42** | 171 | 399 | 6742 |
| skyfalls | 62 | **36** | 170 | 356 | 4159 |
| harbour | 76 | **47** | 207 | 423 | 7082 |

Nucleation gets a pack with only the assets of blocks. With the game's whole jar it takes about a second more for each
picture.

## An edit

Milliseconds from the change of one block to the new picture: what counts while you build. At 1600 x 900:

| Build | Clot | Clot `--flat` | Blockscope | Nucleation | deepslate-mcp |
|---|---|---|---|---|---|
| guardian | 3.3 | **2.8** | 78 | 309 | 4578 |
| dragon | 3.5 | **3.0** | 67 | 284 | 2508 |
| citadel | 4.3 | **3.3** | 87 | 355 | 6461 |
| skyfalls | 5.3 | **4.3** | 75 | 324 | 3922 |
| harbour | 4.2 | **3.4** | 94 | 372 | 6951 |

At 768 x 512:

| Build | Clot | Clot `--flat` | Blockscope | Nucleation | deepslate-mcp |
|---|---|---|---|---|---|
| guardian | 2.0 | **1.5** | 68 | 303 | 4565 |
| dragon | 2.3 | **1.7** | 57 | 277 | 2513 |
| citadel | 3.0 | **2.2** | 75 | 356 | 6420 |
| skyfalls | 3.5 | **2.6** | 60 | 312 | 3873 |
| harbour | 2.8 | **2.1** | 80 | 372 | 6857 |

## A new angle in an open process

Milliseconds for a picture of the same build from another side. At 1600 x 900:

| Build | Clot | Clot `--flat` | Blockscope | Nucleation | deepslate-mcp |
|---|---|---|---|---|---|
| guardian | 13.6 | **11.6** | 26.5 | 289 | 4631 |
| dragon | 12.3 | **10.1** | 22.1 | 268 | 2494 |
| citadel | 16.9 | **14.6** | 30.5 | 333 | 6441 |
| skyfalls | 19.7 | **17.4** | 32.1 | 307 | 3902 |
| harbour | 18.2 | **15.7** | 34.1 | 347 | 6999 |

At 768 x 512:

| Build | Clot | Clot `--flat` | Blockscope | Nucleation | deepslate-mcp |
|---|---|---|---|---|---|
| guardian | 8.8 | **7.9** | 16.1 | 282 | 4596 |
| dragon | 7.7 | **6.7** | 11.7 | 258 | 2508 |
| citadel | 12.0 | **10.5** | 18.9 | 325 | 6382 |
| skyfalls | 14.2 | **12.8** | 18.7 | 296 | 3856 |
| harbour | 13.0 | **11.6** | 21.6 | 342 | 6903 |

## Memory

The most that a process held, in MB. One picture at 1600 x 900:

| Build | Clot | Clot `--flat` | Blockscope | Nucleation | deepslate-mcp |
|---|---|---|---|---|---|
| guardian | 120 | **88** | 248 | 602 | 2694 |
| dragon | 107 | **83** | 231 | 477 | 1413 |
| citadel | 147 | **102** | 255 | 893 | 3095 |
| skyfalls | 126 | **93** | 246 | 771 | 1971 |
| harbour | 119 | **106** | 265 | 930 | 3062 |

One picture at 768 x 512:

| Build | Clot | Clot `--flat` | Blockscope | Nucleation | deepslate-mcp |
|---|---|---|---|---|---|
| guardian | 112 | **93** | 135 | 606 | 2676 |
| dragon | 99 | **83** | 119 | 467 | 1397 |
| citadel | 130 | **105** | 141 | 870 | 3038 |
| skyfalls | 117 | **84** | 132 | 760 | 1946 |
| harbour | 109 | **94** | 151 | 948 | 3064 |

A process kept open at 1600 x 900, over all its pictures and edits:

| Build | Clot | Clot `--flat` | Blockscope | Nucleation | deepslate-mcp |
|---|---|---|---|---|---|
| guardian | 272 | **234** | 366 | 1730 | 2639 |
| dragon | 253 | **216** | 332 | 1381 | 2218 |
| citadel | 302 | **258** | 702 | 2161 | 3014 |
| skyfalls | 257 | **222** | 379 | 1554 | 3247 |
| harbour | 301 | **260** | 695 | 2372 | 3134 |

A process kept open at 768 x 512:

| Build | Clot | Clot `--flat` | Blockscope | Nucleation | deepslate-mcp |
|---|---|---|---|---|---|
| guardian | 237 | **198** | 333 | 1733 | 2653 |
| dragon | 219 | **182** | 292 | 1366 | 2201 |
| citadel | 265 | **222** | 389 | 2154 | 2994 |
| skyfalls | 225 | **192** | 436 | 1546 | 3193 |
| harbour | 264 | **224** | 419 | 2362 | 3116 |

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

Release 0.4.0 at 1600 x 900, all five tools in one run, measured as above. From zero to a picture:

| Build | Clot | Clot `--flat` | Blockscope | Nucleation | deepslate-mcp |
|---|---|---|---|---|---|
| dragon | 98 | **56** | 169 | 323 | 2796 |
| guardian | 107 | **64** | 176 | 351 | 5266 |
| skyfalls | 108 | **60** | 197 | 367 | 4244 |
| citadel | 118 | **68** | 193 | 407 | 6924 |
| harbour | 133 | **81** | 230 | 428 | 7084 |

An edit of one block in an open process:

| Build | Clot | Clot `--flat` | Blockscope | Nucleation | deepslate-mcp |
|---|---|---|---|---|---|
| dragon | 3.4 | **2.9** | 70 | 283 | 2462 |
| guardian | 3.4 | **2.8** | 80 | 306 | 4603 |
| skyfalls | 5.3 | **4.2** | 74 | 324 | 3911 |
| citadel | 4.2 | **3.3** | 88 | 356 | 6472 |
| harbour | 4.0 | **3.5** | 95 | 378 | 6943 |

For the one picture from zero Blockscope needed 10 % less memory than Clot on the citadel and 1 % less on the harbour.

The guardian goes up in the film at the times of the Mac, but its pictures were drawn on another computer, and the camera
flights weren't drawn in real time.

## Where others come closest

On these five builds and this Mac none of the others was better than Clot in time or memory. Blockscope comes closest:
in memory for one small picture, where Clot needs 8 to 28 % less at 768 x 512, and in time when only the angle
changes, where skyfalls takes it 18.7 ms and Clot 14.2.

## After a pause

The edits above follow each other at once. After a pause, as when an agent thinks in between, the processor has gone
to rest and every tool takes longer. Milliseconds with 2 s before each edit, at 768 x 512, medians of 30:

| | guardian | citadel | harbour |
|---|---|---|---|
| One block, Clot | 8.2 | 8.7 | 10.3 |
| One block, Clot 0.4.0 | 7.3 | 10.4 | 10.3 |
| One block, Blockscope | 100 | 107 | 110 |
| A taller build, Clot | 32 | 39 | 42 |
| A taller build, Clot 0.4.0 | 74 | 79 | 80 |

Clot and 0.4.0 are level at one block: two rounds of the same program differed by up to 1.5 ms.

## From 0.4.0 to `a991ef5`

The same builds on the same Mac, with light and shadows, at 768 x 512. An edit that makes the build taller sets one
block on top of its highest one, 20 times in a row without a pause; the camera then moves, so all of the picture is
new:

| Build | From nothing, ms | An edit, ms | A taller build, ms | One picture, MB | Kept open, MB |
|---|---|---|---|---|---|
| guardian | 102 → 52 | 2.0 → 2.0 | 42.6 → 14.1 | 213 → 112 | 256 → 237 |
| dragon | 94 → 45 | 2.2 → 2.3 | 36.1 → 10.9 | 190 → 99 | 236 → 219 |
| citadel | 113 → 72 | 2.9 → 3.0 | 47.0 → 19.7 | 246 → 130 | 290 → 265 |
| skyfalls | 102 → 62 | 3.7 → 3.5 | 40.9 → 20.9 | 213 → 117 | 252 → 225 |
| harbour | 128 → 76 | 2.8 → 2.8 | 51.2 → 21.8 | 228 → 109 | 276 → 264 |

A first picture now works out light, unpacks the file and places the blocks on all cores, and is written without
waiting until the disk has it for good; the last of these alone is 8 to 9 ms. Large buffers go back to macOS as soon
as they are done with: it would keep them ([an issue of Blood](https://github.com/anomalyco/blood/issues/5309)). A
build that gets taller stays where it is in memory, and after 20 such edits the process needs 350 to 437 MB instead of
1053 to 1440.

New angles and edits of one block take as long as in 0.4.0. The new angles of dragon in the tables above had a slow
run: a second one gave 11.1 and 7.1 ms. The pictures aren't those of 0.4.0: far textures are smoother, and water and
lava flow.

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
- To Nucleation and deepslate-mcp: their numbers are from an earlier day than those beside them.
