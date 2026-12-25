# Benchmarks

Measured on 24 December 2026 with `bench/compare.py` on a MacBook Pro (Apple M5, 10 cores, 24 GB, macOS 27.2.1): the
median of 10 runs after 2 to warm up, all tools in turn. [bench/README.md](../bench/README.md) says how to repeat it,
what the builds are, and which other programs were looked at.

**The tools don't do the same work.** Clot works out block light, sky light and shadows of the sun, which none of the
others does. `clot-flat` is Clot without light and shadows, and the closest to them. On a Mac, Clot draws on the
processor.

| Tool | Version | Light and shadows | Smooth edges | Drew on |
|---|---|---|---|---|
| Clot | `889292c` | light, soft corners, sun | 2x | processor |
| Clot `--flat` | `889292c` | none | 2x | processor |
| [Blockscope](https://github.com/Linvin-1233/Blockscope) | 0.5.2 | soft corners | 2x | processor, its own choice |
| [Nucleation](https://github.com/Schem-at/Nucleation) | 0.22.0 | one fixed light | no | graphics card, most likely |
| [deepslate-mcp](https://github.com/Philogag/deepslate-mcp) | `2f99c4f` | fixed shade | no | graphics card |

Commit `889292c` lies between the releases 0.2.0 and 0.2.1. What 0.2.1 adds, above all less memory for large builds, isn't
in these numbers.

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
| guardian | 22.7 | **22.5** | 79.5 | 309 | 4578 |
| dragon | 19.3 | **18.8** | 69.1 | 284 | 2508 |
| citadel | 23.8 | **22.4** | 87.3 | 355 | 6461 |
| skyfalls | 22.2 | **20.8** | 74.3 | 324 | 3922 |
| harbour | 23.4 | **22.0** | 94.1 | 372 | 6951 |

At 768 x 512:

| Build | Clot | Clot `--flat` | Blockscope | Nucleation | deepslate-mcp |
|---|---|---|---|---|---|
| guardian | 21.1 | **20.3** | 69.2 | 303 | 4565 |
| dragon | 17.3 | **17.1** | 58.6 | 277 | 2513 |
| citadel | 22.4 | **21.0** | 76.5 | 356 | 6420 |
| skyfalls | 20.0 | **18.8** | 61.3 | 312 | 3873 |
| harbour | 21.2 | **20.3** | 80.9 | 372 | 6857 |

## A new process

Milliseconds from the start of the program until the picture is on the disk. At 1600 x 900:

| Build | Clot | Clot `--flat` | Blockscope | Nucleation | deepslate-mcp |
|---|---|---|---|---|---|
| guardian | 124 | **80** | 174 | 342 | 5170 |
| dragon | 115 | **71** | 169 | 319 | 2768 |
| citadel | 135 | **86** | 190 | 397 | 6586 |
| skyfalls | 127 | **76** | 194 | 361 | 4176 |
| harbour | 148 | **93** | 227 | 422 | 7089 |

At 768 x 512:

| Build | Clot | Clot `--flat` | Blockscope | Nucleation | deepslate-mcp |
|---|---|---|---|---|---|
| guardian | 119 | **76** | 153 | 340 | 5144 |
| dragon | 110 | **68** | 149 | 315 | 2721 |
| citadel | 130 | **83** | 169 | 399 | 6742 |
| skyfalls | 121 | **71** | 171 | 356 | 4159 |
| harbour | 143 | **88** | 205 | 423 | 7082 |

Nucleation gets a pack with only the assets of blocks. With the game's whole jar it takes about a second more for each
picture.

## A new angle in an open process

Milliseconds for a picture of the same build from another side. At 1600 x 900:

| Build | Clot | Clot `--flat` | Blockscope | Nucleation | deepslate-mcp |
|---|---|---|---|---|---|
| guardian | 15.4 | **13.8** | 26.6 | 289 | 4631 |
| dragon | 11.6 | **10.1** | 22.2 | 268 | 2494 |
| citadel | 18.7 | **16.9** | 30.5 | 333 | 6441 |
| skyfalls | 24.2 | **21.9** | 32.1 | 307 | 3902 |
| harbour | 19.7 | **17.3** | 34.3 | 347 | 6999 |

At 768 x 512:

| Build | Clot | Clot `--flat` | Blockscope | Nucleation | deepslate-mcp |
|---|---|---|---|---|---|
| guardian | 10.6 | **9.7** | 16.3 | 282 | 4596 |
| dragon | 7.4 | **6.5** | 12.1 | 258 | 2508 |
| citadel | 13.9 | **12.3** | 19.1 | 325 | 6382 |
| skyfalls | 17.7 | **16.0** | 18.9 | 296 | 3856 |
| harbour | 15.2 | **13.5** | 21.0 | 342 | 6903 |

## Memory

The most that a process held, in MB. One picture at 1600 x 900:

| Build | Clot | Clot `--flat` | Blockscope | Nucleation | deepslate-mcp |
|---|---|---|---|---|---|
| guardian | 446 | 348 | **248** | 602 | 2694 |
| dragon | 391 | 294 | **231** | 477 | 1413 |
| citadel | 513 | 420 | **255** | 893 | 3095 |
| skyfalls | 441 | 362 | **246** | 771 | 1971 |
| harbour | 478 | 409 | **265** | 930 | 3062 |

One picture at 768 x 512:

| Build | Clot | Clot `--flat` | Blockscope | Nucleation | deepslate-mcp |
|---|---|---|---|---|---|
| guardian | 413 | 314 | **135** | 606 | 2676 |
| dragon | 359 | 264 | **118** | 467 | 1397 |
| citadel | 480 | 385 | **141** | 870 | 3038 |
| skyfalls | 407 | 332 | **133** | 760 | 1946 |
| harbour | 448 | 378 | **152** | 948 | 3064 |

A process kept open at 1600 x 900, over all its pictures and edits:

| Build | Clot | Clot `--flat` | Blockscope | Nucleation | deepslate-mcp |
|---|---|---|---|---|---|
| guardian | 630 | 600 | **372** | 1730 | 2639 |
| dragon | 452 | 404 | **332** | 1381 | 2218 |
| citadel | 713 | **670** | 703 | 2161 | 3014 |
| skyfalls | 832 | 788 | **380** | 1554 | 3247 |
| harbour | 620 | **593** | 697 | 2372 | 3134 |

A process kept open at 768 x 512:

| Build | Clot | Clot `--flat` | Blockscope | Nucleation | deepslate-mcp |
|---|---|---|---|---|---|
| guardian | 603 | 559 | **334** | 1733 | 2653 |
| dragon | 428 | 381 | **293** | 1366 | 2201 |
| citadel | 682 | 640 | **390** | 2154 | 2994 |
| skyfalls | 806 | 765 | **435** | 1546 | 3193 |
| harbour | 592 | 567 | **420** | 2362 | 3116 |

## A build that goes up

`python bench/showcase/live.py grow angel OUT --size 1920x1080 --edits 60` sets the guardian, 1,062,440 blocks, in 59 large
edits written beforehand, through `clot mcp`, with a picture after each. By release 0.2.1, 15 runs: **3.39 s** in the median,
3.35 to 3.43 s. 0.2.0 took 5.30 s with 91 edits. The clock counts the edits and the pictures; it leaves out the start of the
server, the reading of the game and one picture to warm up.

The last picture isn't quite that of a new process: 0.6 % of the pixels differ, 42 of them visibly, along the edges of
shadows. The blocks are the same.

## The numbers of the launch film

A new process at 1600 x 900 as above, with release 0.2.1, in a later run. Four small builds are with them: a house of 923
blocks, hills of 60,202, a village of 237,637 and a city of 271,225. deepslate-mcp was measured an hour or so before the
others, with the same files.

| Build | Clot | Clot `--flat` | Blockscope | Nucleation | deepslate-mcp |
|---|---|---|---|---|---|
| dragon | 118 | **72** | 169 | 321 | 2784 |
| guardian | 126 | **81** | 175 | 342 | 5193 |
| skyfalls | 129 | **76** | 194 | 361 | 4171 |
| citadel | 138 | **86** | 191 | 393 | 6467 |
| harbour | 152 | **93** | 228 | 428 | 7236 |
| house | 23 | **20** | 71 | 220 | 271 |
| hills | 29 | **23** | 86 | 235 | 589 |
| village | 43 | **32** | 98 | 257 | 1371 |
| city | 84 | **49** | 138 | 372 | 3893 |

Blockscope took less memory than Clot there on the five large ones, 33 to 40 %, and more on the four small ones.

## Where others are better

- **Blockscope needs less memory.** For one picture it takes the least on every build, 41 to 70 % less than Clot. Kept
  open it needs less than Clot in nine of ten cases; the harbour at 1600 x 900 is the exception.
- **Blockscope comes close** when only the angle changes: skyfalls at 768 x 512 takes it 18.9 ms, and Clot 17.7. Told to use
  the graphics card, its first pictures get 2 to 14 % faster, which isn't enough to pass Clot.

## Where the comparison isn't fair

- To Blockscope and deepslate-mcp: they can't edit and get a new file each time, which they have to read. The time of
  making that file isn't counted, which is in their favour.
- To Clot: it fills more of the frame, so it draws more pixels, and its open process sends pictures as text through a
  pipe while the others write files.
- To the others: the builds come from Clot's own project and were sculpted by looking at its pictures. All five are large;
  small builds aren't covered.
- To the others: each edit is a single block, which suits Clot, as it draws only the changed part again.
- To Blockscope and deepslate-mcp: they got files with all properties of the blocks written out. The Clot that was measured
  left out the defaults, which made them draw some blocks wrong; since 0.2.1 it writes them.
