#!/usr/bin/env python3
"""Loaf Achieved: a flour-dusted kitchen robot hoists its first sourdough.

Pure standard library only (zlib, struct, math, os): a tiny scanline
rasterizer draws the scene at 2x supersampling into an RGB bytearray,
downsamples to exactly 1024x1024, and writes a PNG with a hand-rolled
encoder to $MAKEFUN_OUTPUT_DIR/entry.png (default /output/entry.png).
"""
import math
import os
import struct
import zlib

S = 2                      # supersample factor
LW = LH = 1024             # logical canvas
W = H = LW * S             # internal buffer size
buf = bytearray(W * H * 3)
OUT = (94, 58, 40, 255)    # warm brown outline used everywhere

_state = 42


def rnd(a=0.0, b=1.0):
    """Deterministic LCG so the flour lands the same way every run."""
    global _state
    _state = (_state * 1103515245 + 12345) & 0x7FFFFFFF
    return a + (b - a) * (_state / 2147483648.0)


# ---------------------------------------------------------------- rasterizer
def span(y, x0, x1, color):
    """Fill one horizontal run [x0, x1) on internal row y, alpha-blending."""
    if y < 0 or y >= H:
        return
    if x0 < 0:
        x0 = 0
    if x1 > W:
        x1 = W
    if x1 <= x0:
        return
    r, g, b = color[0], color[1], color[2]
    a = color[3] if len(color) > 3 else 255
    i = (y * W + x0) * 3
    n = x1 - x0
    if a >= 255:
        buf[i:i + 3 * n] = bytes((r, g, b)) * n
    elif a > 0:
        ia = 255 - a
        ra, ga, ba = r * a, g * a, b * a
        for j in range(i, i + 3 * n, 3):
            buf[j] = (ra + buf[j] * ia) // 255
            buf[j + 1] = (ga + buf[j + 1] * ia) // 255
            buf[j + 2] = (ba + buf[j + 2] * ia) // 255


def ellipse(x0, y0, x1, y1, fill, outline=None, ow=4):
    if outline is not None:
        ellipse(x0, y0, x1, y1, outline)
        ellipse(x0 + ow, y0 + ow, x1 - ow, y1 - ow, fill)
        return
    cx, cy = (x0 + x1) * 0.5 * S, (y0 + y1) * 0.5 * S
    rx, ry = (x1 - x0) * 0.5 * S, (y1 - y0) * 0.5 * S
    if rx <= 0 or ry <= 0:
        return
    for y in range(int(cy - ry), int(cy + ry) + 1):
        dy = (y + 0.5 - cy) / ry
        if dy <= -1.0 or dy >= 1.0:
            continue
        dx = rx * math.sqrt(1.0 - dy * dy)
        span(y, int(cx - dx), int(cx + dx) + 1, fill)


def circle(cx, cy, r, fill, outline=None, ow=4):
    ellipse(cx - r, cy - r, cx + r, cy + r, fill, outline, ow)


def rrect(x0, y0, x1, y1, r, fill, outline=None, ow=4):
    if outline is not None:
        rrect(x0, y0, x1, y1, r, outline)
        rrect(x0 + ow, y0 + ow, x1 - ow, y1 - ow, max(0, r - ow), fill)
        return
    r = max(0.0, min(r, (x1 - x0) * 0.5, (y1 - y0) * 0.5))
    X0, Y0, X1, Y1, R = x0 * S, y0 * S, x1 * S, y1 * S, r * S
    for y in range(int(Y0), int(Y1)):
        yc = y + 0.5
        if R > 0 and yc < Y0 + R:
            dy = (Y0 + R) - yc
            inset = R - math.sqrt(max(0.0, R * R - dy * dy))
        elif R > 0 and yc > Y1 - R:
            dy = yc - (Y1 - R)
            inset = R - math.sqrt(max(0.0, R * R - dy * dy))
        else:
            inset = 0.0
        span(y, int(X0 + inset), int(X1 - inset), fill)


def rect(x0, y0, x1, y1, fill):
    rrect(x0, y0, x1, y1, 0, fill)


