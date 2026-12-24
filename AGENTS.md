# Working on Clot

Clot builds and draws Minecraft schematics (`.litematic`), in [Blood](https://github.com/anomalyco/blood). It is a live
design tool: the player says "I need a building for X", an agent builds it, and both see each change at
once, until it fits. Speed is the point of the project.

- `README.md`: what it does and how to begin.
- `docs/ARCHITECTURE.md`: the layers under `src/`, where a change goes, and the way from a step to a picture. Read it
  first.
- `docs/VERIFICATION.md`, `docs/DRAWING.md`: what was verified and what wasn't, and what differs from the game.
- `docs/ROADMAP.md`: the goal, what was decided, and what comes next. `docs/BENCHMARKS.md`: times.
- `docs/LITEMATIC.md`: the file format.

It began as `tools/render` in [Psychomode](https://github.com/andresmarpz/psychomode), which still has its own copy.

## Commands

`tools/dev.py` finds the right Blood and Clang by itself; a `blood` on the PATH may be an older one.

| | |
|---|---|
| `python tools/dev.py check` | Layers, tests and a build. Run it before a commit |
| `python tools/dev.py test -k TEXT` | The tests with that text in their name |
| `python tools/dev.py build` | The program |
| `python tools/dev.py blood pkg update` | The lock file, after a change of `toolchain` in `package.blood` |
| `clot bench OUT.png 2` | Time of the drawing alone, on an invented landscape |
| `clot sample OUT.litematic` | A schematic with every shape, to look at after a change to models or cameras |
| `python bench/compare.py` | Whole pictures and edits, beside other programs |

`blood guide concurrency` and `blood guide perf` explain the language. It changes with every release: read the guide or
the source rather than guess.

## Rules

- **Measure before and after**, on a real build and with `clot bench`, several runs each, and one change at a time.
  Never tune to one schematic.
- **Faster must not look different.** A change for speed gives the same picture, byte for byte, or says why not. Compare
  the PNGs by their hash.
- **Both renderers draw the same.** What changes in `src/graphics/raster.blood` changes in the shaders of
  `src/render/gpu.blood` too. A test compares them where there is a card.
- **Layers.** A folder of `src/` uses only those below it; `tools/check_layers.py` checks that. New files go into one of
  them, not beside them.
- **Edited or new, the picture is the same.** What decides how a face looks has to reach `Scene.draw_over`, or old faces
  stay. A test makes random edits and compares.
- **Each word costs an agent tokens**: descriptions of tools and answers are as short as they can be and still suffice.
- "Works" needs a test or a picture that someone looked at. Say "not verified" for the rest, in
  `docs/VERIFICATION.md`.
- Never commit or ship anything of Mojang's (jars, models, textures), nor pictures or schematics of players.
- Somebody may be playing on this computer: `%APPDATA%\.minecraft` is only for reading, and never stop processes by
  name.
- A bug or a real shortcoming of Blood: open an issue there, with a minimal reproduction, after a search for duplicates.
- Commits: `type(scope): subject`, imperative, lower case, at most 72 characters. `git add` files by name.
- Code as it is here: four spaces, `///` comments that say why in short plain sentences, tests in `*_tests.blood` beside
  the file. Docs and comments wrap at 120.
- `THIRD-PARTY.md` lists what is in the program: update it with the packages and with the version of Blood.
