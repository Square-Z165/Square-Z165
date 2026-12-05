"""Render the animated seasonal section banners used by README.md.

Usage:  python scripts/generate_banners.py
Output: Assets/banners/<season>/<section>.gif  (4 seasons x 3 sections)

Every animation is a seamless loop: anything that moves does a whole number
of cycles over the loop, so the last frame flows straight into the first.
Requires Pillow.
"""
import math
import os
import random
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "Assets", "banners")

W, H = 1200, 166          # shown at ~830px wide on GitHub, so it stays sharp
FRAMES, MS = 48, 80       # 3.84 s loop
KEY = (255, 0, 255)       # becomes the transparent colour outside the card

CARD = (22, 27, 34)
TEXT = (240, 246, 252)

SECTIONS = {
    "about": ("About Me", "// whoami"),
    "stack": ("Tech Stack & Tools", "// what I build with"),
    "contact": ("Let's Connect", "// say hi, I'm not that cold"),
}

SEASONS = {
    "spring": {"a": (244, 143, 177), "b": (129, 199, 132), "tag": "spring edition"},
    "summer": {"a": (255, 183, 77), "b": (255, 112, 67), "tag": "summer edition"},
    "autumn": {"a": (255, 138, 61), "b": (191, 54, 12), "tag": "autumn edition"},
    "winter": {"a": (79, 195, 247), "b": (149, 117, 205), "tag": "winter edition"},
}


def font(names, size):
    dirs = ["C:/Windows/Fonts", "/usr/share/fonts/truetype/dejavu", "/Library/Fonts"]
    for n in names:
        for d in dirs:
            p = os.path.join(d, n)
            if os.path.exists(p):
                return ImageFont.truetype(p, size)
    return ImageFont.load_default(size)


F_TITLE = font(["segoeuib.ttf", "DejaVuSans-Bold.ttf"], 54)
F_SUB = font(["CascadiaMono.ttf", "consola.ttf", "DejaVuSansMono.ttf"], 22)
F_TAG = font(["CascadiaMono.ttf", "consola.ttf", "DejaVuSansMono.ttf"], 17)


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


# ---------- particles ----------

def make_particles(season, rng):
    ps = []
    if season == "summer":   # fireflies drifting in small loops and blinking
        for _ in range(26):
            ps.append(dict(x=rng.uniform(0.05, 0.8), y=rng.uniform(0.15, 0.85),
                           amp=rng.uniform(6, 18), m=rng.choice([1, 1, 2]),
                           ph=rng.random(), blink=rng.choice([1, 2, 3]), r=rng.uniform(1.6, 3.4)))
        return ps
    count = {"winter": 46, "spring": 22, "autumn": 14}[season]
    for _ in range(count):
        ps.append(dict(x=rng.random(), y=rng.random(), fall=rng.choice([1, 1, 2]),
                       drift=rng.choice([0, 1]) if season != "winter" else 0,
                       sway=rng.uniform(4, 14), m=rng.choice([1, 2]), ph=rng.random(),
                       spin=rng.choice([-1, 1]), size=rng.uniform(0.6, 1.0),
                       kind=rng.random(), col=rng.random()))
    return ps


def draw_particles(layer, season, ps, t, pal):
    d = ImageDraw.Draw(layer)
    a, b = pal["a"], pal["b"]
    tau = 2 * math.pi
    if season == "summer":
        for p in ps:
            x = p["x"] * W + p["amp"] * math.sin(tau * (p["m"] * t + p["ph"]))
            y = p["y"] * H + p["amp"] * 0.6 * math.cos(tau * (p["m"] * t + p["ph"]))
            lum = 0.5 + 0.5 * math.sin(tau * (p["blink"] * t + p["ph"]))
            c = lerp((255, 241, 118), a, 0.3) + (int(60 + 195 * lum),)
            r = p["r"] * (0.7 + 0.5 * lum)
            d.ellipse([x - r, y - r, x + r, y + r], fill=c)
        return
    span = H + 60
    for p in ps:
        y = (p["y"] + p["fall"] * t) % 1 * span - 30
        x = ((p["x"] + p["drift"] * t) % 1) * (W + 60) - 30
        x += p["sway"] * math.sin(tau * (p["m"] * t + p["ph"]))
        ang = p["spin"] * tau * t * p["m"]
        if season == "winter":
            if p["kind"] < 0.18:
                draw_snowflake(d, x, y, 7 * p["size"], ang / 3, lerp(a, (255, 255, 255), 0.4) + (200,), 2)
            else:
                r = 1.2 + 2.2 * p["size"]
                d.ellipse([x - r, y - r, x + r, y + r], fill=(225, 240, 255, int(120 + 110 * p["size"])))
        elif season == "spring":
            col = lerp((255, 214, 228), a, p["col"] * 0.7) + (225,)
            draw_petal(d, x, y, 7 + 4 * p["size"], ang / 2 + p["ph"] * tau, col)
        else:  # autumn
            col = lerp(a, b, p["col"]) if p["kind"] > 0.25 else (247, 196, 72)
            draw_maple(d, x, y, 8 + 5 * p["size"], ang / 2 + p["ph"] * tau, col + (230,))


