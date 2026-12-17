#!/usr/bin/env python3
"""Deliver the robot-baker picture to the grading output folder.

The artwork ships beside this file as entry.jpg (a 1024x1024 JPEG).
Grading expects the picture at $MAKEFUN_OUTPUT_DIR/entry.png and the
gate accepts a whole PNG or JPEG there, so this program validates the
shipped bytes and copies them across unchanged. Standard library only,
no network, same bytes out on every run.
"""

import os
import struct
import sys

BYTE_CAP = 1048576  # the gate's 1 MiB ceiling
SIDE_CAP = 1024     # the gate's per-side pixel ceiling
SOI = b"\xff\xd8"   # JPEG start-of-image marker
EOI = b"\xff\xd9"   # JPEG end-of-image marker
# Start-of-frame markers that carry the picture dimensions. The list
# skips DHT (c4), JPG (c8) and DAC (cc), which share the range but
# hold tables, not frame headers.
FRAME_MARKERS = {0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7,
                 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF}


def frame_size(data):
    """Walk the JPEG marker segments and return (width, height).

    Refuses anything that is not a complete JPEG: wrong opening or
    closing markers, a segment running past the end of the file, or
    no frame header at all. A truncated picture must fail here, in
    the open, instead of reaching the judge half-drawn.
    """
    if not data.startswith(SOI) or not data.endswith(EOI):
        sys.exit("entry.jpg is not a complete JPEG")
    pos = 2
    while pos + 4 <= len(data):
        if data[pos] != 0xFF:
            sys.exit("entry.jpg has a broken marker at byte %d" % pos)
        marker = data[pos + 1]
        if marker in (0xD8, 0x01) or 0xD0 <= marker <= 0xD7:
            pos += 2  # standalone markers carry no segment
            continue
        (seg_len,) = struct.unpack(">H", data[pos + 2:pos + 4])
        if seg_len < 2 or pos + 2 + seg_len > len(data):
            sys.exit("entry.jpg segment overruns the file")
        if marker in FRAME_MARKERS:
            height, width = struct.unpack(
                ">HH", data[pos + 5:pos + 9])
            return width, height
        if marker == 0xDA:  # start of scan: entropy data follows
            break
        pos += 2 + seg_len
    sys.exit("entry.jpg has no frame header")


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(here, "entry.jpg"), "rb") as fh:
        picture = fh.read()
    if len(picture) > BYTE_CAP:
        sys.exit("entry.jpg is over the 1 MiB cap")
    width, height = frame_size(picture)
    if width > SIDE_CAP or height > SIDE_CAP:
        sys.exit("entry.jpg is over 1024x1024")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "out")
    os.makedirs(out_dir, exist_ok=True)
    target = os.path.join(out_dir, "entry.png")
    with open(target, "wb") as fh:
        fh.write(picture)
    # Read the output back: a short write on a full disk would
    # otherwise ship a broken picture that still exits cleanly.
    with open(target, "rb") as fh:
        if fh.read() != picture:
            sys.exit("entry.png on disk differs from entry.jpg")
    print("entry.png written: %dx%d, %d bytes" % (width, height,
                                                  len(picture)))


if __name__ == "__main__":
    main()
