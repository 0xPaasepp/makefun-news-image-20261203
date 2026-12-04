#!/usr/bin/env python3
"""The World in One Picture - Thursday 3 December 2026 (rebuild v3).
Pure stdlib only: os, sys, zlib, struct, math. No PIL, no system fonts,
no network, no reads outside the repository. Draws the whole page with a
hand-rolled PNG encoder, raw RGB bytearray drawing, a 5x7 bitmap font
rendered through a 2x-supersampled anti-aliased text engine, and 13
hand-drawn flat-vector news scenes.
"""
import math
import os
import struct
import sys
import zlib

W, H = 1024, 1024

# ---------------------------------------------------------------- palette
CREAM = (247, 243, 232)
PAPER = (252, 250, 244)
NAVY = (18, 40, 75)
NAVY2 = (28, 58, 105)
RED = (176, 30, 36)
RED2 = (198, 52, 48)
ORANGE = (232, 116, 28)
GOLD = (212, 160, 32)
INK = (24, 24, 28)
GREY = (110, 110, 112)
LGREY = (210, 208, 198)
WHITE = (255, 255, 255)
SKY = (183, 214, 235)
SKY2 = (141, 190, 224)
SEA = (206, 226, 238)
LAND = (233, 220, 180)
LAND2 = (226, 208, 162)
GREEN = (31, 122, 66)
GREEN2 = (46, 160, 90)
BLUE = (36, 90, 168)
BLUE2 = (58, 122, 200)
BROWN = (122, 86, 52)
DARK = (30, 34, 44)

# ------------------------------------------------------------------- image
img = bytearray(W * H * 3)


def px(x, y, c):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        img[i] = c[0]
        img[i + 1] = c[1]
        img[i + 2] = c[2]


def getpx(x, y):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        return (img[i], img[i + 1], img[i + 2])
    return (0, 0, 0)


def rect(x, y, w, h, c):
    x0 = max(0, x)
    y0 = max(0, y)
    x1 = min(W, x + w)
    y1 = min(H, y + h)
    for yy in range(y0, y1):
        base = (yy * W + x0) * 3
        for xx in range(x0, x1):
            i = base + (xx - x0) * 3
            img[i] = c[0]
            img[i + 1] = c[1]
            img[i + 2] = c[2]


def hline(x, y, w, c):
    rect(x, y, w, 1, c)


def vline(x, y, h, c):
    rect(x, y, 1, h, c)


def line(x0, y0, x1, y1, c):
    dx = abs(x1 - x0)
    dy = -abs(y1 - y0)
    sx = 1 if x0 < x1 else -1
    sy = 1 if y0 < y1 else -1
    err = dx + dy
    while True:
        px(x0, y0, c)
        if x0 == x1 and y0 == y1:
            break
        e2 = 2 * err
        if e2 >= dy:
            err += dy
            x0 += sx
        if e2 <= dx:
            err += dx
            y0 += sy


def circle(cx, cy, r, c):
    for yy in range(cy - r, cy + r + 1):
        dx = int(math.sqrt(max(0, r * r - (yy - cy) ** 2)))
        hline(cx - dx, yy, 2 * dx + 1, c)


def ring(cx, cy, r, c, t=2):
    for k in range(t):
        rr = r - k
        for a in range(360):
            rad = math.radians(a)
            px(int(cx + rr * math.cos(rad)), int(cy + rr * math.sin(rad)), c)


def poly(points, c):
    """Scanline fill of a simple polygon."""
    if not points:
        return
    ys = [p[1] for p in points]
    for y in range(max(0, min(ys)), min(H, max(ys) + 1)):
        xs = []
        n = len(points)
        for i in range(n):
            x0, y0 = points[i]
            x1, y1 = points[(i + 1) % n]
            if (y0 <= y < y1) or (y1 <= y < y0):
                xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
        xs.sort()
        for k in range(0, len(xs) - 1, 2):
            hline(int(math.ceil(xs[k])), y, int(xs[k + 1]) - int(math.ceil(xs[k])) + 1, c)


def tri(x0, y0, x1, y1, x2, y2, c):
    poly([(x0, y0), (x1, y1), (x2, y2)], c)


def rrect(x, y, w, h, r, c):
    rect(x + r, y, w - 2 * r, h, c)
    rect(x, y + r, w, h - 2 * r, c)
    for cx, cy in ((x + r, y + r), (x + w - r - 1, y + r),
                   (x + r, y + h - r - 1), (x + w - r - 1, y + h - r - 1)):
        circle(cx, cy, r, c)


def rrect_outline(x, y, w, h, r, c):
    hline(x + r, y, w - 2 * r, c)
    hline(x + r, y + h - 1, w - 2 * r, c)
    vline(x, y + r, h - 2 * r, c)
    vline(x + w - 1, y + r, h - 2 * r, c)
    for cx, cy, a0 in ((x + r, y + r, 180), (x + w - r - 1, y + r, 270),
                       (x + w - r - 1, y + h - r - 1, 0), (x + r, y + h - r - 1, 90)):
        for a in range(a0, a0 + 91):
            rad = math.radians(a)
            px(int(cx + r * math.cos(rad)), int(cy + r * math.sin(rad)), c)


