"""Deny Everything: a golden retriever, one exploded sofa cushion, zero remorse.

Pure-stdlib editorial cartoon renderer. Draws at 2x and box-downsamples to a
1024x1024 PNG so every bold shape lands with clean anti-aliased edges.
"""
import math as _m, os as _o, random as _r, struct as _s, zlib as _z

SS = 2                      # supersampling factor
W = H = 1024                # final picture is square
INK = (43, 30, 26)          # confident dark outline
TEAL_D = (18, 84, 92)
TEAL = (27, 116, 124)
TEAL_L = (64, 152, 154)
CREAM = (250, 238, 205)
FLOOR = (238, 199, 138)
FLOOR_D = (214, 168, 104)
SOFA = (176, 52, 42)
SOFA_D = (138, 36, 32)
SOFA_L = (205, 82, 62)
GOLD = (232, 164, 62)
GOLD_D = (196, 122, 38)
GOLD_XD = (160, 92, 30)
GOLD_L = (248, 199, 110)
CHEST = (252, 231, 188)
FLUFF = (255, 252, 244)
FLUFF_SH = (216, 226, 232)
NOSE = (52, 36, 34)


class Canvas:
    """Tiny RGB raster with scanline fills, authored in 1024-space."""

    def __init__(self):
        self.w = W * SS
        self.buf = bytearray(self.w * self.w * 3)

    def _span(self, y, x0, x1, col):
        if y < 0 or y >= self.w:
            return
        x0 = max(0, x0); x1 = min(self.w - 1, x1)
        if x1 < x0:
            return
        i = (y * self.w + x0) * 3
        n = x1 - x0 + 1
        if len(col) == 4:                       # alpha blend
            a = col[3] / 255.0
            for k in range(n):
                j = i + k * 3
                self.buf[j] = int(self.buf[j] * (1 - a) + col[0] * a)
                self.buf[j + 1] = int(self.buf[j + 1] * (1 - a) + col[1] * a)
                self.buf[j + 2] = int(self.buf[j + 2] * (1 - a) + col[2] * a)
        else:
            self.buf[i:i + n * 3] = bytes(col) * n

    def rect(self, x, y, w, h, col):
        x0, y0 = int(x * SS), int(y * SS)
        for yy in range(y0, int((y + h) * SS)):
            self._span(yy, x0, int((x + w) * SS) - 1, col)

    def ell(self, cx, cy, rx, ry, col, outline=None, ow=5):
        if outline:
            self.ell(cx, cy, rx + ow, ry + ow, outline)
        for yy in range(int((cy - ry) * SS), int((cy + ry) * SS) + 1):
            t = ((yy / SS) - cy) / ry
            if abs(t) >= 1:
                continue
            dx = rx * _m.sqrt(1 - t * t)
            self._span(yy, int((cx - dx) * SS), int((cx + dx) * SS), col)

    def poly(self, pts, col, outline=None, ow=5):
        if outline:
            self.curve(pts + [pts[0]], ow * 2, outline)
        ys = [p[1] for p in pts]
        for yy in range(int(min(ys) * SS), int(max(ys) * SS) + 1):
            y = yy / SS
            xs = []
            for (x1, y1), (x2, y2) in zip(pts, pts[1:] + pts[:1]):
                if (y1 <= y < y2) or (y2 <= y < y1):
                    xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
            xs.sort()
            for a, b in zip(xs[::2], xs[1::2]):
                self._span(yy, int(a * SS), int(b * SS), col)

    def rrect(self, x, y, w, h, r, col, outline=None, ow=5):
        if outline:
            self.rrect(x - ow, y - ow, w + 2 * ow, h + 2 * ow, r + ow, outline)
        self.rect(x + r, y, w - 2 * r, h, col)
        self.rect(x, y + r, w, h - 2 * r, col)
        for cx, cy in ((x + r, y + r), (x + w - r, y + r),
                       (x + r, y + h - r), (x + w - r, y + h - r)):
            self.ell(cx, cy, r, r, col)

    def seg(self, p, q, wdt, col):
        dx, dy = q[0] - p[0], q[1] - p[1]
        ln = _m.hypot(dx, dy) or 1.0
        nx, ny = -dy / ln * wdt / 2, dx / ln * wdt / 2
        self.poly([(p[0] + nx, p[1] + ny), (q[0] + nx, q[1] + ny),
                   (q[0] - nx, q[1] - ny), (p[0] - nx, p[1] - ny)], col)
        self.ell(p[0], p[1], wdt / 2, wdt / 2, col)
        self.ell(q[0], q[1], wdt / 2, wdt / 2, col)

    def curve(self, pts, wdt, col):
        for p, q in zip(pts, pts[1:]):
            self.seg(p, q, wdt, col)

    def arc(self, cx, cy, rx, ry, a0, a1, wdt, col, steps=26):
        pts = [(cx + rx * _m.cos(a0 + (a1 - a0) * i / steps),
                cy + ry * _m.sin(a0 + (a1 - a0) * i / steps))
               for i in range(steps + 1)]
        self.curve(pts, wdt, col)

    def fluff(self, cx, cy, r, rng, shade=True):
        """One cloud of cushion stuffing: overlapping puffs, soft grey base."""
        puffs = [(0, 0, 1.0), (-0.62, 0.18, 0.66), (0.62, 0.16, 0.7),
                 (-0.3, -0.42, 0.62), (0.34, -0.4, 0.66), (0, 0.34, 0.72)]
        if shade:
            for ox, oy, s in puffs:
                self.ell(cx + ox * r, cy + oy * r + r * 0.16,
                         r * s, r * s * 0.82, FLUFF_SH)
        for ox, oy, s in puffs:
            self.ell(cx + ox * r, cy + oy * r, r * s, r * s * 0.82, FLUFF)
        for _ in range(3):                      # little curl marks
            a = rng.uniform(0, 6.28)
            self.arc(cx + _m.cos(a) * r * 0.45, cy + _m.sin(a) * r * 0.3,
                     r * 0.22, r * 0.16, a, a + 3.6, 3.2, FLUFF_SH, 10)

    def feather(self, cx, cy, ang, ln):
        tip = (cx + _m.cos(ang) * ln, cy + _m.sin(ang) * ln)
        side = ang + 1.5708
        mid = (cx + _m.cos(ang) * ln * 0.5, cy + _m.sin(ang) * ln * 0.5)
        self.poly([(cx, cy),
                   (mid[0] + _m.cos(side) * ln * 0.22,
                    mid[1] + _m.sin(side) * ln * 0.22), tip,
                   (mid[0] - _m.cos(side) * ln * 0.22,
                    mid[1] - _m.sin(side) * ln * 0.22)], FLUFF)
        self.seg((cx, cy), tip, 2.6, FLUFF_SH)


