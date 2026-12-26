#!/usr/bin/env python3
"""Rebuild Evolution X's boot animation at Galaxy Tab S7 FE size.

Upstream (vendor_evolution/bootanimation/prebuilts/bootanimation.zip on the
cnb branch) is 1080x360 @ 60 fps: the Evolution X outline logo drawn small in
the middle of a white frame. On this tablet's 2560x1600 panel that is shown
centred at its own size (AOSP bootanimation draws a smaller animation
centred, it does not scale it up), so it would look lost.

This script takes that zip, finds the logo's bounding box across every
frame, and re-renders each frame on a full-panel 2560x1600 white canvas
(bootanimation draws a smaller animation centred at its own size
with black around it, so the canvas must be the panel size) with the logo scaled up to fill it. Parts, order,
frame count and fps are taken from the source desc.txt, so the motion is
upstream's; only the framing changes. The result is stored with STORE
compression (no compression) and desc.txt first, as bootanimation requires.

Pure stdlib (no Pillow): PNG decode/encode and bilinear scaling by hand.
The source frames are 8-bit grayscale+alpha; RGB/RGBA/gray are handled too.

Usage:
    make-bootanimation.py <upstream-bootanimation.zip> <out.zip>

In a synced Evolution X tree the input is
vendor/lineage/bootanimation/prebuilts/bootanimation.zip.
The committed bootanimation/bootanimation.zip in this repo was produced
from that file on the cnb branch by exactly this script.
"""

import struct
import sys
import zipfile
import zlib

CANVAS_W = 2560
CANVAS_H = 1600
LOGO_H = 1000  # px tall on the canvas
PAD = 12      # px of source padding kept around the logo bbox


def decode_png(data):
    """Decode a non-interlaced 8-bit PNG -> (w, h, [(r,g,b), ...] row bytes)."""
    assert data[:8] == b"\x89PNG\r\n\x1a\n", "not a PNG"
    pos = 8
    idat = b""
    w = h = bit_depth = color_type = None
    while pos < len(data):
        length, ctype = struct.unpack(">I4s", data[pos:pos + 8])
        chunk = data[pos + 8:pos + 8 + length]
        pos += 12 + length
        if ctype == b"IHDR":
            w, h, bit_depth, color_type, _comp, _filt, interlace = struct.unpack(
                ">IIBBBBB", chunk)
            assert bit_depth == 8 and interlace == 0, "need 8-bit non-interlaced PNG"
        elif ctype == b"IDAT":
            idat += chunk
        elif ctype == b"IEND":
            break
    channels = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}[color_type]
    raw = zlib.decompress(idat)
    stride = w * channels
    rows = []
    prev = bytearray(stride)
    p = 0
    for _y in range(h):
        ftype = raw[p]
        p += 1
        line = bytearray(raw[p:p + stride])
        p += stride
        if ftype == 0:
            pass
        elif ftype == 1:  # Sub
            for i in range(channels, stride):
                line[i] = (line[i] + line[i - channels]) & 0xFF
        elif ftype == 2:  # Up
            for i in range(stride):
                line[i] = (line[i] + prev[i]) & 0xFF
        elif ftype == 3:  # Average
            for i in range(stride):
                a = line[i - channels] if i >= channels else 0
                line[i] = (line[i] + ((a + prev[i]) >> 1)) & 0xFF
        elif ftype == 4:  # Paeth
            for i in range(stride):
                a = line[i - channels] if i >= channels else 0
                b = prev[i]
                c = prev[i - channels] if i >= channels else 0
                pa = abs(b - c)
                pb = abs(a - c)
                pc = abs(a + b - 2 * c)
                pred = a if (pa <= pb and pa <= pc) else (b if pb <= pc else c)
                line[i] = (line[i] + pred) & 0xFF
        else:
            raise ValueError(f"bad PNG filter {ftype}")
        prev = line
        # normalise every pixel to RGB triples
        if channels == 1:
            rgb = bytearray(w * 3)
            rgb[0::3] = line
            rgb[1::3] = line
            rgb[2::3] = line
        elif channels == 2:  # gray+alpha: composite over white
            rgb = bytearray(w * 3)
            gray, alpha = line[0::2], line[1::2]
            for i in range(w):
                a = alpha[i]
                v = (gray[i] * a + 255 * (255 - a)) // 255
                rgb[i * 3] = v
                rgb[i * 3 + 1] = v
                rgb[i * 3 + 2] = v
        elif channels == 3:
            rgb = line
        else:  # RGBA: composite over white
            rgb = bytearray(w * 3)
            for i in range(w):
                a = line[i * 4 + 3]
                for ch in range(3):
                    rgb[i * 3 + ch] = (line[i * 4 + ch] * a + 255 * (255 - a)) // 255
        rows.append(bytes(rgb))
    return w, h, rows


