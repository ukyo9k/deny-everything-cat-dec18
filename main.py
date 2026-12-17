#!/usr/bin/env python3
"""Deny Everything: The Cat on the Keyboard.

Pure standard-library procedural illustration. The whole scene is drawn
shape by shape on a 2x supersampled raster, box-downsampled to 1024x1024,
and written as a PNG with zlib/struct. No image assets, no network.
"""
import math
import os
import struct
import zlib

SS = 2                 # supersample factor
W = H = 1024 * SS      # working raster; output is 1024x1024

# palette (r, g, b)
INK      = (43, 26, 34)
WALL_TOP = (44, 34, 74)
WALL_BOT = (104, 58, 52)
DESK     = (146, 88, 52)
DESK_D   = (112, 63, 38)
MONITOR  = (30, 32, 52)
SCREEN_T = (196, 244, 238)
SCREEN_B = (128, 216, 224)
SCREEN_TX = (24, 74, 96)
KB_BASE  = (52, 54, 84)
KB_TOP   = (76, 80, 118)
KEY      = (244, 238, 222)
KEY_SH   = (196, 188, 168)
KEY_PINK = (248, 168, 188)
KEY_TEAL = (128, 220, 208)
KEY_YEL  = (252, 214, 110)
ORANGE   = (246, 150, 58)
ORANGE_D = (214, 106, 34)
ORANGE_L = (252, 184, 96)
CREAM    = (255, 240, 214)
PINK     = (248, 138, 158)
PINK_D   = (226, 96, 124)
WHITE    = (255, 255, 255)
GOLD     = (255, 205, 64)
BLUE     = (110, 196, 250)


class Canvas:
    def __init__(self):
        self.px = bytearray(W * H * 3)

    def _span(self, y, x0, x1, col, alpha=255):
        if y < 0 or y >= H:
            return
        x0 = max(0, x0); x1 = min(W - 1, x1)
        if x1 < x0:
            return
        i = (y * W + x0) * 3
        n = x1 - x0 + 1
        if alpha >= 255:
            self.px[i:i + n * 3] = bytes(col) * n
        else:
            a = alpha / 255.0
            for k in range(n):
                j = i + k * 3
                self.px[j]     = int(self.px[j]     * (1 - a) + col[0] * a)
                self.px[j + 1] = int(self.px[j + 1] * (1 - a) + col[1] * a)
                self.px[j + 2] = int(self.px[j + 2] * (1 - a) + col[2] * a)

    # all public coords are in 1024-space, scaled by SS internally
    def rect(self, x, y, w, h, col, alpha=255):
        for yy in range(int(y * SS), int((y + h) * SS)):
            self._span(yy, int(x * SS), int((x + w) * SS) - 1, col, alpha)

    def ellipse(self, cx, cy, rx, ry, col, alpha=255):
        for yy in range(int((cy - ry) * SS), int((cy + ry) * SS) + 1):
            t = ((yy / SS) - cy) / ry
            if abs(t) > 1:
                continue
            dx = rx * math.sqrt(1 - t * t)
            self._span(yy, int((cx - dx) * SS), int((cx + dx) * SS), col, alpha)

    def ring(self, cx, cy, rx, ry, thick, col, a0=0.0, a1=2 * math.pi):
        steps = max(24, int(abs(a1 - a0) * max(rx, ry) / 3))
        for s in range(steps + 1):
            a = a0 + (a1 - a0) * s / steps
            self.ellipse(cx + rx * math.cos(a), cy + ry * math.sin(a),
                         thick, thick, col)

    def poly(self, pts, col, alpha=255):
        ys = [p[1] for p in pts]
        for yy in range(int(min(ys) * SS), int(max(ys) * SS) + 1):
            y = yy / SS
            xs = []
            for i in range(len(pts)):
                x1, y1 = pts[i]; x2, y2 = pts[(i + 1) % len(pts)]
                if (y1 <= y < y2) or (y2 <= y < y1):
                    xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self._span(yy, int(xs[i] * SS), int(xs[i + 1] * SS), col, alpha)

    def rrect(self, x, y, w, h, r, col, alpha=255):
        for yy in range(int(y * SS), int((y + h) * SS)):
            yv = yy / SS
            dy = max(y + r - yv, yv - (y + h - r), 0)
            inset = r - math.sqrt(max(0.0, r * r - dy * dy)) if dy > 0 else 0
            self._span(yy, int((x + inset) * SS), int((x + w - inset) * SS) - 1,
                       col, alpha)

    def line(self, x1, y1, x2, y2, thick, col, alpha=255):
        dist = math.hypot(x2 - x1, y2 - y1)
        steps = max(2, int(dist / 2))
        for s in range(steps + 1):
            t = s / steps
            self.ellipse(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t,
                         thick, thick, col, alpha)

    def curve(self, pts, thick, col):
        """Quadratic-ish smooth path through pts (Catmull-Rom)."""
        p = [pts[0]] + list(pts) + [pts[-1]]
        for i in range(1, len(p) - 2):
            for s in range(21):
                t = s / 20
                x = 0.5 * ((2 * p[i][0]) + (-p[i-1][0] + p[i+1][0]) * t +
                           (2*p[i-1][0] - 5*p[i][0] + 4*p[i+1][0] - p[i+2][0]) * t*t +
                           (-p[i-1][0] + 3*p[i][0] - 3*p[i+1][0] + p[i+2][0]) * t**3)
                y = 0.5 * ((2 * p[i][1]) + (-p[i-1][1] + p[i+1][1]) * t +
                           (2*p[i-1][1] - 5*p[i][1] + 4*p[i+1][1] - p[i+2][1]) * t*t +
                           (-p[i-1][1] + 3*p[i][1] - 3*p[i+1][1] + p[i+2][1]) * t**3)
                self.ellipse(x, y, thick, thick, col)


