# Roadmap

## The goal

The player describes a building, an agent makes it, and the player watches it grow and says what to change. So an edit
has to show at once, and an agent has to be able to look at its own work as often as it likes. The result is a
`.litematic` for the game.

## Where it stands

`clot draw` is a command that starts from nothing for each picture: it reads the jar, bakes the models, works out the
light of the whole build and draws all of it, on one core. There is no way to edit a build yet, and no window.

Measured on 24 December 2026 with Blood 0.0.22 on a Core i5-9600K (6 cores), a build of 89 x 47 x 49 (204,967 cells, 257
states), five runs each. Other programs were running, so these are rough:

| Picture | Time |
|---|---|
| 1600 x 900 by day | 619 to 767 ms |
| 1600 x 900 `--flat` | 316 to 389 ms |
| 16 x 16 by day | 316 to 352 ms |
| 16 x 16 `--flat` | 124 to 132 ms |

What follows from it:

- About 125 ms go before anything is drawn: files, models, faces. Reading and opening the jar was about 45 ms of it, in
  one run.
- Light and the picture from the sun add about 200 ms, whatever the size of the picture.
- The rest grows with the size. `clot bench` at twice 1600 x 900: 96 ms to draw 25,000 quads, 26 ms to shrink, 51 ms for
  the PNG.

## Next, proposed

Nobody has decided on the details yet.

1. **Time for each step** in the output of `draw`, so that the rest is not guesswork.
2. **A process that stays**: jar, textures and baked shapes are kept, and so is the build. A new camera then costs only the
   drawing.
3. **All cores**: `std.tasks` has `par_map` and `par_for_chunks_mut`. The picture in bands or tiles first, as each has its
   own part of the depth buffer; then the picture from the sun, shrinking, and faces by chunk.
4. **Edits**: set, fill, replace, copy, undo, on a build in memory. Only the chunks around an edit get new faces and
   light. Light reaches 15 blocks, which sets how far "around" is; the sky's can fall further.
5. **The way in for agents**: many edits in one call, and a picture back. Blood has a package `mcp`. An agent should also
   be able to ask what stands where without a picture.
6. **A live window** to fly around in while the agent builds. Blood's `ui` draws with Direct3D 12 on Windows, which its
   README calls experimental. Not tried: whether it can show a picture that changes with each frame fast enough. The
   processor may do for drafts; a GPU is the other way, and a decision to take after 3 is measured.
