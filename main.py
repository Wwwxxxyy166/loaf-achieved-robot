#!/usr/bin/env python3
"""Loaf Achieved: a flour-dusted kitchen robot hoists its first sourdough.

Draws the whole scene programmatically with Pillow at 2x supersampling,
then downscales to exactly 1024x1024 and writes /output/entry.png.
"""
import math
import os
import random

from PIL import Image, ImageDraw, ImageFilter

random.seed(42)
S = 2  # supersample factor
W = H = 1024


def sc(v):
    return int(round(v * S))


def box(x0, y0, x1, y1):
    return [sc(x0), sc(y0), sc(x1), sc(y1)]


img = Image.new("RGB", (W * S, H * S), (250, 226, 188))
d = ImageDraw.Draw(img, "RGBA")
OUTLINE = (94, 58, 40, 255)


def rr(x0, y0, x1, y1, r, fill, outline=None, width=4):
    d.rounded_rectangle(box(x0, y0, x1, y1), radius=sc(r), fill=fill,
                        outline=outline, width=sc(width) if outline else 1)


def ell(x0, y0, x1, y1, fill, outline=None, width=4):
    d.ellipse(box(x0, y0, x1, y1), fill=fill, outline=outline,
              width=sc(width) if outline else 1)


def circ(cx, cy, r, fill, outline=None, width=4):
    ell(cx - r, cy - r, cx + r, cy + r, fill, outline, width)


def line(pts, fill, width=6):
    d.line([(sc(x), sc(y)) for x, y in pts], fill=fill, width=sc(width),
           joint="curve")


def poly(pts, fill, outline=None, width=4):
    p = [(sc(x), sc(y)) for x, y in pts]
    d.polygon(p, fill=fill)
    if outline:
        d.line(p + [p[0]], fill=outline, width=sc(width), joint="curve")


def arc(x0, y0, x1, y1, a0, a1, fill, width=6):
    d.arc(box(x0, y0, x1, y1), a0, a1, fill=fill, width=sc(width))


def soft_shadow(cx, cy, rx, ry, alpha=70):
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    ld.ellipse(box(cx - rx, cy - ry, cx + rx, cy + ry),
               fill=(80, 45, 25, alpha))
    img.paste(Image.alpha_composite(
        Image.new("RGBA", img.size, (0, 0, 0, 0)),
        layer.filter(ImageFilter.GaussianBlur(sc(14)))), (0, 0),
        layer.filter(ImageFilter.GaussianBlur(sc(14))))


# ---------------------------------------------------------------- background
# warm wall gradient, peachy at top to buttery cream near the counter
for y in range(H * S):
    t = y / (H * S)
    r = int(252 - 14 * t)
    g = int(224 - 34 * t)
    b = int(182 - 52 * t)
    d.line([(0, y), (W * S, y)], fill=(r, g, b, 255))

