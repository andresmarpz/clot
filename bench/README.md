# Clot beside its rivals

`compare.py` times Clot and three other programs that draw a `.litematic` without a window, on the same builds, at
1600x900 and 768x512, from above the south-east corner. Its builds are the large scenes of [showcase/](showcase/README.md),
so no player's schematic is needed.

## Run on a Mac

Needed: Minecraft Java with a release that was run once (its jar is found by itself), Python 3.9 or newer, a `clot`
built for macOS, and for deepslate-mcp also git, Node 22 LTS with npm, and the Xcode command line tools
(`xcode-select --install`; `gl` is compiled if it has no ready binary for your Node). The builds need numpy. Pillow is
optional: it checks the pictures faster and lays them side by side in sheets. In this folder's parent:

    python3 -m venv /tmp/clot-bench-venv && /tmp/clot-bench-venv/bin/pip install numpy pillow
    python3 bench/compare.py setup
    /tmp/clot-bench-venv/bin/python bench/compare.py run --clot /path/to/clot --clot-commit "$(git rev-parse --short HEAD)"

For numbers that count: on mains power, nothing else running, the screen awake. A full run takes some tens of minutes.

On Windows the same commands, with `python` and `clot.exe`. deepslate-mcp needs the Visual Studio Build Tools there if
`gl` has no ready binary for your Node.

`setup` downloads into a folder under the temporary one (`--tools` names another): the release programs of Blockscope
and Nucleation, checked by their SHA-256, and deepslate-mcp at a pinned commit with `npm ci --ignore-scripts`, after
which only `gl` runs its install script. Nothing is installed in the system. Without one of them `run` skips it and
says so.

Options of `run`: `--builds DIR` measures your own `.litematic` files too (their pictures stay in the output folder:
don't publish them), and `--named` calls them by their file names; `--generate guardian,dragon`, `--sizes`, `--only clot,blockscope`, `--runs`, `--warmup`,
`--seed`, `--jar`, `--out` (default `bench/out`, which git ignores). `setup` takes `--only` too.

The output folder gets `report.md`, `results.json` (all single times), `pictures/` and `sheet_*.png`. Look at the
sheets before you believe a number. The exit code is 1 if anything failed or a picture is nearly blank.

The game's jar is copied into a temporary folder and only the copy is given to the programs: some write beside the jar
that they get. The folder is removed at the end, and every process that was started is ended.

## What is measured

- **Cold**: a new process until the picture is on the disk. deepslate-mcp has no command line, so it is: start the
  server, ask once, until the answer.
- **Warm**: a picture from another angle each time, from a process that stays open: `clot mcp`, `blockscope serve`, `nucleation-mcp`,
  deepslate-mcp. It is the same build each time, so whatever a program keeps of it counts for it.
- **Edit**: one block changes, until the new picture is there. Clot and Nucleation change the block themselves and draw.
  Blockscope and deepslate-mcp can't edit: they get another file that already has the change, so the time of making it
  is not in their numbers.
- **MB**: peak memory of the cold process, and of the one kept open, as the system counts it. On a Mac, memory of the graphics card is partly in
  it; on Windows it is not.

Runs that are thrown away come first (`--warmup`), and the tools take turns in a new order in each round. A tool that
has used `--budget` seconds in one place stops after 3 runs; the table says `n=`.

## The builds

| Name | Box | Blocks | What |
|---|---|---|---|
| `guardian` | 224 x 288 x 201 | 1,062,440 | A marble angel with a sword and a halo, on a fountain |
| `dragon` | 224 x 282 x 187 | 553,985 | A dragon around a broken tower, breathing fire |
| `citadel` | 206 x 287 x 216 | 1,322,272 | A castle that climbs a mountain |
| `skyfalls` | 207 x 230 x 185 | 541,684 | Floating islands with a palace and a volcano, water and lava that flow |
| `harbour` | 204 x 280 x 212 | 1,508,503 | A harbour with ships, pagodas and a spire |

Each takes up to a minute or two to sculpt. It then stays in the folder of the rivals until its script changes. Make
them with Clot 0.2.1 or newer: older ones leave out default properties, and Blockscope and deepslate-mcp draw such blocks
wrong. They have
52 to 169 kinds of blocks, much air between them, and much surface. An edit puts gold in place of a block that the eye meets, at
another place each time; of 60 tried, 57 changed the picture.

## Not the same work

| | Light and shadows | Smoothing | Camera | Draws on |
|---|---|---|---|---|
| Clot | block and sky light, soft corners, sun shadows | 2x | perspective | processor; `mcp` takes the card on Windows |
| Clot `--flat` | none | 2x | perspective | the same |
| Blockscope | soft corners only | 2x | orthographic | processor, or the card by its own policy |
| Nucleation | one fixed light, no shadows | no setting | orthographic | card (wgpu) |
| deepslate-mcp | fixed shade by face only | none | perspective, wide | card (WebGL) |

Compare the others with `clot-flat`. Water and leaves get different colours in each. The cameras frame a little
differently; deepslate-mcp shows the build smallest, which leaves it fewer pixels to fill.

Only blocks are compared. What Clot and others draw of entities, block entities and signs differs too much.

Nucleation packs the resource pack that it gets again for each picture. The game's whole jar takes a second, so it gets
a pack with only block states, models, textures and atlases, which gives the same picture.

One change is made to a rival: deepslate-mcp as it ships draws red lines around every block of air, outlines off or
not, which hides the build and costs time. `setup` switches that off. It can't read the `.litematic` files either (it
expects a list of regions, the format has a compound), so it gets a structure `.nbt` with the same blocks.

