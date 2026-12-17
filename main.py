#!/usr/bin/env python3
"""Deny Everything: The Cat on the Keyboard.

Procedurally draws a 1024x1024 PNG using only the Python standard library.
Rendered at 2x supersampling, then box-downscaled for anti-aliasing.
"""
import math
import os
import struct
import zlib

SS = 2
W = H = 1024
CW = CH = W * SS
buf = bytearray(CW * CH * 3)


def _blend_row(y, x0, x1, color, alpha=255):
    if y < 0 or y >= CH:
        return
    x0 = max(0, x0)
    x1 = min(CW - 1, x1)
    if x1 < x0:
        return
    r, g, b = color
    base = (y * CW + x0) * 3
    n = x1 - x0 + 1
    if alpha >= 255:
        buf[base:base + n * 3] = bytes((r, g, b)) * n
    else:
        a = alpha / 255.0
        ia = 1.0 - a
        for i in range(base, base + n * 3, 3):
            buf[i] = int(buf[i] * ia + r * a)
            buf[i + 1] = int(buf[i + 1] * ia + g * a)
            buf[i + 2] = int(buf[i + 2] * ia + b * a)


def S(v):
    return int(round(v * SS))


def fill_rect(x, y, w, h, color, alpha=255):
    for yy in range(S(y), S(y + h)):
        _blend_row(yy, S(x), S(x + w) - 1, color, alpha)


def fill_ellipse(cx, cy, rx, ry, color, alpha=255):
    cx, cy, rx, ry = S(cx), S(cy), S(rx), S(ry)
    if rx <= 0 or ry <= 0:
        return
    for yy in range(cy - ry, cy + ry + 1):
        t = (yy - cy) / ry
        if abs(t) > 1:
            continue
        dx = int(rx * math.sqrt(max(0.0, 1 - t * t)))
        _blend_row(yy, cx - dx, cx + dx, color, alpha)


def fill_circle(cx, cy, r, color, alpha=255):
    fill_ellipse(cx, cy, r, r, color, alpha)


def fill_rot_ellipse(cx, cy, rx, ry, deg, color, alpha=255):
    rad = math.radians(deg)
    ca, sa = math.cos(rad), math.sin(rad)
    ext = math.sqrt(rx * rx + ry * ry)
    x0, x1 = S(cx - ext), S(cx + ext)
    y0, y1 = S(cy - ext), S(cy + ext)
    for yy in range(y0, y1 + 1):
        py = yy / SS - cy
        # find span by scanning (small shapes only)
        run_start = None
        for xx in range(x0, x1 + 2):
            inside = False
            if xx <= x1:
                px = xx / SS - cx
                u = px * ca + py * sa
                v = -px * sa + py * ca
                inside = (u / rx) ** 2 + (v / ry) ** 2 <= 1.0
            if inside and run_start is None:
                run_start = xx
            elif not inside and run_start is not None:
                _blend_row(yy, run_start, xx - 1, color, alpha)
                run_start = None


def fill_polygon(points, color, alpha=255):
    pts = [(S(x), S(y)) for x, y in points]
    ys = [p[1] for p in pts]
    for yy in range(min(ys), max(ys) + 1):
        nodes = []
        n = len(pts)
        for i in range(n):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % n]
            if y1 == y2:
                continue
            if min(y1, y2) <= yy < max(y1, y2):
                nodes.append(x1 + (yy - y1) * (x2 - x1) / (y2 - y1))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            _blend_row(yy, int(math.ceil(nodes[i])), int(math.floor(nodes[i + 1])), color, alpha)


def rounded_rect(x, y, w, h, r, color, alpha=255):
    r = min(r, w / 2, h / 2)
    fill_rect(x + r, y, w - 2 * r, h, color, alpha)
    fill_rect(x, y + r, w, h - 2 * r, color, alpha)
    for cx, cy in ((x + r, y + r), (x + w - r, y + r), (x + r, y + h - r), (x + w - r, y + h - r)):
        fill_circle(cx, cy, r, color, alpha)


