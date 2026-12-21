#!/usr/bin/env python3
"""One Image: Rain Starts the Second the Laundry Goes Out.

Stdlib-only PNG renderer (no Pillow in the grader). Deterministic: every
shape sits at fixed coordinates, no randomness, no network, no fonts.
Default output /output/entry.png; pass a path argument for local tests.
"""
import math
import os
import struct
import sys
import zlib

W = H = 1024

# palette
INK = (38, 44, 72)
SUN = (255, 201, 40)
SUN_D = (245, 150, 30)
CLOUD = (72, 84, 108)
CLOUD_L = (104, 118, 144)
CLOUD_D = (50, 60, 84)
RAIN = (52, 138, 235)
RAIN_L = (140, 200, 255)
GRASS = (86, 178, 84)
GRASS_D = (58, 142, 66)
WOOD = (128, 84, 52)
SKIN = (255, 203, 158)
HAIR = (62, 40, 34)
WHITE = (252, 252, 250)


class Canvas:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.buf = bytearray(w * h * 3)

    def span(self, y, x0, x1, color):
        if y < 0 or y >= self.h:
            return
        x0 = max(0, int(x0))
        x1 = min(self.w - 1, int(x1))
        if x1 < x0:
            return
        i = (y * self.w + x0) * 3
        self.buf[i:i + (x1 - x0 + 1) * 3] = bytes(color) * (x1 - x0 + 1)

    def rect(self, x0, y0, x1, y1, color):
        for y in range(int(y0), int(y1) + 1):
            self.span(y, x0, x1, color)

    def ellipse(self, cx, cy, rx, ry, color):
        for dy in range(-int(ry), int(ry) + 1):
            t = 1.0 - (dy / ry) ** 2
            if t < 0:
                continue
            dx = rx * math.sqrt(t)
            self.span(int(cy) + dy, cx - dx, cx + dx, color)

    def circle(self, cx, cy, r, color):
        self.ellipse(cx, cy, r, r, color)

    def poly(self, pts, color):
        ys = [p[1] for p in pts]
        for y in range(int(min(ys)), int(max(ys)) + 1):
            xs = []
            n = len(pts)
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                if y0 == y1:
                    continue
                if (y0 <= y < y1) or (y1 <= y < y0):
                    xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self.span(y, xs[i], xs[i + 1], color)

    def line(self, x0, y0, x1, y1, width, color):
        steps = max(2, int(math.hypot(x1 - x0, y1 - y0)))
        r = width / 2.0
        for s in range(steps + 1):
            t = s / steps
            self.ellipse(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, r, r, color)

    def outline(self, pts, width, color):
        n = len(pts)
        for i in range(n):
            x0, y0 = pts[i]
            x1, y1 = pts[(i + 1) % n]
            self.line(x0, y0, x1, y1, width, color)

    def arc(self, cx, cy, r, a0, a1, width, color):
        steps = 48
        prev = None
        for s in range(steps + 1):
            a = a0 + (a1 - a0) * s / steps
            p = (cx + r * math.cos(a), cy + r * math.sin(a))
            if prev is not None:
                self.line(prev[0], prev[1], p[0], p[1], width, color)
            prev = p


def shade(color, f):
    return tuple(max(0, min(255, int(c * f))) for c in color)


def sky(cv):
    # horizontal gradient: warm sunny left -> stormy blue-grey right
    left = (255, 238, 178)
    mid = (168, 208, 235)
    right = (112, 136, 168)
    row = bytearray()
    for x in range(W):
        t = x / (W - 1)
        if t < 0.45:
            a, b, u = left, mid, t / 0.45
        else:
            a, b, u = mid, right, (t - 0.45) / 0.55
        row += bytes(int(a[i] + (b[i] - a[i]) * u) for i in range(3))
    for y in range(880):
        cv.buf[y * W * 3:(y + 1) * W * 3] = row
    cv.rect(0, 880, W - 1, H - 1, GRASS)