def line(pts, fill, width=6):
    """Thick polyline: stamp filled circles along each segment."""
    r = width * 0.5
    step = max(1.0, width * 0.35)
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        dist = math.hypot(bx - ax, by - ay)
        steps = max(1, int(dist / step))
        for i in range(steps + 1):
            t = i / steps
            circle(ax + (bx - ax) * t, ay + (by - ay) * t, r, fill)


def poly(pts, fill, outline=None, ow=4):
    p = [(x * S, y * S) for x, y in pts]
    ys = [q[1] for q in p]
    for y in range(int(min(ys)), int(max(ys)) + 1):
        yc = y + 0.5
        xs = []
        for (ax, ay), (bx, by) in zip(p, p[1:] + p[:1]):
            if (ay <= yc < by) or (by <= yc < ay):
                xs.append(ax + (yc - ay) * (bx - ax) / (by - ay))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            span(y, int(xs[i]), int(xs[i + 1]) + 1, fill)
    if outline is not None:
        line(list(pts) + [pts[0]], outline, ow)


def arc(x0, y0, x1, y1, a0, a1, fill, width=6):
    """Elliptical arc, degrees clockwise from 3 o'clock (screen coords)."""
    cx, cy = (x0 + x1) * 0.5, (y0 + y1) * 0.5
    rx, ry = (x1 - x0) * 0.5, (y1 - y0) * 0.5
    steps = max(8, int(abs(a1 - a0) / 3.0))
    for i in range(steps + 1):
        t = math.radians(a0 + (a1 - a0) * i / steps)
        circle(cx + rx * math.cos(t), cy + ry * math.sin(t),
               width * 0.5, fill)


def rell(cx, cy, a, b, deg, fill, outline=None, ow=6):
    """Rotated ellipse (for the tilting loaf), solved per scanline."""
    if outline is not None:
        rell(cx, cy, a, b, deg, outline)
        rell(cx, cy, a - ow, b - ow, deg, fill)
        return
    t = math.radians(deg)
    c, s = math.cos(t), math.sin(t)
    ey = math.sqrt((a * s) ** 2 + (b * c) ** 2)
    qa = (c / a) ** 2 + (s / b) ** 2
    for y in range(int((cy - ey) * S), int((cy + ey) * S) + 1):
        dy = (y + 0.5) / S - cy
        qb = 2.0 * dy * c * s * (1.0 / a ** 2 - 1.0 / b ** 2)
        qc = dy * dy * ((s / a) ** 2 + (c / b) ** 2) - 1.0
        disc = qb * qb - 4.0 * qa * qc
        if disc < 0:
            continue
        root = math.sqrt(disc)
        dx0 = (-qb - root) / (2.0 * qa)
        dx1 = (-qb + root) / (2.0 * qa)
        span(y, int((cx + dx0) * S), int((cx + dx1) * S) + 1, fill)


def rot_pt(cx, cy, dx, dy, deg):
    t = math.radians(deg)
    c, s = math.cos(t), math.sin(t)
    return (cx + dx * c - dy * s, cy + dx * s + dy * c)


def sparkle(sx, sy, r):
    poly([(sx, sy - r), (sx + r * 0.28, sy - r * 0.28), (sx + r, sy),
          (sx + r * 0.28, sy + r * 0.28), (sx, sy + r),
          (sx - r * 0.28, sy + r * 0.28), (sx - r, sy),
          (sx - r * 0.28, sy - r * 0.28)], (255, 196, 84, 255), OUT, 3)


def shadow(cx, cy, rx, ry):
    ellipse(cx - rx * 1.12, cy - ry * 1.12, cx + rx * 1.12, cy + ry * 1.12,
            (80, 45, 25, 34))
    ellipse(cx - rx, cy - ry, cx + rx, cy + ry, (80, 45, 25, 52))



# ---------------------------------------------------------------- background
# warm wall: peachy at the top to buttery cream near the counter (banded
# gradient, which also keeps the PNG small)
for yy in range(0, LH, 8):
    t = yy / LH
    rect(0, yy, LW, yy + 8,
         (int(252 - 14 * t), int(224 - 34 * t), int(182 - 52 * t), 255))

