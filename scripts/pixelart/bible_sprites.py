#!/usr/bin/env python3
"""Draw the Bible bingo pixel-art sprites from images/bible/pixelart/characters.csv.

Every person is the same chibi figure, symmetric left to right (head, hands and feet always in the
same place), dressed and equipped from their row in the CSV. The figure is built from parts: each
part is shaded from the top left and gets a 1-pixel coloured outline where it meets the background
or the parts behind it. See docs/pixel-art-guide.md for the rules this follows.

    python scripts/pixelart/bible_sprites.py            # draw every sprite
    python scripts/pixelart/bible_sprites.py noah eve   # draw only these slugs

Outputs, under images/bible/pixelart/:
    sprites/<slug>.png    1x masters (64 high; 64, 96 or 128 wide)
    x8/<slug>.png         8x nearest-neighbour exports for the app and the PDF cards
    contact-sheet.png     every sprite at 3x with its name, for review
"""

import csv
import sys
from collections import Counter
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
from items import ITEMS, LEGEND  # noqa: E402
from palette import CLOTH_ALIASES, HAIR_ALIASES, RAMPS, SKIN_ALIASES  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "images" / "bible" / "pixelart"
CSV_PATH = OUT / "characters.csv"
HEIGHT = 64
WIDTHS = {"single": 64, "wide96": 96, "wide128": 128}
# Where each figure's own 64-wide frame starts on the canvas, per format and member.
FIGURE_X = {
    "single": [0],
    "wide96": [-8, 32],
    "wide128": [-8, 32, 72],
}
RAINBOW = ["red", "orange", "yellow", "green", "blue", "purple"]

OUTLINE, SHADOW, BASE, LIGHT = 0, 1, 2, 3


# --------------------------------------------------------------------------- shapes

def sym(spec):
    """Cells from a {y: [(x0, x1), ...]} spec of the left half (x <= 31), mirrored to the right."""
    cells = set()
    for y, ranges in spec.items():
        for x0, x1 in ranges:
            for x in range(x0, x1 + 1):
                cells.add((x, y))
                cells.add((63 - x, y))
    return cells


def rows(*items):
    """Build a spec from (y0, y1, x0, x1) tuples: rows y0..y1 cover x0..x1 on the left half."""
    spec = {}
    for y0, y1, x0, x1 in items:
        for y in range(y0, y1 + 1):
            spec.setdefault(y, []).append((x0, x1))
    return spec


def shaded(cells, ramp, right=2, bottom=1, light=False):
    """Colour cells with one ramp, lit from the top left: a shadow band on the right and bottom."""
    part = {}
    for x, y in cells:
        shade = BASE
        if any((x + d, y) not in cells for d in range(1, right + 1)):
            shade = SHADOW
        elif bottom and any((x, y + d) not in cells for d in range(1, bottom + 1)):
            shade = SHADOW
        elif light and ((x - 1, y) not in cells or (x, y - 1) not in cells):
            shade = LIGHT
        part[(x, y)] = (ramp, shade)
    return part


def flat(cells, ramp, shade=BASE):
    return {c: (ramp, shade) for c in cells}


# --------------------------------------------------------------------------- canvas

class Sprite:
    def __init__(self, width):
        self.width = width
        self.px = {}

    def paint(self, part, outline=True, dx=0):
        """Paint a part: first its outline ring onto whatever is behind it, then the part itself."""
        part = {(x + dx, y): v for (x, y), v in part.items()}
        if outline:
            ring = {}
            for (x, y), (ramp, _) in part.items():
                for n in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                    if n not in part and n not in ring and self.inside(n):
                        ring[n] = (ramp, OUTLINE)
            self.px.update(ring)
        self.px.update({c: v for c, v in part.items() if self.inside(c)})

    def inside(self, c):
        return 0 <= c[0] < self.width and 0 <= c[1] < HEIGHT

    def image(self):
        img = Image.new("RGBA", (self.width, HEIGHT), (0, 0, 0, 0))
        for (x, y), (ramp, shade) in self.px.items():
            img.putpixel((x, y), RAMPS[ramp][shade])
        return img


# --------------------------------------------------------------------------- the figure

HEAD = sym(rows((9, 9, 26, 31), (10, 10, 24, 31), (11, 11, 23, 31), (12, 12, 22, 31),
                (13, 26, 21, 31), (27, 27, 22, 31), (28, 28, 23, 31), (29, 29, 24, 31),
                (30, 30, 26, 31), (20, 23, 20, 20)))

ROBE_LONG = sym(rows((31, 31, 25, 31), (32, 32, 24, 31), (33, 39, 23, 31), (40, 47, 22, 31),
                     (48, 56, 21, 31)))
