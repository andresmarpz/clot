# Clot

Builds and draws Minecraft schematics (`.litematic`), made for agents: an agent changes a build with short text steps
and sees it a few hundredths of a second later, as text or as a picture with light, shadows and water. The player can
watch in a window. It is one program of its own, without a browser or the game running, written in
[Blood](https://github.com/anomalyco/blood). Blockstates, models and textures come from the player's own Minecraft jar.

It has two renderers that draw the same picture: one on all cores of the processor, one on the graphics card (Direct3D
11, on Windows).

## For agents: the MCP server

    claude mcp add clot -- C:\path\to\clot.exe mcp

or in the settings of any other client: the command `clot`, the argument `mcp`. The jar is found by itself: the newest
release that the launcher has, or the one that the variable `CLOT_JAR` names.

| Tool | What it does |
|---|---|
| `open` | Opens a file or begins an empty build; `window: true` also shows it to the player, live |
| `edit` | Changes the build by steps, all or nothing. With `view` the answer brings a picture along |
| `look` | A picture: corners, sides, top, up to four views in one; cut open, close up, from a player's eyes, by night |
| `ask` | Exact answers as text: counts, a map of a layer or a side as letters, where a block is, dark places |
| `blocks` | Finds blocks by words, pattern or colour, with their properties |
| `save` | Writes the `.litematic` |

A step is a line, and one call takes as many as you like:

    fill 0..12,0,0..10 70%cobblestone,30%stone
    walls 0..12,1..4,0..10 white_terracotta
    fill 2..4,2..3,10;8..10,2..3,10 glass_pane
    fill 6,1,10 oak_door[south]
    roof -1..13,5,-1..11 spruce_stairs x ends=oak_planks inset=1
    replace oak_* spruce_*

Fences, panes, walls, corners of stairs, double chests, hanging lanterns and redstone join by themselves, and doors,
beds and tall plants get their other half. A wrong name is refused with the nearest right ones, and nothing is changed.
`clot help edit` has all steps.

It is made to cost few tokens: a picture is 768 x 512 if nobody asks for more, answers are a line or two, and most
questions need no picture at all.

## On the command line

    clot edit house.litematic "fill 0..9,0,0..9 stone" --png house.png    changes a file or begins one, and draws it
    clot ask house.litematic layer 1                                      a map of a layer as text
    clot look house.litematic out.png --view south-east,top --cut 4       a picture for an agent
    clot view house.litematic                                             a window that follows the file
    clot draw house.litematic out.png --view top --cut 3 --grid           a picture, with all there is to say about it
    clot draw house.litematic out.png --from 2.5,2.6,9.5 --to 8,2,3 --time night
    clot blocks "#a08050"                                                 full blocks of such a colour

`clot help` has the rest. `--gpu` draws on the graphics card. For a single picture that is seldom faster, as waking the
card takes some 0.3 s; the server and the window wake it once.

## How fast it is

On a Core i5-9600K (6 cores) and a GeForce RTX 2070 SUPER, on 24 December 2026, with other programs running:

| | Processor | Graphics card |
|---|---|---|
| Edit and picture in the server, a house of 20 x 12 x 17 | 45 ms | 11 ms |
| Edit and picture in the server, a build of 98 x 72 x 76 | 57 ms | 25 ms |
| Another view of the same build | 19 ms | 4 ms |
| `clot draw` from nothing, 1600 x 900, 48 x 24 x 40 | 115 to 140 ms | 370 to 430 ms |

The pictures of the server are 768 x 512. The processor draws at twice the size and shrinks, the card at four times, so
the card did more work for smoother edges. All times go up to the finished PNG. `clot draw` says how long each step
took.

## What it draws, and what not

**Coordinates** are those of the world if the file says where it stood, in `Psychomode.Origin` as
[docs/LITEMATIC.md](docs/LITEMATIC.md) has it: files saved by [Psychomode](https://github.com/andresmarpz/psychomode)
do. `--origin X,Y,Z` names the place of the lowest north-west corner instead and wins. With neither they count from that
corner. The first lines of the output say which it is. Cells of `structure_void`, of which a file says nothing, are left
out.

- Block models as the game has them, with its fixed shade by the direction of a face.
- Light by the rules of the game: 0 to 15 for each block, from the sky and from lamps, stopped by full blocks and by the
  closed sides of slabs and stairs, with soft corners. `--time` chooses the colours. The shadows of the sun are not the
  game's, which has none; `--flat` leaves all of it out.
- What a block gives off and stops is in the game's code, not in its data. `glow.blood` derives it from the model and
  has lists for the rest, for 26.4.1. Unknown blocks count as full ones without light, and the output names them.
- The darkest places are brighter than in the game, and the night is darker than there: one has to see the plan, and to
  see by its lamps.
- Blocks that the game draws with code have no model in its jar. `shapes.blood` has shapes for chests of all kinds,
  shulker boxes, banners with their patterns, heads, decorated pots with their sherds, conduits, bells and statues of
  copper golems, with the numbers of 26.4.1. The few others, such as end portals, become a box with a cross on each
  side, and the output names them. Blocks that the jar doesn't know become a magenta one.
- What is written on signs, on both sides, in the colour of the side; colours of single words are left out.
- Entities in the file: villagers with the clothes of their biome, trade and level, wandering traders, frames with their
  item, armor stands in their pose, boats, minecarts with their load, paintings. All others are a box of their size, and
  the output names them. `--no-entities` leaves all of them out.
- Properties that a file leaves out are taken as the game most likely has them, and the output names those too.
- Grass, leaves and water have the colours of plains, whatever the biome will be.
- Water and lava are flat in their block; the game slopes them where they flow.
- Glass and water are drawn last, far ones first, each mixed with what is behind it. Water takes away more of it the
  longer the way through the water is, so a map shows where a lake is deep.

## Build

It needs Blood **0.0.22** exactly (`toolchain` in `package.blood`): the language changes with every release.

On macOS (Apple silicon) it also needs the Xcode Command Line Tools, on Linux (x86-64 with AVX2, or arm64) Clang 16 or
newer. Install Blood with its `install.sh --version 0.0.22`, then:

    blood pkg fetch
    blood build clot.main -o clot

There it draws on the processor only: `view`, `--gpu` and the window of the MCP server are for Windows so far. CI builds
and tests all three systems (`.github/workflows/ci.yml`) and keeps the programs for macOS and Linux as artifacts.

On Windows it needs Clang 16 or newer with `lld-link.exe`, the Visual Studio Build Tools with C++, and a Windows SDK.
Install Blood from its [release](https://github.com/anomalyco/blood/releases/tag/v0.0.22) with `install.ps1 -Version 0.0.22`;
`-InstallRoot` and `-NoPathUpdate` keep it apart from another version. Name Clang in `BLOOD_CC` if it isn't on the PATH.
Then, in this folder, in PowerShell:

    $env:LINK='libcmt.lib libvcruntime.lib /NODEFAULTLIB:libucrt.lib'; blood build clot.main -o clot.exe

`LINK` is read by the linker itself. It puts the part of Microsoft's C runtime into the program that Windows doesn't
bring, `VCRUNTIME140.dll`; Blood has no setting for it and refuses such flags in `package.blood`. All else that the
program loads is part of Windows 10 and 11. Without `LINK` the build works too, but its program runs only where that DLL
is installed, so look before you hand one out: `llvm-readobj --coff-imports clot.exe` must not name it. The variable
reaches every linker started from the same window, so close it afterwards.

`blood test` runs the tests. Hand out `THIRD-PARTY.md` together with the program: it has the licences of all that is in
it.

`blood pkg fetch` brings Blood's packages `color`, `image`, `math` and `zip` from GitHub, at the commits in
`package.lock`. A new machine needs it once, before the first test.

After a change to models or cameras, look at the result: `clot sample OUT.litematic` writes a schematic with stairs,
fences, doors, rails and the like in a known order (`sample.blood` lists it). In its north-west corner five red blocks
run east, two blue ones south and two green ones up, so a mirrored picture shows at once. `clot sample OUT.litematic
drawn` writes one with what the game draws in code, and `clot sample OUT.litematic entities` one with entities: in
each row of four they look north, east, south and west.

For a new version of the game, `States.java` asks the game itself about every block state, and
`clot states GAME.jar LIST.tsv` says where `glow.blood` differs. The list is not to be committed.

## What was tried, and what wasn't

- **Tests**: 123 in Blood, on a jar and schematics that they make themselves. Planted faults make them fail: a mirrored
  picture, rulers one block off, swapped halves of chests, signs turned the wrong way, a wrong or ignored origin.
- **Two renderers**: eleven pictures of real builds and samples, drawn by both at twice the size: at most 0.04 % of the
  pixels differ by more than 16 of 255, and none by the order of glass and water. A test compares them on every run
  where there is a card.
- **Files read and written again**: eight real builds, with up to 17 regions: the same picture, and the same data of all
  blocks with data. Several regions become one.
  Pending ticks and a preview picture are not kept.
- **The server**: a real exchange over standard input and output, and the window with a file that changed under it.
- **macOS**: on an Apple M5 a sample of all shapes and a small house came out the same as on Windows, pixel for pixel.
- **By eye**, with the jar of 26.4.1: the three samples from several sides, and a real build of 295 states beside the
  pictures of an earlier renderer: every edge and all villagers in the same places.
- **Files that Psychomode saved** in its live test: drawn at the place that they name, with their villager and frame.
- **Light** against the game's own classes for all 37,840 states: 26 differ, none that matters.
- **Shapes**: of the game's 1310 blocks only `end_portal`, `end_gateway`, `moving_piston` and the upper half of a young
  `pitcher_crop` are still boxes.
- **Limits**: 256 MB unzipped, 67,108,864 blocks in a region, 134 million cells in the box around all regions to draw
  it, and 33 million to edit it.

Not verified:

- Cards of AMD and Intel. A card without "rasterizer ordered views" is refused, and the server then takes the processor.
- What a joined block looks like beside one that the game itself joined: the rules were written from memory of the
  game's.
- **A computer without the Visual Studio Build Tools.** Only the list of DLLs was checked. Processors without AVX2 can't
  run it: Blood builds for x86-64-v3.
- **Linux** beyond CI: the tests, `bench` and `sample`. No picture with a game's jar was looked at there.
- Files with entities that Litematica itself wrote, or with regions of a negative size.
- Pictures beside screenshots of the game, and whether monsters do appear on the places that `--dark` marks.
- Other versions of the game, resource packs, and blocks of other mods, which become magenta boxes.
- Signs as before 1.21.5 and before 1.20: only with texts made for the tests.

## What looks different from the game

- Dusk and night are chosen by eye. The shadows of the sun have small steps from close by, and there are none under
  water.
- At the edge of the file, and with `--cut`, the sky shines into what is opened.
- Nothing moves: banners hang straight, chests are shut. Minecarts don't tilt with a rail on a slope.
- Player heads have the usual face. Books on lecterns, what stands wear, who rides in a boat and the pictures of maps
  are missing; the output names them.
- Which of its several looks a stone or a patch of grass has is not the same as in the game, and plants stand in the
  middle of their block.
- Letters that the game's jar doesn't have, such as Chinese ones, are question marks.
- Inside one block, clear faces that cross may be drawn in the wrong order.

## Files

| | |
|---|---|
| `nbt.blood`, `litematic.blood` | NBT, and the regions, palettes and packed block states of a .litematic |
| `state.blood` | Block states, and which models a blockstate file chooses for them |
| `assets.blood` | Models and textures from a Minecraft jar. Never commit or ship one of them: they are Mojang's |
| `bake.blood` | A block state as faces: elements, turns, `uvlock`, tints, and the sides that it covers |
| `rig.blood`, `shapes.blood` | The boxes that the game's code is built of, and with them the blocks without a model |
| `beings.blood` | Entities, and the sizes of those without a shape |
| `signs.blood` | What is written on signs |
| `glow.blood`, `light.blood` | What a block does to light and whether monsters can stand on it; the levels in each cell, soft corners, dark places |
| `hour.blood` | The colours of light at a time of day, and the sun |
| `jar.blood` | The few parts of the jar that matter, read without the rest |
| `scene.blood` | All regions at their places, without the faces that nobody can see; water; the cut |
| `camera.blood`, `draw.blood` | Views, and the `draw` command with its options and what it says |
| `raster.blood` | Clipping, depth buffer, perspective-correct textures, glass and water, shrinking for smooth edges |
| `gpu.blood`, `win.blood` | The same on the graphics card, and the calls into Windows for it |
| `window.blood` | `clot view` |
| `png.blood` | Writes PNG on all cores |
| `font.blood` | The game's own letters from the jar, each with its width, and rectangles painted over a picture |
| `grid.blood`, `label.blood` | Lines and rulers on a map; names at blocks, and whether a block can be seen |
| `build.blood`, `write.blood` | A build that can be changed, and the way back into a file |
| `edit.blood`, `turn.blood`, `join.blood` | The steps of `edit`; block states turned and mirrored; blocks that join |
| `catalog.blood` | Which blocks there are, their properties and colours |
| `ask.blood` | Answers as text |
| `studio.blood`, `mcp.blood` | A build that stays open, with all that is kept between steps; the server |
| `steps.blood` | How long each step of a picture took |
| `sample.blood`, `bench.blood` | The schematic to look at, and the invented landscape that the drawing is measured with |
| `*_tests.blood` | Tests, on schematics and a jar that they make themselves |
| `THIRD-PARTY.md` | Licences of all that is in the program |
