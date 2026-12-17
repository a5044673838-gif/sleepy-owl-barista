#!/usr/bin/env python3
"""Sleepy owl barista pouring a crooked heart latte.

Pure Python standard library only: a tiny span-fill raster canvas drawn at
2x supersampling, box-downscaled, and encoded as PNG with zlib + struct.
No third-party imports, no external assets, fully deterministic.
"""
import math
import os
import struct
import zlib

SS = 2                 # supersample factor
OUT = 1024             # final image is OUT x OUT
W = OUT * SS           # internal canvas size


class Canvas:
    """RGB canvas backed by a bytearray; shapes fill horizontal spans."""

    def __init__(self, w, h, color):
        self.w = w
        self.h = h
        self.buf = bytearray(bytes(color) * (w * h))
        self._cache = {}

    def _cb(self, color):
        b = self._cache.get(color)
        if b is None:
            b = bytes(color)
            self._cache[color] = b
        return b

    def span(self, y, x0, x1, color):
        """Fill pixels [x0, x1) on row y (internal coordinates)."""
        if y < 0 or y >= self.h:
            return
        if x0 < 0:
            x0 = 0
        if x1 > self.w:
            x1 = self.w
        if x1 <= x0:
            return
        i = (y * self.w + x0) * 3
        self.buf[i:i + (x1 - x0) * 3] = self._cb(color) * (x1 - x0)

    # -- shape helpers; coordinates below are in 1024-space floats --

    def rect(self, x0, y0, x1, y1, color):
        xa, xb = int(round(x0 * SS)), int(round(x1 * SS))
        for y in range(int(round(y0 * SS)), int(round(y1 * SS))):
            self.span(y, xa, xb, color)

    def ellipse(self, cx, cy, rx, ry, color):
        cyi, ryi, rxi = cy * SS, ry * SS, rx * SS
        for y in range(int(math.floor(cyi - ryi)), int(math.ceil(cyi + ryi))):
            t = (y + 0.5 - cyi) / ryi
            if -1.0 < t < 1.0:
                dx = rxi * math.sqrt(1.0 - t * t)
                self.span(y, int(round(cx * SS - dx)),
                          int(round(cx * SS + dx)), color)

    def ellipse_box(self, x0, y0, x1, y1, color):
        self.ellipse((x0 + x1) / 2, (y0 + y1) / 2,
                     (x1 - x0) / 2, (y1 - y0) / 2, color)

    def circle(self, cx, cy, r, color):
        self.ellipse(cx, cy, r, r, color)

    def half_ellipse_top(self, cx, cy, rx, ry, color):
        """Top half of an ellipse (a droopy eyelid)."""
        cyi, ryi, rxi = cy * SS, ry * SS, rx * SS
        for y in range(int(math.floor(cyi - ryi)), int(math.ceil(cyi))):
            t = (y + 0.5 - cyi) / ryi
            if -1.0 < t < 0.0:
                dx = rxi * math.sqrt(1.0 - t * t)
                self.span(y, int(round(cx * SS - dx)),
                          int(round(cx * SS + dx)), color)

    def polygon(self, pts, color):
        sp = [(x * SS, y * SS) for x, y in pts]
        ys = [p[1] for p in sp]
        n = len(sp)
        for y in range(int(math.floor(min(ys))), int(math.ceil(max(ys)))):
            yc = y + 0.5
            xs = []
            for i in range(n):
                x0, y0 = sp[i]
                x1, y1 = sp[(i + 1) % n]
                if (y0 <= yc < y1) or (y1 <= yc < y0):
                    xs.append(x0 + (yc - y0) * (x1 - x0) / (y1 - y0))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self.span(y, int(round(xs[i])), int(round(xs[i + 1])), color)

    def line(self, pts, width, color):
        """Thick polyline: stamp filled circles along each segment."""
        r = width / 2
        step = max(1.0, width / 3)
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            dist = math.hypot(x1 - x0, y1 - y0)
            steps = max(1, int(dist / step))
            for i in range(steps + 1):
                t = i / steps
                self.circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, r, color)

    def arc(self, cx, cy, rx, ry, start_deg, end_deg, width, color):
        """Elliptical arc; angles in degrees, clockwise (y grows downward)."""
        sweep = end_deg - start_deg
        steps = max(8, int(abs(sweep) / 3))
        pts = []
        for i in range(steps + 1):
            a = math.radians(start_deg + sweep * i / steps)
            pts.append((cx + rx * math.cos(a), cy + ry * math.sin(a)))
        self.line(pts, width, color)

    def ellipse_outline(self, cx, cy, rx, ry, width, color):
        self.arc(cx, cy, rx, ry, 0, 360, width, color)

    def rounded(self, x0, y0, x1, y1, r, color):
        r = min(r, (x1 - x0) / 2, (y1 - y0) / 2)
        self.rect(x0 + r, y0, x1 - r, y1, color)
        self.rect(x0, y0 + r, x1, y1 - r, color)
        for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                       (x0 + r, y1 - r), (x1 - r, y1 - r)):
            self.circle(cx, cy, r, color)