ROBE_WOMAN = sym(rows((31, 31, 25, 31), (32, 32, 24, 31), (33, 39, 23, 31), (40, 46, 22, 31),
                      (47, 51, 21, 31), (52, 56, 20, 31)))
LEGS = sym(rows((51, 56, 26, 29)))
FEET = sym(rows((57, 57, 25, 29), (58, 59, 24, 29)))

SLEEVE_SIDE = sym(rows((32, 32, 22, 23), (33, 33, 21, 23), (34, 38, 20, 23), (39, 42, 19, 22)))
HAND_SIDE = sym(rows((43, 43, 20, 21), (44, 45, 19, 22), (46, 46, 20, 21)))
SLEEVE_FRONT = sym(rows((32, 32, 22, 23), (33, 33, 21, 23), (34, 38, 20, 23), (39, 39, 20, 24),
                        (40, 41, 21, 24)))
HAND_FRONT = sym(rows((40, 40, 22, 23), (41, 42, 21, 24), (43, 43, 22, 23)))
GRIP_RIGHT = (43, 44)       # the pixel a side item's anchor goes to (right hand)
FRONT_CENTRE = (32, 41)     # where a front item's anchor goes

EYES = sym(rows((20, 22, 26, 27)))
BROWS = sym(rows((18, 18, 25, 27)))
BLUSH = sym(rows((23, 23, 23, 24)))
MOUTH = sym(rows((25, 25, 30, 31), (24, 24, 29, 29)))
NECK = sym(rows((31, 31, 29, 31), (32, 32, 30, 31), (33, 33, 31, 31)))

HAIR = {
    "short": rows((7, 7, 27, 31), (8, 8, 24, 31), (9, 9, 22, 31), (10, 10, 21, 31),
                  (11, 15, 20, 31), (16, 16, 20, 23), (16, 16, 27, 31), (17, 17, 20, 22),
                  (17, 17, 29, 31), (18, 21, 20, 21)),
    "curly": rows((5, 5, 25, 27), (5, 5, 30, 31), (6, 6, 23, 31), (7, 7, 21, 31),
                  (8, 9, 20, 31), (10, 15, 19, 31), (16, 16, 19, 23), (16, 16, 26, 31),
                  (17, 17, 19, 21), (17, 17, 28, 31), (18, 22, 19, 21)),
    "bald": rows((14, 22, 20, 21), (12, 13, 20, 20)),
    "balding": rows((14, 22, 20, 21), (12, 13, 20, 20), (8, 9, 29, 31)),
    "hidden": rows((17, 22, 20, 21)),
    "fringe": rows((12, 12, 23, 30), (13, 16, 22, 30), (15, 28, 21, 23)),
}

BEARD = {
    # Sideburns, a moustache over the mouth, and the chin: the cheeks and eyes stay clear.
    "short": rows((22, 25, 20, 21), (24, 24, 28, 31), (26, 27, 21, 31), (28, 28, 22, 31),
                  (29, 29, 23, 31), (30, 30, 25, 31), (31, 31, 27, 31), (25, 25, 21, 22)),
}

def merge(*specs):
    out = {}
    for spec in specs:
        for y, ranges in spec.items():
            out.setdefault(y, []).extend(ranges)
    return out


for name in ("long", "flowing", "wild"):
    base = "curly" if name == "wild" else "short"
    extra = {"long": rows((16, 17, 18, 23), (18, 35, 17, 22), (36, 37, 18, 21), (38, 38, 19, 20)),
             "flowing": rows((14, 17, 17, 23), (18, 39, 15, 22), (40, 41, 16, 21),
                             (42, 42, 17, 19)),
             "wild": rows((18, 31, 17, 21), (32, 32, 17, 17), (32, 32, 19, 19),
                          (32, 32, 21, 21))}[name]
    HAIR[name] = merge(HAIR[base], extra)
for name, (base, extra) in {
    "full": ("short", rows((29, 29, 22, 31), (30, 30, 23, 31), (31, 31, 24, 31),
                           (32, 32, 26, 31), (33, 33, 28, 31))),
    "long": ("full", rows((32, 33, 24, 31), (34, 34, 25, 31), (35, 35, 26, 31),
                          (36, 36, 27, 31), (37, 37, 28, 31), (38, 38, 30, 31))),
    "xlong": ("long", rows((34, 37, 24, 31), (38, 39, 25, 31), (40, 40, 26, 31),
                           (41, 41, 27, 31), (42, 42, 28, 31), (43, 43, 29, 31),
                           (44, 44, 30, 31))),
}.items():
    BEARD[name] = merge(BEARD[base], extra)

