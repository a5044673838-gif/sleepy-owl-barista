#!/usr/bin/env python3
"""Sleepy owl barista pouring a crooked heart latte. Deterministic PIL art."""
import math
import os
from PIL import Image, ImageDraw

S = 2  # supersample
W = 1024 * S

def sc(v):
    return v * S

def ellipse(d, box, **kw):
    d.ellipse([sc(box[0]), sc(box[1]), sc(box[2]), sc(box[3])], **kw)

def rounded(d, box, r, **kw):
    d.rounded_rectangle([sc(box[0]), sc(box[1]), sc(box[2]), sc(box[3])], radius=sc(r), **kw)

def poly(d, pts, **kw):
    d.polygon([(sc(x), sc(y)) for x, y in pts], **kw)

def line(d, pts, width=4, **kw):
    d.line([(sc(x), sc(y)) for x, y in pts], width=int(sc(width)), joint="curve", **kw)

def heart_points(cx, cy, size, crooked=0.0):
    pts = []
    for i in range(121):
        t = 2 * math.pi * i / 120
        x = 16 * math.sin(t) ** 3
        y = 13 * math.cos(t) - 5 * math.cos(2*t) - 2 * math.cos(3*t) - math.cos(4*t)
        # crooked: right lobe smaller + droops lower, whole heart leans
        lean = crooked * (y / 17.0)
        xscale = 0.72 if x > 0 else 1.05
        droop = size * 0.30 * max(0.0, x) / 16.0
        pts.append((cx + size * x * xscale / 17.0 + lean * size * 0.30,
                    cy - size * y / 17.0 + droop))
    return pts

