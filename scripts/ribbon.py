"""Pixel-art greeting ribbon with a transparent background (holiday greeting or "Have a nice day!").

Drawn on a small grid with no anti-aliasing, then scaled up with
nearest-neighbour so every "pixel" is a crisp square. GIF transparency is
on/off per pixel, which suits pixel art perfectly: the ribbon floats on any
background. The ribbon waves gently and sparkles twinkle around it.

Holiday ribbons are "party" ribbons: a wider canvas with a string of bunting
flags above, bobbing balloons on both sides and fireworks bursting in turn.

Used by generate_banners.py; render_ribbon() writes <out>/<theme>/ribbon.gif.
"""
import math
import os
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

GW, GH = 212, 58          # ribbon grid
PW, PH = 300, 96          # party canvas (holidays): room for bunting, balloons and fireworks
PX, PY = (PW - GW) // 2, 26   # where the ribbon sits on the party canvas
SCALE = 4                 # each grid pixel becomes 4x4 screen pixels
FRAMES, MS = 16, 110      # 1.76 s loop
KEY = (255, 0, 255)
INK = (34, 24, 44)        # outline and text colour, like a marker drawing
GOLD = (255, 214, 0)
STRING = (120, 110, 135)


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def _font(size):
    for p in ["C:/Windows/Fonts/segoeuib.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"]:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default(size)


def _shape(points, size=(GW, GH)):
    m = Image.new("L", size, 0)
    ImageDraw.Draw(m).polygon(points, fill=255)
    return m


def _paint(img, mask, color):
    """Fill `mask` with `color` and give it a 1-pixel ink outline."""
    outline = ImageChops.subtract(mask.filter(ImageFilter.MaxFilter(3)), mask)
    img.paste(INK + (255,), (0, 0), outline)
    img.paste(color + (255,), (0, 0), mask)


def _arch(x0, x1, y, lift, steps=24):
    """Points along a gently arched edge from x0 to x1 (centre raised by `lift`)."""
    return [(x0 + (x1 - x0) * i / steps, y - lift * math.sin(math.pi * i / steps)) for i in range(steps + 1)]


def ribbon_frame_base(pal, text):
    a, b = pal.get("ribbon_a", pal["a"]), pal["b"]
    band = lerp(a, (255, 255, 255), 0.55)
    tail = lerp(a, (255, 255, 255), 0.3)
    fold = lerp(a, (0, 0, 0), 0.2)
    light = lerp(band, (255, 255, 255), 0.55)

    img = Image.new("RGBA", (GW, GH), (0, 0, 0, 0))
    bx0, bx1, top, bot = 38, GW - 39, 9, 39            # front band
    # tails behind the band, each with a V notch at the outer end
    left = [(4, 19), (bx0 + 7, 19), (bx0 + 7, 47), (4, 47), (14, 33)]
    right = [(GW - 1 - x, y) for x, y in left]
    _paint(img, _shape(left), tail)
    _paint(img, _shape(right), tail)
    # folds where the band tucks under to become the tails
    _paint(img, _shape([(bx0, bot - 3), (bx0 + 7, bot - 3), (bx0 + 7, 47)]), fold)
    _paint(img, _shape([(bx1, bot - 3), (bx1 - 7, bot - 3), (bx1 - 7, 47)]), fold)
    # the band itself, arched upwards in the middle
    edge_top = _arch(bx0, bx1, top, 3)
    edge_bot = _arch(bx0, bx1, bot, 3)[::-1]
    band_mask = _shape(edge_top + edge_bot)
    _paint(img, band_mask, band)
    d = ImageDraw.Draw(img)
    d.line([(x, y + 2) for x, y in _arch(bx0 + 4, bx1 - 4, top, 3)], fill=light + (255,), width=1)
    d.line([(x, y - 2) for x, y in _arch(bx0 + 4, bx1 - 4, bot, 3)], fill=lerp(band, a, 0.5) + (255,), width=1)

    # greeting text: largest size that fits, drawn without anti-aliasing for the pixel look
    room = bx1 - bx0 - 14
    for size in range(17, 8, -1):
        f = _font(size)
        l, t_, r, b_ = d.textbbox((0, 0), text, font=f)
        if r - l <= room and b_ - t_ <= bot - top - 8:
            break
    d.fontmode = "1"
    d.text((GW / 2, (top + bot) / 2 - 2), text, font=f, fill=INK + (255,), anchor="mm")
    return img


