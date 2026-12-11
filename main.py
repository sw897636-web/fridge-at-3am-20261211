import binascii
import math
import os
import struct
import zlib

W = 1024
H = 1024
IMG = bytearray(W * H * 3)


def clamp(v):
    if v < 0:
        return 0
    if v > 255:
        return 255
    return int(v)


def blend(x, y, color, alpha):
    if x < 0 or x >= W or y < 0 or y >= H or alpha <= 0:
        return
    if alpha > 1:
        alpha = 1
    i = (y * W + x) * 3
    inv = 1.0 - alpha
    IMG[i] = clamp(IMG[i] * inv + color[0] * alpha)
    IMG[i + 1] = clamp(IMG[i + 1] * inv + color[1] * alpha)
    IMG[i + 2] = clamp(IMG[i + 2] * inv + color[2] * alpha)


def fill_background():
    top = (24, 42, 58)
    mid = (13, 27, 40)
    bot = (4, 9, 16)
    for y in range(H):
        t = y / (H - 1)
        if t < 0.55:
            s = t / 0.55
            c = tuple(top[k] + (mid[k] - top[k]) * s for k in range(3))
        else:
            s = (t - 0.55) / 0.45
            c = tuple(mid[k] + (bot[k] - mid[k]) * s for k in range(3))
        row = bytes((clamp(c[0]), clamp(c[1]), clamp(c[2]))) * W
        IMG[y * W * 3:(y + 1) * W * 3] = row


def fill_poly(points, color, alpha=1.0):
    ys = [p[1] for p in points]
    y0 = max(0, int(math.floor(min(ys))))
    y1 = min(H - 1, int(math.ceil(max(ys))))
    n = len(points)
    for y in range(y0, y1 + 1):
        nodes = []
        yy = y + 0.5
        for i in range(n):
            x1, y1p = points[i]
            x2, y2p = points[(i + 1) % n]
            if (y1p <= yy < y2p) or (y2p <= yy < y1p):
                nodes.append(x1 + (yy - y1p) * (x2 - x1) / (y2p - y1p))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            xa = max(0, int(math.ceil(nodes[i])))
            xb = min(W - 1, int(math.floor(nodes[i + 1])))
            for x in range(xa, xb + 1):
                blend(x, y, color, alpha)


def fill_ellipse(cx, cy, rx, ry, color, alpha=1.0):
    x0 = max(0, int(cx - rx - 1))
    x1 = min(W - 1, int(cx + rx + 1))
    y0 = max(0, int(cy - ry - 1))
    y1 = min(H - 1, int(cy + ry + 1))
    for y in range(y0, y1 + 1):
        dy = (y - cy) / ry
        for x in range(x0, x1 + 1):
            dx = (x - cx) / rx
            d = dx * dx + dy * dy
            if d < 1.04:
                a = alpha * min(1.0, max(0.0, (1.02 - d) * 8.0))
                blend(x, y, color, a)


