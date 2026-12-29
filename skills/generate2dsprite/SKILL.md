---
name: generate2dsprite
description: Make static 2D pixel art from a text request and a host image tool - one approved master still per design, then real 1x pixel sprites, palette variants, cast members, poses and views, with keying, pixel-grid reading, palette locks, pixel reduction, cell edits and QA. Use for static pixel sprites, masters, icons, props and pixel looks. Not for video, animation, sprite sheets, maps, tiles, backgrounds, API routing or code-drawn art.
---

# Generate 2D Sprite (static pixel art)

Make a static pixel image, at its real display size, camera and style. Game logic stays
independent of the art. There is no API key layer, no video and no animation here: the
agent paints with its own image tool, then deterministic scripts make a clean 1x sprite.

## Use when

- A character, creature, prop, item or icon is wanted as a static master still.
- A finished design, style picture or user-supplied sprite should become a real 1x pixel
  sprite; further cast members, poses and views are made from that master.
- Existing static pixel art needs palette work, logical-grid reduction or cell-level repair.

## Do not use when

- Video, animation frames, sprite sheets, maps, tiles, backgrounds or playable games.
- Calling an image or video API by itself.
- Code-drawn art the user asked for: [codeart2d](../codeart2d/SKILL.md).

## Art source: your own image tool

The agent paints the pictures with its own image tool (for example Codex `image_gen` or
Grok's native image tool). This skill never talks to an image API or a media CLI. Every
image is made from a prompt file plus listed reference images; attach the references
through the tool's real image input, in order.

Record the route as `host_image` (or `existing` for the user's own art) and name it in
your reply. Never claim a generation that did not happen: if you have no image tool, say
so and stop at the prompt or offer codeart2d for code-drawn static art.

## Commands

Run each tool as one line from the project root:
`python "<skill-dir>/scripts/<tool>.py" ...`. `<skill-dir>` is this skill's folder
(`${CLAUDE_SKILL_DIR}` in Claude Code). Keep inputs and outputs inside the project.
Every tool writes a new `--output-dir` (or new `--output` file): it refuses an existing
one, stages beside it and publishes only after its checks (`--strict-qc` publishes nothing
on failure). Success prints one JSON line; errors print `error: ...` and exit 1; usage
errors exit 2; a published result with QA status `fail` exits 4. Needs Python 3.10+,
numpy and Pillow (scipy recommended). `--help` lists every flag.

## Pipeline

| Need | Route |
|---|---|
| Plan a static design prompt | `master_still.py prompt --name <id> --subject "..." --identity "..." --finish hibit --output-dir <new>` writes `prompt.txt`, `spec.json`, `run.json`; attach the listed references to your image tool |
| Paint candidates | Use your own image tool with `<run>/prompt.txt` and the references named in `<run>/run.json`; look at the results and choose one |
| Fix a near-miss by edit | `master_still.py edit --master <approved dir> --change "<one change>" [--extra-reference <png> --extra-role "..."] --output-dir <new>` writes the edit prompt; paint it with the FIRST image as the approved still |
| Approve one master still | `master_still.py approve --run <prompt or edit dir> --still <chosen.png> --route host_image --output-dir <new>` (or `--spec <spec.json> --still <png>`) keys, crops, scales to the class framing and writes `master.png`, `master_rgba.png`, `master.json` |
| Make a real 1x pixel sprite by size (default) | `pixel_look.py ask-redraw --design <approved master dir> --height <rows> [--ruler hibit|pixel] --output-dir <ask>`, paint from `prompt.txt` with `reference.png` and `design.png`, then `pixel_look.py redraw --image <take>.png --request <ask> --name <name> --output-dir <new>` |
| Make a 1x pixel sprite by reference | `pixel_look.py ask-master --how <liked sprite> --subject "..." --output-dir <ask>`, paint from `prompt.txt` with that reference, then `pixel_look.py master --image <take>.png --name <name> --output-dir <new>` |
| Another character in the cast | `pixel_look.py ask-cast --master <hero.png> --who <design.png> --subject "..." --output-dir <ask>`, paint with `reference.png` and the design, then `pixel_look.py cast --image <take>.png --request <ask> --name <name> --output-dir <new>` |
| A pose, weapon or expression | `pixel_look.py ask-pose --master <sprite.png> --change "<one change>" --output-dir <ask>`, paint with `reference.png`, then `pixel_look.py pose --image <take>.png --request <ask> --output-dir <new>` |
| Another view (side, back, front) | `pixel_look.py ask-view --master <sprite.png> --view side-right --output-dir <ask>`, paint with `reference.png`, then `pixel_look.py view --image <take>.png --request <ask> --output-dir <new>` |
| Check a cast on one ground line | `pixel_look.py lineup --master <hero.png> --item <other.png> ... --output-dir <new>` |
| Finish a painted still/frame as pixel or hibit art | `finish_frames.py pixel --frames <dir> --output-dir <new> --target-height <rows> --palette <palette.json>` or `finish_frames.py hibit --frames <dir> --output-dir <new> --target-height <rows>` |
| Shared palette, locks, variants, flicker-free sequence | `palette_tool.py build`, `apply`, `lock`, `luts`, `variants`, `quantize-seq` |
| Reduce an image on a clean integer grid to logical pixels | `pixel_reduce.py --input <png> --upscale N --output-dir <new>` (or `--palette`, `--force --period N`) |
| Repair cells of a pixel drawing by hand | `pixel_edit.py show` to print letters; `pixel_edit.py apply --edits <json>` to change only the named cells |

## Master still

One approved master still per design; every pixel sprite comes from it. Wording:
[prompt-rules.md](references/prompt-rules.md); commands, framing and `master.json`:
[master-still.md](references/master-still.md).

The base still is a square 1024x1024 image on a flat key colour (magenta by default;
green or blue for purple/pink designs). `prompt` writes the art direction; `approve` keys
the chosen still with `forge_matte`, crops it with a 6 px margin and LANCZOS-scales it to
the class framing (`hero`, `mob`, `boss`, `prop`).

## Pixel looks

The look is never described in words: it comes from a picture (the approved design as a
ruler, or a style picture). An image model paints squares that are not all one size, so
the picture is read on its own measured grid rather than shrunk. `pixel_look.py` measures
the grid, reads one colour per cell, closes the outline by rule, brings the colours down
in OKLab and writes the 1x sprite with review images. Details:
[pixel-looks.md](references/pixel-looks.md).

- **By size (default):** `ask-redraw` brings the approved design down to the planned
  height as a ruler (`hibit` or `pixel` finish) and asks the image model to redraw the
  character beside it on the same grid; `redraw` reads the second figure.
- **By reference:** `ask-master` asks for the liked figure again, once and large;
  `master` reads its own grid and writes the sprite.
- **Cast, pose, view:** all are painted beside the master in one reference picture so the
  master is the ruler; the reading tools take only the new or changed cells.
- Look at `*-review.png` and `*-grounds.png` every time; a take that misses is painted
  again. Never accept a sprite without looking.

## QA and acceptance

Look at every review image at game size and 1x before reporting. Quote the QA status and
failed checks from the JSON summary; report every WARN or FAIL check verbatim. Deliver the
specs, PNGs, `master.json`/`sprite.json` and `codeart-meta.json` where present.

## Host notes

- **Codex:** your `image_gen` tool is the image source; look at results with `view_image`.
- **Claude Code:** no built-in image generator: if the user has no image tool, stop at
  the prompt and say so; look at every PNG with Read. `<skill-dir>` is
  `${CLAUDE_SKILL_DIR}`.
- **Grok:** its native image tools are the image source; use their real schema.