def sun(cv):
    cx, cy = 152, 158
    for k in range(8):
        a = k * math.pi / 4 + 0.2
        cv.line(cx + 112 * math.cos(a), cy + 112 * math.sin(a),
                cx + 158 * math.cos(a), cy + 158 * math.sin(a), 20, SUN_D)
    cv.circle(cx, cy, 98, SUN)
    cv.circle(cx, cy, 98, SUN)
    cv.arc(cx, cy, 98, 0, 2 * math.pi, 6, SUN_D)
    # innocent side-eye toward the cloud, small smirk
    for ex in (cx - 34, cx + 34):
        cv.ellipse(ex, cy - 14, 15, 19, WHITE)
        cv.circle(ex + 8, cy - 8, 8, INK)
    cv.arc(cx + 6, cy + 22, 34, 0.15 * math.pi, 0.75 * math.pi, 7, INK)


def cloud(cv):
    # one fat storm cloud parked exactly over the laundry (right half)
    cv.ellipse(600, 205, 185, 92, CLOUD)
    cv.ellipse(770, 158, 205, 118, CLOUD)
    cv.ellipse(935, 205, 150, 92, CLOUD)
    cv.ellipse(760, 238, 265, 78, CLOUD)
    cv.circle(585, 168, 78, CLOUD)
    cv.circle(705, 112, 92, CLOUD)
    cv.circle(845, 104, 84, CLOUD)
    cv.circle(952, 160, 72, CLOUD)
    cv.ellipse(690, 118, 84, 40, CLOUD_L)
    cv.ellipse(855, 128, 68, 34, CLOUD_L)
    # one small dark puff creeping left toward the sun: it was waiting
    cv.circle(478, 232, 50, CLOUD)
    cv.circle(442, 252, 34, CLOUD)
    cv.ellipse(760, 272, 250, 46, CLOUD_D)
    cv.ellipse(560, 250, 110, 40, CLOUD_D)
    cv.ellipse(955, 252, 105, 42, CLOUD_D)


def teardrop(cv, cx, cy, s, color=RAIN):
    cv.poly([(cx, cy - s * 1.5), (cx - s * 0.72, cy + s * 0.25),
             (cx + s * 0.72, cy + s * 0.25)], color)
    cv.ellipse(cx, cy + s * 0.28, s * 0.72, s * 0.66, color)
    cv.ellipse(cx - s * 0.26, cy + s * 0.18, s * 0.18, s * 0.3, RAIN_L)


def rain(cv):
    # rain falls ONLY under the cloud, i.e. only on the laundry
    drops = [
        (545, 345, 17), (610, 322, 14), (685, 352, 18), (755, 318, 14),
        (825, 350, 17), (895, 320, 14), (960, 352, 16), (575, 415, 13),
        (720, 425, 13), (860, 420, 13), (950, 445, 12), (660, 300, 12),
        (790, 292, 12), (915, 298, 12),
    ]
    for x, y, s in drops:
        teardrop(cv, x, y, s)
    # slanted streaks behind the clothes on the storm side
    for x, y in [(560, 560), (700, 600), (840, 565), (955, 610),
                 (625, 700), (790, 715), (915, 700)]:
        cv.line(x, y, x - 16, y + 52, 7, RAIN_L)


def line_y(x):
    # sagging clothesline between the poles
    t = (x - 72) / (952 - 72)
    return 372 + 58 * 4 * t * (1 - t)


def pins(cv, cx, top, half):
    for px in (cx - half, cx + half):
        cv.rect(px - 7, top - 26, px + 7, top + 16, (255, 214, 64))
        cv.rect(px - 7, top - 26, px + 7, top - 16, SUN_D)


def shirt(cv, cx, top, w, h, color, stripe=None, pins_on=True):
    hw = w / 2
    pts = [(cx - w * 0.17, top), (cx - hw, top + h * 0.13),
           (cx - hw, top + h * 0.4), (cx - w * 0.33, top + h * 0.35),
           (cx - w * 0.33, top + h), (cx + w * 0.33, top + h),
           (cx + w * 0.33, top + h * 0.35), (cx + hw, top + h * 0.4),
           (cx + hw, top + h * 0.13), (cx + w * 0.17, top)]
    cv.poly(pts, color)
    if stripe:
        cv.rect(cx - w * 0.33, top + h * 0.55, cx + w * 0.33,
                top + h * 0.68, stripe)
        cv.rect(cx - w * 0.33, top + h * 0.78, cx + w * 0.33,
                top + h * 0.88, stripe)
    # fold lines + side shading
    cv.line(cx - w * 0.16, top + h * 0.3, cx - w * 0.18, top + h * 0.95,
            5, shade(color, 0.82))
    cv.line(cx + w * 0.2, top + h * 0.3, cx + w * 0.22, top + h * 0.95,
            5, shade(color, 0.82))
    cv.outline(pts, 6, INK)
    cv.ellipse(cx, top + 1, w * 0.16, 10, shade(color, 0.72))
    cv.arc(cx, top + 1, w * 0.16, 0, math.pi, 6, INK)
    if pins_on:
        pins(cv, cx, top, w * 0.26)