def ellipse_ring(cx, cy, rx, ry, width, color, alpha):
    x0 = max(0, int(cx - rx - width - 1))
    x1 = min(W - 1, int(cx + rx + width + 1))
    y0 = max(0, int(cy - ry - width - 1))
    y1 = min(H - 1, int(cy + ry + width + 1))
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            d = math.sqrt(((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2)
            edge = abs(d - 1.0) * min(rx, ry)
            if edge < width:
                blend(x, y, color, alpha * (1.0 - edge / width))


def fill_rrect(x0, y0, x1, y1, r, color, alpha=1.0):
    cx = (x0 + x1) * 0.5
    cy = (y0 + y1) * 0.5
    hx = (x1 - x0) * 0.5 - r
    hy = (y1 - y0) * 0.5 - r
    for y in range(max(0, int(y0) - 1), min(H - 1, int(y1) + 1) + 1):
        qy = max(abs(y - cy) - hy, 0.0)
        for x in range(max(0, int(x0) - 1), min(W - 1, int(x1) + 1) + 1):
            qx = max(abs(x - cx) - hx, 0.0)
            d = math.sqrt(qx * qx + qy * qy) - r
            if d < 1.0:
                blend(x, y, color, alpha * min(1.0, max(0.0, 0.5 - d)))


def thick_segment(x1, y1, x2, y2, width, color, alpha):
    steps = max(2, int(math.hypot(x2 - x1, y2 - y1) / 2))
    for i in range(steps + 1):
        t = i / steps
        fill_ellipse(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t,
                     width, width, color, alpha)


def rotated(cx, cy, dx, dy, ang):
    ca = math.cos(ang)
    sa = math.sin(ang)
    return (cx + dx * ca - dy * sa, cy + dx * sa + dy * ca)


def draw_cube(cx, cy, size, ang, bright=1.0):
    s = size * 0.5
    shadow = [rotated(cx + 7, cy + 10, dx, dy, ang)
              for dx, dy in ((-s, -s), (s, -s), (s, s), (-s, s))]
    fill_poly(shadow, (3, 10, 18), 0.45)
    body = [rotated(cx, cy, dx, dy, ang)
            for dx, dy in ((-s, -s), (s, -s), (s, s), (-s, s))]
    base = tuple(clamp(v * bright) for v in (168, 216, 232))
    fill_poly(body, base, 0.96)
    top = [rotated(cx, cy, dx, dy, ang)
           for dx, dy in ((-s, -s), (s, -s), (s * 0.35, -s * 0.25),
                          (-s * 0.45, -s * 0.25))]
    fill_poly(top, tuple(clamp(v * bright) for v in (226, 246, 252)), 0.95)
    side = [rotated(cx, cy, dx, dy, ang)
            for dx, dy in ((s, -s), (s, s), (s * 0.35, s * 0.55),
                           (s * 0.35, -s * 0.25))]
    fill_poly(side, tuple(clamp(v * bright) for v in (105, 168, 198)), 0.9)
    inner = [rotated(cx, cy, dx, dy, ang)
             for dx, dy in ((-s * 0.45, -s * 0.25), (s * 0.35, -s * 0.25),
                            (s * 0.35, s * 0.55), (-s * 0.45, s * 0.55))]
    fill_poly(inner, tuple(clamp(v * bright) for v in (190, 230, 242)), 0.85)
    p1 = rotated(cx, cy, -s * 0.72, -s * 0.72, ang)
    p2 = rotated(cx, cy, -s * 0.18, -s * 0.78, ang)
    thick_segment(p1[0], p1[1], p2[0], p2[1], max(2.0, size * 0.045),
                  (255, 255, 255), 0.85)
    p3 = rotated(cx, cy, s * 0.55, s * 0.15, ang)
    fill_ellipse(p3[0], p3[1], size * 0.07, size * 0.05,
                 (245, 253, 255), 0.8)


def draw_jar(x, y_base, w, h, color):
    fill_rrect(x, y_base - h, x + w, y_base, 14, color, 0.92)
    fill_rrect(x + 6, y_base - h - 16, x + w - 6, y_base - h + 4, 6,
               (8, 14, 20), 0.95)
    fill_rrect(x + 10, y_base - h + 18, x + 24, y_base - 18, 7,
               (190, 220, 230), 0.16)


def draw_bottle(x, y_base, w, h, color):
    neck = w * 0.34
    pts = [(x, y_base), (x, y_base - h * 0.62),
           (x + (w - neck) / 2, y_base - h * 0.82),
           (x + (w - neck) / 2, y_base - h),
           (x + (w + neck) / 2, y_base - h),
           (x + (w + neck) / 2, y_base - h * 0.82),
           (x + w, y_base - h * 0.62), (x + w, y_base)]
    fill_poly(pts, color, 0.94)
    fill_rrect(x + 12, y_base - h * 0.58, x + 24, y_base - 16, 6,
               (200, 228, 238), 0.15)


def draw_shelf(y):
    fill_poly([(82, y), (942, y), (942, y + 18), (82, y + 18)],
               (92, 128, 148), 0.95)
    fill_poly([(82, y + 18), (942, y + 18), (942, y + 46), (82, y + 46)],
               (28, 48, 64), 0.98)
    fill_poly([(82, y), (942, y), (942, y + 5), (82, y + 5)],
               (205, 232, 240), 0.55)


def draw_tray():
    fill_poly([(205, 428), (785, 428), (800, 462), (190, 462)],
               (20, 38, 52), 0.55)
    fill_poly([(252, 262), (738, 262), (788, 430), (202, 430)],
               (126, 172, 194), 1.0)
    fill_poly([(202, 430), (788, 430), (788, 462), (202, 462)],
               (66, 104, 128), 1.0)
    fill_poly([(252, 262), (738, 262), (750, 292), (240, 292)],
               (196, 226, 238), 0.55)
    wells = []
    for row in range(2):
        for col in range(4):
            if row == 0:
                cx = 322 + col * 116
                cy = 322
                ww = 96
                hh = 52
            else:
                cx = 308 + col * 126
                cy = 392
                ww = 108
                hh = 60
            wells.append((cx, cy, ww, hh))
    for idx, (cx, cy, ww, hh) in enumerate(wells):
        if idx == 6:
            fill_rrect(cx - 66, cy - 36, cx + 66, cy + 36, 18,
                       (10, 26, 40), 1.0)
            fill_rrect(cx - 56, cy - 28, cx + 56, cy + 28, 14,
                       (22, 48, 66), 1.0)
            thick_segment(cx - 58, cy - 33, cx + 58, cy - 33, 2,
                           (225, 244, 250), 0.45)
            thick_segment(cx - 58, cy + 33, cx + 58, cy + 33, 2,
                           (150, 198, 218), 0.5)
        else:
            fill_rrect(cx - ww / 2, cy - hh / 2, cx + ww / 2, cy + hh / 2,
                       15, (24, 52, 72), 1.0)
            ang = (-0.06, 0.05, -0.03, 0.07, 0.04, -0.05, 0, -0.04)[idx]
            draw_cube(cx, cy - 8, 58 if idx < 4 else 66, ang,
                      0.92 + 0.02 * (idx % 3))


def draw_melt_trail():
    pts = []
    for i in range(81):
        t = i / 80
        y = 438 + t * 330
        x = 800 + 30 * math.sin(t * math.pi * 1.65 - 0.35) - 14 * t
        pts.append((x, y))
    for width, color, alpha in ((22, (90, 150, 180), 0.26),
                                (13, (150, 205, 228), 0.48),
                                (6, (225, 246, 252), 0.78)):
        for i in range(len(pts) - 1):
            wob = width * (0.75 + 0.35 * math.sin(i * 0.45))
            thick_segment(pts[i][0], pts[i][1], pts[i + 1][0],
                          pts[i + 1][1], max(1.5, wob * 0.5), color, alpha)
    for x, y, r in ((846, 505, 7), (758, 598, 6), (838, 690, 8)):
        fill_ellipse(x, y, r, r * 1.35, (205, 238, 250), 0.75)
        fill_ellipse(x - r * 0.3, y - r * 0.4, r * 0.3, r * 0.3,
                     (255, 255, 255), 0.9)


def draw_puddle():
    fill_ellipse(788, 786, 168, 44, (35, 78, 104), 0.75)
    fill_ellipse(788, 780, 150, 37, (96, 160, 192), 0.72)
    fill_ellipse(760, 772, 104, 24, (168, 216, 234), 0.55)
    for rx, ry, a in ((132, 31, 0.38), (98, 23, 0.5), (62, 15, 0.62)):
        ellipse_ring(788, 780, rx, ry, 2.4, (232, 249, 253), a)
    draw_cube(788, 762, 46, 0.32, 0.94)
    fill_ellipse(788, 782, 52, 13, (170, 218, 236), 0.5)
    fill_ellipse(788, 780, 34, 9, (232, 249, 253), 0.35)


def apply_glow_and_vignette():
    step = 8
    gw = W // step + 1
    gh = H // step + 1
    grid = []
    for gy in range(gh):
        row = []
        for gx in range(gw):
            x = gx * step
            y = gy * step
            d2 = ((x - 512) / 560.0) ** 2 + ((y - 112) / 520.0) ** 2
            warm = math.exp(-d2 * 2.6)
            cool = math.exp(-(((x - 512) / 760.0) ** 2 +
                              ((y - 500) / 760.0) ** 2) * 1.4)
            edge = max(abs(x - 512), abs(y - 512)) / 512.0
            vig = 1.0 - 0.42 * max(0.0, edge - 0.55) ** 2 / 0.2
            row.append((warm, cool, vig))
        grid.append(row)
    for y in range(H):
        gy = min(gh - 2, y // step)
        fy = (y - gy * step) / step
        base = y * W * 3
        for x in range(W):
            gx = min(gw - 2, x // step)
            fx = (x - gx * step) / step
            vals = []
            for k in range(3):
                top = grid[gy][gx][k] * (1 - fx) + grid[gy][gx + 1][k] * fx
                bot = grid[gy + 1][gx][k] * (1 - fx) + \
                    grid[gy + 1][gx + 1][k] * fx
                vals.append(top * (1 - fy) + bot * fy)
            i = base + x * 3
            vig = vals[2]
            IMG[i] = clamp(IMG[i] * vig + 255 * vals[0] * 0.34 +
                           40 * vals[1] * 0.10)
            IMG[i + 1] = clamp(IMG[i + 1] * vig + 196 * vals[0] * 0.30 +
                               90 * vals[1] * 0.10)
            IMG[i + 2] = clamp(IMG[i + 2] * vig + 110 * vals[0] * 0.22 +
                               130 * vals[1] * 0.10)


def draw_bulb():
    fill_rrect(468, 38, 556, 76, 10, (18, 26, 34), 1.0)
    fill_rrect(486, 70, 538, 96, 8, (52, 58, 62), 1.0)
    fill_ellipse(512, 138, 58, 66, (255, 214, 138), 0.98)
    fill_ellipse(512, 132, 40, 48, (255, 238, 190), 0.98)
    fill_ellipse(496, 116, 15, 22, (255, 255, 244), 0.95)
    fill_ellipse(512, 146, 20, 12, (255, 196, 110), 0.55)


def render():
    fill_background()
    fill_poly([(0, 0), (112, 64), (112, 960), (0, 1024)], (8, 18, 28), 0.9)
    fill_poly([(1024, 0), (912, 64), (912, 960), (1024, 1024)],
               (8, 18, 28), 0.9)
    fill_poly([(112, 64), (912, 64), (912, 960), (112, 960)],
               (20, 38, 54), 0.72)
    for i in range(46):
        x = 140 + (i * 173) % 740
        y = 96 + (i * 211) % 820
        fill_ellipse(x, y, 2.2, 2.2, (205, 232, 242), 0.20)
    draw_jar(128, 448, 72, 150, (16, 34, 44))
    draw_bottle(830, 448, 74, 188, (13, 30, 38))
    draw_jar(136, 778, 88, 176, (12, 28, 38))
    draw_bottle(242, 778, 66, 150, (18, 38, 46))
    fill_poly([(352, 778), (352, 640), (408, 606), (464, 640),
               (464, 778)], (15, 32, 42), 0.95)
    fill_poly([(408, 606), (464, 640), (408, 660), (352, 640)],
               (38, 66, 82), 0.9)
    draw_jar(560, 778, 76, 126, (14, 30, 40))
    draw_shelf(448)
    draw_shelf(778)
    draw_shelf(958)
    draw_tray()
    draw_melt_trail()
    draw_puddle()
    draw_cube(806, 348, 92, -0.42, 1.04)
    for x, y, r in ((758, 306, 6), (862, 402, 7), (838, 300, 5)):
        fill_ellipse(x, y, r, r * 1.3, (215, 242, 252), 0.85)
    apply_glow_and_vignette()
    draw_bulb()
    fill_ellipse(782, 318, 10, 6, (255, 255, 255), 0.9)


def chunk(kind, data):
    return (struct.pack(">I", len(data)) + kind + data +
            struct.pack(">I", binascii.crc32(kind + data) & 0xffffffff))


def write_png(path):
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)
        raw.extend(IMG[y * stride:(y + 1) * stride])
    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    png = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) +
           chunk(b"IDAT", zlib.compress(bytes(raw), 9)) +
           chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)


def main():
    render()
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    os.makedirs(out_dir, exist_ok=True)
    write_png(os.path.join(out_dir, "entry.png"))


if __name__ == "__main__":
    main()
