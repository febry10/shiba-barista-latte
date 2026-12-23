#!/usr/bin/env python3
"""Shiba Barista Latte Art Sprint - make.fun entry.

One original picture: a focused Shiba Inu barista carefully pouring
latte art into a ceramic cup. Pure Python 3.13 stdlib only (zlib +
struct for the PNG encoder). No network, no randomness, no time:
the output is fully deterministic.

Run:  python3 main.py
Writes: /output/entry.png  (1024x1024, <= 1 MiB)
"""

import math
import os
import struct
import sys
import zlib

W, H = 1024, 1024
SS = 2  # supersampling factor for anti-aliasing


# ---------------------------------------------------------------- colours
def C(hexstr):
    """'#RRGGBB' -> (r, g, b)."""
    h = hexstr.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


WALL_TOP = C("#F9E9CF")
WALL_BOT = C("#EFCFA4")
WOOD_TOP = C("#B07B45")
WOOD_BOT = C("#8A5A2E")
WOOD_DARK = C("#6E4423")
CREAM = C("#FFF6E6")
SKY_TOP = C("#A9D6EE")
SKY_BOT = C("#EAF7FF")
SUN = C("#FFD76E")
ORANGE = C("#E59A4E")
ORANGE_DARK = C("#C97E33")
ORANGE_LIGHT = C("#F2B878")
CREAM_FUR = C("#FFF3DC")
BROWN_DARK = C("#7A4A22")
NOSE = C("#2B2118")
APRON = C("#2F5D3A")
APRON_DARK = C("#23482C")
SHIRT = C("#FBF7EF")
STEEL = C("#C9CDD3")
STEEL_DARK = C("#9AA0A8")
COFFEE = C("#6B3E1E")
COFFEE_LIGHT = C("#8A5A30")
MILK = C("#FFFDF5")
CUP_WHITE = C("#FFFFFF")
SAUCER = C("#EFE6D8")
CHALK = C("#2E3B33")
CHALK_TEXT = C("#F5F0DC")
OUTLINE = C("#5A3A1E")
LEAF = C("#4E7A45")


def lerp(a, b, t):
    return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3))