# -------------------------------------------------------------------- font
# Classic 5x7 bitmap font. Each glyph is 7 rows of 5 cells, '#' = on.
FONT = {
' ': (".....", ".....", ".....", ".....", ".....", ".....", "....."),
'!': ("..#..", "..#..", "..#..", "..#..", "..#..", ".....", "..#.."),
'"': (".#.#.", ".#.#.", ".#.#.", ".....", ".....", ".....", "....."),
'#': (".#.#.", ".#.#.", "#####", ".#.#.", "#####", ".#.#.", ".#.#."),
'$': ("..#..", ".####", "#.#...", ".###.", "..#.#", "####.", "..#.."),
'%': ("##..#", "##.#.", "....#", "...#.", "..#..", ".#.#.", "#..##"),
'&': (".##..", "#..#.", "#.#..", ".#...", "#.#.#", "#..#.", ".##.#"),
"'": ("..#..", "..#..", ".#...", ".....", ".....", ".....", "....."),
'(': ("...#.", "..#..", ".#...", ".#...", ".#...", "..#..", "...#."),
')': (".#...", "..#..", "...#.", "...#.", "...#.", "..#..", ".#..."),
'*': (".....", "..#..", "#.#.#", ".###.", "#.#.#", "..#..", "....."),
'+': (".....", "..#..", "..#..", "#####", "..#..", "..#..", "....."),
',': (".....", ".....", ".....", ".....", ".##..", "..#..", ".#..."),
'-': (".....", ".....", ".....", ".###.", ".....", ".....", "....."),
'.': (".....", ".....", ".....", ".....", ".....", ".##..", ".##.."),
'/': ("....#", "...#.", "...#.", "..#..", ".#...", ".#...", "#...."),
'0': (".###.", "#...#", "#..##", "#.#.#", "##..#", "#...#", ".###."),
'1': ("..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."),
'2': (".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"),
'3': ("#####", "...#.", "..#..", "...#.", "....#", "#...#", ".###."),
'4': ("...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."),
'5': ("#####", "#....", "####.", "....#", "....#", "#...#", ".###."),
'6': ("..##.", ".#...", "#....", "####.", "#...#", "#...#", ".###."),
'7': ("#####", "....#", "...#.", "..#..", ".#...", ".#...", ".#..."),
'8': (".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."),
'9': (".###.", "#...#", "#...#", ".####", "....#", "...#.", ".##.."),
':': (".....", ".##..", ".##..", ".....", ".##..", ".##..", "....."),
';': (".....", ".##..", ".##..", ".....", ".##..", "..#..", ".#..."),
'<': ("...#.", "..#..", ".#...", "#....", ".#...", "..#..", "...#."),
'=': (".....", ".....", "#####", ".....", "#####", ".....", "....."),
'>': (".#...", "..#..", "...#.", "....#", "...#.", "..#..", ".#..."),
'?': (".###.", "#...#", "....#", "...#.", "..#..", ".....", "..#.."),
'@': (".###.", "#...#", "#.###", "#.#.#", "#.##.", "#....", ".###."),
'A': (".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
'B': ("####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."),
'C': (".###.", "#...#", "#....", "#....", "#....", "#...#", ".###."),
'D': ("####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."),
'E': ("#####", "#....", "#....", "####.", "#....", "#....", "#####"),
'F': ("#####", "#....", "#....", "####.", "#....", "#....", "#...."),
'G': (".###.", "#...#", "#....", "#.###", "#...#", "#...#", ".####"),
'H': ("#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
'I': (".###.", "..#..", "..#..", "..#..", "..#..", "..#..", ".###."),
'J': ("..###", "...#.", "...#.", "...#.", "...#.", "#..#.", ".##.."),
'K': ("#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"),
'L': ("#....", "#....", "#....", "#....", "#....", "#....", "#####"),
'M': ("#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"),
'N': ("#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"),
'O': (".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
'P': ("####.", "#...#", "#...#", "####.", "#....", "#....", "#...."),
'Q': (".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"),
'R': ("####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"),
'S': (".####", "#....", "#....", ".###.", "....#", "....#", "####."),
'T': ("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."),
'U': ("#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
'V': ("#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."),
'W': ("#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"),
'X': ("#...#", "#...#", ".#.#.", "..#..", ".#.#.", "#...#", "#...#"),
'Y': ("#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."),
'Z': ("#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"),
'[': (".###.", ".#...", ".#...", ".#...", ".#...", ".#...", ".###."),
'\\': ("#....", ".#...", ".#...", "..#..", "...#.", "...#.", "....#"),
']': (".###.", "...#.", "...#.", "...#.", "...#.", "...#.", ".###."),
'^': ("..#..", ".#.#.", "#...#", ".....", ".....", ".....", "....."),
'_': (".....", ".....", ".....", ".....", ".....", ".....", "#####"),
'`': ("..#..", "..#..", "...#.", ".....", ".....", ".....", "....."),
'a': (".....", ".....", ".###.", "....#", ".####", "#...#", ".####"),
'b': ("#....", "#....", "####.", "#...#", "#...#", "#...#", "####."),
'c': (".....", ".....", ".###.", "#....", "#....", "#...#", ".###."),
'd': ("....#", "....#", ".####", "#...#", "#...#", "#...#", ".####"),
'e': (".....", ".....", ".###.", "#...#", "#####", "#....", ".###."),
'f': ("..##.", ".#..#", ".#...", "####.", ".#...", ".#...", ".#..."),
'g': (".....", ".####", "#...#", "#...#", ".####", "....#", ".###."),
'h': ("#....", "#....", "####.", "#...#", "#...#", "#...#", "#...#"),
'i': ("..#..", ".....", ".##..", "..#..", "..#..", "..#..", ".###."),
'j': ("...#.", ".....", "..##.", "...#.", "...#.", "#..#.", ".##.."),
'k': ("#....", "#....", "#..#.", "#.#..", "##...", "#.#..", "#..#."),
'l': (".##..", "..#..", "..#..", "..#..", "..#..", "..#..", ".###."),
'm': (".....", ".....", "##.#.", "#.#.#", "#.#.#", "#.#.#", "#.#.#"),
'n': (".....", ".....", "####.", "#...#", "#...#", "#...#", "#...#"),
'o': (".....", ".....", ".###.", "#...#", "#...#", "#...#", ".###."),
'p': (".....", ".....", "####.", "#...#", "#...#", "####.", "#...."),
'q': (".....", ".....", ".####", "#...#", "#...#", ".####", "....#"),
'r': (".....", ".....", "#.##.", "##..#", "#....", "#....", "#...."),
's': (".....", ".....", ".####", "#....", ".###.", "....#", "####."),
't': (".#...", ".#...", "###..", ".#...", ".#...", ".#..#", "..##."),
'u': (".....", ".....", "#...#", "#...#", "#...#", "#..##", ".##.#"),
'v': (".....", ".....", "#...#", "#...#", "#...#", ".#.#.", "..#.."),
'w': (".....", ".....", "#...#", "#.#.#", "#.#.#", "#.#.#", ".#.#."),
'x': (".....", ".....", "#...#", ".#.#.", "..#..", ".#.#.", "#...#"),
'y': (".....", ".....", "#...#", "#...#", ".####", "....#", ".###."),
'z': (".....", ".....", "#####", "...#.", "..#..", ".#...", "#####"),
'{': ("...#.", "..#..", "..#..", ".##..", "..#..", "..#..", "...#."),
'|': ("..#..", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."),
'}': (".#...", "..#..", "..#..", "..##.", "..#..", "..#..", ".#..."),
'~': (".....", ".....", ".#..#", "#.##.", ".....", ".....", "....."),
'°': ("..#..", ".#.#.", "..#..", ".....", ".....", ".....", "....."),
'·': (".....", ".....", ".....", ".....", ".##..", ".##..", "....."),
'—': (".....", ".....", ".....", "#####", ".....", ".....", "....."),
'–': (".....", ".....", ".....", ".###.", ".....", ".....", "....."),
'’': ("..#..", "..#..", ".#...", ".....", ".....", ".....", "....."),
'“': (".#.#.", ".#.#.", ".#.#.", ".....", ".....", ".....", "....."),
'”': (".#.#.", ".#.#.", ".#.#.", ".....", ".....", ".....", "....."),
'↑': ("..#..", ".###.", "#.#.#", "..#..", "..#..", "..#..", "..#.."),
'→': (".....", "..#..", "...#.", "#####", "...#.", "..#..", "....."),
'€': ("..##.", ".#..#", "#####", ".#...", "#####", ".#..#", "..##."),
'£': ("..##.", ".#..#", ".#...", "####.", ".#...", ".#..#", "#####"),
}

BLANK = (".....", ".....", ".....", ".....", ".....", ".....", ".....")

# ------------------------------------------------- anti-aliased text engine
# Text is drawn into a 2x buffer, then composited with coverage blending.
SS = 2
TB = bytearray(W * SS * H * SS * 3)
TM = bytearray(W * SS * H * SS)


def _tb_fill(x, y, w, h, c):
    x0 = max(0, x)
    y0 = max(0, y)
    x1 = min(W * SS, x + w)
    y1 = min(H * SS, y + h)
    for yy in range(y0, y1):
        base = (yy * W * SS + x0) * 3
        for xx in range(x0, x1):
            i = base + (xx - x0) * 3
            TB[i] = c[0]
            TB[i + 1] = c[1]
            TB[i + 2] = c[2]
        mbase = yy * W * SS + x0
        for xx in range(x0, x1):
            TM[mbase + (xx - x0)] = 1


def _composite(x0, y0, x1, y1):
    x0 = max(0, x0)
    y0 = max(0, y0)
    x1 = min(W, x1)
    y1 = min(H, y1)
    for yy in range(y0, y1):
        for xx in range(x0, x1):
            cov = 0
            fr = fg = fb = 0
            for dy in range(SS):
                for dx in range(SS):
                    sx = xx * SS + dx
                    sy = yy * SS + dy
                    if TM[sy * W * SS + sx]:
                        cov += 1
                        j = (sy * W * SS + sx) * 3
                        fr += TB[j]
                        fg += TB[j + 1]
                        fb += TB[j + 2]
            if cov == 0:
                continue
            i = (yy * W + xx) * 3
            if cov == 4:
                img[i] = fr // 4
                img[i + 1] = fg // 4
                img[i + 2] = fb // 4
            else:
                img[i] = (fr + img[i] * (4 - cov)) // 4
                img[i + 1] = (fg + img[i + 1] * (4 - cov)) // 4
                img[i + 2] = (fb + img[i + 2] * (4 - cov)) // 4
            # clear the subpixels so a later run composites cleanly
            for dy in range(SS):
                for dx in range(SS):
                    sx = xx * SS + dx
                    sy = yy * SS + dy
                    TM[sy * W * SS + sx] = 0


def text_w(text, scale):
    return len(text) * 6 * scale


def draw_text(x, y, scale, text, color, bold=False, align="l"):
    """Draw text with its top-left at (x, y); scale = output px per glyph
    cell (may be fractional: 1.0, 1.5, 2.5, 4.0, 5.5). Returns width used."""
    if align == "c":
        x = x - text_w(text, scale) / 2
    elif align == "r":
        x = x - text_w(text, scale)
    cell = int(round(scale * SS))
    if cell < 2:
        cell = 2
    bx0 = int(x)
    by0 = int(y)
    bx1 = int(x + text_w(text, scale)) + 2
    by1 = int(y + 7 * scale) + 2
    cx = x
    for ch in text:
        g = FONT.get(ch, BLANK)
        for gy in range(7):
            row = g[gy]
            for gx in range(5):
                if row[gx] == '#':
                    sx = int(round((cx + gx * scale) * SS))
                    sy = int(round((y + gy * scale) * SS))
                    _tb_fill(sx, sy, cell, cell, color)
                    if bold:
                        _tb_fill(sx + 1, sy, cell, cell, color)
        cx += 6 * scale
    _composite(bx0, by0, bx1, by1)
    return text_w(text, scale)


def wrap(text, max_w, scale):
    words = text.split(" ")
    lines = []
    cur = ""
    for wd in words:
        t = (cur + " " + wd).strip()
        if text_w(t, scale) <= max_w or not cur:
            cur = t
        else:
            lines.append(cur)
            cur = wd
    if cur:
        lines.append(cur)
    return lines


def pill(x, y, text, fg, bg, scale=1.0, pad=4):
    w = int(text_w(text, scale)) + pad * 2
    h = int(7 * scale) + 6
    rrect(x, y, w, h, 3, bg)
    draw_text(x + pad, y + 3, scale, text, fg, bold=True)
    return w


def num_badge(x, y, n, d=22):
    circle(x + d // 2, y + d // 2, d // 2, RED)
    ring(x + d // 2, y + d // 2, d // 2, WHITE, 1)
    draw_text(x + d // 2, y + d // 2 - 4, 1.0, str(n), WHITE, bold=True, align="c")


# -------------------------------------------------------------------- scenes
def scene_kyiv(x, y, w, h):
    rect(x, y, w, h, SKY)
    circle(x + int(w * 0.78), y + int(h * 0.22), 12, (250, 220, 130))
    # smoke plume
    for cx, cy, r in ((0.62, 0.30, 13), (0.66, 0.20, 16), (0.70, 0.12, 12),
                      (0.58, 0.16, 10)):
        circle(x + int(w * cx), y + int(h * cy), r, (105, 105, 108))
    # mall building
    rect(x + int(w * 0.06), y + int(h * 0.55), int(w * 0.88), int(h * 0.30), (228, 228, 224))
    rect(x + int(w * 0.06), y + int(h * 0.55), int(w * 0.88), 5, NAVY2)
    for i in range(6):
        rect(x + int(w * (0.11 + i * 0.14)), y + int(h * 0.62), int(w * 0.09), int(h * 0.14), (120, 170, 205))
    # fire on roof
    tri(x + int(w * 0.60), y + int(h * 0.55), x + int(w * 0.66), y + int(h * 0.30),
        x + int(w * 0.72), y + int(h * 0.55), ORANGE)
    tri(x + int(w * 0.63), y + int(h * 0.55), x + int(w * 0.66), y + int(h * 0.38),
        x + int(w * 0.69), y + int(h * 0.55), (250, 200, 40))
    # street + fire truck
    rect(x, y + int(h * 0.85), w, int(h * 0.15), (90, 90, 92))
    rect(x + int(w * 0.10), y + int(h * 0.68), int(w * 0.20), int(h * 0.15), RED)
    rect(x + int(w * 0.30), y + int(h * 0.72), int(w * 0.10), int(h * 0.11), RED)
    rect(x + int(w * 0.32), y + int(h * 0.73), int(w * 0.06), int(h * 0.06), SKY)
    circle(x + int(w * 0.15), y + int(h * 0.85), 4, DARK)
    circle(x + int(w * 0.35), y + int(h * 0.85), 4, DARK)
    line(x + int(w * 0.40), y + int(h * 0.72), x + int(w * 0.58), y + int(h * 0.56), WHITE)


def scene_climate(x, y, w, h):
    rect(x, y, w, h, NAVY)
    # bar chart, rising to the right, last bars red
    n = 12
    bw = w // (n + 2)
    for i in range(n):
        bh = int(h * (0.25 + 0.55 * (i / (n - 1)) ** 1.4))
        col = (235, 120, 60) if i >= 9 else (240, 200, 90) if i >= 6 else (90, 140, 190)
        rect(x + 8 + i * bw, y + h - 14 - bh, bw - 3, bh, col)
    # dashed 2C line
    ly = y + int(h * 0.30)
    for dx in range(0, w - 8, 10):
        hline(x + 4 + dx, ly, 6, (250, 220, 130))
    # thermometer
    tx = x + w - 26
    rect(tx, y + 8, 8, int(h * 0.62), WHITE)
    rect(tx + 2, y + 10, 4, int(h * 0.62) - 4, RED)
    circle(tx + 4, y + int(h * 0.72), 9, RED)
    circle(tx + 4, y + int(h * 0.72), 5, (250, 120, 110))


def scene_india(x, y, w, h):
    rect(x, y, w, h, SKY)
    # parliament dome building
    rect(x + int(w * 0.10), y + int(h * 0.55), int(w * 0.80), int(h * 0.30), (214, 196, 160))
    for i in range(6):
        rect(x + int(w * (0.14 + i * 0.13)), y + int(h * 0.62), int(w * 0.05), int(h * 0.20), (170, 150, 110))
    circle(x + w // 2, y + int(h * 0.55), int(w * 0.16), (196, 172, 128))
    rect(x + w // 2 - 2, y + int(h * 0.30), 4, int(h * 0.25), (170, 150, 110))
    # hemicycle of seats
    for r_i, rr in enumerate((int(w * 0.30), int(w * 0.22), int(w * 0.14))):
        for k in range(9):
            ang = math.radians(200 + k * 20)
            px0 = x + w // 2 + int(rr * math.cos(ang))
            py0 = y + int(h * 0.52) + int(rr * 0.55 * math.sin(ang))
            col = (220, 120, 60) if k % 3 == 0 else (60, 120, 190) if k % 3 == 1 else (40, 140, 90)
            circle(px0, py0, 4, col)
    # flag
    vline(x + int(w * 0.88), y + int(h * 0.08), int(h * 0.30), (90, 90, 90))
    rect(x + int(w * 0.88), y + int(h * 0.08), 16, 5, (255, 153, 51))
    rect(x + int(w * 0.88), y + int(h * 0.08) + 5, 16, 5, WHITE)
    rect(x + int(w * 0.88), y + int(h * 0.08) + 10, 16, 5, (19, 136, 8))


def scene_ethiopia(x, y, w, h):
    rect(x, y, w, h, SKY)
    # flag on pole
    vline(x + int(w * 0.12), y + int(h * 0.10), int(h * 0.55), (90, 90, 90))
    rect(x + int(w * 0.12), y + int(h * 0.10), int(w * 0.30), int(h * 0.10), (12, 122, 64))
    rect(x + int(w * 0.12), y + int(h * 0.20), int(w * 0.30), int(h * 0.10), (252, 209, 22))
    rect(x + int(w * 0.12), y + int(h * 0.30), int(w * 0.30), int(h * 0.10), (218, 41, 28))
    circle(x + int(w * 0.27), y + int(h * 0.25), 7, BLUE)
    # parliament building
    rect(x + int(w * 0.45), y + int(h * 0.50), int(w * 0.50), int(h * 0.35), (220, 205, 170))
    tri(x + int(w * 0.45), y + int(h * 0.50), x + int(w * 0.70), y + int(h * 0.32),
        x + int(w * 0.95), y + int(h * 0.50), (180, 160, 120))
    for i in range(4):
        rect(x + int(w * (0.50 + i * 0.11)), y + int(h * 0.60), int(w * 0.05), int(h * 0.22), (140, 120, 85))
    rect(x, y + int(h * 0.85), w, int(h * 0.15), (120, 160, 90))


def scene_nuclear(x, y, w, h):
    rect(x, y, w, h, NAVY)
    # EU star circle
    cx, cy = x + int(w * 0.28), y + int(h * 0.42)
    for k in range(12):
        ang = math.radians(k * 30 - 90)
        sx = cx + int(26 * math.cos(ang))
        sy = cy + int(26 * math.sin(ang))
        circle(sx, sy, 3, GOLD)
    # umbrella arc (deterrent)
    for a in range(180, 361, 4):
        rad = math.radians(a)
        px(int(x + w * 0.62 + 34 * math.cos(rad)), int(y + h * 0.52 + 26 * math.sin(rad)), (240, 240, 240))
    rect(x + int(w * 0.62) - 2, y + int(h * 0.52), 4, int(h * 0.22), (240, 240, 240))
    # French flag
    rect(x + int(w * 0.78), y + int(h * 0.62), 10, 16, BLUE2)
    rect(x + int(w * 0.78) + 10, y + int(h * 0.62), 10, 16, WHITE)
    rect(x + int(w * 0.78) + 20, y + int(h * 0.62), 10, 16, RED)
    rect(x, y + int(h * 0.85), w, int(h * 0.15), (40, 60, 100))


def scene_nepal(x, y, w, h):
    rect(x, y, w, h, SKY)
    circle(x + int(w * 0.82), y + int(h * 0.20), 11, (250, 220, 130))
    tri(x, y + h, x + int(w * 0.35), y + int(h * 0.18), x + int(w * 0.62), y + h, (120, 130, 145))
    tri(x + int(w * 0.30), y + h, x + int(w * 0.62), y + int(h * 0.08), x + int(w * 0.95), y + h, (90, 105, 125))
    tri(x + int(w * 0.55), y + int(h * 0.22), x + int(w * 0.62), y + int(h * 0.08),
        x + int(w * 0.69), y + int(h * 0.22), WHITE)
    tri(x + int(w * 0.28), y + int(h * 0.32), x + int(w * 0.35), y + int(h * 0.18),
        x + int(w * 0.42), y + int(h * 0.32), WHITE)
    rect(x, y + int(h * 0.82), w, int(h * 0.18), (110, 150, 95))
    # prayer flags
    line(x + int(w * 0.05), y + int(h * 0.30), x + int(w * 0.45), y + int(h * 0.42), DARK)
    for i, c in enumerate((RED, GOLD, GREEN, BLUE, WHITE)):
        rect(x + int(w * (0.08 + i * 0.07)), y + int(h * (0.31 + i * 0.022)), 8, 7, c)


def scene_seoul(x, y, w, h):
    rect(x, y, w, h, SKY)
    # courthouse
    rect(x + int(w * 0.12), y + int(h * 0.45), int(w * 0.76), int(h * 0.40), (225, 215, 190))
    tri(x + int(w * 0.12), y + int(h * 0.45), x + w // 2, y + int(h * 0.22),
        x + int(w * 0.88), y + int(h * 0.45), (190, 175, 140))
    for i in range(5):
        rect(x + int(w * (0.17 + i * 0.14)), y + int(h * 0.55), int(w * 0.05), int(h * 0.28), (160, 145, 110))
    # scales of justice
    vline(x + w // 2, y + int(h * 0.05), int(h * 0.30), GOLD)
    line(x + int(w * 0.38), y + int(h * 0.12), x + int(w * 0.62), y + int(h * 0.12), GOLD)
    tri(x + int(w * 0.33), y + int(h * 0.12), x + int(w * 0.38), y + int(h * 0.24),
        x + int(w * 0.43), y + int(h * 0.12), GOLD)
    tri(x + int(w * 0.57), y + int(h * 0.12), x + int(w * 0.62), y + int(h * 0.24),
        x + int(w * 0.67), y + int(h * 0.12), GOLD)
    rect(x, y + int(h * 0.85), w, int(h * 0.15), (110, 150, 95))


def scene_bitcoin(x, y, w, h):
    rect(x, y, w, h, (24, 26, 34))
    # chart line falling
    pts = [(0.05, 0.25), (0.25, 0.35), (0.45, 0.30), (0.65, 0.55), (0.85, 0.75), (0.97, 0.85)]
    for i in range(len(pts) - 1):
        line(x + int(w * pts[i][0]), y + int(h * pts[i][1]),
             x + int(w * pts[i + 1][0]), y + int(h * pts[i + 1][1]), (235, 80, 70))
    for px0, py0 in pts:
        circle(x + int(w * px0), y + int(h * py0), 3, (235, 80, 70))
    # coin
    circle(x + int(w * 0.30), y + int(h * 0.62), 20, (247, 147, 26))
    ring(x + int(w * 0.30), y + int(h * 0.62), 20, (255, 200, 90), 2)
    rect(x + int(w * 0.30) - 8, y + int(h * 0.62) - 11, 16, 22, (247, 147, 26))
    draw_text(x + int(w * 0.30), y + int(h * 0.62) - 9, 2.5, "B", WHITE, bold=True, align="c")


def scene_riyadh(x, y, w, h):
    rect(x, y, w, h, (16, 22, 48))
    for sx, sy in ((0.1, 0.15), (0.3, 0.08), (0.5, 0.18), (0.7, 0.10), (0.9, 0.2), (0.2, 0.3)):
        circle(x + int(w * sx), y + int(h * sy), 2, WHITE)
    # tower
    rect(x + int(w * 0.38), y + int(h * 0.25), int(w * 0.24), int(h * 0.60), (70, 90, 130))
    for i in range(5):
        rect(x + int(w * 0.42), y + int(h * (0.32 + i * 0.10)), int(w * 0.16), 4, (250, 220, 130))
    tri(x + int(w * 0.38), y + int(h * 0.25), x + w // 2, y + int(h * 0.10),
        x + int(w * 0.62), y + int(h * 0.25), (90, 110, 150))
    # debris streaks + burst
    line(x + int(w * 0.70), y + int(h * 0.15), x + int(w * 0.55), y + int(h * 0.40), ORANGE)
    line(x + int(w * 0.78), y + int(h * 0.28), x + int(w * 0.60), y + int(h * 0.45), (250, 200, 60))
    circle(x + int(w * 0.56), y + int(h * 0.42), 6, ORANGE)
    circle(x + int(w * 0.56), y + int(h * 0.42), 3, (250, 220, 100))
    rect(x, y + int(h * 0.85), w, int(h * 0.15), (30, 36, 56))


def scene_plane(x, y, w, h):
    rect(x, y, w, h, SKY)
    # dashed route arc
    for t in range(0, 101, 8):
        ang = math.radians(200 + t * 1.4)
        px0 = x + int(w * 0.50) + int(w * 0.42 * math.cos(ang))
        py0 = y + int(h * 0.55) + int(h * 0.38 * math.sin(ang))
        circle(px0, py0, 2, NAVY2)
    # plane
    rect(x + int(w * 0.55), y + int(h * 0.28), int(w * 0.30), 8, WHITE)
    tri(x + int(w * 0.85), y + int(h * 0.28), x + int(w * 0.97), y + int(h * 0.32),
        x + int(w * 0.85), y + int(h * 0.36), WHITE)
    rect(x + int(w * 0.62), y + int(h * 0.20), 6, 8, WHITE)
    rect(x + int(w * 0.62), y + int(h * 0.36), 6, 8, WHITE)
    # skyline
    for i, bh in enumerate((0.25, 0.40, 0.30, 0.45, 0.35)):
        rect(x + int(w * (0.05 + i * 0.16)), y + int(h * (0.85 - bh)), int(w * 0.12), int(h * bh), (90, 110, 140))
    rect(x, y + int(h * 0.85), w, int(h * 0.15), (110, 150, 95))


def scene_tents(x, y, w, h):
    rect(x, y, w, h, (200, 205, 210))
    # rain
    for i in range(14):
        rx = x + int(w * (0.05 + 0.07 * i))
        line(rx, y + 4, rx - 3, y + 14, (120, 140, 160))
    # tents
    for i, (tx, ts) in enumerate(((0.08, 0.20), (0.32, 0.24), (0.58, 0.20), (0.80, 0.16))):
        tri(x + int(w * tx), y + int(h * 0.75), x + int(w * (tx + ts / 2)), y + int(h * 0.40),
            x + int(w * (tx + ts)), y + int(h * 0.75), (235, 225, 200))
        tri(x + int(w * (tx + ts / 2 - 0.02)), y + int(h * 0.75),
            x + int(w * (tx + ts / 2)), y + int(h * 0.58),
            x + int(w * (tx + ts / 2 + 0.02)), y + int(h * 0.75), (90, 80, 70))
    rect(x, y + int(h * 0.75), w, int(h * 0.25), (150, 140, 110))


def scene_jobless(x, y, w, h):
    rect(x, y, w, h, PAPER)
    # descending green bars
    vals = (0.62, 0.55, 0.58, 0.48, 0.42, 0.35)
    bw = w // 8
    for i, v in enumerate(vals):
        bh = int(h * v)
        rect(x + 10 + i * bw, y + h - 12 - bh, bw - 4, bh, GREEN2)
    # red dashed trend + arrow
    for dx in range(0, w - 10, 9):
        px0 = x + 6 + dx
        py0 = y + int(h * 0.30) + int(dx * 0.45)
        hline(px0, py0, 5, RED)
    ax, ay = x + w - 16, y + int(h * 0.30) + int((w - 16) * 0.45)
    tri(ax, ay, ax - 12, ay - 2, ax - 2, ay + 10, RED)


def scene_clipper(x, y, w, h):
    rect(x, y, w, h, (10, 14, 34))
    for sx, sy in ((0.08, 0.12), (0.25, 0.08), (0.45, 0.2), (0.65, 0.10), (0.85, 0.16), (0.15, 0.35), (0.9, 0.4)):
        circle(x + int(w * sx), y + int(h * sy), 2, WHITE)
    # Earth
    circle(x + int(w * 0.28), y + int(h * 0.62), 22, BLUE2)
    circle(x + int(w * 0.24), y + int(h * 0.58), 7, GREEN2)
    circle(x + int(w * 0.33), y + int(h * 0.68), 5, GREEN2)
    # dashed trajectory
    for t in range(0, 101, 9):
        px0 = x + int(w * (0.28 + 0.55 * t / 100))
        py0 = y + int(h * (0.62 - 0.45 * t / 100))
        circle(px0, py0, 2, (250, 220, 130))
    # spacecraft
    rect(x + int(w * 0.72), y + int(h * 0.22), 14, 10, (220, 220, 220))
    rect(x + int(w * 0.72) - 16, y + int(h * 0.23), 14, 8, BLUE)
    rect(x + int(w * 0.72) + 16, y + int(h * 0.23), 14, 8, BLUE)
    circle(x + int(w * 0.90), y + int(h * 0.45), 8, (230, 180, 120))


# ---------------------------------------------------------------------- map
def draw_map(x, y, w, h):
    rect(x, y, w, h, SEA)
    # continents (simplified, recognizable)
    poly([(x + 18, y + 22), (x + 58, y + 12), (x + 88, y + 22), (x + 82, y + 48),
          (x + 62, y + 62), (x + 42, y + 56), (x + 22, y + 42)], LAND)          # N America
    poly([(x + 58, y + 72), (x + 84, y + 68), (x + 94, y + 88), (x + 78, y + 112),
          (x + 62, y + 96)], LAND2)                                             # S America
    poly([(x + 118, y + 16), (x + 144, y + 12), (x + 154, y + 28), (x + 138, y + 40),
          (x + 122, y + 36)], LAND)                                             # Europe
    poly([(x + 124, y + 48), (x + 154, y + 44), (x + 164, y + 68), (x + 152, y + 96),
          (x + 132, y + 90), (x + 122, y + 66)], LAND2)                         # Africa
    poly([(x + 158, y + 12), (x + 222, y + 8), (x + 232, y + 34), (x + 214, y + 56),
          (x + 188, y + 52), (x + 168, y + 36)], LAND)                          # Asia
    poly([(x + 190, y + 100), (x + 222, y + 96), (x + 226, y + 110), (x + 198, y + 116)], LAND2)  # Australia
    pins = {1: (140, 24), 2: (96, 52), 3: (186, 46), 4: (140, 74), 5: (126, 30),
            6: (198, 34), 7: (214, 28), 8: (222, 104), 9: (158, 62), 10: (60, 70),
            11: (148, 54), 12: (44, 38)}
    for n, (px0, py0) in pins.items():
        circle(x + px0, y + py0, 7, RED)
        ring(x + px0, y + py0, 7, WHITE, 1)
        draw_text(x + px0, y + py0 - 4, 0.9, str(n), WHITE, bold=True, align="c")


PILL_COLORS = {"CONFIRMED": GREEN, "OFFICIAL": BLUE, "REPORTED": ORANGE}


def draw_hero(x, y, w, h, scene, banner, tag, headline, deck, why, source, pil):
    rect(x, y, w, h, PAPER)
    rrect_outline(x, y, w, h, 2, LGREY)
    sh = 122
    scene(x + 1, y + 1, w - 2, sh)
    rect(x + 1, y + 1 + sh - 22, w - 2, 22, RED)
    draw_text(x + w // 2, y + 1 + sh - 18, 1.5, banner, WHITE, bold=True, align="c")
    num_badge(x + 6, y + 6, HERO_NUM[0])
    HERO_NUM[0] += 1
    ty = y + sh + 8
    draw_text(x + 8, ty, 1.0, tag, RED, bold=True)
    ty += 13
    lines = wrap(headline, w - 16, 2.5)
    for ln in lines[:3]:
        draw_text(x + 8, ty, 2.5, ln, INK, bold=True)
        ty += 20
    dlines = wrap(deck, w - 16, 1.0)
    for ln in dlines[:2]:
        draw_text(x + 8, ty, 1.0, ln, INK)
        ty += 10
    wlines = wrap(why, w - 16, 1.0)
    for ln in wlines[:2]:
        draw_text(x + 8, ty, 1.0, ln, GREY)
        ty += 10
    # source + pill pinned to the bottom, never overlapped by the deck
    sy = y + h - 16
    draw_text(x + 8, sy, 1.0, source, GREY)
    pw = pill(x + w - 8 - (int(text_w(pil, 1.0)) + 8), sy - 2, pil, WHITE, PILL_COLORS[pil])


def draw_panel(x, y, w, h, n, scene, banner, tag, headline, deck, source, pil):
    rect(x, y, w, h, PAPER)
    rrect_outline(x, y, w, h, 2, LGREY)
    sh = 55
    scene(x + 1, y + 1, w - 2, sh)
    rect(x + 1, y + 1 + sh - 14, w - 2, 14, RED)
    draw_text(x + w // 2, y + 1 + sh - 12, 1.0, banner, WHITE, bold=True, align="c")
    num_badge(x + 4, y + 4, n, d=18)
    ty = y + sh + 5
    draw_text(x + 6, ty, 1.0, tag, RED, bold=True)
    ty += 11
    lines = wrap(headline, w - 12, 1.5)
    for ln in lines[:2]:
        draw_text(x + 6, ty, 1.5, ln, INK, bold=True)
        ty += 13
    # deck clipped above the source row
    sy = y + h - 13
    dlines = wrap(deck, w - 12, 1.0)
    max_deck = max(0, (sy - ty - 2) // 10)
    for ln in dlines[:max_deck]:
        draw_text(x + 6, ty, 1.0, ln, INK)
        ty += 10
    draw_text(x + 6, sy, 1.0, source, GREY)
    pill(x + w - 6 - (int(text_w(pil, 1.0)) + 8), sy - 2, pil, WHITE, PILL_COLORS[pil])


# ---------------------------------------------------------------------- data
HERO_NUM = [1]

HEROES = [
    (scene_kyiv, "AT LEAST 4 KILLED", "EUROPE · WAR · KYIV",
     "Russian strike hits Kyiv mall",
     "Daytime drone hit the Oasis mall in Obolon: 4 killed, 26 hurt.",
     "WHY IT MATTERS — 3rd day of raids.", "AP · REUTERS", "CONFIRMED"),
    (scene_climate, "FIRST MONTH PAST 2°C", "CLIMATE · GLOBAL",
     "November smashes past 2°C",
     "November ran 2.05°C above pre-industrial — a first.",
     "WHY IT MATTERS — record El Nino.", "COPERNICUS · AP · WMO", "OFFICIAL"),
    (scene_india, "550 → 850 SEATS", "SOUTH ASIA · POLITICS · NEW DELHI",
     "India votes to grow lower house to 850",
     "The upper house passed it 177-65; half the states must ratify.",
     "WHY IT MATTERS — 850 seats by 2029.", "AP · REUTERS · THE HINDU", "CONFIRMED"),
]

PANELS = [
    (4, scene_ethiopia, "NEW SYSTEM", "AFRICA · ADDIS ABABA",
     "Ethiopia goes presidential",
     "Abiy Ahmed is to be sworn in as president in April 2027.", "REUTERS · BBC", "CONFIRMED"),
    (5, scene_nuclear, "NUCLEAR PACT", "EUROPE · PARIS",
     "Denmark in French nuclear pact",
     "Frederiksen, Macron sign in Paris: no warheads on Danish soil.", "REUTERS", "CONFIRMED"),
    (6, scene_nepal, "3,915 DEAD", "SOUTH ASIA · KATHMANDU",
     "Nepal declares 3,915 flood dead",
     "3,292 Nepalis, 623 foreigners; families can now claim aid.", "GOVT OF NEPAL · AFP", "OFFICIAL"),
    (7, scene_seoul, "5 YEARS, FINAL", "EAST ASIA · SEOUL",
     "Kim Keon Hee jailed, final",
     "Bribery verdict final for the wife of ousted president Yoon.", "AP · REUTERS", "CONFIRMED"),
    (8, scene_bitcoin, "-14% AT WORST", "MARKETS · GLOBAL",
     "Bitcoin hits two-year low",
     "Fell 14% to about $50,800 on AI code-breaking fears.", "BLOOMBERG · CNBC", "CONFIRMED"),
    (9, scene_riyadh, "THU DAWN · 4 HURT", "MIDDLE EAST · WAR · RIYADH",
     "Debris hits Riyadh tower",
     "Houthi missile debris downed; tower hit, 4 hurt.", "AFP · AL JAZEERA", "CONFIRMED"),
    (10, scene_plane, "HOME FROM EXILE", "LATIN AMERICA · CARACAS",
     "Gonzalez home to Venezuela",
     "2024 opposition candidate left Madrid; landed 21:15 local.", "AP · EFE", "CONFIRMED"),
    (11, scene_tents, "20,000+ TENTS HIT", "MIDDLE EAST · GAZA",
     "Storm floods Gaza tents",
     "4,902 families hit, 20,000 tents flooded or damaged.", "AL JAZEERA", "CONFIRMED"),
    (12, scene_jobless, "LOWEST SINCE 1969", "N. AMERICA · WASHINGTON",
     "Jobless claims fall to 181k",
     "Down 10,000 on the week; forecasts were 195,000.", "US LABOR DEPT", "OFFICIAL"),
    (13, scene_clipper, "20:14 UTC", "SPACE · OVER EARTH",
     "Clipper swings past Earth",
     "Passed 3,228 km up, bound for Jupiter's moon Europa.", "NASA", "OFFICIAL"),
]

ALSO = [
    (14, "Washington: Senate grills Nvidia's Huang — CNBC"),
    (15, "Washington: Trump signs permitting overhaul — WH"),
    (16, "Washington: Trump grants 63 clemencies — WH"),
    (17, "Berlin: Russian envoy summoned — Reuters"),
    (18, "Brussels: EU, Norway tighten visas — Reuters"),
    (19, "Brussels: EU, Meta failed on scam ads — EU Comm."),
    (20, "Vatican: Many nuns, friars abused — Vatican News"),
    (21, "Paris: 134-0 vote on Haiti 1825 debt — Haiti Times"),
    (22, "Lugano: OSCE ministers split on Ukraine — Reuters"),
    (23, "Moscow: UK, French envoys summoned — Reuters"),
    (24, "Tatarstan: Drones hit Taneco refinery — Kyiv Indep."),
    (25, "Belgrade: Two Russians held in crypto raid — AP"),
    (26, "Plesetsk: Soyuz lofts Resurs satellites — TASS"),
    (27, "Uvira: Rebels advance 6,000 flee to Burundi — AP"),
    (28, "Jerusalem: 6 Bennett MPs split — Al Jazeera"),
    (29, "Tel Aviv: Flydubai flights resume — Al Jazeera"),
    (30, "Yemen: Houthi drone kills 4 children — Al Jazeera"),
    (31, "Khartoum: Sudan hails UAE's Quad exit — al-Africa"),
    (32, "Cape Town: 122 bodies in funeral fraud — AP"),
    (33, "Pretoria: Coalition fate up to DA — News24"),
    (34, "Dhaka: Hasina return may slip to 31 Dec — Al Jazeera"),
    (35, "Sylhet: Mall fire kills 1, injures 15 — Daily Star"),
    (36, "Pyongyang: Kim ends state visit to China — Reuters"),
    (37, "UNESCO: N. Korea taekwondo added to heritage — AFP"),
    (38, "Beijing: Zhang Zhanxue 400m world record — AP"),
    (39, "Papua: Unrest toll in Jayapura, Paniai 38+ — Amnesty"),
    (40, "Kuala Lumpur: Muhyiddin acquitted — Reuters"),
    (41, "Jakarta: Prabowo claims $200bn rare earth — Reuters"),
    (42, "Sydney: Record December heat passes 41C — ABC"),
    (43, "Mackay: M5.3 quake off Queensland coast — Geosci."),
    (44, "Canberra: ASIO warns of copycat threat — ABC"),
    (45, "Mexico: 4 mayors held in extortion sweep — Bloomberg"),
    (46, "Brasilia: Security put into constitution — Senado"),
    (47, "Argentina: BHP, Lundin back $8.7bn Vicuna mine — BHP"),
    (48, "Port-au-Prince: Forces retake Power plant — AP"),
    (49, "Ottawa: Carney: Canada to miss 2030 target — CBC"),
    (50, "Oslo: Brent falls 2.5% to $92.94 — Bloomberg"),
    (51, "IUCN: Sei whale, Arabian oryx recover — IUCN"),
    (52, "Chess: Game 8 drawn, Sindarov leads 5-3 — ChessBase"),
    (53, "Moscow: Kremlin warns Poland on missiles — Interfax"),
    (54, "Kyiv: Patriot interceptors awaited — Kyiv Ind."),
    (55, "Wall St: S P +0.1%, Dow -0.2%, chips +3.9% — AP"),
    (56, "Ohio: Recount after 2,567 ballots missed — AP"),
    (57, "Bahamas: Tiger Woods returns with a 77 — CBS Sports"),
    (58, "Lima: 700-year-old Chancay burials unearthed — AFP"),
]

MAP_LEGEND = ["1 Kyiv", "2 Global", "3 New Delhi", "4 Addis Ababa", "5 Paris",
              "6 Kathmandu", "7 Seoul", "8 Global", "9 Riyadh", "10 Caracas",
              "11 Gaza", "12 Washington", "13 Flyby, not pinned"]

STATS = [("4+", "killed in a Kyiv", "mall strike"),
         ("850", "seats for India's", "lower house"),
         ("3,915", "Nepal flood missing", "dead"),
         ("-14%", "bitcoin at its worst,", "$50,800"),
         ("181k", "US jobless claims,", "a 1969 low"),
         ("3,228", "km: Clipper over", "Earth")]

REGION_STRIP = ("EUROPE 8·UKRAINE/RUSSIA 6·MIDDLE EAST 5·E. AFRICA 3·S. AFRICA 2·"
                "SOUTH ASIA 4·EAST ASIA 4·SE ASIA 3·OCEANIA 3·N. AMERICA 7·"
                "LATIN AMERICA 5·CARIBBEAN 2·GLOBAL 5·SPACE 1")

TIMELINE = ("THURSDAY IN UTC   02:21 Mackay quake · 03:15 Seoul ruling · "
           "06:50 Kyiv hit · 09:16 India vote · 13:30 US jobs · "
           "15:00 Huang grilled · 20:14 Clipper flyby")

DATE_CHECK = ("DATE CHECK · NOT 3 DEC — 29 Nov Spain vote · 30 Nov Duterte trial · "
              "1 Dec Estonia shuts road crossings")
DATE_CHECK2 = ("1 Dec India lower-house vote · 2 Dec MLB lockout · 2 Dec Kyiv blast, "
               "24 killed · 2 Dec NSA crypto warning")


# --------------------------------------------------------------------- layout
def build():
    rect(0, 0, W, H, CREAM)
    # kicker bar
    rect(0, 0, W, 18, NAVY)
    draw_text(10, 4, 1.5, "THE WORLD IN ONE DAY", GOLD, bold=True)
    draw_text(W - 10, 5, 1.0,
              "58 dated stories · 14 regions · 13 drawn scenes · sourced · all times UTC",
              WHITE, align="r")
    # masthead
    draw_text(W // 2, 24, 5.5, "Thursday 3 December 2026", NAVY, bold=True, align="c")
    draw_text(W // 2, 68, 1.5,
              "Russia strikes a Kyiv mall · Houthi debris hits Riyadh · "
              "India votes for an 850-seat house",
              RED, align="c")
    # stat strip
    for i, (num, l1, l2) in enumerate(STATS):
        bx = 8 + i * 170
        rect(bx, 88, 162, 50, PAPER)
        rrect_outline(bx, 88, 162, 50, 2, LGREY)
        draw_text(bx + 81, 90, 3.5, num, RED, bold=True, align="c")
        draw_text(bx + 81, 118, 1.0, l1, INK, align="c")
        draw_text(bx + 81, 128, 1.0, l2, INK, align="c")
    # region strip
    rect(0, 142, W, 15, NAVY)
    draw_text(W // 2, 145, 1.0, REGION_STRIP, WHITE, align="c")
    # timeline strip
    draw_text(10, 161, 1.0, TIMELINE, INK)
    hline(0, 176, W, LGREY)
    # heroes + map
    hx = [8, 260, 512]
    for i, (scene, banner, tag, headline, deck, why, source, pil) in enumerate(HEROES):
        draw_hero(hx[i], 180, 244, 256, scene, banner, tag, headline, deck, why, source, pil)
    mx, my, mw, mh = 764, 180, 252, 256
    rect(mx, my, mw, mh, PAPER)
    rrect_outline(mx, my, mw, mh, 2, LGREY)
    draw_text(mx + 8, my + 6, 1.5, "WHERE IT HAPPENED", INK, bold=True)
    draw_text(mx + mw - 8, my + 7, 1.0, "PIN · STORY", GREY, align="r")
    draw_map(mx + 6, my + 24, mw - 12, 130)
    for r_i in range(7):
        draw_text(mx + 8, my + 162 + r_i * 11, 1.0, MAP_LEGEND[r_i], INK)
        draw_text(mx + 128, my + 162 + r_i * 11, 1.0, MAP_LEGEND[r_i + 7] if r_i + 7 < 13 else "", INK)
    draw_text(mx + 8, my + 240, 1.0, "Pins match stories 1-13.", GREY)
    # small panels
    for row in range(2):
        for col in range(5):
            n, scene, banner, tag, headline, deck, source, pil = PANELS[row * 5 + col]
            draw_panel(8 + col * 203, 444 + row * 130, 195, 122, n, scene, banner,
                       tag, headline, deck, source, pil)
    # also-on list
    draw_text(8, 706, 1.5, "ALSO ON THURSDAY 3 DECEMBER", INK, bold=True)
    draw_text(W - 8, 708, 1.0, "45 MORE STORIES, EACH WITH ITS SOURCE", GREY, align="r")
    hline(0, 722, W, LGREY)
    for col in range(3):
        cx = 8 + col * 336
        for r_i in range(15):
            n, t = ALSO[col * 15 + r_i]
            yy = 730 + r_i * 12
            draw_text(cx, yy, 1.0, str(n), RED, bold=True)
            draw_text(cx + 18, yy, 1.0, t, INK)
    # date check
    rect(0, 908, W, 28, ORANGE)
    draw_text(10, 911, 1.0, DATE_CHECK, WHITE, bold=True)
    draw_text(10, 922, 1.0, DATE_CHECK2, WHITE, bold=True)
    draw_text(10, 940, 1.0,
              "EXCLUDED · NOT 3 DEC — These were filed as Thursday's news elsewhere. "
              "This page counts only what happened, or was first reported, on 3 December 2026.",
              INK)
    # footer legend
    hline(0, 962, W, LGREY)
    draw_text(10, 970, 1.0,
              "OFFICIAL — an authority's own word · CONFIRMED — two or more outlets · "
              "REPORTED — one outlet, or a count still moving · CLAIM — one side's word",
              GREY)
    draw_text(10, 984, 1.0,
              "Scenes are drawings, not photos · All times UTC · 58 dated stories, "
              "each with its source · The World in One Day",
              GREY)


# ------------------------------------------------------------------------ png
def write_png(path):
    raw = bytearray()
    for yy in range(H):
        raw.append(0)
        raw.extend(img[yy * W * 3:(yy + 1) * W * 3])
    comp = zlib.compress(bytes(raw), 6)

    def chunk(typ, data):
        out = struct.pack(">I", len(data)) + typ + data
        return out + struct.pack(">I", zlib.crc32(typ + data) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", comp)
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    build()
    outdir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    os.makedirs(outdir, exist_ok=True)
    n = write_png(os.path.join(outdir, "entry.png"))
    sys.stderr.write("wrote %d bytes\n" % n)


if __name__ == "__main__":
    main()
