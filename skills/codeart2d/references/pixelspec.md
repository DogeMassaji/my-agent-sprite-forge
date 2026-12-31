# PixelSpec v1: pixel art as text

PixelSpec is a JSON file that holds small pixel art as editable text: a palette of single
characters, rows of those characters, layers, poses, frames and palette variants.
`scripts/render_pixelspec.py` turns it into checked 8-bit RGBA PNG images with numpy and
Pillow only (no SVG rasterizer, no image model). Use it when the user asks for code-drawn
static pixel art. It suits small pixel characters, props and icons up to about 48 px of
visible height; see [style-envelope.md](style-envelope.md).

The contract is `codeart2d.pixelspec.v1` in
[schemas/codeart.schema.json](schemas/codeart.schema.json) (`$defs/pixelspec_v1`). The
older id `codeart.pixelspec.v1` is still accepted; write the new one.

Working example: [slime.pixelspec.json](../examples/slime.pixelspec.json) (32x32, 4 frames,
3 palette variants).

## Hello sprite

```json
{
  "schema": "codeart2d.pixelspec.v1",
  "name": "gem",
  "canvas": [12, 12],
  "anchor_px": [6, 11],
  "palette": {"k": "#1a1c2c", "a": "#d04040", "h": "#ffb0a0"},
  "variants": {"ruby": {}, "sapphire": {"a": "#3050c0", "h": "#a0c0ff"}},
  "outline": {"mode": "solid", "color": "k"},
  "layers": [{"name": "body", "origin": [4, 6], "rows": [".aa.", "ahaa", "aaaa", ".aa."]}]
}
```

```text
python "<skill-dir>/scripts/render_pixelspec.py" --spec gem.pixelspec.json --output-dir out/gem-v1 --preview-scale 8 --strict-qc
```

This writes `out/gem-v1/ruby/frames/gem.png`, `out/gem-v1/sapphire/frames/gem.png`,
`out/gem-v1/preview-x8.png` and `out/gem-v1/codeart-meta.json`, then prints one JSON line
with the output and metadata paths. In Claude Code, `<skill-dir>` is `${CLAUDE_SKILL_DIR}`.
Run commands from the project root and keep outputs inside the project, never inside the
skill folder (the tool refuses that).

## Fields

| Field | Required | Meaning |
|---|---|---|
| `schema` | yes | `codeart2d.pixelspec.v1` |
| `canvas` | yes | `[width, height]` in pixels; every frame uses this one canvas |
| `palette` | yes | `{char: colour}`; colours are `#rrggbb` or `#rrggbbaa` (`#rgb`, `#rgba` and a missing `#` are accepted). `.` and space are transparent and cannot be keys. A colour with alpha 00 erases the layers below it |
| `layers` | yes | painted in `z` order (lower first, ties keep list order); see below |
| `name` | no | asset name; also names the image when the spec has no frames |
| `anchor_px` | no | `[x, y]` canvas root shared by every frame, usually the bottom centre of the feet: the bottom edge of the lowest visible row (outline included) |
| `variants` | no | `{name: {char: colour}}`; each variant overrides some base colours (an empty object is the base palette under a name) |
| `poses` | no | `{name: grid}`; a grid is a list of rows, `{"rows": [...]}` or `{"segments": [...]}` |
| `frames` | no | list of frames; without frames the base layers render as one image |
| `outline` | no | `{"mode": "none" \| "solid" \| "selout", "color": char, "map": {fill char: outline char}}` |

Layer: `{"name", "z", "origin": [x, y], "rows": pose name or rows, "segments": [...],
"mirror", "mirror_safe", "hidden"}`. Frame: `{"name", "dx", "dy", "flip_x", "layers":
{layer name: {"rows" | "segments", "dx", "dy", "mirror", "hidden"}}}`. Booleans must be
`true` or `false`; numbers that place pixels must be integers.

### Rows and segments

Rows are strings, top to bottom, one character per pixel; shorter rows are padded with
`.` on the right. Segments are run-length rows for wide art (recommended above 64 px):
`"13.6l13."` is 13 `.`, 6 `l` and 13 `.`. A count is 1 or more; a character without a
count is one pixel. Digits are counts in segments, so digit palette keys only work in rows.

