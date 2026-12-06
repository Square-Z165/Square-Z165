"""Render the animated seasonal and holiday banners used by README.md.

Usage:  python scripts/generate_banners.py                 # every theme
        python scripts/generate_banners.py christmas tet   # only these themes
Output: Assets/banners/<theme>/hero.gif            (the name header)
        Assets/banners/<theme>/<section>.gif       (3 section banners)
        Assets/banners/<theme>/ribbon.gif          (pixel-art greeting ribbon)

Every animation is a seamless loop: anything that moves does a whole number
of cycles over the loop, so the last frame flows straight into the first.
Requires Pillow.
"""
import math
import os
import random
import sys
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "Assets", "banners")

W = 1200                  # shown at ~830px wide on GitHub, so it stays sharp
SECTION_H, HERO_H = 112, 200
H = SECTION_H             # height of the banner being rendered; render() sets it
FRAMES, MS = 48, 80       # 3.84 s loop
KEY = (255, 0, 255)       # becomes the transparent colour outside the card

CARD = (22, 27, 34)
TEXT = (240, 246, 252)

SECTIONS = {
    "about": ("About Me", "// whoami"),
    "stack": ("Tech Stack & Tools", "// what I build with"),
    "contact": ("Let's Connect", "// say hi, I'm not that cold"),
}

# Seasons show an everyday "Have a nice day!" ribbon; "ribbon_a" is the ribbon's own colour
# (spring pink, summer yellow, autumn orange, winter blue).
SEASONS = {
    "spring": {"a": (244, 143, 177), "b": (129, 199, 132), "tag": "spring edition",
               "ribbon": "Have a nice day!", "ribbon_a": (244, 143, 177)},
    "summer": {"a": (255, 183, 77), "b": (255, 112, 67), "tag": "summer edition",
               "ribbon": "Have a nice day!", "ribbon_a": (255, 214, 0)},
    "autumn": {"a": (255, 138, 61), "b": (191, 54, 12), "tag": "autumn edition",
               "ribbon": "Have a nice day!", "ribbon_a": (255, 138, 61)},
    "winter": {"a": (79, 195, 247), "b": (149, 117, 205), "tag": "winter edition",
               "ribbon": "Have a nice day!", "ribbon_a": (66, 165, 245)},
}

# Holidays reuse the same layouts with their own colours, particles and emblems.
# "ribbon" is the greeting shown on the pixel-art ribbon above the header.
HOLIDAYS = {
    "christmas": {"a": (239, 83, 80), "b": (102, 187, 106), "tag": "christmas edition",
                  "ribbon": "Merry Christmas!"},
    "newyear": {"a": (255, 209, 102), "b": (179, 136, 255), "tag": "new year edition",
                "ribbon": "Happy New Year!"},
    "tet": {"a": (244, 67, 54), "b": (255, 202, 40), "tag": "lunar new year edition",
            "ribbon": "Chúc Mừng Năm Mới!"},
    "womensday": {"a": (240, 98, 146), "b": (186, 104, 200), "tag": "women's day edition",
                  "ribbon": "Happy Women's Day!"},
    "halloween": {"a": (255, 145, 0), "b": (171, 71, 188), "tag": "halloween edition",
                  "ribbon": "Happy Halloween!"},
    "midautumn": {"a": (255, 213, 79), "b": (121, 134, 203), "tag": "mid-autumn edition",
                  "ribbon": "Vui Tết Trung Thu!"},
    "teachersday": {"a": (129, 199, 132), "b": (255, 202, 40), "tag": "teachers' day edition",
                    "ribbon": "Happy Teachers' Day!"},
}
THEMES = {**SEASONS, **HOLIDAYS}
TWINKLE = {"summer", "midautumn", "teachersday"}   # particles that hover and blink instead of falling


def font(names, size):
    dirs = ["C:/Windows/Fonts", "/usr/share/fonts/truetype/dejavu", "/Library/Fonts"]
    for n in names:
        for d in dirs:
            p = os.path.join(d, n)
            if os.path.exists(p):
                return ImageFont.truetype(p, size)
    return ImageFont.load_default(size)


