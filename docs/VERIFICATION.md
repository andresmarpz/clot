# What was tried, and what wasn't

"Works" needs a test or a picture that someone looked at. The rest is listed as not verified.

- **Tests**: 134 in Blood, on a jar and schematics that they make themselves. One makes 16 random edits and compares
  each picture with that of a build drawn from nothing, on the processor and on the card. Planted faults make them fail:
  a mirrored picture, rulers one block off, swapped halves of chests, signs turned the wrong way, a wrong or ignored
  origin.
- **An open build and its file**, which has no empty room around it: block variants and the sun's steps are counted
  where the player counts. After the 89 edits of the dragon of `bench/showcase`, 9834 of 230,400 pixels differed by day
  and now 97; on the graphics card 33,313 and now 531. In 77 states of the film's five scenes it is at most 0.9 % of the
  pixels, nearly all by a few levels and single ones by up to 89 of 255. What is left comes only from the corner that the
  faces are counted from, as sums in `f32` round otherwise: the file of the dragon, opened and given the same empty room,
  gives the pictures of the edited build byte for byte, from four sides by day and night. That was left so: cutting the
  box of an open build would draw it all anew. The page's sun was changed alike and looked at in a browser, not compared.
- **Edits, undo and redo**: random ones, among them wrong steps, are held against a build that is replayed from
  nothing: cells, data of blocks, entities, palette, counts, corners, the bytes of the file, the scene and the
  picture. Planted faults make it fail: a count that is not taken back, states left in the palette, forgotten data of
  blocks in the scene. On three real builds 18 pictures each, the answers and the saved files (but for their times)
  were the same as before edits changed the build in place.
- **Edits of a large build**: a city of 200 x 80 x 200, after each of three edits, by day, flat, by night, with a cut, and
  with dark places marked: the same pictures as from a new process that opens the saved file. A test compares the light
  that follows a change with the light that is worked out anew, level by level.
- **Light from the changed cells alone**: a test patches a scene 200 times, with plates that shade the ground and more
  cells than are noted, and compares levels, rows and boxes with light worked out anew; nine planted faults make it
  fail. On five builds of 0.5 to 1.5 million blocks, 211 pictures on the processor and 219 on the card after random
  edits, undos and redos were the same as those of the version before.
- **A box that grows and shrinks**: after random growing edits, undos and redos, light, faces, what a page is sent and
  pictures (processor and card) are compared with those of a build drawn from nothing, and 816 pictures of a house, a
  village and a city with those of the version before. Not tried: a barrier or other unseen block that widens the box
  beside lava, and the live view in a browser.
- **The sun in another box**: a test grows, shrinks and undoes beside lava and compares the sun's camera and picture
  with those made anew; trusting the changed cells alone, or leaving out the faces that went, makes it fail. The page's
  rounding of the sun's camera was not tried in a browser.
- **Growing at the top in place**: tests move the top of a box up and down, among other changes and undo, and compare
  the cells, counts and light of the scene with those made from nothing, also for one who looks only now and then;
  another holds undo and redo of the build against what it was. Planted faults make them fail. On five large builds and
  a small one, pictures of the open build after random edits that grow and shrink it were those of the version before and
  of the saved file opened anew, on processor and card. Not tried: the live view in a browser.
- **Pictures drawn over the last one** (processor): after random edits, 700 and more pictures of a house, a village
  and a city were compared with those of an unchanged program that draws each anew, among them by day, dusk and night,
  flat, cut, with `--dark`, water and glass, free cameras inside the build and in water, several views, maps with a
  grid and labels, and sizes up to 1600 x 900: the same, byte for byte. Tests do the same on a jar of their own. Planted
  faults make them fail: shadows, faces, panes or their light not compared, no water or no sky in what is drawn again,
  clean tiles left without their faces, and a build that grew not noticed.
- **Flowing water and lava**: the rule was read from the classes of 26.4.1 (`FluidRenderer`, `FlowingFluid`). Tests hold the
  direction and the places in the textures against numbers worked out by hand, and draw edits beside a fluid again;
  six planted faults make them fail. Looked at: spreads, channels, falls, glass and leaves, lava, on the processor, the
  card and the live page. Pictures of five large builds without their fluids are byte for byte as before. Not compared
  with screenshots of the game.
- **Two renderers**: eleven pictures of real builds and samples, drawn by both at twice the size: at most 0.04 % of the
  pixels differ by more than 16 of 255, and none by the order of glass and water. A test compares them on every run
  where there is a card.
- **The live view**: `clot mcp` and `clot live` with the page in the browser of OpenCode on Windows: a village of 238,071
  blocks, a cottage that grew by six edits, another build in place of the first, day, a place to point at that the agent
  was told once, and a server that went and came back. Requests of other sites are refused. The page alone, with a mock
  server: 904,704 faces, night and dusk, a lost context, narrow windows and touch, in Chrome. Its sky beside that of
  `clot draw` from the same eye, by day, at dusk and at night: no pixel differs by more than 1 of 255.
- **Files read and written again**: eight real builds, with up to 17 regions: the same picture, and the same data of all
  blocks with data. Several regions become one.
  Pending ticks and a preview picture are not kept.
