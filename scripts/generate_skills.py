"""Render Assets/skills.gif: a pixel-art "game menu" of what I can build with and what I'm still learning.

Usage:  python scripts/generate_skills.py
Edit CAN_BUILD / LEARNING below to move a skill from one side to the other, then
run again (and update the image's alt text in README.md). Not tied to the seasons.

Everything is drawn on a small grid without anti-aliasing and scaled up, and every
motion does a whole number of cycles per loop, so the GIF repeats seamlessly.
Requires Pillow and the Windows Tahoma fonts.
"""
import math
import os
import random
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

CAN_BUILD = [("flutter", "Flutter & Dart"), ("csharp", ".NET & C#"), ("git", "Git")]
LEARNING = [("kotlin", "Kotlin & Jetpack Compose"), ("godot", "Godot"), ("sqlite", "SQLite"),
            ("figma", "Figma & Blender"), ("system", "System Design")]

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "Assets", "skills.gif")
W, H, SCALE = 320, 150, 4
FRAMES, MS = 80, 80                 # 6.4 s loop
KEY = (255, 0, 255)                 # transparent corners
INK, NIGHT, PANEL = (16, 16, 30), (27, 30, 54), (20, 22, 40)
WHITE, DIM = (240, 242, 255), (164, 170, 200)
GREEN, AMBER = (102, 217, 130), (255, 196, 77)
GRASS, GRASS_D, HILL = (84, 168, 92), (52, 116, 74), (36, 48, 78)
YELLOW, WING, BEAK = (255, 235, 59), (255, 190, 50), (255, 145, 0)
GROUND = 136

FONT = ImageFont.truetype("C:/Windows/Fonts/tahoma.ttf", 11)
BOLD = ImageFont.truetype("C:/Windows/Fonts/tahomabd.ttf", 11)


def pen(img):
    d = ImageDraw.Draw(img)
    d.fontmode = "1"                # crisp text, no anti-aliasing
    return d


def icon(d, name, x, y):
    """An 11x11 icon with its top-left corner at (x, y)."""
    def poly(pts, c): d.polygon([(x + a, y + b) for a, b in pts], fill=c)
    def box(a, b, e, f, c): d.rectangle([x + a, y + b, x + e, y + f], fill=c)
    if name == "flutter":
        poly([(6, 0), (10, 0), (3, 7), (1, 5)], (84, 197, 248))
        poly([(6, 5), (10, 5), (7, 8), (10, 10), (6, 10), (3, 8)], (30, 136, 229))
    elif name == "csharp":
        box(1, 0, 9, 10, (124, 77, 255)); box(0, 1, 10, 9, (124, 77, 255))
        d.line([(x + 4, y + 3), (x + 2, y + 3), (x + 2, y + 7), (x + 4, y + 7)], fill=WHITE)
        for a in (6, 8): d.line([(x + a, y + 3), (x + a, y + 7)], fill=WHITE)
        for b in (4, 6): d.line([(x + 5, y + b), (x + 9, y + b)], fill=WHITE)
    elif name == "git":
        poly([(5, 0), (10, 5), (5, 10), (0, 5)], (240, 80, 50))
        d.line([(x + 5, y + 2), (x + 5, y + 8)], fill=WHITE)
        d.line([(x + 5, y + 4), (x + 7, y + 6)], fill=WHITE)
    elif name == "kotlin":
        poly([(0, 0), (10, 0), (0, 10)], (200, 80, 220))
        poly([(5, 5), (10, 10), (0, 10)], (124, 100, 255))
    elif name == "godot":
        box(1, 2, 9, 9, (71, 140, 191)); box(0, 4, 10, 7, (71, 140, 191))
        for a in (2, 5, 8): box(a, 0, a, 2, (71, 140, 191))
        for a in (2, 7): box(a, 4, a + 1, 5, WHITE)
        box(4, 8, 6, 8, WHITE)
    elif name == "sqlite":
        for b in (0, 4, 8):
            box(1, b, 9, b + 2, (66, 165, 245)); box(2, b, 4, b, (179, 224, 255))
    elif name == "figma":
        box(1, 0, 4, 3, (242, 78, 30)); box(5, 0, 8, 3, (255, 114, 98))
        box(1, 4, 4, 7, (162, 89, 255)); box(5, 4, 8, 7, (26, 188, 254)); box(1, 8, 4, 10, (10, 207, 131))
    elif name == "system":
        d.line([(x + 5, y + 2), (x + 5, y + 5)], fill=DIM)
        d.line([(x + 1, y + 8), (x + 1, y + 5), (x + 9, y + 5), (x + 9, y + 8)], fill=DIM)
        box(3, 0, 7, 3, AMBER); box(0, 7, 3, 10, GREEN); box(7, 7, 10, 10, (84, 197, 248))


