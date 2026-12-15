#!/usr/bin/env python3
"""Deny Everything: a golden retriever, one exploded sofa cushion, zero remorse.

Hand-written stdlib rasteriser (no PIL): shapes are filled scanline spans
on a 2x supersampled buffer, box-downsampled, and written as a PNG with
zlib/struct. Output: $MAKEFUN_OUTPUT_DIR/entry.png (default /output).
"""

import math
import os
import struct
import zlib

SIZE = 1024          # final image is SIZE x SIZE
SS = 2               # supersampling factor for anti-aliased edges

# Palette: warm wall, teal sofa (so white fluff pops), golden dog.
WALL = (243, 214, 164)
WALL_DARK = (226, 188, 128)
FLOOR = (166, 106, 62)
FLOOR_LINE = (133, 80, 44)
RUG = (150, 62, 58)
INK = (43, 32, 26)           # cartoon outline brown-black
SOFA = (31, 111, 107)
SOFA_LIGHT = (52, 140, 133)
SOFA_DARK = (20, 79, 78)
HOLE = (46, 34, 30)          # inside the burst cushion
GOLD = (232, 163, 61)
GOLD_DARK = (196, 122, 38)
CREAM = (252, 236, 205)
FLUFF = (255, 253, 248)
FLUFF_SHADE = (214, 222, 228)
GREY = (120, 128, 138)
WHITE = (255, 255, 255)


class Canvas:
    """RGB pixel buffer at SS resolution; coordinates given in final px."""

    def __init__(self, size, ss):
        self.size = size
        self.ss = ss
        self.w = size * ss
        self.buf = bytearray(self.w * self.w * 3)

    def _span(self, y, x0, x1, color):
        """Fill one horizontal run on supersampled row y."""
        if y < 0 or y >= self.w:
            return
        x0 = max(0, x0)
        x1 = min(self.w - 1, x1)
        if x1 < x0:
            return
        row = y * self.w * 3
        self.buf[row + x0 * 3: row + (x1 + 1) * 3] = bytes(color) * (x1 - x0 + 1)

    def rect(self, x, y, w, h, color):
        s = self.ss
        for yy in range(int(y * s), int((y + h) * s)):
            self._span(yy, int(x * s), int((x + w) * s) - 1, color)

    def ellipse(self, cx, cy, rx, ry, color):
        s = self.ss
        for yy in range(int((cy - ry) * s), int((cy + ry) * s) + 1):
            t = ((yy / s) - cy) / ry
            if abs(t) >= 1:
                continue
            dx = rx * math.sqrt(1 - t * t)
            self._span(yy, int((cx - dx) * s), int((cx + dx) * s), color)

    def circle(self, cx, cy, r, color):
        self.ellipse(cx, cy, r, r, color)

    def rrect(self, x, y, w, h, r, color):
        """Rounded rectangle via per-row spans."""
        s = self.ss
        for yy in range(int(y * s), int((y + h) * s) + 1):
            py = yy / s
            if py < y + r:
                dy = (y + r) - py
            elif py > y + h - r:
                dy = py - (y + h - r)
            else:
                dy = 0
            inset = r - math.sqrt(max(0.0, r * r - dy * dy)) if dy else 0
            self._span(yy, int((x + inset) * s), int((x + w - inset) * s), color)

    def poly(self, points, color):
        """Scanline even-odd polygon fill."""
        s = self.ss
        ys = [p[1] for p in points]
        for yy in range(int(min(ys) * s), int(max(ys) * s) + 1):
            py = yy / s
            nodes = []
            for i, (x1, y1) in enumerate(points):
                x2, y2 = points[(i + 1) % len(points)]
                if (y1 <= py < y2) or (y2 <= py < y1):
                    nodes.append(x1 + (py - y1) * (x2 - x1) / (y2 - y1))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                self._span(yy, int(nodes[i] * s), int(nodes[i + 1] * s), color)

    def line(self, p1, p2, width, color):
        """Thick line: stamp circles along the segment."""
        dist = math.hypot(p2[0] - p1[0], p2[1] - p1[1])
        steps = max(1, int(dist / max(2.0, width / 3)))
        for i in range(steps + 1):
            t = i / steps
            self.circle(p1[0] + (p2[0] - p1[0]) * t,
                        p1[1] + (p2[1] - p1[1]) * t, width / 2, color)

    def polyline(self, points, width, color):
        for a, b in zip(points, points[1:]):
            self.line(a, b, width, color)

    def outlined_ellipse(self, cx, cy, rx, ry, fill, outline=INK, ow=7):
        self.ellipse(cx, cy, rx + ow, ry + ow, outline)
        self.ellipse(cx, cy, rx, ry, fill)

    def outlined_rrect(self, x, y, w, h, r, fill, outline=INK, ow=7):
        self.rrect(x - ow, y - ow, w + 2 * ow, h + 2 * ow, r + ow, outline)
        self.rrect(x, y, w, h, r, fill)

    def cloud(self, cx, cy, scale=1.0):
        """A fluff cluster: shaded base circles, white tops."""
        puffs = [(-46, 10, 34), (-16, -12, 42), (20, -16, 46),
                 (52, 8, 34), (2, 14, 44), (-34, -20, 30), (38, -26, 30)]
        for dx, dy, r in puffs:
            self.circle(cx + dx * scale, cy + (dy + 9) * scale, r * scale, FLUFF_SHADE)
        for dx, dy, r in puffs:
            self.circle(cx + dx * scale, cy + dy * scale, r * scale, FLUFF)


