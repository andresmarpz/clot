# Changelog

## Unreleased

### Added

- Reads, changes and writes `.litematic` files: a language of steps, with blocks that join by themselves, undo and redo.
- Two renderers that draw the same picture: on all cores of the processor, and on the graphics card with Direct3D 11.
- A server for agents over MCP with six tools, and a window that follows the build, on Windows.
- Windows, macOS on Apple silicon, and Linux.
- `bench/compare.py` measures Clot beside other renderers of schematics.

### Changed

- After an edit only the parts around it get new light and faces: the picture after an edit of a build of 200 x 80 x 200
  takes 0.05 s instead of 0.32 to 0.41 s on the graphics card.
- Water and lava slope where they flow, as in the game, instead of standing in steps.
- The shadows of the sun have smooth edges instead of small steps.
- The processor skips faces that are hidden before it works them out, and after an edit draws the shadows again only near
  it.
- The source is in layers under `src/`.
