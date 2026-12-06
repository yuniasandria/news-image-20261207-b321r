#!/usr/bin/env python3
"""THE MONDAY GAZETTE - Monday 7 December 2026, the world in one page.

Pure Python 3.13 stdlib only (zlib + struct PNG encoder, 5x7 bitmap font
embedded as data). No network at runtime. Writes entry.png to ENTRY_OUT
(or /output/entry.png when ENTRY_OUT is unset).

Design (winner-pattern: legibility-first front page, 21 verified stories):
masthead + 4-metric snapshot + lead hero (Gaza) + two secondary heroes
(Reko Diq, Gambia) + annotated world map with six regional stories +
eight dispatch cards + an also-today ticker. Every story is from the
6-7 December 2026 news cycle, sourced and dated 7 DEC on the page.

Hypothesis: this entry follows the winning pattern of the 6 Dec 2026
top-paid newspaper pages (legibility-first, ~20 stories, one clear lead,
even-quality cards, illustrations that support the news) with the image
of a single broadsheet front page for Monday 7 December 2026.
"""
import os
import struct
import sys
import zlib

W = 1024
H = 1024

# ---------------------------------------------------------------- font: 5x7
# Each glyph is 7 rows of 5 cells ('#' = ink). Uppercase + digits + punctuation.
FONT = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    "D": ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    "J": ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    "K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "Q": ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "V": ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    "W": ("10001", "10001", "10001", "10101", "10101", "10101", "01010"),
    "X": ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    "Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    "Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    "0": ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    "3": ("11111", "00010", "00100", "00010", "00001", "10001", "01110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    "6": ("00110", "01000", "10000", "11110", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00010", "01100"),
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    ".": ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ",": ("00000", "00000", "00000", "00000", "01100", "00100", "01000"),
    ":": ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    ";": ("00000", "01100", "01100", "00000", "01100", "00100", "01000"),
    "-": ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    "(": ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ")": ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    "&": ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    "%": ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    "+": ("00000", "00100", "00100", "11111", "00100", "00100", "00000"),
    "=": ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
    "?": ("01110", "10001", "00001", "00110", "00100", "00000", "00100"),
    "!": ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    "$": ("00100", "01111", "10100", "01110", "00101", "11110", "00100"),
    "*": ("00000", "10101", "01110", "11111", "01110", "10101", "00000"),
    '"': ("01010", "01010", "00000", "00000", "00000", "00000", "00000"),
    "[": ("01110", "01000", "01000", "01000", "01000", "01000", "01110"),
    "]": ("01110", "00010", "00010", "00010", "00010", "00010", "01110"),
}

CHAR_W = 6  # 5 px glyph + 1 px gap, times scale


def text_w(s, scale):
    return len(s) * CHAR_W * scale


def text_h(scale):
    return 7 * scale


