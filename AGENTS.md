# Working on Clot

Clot builds and draws Minecraft schematics (`.litematic`), in [Blood](https://github.com/anomalyco/blood). It is a live
design tool: the player says "I need a building for X", an agent builds it, and both see each change at
once, until it fits. Speed is the point of the project.

- `README.md`: what it does, how to build it, what was verified and what wasn't, and what each file is for.
- `docs/ROADMAP.md`: the goal, what was measured, and what comes next.
- `docs/LITEMATIC.md`: the file format.

It began as `tools/render` in [Psychomode](https://github.com/andresmarpz/psychomode), which still has its own copy.

## Commands

PowerShell 5.1, in this folder. The `blood` on the PATH may be an older one, so begin with:

```powershell
$env:BLOOD_CC="$env:LOCALAPPDATA\Programs\LLVM-21.1.8\bin\clang.exe"
$env:Path="$env:LOCALAPPDATA\Programs\Blood-0.0.22\bin;$env:LOCALAPPDATA\Programs\LLVM-21.1.8\bin;$env:Path"
$env:LINK='libcmt.lib libvcruntime.lib /NODEFAULTLIB:libucrt.lib'
```

| | |
|---|---|
| `blood test` | All tests |
| `blood build clot.main -o clot.exe` | The program |
| `.\clot.exe bench OUT.png 2` | Time of the drawing alone, on an invented landscape |
| `.\clot.exe mcp` | The server for agents; a JSON message in each line |
| `.\clot.exe sample OUT.litematic` | A schematic with every shape, to look at after a change to models or cameras |
| `blood pkg update` | The lock file, after a change of `toolchain` in `package.blood` |

`blood guide concurrency` and `blood guide perf` explain the language. It changes with every release: read the guide or
the source rather than guess.

## Rules

- **Measure before and after**, on a real build and with `clot bench`, several runs each, and one change at a time.
  Never tune to one schematic.
- **Faster must not look different.** A change for speed gives the same picture, byte for byte, or says why not. Compare
  the PNGs by their hash.
- **Both renderers draw the same.** What changes in `raster.blood` changes in the shaders of `gpu.blood` too. A test
  compares them where there is a card.
- **Each word costs an agent tokens**: descriptions of tools and answers are as short as they can be and still suffice.
- "Works" needs a test or a picture that someone looked at. Say "not verified" for the rest.
- Never commit or ship anything of Mojang's (jars, models, textures), nor pictures or schematics of players.
- Somebody may be playing on this computer: `%APPDATA%\.minecraft` is only for reading, and never stop processes by
  name.
- A bug or a real shortcoming of Blood: open an issue there, with a minimal reproduction, after a search for duplicates.
- Commits: `type(scope): subject`, imperative, lower case, at most 72 characters. `git add` files by name.
- Code as it is here: four spaces, `///` comments that say why in short plain sentences, tests in `*_tests.blood` beside
  the file. Docs and comments wrap at 120.
- `THIRD-PARTY.md` lists what is in the program: update it with the packages and with the version of Blood.
