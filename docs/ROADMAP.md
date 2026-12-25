# Roadmap

## The goal

The player describes a building, an agent makes it, and the player watches it grow and says what to change. So an edit
has to show at once, and an agent has to be able to look at its own work as often as it likes. The result is a
`.litematic` for the game.

## Where it stands

All parts of that exist: an editor with a small language, answers as text, two renderers for the same scene, an MCP
server that keeps everything warm between steps, a live view in the browser, and a window that follows the build.
[BENCHMARKS.md](BENCHMARKS.md) has the times.

## How it is made fast

- One process stays, with the jar, baked shapes, textures and the build. Shapes are never thrown away.
- Whatever doesn't depend on the eye is kept until the build changes: faces with their light, and what the sun sees.
  Another view costs only the drawing.
- An edit changes the build where it is, undo keeps only the cells that it changed, and only those go into the grid.
- After an edit light and faces are worked out only where the change can reach, and only those faces go to the card.
- The processor draws in bands, each by one core, and each sees all quads in their order: the picture is the same with
  any number of cores.
- The card gets the quads as they are and reckons with the same whole numbers. "Rasterizer ordered views" mix glass and
  water in their order.
- Of the jar only the directory and a few stretches are read, 4 of its 42 MB.

## Decided

- **Direct3D 11, called from Blood itself.** Blood's package `gpu` has no driver for real hardware, and `ui` no depth
  buffer of ours. No C is needed: COM methods are called by their address.
- **MCP written here.** Blood has no package for it, only `jsonrpc`; the part of the protocol that is needed is small.
- **The browser draws the live view itself**, with WebGL 2, and gets only the faces that changed. The program isn't
  compiled to WebAssembly for it: there it would have one core, and no way to the files of the game.
- **Text before pictures.** Whatever text can answer has a question in `ask`.

## Next, proposed

1. An edit that makes the build larger still works out all light and faces again. Less memory for large builds, too.
2. A renderer with Metal for macOS. There the processor draws until then.
3. Fewer samples than four a pixel, now that far textures are smaller: the edges of blocks are what still asks for them.
4. The colours of biomes.
