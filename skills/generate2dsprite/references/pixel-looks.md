# Pixel looks: characters as real pixel sprites, at a planned size or after a reference

The route for a game whose characters are static pixel art (pixel or hi-bit). HD stays the
default. The look is never described in words: it comes from a picture, either the ruler a
finish makes from the approved still (by size), or a sprite the user likes (by reference).
The words of every prompt fix only the format (one figure, a grid, a flat key colour).

An image model cannot place pixels: asked for pixel art it paints squares that are not all
one size, on no exact grid. So a picture is never the source of the pixels of a small
figure. The figure is drawn **again, alone and large** (or beside a ruler), and that
picture's own grid is measured and followed (`forge_pixelgrid.snap_picture`); its outline
is closed by rule. Everything else is made from that master on the master's own lattice.

## A. By size: the master at a planned height (`ask-redraw`, `redraw`)

A finish alone loses a small figure's face and fine lines; a free picture keeps them but
sets its own size. Beside a ruler both are kept: the ruler fixes the size and the build,
the redraw gives the face and details back.

1. **The design:** a master still made with `master_still.py --finish hibit` (flat,
   lineless) and approved by the user.
2. **The height:** the game's display height times the share of the screen the character
   takes (a hero a third of a 270 px screen: 80 rows; a boss larger). Plan every character
   this way.
3. `python "<skill-dir>/scripts/pixel_look.py" ask-redraw --design <approved master folder> --height 80 [--ruler hibit|pixel] [--line #rrggbb] --output-dir <ask>`
   makes the ruler with `finish_frames.py` (no generation) and writes `master.png` (the
   ruler), `reference.png` (the ruler at the left of a 1536 x 1024 picture, the right half
   empty), `design.png`, `prompt.txt`, `request.json` and `ruler/`. Do not reword the
   prompt: a model asked "the same character once more" copies the ruler cell for cell,
   an eye the finish lost included. Keep its eye sentence too. A ruler too wide for cells
   of 7 px is made lower and `heightMade`/`lowered` say so. `--line` gives a cast one
   outline colour.
4. **Before anything is generated**, put the rulers of the cast on one ground line:
   `pixel_look.py lineup --master <ask hero>/master.png --item <ask mage>/master.png ... --output-dir <new>`.
5. Paint with your own image tool using `prompt.txt` and the references in order:
   `reference.png`, then `design.png` (1536 x 1024).
6. `pixel_look.py redraw --image <take>/generated.png --request <ask> --name hero --output-dir <sprite dir>`
   reads the second figure with the ruler's cell size on its own lattice, closes its
   outline in the ruler's line colour, brings colours down to `--colors` (48) and writes
   `hero.png`, `hero-how.png`, `hero-review.png`, `hero-grounds.png`, `hero.json`.
7. **Look at `hero-review.png` and `hero-grounds.png`.** A take that misses is painted
   again.

### Small figures need a design for their size