def pants(cv, cx, top, w, h, color):
    hw = w / 2
    pts = [(cx - hw, top), (cx + hw, top), (cx + hw * 0.92, top + h),
           (cx + w * 0.1, top + h), (cx, top + h * 0.45),
           (cx - w * 0.1, top + h), (cx - hw * 0.92, top + h)]
    cv.poly(pts, color)
    cv.rect(cx - hw, top, cx + hw, top + h * 0.14, shade(color, 0.78))
    cv.line(cx, top + h * 0.16, cx, top + h * 0.45, 5, shade(color, 0.78))
    cv.outline(pts, 6, INK)
    pins(cv, cx, top, w * 0.36)


def towel(cv, cx, top, w, h, color, stripe):
    pts = [(cx - w / 2, top), (cx + w / 2, top),
           (cx + w / 2, top + h), (cx - w / 2, top + h)]
    cv.poly(pts, color)
    for i, fy in enumerate((0.22, 0.45, 0.68)):
        cv.rect(cx - w / 2, top + h * fy, cx + w / 2,
                top + h * fy + 20, stripe if i % 2 == 0 else WHITE)
    cv.outline(pts, 6, INK)
    for fx in range(int(cx - w / 2) + 12, int(cx + w / 2), 24):
        cv.line(fx, top + h, fx, top + h + 20, 5, shade(color, 0.85))
    pins(cv, cx, top, w * 0.36)


def splash(cv, cx, cy, s):
    pts = []
    for k in range(16):
        a = k * math.pi / 8
        r = s if k % 2 == 0 else s * 0.42
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a) * 0.8))
    cv.poly(pts, RAIN_L)
    cv.ellipse(cx, cy, s * 0.4, s * 0.3, RAIN)
    for dx, dy, r in [(-s * 1.15, -s * 0.5, 11), (s * 1.1, -s * 0.65, 13),
                      (s * 0.9, s * 0.55, 10), (-s * 0.95, s * 0.6, 9),
                      (0, -s * 1.05, 10)]:
        cv.circle(cx + dx, cy + dy, r, RAIN)


def laundry(cv):
    # poles
    for px in (72, 952):
        cv.rect(px - 10, 348, px + 10, 892, WOOD)
        cv.rect(px - 34, 348, px + 34, 366, shade(WOOD, 0.85))
    # sagging line
    prev = None
    for x in range(72, 953, 16):
        p = (x, line_y(x))
        if prev:
            cv.line(prev[0], prev[1], p[0], p[1], 6, INK)
        prev = p
    # a full line of fresh laundry, big and colourful
    shirt(cv, 178, line_y(178) + 8, 168, 205, (238, 64, 64))
    pants(cv, 322, line_y(322) + 8, 128, 225, (52, 96, 205))
    shirt(cv, 462, line_y(462) + 8, 168, 205, (255, 190, 36))
    shirt(cv, 618, line_y(618) + 8, 178, 215, WHITE)      # the victim
    towel(cv, 762, line_y(762) + 8, 128, 205, (32, 178, 160), (255, 120, 160))
    pants(cv, 884, line_y(884) + 8, 118, 215, (138, 84, 205))
    # THE first fat drop, splashing dead-centre on the white shirt
    teardrop(cv, 618, line_y(618) + 62, 30)
    splash(cv, 618, line_y(618) + 128, 62)
    splash(cv, 884, line_y(884) + 120, 34)


def basket(cv):
    # empty laundry basket at the owner's feet: job JUST finished
    cx, top = 168, 902
    cv.ellipse(cx, top, 118, 30, shade(WOOD, 0.62))
    pts = [(cx - 118, top), (cx + 118, top), (cx + 92, top + 96),
           (cx - 92, top + 96)]
    cv.poly(pts, (232, 150, 74))
    cv.ellipse(cx, top, 104, 23, (94, 58, 34))
    for i in range(-3, 4):
        cv.line(cx + i * 30, top + 8, cx + i * 24, top + 92, 7,
                shade((232, 150, 74), 0.72))
    cv.rect(cx - 92, top + 44, cx + 92, top + 58, shade((232, 150, 74), 0.8))
    cv.outline(pts, 6, INK)
    cv.arc(cx, top + 10, 96, math.pi * 1.08, math.pi * 1.92, 8,
           shade(WOOD, 0.8))


