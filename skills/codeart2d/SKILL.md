---
name: codeart2d
description: Draw static pixel art and flat vector art from code, with no image model — pixel sprites, props and palette variants from a PixelSpec; flat vector props, UI and icons from portable SVG; palette-exact static PNG output with QA and review sheets. Use only when the user explicitly asks for code-drawn static pixel or vector art. Not for painterly, detailed or likeness art, animation, maps, FX, video or anything that needs an image model. Always disclose the result as code-drawn.
---

# Code Art 2D (static images)

Write static art as text (PixelSpec JSON or portable SVG); the scripts render, check and
publish PNG images. No image model is involved. It is a declared art source
(`art_source: "code"`), not a placeholder.

## Use when

- The user explicitly asks for code-drawn static art: a PixelSpec pixel sprite or prop
  with palette variants, or a portable SVG prop, icon or UI element.
- Nothing here animates, produces clips, maps, tiles, rigs, FX or video.

## Do not use when

- The user expects an image model's painting (characters with rich costume, anatomy,
  likenesses, painterly texture): use `generate2dsprite` with the host's image tool.
- Painterly, organic or identity-rich art, portraits, realistic fire, smoke or water.
- Never trace licensed characters into specs.

## Art source

Disclose every result: "code-drawn, no image model" (`codeart-meta.json` records
`"art_source": "code"`). Before you draw, read [style-envelope.md](references/style-envelope.md).

## Commands

Run each tool as one line from the project root:
`python "<skill-dir>/scripts/<tool>.py" ...`. `<skill-dir>` is this skill's folder
(`${CLAUDE_SKILL_DIR}` in Claude Code). Keep specs and outputs inside the project.
Every tool writes a new `--output-dir`: it refuses an existing one and publishes only a
complete result; with `--strict-qc` a failed check publishes nothing (exit 1). Success
prints one JSON line; errors print `error: ...` and exit 1; usage errors exit 2; a result
published for inspection with QA status `fail` exits 4. Example: `examples/`.

Dependencies: numpy and Pillow for everything; PixelSpec rendering and `pixel_qa.py` need
nothing else. SVG art also needs one rasterizer: resvg-py
(`python -m pip install "resvg-py>=0.5,<0.6"`, preferred), the resvg-js CLI on PATH, or
Chrome/Edge (set `CHROME_PATH`) ([rasterizers.md](references/rasterizers.md)). Never
PyMuPDF, skia-python or cairosvg: they silently ignore crispEdges, `<style>`, clipPath or
gradients.

## Hello sprite

1. Write `gem.pixelspec.json` (the "Hello sprite" block in [pixelspec.md](references/pixelspec.md)).
2. `python "<skill-dir>/scripts/render_pixelspec.py" --spec gem.pixelspec.json --output-dir out/gem-v1 --preview-scale 8 --strict-qc`
3. Open `out/gem-v1/preview-x8.png`; the images are in `out/gem-v1/<variant>/frames/`.
4. Tell the user it is code-drawn (no image model).

## Pipeline

| Need | Route |
|---|---|
| Pixel sprite, prop or icon with palette variants | PixelSpec ([pixelspec.md](references/pixelspec.md)), then `render_pixelspec.py --spec <spec> --output-dir <new> --preview-scale N --strict-qc`; review with `pixel_qa.py` |
| Flat vector character, prop, UI or icon | portable SVG with palette classes ([svg-profile.md](references/svg-profile.md)), then `svg_render.py render --svg <svg> --palette <palette.json> --output-dir <new> --zoom N` |
| Crisp pixel art drawn with SVG shapes | `svg_render.py render --crisp --zoom N --strict-qc` |
| Check an SVG before rendering | `svg_render.py lint --svg <svg> --profile portable` (add `--compile --palette <p>`) |
| QA static pixel PNGs | `pixel_qa.py --input "<glob>" --palette <palette, spec or codeart-meta.json> --review <new.png> --onion --strict --report <new.json>` |

## Rules

- SVG (portable profile, enforced by lint): root width and height equal an integer
  viewBox (1 unit = 1 logical pixel); colours via `class="c-NAME"`; no `<text>`,
  `<image>`, feTurbulence, feDisplacementMap or mix-blend-mode; pixel art adds
  `shape-rendering="crispEdges"` and no gradients, masks, filters or opacity.
- Keep rows the same length inside a pose so the art stays aligned in diffs.
- Read the review sheet at 1x and 2x before adding detail; at 16 to 32 px every pixel is
  a decision.

## Acceptance

Look at the preview and review sheets at game size and 1x before reporting
([style-envelope.md](references/style-envelope.md) has the review loop). Quote the QA
status and failed checks from the JSON summary. Report every WARN or FAIL check verbatim
(id, value, threshold, files) from each published QA envelope; never say "all checks
passed" when any published envelope has a warn. Deliver specs, rendered PNGs,
`codeart-meta.json` and the disclosure line. Data contracts:
`references/schemas/codeart.schema.json`.
