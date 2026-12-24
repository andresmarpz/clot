# Clot

Design Minecraft builds with an agent, and see each change at once.

You say "a small oak house with a red roof", an agent such as Claude builds it step by step, and both of you watch it
grow. Clot is the tool in between: it changes schematics (`.litematic`) with short lines of text and draws them with
light, shadows and water in a few milliseconds. The result opens in
[Litematica](https://github.com/maruohon/litematica).

- **Fast.** After an edit a house is drawn again in about 12 ms, a city of 270,000 blocks in about 70 ms.
- **Live.** The build stays open in your browser, beside the chat. You turn it while it grows, and point at blocks to tell
  the agent where you mean.
- **One program.** No Node, no running game, nothing online. It reads models and textures from your own Minecraft.
- **Made for agents.** Few tokens in, few tokens out: most questions are answered as text, without a picture.
- **Two renderers, one picture**: all cores of the processor on every system, or the graphics card on Windows.

## Start

You need Minecraft Java, started once with the release that you like. Clot finds it by itself.

1. Download the program from the [latest release](https://github.com/andresmarpz/clot/releases/latest) and unpack it:

   | System | File |
   |---|---|
   | Windows 10 and 11, x86-64 | `clot-windows-x86_64.zip` |
   | macOS, Apple silicon | `clot-macos-arm64.tar.gz` |
   | Linux, x86-64 or arm64, glibc 2.35 or newer | `clot-linux-x86_64.tar.gz`, `clot-linux-arm64.tar.gz` |

   On macOS and Linux in one line, here for a Mac:

       curl -L https://github.com/andresmarpz/clot/releases/latest/download/clot-macos-arm64.tar.gz | tar -xz clot

   On x86-64 the processor needs AVX2, as nearly all since 2015 have. The programs aren't signed by a known publisher, so
   Windows may warn, and macOS refuses a file that came through a browser until `xattr -d com.apple.quarantine clot`.
   [CONTRIBUTING.md](CONTRIBUTING.md) says how to build it yourself.
2. Tell your agent about it:

       claude mcp add clot -- /path/to/clot mcp

   Any other MCP client works too: the command is `clot`, its argument `mcp`.
3. Ask for a building. The agent gives you a link such as `http://127.0.0.1:2568/`: open it once, in any browser or in the
   browser pane of your agent, and leave it open. Every change shows there by itself.

If your game is somewhere else, name its jar in the variable `CLOT_JAR`. `CLOT_LIVE=off` leaves the live view out. It is
only there for your own computer; [docs/LIVE.md](docs/LIVE.md) says how it works.

## What an agent can do

| Tool | What it does |
|---|---|
| `open` | Opens a file or begins an empty build, and gives you the link of the live view |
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

## On the command line

    clot edit house.litematic "fill 0..9,0,0..9 stone" --png house.png    changes a file or begins one, and draws it
    clot ask house.litematic layer 1                                      a map of a layer as text
    clot look house.litematic out.png --view south-east,top --cut 4       a picture for an agent
    clot live house.litematic                                             the live view of a file that something else changes
    clot view house.litematic                                             the same as a window of its own (Windows)
    clot draw house.litematic out.png --view top --cut 3 --grid           a picture, with all there is to say about it
    clot draw house.litematic out.png --from 2.5,2.6,9.5 --to 8,2,3 --time night
    clot blocks "#a08050"                                                 full blocks of such a colour

`clot help` has the rest. `--gpu` draws on the graphics card. For a single picture that is seldom faster, as waking the
card takes some 0.3 s; the server and the window wake it once.

## How fast it is

From an edit in the server until the new picture is there, 768 x 512, with light and shadows:

| Build | GeForce RTX 2070 SUPER, Windows |
|---|---|
| House, 20 x 12 x 17 | 12 ms |
| Village, 128 x 64 x 128, 240,000 blocks | 34 to 39 ms |
| City, 200 x 80 x 200, 270,000 blocks | 67 to 70 ms |

Another view of the same build takes 4 to 20 ms. [docs/BENCHMARKS.md](docs/BENCHMARKS.md) compares Clot with three other
renderers on a MacBook Pro, and says where they are faster.

## What it can't do yet

It draws the blocks and most entities of 26.4.1. Other versions, resource packs and blocks of mods were not tried;
unknown blocks turn magenta. The window and the graphics card need Windows; the live view doesn't. Every place has the
colours of plains. [docs/DRAWING.md](docs/DRAWING.md) has the whole list, and
[docs/VERIFICATION.md](docs/VERIFICATION.md) says what was tested and what wasn't.

## More

| | |
|---|---|
| [CONTRIBUTING.md](CONTRIBUTING.md) | Building, testing, and what makes a good change |
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | How the source is laid out, and the way from a step to a picture |
| [docs/DRAWING.md](docs/DRAWING.md) | What is drawn, and how it differs from the game |
| [docs/LIVE.md](docs/LIVE.md) | The live view: what goes to the browser, and who may ask |
| [docs/BENCHMARKS.md](docs/BENCHMARKS.md) | Times, beside other programs |
| [docs/VERIFICATION.md](docs/VERIFICATION.md) | What was tested, and what wasn't |
| [docs/ROADMAP.md](docs/ROADMAP.md) | The goal, decisions, and what comes next |
| [docs/LITEMATIC.md](docs/LITEMATIC.md) | The file format |
| [CHANGELOG.md](CHANGELOG.md) | What changed |

Clot is written in [Blood](https://github.com/anomalyco/blood) and is under the MIT licence.
[THIRD-PARTY.md](THIRD-PARTY.md) lists what else is in the program; hand it out together with it. Nothing of Mojang's is
in here, and Clot has no connection to Mojang or Microsoft.
