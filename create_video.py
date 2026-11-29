"""
Aurora lyric video for "Snowman" (timings measured from the 7clouds lyrics video).

Put your audio/video file next to this script (e.g. the 7clouds MP3/MP4), then run:
  Preview:  python3 create_lyric_video.py --preview 20     (saves preview.png)
  Render:   python3 create_lyric_video.py
"""
import os
import sys
import glob
import math
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

# ---------------- CONFIG ----------------
WIDTH, HEIGHT = 1280, 720
FPS = 30
OUTPUT_FILE = "snowman_lyric_video.mp4"
AUDIO_FILE = None            # None = auto-detect (prefers a file with "7clouds" in its name)
LYRICS_FILE = "lyrics.txt"   # Optional external file; falls back to embedded CUES below
FONT_FILE = None             # e.g. "MyBrushFont.ttf" placed next to this script
FONT_SIZE = int(HEIGHT * 0.068)
UPPERCASE = True
TILT_DEG = -4.0              # tilt of the lyric rectangle (negative = rises to the right)
AURORA = True
IGLOO = True
SNOWMAN = True
SNOW = True                  # gentle snowfall
FADE = 0.30                  # seconds for each fade in / fade out
TITLE_TEXT, TITLE_SUB = "SNOWMAN", "SIA"
INTRO_END = 5.4

# (start, end, lines) seconds and lyrics for every cue, measured from the 7clouds lyrics video
CUES = [
    (6.1, 10.0,   ["DON'T CRY, SNOWMAN,", "NOT IN FRONT OF ME"]),
    (10.4, 11.8,  ["WHO'LL CATCH YOUR TEARS IF"]),
    (12.1, 14.7,  ["YOU CAN'T CATCH ME,", "DARLING?"]),
    (15.0, 18.3,  ["IF YOU CAN'T", "CATCH ME, DARLING"]),
    (19.8, 23.7,  ["DON'T CRY SNOWMAN,", "DON'T LEAVE ME THIS WAY"]),
    (24.0, 28.6,  ["A PUDDLE OF WATER CAN'T", "HOLD ME CLOSE, BABY"]),
    (28.9, 31.9,  ["CAN'T HOLD ME CLOSE, BABY"]),
    (34.0, 37.1,  ["I WANT YOU TO KNOW", "THAT I'M NEVER LEAVING"]),
    (37.4, 40.5,  ["'CAUSE I'M MRS. SNOW,", "'TIL DEATH WE'LL BE FREEZING"]),
    (40.9, 43.9,  ["YEAH, YOU ARE MY HOME,", "MY HOME FOR ALL SEASONS"]),
    (44.2, 47.6,  ["SO COME ON, LET'S GO"]),
    (47.9, 51.1,  ["LET'S GO BELOW ZERO", "AND HIDE FROM THE SUN"]),
    (51.4, 54.4,  ["I'LL LOVE YOU FOREVER", "WHERE WE'LL HAVE SOME FUN"]),
    (54.7, 57.7,  ["YES, LET'S HIT THE NORTH", "POLE AND LIVE HAPPILY"]),
    (58.0, 59.5,  ["PLEASE DON'T", "CRY NO TEARS NOW"]),
    (59.8, 61.4,  ["IT'S CHRISTMAS, BABY"]),
    (61.7, 65.7,  ["MY SNOWMAN AND ME, EH"]),
    (68.0, 76.0,  ["MY SNOWMAN AND ME BABY"]),
    (81.5, 85.3,  ["DON'T CRY, SNOWMAN,", "DON'T YOU FEAR THE SUN"]),
    (85.5, 90.2,  ["WHO'LL CARRY ME WITHOUT", "LEGS TO RUN, HONEY?"]),
    (90.6, 94.1,  ["WITHOUT LEGS TO RUN, HONEY"]),
    (95.1, 99.0,  ["DON'T CRY, SNOWMAN,", "DON'T YOU SHED A TEAR"]),
    (99.3, 104.1, ["WHO'LL HEAR MY SECRETS IF", "YOU DON'T HAVE EARS, BABY?"]),
    (104.4, 107.8, ["IF YOU DON'T HAVE EARS, BABY"]),
    (109.4, 112.4, ["I WANT YOU TO KNOW", "THAT I'M NEVER LEAVING"]),
    (112.8, 116.0, ["'CAUSE I'M MRS. SNOW,", "'TIL DEATH WE'LL BE FREEZING"]),
    (116.3, 119.3, ["YEAH, YOU ARE MY HOME,", "MY HOME FOR ALL SEASONS"]),
    (119.6, 123.0, ["SO COME ON, LET'S GO"]),
    (123.3, 126.4, ["LET'S GO BELOW ZERO", "AND HIDE FROM THE SUN"]),
    (126.8, 129.8, ["I'LL LOVE YOU FOREVER", "WHERE WE'LL HAVE SOME FUN"]),
    (130.1, 133.1, ["YES, LET'S HIT THE NORTH", "POLE AND LIVE HAPPILY"]),
    (133.3, 134.8, ["PLEASE DON'T", "CRY NO TEARS NOW"]),
    (135.2, 136.7, ["IT'S CHRISTMAS, BABY"]),
    (137.0, 141.1, ["MY SNOWMAN AND ME, EH"]),
    (143.4, 151.4, ["MY SNOWMAN AND ME BABY"]),
]