HEADWEAR = {
    "headband": rows((11, 12, 20, 31)),
    "headscarf": rows((5, 5, 26, 31), (6, 6, 23, 31), (7, 7, 21, 31), (8, 8, 20, 31),
                      (9, 16, 19, 31), (17, 32, 17, 21), (33, 34, 18, 21)),
    "veil": rows((5, 5, 26, 31), (6, 6, 23, 31), (7, 7, 21, 31), (8, 8, 20, 31),
                 (9, 12, 19, 31), (13, 14, 19, 21), (13, 13, 22, 31),
                 (15, 38, 16, 20), (39, 40, 17, 20)),
    "wrap": rows((5, 5, 26, 31), (6, 6, 23, 31), (7, 7, 21, 31), (8, 8, 20, 31),
                 (9, 16, 19, 31), (17, 29, 19, 21), (30, 31, 21, 25)),
    "crown": rows((9, 11, 21, 31), (6, 8, 22, 24), (5, 5, 23, 23), (7, 8, 26, 27),
                  (6, 6, 26, 26), (4, 8, 30, 31), (3, 3, 31, 31)),
    "tiara": rows((10, 11, 24, 31), (8, 9, 29, 31), (7, 7, 30, 31), (6, 6, 31, 31)),
    "circlet": rows((11, 11, 20, 31)),
    "tall-crown": rows((1, 1, 26, 31), (2, 10, 24, 31), (11, 12, 21, 31)),
    "turban": rows((4, 4, 27, 31), (5, 5, 24, 31), (6, 6, 22, 31), (7, 14, 20, 31),
                   (15, 15, 21, 31)),
    "priest-mitre": rows((0, 0, 28, 31), (1, 1, 26, 31), (2, 12, 24, 31), (13, 14, 21, 31)),
    "laurel": rows((10, 10, 22, 26), (11, 11, 20, 23), (12, 13, 19, 21)),
    "helmet": rows((4, 4, 26, 31), (5, 5, 23, 31), (6, 6, 21, 31), (7, 15, 20, 31),
                   (16, 16, 19, 31), (17, 21, 31, 31), (17, 24, 19, 21)),
    "wide-hat": rows((12, 14, 13, 31), (5, 5, 26, 31), (6, 11, 22, 31)),
}
HEADWEAR["high-priest"] = HEADWEAR["turban"]


def halo_cells():
    cells = set()
    for y in range(0, 32):
        for x in range(10, 54):
            d = ((x - 31.5) ** 2 + (y - 15.5) ** 2) ** 0.5
            if 14.2 <= d <= 15.6:
                cells.add((x, y))
    return cells


# --------------------------------------------------------------------------- colours

def skin_ramp(row):
    return SKIN_ALIASES.get(row["skin"], row["skin"])


def hair_ramp(colour):
    return HAIR_ALIASES.get(colour, colour)


def cloth_ramp(colour):
    return CLOTH_ALIASES.get(colour, colour) if colour else ""


# --------------------------------------------------------------------------- drawing one figure

def stamp_item(name, target, mirror=False):
    """Turn an item's letter grid into a part with its anchor on target."""
    item = ITEMS[name]
    ax, ay = item["anchor"]
    width = max(len(r) for r in item["art"])
    part = {}
    for y, line in enumerate(item["art"]):
        for x, ch in enumerate(line):
            if ch == ".":
                continue
            px = (width - 1 - x) if mirror else x
            ox = (width - 1 - ax) if mirror else ax
            part[(target[0] + px - ox, target[1] + y - ay)] = LEGEND[ch]
    return part