# subtle wall tiles (backsplash band behind the counter)
for tx in range(0, W, 86):
    for ty in range(560, 800, 60):
        shade = (246, 205, 160, 90) if ((tx // 86 + ty // 60) % 2) else (255, 232, 196, 90)
        rr(tx + 3, ty + 3, tx + 83, ty + 57, 8, shade)

# window, upper left, with morning light and curtains
rr(56, 62, 330, 372, 26, (146, 92, 58, 255))
rr(76, 82, 310, 352, 18, (255, 240, 196, 255))
rr(76, 82, 310, 240, 18, (186, 226, 232, 255))          # sky
circ(252, 140, 40, (255, 214, 110, 255))                # sun
circ(252, 140, 58, (255, 214, 110, 70))
for cx, cy, r in [(120, 140, 26), (152, 128, 32), (186, 142, 24)]:
    circ(cx, cy, r, (255, 252, 244, 235))               # cloud
poly([(76, 300), (150, 238), (226, 300), (310, 246), (310, 352), (76, 352)],
     (150, 196, 140, 255))                              # hills
line([(193, 82), (193, 352)], (146, 92, 58, 255), 12)   # mullions
line([(76, 217), (310, 217)], (146, 92, 58, 255), 12)
poly([(56, 62), (128, 62), (104, 250), (66, 372), (56, 372)],
     (232, 116, 92, 255), OUTLINE, 4)                   # curtains
poly([(330, 62), (262, 62), (288, 250), (322, 372), (330, 372)],
     (232, 116, 92, 255), OUTLINE, 4)
for cx in (92, 296):
    for cy in range(96, 350, 44):
        circ(cx, cy, 7, (255, 240, 210, 200))
rr(40, 366, 348, 392, 10, (170, 112, 70, 255), OUTLINE, 4)   # sill
# little potted herb on the sill
poly([(262, 366), (318, 366), (308, 322), (272, 322)], (206, 102, 72, 255), OUTLINE, 4)
for ang in (-50, -25, 0, 25, 50):
    ex = 290 + 34 * math.sin(math.radians(ang))
    ey = 322 - 44 * math.cos(math.radians(ang))
    line([(290, 326), (ex, ey)], (86, 150, 84, 255), 7)
    circ(ex, ey, 12, (110, 180, 102, 255))

# sunbeam slanting in from the window
beam = Image.new("RGBA", img.size, (0, 0, 0, 0))
bd = ImageDraw.Draw(beam)
bd.polygon([(sc(90), sc(360)), (sc(320), sc(360)),
            (sc(640), sc(820)), (sc(240), sc(820))],
           fill=(255, 224, 150, 52))
img.paste(beam.filter(ImageFilter.GaussianBlur(sc(18))), (0, 0),
          beam.filter(ImageFilter.GaussianBlur(sc(18))))
d = ImageDraw.Draw(img, "RGBA")

# shelf, upper right, with jars and a teapot
rr(676, 238, 986, 264, 10, (170, 112, 70, 255), OUTLINE, 4)
for bx in (706, 940):
    poly([(bx, 264), (bx + 26, 264), (bx, 306)], (146, 92, 58, 255))
jar_cols = [(238, 150, 110), (150, 196, 170), (244, 196, 110)]
for i, (jx, jc) in enumerate(zip((700, 786, 872), jar_cols)):
    rr(jx, 158, jx + 64, 238, 14, jc + (255,), OUTLINE, 4)
    rr(jx + 8, 140, jx + 56, 162, 8, (146, 92, 58, 255), OUTLINE, 4)
    rr(jx + 12, 188, jx + 52, 220, 6, (255, 248, 230, 220))
    circ(jx + 32, 204, 9, (206, 102, 72, 255))
# hanging utensils under the shelf
line([(700, 330), (970, 330)], (120, 78, 52, 255), 7)
for ux, kind in [(736, "ladle"), (816, "whisk"), (896, "spatula")]:
    line([(ux, 330), (ux, 362)], (120, 78, 52, 255), 6)
    if kind == "ladle":
        line([(ux, 362), (ux, 420)], (160, 164, 170, 255), 9)
        ell(ux - 26, 414, ux + 26, 462, (190, 196, 202, 255), OUTLINE, 4)
        ell(ux - 16, 424, ux + 16, 450, (150, 156, 164, 255))
    elif kind == "whisk":
        line([(ux, 362), (ux, 398)], (146, 92, 58, 255), 12)
        for off in (-24, -12, 0, 12, 24):
            arc(ux + off - 14, 394, ux + off + 14, 478, 300, 240,
                (170, 176, 184, 255), 4)
    else:
        line([(ux, 362), (ux, 416)], (146, 92, 58, 255), 11)
        rr(ux - 28, 412, ux + 28, 472, 12, (232, 140, 96, 255), OUTLINE, 4)

# bunting across the top
pts = [(sc(x), sc(28 + 26 * math.sin(x / W * math.pi))) for x in range(0, W + 1, 32)]
d.line(pts, fill=(150, 96, 64, 255), width=sc(4))
flag_cols = [(232, 116, 92), (244, 196, 110), (150, 196, 170), (140, 180, 220)]
for i, fx in enumerate(range(48, W - 40, 92)):
    fy = 28 + 26 * math.sin(fx / W * math.pi)
    poly([(fx, fy), (fx + 52, fy + 4), (fx + 26, fy + 58)],
         flag_cols[i % 4] + (255,), OUTLINE, 3)

# ------------------------------------------------------------------- counter
rr(-10, 792, 1034, 1034, 0, (196, 138, 88, 255))
rr(-10, 792, 1034, 836, 0, (222, 168, 112, 255))        # counter top
line([(-10, 836), (1034, 836)], OUTLINE, 5)
for gy in (884, 940, 992):                              # wood grain
    pts = [(x, gy + 5 * math.sin(x / 140 + gy)) for x in range(0, W + 1, 40)]
    line(pts, (172, 116, 72, 160), 4)
for kx in (140, 880):                                   # cabinet doors
    rr(kx - 110, 872, kx + 110, 1006, 16, (182, 124, 78, 255), OUTLINE, 4)
    circ(kx + (78 if kx < 512 else -78), 940, 10, (120, 78, 52, 255))

soft_shadow(512, 856, 300, 42, 80)

# fallen flour bag, left, spilling a white pile
soft_shadow(168, 838, 130, 24, 70)
poly([(84, 836), (96, 700), (196, 676), (252, 724), (240, 836)],
     (240, 222, 192, 255), OUTLINE, 5)
poly([(96, 700), (196, 676), (214, 716), (112, 742)], (226, 202, 166, 255), OUTLINE, 4)
rr(122, 748, 216, 812, 10, (255, 250, 238, 255), (196, 150, 104, 255), 3)
circ(169, 772, 17, (222, 168, 92, 255))                 # wheat badge
for ang in (-40, -20, 0, 20, 40):
    ex = 169 + 13 * math.sin(math.radians(ang))
    ey = 772 - 14 * math.cos(math.radians(ang))
    line([(169, 786), (ex, ey)], (176, 124, 56, 255), 4)
line([(136, 800), (202, 800)], (196, 150, 104, 255), 5)
ell(196, 800, 356, 856, (255, 252, 246, 255))           # spilled flour
ell(232, 782, 330, 828, (255, 255, 252, 255))
for _ in range(26):
    circ(random.uniform(190, 370), random.uniform(796, 850),
         random.uniform(2, 6), (255, 255, 255, 220))

# mixing bowl + rolling pin, right
soft_shadow(852, 842, 118, 22, 70)
d.pieslice(box(748, 692, 956, 852), 0, 180, fill=(120, 178, 190, 255),
           outline=OUTLINE, width=sc(5))
ell(748, 730, 956, 784, (150, 205, 214, 255), OUTLINE, 5)
ell(772, 740, 932, 774, (255, 252, 246, 255))           # flour in bowl
line([(872, 742), (946, 660)], (170, 112, 70, 255), 14)  # spoon
ell(928, 630, 966, 676, (196, 138, 88, 255), OUTLINE, 4)
rr(690, 856, 1010, 890, 17, (222, 178, 128, 255), OUTLINE, 4)  # rolling pin
rr(648, 864, 700, 884, 10, (170, 112, 70, 255), OUTLINE, 4)
rr(1000, 864, 1040, 884, 10, (170, 112, 70, 255), OUTLINE, 4)
for ex, ey in [(700, 806), (742, 818)]:                 # eggs
    ell(ex - 22, ey - 28, ex + 22, ey + 28, (255, 244, 224, 255), OUTLINE, 4)

# --------------------------------------------------------------------- robot
# stubby legs + feet peeking below the apron, standing on the counter
for lx in (452, 572):
    rr(lx - 26, 788, lx + 26, 846, 14, (96, 150, 158, 255), OUTLINE, 5)
    ell(lx - 46, 832, lx + 52, 868, (70, 116, 126, 255), OUTLINE, 5)

# body: mint enamel, rounded, with a belly panel
rr(372, 556, 652, 812, 86, (126, 196, 188, 255), OUTLINE, 6)
rr(372, 556, 652, 640, 86, (158, 220, 210, 160))        # top sheen
for bx, by in [(404, 612), (620, 612), (404, 772), (620, 772)]:
    circ(bx, by, 9, (90, 140, 148, 255), OUTLINE, 3)    # rivets

# apron, cream, already losing the fight with the flour
poly([(428, 592), (596, 592), (628, 800), (396, 800)],
     (255, 248, 232, 255), OUTLINE, 5)
line([(452, 592), (478, 540)], (240, 150, 120, 255), 13)   # neck straps
line([(572, 592), (546, 540)], (240, 150, 120, 255), 13)
rr(428, 592, 596, 626, 12, (250, 196, 160, 255), OUTLINE, 4)
rr(458, 700, 566, 782, 16, (255, 240, 214, 255), (214, 176, 138, 255), 4)  # pocket
arc(484, 712, 540, 758, 20, 160, (232, 140, 96, 255), 6)   # pocket smile stitch
line([(396, 800), (628, 800)], (240, 150, 120, 255), 10)
# flour splatters all over the apron
for _ in range(26):
    fx = random.uniform(410, 614)
    fy = random.uniform(600, 792)
    r = random.uniform(3, 12)
    ell(fx - r, fy - r * 0.7, fx + r, fy + r * 0.7, (255, 255, 255, 205))
for _ in range(40):
    circ(random.uniform(400, 624), random.uniform(596, 800),
         random.uniform(1.5, 4), (255, 255, 255, 255))
# one big handprint-ish smear on the belly
for dx, dy, r in [(0, 0, 26), (-30, -22, 11), (-12, -34, 11), (8, -36, 11), (26, -26, 10)]:
    circ(512 + dx, 668 + dy, r, (255, 255, 255, 225))

# neck + head: big rounded cream dome, dark face screen
rr(478, 516, 546, 566, 14, (96, 150, 158, 255), OUTLINE, 5)
for nx in range(488, 540, 16):
    line([(nx, 522), (nx, 560)], (70, 116, 126, 255), 5)
rr(348, 330, 676, 548, 92, (255, 240, 216, 255), OUTLINE, 6)
rr(348, 330, 676, 420, 92, (255, 250, 236, 170))        # dome sheen
# ear caps
for ex in (348, 676):
    circ(ex, 448, 30, (240, 150, 120, 255), OUTLINE, 5)
    circ(ex, 448, 14, (255, 214, 170, 255))
# antenna, bent, with a glowing bulb and a flour cap
line([(512, 332), (512, 272), (548, 238)], (96, 150, 158, 255), 11)
circ(556, 232, 34, (255, 196, 84, 90))
circ(556, 232, 21, (255, 214, 110, 255), OUTLINE, 4)
circ(549, 225, 7, (255, 250, 230, 255))
ell(528, 206, 584, 232, (255, 255, 255, 240))           # flour on the bulb

# face screen
rr(392, 372, 632, 516, 64, (52, 58, 78, 255), (94, 58, 40, 255), 5)
rr(392, 372, 632, 436, 64, (84, 94, 120, 120))
# flour dusted across the face screen and dome
for _ in range(30):
    fx, fy = random.uniform(356, 668), random.uniform(336, 540)
    r = random.uniform(3, 15)
    ell(fx - r, fy - r * 0.65, fx + r, fy + r * 0.65, (255, 255, 255, 200))
ell(404, 344, 520, 386, (255, 255, 255, 235))           # big smear on dome
ell(560, 478, 634, 518, (255, 255, 255, 210))           # cheek smear

# eyes: left wide and glowing, right squinting with pride
circ(462, 440, 40, (255, 196, 84, 80))
ell(436, 408, 488, 472, (255, 214, 110, 255))
circ(462, 440, 15, (120, 70, 30, 255))
circ(454, 428, 8, (255, 252, 240, 255))
arc(516, 420, 592, 478, 195, 345, (255, 214, 110, 255), 13)  # squint
# raised proud brows
arc(428, 386, 496, 428, 200, 330, (255, 214, 110, 255), 9)
arc(524, 390, 590, 428, 210, 340, (255, 214, 110, 255), 9)
# big open grin, one tooth, tongue
arc(452, 434, 572, 514, 15, 165, (255, 240, 214, 255), 12)
poly([(470, 480), (554, 480), (540, 510), (484, 510)], (120, 52, 52, 255))
ell(492, 486, 532, 512, (240, 130, 130, 255))
rr(496, 478, 522, 498, 5, (255, 252, 244, 255))
# rosy cheeks under the flour
circ(420, 486, 17, (244, 150, 130, 170))
circ(604, 486, 17, (244, 150, 130, 170))

# arms raised high, hoisting the board overhead
for sx, ex, ey, hx, hy in [(384, 296, 478, 374, 282),
                           (640, 736, 452, 652, 348)]:
    line([(sx, 606), (ex, ey), (hx, hy)], (96, 150, 158, 255), 44)
    line([(sx, 606), (ex, ey), (hx, hy)], (126, 196, 188, 255), 30)
    circ(sx, 606, 34, (240, 150, 120, 255), OUTLINE, 5)   # shoulder joint
    circ(ex, ey, 24, (96, 150, 158, 255), OUTLINE, 5)     # elbow
    for _ in range(10):                                    # flour on arms
        t = random.random()
        circ(sx + (hx - sx) * t + random.uniform(-16, 16),
             606 + (hy - 606) * t + random.uniform(-16, 16),
             random.uniform(3, 10), (255, 255, 255, 220))

# ------------------------------------------------------- board + lopsided loaf
loaf_layer = Image.new("RGBA", (sc(760), sc(520)), (0, 0, 0, 0))
ld = ImageDraw.Draw(loaf_layer)


def lbox(x0, y0, x1, y1):
    return [sc(x0), sc(y0), sc(x1), sc(y1)]


# wooden board
ld.rounded_rectangle(lbox(60, 392, 700, 446), radius=sc(24),
                     fill=(196, 138, 88, 255), outline=OUTLINE, width=sc(6))
ld.rounded_rectangle(lbox(60, 392, 700, 418), radius=sc(20),
                     fill=(222, 168, 112, 255))
for gy in (404, 428):
    ld.line([(sc(84), sc(gy)), (sc(676), sc(gy))],
            fill=(172, 116, 72, 200), width=sc(4))

# the loaf: gloriously lopsided, sagging to one side
ld.ellipse(lbox(120, 150, 660, 420), fill=(196, 118, 54, 255),
           outline=(120, 66, 32, 255), width=sc(7))
ld.ellipse(lbox(120, 150, 560, 400), fill=(222, 150, 76, 255))   # high side
ld.ellipse(lbox(180, 150, 520, 330), fill=(238, 178, 102, 255))  # golden top
ld.ellipse(lbox(196, 308, 640, 420), fill=(176, 100, 46, 125))   # toasted base
ld.ellipse(lbox(560, 250, 672, 400), fill=(206, 130, 62, 255))   # sagging bulge
ld.ellipse(lbox(240, 168, 470, 258), fill=(248, 204, 138, 220))  # highlight
# flour dusting on the crust
for _ in range(60):
    fx, fy = random.uniform(170, 600), random.uniform(160, 320)
    r = random.uniform(3, 14)
    ld.ellipse(lbox(fx - r, fy - r * 0.6, fx + r, fy + r * 0.6),
               fill=(255, 250, 238, 190))
# scoring slashes, pale and proud
for i, (sx, sy) in enumerate([(250, 250), (360, 222), (468, 232)]):
    ld.arc(lbox(sx - 58, sy - 30, sx + 58, sy + 44), 200, 335,
           fill=(255, 236, 196, 255), width=sc(17))
    ld.arc(lbox(sx - 58, sy - 22, sx + 58, sy + 52), 205, 330,
           fill=(214, 150, 84, 255), width=sc(6))
# a few heroic cracks
for cx, cy in [(210, 330), (540, 330), (400, 356)]:
    ld.line([(sc(cx - 26), sc(cy)), (sc(cx), sc(cy - 12)),
             (sc(cx + 28), sc(cy + 4))], fill=(140, 80, 38, 255), width=sc(5))

loaf_layer = loaf_layer.rotate(-13, resample=Image.BICUBIC, expand=True)
img.paste(loaf_layer, (sc(512) - loaf_layer.width // 2, sc(-202)), loaf_layer)
d = ImageDraw.Draw(img, "RGBA")

# hands gripping the board from underneath, fingers curled over the edge
for hx, hy in [(374, 282), (652, 348)]:
    circ(hx, hy, 30, (255, 240, 216, 255), OUTLINE, 5)
    for fx in (-20, 0, 20):
        ell(hx + fx - 11, hy - 36, hx + fx + 11, hy - 6,
            (255, 240, 216, 255), OUTLINE, 4)
    circ(hx - 8, hy + 6, 12, (255, 255, 255, 230))       # floury palm

# wobble lines: the loaf might slide off at any moment
for wx, wy, a0 in [(196, 150, 120), (838, 116, 300), (872, 196, 330)]:
    arc(wx - 34, wy - 34, wx + 34, wy + 34, a0, a0 + 80,
        (150, 96, 64, 220), 7)

# flour dust cloud hanging in the air + drifting particles
for cx, cy, r in [(300, 560, 52), (726, 540, 58), (512, 300, 40),
                   (180, 430, 40), (856, 420, 44)]:
    for _ in range(7):
        circ(cx + random.uniform(-r, r), cy + random.uniform(-r * 0.5, r * 0.5),
             random.uniform(12, 28), (255, 255, 255, 30))
for _ in range(150):
    circ(random.uniform(30, 994), random.uniform(90, 830),
         random.uniform(1.5, 5), (255, 255, 255, random.randint(90, 230)))

# pride sparkles around the loaf
for sx, sy, r in [(150, 96, 20), (884, 84, 24), (790, 300, 16),
                  (226, 300, 15), (512, 52, 18)]:
    poly([(sx, sy - r), (sx + r * 0.28, sy - r * 0.28), (sx + r, sy),
          (sx + r * 0.28, sy + r * 0.28), (sx, sy + r),
          (sx - r * 0.28, sy + r * 0.28), (sx - r, sy),
          (sx - r * 0.28, sy - r * 0.28)], (255, 196, 84, 255), OUTLINE, 3)

# warm vignette
vig = Image.new("RGBA", img.size, (0, 0, 0, 0))
vd = ImageDraw.Draw(vig)
vd.ellipse(box(-260, -260, W + 260, H + 260), fill=(0, 0, 0, 0))
vd.rectangle(box(0, 0, W, H), fill=(120, 60, 30, 90))
vd.ellipse(box(-180, -180, W + 180, H + 180), fill=(0, 0, 0, 0))
img.paste(vig.filter(ImageFilter.GaussianBlur(sc(90))), (0, 0),
          vig.filter(ImageFilter.GaussianBlur(sc(90))))

# --------------------------------------------------------------------- output
final = img.resize((W, H), Image.LANCZOS)
os.makedirs("/output", exist_ok=True)
out = "/output/entry.png"
final.save(out, "PNG", optimize=True)
if os.path.getsize(out) > 1024 * 1024:                  # stay under 1 MiB
    final.quantize(colors=256, method=Image.MEDIANCUT).save(out, "PNG",
                                                             optimize=True)
try:                                                     # preview beside script
    final.save(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            "entry.png"), "PNG", optimize=True)
except OSError:
    pass
print(f"wrote {out}: {final.width}x{final.height}, "
      f"{os.path.getsize(out)} bytes")