SPARKLES = [(12, 8, 0.0), (30, 52, 0.3), (60, 3, 0.55), (104, 53, 0.15), (150, 2, 0.7),
            (180, 52, 0.45), (200, 9, 0.85), (122, 4, 0.9)]


# ---------- party decorations (holidays) ----------

def _bunting(img, t, colors):
    """A sagging string of triangle flags across the top; the tips flutter."""
    x0, x1, y0, sag = 4, PW - 5, 4, 10
    cord = lambda x: y0 + sag * math.sin(math.pi * (x - x0) / (x1 - x0))
    masks = [Image.new("L", (PW, PH), 0) for _ in colors]
    for i, x in enumerate(range(x0 + 3, x1 - 8, 12)):
        flutter = round(math.sin(2 * math.pi * (t + x / 70)))
        tip = (x + 4 + flutter, cord(x + 4) + 8)
        ImageDraw.Draw(masks[i % len(colors)]).polygon([(x, cord(x)), (x + 8, cord(x + 8)), tip], fill=255)
    for m, c in zip(masks, colors):
        _paint(img, m, c)
    ImageDraw.Draw(img).line([(x, cord(x)) for x in range(x0, x1 + 1)], fill=INK + (255,), width=1)


def _balloons(img, t, side, colors):
    """Three balloons tied together, bobbing on wavy strings, on one side of the ribbon."""
    flip = (lambda x: x) if side < 0 else (lambda x: PW - 1 - x)
    knot_to = (flip(22), PH - 3)
    d = ImageDraw.Draw(img)
    # back to front; (x, y, phase)
    for (bx, by, ph), col in zip([(20, 44, 0.0), (9, 56, 0.35), (31, 58, 0.7)], colors):
        cx = flip(bx)
        cy = by + round(1.6 * math.sin(2 * math.pi * (t + ph)))
        sx, sy = cx, cy + 8                                    # wavy string down to the knot
        pts = []
        for k in range(13):
            u = k / 12
            x = sx + (knot_to[0] - sx) * u + round(math.sin(2 * math.pi * (u * 1.5 - t)) * (1 - u))
            pts.append((x, sy + (knot_to[1] - sy) * u))
        d.line(pts, fill=STRING + (255,), width=1)
        m = Image.new("L", (PW, PH), 0)
        md = ImageDraw.Draw(m)
        md.ellipse([cx - 5, cy - 6, cx + 5, cy + 6], fill=255)
        md.polygon([(cx - 1, cy + 8), (cx + 1, cy + 8), (cx, cy + 6)], fill=255)
        _paint(img, m, col)
        shine = lerp(col, (255, 255, 255), 0.7) + (255,)
        d.point([(cx - 2, cy - 3), (cx - 3, cy - 2), (cx - 3, cy - 1)], fill=shine)


def _firework(img, f, cx, cy, colors):
    """Frame-indexed burst: rocket rises (0-2), sparks spread and fall (3-10), rest (11-15)."""
    d = ImageDraw.Draw(img)
    if f < 3:
        y = cy + 12 - 4 * f
        d.point([(cx, y)], fill=GOLD + (255,))
        d.point([(cx, y + 1), (cx, y + 2)], fill=lerp(GOLD, (255, 255, 255), 0.5) + (255,))
        return
    k = f - 3
    if k > 7:
        return
    r = 3 + round(k * 1.3)
    col = (255, 255, 255) if k < 2 else colors[0] if k < 5 else colors[1]
    rays = 16
    for i in range(rays):
        if k == 7 and i % 2:
            continue                                        # fading out
        ang = 2 * math.pi * i / rays
        drop = k * k // 10                                  # sparks sag as they fall
        d.point((round(cx + r * math.cos(ang)), round(cy + r * math.sin(ang)) + drop), fill=col + (255,))
        if 2 <= k <= 5:                                     # streaks while the burst is strong
            d.point((round(cx + (r + 1) * math.cos(ang)), round(cy + (r + 1) * math.sin(ang)) + drop),
                    fill=col + (255,))
        if 1 <= k <= 5:
            d.point((round(cx + (r - 2) * math.cos(ang)), round(cy + (r - 2) * math.sin(ang)) + drop),
                    fill=GOLD + (255,))
    if k < 2:
        d.point((cx, cy), fill=(255, 255, 255, 255))


