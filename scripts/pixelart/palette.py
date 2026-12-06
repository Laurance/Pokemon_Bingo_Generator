"""The shared palette for the Bible sprites: base colours turned into hue-shifted ramps.

Every colour a sprite uses comes from a ramp here, which is most of what makes the set look like
one family (see docs/pixel-art-guide.md, "Colour"). A ramp has four shades:

    0 outline  very dark, cooler hue (used by the coloured outline)
    1 shadow   darker, hue moved towards blue
    2 base     the colour as written below
    3 light    lighter, hue moved towards yellow
"""

import colorsys

BASES = {
    # skin
    "light": "#f3c9a0", "tan": "#e2a877", "olive": "#c98f5f", "brownskin": "#9c6642",
    "dark": "#6f4630",
    # hair (some double as cloth)
    "black": "#3a3034", "darkbrown": "#55362a", "brown": "#84552f", "auburn": "#a54a28",
    "ginger": "#c9552d", "blond": "#dcb15a", "grey": "#a9a6a0", "white": "#f2eee4",
    # cloth
    "red": "#c4412f", "crimson": "#9d2a3c", "orange": "#de7a2e", "yellow": "#e5b83b",
    "olivecloth": "#8e8a3b", "green": "#4f8f3e", "teal": "#2c8c84", "blue": "#3b63b3",
    "navy": "#2d3f80", "sky": "#6fa9db", "purple": "#6f42c1", "violet": "#9a63b5",
    "pink": "#e08aa6", "tan-cloth": "#c9a26f", "cream": "#eadcbc", "camel": "#b88a4e",
    "leaf": "#5d9c3a",
    # materials
    "gold": "#efbd35", "silver": "#c3c8d0", "bronze": "#b57a39", "wood": "#8b5a2e",
    "stone": "#a39d93", "fire": "#f39a2a", "water": "#4aa3df", "ink": "#2b1f22",
    "blush": "#ec8f86", "mouth": "#a1403f",
}

# CSV colour words that clash between hair/skin and cloth.
CLOTH_ALIASES = {"olive": "olivecloth", "tan": "tan-cloth", "brown": "brown"}
SKIN_ALIASES = {"brown": "brownskin"}
HAIR_ALIASES = {"red": "ginger"}

YELLOW_HUE = 60 / 360
BLUE_HUE = 250 / 360


def _towards(h, target, amount):
    """Move hue h (0-1) towards target by amount, the short way round the colour wheel."""
    d = (target - h + 0.5) % 1.0 - 0.5
    return (h + max(-amount, min(amount, d))) % 1.0


def _hex(c):
    c = c.lstrip("#")
    return tuple(int(c[i:i + 2], 16) / 255 for i in (0, 2, 4))


def _rgb(h, l, s):
    r, g, b = colorsys.hls_to_rgb(h, max(0, min(1, l)), max(0, min(1, s)))
    return (round(r * 255), round(g * 255), round(b * 255), 255)


def make_ramp(hex_colour):
    h, l, s = colorsys.rgb_to_hls(*_hex(hex_colour))
    outline = _rgb(_towards(h, BLUE_HUE, 0.07), l * 0.36, min(1, s * 1.05 + 0.05))
    shadow = _rgb(_towards(h, BLUE_HUE, 0.035), l * 0.8, min(1, s * 1.08))
    base = _rgb(h, l, s)
    light = _rgb(_towards(h, YELLOW_HUE, 0.035), l + (1 - l) * 0.38, s * 0.95)
    return (outline, shadow, base, light)


RAMPS = {name: make_ramp(c) for name, c in BASES.items()}
