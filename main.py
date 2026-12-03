#!/usr/bin/env python3
"""news-image-20261203 entry (Python 3.13, standard library only).

The entry is the picture beside this file, entry.png: a broadsheet that sums up
the world's news of Thursday 3 December 2026 — Kyiv under fire, Kim Jong Un's
state visit to China ending, Trump's $1.5 trillion defence demand, a world map
with the day's stories marked, six region boxes and a sport/culture ticker.

This program copies entry.png to /output/entry.png (or $MAKEFUN_OUTPUT_DIR when
set, for a local run). It draws nothing: the picture was rendered when the
entry was built, so grading needs no network, no fonts and no third-party
packages — only this file and entry.png.

Local run:
    mkdir -p out && MAKEFUN_OUTPUT_DIR=out python3 main.py
"""

import os
import shutil
import struct
import sys

MAX_BYTES = 1_048_576
MAX_WIDTH = 1024
MAX_HEIGHT = 1024


def png_size(path):
    """Width and height from a PNG's IHDR chunk, or None if not a PNG."""
    with open(path, "rb") as fh:
        head = fh.read(33)
    if len(head) < 33 or head[:8] != b"\x89PNG\r\n\x1a\n":
        return None
    if head[12:16] != b"IHDR":
        return None
    width, height = struct.unpack(">II", head[16:24])
    return width, height


def png_complete(path):
    """True when the file ends with a PNG IEND chunk (not truncated)."""
    with open(path, "rb") as fh:
        fh.seek(-12, os.SEEK_END)
        tail = fh.read(12)
    return len(tail) == 12 and tail[4:8] == b"IEND"


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    src = os.path.join(here, "entry.png")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    dst = os.path.join(out_dir, "entry.png")
    os.makedirs(out_dir, exist_ok=True)
    shutil.copyfile(src, dst)

    problems = []
    size = os.path.getsize(dst)
    if size > MAX_BYTES:
        problems.append(
            "picture cap: entry.png is %s bytes (max %s)"
            % (f"{size:,}", f"{MAX_BYTES:,}")
        )
    dims = png_size(dst)
    if dims is None:
        problems.append("picture: entry.png is not a PNG file")
    else:
        width, height = dims
        if width > MAX_WIDTH or height > MAX_HEIGHT:
            problems.append(
                "picture cap: entry.png is %sx%s pixels (max %sx%s)"
                % (width, height, MAX_WIDTH, MAX_HEIGHT)
            )
    if dims is not None and not png_complete(dst):
        problems.append("picture: entry.png is truncated (no IEND chunk)")
    if problems:
        print("main.py: copied entry.png, but the gate refuses it:", file=sys.stderr)
        for line in problems:
            print("  " + line, file=sys.stderr)
    else:
        print(
            "main.py: copied entry.png (%s bytes, %sx%s pixels)"
            % (f"{size:,}", dims[0], dims[1])
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
