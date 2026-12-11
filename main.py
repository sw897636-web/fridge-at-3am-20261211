#!/usr/bin/env python3
"""One Image: The Fridge at 3 A.M. -- revised entry.

Draws a single 1024x1024 PNG of a fridge interior at 3 a.m.: a warm bulb
glows at the top, a big ice-cube tray sits on the upper shelf, and the
eighth cube is caught in the act of climbing out -- slumped, half-melted,
sagging over the tray's front lip -- while its melt trail runs down the
shelf edge to a puddle on the shelf below, where the last of a cube is
still dissolving. Dark food silhouettes frame the scene. No text anywhere.

Pillow + numpy only, no network, no randomness, no clock. The program is
fully deterministic: two runs produce a byte-identical file.
"""

import hashlib
import math
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

S = 3                      # supersampling factor
W = H = 1024 * S           # working canvas
OUT = 1024

# ---- palette ------------------------------------------------------------
INK_TOP = (16, 22, 34)        # cold dark wall, top
INK_BOTTOM = (7, 10, 18)      # cold dark wall, bottom
BULB_WARM = (255, 214, 140)   # bulb light
BULB_CORE = (255, 244, 214)
SHELF = (38, 48, 62)          # shelf face
SHELF_EDGE = (74, 88, 104)
TRAY_BODY = (148, 168, 188)   # pale tray plastic
TRAY_SHADOW = (96, 112, 130)
WELL_DARK = (24, 34, 48)      # empty well interior
CUBE = (206, 228, 240)        # solid ice cube
CUBE_BRIGHT = (238, 248, 252)
CUBE_SHADOW = (150, 178, 198)
STREAK = (168, 198, 216)      # melt trail
STREAK_HI = (226, 242, 250)
PUDDLE = (120, 152, 176)
FOOD = (34, 43, 60)           # silhouettes, just lighter than the walls


def clamp(v, lo=0, hi=255):
    return max(lo, min(hi, int(round(v))))


def lerp_color(a, b, t):
    return tuple(clamp(a[i] + (b[i] - a[i]) * t) for i in range(3))


def vertical_gradient(size, top, bottom):
    """Smooth top-to-bottom gradient as an RGB image (numpy)."""
    w, h = size
    # Blend just one column of pixels, cast it to uint8, and only then
    # stretch it across the width -- the full canvas is never held as a
    # float array, only as the finished uint8 image.
    t = np.linspace(0.0, 1.0, h, dtype=np.float64)[:, None, None]
    top_a = np.array(top, dtype=np.float64)[None, None, :]
    bot_a = np.array(bottom, dtype=np.float64)[None, None, :]
    strip = (top_a + (bot_a - top_a) * t).astype(np.uint8)
    arr = np.repeat(strip, w, axis=1)
    return Image.fromarray(arr, "RGB")


def radial_glow(base, center, radius, color, peak):
    """Add a soft warm radial glow centred on `center` (numpy blend)."""
    w, h = base.size
    src = np.asarray(base)
    out = np.empty_like(src)
    glow = np.array(color, dtype=np.float32)
    cx, cy = float(center[0]), float(center[1])
    xs = np.arange(w, dtype=np.float32) - cx
    xs2 = (xs * xs)[None, :]
    band = 256
    for y0 in range(0, h, band):
        y1 = min(y0 + band, h)
        # Rows whose nearest pixel sits far outside the glow's reach get
        # a falloff below ~1e-5 -- less than a hundredth of a brightness
        # step -- so copy them through untouched and skip the float math.
        dy = min(abs(y0 - cy), abs(y1 - 1 - cy))
        if (dy / radius) ** 2 * 2.2 > 12.0:
            out[y0:y1] = src[y0:y1]
            continue
        ys = (np.arange(y0, y1, dtype=np.float32) - cy)[:, None]
        # Squared distance over radius squared, one band at a time, in
        # float32 -- no full-canvas float array is ever built.
        d2 = (xs2 + ys * ys) / (radius * radius)
        fall = np.exp(-d2 * 2.2) * peak
        strip = src[y0:y1].astype(np.float32)
        strip += (glow - strip) * fall[:, :, None]
        out[y0:y1] = np.clip(strip, 0, 255).astype(np.uint8)
    return Image.fromarray(out, "RGB")


def soft_ellipse(layer, box, fill, blur):
    """Draw a filled ellipse on an RGBA layer, then blur it soft."""
    tmp = Image.new("RGBA", layer.size, (0, 0, 0, 0))
    ImageDraw.Draw(tmp).ellipse(box, fill=fill)
    tmp = tmp.filter(ImageFilter.GaussianBlur(blur))
    layer.alpha_composite(tmp)


