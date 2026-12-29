# Master still: one approved still per design

Every static pixel sprite starts from one approved **master still**. `scripts/master_still.py`
writes the prompt, builds edit prompts, pads a chosen still to the class framing and writes
`master.json`. It never calls an API: you paint with your own image tool and hand the
chosen PNG back.

The prompt recipe is in [prompt-rules.md](prompt-rules.md).

## The flow

1. Write a spec: a JSON file, flags, or both (flags win).
2. Write the prompt: `prompt` writes `prompt.txt`, `spec.json` and `run.json`. Attach the
   references listed in `run.json` in order to your image tool and paint the image.
3. Look at the takes and pick one. Check identity, facing, that nothing touches an edge
   and that no text appears.
4. Fix a near-miss with `edit` ("Reproduce the FIRST image exactly ... THE ONLY CHANGE: ...").
   Never re-roll a good still for a small fix.
5. Run `approve --run <prompt or edit dir> --still <chosen.png> --route host_image`. It
   pads the chosen still and writes `master.png`, `master_rgba.png` and `master.json`.

Run each command as one line from the project root. `<skill-dir>` is this skill's folder
(`${CLAUDE_SKILL_DIR}` in Claude Code).

```text
python "<skill-dir>/scripts/master_still.py" prompt --spec art/specs/fox.json --output-dir art/master/fox-prompt
python "<skill-dir>/scripts/master_still.py" edit --run art/master/fox-prompt --still art/inbox/fox.png --change "make the cloak dark blue" --output-dir art/master/fox-edit1
python "<skill-dir>/scripts/master_still.py" approve --run art/master/fox-edit1 --still art/inbox/fox-edit.png --route host_image --output-dir art/master/fox
python "<skill-dir>/scripts/master_still.py" approve --spec art/specs/fox.json --still art/inbox/fox.png --route host_image --output-dir art/master/fox
python "<skill-dir>/scripts/master_still.py" edit --master art/master/fox --change "repaint the face to match the SECOND image" --extra-reference art/refs/fox-face.png --extra-role "her portrait: it shows her real face" --output-dir art/master/fox-edit2
```

Every command writes a new `--output-dir`: it refuses an existing one, stages its work
beside it and publishes only a finished folder. It prints one ASCII JSON line. Errors
print `error: ...` and exit 1; usage errors exit 2.

## The spec

`generate2dsprite.master_spec.v1`. Relative paths in a spec file are relative to that file.
Flags use the same names with dashes.

| Field | Meaning | Default |
|---|---|---|
| `name` | asset id: 1-64 letters, digits, `.`, `_`, `-` | required |
| `subject` | short noun phrase: what it is ("a young fox ranger, full body") | required |
| `identity` | long, precise visual description: face, hair, body, costume colours, held items | required |
| `pose` | stance or pose of the still | none |
| `recap` | identity recap reused in later prompts, a noun phrase that reads after "The same" | `subject (identity)` |
| `facing` | `left`, `right`, `front`, `back`, `none` | `right` (props `none`) |
| `facing_parts` | parts named in the facing sentence | `face, gaze and chest` (props `front`) |
| `view` | camera words | `side view (profile to three-quarter)` for left and right |
| `class` | framing preset: `hero`, `mob`, `boss`, `prop` | `hero` |
| `finish` | `hd`, `pixel` or `hibit`: sets the style line (`hibit`: flat lineless art for the hibit finish, [pixel-looks.md](pixel-looks.md)) | `hd` |
| `key` | flat key colour (`#RRGGBB`, `magenta`, `green`, `blue`) | `#FF00FF` |
| `genre` | the game, written into the style line | none |
| `pronoun` | `he`, `she`, `it`, `they` | `they` |
| `identity_ref` | `{path, what, copy}`: the FIRST attached image, copied exactly | none |
| `style_ref` | `{path, what, do_not_copy}`: an approved in-game peer sprite, optional | none |
| `allowed_text` | the one written mark allowed (a crest symbol); all other text stays banned | none |
| `extra_bans` | extra "no ..." items | `[]` |
| `opaque_parts` | parts named in the opaque-pixels sentence | none |
| `extra` | one more art-direction paragraph, placed before the background line | none |

### Builds in heads

Say the build in the identity, in plain words and in heads. A figure that will be only a
few dozen rows tall needs a build made for that size ([pixel-looks.md](pixel-looks.md)).

## What the prompt says

`build_prompt` writes one paragraph per part:

1. `Create exactly ONE square image (1024x1024).`
2. The style line of the finish, then the text bans: `No text, no letters, no numbers, no logo, no watermark, no signature, no UI, no border, no frame, no grid.`
3. The reference roles: the FIRST attached image is the identity ("copy ... exactly"); the SECOND is an approved in-game peer sprite ("match its style, outline weight, shading, figure size and position on the canvas; do NOT copy ...").
4. The subject with the facing stated three ways, then the identity and the pose.
5. The framing as canvas-edge percentages, "nothing touching or crossing the edges", and "solid, fully opaque pixels: no transparency, no semi-transparent glow, no soft aura".
6. `Background: solid flat pure magenta #FF00FF everywhere outside the character, no shadow, no ground, no glow on the background.`

## Class framing

| Class | The prompt asks for | Pad target |
|---|---|---|
| `hero` | top 14%, bottom 14% (72% tall), centred | 788 px tall, top margin 138 px, centred |
| `mob` | top 35%, bottom 15% (50% tall), body behind centre | 471 px tall, top margin 406 px, centre 100 px away from the facing side |
| `boss` | top 14%, bottom 8% (78% tall), centred | 728 px tall, top margin 221 px, centred |
| `prop` | top 20%, bottom 20% (60% tall), centred | 614 px tall, top margin 205 px, centred |

`--subject-height`, `--top-margin` and `--lead` override a preset; the record then says
`"preset": "custom"`.

## edit: write a fix prompt

`edit` writes the edit prompt for your image tool:

```text
The FIRST attached image is the approved master still on a flat magenta #FF00FF background: <subject>. The SECOND attached image is <role>.
Reproduce the FIRST image exactly: the same single figure at exactly the same size and the same position on the canvas (<measured framing>), the same pose, <view>, facing LEFT, the same <identity_recap>. Same <style> as the FIRST image: <traits>.
THE ONLY CHANGE: <change>. Everything else (<keep>) stays exactly as in the FIRST image.
```

- The FIRST image is `--master` (its `master.png`, spec and recap), a prompt run (`--run --still`)
  or `--still`. Each `--extra-reference` follows it, in order, with its `--extra-role`.
- Make one change per edit, and approve the result like any take.

## pad

`pad` keys the still with forge_matte (key estimated from the border ring, soft matte
un-mixes the edges), builds the subject box from parts with at least 24 px of alpha > 16,
crops with a 6 px margin, places it on the 1024 canvas at the class framing with
premultiplied LANCZOS (box below 0.5x), clears alpha 1-4 ringing and composites over the
pure key. It writes `padded.png`, `padded_rgba.png` and `pad.json`.

## approve and master.json

`approve` takes the chosen still (`--run --still` with `--route`, or `--spec`/`--still`),
pads it and writes:

| File | Content |
|---|---|
| `master.png` | 1024x1024 RGB at the class framing; every pixel outside the subject is the pure key |
| `master_rgba.png` | transparent cut-out of the same subject |
| `master.json` | `generate2dsprite.master.v1`: identity, spec, framing, files, source route, transforms, matte QA and warnings |

Use `master_rgba.png` as the `--design` of `pixel_look.py ask-redraw`, or the folder itself.
