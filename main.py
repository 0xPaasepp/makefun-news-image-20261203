#!/usr/bin/env python3
"""Draw the rebuild entry for make.fun news-image-20261203.

One image summing up Thursday 3 December 2026: 58 dated stories, 13 drawn
flat-vector scenes, a numbered world map, a UTC timeline, a date-check strip
and a legend. Pure stdlib + Pillow. Deterministic: no randomness, no clock,
no network. Run twice from any directory with `python3 -P -s main.py` and
the output bytes are identical.
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

W, H = 1024, 1024
MARGIN = 12
GUT = 8

PAPER = (246, 241, 227)
NAVY = (20, 38, 74)
NAVY_DARK = (16, 30, 58)
INK = (30, 32, 38)
RED = (179, 38, 30)
RED_DARK = (143, 29, 23)
GREY = (96, 98, 104)
BORDER = (213, 207, 192)
WHITE = (255, 255, 255)
SKY = (207, 224, 238)
GREEN = (30, 125, 50)
BLUE = (21, 101, 192)
ORANGE_BG = (242, 169, 59)
ORANGE_TX = (42, 28, 0)

FONT_DIR = "/usr/share/fonts/truetype/dejavu"
_CACHE = {}


def font(size, bold=False, serif=False):
    key = (size, bold, serif)
    if key in _CACHE:
        return _CACHE[key]
    names = []
    if serif:
        names = ["DejaVuSerif-Bold.ttf"] if bold else ["DejaVuSerif.ttf"]
    elif bold:
        names = ["DejaVuSans-Bold.ttf"]
    else:
        names = ["DejaVuSans.ttf"]
    f = None
    for name in names:
        try:
            f = ImageFont.truetype(os.path.join(FONT_DIR, name), size)
            break
        except Exception:
            continue
    if f is None:
        try:
            f = ImageFont.load_default(size=size)
        except TypeError:
            f = ImageFont.load_default()
    _CACHE[key] = f
    return f


def text_w(s, f):
    return f.getlength(s)


def wrap(text, f, max_w):
    words = text.split()
    lines, cur = [], ""
    for word in words:
        trial = word if not cur else cur + " " + word
        if f.getlength(trial) <= max_w:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def draw_lines(d, x, y, lines, f, fill, lh):
    for line in lines:
        d.text((x, y), line, font=f, fill=fill)
        y += lh
    return y


def pill(d, x, y, label, color, size=9):
    f = font(size, bold=True)
    w = int(f.getlength(label)) + 12
    h = 14
    d.rounded_rectangle([x, y, x + w, y + h], radius=7, fill=color)
    d.text((x + 6, y + 2), label, font=f, fill=WHITE)
    return w


def pill_width(label, size=9):
    return int(font(size, bold=True).getlength(label)) + 12


def fit_line(d, x, y, segments, max_w, sizes=(9, 8)):
    """Draw [(text, bold, colour), ...] on one line, shrinking until it fits.

    If even the smallest size overflows, the last segment is trimmed with an
    ellipsis so text never spills past the panel edge.
    """
    for size in sizes:
        fonts = [font(size, bold=b) for _, b, _ in segments]
        total = sum(f.getlength(t) for (t, _, _), f in zip(segments, fonts))
        if total <= max_w or size == sizes[-1]:
            if total > max_w:
                head = sum(f.getlength(t) for (t, _, _), f in
                           zip(segments[:-1], fonts[:-1]))
                last_t, last_b, last_c = segments[-1]
                last_f = fonts[-1]
                while last_t and head + last_f.getlength(last_t + "\u2026") > max_w:
                    last_t = last_t[:-1]
                segments = segments[:-1] + [(last_t + "\u2026", last_b, last_c)]
                fonts = [font(size, bold=b) for _, b, _ in segments]
            cx = x
            for (t, _, col), f in zip(segments, fonts):
                d.text((cx, y), t, font=f, fill=col)
                cx += f.getlength(t)
            return


def badge(d, cx, cy, num, r=12):
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=RED, outline=WHITE, width=2)
    f = font(13, bold=True)
    s = str(num)
    d.text((cx - f.getlength(s) / 2, cy - 8), s, font=f, fill=WHITE)


# ---------------------------------------------------------------- data
KICKER_LEFT = "THE WORLD IN ONE DAY"
KICKER_RIGHT = "58 DATED STORIES \u00b7 14 REGIONS \u00b7 13 DRAWN SCENES \u00b7 SOURCED \u00b7 ALL TIMES UTC"
MASTHEAD = "Thursday 3 December 2026"
TICKER = ("Russia strikes a Kyiv mall \u00b7 Houthi missile debris hits Riyadh \u00b7 "
          "India votes for an 850-seat house \u00b7 Ethiopia turns presidential \u00b7 "
          "Bitcoin sinks 14%")

STATS = [
    ("4+", "killed in a Kyiv mall strike"),
    ("850", "seats for India's lower house"),
    ("3,915", "Nepal flood missing dead"),
    ("-14%", "bitcoin at its worst, $50,800"),
    ("181k", "US jobless claims, a 1969 low"),
    ("3,228", "km: Clipper over Earth"),
]

REGIONS = ("EUROPE 8 \u00b7 UKRAINE/RUSSIA 6 \u00b7 MIDDLE EAST 5 \u00b7 E. AFRICA 3 \u00b7 "
           "S. AFRICA 2 \u00b7 SOUTH ASIA 4 \u00b7 EAST ASIA 4 \u00b7 SE ASIA 3 \u00b7 "
           "OCEANIA 3 \u00b7 N. AMERICA 7 \u00b7 LATIN AMERICA 5 \u00b7 CARIBBEAN 2 \u00b7 "
           "GLOBAL 5 \u00b7 SPACE 1")

TIMELINE = [("02:21", "Mackay quake"), ("03:15", "Seoul ruling"),
            ("06:50", "Kyiv mall hit"), ("09:16", "India vote"),
            ("13:30", "US jobs data"), ("15:00", "Huang at Senate"),
            ("20:14", "Clipper flyby")]

# (num, tag, headline, deck, why, sources, pill, banner)
HEROES = [
    (1, "EUROPE \u00b7 WAR \u00b7 KYIV",
     "Russian strike hits a Kyiv mall in daylight",
     "No air-raid alert was on when the drone hit the Oasis mall in Obolon: "
     "4 killed, 26 hurt.",
     "3rd day of daytime raids.",
     "AP \u00b7 KYIV INDEPENDENT \u00b7 REUTERS", "CONFIRMED", "AT LEAST 4 KILLED"),
    (2, "CLIMATE \u00b7 GLOBAL",
     "November smashes past 2\u00b0C",
     "Copernicus: November ran 2.05\u00b0C above pre-industrial \u2014 the first "
     "month ever past 2\u00b0C.",
     "El Ni\u00f1o, strongest since 1950.",
     "COPERNICUS \u00b7 AP \u00b7 WMO", "OFFICIAL", "FIRST MONTH PAST 2\u00b0C"),
    (3, "SOUTH ASIA \u00b7 POLITICS \u00b7 NEW DELHI",
     "India votes to grow its lower house to 850 seats",
     "The upper house passed it 177\u201365, two days after the lower house; "
     "half the states must ratify.",
     "Lok Sabha grows by over half.",
     "AP \u00b7 REUTERS \u00b7 THE HINDU", "CONFIRMED", "550 \u2192 850 SEATS"),
]

# (num, tag, headline, deck, sources, pill, banner)
PANELS = [
    (4, "AFRICA \u00b7 ADDIS ABABA",
     "Ethiopia\u2019s MPs vote for a presidential system",
     "Abiy Ahmed is to be sworn in as president in April 2027.",
     "REUTERS \u00b7 BBC", "CONFIRMED", "NEW SYSTEM"),
    (5, "EUROPE \u00b7 PARIS",
     "Denmark joins France\u2019s nuclear deterrent",
     "Frederiksen and Macron sign in Paris; no warheads on Danish soil.",
     "REUTERS", "CONFIRMED", "NUCLEAR PACT"),
    (6, "SOUTH ASIA \u00b7 KATHMANDU",
     "Nepal declares its flood missing dead",
     "3,292 Nepalis, 623 foreigners; families can now claim aid.",
     "GOVT OF NEPAL \u00b7 AFP", "OFFICIAL", "3,915 DEAD"),
    (7, "EAST ASIA \u00b7 SEOUL",
     "Kim Keon Hee\u2019s jail term made final",
     "Bribery verdict for the wife of ousted president Yoon Suk Yeol.",
     "AP \u00b7 REUTERS", "CONFIRMED", "5 YEARS, FINAL"),
    (8, "MARKETS \u00b7 GLOBAL",
     "Bitcoin plunges to a two-year low",
     "Fell 14% to about $50,800, on reported AI code-breaking fears.",
     "BLOOMBERG \u00b7 CNBC", "CONFIRMED", "-14% AT WORST"),
    (9, "MIDDLE EAST \u00b7 WAR \u00b7 RIYADH",
     "Houthi missile debris tears into a Riyadh tower",
     "Shot down early Thursday; debris hit a tower, 4 hurt.",
     "AFP \u00b7 AL JAZEERA", "CONFIRMED", "THU DAWN \u00b7 4 HURT"),
    (10, "LATIN AMERICA \u00b7 CARACAS",
     "Edmundo Gonz\u00e1lez flies home to Venezuela",
     "The 2024 opposition candidate left Madrid; landed 21:15 local.",
     "AP \u00b7 EFE", "CONFIRMED", "HOME FROM EXILE"),
    (11, "MIDDLE EAST \u00b7 GAZA",
     "Storm floods Gaza\u2019s tent camps; a boy, 5, drowns",
     "4,902 families hit, 20,000 tents flooded or damaged.",
     "AL JAZEERA \u00b7 REUTERS", "CONFIRMED", "20,000+ TENTS HIT"),
    (12, "N. AMERICA \u00b7 WASHINGTON",
     "US jobless claims fall to 181,000",
     "Down 10,000 on the week; forecasts were 195,000.",
     "US LABOR DEPT", "OFFICIAL", "LOWEST SINCE 1969"),
    (13, "SPACE \u00b7 OVER EARTH",
     "NASA\u2019s Europa Clipper swings past Earth",
     "Passed 3,228 km up, bound for Jupiter\u2019s moon Europa.",
     "NASA", "OFFICIAL", "20:14 UTC"),
]

# (num, lead, text, source) -- stories 14-58, one line each
ALSO = [
    (14, "Washington", "Senate grills Nvidia\u2019s Huang", "CNBC \u00b7 NBC"),
    (15, "Washington", "Trump signs permitting overhaul", "White House"),
    (16, "Washington", "Trump grants 63 clemencies", "White House"),
    (17, "Berlin", "Russian envoy summoned over embassy", "Reuters"),
    (18, "Brussels", "EU, Norway tighten visas for Russians", "Reuters"),
    (19, "Brussels", "EU, Meta failed to stop scam ads", "EU Comm."),
    (20, "Vatican", "Panel: many nuns, friars abused", "Vatican News"),
    (21, "Paris", "MPs vote 134-0 on Haiti\u2019s 1825 debt", "Haitian Times"),
    (22, "Lugano", "OSCE ministers meet, split on Ukraine", "Reuters"),
    (23, "Moscow", "UK, French envoys summoned over call", "Reuters"),
    (24, "Tatarstan", "Ukraine drones hit Taneco refinery", "Kyiv Indep."),
    (25, "Belgrade", "Two Russians held in crypto-laundering raid", "AP"),
    (26, "Plesetsk", "Soyuz lofts Russia\u2019s Rassvet satellites", "TASS"),
    (27, "Uvira", "Rebels advance; UNICEF warns as 6,000 flee to Burundi", "AP \u00b7 UNICEF"),
    (28, "Jerusalem", "6 Bennett MPs split to court Eisenkot", "Al Jazeera"),
    (29, "Tel Aviv", "Flydubai flights to Israel resume", "Al Jazeera"),
    (30, "Yemen", "Govt: Houthi drone kills 4 children in Lahij", "Al Jazeera"),
    (31, "Khartoum", "Sudan hails UAE\u2019s exit from the Quad", "alAfrica"),
    (32, "Cape Town", "Police count 122 bodies in funeral fraud", "AP"),
    (33, "Pretoria", "Ramaphosa: coalition\u2019s fate is up to DA", "News24"),
    (34, "Dhaka", "Hasina says return may slip to 31 Dec", "Al Jazeera"),
    (35, "Sylhet", "Mall fire kills 1, injures about 15", "Daily Star"),
    (36, "Pyongyang", "Kim Jong Un ends state visit to China", "Reuters"),
    (37, "UNESCO", "N. Korea\u2019s taekwondo added to heritage list", "AFP"),
    (38, "Beijing", "Zhang Zhanxue\u2019s 400m world record", "AP \u00b7 CBC"),
    (39, "Papua", "Unrest toll in Jayapura, Paniai at least 38", "Amnesty"),
    (40, "Kuala Lumpur", "Muhyiddin acquitted of sedition", "Reuters"),
    (41, "Jakarta", "Prabowo claims $200bn rare-earth find", "Reuters"),
    (42, "Sydney", "Record December heat passes 41C", "ABC"),
    (43, "Mackay", "M5.3 quake off Queensland coast", "Geosci. Aust."),
    (44, "Canberra", "ASIO warns of copycat threat at Hanukkah", "ABC"),
    (45, "Mexico", "Four mayors held in extortion sweep", "Bloomberg"),
    (46, "Brasilia", "Security put into the constitution", "Senado \u00b7 EFE"),
    (47, "Argentina", "BHP, Lundin back $8.7bn Vicu\u00f1a mine", "BHP"),
    (48, "Port-au-Prince", "Forces retake Carrefour power plant", "AP"),
    (49, "Ottawa", "Carney: Canada will miss 2030 target", "CBC \u00b7 AP"),
    (50, "Oil", "Brent falls 2.5% to $92.94", "Bloomberg"),
    (51, "IUCN", "Sei whale, Arabian oryx recover on Red List", "IUCN"),
    (52, "Chess", "Game 8 drawn; Sindarov leads 5-3", "ChessBase"),
    (53, "Moscow", "Kremlin warns Poland on missiles", "Interfax"),
    (54, "Kyiv", "Zelensky: Patriot interceptors still awaited", "Kyiv Indep."),
    (55, "Wall St", "S&P +0.1%, Dow -0.2%, chip stocks +3.9%", "AP"),
    (56, "Ohio", "Recount starts after 2,567 ballots missed", "AP"),
    (57, "Bahamas", "Tiger Woods returns with a 77", "CBS Sports"),
    (58, "Lima", "700-year-old Chancay burials unearthed", "AFP"),
]

MAP_LEGEND_LEFT = ["1 Kyiv", "2 Global", "3 New Delhi", "4 Addis Ababa",
                   "5 Paris", "6 Kathmandu", "7 Seoul"]
MAP_LEGEND_RIGHT = ["8 Global", "9 Riyadh", "10 Caracas", "11 Gaza",
                    "12 Washington", "13 Flyby, not pinned"]

DATECHECK_1A = ("DATE CHECK \u00b7 NOT 3 DEC \u2014 29 Nov Spain election \u00b7 "
                "30 Nov Duterte trial \u00b7 1 Dec Estonia shuts road crossings "
                "\u00b7 1 Dec India lower-house vote")
DATECHECK_1B = ("2 Dec MLB lockout \u00b7 2 Dec Kyiv blast, 24 killed \u00b7 "
                "2 Dec NSA crypto warning")
DATECHECK_2 = ("These were filed as Thursday\u2019s news elsewhere. This page "
               "counts only what happened, or was first reported, on "
               "3 December 2026.")

# ---------------------------------------------------------------- scenes
def _banner(d, x, y, w, h, text):
    d.rectangle([x, y + h - 18, x + w, y + h], fill=RED)
    f = font(11, bold=True)
    d.text((x + (w - f.getlength(text)) / 2, y + h - 15), text, font=f, fill=WHITE)


def scene_kyiv(d, x, y, w, h):
    d.rectangle([x, y, x + w, y + h], fill=(174, 185, 194))
    d.rectangle([x, y + h - 12, x + w, y + h], fill=(138, 127, 112))
    # mall block
    d.rectangle([x + 10, y + 30, x + w - 10, y + h - 12], fill=(232, 226, 212),
                outline=(90, 90, 90), width=1)
    d.rectangle([x + 10, y + 30, x + w - 10, y + 38], fill=(70, 90, 110))
    d.text((x + 16, y + 31), "MALL", font=font(9, bold=True), fill=WHITE)
    for i in range(6):
        gx = x + 18 + i * ((w - 36) / 6)
        d.rectangle([gx, y + 44, gx + (w - 36) / 6 - 6, y + h - 18],
                    fill=(160, 190, 205))
    # smoke + flame on the roof
    for cx, cy, r in [(x + w - 42, y + 14, 9), (x + w - 30, y + 8, 11),
                      (x + w - 18, y + 14, 8)]:
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(90, 90, 90))
    d.polygon([(x + w - 58, y + 32), (x + w - 46, y + 12), (x + w - 34, y + 32)],
              fill=(230, 120, 30))
    d.polygon([(x + w - 52, y + 32), (x + w - 46, y + 20), (x + w - 40, y + 32)],
              fill=(245, 200, 60))
    # small drone
    d.ellipse([x + 22, y + 8, x + 30, y + 16], fill=(40, 40, 40))
    d.line([x + 16, y + 6, x + 36, y + 6], fill=(40, 40, 40), width=2)
    d.line([x + 16, y + 18, x + 36, y + 18], fill=(40, 40, 40), width=2)


def scene_climate(d, x, y, w, h):
    d.rectangle([x, y, x + w, y + h], fill=(22, 35, 63))
    # sun
    d.ellipse([x + w - 34, y + 8, x + w - 12, y + 30], fill=(245, 180, 60))
    # 2C dashed line
    ly = y + 26
    for gx in range(x + 8, x + w - 8, 8):
        d.line([gx, ly, gx + 4, ly], fill=(255, 255, 255), width=2)
    d.text((x + 10, ly - 12), "2\u00b0C", font=font(10, bold=True), fill=WHITE)
    # rising temperature curve
    pts = [(x + 10, y + h - 24), (x + 30, y + h - 30), (x + 52, y + h - 34),
           (x + 74, y + h - 44), (x + 96, y + h - 52), (x + 118, y + h - 62),
           (x + 140, y + h - 66), (x + w - 14, y + 12)]
    d.line(pts, fill=(230, 80, 50), width=4, joint="curve")
    d.ellipse([x + w - 18, y + 8, x + w - 10, y + 16], fill=(245, 200, 60))
    # axis
    d.line([x + 8, y + h - 20, x + w - 8, y + h - 20], fill=(140, 150, 170), width=1)


def scene_india(d, x, y, w, h):
    d.rectangle([x, y, x + w, y + h], fill=(223, 232, 240))
    # parliament building
    d.rectangle([x + 18, y + 34, x + w - 18, y + h - 14], fill=(238, 228, 200),
                outline=(120, 100, 60), width=1)
    d.polygon([(x + w / 2 - 26, y + 34), (x + w / 2, y + 14), (x + w / 2 + 26, y + 34)],
              fill=(200, 170, 110))
    d.ellipse([x + w / 2 - 8, y + 12, x + w / 2 + 8, y + 26], fill=(200, 170, 110))
    for i in range(5):
        cx = x + 30 + i * ((w - 60) / 4)
        d.rectangle([cx - 3, y + 42, cx + 3, y + h - 16], fill=(150, 125, 80))
    # flag on a pole
    d.line([x + w - 22, y + 8, x + w - 22, y + 34], fill=(80, 80, 80), width=2)
    d.rectangle([x + w - 22, y + 8, x + w - 6, y + 13], fill=(255, 153, 51))
    d.rectangle([x + w - 22, y + 13, x + w - 6, y + 18], fill=(255, 255, 255))
    d.rectangle([x + w - 22, y + 18, x + w - 6, y + 23], fill=(19, 136, 8))
    d.ellipse([x + w - 16, y + 14, x + w - 12, y + 18], fill=(0, 0, 128))
    # seat dots: two arcs of dots
    for i in range(9):
        ax = x + 16 + i * 7
        d.ellipse([ax, y + h - 34, ax + 5, y + h - 29], fill=(150, 150, 150))
    for i in range(9):
        ax = x + 16 + i * 7
        d.ellipse([ax, y + h - 26, ax + 5, y + h - 21], fill=(255, 153, 51))


def scene_ethiopia(d, x, y, w, h):
    d.rectangle([x, y, x + w, y + h], fill=(232, 240, 228))
    # flag: green / yellow / red with blue disc
    d.rectangle([x + 8, y + 8, x + w - 8, y + 20], fill=(7, 137, 48))
    d.rectangle([x + 8, y + 20, x + w - 8, y + 32], fill=(252, 221, 9))
    d.rectangle([x + 8, y + 32, x + w - 8, y + 44], fill=(218, 18, 26))
    d.ellipse([x + w / 2 - 10, y + 16, x + w / 2 + 10, y + 36], fill=(15, 71, 175))
    d.ellipse([x + w / 2 - 4, y + 22, x + w / 2 + 4, y + 30], fill=(252, 221, 9))
    # building base
    d.rectangle([x + 14, y + 48, x + w - 14, y + h - 12], fill=(238, 228, 200),
                outline=(120, 100, 60), width=1)
    for i in range(4):
        cx = x + 30 + i * ((w - 60) / 3)
        d.rectangle([cx - 3, y + 52, cx + 3, y + h - 14], fill=(150, 125, 80))


def scene_denmark(d, x, y, w, h):
    d.rectangle([x, y, x + w, y + h], fill=(223, 232, 240))
    # umbrella arc
    d.arc([x + 12, y + 2, x + w - 12, y + 58], start=180, end=360,
          fill=(179, 38, 30), width=5)
    d.line([x + w / 2, y + 30, x + w / 2, y + 40], fill=(179, 38, 30), width=3)
    # Denmark flag (left)
    d.rectangle([x + 22, y + 44, x + 58, y + 66], fill=WHITE, outline=(120, 120, 120))
    d.rectangle([x + 22, y + 52, x + 58, y + 58], fill=(200, 16, 46))
    d.rectangle([x + 34, y + 44, x + 40, y + 66], fill=(200, 16, 46))
    # France flag (right)
    d.rectangle([x + w - 58, y + 44, x + w - 22, y + 66], fill=WHITE,
                outline=(120, 120, 120))
    d.rectangle([x + w - 58, y + 44, x + w - 46, y + 66], fill=(0, 85, 164))
    d.rectangle([x + w - 34, y + 44, x + w - 22, y + 66], fill=(239, 65, 53))


def scene_nepal(d, x, y, w, h):
    d.rectangle([x, y, x + w, y + h], fill=(207, 224, 234))
    # mountains
    d.polygon([(x + 4, y + h - 20), (x + 42, y + 12), (x + 80, y + h - 20)],
              fill=(110, 125, 145))
    d.polygon([(x + 34, y + 22), (x + 42, y + 12), (x + 50, y + 22),
               (x + 46, y + 26), (x + 38, y + 26)], fill=WHITE)
    d.polygon([(x + 60, y + h - 20), (x + 108, y + 22), (x + 156, y + h - 20)],
              fill=(90, 105, 125))
    d.polygon([(x + 100, y + 30), (x + 108, y + 22), (x + 116, y + 30),
               (x + 112, y + 34), (x + 104, y + 34)], fill=WHITE)
    d.polygon([(x + 130, y + h - 20), (x + 168, y + 28), (x + w - 4, y + h - 20)],
              fill=(125, 140, 160))
    # flood water at the bottom
    d.rectangle([x, y + h - 26, x + w, y + h - 18], fill=(60, 120, 170))
    d.line([x + 8, y + h - 22, x + w - 8, y + h - 22], fill=WHITE, width=1)


def scene_seoul(d, x, y, w, h):
    d.rectangle([x, y, x + w, y + h], fill=(223, 232, 240))
    # courthouse
    d.polygon([(x + 20, y + 34), (x + w / 2, y + 16), (x + w - 20, y + 34)],
              fill=(190, 165, 110))
    d.rectangle([x + 20, y + 34, x + w - 20, y + 42], fill=(160, 135, 85))
    for i in range(4):
        cx = x + 34 + i * ((w - 68) / 3)
        d.rectangle([cx - 4, y + 42, cx + 4, y + h - 16], fill=(238, 228, 200),
                    outline=(120, 100, 60))
    d.rectangle([x + 20, y + h - 16, x + w - 20, y + h - 12], fill=(160, 135, 85))
    # gavel
    d.line([x + w - 34, y + 20, x + w - 14, y + 34], fill=(120, 80, 40), width=4)
    d.rectangle([x + w - 38, y + 14, x + w - 24, y + 24], fill=(90, 60, 30))


def scene_bitcoin(d, x, y, w, h):
    d.rectangle([x, y, x + w, y + h], fill=(26, 26, 46))
    # coin
    cx, cy, r = x + 44, y + 34, 22
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(247, 147, 26))
    d.text((cx - 8, cy - 13), "B", font=font(26, bold=True), fill=WHITE)
    # falling chart
    pts = [(x + 70, y + 14), (x + 92, y + 22), (x + 114, y + 20),
           (x + 136, y + 34), (x + 158, y + 44), (x + 180, y + 58),
           (x + w - 10, y + 66)]
    d.line(pts, fill=(230, 60, 50), width=3, joint="curve")
    d.ellipse([x + w - 14, y + 62, x + w - 6, y + 70], fill=(230, 60, 50))


def scene_riyadh(d, x, y, w, h):
    d.rectangle([x, y, x + w, y + h], fill=(35, 44, 61))
    # tower
    tx = x + w / 2 - 16
    d.rectangle([tx, y + 12, tx + 32, y + h - 12], fill=(70, 80, 95),
                outline=(140, 150, 165), width=1)
    for r in range(4):
        for c in range(3):
            d.rectangle([tx + 5 + c * 10, y + 18 + r * 12,
                         tx + 11 + c * 10, y + 24 + r * 12], fill=(250, 210, 110))
    # debris streaks
    for sx, sy, ex, ey in [(x + 20, y + 8, x + 34, y + 26),
                           (x + w - 30, y + 6, x + w - 44, y + 24),
                           (x + w - 14, y + 20, x + w - 26, y + 34)]:
        d.line([sx, sy, ex, ey], fill=(245, 160, 60), width=2)
    d.ellipse([x + 26, y + 22, x + 34, y + 30], fill=(160, 160, 160))
    # smoke at tower top
    d.ellipse([tx - 6, y + 4, tx + 10, y + 16], fill=(120, 120, 120))
    d.ellipse([tx + 18, y + 2, tx + 34, y + 14], fill=(120, 120, 120))


def scene_gonzalez(d, x, y, w, h):
    d.rectangle([x, y, x + w, y + h], fill=(188, 216, 234))
    # contrail
    for gx in range(x + 8, x + 90, 10):
        d.line([gx, y + 30, gx + 5, y + 30], fill=WHITE, width=2)
    # plane
    d.ellipse([x + 90, y + 22, x + 168, y + 40], fill=WHITE)
    d.polygon([(x + 118, y + 22), (x + 132, y + 6), (x + 142, y + 22)],
              fill=(200, 210, 220))
    d.polygon([(x + 96, y + 40), (x + 106, y + 52), (x + 118, y + 40)],
              fill=(200, 210, 220))
    d.polygon([(x + 160, y + 24), (x + 176, y + 10), (x + 178, y + 26)],
              fill=(200, 210, 220))
    # skyline
    for bx, bw, bh in [(x + 8, 22, 18), (x + 34, 16, 26), (x + 54, 26, 14),
                       (x + 84, 18, 22), (x + 106, 24, 16), (x + 134, 16, 28),
                       (x + 154, 26, 12)]:
        d.rectangle([bx, y + h - 12 - bh, bx + bw, y + h - 12],
                    fill=(70, 85, 105))
    # Venezuelan flag colours on one building
    d.rectangle([x + 54, y + h - 26, x + 80, y + h - 22], fill=(252, 221, 9))
    d.rectangle([x + 54, y + h - 22, x + 80, y + h - 18], fill=(0, 56, 147))
    d.rectangle([x + 54, y + h - 18, x + 80, y + h - 14], fill=(207, 20, 43))


def scene_gaza(d, x, y, w, h):
    d.rectangle([x, y, x + w, y + h], fill=(157, 179, 196))
    # rain
    for rx in range(x + 8, x + w - 4, 16):
        d.line([rx, y + 6, rx - 6, y + 18], fill=(230, 240, 250), width=2)
        d.line([rx + 4, y + 26, rx - 2, y + 38], fill=(230, 240, 250), width=2)
    # tents
    for tx in (x + 14, x + 72, x + 130):
        d.polygon([(tx, y + h - 22), (tx + 26, y + 40), (tx + 52, y + h - 22)],
                  fill=(238, 228, 200), outline=(120, 100, 60))
        d.polygon([(tx + 22, y + 48), (tx + 26, y + 40), (tx + 30, y + 48)],
                  fill=(90, 70, 50))
    # water
    d.rectangle([x, y + h - 22, x + w, y + h - 12], fill=(60, 120, 170))
    d.line([x + 10, y + h - 17, x + w - 10, y + h - 17], fill=WHITE, width=1)


def scene_jobless(d, x, y, w, h):
    d.rectangle([x, y, x + w, y + h], fill=(232, 240, 228))
    heights = [44, 38, 32, 26, 20]
    for i, bh in enumerate(heights):
        bx = x + 16 + i * 34
        d.rectangle([bx, y + h - 20 - bh, bx + 22, y + h - 20],
                    fill=(46, 125, 50) if i < 4 else (27, 94, 32))
    d.line([x + 10, y + h - 20, x + w - 10, y + h - 20], fill=(80, 80, 80), width=1)
    # down arrow
    d.line([x + w - 34, y + 10, x + w - 14, y + 26], fill=(179, 38, 30), width=3)
    d.polygon([(x + w - 20, y + 30), (x + w - 10, y + 30), (x + w - 15, y + 38)],
              fill=(179, 38, 30))


def scene_clipper(d, x, y, w, h):
    d.rectangle([x, y, x + w, y + h], fill=(11, 16, 38))
    # stars
    for sx, sy in [(x + 14, y + 10), (x + 40, y + 22), (x + 70, y + 8),
                   (x + 110, y + 14), (x + 150, y + 10), (x + 176, y + 26),
                   (x + 30, y + 44), (x + 90, y + 40)]:
        d.ellipse([sx, sy, sx + 2, sy + 2], fill=WHITE)
    # Earth (kept inside the scene box; the banner strip covers its base)
    d.ellipse([x + 6, y + h - 44, x + 62, y + h], fill=(50, 110, 200))
    d.ellipse([x + 18, y + h - 30, x + 34, y + h - 16], fill=(60, 160, 80))
    d.ellipse([x + 38, y + h - 22, x + 50, y + h - 12], fill=(60, 160, 80))
    d.arc([x + 10, y + h - 40, x + 58, y + h], start=200, end=340,
          fill=(200, 220, 240), width=2)
    # trajectory
    for t in range(0, 101, 8):
        px = x + 60 + (x + w - 60 - 60) * t / 100
        py = y + h - 40 - 34 * (t / 100) - 10 * ((t / 100) * (1 - t / 100)) * 4
        d.ellipse([px - 1, py - 1, px + 1, py + 1], fill=WHITE)
    # spacecraft
    sx, sy = x + w - 52, y + 16
    d.rectangle([sx - 8, sy - 4, sx + 8, sy + 4], fill=(200, 200, 210))
    d.rectangle([sx - 26, sy - 2, sx - 8, sy + 2], fill=(40, 90, 160))
    d.rectangle([sx + 8, sy - 2, sx + 26, sy + 2], fill=(40, 90, 160))
    d.ellipse([sx - 3, sy - 8, sx + 3, sy - 2], fill=(250, 210, 110))


SCENES = {1: scene_kyiv, 2: scene_climate, 3: scene_india, 4: scene_ethiopia,
          5: scene_denmark, 6: scene_nepal, 7: scene_seoul, 8: scene_bitcoin,
          9: scene_riyadh, 10: scene_gonzalez, 11: scene_gaza,
          12: scene_jobless, 13: scene_clipper}

# ---------------------------------------------------------------- map
CONTINENTS = [
    [(-168, 66), (-140, 70), (-125, 72), (-110, 73), (-95, 80), (-85, 80),
     (-80, 73), (-75, 72), (-65, 60), (-55, 52), (-60, 47), (-70, 42),
     (-75, 35), (-80, 32), (-81, 26), (-84, 30), (-90, 21), (-97, 26),
     (-105, 20), (-110, 23), (-117, 33), (-125, 40), (-125, 49),
     (-135, 58), (-150, 60), (-165, 60)],
    [(-58, 64), (-45, 60), (-40, 70), (-55, 76), (-65, 76), (-60, 70)],
    [(-78, 7), (-72, 12), (-62, 10), (-52, 5), (-50, 0), (-44, -3),
     (-35, -8), (-40, -20), (-48, -28), (-55, -35), (-65, -41), (-70, -50),
     (-73, -53), (-70, -40), (-73, -30), (-80, -15), (-80, -5), (-78, 2)],
    [(-17, 15), (-10, 30), (0, 36), (10, 37), (20, 32), (30, 31), (35, 28),
     (40, 15), (48, 11), (51, 12), (44, 0), (40, -10), (35, -20), (32, -29),
     (25, -34), (18, -35), (12, -18), (9, 0), (9, 4), (-8, 5), (-15, 11)],
    [(-10, 36), (-9, 43), (-2, 48), (0, 50), (3, 53), (8, 57), (10, 59),
     (18, 56), (21, 55), (24, 58), (28, 60), (30, 62), (30, 70), (25, 71),
     (18, 69), (12, 65), (5, 60), (5, 58), (-2, 57), (-5, 50), (-9, 43),
     (-9, 37)],
    [(30, 70), (40, 72), (60, 73), (75, 73), (90, 75), (110, 76), (130, 72),
     (150, 70), (170, 67), (178, 65), (170, 60), (162, 56), (158, 52),
     (150, 59), (142, 55), (142, 45), (140, 40), (135, 35), (130, 33),
     (127, 35), (122, 38), (120, 32), (122, 28), (118, 25), (110, 20),
     (108, 12), (105, 9), (100, 8), (98, 12), (95, 16), (92, 21), (89, 22),
     (86, 20), (80, 15), (76, 10), (73, 16), (70, 20), (66, 25), (61, 25),
     (57, 26), (54, 27), (52, 28), (50, 30), (48, 30), (44, 29), (40, 32),
     (36, 36), (33, 41), (30, 45), (28, 48), (30, 55), (30, 62), (30, 68)],
    [(113, -22), (114, -30), (115, -35), (120, -34), (126, -32), (130, -32),
     (135, -35), (138, -35), (140, -38), (145, -38), (150, -37), (153, -32),
     (153, -27), (150, -22), (146, -19), (142, -15), (142, -11), (137, -12),
     (135, -15), (132, -12), (130, -13), (126, -14), (122, -17), (118, -20),
     (113, -22)],
    [(129, 31), (132, 33), (135, 34), (138, 35), (140, 38), (141, 42),
     (143, 44), (145, 44), (143, 42), (140, 39), (138, 36), (135, 34),
     (132, 33)],
]

# (story num, lon, lat)
PINS = [(1, 30.5, 50.4), (3, 77.2, 28.6), (4, 38.7, 9.0), (5, 2.3, 48.9),
        (6, 85.3, 27.7), (7, 127.0, 37.5), (9, 46.7, 24.7), (10, -66.9, 10.5),
        (11, 34.5, 31.5), (12, -77.0, 38.9)]


def draw_map(d, x, y, w, h):
    d.rectangle([x, y, x + w, y + h], fill=SKY)
    for poly in CONTINENTS:
        pts = []
        for lon, lat in poly:
            px = x + (lon + 180) / 360.0 * w
            py = y + (85 - lat) / 145.0 * h
            pts.append((px, py))
        d.polygon(pts, fill=(221, 211, 184), outline=(184, 168, 136))
    for num, lon, lat in PINS:
        px = x + (lon + 180) / 360.0 * w
        py = y + (85 - lat) / 145.0 * h
        r = 7
        d.ellipse([px - r, py - r, px + r, py + r], fill=RED, outline=WHITE, width=1)
        f = font(8, bold=True)
        s = str(num)
        d.text((px - f.getlength(s) / 2, py - 5), s, font=f, fill=WHITE)


# ---------------------------------------------------------------- layout
def columns(x0, total_w, n, gut=GUT):
    w = (total_w - gut * (n - 1)) // n
    out = []
    x = x0
    for i in range(n):
        last = (i == n - 1)
        ww = total_w - (x - x0) if last else w
        out.append((x, ww))
        x += w + gut
    return out


def draw_hero(d, x, y, w, h, item):
    num, tag, headline, deck, why, sources, pill_label, banner = item
    d.rectangle([x, y, x + w, y + h], fill=WHITE, outline=BORDER, width=1)
    SCENES[num](d, x + 1, y + 1, w - 2, 72)
    _banner(d, x + 1, y + 1, w - 2, 72, banner)
    badge(d, x + 14, y + 14, num)
    yy = y + 76
    d.text((x + 6, yy), tag, font=font(10, bold=True), fill=RED)
    yy += 13
    lines = wrap(headline, font(16, bold=True), w - 12)
    yy = draw_lines(d, x + 6, yy, lines[:2], font(16, bold=True), INK, 17)
    yy += 2
    lines = wrap(deck, font(10), w - 12)
    yy = draw_lines(d, x + 6, yy, lines[:2], font(10), INK, 11)
    fit_line(d, x + 6, y + h - 26,
             [("WHY IT MATTERS \u2014 ", True, RED), (why, False, NAVY)],
             w - 12, sizes=(9, 8))
    d.text((x + 6, y + h - 11), sources, font=font(8), fill=GREY)
    pw = pill_width(pill_label, 9)
    pill(d, x + w - 6 - pw, y + h - 13, pill_label,
         GREEN if pill_label == "CONFIRMED" else BLUE, 9)


def draw_panel(d, x, y, w, h, item):
    num, tag, headline, deck, sources, pill_label, banner = item
    d.rectangle([x, y, x + w, y + h], fill=WHITE, outline=BORDER, width=1)
    SCENES[num](d, x + 1, y + 1, w - 2, 70)
    _banner(d, x + 1, y + 1, w - 2, 70, banner)
    badge(d, x + 13, y + 13, num, r=11)
    yy = y + 74
    d.text((x + 6, yy), tag, font=font(9, bold=True), fill=RED)
    yy += 12
    lines = wrap(headline, font(12, bold=True), w - 12)
    yy = draw_lines(d, x + 6, yy, lines[:2], font(12, bold=True), INK, 14)
    yy += 2
    lines = wrap(deck, font(10), w - 12)
    yy = draw_lines(d, x + 6, yy, lines[:2], font(10), INK, 12)
    d.text((x + 6, y + h - 11), sources, font=font(8), fill=GREY)
    pw = pill_width(pill_label, 9)
    pill(d, x + w - 6 - pw, y + h - 13, pill_label,
         GREEN if pill_label == "CONFIRMED" else BLUE, 9)


def draw_also_row(d, x, y, w, item):
    num, lead, text, source = item
    for size in (10, 9, 8):
        fb = font(size, bold=True)
        fr = font(size)
        fg = font(size)
        parts = [(str(num) + " ", fb, RED), (lead + ": ", fb, NAVY),
                 (text + " ", fr, INK), ("\u2014 " + source, fg, GREY)]
        total = sum(f.getlength(t) for t, f, _ in parts)
        if total <= w or size == 8:
            cx = x
            for t, f, col in parts:
                d.text((cx, y), t, font=f, fill=col)
                cx += f.getlength(t)
            return


def build():
    img = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(img)
    content_w = W - 2 * MARGIN

    # kicker bar
    d.rectangle([0, 0, W, 20], fill=NAVY)
    d.text((MARGIN, 4), KICKER_LEFT, font=font(12, bold=True), fill=WHITE)
    fr = font(11)
    d.text((W - MARGIN - fr.getlength(KICKER_RIGHT), 4), KICKER_RIGHT,
           font=fr, fill=WHITE)

    # masthead
    fm = font(44, bold=True, serif=True)
    d.text(((W - fm.getlength(MASTHEAD)) / 2, 24), MASTHEAD, font=fm, fill=NAVY)
    # ticker
    ft = font(13)
    d.text(((W - ft.getlength(TICKER)) / 2, 76), TICKER, font=ft, fill=RED_DARK)

    # stat strip
    y0 = 92
    for (x, w), (big, label) in zip(columns(MARGIN, content_w, 6), STATS):
        d.rectangle([x, y0, x + w, y0 + 40], fill=WHITE, outline=BORDER, width=1)
        fb = font(25, bold=True)
        d.text((x + (w - fb.getlength(big)) / 2, y0 + 2), big, font=fb, fill=RED)
        fl = font(10)
        lines = wrap(label, fl, w - 10)
        ly = y0 + 28
        for line in lines[:1]:
            d.text((x + (w - fl.getlength(line)) / 2, ly), line, font=fl, fill=INK)

    # region strip
    y0 = 136
    d.rectangle([0, y0, W, y0 + 16], fill=NAVY)
    frg = font(9, bold=True)
    d.text(((W - frg.getlength(REGIONS)) / 2, y0 + 3), REGIONS, font=frg, fill=WHITE)

    # timeline strip
    y0 = 152
    d.rectangle([MARGIN, y0, W - MARGIN, y0 + 16], fill=(232, 236, 241))
    fx = MARGIN + 6
    fh = font(10, bold=True)
    d.text((fx, y0 + 3), "THURSDAY IN UTC", font=fh, fill=RED)
    fx += fh.getlength("THURSDAY IN UTC") + 14
    ftl = font(10)
    for time, label in TIMELINE:
        d.text((fx, y0 + 3), time, font=font(10, bold=True), fill=RED)
        fx += font(10, bold=True).getlength(time) + 3
        d.text((fx, y0 + 3), label + "  \u00b7  ", font=ftl, fill=NAVY)
        fx += ftl.getlength(label + "  \u00b7  ")

    # heroes row + map
    y0 = 172
    hero_h = 176
    cols = columns(MARGIN, content_w, 4)
    for (x, w), item in zip(cols[:3], HEROES):
        draw_hero(d, x, y0, w, hero_h, item)
    mx, mw = cols[3]
    d.rectangle([mx, y0, mx + mw, y0 + hero_h], fill=WHITE, outline=BORDER, width=1)
    fh2 = font(11, bold=True)
    d.text((mx + 6, y0 + 4), "WHERE IT HAPPENED", font=fh2, fill=NAVY)
    d.text((mx + mw - 6 - fh2.getlength("PIN = STORY"), y0 + 4), "PIN = STORY",
           font=fh2, fill=RED)
    draw_map(d, mx + 1, y0 + 20, mw - 2, 82)
    flg = font(9)
    ly = y0 + 106
    for i in range(7):
        d.text((mx + 6, ly + i * 9), MAP_LEGEND_LEFT[i], font=flg, fill=INK)
        if i < len(MAP_LEGEND_RIGHT):
            d.text((mx + mw // 2 + 2, ly + i * 9), MAP_LEGEND_RIGHT[i],
                   font=flg, fill=INK)

    # small panels, two rows of five
    for row, items in enumerate((PANELS[:5], PANELS[5:])):
        y0 = 352 + row * 162
        for (x, w), item in zip(columns(MARGIN, content_w, 5), items):
            draw_panel(d, x, y0, w, 158, item)

    # also-on header
    y0 = 676
    d.text((MARGIN, y0), "ALSO ON THURSDAY 3 DECEMBER",
           font=font(12, bold=True), fill=NAVY)
    ar = "45 MORE STORIES, EACH WITH ITS SOURCE"
    fa = font(10)
    d.text((W - MARGIN - fa.getlength(ar), y0 + 1), ar, font=fa, fill=GREY)
    d.line([MARGIN, y0 + 16, W - MARGIN, y0 + 16], fill=BORDER, width=1)

    # also-on list: 3 columns x 15 rows
    y0 = 696
    cols3 = columns(MARGIN, content_w, 3)
    for ci, (cx, cw) in enumerate(cols3):
        for ri in range(15):
            item = ALSO[ci * 15 + ri]
            draw_also_row(d, cx, y0 + ri * 16 + 1, cw, item)

    # date-check strip
    y0 = 940
    d.rectangle([MARGIN, y0, W - MARGIN, y0 + 46], fill=ORANGE_BG)
    fd1 = font(10, bold=True)
    d.text((MARGIN + 8, y0 + 3), DATECHECK_1A, font=fd1, fill=ORANGE_TX)
    d.text((MARGIN + 8, y0 + 15), DATECHECK_1B, font=fd1, fill=ORANGE_TX)
    fd2 = font(9)
    d.text((MARGIN + 8, y0 + 30), DATECHECK_2, font=fd2, fill=ORANGE_TX)

    # footer legend
    y0 = 990
    fl = font(10)
    segs = [("OFFICIAL", BLUE), (" \u2014 an authority\u2019s own word, count or data  \u00b7  ", INK),
            ("CONFIRMED", GREEN), (" \u2014 two or more outlets  \u00b7  ", INK),
            ("REPORTED", (230, 81, 0)), (" \u2014 one outlet, or a count still moving  \u00b7  ", INK),
            ("CLAIM", (106, 27, 154)), (" \u2014 one side\u2019s word, unverified", INK)]
    cx = MARGIN
    for t, col in segs:
        f = font(10, bold=True) if col in (BLUE, GREEN, (230, 81, 0), (106, 27, 154)) else fl
        d.text((cx, y0), t, font=f, fill=col)
        cx += f.getlength(t)
    ff = font(9)
    foot2 = ("Scenes are drawings, not photos \u00b7 All times UTC \u00b7 "
             "58 dated stories, each with its source \u00b7 The World in One Day")
    d.text((MARGIN, y0 + 14), foot2, font=ff, fill=GREY)
    return img


def main():
    outdir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    os.makedirs(outdir, exist_ok=True)
    img = build()
    path = os.path.join(outdir, "entry.png")
    img.save(path, "PNG")
    print("wrote", path, img.size)


if __name__ == "__main__":
    main()
