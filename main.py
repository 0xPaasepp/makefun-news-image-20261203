"""The World in One Picture - Thursday 3 December 2026.

Pure stdlib only: no PIL, no third-party code, no system font files, no
network, no reads outside this file. Draws one 1024x1024 image of the
day's news to /output/entry.png with a hand-rolled PNG encoder, a raw
RGB bytearray canvas and an embedded 5x7 bitmap font written below.
Deterministic: the same bytes on every run.

Facts are the verified record for 3 December 2026: 58 dated stories,
13 drawn scenes, Kyiv mall toll 4 killed (5 was the Kyiv-wide total),
November +2.05C past pre-industrial, India upper house 177-65 for an
850-seat lower house. All times UTC.
"""
import math
import os
import struct
import sys
import zlib

W, H = 1024, 1024

PAPER = (246, 244, 239)
NAVY = (30, 42, 68)
NAVY_DARK = (22, 32, 54)
INK = (28, 30, 38)
GREY = (122, 117, 104)
GREY_LT = (150, 146, 134)
CARD_LINE = (221, 213, 200)
RED = (185, 28, 28)
RED_DK = (153, 27, 27)
GREEN = (22, 128, 61)
BLUE = (29, 78, 216)
ORANGE = (245, 158, 11)
ORANGE_DK = (180, 120, 10)
WHITE = (255, 255, 255)
SKY = (203, 224, 238)
SKY_DK = (170, 195, 220)
TAN = (232, 217, 176)
SEA = (191, 217, 232)
BEIGE = (214, 196, 160)
SLATE = (90, 100, 115)
SLATE_DK = (60, 68, 80)

BUF = bytearray(W * H * 3)


def fill_bg(col):
    r, g, b = col
    for i in range(0, len(BUF), 3):
        BUF[i] = r
        BUF[i + 1] = g
        BUF[i + 2] = b


def px(x, y, col):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        BUF[i] = col[0]
        BUF[i + 1] = col[1]
        BUF[i + 2] = col[2]


def fill_rect(x, y, w, h, col):
    if w <= 0 or h <= 0:
        return
    x0 = max(0, x)
    y0 = max(0, y)
    x1 = min(W, x + w)
    y1 = min(H, y + h)
    if x0 >= x1 or y0 >= y1:
        return
    r, g, b = col
    for yy in range(y0, y1):
        base = (yy * W + x0) * 3
        for xx in range(x0, x1):
            i = base + (xx - x0) * 3
            BUF[i] = r
            BUF[i + 1] = g
            BUF[i + 2] = b


def rect(x, y, w, h, col, t=1):
    fill_rect(x, y, w, t, col)
    fill_rect(x, y + h - t, w, t, col)
    fill_rect(x, y, t, h, col)
    fill_rect(x + w - t, y, t, h, col)