def thick_line(x1, y1, x2, y2, width, color, alpha=255):
    dx, dy = x2 - x1, y2 - y1
    length = math.hypot(dx, dy) or 1
    nx, ny = -dy / length * width / 2, dx / length * width / 2
    fill_polygon([(x1 + nx, y1 + ny), (x2 + nx, y2 + ny),
                  (x2 - nx, y2 - ny), (x1 - nx, y1 - ny)], color, alpha)
    fill_circle(x1, y1, width / 2, color, alpha)
    fill_circle(x2, y2, width / 2, color, alpha)


def arc(cx, cy, rx, ry, a0, a1, width, color, alpha=255):
    steps = max(12, int(abs(a1 - a0) / 4))
    prev = None
    for i in range(steps + 1):
        a = math.radians(a0 + (a1 - a0) * i / steps)
        p = (cx + rx * math.cos(a), cy + ry * math.sin(a))
        if prev:
            thick_line(prev[0], prev[1], p[0], p[1], width, color, alpha)
        prev = p


# --- tiny 5x7 bitmap font -------------------------------------------------
FONT = {
    'A': ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    'B': ["11110", "10001", "10001", "11110", "10001", "10001", "11110"],
    'C': ["01110", "10001", "10000", "10000", "10000", "10001", "01110"],
    'D': ["11100", "10010", "10001", "10001", "10001", "10010", "11100"],
    'E': ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    'F': ["11111", "10000", "10000", "11110", "10000", "10000", "10000"],
    'G': ["01110", "10001", "10000", "10111", "10001", "10001", "01111"],
    'H': ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    'I': ["01110", "00100", "00100", "00100", "00100", "00100", "01110"],
    'J': ["00111", "00010", "00010", "00010", "00010", "10010", "01100"],
    'K': ["10001", "10010", "10100", "11000", "10100", "10010", "10001"],
    'L': ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
    'M': ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    'N': ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    'O': ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    'P': ["11110", "10001", "10001", "11110", "10000", "10000", "10000"],
    'Q': ["01110", "10001", "10001", "10001", "10101", "10010", "01101"],
    'R': ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    'S': ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    'T': ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    'U': ["10001", "10001", "10001", "10001", "10001", "10001", "01110"],
    'V': ["10001", "10001", "10001", "10001", "10001", "01010", "00100"],
    'W': ["10001", "10001", "10001", "10101", "10101", "10101", "01010"],
    'X': ["10001", "01010", "00100", "00100", "00100", "01010", "10001"],
    'Y': ["10001", "01010", "00100", "00100", "00100", "00100", "00100"],
    'Z': ["11111", "00001", "00010", "00100", "01000", "10000", "11111"],
    "'": ["00100", "00100", "01000", "00000", "00000", "00000", "00000"],
    '!': ["00100", "00100", "00100", "00100", "00100", "00000", "00100"],
    ';': ["00000", "00100", "00100", "00000", "00100", "00100", "01000"],
    ',': ["00000", "00000", "00000", "00000", "00100", "00100", "01000"],
    '.': ["00000", "00000", "00000", "00000", "00000", "00000", "00100"],
    '[': ["01110", "01000", "01000", "01000", "01000", "01000", "01110"],
    ']': ["01110", "00010", "00010", "00010", "00010", "00010", "01110"],
    ' ': ["00000"] * 7,
}


def draw_text(text, x, y, scale, color, alpha=255, tracking=1):
    cx = x
    for ch in text.upper():
        glyph = FONT.get(ch, FONT[' '])
        for row_i, row in enumerate(glyph):
            for col_i, bit in enumerate(row):
                if bit == '1':
                    fill_rect(cx + col_i * scale, y + row_i * scale, scale, scale, color, alpha)
        cx += (5 + tracking) * scale
    return cx - x


def text_width(text, scale, tracking=1):
    return len(text) * (5 + tracking) * scale - tracking * scale


# --- palette ---------------------------------------------------------------
INK = (43, 32, 48)
ORANGE = (245, 154, 62)
ORANGE_D = (214, 110, 38)
ORANGE_L = (255, 190, 105)
CREAM = (255, 236, 205)
PINK = (244, 120, 140)
PINK_D = (214, 82, 108)


