#!/usr/bin/env python3
"""One Image: The Fridge at 3 A.M. — the escaping ice cube.

A program that draws ONE PNG of a fridge's secret 3 a.m. night life.
The joke, readable in two seconds at thumbnail size: an ice-cube tray
with ONE cube missing, a glossy wet streak running off the shelf edge,
and a tiny puddle at the drop. The cube escaped. No text, no faces.

Technique: Pillow + numpy only. Everything is drawn at 3x supersampling
on a 3072x3072 canvas, then downscaled to 1024x1024 with LANCZOS for
clean anti-aliasing. The scene is built from layered primitives:
vertical fridge-wall gradient, a radial bulb glow at top centre, soft
shadows via blurred masks, and one high-contrast diagonal specular
streak for the wet trail.

Deterministic: no randomness, no time, no network. Running the program
twice produces a byte-identical PNG.
"""

import math
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

# ---------------------------------------------------------------- constants
SS = 3                      # supersampling factor
W = H = 1024                # final size (px)
CW, CH = W * SS, H * SS     # canvas size (px)
OUT = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
OUT_PATH = os.path.join(OUT, "entry.png")

# Palette (RGB) — a cold, dark fridge interior lit by one warm bulb.
WALL_TOP = (58, 74, 92)
WALL_MID = (30, 40, 56)
WALL_BOT = (10, 14, 22)
SHELF_EDGE = (96, 112, 132)
SHELF_TOP = (44, 56, 72)
SHELF_FACE = (18, 25, 36)
BULB_CORE = (255, 244, 214)
BULB_GLOW = (255, 214, 130)
TRAY_BODY = (196, 208, 224)
TRAY_DARK = (120, 134, 154)
CUBE_FACE = (214, 233, 248)
CUBE_EDGE = (150, 178, 205)
CUBE_SHADOW = (90, 112, 138)
STREAK = (226, 242, 255)
PUDDLE = (170, 205, 235)
PUDDLE_RIM = (235, 246, 255)
DROP = (205, 230, 250)
FOOD_A = (58, 74, 60)       # muted green jar silhouette
FOOD_B = (104, 78, 60)      # muted brown carton silhouette
FOOD_C = (74, 66, 92)       # muted purple bottle silhouette
FOOD_D = (84, 62, 58)       # muted red jar silhouette


def lerp(a, b, t):
    return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3))


def vertical_gradient(size, stops):
    """size (w, h); stops: list of (position 0..1, colour). Returns RGB image."""
    w, h = size
    arr = np.zeros((h, w, 3), dtype=np.uint8)
    ys = np.linspace(0.0, 1.0, h)
    for i in range(len(stops) - 1):
        p0, c0 = stops[i]
        p1, c1 = stops[i + 1]
        m = (ys >= p0) & (ys <= p1)
        t = np.clip((ys[m] - p0) / max(p1 - p0, 1e-9), 0.0, 1.0)
        for ch in range(3):
            arr[m, :, ch] = (c0[ch] + (c1[ch] - c0[ch]) * t)[:, None]
    arr[ys < stops[0][0]] = stops[0][1]
    arr[ys > stops[-1][0]] = stops[-1][1]
    return Image.fromarray(arr, "RGB")


def radial_glow(size, centre, radius, colour, peak=1.0):
    """Soft radial falloff mask, returned as an L-mode image."""
    w, h = size
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    d = np.sqrt((xx - centre[0]) ** 2 + (yy - centre[1]) ** 2) / radius
    g = np.clip(1.0 - d, 0.0, 1.0) ** 2.2 * peak
    return Image.fromarray((g * 255).astype(np.uint8), "L")


def soft_shadow(canvas, box, blur, colour, alpha):
    """Draw a blurred dark ellipse shadow inside `box` onto canvas."""
    layer = Image.new("L", canvas.size, 0)
    d = ImageDraw.Draw(layer)
    d.ellipse(box, fill=alpha)
    layer = layer.filter(ImageFilter.GaussianBlur(blur))
    black = Image.new("RGB", canvas.size, colour)
    canvas.paste(black, (0, 0), layer)


def rounded_box(draw, box, radius, **kw):
    draw.rounded_rectangle(box, radius=radius, **kw)