# ---------------------------------------------------------------- canvas
class Canvas:
    def __init__(self, w=W, h=H):
        self.w, self.h = w, h
        self.px = bytearray(w * h * 3)

    def set(self, x, y, rgb, alpha=1.0):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            if alpha >= 1.0:
                self.px[i], self.px[i + 1], self.px[i + 2] = rgb
            elif alpha > 0:
                self.px[i] = int(round(self.px[i] * (1 - alpha) + rgb[0] * alpha))
                self.px[i + 1] = int(round(self.px[i + 1] * (1 - alpha) + rgb[1] * alpha))
                self.px[i + 2] = int(round(self.px[i + 2] * (1 - alpha) + rgb[2] * alpha))

    def _blend(self, x, y, rgb, cov, alpha=1.0):
        a = cov * alpha
        if a > 0:
            self.set(x, y, rgb, a)

    def _samples(self, x, y):
        s = 1.0 / SS
        for sy in range(SS):
            for sx in range(SS):
                yield x + (sx + 0.5) * s, y + (sy + 0.5) * s

    def rect(self, x0, y0, x1, y1, rgb, alpha=1.0):
        x0, y0 = max(0, int(x0)), max(0, int(y0))
        x1, y1 = min(self.w, int(x1)), min(self.h, int(y1))
        for y in range(y0, y1):
            for x in range(x0, x1):
                self._blend(x, y, rgb, 1.0, alpha)

    def vgrad(self, x0, y0, x1, y1, top, bot):
        x0, y0 = max(0, int(x0)), max(0, int(y0))
        x1, y1 = min(self.w, int(x1)), min(self.h, int(y1))
        span = max(1, y1 - y0 - 1)
        for y in range(y0, y1):
            rgb = lerp(top, bot, (y - y0) / span)
            for x in range(x0, x1):
                self.set(x, y, rgb)

    def hgrad(self, x0, y0, x1, y1, left, right):
        x0, y0 = max(0, int(x0)), max(0, int(y0))
        x1, y1 = min(self.w, int(x1)), min(self.h, int(y1))
        span = max(1, x1 - x0 - 1)
        for x in range(x0, x1):
            rgb = lerp(left, right, (x - x0) / span)
            for y in range(y0, y1):
                self.set(x, y, rgb)

    def ellipse(self, cx, cy, rx, ry, rgb, alpha=1.0):
        x0, y0 = int(cx - rx - 1), int(cy - ry - 1)
        x1, y1 = int(cx + rx + 2), int(cy + ry + 2)
        for y in range(max(0, y0), min(self.h, y1)):
            for x in range(max(0, x0), min(self.w, x1)):
                cov = 0
                for px, py in self._samples(x, y):
                    if ((px - cx) / rx) ** 2 + ((py - cy) / ry) ** 2 <= 1.0:
                        cov += 1
                if cov:
                    self._blend(x, y, rgb, cov / (SS * SS), alpha)

    def circle(self, cx, cy, r, rgb, alpha=1.0):
        self.ellipse(cx, cy, r, r, rgb, alpha)

    def poly(self, pts, rgb, alpha=1.0):
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        x0, y0 = int(min(xs) - 1), int(min(ys) - 1)
        x1, y1 = int(max(xs) + 2), int(max(ys) + 2)
        n = len(pts)
        for y in range(max(0, y0), min(self.h, y1)):
            for x in range(max(0, x0), min(self.w, x1)):
                cov = 0
                for px, py in self._samples(x, y):
                    if _point_in_poly(px, py, pts, n):
                        cov += 1
                if cov:
                    self._blend(x, y, rgb, cov / (SS * SS), alpha)

    def rrect(self, x0, y0, x1, y1, r, rgb, alpha=1.0):
        x0, y0, x1, y1 = int(x0), int(y0), int(x1), int(y1)
        for y in range(max(0, y0), min(self.h, y1)):
            for x in range(max(0, x0), min(self.w, x1)):
                cov = 0
                for px, py in self._samples(x, y):
                    if _in_rrect(px, py, x0, y0, x1, y1, r):
                        cov += 1
                if cov:
                    self._blend(x, y, rgb, cov / (SS * SS), alpha)

    def line(self, x0, y0, x1, y1, width, rgb, alpha=1.0):
        """Thick line with round caps (capsule)."""
        r = width / 2.0
        x0b = int(min(x0, x1) - r - 1)
        x1b = int(max(x0, x1) + r + 2)
        y0b = int(min(y0, y1) - r - 1)
        y1b = int(max(y0, y1) + r + 2)
        for y in range(max(0, y0b), min(self.h, y1b)):
            for x in range(max(0, x0b), min(self.w, x1b)):
                cov = 0
                for px, py in self._samples(x, y):
                    if _dist_seg(px, py, x0, y0, x1, y1) <= r:
                        cov += 1
                if cov:
                    self._blend(x, y, rgb, cov / (SS * SS), alpha)

    def curve(self, pts, width, rgb, alpha=1.0):
        """Polyline through pts (smooth-ish: many small segments)."""
        for a, b in zip(pts, pts[1:]):
            self.line(a[0], a[1], b[0], b[1], width, rgb, alpha)

    def heart(self, cx, cy, s, rgb, alpha=1.0):
        """Heart centred at (cx, cy), size s (half-width)."""
        self.circle(cx - s * 0.45, cy - s * 0.25, s * 0.55, rgb, alpha)
        self.circle(cx + s * 0.45, cy - s * 0.25, s * 0.55, rgb, alpha)
        self.poly(
            [(cx - s * 0.95, cy - s * 0.05), (cx + s * 0.95, cy - s * 0.05),
             (cx, cy + s * 1.05)],
            rgb, alpha,
        )


def _point_in_poly(px, py, pts, n):
    inside = False
    j = n - 1
    for i in range(n):
        xi, yi = pts[i]
        xj, yj = pts[j]
        if ((yi > py) != (yj > py)) and (
            px < (xj - xi) * (py - yi) / (yj - yi) + xi
        ):
            inside = not inside
        j = i
    return inside


def _in_rrect(px, py, x0, y0, x1, y1, r):
    if x0 <= px <= x1 and y0 <= py <= y1:
        cx = min(max(px, x0 + r), x1 - r)
        cy = min(max(py, y0 + r), y1 - r)
        return (px - cx) ** 2 + (py - cy) ** 2 <= r * r
    return False


def _dist_seg(px, py, x0, y0, x1, y1):
    dx, dy = x1 - x0, y1 - y0
    L2 = dx * dx + dy * dy
    if L2 == 0:
        return ((px - x0) ** 2 + (py - y0) ** 2) ** 0.5
    t = max(0.0, min(1.0, ((px - x0) * dx + (py - y0) * dy) / L2))
    qx, qy = x0 + t * dx, y0 + t * dy
    return ((px - qx) ** 2 + (py - qy) ** 2) ** 0.5


