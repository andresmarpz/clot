# The live view

The player sees the build in a browser while an agent changes it. The page draws the model itself, so one can turn it at
any time, and after an edit only the changed parts go over. No picture is sent.

`clot mcp` serves it by itself on `127.0.0.1`, and `open` answers with the address. `clot live FILE` does the same for a
file that some other program changes. Nothing is worked out while no page is open.

```
edit ─> build ─> changed parts ─> GET /scene (it waits for them) ─> WebGL
agent <─ next answer of any tool <─ POST /point <─ a click on blocks
```

The page is `web/live.html`, one file without anything from elsewhere. `tools/dev.py page` puts it into
`src/app/page.blood`, as Blood can't read files into a program; `tools/dev.py check` tells if the two differ.

## GET /scene

`/scene?run=R&since=N&change=C&time=day&cut=Y`. All but `time` may be left out.

- `run`, `since` and `change` are `run`, `number` and `change` of the last answer. If the server is another one, or they are
  missing, all of the scene comes.
- `time` is `day`, `dusk`, `night` or `flat`. `cut` hides all blocks above that y, in the coordinates that the page shows.

The answer comes as soon as there is something newer or the time or the cut is another one. After 20 s without news it is
`204`, and the page asks again. `Content-Type: application/octet-stream`; all numbers are little-endian:

| Bytes | |
|---|---|
| 4 | `CLOT` |
| 4 | u32: length of the JSON, with spaces behind it to a multiple of 4 |
| | the JSON |
| | texels of the new textures, one after the other, 4 bytes each: red, green, blue, alpha, rows from the top |
| | for each part of `parts`: its solid quads, then its panes, 64 bytes each |

The JSON:

```json
{
  "run": "a4c1", "number": 7, "change": 5,
  "name": "house", "base": [0, 0, 0], "size": [13, 9, 11], "blocks": 512, "empty": false,
  "low": [0, 0, 0], "high": [13, 9, 11],
  "edits": [{"change": 5, "text": "fill 3..4,1..3,3 oak_planks"}],
  "touched": [[3, 1, 3], [5, 4, 4]],
  "hour": {"time": "day", "lit": true, "sky": [156, 201, 240],
           "heaven": [[74, 112, 160], [128, 172, 214], [214, 232, 246], [142, 190, 238], [70, 124, 208]], "sun": [0.42, 0.75, 0.51], "beam": [0.33, 0.32, 0.29]},
  "water": {"murk": 0.1, "gloom": 0.05, "dim": 0.4},
  "cut": null, "point": null,
  "textures": {"from": 0, "sizes": [[16, 16]]},
  "all": true, "count": 100,
  "parts": [[0, 24, 0, -4, -4, -4, 10, 10, 10]]
}
```

- Places of blocks in `low`, `high`, `touched` and in the quads count from the lowest corner of the build. `base` is what to
  add for the coordinates that the player and the agent use. `low` up to and without `high` is the box around what is drawn.
- `edits` are the changes since `change`, the oldest first; `touched` is the box around the blocks that changed since the
  drawing before, or null.
- `heaven` are the colours of the sky from straight below to straight above, at the heights that `src/world/hour.blood` has;
  `sky` is the one colour behind the build without `lit`.
- `textures.from` is how many the page has already. With 0 it forgets the old ones.
- With `all` the page forgets its parts. There are `count` parts; those that aren't in `parts` stay as they are. A part is
  its number, how many solid quads and how many panes it has, its corner x, y, z, and for each axis how many bits of a
  coordinate are behind the point: `x = corner + v / 2^bits`.

A quad, 64 bytes:

| Offset | |
|---|---|
| 0 | four corners, anticlockwise from the front, each 4 x u16: x, y, z, and one more: the texture, the kind (0 solid, 1 clear, 2 water), the sun (0 to 65535 for 0 to 1), the shade without light (0 to 256) |
| 32 | u and v of the four corners, u16 each, 0 to 65535 for 0 to 1 of the texture |
| 48 | light of the four corners: red, green, blue as u8 for 0 to 1, and a byte that is 0 |

How a texel becomes a colour: `min(texel.rgb * (light + beam * sun * reached), 1)`, with all numbers as they are in the file,
without gamma. `reached` is how much of the sun gets there, 0 to 1. Without `lit` it is `texel.rgb * shade / 256`. Texels with
less than 26 of 255 alpha are holes. A quad is split between the two opposite corners that are brighter in green.

Clear faces mix by their alpha. Water mixes too, the more the longer the way through it: `way` in blocks from its surface
to the solid face behind it leaves `(1 - alpha) * exp(-murk * way)` of what is behind, and the water's own colour is taken times
`dim + (1 - dim) * exp(-gloom * way)`.

## POST /point

`{"low":[3,1,3],"high":[4,3,3]}`, in the player's coordinates and with both ends, or `{}` for nothing any more. The next
answer of any tool tells the agent, once. It needs `Content-Type: application/json`.

## Who may ask

The server listens on `127.0.0.1` only. It refuses requests whose `Host` is not that or `localhost`, and a `POST` whose
`Origin` is another page, so that no web page can reach it through the player's browser. The textures are those of the
player's own game and go no further than that browser.