def draw_figure(s, row, dx):
    skin = skin_ramp(row)
    hair = hair_ramp(row["hair_colour"])
    beard = hair_ramp(row["beard_colour"]) if row["beard_colour"] else hair
    robe_kind = row["robe"]
    robe = cloth_ramp(row["robe_colour"])
    mantle, mantle_c = row["mantle"], cloth_ramp(row["mantle_colour"])
    headwear, head_c = row["headwear"], cloth_ramp(row["headwear_colour"])
    belt = cloth_ramp(row["belt_colour"])
    woman = row["body"] == "woman"
    front = row["item_front"]
    bare_arms = robe_kind in ("leaves", "fur", "camel", "armour")
    short = robe_kind in ("tunic", "fur", "camel", "armour", "leaves") and not woman

    # Behind the figure: a halo, a royal cape.
    if headwear == "halo":
        s.paint(flat(halo_cells(), "gold", LIGHT), dx=dx)
    if mantle == "cape":
        cape = sym(rows((31, 31, 22, 31), (32, 44, 18, 31), (45, 57, 17, 31)))
        s.paint(shaded(cape, mantle_c, right=3), dx=dx)

    # Legs and feet.
    if robe_kind != "wrapped":
        if short or robe_kind == "leaves":
            s.paint(shaded(LEGS, skin), dx=dx)
        feet = {}
        for x, y in FEET:
            feet[(x, y)] = (skin, BASE) if y == 57 else ("brown", SHADOW if y == 59 else BASE)
            if y == 58 and x % 2:
                feet[(x, y)] = (skin, SHADOW)
        s.paint(feet, dx=dx)

    # Body.
    body_cells = ROBE_WOMAN if woman else ROBE_LONG
    if short:
        body_cells = {c for c in body_cells if c[1] <= 50}
    if robe_kind == "leaves":
        body_cells = {c for c in body_cells if c[1] <= (49 if not woman else 52)}
    if robe_kind == "wrapped":
        body_cells = body_cells | sym(rows((57, 59, 24, 31)))
    body = body_part(body_cells, robe_kind, robe, skin, woman)
    s.paint(body, dx=dx)
    s.paint(body_details(body_cells, row, robe_kind, robe, skin, belt, mantle, mantle_c), False,
            dx=dx)

    # Arms (sleeves), drawn over the body so a line separates them.
    sleeves = SLEEVE_FRONT if front else SLEEVE_SIDE
    if bare_arms:
        arm_ramp = skin
    elif mantle == "cloak":
        arm_ramp = mantle_c
    else:
        arm_ramp = robe
    if robe_kind == "striped":
        s.paint({c: (RAINBOW[int(abs(c[0] - 31.5)) // 3 % 6], BASE) for c in sleeves}, dx=dx)
    elif robe_kind == "armour":
        cuff = {c for c in sleeves if c[1] <= 35}
        s.paint(shaded(sleeves, skin), dx=dx)
        s.paint(shaded(cuff, belt or "red"), dx=dx)
    else:
        s.paint(shaded(sleeves, "white" if robe_kind == "wrapped" else arm_ramp), dx=dx)

    # Head and face.
    s.paint(shaded(HEAD, skin, right=2, bottom=1), dx=dx)
    face = {}
    for c in EYES:
        face[c] = ("ink", BASE)
    face[(26, 20)] = ("white", BASE)
    face[(36, 20)] = ("white", BASE)
    if row["beard"] in ("", "none"):
        for c in BLUSH:
            face[c] = ("blush", BASE)
    if not woman:
        brow = beard if row["hair"] == "hidden" else hair
        for c in BROWS:
            face[c] = (brow, SHADOW if brow in ("white", "grey") else OUTLINE)
    for c in MOUTH:
        face[c] = ("mouth", BASE)
    s.paint(face, False, dx=dx)
    if row["hair"] in ("bald", "balding"):
        s.paint({(27, 11): (skin, LIGHT), (28, 11): (skin, LIGHT), (27, 12): (skin, LIGHT)},
                False, dx=dx)

    # Hair, beard, headwear.
    hair_style = row["hair"]
    if hair_style in HAIR:
        cells = sym(HAIR[hair_style])
        part = shaded(cells, hair, right=2, light=True)
        if hair_style in ("curly", "wild"):
            for x, y in cells:
                if (x * 3 + y * 2) % 7 == 0:
                    part[(x, y)] = (hair, SHADOW)
        if hair_style in ("long", "flowing", "wild"):
            for x, y in cells:
                if y > 18 and x in (19, 44, 17, 46) and y % 3:
                    part[(x, y)] = (hair, SHADOW)
        s.paint(part, dx=dx)
    if row["beard"] not in ("", "none"):
        cells = sym(BEARD[row["beard"]])
        part = shaded(cells, beard, right=2, bottom=1)
        for x, y in cells:
            if y >= 28 and x in (27, 36) and y % 2 == 0:
                part[(x, y)] = (beard, SHADOW)
        s.paint(part, dx=dx)
        s.paint({(x, 25): ("mouth", BASE) for x in range(30, 34)}, False, dx=dx)
    draw_headwear(s, headwear, head_c, hair, dx)

    # Items.
    if row["item_front"] == "yoke":
        yoke = sym(rows((29, 30, 15, 31)))
        part = shaded(yoke, "wood", right=0, bottom=1, light=True)
        s.paint(part, dx=dx)
        ropes = sym(rows((31, 36, 16, 16)))
        s.paint(flat(ropes, "brown", SHADOW), False, dx=dx)
    elif front:
        s.paint(stamp_item(front, FRONT_CENTRE), dx=dx)
    over = []
    for side, mirror in (("item_right", False), ("item_left", True)):
        name = row[side]
        if not name:
            continue
        target = (63 - GRIP_RIGHT[0], GRIP_RIGHT[1]) if mirror else GRIP_RIGHT
        part = stamp_item(name, target, mirror)
        if ITEMS[name].get("over_hand"):
            over.append(part)
        else:
            s.paint(part, dx=dx)

    # Hands on top of what they hold.
    hands = HAND_FRONT if front and front != "yoke" else HAND_SIDE
    hand_ramp = "white" if robe_kind == "wrapped" else skin
    s.paint(shaded(hands, hand_ramp, right=1, bottom=1), dx=dx)
    for part in over:
        s.paint(part, dx=dx)


def body_part(cells, kind, robe, skin, woman):
    if kind == "striped":
        return {c: (RAINBOW[int(abs(c[0] - 31.5)) // 3 % 6], SHADOW if c[1] >= 54 else BASE)
                for c in cells}
    if kind == "leaves":
        # Bare skin with a leaf skirt; a woman also gets a leaf top across the chest.
        part = {}
        for x, y in cells:
            top_band = woman and 34 <= y <= 37 and not (y == 37 and 30 <= x <= 33)
            if y < 45 and not top_band:
                part[(x, y)] = (skin, SHADOW if x >= 38 else BASE)
            else:
                shade = BASE if (x // 2 + y // 3) % 2 else SHADOW
                if (x + y) % 5 == 0:
                    shade = LIGHT
                part[(x, y)] = ("leaf", shade)
        return part
    if kind == "wrapped":
        return {c: ("white", SHADOW if (c[0] + c[1]) % 4 == 0 else BASE) for c in cells}
    if kind == "armour":
        part = shaded(cells, "red", right=2)
        for x, y in cells:
            if y <= 43:
                shade = SHADOW if (x + (y // 2) * 2) % 4 == 0 and y % 2 == 0 else BASE
                if x >= 39:
                    shade = SHADOW
                part[(x, y)] = (robe, shade)
            else:
                part[(x, y)] = ("brown", SHADOW if x % 3 == 0 else BASE)
        return part
    ramp = robe
    part = shaded(cells, ramp, right=3, bottom=1)
    if kind in ("fur", "camel"):
        for x, y in cells:
            if (x * 2 + y) % 5 == 0:
                part[(x, y)] = (ramp, SHADOW)
    return part


def body_details(cells, row, kind, robe, skin, belt, mantle, mantle_c):
    d = {}
    bottom = max(y for _, y in cells)
    # Neckline.
    if kind not in ("armour", "wrapped", "leaves"):
        for c in NECK:
            d[c] = (skin, SHADOW)
    # Folds in long robes.
    if kind in ("robe", "ephod", "rags", "toga") and bottom >= 55:
        for y in range(48, bottom + 1):
            for x in (26, 37):
                d[(x, y)] = (robe, SHADOW)
    # Jagged hems.
    if kind in ("fur", "camel", "rags", "leaves"):
        for x, y in cells:
            if y == bottom and x % 2:
                d[(x, y)] = None
    if kind == "rags":
        for x, y in sym(rows((47, 49, 24, 26))):
            if x < 32:
                d[(x, y)] = ("brown", BASE)
        for x, y in sym(rows((37, 39, 34, 35))):
            if x > 32:
                d[(x, y)] = ("grey", BASE)
    if kind == "ephod":
        vest = sym(rows((33, 50, 27, 31)))
        vest_ramp = "cream" if robe != "cream" else "white"
        for c in vest:
            d[c] = (vest_ramp, SHADOW if c[0] >= 36 else BASE)
        if row["headwear"] == "high-priest":
            stones = ["red", "green", "blue", "yellow", "purple", "orange"]
            for c in sym(rows((35, 43, 28, 31))):
                d[c] = ("gold", BASE)
            i = 0
            for y in (36, 38, 40, 42):
                for x in (29, 31, 33, 35):
                    if x == 35:
                        continue
                    d[(x if x != 33 else 34, y)] = (stones[i % 6], BASE)
                    i += 1
    # Cloak panels.
    if mantle == "cloak":
        for x, y in cells:
            if x <= 26 or x >= 37:
                d[(x, y)] = (mantle_c, SHADOW if x >= 40 or x in (26, 37) else BASE)
    # Belt.
    if belt:
        for x, y in cells:
            if y in (44, 45) and (mantle != "cloak" or 27 <= x <= 36):
                d[(x, y)] = (belt, SHADOW if y == 45 or x >= 39 else BASE)
    # Diagonal sash, a 1:1 line from the left shoulder to the right hip.
    if mantle == "sash":
        for x, y in cells:
            if 0 <= (x - 23) - (y - 31) <= 2 and y <= 50:
                d[(x, y)] = (mantle_c, SHADOW if (x - 23) - (y - 31) == 2 else BASE)
    # Royal cape collar.
    if mantle == "cape":
        for c in sym(rows((31, 32, 23, 31))):
            d[c] = ("white", BASE)
        for c in ((25, 32), (29, 31), (34, 31), (38, 32)):
            d[c] = ("ink", BASE)
    return {c: v for c, v in d.items() if v}


def draw_headwear(s, kind, colour, hair, dx):
    if kind in ("", "none", "halo"):
        return
    cells = sym(HEADWEAR[kind])
    if kind == "headband":
        s.paint(shaded(cells, colour, right=1, bottom=1), dx=dx)
    elif kind in ("headscarf", "veil"):
        part = shaded(cells, colour, right=3, bottom=1, light=True)
        if kind == "headscarf":
            for c in sym(rows((11, 12, 19, 31))):
                part[c] = (colour, SHADOW if c[1] == 12 else OUTLINE)
        s.paint(part, dx=dx)
    elif kind == "wrap":
        part = {c: ("white", SHADOW if c[1] % 3 == 0 else BASE) for c in cells}
        s.paint(part, dx=dx)
    elif kind in ("crown", "tiara", "circlet"):
        ramp = colour or "gold"
        s.paint(shaded(cells, ramp, right=1, bottom=0, light=True), dx=dx)
        jewel_y = {"crown": 10, "tiara": 9, "circlet": 11}[kind]
        s.paint({(31, jewel_y): ("red", BASE), (32, jewel_y): ("red", LIGHT)}, False, dx=dx)
        if kind == "crown":
            s.paint({(25, 10): ("blue", BASE), (38, 10): ("blue", BASE)}, False, dx=dx)
    elif kind == "tall-crown":
        part = shaded(cells, colour, right=2, bottom=0, light=True)
        for c in cells:
            if c[1] in (3, 7, 11, 12):
                part[c] = ("gold", LIGHT if c[1] == 11 else BASE)
        s.paint(part, dx=dx)
    elif kind in ("turban", "high-priest"):
        part = shaded(cells, colour, right=2, bottom=1)
        for x, y in cells:
            if (x + 2 * y) % 6 in (0, 1) and part[(x, y)][1] == BASE:
                part[(x, y)] = (colour, SHADOW)
        s.paint(part, dx=dx)
        if kind == "high-priest":
            s.paint(flat(sym(rows((12, 13, 28, 31))), "gold"), dx=dx)
    elif kind == "priest-mitre":
        part = shaded(cells, colour, right=2, bottom=0, light=True)
        for c in cells:
            if c[1] >= 13 or c[0] in (31, 32):
                part[c] = ("gold", BASE)
        s.paint(part, dx=dx)
    elif kind == "laurel":
        part = {c: ("leaf", LIGHT if (c[0] + c[1]) % 3 == 0 else BASE) for c in cells}
        s.paint(part, dx=dx)
    elif kind == "helmet":
        part = shaded(cells, colour, right=2, bottom=1, light=True)
        s.paint(part, dx=dx)
        crest = sym(rows((0, 3, 29, 31)))
        s.paint(shaded(crest, "red", right=1, bottom=0), dx=dx)
    elif kind == "wide-hat":
        s.paint(shaded(cells, colour, right=3, bottom=1, light=True), dx=dx)
        s.paint(flat(sym(rows((8, 10, 30, 31))), "cream"), dx=dx)


# --------------------------------------------------------------------------- companions

def ellipse(cx, cy, rx, ry):
    return {(x, y) for y in range(int(cy - ry) - 1, int(cy + ry) + 2)
            for x in range(int(cx - rx) - 1, int(cx + rx) + 2)
            if ((x + 0.5 - cx) / rx) ** 2 + ((y + 0.5 - cy) / ry) ** 2 <= 1}


def polygon(points):
    """Cells whose centres fall inside the polygon (even-odd rule)."""
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    cells = set()
    for y in range(min(ys), max(ys) + 1):
        for x in range(min(xs), max(xs) + 1):
            px, py, inside = x + 0.5, y + 0.5, False
            for (x1, y1), (x2, y2) in zip(points, points[1:] + points[:1]):
                if (y1 > py) != (y2 > py) and px < x1 + (py - y1) * (x2 - x1) / (y2 - y1):
                    inside = not inside
            if inside:
                cells.add((x, y))
    return cells


def draw_whale(s):
    # Side view facing Jonah: a big blunt head, a body that narrows to a thin tail stock, and
    # the flukes lifted out of the water.
    body = polygon([(46, 40), (47, 33), (50, 28), (56, 24), (66, 22), (78, 22), (90, 25),
                    (100, 29), (108, 33), (114, 35), (114, 40), (104, 44), (94, 48),
                    (82, 52), (68, 54), (56, 52), (49, 47)])
    tail = polygon([(108, 36), (113, 32), (116, 27), (112, 19), (110, 13), (116, 17),
                    (119, 22), (123, 16), (127, 12), (126, 19), (122, 26), (119, 33),
                    (115, 40), (108, 41)])
    fin = polygon([(70, 50), (80, 51), (86, 58), (78, 57)])
    s.paint(shaded(tail, "blue", right=2, bottom=1))
    part = shaded(body, "blue", right=3, bottom=2, light=True)

    def mouth_y(x):
        return 41 + (x - 47) * 2 // 40

    for x, y in body:
        if y > mouth_y(x) and x < 108:
            belly = (y - mouth_y(x)) % 2 == 0 and x < 90
            part[(x, y)] = ("sky", SHADOW if belly or y >= 52 else BASE)
    s.paint(part)
    s.paint(shaded(fin, "blue", right=1, bottom=1))
    mouth = {(x, mouth_y(x)) for x in range(47, 68)} | {(68, 40), (69, 39)}
    s.paint(flat(mouth, "blue", OUTLINE), False)
    s.paint({(60, 35): ("ink", BASE), (61, 35): ("ink", BASE), (60, 36): ("ink", BASE),
             (61, 36): ("ink", BASE), (60, 35 - 0): ("white", BASE)}, False)
    # A spray fanning out from the blowhole: two 1:1 lines and a 2:1 pair on each side.
    spout = {(64, y) for y in range(15, 22)} | {(65, y) for y in range(15, 22)}
    for i in range(1, 5):
        spout |= {(64 - i, 15 - i), (65 + i, 15 - i)}
    for i in range(1, 4):
        spout |= {(64 - 2 * i, 16 - i), (65 + 2 * i, 16 - i)}
    s.paint(flat(spout, "water", LIGHT))
    waves = {(x, y) for x in range(40, 128) for y in (58, 59, 60) if (x + y * 3) % 7 < 4}
    s.paint(shaded(waves, "water", right=0, bottom=1), False)


def draw_donkey(s):
    body = ellipse(92, 38, 18, 8)
    legs = {(x, y) for x in (78, 79, 84, 85, 100, 101, 106, 107) for y in range(42, 57)}
    neck = {(x, y) for x in range(68, 80) for y in range(22, 36) if y >= 22 + (79 - x) * 0.1
            and x - 68 >= (y - 22) * 0.6}
    head = ellipse(66, 27, 7, 6) | ellipse(61, 31, 5, 4)
    ears = {(x, y) for x in (67, 68, 72, 73) for y in range(12, 22)}
    tail = {(110, y) for y in range(34, 46)} | {(109, 46), (110, 46), (111, 46)}
    hooves = {(x, y) for x in (78, 79, 84, 85, 100, 101, 106, 107) for y in (57, 58)}
    s.paint(shaded(tail, "grey", right=0))
    s.paint(shaded(legs, "grey", right=1, bottom=0))
    s.paint(flat(hooves, "ink"))
    s.paint(shaded(body | neck, "grey", right=3, bottom=2, light=True))
    s.paint(shaded(ears, "grey", right=1, bottom=0))
    s.paint({(x, y): ("grey", OUTLINE) for x in (67, 72) for y in range(13, 20)}, False)
    s.paint(shaded(head, "grey", right=2, bottom=1, light=True))
    muzzle = {c for c in ellipse(60, 32, 4, 3)}
    s.paint(flat(muzzle, "white", SHADOW), False)
    s.paint({(66, 26): ("ink", BASE), (66, 25): ("ink", BASE), (58, 32): ("ink", BASE)}, False)
    mane = {(x, y) for x in range(70, 80) for y in range(20, 30) if abs((x - 70) - (y - 20)) <= 1}
    s.paint(flat(mane, "darkbrown"), False)


def draw_lion(s):
    body = ellipse(76, 44, 15, 8)
    legs = {(x, y) for x in (64, 65, 66, 70, 71, 72, 84, 85, 86) for y in range(48, 58)}
    tail = {(x, 44 - (x - 90) // 2) for x in range(90, 95)} | {(94, 40), (95, 39), (94, 39)}
    mane = ellipse(62, 31, 12, 12)
    face = ellipse(61, 32, 7, 7)
    s.paint(shaded(tail, "tan-cloth", right=0))
    s.paint(shaded(legs, "yellow", right=1, bottom=0))
    s.paint(shaded(body, "yellow", right=3, bottom=2, light=True))
    part = shaded(mane, "orange", right=3, bottom=2)
    for x, y in mane:
        if (x * 2 + y * 3) % 5 == 0:
            part[(x, y)] = ("orange", SHADOW)
    s.paint(part)
    s.paint(shaded(face, "yellow", right=2, bottom=1, light=True))
    s.paint({(58, 30): ("ink", BASE), (59, 30): ("ink", BASE), (63, 30): ("ink", BASE),
             (64, 30): ("ink", BASE), (60, 34): ("ink", BASE), (61, 34): ("ink", BASE),
             (62, 34): ("ink", BASE), (61, 35): ("ink", BASE), (59, 36): ("mouth", BASE),
             (63, 36): ("mouth", BASE), (60, 37): ("mouth", BASE), (61, 37): ("mouth", BASE),
             (62, 37): ("mouth", BASE)}, False)
    s.paint({(c[0], c[1]): ("yellow", OUTLINE) for c in ((70, 49), (64, 57), (72, 57))}, False)
    s.paint({(97, 37): ("orange", SHADOW), (96, 37): ("orange", BASE), (97, 36): ("orange", BASE)})


COMPANIONS = {"whale": draw_whale, "donkey": draw_donkey, "lion": draw_lion}


# --------------------------------------------------------------------------- the set

def load_rows():
    with open(CSV_PATH, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def group(rows_):
    sprites = {}
    for r in rows_:
        sprites.setdefault(r["slug"], []).append(r)
    return sprites


LOOK = ["skin", "hair", "hair_colour", "beard", "beard_colour", "headwear", "headwear_colour",
        "robe", "robe_colour", "mantle", "mantle_colour", "item_right", "item_left", "item_front",
        "companion"]


def check(sprites):
    """Stop if two sprites would look the same, or a row names something we cannot draw."""
    looks = Counter(tuple(tuple(r[k] for k in LOOK) for r in members)
                    for members in sprites.values())
    dupes = [look for look, n in looks.items() if n > 1]
    if dupes:
        sys.exit(f"Two sprites share the same look: {dupes}")
    for slug, members in sprites.items():
        for r in members:
            for k in ("item_right", "item_left", "item_front"):
                if r[k] and r[k] not in ITEMS and r[k] != "yoke":
                    sys.exit(f"{slug}: no item called {r[k]!r}")
            if r["headwear"] not in HEADWEAR and r["headwear"] not in ("none", "halo"):
                sys.exit(f"{slug}: no headwear called {r['headwear']!r}")
            if r["hair"] not in HAIR:
                sys.exit(f"{slug}: no hair style called {r['hair']!r}")


def render(members):
    fmt = members[0]["format"]
    s = Sprite(WIDTHS[fmt])
    companion = members[0]["companion"]
    for row, x in zip(members, FIGURE_X[fmt]):
        draw_figure(s, row, x)
    if companion:
        COMPANIONS[companion](s)
    return s.image()


def contact_sheet(images, names, scale=3, cols=8):
    cell_w, cell_h = 128 * scale + 8, HEIGHT * scale + 22
    n_rows = (len(images) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * cell_w, n_rows * cell_h), (246, 244, 238))
    draw = ImageDraw.Draw(sheet)
    for i, (img, name) in enumerate(zip(images, names)):
        x, y = (i % cols) * cell_w, (i // cols) * cell_h
        big = img.resize((img.width * scale, HEIGHT * scale), Image.NEAREST)
        sheet.paste(big, (x + (cell_w - big.width) // 2, y + 2), big)
        draw.text((x + 6, y + HEIGHT * scale + 6), name, fill=(40, 30, 30))
    return sheet


def main(argv):
    sprites = group(load_rows())
    check(sprites)
    wanted = argv or list(sprites)
    (OUT / "sprites").mkdir(parents=True, exist_ok=True)
    (OUT / "x8").mkdir(parents=True, exist_ok=True)
    images, names = [], []
    for slug in wanted:
        img = render(sprites[slug])
        img.save(OUT / "sprites" / f"{slug}.png")
        img.resize((img.width * 8, img.height * 8), Image.NEAREST).save(OUT / "x8" / f"{slug}.png")
        images.append(img)
        names.append(sprites[slug][0]["name"])
    if not argv:
        contact_sheet(images, names).save(OUT / "contact-sheet.png")
    print(f"Drew {len(images)} sprites into {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main(sys.argv[1:])
