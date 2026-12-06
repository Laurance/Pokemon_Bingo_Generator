"""Draw bingo cards (from bingo.cards) onto A4 pages, one card per page."""

import logging
from functools import cache
from pathlib import Path

from fontTools.ttLib import TTFont
from fpdf import FPDF

from .cards import SIZE, card_id

log = logging.getLogger(__name__)

PAGE_W = 210  # A4 portrait, millimetres
MARGIN = 15
CELL = (PAGE_W - 2 * MARGIN) / SIZE  # 36 mm
TITLE_Y = 18
GRID_TOP = 42
HEADER_H = 14  # B-I-N-G-O row on Classic cards
PAD = 1.5
NAME_H = 7  # strip under a picture for its name
MIN_NAME_PT, MAX_NAME_PT = 6, 10

RED = (220, 53, 69)
DARK = (33, 37, 41)
FREE_FILL = (233, 236, 239)


# DejaVu Sans is embedded (only the letters used) so names in any language print correctly,
# e.g. Romanian ș and ț, which the built-in PDF fonts can't show. See fonts/LICENSE-DejaVu.txt.
FONT = "DejaVu"
FONT_FILES = {
    "": Path(__file__).resolve().parent / "fonts" / "DejaVuSans.ttf",
    "B": Path(__file__).resolve().parent / "fonts" / "DejaVuSans-Bold.ttf",
}


@cache
def _font_characters(style):
    with TTFont(FONT_FILES[style]) as font:
        return frozenset(font.getBestCmap())


def missing_characters(text, style="B"):
    """The characters in `text` the card font can't draw (names print in bold)."""
    return sorted({ch for ch in text if ord(ch) not in _font_characters(style)})


class _CardPDF(FPDF):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for style, path in FONT_FILES.items():
            self.add_font(FONT, style, str(path))

    def centred(self, text, x, y, w, h, size, style=""):
        self.set_font(FONT, style, size)
        self.set_xy(x, y)
        self.cell(w, h, text, align="C")

    def fitted(self, text, x, y, w, h, style="B"):
        """Centre `text` in the box, shrinking it to fit the width, then trimming if still too long."""
        size = MAX_NAME_PT
        self.set_font(FONT, style, size)
        while self.get_string_width(text) > w - 1 and size > MIN_NAME_PT:
            size -= 0.5
            self.set_font(FONT, style, size)
        while self.get_string_width(text) > w - 1 and len(text) > 1:
            text = text[:-2] + "."
        self.set_xy(x, y)
        self.cell(w, h, text, align="C")


def _draw_picture(pdf, cell, x, y):
    """Draw the cell's picture; False if it has none or it can't be read."""
    if cell.image is None:
        return False
    try:
        pdf.image(
            str(cell.image),
            x=x + PAD,
            y=y + PAD,
            w=CELL - 2 * PAD,
            h=CELL - 2 * PAD - NAME_H,
            keep_aspect_ratio=True,
        )
    except Exception as exc:  # an unreadable picture shouldn't spoil the whole PDF
        log.warning("Couldn't draw the picture for %s: %s", cell.name, exc)
        return False
    return True


def _draw_cell(pdf, cell, x, y, numbered):
    pdf.set_draw_color(*DARK)
    pdf.set_line_width(0.6)
    pdf.set_text_color(*DARK)
    if cell is None:
        pdf.set_fill_color(*FREE_FILL)
        pdf.rect(x, y, CELL, CELL, style="DF")
        pdf.centred("FREE", x, y, CELL, CELL, 18, "B")
        return
    pdf.rect(x, y, CELL, CELL)
    if numbered:  # the column letter is in the header row, so print just the number
        pdf.centred(cell.name.removeprefix(cell.column).strip(), x, y, CELL, CELL, 30, "B")
    elif _draw_picture(pdf, cell, x, y):
        pdf.fitted(cell.name, x + PAD, y + CELL - NAME_H - PAD / 2, CELL - 2 * PAD, NAME_H)
    else:
        pdf.fitted(cell.name, x + PAD, y, CELL - 2 * PAD, CELL)


def render_pdf(mode, cards, compress=True):
    """Return the PDF bytes for `cards` (all from one batch), one card per A4 page."""
    pdf = _CardPDF(orientation="P", unit="mm", format="A4")
    pdf.set_compression(compress)
    pdf.set_auto_page_break(False)
    pdf.set_title(f"{mode.game_title} cards")
    numbered = mode.columns is not None
    count = len(cards)

    for card in cards:
        pdf.add_page()
        pdf.set_text_color(*DARK)
        pdf.centred(mode.game_title, MARGIN, TITLE_Y - 8, PAGE_W - 2 * MARGIN, 16, 28, "B")

        top = GRID_TOP
        if numbered:
            pdf.set_fill_color(*RED)
            pdf.set_text_color(255, 255, 255)
            for col, (letter, _) in enumerate(mode.columns):
                x = MARGIN + col * CELL
                pdf.rect(x, top, CELL, HEADER_H, style="F")
                pdf.centred(letter, x, top, CELL, HEADER_H, 24, "B")
            top += HEADER_H

        for r, row in enumerate(card.rows):
            for c, cell in enumerate(row):
                _draw_cell(pdf, cell, MARGIN + c * CELL, top + r * CELL, numbered)

        pdf.set_text_color(108, 117, 125)
        footer = f"{mode.option_label} · Card {card_id(card.number, count)}"
        pdf.centred(footer, MARGIN, top + SIZE * CELL + 6, PAGE_W - 2 * MARGIN, 8, 12)

    return bytes(pdf.output())