HERE = os.path.dirname(os.path.abspath(__file__))
ENERGY = None                # filled in by the main block from the audio


def energy_at(t):
    if ENERGY is None:
        return 0.35
    return float(ENERGY[min(int(t * FPS), len(ENERGY) - 1)])


# ---------------- OPTIONAL EXTERNAL LYRICS FILE ----------------
def load_lyrics(path):
    """Each cue starts with a '## ' header; the lines below it are shown on screen."""
    cues, cur = [], None
    with open(path, encoding="utf-8") as f:
        for raw in f:
            line = raw.strip()
            if line.startswith("## "):
                cur = []
                cues.append(cur)
            elif line and not line.startswith("#") and cur is not None:
                cur.append(line.upper() if UPPERCASE else line)
    return cues


# ---------------- SKY, STARS, GROUND ----------------
def ground_y(x, w, h):
    return h * (0.915 + 0.011 * math.sin(2 * math.pi * x / w * 1.3 + 1.0)
                + 0.007 * math.sin(2 * math.pi * x / w * 3.1 + 2.0))


def build_sky(w, h):
    keys = [(0.00, (7, 11, 27)), (0.20, (12, 20, 43)), (0.40, (25, 35, 66)),
            (0.55, (55, 54, 88)), (0.68, (120, 88, 102)), (0.78, (185, 111, 87)),
            (0.84, (187, 100, 70)), (0.90, (150, 64, 36)), (0.96, (87, 37, 31)),
            (1.00, (53, 25, 25))]
    ys = np.linspace(0, 1, h)
    col = np.zeros((h, 3), dtype=np.float32)
    for c in range(3):
        col[:, c] = np.interp(ys, [k[0] for k in keys], [k[1][c] for k in keys])
    img = np.repeat(col[:, None, :], w, axis=1)

    rnd = random.Random(11)                       # stars in the dark upper sky
    for _ in range(190):
        x, y = rnd.randint(3, w - 4), int(rnd.random() ** 1.4 * h * 0.55) + 3
        b = rnd.uniform(0.35, 1.0) * (1 - y / (h * 0.58))
        big = rnd.random() > 0.85
        r = 2 if big else 1
        img[y - r + 1:y + r, x - r + 1:x + r] += 230 * b
        if big:
            img[y, x - 3:x + 4] += 60 * b
            img[y - 3:y + 4, x] += 60 * b
    return np.clip(img, 0, 255)


