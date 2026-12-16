"""Draws the Desk Break Reminder mascot (a chubby tabby cat) as transparent PNGs.

Run once after editing the artwork:

    pip install pillow
    python tools/generate_pet.py

The app itself only needs the generated PNGs in ``assets/`` - Pillow is not a
runtime dependency.
"""

from pathlib import Path

from PIL import Image, ImageDraw

ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets"

CANVAS = 1024
MASTER_SIZE = 512
APP_SIZES = (120, 84, 56)

FUR = (255, 176, 98)
FUR_DARK = (238, 132, 52)
FUR_SHADE = (246, 154, 76)
BELLY = (255, 240, 218)
EAR_INNER = (255, 160, 172)
NOSE = (255, 118, 140)
INK = (52, 41, 48)
BLUSH = (255, 120, 130, 110)
WATER = (84, 178, 255)
WATER_LIGHT = (214, 238, 255)
FRAME = (86, 104, 200)

POSES = ("water", "stand", "eye", "hello")


def ellipse(draw, cx, cy, rx, ry, fill):
    draw.ellipse((cx - rx, cy - ry, cx + rx, cy + ry), fill=fill)


def limb(draw, start, end, width, fill):
    draw.line((start, end), fill=fill, width=width)
    for x, y in (start, end):
        ellipse(draw, x, y, width // 2, width // 2, fill)


def soft_polygon(draw, points, fill, radius=28):
    """Polygon with rounded corners."""
    draw.polygon(points, fill=fill)
    draw.line(points + [points[0], points[1]], fill=fill, width=radius * 2, joint="curve")
    for x, y in points:
        ellipse(draw, x, y, radius, radius, fill)


def sparkle(draw, cx, cy, size, fill):
    s, t = size, size * 0.28
    draw.polygon(
        [(cx, cy - s), (cx + t, cy - t), (cx + s, cy), (cx + t, cy + t),
         (cx, cy + s), (cx - t, cy + t), (cx - s, cy), (cx - t, cy - t)],
        fill=fill,
    )


def bezier(p0, p1, p2, steps=40):
    pts = []
    for i in range(steps + 1):
        t = i / steps
        x = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t ** 2 * p2[0]
        y = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t ** 2 * p2[1]
        pts.append((x, y))
    return pts


def draw_tail(draw):
    pts = bezier((690, 900), (960, 900), (900, 600), steps=120)
    for x, y in pts:
        ellipse(draw, x, y, 42, 42, FUR)
    tip = pts[-1]
    ellipse(draw, tip[0], tip[1], 42, 42, BELLY)
    for frac in (0.55, 0.75):
        x, y = pts[int(frac * 120)]
        ellipse(draw, x, y, 24, 24, FUR_DARK)


def draw_body(draw):
    ellipse(draw, 512, 790, 232, 215, FUR)
    ellipse(draw, 512, 830, 150, 160, BELLY)
    ellipse(draw, 400, 975, 82, 48, FUR_SHADE)
    ellipse(draw, 624, 975, 82, 48, FUR_SHADE)
    for x in (365, 400, 435, 589, 624, 659):
        draw.line(((x, 962), (x, 990)), fill=FUR_DARK, width=7)


def draw_head(draw):
    for sign in (-1, 1):
        cx = 512 + sign * 1
        outer = [(512 + sign * 285, 400), (512 + sign * 262, 118), (512 + sign * 60, 250)]
        inner = [(512 + sign * 245, 330), (512 + sign * 238, 190), (512 + sign * 130, 262)]
        soft_polygon(draw, outer, FUR, 26)
        soft_polygon(draw, inner, EAR_INNER, 12)
    ellipse(draw, 512, 475, 326, 258, FUR)
    for dx, dy, tilt in ((0, 0, 0), (-62, 10, -10), (62, 10, 10)):
        x = 512 + dx
        limb(draw, (x - tilt, 244 + dy), (x, 312 + dy), 24, FUR_DARK)
    ellipse(draw, 512, 568, 96, 70, BELLY)


def draw_face(img, eyes="open", mouth="smile"):
    draw = ImageDraw.Draw(img)
    for cx in (385, 639):
        if eyes == "open":
            ellipse(draw, cx, 500, 40, 52, INK)
            ellipse(draw, cx + 13, 480, 15, 15, "white")
            ellipse(draw, cx - 11, 520, 7, 7, "white")
        elif eyes == "happy":
            draw.arc((cx - 44, 462, cx + 44, 548), 200, 340, fill=INK, width=22)
        elif eyes == "rest":
            draw.arc((cx - 44, 462, cx + 44, 540), 20, 160, fill=INK, width=22)

    blush = Image.new("RGBA", img.size, (0, 0, 0, 0))
    bdraw = ImageDraw.Draw(blush)
    for cx in (318, 706):
        ellipse(bdraw, cx, 590, 52, 30, BLUSH)
    img.alpha_composite(blush)

    draw = ImageDraw.Draw(img)
    soft_polygon(draw, [(490, 548), (534, 548), (512, 576)], NOSE, 8)
    if mouth == "open":
        draw.pieslice((462, 572, 562, 662), 0, 180, fill=INK)
        draw.pieslice((482, 614, 542, 662), 0, 180, fill=(255, 128, 150))
    else:
        draw.arc((466, 568, 512, 612), 0, 180, fill=INK, width=10)
        draw.arc((512, 568, 558, 612), 0, 180, fill=INK, width=10)
    for sign in (-1, 1):
        x0 = 512 + sign * 190
        draw.line(((x0, 566), (512 + sign * 318, 540)), fill=(150, 90, 60), width=7)
        draw.line(((x0, 592), (512 + sign * 322, 610)), fill=(150, 90, 60), width=7)


def draw_water_glass(draw):
    glass = [(414, 740), (610, 740), (590, 962), (434, 962)]
    water = [(420, 800), (604, 800), (588, 954), (436, 954)]
    draw.polygon(glass, fill=(226, 244, 255))
    draw.polygon(water, fill=WATER)
    draw.line((water[0], water[1]), fill=(150, 212, 255), width=12)
    draw.line(((444, 770), (454, 930)), fill="white", width=14)
    draw.line(glass + [glass[0]], fill=(150, 200, 238), width=8, joint="curve")
    for x, y in glass[:2] + glass[2:]:
        ellipse(draw, x, y, 4, 4, (150, 200, 238))
    for bx, by, r in ((520, 880, 10), (556, 850, 7), (490, 840, 6)):
        ellipse(draw, bx, by, r, r, (190, 228, 255))


def draw_drop(draw, cx, cy, size, fill):
    draw.polygon([(cx, cy - size * 1.5), (cx + size, cy + size * 0.2), (cx - size, cy + size * 0.2)], fill=fill)
    ellipse(draw, cx, cy + size * 0.2, size, size, fill)


def draw_glasses(img):
    tint = Image.new("RGBA", img.size, (0, 0, 0, 0))
    tdraw = ImageDraw.Draw(tint)
    for cx in (385, 639):
        ellipse(tdraw, cx, 500, 84, 84, (255, 255, 255, 28))
    img.alpha_composite(tint)
    draw = ImageDraw.Draw(img)
    for cx in (385, 639):
        draw.ellipse((cx - 84, 416, cx + 84, 584), outline=FRAME, width=14)
    draw.arc((470, 470, 554, 520), 200, 340, fill=FRAME, width=12)
    draw.line(((301, 480), (250, 450)), fill=FRAME, width=12)
    draw.line(((723, 480), (774, 450)), fill=FRAME, width=12)


def render(pose):
    img = Image.new("RGBA", (CANVAS, CANVAS), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    if pose == "stand":
        limb(draw, (360, 730), (130, 560), 84, FUR_SHADE)
        limb(draw, (664, 730), (894, 560), 84, FUR_SHADE)
    draw_tail(draw)
    draw_body(draw)
    draw_head(draw)

    if pose == "water":
        draw_face(img, eyes="open", mouth="smile")
        draw = ImageDraw.Draw(img)
        limb(draw, (320, 760), (418, 850), 76, FUR)
        limb(draw, (704, 760), (606, 850), 76, FUR)
        draw_water_glass(draw)
        ellipse(draw, 418, 850, 44, 40, FUR)
        ellipse(draw, 606, 850, 44, 40, FUR)
        draw_drop(draw, 878, 250, 30, WATER)
        draw_drop(draw, 820, 150, 18, (140, 205, 255))
        sparkle(draw, 160, 230, 34, (255, 214, 102))
    elif pose == "stand":
        draw_face(img, eyes="happy", mouth="open")
        draw = ImageDraw.Draw(img)
        ellipse(draw, 116, 540, 52, 52, FUR_SHADE)
        ellipse(draw, 908, 540, 52, 52, FUR_SHADE)
        for x in (98, 134, 890, 926):
            draw.line(((x, 568), (x, 588)), fill=FUR_DARK, width=7)
        sparkle(draw, 90, 250, 38, (255, 214, 102))
        sparkle(draw, 940, 250, 38, (255, 214, 102))
        sparkle(draw, 100, 760, 24, (120, 220, 150))
    elif pose == "eye":
        draw_face(img, eyes="rest", mouth="smile")
        draw_glasses(img)
        draw = ImageDraw.Draw(img)
        limb(draw, (350, 770), (470, 830), 72, FUR)
        limb(draw, (674, 770), (554, 830), 72, FUR)
        ellipse(draw, 470, 836, 42, 38, FUR)
        ellipse(draw, 554, 836, 42, 38, FUR)
        sparkle(draw, 880, 220, 36, (198, 170, 255))
        sparkle(draw, 940, 330, 20, (198, 170, 255))
        sparkle(draw, 140, 250, 26, (255, 214, 102))
    else:
        limb(draw, (664, 740), (830, 540), 80, FUR)
        draw_face(img, eyes="open", mouth="smile")
        draw = ImageDraw.Draw(img)
        ellipse(draw, 842, 520, 50, 50, FUR)
        for x in (822, 862):
            draw.line(((x, 548), (x, 568)), fill=FUR_DARK, width=7)
        limb(draw, (360, 780), (430, 850), 72, FUR)
        ellipse(draw, 436, 856, 42, 38, FUR)
        sparkle(draw, 920, 330, 30, (255, 214, 102))
    return img


def main():
    ASSETS_DIR.mkdir(exist_ok=True)
    for pose in POSES:
        img = render(pose)
        img.resize((MASTER_SIZE, MASTER_SIZE), Image.LANCZOS).save(ASSETS_DIR / f"{pose}.png")
        for size in APP_SIZES:
            img.resize((size, size), Image.LANCZOS).save(ASSETS_DIR / f"{pose}_{size}.png")
        if pose == "hello":
            img.resize((256, 256), Image.LANCZOS).save(ASSETS_DIR / "icon.png")
        print("wrote", pose)


if __name__ == "__main__":
    main()