def duck(img, x, step, big):
    """A rubber duck walking right; `x` is its left edge, `step` flips the feet."""
    s = 1.0 if big else 0.6
    bob = -1 if step else 0
    base = GROUND - 2 + bob
    m = Image.new("L", (W, H), 0)
    md = ImageDraw.Draw(m)
    def p(a, b): return (round(x + a * s), round(base + b * s))
    md.ellipse([p(2, -14), p(23, 0)], fill=255)                     # body
    md.polygon([p(0, -15), p(8, -10), p(4, -4)], fill=255)          # tail
    md.ellipse([p(11, -24), p(23, -11)], fill=255)                  # head
    beak = [p(22, -18), p(28, -16)]
    d = pen(img)
    fx, top = (9, 15) if step else (12, 18), GROUND - 1             # feet
    for i, a in enumerate(fx):
        px = round(x + a * s)
        lift = 1 if (i == 0) == bool(step) else 0
        d.rectangle([px, top - lift, px + (2 if big else 1), top + 1 - lift], fill=BEAK)
    d.rectangle([beak[0][0] - 1, beak[0][1] - 1, beak[1][0] + 1, beak[1][1] + 1], fill=INK)
    img.paste(INK, (0, 0), ImageChops.subtract(m.filter(ImageFilter.MaxFilter(3)), m))
    img.paste(YELLOW, (0, 0), m)
    d.rectangle(beak, fill=BEAK)
    d.ellipse([p(5, -9), p(15, -3)], fill=WING)
    ex, ey = p(18, -19)
    d.rectangle([ex, ey, ex + (1 if big else 0), ey + (2 if big else 1)], fill=INK)
    if big:
        d.point((ex, ey), fill=WHITE)


def background():
    img = Image.new("RGB", (W, H), NIGHT)
    d = pen(img)
    for cx, r in [(30, 52), (115, 40), (205, 56), (300, 46)]:
        d.ellipse([cx - r * 1.5, GROUND - r * 0.55, cx + r * 1.5, GROUND + r], fill=HILL)
    d.rectangle([0, GROUND, W, H], fill=GRASS_D)
    d.rectangle([0, GROUND, W, GROUND + 2], fill=GRASS)
    rng = random.Random(7)
    for _ in range(44):                                             # grass blades and flowers
        gx, gy = rng.randrange(4, W - 4), rng.randrange(GROUND + 5, H - 3)
        d.line([(gx, gy), (gx, gy + 1)], fill=GRASS)
    for i in range(9):
        fx, fy = 18 + i * 35 + rng.randrange(-8, 8), rng.randrange(GROUND + 6, H - 5)
        c = [(244, 143, 177), (255, 255, 255), (255, 213, 79)][i % 3]
        d.point([(fx - 1, fy), (fx + 1, fy), (fx, fy - 1), (fx, fy + 1)], fill=c)
        d.point((fx, fy), fill=AMBER if i % 3 != 2 else BEAK)
    return img