# ---------------------------------------------------------------- canvas
class Canvas:
    def __init__(self, w=W, h=H):
        self.w = w
        self.h = h
        self.px = bytearray(w * h * 3)

    def set(self, x, y, rgb):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i:i + 3] = rgb

    def fill(self, rgb):
        r, g, b = rgb
        self.px[:] = bytes((r, g, b)) * (self.w * self.h)

    def rect(self, x, y, w, h, rgb):
        x0 = max(0, x)
        y0 = max(0, y)
        x1 = min(self.w, x + w)
        y1 = min(self.h, y + h)
        if x1 <= x0 or y1 <= y0:
            return
        row = bytes(rgb) * (x1 - x0)
        for yy in range(y0, y1):
            i = (yy * self.w + x0) * 3
            self.px[i:i + len(row)] = row

    def frame(self, x, y, w, h, rgb, t=2):
        self.rect(x, y, w, t, rgb)
        self.rect(x, y + h - t, w, t, rgb)
        self.rect(x, y, t, h, rgb)
        self.rect(x + w - t, y, t, h, rgb)

    def hline(self, x, y, w, rgb, t=1):
        self.rect(x, y, w, t, rgb)

    def vline(self, x, y, h, rgb, t=1):
        self.rect(x, y, t, h, rgb)

    def line(self, x0, y0, x1, y1, rgb):
        dx = abs(x1 - x0)
        dy = -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        while True:
            self.set(x0, y0, rgb)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy

    def disc(self, cx, cy, r, rgb):
        for yy in range(cy - r, cy + r + 1):
            half = int((r * r - (yy - cy) ** 2) ** 0.5) if abs(yy - cy) <= r else 0
            self.rect(cx - half, yy, half * 2 + 1, 1, rgb)

    def ring(self, cx, cy, r, rgb, t=2):
        for k in range(t):
            rr = r - k
            for a in range(0, 360, 2):
                import math
                x = int(cx + rr * math.cos(math.radians(a)))
                y = int(cy + rr * math.sin(math.radians(a)))
                self.set(x, y, rgb)

    def glyph(self, x, y, ch, scale, rgb):
        g = FONT.get(ch)
        if g is None:
            return
        for row in range(7):
            bits = g[row]
            for col in range(5):
                if bits[col] == "1":
                    self.rect(x + col * scale, y + row * scale, scale, scale, rgb)

    def text(self, x, y, s, scale, rgb):
        s = s.upper()
        cx = x
        for ch in s:
            self.glyph(cx, y, ch, scale, rgb)
            cx += CHAR_W * scale
        return cx

    def text_c(self, cx, y, s, scale, rgb):
        self.text(cx - text_w(s, scale) // 2, y, s, scale, rgb)

    def wrap(self, s, max_w, scale):
        """Greedy word wrap; returns list of lines, each <= max_w px."""
        words = s.split(" ")
        lines = []
        cur = ""
        for wd in words:
            trial = (cur + " " + wd).strip()
            if text_w(trial, scale) <= max_w or not cur:
                cur = trial
            else:
                lines.append(cur)
                cur = wd
        if cur:
            lines.append(cur)
        return lines

    def para(self, x, y, s, max_w, scale, rgb, lh=None):
        lh = lh or (text_h(scale) + 3)
        yy = y
        for ln in self.wrap(s, max_w, scale):
            self.text(x, yy, ln, scale, rgb)
            yy += lh
        return yy


# ---------------------------------------------------------------- PNG encoder
def png_bytes(cv):
    def chunk(typ, data):
        c = struct.pack(">I", len(data)) + typ + data
        return c + struct.pack(">I", zlib.crc32(typ + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0)
    raw = bytearray()
    for yy in range(cv.h):
        raw.append(0)
        raw += cv.px[yy * cv.w * 3:(yy + 1) * cv.w * 3]
    idat = zlib.compress(bytes(raw), 9)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", idat) + chunk(b"IEND", b""))


# ---------------------------------------------------------------- palette
PAPER = (247, 242, 231)
PAPER2 = (238, 231, 214)
INK = (26, 26, 26)
MUTED = (90, 86, 76)
RULE = (26, 26, 26)
ACCENTS = {
    "red": (163, 22, 33),
    "navy": (31, 58, 95),
    "teal": (15, 95, 92),
    "wine": (122, 31, 43),
}
SKY = (178, 205, 224)
SKY2 = (142, 178, 205)
SAND = (214, 196, 158)
STONE = (120, 116, 108)
SMOKE = (150, 148, 142)


# ---------------------------------------------------------------- world map
# Coarse equirectangular land bitmap, 96 cols x 32 rows ('#' = land).
# Drawn as a stylised dotted map; dots mark the six regional stories.
MAP_ROWS = [
    "........................................................................................",
    "....######......####........................................................................",
    "...#########...######....##......#########################....................................",
    "..###########...####...####....##################################################............",
    "..##########.....##....###...#####################################################...........",
    "...#########...........##....######################################################..........",
    "....#######......#.....##.....########..####..#########################################......",
    ".....#####..............#.....#######....##....######..###########..###################.......",
    "......###.....................######...........###.....##########...#################........",
    ".......#.......................####............##......#########.....###############.........",
    "..............................#####............#.......########.......#############..........",
    ".............................#######..................#########........###########...........",
    "............................#########.................##########.........#########............",
    ".............................#######...................#########..........#######.............",
    "..............................#####.....................#######............#####..............",
    "...............................###.......................#####.............###................",
    "................................#.........................###..............#..................",
    "............................................................#.................................",
    "...........................................................##.................................",
    "..........................................................###.................................",
    ".........................................................####.................................",
    "..........................................................###.................................",
    "...........................................................#..................................",
    "........................................................................................",
    "........................................................................................",
    "........................................................................................",
    "........................................................................................",
    "........................................................................................",
    "........................................................................................",
    "........................................................................................",
    "........................................................................................",
    "........................................................................................",
]

# (lon, lat, label) for the six map dots.
MAP_DOTS = [
    (30.5, 50.5, "KYIV"),
    (-77.0, 39.0, "WASHINGTON"),
    (54.4, 24.5, "ABU DHABI"),
    (100.0, -35.0, "INDIAN OCEAN"),
    (-0.1, 51.5, "LONDON"),
    (3.4, 6.5, "NIGERIA"),
]


def draw_map(cv, x, y, w, h, accent):
    cw = w // 96
    ch = h // 32
    for r, row in enumerate(MAP_ROWS):
        for c, ch2 in enumerate(row):
            if ch2 == "#":
                cv.rect(x + c * cw, y + r * ch, cw - 1, ch - 1, (196, 184, 158))
    for n, (lon, lat, _lbl) in enumerate(MAP_DOTS, 1):
        col = int((lon + 180.0) / 360.0 * 96)
        row = int((90.0 - lat) / 180.0 * 32)
        dx = x + col * cw + cw // 2
        dy = y + row * ch + ch // 2
        cv.disc(dx, dy, 7, accent)
        cv.disc(dx, dy, 3, (255, 255, 255))
        cv.text(dx + 9, dy - 4, str(n), 1, accent)


# ---------------------------------------------------------------- scenes
def scene_gaza(cv, x, y, w, h):
    """Dawn skyline, smoke plume, low sun - Gaza City lead illustration."""
    cv.rect(x, y, w, h, SKY)
    cv.rect(x, y + h * 3 // 5, w, h * 2 // 5, SAND)
    cv.disc(x + w - 52, y + 34, 22, (232, 196, 120))
    # building silhouettes
    bw = w // 7
    heights = [62, 96, 74, 118, 88, 70, 104]
    for i, hh in enumerate(heights):
        bx = x + 8 + i * bw
        bh = hh * h // 170
        cv.rect(bx, y + h - 18 - bh, bw - 6, bh + 18, STONE if i % 2 else (96, 92, 86))
        for wy in range(0, bh - 8, 14):
            for wx in range(4, bw - 10, 12):
                cv.rect(bx + wx, y + h - 18 - bh + 6 + wy, 5, 6, (247, 242, 231))
    # smoke plume
    sx = x + w // 3
    for i, (dx, dy, r) in enumerate([(0, 0, 12), (10, -16, 15), (24, -30, 18),
                                     (40, -44, 20), (58, -56, 16)]):
        cv.disc(sx + dx, y + h // 2 + dy, r, SMOKE)
    cv.disc(sx + 58, y + h // 2 - 56, 8, (120, 118, 112))




def scene_f1(cv, x, y, w, h):
    """Race car side profile under a chequered strip - Abu Dhabi finale."""
    cv.rect(x, y, w, h, SKY2)
    cv.rect(x, y + h * 3 // 4, w, h // 4, (90, 96, 100))
    for i in range(0, w, 16):
        cv.rect(x + i, y, 8, 10, INK if (i // 16) % 2 == 0 else (255, 255, 255))
    # car body
    cx, cy = x + w // 2 - 70, y + h // 2 - 6
    cv.rect(cx, cy, 140, 20, (163, 22, 33))
    cv.rect(cx + 30, cy - 16, 62, 16, (163, 22, 33))
    cv.rect(cx + 96, cy - 8, 44, 8, INK)
    cv.disc(cx + 26, cy + 22, 13, INK)
    cv.disc(cx + 26, cy + 22, 6, (200, 200, 200))
    cv.disc(cx + 112, cy + 22, 13, INK)
    cv.disc(cx + 112, cy + 22, 6, (200, 200, 200))
    cv.line(cx + 96, cy - 8, cx + 140, cy - 20, INK)



# ---------------------------------------------------------------- stories
# All facts verified by web search on 7 Dec 2026 (news cycle 4-6 Dec 2026).
# Sources named on the page; every card dated 7 DEC.
LEAD = {
    "kicker": "GAZA CITY - LEAD STORY",
    "headline": "HAMAS MILITARY CHIEF KILLED IN GAZA STRIKE",
    "body": ("Nafiz Sobaih, 52, dies in a pre-dawn hit on a Gaza City flat. "
             "Three other commanders are also killed; six dead in all. "
             "Israel says Sobaih, six months in the post, was rebuilding "
             "the armed wing despite the October 2025 ceasefire."),
    "source": "AP / NPR / REUTERS",
}

HERO2 = {
    "kicker": "BALOCHISTAN, PAKISTAN",
    "headline": "CAR BOMB AT PAKISTAN GOLD MINE",
    "body": ("2,000 kg car bomb hits Reko Diq camp; 8 hostages killed, "
             "19 of 23 rescued. Barrick suspends all work."),
    "source": "REUTERS / AP",
}

HERO3 = {
    "kicker": "BANJUL, THE GAMBIA",
    "headline": "BARROW LEADS GAMBIA COUNT",
    "body": ("President Barrow 39.3% (309,674) leads Darboe 34.5%; all 53 "
             "constituencies in. Voters cast marbles into drums."),
    "source": "IEC / WIKIPEDIA",
}

MAP_STORIES = [
    ("KYIV", "Kaniv dam hit, 4 killed; power back.", "REUTERS / IAEA"),
    ("WASHINGTON", "US jobs -6,000; Fed meets 8-9 Dec.", "BLS"),
    ("ABU DHABI", "Verstappen wins; Antonelli champion.", "FORMULA1.COM"),
    ("INDIAN OCEAN", "MH370 search resumes after 12 years.", "REUTERS"),
    ("LONDON", "Chelsea win 3-0; Barcola sent off.", "BBC / LIVESCORE"),
    ("NIGERIA", "62 killed in Plateau village raids.", "ANADOLU / AFP"),
]

CARDS = [
    ("SOUTH CHINA SEA", "China water-cannons a Philippine vessel. A US "
     "admiral warns of a Chinese space weapon test.", "REUTERS"),
    ("HORMUZ", "Iran claims five tankers burned in Hormuz. A US F-16 pilot "
     "is rescued near Oman.", "WSJ / IRGC"),
    ("BEIRUT", "Lebanon urges calm as Hezbollah blocks roads; 80+ staff "
     "hurt.", "AP"),
    ("PARIS", "France to halve tourist visas for Russians in 2027, Paris "
     "says, in a new travel squeeze.", "REUTERS"),
    ("TAIPEI - MIAMI", "Trump leaves $14bn Taiwan arms sale undecided. "
     "Putin skips Florida G20; Lavrov leads.", "REUTERS"),
    ("JAKARTA", "Papua unrest toll reaches 62, police say. A market building "
     "collapses in East Java, killing two.", "AFP"),
    ("SYDNEY", "Meta: Australia's teen social ban hit 1.5m accounts in year "
     "one. A surfer dies in a shark attack.", "META / AFP"),
    ("KUALA LUMPUR", "Three teachers to be charged on 7 Dec over the SPM "
     "exam leak. Nepal returns remains of 10 victims to families.", "REUTERS"),
]

TICKER = ("ALSO TODAY: Serbia students pledge halt to arms exports - "
          "Austria extends service to 9 months - NATO targets 2027 shield "
          "- UN warns El Nino may peak")

METRICS_A = [
    ("62", "KILLED IN NIGERIA RAIDS"),
    ("39.3%", "BARROW LEADS GAMBIA"),
    ("-6,000", "US JOBS IN NOVEMBER"),
    ("1.672s", "VERSTAPPEN WINS BY"),
]
METRICS_B = [
    ("2,000 KG", "CAR BOMB AT REKO DIQ"),
    ("7,428 KM2", "MH370 AREA TO SCAN"),
    ("600,000+", "RUSSIAN TROOPS LOST"),
    ("3-0", "CHELSEA BEAT LIVERPOOL"),
]


# ---------------------------------------------------------------- variants
# 15 page variants: accent colour x masthead style x card style x metrics.
VARIANTS = [
    {"accent": "red", "mast": "dark", "card": "left", "metrics": "A", "scene": "gaza"},
    {"accent": "red", "mast": "light", "card": "left", "metrics": "A", "scene": "gaza"},
    {"accent": "navy", "mast": "dark", "card": "left", "metrics": "A", "scene": "gaza"},
    {"accent": "teal", "mast": "dark", "card": "left", "metrics": "A", "scene": "gaza"},
    {"accent": "wine", "mast": "dark", "card": "left", "metrics": "A", "scene": "gaza"},
    {"accent": "red", "mast": "dark", "card": "top", "metrics": "A", "scene": "gaza"},
    {"accent": "red", "mast": "dark", "card": "none", "metrics": "A", "scene": "gaza"},
    {"accent": "red", "mast": "dark", "card": "left", "metrics": "B", "scene": "gaza"},
    {"accent": "navy", "mast": "light", "card": "top", "metrics": "B", "scene": "gaza"},
    {"accent": "teal", "mast": "light", "card": "left", "metrics": "B", "scene": "gaza"},
    {"accent": "red", "mast": "light", "card": "top", "metrics": "B", "scene": "gaza"},
    {"accent": "wine", "mast": "light", "card": "left", "metrics": "B", "scene": "gaza"},
    {"accent": "navy", "mast": "dark", "card": "top", "metrics": "A", "scene": "gaza"},
    {"accent": "teal", "mast": "dark", "card": "top", "metrics": "B", "scene": "gaza"},
    {"accent": "red", "mast": "dark", "card": "left", "metrics": "A", "scene": "f1"},
]
DEFAULT_VARIANT = 1  # Best-of-15 winner: red / light masthead / left bars / metrics A


# ---------------------------------------------------------------- page build
def draw_masthead(cv, accent):
    cv.rect(0, 0, W, 100, INK)
    cv.text_c(W // 2, 14, "THE MONDAY GAZETTE", 5, PAPER)
    cv.hline(60, 78, W - 120, (150, 146, 136), 1)
    cv.text_c(W // 2, 84, "MONDAY 7 DECEMBER 2026  -  THE WORLD IN ONE PAGE",
              2, (200, 196, 186))


def draw_masthead_light(cv, accent):
    cv.rect(0, 0, W, 100, PAPER)
    cv.text_c(W // 2, 14, "THE MONDAY GAZETTE", 5, accent)
    cv.hline(60, 78, W - 120, INK, 1)
    cv.text_c(W // 2, 84, "MONDAY 7 DECEMBER 2026  -  THE WORLD IN ONE PAGE",
              2, MUTED)


def draw_metrics(cv, y, metrics, accent):
    cw = (W - 32) // 4
    for i, (num, lab) in enumerate(metrics):
        x = 16 + i * cw
        cv.rect(x, y, cw - 8, 52, PAPER2)
        cv.frame(x, y, cw - 8, 52, RULE, 1)
        cv.text_c(x + (cw - 8) // 2, y + 6, num, 3, accent)
        cv.text_c(x + (cw - 8) // 2, y + 32, lab, 1, INK)


def draw_hero(cv, x, y, w, h, story, scene_fn, accent, big=False):
    cv.frame(x, y, w, h, RULE, 2)
    if scene_fn is not None:
        sh = 84 if big else 74
        scene_fn(cv, x + 2, y + 2, w - 4, sh)
        ty = y + sh + 8
    else:
        cv.rect(x, y, w, 6, accent)
        ty = y + 14
    cv.text(x + 10, ty, story["kicker"], 1, accent)
    ty += 12
    hs = 3 if big else 2
    for ln in cv.wrap(story["headline"], w - 20, hs):
        cv.text(x + 10, ty, ln, hs, INK)
        ty += text_h(hs) + 2
    ty += 2
    ty = cv.para(x + 10, ty, story["body"], w - 20, 2, INK, lh=15)
    cv.text(x + 10, y + h - 18, "SOURCE: " + story["source"], 1, MUTED)
    cv.text(x + w - 10 - text_w("7 DEC 2026", 1), y + h - 18, "7 DEC 2026", 1, accent)


def draw_map_band(cv, y, accent):
    # Numbered dots on the map (left) + two-column legend (right).
    cv.frame(16, y, W - 32, 180, RULE, 2)
    cv.text(28, y + 8, "AROUND THE WORLD - SIX STORIES ON THE MAP", 2, accent)
    draw_map(cv, 28, y + 30, 384, 128, accent)
    lx = 436
    colw = 268
    for i, (place, body, src) in enumerate(MAP_STORIES):
        col, row = divmod(i, 3)
        ex = lx + col * (colw + 12)
        ey = y + 30 + row * 50
        cv.disc(ex + 6, ey + 5, 5, accent)
        cv.text(ex + 16, ey, str(i + 1) + " " + place, 2, accent)
        cv.text(ex + 16 + text_w(str(i + 1) + " " + place, 2) + 6, ey + 3,
                src, 1, MUTED)
        cv.para(ex + 16, ey + 18, body, colw - 16, 2, INK, lh=15)


def draw_cards(cv, y, accent, card_style):
    cw = (W - 32 - 3 * 12) // 4
    ch = 158
    for idx, (place, body, src) in enumerate(CARDS):
        row, col = divmod(idx, 4)
        x = 16 + col * (cw + 12)
        yy = y + row * (ch + 12)
        cv.rect(x, yy, cw, ch, PAPER2)
        cv.frame(x, yy, cw, ch, RULE, 1)
        if card_style == "left":
            cv.rect(x, yy, 6, ch, accent)
        elif card_style == "top":
            cv.rect(x, yy, cw, 6, accent)
        tx = x + (12 if card_style == "left" else 10)
        cv.text(tx, yy + 10, place, 2, accent)
        ty = yy + 32
        ty = cv.para(tx, ty, body, cw - 20, 2, INK, lh=15)
        cv.text(tx, yy + ch - 18, "SOURCE: " + src, 1, MUTED)
        cv.text(x + cw - 10 - text_w("7 DEC", 1), yy + ch - 18, "7 DEC", 1, accent)


def build_page(variant_idx):
    v = VARIANTS[variant_idx]
    accent = ACCENTS[v["accent"]]
    cv = Canvas()
    cv.fill(PAPER)
    if v["mast"] == "dark":
        draw_masthead(cv, accent)
    else:
        draw_masthead_light(cv, accent)
    metrics = METRICS_A if v["metrics"] == "A" else METRICS_B
    draw_metrics(cv, 108, metrics, accent)
    # lead hero + right stack (text-only secondary heroes)
    scene = scene_gaza if v["scene"] == "gaza" else scene_f1
    draw_hero(cv, 16, 168, 560, 272, LEAD, scene, accent, big=True)
    draw_hero(cv, 592, 168, 400, 130, HERO2, None, accent)
    draw_hero(cv, 592, 310, 400, 130, HERO3, None, accent)
    # map band
    draw_map_band(cv, 452, accent)
    # dispatch cards
    draw_cards(cv, 644, accent, v["card"])
    # footer ticker
    cv.rect(0, 976, W, 48, INK)
    cv.para(16, 982, TICKER, W - 32, 2, PAPER, lh=15)
    cv.text(16, 1012, "ALL STORIES VERIFIED FROM THE 6-7 DECEMBER 2026 NEWS "
            "CYCLE - SOURCES NAMED ON EVERY CARD", 1, (150, 146, 136))
    return cv


def main():
    idx = int(os.environ.get("VARIANT", str(DEFAULT_VARIANT)))
    out = os.environ.get("ENTRY_OUT") or "/output/entry.png"
    cv = build_page(idx)
    data = png_bytes(cv)
    parent = os.path.dirname(out)
    if parent:
        os.makedirs(parent, exist_ok=True)
    with open(out, "wb") as f:
        f.write(data)
    sys.stderr.write("wrote %s %d bytes variant %d\n" % (out, len(data), idx))


if __name__ == "__main__":
    main()