def draw_icon(img, season, t, pal):
    """Big glowing seasonal emblem on the right of the card."""
    tau = 2 * math.pi
    cx, cy, r = W - 115, H // 2 - 6, 46
    a, b = pal["a"], pal["b"]
    for glow in (True, False):
        layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)
        if season == "winter":
            draw_snowflake(d, cx, cy, r, -math.pi / 2 + tau / 6 * t, a, 9 if glow else 4)
            if not glow:
                draw_snowflake(d, W - 210, 44, 16, tau / 6 * -t, b, 3)
                draw_snowflake(d, W - 232, H - 54, 10, tau / 6 * t, lerp(a, b, 0.5), 2)
        elif season == "spring":
            s = 1 + 0.05 * math.sin(tau * t)
            draw_blossom(d, cx, cy, r * 1.15 * s, tau / 5 * t, a, (255, 236, 179))
            if not glow:
                draw_blossom(d, W - 212, 46, 17, -tau / 5 * t, lerp(a, (255, 255, 255), 0.4), (255, 236, 179))
                d.ellipse([W - 240, H - 62, W - 226, H - 48], fill=b)
        elif season == "summer":
            pulse = 1 + 0.06 * math.sin(tau * 2 * t)
            draw_sun(d, cx, cy, r * pulse, tau / 12 * t, (255, 213, 79), b if glow else a)
        else:
            sway = 0.22 * math.sin(tau * t)
            draw_maple(d, cx, cy - 4, r * 1.05, sway, a, 5)
            if not glow:
                draw_maple(d, W - 214, 46, 15, -sway * 1.5 + 0.6, (247, 196, 72))
                draw_maple(d, W - 236, H - 54, 11, sway * 2 - 0.5, b)
        if glow:
            layer = layer.filter(ImageFilter.GaussianBlur(9))
            for _ in range(2):
                img.alpha_composite(layer)
        else:
            img.alpha_composite(layer)


# ---------- banner ----------

def card_mask():
    m = Image.new("L", (W, H), 0)
    ImageDraw.Draw(m).rounded_rectangle([2, 2, W - 3, H - 3], 22, fill=255)
    return m


def static_layers(season, title, sub):
    pal = SEASONS[season]
    a, b = pal["a"], pal["b"]
    bg = lerp(CARD, a, 0.035)
    base = Image.new("RGBA", (W, H), bg + (255,))
    d = ImageDraw.Draw(base)
    for x in range(48, W - 30, 24):              # dotted grid, brighter to the right
        for y in range(22, H - 20, 24):
            c = lerp(bg, a, 0.07 + 0.10 * x / W)
            d.ellipse([x - 1.2, y - 1.2, x + 1.2, y + 1.2], fill=c)
    top = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(top)
    for y in range(30, H - 34):                  # gradient accent bar
        d.line([(34, y), (40, y)], fill=lerp(a, b, (y - 30) / (H - 64)))
    for x in range(34, W - 34):                  # fading underline
        t = (x - 34) / (W - 68)
        d.line([(x, H - 26), (x, H - 25)], fill=lerp(a, b, t) + (int(255 * (1 - t) ** 1.5),))
    d.text((66, 32), sub, font=F_SUB, fill=a)
    d.text((64, 60), title, font=F_TITLE, fill=TEXT)
    tw = d.textlength(pal["tag"], font=F_TAG)
    d.text((W - 300 - tw, 26), pal["tag"], font=F_TAG, fill=lerp(bg, a, 0.55))
    return base, top


def render(season, section):
    title, sub = SECTIONS[section]
    pal = SEASONS[season]
    rng = random.Random(f"{season}-{section}")
    ps = make_particles(season, rng)
    base, top = static_layers(season, title, sub)
    mask = card_mask()
    border = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(border).rounded_rectangle([2, 2, W - 3, H - 3], 22,
                                             outline=lerp((48, 54, 61), pal["a"], 0.25), width=2)
    frames = []
    for f in range(FRAMES):
        t = f / FRAMES
        img = base.copy()
        parts = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        draw_particles(parts, season, ps, t, pal)
        if season == "summer":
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
    for season in SEASONS:
        for section in SECTIONS:
            p = render(season, section)
            print(f"{os.path.relpath(p, ROOT)}  {os.path.getsize(p) / 1024:.0f} KB")