### Layers, poses and frames

- A layer's pixels replace what is below them. `origin` places its top-left corner.
- A layer takes its pixels from `rows` (literal rows, or the name of a pose) or `segments`.
  A frame can swap them (`"layers": {"legs": {"rows": "legs_step"}}`) and move the layer
  with `dx`/`dy`. Override only what changes: a frame that lists nothing renders the
  layer defaults.
- `mirror` flips one layer; `flip_x` on a frame mirrors every layer's placement across the
  canvas, so a left-facing frame is the right-facing one with `"flip_x": true`. A layer
  with `"mirror_safe": false` (an emblem, text) moves with the flip but keeps its own
  orientation.
- `hidden` skips a layer, for example an effect that has faded out.
- Every pixel must land inside the canvas; anything outside is an error, never a crop.

### Outline

The outline is drawn after compositing, on the 4-neighbour ring around every visible
pixel (holes included), so diagonals never thicken. `solid` paints the ring with `color`;
`selout` paints each ring pixel with the darkest outline colour that `map` assigns to the
fills it touches, falling back to `color`. The outline needs a 1 px margin: visible
pixels on the canvas border are an error.

### Variants

A variant overrides base colours only, so every variant has the same silhouette and the
same frames. `--variants all` renders each named variant (or the base palette when there
are none); `--variants base` renders the base palette; `--variants a,b` picks variants.

## What render_pixelspec checks before rendering

1. The spec follows `pixelspec_v1`, read from the skill's own
   `references/schemas/codeart.schema.json` (no extra Python package needed). This
   refuses specs the renderer alone would accept: integer RGB palette entries, a pose
   that names another pose, a pose with both `rows` and `segments`, and non-boolean flags
   such as `"mirror": 1`. Each error names its JSON path, for example
   `$.layers[0].mirror: 1 is not of type 'boolean'`.
2. The references a schema cannot express: variant keys exist in the base palette; every
   character of every pose, layer and frame is in the palette (unused poses too); pose,
   layer and frame names exist; layer and frame names are unique; every layer a frame
   renders has pixels.
3. The JSON itself: UTF-8, one object, no duplicate keys, no NaN or Infinity.

## Output folder

```text
out/slime-v1/
  codeart-meta.json            art_source "code", spec sha256, palette, outputs, QA envelope
  green/frames/rest.png        one PNG per distinct frame (8-bit RGBA, RGB zeroed under alpha 0)
  green/frames/squash.png ...
  blue/...  red/...
  preview-x6.png               --preview-scale 6: rows are variants, columns are distinct frames
```

- **Repeated poses are reused by index.** Frames that render the same pixels in every
  variant share one file. `codeart-meta.json` maps every spec frame to its file
  (`"reuses": 0`).
- **Empty frames.** A frame with no visible pixel is not written.
- **QA.** Every written PNG is read back and measured: partial alpha 0, off-palette 0
  (against that variant's palette) and, with an outline, outline gaps 0 and at most 10
  L-corners per frame. The QA envelope in `codeart-meta.json` records the worst frame per
  check and per-frame numbers. With `--strict-qc` a failed check publishes nothing;
  without it the frames are published for inspection and the script exits 4 after
  its summary line (`error: published with QA status fail: <check ids> ...`).
- **Publication.** Everything is written to a stage folder beside the output, checked,
  then published in one step. An existing output folder is refused; any failure,
  including a failed build, leaves nothing behind.
- **Determinism.** The same spec gives byte-identical frames, manifests, preview and
  `codeart-meta.json` (no timestamps).

## Authoring tips

- Size by visible height, not canvas: the walker is 23 px tall on a 16x24 canvas.
- Put the root at the bottom edge of the feet outline and keep it the same in every
  frame; walk bob moves the head and body layers, not the feet.
- Reuse poses and frame overrides to make static alternate images from one spec; frames
  that repeat are stored once.
- Keep rows the same length inside a pose so the art stays aligned in diffs.
- Read the preview and frames at 1x and 2x before adding detail; at 16 to 32 px every
  pixel is a decision.