F_TITLE = font(["segoeuib.ttf", "DejaVuSans-Bold.ttf"], 40)
F_SUB = font(["CascadiaMono.ttf", "consola.ttf", "DejaVuSansMono.ttf"], 17)
F_TAG = font(["CascadiaMono.ttf", "consola.ttf", "DejaVuSansMono.ttf"], 14)
F_HERO_NAME = font(["segoeuib.ttf", "DejaVuSans-Bold.ttf"], 64)
F_HERO_SUB = font(["CascadiaMono.ttf", "consola.ttf", "DejaVuSansMono.ttf"], 19)
F_HERO_AKA = font(["segoeui.ttf", "DejaVuSans.ttf"], 26)
F_HERO_ALIAS = font(["segoeuib.ttf", "DejaVuSans-Bold.ttf"], 30)

HERO = {"hello": "// hello world, I'm", "name": "Nguyen Vu Hoang", "alias": "CosX"}


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def rot(pts, ang, cx, cy, s):
    c, si = math.cos(ang), math.sin(ang)
    return [(cx + s * (x * c - y * si), cy + s * (x * si + y * c)) for x, y in pts]


# ---------- shapes (unit-sized, drawn around a centre) ----------

def draw_snowflake(d, cx, cy, r, ang, color, w):
    for k in range(6):
        a = ang + math.pi / 3 * k
        d.line([(cx, cy), (cx + r * math.cos(a), cy + r * math.sin(a))], fill=color, width=w)
        for f in (0.45, 0.72):
            bx, by = cx + r * f * math.cos(a), cy + r * f * math.sin(a)
            for s in (-1, 1):
                b = a + s * math.pi / 4
                l = r * 0.28 * (1.1 - f * 0.5)
                d.line([(bx, by), (bx + l * math.cos(b), by + l * math.sin(b))], fill=color, width=w)


PETAL = [(math.sin(t) * 0.55 * (1 - 0.25 * math.cos(t)), -math.cos(t))
         for t in [i / 24 * 2 * math.pi for i in range(24)]]
PETAL = [(x, y) for x, y in PETAL]
PETAL[0] = (0, -0.75)  # the little notch at the tip of a sakura petal


def draw_petal(d, cx, cy, r, ang, color):
    d.polygon(rot(PETAL, ang, cx, cy, r), fill=color)


def draw_blossom(d, cx, cy, r, ang, petal, centre):
    for k in range(5):
        a = ang + 2 * math.pi / 5 * k
        px, py = cx + r * 0.5 * math.sin(a), cy - r * 0.5 * math.cos(a)
        d.polygon(rot(PETAL, a, px, py, r * 0.55), fill=petal)
    d.ellipse([cx - r * 0.18, cy - r * 0.18, cx + r * 0.18, cy + r * 0.18], fill=centre)


MAPLE = [(0, -1), (0.15, -0.6), (0.45, -0.75), (0.38, -0.35), (0.85, -0.45), (0.7, -0.15),
         (0.95, 0.05), (0.5, 0.15), (0.55, 0.45), (0.1, 0.3), (0.06, 0.7), (-0.06, 0.7),
         (-0.1, 0.3), (-0.55, 0.45), (-0.5, 0.15), (-0.95, 0.05), (-0.7, -0.15),
         (-0.85, -0.45), (-0.38, -0.35), (-0.45, -0.75), (-0.15, -0.6)]


def draw_maple(d, cx, cy, r, ang, color, stem_w=2):
    d.polygon(rot(MAPLE, ang, cx, cy, r), fill=color)
    s = rot([(0, 0.2), (0, 1.05)], ang, cx, cy, r)
    d.line(s, fill=color, width=stem_w)


def draw_sun(d, cx, cy, r, ang, core, ray):
    for k in range(12):
        a = ang + math.pi / 6 * k
        w = 0.13
        pts = [(cx + r * 0.72 * math.cos(a - w), cy + r * 0.72 * math.sin(a - w)),
               (cx + r * 1.12 * math.cos(a), cy + r * 1.12 * math.sin(a)),
               (cx + r * 0.72 * math.cos(a + w), cy + r * 0.72 * math.sin(a + w))]
        d.polygon(pts, fill=ray)
    d.ellipse([cx - r * 0.58, cy - r * 0.58, cx + r * 0.58, cy + r * 0.58], fill=core)


HEART = [(16 * math.sin(t) ** 3 / 17,
          -(13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)) / 17)
         for t in [i / 40 * 2 * math.pi for i in range(40)]]


def draw_heart(d, cx, cy, r, ang, color):
    d.polygon(rot(HEART, ang, cx, cy, r), fill=color)