def draw():
    # background: vertical gradient, deep indigo -> plum
    top, bot = (38, 42, 92), (88, 44, 96)
    for yy in range(CH):
        t = yy / CH
        c = tuple(int(top[i] + (bot[i] - top[i]) * t) for i in range(3))
        _blend_row(yy, 0, CW - 1, c)
    # soft glow behind monitor / cat
    for r, a in ((560, 26), (470, 30), (390, 34)):
        fill_circle(500, 430, r, (120, 190, 255), a)
    # tiny stars / dust
    for x, y, r in [(60, 90, 5), (950, 300, 6), (80, 620, 5), (960, 620, 5),
                    (150, 40, 4), (880, 40, 4), (40, 380, 4), (985, 450, 4)]:
        fill_circle(x, y, r, (255, 240, 190), 200)

    # ---- monitor (behind, left) ----
    rounded_rect(58, 66, 700, 478, 34, INK)
    rounded_rect(58, 66, 700, 478, 34, (24, 26, 44))
    # screen gradient
    for i in range(430):
        t = i / 430
        c = (int(168 + 60 * t), int(232 - 20 * t), int(248 - 30 * t))
        fill_rect(86, 94 + i, 644, 1, c)
    # screen header bar + dots
    fill_rect(86, 94, 644, 44, (70, 90, 160))
    for i, c in enumerate([(255, 105, 105), (255, 205, 80), (110, 230, 150)]):
        fill_circle(118 + i * 40, 116, 13, c)
    draw_text("IMPORTANT FILE", 242, 102, 4, (235, 245, 255))
    # gibberish the cat typed (visible left of cat head)
    gib = [("ASDFGHJKL;", (40, 60, 120)),
           ("QWERTYUIOP", (40, 60, 120)),
           ("ZXCVBNM,,,", (40, 60, 120)),
           ("ASDFASDF!!", (200, 50, 80))]
    for i, (line, c) in enumerate(gib):
        draw_text(line, 112, 168 + i * 74, 7, c)
    # blinking cursor block
    fill_rect(112, 466, 34, 46, (200, 50, 80))
    # monitor stand
    fill_polygon([(360, 544), (470, 544), (500, 610), (330, 610)], (24, 26, 44))

    # ---- tail (curled, right side) ----
    arc(800, 760, 150, 110, -60, 150, 54, INK)
    arc(800, 760, 150, 110, -60, 150, 42, ORANGE)
    arc(800, 760, 150, 110, 95, 150, 42, ORANGE_D)

    # ---- body ----
    fill_ellipse(500, 745, 305, 265, INK)
    fill_ellipse(500, 738, 292, 254, ORANGE)
    fill_ellipse(500, 790, 185, 190, CREAM)          # belly
    fill_ellipse(405, 620, 120, 90, ORANGE_L, 120)   # soft highlight

    # ---- ears ----
    for sx in (-1, 1):
        base_x = 500 + sx * 215
        tip_x = 500 + sx * 300
        fill_polygon([(base_x - sx * 95, 330), (tip_x, 118), (base_x + sx * 105, 300)], INK)
        fill_polygon([(base_x - sx * 80, 322), (tip_x - sx * 6, 140), (base_x + sx * 88, 296)], ORANGE)
        fill_polygon([(base_x - sx * 38, 306), (tip_x - sx * 22, 190), (base_x + sx * 52, 292)], PINK)

    # ---- head ----
    fill_ellipse(500, 460, 292, 252, INK)
    fill_ellipse(500, 452, 280, 242, ORANGE)
    # cheek fluff
    for sx in (-1, 1):
        fill_polygon([(500 + sx * 262, 500), (500 + sx * 330, 560), (500 + sx * 250, 585)], ORANGE)
        fill_polygon([(500 + sx * 255, 575), (500 + sx * 315, 640), (500 + sx * 228, 650)], ORANGE)
    # forehead stripes
    for dx, ang in ((-95, -18), (-34, -6), (34, 6), (95, 18)):
        fill_rot_ellipse(500 + dx, 268, 17, 52, ang, ORANGE_D)
    # muzzle / chin cream
    fill_ellipse(500, 588, 165, 105, CREAM)
    fill_ellipse(500, 640, 95, 55, CREAM)
    # cheek stripes
    for sx in (-1, 1):
        for i, dy in enumerate((0, 42)):
            fill_rot_ellipse(500 + sx * 228, 520 + dy, 46, 13, sx * (14 + i * 8), ORANGE_D, 220)
    # blush
    fill_ellipse(310, 565, 52, 30, PINK, 130)
    fill_ellipse(690, 565, 52, 30, PINK, 130)

    # ---- huge innocent eyes, looking straight at viewer ----
    for sx in (-1, 1):
        ex = 500 + sx * 118
        fill_ellipse(ex, 448, 76, 92, INK)
        fill_ellipse(ex, 448, 68, 85, (255, 255, 255))
        fill_ellipse(ex, 456, 46, 62, (58, 140, 90))      # iris
        fill_ellipse(ex, 456, 46, 62, (40, 110, 70), 0)
        fill_ellipse(ex, 458, 27, 44, (22, 24, 34))       # pupil
        fill_circle(ex - 16, 424, 15, (255, 255, 255))    # big highlight
        fill_circle(ex + 18, 486, 8, (255, 255, 255), 230)
        # raised innocent brow
        arc(ex, 372, 62, 30, 200, 340, 13, ORANGE_D)
    # nose + tiny denying mouth
    fill_polygon([(472, 548), (528, 548), (500, 580)], PINK_D)
    fill_ellipse(500, 552, 29, 15, PINK)
    arc(472, 578, 30, 22, 15, 150, 9, INK)
    arc(528, 578, 30, 22, 30, 165, 9, INK)
    # whiskers
    for sx in (-1, 1):
        for dy, tilt in ((-26, -14), (2, 0), (30, 14)):
            thick_line(500 + sx * 120, 568 + dy, 500 + sx * 330, 568 + dy + tilt, 7, (255, 250, 240), 235)

    # ---- nervous sweat drops flying off the head (guilty denial) ----
    for cx, cy, s in ((178, 356, 1.0), (128, 438, 0.62)):
        # ink outline teardrop, then blue fill, then white shine
        fill_polygon([(cx, cy - 74 * s), (cx - 40 * s, cy + 18 * s),
                      (cx + 40 * s, cy + 18 * s)], INK)
        fill_ellipse(cx, cy + 22 * s, 42 * s, 40 * s, INK)
        fill_polygon([(cx, cy - 60 * s), (cx - 30 * s, cy + 16 * s),
                      (cx + 30 * s, cy + 16 * s)], (110, 205, 255))
        fill_ellipse(cx, cy + 22 * s, 32 * s, 31 * s, (110, 205, 255))
        fill_ellipse(cx - 12 * s, cy + 10 * s, 9 * s, 16 * s, (235, 250, 255))

    # ---- speech bubble (the denial), drawn over the ear ----
    fill_polygon([(712, 190), (648, 296), (796, 202)], INK)
    rounded_rect(584, 24, 414, 182, 46, INK)
    rounded_rect(592, 32, 398, 166, 40, (255, 255, 255))
    fill_polygon([(712, 192), (660, 284), (788, 198)], (255, 255, 255))
    line1, line2 = "I DIDN'T", "DO IT!"
    draw_text(line1, 791 - text_width(line1, 7) // 2, 58, 7, INK)
    draw_text(line2, 791 - text_width(line2, 10) // 2, 122, 10, (214, 50, 80))

    # ---- keyboard (foreground) ----
    fill_polygon([(28, 1024), (70, 792), (954, 792), (996, 1024)], INK)
    fill_polygon([(44, 1024), (84, 806), (940, 806), (980, 1024)], (52, 56, 92))
    rows = [(824, 46, 12), (884, 50, 12), (946, 54, 11)]
    key_letters = ["QWERTYUIOP[]", "ASDFGHJKL;'", "ZXCVBNM,."]
    for ri, (ky, kh, count) in enumerate(rows):
        margin = 108 - ri * 6
        kw = (1024 - 2 * margin) / count
        for ki in range(count):
            kx = margin + ki * kw
            pressed = (ri == 1 and ki in (7, 8, 9)) or (ri == 0 and ki == 8)
            glow = (255, 205, 70) if pressed else (232, 236, 248)
            rounded_rect(kx + 4, ky + (7 if pressed else 0), kw - 8, kh - 8, 9, (30, 32, 58))
            rounded_rect(kx + 4, ky + (7 if pressed else 0), kw - 8, kh - 14, 9, glow)
            if ki < len(key_letters[ri]):
                draw_text(key_letters[ri][ki], kx + kw / 2 - 10, ky + 8 + (7 if pressed else 0), 4, (70, 76, 110))
    # spacebar
    rounded_rect(330, 1000, 364, 20, 9, (30, 32, 58))
    rounded_rect(330, 998, 364, 18, 9, (232, 236, 248))

    # ---- glow bursting from under the planted paw (caught in the act) ----
    # layered halo so the pressed keys read even at thumbnail size
    for rx, ry, a in ((158, 80, 52), (130, 66, 72)):
        fill_ellipse(748, 868, rx, ry, (255, 222, 120), a)
    # short radiating burst ticks fanning up/out from the paw
    for ang in (-168, -138, -108, -78, -46, -14):
        rad = math.radians(ang)
        x1 = 748 + 126 * math.cos(rad)
        y1 = 862 + 76 * math.sin(rad)
        x2 = 748 + 172 * math.cos(rad)
        y2 = 862 + 108 * math.sin(rad)
        thick_line(x1, y1, x2, y2, 13, (255, 214, 64))
        thick_line(x1, y1, x2, y2, 7, (255, 244, 185))

    # ---- arms + paws ON the keys (caught in the act) ----
    # left arm/paw
    thick_line(330, 700, 268, 856, 96, INK)
    thick_line(330, 700, 268, 856, 82, ORANGE)
    fill_ellipse(262, 872, 84, 58, INK)
    fill_ellipse(262, 866, 76, 52, ORANGE_L)
    for dx in (-42, 0, 42):
        arc(262 + dx, 884, 20, 26, 200, 340, 8, ORANGE_D)
    # right arm reaching to glowing keys
    thick_line(668, 700, 742, 842, 104, INK)
    thick_line(668, 700, 742, 842, 90, ORANGE)
    # paw shadow + planted paw
    fill_ellipse(752, 902, 108, 40, (10, 10, 26), 110)
    fill_ellipse(748, 868, 104, 72, INK)
    fill_ellipse(748, 860, 96, 65, ORANGE_L)
    for dx in (-56, -19, 19, 56):
        arc(748 + dx, 884, 21, 30, 195, 345, 9, ORANGE_D)
    fill_ellipse(748, 838, 34, 20, PINK, 160)  # hint of toe bean pad
    # exclamation marks bursting from pressed keys
    for x, y, s, ang in [(872, 796, 1.0, 12), (928, 846, 0.8, 24), (640, 782, 0.75, -14)]:
        fill_rot_ellipse(x, y, 11 * s, 34 * s, ang, (255, 214, 64))
        fill_circle(x + math.sin(math.radians(ang)) * 52 * s,
                    y + math.cos(math.radians(ang)) * 52 * s, 12 * s, (255, 214, 64))
    # paw prints on screen corner
    for x, y in [(196, 478)]:
        fill_ellipse(x, y, 17, 14, (200, 50, 80), 170)
        for dx, dy in ((-20, -16), (-7, -22), (7, -22), (20, -16)):
            fill_circle(x + dx, y + dy, 7, (200, 50, 80), 170)


def downscale():
    out = bytearray(W * H * 3)
    for y in range(H):
        row0 = (2 * y) * CW * 3
        row1 = (2 * y + 1) * CW * 3
        orow = y * W * 3
        for x in range(W):
            i0 = row0 + 6 * x
            i1 = row1 + 6 * x
            o = orow + 3 * x
            out[o] = (buf[i0] + buf[i0 + 3] + buf[i1] + buf[i1 + 3]) >> 2
            out[o + 1] = (buf[i0 + 1] + buf[i0 + 4] + buf[i1 + 1] + buf[i1 + 4]) >> 2
            out[o + 2] = (buf[i0 + 2] + buf[i0 + 5] + buf[i1 + 2] + buf[i1 + 5]) >> 2
    return bytes(out)


def write_png(path, rgb):
    raw = b"".join(b"\x00" + rgb[y * W * 3:(y + 1) * W * 3] for y in range(H))

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    draw()
    rgb = downscale()
    out_path = "/output/entry.png"
    try:
        os.makedirs("/output", exist_ok=True)
        size = write_png(out_path, rgb)
    except OSError:
        out_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "entry.png")
        size = write_png(out_path, rgb)
    print(f"wrote {out_path} ({W}x{H}, {size} bytes)")


if __name__ == "__main__":
    main()