# 5x7 bitmap letters, only what the speech bubble needs.
FONT = {
    "I": ["01110", "00100", "00100", "00100", "00100", "00100", "01110"],
    "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    "W": ["10001", "10001", "10001", "10101", "10101", "11011", "10001"],
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "L": ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
    "K": ["10001", "10010", "10100", "11000", "10100", "10010", "10001"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "H": ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    ".": ["00000", "00000", "00000", "00000", "00000", "01100", "01100"],
    " ": ["00000"] * 7,
}


def draw_text(c, text, cx, y, scale, color):
    """Centred bitmap text; scale = pixels per font cell."""
    width = len(text) * 6 * scale - scale
    x = cx - width / 2
    for ch in text:
        glyph = FONT[ch]
        for row, bits in enumerate(glyph):
            for col, bit in enumerate(bits):
                if bit == "1":
                    c.rect(x + col * scale, y + row * scale, scale, scale, color)
        x += 6 * scale


def spring(c, x, y, height, lean):
    """One exposed cushion spring: grey zigzag coil."""
    pts = []
    turns = 6
    for i in range(turns + 1):
        pts.append((x + lean * i / turns + (16 if i % 2 else -16),
                    y - height * i / turns))
    c.polyline(pts, 9, INK)
    c.polyline(pts, 5, GREY)


def draw(c):
    # ---- room -------------------------------------------------------
    c.rect(0, 0, SIZE, 800, WALL)
    c.rect(0, 780, SIZE, 24, WALL_DARK)              # skirting
    c.rect(0, 800, SIZE, SIZE - 800, FLOOR)
    for x in range(60, SIZE, 150):                   # floorboards
        c.line((x, 804), (x - 40, SIZE), 5, FLOOR_LINE)
    c.ellipse(512, 950, 430, 78, RUG)                # rug under sofa
    c.ellipse(512, 950, 380, 60, (168, 78, 70))

    # Tilted picture frame, knocked askew by the explosion.
    c.poly([(78, 96), (268, 66), (292, 224), (102, 254)], INK)
    c.poly([(92, 104), (258, 78), (278, 212), (112, 238)], (250, 240, 214))
    c.circle(150, 140, 26, GOLD)                     # tiny dog portrait
    c.ellipse(150, 196, 44, 30, GOLD)
    c.poly([(122, 118), (108, 162), (134, 150)], GOLD_DARK)
    c.poly([(178, 118), (192, 162), (166, 150)], GOLD_DARK)

    # ---- sofa -------------------------------------------------------
    c.outlined_rrect(104, 296, 816, 440, 72, SOFA)   # back
    for bx in (250, 512, 774):                       # tufting buttons
        for by in (400, 520):
            c.circle(bx, by, 10, SOFA_DARK)
    c.outlined_rrect(52, 468, 176, 348, 64, SOFA)    # arms
    c.outlined_rrect(796, 468, 176, 348, 64, SOFA)
    c.ellipse(140, 478, 88, 34, SOFA_LIGHT)
    c.ellipse(884, 478, 88, 34, SOFA_LIGHT)
    c.outlined_rrect(196, 636, 632, 196, 40, SOFA_DARK)   # seat base
    c.outlined_rrect(206, 618, 196, 128, 34, SOFA_LIGHT)  # side cushions
    c.outlined_rrect(622, 618, 196, 128, 34, SOFA_LIGHT)
    c.line((226, 682), (382, 682), 6, SOFA_DARK)     # cushion seams
    c.line((642, 682), (798, 682), 6, SOFA_DARK)

    # The exploded middle cushion: dark torn hole, flaps, springs.
    c.ellipse(512, 712, 228, 122, INK)
    c.ellipse(512, 712, 216, 112, HOLE)
    flaps = [
        [(336, 668), (206, 588), (356, 584)],        # left flap up
        [(688, 668), (822, 582), (672, 580)],        # right flap up
        [(372, 806), (262, 892), (472, 846)],        # front-left flap
        [(656, 806), (766, 886), (556, 848)],        # front-right flap
    ]
    for flap in flaps:
        c.poly(flap, SOFA_LIGHT)
        c.polyline(flap + [flap[0]], 7, INK)
    # Springs spring out clear of the dog's silhouette so they read.
    spring(c, 296, 736, 176, -52)
    spring(c, 730, 740, 188, 58)
    spring(c, 388, 828, 96, -34)

    # ---- dog, planted proudly in the wreckage -----------------------
    # Tail curling out to the right, tip dusted with fluff.
    tail = [(636, 796), (748, 836), (836, 792), (862, 700)]
    c.polyline(tail, 68, INK)
    c.polyline(tail, 52, GOLD)
    c.circle(862, 700, 26, CREAM)

    c.outlined_ellipse(512, 652, 196, 238, GOLD)     # body
    c.ellipse(512, 716, 118, 156, CREAM)             # chest / belly
    c.outlined_ellipse(356, 806, 86, 62, GOLD)       # haunches
    c.outlined_ellipse(668, 806, 86, 62, GOLD)
    for leg_x in (420, 548):                         # front legs, ramrod
        c.outlined_rrect(leg_x, 636, 56, 226, 26, GOLD)
    # Paws are drawn later, on top of the fluff ring he is sitting in.

    # Ears first, then the great calm head.
    c.outlined_ellipse(348, 386, 72, 158, GOLD_DARK)
    c.outlined_ellipse(676, 386, 72, 158, GOLD_DARK)
    c.ellipse(356, 420, 40, 104, (172, 102, 30))
    c.ellipse(668, 420, 40, 104, (172, 102, 30))
    c.outlined_ellipse(512, 348, 192, 172, GOLD)
    c.ellipse(512, 268, 150, 84, (240, 180, 84))     # forehead sheen

    # Muzzle, nose, and the faintest smug smirk.
    c.outlined_ellipse(512, 440, 112, 80, CREAM, ow=5)
    c.outlined_ellipse(512, 406, 44, 30, INK, ow=4)
    c.ellipse(496, 394, 14, 8, WHITE)                # nose shine
    c.line((512, 434), (512, 462), 7, INK)
    smirk = [(512, 462), (548, 478), (592, 468), (610, 448)]
    c.polyline(smirk, 8, INK)
    c.line((512, 462), (484, 474), 8, INK)           # flat other side
    for fx, fy in [(428, 448), (452, 464), (596, 440)]:   # freckles
        c.circle(fx, fy, 5, GOLD_DARK)

    # Half-lidded side-eye: pupils slid left, lids heavy, one brow up.
    for eye_x in (438, 586):
        c.outlined_ellipse(eye_x, 336, 34, 30, WHITE, ow=5)
        c.circle(eye_x - 13, 342, 15, INK)           # pupil, looking away
        c.circle(eye_x - 18, 336, 5, WHITE)
        c.ellipse(eye_x, 314, 38, 20, GOLD)          # heavy lid
        c.line((eye_x - 36, 326), (eye_x + 36, 326), 8, INK)  # lid line
    c.polyline([(398, 272), (438, 252), (480, 266)], 11, INK)  # raised brow
    c.line((548, 282), (626, 282), 11, INK)          # flat brow

    # ---- fluff: everywhere the cushion used to be -------------------
    c.cloud(140, 452, 1.05)                          # on both sofa arms
    c.cloud(884, 452, 1.05)
    c.cloud(252, 330, 0.8)                           # sofa-back corners
    c.cloud(776, 330, 0.8)
    c.cloud(318, 826, 1.0)                           # ring around the dog
    c.cloud(706, 830, 1.0)
    c.cloud(512, 904, 1.05)
    c.cloud(170, 918, 1.5)                           # floor drifts
    c.cloud(908, 930, 1.3)
    c.cloud(512, 972, 1.0)
    for paw_x in (448, 576):                         # paws planted in fluff
        c.outlined_ellipse(paw_x, 880, 58, 27, GOLD)
        for toe in (-20, 0, 20):
            c.line((paw_x + toe, 866), (paw_x + toe, 886), 5, INK)
    for px, py, ps in [(238, 512, 0.42), (800, 520, 0.46), (300, 238, 0.38),
                       (724, 226, 0.4), (150, 640, 0.5), (880, 648, 0.5)]:
        c.cloud(px, py, ps)                          # still airborne
    c.cloud(512, 168, 0.72)                          # fluff hat, worn proudly
    c.cloud(556, 392, 0.22)                          # one tuft on the nose

    # Chewed remote on the rug, bite taken out of the corner.
    c.poly([(648, 924), (768, 890), (798, 962), (678, 996)], INK)
    c.poly([(658, 928), (760, 898), (786, 956), (684, 986)], (58, 62, 72))
    for bx, by in [(692, 934), (726, 924), (706, 958), (740, 948)]:
        c.circle(bx, by, 9, (200, 70, 60) if bx == 692 else GREY)
    for bx, by in [(772, 902), (788, 924), (796, 948)]:   # bite notches
        c.circle(bx, by, 16, RUG)

    # ---- speech bubble: the denial ----------------------------------
    c.poly([(668, 168), (612, 238), (716, 182)], WHITE)   # tail
    c.polyline([(668, 168), (612, 238)], 7, INK)
    c.polyline([(612, 238), (716, 182)], 7, INK)
    c.outlined_rrect(596, 36, 404, 148, 44, WHITE, ow=7)
    draw_text(c, "IT WAS", 798, 60, 6, INK)
    draw_text(c, "LIKE THAT.", 798, 116, 6, INK)


def write_png(c, path):
    """Box-downsample SSxSS blocks and write an RGB PNG (stdlib only)."""
    s, w, out = c.ss, c.w, c.size
    raw = bytearray()
    for y in range(out):
        raw.append(0)                                # filter: none
        for x in range(out):
            r = g = b = 0
            for dy in range(s):
                base = ((y * s + dy) * w + x * s) * 3
                for dx in range(s):
                    i = base + dx * 3
                    r += c.buf[i]
                    g += c.buf[i + 1]
                    b += c.buf[i + 2]
            n = s * s
            raw += bytes((r // n, g // n, b // n))

    def chunk(kind, data):
        return (struct.pack(">I", len(data)) + kind + data
                + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", out, out, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)
    return len(png)


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    canvas = Canvas(SIZE, SS)
    draw(canvas)
    path = os.path.join(out_dir, "entry.png")
    size = write_png(canvas, path)
    print(f"wrote {path}: {SIZE}x{SIZE}, {size} bytes")


if __name__ == "__main__":
    main()