- **Defaults for missing properties**: those in `game/defaults.blood` are of the game's own classes for 26.4.1. A test
  compares every block with properties, by its name alone and with all of them, on a jar of its own; with the jar of
  the game the same was compared once: 0 of 903 differ, against 109 before. Looked at: a picture with rods, petals,
  lanterns, coral and mushroom blocks. A test reads a written file again, and another holds an open build against it.
  Not tried: Blockscope or deepslate-mcp on such a file, and the game loading it.
- **The server**: a real exchange over standard input and output, and the window with a file that changed under it.
- **macOS**: on an Apple M5 a sample of all shapes and a small house came out the same as on Windows, pixel for pixel.
- **Linux**: on Ubuntu 24.04 in WSL a small house with the jar of 26.4.1 came out as on Windows, pixel for pixel, and the
  server answered.
- **By eye**, with the jar of 26.4.1: the three samples from several sides, and a real build of 295 states beside the
  pictures of an earlier renderer: every edge and all villagers in the same places.
- **Files that Psychomode saved** in its live test: drawn at the place that they name, with their villager and frame.
- **Light** against the game's own classes for all 37,840 states: 26 differ, none that matters.
- **Shapes**: of the game's 1310 blocks only `end_portal`, `end_gateway`, `moving_piston` and the upper half of a young
  `pitcher_crop` are still boxes.
- **Limits**: 256 MB unzipped, 67,108,864 blocks in a region, 134 million cells in the box around all regions to draw
  it, and 33 million to edit it.
- **Smaller levels of textures**: seven views of each of five builds of 0.5 to 1.5 million blocks at 1280 x 720 (and
  one at 640 x 360), beside pictures with 64 samples a pixel without levels: the mean error fell from 1.19 to 0.90 of
  255, in every build and view. Waterfalls and lava of one of them, near and far, and crops of the others were looked
  at. A sample of all shapes at 1600 x 900, where every block is near, is byte for byte as before. Tests check the means,
  the holes of cut-outs, the choice and that the card takes the same level as the processor; planted faults in each
  make them fail. The moving picture of the page was screenshot in Chrome beside `clot draw` from the same eye: of whole builds 0.3 to 2.2 %
  of the pixels differ by more than 16 of 255 (before 0.5 to 2.8 %), of close ones 3 to 10 % (4 to 11 %). It reads
  each texture once a pixel and not four times, so close by it is a little further from the reference than it was with
  its levels mixed (mean 1.84 of 255 against 1.73, over whole and close views; mixing the two levels nearest to the
  same measure would give 1.71, which was tried and not taken).
- **The live view at rest**: in headless Chrome with a card of NVIDIA, 18 views of six builds at 1280 x 720, among them
  dusk, night, water and panes, beside pictures with 64 samples a pixel: the mean error fell from 1.66 of 255 (the
  moving picture) to 0.72, and after four samples it is 0.49 of 255 from `clot draw`. Crops were looked at. After an
  edit at rest and one while refining, two undos, another time, cut, biome and size, a lost context and another tab, the
  picture is the same as that of a page loaded anew, and the page then draws nothing and asks for no frames. A moving
  frame takes as long as before. No test in the repository runs the page.

Not verified:

- Biome colours beside screenshots of the game. The rule was read in the code of 26.4.1 (`javap`), gives the plains
  colours that Clot had, and was looked at in pictures of both renderers and of the page in Edge. `--biome` with
  `clot view` and `clot live` was only tried as far as the refusals.
- The live view in Firefox and Safari, on macOS and Linux, and on a real touch screen. The build itself differs
  from `clot draw`: see the levels of textures above. Why the rest differs was not looked into.
- Cards of AMD and Intel. A card without "rasterizer ordered views" is refused, and the server then takes the processor.
- What a joined block looks like beside one that the game itself joined: the rules were written from memory of the
  game's.
- **A computer without the Visual Studio Build Tools.** Only the list of DLLs was checked. Processors without AVX2 can't
  run it: Blood builds for x86-64-v3.
- **Linux on arm64** beyond CI: the tests, `bench` and `sample`.
- More than 65,536 block states in one build, but for invented ones in the tests.
- Files with entities that Litematica itself wrote, or with regions of a negative size.
- Pictures beside screenshots of the game, and whether monsters do appear on the places that `--dark` marks.
- Other versions of the game, resource packs, and blocks of other mods, which become magenta boxes.
- Signs as before 1.21.5 and before 1.20: only with texts made for the tests.

## Light, unpacking and placing on all cores

On Windows with six cores: one-shot pictures of five large builds with 15 sets of options, and pictures after random
edits, are the same byte for byte as before, on processor and card. Not verified: what it gains or loses on macOS and
Linux, where fresh memory costs more, and on computers with one or two cores.

## Memory of one picture

On Windows, processor and card: one-shot pictures of five large builds with 24 sets of options, and pictures after edits
in the open process, are the same byte for byte as before the memory was lowered. The lower peak was measured on Windows
only. Not verified: how much it lowers the peak on macOS or Linux.