def hline(x0, x1, y, col, t=1):
    fill_rect(x0, y - t // 2, x1 - x0, t, col)


def vline(x, y0, y1, col, t=1):
    fill_rect(x - t // 2, y0, t, y1 - y0, col)


def line(x0, y0, x1, y1, col, t=1):
    dx = x1 - x0
    dy = y1 - y0
    steps = max(abs(dx), abs(dy), 1)
    r = t // 2
    for s in range(steps + 1):
        x = x0 + dx * s // steps
        y = y0 + dy * s // steps
        fill_rect(x - r, y - r, t, t, col)


def circle(cx, cy, r, col, fill=True):
    if r <= 0:
        return
    if fill:
        for dy in range(-r, r + 1):
            half = int(math.isqrt(max(0, r * r - dy * dy)))
            fill_rect(cx - half, cy + dy, half * 2 + 1, 1, col)
    else:
        steps = max(24, r * 6)
        for s in range(steps):
            a = 2.0 * math.pi * s / steps
            px(cx + int(r * math.cos(a)), cy + int(r * math.sin(a)), col)


def poly(points, col):
    if len(points) < 3:
        return
    ys = [p[1] for p in points]
    y0, y1 = min(ys), max(ys)
    n = len(points)
    for y in range(y0, y1 + 1):
        xs = []
        for i in range(n):
            x0, ya = points[i]
            x1, yb = points[(i + 1) % n]
            if ya == yb:
                continue
            if (y >= min(ya, yb)) and (y < max(ya, yb)):
                xs.append(x0 + (y - ya) * (x1 - x0) // (yb - ya))
        xs.sort()
        for j in range(0, len(xs) - 1, 2):
            fill_rect(xs[j], y, xs[j + 1] - xs[j] + 1, 1, col)


def rrect(x, y, w, h, r, col):
    fill_rect(x + r, y, w - 2 * r, h, col)
    fill_rect(x, y + r, w, h - 2 * r, col)
    circle(x + r, y + r, r, col)
    circle(x + w - r - 1, y + r, r, col)
    circle(x + r, y + h - r - 1, r, col)
    circle(x + w - r - 1, y + h - r - 1, r, col)


def save_png(path):
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        raw += BUF[y * W * 3:(y + 1) * W * 3]
    comp = zlib.compress(bytes(raw), 6)

    def chunk(typ, data):
        out = struct.pack(">I", len(data)) + typ + data
        out += struct.pack(">I", zlib.crc32(typ + data) & 0xFFFFFFFF)
        return out

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", comp)
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)


def tw(s, sc):
    return len(s) * 6 * sc - sc


def blit(x, y, glyph, sc, col):
    for r in range(7):
        row = glyph[r]
        for c in range(5):
            if row[c] == "1":
                fill_rect(x + c * sc, y + r * sc, sc, sc, col)


def draw_text(x, y, s, sc, col, bold=False):
    cx = x
    for ch in s:
        g = FONT.get(ch)
        if g is not None:
            blit(cx, y, g, sc, col)
            if bold and sc >= 2:
                blit(cx + 1, y, g, sc, col)
        cx += 6 * sc
    return cx


def text_center(cx, y, s, sc, col, bold=False):
    draw_text(cx - tw(s, sc) // 2, y, s, sc, col, bold)


def text_right(x1, y, s, sc, col, bold=False):
    draw_text(x1 - tw(s, sc), y, s, sc, col, bold)


def wrap(s, maxw, sc):
    words = s.split(" ")
    lines = []
    cur = ""
    for w in words:
        t = (cur + " " + w).strip()
        if tw(t, sc) <= maxw:
            cur = t
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def pill_right(x1, y, s, bg):
    w = tw(s, 1) + 12
    h = 14
    rrect(x1 - w, y, w, h, 7, bg)
    draw_text(x1 - w + 6, y + 3, s, 1, WHITE)
    return w

# 5x7 bitmap font, drawn by hand for this file. Each glyph is 7 rows of
# 5 bits ("1" = ink). Scale 1 = 7 px tall, scale 2 = 14 px, and so on.
FONT = {
"A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
"B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
"C": ("01111", "10000", "10000", "10000", "10000", "10000", "01111"),
"D": ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
"E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
"F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
"G": ("01111", "10000", "10000", "10111", "10001", "10001", "01110"),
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
"W": ("10001", "10001", "10001", "10101", "10101", "11011", "10001"),
"X": ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
"Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
"Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
"a": ("00000", "00000", "01110", "00001", "01111", "10001", "01111"),
"b": ("10000", "10000", "11110", "10001", "10001", "10001", "11110"),
"c": ("00000", "00000", "01110", "10000", "10000", "10000", "01110"),
"d": ("00001", "00001", "01111", "10001", "10001", "10001", "01111"),
"e": ("00000", "00000", "01110", "10001", "11111", "10000", "01110"),
"f": ("00110", "01000", "01000", "11110", "01000", "01000", "01000"),
"g": ("00000", "01111", "10001", "10001", "01111", "00001", "01110"),
"h": ("10000", "10000", "11110", "10001", "10001", "10001", "10001"),
"i": ("00000", "00100", "00000", "01100", "00100", "00100", "01110"),
"j": ("00010", "00000", "00110", "00010", "00010", "00010", "01100"),
"k": ("10000", "10000", "10010", "10100", "11000", "10100", "10010"),
"l": ("01100", "00100", "00100", "00100", "00100", "00100", "01110"),
"m": ("00000", "00000", "11010", "10101", "10101", "10101", "10101"),
"n": ("00000", "00000", "11110", "10001", "10001", "10001", "10001"),
"o": ("00000", "00000", "01110", "10001", "10001", "10001", "01110"),
"p": ("00000", "11110", "10001", "10001", "11110", "10000", "10000"),
"q": ("00000", "01111", "10001", "10001", "01111", "00001", "00001"),
"r": ("00000", "00000", "10110", "11001", "10000", "10000", "10000"),
"s": ("00000", "00000", "01111", "10000", "01110", "00001", "11110"),
"t": ("01000", "01000", "11110", "01000", "01000", "01000", "00110"),
"u": ("00000", "00000", "10001", "10001", "10001", "10011", "01101"),
"v": ("00000", "00000", "10001", "10001", "10001", "01010", "00100"),
"w": ("00000", "00000", "10001", "10101", "10101", "10101", "01010"),
"x": ("00000", "00000", "10001", "01010", "00100", "01010", "10001"),
"y": ("00000", "00000", "10001", "10001", "01111", "00001", "01110"),
"z": ("00000", "00000", "11111", "00010", "00100", "01000", "11111"),
"0": ("01110", "10011", "10101", "11001", "10001", "10001", "01110"),
"1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
"2": ("01110", "10001", "00001", "00010", "00100", "01000", "11111"),
"3": ("11110", "00001", "00001", "01110", "00001", "00001", "11110"),
"4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
"5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
"6": ("01110", "10000", "10000", "11110", "10001", "10001", "01110"),
"7": ("11111", "00001", "00010", "00010", "00100", "00100", "00100"),
"8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
"9": ("01110", "10001", "10001", "01111", "00001", "00001", "01110"),
" ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
".": ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
",": ("00000", "00000", "00000", "00000", "01100", "01100", "01000"),
":": ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
"'": ("00100", "00100", "00000", "00000", "00000", "00000", "00000"),
'"': ("01010", "01010", "00000", "00000", "00000", "00000", "00000"),
"(": ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
")": ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
"-": ("00000", "00000", "00000", "11111", "00000", "00000", "00000"),
"—": ("00000", "00000", "00000", "11111", "00000", "00000", "00000"),
"·": ("00000", "00000", "00000", "01100", "00000", "00000", "00000"),
"/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
"%": ("10001", "10010", "00010", "00100", "01000", "01001", "10001"),
"+": ("00000", "00100", "00100", "11111", "00100", "00100", "00000"),
"→": ("00000", "00100", "00010", "11111", "00010", "00100", "00000"),
"$": ("00100", "01111", "10100", "01110", "00101", "11110", "00100"),
"✓": ("00000", "00000", "00001", "00010", "10100", "01000", "00000"),
"!": ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
}

# ---- data: the 58 stories of Thursday 3 December 2026 ----
TICKER = ("Russia strikes a Kyiv mall · Houthi missile debris hits Riyadh · "
          "India votes for an 850-seat house · Ethiopia turns presidential · "
          "Bitcoin sinks 14%")

STATS = [
    ("4+", "killed in a Kyiv\nmall strike", RED),
    ("850", "seats for India's\nlower house", NAVY),
    ("3,915", "Nepal flood missing\ndead", NAVY),
    ("-14%", "bitcoin at its worst,\n$50,800", RED),
    ("181k", "US jobless claims,\na 1969 low", NAVY),
    ("3,228", "km: Clipper over\nEarth", NAVY),
]

REGIONS = ("EUROPE 8·UKRAINE/RUSSIA 6·MIDDLE EAST 5·E. AFRICA 3·"
           "S. AFRICA 2·SOUTH ASIA 4·EAST ASIA 4·SE ASIA 3·"
           "OCEANIA 3·N. AMERICA 7·LATIN AMERICA 5·CARIBBEAN 2·"
           "GLOBAL 5·SPACE 1")

TIMELINE = ("02:21 Mackay quake · 03:15 Seoul ruling · 06:50 Kyiv mall hit · "
            "09:16 India vote · 13:30 US jobs data · 15:00 Huang in Senate · "
            "20:14 Clipper flyby")

# heroes: (number, banner, tag, headline, deck, why, source, pill)
HEROES = [
    ("1", "AT LEAST 4 KILLED", "EUROPE · WAR · KYIV",
     "Russian strike hits a Kyiv mall in daylight",
     "No air-raid alert was on when the drone hit the Oasis mall in "
     "Obolon: 4 killed, 26 hurt.",
     "3rd day of daytime raids.",
     "AP · REUTERS", "CONFIRMED"),
    ("2", "FIRST MONTH PAST 2C", "CLIMATE · GLOBAL",
     "November smashes past 2C",
     "Copernicus: November ran 2.05C above pre-industrial — the first "
     "month ever past 2C.",
     "El Nino, strongest since 1950.",
     "COPERNICUS · AP · WMO", "OFFICIAL"),
    ("3", "550 → 850 SEATS", "SOUTH ASIA · POLITICS · NEW DELHI",
     "India votes to grow its lower house to 850 seats",
     "The upper house passed it 177-65, two days after the lower house; "
     "half the states must ratify.",
     "Lok Sabha grows by over half.",
     "AP · REUTERS · THE HINDU", "CONFIRMED"),
]

# panels: (number, banner, tag, headline, deck, source, pill)
PANELS = [
    ("4", "NEW SYSTEM", "AFRICA · ADDIS ABABA",
     "Ethiopia goes presidential",
     "Abiy Ahmed is to be sworn in as president in April 2027.",
     "REUTERS · BBC", "CONFIRMED"),
    ("5", "NUCLEAR PACT", "EUROPE · PARIS",
     "Denmark in French pact",
     "Frederiksen, Macron sign in Paris; no Danish warheads.",
     "REUTERS", "CONFIRMED"),
    ("6", "3,915 DEAD", "SOUTH ASIA · KATHMANDU",
     "Nepal declares flood dead",
     "3,292 Nepalis, 623 foreigners; families can claim aid.",
     "GOVT OF NEPAL · AFP", "OFFICIAL"),
    ("7", "5 YEARS, FINAL", "EAST ASIA · SEOUL",
     "Kim Keon Hee jailed, final",
     "Bribery verdict for the wife of ousted Yoon Suk Yeol.",
     "AP · REUTERS", "CONFIRMED"),
    ("8", "-14% AT WORST", "MARKETS · GLOBAL",
     "Bitcoin hits two-year low",
     "Fell 14% to about $50,800 on AI-code-breaking fears.",
     "BLOOMBERG · CNBC", "CONFIRMED"),
    ("9", "THU DAWN · 4 HURT", "MIDDLE EAST · WAR · RIYADH",
     "Debris hits Riyadh tower",
     "Houthi missile shot down; debris hit a tower, 4 hurt.",
     "AFP · AL JAZEERA", "CONFIRMED"),
    ("10", "HOME FROM EXILE", "LATIN AMERICA · CARACAS",
     "Gonzalez home to Venezuela",
     "2024 opposition candidate left Madrid; landed 21:15 local.",
     "AP · EFE", "CONFIRMED"),
    ("11", "20,000+ TENTS HIT", "MIDDLE EAST · GAZA",
     "Storm floods Gaza tents",
     "4,902 families hit, 20,000 tents flooded or damaged.",
     "AL JAZEERA", "CONFIRMED"),
    ("12", "LOWEST SINCE 1969", "N. AMERICA · WASHINGTON",
     "Jobless claims fall to 181k",
     "Down 10,000 on the week; forecasts were 195,000.",
     "US LABOR DEPT", "OFFICIAL"),
    ("13", "20:14 UTC", "SPACE · OVER EARTH",
     "Clipper swings past Earth",
     "Passed 3,228 km up, bound for Jupiter's moon Europa.",
     "NASA", "OFFICIAL"),
]

MAP_LEGEND_L = ["1 Kyiv", "2 Global", "3 New Delhi", "4 Addis Ababa",
                "5 Paris", "6 Kathmandu", "7 Seoul"]
MAP_LEGEND_R = ["8 Global", "9 Riyadh", "10 Caracas", "11 Gaza",
                "12 Washington", "13 Flyby, not pinned"]
# pins: (number, x, y) in map-area coordinates, map area x 734..1016
MAP_PINS = [("1", 890, 236), ("2", 845, 205), ("3", 938, 258),
            ("4", 885, 280), ("5", 868, 228), ("6", 950, 240),
            ("7", 972, 230), ("8", 960, 205), ("9", 902, 268),
            ("10", 788, 272), ("11", 882, 252), ("12", 770, 228)]

ALSO = [
    "14 Washington: Senate grills Nvidia's Huang — CNBC",
    "15 Washington: Trump signs permitting overhaul — WH",
    "16 Washington: Trump grants 63 clemencies — WH",
    "17 Berlin: Russian envoy summoned — Reuters",
    "18 Brussels: EU, Norway tighten visas — Reuters",
    "19 Brussels: EU, Meta failed on scam ads — EU Comm.",
    "20 Vatican: Many nuns, friars abused — Vatican News",
    "21 Paris: 134-0 vote on Haiti 1825 debt — Haiti Times",
    "22 Lugano: OSCE ministers split on Ukraine — Reuters",
    "23 Moscow: UK, French envoys summoned — Reuters",
    "24 Tatarstan: Drones hit Taneco refinery — Kyiv Indep.",
    "25 Belgrade: Two Russians held in crypto raid — AP",
    "26 Plesetsk: Soyuz lofts Resurs satellites — TASS",
    "27 Uvira: Rebels advance; 6,000 flee to Burundi — AP",
    "28 Jerusalem: 6 Bennett MPs split — Al Jazeera",
    "29 Tel Aviv: Flydubai flights resume — Al Jazeera",
    "30 Yemen: Houthi drone kills 4 children — Al Jazeera",
    "31 Khartoum: Sudan hails UAE's Quad exit — al-Africa",
    "32 Cape Town: 122 bodies in funeral fraud — AP",
    "33 Pretoria: Coalition fate up to DA — News24",
    "34 Dhaka: Hasina return may slip to 31 Dec — Al Jazeera",
    "35 Sylhet: Mall fire kills 1, injures 15 — Daily Star",
    "36 Pyongyang: Kim ends state visit to China — Reuters",
    "37 UNESCO: N. Korea taekwondo added to heritage — AFP",
    "38 Beijing: Zhang Zhanxue 400m world record — AP",
    "39 Papua: Unrest toll in Jayapura, Paniai 38+ — Amnesty",
    "40 Kuala Lumpur: Muhyiddin acquitted — Reuters",
    "41 Jakarta: Prabowo claims $200bn rare earth — Reuters",
    "42 Sydney: Record December heat passes 41C — ABC",
    "43 Mackay: M5.3 quake off Queensland coast — Geosci.",
    "44 Canberra: ASIO warns of copycat threat — ABC",
    "45 Mexico: 4 mayors held in extortion sweep — Bloomberg",
    "46 Brasilia: Security put into constitution — Senado",
    "47 Argentina: BHP, Lundin back $8.7bn Vicuna mine — BHP",
    "48 Port-au-Prince: Forces retake power plant — AP",
    "49 Ottawa: Carney: Canada to miss 2030 target — CBC",
    "50 Oslo: Brent falls 2.5% to $92.94 — Bloomberg",
    "51 IUCN: Sei whale, Arabian oryx recover — IUCN",
    "52 Chess: Game 8 drawn; Sindarov leads 5-3 — ChessBase",
    "53 Moscow: Kremlin warns Poland on missiles — Interfax",
    "54 Kyiv: Patriot interceptors still awaited — Kyiv Ind.",
    "55 Wall St: S&P +0.1%, Dow -0.2%, chips +3.9% — AP",
    "56 Ohio: Recount starts after 2,567 ballots missed — AP",
    "57 Bahamas: Tiger Woods returns with a 77 — CBS Sports",
    "58 Lima: 700-year-old Chancay burials unearthed — AFP",
]

DATE_CHECK = ("DATE CHECK · NOT 3 DEC — 29 Nov Spain election · 30 Nov "
              "Duterte trial · 1 Dec Estonia shuts road crossings · 1 Dec "
              "India lower-house vote · 2 Dec MLB lockout · 2 Dec Kyiv blast, "
              "24 killed · 2 Dec NSA crypto warning")
DATE_NOTE = ("These were filed as Thursday's news elsewhere. This page counts "
             "only what happened, or was first reported, on 3 December 2026.")

FOOTER1 = ("OFFICIAL — an authority's own word · CONFIRMED — two or more "
           "outlets · REPORTED — one outlet, or a count still moving · "
           "CLAIM — one side's word")
FOOTER2 = ("Scenes are drawings, not photos · All times UTC · 58 dated "
           "stories, each with its source · The World in One Day")

# ---- drawn scenes: flat-vector pictures, no photos ----
def scene_kyiv(x, y, w, h):
    fill_rect(x, y, w, h, SKY)
    fill_rect(x, y + h - 18, w, 18, (150, 150, 145))
    circle(x + 62, y + 16, 11, (120, 120, 120))
    circle(x + 88, y + 9, 13, (105, 105, 105))
    circle(x + 112, y + 15, 9, (120, 120, 120))
    fill_rect(x + 34, y + 36, w - 68, 34, SLATE)
    fill_rect(x + 30, y + 32, w - 60, 5, SLATE_DK)
    for cx in range(3):
        for cy in range(2):
            fill_rect(x + 48 + cx * 44, y + 44 + cy * 12, 22, 7,
                      (200, 210, 220))
    poly([(x + 168, y + 36), (x + 182, y + 36), (x + 175, y + 14)],
         (240, 120, 20))
    poly([(x + 171, y + 36), (x + 179, y + 36), (x + 175, y + 22)],
         (250, 200, 60))


def scene_november(x, y, w, h):
    fill_rect(x, y, w, h, SKY)
    circle(x + w - 32, y + 18, 12, (240, 200, 60))
    fill_rect(x + 28, y + 16, 14, 52, WHITE)
    fill_rect(x + 31, y + 30, 8, 34, RED)
    circle(x + 35, y + 68, 10, RED)
    line(x + 62, y + 66, x + 92, y + 52, RED, 3)
    line(x + 92, y + 52, x + 122, y + 58, RED, 3)
    line(x + 122, y + 58, x + 152, y + 38, RED, 3)
    line(x + 152, y + 38, x + 186, y + 22, RED, 3)
    for xx in range(x + 58, x + w - 8, 10):
        px(xx, y + 26, WHITE)
        px(xx + 1, y + 26, WHITE)


def scene_india(x, y, w, h):
    fill_rect(x, y, w, h, SKY)
    fill_rect(x + 28, y + 42, w - 56, 36, BEIGE)
    for cx in range(5):
        fill_rect(x + 40 + cx * 34, y + 48, 7, 30, (180, 160, 130))
    circle(x + w // 2, y + 42, 17, (190, 170, 135))
    fill_rect(x + w // 2 - 17, y + 42, 34, 4, (190, 170, 135))
    fill_rect(x + 24, y + 78, w - 48, 4, (160, 140, 110))
    line(x + w - 22, y + 12, x + w - 22, y + 42, INK, 2)
    fill_rect(x + w - 21, y + 12, 16, 5, (255, 153, 51))
    fill_rect(x + w - 21, y + 17, 16, 5, WHITE)
    fill_rect(x + w - 21, y + 22, 16, 5, (19, 136, 8))


def scene_ethiopia(x, y, w, h):
    fill_rect(x, y, w, h // 3, (0, 120, 60))
    fill_rect(x, y + h // 3, w, h // 3, (252, 210, 0))
    fill_rect(x, y + 2 * h // 3, w, h - 2 * h // 3, (220, 40, 40))
    circle(x + w // 2, y + h // 2, 9, (30, 90, 180))
    circle(x + w // 2, y + h // 2, 3, (252, 210, 0))


def scene_denmark(x, y, w, h):
    fill_rect(x, y, w, h, SKY)
    cx, cy, r = x + w // 2, y + h + 6, 34
    for a in range(200, 341, 6):
        a0 = math.radians(a)
        a1 = math.radians(a + 6)
        line(cx + int(r * math.cos(a0)), cy + int(r * math.sin(a0)),
             cx + int(r * math.cos(a1)), cy + int(r * math.sin(a1)),
             (200, 30, 30), 3)
    fill_rect(x + 18, y + 8, 26, 16, (200, 30, 30))
    fill_rect(x + 18, y + 14, 26, 4, WHITE)
    fill_rect(x + 28, y + 8, 4, 16, WHITE)
    for i, c in enumerate(((0, 85, 164), WHITE, (200, 30, 30))):
        fill_rect(x + w - 46 + i * 9, y + 8, 9, 16, c)


def scene_nepal(x, y, w, h):
    fill_rect(x, y, w, h, SKY)
    poly([(x + 8, y + h), (x + 55, y + 6), (x + 102, y + h)],
         (120, 125, 135))
    poly([(x + 44, y + 17), (x + 55, y + 6), (x + 66, y + 17)],
         WHITE)
    poly([(x + 80, y + h), (x + 130, y + 14), (x + 180, y + h)],
         (100, 105, 115))
    poly([(x + 121, y + 23), (x + 130, y + 14), (x + 139, y + 23)],
         WHITE)


def scene_seoul(x, y, w, h):
    fill_rect(x, y, w, h, SKY)
    poly([(x + 30, y + 18), (x + w - 30, y + 18), (x + w // 2, y + 4)],
         (90, 80, 70))
    fill_rect(x + 34, y + 18, w - 68, 20, BEIGE)
    for cx in range(5):
        fill_rect(x + 42 + cx * 28, y + 20, 6, 16, (170, 150, 120))


def scene_bitcoin(x, y, w, h):
    fill_rect(x, y, w, h, (20, 25, 50))
    circle(x + 44, y + h // 2, 16, (240, 140, 0))
    draw_text(x + 37, y + h // 2 - 7, "B", 2, WHITE, True)
    pts = [(x + 78, y + 8), (x + 108, y + 14), (x + 138, y + 10),
           (x + 168, y + 24), (x + 188, y + 32)]
    for i in range(len(pts) - 1):
        line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], RED, 3)
    line(pts[-1][0], pts[-1][1], pts[-1][0] - 7, pts[-1][1] - 2, RED, 3)
    line(pts[-1][0], pts[-1][1], pts[-1][0] - 2, pts[-1][1] + 7, RED, 3)


def scene_riyadh(x, y, w, h):
    fill_rect(x, y, w, h, (40, 50, 70))
    fill_rect(x + 70, y + 6, 34, h - 6, (110, 115, 125))
    for cy in range(4):
        for cx in range(2):
            fill_rect(x + 76 + cx * 16, y + 12 + cy * 9, 8, 4,
                      (250, 210, 90))
    line(x + 30, y + 4, x + 62, y + 22, (240, 120, 20), 2)
    line(x + 120, y + 2, x + 96, y + 20, (240, 120, 20), 2)
    line(x + 150, y + 10, x + 128, y + 26, (250, 200, 60), 2)


def scene_gonzalez(x, y, w, h):
    fill_rect(x, y, w, h, SKY)
    circle(x + 30, y + 10, 7, WHITE)
    circle(x + 44, y + 8, 9, WHITE)
    poly([(x + 60, y + 22), (x + 150, y + 22), (x + 162, y + 18),
          (x + 150, y + 14), (x + 60, y + 14)], WHITE)
    poly([(x + 96, y + 22), (x + 118, y + 32), (x + 104, y + 32)], WHITE)
    poly([(x + 62, y + 14), (x + 72, y + 4), (x + 80, y + 14)], WHITE)
    fill_rect(x + 100, y + 16, 34, 3, (29, 78, 216))


def scene_gaza(x, y, w, h):
    fill_rect(x, y, w, h, (170, 185, 205))
    for i in range(3):
        bx = x + 14 + i * 58
        poly([(bx, y + h - 4), (bx + 24, y + 12), (bx + 48, y + h - 4)],
             (130, 130, 125))
        fill_rect(bx + 20, y + h - 10, 8, 6, (90, 90, 88))
    for i in range(8):
        xx = x + 10 + i * 22
        line(xx, y + 4, xx - 4, y + 14, (220, 230, 240), 1)


def scene_jobless(x, y, w, h):
    fill_rect(x, y, w, h, WHITE)
    bars = [10, 14, 12, 18, 24]
    for i, bh in enumerate(bars):
        fill_rect(x + 22 + i * 32, y + h - 6 - bh, 20, bh, (34, 168, 74))
    line(x + 16, y + 8, x + 180, y + 30, RED, 3)
    line(x + 180, y + 30, x + 168, y + 28, RED, 3)
    line(x + 180, y + 30, x + 176, y + 18, RED, 3)


def scene_clipper(x, y, w, h):
    fill_rect(x, y, w, h, (15, 20, 45))
    for sx, sy in ((18, 8), (60, 16), (120, 6), (170, 14), (40, 28),
                   (150, 30), (90, 10)):
        px(x + sx, y + sy, WHITE)
        px(x + sx + 1, y + sy, WHITE)
    circle(x + w - 20, y + h + 26, 44, (70, 120, 200))
    circle(x + w - 20, y + h + 26, 38, (90, 150, 220))
    fill_rect(x + 62, y + 16, 26, 8, (200, 200, 200))
    fill_rect(x + 50, y + 18, 12, 4, (120, 130, 150))
    fill_rect(x + 88, y + 18, 12, 4, (120, 130, 150))
    line(x + 70, y + 24, x + 78, y + 32, (200, 200, 200), 2)


SCENES = {
    "1": scene_kyiv, "2": scene_november, "3": scene_india,
    "4": scene_ethiopia, "5": scene_denmark, "6": scene_nepal,
    "7": scene_seoul, "8": scene_bitcoin, "9": scene_riyadh,
    "10": scene_gonzalez, "11": scene_gaza, "12": scene_jobless,
    "13": scene_clipper,
}


def draw_map(x, y, w, h):
    fill_rect(x, y, w, h, SEA)
    poly([(x + 12, y + 26), (x + 52, y + 14), (x + 78, y + 26),
          (x + 66, y + 52), (x + 30, y + 56)], TAN)
    poly([(x + 34, y + 62), (x + 62, y + 58), (x + 70, y + 84),
          (x + 52, y + 108), (x + 36, y + 92)], TAN)
    poly([(x + 120, y + 56), (x + 160, y + 48), (x + 172, y + 72),
          (x + 158, y + 104), (x + 130, y + 100), (x + 122, y + 76)],
         TAN)
    poly([(x + 108, y + 16), (x + 170, y + 10), (x + 250, y + 14),
          (x + 268, y + 38), (x + 240, y + 70), (x + 208, y + 80),
          (x + 168, y + 88), (x + 130, y + 70), (x + 108, y + 40)],
         TAN)
    poly([(x + 224, y + 92), (x + 258, y + 88), (x + 266, y + 104),
          (x + 238, y + 112)], TAN)
    for num, px_, py in MAP_PINS:
        circle(px_, py, 8, RED)
        text_center(px_, py - 3, num, 1, WHITE)

# ---- layout ----
def draw_hero(x, y, w, h, hero):
    num, banner, tag, headline, deck, why, source, pill = hero
    fill_rect(x, y, w, h, WHITE)
    rect(x, y, w, h, CARD_LINE, 1)
    SCENES[num](x + 2, y + 2, w - 4, 88)
    circle(x + 18, y + 18, 12, RED)
    text_center(x + 18, y + 15, num, 1, WHITE)
    fill_rect(x, y + 90, w, 22, RED)
    text_center(x + w // 2, y + 97, banner, 1, WHITE)
    draw_text(x + 8, y + 116, tag, 1, GREY)
    yy = y + 130
    for ln in wrap(headline, w - 16, 2):
        draw_text(x + 8, yy, ln, 2, INK, True)
        yy += 16
    yy += 4
    for ln in wrap(deck, w - 16, 1):
        draw_text(x + 8, yy, ln, 1, INK)
        yy += 9
    yy += 4
    for ln in wrap("WHY IT MATTERS — " + why, w - 16, 1):
        draw_text(x + 8, yy, ln, 1, GREY)
        yy += 9
    draw_text(x + 8, y + h - 14, source, 1, GREY)
    pill_right(x + w - 8, y + h - 16, pill,
               GREEN if pill == "CONFIRMED" else BLUE)


def draw_panel(x, y, w, h, p):
    num, banner, tag, headline, deck, source, pill = p
    fill_rect(x, y, w, h, WHITE)
    rect(x, y, w, h, CARD_LINE, 1)
    SCENES[num](x + 2, y + 2, w - 4, 38)
    circle(x + 14, y + 14, 10, RED)
    text_center(x + 14, y + 11, num, 1, WHITE)
    fill_rect(x, y + 40, w, 16, RED)
    text_center(x + w // 2, y + 44, banner, 1, WHITE)
    draw_text(x + 8, y + 60, tag, 1, GREY)
    yy = y + 72
    for ln in wrap(headline, w - 16, 2):
        draw_text(x + 8, yy, ln, 2, INK, True)
        yy += 15
    yy += 2
    for ln in wrap(deck, w - 16, 1):
        if yy + 7 > y + h - 14:
            break
        draw_text(x + 8, yy, ln, 1, INK)
        yy += 9
    draw_text(x + 8, y + h - 12, source, 1, GREY)
    pill_right(x + w - 8, y + h - 14, pill,
               GREEN if pill == "CONFIRMED" else BLUE)


def main():
    fill_bg(PAPER)
    # top bar
    fill_rect(0, 0, W, 20, NAVY)
    draw_text(12, 7, "THE WORLD IN ONE DAY", 1, WHITE)
    text_right(1012, 7,
               "58 dated stories · 14 regions · 13 drawn scenes · sourced · "
               "all times UTC", 1, WHITE)
    # masthead + ticker
    text_center(W // 2, 26, "Thursday 3 December 2026", 5, NAVY, True)
    text_center(W // 2, 74, TICKER, 1, RED)
    # stats strip
    for i, (num, cap, col) in enumerate(STATS):
        bx = 8 + i * 168
        fill_rect(bx, 86, 163, 44, WHITE)
        rect(bx, 86, 163, 44, CARD_LINE, 1)
        text_center(bx + 81, 90, num, 3, col, True)
        for j, ln in enumerate(cap.split("\n")):
            text_center(bx + 81, 113 + j * 9, ln, 1, GREY)
    # region strip
    fill_rect(0, 134, W, 14, NAVY)
    text_center(W // 2, 137, REGIONS, 1, WHITE)
    # timeline
    draw_text(8, 154, "THURSDAY IN UTC", 1, NAVY)
    draw_text(8 + tw("THURSDAY IN UTC  ", 1), 154, TIMELINE, 1, INK)
    # heroes + map
    for i, hero in enumerate(HEROES):
        draw_hero(8 + i * 242, 168, 234, 260, hero)
    mx, my, mw = 734, 168, 282
    fill_rect(mx, my, mw, 260, WHITE)
    rect(mx, my, mw, 260, CARD_LINE, 1)
    draw_text(mx + 8, my + 8, "WHERE IT HAPPENED", 1, NAVY)
    text_right(mx + mw - 8, my + 8, "PIN = STORY", 1, RED)
    draw_map(mx + 8, my + 24, mw - 16, 122)
    for i, item in enumerate(MAP_LEGEND_L):
        draw_text(mx + 8, my + 154 + i * 11, item, 1, INK)
    for i, item in enumerate(MAP_LEGEND_R):
        draw_text(mx + 146, my + 154 + i * 11, item, 1, INK)
    # small panels
    for i, p in enumerate(PANELS[:5]):
        draw_panel(8 + i * 204, 434, 196, 134, p)
    for i, p in enumerate(PANELS[5:]):
        draw_panel(8 + i * 204, 576, 196, 134, p)
    # also-on list
    draw_text(8, 718, "ALSO ON THURSDAY 3 DECEMBER", 1, NAVY)
    text_right(1016, 718, "45 MORE STORIES, EACH WITH ITS SOURCE", 1, GREY)
    for c in range(3):
        cx = 8 + c * 338
        for r in range(15):
            item = ALSO[c * 15 + r]
            num, rest = item.split(" ", 1)
            y = 732 + r * 13
            draw_text(cx, y, num + " ", 1, RED)
            draw_text(cx + tw(num + " ", 1), y, rest, 1, INK)
    # date check strip
    fill_rect(0, 932, W, 42, ORANGE)
    yy = 936
    for ln in wrap(DATE_CHECK, 1000, 1):
        draw_text(12, yy, ln, 1, INK)
        yy += 10
    draw_text(12, yy, DATE_NOTE, 1, INK)
    # footer
    text_center(W // 2, 984, FOOTER1, 1, GREY)
    text_center(W // 2, 998, FOOTER2, 1, GREY)
    out = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    save_png(os.path.join(out, "entry.png"))


if __name__ == "__main__":
    main()