def rounded(draw, box, radius, **kw):
    draw.rounded_rectangle(box, radius=radius, **kw)


def draw_cube_face(draw, box, bright=True):
    """A solid ice cube: pale body, bright top edge, cool bottom shade."""
    x0, y0, x1, y1 = box
    rounded(draw, box, radius=34, fill=CUBE, outline=CUBE_SHADOW, width=6)
    # bright top facet
    rounded(draw, [x0 + 14, y0 + 12, x1 - 14, y0 + 52], radius=18,
            fill=CUBE_BRIGHT)
    # cool shade along the bottom
    rounded(draw, [x0 + 14, y1 - 46, x1 - 14, y1 - 12], radius=16,
            fill=CUBE_SHADOW)
    # small sparkle
    draw.ellipse([x0 + 52, y0 + 64, x0 + 92, y0 + 104], fill=CUBE_BRIGHT)


def escaping_cube_layer():
    """The runaway cube on its own layer: tilted, sagging, half-melted.

    Drawn upright here and rotated by the caller so the tilt reads as a
    cube tipping itself over the tray lip, dragging a melt tail behind it.
    """
    size = 900
    layer = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    # main body: a soft rounded block, squashed at the bottom like slush
    body = [210, 180, 690, 620]
    rounded(d, body, radius=90, fill=CUBE, outline=CUBE_SHADOW, width=8)
    # bright top facet catching the bulb
    rounded(d, [240, 200, 660, 268], radius=30, fill=CUBE_BRIGHT)
    # sagging melt bulge on the downhill side
    d.ellipse([560, 560, 740, 700], fill=CUBE)
    d.ellipse([600, 600, 720, 720], fill=CUBE_BRIGHT)
    # melt tail: three drips hanging off the bottom edge
    for cx, top, length, wd in ((300, 610, 120, 54), (430, 615, 170, 62),
                                (560, 610, 100, 48)):
        d.rounded_rectangle([cx - wd // 2, top, cx + wd // 2, top + length],
                            radius=wd // 2, fill=CUBE)
        d.ellipse([cx - wd // 2, top + length - wd // 2,
                   cx + wd // 2, top + length + wd // 2], fill=CUBE)
    # cool shade at the base
    rounded(d, [240, 560, 660, 606], radius=20, fill=CUBE_SHADOW)
    # one small bright sparkle so it pops at thumbnail size
    d.ellipse([280, 240, 330, 290], fill=(255, 255, 255))
    return layer


def food_silhouette(draw, kind, x, y, w, h):
    """A dark food shape with a faint warm rim on the bulb-facing side."""
    rim = (120, 104, 74)
    if kind == "carton":
        # milk carton: body + folded top
        draw.polygon([(x, y + h), (x + w, y + h), (x + w, y + h * 0.28),
                      (x + w * 0.72, y), (x + w * 0.28, y)],
                     fill=FOOD)
        draw.line([(x + w, y + h * 0.28), (x + w, y + h)], fill=rim, width=5)
    elif kind == "bottle":
        draw.rounded_rectangle([x, y + h * 0.22, x + w, y + h], radius=26,
                               fill=FOOD)
        draw.rectangle([x + w * 0.34, y, x + w * 0.66, y + h * 0.26],
                       fill=FOOD)
        draw.rounded_rectangle([x + w * 0.30, y - 6, x + w * 0.70, y + 22],
                               radius=10, fill=FOOD)
        draw.line([(x + w, y + h * 0.22), (x + w, y + h)], fill=rim, width=5)
    elif kind == "jar":
        draw.rounded_rectangle([x, y + h * 0.16, x + w, y + h], radius=34,
                               fill=FOOD)
        draw.rectangle([x + w * 0.22, y, x + w * 0.78, y + h * 0.20],
                       fill=FOOD)
        draw.line([(x, y + h * 0.16), (x, y + h)], fill=rim, width=5)
    elif kind == "bowl":
        # bowl seen from the side: rounded body + pale rim ellipse
        draw.rounded_rectangle([x, y + h * 0.30, x + w, y + h], radius=40,
                               fill=FOOD)
        draw.ellipse([x, y, x + w, y + h * 0.62], fill=FOOD,
                     outline=(120, 104, 74), width=5)
        draw.line([(x, y + h * 0.30), (x + w, y + h * 0.30)],
                  fill=(120, 104, 74), width=5)


def main():
    img = vertical_gradient((W, H), INK_TOP, INK_BOTTOM)
    img = radial_glow(img, (W // 2, 190), 1150, BULB_WARM, 0.55)

    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(overlay)

    # ---- bulb and its cone of light -------------------------------------
    bulb_c = (W // 2, 210)
    soft_ellipse(overlay, [bulb_c[0] - 420, bulb_c[1] - 380,
                           bulb_c[0] + 420, bulb_c[1] + 420],
                 BULB_WARM + (70,), 90)
    d.polygon([(bulb_c[0] - 130, bulb_c[1] + 40),
               (bulb_c[0] + 130, bulb_c[1] + 40),
               (bulb_c[0] + 980, 1560),
               (bulb_c[0] - 980, 1560)],
              fill=BULB_WARM + (26,))
    d.polygon([(bulb_c[0] - 60, bulb_c[1] + 40),
               (bulb_c[0] + 60, bulb_c[1] + 40),
               (bulb_c[0] + 430, 1560),
               (bulb_c[0] - 430, 1560)],
              fill=BULB_WARM + (34,))
    # bulb fitting + bulb itself
    d.rectangle([bulb_c[0] - 90, 96, bulb_c[0] + 90, 190], fill=(52, 58, 70))
    d.ellipse([bulb_c[0] - 105, bulb_c[1] - 105,
               bulb_c[0] + 105, bulb_c[1] + 105], fill=BULB_CORE + (255,))
    d.ellipse([bulb_c[0] - 62, bulb_c[1] - 62,
               bulb_c[0] + 62, bulb_c[1] + 62], fill=(255, 255, 255, 255))

    # ---- shelves ---------------------------------------------------------
    # upper shelf surface the tray rests on
    d.rectangle([0, 1560, W, 1640], fill=SHELF + (255,))
    d.rectangle([0, 1560, W, 1572], fill=SHELF_EDGE + (255,))
    # lower shelf surface under the puddle
    d.rectangle([0, 2380, W, 2460], fill=SHELF + (255,))
    d.rectangle([0, 2380, W, 2392], fill=SHELF_EDGE + (255,))
    # faint wall seams
    d.line([(0, 700), (W, 700)], fill=(255, 255, 255, 14), width=3)
    d.line([(0, 2050), (W, 2050)], fill=(255, 255, 255, 12), width=3)

    # ---- food silhouettes (dark, framing the tray) ----------------------
    food_silhouette(d, "carton", 150, 980, 300, 580)
    food_silhouette(d, "jar", 2640, 1060, 280, 500)
    food_silhouette(d, "bottle", 2580, 1780, 260, 600)
    food_silhouette(d, "bowl", 240, 1980, 420, 400)
    food_silhouette(d, "jar", 560, 2080, 240, 300)

    # ---- the tray: big, close, eight wells ------------------------------
    tray = [420, 1020, 2650, 1560]
    rounded(d, tray, radius=60, fill=TRAY_BODY + (255,),
            outline=TRAY_SHADOW + (255,), width=8)
    # tray front face, slightly darker, gives the lip the cube climbs
    rounded(d, [420, 1420, 2650, 1560], radius=46,
            fill=TRAY_SHADOW + (255,))
    d.rectangle([420, 1420, 2650, 1452], fill=(170, 188, 206, 255))

    well_w, well_h = 470, 150
    gap_x, gap_y = 62, 42
    x0, y0 = 480, 1080
    empty_well = (3, 1)   # column 3, row 1: bottom-right well, the runaway's
    for row in range(2):
        for col in range(4):
            wx = x0 + col * (well_w + gap_x)
            wy = y0 + row * (well_h + gap_y)
            box = [wx, wy, wx + well_w, wy + well_h]
            if (col, row) == empty_well:
                # the empty well: dark hole, bright rim so it reads at 200px
                rounded(d, box, radius=40, fill=WELL_DARK + (255,),
                        outline=(210, 226, 238, 255), width=10)
                rounded(d, [wx + 26, wy + 26, wx + well_w - 26,
                            wy + well_h - 26], radius=26,
                        fill=(12, 18, 30, 255))
                # faint melt sheen inside the empty well
                d.ellipse([wx + 150, wy + 84, wx + 320, wy + 128],
                          fill=STREAK_HI + (110,))
            else:
                rounded(d, box, radius=40, fill=(110, 128, 146, 255),
                        outline=TRAY_SHADOW + (255,), width=6)
                inset = [wx + 34, wy + 16, wx + well_w - 34, wy + well_h - 16]
                draw_cube_face(d, inset)

    # ---- the runaway cube, mid-escape over the front lip ----------------
    # scaled down so the dark empty well stays visible beside it, and hung
    # lower so it straddles the lip instead of sitting on the tray
    cube = escaping_cube_layer().resize((702, 702), Image.LANCZOS)
    cube = cube.rotate(-24, resample=Image.BICUBIC, expand=False)
    # sit it straddling the lip above the empty well, leaning outwards
    overlay.alpha_composite(cube, (2030, 1280))
    # soft melt shadow on the tray face beneath the climber, skewed downhill
    shadow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(shadow)
    sd.polygon([(2220, 1500), (2620, 1500), (2700, 1640), (2300, 1640)],
               fill=(20, 30, 44, 90))
    shadow = shadow.filter(ImageFilter.GaussianBlur(18))
    overlay.alpha_composite(shadow)

    # ---- the melt trail: a directional path, not a spill ----------------
    # wavy centre line from the empty well, over the lip, down the shelf
    pts = []
    for i in range(41):
        t = i / 40.0
        y = 1560 + t * (2380 - 1560)
        # gentle S-curve drifting right as it descends: travel, not drip
        x = 2400 + 60 * math.sin(t * 2.6) + 130 * t
        pts.append((x, y))
    # broad wet band
    d.line(pts, fill=STREAK + (200,), width=96, joint="curve")
    # skewed highlight offset to the downhill (right) side: the direction
    hi_pts = [(x + 34 + 26 * tt, y) for (x, y), tt in
              zip(pts, [i / 40.0 for i in range(41)])]
    d.line(hi_pts, fill=STREAK_HI + (235,), width=26, joint="curve")
    # bead droplets strung along the trail, growing as they travel
    for i, (x, y) in enumerate(pts[::6]):
        r = 16 + i * 5
        d.ellipse([x - r, y - r, x + r, y + r], fill=STREAK_HI + (220,))
        d.ellipse([x - r * 0.45, y - r * 0.45, x + r * 0.2, y + r * 0.2],
                  fill=(255, 255, 255, 235))

    img = Image.alpha_composite(img.convert("RGBA"), overlay)

    # ---- the puddle: ripple rings + a dissolving lump --------------------
    pud = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    pd = ImageDraw.Draw(pud)
    cx, cy = 2560, 2520
    # outer sheen
    pd.ellipse([cx - 430, cy - 120, cx + 430, cy + 120],
               fill=PUDDLE + (150,))
    # main body
    pd.ellipse([cx - 360, cy - 96, cx + 360, cy + 96],
               fill=(168, 198, 220, 215))
    # ripple rings: the last of the cube still dissolving
    for k, (rx, ry, a) in enumerate(((300, 78, 200), (220, 56, 170),
                                     (140, 36, 140))):
        pd.ellipse([cx - rx, cy - ry, cx + rx, cy + ry],
                   outline=(235, 246, 252, a), width=10)
    # faint cube-shaped lump dissolving mid-puddle
    pd.rounded_rectangle([cx - 95, cy - 58, cx + 95, cy + 30], radius=34,
                         fill=(206, 228, 240, 190),
                         outline=(238, 248, 252, 220), width=6)
    pd.rounded_rectangle([cx - 70, cy - 52, cx + 70, cy - 18], radius=16,
                         fill=(238, 248, 252, 210))
    # bright specular where the bulb catches the water
    pd.ellipse([cx - 260, cy - 66, cx - 120, cy - 26],
               fill=(255, 255, 255, 200))
    pud = pud.filter(ImageFilter.GaussianBlur(2))
    img.alpha_composite(pud)

    # ---- vignette: darken the corners, keep the bulb axis bright --------
    vig = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    vd = ImageDraw.Draw(vig)
    vd.rectangle([0, 0, W, H], outline=(0, 0, 0, 110), width=260)
    vig = vig.filter(ImageFilter.GaussianBlur(220))
    img.alpha_composite(vig)

    # ---- downscale and write exactly one PNG -----------------------------
    final = img.convert("RGB").resize((OUT, OUT), Image.LANCZOS)
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, "entry.png")
    final.save(out_path, format="PNG", optimize=True)
    size = os.path.getsize(out_path)
    digest = hashlib.sha256(open(out_path, "rb").read()).hexdigest()
    print(f"wrote {out_path}  {final.size[0]}x{final.size[1]}  "
          f"{size} bytes  sha256={digest}")
    assert size <= 1_048_576, "PNG exceeds the 1 MiB cap"
    assert final.size == (OUT, OUT), "PNG is not 1024x1024"


if __name__ == "__main__":
    main()