def star_pts(n=5, inner=0.45):
    return [((1 if i % 2 == 0 else inner) * math.sin(math.pi * i / n),
             -(1 if i % 2 == 0 else inner) * math.cos(math.pi * i / n)) for i in range(2 * n)]


STAR = star_pts()
SPARK = star_pts(4, 0.3)


def draw_star(d, cx, cy, r, ang, color, shape=STAR):
    d.polygon(rot(shape, ang, cx, cy, r), fill=color)


def draw_tree(d, cx, cy, r, t, a, glow):
    """Christmas tree: three tiers, a twinkling star and blinking lights."""
    green, dark = (67, 160, 71), (46, 125, 50)
    d.rectangle([cx - r * 0.12, cy + r * 0.72, cx + r * 0.12, cy + r * 1.0], fill=(121, 85, 72))
    for i, (top, bot, half) in enumerate([(-0.75, -0.05, 0.5), (-0.4, 0.4, 0.7), (-0.05, 0.8, 0.9)]):
        d.polygon([(cx, cy + top * r), (cx + half * r, cy + bot * r), (cx - half * r, cy + bot * r)],
                  fill=green if i % 2 == 0 else dark)
    s = 1 + 0.25 * math.sin(2 * math.pi * 2 * t)
    draw_star(d, cx, cy - 0.85 * r, 0.22 * r * s, 0, (255, 213, 79))
    if not glow:
        lights = [(-0.2, -0.25), (0.25, -0.1), (-0.35, 0.25), (0.1, 0.3), (0.45, 0.55), (-0.5, 0.65), (0, 0.6)]
        cols = [(255, 82, 82), (255, 213, 79), (79, 195, 247), (255, 255, 255)]
        for i, (lx, ly) in enumerate(lights):
            on = math.sin(2 * math.pi * (2 * t + i / 3.5)) > -0.2
            c = cols[i % 4] if on else lerp(cols[i % 4], dark, 0.7)
            rr = r * 0.065
            d.ellipse([cx + lx * r - rr, cy + ly * r - rr, cx + lx * r + rr, cy + ly * r + rr], fill=c)


def draw_gift(d, cx, cy, r, color, ribbon):
    d.rectangle([cx - r, cy - r * 0.7, cx + r, cy + r], fill=color)
    d.rectangle([cx - r * 1.1, cy - r * 0.9, cx + r * 1.1, cy - r * 0.45], fill=color)
    d.rectangle([cx - r * 0.18, cy - r * 0.9, cx + r * 0.18, cy + r], fill=ribbon)
    d.ellipse([cx - r * 0.7, cy - r * 1.4, cx - r * 0.05, cy - r * 0.85], outline=ribbon, width=max(2, int(r * 0.2)))
    d.ellipse([cx + r * 0.05, cy - r * 1.4, cx + r * 0.7, cy - r * 0.85], outline=ribbon, width=max(2, int(r * 0.2)))


def draw_firework(d, cx, cy, r, t, cols):
    """Two bursts, half a loop apart, each expanding and fading once per loop."""
    for burst in range(2):
        ph = (t + burst * 0.5) % 1
        rad = r * (0.25 + 0.95 * ph)
        alpha = int(255 * (1 - ph) ** 0.8)
        col = cols[burst % len(cols)]
        n = 14
        for i in range(n):
            ang = 2 * math.pi * i / n + burst * 0.22
            x1, y1 = cx + rad * 0.55 * math.cos(ang), cy + rad * 0.55 * math.sin(ang)
            x2, y2 = cx + rad * math.cos(ang), cy + rad * math.sin(ang)
            d.line([(x1, y1), (x2, y2)], fill=col + (alpha,), width=max(2, int(r * 0.07)))
            d.ellipse([x2 - r * 0.05, y2 - r * 0.05, x2 + r * 0.05, y2 + r * 0.05], fill=col + (alpha,))


