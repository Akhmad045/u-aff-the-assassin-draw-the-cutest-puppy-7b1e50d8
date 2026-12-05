#!/usr/bin/env python3
"""Draw the Cutest Puppy — a program that draws ONE cute puppy image with code.

Entry for the make.fun bounty "Draw the Cutest Puppy"
(u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8).

The puppy is drawn procedurally: a small software rasterizer (scanline
ellipse / polygon fills, bezier strokes, soft radial shading) paints a
face-filling golden puppy portrait — floppy ears, huge glossy eyes, a tiny
pink tongue, blush cheeks and a little red bow — onto a warm peach
background, then a 2x supersampled buffer is downsampled to 1024x1024 and
encoded as PNG with a hand-rolled encoder (zlib only).

Stdlib only. No network, no files read, no randomness, no timestamps:
running the program twice produces byte-identical output.

Usage:
    python3 main.py                 # writes /output/entry.png
    python3 main.py --dest out.png  # write somewhere else
"""

import math
import os
import struct
import sys
import zlib

# ---------------------------------------------------------------- canvas ---
W = H = 1024                 # output size
SS = 2                       # supersampling factor
BW = W * SS                  # buffer size
BH = H * SS

buf = bytearray(BW * BH * 3)  # RGB buffer, row-major


def _s(v):
    """Scale a 1024-space coordinate into buffer space."""
    return v * SS


# ------------------------------------------------------------- primitives --
def _row_fill(y, x0, x1, rgb):
    """Fill one horizontal run of the buffer with a solid colour (fast)."""
    if y < 0 or y >= BH or x1 < x0:
        return
    x0 = max(0, x0)
    x1 = min(BW - 1, x1)
    if x1 < x0:
        return
    i0 = (y * BW + x0) * 3
    i1 = (y * BW + x1 + 1) * 3
    buf[i0:i1] = rgb * (x1 - x0 + 1)


def blend_px(x, y, color, alpha):
    """Alpha-blend one buffer pixel."""
    if x < 0 or x >= BW or y < 0 or y >= BH or alpha <= 0.0:
        return
    if alpha >= 1.0:
        i = (y * BW + x) * 3
        buf[i] = color[0]
        buf[i + 1] = color[1]
        buf[i + 2] = color[2]
        return
    i = (y * BW + x) * 3
    inv = 1.0 - alpha
    buf[i] = int(buf[i] * inv + color[0] * alpha + 0.5)
    buf[i + 1] = int(buf[i + 1] * inv + color[1] * alpha + 0.5)
    buf[i + 2] = int(buf[i + 2] * inv + color[2] * alpha + 0.5)


def fill_ellipse(cx, cy, rx, ry, color, alpha=1.0):
    """Solid (or alpha) filled ellipse, coords in 1024 space."""
    cx, cy, rx, ry = _s(cx), _s(cy), _s(rx), _s(ry)
    if alpha >= 1.0:
        rgb = bytes(color)
        y0 = max(0, int(cy - ry))
        y1 = min(BH - 1, int(cy + ry))
        for y in range(y0, y1 + 1):
            dy = (y - cy) / ry
            t = 1.0 - dy * dy
            if t <= 0.0:
                continue
            dx = rx * math.sqrt(t)
            _row_fill(y, int(cx - dx), int(cx + dx), rgb)
    else:
        y0 = max(0, int(cy - ry))
        y1 = min(BH - 1, int(cy + ry))
        for y in range(y0, y1 + 1):
            dy = (y - cy) / ry
            t = 1.0 - dy * dy
            if t <= 0.0:
                continue
            dx = rx * math.sqrt(t)
            x0 = max(0, int(cx - dx))
            x1 = min(BW - 1, int(cx + dx))
            for x in range(x0, x1 + 1):
                blend_px(x, y, color, alpha)


def fill_circle(cx, cy, r, color, alpha=1.0):
    fill_ellipse(cx, cy, r, r, color, alpha)


def fill_poly(points, color, alpha=1.0):
    """Scanline polygon fill (even-odd), points in 1024 space."""
    pts = [(_s(x), _s(y)) for x, y in points]
    if len(pts) < 3:
        return
    ys = [p[1] for p in pts]
    y0 = max(0, int(min(ys)))
    y1 = min(BH - 1, int(max(ys)))
    n = len(pts)
    rgb = bytes(color)
    for y in range(y0, y1 + 1):
        xs = []
        for i in range(n):
            x1, y1p = pts[i]
            x2, y2p = pts[(i + 1) % n]
            if (y1p <= y < y2p) or (y2p <= y < y1p):
                xs.append(x1 + (y - y1p) * (x2 - x1) / (y2p - y1p))
        if not xs:
            continue
        xs.sort()
        for k in range(0, len(xs) - 1, 2):
            if alpha >= 1.0:
                _row_fill(y, int(xs[k]), int(xs[k + 1]), rgb)
            else:
                for x in range(max(0, int(xs[k])), min(BW - 1, int(xs[k + 1])) + 1):
                    blend_px(x, y, color, alpha)


