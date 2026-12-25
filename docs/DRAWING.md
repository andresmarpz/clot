# What it draws, and what not

**Coordinates** are those of the world if the file says where it stood, in `Psychomode.Origin` as
[LITEMATIC.md](LITEMATIC.md) has it: files saved by [Psychomode](https://github.com/andresmarpz/psychomode)
do. `--origin X,Y,Z` names the place of the lowest north-west corner instead and wins. With neither they count from that
corner. The first lines of the output say which it is. Cells of `structure_void`, of which a file says nothing, are left
out.

- Block models as the game has them, with its fixed shade by the direction of a face.
- Light by the rules of the game: 0 to 15 for each block, from the sky and from lamps, stopped by full blocks and by the
  closed sides of slabs and stairs, with soft corners. `--time` chooses the colours. The shadows of the sun are not the
  game's, which has none; `--flat` leaves all of it out.
- What a block gives off and stops is in the game's code, not in its data. `src/models/glow.blood` derives it from the
  model and has lists for the rest, for 26.4.1. Unknown blocks count as full ones without light, and the output names
  them.
- The darkest places are brighter than in the game, and the night is darker than there: one has to see the plan, and to
  see by its lamps.
- Blocks that the game draws with code have no model in its jar. `src/models/shapes.blood` has shapes for chests of all
  kinds, shulker boxes, banners with their patterns, heads, decorated pots with their sherds, conduits, bells and
  statues of copper golems, with the numbers of 26.4.1. The few others, such as end portals, become a box with a cross
  on each side, and the output names them. Blocks that the jar doesn't know become a magenta one.
- What is written on signs, on both sides, in the colour of the side; colours of single words are left out.
- Entities in the file: villagers with the clothes of their biome, trade and level, wandering traders, frames with their
  item, armor stands in their pose, boats, minecarts with their load, paintings. All others are a box of their size, and
  the output names them. `--no-entities` leaves all of them out.
- Properties that a file leaves out are taken with the game's defaults. For blocks that the table of defaults doesn't
  have, such as those of mods, they are guessed, and the output names them.
- Grass, leaves, vines, sugar cane, leaf litter and water have the colours of plains, or of the biome that `--biome`
  names (`biome` in `look` and `edit`), as a file names none; one counts for the whole build. The numbers are those of
  the jar, `data/minecraft/worldgen/biome/`: a colour that the biome names, else the pixel of a colormap at column
  (1 - temperature) x 255 and row (1 - downfall x temperature) x 255, both from 0 to 1. Dark forests darken their
  grass, swamps have a colour of their own. Items in frames keep theirs, as in the game.
- Water and lava slope where they flow, by the rule of the game. At the edge of the file they stay flat, as nobody knows
  what comes next.
- Their textures lie as in 26.4.1. The top has the still one where the fluid stands, and else half of the flowing one,
  turned the way of the flow; the sides always have the flowing one, running down, and water the overlay beside glass,
  ice, leaves and the like. What stops a flow is in the game's tag `blocks_fluid_flow`, read from the jar. Which blocks
  show the overlay is in its code, so `src/models/bake.blood` names them.
- Animated textures show their first picture.
- What is far is drawn with smaller levels of its textures: textures of 16 x 16 and 32 x 32 have four, each half as wide
  as the one above. A face takes one for all of it, from how many texels lie between two samples over the whole face,
  on both renderers and in the live view. A level begins where that is 1.41 texels, as when the game picks the nearest
  level. A texel of a level is the mean, as light, of those it stands for, holes left out; textures of holes and solid
  texels keep their share of holes in every level, so leaves neither vanish nor fill up. Signs, most entities and
  paintings have no levels, and the sun looks at the textures themselves. Measured against pictures with 64 samples a
  pixel, the mean error of seven views of five large builds fell from 1.19 to 0.90 of 255.
- The live view takes one sample a pixel (four at edges) while something moves. After 0.15 s of rest it draws the same
  picture again, moved by parts of a pixel, one a frame, and shows the mean, as light, over what was there: first the
  four places of `clot draw`, so that four frames give nearly its picture, then a grid of 4 x 4. Levels of textures are
  then those of `clot draw`. Any change starts over at once. A drag that is still held is not refined. It takes 24 bytes
  a pixel on the card, 200 MB for a canvas of 3840 x 2160.
- Glass and water are drawn last, far ones first, each mixed with what is behind it. Water takes away more of it the
  longer the way through the water is, so a map shows where a lake is deep.

## What looks different from the game

- Colours don't blend between biomes. A swamp has none of the darker patches in its grass (`#4c763c`, by a noise over
  the place). The sky and the fog in water are not the biome's. The window that `open` starts has plains; `clot view`
  takes `--biome`.
- The sky behind the build is only a colour for each height above and below the horizon, chosen by eye: no sun, clouds or
  stars. Maps and `--flat` have one plain colour.
- Dusk and night are chosen by eye. The shadows of the sun have smooth edges, a little wider in large builds, and there
  are none under water. The sun looks at the box of what is drawn, rounded outwards to steps of at most a 32nd
  of its longest side, so that shadows don't creep while a build grows.
- At the edge of the file, and with `--cut`, the sky shines into what is opened.
- Nothing moves: banners hang straight, chests are shut. Minecarts don't tilt with a rail on a slope.
- Player heads have the usual face. Books on lecterns, what stands wear, who rides in a boat and the pictures of maps
  are missing; the output names them.
- A level is picked for a whole face, not for each pixel, and two levels are never mixed. The game may mix them, and
  blurs less of what is seen at a slant.
- Which of its several looks a stone or a patch of grass has is not the same as in the game, and plants stand in the
  middle of their block.
- Letters that the game's jar doesn't have, such as Chinese ones, are question marks.
- Inside one block, clear faces that cross may be drawn in the wrong order.