def draw_lantern(d, cx, cy, r, sway, body, gold):
    """Red Tet lantern hanging from a string, swinging by `sway` (radians)."""
    top = (cx, cy - r * 1.05)
    def p(x, y):            # rotate a point around the hanging point
        c, s = math.cos(sway), math.sin(sway)
        dx, dy = x * r, (y + 1.05) * r
        return (top[0] + dx * c - dy * s, top[1] + dx * s + dy * c)
    d.line([top, p(0, -0.65)], fill=gold, width=max(2, int(r * 0.06)))
    bx, by = p(0, 0)
    d.ellipse([bx - r * 0.72, by - r * 0.6, bx + r * 0.72, by + r * 0.6], fill=body)
    for k in (-0.4, 0, 0.4):                                   # ribs
        d.line([p(k * 0.9, -0.55), p(k * 1.25, 0), p(k * 0.9, 0.55)], fill=lerp(body, (0, 0, 0), 0.25),
               width=max(1, int(r * 0.05)))
    for y in (-0.62, 0.62):                                    # gold caps
        cx2, cy2 = p(0, y)
        d.rectangle([cx2 - r * 0.34, cy2 - r * 0.09, cx2 + r * 0.34, cy2 + r * 0.09], fill=gold)
    for k in (-0.12, 0, 0.12):                                 # tassel
        d.line([p(k * 0.5, 0.7), p(k, 1.15)], fill=gold, width=max(1, int(r * 0.05)))


def draw_pumpkin(d, cx, cy, r, t, glow):
    orange, dark = (255, 138, 0), (230, 101, 0)
    d.rectangle([cx - r * 0.08, cy - r * 0.95, cx + r * 0.1, cy - r * 0.6], fill=(104, 159, 56))
    for dx, w, c in [(-0.45, 0.5, dark), (0.45, 0.5, dark), (-0.2, 0.5, orange), (0.2, 0.5, orange), (0, 0.42, orange)]:
        d.ellipse([cx + (dx - w) * r, cy - 0.7 * r, cx + (dx + w) * r, cy + 0.75 * r], fill=c)
    flick = 0.75 + 0.25 * math.sin(2 * math.pi * 3 * t) * math.sin(2 * math.pi * 2 * t + 1)
    face = lerp((120, 60, 0), (255, 235, 59), flick)
    d.polygon([(cx - 0.42 * r, cy - 0.05 * r), (cx - 0.2 * r, cy - 0.05 * r), (cx - 0.31 * r, cy - 0.3 * r)], fill=face)
    d.polygon([(cx + 0.2 * r, cy - 0.05 * r), (cx + 0.42 * r, cy - 0.05 * r), (cx + 0.31 * r, cy - 0.3 * r)], fill=face)
    mouth = [(-0.45, 0.2), (-0.3, 0.3), (-0.15, 0.2), (0, 0.32), (0.15, 0.2), (0.3, 0.3), (0.45, 0.2),
             (0.3, 0.48), (0, 0.55), (-0.3, 0.48)]
    d.polygon([(cx + x * r, cy + y * r) for x, y in mouth], fill=face)


def draw_bat(d, cx, cy, r, flap, color):
    """flap in [-1, 1]: wings up to down."""
    w = 0.35 + 0.45 * flap
    for s in (-1, 1):
        d.polygon([(cx, cy), (cx + s * 0.4 * r, cy - w * r), (cx + s * 1.0 * r, cy - (w - 0.1) * r),
                   (cx + s * 0.85 * r, cy + 0.05 * r), (cx + s * 0.6 * r, cy - 0.05 * r),
                   (cx + s * 0.35 * r, cy + 0.15 * r)], fill=color)
    d.ellipse([cx - 0.22 * r, cy - 0.25 * r, cx + 0.22 * r, cy + 0.3 * r], fill=color)
    d.polygon([(cx - 0.18 * r, cy - 0.15 * r), (cx - 0.12 * r, cy - 0.42 * r), (cx - 0.04 * r, cy - 0.2 * r)], fill=color)
    d.polygon([(cx + 0.18 * r, cy - 0.15 * r), (cx + 0.12 * r, cy - 0.42 * r), (cx + 0.04 * r, cy - 0.2 * r)], fill=color)


def draw_moon(d, cx, cy, r, glow):
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(255, 236, 160))
    if not glow:
        for dx, dy, cr in [(-0.35, -0.25, 0.2), (0.3, 0.2, 0.26), (-0.1, 0.45, 0.13), (0.4, -0.4, 0.1)]:
            d.ellipse([cx + (dx - cr) * r, cy + (dy - cr) * r, cx + (dx + cr) * r, cy + (dy + cr) * r],
                      fill=(240, 214, 130))


