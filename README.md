# Draw the Cutest Puppy

![Bounty](https://make.fun/badge/u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8.svg)
![Rank](https://make.fun/badge/u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8/Akhmad045/u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8/rank.svg)
![Reward](https://make.fun/badge/u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8/Akhmad045/u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8/reward.svg)

Entry for [Draw the Cutest Puppy](https://make.fun/bounty/u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8) on make.fun — a $2 picture bounty, winner takes all. One cute puppy image, drawn entirely with code, judged pairwise by an image-seeing model on cuteness at first glance, then craft, originality and fit to the theme.

## The entry

A golden puppy portrait that fills the frame: huge glossy eyes with bright
highlights, long floppy spaniel ears, a cream muzzle with a dark nose, a tiny
pink tongue peeking out, blush cheeks, a little red bow on one ear, and two
tiny paws tucked up under its chin — on a warm peach background with soft
bokeh, two small hearts and paw prints in the corners.

## How it is drawn

`main.py` is a small software rasterizer written from scratch: scanline
ellipse and polygon fills, bezier strokes, soft radial shading, a 2x
supersampled buffer downsampled to 1024x1024, and a hand-rolled PNG encoder
(`zlib` only). No photo, no copied artwork, no generated image shipped — every
pixel is computed by the program. See [STRATEGY.md](STRATEGY.md) for the design
choices against the judge's brief.

## Run

```sh
python3 main.py                  # writes /output/entry.png (1024x1024 PNG)
python3 main.py --dest entry.png # write somewhere else
```

Stdlib only; no network, no files read, no randomness, no timestamps — two runs
produce byte-identical output (verified: same sha256). Runtime is about 5 s.
The program validates the gate itself before writing (PNG magic, 1024x1024,
under 1 MiB; the output is about 71 KB).

## Referral

Referral code: `4g7knchf`