# ------------------------------------------------------------------- scene
def build():
    img = vertical_gradient(
        (CW, CH),
        [(0.0, WALL_TOP), (0.45, WALL_MID), (1.0, WALL_BOT)],
    )
    draw = ImageDraw.Draw(img, "RGBA")

    cx = CW // 2

    # --- bulb glow: warm radial halo from the top centre, then the bulb.
    glow = radial_glow((CW, CH), (cx, int(CH * 0.02)), int(CW * 0.62),
                       BULB_GLOW, peak=0.85)
    warm = Image.new("RGB", (CW, CH), BULB_GLOW)
    img.paste(warm, (0, 0), glow)
    core = radial_glow((CW, CH), (cx, int(CH * 0.02)), int(CW * 0.16),
                       BULB_CORE, peak=1.0)
    white = Image.new("RGB", (CW, CH), BULB_CORE)
    img.paste(white, (0, 0), core)
    draw = ImageDraw.Draw(img, "RGBA")

    # Bulb fixture: small socket + bright bulb ellipse.
    sock_w, sock_h = int(CW * 0.10), int(CH * 0.028)
    draw.rectangle([cx - sock_w // 2, 0, cx + sock_w // 2, sock_h],
                   fill=(24, 28, 36))
    bulb_r = int(CW * 0.052)
    draw.ellipse([cx - bulb_r, int(CH * 0.012), cx + bulb_r,
                  int(CH * 0.012) + 2 * bulb_r], fill=BULB_CORE)
    draw.ellipse([cx - bulb_r, int(CH * 0.012), cx + bulb_r,
                  int(CH * 0.012) + 2 * bulb_r],
                 outline=(255, 255, 255), width=SS * 2)

    # Light cone: a soft wedge of light falling from the bulb.
    cone = Image.new("L", (CW, CH), 0)
    cd = ImageDraw.Draw(cone)
    cd.polygon([(cx - int(CW * 0.06), int(CH * 0.05)),
                (cx + int(CW * 0.06), int(CH * 0.05)),
                (cx + int(CW * 0.34), CH),
                (cx - int(CW * 0.34), CH)], fill=52)
    cone = cone.filter(ImageFilter.GaussianBlur(int(CW * 0.03)))
    img.paste(Image.new("RGB", (CW, CH), (255, 226, 160)), (0, 0), cone)
    draw = ImageDraw.Draw(img, "RGBA")

    # --- shelves: two horizontal shelves, top one is the stage.
    def shelf(y, thickness):
        soft_shadow(img, [int(CW * 0.06), y - int(CH * 0.012),
                          int(CW * 0.94), y + thickness], int(CW * 0.012),
                    (0, 0, 0), 110)
        draw.rectangle([int(CW * 0.06), y, int(CW * 0.94), y + thickness],
                       fill=SHELF_TOP)
        draw.rectangle([int(CW * 0.06), y + thickness,
                        int(CW * 0.94), y + thickness + int(CH * 0.016)],
                       fill=SHELF_FACE)
        draw.line([int(CW * 0.06), y, int(CW * 0.94), y],
                  fill=SHELF_EDGE, width=SS * 3)

    shelf_top_y = int(CH * 0.52)
    shelf(shelf_top_y, int(CH * 0.018))
    shelf_bot_y = int(CH * 0.80)
    shelf(shelf_bot_y, int(CH * 0.018))

    # --- low-detail food silhouettes for context (dark, out of focus).
    def food(x, y, w, h, colour, kind):
        soft_shadow(img, [x, y + h - int(CH * 0.01), x + w, y + h],
                    int(CW * 0.01), (0, 0, 0), 120)
        if kind == "jar":
            draw.rounded_rectangle([x, y, x + w, y + h], radius=int(w * 0.18),
                                   fill=colour)
            draw.rectangle([x + int(w * 0.22), y - int(h * 0.06),
                            x + int(w * 0.78), y + int(h * 0.02)],
                           fill=lerp(colour, (220, 220, 220), 0.25))
        elif kind == "carton":
            draw.polygon([(x, y + h), (x, y + int(h * 0.18)),
                          (x + int(w * 0.5), y),
                          (x + w, y + int(h * 0.18)), (x + w, y + h)],
                         fill=colour)
        elif kind == "bottle":
            draw.rounded_rectangle([x, y + int(h * 0.22), x + w, y + h],
                                   radius=int(w * 0.16), fill=colour)
            draw.rectangle([x + int(w * 0.32), y,
                            x + int(w * 0.68), y + int(h * 0.26)],
                           fill=colour)

    # Top shelf: jar (left), carton (right) — keep the centre clear.
    food(int(CW * 0.10), int(CH * 0.335), int(CW * 0.13), int(CH * 0.185),
         FOOD_A, "jar")
    food(int(CW * 0.78), int(CH * 0.325), int(CW * 0.12), int(CH * 0.195),
         FOOD_B, "carton")
    # Bottom shelf: bottle + jar, small and dark.
    food(int(CW * 0.12), int(CH * 0.63), int(CW * 0.10), int(CH * 0.17),
         FOOD_C, "bottle")
    food(int(CW * 0.76), int(CH * 0.645), int(CW * 0.12), int(CH * 0.155),
         FOOD_D, "jar")

    # --- the ice-cube tray: the star of the scene, centre of top shelf.
    tray_x0, tray_y0 = int(CW * 0.30), int(CH * 0.415)
    tray_x1, tray_y1 = int(CW * 0.70), int(CH * 0.52)
    soft_shadow(img, [tray_x0 + int(CW * 0.01), tray_y1 - int(CH * 0.008),
                      tray_x1 + int(CW * 0.01), tray_y1 + int(CH * 0.01)],
                int(CW * 0.012), (0, 0, 0), 140)
    draw.rounded_rectangle([tray_x0, tray_y0, tray_x1, tray_y1],
                           radius=int(CW * 0.018), fill=TRAY_BODY,
                           outline=TRAY_DARK, width=SS * 2)

    # 2 rows x 4 columns of cube wells; the LAST well (bottom-right) is
    # EMPTY — the escaped cube. That single gap is the whole joke.
    cols, rows = 4, 2
    pad_x = int(CW * 0.018)
    pad_y = int(CH * 0.014)
    cell_w = (tray_x1 - tray_x0 - 2 * pad_x) // cols
    cell_h = (tray_y1 - tray_y0 - 2 * pad_y) // rows
    gap = int(CW * 0.006)

    def draw_cube(x0, y0, x1, y1, bright):
        face = CUBE_FACE if bright else lerp(CUBE_FACE, CUBE_SHADOW, 0.35)
        draw.rounded_rectangle([x0, y0, x1, y1], radius=int(CW * 0.008),
                               fill=face, outline=CUBE_EDGE, width=SS * 2)
        # top face highlight: a smaller, brighter parallelogram.
        draw.polygon([(x0 + int((x1 - x0) * 0.18), y0 + int((y1 - y0) * 0.14)),
                      (x1 - int((x1 - x0) * 0.14), y0 + int((y1 - y0) * 0.14)),
                      (x1 - int((x1 - x0) * 0.30), y0 + int((y1 - y0) * 0.42)),
                      (x0 + int((x1 - x0) * 0.34), y0 + int((y1 - y0) * 0.42))],
                     fill=(255, 255, 255))
        # right face shade for a hint of 3-D.
        draw.polygon([(x1 - int((x1 - x0) * 0.30), y0 + int((y1 - y0) * 0.42)),
                      (x1 - int((x1 - x0) * 0.14), y0 + int((y1 - y0) * 0.14)),
                      (x1 - int((x1 - x0) * 0.14), y1 - int((y1 - y0) * 0.14)),
                      (x1 - int((x1 - x0) * 0.30), y1 - int((y1 - y0) * 0.14))],
                     fill=CUBE_SHADOW)

    empty_cell = (rows - 1, cols - 1)  # bottom-right well is empty
    for r in range(rows):
        for c in range(cols):
            x0 = tray_x0 + pad_x + c * cell_w + gap
            y0 = tray_y0 + pad_y + r * cell_h + gap
            x1 = tray_x0 + pad_x + (c + 1) * cell_w - gap
            y1 = tray_y0 + pad_y + (r + 1) * cell_h - gap
            if (r, c) == empty_cell:
                # Dark hollow well: deep shadow + a faint water sheen.
                draw.rounded_rectangle([x0, y0, x1, y1],
                                       radius=int(CW * 0.008),
                                       fill=(38, 52, 70),
                                       outline=(70, 88, 110), width=SS * 2)
                draw.ellipse([x0 + int((x1 - x0) * 0.25),
                              y1 - int((y1 - y0) * 0.28),
                              x1 - int((x1 - x0) * 0.25),
                              y1 - int((y1 - y0) * 0.08)],
                             fill=(96, 130, 160))
            else:
                draw_cube(x0, y0, x1, y1, bright=(r == 0))

    # --- the escape route: glossy wet streak from the empty well,
    # over the shelf edge, down the shelf face, to a puddle below.
    streak = Image.new("L", (CW, CH), 0)
    sd = ImageDraw.Draw(streak)
    ex = tray_x0 + pad_x + (cols - 1) * cell_w + cell_w // 2
    ey = tray_y1
    # Wavy path: tray lip -> shelf edge -> down the face -> floor of shelf.
    pts = []
    n = 60
    for i in range(n + 1):
        t = i / n
        px = ex + int(math.sin(t * math.pi * 1.6) * CW * 0.012) \
            + int(t * CW * 0.012)
        py = int(ey + t * (shelf_bot_y - ey))
        pts.append((px, py))
    w0 = int(CW * 0.016)
    for i in range(len(pts) - 1):
        wdt = max(SS * 3, int(w0 * (1.0 - 0.45 * i / len(pts))))
        sd.line([pts[i], pts[i + 1]], fill=235, width=wdt)
    streak = streak.filter(ImageFilter.GaussianBlur(int(CW * 0.006)))
    img.paste(Image.new("RGB", (CW, CH), STREAK), (0, 0), streak)
    draw = ImageDraw.Draw(img, "RGBA")

    # Bright specular core inside the streak (the shine that reads at 200px).
    core = Image.new("L", (CW, CH), 0)
    cd = ImageDraw.Draw(core)
    for i in range(len(pts) - 1):
        cd.line([pts[i], pts[i + 1]], fill=255,
                width=max(SS * 2, int(CW * 0.005)))
    core = core.filter(ImageFilter.GaussianBlur(int(CW * 0.003)))
    img.paste(Image.new("RGB", (CW, CH), (255, 255, 255)), (0, 0), core)
    draw = ImageDraw.Draw(img, "RGBA")

    # A falling droplet, caught mid-air halfway down the streak.
    drop_y = int(ey + (shelf_bot_y - ey) * 0.52)
    drop_x = ex + int(CW * 0.018)
    dr = int(CW * 0.011)
    draw.ellipse([drop_x - dr, drop_y - int(dr * 1.35),
                  drop_x + dr, drop_y + int(dr * 1.35)], fill=DROP,
                 outline=(255, 255, 255), width=SS)
    draw.ellipse([drop_x - int(dr * 0.45), drop_y - int(dr * 0.9),
                  drop_x + int(dr * 0.1), drop_y - int(dr * 0.25)],
                 fill=(255, 255, 255))

    # --- the puddle on the lower shelf, right where the streak lands.
    puddle_cx = ex + int(CW * 0.02)
    puddle_cy = shelf_bot_y + int(CH * 0.004)
    prx, pry = int(CW * 0.075), int(CH * 0.011)
    soft_shadow(img, [puddle_cx - prx, puddle_cy - pry,
                      puddle_cx + prx, puddle_cy + pry],
                int(CW * 0.008), (0, 0, 0), 90)
    draw.ellipse([puddle_cx - prx, puddle_cy - pry,
                  puddle_cx + prx, puddle_cy + pry], fill=PUDDLE)
    draw.ellipse([puddle_cx - prx, puddle_cy - pry,
                  puddle_cx + prx, puddle_cy + pry],
                 outline=PUDDLE_RIM, width=SS * 2)
    # Bright highlight arc on the puddle so it reads as water, not a blob.
    draw.arc([puddle_cx - int(prx * 0.72), puddle_cy - int(pry * 0.62),
              puddle_cx + int(prx * 0.72), puddle_cy + int(pry * 0.62)],
             start=200, end=340, fill=(255, 255, 255), width=SS * 3)
    # A tiny ripple ring around the impact point.
    draw.ellipse([puddle_cx - int(prx * 0.34), puddle_cy - int(pry * 0.34),
                  puddle_cx + int(prx * 0.34), puddle_cy + int(pry * 0.34)],
                 outline=(255, 255, 255), width=SS * 2)

    # --- vignette: darken the corners so the lit centre holds the eye.
    # Mask is 0 inside 55% of the radius and ramps to full black at the
    # edge, so the lit centre (bulb, tray, streak) is never dimmed.
    yy, xx = np.mgrid[0:CH, 0:CW].astype(np.float32)
    d = np.sqrt((xx - cx) ** 2 + (yy - int(CH * 0.45)) ** 2) / (CW * 0.72)
    vig_arr = (np.clip((d - 0.55) / 0.45, 0.0, 1.0) ** 1.6 * 200).astype(np.uint8)
    vig = Image.fromarray(vig_arr, "L").filter(ImageFilter.GaussianBlur(int(CW * 0.02)))
    img.paste(Image.new("RGB", (CW, CH), (0, 0, 0)), (0, 0), vig)

    return img.resize((W, H), Image.LANCZOS)


def main():
    img = build()
    os.makedirs(OUT, exist_ok=True)
    img.save(OUT_PATH, format="PNG", optimize=True)
    print(f"wrote {OUT_PATH} {img.size} mode={img.mode}")


if __name__ == "__main__":
    main()