def draw_book(d, cx, cy, r, t, a):
    lift = 0.06 * math.sin(2 * math.pi * t)
    for s in (-1, 1):
        d.polygon([(cx, cy - 0.45 * r), (cx + s * 0.95 * r, cy - (0.6 + lift) * r),
                   (cx + s * 0.95 * r, cy + 0.55 * r), (cx, cy + 0.7 * r)], fill=(250, 250, 245))
        for i in range(4):
            y = -0.3 + 0.22 * i
            d.line([(cx + s * 0.15 * r, cy + (y + 0.05) * r), (cx + s * 0.8 * r, cy + (y - 0.08 - lift / 2) * r)],
                   fill=(176, 190, 197), width=max(1, int(r * 0.05)))
    d.polygon([(cx - 0.95 * r, cy + 0.55 * r), (cx, cy + 0.7 * r), (cx + 0.95 * r, cy + 0.55 * r),
               (cx + 0.95 * r, cy + 0.68 * r), (cx, cy + 0.84 * r), (cx - 0.95 * r, cy + 0.68 * r)], fill=a)


# ---------- particles ----------

def make_particles(season, rng):
    ps = []
    if season in TWINKLE:    # fireflies / stars drifting in small loops and blinking
        for _ in range(20 if season == "summer" else 24):
            ps.append(dict(x=rng.uniform(0.05, 0.8), y=rng.uniform(0.15, 0.85),
                           amp=rng.uniform(5, 12), m=rng.choice([1, 1, 2]),
                           ph=rng.random(), blink=rng.choice([1, 2, 3]), r=rng.uniform(1.6, 3.4)))
        return ps
    count = {"winter": 34, "spring": 16, "autumn": 10, "christmas": 34, "newyear": 30,
             "tet": 16, "womensday": 14, "halloween": 6}[season]
    for _ in range(count):
        ps.append(dict(x=rng.random(), y=rng.random(), fall=rng.choice([1, 1, 2]),
                       drift=rng.choice([0, 1]) if season not in ("winter", "christmas") else 0,
                       sway=rng.uniform(4, 14), m=rng.choice([1, 2]), ph=rng.random(),
                       spin=rng.choice([-1, 1]), size=rng.uniform(0.6, 1.0),
                       kind=rng.random(), col=rng.random()))
    return ps


def draw_particles(layer, season, ps, t, pal):
    d = ImageDraw.Draw(layer)
    a, b = pal["a"], pal["b"]
    tau = 2 * math.pi
    if season in TWINKLE:
        for p in ps:
            x = p["x"] * W + p["amp"] * math.sin(tau * (p["m"] * t + p["ph"]))
            y = p["y"] * H + p["amp"] * 0.6 * math.cos(tau * (p["m"] * t + p["ph"]))
            lum = 0.5 + 0.5 * math.sin(tau * (p["blink"] * t + p["ph"]))
            if season == "summer":
                c = lerp((255, 241, 118), a, 0.3) + (int(60 + 195 * lum),)
                r = p["r"] * (0.7 + 0.5 * lum)
                d.ellipse([x - r, y - r, x + r, y + r], fill=c)
            else:   # four-point stars
                base = (255, 245, 200) if season == "midautumn" else lerp(b, (255, 255, 255), 0.3)
                draw_star(d, x, y, p["r"] * (1.4 + 1.4 * lum), 0, base + (int(70 + 185 * lum),), SPARK)
        return
    span = H + 60
    for p in ps:
        fall = -p["fall"] if season == "womensday" else p["fall"]     # hearts float up
        y = (p["y"] + fall * t) % 1 * span - 30
        x = ((p["x"] + p["drift"] * t) % 1) * (W + 60) - 30
        x += p["sway"] * math.sin(tau * (p["m"] * t + p["ph"]))
        ang = p["spin"] * tau * t * p["m"]
        if season in ("winter", "christmas"):
            if season == "christmas" and p["kind"] < 0.18:
                draw_snowflake(d, x, y, 7 * p["size"], ang / 3, (255, 255, 255, 210), 2)
            elif p["kind"] < 0.18:
                draw_snowflake(d, x, y, 7 * p["size"], ang / 3, lerp(a, (255, 255, 255), 0.4) + (200,), 2)
            else:
                r = 1.2 + 2.2 * p["size"]
                d.ellipse([x - r, y - r, x + r, y + r], fill=(225, 240, 255, int(120 + 110 * p["size"])))
        elif season == "spring":
            col = lerp((255, 214, 228), a, p["col"] * 0.7) + (225,)
            draw_petal(d, x, y, 7 + 4 * p["size"], ang / 2 + p["ph"] * tau, col)
        elif season == "autumn":
            col = lerp(a, b, p["col"]) if p["kind"] > 0.25 else (247, 196, 72)
            draw_maple(d, x, y, 8 + 5 * p["size"], ang / 2 + p["ph"] * tau, col + (230,))
        elif season == "newyear":       # confetti
            cols = [a, b, (79, 195, 247), (240, 98, 146), (129, 199, 132)]
            col = cols[int(p["col"] * len(cols))] + (230,)
            w = 3 + 2 * p["size"]                                  # half width
            h = max(1.0, (4 + 2 * p["size"]) * abs(math.cos(2 * ang)))  # half height: flips as it tumbles
            d.polygon([(x + u * w * math.cos(ang) - v * h * math.sin(ang),
                        y + u * w * math.sin(ang) + v * h * math.cos(ang))
                       for u, v in [(-1, -1), (1, -1), (1, 1), (-1, 1)]], fill=col)
        elif season == "tet":           # yellow apricot (mai) petals
            col = lerp((255, 235, 59), b, p["col"] * 0.6) + (230,)
            draw_petal(d, x, y, 7 + 4 * p["size"], ang / 2 + p["ph"] * tau, col)
        elif season == "womensday":
            col = lerp(a, (255, 205, 220), p["col"]) + (200,)
            draw_heart(d, x, y, 6 + 5 * p["size"], 0.3 * math.sin(tau * (t + p["ph"])), col)
        elif season == "halloween":     # bats crossing the card
            flap = math.sin(tau * (4 * t + p["ph"]))
            draw_bat(d, x, y, 9 + 6 * p["size"], flap, lerp(b, (20, 10, 30), 0.35) + (235,))