def draw_igloo(R, S=3):
    """RGBA igloo with realistic proportions: dome height ~0.62 of its width, a low entrance
    tunnel (~half the dome's width and ~45% of its height) and a doorway that fits inside it."""
    R = R * S
    cw, ch = int(4.0 * R), int(2.2 * R)
    cx, base = int(1.45 * R), int(ch - 0.60 * R)
    dome_h = 1.25 * R
    yy, xx = np.mgrid[0:ch, 0:cw].astype(np.float32)

    def shaded_dome(cx_, base_, rad, hgt, lit=1.0):
        mask = Image.new("L", (cw, ch), 0)
        md = ImageDraw.Draw(mask)
        md.ellipse((cx_ - rad, base_ - hgt, cx_ + rad, base_ + hgt), fill=255)
        md.rectangle((0, base_, cw, ch), fill=0)
        ty = np.clip((yy - (base_ - hgt)) / hgt, 0, 1)
        tx = np.clip((xx - cx_) / rad, -1, 1)
        light = np.clip((0.55 * (1 - ty) + 0.38 * (tx * 0.5 + 0.5)) * lit, 0, 1)[..., None]
        cool = np.array([112, 134, 188], np.float32)
        warm = np.array([250, 238, 232], np.float32)
        im = Image.fromarray((cool + (warm - cool) * light).astype(np.uint8)).convert("RGBA")
        im.putalpha(mask)
        return im, mask

    def block_lines(cx_, base_, rad, hgt, mask, rows, bw):
        lay = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        col = (86, 106, 156, 170)
        lw = max(2, int(S * 0.7))
        hys = [hgt * f for f in rows]

        def half(hy):
            return rad * math.sqrt(max(0.0, 1 - (hy / hgt) ** 2))

        def curve_y(hy, x):
            hw = half(hy)
            return base_ - hy + hw * 0.11 * math.sqrt(max(0.0, 1 - (x / max(hw, 1)) ** 2))

        for hy in hys:
            hw = half(hy)
            if hw < 4:
                continue
            ry = hw * 0.11
            d.arc((cx_ - hw, base_ - hy - ry, cx_ + hw, base_ - hy + ry), 8, 172, fill=col, width=lw)
        for i in range(len(hys) - 1):
            h0, h1 = hys[i], hys[i + 1]
            hw0, hw1 = half(h0), half(h1)
            if hw1 < 4:
                continue
            off = (bw / 2) if i % 2 else 0
            k = -int(hw0 / bw) - 1
            while k * bw + off < hw0:
                x0 = k * bw + off
                k += 1
                if abs(x0) >= hw0 - 3:
                    continue
                x1 = x0 * hw1 / hw0
                d.line((cx_ + x0, curve_y(h0, x0), cx_ + x1, curve_y(h1, x1)), fill=col, width=lw)
        lay.putalpha(Image.fromarray(np.minimum(np.asarray(lay.getchannel("A")), np.asarray(mask))))
        return lay

    out = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    t_cx, t_base, t_rad, t_hgt = int(cx + 0.80 * R), int(base + 0.10 * R), 0.50 * R, 0.56 * R
    dw, dh = 0.17 * R, 0.20 * R                       # doorway: half-width, straight part height

    sh = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))                    # ground shadow
    ImageDraw.Draw(sh).ellipse((cx - 1.0 * R, base - 0.08 * R, cx + 1.75 * R, base + 0.16 * R), fill=(20, 24, 50, 110))
    out = Image.alpha_composite(out, sh.filter(ImageFilter.GaussianBlur(0.06 * R)))

    glow = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))                  # doorway light on the snow
    gd = ImageDraw.Draw(glow)
    gd.ellipse((t_cx - 0.55 * R, t_base - 0.10 * R, t_cx + 0.65 * R, t_base + 0.20 * R), fill=(255, 170, 80, 120))
    gd.ellipse((t_cx - 0.25 * R, t_base - 0.45 * R, t_cx + 0.25 * R, t_base), fill=(255, 190, 100, 55))
    out = Image.alpha_composite(out, glow.filter(ImageFilter.GaussianBlur(0.10 * R)))

    dome, dmask = shaded_dome(cx, base, R, dome_h)
    out = Image.alpha_composite(out, dome)
    out = Image.alpha_composite(out, block_lines(cx, base, R, dome_h, dmask,
                                                 [0, 0.17, 0.34, 0.50, 0.65, 0.78, 0.89, 0.96], 0.36 * R))

    tun, tmask = shaded_dome(t_cx, t_base, t_rad, t_hgt, lit=1.05)
    out = Image.alpha_composite(out, tun)
    out = Image.alpha_composite(out, block_lines(t_cx, t_base, t_rad, t_hgt, tmask,
                                                 [0, 0.36, 0.68, 0.92], 0.28 * R))

    arch = Image.new("L", (cw, ch), 0)                                # doorway sits inside the tunnel
    ad = ImageDraw.Draw(arch)
    ad.ellipse((t_cx - dw, t_base - dh - dw, t_cx + dw, t_base - dh + dw), fill=255)
    ad.rectangle((t_cx - dw, t_base - dh, t_cx + dw, t_base), fill=255)
    rr = np.sqrt(((xx - t_cx) / dw) ** 2 + ((yy - (t_base - 0.10 * R)) / ((dh + dw) * 0.62)) ** 2)
    f = np.clip(1 - rr, 0, 1)[..., None]
    dark, light_c = np.array([120, 58, 28], np.float32), np.array([255, 205, 120], np.float32)
    door = Image.fromarray((dark + (light_c - dark) * f).astype(np.uint8)).convert("RGBA")
    door.putalpha(arch)
    out = Image.alpha_composite(out, door)

    lip = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))                   # snow lip at the doorway
    ImageDraw.Draw(lip).ellipse((t_cx - 0.30 * R, t_base - 0.03 * R, t_cx + 0.30 * R, t_base + 0.06 * R),
                                fill=(210, 222, 245, 255))
    out = Image.alpha_composite(out, lip)
    return out.resize((cw // S, ch // S), Image.LANCZOS)


def draw_snowman(total_h, S=3):
    """RGBA snowman (three shaded snowballs, coal face, carrot nose, scarf, top hat, twig arms).
    total_h = height in pixels including the hat. Faces left, toward the igloo."""
    u = total_h * S / 4.75
    r1, r2, r3 = 1.0 * u, 0.74 * u, 0.54 * u
    cw, ch = int(5.8 * u), int(total_h * S + 1.0 * u)
    cxm = cw / 2
    ground = ch - 0.65 * u
    y1 = ground - r1
    y2 = y1 - r1 - 0.8 * r2 + 0.0
    y3 = y2 - r2 - 0.8 * r3 + 0.0
    yy, xx = np.mgrid[0:ch, 0:cw].astype(np.float32)
    L = np.array([0.42, -0.55, 0.72], np.float32)
    L /= np.linalg.norm(L)
    cool = np.array([104, 124, 180], np.float32)
    warm = np.array([252, 240, 235], np.float32)

    def ball(cx_, cy_, r):
        dx, dy = (xx - cx_) / r, (yy - cy_) / r
        rr2 = dx * dx + dy * dy
        nz = np.sqrt(np.clip(1 - rr2, 0, 1))
        k = np.clip(dx * L[0] + dy * L[1] + nz * L[2], 0, 1) ** 0.85
        rgb = cool + (warm - cool) * k[..., None]
        im = Image.fromarray(rgb.astype(np.uint8)).convert("RGBA")
        a = np.clip((1 - np.sqrt(rr2)) * r + 0.5, 0, 1)
        im.putalpha(Image.fromarray((a * 255).astype(np.uint8)))
        return im

    def crease(over, under_alpha, cx_, cy_, r):
        lay = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
        ImageDraw.Draw(lay).ellipse((cx_ - r * 1.05, cy_ - r * 1.0 + 0.10 * r, cx_ + r * 1.05, cy_ + r * 1.0 + 0.10 * r),
                                    fill=(30, 40, 90, 110))
        lay = lay.filter(ImageFilter.GaussianBlur(0.10 * r))
        lay.putalpha(Image.fromarray(np.minimum(np.asarray(lay.getchannel("A")), under_alpha)))
        return Image.alpha_composite(over, lay)

    out = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    sh = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))                    # contact shadow
    ImageDraw.Draw(sh).ellipse((cxm - 1.35 * r1, ground - 0.16 * r1, cxm + 1.75 * r1, ground + 0.20 * r1), fill=(20, 24, 50, 120))
    out = Image.alpha_composite(out, sh.filter(ImageFilter.GaussianBlur(0.10 * r1)))

    b1, b2, b3 = ball(cxm, y1, r1), ball(cxm, y2, r2), ball(cxm, y3, r3)
    out = Image.alpha_composite(out, b1)
    out = crease(out, np.asarray(b1.getchannel("A")), cxm, y2, r2)
    out = Image.alpha_composite(out, b2)
    out = crease(out, np.asarray(b2.getchannel("A")), cxm, y3, r3)
    out = Image.alpha_composite(out, b3)

    d = ImageDraw.Draw(out)
    coal, wood = (28, 30, 42, 255), (98, 66, 44, 255)
    lw = max(2, int(0.11 * u))

    def arm(x0, y0, x1, y1, branches):
        d.line((x0, y0, x1, y1), fill=wood, width=lw)
        for t_, dx_, dy_ in branches:
            bx, by = x0 + (x1 - x0) * t_, y0 + (y1 - y0) * t_
            d.line((bx, by, bx + dx_, by + dy_), fill=wood, width=max(2, lw - 1))

    arm(cxm - 0.82 * r2, y2 - 0.12 * r2, cxm - 0.82 * r2 - 1.15 * u, y2 - 0.62 * u,
        [(0.55, -0.28 * u, -0.30 * u), (0.80, -0.22 * u, 0.12 * u)])
    arm(cxm + 0.82 * r2, y2 - 0.12 * r2, cxm + 0.82 * r2 + 0.95 * u, y2 - 0.95 * u,
        [(0.55, 0.30 * u, -0.22 * u), (0.82, 0.05 * u, -0.34 * u)])

    for k_ in (-0.38, 0.0, 0.38):                                     # coal buttons
        rb = 0.075 * r2
        bx, by = cxm - 0.06 * r2, y2 + k_ * r2
        d.ellipse((bx - rb, by - rb, bx + rb, by + rb), fill=coal)

    # scarf: wrap around the neck + a tail on the right
    red, red_l = (205, 48, 62, 255), (240, 120, 120, 255)
    ny = y3 + 0.78 * r3
    d.arc((cxm - 1.12 * r3, ny - 0.55 * r3, cxm + 1.12 * r3, ny + 0.55 * r3), 8, 172, fill=red, width=int(0.42 * r3))
    d.arc((cxm - 1.12 * r3, ny - 0.40 * r3, cxm + 1.12 * r3, ny + 0.70 * r3), 20, 160, fill=red_l, width=max(2, int(0.07 * r3)))
    tx0 = cxm + 0.78 * r3
    d.polygon([(tx0, ny + 0.20 * r3), (tx0 + 0.42 * r3, ny + 0.10 * r3), (tx0 + 0.55 * r3, ny + 1.15 * r3), (tx0 + 0.10 * r3, ny + 1.25 * r3)], fill=red)
    d.line((tx0 + 0.12 * r3, ny + 0.75 * r3, tx0 + 0.50 * r3, ny + 0.68 * r3), fill=red_l, width=max(2, int(0.07 * r3)))

    # face (looking left): eyes, carrot nose, smile
    for ex in (-0.50, -0.06):
        re = 0.085 * r3
        ex_, ey_ = cxm + ex * r3, y3 - 0.20 * r3
        d.ellipse((ex_ - re, ey_ - re, ex_ + re, ey_ + re), fill=coal)
    nx, ny0 = cxm - 0.26 * r3, y3 + 0.04 * r3
    d.polygon([(nx, ny0 - 0.09 * r3), (nx, ny0 + 0.13 * r3), (nx - 0.78 * r3, ny0 + 0.16 * r3)], fill=(240, 118, 48, 255))
    d.polygon([(nx, ny0 + 0.02 * r3), (nx, ny0 + 0.13 * r3), (nx - 0.78 * r3, ny0 + 0.16 * r3)], fill=(205, 84, 34, 255))
    for i in range(5):
        mx_ = cxm - 0.62 * r3 + i * 0.20 * r3
        my_ = y3 + 0.42 * r3 + 0.13 * r3 * (1 - ((i - 2) / 2) ** 2)
        rm = 0.05 * r3
        d.ellipse((mx_ - rm, my_ - rm, mx_ + rm, my_ + rm), fill=coal)

    # top hat
    hat_y = y3 - 0.80 * r3
    hat_c, hat_l = (30, 32, 48, 255), (74, 78, 108, 255)
    d.ellipse((cxm - 0.85 * r3, hat_y - 0.10 * r3, cxm + 0.85 * r3, hat_y + 0.16 * r3), fill=hat_c)
    d.rectangle((cxm - 0.52 * r3, hat_y - 0.95 * r3, cxm + 0.52 * r3, hat_y), fill=hat_c)
    d.ellipse((cxm - 0.52 * r3, hat_y - 1.05 * r3, cxm + 0.52 * r3, hat_y - 0.85 * r3), fill=(44, 47, 68, 255))
    d.rectangle((cxm - 0.52 * r3, hat_y - 0.28 * r3, cxm + 0.52 * r3, hat_y - 0.08 * r3), fill=(150, 40, 70, 255))
    d.rectangle((cxm + 0.34 * r3, hat_y - 0.92 * r3, cxm + 0.48 * r3, hat_y - 0.30 * r3), fill=hat_l)

    return out.resize((cw // S, ch // S), Image.LANCZOS)


def build_foreground(w, h):
    """Snowy ground, igloo (left) and snowman (right) as an RGBA layer drawn over the aurora."""
    ys = np.arange(h, dtype=np.float32)[:, None]
    top = np.array([150, 160, 205], np.float32)
    bot = np.array([44, 50, 88], np.float32)
    gy = np.array([ground_y(x, w, h) for x in range(w)], np.float32)[None, :]
    t = np.clip((ys - gy) / (h - gy.min()), 0, 1)[..., None]
    col = top + (bot - top) * np.clip(t * 2.2, 0, 1)
    alpha = np.clip((ys - gy) * 0.8 + 0.5, 0, 1)
    fg = Image.fromarray(col.astype(np.uint8)).convert("RGBA")
    fg.putalpha(Image.fromarray((alpha * 255).astype(np.uint8)))

    rim = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(rim).line([(x, ground_y(x, w, h) + 1) for x in range(0, w + 4, 4)],
                             fill=(255, 190, 150, 150), width=2)
    fg = Image.alpha_composite(fg, rim.filter(ImageFilter.GaussianBlur(1.5)))

    if IGLOO:
        R = int(w * 0.085)                            # dome ~218 px wide, ~136 px tall at 1280x720
        ig = draw_igloo(R)
        ix = int(w * 0.02)
        base_x = ix + int(1.45 * R)
        iy = int(ground_y(base_x, w, h) + 4 - (ig.height - 0.60 * R))
        fg.alpha_composite(ig, (ix, iy))
    if SNOWMAN:
        sm = draw_snowman(int(h * 0.185))             # ~133 px tall: a little closer to camera than the igloo
        sx = int(w * 0.865 - sm.width / 2)
        u_px = int(h * 0.185) / 4.75
        sy = int(ground_y(w * 0.865, w, h) + 14 - (sm.height - 0.65 * u_px))
        fg.alpha_composite(sm, (sx, sy))
    return fg


# ---------------- AURORA ----------------
AW, AH = 320, 180
_U = np.linspace(0, 1, AW, dtype=np.float32)[None, :]
_V = np.linspace(0, 1, AH, dtype=np.float32)[:, None]
_RIBBONS = [  # base height, wave amplitude, phase, strength
    (0.40, 1.00, 0.0, 1.00),
    (0.29, 0.85, 2.1, 0.70),
    (0.50, 0.70, 4.0, 0.45),
]
_GREEN = np.array([0.30, 1.00, 0.50], np.float32)
_TEAL = np.array([0.15, 0.80, 0.78], np.float32)
_PURPLE = np.array([0.66, 0.30, 0.92], np.float32)


def aurora_layer(t, energy):
    total = np.zeros((AH, AW, 3), np.float32)
    tau = 2 * math.pi
    for base, amp, ph, strength in _RIBBONS:
        c = (base
             + 0.075 * amp * np.sin(tau * (1.1 * _U + 0.020 * t) + ph)
             + 0.035 * amp * np.sin(tau * (2.7 * _U - 0.035 * t) + ph * 1.7)
             + 0.014 * amp * np.sin(tau * (6.0 * _U + 0.070 * t) + ph * 0.6))
        d = c - _V                                    # >0 above the curtain's lower edge
        up = np.maximum(d, 0)
        # bright, slightly soft lower edge, long fade upward, faint spill below the edge
        prof = np.exp(-up / 0.13) * (1 - np.exp(-up / 0.03)) + 0.22 * np.exp(np.minimum(d, 0) / 0.035)
        # uneven vertical rays (several incommensurate frequencies + slow warp)
        warp = 1.6 * np.sin(tau * (1.7 * _U + 0.03 * t + ph)) + 0.8 * np.sin(tau * (4.3 * _U - 0.05 * t))
        r1 = 0.5 + 0.5 * np.sin(tau * (23 * _U + warp + 0.10 * t))
        r2 = 0.5 + 0.5 * np.sin(tau * (57 * _U + 0.22 * t + ph))
        r3 = 0.5 + 0.5 * np.sin(tau * (131 * _U - 0.31 * t + 2 * ph))
        ray = 0.38 + 0.62 * (0.5 * r1 + 0.3 * r2 + 0.2 * r3) ** 1.3
        rays_grow = 0.6 + 0.4 * np.clip(up / 0.25, 0, 1)      # rays become more distinct higher up
        ray = 1 - (1 - ray) * rays_grow
        env = 0.25 + 0.75 * (0.5 + 0.5 * np.sin(tau * (0.8 * _U + 0.015 * t + ph * 0.8))) ** 1.4
        inten = (prof * ray * env * strength)[..., None]
        w = np.clip(up / 0.26, 0, 1)
        lower = np.clip(w / 0.45, 0, 1)[..., None]
        upper = np.clip((w - 0.45) / 0.55, 0, 1)[..., None]
        col = (_GREEN * (1 - lower) + _TEAL * lower) * (1 - upper) + _PURPLE * upper
        total += inten * col
    gain = 1.0 + 0.55 * energy
    out = 1 - np.exp(-1.35 * gain * total)
    fade = 1 - np.clip((_V - 0.55) / 0.15, 0, 1)      # keep it in the upper sky
    return out * fade[..., None]


def screen_blend(base, aur_small):
    aur = Image.fromarray((np.clip(aur_small, 0, 1) * 255).astype(np.uint8)).resize(
        (WIDTH, HEIGHT), Image.BICUBIC)
    a = np.asarray(aur, dtype=np.float32) / 255.0 * 0.9
    return 255 - (255 - base) * (1 - a)


# ---------------- TILTED LYRIC RECTANGLE ----------------
def smooth(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def cue_alpha(t, start, end):
    return min(smooth((t - start) / FADE), smooth((end - t) / FADE))


def load_font(size):
    paths = []
    if FONT_FILE:
        paths.append(os.path.join(HERE, FONT_FILE))
    paths += ["DejaVuSans-Bold.ttf", "Arial Bold.ttf", "arialbd.ttf",
              "/usr/share/fonts/dejavu-sans-fonts/DejaVuSans-Bold.ttf",
              "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"]
    for p in paths:
        try:
            return ImageFont.truetype(p, int(size))
        except OSError:
            continue
    return ImageFont.load_default(int(size))


def build_panel(lines, sizes, tilt, S=2):
    """Frosted dark rectangle with the text on it, rotated by `tilt` degrees.
    Returns a tight RGBA image (already rotated and downsampled)."""
    fonts = [load_font(sz * S) for sz in sizes]
    dummy = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    boxes = [dummy.textbbox((0, 0), ln, font=f) for ln, f in zip(lines, fonts)]
    widths = [b[2] - b[0] for b in boxes]
    gaps = [int(sz * S * 1.22) for sz in sizes]
    block_h = sum(gaps[:-1]) + (boxes[-1][3] - boxes[-1][1])
    padx, pady = int(sizes[0] * S * 0.95), int(sizes[0] * S * 0.62)
    pw, ph = max(widths) + 2 * padx, block_h + 2 * pady
    if pw > WIDTH * 0.92 * S:                       # very long line: shrink everything
        k = WIDTH * 0.92 * S / pw
        return build_panel(lines, [int(s * k) for s in sizes], tilt, S)
    m = 46 * S
    cw, chh = pw + 2 * m, ph + 2 * m
    canvas = Image.new("RGBA", (cw, chh), (0, 0, 0, 0))

    rad = 24 * S
    shadow = Image.new("RGBA", (cw, chh), (0, 0, 0, 0))
    ImageDraw.Draw(shadow).rounded_rectangle((m, m + 10 * S, m + pw, m + ph + 10 * S), rad, fill=(0, 0, 0, 150))
    canvas = Image.alpha_composite(canvas, shadow.filter(ImageFilter.GaussianBlur(14 * S)))

    body = Image.new("RGBA", (pw, ph), (0, 0, 0, 0))
    ImageDraw.Draw(body).rounded_rectangle((0, 0, pw - 1, ph - 1), rad, fill=(12, 18, 40, 168))
    sheen = np.full((ph, pw, 4), 255, np.uint8)
    sheen[..., 3] = (np.linspace(34, 0, ph)[:, None] * np.ones((1, pw))).astype(np.uint8)
    sheen_img = Image.fromarray(sheen)
    sheen_img.putalpha(Image.fromarray(np.minimum(np.asarray(sheen_img.getchannel("A")),
                                                  np.asarray(body.getchannel("A")))))
    body = Image.alpha_composite(body, sheen_img)
    bd = ImageDraw.Draw(body)
    bd.rounded_rectangle((0, 0, pw - 1, ph - 1), rad, outline=(255, 255, 255, 105), width=2 * S)
    bd.rounded_rectangle((6 * S, 6 * S, pw - 7 * S, ph - 7 * S), rad - 5 * S,
                         outline=(110, 235, 200, 55), width=S)
    canvas.alpha_composite(body, (m, m))

    txt = Image.new("RGBA", (cw, chh), (0, 0, 0, 0))
    tsh = Image.new("RGBA", (cw, chh), (0, 0, 0, 0))
    td, tsd = ImageDraw.Draw(txt), ImageDraw.Draw(tsh)
    y = m + pady
    for ln, f, b, g in zip(lines, fonts, boxes, gaps):
        x = m + (pw - (b[2] - b[0])) / 2 - b[0]
        tsd.text((x + 2 * S, y + 3 * S - b[1]), ln, font=f, fill=(0, 0, 0, 190))
        td.text((x, y - b[1]), ln, font=f, fill=(255, 255, 255, 255))
        y += g
    canvas = Image.alpha_composite(canvas, tsh.filter(ImageFilter.GaussianBlur(3 * S)))
    canvas = Image.alpha_composite(canvas, txt)

    canvas = canvas.rotate(tilt, resample=Image.BICUBIC, expand=True)
    return canvas.resize((canvas.width // S, canvas.height // S), Image.LANCZOS)


def paste_alpha(img, layer, cx, cy, a):
    lay = layer.copy()
    lay.putalpha(lay.getchannel("A").point(lambda v: int(v * a)))
    img.alpha_composite(lay, (int(cx - lay.width / 2), int(cy - lay.height / 2)))


# ---------------- SNOW ----------------
class Snow:
    def __init__(self, n=110):
        r = random.Random(42)
        self.f = [(r.uniform(0, WIDTH), r.uniform(0, HEIGHT), r.uniform(0.3, 1.0),
                   r.uniform(0.8, 1.8), r.uniform(0, 6.28), r.uniform(0, 360), r.uniform(-40, 40))
                  for _ in range(n)]

    def draw(self, img, t):
        ov = Image.new("RGBA", img.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)
        for x0, y0, depth, freq, ph, ang, spin in self.f:
            x = (x0 + math.sin(t * freq + ph) * (12 + 25 * depth)) % WIDTH
            y = (y0 + (22 + 60 * depth) * t) % (HEIGHT + 20) - 10
            a = int(80 + 120 * depth)
            if depth <= 0.7:
                r = 1.2 + 3.0 * depth
                d.ellipse((x - r, y - r, x + r, y + r), fill=(255, 255, 255, a))
                continue
            size = 5 + 9 * depth                      # larger flakes are 6-arm crystals
            base = math.radians(ang + spin * t)
            for i in range(6):
                th = base + i * math.pi / 3
                ex, ey = x + math.cos(th) * size, y + math.sin(th) * size
                d.line((x, y, ex, ey), fill=(255, 255, 255, a), width=1)
                bx, by = x + math.cos(th) * size * 0.6, y + math.sin(th) * size * 0.6
                for side in (-0.55, 0.55):
                    d.line((bx, by, bx + math.cos(th + side) * size * 0.35,
                            by + math.sin(th + side) * size * 0.35), fill=(255, 255, 255, a), width=1)
        img.alpha_composite(ov)


# ---------------- BUILD + RENDER ----------------
def make_frame_factory():
    lyric_path = os.path.join(HERE, LYRICS_FILE)
    ext_texts = load_lyrics(lyric_path) if os.path.exists(lyric_path) else None

    sky = build_sky(WIDTH, HEIGHT)
    fg = build_foreground(WIDTH, HEIGHT)
    snow = Snow() if SNOW else None
    panels = []
    for i, (s, e, default_lines) in enumerate(CUES):
        lines = ext_texts[i] if (ext_texts and i < len(ext_texts) and ext_texts[i]) else default_lines
        if UPPERCASE:
            lines = [ln.upper() for ln in lines]
        panels.append((s, e, build_panel(lines, [FONT_SIZE] * len(lines), TILT_DEG)) if lines else None)
    title = build_panel([TITLE_TEXT, TITLE_SUB], [int(HEIGHT * 0.12), int(HEIGHT * 0.055)], TILT_DEG)
    cy = HEIGHT * 0.47

    def make_frame(t):
        e = energy_at(t)
        base = screen_blend(sky, aurora_layer(t, e)) if AURORA else sky
        img = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8)).convert("RGBA")
        img.alpha_composite(fg)
        if snow:
            snow.draw(img, t)
        if t < INTRO_END:
            a = cue_alpha(t, 0.4, INTRO_END - 0.2)
            if a > 0:
                paste_alpha(img, title, WIDTH / 2, cy, a)
        for item in panels:
            if item is None:
                continue
            s, en, lay = item
            if s - 0.01 <= t <= en + 0.01:
                a = cue_alpha(t, s, en)
                if a > 0:
                    paste_alpha(img, lay, WIDTH / 2, cy, a)
        return np.asarray(img.convert("RGB"))

    return make_frame


def find_audio():
    if AUDIO_FILE:
        return os.path.join(HERE, AUDIO_FILE)
    cands = []
    for ext in ("*.mp3", "*.wav", "*.m4a", "*.ogg", "*.flac", "*.mp4"):
        cands += glob.glob(os.path.join(HERE, ext))
    cands = [c for c in cands if os.path.basename(c) != OUTPUT_FILE]
    if not cands:
        raise SystemExit("No audio file found next to the script.")
    pref = [c for c in cands if "7clouds" in c.lower()]
    return (pref or cands)[0]


def compute_energy(audio, duration):
    sr = 22050
    s = audio.to_soundarray(fps=sr)
    mono = s.mean(axis=1) if s.ndim == 2 else s
    hop = sr // FPS
    n = int(duration * FPS) + 2
    mono = np.pad(mono, (0, max(0, n * hop - len(mono))))[:n * hop].reshape(n, hop)
    rms = np.sqrt((mono ** 2).mean(axis=1))
    rms = np.clip(rms / (np.percentile(rms, 98) + 1e-9), 0, 1)
    out, acc = np.zeros_like(rms), 0.0
    for i, v in enumerate(rms):
        acc = acc * 0.88 + float(v) * 0.12          # slow, gentle aurora breathing
        out[i] = acc
    return out


if __name__ == "__main__":
    if "--preview" in sys.argv:
        tp = float(sys.argv[sys.argv.index("--preview") + 1])
        Image.fromarray(make_frame_factory()(tp)).save("preview.png")
        print("Saved preview.png for t =", tp)
        sys.exit(0)

    from moviepy import VideoClip, AudioFileClip
    audio_path = find_audio()
    print("Using audio:", os.path.basename(audio_path))
    audio = AudioFileClip(audio_path)
    duration = float(audio.duration)
    print("Analyzing audio...")
    ENERGY = compute_energy(audio, duration)
    make_frame = make_frame_factory()
    print(f"Rendering {duration:.1f}s at {WIDTH}x{HEIGHT}, {FPS} FPS...")
    video = VideoClip(make_frame, duration=duration).with_audio(audio)
    video.write_videofile(OUTPUT_FILE, fps=FPS, codec="libx264", audio_codec="aac", threads=4)
    print("Done! Saved to", OUTPUT_FILE)