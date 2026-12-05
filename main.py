#!/usr/bin/env python3
"""Cutest Cat Photo Contest entry.

An original illustration of a cute cat, drawn entirely in code with the
Python standard library only. Renders at 2x supersampling, downsamples to
1024x1024, and writes a PNG with a hand-rolled encoder (zlib + struct).

Scene: "Milo", a big orange tabby kitten sitting on a warm rug, looking up
at the viewer with huge eyes, front paws resting on a red ball of yarn,
a tiny butterfly hovering nearby. Warm, clean, well-lit composition.
"""

import math
import os
import struct
import sys
import zlib

W = 1024
H = 1024
SS = 2                      # supersampling factor
SW = W * SS
SH = H * SS


# ---------------------------------------------------------------- canvas
class Canvas:
    def __init__(self):
        self.rows = [bytearray(SW * 3) for _ in range(SH)]

    def _span(self, y, x0, x1, r, g, b):
        """Fill pixels [x0, x1) on row y with one colour (fast slice)."""
        if y < 0 or y >= SH:
            return
        x0 = max(0, x0)
        x1 = min(SW, x1)
        if x1 <= x0:
            return
        row = self.rows[y]
        n = x1 - x0
        row[x0 * 3:x1 * 3] = bytes((r, g, b)) * n

    def _span_blend(self, y, x0, x1, r, g, b, alpha):
        """Fill a span blending over what is already there."""
        if y < 0 or y >= SH or alpha <= 0.0:
            return
        x0 = max(0, x0)
        x1 = min(SW, x1)
        if x1 <= x0:
            return
        row = self.rows[y]
        ia = 1.0 - alpha
        for x in range(x0, x1):
            i = x * 3
            row[i] = int(row[i] * ia + r * alpha)
            row[i + 1] = int(row[i + 1] * ia + g * alpha)
            row[i + 2] = int(row[i + 2] * ia + b * alpha)

    def ellipse(self, cx, cy, rx, ry, color, alpha=1.0):
        cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
        r, g, b = color
        y0 = max(0, int(math.floor(cy - ry)))
        y1 = min(SH - 1, int(math.ceil(cy + ry)))
        for y in range(y0, y1 + 1):
            dy = (y + 0.5 - cy) / ry
            if abs(dy) >= 1.0:
                continue
            dx = rx * math.sqrt(1.0 - dy * dy)
            x0 = int(math.ceil(cx - dx))
            x1 = int(math.floor(cx + dx)) + 1
            if alpha >= 1.0:
                self._span(y, x0, x1, r, g, b)
            else:
                self._span_blend(y, x0, x1, r, g, b, alpha)

    def circle(self, cx, cy, r, color, alpha=1.0):
        self.ellipse(cx, cy, r, r, color, alpha)

    def rect(self, x0, y0, x1, y1, color):
        x0, y0, x1, y1 = x0 * SS, y0 * SS, x1 * SS, y1 * SS
        r, g, b = color
        for y in range(max(0, int(y0)), min(SH, int(y1))):
            self._span(y, int(x0), int(x1), r, g, b)

    def poly(self, pts, color):
        """Scanline polygon fill. pts: list of (x, y) in 1024 space."""
        pts = [(x * SS, y * SS) for x, y in pts]
        r, g, b = color
        ymin = max(0, int(math.floor(min(p[1] for p in pts))))
        ymax = min(SH - 1, int(math.ceil(max(p[1] for p in pts))))
        n = len(pts)
        for y in range(ymin, ymax + 1):
            yc = y + 0.5
            xs = []
            for i in range(n):
                x1, y1 = pts[i]
                x2, y2 = pts[(i + 1) % n]
                if (y1 <= yc < y2) or (y2 <= yc < y1):
                    t = (yc - y1) / (y2 - y1)
                    xs.append(x1 + t * (x2 - x1))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self._span(y, int(math.ceil(xs[i])), int(math.floor(xs[i + 1])) + 1, r, g, b)

    def thick_line(self, x0, y0, x1, y1, width, color):
        """A line drawn as a chain of small filled circles."""
        steps = int(max(abs(x1 - x0), abs(y1 - y0)) * SS) + 1
        rad = width / 2.0
        for i in range(steps + 1):
            t = i / max(1, steps)
            self.circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, rad, color)

    def arc(self, cx, cy, rx, ry, a0, a1, width, color):
        """An elliptical arc (angles in radians), drawn as a thick line."""
        span = abs(a1 - a0)
        steps = max(8, int(span * max(rx, ry) * SS / 3))
        prev = None
        for i in range(steps + 1):
            a = a0 + (a1 - a0) * i / steps
            p = (cx + rx * math.cos(a), cy + ry * math.sin(a))
            if prev is not None:
                self.thick_line(prev[0], prev[1], p[0], p[1], width, color)
            prev = p