# tiny 5x7 block font, only the glyphs the gibberish needs
FONT = {
 'a': "01110 10001 10001 11111 10001 10001 10001",
 'b': "11110 10001 10001 11110 10001 10001 11110",
 'c': "01110 10001 10000 10000 10000 10001 01110",
 'd': "11110 10001 10001 10001 10001 10001 11110",
 'e': "11111 10000 10000 11110 10000 10000 11111",
 'f': "11111 10000 10000 11110 10000 10000 10000",
 'g': "01110 10001 10000 10111 10001 10001 01111",
 'h': "10001 10001 10001 11111 10001 10001 10001",
 'i': "01110 00100 00100 00100 00100 00100 01110",
 'j': "00111 00010 00010 00010 00010 10010 01100",
 'k': "10001 10010 10100 11000 10100 10010 10001",
 'l': "10000 10000 10000 10000 10000 10000 11111",
 'm': "10001 11011 10101 10101 10001 10001 10001",
 'n': "10001 11001 10101 10011 10001 10001 10001",
 'o': "01110 10001 10001 10001 10001 10001 01110",
 'p': "11110 10001 10001 11110 10000 10000 10000",
 'q': "01110 10001 10001 10001 10101 10010 01101",
 'r': "11110 10001 10001 11110 10100 10010 10001",
 's': "01111 10000 10000 01110 00001 00001 11110",
 't': "11111 00100 00100 00100 00100 00100 00100",
 'u': "10001 10001 10001 10001 10001 10001 01110",
 'v': "10001 10001 10001 10001 10001 01010 00100",
 'w': "10001 10001 10001 10101 10101 11011 10001",
 'x': "10001 01010 00100 00100 00100 01010 10001",
 'y': "10001 10001 01010 00100 00100 00100 00100",
 'z': "11111 00001 00010 00100 01000 10000 11111",
 ';': "00000 01100 01100 00000 01100 01100 00100",
 ',': "00000 00000 00000 00000 01100 01100 00100",
 '.': "00000 00000 00000 00000 00000 01100 01100",
 '?': "01110 10001 00001 00110 00100 00000 00100",
 '!': "00100 00100 00100 00100 00100 00000 00100",
 ' ': "00000 00000 00000 00000 00000 00000 00000",
}


def draw_text(c, text, x, y, scale, col):
    cx = x
    for ch in text:
        rows = FONT.get(ch, FONT[' ']).split()
        for r, row in enumerate(rows):
            for i, bit in enumerate(row):
                if bit == '1':
                    c.rect(cx + i * scale, y + r * scale, scale, scale, col)
        cx += 6 * scale
    return cx


def star(c, cx, cy, r, col):
    pts = []
    for i in range(16):
        a = i * math.pi / 8
        rr = r if i % 2 == 0 else r * 0.42
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    c.poly(pts, col)


