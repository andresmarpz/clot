# Architecture

One program: a command line, a server for agents, a live view in the browser and a window, all over the same open build.

    .litematic ──> schematic ──> world ──> render ──> PNG or window
                      ^            ^          ^
     steps ──> editor ┘   models ──┘          └── processor, or graphics card
                            ^
                 the player's own jar (game)

## Layers

The source is in `src/`, a folder for each layer. A file uses its own folder and those above it in this table, never
those below. `tools/check_layers.py` checks that, in CI too; with `--graph` it prints who uses whom.

| Folder | What it knows | Files |
|---|---|---|
| `graphics` | Pixels and quads. Nothing of Minecraft | `picture`, `quad`; `vec`, the sums of hot loops; `mips`, smaller levels of textures; `mesh`, many quads in little room; `raster`, the renderer on the processor, with `dirty`, what of a picture to draw again; `camera`; `png` |
| `platform` | The system | `win`, calls into Windows and COM; `launch`, the window as a process of its own; `room`, gives memory back on macOS |
| `game` | The player's game and its data | `install`, where it is; `jar`; `nbt`; `state`, block states; `defaults`, their properties; `assets`, models and textures; `font` |
| `models` | How a block or an entity looks, and what it does to light | `bake`, states as faces; `biome`, its colours; `rig`, `shapes`, blocks that the game draws in code; `signs`; `beings`, entities; `glow`; `catalog`, which blocks there are |
| `schematic` | A build and its file | `litematic` reads; `write`; `build`, blocks that can change; `area`, boxes as text |
| `editor` | Changing and asking | `edit`, the steps; `join`, fences, stairs, doors; `turn`; `ask`, answers as text |
| `world` | A build in its light | `scene`, all faces that can be seen; `light`; `hour`, colours of the time of day |
| `render` | From a scene to a picture | `options`; `draw`, with `repaint`, the last pictures of the processor; `gpu`, the renderer on the card; `grid`, `label`; `steps`, how long each took |
| `app` | What stays open | `studio`, the build with all that is kept; `mcp`, the server; `live`, the page for the player, with `wire`, its format, and `page`, made from `web/live.html`; `window` |
| `cli` | The commands | `run`, `commands`, `inspect`, `usage`; `sample` and `bench`, builds to look at and to measure with |

Beside them are `main.blood`, the entry, and `error.blood`, what went wrong in words, which everyone may use.

A folder is no namespace, as Blood's own style has it: `src/world/light.blood` is `clot.light`. So a file can move
without a change in those that use it.

## Where does a change go?

| You want to | Look at |
|---|---|
| Add a step for `edit` | `editor/edit.blood`: `HELP` and `Work.step` |
| Add a question for `ask` | `editor/ask.blood` |
| Add a tool of the server | `app/mcp.blood` |
| Change the page of the live view | `web/live.html`, then `python tools/dev.py page`; what it is sent: [LIVE.md](LIVE.md) |
| Add an option of pictures | `render/options.blood`, then `render/draw.blood` |
| Draw a block that is a box with a cross | `models/shapes.blood` |
| Draw an entity | `models/beings.blood` |
| Correct how a block shines | `models/glow.blood` |
| Follow a new version of the game | `tools/States.java`, `clot states`; `tools/Defaults.java` for `game/defaults.blood` |

## From a step to its picture

1. `clot.edit` reads all steps, changes the build where it is and lets blocks join. `clot.build` notes what changed, so
   that a wrong step is taken back, and `undo` keeps only those cells.
2. `clot.scene` puts the build into a grid of shapes. After an edit in the same box only the cells that changed go in
   anew, also in a box that only moved its top: layers are added or cut at the end of the grid (`Scene.raise`). The
   cells of a build keep their numbers then, so it grows where it is too. Shapes, textures and the jar are kept as long
   as the program runs.
3. `Field.follow` in `clot.light` brings the light up to date and says which rows of the grid are others than before.
   `Scene.patch` notes the cells that it changes (up to 4096), and then only the light that hung on those is taken away
   and carried in anew. Where that isn't known, all cells are compared and the light is worked out again where the change
   can reach: 15 blocks each way, and all the way down for the sky.
   Light that is worked out from nothing floods the whole grid on all cores, each a slab of layers, and what crosses
   a border is sent on until nothing is. With a cut, or after a change of most of the build,
   all light is worked out anew and compared by `Field.changes`. In a box that grew or shrank, the old light is carried
   over first: what is new around it is empty air, whose light is known. Where only the top moved, nothing is copied. A flat picture has no light, and
   `Field.follow_blocks` takes only the noted cells.
4. `Scene.draw_over` makes new faces only for parts of the build, 16 rows of one layer each, that changed or have a
   change nearby. The others keep theirs, also in a larger or smaller box. Not after it grew to the west, north or down:
   faces count from the lowest corner, so all are made anew. The block variants that are picked by place, and the steps of
   the sun's box, go by the player's coordinates, which a saved file keeps, though not the box.
   The camera is aimed at the lowest and highest block of each column, which are kept and looked for again only in
   changed rows. Of the outline that this gives, only lines beside a changed column are made anew, and while none is,
   `clot.draw` keeps the camera that it fitted.
5. The picture from the sun is drawn, then that from the eye. The card gets only the parts that are new. On the
   processor, `clot.repaint` keeps the last large pictures: the faces that came or went, and the space along the sun
   whose shadows changed, mark tiles of 24 pixels, and only these are drawn and shrunk again. Another camera or size,
   time or cut, a build whose lowest corner moved, or water around the eye that changed draws all of it. Which faces
   can be in those tiles, or in the changed part of the sun's picture, is asked of many parts at a time, then by halves
   (`clot.raster.near_of`).
6. `clot.png` packs the picture on all cores, strip by strip. A process kept open packs again only the strips that
   changed.

Another view of the same build needs only the last picture and step 6.

One picture alone, as `clot draw` makes it, keeps nothing for a second one. Its light is worked out in the scene's own
grid and packed, the grid goes before the sun's picture is made, a layer of faces is one part, and unless names have to
be found in the depths, the processor draws and shrinks a band at a time (`clot.raster.once`), so that the large
picture is never there as a whole.

## Rules that hold it together

- **The picture doesn't depend on how it was made**: not on the number of cores, nor on what was edited before. Quads
  have one order, and each band of the picture sees all of them in it. A test compares pictures after random edits with
  those of a build drawn from nothing.
- **Two renderers, one picture.** Both use the same quads and the same whole numbers for edges. A test compares them
  where there is a card.
- **The system stays outside.** Files, the clock, calls into Windows and the card are services in Blood's sense: a
  function says in `needs` what it touches, and tests give it something else.
- **A wrong word changes nothing.** Steps are all or nothing, and an unknown block is refused with the nearest names.