# ---------------------------------------------------------------- colours
CREAM_TOP = (255, 243, 220)
CREAM_BOT = (255, 221, 168)
SUN = (255, 214, 130)
RUG = (232, 168, 124)
RUG_IN = (244, 190, 148)
ORANGE = (245, 165, 74)
ORANGE_D = (224, 138, 46)
ORANGE_L = (252, 190, 110)
CREAM_FUR = (255, 236, 205)
PINK_IN = (255, 170, 180)
PINK_NOSE = (240, 120, 130)
BLUSH = (255, 150, 150)
DARK = (74, 52, 40)
EYE_BROWN = (94, 58, 32)
YARN = (217, 79, 61)
YARN_D = (178, 52, 40)
BUTTERFLY = (150, 190, 250)
BUTTERFLY2 = (190, 150, 240)


# ---------------------------------------------------------------- scene
def draw(cv):
    # --- warm background gradient + soft sun glow (top-left) ---
    for y in range(SH):
        t = y / (SH - 1)
        r = int(CREAM_TOP[0] + (CREAM_BOT[0] - CREAM_TOP[0]) * t)
        g = int(CREAM_TOP[1] + (CREAM_BOT[1] - CREAM_TOP[1]) * t)
        b = int(CREAM_TOP[2] + (CREAM_BOT[2] - CREAM_TOP[2]) * t)
        cv.rows[y][:] = bytes((r, g, b)) * SW
    # sun glow: many faint concentric rings for a smooth radial falloff
    for i in range(28):
        t = i / 27
        rad = 430 * (1.0 - t * 0.75)
        a = 0.30 * (1.0 - t) ** 2
        cv.circle(830, 170, rad, SUN, alpha=a)

    # --- rug ---
    cv.ellipse(512, 905, 445, 105, RUG)
    cv.ellipse(512, 905, 395, 84, RUG_IN)
    # faint paw prints on the rug
    for px, py, s in ((205, 905, 1.0), (820, 925, 0.9)):
        cv.ellipse(px, py, 14 * s, 11 * s, (214, 148, 106))
        for dx, dy in ((-16, -14), (0, -18), (16, -14)):
            cv.ellipse(px + dx * s, py + dy * s, 5.5 * s, 7 * s, (214, 148, 106))

    # --- soft shadow under the cat ---
    cv.ellipse(512, 940, 300, 42, (120, 70, 40), alpha=0.18)

    # --- tail resting on the rug, curled around the body's right side ---
    tail_pts = []
    for i in range(41):
        t = i / 40
        # shallow arc along the rug, tip curling up at the far right
        x = 690 + 175 * t
        y = 905 + 28 * math.sin(math.pi * t) - 55 * max(0.0, t - 0.8) * 5 * (t - 0.8)
        tail_pts.append((x, y))
    for (x, y) in tail_pts:
        cv.circle(x, y, 30, ORANGE)
    for i in (12, 24, 34):
        x, y = tail_pts[i]
        cv.circle(x, y, 31, ORANGE_D, alpha=0.5)
    cv.circle(tail_pts[-1][0], tail_pts[-1][1], 32, ORANGE_L)

    # --- body (sitting) ---
    cv.ellipse(512, 765, 255, 195, ORANGE)
    # belly / chest patch
    cv.ellipse(512, 800, 150, 130, CREAM_FUR)
    # faint tabby stripes on the body sides
    for sx, sy, ln in ((300, 700, 70), (724, 700, 70), (292, 790, 60), (732, 790, 60)):
        cv.thick_line(sx, sy - ln / 2, sx + (6 if sx < 512 else -6), sy + ln / 2, 16, ORANGE_D)

    # --- ears (behind head) ---
    cv.poly([(285, 250), (330, 55), (465, 235)], ORANGE)
    cv.poly([(739, 250), (694, 55), (559, 235)], ORANGE)
    cv.poly([(318, 215), (342, 105), (428, 208)], PINK_IN)
    cv.poly([(706, 215), (682, 105), (596, 208)], PINK_IN)

    # --- head ---
    cv.circle(512, 440, 272, ORANGE)
    # forehead tabby stripes
    cv.poly([(452, 185), (472, 185), (478, 250), (458, 250)], ORANGE_D)
    cv.poly([(512, 172), (532, 172), (532, 245), (512, 245)], ORANGE_D)
    cv.poly([(552, 185), (572, 185), (566, 250), (546, 250)], ORANGE_D)
    # cheek fur tufts
    cv.poly([(250, 470), (300, 440), (292, 510)], ORANGE_L)
    cv.poly([(774, 470), (724, 440), (732, 510)], ORANGE_L)

    # --- eyes: huge, bright, looking up at the viewer ---
    for ex in (398, 626):
        cv.ellipse(ex, 425, 66, 76, (255, 255, 255))
        cv.circle(ex, 432, 44, EYE_BROWN)
        cv.circle(ex, 432, 22, (30, 18, 12))
        cv.circle(ex - 16, 408, 13, (255, 255, 255))
        cv.circle(ex + 12, 448, 6, (255, 255, 255))
    # happy eye sparkle arcs above the eyes
    cv.arc(398, 425, 78, 84, math.pi * 1.15, math.pi * 1.85, 7, ORANGE_D)
    cv.arc(626, 425, 78, 84, math.pi * 1.15, math.pi * 1.85, 7, ORANGE_D)

    # --- muzzle, nose, mouth ---
    cv.ellipse(512, 575, 132, 88, CREAM_FUR)
    cv.poly([(488, 522), (536, 522), (512, 552)], PINK_NOSE)
    cv.arc(512, 540, 26, 22, math.pi * 0.15, math.pi * 0.85, 6, DARK)
    cv.arc(470, 560, 24, 20, math.pi * 0.1, math.pi * 0.9, 6, DARK)
    cv.arc(554, 560, 24, 20, math.pi * 0.1, math.pi * 0.9, 6, DARK)

    # --- blush ---
    cv.ellipse(322, 545, 42, 26, BLUSH, alpha=0.45)
    cv.ellipse(702, 545, 42, 26, BLUSH, alpha=0.45)

    # --- whiskers: three clean lines fanning out on each side ---
    for sx in (-1, 1):
        cv.thick_line(512 + sx * 100, 545, 512 + sx * 250, 520, 4, (150, 110, 90))
        cv.thick_line(512 + sx * 100, 570, 512 + sx * 255, 575, 4, (150, 110, 90))
        cv.thick_line(512 + sx * 100, 595, 512 + sx * 250, 625, 4, (150, 110, 90))

    # --- front paws resting on the yarn ball ---
    cv.ellipse(442, 895, 62, 52, CREAM_FUR)
    cv.ellipse(582, 895, 62, 52, CREAM_FUR)
    for px in (442, 582):
        cv.thick_line(px - 18, 872, px - 18, 905, 4, (210, 175, 140))
        cv.thick_line(px + 18, 872, px + 18, 905, 4, (210, 175, 140))

    # --- red yarn ball between the paws ---
    cv.circle(512, 925, 58, YARN)
    cv.arc(512, 925, 44, 44, math.pi * 0.9, math.pi * 1.7, 6, YARN_D)
    cv.arc(512, 925, 30, 30, math.pi * 1.1, math.pi * 1.9, 6, YARN_D)
    cv.arc(512, 925, 52, 52, math.pi * 0.2, math.pi * 0.8, 6, YARN_D)
    cv.circle(492, 905, 10, (255, 140, 120))
    # loose yarn strand curling off to the left
    cv.arc(470, 960, 34, 22, math.pi * 0.9, math.pi * 2.1, 6, YARN_D)
    cv.arc(438, 972, 18, 12, math.pi * 1.0, math.pi * 2.4, 5, YARN_D)

    # --- tiny butterfly by the cat's ear ---
    bx, by = 775, 235
    cv.ellipse(bx - 22, by - 12, 24, 15, BUTTERFLY)
    cv.ellipse(bx + 22, by - 12, 24, 15, BUTTERFLY2)
    cv.ellipse(bx - 18, by + 14, 16, 11, BUTTERFLY2)
    cv.ellipse(bx + 18, by + 14, 16, 11, BUTTERFLY)
    cv.thick_line(bx, by - 18, bx, by + 20, 6, DARK)
    cv.arc(bx - 4, by - 26, 8, 10, math.pi * 1.1, math.pi * 1.9, 3, DARK)
    cv.arc(bx + 4, by - 26, 8, 10, math.pi * 1.1, math.pi * 1.9, 3, DARK)