def rot_ellipse_points(cx, cy, rx, ry, angle_deg, n=56):
    """Points of a rotated ellipse (angle in degrees, y-down screen)."""
    a = math.radians(angle_deg)
    ca, sa = math.cos(a), math.sin(a)
    pts = []
    for i in range(n):
        t = 2.0 * math.pi * i / n
        x = rx * math.cos(t)
        y = ry * math.sin(t)
        pts.append((cx + x * ca - y * sa, cy + x * sa + y * ca))
    return pts


def fill_rot_ellipse(cx, cy, rx, ry, angle_deg, color, alpha=1.0):
    fill_poly(rot_ellipse_points(cx, cy, rx, ry, angle_deg), color, alpha)


def soft_ellipse(cx, cy, rx, ry, color, a_max):
    """Ellipse whose alpha fades smoothly to 0 at the edge (soft shadow /
    blush / bokeh). Coords in 1024 space."""
    cx, cy, rx, ry = _s(cx), _s(cy), _s(rx), _s(ry)
    y0 = max(0, int(cy - ry))
    y1 = min(BH - 1, int(cy + ry))
    for y in range(y0, y1 + 1):
        dy = (y - cy) / ry
        dyy = dy * dy
        if dyy >= 1.0:
            continue
        dx = rx * math.sqrt(1.0 - dyy)
        x0 = max(0, int(cx - dx))
        x1 = min(BW - 1, int(cx + dx))
        for x in range(x0, x1 + 1):
            d = ((x - cx) / rx) ** 2 + dyy
            if d >= 1.0:
                continue
            f = 1.0 - d
            blend_px(x, y, color, a_max * f * f)


def bezier_points(p0, p1, p2, steps=40):
    pts = []
    for i in range(steps + 1):
        t = i / steps
        u = 1.0 - t
        pts.append((u * u * p0[0] + 2 * u * t * p1[0] + t * t * p2[0],
                    u * u * p0[1] + 2 * u * t * p1[1] + t * t * p2[1]))
    return pts


def thick_line(x0, y0, x1, y1, width, color, alpha=1.0):
    """A stroke as a chain of filled circles."""
    dist = math.hypot(x1 - x0, y1 - y0)
    steps = max(2, int(dist / (width * 0.4)) + 1)
    r = width / 2.0
    for i in range(steps + 1):
        t = i / steps
        fill_circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, r, color, alpha)


def thick_bezier(p0, p1, p2, width, color, alpha=1.0):
    pts = bezier_points(p0, p1, p2)
    r = width / 2.0
    for (x, y) in pts:
        fill_circle(x, y, r, color, alpha)


def heart(cx, cy, size, color, alpha=1.0):
    """Heart from the classic parametric curve."""
    pts = []
    for i in range(64):
        t = 2.0 * math.pi * i / 64
        x = 16 * math.sin(t) ** 3
        y = (13 * math.cos(t) - 5 * math.cos(2 * t)
             - 2 * math.cos(3 * t) - math.cos(4 * t))
        pts.append((cx + x * size / 16.0, cy - y * size / 16.0))
    fill_poly(pts, color, alpha)


def paw_print(cx, cy, size, color, alpha=1.0):
    """A little paw print: one pad + three toes."""
    fill_ellipse(cx, cy + size * 0.28, size * 0.52, size * 0.40, color, alpha)
    for dx, dy, r in ((-0.52, -0.28, 0.20), (0.0, -0.42, 0.22),
                      (0.52, -0.28, 0.20)):
        fill_circle(cx + dx * size, cy + dy * size, r * size, color, alpha)


# ---------------------------------------------------------------- palette --
BG_TOP = (255, 237, 214)
BG_BOTTOM = (255, 211, 161)
GLOW = (255, 246, 230)
FUR_DARK = (217, 155, 78)      # head rim / tuft outline
FUR = (239, 184, 119)          # golden head
FUR_LIGHT = (247, 220, 174)    # forehead patch
EAR = (180, 113, 58)           # floppy ears
EAR_INNER = (217, 155, 95)     # inner ear
CREAM = (255, 241, 220)        # muzzle / paws
BROW = (201, 138, 69)          # eyebrows
EYE = (42, 26, 18)             # eyes
EYE_RING = (74, 50, 38)
NOSE = (51, 32, 26)
MOUTH = (90, 58, 40)
TONGUE = (255, 159, 176)
TONGUE_LINE = (232, 122, 144)
BLUSH = (255, 154, 174)
BOW = (232, 93, 117)
BOW_DARK = (214, 69, 96)
FRECKLE = (192, 138, 82)
TOE = (217, 160, 91)
WHITE = (255, 255, 255)