def encode_png(w, h, rows):
    """rows: list of RGB row bytes -> PNG bytes (filter 0)."""
    raw = b"".join(b"\x00" + row for row in rows)

    def chunk(ctype, payload):
        c = struct.pack(">I", len(payload)) + ctype + payload
        return c + struct.pack(">I", zlib.crc32(ctype + payload) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def logo_bbox(frames):
    """Union bbox of the logo across all frames.

    Per frame, then unioned - except frames that are (almost) entirely
    non-white: part0's second frame is a full-frame colour flash for the
    dynamic_colors effect, and including it would make the bbox the whole
    frame. Cropping that frame to the logo bbox still renders it as the
    same solid colour, so nothing is lost. A byte is "logo" if it is not
    pure white; anti-aliased edge pixels are covered by PAD.
    """
    x0 = y0 = 10 ** 9
    x1 = y1 = -1
    for w, h, rows in frames:
        fx0, fy0, fx1, fy1 = w, h, -1, -1
        for y, row in enumerate(rows):
            if row.count(255) == len(row):
                continue
            first = len(row) - len(row.lstrip(b"\xff"))
            last = len(row.rstrip(b"\xff")) - 1
            fx0 = min(fx0, first // 3)
            fx1 = max(fx1, last // 3)
            fy0 = min(fy0, y)
            fy1 = max(fy1, y)
        if fx1 < 0:
            continue  # blank frame
        if fx1 - fx0 > 0.8 * w and fy1 - fy0 > 0.8 * h:
            continue  # full-frame colour flash, not the logo
        x0, y0 = min(x0, fx0), min(y0, fy0)
        x1, y1 = max(x1, fx1), max(y1, fy1)
    return x0, y0, x1, y1


def scale_crop(rows, sw, x0, y0, x1, y1, out_w, out_h):
    """Bilinear-scale the (x0..x1, y0..y1) crop to out_w x out_h RGB rows."""
    cw = x1 - x0 + 1
    ch = y1 - y0 + 1
    out = []
    for oy in range(out_h):
        sy = y0 + (oy + 0.5) * ch / out_h - 0.5
        sy = max(0.0, min(ch - 1.0, sy))
        ty0 = int(sy)
        ty1 = min(ty0 + 1, ch - 1)
        fy = sy - ty0
        row = bytearray(out_w * 3)
        src0 = rows[y0 + ty0]
        src1 = rows[y0 + ty1]
        for ox in range(out_w):
            sx = (ox + 0.5) * cw / out_w - 0.5
            sx = max(0.0, min(cw - 1.0, sx))
            tx0 = int(sx)
            tx1 = min(tx0 + 1, cw - 1)
            fx = sx - tx0
            i00 = (x0 + tx0) * 3
            i10 = (x0 + tx1) * 3
            for chn in range(3):
                top = src0[i00 + chn] * (1 - fx) + src0[i10 + chn] * fx
                bot = src1[i00 + chn] * (1 - fx) + src1[i10 + chn] * fx
                row[ox * 3 + chn] = int(top * (1 - fy) + bot * fy + 0.5)
        out.append(bytes(row))
    return out


def main(argv):
    if len(argv) != 3:
        print(__doc__.splitlines()[0])
        print("usage: make-bootanimation.py <upstream-bootanimation.zip> <out.zip>")
        return 2
    src_path, out_path = argv[1], argv[2]

    with zipfile.ZipFile(src_path) as zin:
        desc = zin.read("desc.txt").decode().replace("\r\n", "\n")
        lines = [ln for ln in desc.splitlines() if ln.strip()]
        _w, _h, fps = lines[0].split()[:3]
        parts = []  # (part line, [frame names])
        for ln in lines[1:]:
            fields = ln.split()
            if len(fields) >= 4 and fields[0] in ("p", "c", "f"):
                part = fields[3]
                names = sorted(n for n in zin.namelist()
                               if n.startswith(part + "/") and n.endswith(".png"))
                parts.append((ln.strip(), names))
            else:
                parts.append((ln.strip(), []))  # e.g. dynamic_colors: keep verbatim

    decoded = {}
    all_frames = []
    for _ln, names in parts:
        for name in names:
            with zipfile.ZipFile(src_path) as zin:
                frame = decode_png(zin.read(name))
            decoded[name] = frame
            all_frames.append(frame)
    if not all_frames:
        print("error: no frames in source zip", file=sys.stderr)
        return 1

    x0, y0, x1, y1 = logo_bbox(all_frames)
    x0 = max(0, x0 - PAD)
    y0 = max(0, y0 - PAD)
    x1 = min(all_frames[0][0] - 1, x1 + PAD)
    y1 = min(all_frames[0][1] - 1, y1 + PAD)
    cw, ch = x1 - x0 + 1, y1 - y0 + 1
    out_h = LOGO_H
    out_w = min(CANVAS_W - 80, round(out_h * cw / ch))
    out_h = round(out_w * ch / cw)
    off_x, off_y = (CANVAS_W - out_w) // 2, (CANVAS_H - out_h) // 2
    print(f"logo bbox {cw}x{ch} -> {out_w}x{out_h} at ({off_x},{off_y}) "
          f"on {CANVAS_W}x{CANVAS_H}, fps {fps}")

    white = bytes([255]) * CANVAS_W * 3
    with zipfile.ZipFile(out_path, "w", compression=zipfile.ZIP_STORED) as zout:
        new_desc = "\n".join(
            [f"{CANVAS_W} {CANVAS_H} {fps}"] + [ln for ln, _ in parts]) + "\n"
        zout.writestr("desc.txt", new_desc)
        for _ln, names in parts:
            for name in names:
                _w, _h, rows = decoded[name]
                scaled = scale_crop(rows, _w, x0, y0, x1, y1, out_w, out_h)
                canvas = [white] * off_y
                for row in scaled:
                    canvas.append(white[:off_x * 3] + row
                                  + white[(off_x + out_w) * 3:])
                canvas += [white] * (CANVAS_H - off_y - out_h)
                zout.writestr(name, encode_png(CANVAS_W, CANVAS_H, canvas))
    print(f"wrote {out_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
