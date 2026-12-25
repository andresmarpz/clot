# Changelog

## Unreleased

- The programs to download for macOS and for Linux on arm64 are built with a newer compiler: on a MacBook Pro a first
  picture takes about 3 % less time, and another view about 2 %.
- An edited build and its saved file now look alike: textures that the game turns by chance, and the edges of shadows,
  no longer depend on how much empty room the open build has around its blocks. Pictures of a file that says where it
  stood, other than at 0,0,0, may differ from before in just these.
- Another view of an open build is drawn 9 to 15 % faster on a MacBook Pro, with the same picture to the byte. A first
  picture takes 2 to 4 % less time.
- An edit that makes the box of the build taller is faster on the processor: on a MacBook Pro 6 to 13 ms instead of 11 to
  22 if edits follow each other at once, and 19 to 29 instead of 26 to 41 after a pause. The first one after opening too,
  as its room is taken when the build is opened; on Windows some more memory counts as committed for that.
- Shadows stay still while a build grows. On large builds their edges may differ a little from before.
- With the server, the first edit waits less, as the looks of the states are learned after the answer before it.
- Several large edits in a row are faster while the build is still small.
- On the graphics card a process that draws pictures of several sizes keeps its memory: until now each change of size
  took some hundred megabytes for seconds, and many in a row could use up all that Windows had. Changing between two
  sizes is faster as well, but a picture larger than 1600 x 900 after one of another size takes some 10 ms longer.

## 0.5.0

- A row of edits of some thousand blocks each is faster: the scene remembers 65,536 changed cells instead of 4,096, so
  the light rarely has to compare the whole build.
- On a Mac one picture needs much less memory, on the five large builds about a third less: large buffers go back to the
  system as soon as they are done with.
- An edit that makes the box of the build taller is faster: on a card it takes about as long as any other edit, on a
  MacBook Pro 11 to 22 ms instead of 36 to 51 if edits follow each other at once, and 32 to 42 instead of 74 to 80 after
  a pause.
  The build, its grid and its light keep every block where it is in memory and only get layers on top. Undo and redo of
  such an edit too, and a process that grew a build needs about a third of the memory. An edit that grows the box to a
  side or downwards is a little faster.
- The first picture of a build is made faster, on a MacBook Pro 40 to 55 % sooner than in 0.4.0: both lights are carried
  through the grid on all cores, the blocks of a file are unpacked and placed on all cores, and a picture is written
  without waiting until the disk has it for good. Builds open sooner too. Saved builds are written as safely as before.
- The live view refines its picture once the camera rests: in a third to half a second it takes 20 samples a pixel and
  mixes them as light, so window panes are whole and leaves, brick and rough stone are calm. While something moves or
  changes it draws as before, and at rest it draws nothing.
- Water and lava that flow look as in the game: streaks run along the flow on top and down the sides, and beside glass and
  leaves water has its overlay. Waterfalls are no longer smooth tubes.
- One picture on the processor needs less memory, on our five large builds 26 to 31 % less at 768 x 512 and 37 to
  40 % less at 1600 x 900.
- Pictures of large builds are less grainy: what is far is drawn with smaller levels of its textures, as in the game, so
  leaves, grass, brick and rough stone keep their tone and flicker less between angles. Close pictures are as before.

## 0.4.0

- Large edits of tall builds are fast again: 0.3.0 looked through all changed layers at each step down a column, which made
  a build that goes up in large edits slower than in 0.2.1.
- `--biome NAME` for `draw`, `look`, `edit --png`, `live` and `view`, and `biome` in the tools `look` and `edit`: grass,
  leaves, vines, sugar cane and water in the colours of that biome, by the numbers of the game's jar. Plains as before if
  none is named.
- In the live view the sides of grass blocks have the colour of the grass, not the fixed green below it.

## 0.3.0

- An edit of one block of a large build and its picture on the processor take about half as long: the shadows, the faces
  and the camera are worked out again only where they can have changed, and the PNG only where the picture did.
- A flat picture after an edit takes a few milliseconds instead of 25 to 30, as it now takes only the cells that changed.
- Large builds need less memory: the grids of their blocks take half the room, and one picture alone lets go of what
  only a second one would need. At 768 x 512 our five large builds take 96 to 124 MB instead of 159 to 212, and an open
  one peaks some 20 to 35 % lower.
- After an edit of a few blocks of a large build, only the light that hung on them is worked out, in a fraction of a
  millisecond instead of 6 to 9, and aiming the camera takes about half as long.
- After an edit of a large, tall build the camera is aimed from what it knew, not by looking through all of the build
  again, which took most of the time of such a picture. A first picture looks through it on all cores.
- Builds with much water and glass draw faster from a new angle and after edits, and need less memory: the faces that
  one can look through are held as compactly as the others, sorted on all cores, and left out where solid ones hide them.

## 0.2.1

- An edit that makes the box of the build larger, and its undo, keep light and faces. Up, east and south cost about as much
  as an edit inside; west, north and down still make all faces anew.
- Large builds need less memory, as faces are held in a fifth of the space: a picture of the harbour, 1.5 million blocks,
  takes 208 MB instead of 322.
- Files that Clot writes name every property of every block of the game, with the game's defaults where nothing was
  said, so that other programs don't draw such blocks wrong or leave them out.
- A property that a file or a step leaves out is now drawn, lit and joined with the game's default instead of a guess,
  so pictures of some blocks without properties change to what the game shows.

## 0.2.0

- Behind the build there is a sky, brightest at the horizon, by day, at dusk and at night. Maps and `--flat` stay plain.
- A live view in the browser, on all systems: the page draws the build itself and gets only what changed. The player can
  point at blocks, and the agent is told.
- After an edit the processor draws only the part of the picture again that can have changed, up to 1920x1080, and an edit
  changes the build where it is instead of a copy.
- The graphics card cuts lit faces along the same diagonal as the processor. Before, light ran over some of them in
  another way.
- `none` is taken for the sides of walls, as in the game.

## 0.1.0

The first release.

- Reads, changes and writes `.litematic` files: a language of steps, with blocks that join by themselves, undo and redo.
- Draws them with the models and textures of your own game: light, smooth shadows of the sun, and water that slopes.
- Two renderers for the same picture: on all cores of the processor, and on the graphics card with Direct3D 11.
- A server for agents over MCP with six tools, and a window that follows the build. After an edit only what is near it is
  worked out again.
- Windows on x86-64, macOS on Apple silicon, and Linux on x86-64 and arm64. The window and the graphics card are only on
  Windows.
- `bench/compare.py` measures Clot beside other renderers of schematics.