def main():
    img = Image.new("RGB", (W, W), (58, 38, 34))
    d = ImageDraw.Draw(img, "RGBA")

    # warm cafe background: wall gradient bands
    for y in range(1024):
        t = y / 1024
        r = int(92 + 40 * t); g = int(58 + 22 * t); b = int(46 + 12 * t)
        d.line([(0, sc(y)), (W, sc(y))], fill=(r, g, b))
    # soft warm glow top right (kept subtle)
    ellipse(d, (760, -220, 1140, 160), fill=(255, 196, 110, 38))
    ellipse(d, (820, -160, 1080, 100), fill=(255, 220, 150, 34))
    # hanging lamps
    for lx in (170, 850):
        line(d, [(lx, 0), (lx, 92)], width=5, fill=(40, 26, 22))
        poly(d, [(lx-58, 150), (lx+58, 150), (lx+26, 92), (lx-26, 92)], fill=(214, 120, 64))
        ellipse(d, (lx-20, 138, lx+20, 172), fill=(255, 226, 150))
        ellipse(d, (lx-90, 120, lx+90, 260), fill=(255, 205, 120, 45))
    # shelf with cups left top
    rounded(d, (52, 238, 330, 256), 8, fill=(74, 46, 34))
    for i, cx in enumerate((100, 170, 240)):
        col = [(196, 84, 70), (84, 140, 150), (222, 178, 92)][i]
        poly(d, [(cx-24, 198), (cx+24, 198), (cx+18, 240), (cx-18, 240)], fill=col)
        d.arc([sc(cx+14), sc(204), sc(cx+42), sc(234)], start=270, end=90, fill=col, width=int(sc(7)))
        ellipse(d, (cx-24, 192, cx+24, 206), fill=(92, 54, 34))

    # counter
    rounded(d, (-20, 782, 1044, 1044), 18, fill=(96, 60, 40))
    rounded(d, (-20, 782, 1044, 824), 14, fill=(150, 98, 62))
    line(d, [(0, 824), (1024, 824)], width=4, fill=(70, 42, 28))
    # counter front: wood planks + a crooked chalk heart doodle
    for px in range(90, 1024, 128):
        line(d, [(px, 838), (px, 1010)], width=4, fill=(78, 48, 32))
    rounded(d, (392, 862, 632, 982), 14, fill=(52, 62, 58), outline=(150, 98, 62), width=int(sc(6)))
    chalk = heart_points(512, 928, 52, crooked=1.0)
    line(d, chalk + [chalk[0]], width=6, fill=(240, 238, 220, 220))
    for jx, jc in [(120, (196, 84, 70)), (180, (84, 140, 150)), (836, (222, 178, 92)), (896, (120, 160, 110))]:
        rounded(d, (jx-22, 884, jx+22, 962), 10, fill=jc)
        rounded(d, (jx-24, 868, jx+24, 888), 6, fill=(74, 46, 34))

    # ---- owl body (center-left, big & round) ----
    # tail / feet shadow
    ellipse(d, (210, 748, 620, 820), fill=(0, 0, 0, 70))
    # body
    ellipse(d, (205, 300, 625, 800), fill=(146, 102, 72))
    ellipse(d, (205, 300, 625, 800), outline=(96, 64, 42), width=int(sc(6)))
    # belly
    ellipse(d, (292, 500, 540, 786), fill=(238, 214, 178))
    # belly speckles
    for (x, y) in [(350, 620), (420, 660), (480, 615), (385, 710), (465, 715)]:
        ellipse(d, (x-12, y-7, x+12, y+7), fill=(206, 170, 128))

    # ruffled feather tufts on head (zigzag spikes)
    tufts = [(250, 345), (285, 272), (330, 338), (365, 258), (415, 330),
             (455, 252), (500, 332), (540, 272), (575, 348)]
    poly(d, tufts + [(575, 380), (250, 380)], fill=(146, 102, 72))
    # stray ruffled feathers sticking sideways
    for pts in [[(232, 430), (168, 405), (238, 472)],
                [(600, 420), (668, 392), (596, 468)],
                [(246, 520), (182, 512), (248, 560)]]:
        poly(d, pts, fill=(128, 88, 60))

    # face disc
    ellipse(d, (262, 322, 568, 560), fill=(242, 220, 186))
    # eye patches
    ellipse(d, (292, 362, 412, 482), fill=(250, 236, 204))
    ellipse(d, (418, 362, 538, 482), fill=(250, 236, 204))

    # left eye: open, looking down-right at mug
    ellipse(d, (322, 392, 386, 462), fill=(42, 30, 26))
    ellipse(d, (352, 402, 372, 424), fill=(255, 255, 255))
    ellipse(d, (332, 432, 344, 444), fill=(255, 255, 255, 200))
    # right eye: half-closed, droopy lid
    ellipse(d, (448, 398, 512, 458), fill=(42, 30, 26))
    ellipse(d, (478, 406, 494, 424), fill=(255, 255, 255))
    # heavy lid covering top 60%
    d.pieslice([sc(440), sc(384), sc(520), sc(472)], start=180, end=360, fill=(176, 130, 92))
    rounded(d, (440, 416, 520, 440), 10, fill=(176, 130, 92))
    line(d, [(444, 438), (516, 434)], width=7, fill=(96, 64, 42))
    # droopy lashes on the half-closed eye
    for (lx, ly) in [(462, 440), (482, 442), (502, 440)]:
        line(d, [(lx, ly), (lx-4, ly+14)], width=5, fill=(96, 64, 42))
    # sleepy brow lines
    line(d, [(308, 376), (392, 364)], width=8, fill=(120, 84, 56))
    line(d, [(438, 368), (522, 380)], width=8, fill=(120, 84, 56))
    # under-eye tired arcs
    d.arc([sc(322), sc(448), sc(390), sc(492)], start=20, end=160, fill=(196, 156, 116), width=int(sc(5)))
    d.arc([sc(450), sc(446), sc(514), sc(488)], start=20, end=160, fill=(196, 156, 116), width=int(sc(5)))

    # blush
    ellipse(d, (282, 472, 346, 506), fill=(240, 150, 130, 150))
    ellipse(d, (492, 472, 554, 506), fill=(240, 150, 130, 150))

    # beak: small, slightly open yawn-ish
    poly(d, [(392, 470), (440, 470), (416, 506)], fill=(232, 150, 62))
    poly(d, [(398, 492), (434, 492), (416, 516)], fill=(196, 110, 48))

    # ---- apron ----
    poly(d, [(318, 540), (512, 540), (548, 790), (282, 790)], fill=(74, 118, 110))
    poly(d, [(318, 540), (512, 540), (548, 790), (282, 790)], outline=(48, 82, 76))
    # neck strap + waist tie
    line(d, [(330, 542), (360, 492)], width=14, fill=(74, 118, 110))
    line(d, [(500, 542), (472, 492)], width=14, fill=(74, 118, 110))
    rounded(d, (300, 618, 532, 648), 12, fill=(52, 92, 86))
    # apron pocket with tiny spoon
    rounded(d, (372, 676, 462, 756), 12, fill=(62, 102, 96), outline=(40, 72, 66), width=int(sc(4)))
    line(d, [(438, 700), (452, 656)], width=7, fill=(210, 214, 220))
    ellipse(d, (440, 640, 466, 668), fill=(220, 224, 230))

    # left wing resting on counter (sleepy slump)
    ellipse(d, (196, 560, 316, 760), fill=(128, 88, 60))
    for i in range(3):
        d.arc([sc(216+i*8), sc(610+i*36), sc(306), sc(700+i*36)], start=300, end=90,
              fill=(102, 68, 44), width=int(sc(5)))

    # ---- mug on counter (right) ----
    ellipse(d, (668, 756, 946, 806), fill=(0, 0, 0, 70))  # shadow
    ellipse(d, (680, 764, 934, 800), fill=(232, 222, 208))  # saucer
    # handle (attached flush to mug wall)
    d.arc([sc(838), sc(606), sc(950), sc(730)], start=270, end=90, fill=(196, 84, 70), width=int(sc(28)))
    # mug body
    poly(d, [(672, 592), (884, 592), (862, 768), (694, 768)], fill=(214, 96, 78))
    rounded(d, (672, 584, 884, 624), 18, fill=(228, 112, 92))
    # coffee surface (ellipse, seen from slightly above)
    ellipse(d, (684, 578, 872, 640), fill=(92, 54, 34))
    ellipse(d, (684, 578, 872, 640), outline=(250, 240, 226), width=int(sc(6)))
    # crooked heart latte art (squashed to surface ellipse)
    heart = heart_points(770, 608, 66, crooked=1.0)
    squashed = [(x, 608 + (y - 608) * 0.52) for x, y in heart]
    poly(d, squashed, fill=(250, 238, 218))
    # stray milk blob beside heart = extra crooked
    ellipse(d, (838, 612, 858, 624), fill=(250, 238, 218))

    # ---- right wing holding pitcher, pouring ----
    # wing reaching right
    poly(d, [(540, 580), (690, 500), (726, 548), (580, 664)], fill=(128, 88, 60))
    for i in range(3):
        line(d, [(580+i*36, 620-i*22), (660+i*30, 548-i*18)], width=5, fill=(102, 68, 44))
    # wing tip behind pitcher (grip suggested, spout stays visible)
    ellipse(d, (656, 506, 716, 556), fill=(128, 88, 60))
    # milk pitcher tilted toward the mug, spout low-left over the coffee
    poly(d, [(676, 438), (786, 412), (800, 516), (706, 548)], fill=(206, 212, 220))
    poly(d, [(676, 438), (786, 412), (800, 516), (706, 548)], outline=(140, 148, 160))
    # spout: pointed lip at lower-left, tip above the mug surface
    poly(d, [(690, 488), (638, 540), (706, 542)], fill=(222, 228, 236))
    poly(d, [(690, 488), (638, 540), (706, 542)], outline=(140, 148, 160))
    # pitcher opening + milk surface, sloshing toward spout
    ellipse(d, (668, 410, 792, 454), fill=(160, 168, 180))
    ellipse(d, (680, 418, 780, 448), fill=(252, 248, 240))
    # pitcher handle
    d.arc([sc(784), sc(428), sc(852), sc(520)], start=270, end=90, fill=(160, 168, 180), width=int(sc(14)))

    # milk stream: from spout tip down into mug, wobbly sleepy arc
    stream = [(648, 540), (672, 562), (716, 582), (756, 596)]
    line(d, stream, width=11, fill=(252, 248, 240))
    line(d, stream, width=5, fill=(255, 255, 255))
    ellipse(d, (750, 586, 782, 602), fill=(252, 248, 240))

    # sleepy Zzz bubbles (shapes, no text font dependency: draw Z with lines)
    for (zx, zy, zs, alpha) in [(596, 300, 26, 230), (648, 238, 36, 200), (712, 162, 48, 170)]:
        col = (220, 232, 255, alpha)
        line(d, [(zx, zy), (zx+zs, zy)], width=7, fill=col)
        line(d, [(zx+zs, zy), (zx, zy+zs)], width=7, fill=col)
        line(d, [(zx, zy+zs), (zx+zs, zy+zs)], width=7, fill=col)

    # feet on counter edge
    for fx in (340, 470):
        for toe in (-22, 0, 22):
            ellipse(d, (fx+toe-13, 786, fx+toe+13, 812), fill=(232, 150, 62))

    img = img.resize((1024, 1024), Image.LANCZOS)
    os.makedirs("/output", exist_ok=True)
    img.save("/output/entry.png", format="PNG", optimize=True)

if __name__ == "__main__":
    main()