# subtle backsplash tiles behind the counter
for tx in range(0, LW, 86):
    for ty in range(560, 800, 60):
        shade = (247, 210, 166, 255) if (tx // 86 + ty // 60) % 2 \
            else (250, 220, 182, 255)
        rrect(tx + 3, ty + 3, tx + 83, ty + 57, 8, shade)

# window, upper left: morning sky, sun, cloud, hills, curtains
rrect(56, 62, 330, 372, 26, (146, 92, 58, 255))
rrect(76, 82, 310, 352, 18, (255, 240, 196, 255))
rrect(76, 82, 310, 240, 18, (186, 226, 232, 255))
circle(252, 140, 58, (255, 214, 110, 70))
circle(252, 140, 40, (255, 214, 110, 255))
for cx, cy, r in [(120, 140, 26), (152, 128, 32), (186, 142, 24)]:
    circle(cx, cy, r, (255, 252, 244, 255))
poly([(76, 300), (150, 238), (226, 300), (310, 246), (310, 352), (76, 352)],
     (150, 196, 140, 255))
line([(193, 82), (193, 352)], (146, 92, 58, 255), 12)
line([(76, 217), (310, 217)], (146, 92, 58, 255), 12)
poly([(56, 62), (128, 62), (104, 250), (66, 372), (56, 372)],
     (232, 116, 92, 255), OUT, 4)
poly([(330, 62), (262, 62), (288, 250), (322, 372), (330, 372)],
     (232, 116, 92, 255), OUT, 4)
for cx in (92, 296):
    for cy in range(96, 350, 44):
        circle(cx, cy, 7, (255, 240, 210, 255))
rrect(40, 366, 348, 392, 10, (170, 112, 70, 255), OUT, 4)
# little potted herb on the sill
poly([(262, 366), (318, 366), (308, 322), (272, 322)],
     (206, 102, 72, 255), OUT, 4)
for ang in (-50, -25, 0, 25, 50):
    ex = 290 + 34 * math.sin(math.radians(ang))
    ey = 322 - 44 * math.cos(math.radians(ang))
    line([(290, 326), (ex, ey)], (86, 150, 84, 255), 7)
    circle(ex, ey, 12, (110, 180, 102, 255))

# sunbeam slanting in from the window
poly([(90, 360), (320, 360), (620, 810), (250, 810)], (255, 224, 150, 46))

# shelf, upper right, with jars; utensils hanging below
rrect(676, 238, 986, 264, 10, (170, 112, 70, 255), OUT, 4)
for bx in (706, 940):
    poly([(bx, 264), (bx + 26, 264), (bx, 306)], (146, 92, 58, 255))
for jx, jc in zip((700, 786, 872),
                  [(238, 150, 110), (150, 196, 170), (244, 196, 110)]):
    rrect(jx, 158, jx + 64, 238, 14, jc + (255,), OUT, 4)
    rrect(jx + 8, 140, jx + 56, 162, 8, (146, 92, 58, 255), OUT, 4)
    rrect(jx + 12, 188, jx + 52, 220, 6, (255, 248, 230, 255))
    circle(jx + 32, 204, 9, (206, 102, 72, 255))
line([(700, 330), (970, 330)], (120, 78, 52, 255), 7)
for ux, kind in [(736, "ladle"), (816, "whisk"), (896, "spatula")]:
    line([(ux, 330), (ux, 362)], (120, 78, 52, 255), 6)
    if kind == "ladle":
        line([(ux, 362), (ux, 420)], (160, 164, 170, 255), 9)
        ellipse(ux - 26, 414, ux + 26, 462, (190, 196, 202, 255), OUT, 4)
        ellipse(ux - 16, 424, ux + 16, 450, (150, 156, 164, 255))
    elif kind == "whisk":
        line([(ux, 362), (ux, 398)], (146, 92, 58, 255), 12)
        for off in (-24, -12, 0, 12, 24):
            arc(ux + off - 14, 394, ux + off + 14, 478, 300, 600,
                (170, 176, 184, 255), 4)
    else:
        line([(ux, 362), (ux, 416)], (146, 92, 58, 255), 11)
        rrect(ux - 28, 412, ux + 28, 472, 12, (232, 140, 96, 255), OUT, 4)

# bunting across the top
line([(x, 28 + 26 * math.sin(x / LW * math.pi))
      for x in range(0, LW + 1, 32)], (150, 96, 64, 255), 4)
flag_cols = [(232, 116, 92), (244, 196, 110), (150, 196, 170), (140, 180, 220)]
for i, fx in enumerate(range(48, LW - 40, 92)):
    fy = 28 + 26 * math.sin(fx / LW * math.pi)
    poly([(fx, fy), (fx + 52, fy + 4), (fx + 26, fy + 58)],
         flag_cols[i % 4] + (255,), OUT, 3)


# ------------------------------------------------------------------- counter
rect(-10, 792, 1034, 1034, (196, 138, 88, 255))
rect(-10, 792, 1034, 836, (222, 168, 112, 255))
line([(-10, 836), (1034, 836)], OUT, 5)
for gy in (884, 940, 992):
    line([(x, gy + 5 * math.sin(x / 140 + gy)) for x in range(0, LW + 1, 40)],
         (184, 128, 82, 255), 4)
for kx in (140, 880):
    rrect(kx - 110, 872, kx + 110, 1006, 16, (182, 124, 78, 255), OUT, 4)
    circle(kx + (78 if kx < 512 else -78), 940, 10, (120, 78, 52, 255))

shadow(512, 856, 300, 42)

# fallen flour bag, left, spilling a white pile
shadow(168, 838, 130, 24)
poly([(84, 836), (94, 706), (120, 684), (214, 684), (248, 722), (240, 836)],
     (240, 222, 192, 255), OUT, 5)
poly([(94, 706), (120, 684), (214, 684), (234, 708), (220, 732), (106, 734)],
     (226, 202, 166, 255), OUT, 4)
rrect(122, 748, 216, 812, 10, (255, 250, 238, 255), (196, 150, 104, 255), 3)
circle(169, 772, 17, (222, 168, 92, 255))
for ang in (-40, -20, 0, 20, 40):
    ex = 169 + 13 * math.sin(math.radians(ang))
    ey = 772 - 14 * math.cos(math.radians(ang))
    line([(169, 786), (ex, ey)], (176, 124, 56, 255), 4)
line([(136, 800), (202, 800)], (196, 150, 104, 255), 5)
ellipse(196, 800, 356, 856, (255, 252, 246, 255))
ellipse(232, 782, 330, 828, (255, 255, 252, 255))
for _ in range(26):
    circle(rnd(190, 370), rnd(796, 850), rnd(2, 6), (255, 255, 255, 220))

# eggs, mixing bowl and rolling pin, right
for ex, ey in [(700, 806), (742, 818)]:
    ellipse(ex - 22, ey - 28, ex + 22, ey + 28, (255, 244, 224, 255), OUT, 4)
shadow(852, 842, 118, 22)
poly([(852 + 104 * math.cos(math.radians(a)),
       772 + 80 * math.sin(math.radians(a))) for a in range(0, 181, 6)],
     (120, 178, 190, 255), OUT, 5)
ellipse(748, 730, 956, 784, (150, 205, 214, 255), OUT, 5)
ellipse(772, 740, 932, 774, (255, 252, 246, 255))
line([(872, 742), (946, 660)], (170, 112, 70, 255), 14)
ellipse(928, 630, 966, 676, (196, 138, 88, 255), OUT, 4)
rrect(690, 856, 1010, 890, 17, (222, 178, 128, 255), OUT, 4)
rrect(648, 864, 700, 884, 10, (170, 112, 70, 255), OUT, 4)
rrect(1000, 864, 1040, 884, 10, (170, 112, 70, 255), OUT, 4)

# --------------------------------------------------------------------- robot
# stubby legs and feet peeking below the apron
for lx in (452, 572):
    rrect(lx - 26, 788, lx + 26, 846, 14, (96, 150, 158, 255), OUT, 5)
    ellipse(lx - 46, 832, lx + 52, 868, (70, 116, 126, 255), OUT, 5)

# body: mint enamel, rounded, with rivets and a top sheen
rrect(372, 556, 652, 812, 86, (126, 196, 188, 255), OUT, 6)
rrect(380, 564, 644, 644, 78, (158, 220, 210, 140))
for bx, by in [(404, 612), (620, 612), (404, 772), (620, 772)]:
    circle(bx, by, 9, (90, 140, 148, 255), OUT, 3)

# apron, cream, already losing the fight with the flour
line([(452, 592), (478, 540)], (240, 150, 120, 255), 13)
line([(572, 592), (546, 540)], (240, 150, 120, 255), 13)
poly([(428, 592), (596, 592), (628, 800), (396, 800)],
     (255, 248, 232, 255), OUT, 5)
rrect(428, 592, 596, 626, 12, (250, 196, 160, 255), OUT, 4)
rrect(458, 700, 566, 782, 16, (255, 240, 214, 255), (214, 176, 138, 255), 4)
arc(484, 712, 540, 758, 20, 160, (232, 140, 96, 255), 6)
line([(396, 800), (628, 800)], (240, 150, 120, 255), 10)
for _ in range(26):                       # flour splatters on the apron
    fy = rnd(600, 792)
    t = (fy - 592) / 208.0
    fx = rnd(436 - 32 * t, 588 + 32 * t)
    r = rnd(3, 12)
    ellipse(fx - r, fy - r * 0.7, fx + r, fy + r * 0.7, (255, 255, 255, 205))
for _ in range(40):
    fy = rnd(596, 800)
    t = (fy - 592) / 208.0
    circle(rnd(432 - 32 * t, 592 + 32 * t), fy, rnd(1.5, 4),
           (255, 255, 255, 255))
for dx, dy, r in [(0, 0, 19), (-22, -16, 8), (-9, -25, 8),
                  (6, -27, 8), (19, -19, 7)]:   # handprint smear
    circle(466 + dx, 664 + dy, r, (255, 255, 255, 190))

# neck and head: big rounded cream dome, ear caps, bent antenna
rrect(478, 516, 546, 566, 14, (96, 150, 158, 255), OUT, 5)
for nx in range(488, 540, 16):
    line([(nx, 522), (nx, 560)], (70, 116, 126, 255), 5)
rrect(348, 330, 676, 548, 92, (255, 240, 216, 255), OUT, 6)
rrect(356, 338, 668, 424, 84, (255, 250, 236, 150))
ellipse(404, 342, 522, 386, (255, 255, 255, 235))   # flour smear on dome
for ex in (348, 676):
    circle(ex, 448, 30, (240, 150, 120, 255), OUT, 5)
    circle(ex, 448, 14, (255, 214, 170, 255))
# face screen, flour-dusted, then the expression on top of the dust
rrect(392, 372, 632, 516, 64, (52, 58, 78, 255), OUT, 5)
rrect(398, 378, 626, 440, 58, (84, 94, 120, 110))
ellipse(552, 478, 624, 514, (255, 255, 255, 150))
for _ in range(18):
    fx, fy = rnd(360, 664), rnd(336, 366)
    r = rnd(3, 13)
    ellipse(fx - r, fy - r * 0.65, fx + r, fy + r * 0.65,
            (255, 255, 255, 190))
# eyes: left wide and glowing, right squinting with pride
circle(462, 440, 42, (255, 196, 84, 70))
ellipse(436, 408, 488, 472, (255, 214, 110, 255))
circle(462, 440, 15, (120, 70, 30, 255))
circle(454, 428, 8, (255, 252, 240, 255))
arc(516, 420, 592, 478, 195, 345, (255, 214, 110, 255), 13)
arc(428, 382, 496, 422, 200, 330, (255, 214, 110, 255), 8)   # proud brows
arc(524, 384, 590, 422, 210, 340, (255, 214, 110, 255), 8)
# big open grin: half-disc mouth, one tooth, tongue
poly([(512 + 58 * math.cos(math.radians(a)),
       464 + 38 * math.sin(math.radians(a))) for a in range(0, 181, 6)],
     (120, 52, 52, 255), (255, 240, 214, 255), 7)
ellipse(490, 478, 534, 502, (240, 130, 130, 255))
rrect(500, 462, 524, 484, 5, (255, 252, 244, 255))
circle(416, 490, 15, (244, 150, 130, 130))          # rosy cheeks
circle(608, 490, 15, (244, 150, 130, 130))

# arms raised high, hoisting the board overhead (hands drawn over it later)
for sx, ex, ey, hx, hy in [(384, 296, 478, 360, 254),
                           (640, 736, 452, 660, 313)]:
    line([(sx, 606), (ex, ey), (hx, hy)], (70, 116, 126, 255), 46)
    line([(sx, 606), (ex, ey), (hx, hy)], (126, 196, 188, 255), 32)
    circle(sx, 606, 34, (240, 150, 120, 255), OUT, 5)
    circle(ex, ey, 24, (96, 150, 158, 255), OUT, 5)
    for _ in range(12):                              # flour on the arms
        if rnd() < 0.5:
            ax, ay, bx, by = sx, 606, ex, ey
        else:
            ax, ay, bx, by = ex, ey, hx, hy
        t = rnd()
        circle(ax + (bx - ax) * t + rnd(-15, 15),
               ay + (by - ay) * t + rnd(-15, 15), rnd(3, 10),
               (255, 255, 255, 215))


# ------------------------------------------------------- board + lopsided loaf
ANG = 11.0                       # the whole triumph tilts, dangerously
# wooden board: a flat paddle along the tilt, grain and a handle hole
def board_pts(x0, x1, y0, y1, r):
    pts = []
    for cx, cy, a0 in [(x1 - r, y0 + r, -90), (x1 - r, y1 - r, 0),
                       (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180)]:
        for i in range(5):
            a = math.radians(a0 + i * 22.5)
            pts.append(rot_pt(512, 268, cx + r * math.cos(a),
                              cy + r * math.sin(a), ANG))
    return pts


poly(board_pts(-332, 332, -27, 27, 16), (196, 138, 88, 255), OUT, 6)
poly(board_pts(-324, 324, -24, -7, 10), (222, 168, 112, 255))
for off in (10, 20):
    line([rot_pt(512, 268, -312, off, ANG), rot_pt(512, 268, 312, off, ANG)],
         (172, 116, 72, 255), 4)
hole_x, hole_y = rot_pt(512, 268, 300, 0, ANG)
circle(hole_x, hole_y, 10, (243, 214, 172, 255), OUT, 4)

# the loaf: gloriously lopsided, high on the left, sagging on the right
LCX, LCY = 500, 138
rell(LCX, LCY, 278, 120, ANG, (196, 118, 54, 255), (120, 66, 32, 255), 7)
bx, by = rot_pt(LCX, LCY, 212, 46, ANG)              # sagging bulge
rell(bx, by, 80, 74, ANG, (206, 130, 62, 255))
hx, hy = rot_pt(LCX, LCY, -38, -14, ANG)             # high side
rell(hx, hy, 232, 102, ANG, (222, 150, 76, 255))
gx, gy = rot_pt(LCX, LCY, -20, -28, ANG)             # golden top
rell(gx, gy, 205, 88, ANG, (238, 178, 102, 255))
tx, ty = rot_pt(LCX, LCY, 18, 52, ANG)               # toasted base
rell(tx, ty, 225, 68, ANG, (176, 100, 46, 110))
lx, ly = rot_pt(LCX, LCY, -70, -58, ANG)             # highlight
rell(lx, ly, 118, 42, ANG, (248, 204, 138, 170))
for _ in range(52):                                  # flour dust on crust
    dx, dy = rnd(-245, 245), rnd(-98, 62)
    if (dx / 262.0) ** 2 + (dy / 108.0) ** 2 > 0.92:
        continue
    px, py = rot_pt(LCX, LCY, dx, dy, ANG)
    r = rnd(2.5, 9)
    ellipse(px - r, py - r * 0.6, px + r, py + r * 0.6,
            (255, 250, 238, 145))
for scx, scy in [(-158, -14), (-46, -40), (66, -28), (176, 6)]:
    for off, col, wd in [(6, (214, 150, 84, 255), 15),
                         (0, (255, 236, 196, 255), 11)]:   # scoring slashes
        pts = []
        for i in range(13):
            t = -1.0 + i / 6.0
            pts.append(rot_pt(LCX, LCY, scx + 43 * t,
                              scy + off + 10 * t * t - 3, ANG))
        line(pts, col, wd)
for ccx, ccy in [(-205, 42), (150, 58), (-10, 66)]:        # heroic cracks
    line([rot_pt(LCX, LCY, ccx - 22, ccy, ANG),
          rot_pt(LCX, LCY, ccx, ccy - 6, ANG),
          rot_pt(LCX, LCY, ccx + 24, ccy + 2, ANG)], (160, 96, 48, 255), 4)

# hands gripping the board from underneath, fingers curled over the edge
for hx, hy in [(360, 254), (660, 313)]:
    circle(hx, hy, 30, (255, 240, 216, 255), OUT, 5)
    for fx in (-20, 0, 20):
        ellipse(hx + fx - 11, hy - 38, hx + fx + 11, hy - 6,
                (255, 240, 216, 255), OUT, 4)
    circle(hx - 8, hy + 8, 12, (255, 255, 255, 225))

# bent antenna with a glowing, flour-capped bulb, in front of the board
line([(584, 346), (594, 326), (600, 318)], (96, 150, 158, 255), 11)
circle(600, 304, 32, (255, 196, 84, 75))
circle(600, 304, 19, (255, 214, 110, 255), OUT, 4)
circle(593, 297, 6, (255, 252, 240, 255))
ellipse(584, 282, 612, 296, (255, 255, 255, 200))

# flour dust cloud hanging in the air, drifting particles, pride sparkles
for cx, cy, r in [(300, 560, 52), (726, 540, 58), (180, 430, 40),
                  (856, 420, 44)]:
    for _ in range(7):
        circle(cx + rnd(-r, r), cy + rnd(-r * 0.5, r * 0.5), rnd(12, 28),
               (255, 255, 255, 30))
for _ in range(140):
    circle(rnd(30, 994), rnd(90, 830), rnd(1.5, 5),
           (255, 255, 255, int(rnd(90, 230))))
for sx, sy, r in [(118, 84, 20), (904, 76, 24), (226, 300, 14),
                  (760, 84, 15), (884, 330, 14)]:
    sparkle(sx, sy, r)

# --------------------------------------------------------------------- output
def downsample():
    """Box-average the 2x buffer down to 1024x1024 RGB bytes."""
    out = bytearray(LW * LH * 3)
    stride = W * 3
    for y in range(LH):
        r0 = (2 * y) * stride
        r1 = r0 + stride
        o = y * LW * 3
        for x in range(LW):
            i0 = r0 + 6 * x
            i1 = r1 + 6 * x
            out[o] = (buf[i0] + buf[i0 + 3] + buf[i1] + buf[i1 + 3]) >> 2
            out[o + 1] = (buf[i0 + 1] + buf[i0 + 4] +
                          buf[i1 + 1] + buf[i1 + 4]) >> 2
            out[o + 2] = (buf[i0 + 2] + buf[i0 + 5] +
                          buf[i1 + 2] + buf[i1 + 5]) >> 2
            o += 3
    return bytes(out)


def encode_png(rgb):
    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data +
                struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    stride = LW * 3
    raw = b"".join(b"\x00" + rgb[y * stride:(y + 1) * stride]
                   for y in range(LH))
    return (b"\x89PNG\r\n\x1a\n" +
            chunk(b"IHDR", struct.pack(">IIBBBBB", LW, LH, 8, 2, 0, 0, 0)) +
            chunk(b"IDAT", zlib.compress(raw, 9)) +
            chunk(b"IEND", b""))


def main():
    rgb = downsample()
    png = encode_png(rgb)
    step = 8
    while len(png) > 1024 * 1024 and step <= 32:   # stay under 1 MiB
        table = bytes((v // step) * step + step // 2 for v in range(256))
        png = encode_png(rgb.translate(table))
        step *= 2
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    out = os.path.join(out_dir, "entry.png")
    with open(out, "wb") as fh:
        fh.write(png)
    print("wrote %s: %dx%d, %d bytes" % (out, LW, LH, len(png)))


if __name__ == "__main__":
    main()