def emblems():
    """(cx, cy, radius, side) of each big emblem; side says where its small companions go."""
    if H == HERO_H:
        return [(132, H // 2, 50, 1), (W - 132, H // 2, 50, -1)]
    return [(W - 100, H // 2 - 4, 31, -1)]


def draw_icon(img, season, t, pal):
    """Big glowing seasonal emblems, each with two small companions."""
    tau = 2 * math.pi
    a, b = pal["a"], pal["b"]
    for glow in (True, False):
        layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)
        for cx, cy, r, side in emblems():
            k = r / 31                                   # companions scale with the emblem
            p1 = (cx + side * 72 * k, cy - 22 * k)
            p2 = (cx + side * 90 * k, cy + 24 * k)
            dirn = -side                                 # mirrored emblems spin the other way
            if season == "winter":
                draw_snowflake(d, cx, cy, r, -math.pi / 2 + dirn * tau / 6 * t, a, round((7 if glow else 3) * k))
                if not glow:
                    draw_snowflake(d, *p1, 11 * k, dirn * tau / 6 * -t, b, round(3 * k))
                    draw_snowflake(d, *p2, 7 * k, dirn * tau / 6 * t, lerp(a, b, 0.5), max(2, round(2 * k)))
            elif season == "spring":
                sc = 1 + 0.05 * math.sin(tau * t)
                draw_blossom(d, cx, cy, r * 1.15 * sc, dirn * tau / 5 * t, a, (255, 236, 179))
                if not glow:
                    draw_blossom(d, *p1, 12 * k, -dirn * tau / 5 * t, lerp(a, (255, 255, 255), 0.4), (255, 236, 179))
                    d.ellipse([p2[0] - 5 * k, p2[1] - 5 * k, p2[0] + 5 * k, p2[1] + 5 * k], fill=b)
            elif season == "summer":
                pulse = 1 + 0.06 * math.sin(tau * 2 * t)
                draw_sun(d, cx, cy, r * pulse, dirn * tau / 12 * t, (255, 213, 79), b if glow else a)
            elif season == "autumn":
                sway = 0.22 * math.sin(tau * t) * dirn
                draw_maple(d, cx, cy - 3 * k, r * 1.05, sway, a, round(4 * k))
                if not glow:
                    draw_maple(d, *p1, 10 * k, -sway * 1.5 + 0.6 * dirn, (247, 196, 72), round(2 * k))
                    draw_maple(d, *p2, 8 * k, sway * 2 - 0.5 * dirn, b, round(2 * k))
            elif season == "christmas":
                draw_tree(d, cx, cy, r * 1.15, t, a, glow)
                if not glow:
                    draw_gift(d, *p1, 8 * k, a, (255, 213, 79))
                    rr = 6 * k
                    d.ellipse([p2[0] - rr, p2[1] - rr, p2[0] + rr, p2[1] + rr], fill=b)
            elif season == "newyear":
                draw_firework(d, cx, cy, r * 1.2, t if dirn > 0 else (t + 0.25) % 1, [a, b])
                if not glow:
                    s1 = 1 + 0.4 * math.sin(tau * 2 * t)
                    draw_star(d, *p1, 9 * k * s1, 0, a, SPARK)
                    draw_star(d, *p2, 6 * k * (2 - s1), 0, b, SPARK)
            elif season == "tet":
                draw_lantern(d, cx, cy + 4 * k, r * 0.95, 0.18 * math.sin(tau * t) * dirn, a, b)
                if not glow:
                    draw_blossom(d, *p1, 12 * k, dirn * tau / 5 * t, (255, 213, 79), (230, 81, 0))
                    rr = 5 * k
                    d.ellipse([p2[0] - rr, p2[1] - rr, p2[0] + rr, p2[1] + rr], fill=a)
            elif season == "womensday":
                sc = 1 + 0.08 * math.sin(tau * 2 * t)
                draw_heart(d, cx, cy, r * 1.05 * sc, 0, a)
                if not glow:
                    draw_heart(d, *p1, 10 * k * (2.08 - sc), -0.3 * dirn, b)
                    draw_blossom(d, *p2, 9 * k, dirn * tau / 5 * t, (255, 205, 220), (255, 236, 179))
            elif season == "halloween":
                draw_pumpkin(d, cx, cy + 2 * k, r * 1.05, t, glow)
                if not glow:
                    draw_bat(d, p1[0], p1[1] + 3 * k * math.sin(tau * t), 11 * k,
                             math.sin(tau * 4 * t), lerp(b, (20, 10, 30), 0.2))
                    draw_star(d, *p2, 6 * k, 0, b, SPARK)
            elif season == "midautumn":
                draw_moon(d, cx, cy, r * 0.95, glow)
                if not glow:
                    sw = 0.25 * math.sin(tau * t) * dirn
                    draw_star(d, *p1, 12 * k, sw, (255, 112, 67))
                    draw_star(d, p1[0], p1[1], 6 * k, sw, (255, 213, 79))
                    draw_star(d, *p2, 5 * k * (1 + 0.4 * math.sin(tau * 2 * t)), 0, b, SPARK)
            elif season == "teachersday":
                draw_book(d, cx, cy, r * 1.05, t, a)
                if not glow:
                    draw_heart(d, *p1, 9 * k, 0.25 * dirn, (240, 98, 146))
                    draw_star(d, *p2, 7 * k * (1 + 0.35 * math.sin(tau * 2 * t)), 0, b, SPARK)
        if glow:
            layer = layer.filter(ImageFilter.GaussianBlur(7))
            for _ in range(2):
                img.alpha_composite(layer)
        else:
            img.alpha_composite(layer)


# ---------- banner ----------

def card_mask():
    m = Image.new("L", (W, H), 0)
    ImageDraw.Draw(m).rounded_rectangle([2, 2, W - 3, H - 3], 18, fill=255)
    return m


def static_layers(season, title, sub):
    pal = THEMES[season]
    a, b = pal["a"], pal["b"]
    bg = lerp(CARD, a, 0.035)
    base = Image.new("RGBA", (W, H), bg + (255,))
    d = ImageDraw.Draw(base)
    hero = H == HERO_H
    for x in range(46, W - 30, 22):              # dotted grid, brighter towards the emblems
        for y in range(17, H - 14, 22):
            glow = abs(x - W / 2) / (W / 2) if hero else x / W
            c = lerp(bg, a, 0.07 + 0.10 * glow)
            d.ellipse([x - 1.2, y - 1.2, x + 1.2, y + 1.2], fill=c)
    top = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(top)
    if hero:
        hero_text(d, pal, bg)
        return base, top
    for y in range(20, H - 24):                  # gradient accent bar
        d.line([(30, y), (35, y)], fill=lerp(a, b, (y - 20) / (H - 44)))
    for x in range(30, W - 30):                  # fading underline
        t = (x - 30) / (W - 60)
        d.line([(x, H - 16), (x, H - 15)], fill=lerp(a, b, t) + (int(255 * (1 - t) ** 1.5),))
    d.text((56, 16), sub, font=F_SUB, fill=a)
    d.text((54, 34), title, font=F_TITLE, fill=TEXT)
    tw = d.textlength(pal["tag"], font=F_TAG)
    d.text((W - 230 - tw, 17), pal["tag"], font=F_TAG, fill=lerp(bg, a, 0.55))
    return base, top


def hero_text(d, pal, bg):
    """Centred name block: hello line, big name, 'aka CosX', fading underline."""
    a, b = pal["a"], pal["b"]
    cx = W / 2
    d.text((cx, 28), HERO["hello"], font=F_HERO_SUB, fill=a, anchor="mt")
    d.text((cx, 112), HERO["name"], font=F_HERO_NAME, fill=TEXT, anchor="ms")
    aka, alias = "aka ", HERO["alias"]
    wa, wb = d.textlength(aka, font=F_HERO_AKA), d.textlength(alias, font=F_HERO_ALIAS)
    x0 = cx - (wa + wb) / 2
    d.text((x0, 152), aka, font=F_HERO_AKA, fill=lerp(TEXT, bg, 0.35), anchor="ls")
    d.text((x0 + wa, 152), alias, font=F_HERO_ALIAS, fill=a, anchor="ls")
    half = 300
    for x in range(int(cx - half), int(cx + half)):     # underline fading out from the centre
        u = abs(x - cx) / half
        col = lerp(a, b, u)
        d.line([(x, 170), (x, 171)], fill=col + (int(255 * (1 - u) ** 1.4),))


def render(season, section):
    global H
    H = HERO_H if section == "hero" else SECTION_H
    title, sub = SECTIONS.get(section, ("", ""))
    pal = THEMES[season]
    rng = random.Random(f"{season}-{section}")
    ps = make_particles(season, rng)
    base, top = static_layers(season, title, sub)
    mask = card_mask()
    border = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(border).rounded_rectangle([2, 2, W - 3, H - 3], 18,
                                             outline=lerp((48, 54, 61), pal["a"], 0.25), width=2)
    frames = []
    for f in range(FRAMES):
        t = f / FRAMES
        img = base.copy()
        parts = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        draw_particles(parts, season, ps, t, pal)
        if season in TWINKLE:
            img.alpha_composite(parts.filter(ImageFilter.GaussianBlur(4)))
        img.alpha_composite(parts)
        img.alpha_composite(top)
        draw_icon(img, season, t, pal)
        img.alpha_composite(border)
        out = Image.new("RGB", (W, H), KEY)
        out.paste(img.convert("RGB"), (0, 0), mask)
        frames.append(out)

    # one shared palette for every frame, so colours don't flicker
    sample = Image.new("RGB", (W, H * 4))
    for i, k in enumerate(range(0, FRAMES, FRAMES // 4)):
        sample.paste(frames[k], (0, H * i))
    pal_img = sample.quantize(colors=255, method=Image.Quantize.MEDIANCUT)
    q = [fr.quantize(palette=pal_img, dither=Image.Dither.NONE) for fr in frames]
    flat = pal_img.getpalette()[:255 * 3]
    key_idx = min(range(255), key=lambda i: sum((flat[i * 3 + j] - KEY[j]) ** 2 for j in range(3)))

    path = os.path.join(OUT, season, f"{section}.gif")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    q[0].save(path, save_all=True, append_images=q[1:], duration=MS, loop=0,
              transparency=key_idx, disposal=1, optimize=False)
    return path


if __name__ == "__main__":
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from ribbon import render_ribbon            # scripts/ribbon.py
    themes = sys.argv[1:] or list(THEMES)
    for theme in themes:
        if theme not in THEMES:
            sys.exit(f"unknown theme {theme!r}; pick from {', '.join(THEMES)}")
        paths = [render(theme, section) for section in ["hero", *SECTIONS]]
        paths.append(render_ribbon(theme, THEMES[theme], OUT, party=theme in HOLIDAYS))
        for p in paths:
            print(f"{os.path.relpath(p, ROOT)}  {os.path.getsize(p) / 1024:.0f} KB")