def heart_points(cx, cy, size, crooked=0.0):
    pts = []
    for i in range(121):
        t = 2 * math.pi * i / 120
        x = 16 * math.sin(t) ** 3
        y = (13 * math.cos(t) - 5 * math.cos(2 * t)
             - 2 * math.cos(3 * t) - math.cos(4 * t))
        lean = crooked * (y / 17.0)
        xscale = 0.62 if x > 0 else 1.08      # right lobe much smaller
        droop = size * 0.44 * max(0.0, x) / 16.0   # ... and drooping low
        pts.append((cx + size * x * xscale / 17.0 + lean * size * 0.30,
                    cy - size * y / 17.0 + droop))
    return pts


def draw():
    c = Canvas(W, W, (58, 38, 34))

    # warm cafe wall: vertical gradient
    for y in range(1024):
        t = y / 1024
        c.rect(0, y, 1024, y + 1,
               (int(92 + 40 * t), int(58 + 22 * t), int(46 + 12 * t)))
    # soft warm glow, top right: stepped rings fake a radial falloff
    for rx, ry, col in [(230, 230, (104, 68, 48)), (185, 185, (114, 74, 50)),
                        (140, 140, (126, 84, 54)), (95, 95, (140, 94, 58))]:
        c.ellipse(950, -40, rx, ry, col)

    # bunting strung across the top of the cafe
    flag_cols = [(196, 84, 70), (222, 178, 92), (84, 140, 150),
                 (120, 160, 110), (214, 120, 64)]
    rope = [(x, 26 + 34 * math.sin(math.pi * x / 1024)) for x in range(0, 1025, 64)]
    c.line(rope, 4, (52, 34, 28))
    for i, fx in enumerate(range(56, 1000, 84)):
        fy = 26 + 34 * math.sin(math.pi * fx / 1024)
        c.polygon([(fx - 26, fy), (fx + 26, fy), (fx, fy + 52)],
                  flag_cols[i % len(flag_cols)])

    # hanging lamps
    for lx in (170, 850):
        c.line([(lx, 0), (lx, 92)], 5, (40, 26, 22))
        for rx, ry, col in [(96, 76, (110, 72, 48)), (74, 58, (122, 80, 52)),
                            (52, 42, (136, 90, 56))]:      # glow halo rings
            c.ellipse(lx, 186, rx, ry, col)
        c.polygon([(lx - 58, 150), (lx + 58, 150),
                   (lx + 26, 92), (lx - 26, 92)], (214, 120, 64))
        c.ellipse_box(lx - 20, 138, lx + 20, 172, (255, 226, 150))

    # shelf with small cups, top left
    c.rounded(52, 238, 330, 256, 8, (74, 46, 34))
    for i, cx in enumerate((100, 170, 240)):
        col = [(196, 84, 70), (84, 140, 150), (222, 178, 92)][i]
        c.arc(cx + 28, 219, 14, 15, -90, 90, 7, col)       # handle
        c.polygon([(cx - 24, 198), (cx + 24, 198),
                   (cx + 18, 240), (cx - 18, 240)], col)
        c.ellipse_box(cx - 24, 192, cx + 24, 206, (92, 54, 34))

    # counter
    c.rounded(-20, 782, 1044, 1044, 18, (96, 60, 40))
    c.rounded(-20, 782, 1044, 824, 14, (150, 98, 62))
    c.line([(0, 824), (1024, 824)], 4, (70, 42, 28))
    for px in range(90, 1024, 128):                        # wood planks
        c.line([(px, 838), (px, 1010)], 4, (78, 48, 32))
    # chalkboard with a crooked chalk heart doodle
    c.rounded(392, 862, 632, 982, 14, (150, 98, 62))
    c.rounded(398, 868, 626, 976, 10, (52, 62, 58))
    chalk = heart_points(512, 928, 52, crooked=1.0)
    c.line(chalk + [chalk[0]], 6, (240, 238, 220))
    for jx, jc in [(120, (196, 84, 70)), (180, (84, 140, 150)),
                   (836, (222, 178, 92)), (896, (120, 160, 110))]:
        c.rounded(jx - 22, 884, jx + 22, 962, 10, jc)      # jars
        c.rounded(jx - 24, 868, jx + 24, 888, 6, (74, 46, 34))

    # ---- owl body (center-left, big and round) ----
    c.ellipse_box(210, 748, 620, 820, (82, 54, 38))        # shadow
    c.ellipse_box(205, 300, 625, 800, (146, 102, 72))      # body
    c.ellipse_outline(415, 550, 210, 250, 6, (96, 64, 42))
    c.ellipse_box(292, 500, 540, 786, (238, 214, 178))     # belly
    for x, y in [(350, 620), (420, 660), (480, 615), (385, 710), (465, 715)]:
        c.ellipse_box(x - 12, y - 7, x + 12, y + 7, (206, 170, 128))

    # ruffled feather tufts on the head
    tufts = [(250, 345), (285, 272), (330, 338), (365, 258), (415, 330),
             (455, 252), (500, 332), (540, 272), (575, 348)]
    c.polygon(tufts + [(575, 380), (250, 380)], (146, 102, 72))
    for pts in [[(232, 430), (168, 405), (238, 472)],
                [(600, 420), (668, 392), (596, 468)],
                [(246, 520), (182, 512), (248, 560)]]:
        c.polygon(pts, (128, 88, 60))                      # stray feathers

    # face disc and eye patches
    c.ellipse_box(262, 322, 568, 560, (242, 220, 186))
    c.ellipse_box(292, 362, 412, 482, (250, 236, 204))
    c.ellipse_box(418, 362, 538, 482, (250, 236, 204))

    # left eye: open, looking down-right at the mug
    c.ellipse_box(322, 392, 386, 462, (42, 30, 26))
    c.ellipse_box(352, 402, 372, 424, (255, 255, 255))
    c.ellipse_box(332, 432, 344, 444, (255, 255, 255))
    # right eye: half-closed under a heavy lid
    c.ellipse_box(448, 398, 512, 458, (42, 30, 26))
    c.ellipse_box(478, 406, 494, 424, (255, 255, 255))
    c.half_ellipse_top(480, 428, 40, 44, (176, 130, 92))
    c.rounded(440, 416, 520, 440, 10, (176, 130, 92))
    c.line([(444, 438), (516, 434)], 7, (96, 64, 42))
    for lx, ly in [(462, 440), (482, 442), (502, 440)]:    # droopy lashes
        c.line([(lx, ly), (lx - 4, ly + 14)], 5, (96, 64, 42))
    # sleepy brows and tired under-eye arcs
    c.line([(308, 376), (392, 364)], 8, (120, 84, 56))
    c.line([(438, 368), (522, 380)], 8, (120, 84, 56))
    c.arc(356, 470, 34, 22, 20, 160, 5, (196, 156, 116))
    c.arc(482, 467, 32, 21, 20, 160, 5, (196, 156, 116))

    # blush
    c.ellipse_box(282, 472, 346, 506, (246, 176, 152))
    c.ellipse_box(492, 472, 554, 506, (246, 176, 152))

    # beak, slightly open
    c.polygon([(392, 470), (440, 470), (416, 506)], (232, 150, 62))
    c.polygon([(398, 492), (434, 492), (416, 516)], (196, 110, 48))

    # ---- green apron ----
    c.polygon([(318, 540), (512, 540), (548, 790), (282, 790)], (74, 118, 110))
    c.line([(318, 540), (512, 540), (548, 790), (282, 790), (318, 540)],
           4, (48, 82, 76))
    c.line([(332, 544), (350, 500)], 14, (74, 118, 110))   # neck straps
    c.line([(498, 544), (482, 500)], 14, (74, 118, 110))
    c.rounded(300, 618, 532, 648, 12, (52, 92, 86))        # waist tie
    c.rounded(372, 676, 462, 756, 12, (40, 72, 66))        # pocket
    c.rounded(376, 680, 458, 752, 10, (62, 102, 96))
    c.polygon(heart_points(408, 716, 26, crooked=1.0), (250, 238, 218))
    c.line([(442, 712), (450, 682)], 7, (210, 214, 220))   # spoon in pocket
    c.ellipse_box(438, 658, 462, 684, (220, 224, 230))

    # left wing resting on the counter (sleepy slump)
    c.ellipse_box(196, 560, 316, 760, (128, 88, 60))
    for i in range(3):
        c.arc(256, 622 + i * 40, 40, 34, -55, 75, 5, (102, 68, 44))

    # ---- red mug on the counter (right) ----
    c.ellipse_box(668, 756, 946, 806, (82, 54, 38))        # shadow
    c.ellipse_box(680, 764, 934, 800, (232, 222, 208))     # saucer
    c.arc(894, 668, 56, 62, -90, 90, 28, (196, 84, 70))    # handle
    c.polygon([(672, 592), (884, 592), (862, 768), (694, 768)], (214, 96, 78))
    c.polygon([(696, 600), (724, 600), (716, 760), (700, 760)],
              (232, 128, 108))                             # glossy stripe
    emblem = heart_points(792, 692, 40, crooked=1.0)       # crooked emblem
    c.line(emblem + [emblem[0]], 7, (250, 238, 218))
    c.rounded(672, 584, 884, 624, 18, (228, 112, 92))
    # coffee surface, seen from slightly above
    c.ellipse_box(684, 578, 872, 640, (92, 54, 34))
    c.ellipse_outline(778, 609, 94, 31, 6, (250, 240, 226))
    # crooked heart latte art, squashed onto the surface
    heart = heart_points(770, 608, 66, crooked=1.0)
    c.polygon([(x, 608 + (y - 608) * 0.52) for x, y in heart],
              (250, 238, 218))
    c.ellipse_box(838, 612, 858, 624, (250, 238, 218))     # stray milk dot

    # ---- right wing holding the pitcher, pouring ----
    c.polygon([(540, 580), (690, 500), (726, 548), (580, 664)], (128, 88, 60))
    for i in range(3):
        c.line([(580 + i * 36, 620 - i * 22), (660 + i * 30, 548 - i * 18)],
               5, (102, 68, 44))
    c.ellipse_box(656, 506, 716, 556, (128, 88, 60))       # wing-tip grip
    # tilted milk pitcher, spout low-left over the coffee
    c.arc(798, 474, 36, 46, -90, 90, 14, (160, 168, 180))  # handle, attached
    c.polygon([(676, 438), (786, 412), (800, 516), (706, 548)],
              (206, 212, 220))
    c.polygon([(700, 446), (724, 440), (736, 532), (716, 540)],
              (232, 236, 242))                             # glossy stripe
    c.line([(676, 438), (786, 412), (800, 516), (706, 548), (676, 438)],
           4, (140, 148, 160))
    # spout: a lip flowing out of the pitcher wall, tip over the coffee
    c.polygon([(692, 470), (642, 536), (660, 548), (714, 544), (700, 500)],
              (222, 228, 236))
    c.line([(692, 470), (642, 536), (660, 548), (714, 544)],
           4, (140, 148, 160))
    c.ellipse_box(668, 410, 792, 454, (160, 168, 180))     # opening
    c.ellipse_box(680, 418, 780, 448, (252, 248, 240))     # milk surface

    # wobbly milk stream from spout tip into the mug
    stream = [(652, 542), (678, 564), (718, 584), (756, 596)]
    c.line(stream, 11, (252, 248, 240))
    c.line(stream, 5, (255, 255, 255))
    c.ellipse_box(750, 586, 782, 602, (252, 248, 240))

    # sleepy Zzz, drawn with lines (no font dependency)
    for zx, zy, zs in [(596, 300, 26), (648, 238, 36), (712, 162, 48)]:
        col = (220, 232, 255)
        c.line([(zx, zy), (zx + zs, zy)], 7, col)
        c.line([(zx + zs, zy), (zx, zy + zs)], 7, col)
        c.line([(zx, zy + zs), (zx + zs, zy + zs)], 7, col)

    # feet on the counter edge
    for fx in (340, 470):
        for toe in (-22, 0, 22):
            c.ellipse_box(fx + toe - 13, 786, fx + toe + 13, 812,
                          (232, 150, 62))
    return c


def downscale(canvas):
    """Box-downscale the 2x canvas to OUT x OUT RGB bytes."""
    src = canvas.buf
    row = W * 3
    out = bytearray(OUT * OUT * 3)
    for oy in range(OUT):
        r0 = src[2 * oy * row:(2 * oy + 1) * row]
        r1 = src[(2 * oy + 1) * row:(2 * oy + 2) * row]
        base = oy * OUT * 3
        for ch in range(3):
            a = r0[ch::6]
            b = r0[ch + 3::6]
            d = r1[ch::6]
            e = r1[ch + 3::6]
            out[base + ch:base + OUT * 3:3] = bytes(
                (p + q + r + s + 2) // 4 for p, q, r, s in zip(a, b, d, e))
    return bytes(out)


def png_bytes(rgb):
    """Encode OUT x OUT RGB bytes as a PNG (filter 0 rows)."""
    stride = OUT * 3
    raw = b"".join(b"\x00" + rgb[y * stride:(y + 1) * stride]
                   for y in range(OUT))

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", OUT, OUT, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def main():
    data = png_bytes(downscale(draw()))
    os.makedirs("/output", exist_ok=True)
    with open("/output/entry.png", "wb") as f:
        f.write(data)


if __name__ == "__main__":
    main()