# -------------------------------------------------------------- background --
def draw_background():
    # Vertical gradient, warm cream at the top to soft peach at the bottom.
    for y in range(BH):
        t = y / (BH - 1)
        r = int(BG_TOP[0] + (BG_BOTTOM[0] - BG_TOP[0]) * t + 0.5)
        g = int(BG_TOP[1] + (BG_BOTTOM[1] - BG_TOP[1]) * t + 0.5)
        b = int(BG_TOP[2] + (BG_BOTTOM[2] - BG_TOP[2]) * t + 0.5)
        i = y * BW * 3
        buf[i:(y + 1) * BW * 3] = bytes((r, g, b)) * BW
    # Warm glow behind the puppy's head.
    soft_ellipse(512, 430, 430, 400, GLOW, 0.55)
    # Soft bokeh bubbles.
    soft_ellipse(140, 180, 90, 90, WHITE, 0.35)
    soft_ellipse(905, 150, 70, 70, WHITE, 0.30)
    soft_ellipse(920, 860, 110, 110, WHITE, 0.28)
    soft_ellipse(90, 880, 80, 80, WHITE, 0.25)
    # Two little hearts and paw prints floating in the corners.
    heart(115, 175, 28, (255, 143, 163), 0.9)
    heart(909, 175, 24, (255, 143, 163), 0.85)
    paw_print(130, 850, 30, (242, 193, 132), 0.5)
    paw_print(892, 835, 26, (242, 193, 132), 0.45)
    # Soft ground shadow the paws rest on.
    soft_ellipse(512, 990, 520, 100, (217, 143, 78), 0.30)


# ------------------------------------------------------------------- puppy --
def draw_ears():
    # Floppy ears, drawn first so the head overlaps their inner edges.
    # Long and droopy, hanging alongside the head like a spaniel's.
    fill_rot_ellipse(180, 560, 92, 250, -20, EAR)
    fill_rot_ellipse(844, 560, 92, 250, 20, EAR)
    # Inner ears, lighter, peeking out at the outer edge of each ear.
    fill_rot_ellipse(165, 580, 50, 185, -20, EAR_INNER)
    fill_rot_ellipse(859, 580, 50, 185, 20, EAR_INNER)


def draw_head():
    # Slightly larger darker ellipse behind = a soft rim around the head.
    fill_ellipse(512, 500, 343, 313, FUR_DARK)
    fill_ellipse(512, 500, 335, 305, FUR)
    # Lighter patch on the forehead.
    fill_ellipse(512, 345, 155, 95, FUR_LIGHT)
    # Soft shading at the sides of the head so it is not flat.
    soft_ellipse(200, 520, 90, 200, (190, 130, 60), 0.18)
    soft_ellipse(824, 520, 90, 200, (190, 130, 60), 0.18)
    # Tuft of fur on top: soft rounded bumps straddling the head's edge,
    # darker rim behind, head-coloured bumps over — a fluffy fringe.
    for (cx, cy, r) in ((478, 208, 24), (512, 198, 26), (546, 208, 24)):
        fill_circle(cx, cy, r + 4, FUR_DARK)
        fill_circle(cx, cy, r, FUR)


def draw_eye(cx, cy):
    # Glossy oversized eye: dark ring, near-black pupil, two highlights.
    fill_circle(cx, cy, 68, EYE_RING)
    fill_circle(cx, cy, 62, EYE)
    fill_circle(cx - 22, cy - 24, 22, WHITE, 0.95)
    fill_circle(cx + 20, cy + 18, 10, WHITE, 0.9)


def draw_eyelashes(cx, cy, side):
    # Three little lashes fanning off the outer top corner of the eye.
    ox = cx + side * 52
    oy = cy - 42
    for (dx, dy) in ((18, -22), (26, -8), (24, 8)):
        thick_line(ox, oy, ox + side * dx, oy + dy, 6, EYE)


