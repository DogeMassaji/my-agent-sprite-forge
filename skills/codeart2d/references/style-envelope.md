# Style envelope: what code art is for

codeart2d draws static game art from text that you write (PixelSpec JSON or portable SVG);
scripts render, check and package it. No image model is involved. It is a declared art
source, recorded as `art_source: "code"`, not a placeholder. This page says where it is
strong, where it is not, and how to tell the user.

## Before drawing: name the row

Size is the visible height of the character (outline included), not the canvas.

| Request | Code art | Prefer instead |
|---|---|---|
| Static pixel characters, props and icons up to 48 px visible height | best fit when code art is requested: exact grid and palette, free variants | an image model for rich costume, anatomy, dynamic perspective or a likeness |
| Static pixel characters 49 to 64 px | possible, but shading stays flat and authoring gets long | same as above |
| Static characters above 64 px | not offered as final art | the image route (generate2dsprite with the host's image tool) |
| Flat vector characters, props, UI, HUD icons, 9-slices | when requested: native SVG at any resolution | painterly icons |
| HD-2D scenes, key art, portraits, textured terrain | blockouts only | the image route |

State the row before you start. Never present code art as image-model output, and never
substitute it silently when the user asked for a painterly look or a likeness of an
existing character: explain the gap and offer the image route, the user's own art, or a
stylized code-art alternative.

## Disclosure

- Every output folder has `codeart-meta.json` with `"art_source": "code"`,
  `"placeholder": false` and `"disclosure": "code-drawn, no image model"`, plus the sha256
  of the spec that made it.
- Say the same in the reply: code-drawn, no image model used.
- The spec files and the rendered art are the user's project files. A named palette or a
  bitmap font added later needs its licence or attribution recorded beside it.
- Do not trace licensed characters into specs.

## Review loop

1. Take the brief: logical pixels, display scale, palette, canvas size.
2. Check the request against the table above.
3. Pick the representation: PixelSpec for pixel sprites and props, SVG for flat vector art
   and crisp pixel art built from shapes.
4. Write the spec, render it, and open the review sheet from `pixel_qa.py --review`
   (1x/2x/4x nearest, light/dark/checker backgrounds, onion skin, palette swatches, QA
   numbers). Fix the text and render again. After three rounds without approval, ask the
   user.
5. Get the user's approval on the main image before making more variants.

```text
python "<skill-dir>/scripts/pixel_qa.py" --input "out/hero-v1/base/frames/*.png" --palette out/hero-v1/codeart-meta.json --review out/hero-review.png --anchor 16,31 --report out/hero-qa.json
```

The numbers catch symptoms (partial alpha, colours outside the palette, outline gaps,
L-corners, a root outside the canvas). They do not judge appeal or anatomy; look at the
review sheet yourself.

## Making code art look intentional

- Palette: 4 to 6 colours per material (highlight, base, shade, dark, outline); share
  the outline colour across the sprite. Variants swap materials, never the silhouette.
- Outline: `solid` for readability on busy backgrounds; `selout` (each edge takes a
  darker shade of the fill it touches) for a softer look. Outlines are drawn last, after
  clean-up, and never thicken diagonals.
- Light from one direction (top-left by default); shade forms, not outlines.
- Silhouette first: check the 1x view on light and dark backgrounds before detail.
- Exact integer scales only: render at the target size and upscale by whole numbers with
  nearest sampling; never resample pixel art to a fractional size.

## Known limits

- Programmer-art ceiling: flat shading, plain proportions and repeating procedural
  texture. Style references and the user's approval matter more than more pixels.