def owner(cv):
    cx = 352
    # body: coral top, cropped by the frame bottom
    body = [(cx - 108, 792), (cx + 108, 792), (cx + 138, 1024),
            (cx - 138, 1024)]
    cv.poly(body, (240, 96, 110))
    cv.outline(body, 6, INK)
    cv.poly([(cx - 62, 880), (cx + 62, 880), (cx + 78, 1024),
             (cx - 78, 1024)], WHITE)  # apron
    # left arm down toward the empty basket
    cv.line(cx - 96, 820, cx - 168, 928, 44, (240, 96, 110))
    cv.line(cx - 150, 900, cx - 178, 946, 34, SKIN)
    cv.circle(cx - 180, 950, 24, SKIN)
    # right arm raised, still holding the LAST pink shirt by its collar
    cv.line(cx + 96, 818, cx + 196, 700, 44, (240, 96, 110))
    cv.line(cx + 178, 726, cx + 216, 668, 34, SKIN)
    shirt(cv, cx + 238, 662, 132, 158, (255, 130, 185), pins_on=False)
    cv.circle(cx + 220, 660, 25, SKIN)
    # neck + head
    cv.rect(cx - 26, 742, cx + 26, 800, shade(SKIN, 0.92))
    cv.circle(cx - 86, 688, 24, SKIN)
    cv.circle(cx + 86, 688, 24, SKIN)
    cv.ellipse(cx, 688, 88, 94, SKIN)
    # hair: bun + swept fringe
    cv.circle(cx - 74, 606, 36, HAIR)
    cv.ellipse(cx, 626, 90, 52, HAIR)
    cv.ellipse(cx + 6, 652, 84, 44, SKIN)
    cv.ellipse(cx - 30, 618, 62, 30, HAIR)
    # face: eyes rolled up at the cloud, slanted brows, flat annoyed mouth
    for ex in (cx - 36, cx + 38):
        cv.ellipse(ex, 682, 19, 23, WHITE)
        cv.circle(ex + 7, 668, 10, INK)
        cv.circle(ex + 10, 664, 3, WHITE)
    cv.line(cx - 60, 638, cx - 14, 652, 11, HAIR)
    cv.line(cx + 64, 636, cx + 16, 652, 11, HAIR)
    cv.line(cx + 2, 694, cx - 4, 716, 6, shade(SKIN, 0.78))
    cv.line(cx - 30, 742, cx + 34, 738, 9, (150, 70, 70))
    cv.ellipse(cx - 58, 722, 17, 11, (255, 168, 150))
    cv.ellipse(cx + 62, 720, 17, 11, (255, 168, 150))
    # one sweat/rain bead of disbelief on the forehead
    teardrop(cv, cx + 74, 650, 11)


def ground(cv):
    cv.ellipse(180, 902, 330, 62, GRASS)
    cv.ellipse(830, 908, 360, 66, GRASS)
    cv.rect(0, 940, W - 1, H - 1, GRASS_D)
    for x in range(30, 1000, 64):
        cv.poly([(x, 952), (x + 12, 916), (x + 24, 952)], GRASS_D)
    # first splash rings on the ground under the laundry
    for cx, cy, r in [(640, 948, 46), (820, 972, 56), (940, 940, 38)]:
        cv.ellipse(cx, cy, r, r * 0.28, RAIN_L)
        cv.ellipse(cx, cy, r * 0.62, r * 0.17, RAIN)


def render():
    cv = Canvas(W, H)
    sky(cv)
    sun(cv)
    cloud(cv)
    ground(cv)
    laundry(cv)
    rain(cv)
    owner(cv)
    basket(cv)  # in front, so the empty basket reads at thumbnail size
    return cv


def write_png(cv, path):
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)
        raw += cv.buf[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    os.chmod(path, 0o644)


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "/output/entry.png"
    write_png(render(), out)


if __name__ == "__main__":
    main()
