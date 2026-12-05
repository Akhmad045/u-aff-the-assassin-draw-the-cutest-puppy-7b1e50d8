# Strategy — Draw the Cutest Puppy

## The judge's brief, in order

1. A cute puppy drawn entirely with code.
2. Cuteness at first glance — immediate charm, the "aww" factor.
3. Craft: composition, colour, detail.
4. Originality: a fresh, distinctive take, not a generic puppy picture.
5. Fit to the theme.

## Design choices

**Face-filling portrait.** The puppy's head fills most of the frame and sits
slightly above centre, so in a pairwise comparison the judge's eye lands on
the face immediately, with nothing competing for attention. The background is
a calm warm gradient with soft bokeh — pretty, but deliberately quiet.

**Cuteness first.** The single biggest lever is the eyes: oversized (about a
quarter of the head's width each), near-black with a dark ring and two bright
white highlights, plus lashes and gently raised hopeful eyebrows. Then the
classic puppy tells, all in one face: long floppy spaniel ears with lighter
inner ears, a cream muzzle, a big dark glossy nose, a tiny pink tongue
peeking out, and soft pink blush cheeks. Freckles and a little red bow on one
ear add character without clutter.

**Craft.** The program is a small rasterizer written from scratch — scanline
ellipse/polygon fills, bezier strokes, soft radial shading — rendering at 2x
and downsampling, so every edge is smoothly anti-aliased. A warm, limited
palette (golden fur, cream muzzle, peach background, pink accents) keeps the
picture cohesive. The composition is symmetric and front-on, which reads
instantly even at thumbnail size.

**Originality.** Most puppy drawings are a sitting dog or a side profile. This
one is a head-and-paws portrait: the two tiny front paws are tucked up under
the chin, overlapping the bottom of the head, as if the puppy is peeking over
an edge at the viewer. The bow, the triple-bump fur tuft and the corner hearts
and paw prints give it a storybook feel rather than a plain clip-art dog.

**What was deliberately left out.** No whiskers — they read as a cat, not a
puppy. No text in the image — cuteness should be shown, not explained. No
photo or shipped artwork of any kind: every pixel is computed by `main.py`
from shapes and numbers, which is what the bounty asks for.

## Iteration

Three renders were inspected visually before submitting. The first draft's
ears read as a brown halo and its paws floated detached at the bottom edge;
the second fixed the ears (longer, droopier, inner ears visible) and tucked
the paws under the chin; the third softened the forehead tuft from a spiky
crown into a fluffy fringe, removed a speck-like glint inside the eyes, and
dropped the whiskers. Each change was judged against the brief's first
criterion — does it make the puppy cuter at first glance — before keeping it.

## Verification

- `python3 main.py` twice: byte-identical PNG, 1024x1024, ~71 KB (gate: whole
  PNG, at most 1 MiB, at most 1024x1024).
- Stdlib only, no network, no files read, deterministic; about 5 s per run.