At about 28 rows, a three-heads-tall design left a face of five or six rows and its
redraw came back without eyes. Designs that read well at 27-28 rows said the build in
plain words in the identity ("drawn as a tiny cute chibi map character about two heads
tall: a big round head, ..."). An approved design of a larger build can be brought to that
build with `master_still.py edit --change "<the small figure's build, in heads>"`.

## 0. By reference: the style picture (the manner)

The reference is a picture of **one figure in the manner the user wants**: a sprite of the
user's own, or one made here before (`<name>-how.png`), or a figure cut from a style
picture. Use pictures the user has the right to use; a sprite cut from a published game is
that game's art, good for studying a manner in private and not for shipping.

## 1. By reference: the master (`ask-master`, `master`)

1. `python "<skill-dir>/scripts/pixel_look.py" ask-master --how <the liked figure> --subject "<who, one sentence>" --output-dir <new>`
   writes `prompt.txt` and `request.json`: the figure drawn again, once, large and centred,
   on a flat key colour the figure does not have (`--key auto` picks it).
2. Paint with your own image tool using `prompt.txt` and that reference (1024x1024).
3. `pixel_look.py master --image <take>/generated.png --name hero --output-dir <sprite dir>`
   writes `hero.png` (1x), `hero-how.png` (the sprite on one exact grid), `hero-review.png`,
   `hero-grounds.png` and `hero.json`.
4. **Look at `hero-review.png` and `hero-grounds.png`.** A take that misses is painted
   again; nothing is repaired by hand.

What `master` does: the picture's cell is found from the picture itself (FFT of its edge
profiles, comb fit); every cell gives one colour; what is left of the key colour goes; the
outline is closed by rule (`--outline drawn` keeps a lineless look's edge); colours come
down to `--colors` (48) by k-means in OKLab. A picture whose cells are under 8 px is
refused. The figure keeps its proportions: where blocks differ by more than 4 percent,
`master` doubles rows/columns that show least (`--proportions blocks` gives one pixel a
block). The sprite's size is what the picture had, not a number from a prompt.

## 2. Every further character (`ask-cast`, `cast`)

A cast stands together only when every character is painted **beside the first master in
one picture**.

1. `pixel_look.py ask-cast --master <sprite dir>/hero.png --who <a picture of the new character> --subject "<who>" [--pose "..."] [--size "..."] --output-dir <ask>`
   writes `reference.png` (master on the left of a 1536 x 1024 picture), `prompt.txt` and
   `request.json`.
2. Paint with `reference.png` and the new character's picture (1536x1024, in that order).
3. `pixel_look.py cast --image <take>/generated.png --request <ask> --name mage --output-dir <new>`
   reads the new figure with the master's cell size on its own lattice, keeps its own
   colours and closes its outline in the master's line colour. A warning says when a
   figure asked to be as tall is not.

## 3. A pose, a weapon, an expression (`ask-pose`, `pose`)

Never paint a pose as a picture of its own: a separately painted pose comes back taller,
thinner, with another head. A pose is **the master reproduced with one change**:

1. `pixel_look.py ask-pose --master <sprite dir>/hero.png --change "<what is different and where>" --output-dir <ask>`
   writes `reference.png` (the master on an exact lattice, with room for what the change
   adds), `prompt.txt` and `request.json`.
2. Paint with `reference.png` (1024x1024).
3. `pixel_look.py pose --image <take>/generated.png --request <ask> --name hero-sword --output-dir <new>`
   reads the picture on the master's lattice and takes **only the changed part**; every
   other cell stays the master's cell. `masterKeptShare` says how much of the master is in
   the pose.

## 4. Another view (`ask-view`, `view`)

A turned view is painted **beside the master in one picture**, so the master is the ruler:

1. `pixel_look.py ask-view --master <the sprite to turn> --view side-right [--detail "<what is seen>"] --output-dir <ask>`
   (views: `side-right`, `side-left`, `back`, `front`, or `--view-words`).
2. Paint with `reference.png` (1536x1024).
3. `pixel_look.py view --image <take>/generated.png --request <ask> --name hero-side --output-dir <new>`
   reads the second figure with the master's cell size on its own lattice; a warning says
   when the view is not the master's height.

## 5. Line-up and finish

- `pixel_look.py lineup --master <hero.png> --item <other.png> ... --output-dir <new>` puts
  the sprites on one ground line with lines at the master's top, neck and feet; check a
  cast's heights before shipping.
- `finish_frames.py` turns a painted still or a folder of PNG frames into HD, pixel or
  hibit art at a target height (`--target-height`, `--palette`, `--colour-lock`); for a
  static image look at `review-contact.png` and `finish.json`.
- `palette_tool.py` and `pixel_reduce.py` build shared palettes, apply locks, make LUTs
  and variants, quantize frame sequences, and reduce images on a clean integer grid.
  Details: [palette-and-pixels.md](palette-and-pixels.md).
- `pixel_edit.py` prints a drawing as letters (`show`) and applies cell-level repairs
  (`apply --edits`).