def keycap(c, x, y, w, h, col, letter=None, tilt=0):
    """One chunky keycap: shadow slab + top face (+ optional letter)."""
    if tilt:
        cx, cy = x + w / 2, y + h / 2
        ca, sa = math.cos(tilt), math.sin(tilt)
        def rot(px, py):
            return (cx + (px - cx) * ca - (py - cy) * sa,
                    cy + (px - cx) * sa + (py - cy) * ca)
        c.poly([rot(x, y + 7), rot(x + w, y + 7), rot(x + w, y + h + 7),
                rot(x, y + h + 7)], KEY_SH)
        c.poly([rot(x, y), rot(x + w, y), rot(x + w, y + h), rot(x, y + h)], col)
        if letter:
            draw_text(c, letter, cx - 10, cy - 14, 4, SCREEN_TX)
        return
    c.rrect(x, y + 7, w, h, 9, KEY_SH)
    c.rrect(x, y, w, h, 9, col)


def draw(c):
    # ---- room: warm wall gradient, desk -------------------------------
    for y in range(1024):
        t = y / 1023
        col = tuple(int(WALL_TOP[i] + (WALL_BOT[i] - WALL_TOP[i]) * t)
                    for i in range(3))
        c.rect(0, y, 1024, 1, col)
    # faint wall stars/dots
    for (x, y, r) in [(60, 120, 5), (955, 90, 6), (40, 330, 4), (975, 300, 5),
                      (90, 560, 4), (940, 540, 4), (150, 640, 3), (880, 650, 3)]:
        c.ellipse(x, y, r, r, (255, 220, 170), alpha=110)
    c.rect(0, 800, 1024, 224, DESK)
    c.rect(0, 800, 1024, 10, DESK_D)
    for y in (872, 940):
        c.rect(0, y, 1024, 5, DESK_D, alpha=160)

    # ---- monitor with gibberish ---------------------------------------
    c.ellipse(512, 270, 500, 285, SCREEN_B, alpha=28)      # screen glow halo
    c.rrect(64, 40, 896, 448, 30, MONITOR)
    c.rrect(64, 40, 896, 448, 30, MONITOR)
    for y in range(70, 458):                                # screen gradient
        t = (y - 70) / 388
        col = tuple(int(SCREEN_T[i] + (SCREEN_B[i] - SCREEN_T[i]) * t)
                    for i in range(3))
        c.rect(92, y, 840, 1, col)
    c.rrect(92, 70, 840, 44, 12, (240, 252, 250))           # title bar
    for i, col in enumerate([(248, 110, 110), (252, 200, 90), (120, 220, 150)]):
        c.ellipse(126 + i * 42, 92, 13, 13, col)
    draw_text(c, "asdfjkl;", 300, 78, 4, SCREEN_TX)         # filename = gibberish too
    # the crime, in big block letters (cat's head covers the middle)
    draw_text(c, "qwertyuiop", 150, 138, 11, SCREEN_TX)
    draw_text(c, "asd", 116, 238, 11, (200, 60, 90))
    draw_text(c, "kl;", 716, 238, 11, (200, 60, 90))
    draw_text(c, "zxc", 116, 338, 11, SCREEN_TX)
    draw_text(c, "nm,", 716, 338, 11, SCREEN_TX)
    # red squiggle under the middle line + blinking cursor block
    for x in range(116, 320, 14):
        c.line(x, 330 + (6 if (x // 14) % 2 else -2),
               x + 14, 330 + (-2 if (x // 14) % 2 else 6), 3.5, (226, 60, 80))
    c.rect(884, 338, 30, 72, SCREEN_TX)
    # monitor stand (mostly hidden behind the cat)
    c.poly([(462, 488), (562, 488), (592, 560), (432, 560)], MONITOR)

    # ---- keyboard ------------------------------------------------------
    c.poly([(48, 1006), (118, 742), (906, 742), (976, 1006)], KB_BASE)
    c.poly([(66, 990), (130, 758), (894, 758), (958, 990)], KB_TOP)
    rows = [(772, 44), (826, 48), (882, 52), (940, 56)]     # (y, key height)
    accents = {(0, 1): KEY_PINK, (0, 10): KEY_TEAL, (1, 0): KEY_YEL,
               (1, 11): KEY_PINK, (2, 2): KEY_TEAL, (2, 9): KEY_YEL,
               (3, 1): KEY_TEAL, (3, 10): KEY_PINK}
    for ri, (ry, kh) in enumerate(rows):
        t = (ry - 758) / 232
        lx = 130 - 64 * t + 16
        rx = 894 + 64 * t - 16
        n = 12
        kw = (rx - lx) / n
        for ki in range(n):
            if ri == 3 and 4 <= ki <= 7:
                continue                                    # spacebar zone
            col = accents.get((ri, ki), KEY)
            keycap(c, lx + ki * kw + 4, ry, kw - 8, kh - 12, col)
    # spacebar, squashed flat under the cat
    c.rrect(352, 946, 320, 40, 12, KEY_SH)
    c.rrect(352, 940, 320, 40, 12, KEY_PINK)

    # ---- tail curling round the right side ----------------------------
    c.curve([(720, 830), (880, 850), (940, 760), (905, 650), (835, 620)],
            40, INK)
    c.curve([(720, 830), (880, 850), (940, 760), (905, 650), (835, 620)],
            33, ORANGE)
    for (x, y) in [(905, 745), (918, 690), (880, 635)]:
        c.ellipse(x, y, 30, 16, ORANGE_D)
    c.ellipse(832, 618, 34, 30, CREAM)                      # tail tip

    # ---- body ----------------------------------------------------------
    c.ellipse(512, 712, 268, 238, INK)
    c.ellipse(512, 712, 256, 226, ORANGE)
    c.ellipse(512, 768, 158, 150, CREAM)                    # belly
    for (x, y, a) in [(300, 640, 0.5), (288, 716, 0.2), (724, 640, -0.5),
                      (736, 716, -0.2)]:
        c.line(x - 34 * math.cos(a), y - 34 * math.sin(a),
               x + 34 * math.cos(a), y + 34 * math.sin(a), 13, ORANGE_D)
    # hind feet planted on the outer keys
    for fx in (262, 762):
        c.ellipse(fx, 922, 76, 48, INK)
        c.ellipse(fx, 918, 68, 41, ORANGE_L)
        for dx in (-38, 0, 38):
            c.line(fx + dx, 894, fx + dx, 916, 5, ORANGE_D)

    # ---- raised left paw: the "wasn't me" wave -------------------------
    c.line(330, 660, 238, 520, 56, INK)
    c.line(330, 660, 238, 520, 47, ORANGE)
    c.line(268, 566, 300, 592, 12, ORANGE_D)                 # arm stripe
    # wave motion arcs
    c.ring(218, 452, 96, 96, 6, GOLD, math.radians(150), math.radians(235))
    c.ring(218, 452, 128, 128, 6, GOLD, math.radians(155), math.radians(228))
    c.ellipse(218, 452, 74, 80, INK)                        # paw pad facing viewer
    c.ellipse(218, 452, 66, 72, ORANGE_L)
    c.ellipse(218, 478, 34, 28, PINK)                       # main bean
    for dx, dy in [(-40, 428), (-14, 412), (14, 412), (40, 428)]:
        c.ellipse(218 + dx, dy, 12, 16, PINK)               # toe beans

    # ---- right foreleg: paw STILL planted on the keys -----------------
    c.line(648, 690, 668, 856, 58, INK)
    c.line(648, 690, 668, 856, 49, ORANGE)
    c.line(640, 756, 692, 762, 12, ORANGE_D)
    # keys crushed under the paw, tilted and glowing
    keycap(c, 596, 884, 66, 46, KEY_YEL, tilt=-0.16)
    keycap(c, 676, 890, 66, 46, KEY_TEAL, tilt=0.13)
    star(c, 590, 862, 30, GOLD)
    star(c, 752, 856, 24, GOLD)
    c.ellipse(670, 882, 82, 54, INK)                        # planted paw
    c.ellipse(670, 878, 74, 47, ORANGE_L)
    for dx in (-40, -13, 14, 41):
        c.line(670 + dx, 848, 670 + dx, 876, 5, ORANGE_D)

    # popped keycaps flying off
    keycap(c, 128, 660, 62, 52, KEY_PINK, letter='a', tilt=-0.5)
    keycap(c, 884, 512, 58, 50, KEY, letter='?', tilt=0.45)
    keycap(c, 96, 800, 56, 48, KEY_TEAL, letter='!', tilt=0.35)
    c.ring(160, 700, 58, 40, 5, WHITE, math.radians(200), math.radians(300))
    c.ring(912, 562, 48, 34, 5, WHITE, math.radians(240), math.radians(335))

    # ---- head ----------------------------------------------------------
    # ears, tipped slightly back/out (caught!)
    for sgn in (-1, 1):
        ex = 512 + sgn * 168
        c.poly([(ex - sgn * 96, 330), (ex + sgn * 62, 138),
                (ex + sgn * 118, 356)], INK)
        c.poly([(ex - sgn * 82, 322), (ex + sgn * 58, 160),
                (ex + sgn * 102, 344)], ORANGE)
        c.poly([(ex - sgn * 40, 310), (ex + sgn * 52, 196),
                (ex + sgn * 76, 326)], PINK)
    # tilted halo of innocence
    c.ring(512, 128, 104, 26, 13, INK)
    c.ring(512, 128, 104, 26, 9, GOLD)
    star(c, 640, 104, 20, GOLD)
    # skull + cheek fluff
    c.ellipse(512, 428, 246, 216, INK)
    c.ellipse(512, 428, 234, 204, ORANGE)
    for sgn in (-1, 1):
        c.poly([(512 + sgn * 210, 470), (512 + sgn * 286, 540),
                (512 + sgn * 196, 566)], ORANGE)
        c.poly([(512 + sgn * 216, 540), (512 + sgn * 272, 606),
                (512 + sgn * 176, 618)], ORANGE)
    # forehead stripes
    for dx, ln in [(-72, 52), (0, 64), (72, 52)]:
        c.line(512 + dx, 246, 512 + dx, 246 + ln, 14, ORANGE_D)
    # muzzle
    c.ellipse(512, 528, 138, 92, CREAM)
    c.ellipse(512, 492, 26, 17, PINK_D)                     # nose
    c.line(512, 508, 512, 524, 5, INK)
    c.ellipse(512, 548, 17, 21, INK)                        # tiny "o" of denial
    c.ellipse(512, 548, 10, 14, (120, 52, 60))
    # blush
    c.ellipse(352, 512, 44, 24, PINK, alpha=150)
    c.ellipse(672, 512, 44, 24, PINK, alpha=150)
    # whiskers
    for sgn in (-1, 1):
        for dy, tilt in [(-16, -26), (4, 0), (24, 26)]:
            c.line(512 + sgn * 92, 516 + dy,
                   512 + sgn * 268, 516 + dy + tilt, 5, WHITE)
    # huge innocent eyes, pupils slid up-and-away ("who, me?")
    for ex in (418, 606):
        c.ellipse(ex, 424, 68, 84, INK)
        c.ellipse(ex, 424, 60, 76, WHITE)
        c.ellipse(ex - 24, 394, 30, 42, INK)                # pupil, up-left
        c.ellipse(ex - 34, 376, 12, 16, WHITE)              # highlights
        c.ellipse(ex - 8, 414, 6, 8, WHITE)
        c.ring(ex, 424, 62, 78, 6, INK,
               math.radians(195), math.radians(345))        # upper lid line
    # raised innocent brows, inner ends up
    c.curve([(352, 322), (398, 292), (452, 288), (476, 302)], 10, INK)
    c.curve([(672, 322), (626, 292), (572, 288), (548, 302)], 10, INK)
    # sweat drop of the truly innocent
    c.poly([(782, 300), (752, 356), (812, 356)], INK)
    c.ellipse(782, 362, 30, 30, INK)
    c.poly([(782, 312), (760, 354), (804, 354)], BLUE)
    c.ellipse(782, 360, 23, 23, BLUE)
    c.ellipse(772, 350, 7, 10, WHITE)


def render():
    c = Canvas()
    draw(c)
    # box downsample 2x2 -> 1024x1024
    out = bytearray(1024 * 1024 * 3)
    src = c.px
    for y in range(1024):
        r0 = (2 * y) * W * 3
        r1 = (2 * y + 1) * W * 3
        o = y * 1024 * 3
        for x in range(1024):
            i0 = r0 + 6 * x
            i1 = r1 + 6 * x
            j = o + 3 * x
            out[j]     = (src[i0]     + src[i0 + 3] + src[i1]     + src[i1 + 3]) >> 2
            out[j + 1] = (src[i0 + 1] + src[i0 + 4] + src[i1 + 1] + src[i1 + 4]) >> 2
            out[j + 2] = (src[i0 + 2] + src[i0 + 5] + src[i1 + 2] + src[i1 + 5]) >> 2
    return bytes(out)


def write_png(path, rgb):
    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data +
                struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))
    raw = bytearray()
    stride = 1024 * 3
    for y in range(1024):
        raw.append(0)
        raw += rgb[y * stride:(y + 1) * stride]
    png = (b"\x89PNG\r\n\x1a\n" +
           chunk(b"IHDR", struct.pack(">IIBBBBB", 1024, 1024, 8, 2, 0, 0, 0)) +
           chunk(b"IDAT", zlib.compress(bytes(raw), 9)) +
           chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    rgb = render()
    try:
        os.makedirs("/output", exist_ok=True)
        path = "/output/entry.png"
        size = write_png(path, rgb)
    except OSError:
        path = "entry.png"
        size = write_png(path, rgb)
    print(f"wrote {path} ({size} bytes, 1024x1024)")


if __name__ == "__main__":
    main()