def panel(d, x0, x1, title, accent):
    d.rectangle([x0 + 1, 8, x1 - 1, 101], fill=INK)
    d.rectangle([x0, 9, x1, 100], fill=INK)
    d.rectangle([x0 + 1, 9, x1 - 1, 100], fill=accent)
    d.rectangle([x0 + 2, 24, x1 - 2, 99], fill=PANEL)
    d.text(((x0 + x1) // 2, 16), title, font=BOLD, fill=INK, anchor="mm")


def check(d, x, y, c):
    d.line([(x, y + 3), (x + 3, y + 6), (x + 8, y + 1)], fill=c)
    d.line([(x, y + 4), (x + 3, y + 7), (x + 8, y + 2)], fill=c)


STARS = [(12, 4), (60, 3), (136, 20), (136, 64), (104, 105), (190, 4), (250, 105), (316, 30), (3, 70), (40, 110),
         (170, 108), (286, 4), (316, 90), (136, 92), (220, 112)]


def frame(f, bg):
    t = f / FRAMES
    img = bg.copy()
    d = pen(img)
    for i, (sx, sy) in enumerate(STARS):                            # twinkling stars
        on = math.sin(2 * math.pi * (2 * t + i * 0.37))
        if on > -0.3:
            d.point((sx, sy), fill=WHITE if on > 0.4 else DIM)
        if on > 0.8:
            d.point([(sx - 1, sy), (sx + 1, sy), (sx, sy - 1), (sx, sy + 1)], fill=DIM)

    panel(d, 8, 130, "CAN BUILD WITH", GREEN)
    for i, (name, label) in enumerate(CAN_BUILD):                   # ticks pop one after another, twice a loop
        y = 33 + i * 22
        k = (f - i * 6) % (FRAMES // 2)
        hop = [0, 2, 3, 2, 0][k] if k < 5 else 0
        icon(d, name, 16, y - hop)
        d.text((33, y + 5), label, font=FONT, fill=WHITE, anchor="lm")
        check(d, 115, y + 1 - hop, WHITE if 0 < k < 4 else GREEN)
        if 2 <= k <= 6:
            r = k + 3
            for a, b in [(-1, -1), (1, -1), (-1, 1), (1, 1)]:
                d.point((119 + a * r, y + 5 + b * r), fill=AMBER)

    panel(d, 140, 312, "STILL LEARNING", AMBER)
    per = FRAMES // len(LEARNING)
    for i, (name, label) in enumerate(LEARNING):                    # a menu cursor visits each skill in turn
        y, k = 27 + i * 14, f - i * per
        active = 0 <= k < per
        if active:
            d.rectangle([143, y - 1, 309, y + 12], fill=(52, 52, 84))
            cx = 146 + (k // 3) % 2
            d.polygon([(cx, y + 2), (cx + 3, y + 5), (cx, y + 8)], fill=AMBER)
        icon(d, name, 153, y - ((k // 2) % 2 if active and k < 8 else 0))
        d.text((170, y + 5), label, font=FONT, fill=WHITE if active else DIM, anchor="lm")
        if active:                                                  # "loading" dots
            for n in range(min(3, k // 4)):
                d.rectangle([298 + n * 4, y + 7, 299 + n * 4, y + 8], fill=AMBER)

    x = -30 + f * 5                                                 # 80 frames x 5 px: all the way across and off
    for offset, big, phase in [(-44, False, 0), (-22, False, 1), (0, True, 0)]:
        duck(img, x + offset, (f // 2 + phase) % 2, big)
    return img


def main():
    bg = background()
    mask = Image.new("L", (W, H), 0)                                # rounded, transparent corners
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, W - 1, H - 1], radius=6, fill=255)
    frames = []
    for f in range(FRAMES):
        out = Image.new("RGB", (W, H), KEY)
        out.paste(frame(f, bg), (0, 0), mask)
        frames.append(out)
    colors = sorted({c for fr in frames for _, c in fr.getcolors(W * H)})   # exact palette: no colour drift
    assert len(colors) <= 256, len(colors)
    pal = Image.new("P", (1, 1))
    pal.putpalette([v for c in colors for v in c] + list(colors[0]) * (256 - len(colors)))
    q = [fr.quantize(palette=pal, dither=Image.Dither.NONE).resize((W * SCALE, H * SCALE), Image.NEAREST)
         for fr in frames]
    q[0].save(OUT, save_all=True, append_images=q[1:], duration=MS, loop=0,
              transparency=colors.index(KEY), disposal=1, optimize=False)
    print(f"{OUT}  {os.path.getsize(OUT) / 1024:.0f} KB  {len(colors)} colours")


if __name__ == "__main__":
    main()