def draw_puppy():
    draw_ears()
    draw_head()

    # Muzzle.
    fill_ellipse(512, 655, 205, 130, CREAM)

    # Blush cheeks, soft.
    soft_ellipse(318, 645, 55, 32, BLUSH, 0.45)
    soft_ellipse(706, 645, 55, 32, BLUSH, 0.45)

    # Eyes, eyebrows, lashes.
    draw_eye(385, 470)
    draw_eye(639, 470)
    thick_bezier((322, 392), (380, 360), (442, 378), 11, BROW)
    thick_bezier((702, 392), (644, 360), (582, 378), 11, BROW)
    draw_eyelashes(385, 470, -1)
    draw_eyelashes(639, 470, 1)

    # Nose: a wide rounded triangle, dark and glossy.
    fill_poly([(452, 566), (572, 566), (560, 608), (512, 642), (464, 608)], NOSE)
    fill_circle(470, 572, 16, NOSE)
    fill_circle(554, 572, 16, NOSE)
    fill_circle(512, 636, 12, NOSE)
    fill_ellipse(490, 576, 14, 8, WHITE, 0.85)

    # Tongue peeking out, then the mouth drawn over its top edge.
    fill_ellipse(512, 712, 40, 46, TONGUE)
    thick_line(512, 690, 512, 742, 5, TONGUE_LINE)
    thick_line(512, 632, 512, 662, 9, MOUTH)
    thick_bezier((512, 660), (478, 692), (448, 698), 9, MOUTH)
    thick_bezier((512, 660), (546, 692), (576, 698), 9, MOUTH)

    # Freckles on the muzzle. (No whiskers: this is a puppy, not a cat.)
    for (x, y) in ((440, 640), (465, 665), (440, 690),
                   (584, 640), (559, 665), (584, 690)):
        fill_circle(x, y, 4, FRECKLE, 0.8)

    # Little red bow on the right ear.
    fill_rot_ellipse(752, 312, 42, 26, -25, BOW)
    fill_rot_ellipse(816, 312, 42, 26, 25, BOW)
    fill_poly([(774, 324), (756, 366), (780, 354)], BOW_DARK)
    fill_poly([(794, 324), (812, 366), (788, 354)], BOW_DARK)
    fill_circle(784, 312, 17, BOW_DARK)
    fill_circle(778, 306, 5, WHITE, 0.9)

    # Two tiny front paws tucked up under the chin, overlapping the head.
    for cx in (375, 649):
        fill_ellipse(cx, 848, 117, 85, TOE)
        fill_ellipse(cx, 845, 110, 78, CREAM)
        for dx in (-32, 32):
            # Toe separators: short lines arcing gently outward.
            bend = 7 if dx > 0 else -7
            thick_bezier((cx + dx, 800), (cx + dx + bend, 818),
                         (cx + dx + bend // 2, 838), 7, TOE)


# ------------------------------------------------------------ PNG encoding --
def _chunk(tag, data):
    out = struct.pack(">I", len(data)) + tag + data
    out += struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
    return out


def encode_png():
    """Downsample the 2x buffer to 1024x1024 and encode a PNG (deterministic)."""
    rows = []
    for oy in range(H):
        row = bytearray(W * 3)
        y0 = (oy * SS) * BW * 3
        y1 = y0 + BW * 3
        for ox in range(W):
            x = ox * SS
            i00 = y0 + x * 3
            i01 = i00 + 3
            i10 = y1 + x * 3
            i11 = i10 + 3
            for c in range(3):
                row[ox * 3 + c] = (buf[i00 + c] + buf[i01 + c]
                                   + buf[i10 + c] + buf[i11 + c] + 2) // 4
        rows.append(bytes(row))
    raw = b"".join(b"\x00" + row for row in rows)
    png = (b"\x89PNG\r\n\x1a\n"
           + _chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + _chunk(b"IDAT", zlib.compress(raw, 9))
           + _chunk(b"IEND", b""))
    return png


def main():
    dest = "/output/entry.png"
    args = sys.argv[1:]
    if "--dest" in args:
        dest = args[args.index("--dest") + 1]

    draw_background()
    draw_puppy()
    png = encode_png()

    # Gate self-check: whole PNG, at most 1 MiB, at most 1024x1024.
    assert png[:8] == b"\x89PNG\r\n\x1a\n", "bad PNG signature"
    w, h = struct.unpack(">II", png[16:24])
    assert (w, h) == (W, H), "bad dimensions %sx%s" % (w, h)
    assert len(png) <= 1048576, "PNG over 1 MiB: %d bytes" % len(png)

    parent = os.path.dirname(dest)
    if parent:
        os.makedirs(parent, exist_ok=True)
    with open(dest, "wb") as f:
        f.write(png)
    print("wrote %s (%d bytes, %dx%d)" % (dest, len(png), w, h))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