# ---------------------------------------------------------------- tiny font
# 5x7 bitmap font, only the glyphs the chalkboard / name tag need.
_FONT = {
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "B": ["11110", "10001", "10001", "11110", "10001", "10001", "11110"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "H": ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    "I": ["11111", "00100", "00100", "00100", "00100", "00100", "11111"],
    "P": ["11110", "10001", "10001", "11110", "10000", "10000", "10000"],
    "L": ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
    "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    " ": ["00000", "00000", "00000", "00000", "00000", "00000", "00000"],
}


def draw_text(cv, x, y, text, scale, rgb, alpha=1.0):
    cx = x
    for ch in text:
        g = _FONT.get(ch.upper(), _FONT[" "])
        for row in range(7):
            for col in range(5):
                if g[row][col] == "1":
                    cv.rect(
                        cx + col * scale, y + row * scale,
                        cx + (col + 1) * scale, y + (row + 1) * scale,
                        rgb, alpha,
                    )
        cx += 6 * scale


def text_width(text, scale):
    return (6 * len(text) - 1) * scale


# ---------------------------------------------------------------- PNG encode
def _chunk(typ, data):
    c = struct.pack(">I", len(data)) + typ + data
    c += struct.pack(">I", zlib.crc32(typ + data) & 0xFFFFFFFF)
    return c


def _paeth(a, b, c):
    p = a + b - c
    pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
    if pa <= pb and pa <= pc:
        return a
    if pb <= pc:
        return b
    return c


def _filter_row(row, prev, ftype):
    n = len(row)
    out = bytearray(n)
    if ftype == 0:
        out[:] = row
    elif ftype == 1:  # Sub
        for i in range(n):
            left = row[i - 3] if i >= 3 else 0
            out[i] = (row[i] - left) & 0xFF
    elif ftype == 2:  # Up
        for i in range(n):
            up = prev[i] if prev else 0
            out[i] = (row[i] - up) & 0xFF
    elif ftype == 3:  # Average
        for i in range(n):
            left = row[i - 3] if i >= 3 else 0
            up = prev[i] if prev else 0
            out[i] = (row[i] - ((left + up) // 2)) & 0xFF
    else:  # Paeth
        for i in range(n):
            left = row[i - 3] if i >= 3 else 0
            up = prev[i] if prev else 0
            upleft = prev[i - 3] if (prev and i >= 3) else 0
            out[i] = (row[i] - _paeth(left, up, upleft)) & 0xFF
    return bytes(out)


def encode_png(cv):
    """Encode the canvas as PNG bytes; per-row best filter, zlib level 9."""
    w, h = cv.w, cv.h
    raw = bytearray()
    prev = None
    stride = w * 3
    for y in range(h):
        row = bytes(cv.px[y * stride:(y + 1) * stride])
        best = None
        for ftype in range(5):
            cand = _filter_row(row, prev, ftype)
            # cheap score: sum of |signed byte| values
            score = sum(b if b < 128 else 256 - b for b in cand)
            if best is None or score < best[0]:
                best = (score, ftype, cand)
        raw.append(best[1])
        raw.extend(best[2])
        prev = row
    comp = zlib.compress(bytes(raw), 9)
    png = b"\x89PNG\r\n\x1a\n"
    png += _chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
    png += _chunk(b"IDAT", comp)
    png += _chunk(b"IEND", b"")
    return png


# ---------------------------------------------------------------- scene
def draw_background(cv):
    # warm cafe wall
    cv.vgrad(0, 0, W, 700, WALL_TOP, WALL_BOT)
    # soft sun glow upper right
    for r in (260, 200, 140):
        cv.circle(880, 120, r, C("#FBEFC9"), alpha=0.10)

    # ---- window (left) ----
    cv.rrect(44, 92, 340, 474, 18, C("#8A5A2E"))          # frame outer
    cv.rrect(58, 106, 326, 460, 12, SKY_TOP)             # glass
    cv.vgrad(58, 106, 326, 460, SKY_TOP, SKY_BOT)
    cv.circle(150, 185, 46, SUN)                          # sun
    cv.circle(150, 185, 60, SUN, alpha=0.25)
    cv.ellipse(250, 160, 55, 18, C("#FFFFFF"), alpha=0.85)  # clouds
    cv.ellipse(210, 175, 45, 15, C("#FFFFFF"), alpha=0.85)
    cv.ellipse(120, 260, 60, 18, C("#FFFFFF"), alpha=0.7)
    cv.ellipse(250, 400, 90, 55, C("#7FA86A"))            # distant hill
    cv.ellipse(120, 430, 80, 45, C("#93B877"))
    cv.rect(58, 420, 326, 460, C("#8FAE72"))               # garden strip
    cv.line(192, 106, 192, 460, 10, C("#8A5A2E"))          # mullions
    cv.line(58, 283, 326, 283, 10, C("#8A5A2E"))
    cv.rrect(44, 92, 340, 474, 18, C("#FFF6E6"), alpha=0.0)  # no-op keep

    # ---- chalkboard menu (right) ----
    cv.rrect(684, 88, 980, 256, 14, C("#8A5A2E"))
    cv.rrect(696, 100, 968, 244, 8, CHALK)
    draw_text(cv, 832 - text_width("SHIBA", 5) // 2, 116, "SHIBA", 5, CHALK_TEXT)
    draw_text(cv, 832 - text_width("BARISTA", 4) // 2, 158, "BARISTA", 4, CHALK_TEXT)
    cv.line(724, 196, 940, 196, 3, CHALK_TEXT, alpha=0.7)
    draw_text(cv, 832 - text_width("LATTE ART", 4) // 2, 206, "LATTE ART", 4, CHALK_TEXT)
    cv.heart(716, 130, 9, C("#E8A0A0"), alpha=0.9)

    # ---- pendant lamps ----
    for lx, cord_y in ((400, 118), (640, 96)):
        cv.line(lx, 0, lx, cord_y, 5, C("#3A2E22"))
        cv.poly([(lx - 46, cord_y + 42), (lx + 46, cord_y + 42),
                 (lx + 16, cord_y), (lx - 16, cord_y)], C("#2F5D3A"))
        cv.ellipse(lx, cord_y + 44, 34, 8, C("#FFD76E"), alpha=0.9)
        cv.circle(lx, cord_y + 46, 60, C("#FFE9A8"), alpha=0.12)

    # ---- shelf with cups (right, under chalkboard) ----
    cv.rect(664, 330, 988, 352, C("#8A5A2E"))
    cv.rect(664, 330, 988, 336, C("#A9743F"))
    # three little cups
    for sx, col in ((700, C("#B85C38")), (780, C("#3E6B8E")), (860, C("#7A4A8A"))):
        cv.rrect(sx, 296, sx + 46, 330, 6, col)
        cv.ellipse(sx + 23, 298, 23, 7, C("#FFFFFF"))
        cv.ellipse(sx + 48, 312, 6, 10, col)
    # small plant on shelf
    cv.rrect(924, 300, 962, 330, 5, C("#B85C38"))
    cv.ellipse(943, 292, 12, 22, LEAF)
    cv.ellipse(930, 296, 10, 16, C("#5E8F52"))
    cv.ellipse(956, 296, 10, 16, C("#5E8F52"))

    # ---- wooden counter ----
    cv.vgrad(0, 660, W, H, WOOD_TOP, WOOD_BOT)
    cv.rect(0, 660, W, 668, C("#D9A86B"))                  # counter edge light
    for py in (730, 810, 890, 970):
        cv.line(0, py, W, py, 4, WOOD_DARK, alpha=0.55)
    for sx in (180, 430, 760, 940):
        cv.line(sx, 668, sx, H, 3, WOOD_DARK, alpha=0.35)


def draw_shiba(cv):
    # ---- torso behind the counter: white shirt + green apron ----
    cv.ellipse(512, 640, 190, 130, SHIRT)                  # shoulders/chest
    cv.ellipse(512, 700, 200, 110, APRON)                  # apron body
    cv.poly([(380, 560), (430, 540), (430, 640), (380, 640)], APRON)  # straps
    cv.poly([(644, 560), (594, 540), (594, 640), (644, 640)], APRON)
    cv.rrect(452, 640, 572, 700, 10, APRON_DARK, alpha=0.0)  # placeholder
    # apron pocket + stitched heart
    cv.rrect(462, 636, 562, 692, 8, APRON_DARK)
    cv.heart(512, 664, 12, C("#E8A0A0"))
    # name tag removed: the chalkboard already says SHIBA BARISTA,
    # and the tag kept colliding with the arms.
    # neckerchief
    cv.poly([(478, 556), (546, 556), (512, 596)], C("#B85C38"))

    # ---- curled tail peeking out at the side ----
    cv.circle(712, 636, 36, ORANGE)
    cv.circle(712, 636, 22, CREAM_FUR)
    cv.circle(712, 636, 10, ORANGE_DARK)

    # ---- head ----
    # ears (behind head) - tall and wide so they read clearly beside the cap
    cv.poly([(318, 320), (382, 150), (462, 300)], ORANGE)       # left ear
    cv.poly([(706, 320), (642, 150), (562, 300)], ORANGE)       # right ear
    cv.poly([(352, 296), (388, 196), (438, 288)], BROWN_DARK)   # inner ear
    cv.poly([(672, 296), (636, 196), (586, 288)], BROWN_DARK)
    cv.poly([(374, 178), (382, 150), (396, 176)], ORANGE_DARK)  # ear tips
    cv.poly([(650, 178), (642, 150), (628, 176)], ORANGE_DARK)

    # head base + outline
    cv.ellipse(512, 408, 212, 182, OUTLINE, alpha=0.55)
    cv.ellipse(512, 406, 205, 175, ORANGE)
    # cheek ruffs
    cv.ellipse(398, 478, 62, 52, CREAM_FUR)
    cv.ellipse(626, 478, 62, 52, CREAM_FUR)
    # muzzle
    cv.ellipse(512, 486, 96, 62, CREAM_FUR)
    cv.ellipse(512, 478, 96, 56, CREAM_FUR)

    # ---- barista cap (narrower than the head so the ears stay visible) ----
    cv.ellipse(512, 268, 140, 62, APRON)                  # cap dome
    cv.ellipse(512, 288, 148, 30, APRON_DARK)             # cap band
    cv.ellipse(512, 262, 140, 52, APRON)
    cv.circle(512, 208, 12, C("#D9A86B"))                  # cap button

    # ---- face: focused eyes looking down at the cup ----
    for ex in (428, 596):
        cv.ellipse(ex, 392, 27, 31, C("#FFFFFF"))           # eye white
        cv.circle(ex + 2, 404, 13, C("#1E130B"))            # pupil (down)
        cv.circle(ex - 3, 398, 4, C("#FFFFFF"))             # glint
    # concentration eyebrows, angled down toward the middle
    cv.line(398, 344, 456, 360, 9, BROWN_DARK)
    cv.line(626, 344, 568, 360, 9, BROWN_DARK)
    # nose + mouth
    cv.poly([(492, 448), (532, 448), (512, 472)], NOSE)
    cv.ellipse(512, 456, 14, 8, C("#4A3220"), alpha=0.35)
    cv.line(512, 472, 512, 492, 5, BROWN_DARK)
    cv.curve([(512, 492), (496, 502), (482, 496)], 5, BROWN_DARK)
    cv.curve([(512, 492), (528, 502), (542, 496)], 5, BROWN_DARK)
    # blush
    cv.ellipse(392, 452, 22, 12, C("#E8A0A0"), alpha=0.55)
    cv.ellipse(632, 452, 22, 12, C("#E8A0A0"), alpha=0.55)


def draw_arms_pitcher_cup(cv):
    # ---- left arm resting on the counter (viewer left) ----
    cv.line(372, 596, 408, 668, 52, SHIRT)
    cv.line(372, 596, 408, 668, 40, ORANGE)
    cv.ellipse(414, 684, 42, 26, CREAM_FUR)                # left paw
    cv.line(398, 700, 398, 716, 4, BROWN_DARK, alpha=0.7)
    cv.line(414, 702, 414, 718, 4, BROWN_DARK, alpha=0.7)
    cv.line(430, 700, 430, 716, 4, BROWN_DARK, alpha=0.7)

    # ---- right arm raised, holding the pitcher ----
    cv.line(652, 592, 706, 640, 52, SHIRT)
    cv.line(652, 592, 706, 640, 40, ORANGE)
    cv.line(706, 640, 742, 566, 46, ORANGE)                # forearm up
    cv.line(706, 640, 742, 566, 46, SHIRT, alpha=0.0)
    cv.ellipse(748, 556, 34, 26, CREAM_FUR)                # right paw on pitcher

    # ---- steel milk pitcher, tilted, pouring ----
    # pitcher body (tilted parallelogram-ish, drawn as polygon)
    cv.poly([(712, 496), (778, 482), (796, 542), (734, 564)], STEEL_DARK)
    cv.poly([(716, 500), (774, 487), (790, 540), (738, 558)], STEEL)
    cv.poly([(712, 496), (778, 482), (774, 492), (716, 506)], C("#E8EAED"))  # rim light
    cv.ellipse(756, 520, 27, 10, MILK)                     # milk surface
    # spout (left, pointing down toward the cup)
    cv.poly([(712, 504), (696, 520), (710, 536), (724, 522)], STEEL_DARK)
    # handle
    cv.line(794, 502, 810, 508, 10, STEEL_DARK)
    cv.line(810, 508, 806, 542, 10, STEEL_DARK)
    cv.line(806, 542, 792, 544, 10, STEEL_DARK)

    # ---- milk stream: thin S-curve from spout to the cup ----
    stream = [(700, 528), (694, 570), (686, 610), (676, 645), (664, 672),
              (654, 690), (648, 702)]
    cv.curve(stream, 9, MILK)
    cv.curve(stream, 5, C("#FFFFFF"))

    # ---- ceramic cup + saucer on the counter ----
    cv.ellipse(640, 786, 86, 20, SAUCER)                   # saucer
    cv.ellipse(640, 782, 86, 18, C("#F7F0E4"))
    cv.ellipse(640, 782, 64, 12, C("#E2D5C0"))
    # cup body
    cv.poly([(592, 712), (688, 712), (678, 778), (602, 778)], CUP_WHITE)
    cv.ellipse(640, 712, 48, 12, C("#EFEFEF"))
    cv.line(592, 712, 602, 778, 4, C("#D8D2C8"))
    cv.line(688, 712, 678, 778, 4, C("#D8D2C8"))
    # handle
    cv.ellipse(700, 744, 22, 18, CUP_WHITE)
    cv.ellipse(700, 744, 14, 11, WOOD_TOP)
    # coffee surface + latte art heart
    cv.ellipse(640, 712, 44, 11, COFFEE)
    cv.ellipse(640, 712, 44, 11, COFFEE_LIGHT, alpha=0.35)
    cv.heart(640, 712, 15, MILK)
    cv.circle(640, 700, 3, MILK)
    # spoon on saucer
    cv.line(700, 792, 742, 806, 6, STEEL_DARK)
    cv.ellipse(748, 808, 12, 7, STEEL)

    # ---- steam wisps above the cup (smooth sine sway) ----
    for sx, phase in ((616, 0.0), (640, 1.4), (664, 2.6)):
        pts = []
        for i in range(13):
            t = i / 12.0
            pts.append((sx + int(9 * math.sin(phase + t * 4.2)),
                        690 - int(t * 78)))
        cv.curve(pts, 7, C("#FFFFFF"), alpha=0.45)

    # ---- coffee beans + tip jar on the counter ----
    for bx, by, ang in ((520, 800, 0), (548, 812, 1), (534, 822, -1)):
        cv.ellipse(bx, by, 13, 9, C("#4A2C14"))
        cv.line(bx - 8, by, bx + 8, by, 3, C("#2B1A0C"))
    cv.rrect(826, 716, 884, 786, 8, C("#D8E4EA"), alpha=0.85)   # tip jar
    cv.rrect(826, 716, 884, 736, 8, C("#B9CBD6"), alpha=0.85)
    cv.ellipse(855, 742, 20, 8, C("#D9A86B"))
    cv.circle(848, 740, 7, C("#E8C86A"))
    cv.circle(862, 744, 7, C("#E8C86A"))
    draw_text(cv, 832, 758, "TIPS", 2, C("#2F5D3A"))

    # ---- small potted plant, left on the counter ----
    cv.rrect(150, 716, 210, 776, 8, C("#B85C38"))
    cv.ellipse(180, 706, 16, 34, LEAF)
    cv.ellipse(158, 712, 13, 24, C("#5E8F52"))
    cv.ellipse(202, 712, 13, 24, C("#5E8F52"))
    cv.ellipse(180, 690, 12, 20, C("#6FA055"))


def draw_scene():
    cv = Canvas()
    draw_background(cv)
    draw_shiba(cv)
    draw_arms_pitcher_cup(cv)
    return cv


def main():
    out_dir = os.environ.get("OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    cv = draw_scene()
    data = encode_png(cv)
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as f:
        f.write(data)
    print("wrote %s (%d bytes, %dx%d)" % (path, len(data), W, H))


if __name__ == "__main__":
    main()