FONT = {  # 5x7 block letters, only the glyphs the caption needs
    "I": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "#####"],
    "T": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."],
    "W": ["#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"],
    "A": [".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "S": [".####", "#....", "#....", ".###.", "....#", "....#", "####."],
    "L": ["#....", "#....", "#....", "#....", "#....", "#....", "#####"],
    "K": ["#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"],
    "E": ["#####", "#....", "#....", "####.", "#....", "#....", "#####"],
    "H": ["#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "N": ["#...#", "##..#", "##..#", "#.#.#", "#..##", "#..##", "#...#"],
    "G": [".####", "#....", "#....", "#.###", "#...#", "#...#", ".###."],
    "O": [".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "R": ["####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"],
    ".": [".....", ".....", ".....", ".....", ".....", ".##..", ".##.."],
    " ": ["....."] * 7,
}


def caption(cv, text, cy, scale=4):
    width = len(text) * 6 * scale - scale
    x = (W - width) / 2
    for ch in text:
        for row, line in enumerate(FONT[ch]):
            for col_i, px in enumerate(line):
                if px == "#":
                    cv.rect(x + col_i * scale, cy + row * scale,
                            scale, scale, INK)
        x += 6 * scale


def room(cv, rng):
    for i in range(0, 800, 8):                  # teal wall, gentle gradient
        t = i / 800
        col = tuple(int(TEAL_L[k] + (TEAL_D[k] - TEAL_L[k]) * t)
                    for k in range(3))
        cv.rect(0, i, W, 8, col)
    cv.rect(0, 792, W, 142, FLOOR)              # floor boards
    for x in range(60, W, 128):
        cv.seg((x, 800), (x - 46, 934), 4, FLOOR_D)
    cv.rect(0, 786, W, 10, TEAL_D)              # skirting line
    cv.ell(512, 884, 430, 62, (198, 74, 54))    # rug under the crime scene
    cv.ell(512, 884, 392, 50, (222, 108, 72))
    # crooked picture frame, knocked askew by the blast
    cx, cy, a = 150, 168, -0.16
    def rot(px, py):
        return (cx + px * _m.cos(a) - py * _m.sin(a),
                cy + px * _m.sin(a) + py * _m.cos(a))
    cv.poly([rot(-78, -62), rot(78, -62), rot(78, 62), rot(-78, 62)],
            (122, 74, 40), INK, 5)
    cv.poly([rot(-62, -46), rot(62, -46), rot(62, 46), rot(-62, 46)], CREAM)
    bx, by = rot(0, 0)                          # a bone, for the family portrait
    cv.seg(rot(-34, 12), rot(34, -12), 17, GOLD_D)
    for px, py in ((-40, 4), (-32, 22), (32, -22), (40, -4)):
        q = rot(px, py)
        cv.ell(q[0], q[1], 13, 13, GOLD_D)


def sofa(cv):
    cv.ell(512, 856, 448, 46, (0, 0, 0, 70))    # ground shadow
    for x in (150, 838):                        # stubby wooden legs
        cv.rrect(x, 806, 36, 52, 8, (110, 66, 38), INK, 4)
    cv.rrect(96, 348, 832, 330, 74, SOFA, INK, 6)          # backrest
    cv.rrect(126, 376, 772, 150, 56, SOFA_L)               # back cushion sheen
    for x in (378, 646):                                   # cushion seams
        cv.seg((x, 372), (x, 648), 7, SOFA_D)
    cv.rrect(112, 640, 800, 178, 44, SOFA_D, INK, 6)       # seat base
    cv.rrect(140, 606, 250, 92, 34, SOFA_L, INK, 5)        # surviving cushions
    cv.rrect(634, 606, 250, 92, 34, SOFA_L, INK, 5)
    cv.rrect(58, 492, 168, 326, 72, SOFA, INK, 6)          # arms
    cv.rrect(798, 492, 168, 326, 72, SOFA, INK, 6)
    cv.ell(142, 528, 66, 40, SOFA_L)
    cv.ell(882, 528, 66, 40, SOFA_L)
    for x in (142, 882):                                   # arm buttons
        cv.ell(x, 640, 11, 11, SOFA_D)
        cv.ell(x, 716, 11, 11, SOFA_D)


def wreckage(cv, rng):
    """The centre cushion, post-explosion: torn flaps and a fluff eruption."""
    left_flap = [(404, 618), (300, 586), (252, 648), (318, 664), (262, 716),
                 (352, 720), (330, 782), (428, 756), (420, 676)]
    right_flap = [(620, 618), (724, 586), (772, 648), (706, 664), (762, 716),
                  (672, 720), (694, 782), (596, 756), (604, 676)]
    cv.poly(left_flap, SOFA_D, INK, 5)
    cv.poly(right_flap, SOFA_D, INK, 5)
    cv.poly([(404, 618), (340, 640), (392, 700), (428, 756), (420, 676)],
            (96, 24, 22))
    cv.poly([(620, 618), (684, 640), (632, 700), (596, 756), (604, 676)],
            (96, 24, 22))
    for x, y in ((300, 600), (724, 600), (262, 700), (762, 700)):  # burst seams
        for k in range(5):
            a = rng.uniform(0, 6.28)
            cv.seg((x, y), (x + _m.cos(a) * 26, y + _m.sin(a) * 26), 4, CREAM)
    # a sprung coil, still boinging out of the wreck
    coil = [(262 + 24 * _m.sin(i * 1.9), 648 - i * 14) for i in range(9)]
    cv.curve(coil, 7, (90, 96, 104))
    # jagged tears ripped across both back cushions, stuffing spilling out
    for cx in (238, 786):
        tear = [(cx - 74, 452), (cx - 30, 428), (cx - 6, 458), (cx + 34, 432),
                (cx + 76, 456), (cx + 30, 478), (cx - 2, 462), (cx - 38, 484)]
        cv.poly(tear, (96, 24, 22), INK, 4)
        cv.fluff(cx - 34, 446, 30, rng)
        cv.fluff(cx + 40, 462, 24, rng)
    cv.fluff(512, 596, 118, rng)                # eruption mound behind the dog
    cv.fluff(322, 566, 88, rng)                 # stuffing bursting past his sides
    cv.fluff(702, 566, 88, rng)
    cv.fluff(392, 640, 76, rng)
    cv.fluff(634, 640, 76, rng)
    cv.fluff(788, 262, 30, rng)
    cv.fluff(742, 318, 22, rng)


def dog(cv, rng):
    # feathered tail sweeping out to the right, mid-wag: a banana plume
    spine = [(648 + 196 * t, 752 - 238 * t - 66 * _m.sin(t * 3.14159))
             for t in (i / 14 for i in range(15))]
    plume = ([(x + 30 * _m.sin(t * 3.14159), y - 6)
              for (x, y), t in zip(spine, (i / 14 for i in range(15)))]
             + [(x - 34 * _m.sin(t * 3.14159), y + 14)
                for (x, y), t in zip(spine[::-1],
                                     (i / 14 for i in range(14, -1, -1)))])
    cv.poly(plume, GOLD_L, INK, 5)
    for i in range(6):
        cv.arc(690 + i * 26, 700 - i * 30, 34, 18, 2.8, 5.2, 4.5, GOLD_D, 12)
    cv.ell(512, 716, 238, 158, GOLD, INK, 6)    # sitting haunches
    cv.ell(512, 596, 182, 216, GOLD, INK, 6)    # proud upright torso
    cv.ell(512, 640, 112, 172, CHEST)           # cream chest bib
    for i in range(6):                          # chest feathering, soft Vs
        y = 536 + i * 38
        cv.curve([(512 - 44 + i * 3, y), (512, y + 20), (512 + 44 - i * 3, y)],
                 4, (240, 205, 150))
    # left front leg planted straight; right paw draped over the torn flap
    cv.rrect(402, 636, 74, 218, 34, GOLD, INK, 5)
    cv.ell(439, 856, 56, 30, GOLD_L, INK, 5)
    cv.curve([(606, 648), (664, 706), (716, 748)], 72, INK)
    cv.curve([(606, 648), (664, 706), (716, 748)], 60, GOLD)
    cv.ell(728, 758, 58, 32, GOLD_L, INK, 5)
    for dx in (-26, 0, 26):                     # toe beans, unbothered
        cv.seg((439 + dx, 838), (439 + dx, 862), 4.5, GOLD_XD)
        cv.seg((728 + dx, 740), (728 + dx, 764), 4.5, GOLD_XD)
    cv.ell(330, 848, 58, 30, GOLD_L, INK, 5)    # hind paws splayed wide
    cv.ell(694, 848, 58, 30, GOLD_L, INK, 5)
    for px in (330, 694):
        for dx in (-20, 2, 24):
            cv.seg((px + dx, 832), (px + dx, 852), 4.5, GOLD_XD)
    # deflated cushion shells slumped flat beside his haunches
    cv.poly([(206, 828), (238, 788), (286, 806), (322, 782), (344, 824),
             (308, 852), (232, 854)], SOFA_D, INK, 5)
    cv.poly([(818, 828), (786, 788), (738, 806), (702, 782), (680, 824),
             (716, 852), (792, 854)], SOFA_D, INK, 5)
    cv.fluff(272, 792, 36, rng)                 # last stuffing escaping the shells
    cv.fluff(752, 792, 36, rng)
    # head, held high
    for sgn in (-1, 1):                         # long floppy retriever ears
        ear = [(512 + sgn * 104, 228), (512 + sgn * 168, 258),
               (512 + sgn * 194, 356), (512 + sgn * 186, 462),
               (512 + sgn * 150, 524), (512 + sgn * 108, 512),
               (512 + sgn * 100, 408), (512 + sgn * 108, 296)]
        cv.poly(ear, GOLD_D, INK, 6)
        inner = [(512 + sgn * 128, 292), (512 + sgn * 164, 340),
                 (512 + sgn * 160, 452), (512 + sgn * 128, 484),
                 (512 + sgn * 118, 392)]
        cv.poly(inner, (214, 150, 74))
        for i in range(4):
            cv.arc(512 + sgn * 148, 330 + i * 46, 30, 40,
                   1.2 if sgn < 0 else 2.2, 4.4 if sgn < 0 else 5.4,
                   4, GOLD_XD, 12)
    cv.ell(512, 356, 168, 156, GOLD, INK, 6)    # skull
    cv.ell(512, 300, 128, 92, GOLD_L)           # forehead light
    cv.ell(512, 440, 104, 74, CHEST, INK, 5)    # broad cream muzzle
    cv.ell(512, 404, 46, 32, NOSE, INK, 4)      # nose
    cv.ell(496, 392, 15, 9, (255, 255, 255))
    cv.seg((512, 434), (512, 464), 6, INK)      # smug asymmetric mouth
    cv.arc(482, 452, 34, 22, 0.2, 2.2, 6, INK, 14)
    cv.arc(552, 444, 44, 26, 0.9, 2.9, 7, INK, 14)
    cv.seg((588, 462), (600, 448), 6, INK)      # the smirk's little hook
    for sgn, brow_y in ((-1, 282), (1, 250)):   # one brow raised, one flat: smug
        ex = 512 + sgn * 74
        cv.ell(ex, 336, 34, 27, (255, 255, 255), INK, 5)
        cv.ell(ex - 16, 344, 15, 16, INK)       # pupils slid sideways: side-eye
        cv.ell(ex - 21, 336, 5, 6, (255, 255, 255))
        # heavy half-lids slanting down toward the nose: unimpressed royalty
        lid = [(ex - 36, 318 - sgn * 7), (ex + 36, 318 + sgn * 7),
               (ex + 30, 296), (ex - 30, 296)]
        cv.poly(lid, GOLD)
        cv.seg((ex - 36, 318 - sgn * 7), (ex + 36, 318 + sgn * 7), 6, INK)
        cv.arc(ex, brow_y + 22, 42, 24, 3.7, 5.7, 8, GOLD_XD, 14)
    for i in range(5):                          # cheek feather strokes
        cv.arc(392, 420 + i * 22, 30, 16, 2.4, 4.6, 4, GOLD_D, 10)
        cv.arc(632, 420 + i * 22, 30, 16, 4.8, 7.0, 4, GOLD_D, 10)
    cv.fluff(512, 196, 34, rng)                 # fluff tuft parked on his head
    cv.fluff(574, 392, 26, rng)                 # and one stuck to his cheek


def scatter(cv, rng):
    """Fluff everywhere the eye lands: air, arms, seat, floor drifts."""
    airborne = [(196, 300, 40), (842, 262, 46), (742, 150, 34), (300, 128, 30),
                (902, 420, 38), (118, 452, 34), (660, 96, 26), (392, 84, 24)]
    for x, y, r in airborne:
        cv.fluff(x, y, r, rng)
    for x, y, r in ((150, 500, 44), (880, 500, 44), (232, 676, 52),
                    (796, 676, 52), (548, 848, 32)):
        cv.fluff(x, y, r, rng)
    for x, y, r in ((150, 892, 66), (862, 884, 58), (322, 918, 48),
                    (712, 914, 56), (516, 926, 50), (60, 838, 38),
                    (966, 842, 40)):
        cv.fluff(x, y, r, rng)
    for _ in range(46):                         # drifting feathers + motes
        x, y = rng.uniform(40, 984), rng.uniform(50, 880)
        if 330 < x < 694 and 180 < y < 880:
            continue                            # keep the dog himself clean-ish
        cv.feather(x, y, rng.uniform(0, 6.28), rng.uniform(18, 34))
    for x, y in ((262, 222), (772, 356), (168, 618), (866, 640)):
        for k in range(3):                      # cartoon motion ticks
            a = -0.7 + k * 0.55
            cv.seg((x + _m.cos(a) * 34, y + _m.sin(a) * 34),
                   (x + _m.cos(a) * 58, y + _m.sin(a) * 58), 6, CREAM)


def paint_the_denial():
    rng = _r.Random(20261215)
    cv = Canvas()
    room(cv, rng)
    sofa(cv)
    wreckage(cv, rng)
    dog(cv, rng)
    scatter(cv, rng)
    cv.rect(0, 934, W, 90, CREAM)               # caption strip
    cv.rect(0, 934, W, 7, INK)
    caption(cv, "IT WAS LIKE THIS WHEN I GOT HERE.", 962)
    raw = bytearray()
    src, sw = cv.buf, cv.w
    for y in range(H):                          # box downsample 2x -> 1x
        raw.append(0)
        for x in range(W):
            i = (y * 2 * sw + x * 2) * 3
            j = i + sw * 3
            raw += bytes(((src[i] + src[i + 3] + src[j] + src[j + 3]) >> 2,
                          (src[i + 1] + src[i + 4] + src[j + 1] + src[j + 4]) >> 2,
                          (src[i + 2] + src[i + 5] + src[j + 2] + src[j + 5]) >> 2))
    def chunk(tag, data):
        return (_s.pack(">I", len(data)) + tag + data
                + _s.pack(">I", _z.crc32(tag + data) & 0xffffffff))
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", _s.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", _z.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    out = _o.environ.get("MAKEFUN_OUTPUT_DIR") or (
        "/output" if _o.path.isdir("/output") else ".")
    _o.makedirs(out, exist_ok=True)
    with open(_o.path.join(out, "entry.png"), "wb") as fh:
        fh.write(png)


if __name__ == "__main__":
    paint_the_denial()