# ---------------------------------------------------------------- png out
def downsample(cv):
    """2x2 box downsample of the supersampled buffer to W x H RGB bytes."""
    out = bytearray(W * H * 3)
    for oy in range(H):
        r0 = cv.rows[oy * 2]
        r1 = cv.rows[oy * 2 + 1]
        o = oy * W * 3
        for ox in range(W):
            i0 = ox * 6
            out[o] = (r0[i0] + r0[i0 + 3] + r1[i0] + r1[i0 + 3]) // 4
            out[o + 1] = (r0[i0 + 1] + r0[i0 + 4] + r1[i0 + 1] + r1[i0 + 4]) // 4
            out[o + 2] = (r0[i0 + 2] + r0[i0 + 5] + r1[i0 + 2] + r1[i0 + 5]) // 4
            o += 3
    return bytes(out)


def png_bytes(rgb):
    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    raw = bytearray()
    stride = W * 3
    prev = bytes(stride)
    for y in range(H):
        row = rgb[y * stride:(y + 1) * stride]
        if y == 0:
            raw.append(0)
            raw += row
        else:
            raw.append(2)  # Up filter
            raw += bytes((a - b) & 0xFF for a, b in zip(row, prev))
        prev = row
    return (b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 6))
            + chunk(b"IEND", b""))


def main():
    out_path = os.environ.get("ENTRY_OUTPUT", "/output/entry.png")
    cv = Canvas()
    draw(cv)
    data = png_bytes(downsample(cv))
    try:
        os.makedirs(os.path.dirname(out_path), exist_ok=True)
        with open(out_path, "wb") as f:
            f.write(data)
    except OSError:
        # local fallback when /output is not writable
        out_path = "entry.png"
        with open(out_path, "wb") as f:
            f.write(data)
    print(f"wrote {out_path}: {W}x{H}, {len(data)} bytes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