## The programs that were looked at

Stars and the date of the last commit as of 24 December 2026.

| Program | Stars, last commit, licence | What it is | Here |
|---|---|---|---|
| [Blockscope](https://github.com/Linvin-1233/Blockscope) | 13, 2026-12-24, MIT | Rust; processor or wgpu; CLI and stdio server; `.litematic`; jar or pack; entities and signs | **yes** |
| [Nucleation](https://github.com/Schem-at/Nucleation) | 34, 2026-12-24, MIT | Rust; wgpu; CLI and MCP; many formats; jar or pack; simulates redstone | **yes** |
| [deepslate-mcp](https://github.com/Philogag/deepslate-mcp) | 1, 2026-07-09, MIT by its file | TypeScript over deepslate; headless WebGL; MCP only; `.nbt`, `.schem`, `.litematic` (see above) | **yes** |
| [Litematica-Render](https://github.com/late-maple/Litematica-Render) | 0, 2026-11-01, MIT | Python and numpy; isometric; library only | no: picture size follows the build, some 8 s for the house, writes beside the jar |
| [deepslate](https://github.com/misode/deepslate) | 270, 2026-12-14, MIT | TypeScript library, WebGL | by way of deepslate-mcp |
| [schematic-renderer](https://github.com/Schem-at/schematic-renderer) | 40, 2026-06-13, AGPL-3.0 | three.js and WASM for browsers | no: needs a browser |
| [openschematic-renderer](https://github.com/Schem-at/openschematic-renderer) | 0, 2026-12-16, other | WebGPU, headless with Dawn | no: a library; Nucleation covers the family |
| [craftmatic](https://github.com/tribixbite/craftmatic) | 6, 2026-12-23, MIT | TypeScript CLI; 2D pictures with its own textures | no: `.schem` only |
| [litematic-viewer](https://github.com/EndingCredits/litematic-viewer), [Litematica-viewer](https://github.com/albertchen857/Litematica-viewer) | 71 and 135; none and AGPL-3.0 | Viewers for people | no: no headless picture |
| [Standalone-Litematic-Renderer](https://github.com/wocenimenma0220/Standalone-Litematic-Renderer), [koishi-plugin](https://github.com/halfkite/koishi-plugin-litematic-renderer), [litematic_render](https://github.com/RSEGordon/litematic_render) | 5, 12, 1 | A desktop app, a chat bot, a mod that drives the game | no |
| [minecraft-build-renderer](https://github.com/4Aly/minecraft-build-renderer) | 0, 2026-11-30, none | Python path tracer for film-like pictures | no: other work |
| [litematicRender](https://github.com/sensen02/litematicRender) | 0, 2026-02-12, none | Python script | no: no licence, not kept |
| [prismarine-viewer](https://github.com/PrismarineJS/prismarine-viewer) | 414, 2026-10-06, MIT | Shows the world around a bot | no: takes no schematic |
| [Chunky](https://github.com/chunky-dev/chunky), [BlueMap](https://github.com/BlueMap-Minecraft/BlueMap), [Mapcrafter](https://github.com/mapcrafter/mapcrafter), [Mineways](https://github.com/erich666/Mineways) | 740, 2894, 645, 544 | Path tracer, web maps, exporter of models | no: made for worlds; no picture from a schematic in one call |

## Not verified

- Run on Windows 11 and on macOS 27 with an M5, not on Linux. [docs/BENCHMARKS.md](../docs/BENCHMARKS.md) has the results.
- On a Mac, `gl` built with Node 22 and not with Node 24, and it needs a command named `python`.
- Nucleation has no release for Intel Macs; it is skipped there.
