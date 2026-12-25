# Contributing

    git clone https://github.com/andresmarpz/clot
    cd clot
    blood pkg fetch
    python tools/dev.py check     # layers, tests and a build: what CI does

`tools/dev.py` finds Blood and Clang and sets what the linker needs. `python tools/dev.py build` only builds, and
`python tools/dev.py test -k "after many edits"` runs one test. By hand it goes as below.

[docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) says where what belongs, and [docs/ROADMAP.md](docs/ROADMAP.md) what is
still to be done.

## A good change

- **It is measured if it is about speed**: before and after, several runs each, on more than one build. `clot bench`
  measures the drawing alone, and `bench/compare.py` whole pictures and edits.
- **Faster doesn't look different.** A change for speed gives the same picture, pixel for pixel. What makes pictures
  better goes in a commit of its own.
- **Both renderers draw the same.** What changes in `src/graphics/raster.blood` changes in the shaders of
  `src/render/gpu.blood` too.
- **It is short for agents.** Every word in an answer or in the description of a tool is paid for by whoever asks.
- **Nothing of Mojang's is committed**: no jars, models or textures, and no pictures or schematics of players.
- Commits read `type(scope): subject`, imperative, lower case, at most 72 characters.

Comments are short plain sentences that say why. Tests are in `*_tests.blood` beside the file. Docs and comments wrap at
120.

## Building by hand

It needs Blood **0.0.23** exactly (`toolchain` in `package.blood`): the language changes with every release.

On macOS (Apple silicon) it also needs the Xcode Command Line Tools, on Linux (x86-64 with AVX2, or arm64) Clang 16 or
newer. Install Blood with its `install.sh --version 0.0.23`, then:

    blood pkg fetch
    blood build clot.main -o clot

There it draws on the processor only: `view`, `--gpu` and the window of the MCP server are for Windows so far. CI builds
and tests all three systems (`.github/workflows/ci.yml`) and keeps the programs as artifacts.

On Windows it needs Clang 16 or newer with `lld-link.exe`, the Visual Studio Build Tools with C++, and a Windows SDK.
Install Blood from its [release](https://github.com/anomalyco/blood/releases/tag/v0.0.23) with `install.ps1 -Version 0.0.23`;
`-InstallRoot` and `-NoPathUpdate` keep it apart from another version. Name Clang in `BLOOD_CC` if it isn't on the PATH.
Then, in this folder, in PowerShell:

    $env:LINK='libcmt.lib libvcruntime.lib /NODEFAULTLIB:libucrt.lib'; blood build clot.main -o clot.exe

`LINK` is read by the linker itself. It puts the part of Microsoft's C runtime into the program that Windows doesn't
bring, `VCRUNTIME140.dll`; Blood has no setting for it and refuses such flags in `package.blood`. All else that the
program loads is part of Windows 10 and 11. Without `LINK` the build works too, but its program runs only where that DLL
is installed, so look before you hand one out: `llvm-readobj --coff-imports clot.exe` must not name it. The variable
reaches every linker started from the same window, so close it afterwards.

## A release

1. Set the version in `package.blood` and `src/error.blood`, and give the changes in `CHANGELOG.md` a heading with it.
2. If the version of Blood or a package changed, look through [THIRD-PARTY.md](THIRD-PARTY.md) again.
3. When CI has passed on `main`: `git tag v0.1.0` and `git push origin v0.1.0`. CI builds everything again and drafts a
   release with the programs, their SHA-256 and the part of the changelog.
4. Try the programs of the draft, then publish it.

## After a change

`blood pkg fetch` brings Blood's packages `color`, `image`, `math` and `zip` from GitHub, at the commits in
`package.lock`. A new machine needs it once, before the first test.

After a change to models or cameras, look at the result: `clot sample OUT.litematic` writes a schematic with stairs,
fences, doors, rails and the like in a known order (`src/cli/sample.blood` lists it). In its north-west corner five red
blocks run east, two blue ones south and two green ones up, so a mirrored picture shows at once. `clot sample
OUT.litematic drawn` writes one with what the game draws in code, and `clot sample OUT.litematic entities` one with
entities: in each row of four they look north, east, south and west.

For a new version of the game, `tools/States.java` asks the game itself about every block state, and
`clot states GAME.jar LIST.tsv` says where `src/models/glow.blood` differs. The list is not to be committed.