def _party(f, t, pal):
    a, b = pal["a"], pal["b"]
    light = lerp(a, (255, 255, 255), 0.45)
    img = Image.new("RGBA", (PW, PH), (0, 0, 0, 0))
    _bunting(img, t, [a, GOLD, b, light])
    # one burst over each balloon bunch and one above each ribbon tail, taking turns
    _firework(img, f, 22, 27, [a, b])
    _firework(img, (f + 8) % FRAMES, PW - 23, 27, [b, a])
    _firework(img, (f + 4) % FRAMES, 70, 27, [GOLD, a])
    _firework(img, (f + 12) % FRAMES, PW - 71, 27, [GOLD, b])
    _balloons(img, t, -1, [b, a, GOLD])
    _balloons(img, t, 1, [a, b, GOLD])
    return img


def render_ribbon(theme, pal, out_dir, party=False):
    base = ribbon_frame_base(pal, pal["ribbon"])
    W, H, ox, oy = (PW, PH, PX, PY) if party else (GW, GH, 0, 0)
    frames = []
    for f in range(FRAMES):
        t = f / FRAMES
        wave = Image.new("RGBA", (GW, GH), (0, 0, 0, 0))
        for x in range(GW):                          # whole ribbon ripples left to right
            dy = round(1.2 * math.sin(2 * math.pi * (x / 90 - t)))
            wave.paste(base.crop((x, 0, x + 1, GH)), (x, dy))
        d = ImageDraw.Draw(wave)
        for i, (sx, sy, ph) in enumerate(SPARKLES):  # sparkles blink in turn
            on = (math.sin(2 * math.pi * (t + ph)) + 1) / 2
            if on < 0.35:
                continue
            col = (pal.get("ribbon_a", pal["a"]) if i % 2 else pal["b"]) + (255,)
            d.point((sx, sy), fill=col)
            if on > 0.7:
                d.point([(sx - 1, sy), (sx + 1, sy), (sx, sy - 1), (sx, sy + 1)], fill=col)
        canvas = _party(f, t, pal) if party else Image.new("RGBA", (W, H), (0, 0, 0, 0))
        canvas.alpha_composite(wave, (ox, oy))
        out = Image.new("RGB", (W, H), KEY)
        out.paste(canvas.convert("RGB"), (0, 0), canvas.getchannel("A").point(lambda v: 255 if v > 127 else 0))
        frames.append(out.resize((W * SCALE, H * SCALE), Image.NEAREST))

    picks = [frames[i] for i in range(0, FRAMES, 2)]  # sample enough frames to catch every spark colour
    sample = Image.new("RGB", (W * SCALE, H * SCALE * len(picks)))
    for i, fr in enumerate(picks):
        sample.paste(fr, (0, H * SCALE * i))
    pal_img = sample.quantize(colors=96 if party else 64, method=Image.Quantize.MEDIANCUT)
    q = [fr.quantize(palette=pal_img, dither=Image.Dither.NONE) for fr in frames]
    flat = pal_img.getpalette()
    key_idx = min(range(len(flat) // 3), key=lambda i: sum((flat[i * 3 + j] - KEY[j]) ** 2 for j in range(3)))

    path = os.path.join(out_dir, theme, "ribbon.gif")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    q[0].save(path, save_all=True, append_images=q[1:], duration=MS, loop=0,
              transparency=key_idx, disposal=2, optimize=False)
    return path
