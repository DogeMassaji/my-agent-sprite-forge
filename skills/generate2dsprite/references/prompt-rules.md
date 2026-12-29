# Generation prompts

A prompt is a request, not a guarantee: save what you asked for and inspect the pixels that
came back. `master_still.py` writes the master prompts for you
([master-still.md](master-still.md)). The agent paints with its own image tool (Codex
`image_gen`, Grok's native image tool); there is no API route in this skill.

## Characters: one master still

Generate and approve **one master still**. Make pixel sprites, poses and views from it
with [pixel-looks.md](pixel-looks.md).

Write the master prompt in this order:

1. **One square image.** `Create exactly ONE square image (1024x1024).` The pad normalises
   size and framing afterwards, so ask for the square, never for a pixel grid.
2. **The style line is the finish.** HD is the default: `premium HD 2D game art: a clean,
   high-resolution hand-painted sprite illustration with crisp sharp edges, a clean dark
   outline, rich but controlled colours, cel shading with soft highlights and clear light
   and shadow shapes, fine readable detail, no blur, no photo-realism, no 3D render look`.
   When the genre helps, name it after the style words.
3. **The pixel finish, only when the user asks for pixel art.** Use `--finish hibit` for
   flat, lineless art that becomes a clean pixel sprite, or the 16-bit line: `premium
   16-bit pixel art (SNES era), crisp visible chunky pixels, limited palette, strong dark
   outline, 3-tone cel shading, no smooth gradients, no blur`.
4. **Text bans.** `No text, no letters, no numbers, no logo, no watermark, no signature,
   no UI, no border, no frame, no grid.` When one mark belongs to the design, allow that
   mark alone.
5. **Reference roles, by position.** The FIRST attached image is the identity ("copy ...
   exactly"). The SECOND is an approved in-game peer sprite ("match its style, outline
   weight, shading, figure size and position on the canvas; do NOT copy ..."). Attach
   through the tool's real image input, in order.
6. **Subject, with the facing stated three ways.** Give the FACING label, the parts that
   point to the edge, and forward and back, then the long, precise identity.
7. **Framing as canvas-edge percentages**, per class ([master-still.md](master-still.md#class-framing)).
8. **Opaque pixels on a flat key.** End with `Background: solid flat pure magenta #FF00FF
   everywhere outside the character, no shadow, no ground, no glow on the background.`
   Purple and pink designs take a green or blue key instead.

Paint two or three takes and choose one; do not tune one take forever.

## Fix by edit, never by re-roll

A good still with one flaw is edited, not regenerated. The approved still is the FIRST
image, and any extra reference comes after it with its role:

> Reproduce the FIRST image exactly: the same single figure at exactly the same size and
> the same position on the canvas, the same pose, three-quarter view facing RIGHT, the
> same <identity recap>. Same <style> as the FIRST image.
>
> THE ONLY CHANGE: repaint his face so it matches the SECOND image ... Everything else
> (costume, helmet, armour, silhouette) stays exactly as in the FIRST image.

Make one change per edit and approve the result:
`master_still.py edit --master art/master/hero --change "..." --output-dir art/master/hero-edit1`.

## What not to prompt

- **No logical pixel grid.** Image models ignore "every logical pixel is an 8x8 block".
  Pixel art is made after generation by `pixel_look.py`, `finish_frames.py` or
  `pixel_reduce.py`. Never reduce with nearest-neighbour.
- **No hex palette lists or colour caps** in the prompt. The palette is built from the
  approved art.
- **No transparency requests.** Ask for the flat key colour; keying is a separate,
  measured step.
- **No guides on a master.** Boxes, ground lines and stick figures belong to separate
  reference pictures only.
