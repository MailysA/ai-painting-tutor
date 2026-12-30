"""Printable PDF export of a finished course (A4 landscape).

Layout:
1. Cover: the original painting, the user's paints and brushes, the colours of the painting.
2. Colour mixes: one line per colour (swatch, the paints to put on the palette, how to adjust).
3. Steps: one line per step (illustration, area and tools, mixes, instructions, a box to tick).

All texts come from the saved course, so the PDF is in the course's language.
"""

from __future__ import annotations

import logging
from pathlib import Path

from fpdf import FPDF
from PIL import Image

from backend.schemas.course import Course, CourseStep, MixRecipe, StepColour
from backend.services import knowledge, markers, storage
from backend.services.texts import tr

# fontTools logs every font subset at INFO level.
logging.getLogger("fontTools").setLevel(logging.WARNING)

OLIVE = (90, 102, 48)
CHARCOAL = (43, 42, 39)
MUTED = (94, 89, 79)
SAND = (234, 226, 208)
LINE = (216, 207, 187)

PAGE_W, PAGE_H = 297.0, 210.0
MARGIN = 12.0
CONTENT_W = PAGE_W - 2 * MARGIN
BODY_BOTTOM = PAGE_H - 14.0  # leaves room for the footer
PAD = 2.0
PT = 0.3528  # mm per point

# (regular, bold, italic). The first one found is used; otherwise the PDF core font is used and
# characters outside Latin-1 are replaced.
FONT_CANDIDATES = [
    ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
     "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
     "/usr/share/fonts/truetype/dejavu/DejaVuSans-Oblique.ttf"),
    ("/System/Library/Fonts/Supplementary/Arial Unicode.ttf", None, None),
    ("/Library/Fonts/Arial Unicode.ttf", None, None),
    ("C:/Windows/Fonts/arial.ttf", "C:/Windows/Fonts/arialbd.ttf", "C:/Windows/Fonts/ariali.ttf"),
]
LATIN1_FALLBACK = str.maketrans({
    "œ": "oe", "Œ": "OE", "—": "-", "–": "-", "’": "'", "‘": "'", "“": '"', "”": '"',
    "…": "...", "→": "->", "≈": "~", "•": "-",
})


def _rgb(hex_: str) -> tuple[int, int, int]:
    h = hex_.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


class CoursePDF(FPDF):
    def __init__(self, footer_text: str, lang: str):
        super().__init__(orientation="L", unit="mm", format="A4")
        self.lang = lang
        self.tracing_sheet = False
        self.footer_text = footer_text
        self.set_margins(MARGIN, MARGIN, MARGIN)
        self.set_auto_page_break(False)
        self.set_image_filter("DCTDecode")  # JPEG: keeps the file small
        self.family, self.unicode = self._setup_fonts()
        self.set_title(footer_text)

    # ------------------------------------------------------------------ fonts and text
    def _setup_fonts(self) -> tuple[str, bool]:
        for regular, bold, italic in FONT_CANDIDATES:
            if Path(regular).exists():
                self.add_font("Body", "", regular)
                self.add_font("Body", "B", bold if bold and Path(bold).exists() else regular)
                self.add_font("Body", "I", italic if italic and Path(italic).exists() else regular)
                return "Body", True
        return "Helvetica", False

    def clean(self, text: str) -> str:
        if self.unicode:
            return text
        return text.translate(LATIN1_FALLBACK).encode("latin-1", "replace").decode("latin-1")

    def font(self, size: float, style: str = "", color: tuple[int, int, int] = CHARCOAL) -> None:
        self.set_font(self.family, style, size)
        self.set_text_color(*color)

    def block(self, x: float, y: float, w: float, text: str, size: float, style: str = "",
              color: tuple[int, int, int] = CHARCOAL, draw: bool = True, align: str = "L") -> float:
        """Wrapped text; returns its height (measures only when draw is False)."""
        if not text:
            return 0.0
        self.font(size, style, color)
        self.set_xy(x, y)
        return self.multi_cell(w, size * PT * 1.32, self.clean(text), align=align,
                               dry_run=not draw, output="HEIGHT")

    def swatch(self, x: float, y: float, d: float, hex_: str) -> None:
        self.set_fill_color(*_rgb(hex_))
        self.set_draw_color(*LINE)
        self.set_line_width(0.25)
        self.ellipse(x, y, d, d, "FD")

    def number(self, cx: float, cy: float, n: int, d: float = 4.6) -> None:
        """The number of a colour, as on the pots of a paint-by-numbers set."""
        self.set_fill_color(255, 255, 255)
        self.set_draw_color(*CHARCOAL)
        self.set_line_width(0.3)
        self.ellipse(cx - d / 2, cy - d / 2, d, d, "FD")
        self.font(d / PT * 0.55, "B")
        self.set_xy(cx - d, cy - d / 2)
        self.cell(2 * d, d, str(n), align="C")

    def blobs(self, x: float, y: float, w: float, mx: "MixRecipe", colour: "StepColour | None", s: float = 1.0, draw: bool = True) -> float:
        """The paints of a mix, one per line: a blob that grows with the amount, and the amount in words."""
        if not mx.components or colour is None:
            return self.block(x, y, w, mx.proportions, 7.5 * s, "I", MUTED, draw=draw)
        widest, h = 4.6 * s, 0.0
        for c, text, ml in zip(mx.components, colour.amounts, colour.volumes, strict=True):
            d = max(1.1 * s, widest * (ml / max(colour.volumes)) ** (1 / 3))
            line = max(self.block(x + widest + 1.5, y + h + 0.6 * s, w - widest - 1.5, text, 7.8 * s, draw=draw) + 1.2 * s, widest + 0.6 * s)
            if draw:
                self.swatch(x + (widest - d) / 2, y + h + (widest - d) / 2, d, c.display_hex)
            h += line
        return h

    def footer(self) -> None:
        if self.tracing_sheet:  # nothing else on the model to trace
            return
        self.font(7, "", MUTED)
        self.set_xy(MARGIN, PAGE_H - 9)
        self.cell(CONTENT_W - 30, 4, self.clean(self.footer_text[:110]))
        self.set_xy(PAGE_W - MARGIN - 30, PAGE_H - 9)
        self.cell(30, 4, self.clean(tr("pdf_page", self.lang, n=self.page_no())), align="R")

    # ------------------------------------------------------------------ images
    def picture(self, path: Path | None, x: float, y: float, box_w: float, box_h: float,
                draw: bool = True, max_px: int = 1400) -> tuple[float, float]:
        """Fits an image in a box (top-left aligned); returns the drawn size."""
        img = None
        if path is not None and path.is_file():
            try:
                img = Image.open(path).convert("RGB")
            except OSError:
                img = None
        if img is None:
            h = min(box_h, box_w * 0.6)
            if draw:
                self.set_fill_color(*SAND)
                self.rect(x, y, box_w, h, "F")
                self.block(x, y + h / 2 - 2, box_w, tr("pdf_no_image", self.lang), 7, "I", MUTED, align="C")
            return box_w, h
        ratio = img.height / img.width
        w = min(box_w, box_h / ratio)
        h = w * ratio
        if draw:
            img.thumbnail((max_px, max_px))
            self.image(img, x, y, w, h)
            self.set_draw_color(*LINE)
            self.set_line_width(0.2)
            self.rect(x, y, w, h)
        return w, h


# ---------------------------------------------------------------------- cover


def _cover(pdf: CoursePDF, course: Course) -> None:
    lang = course.materials.language
    m = course.materials
    pdf.add_page()
    y = MARGIN + 2
    y += pdf.block(MARGIN, y, CONTENT_W, tr("pdf_eyebrow", lang), 8, "B", OLIVE) + 1.5
    y += pdf.block(MARGIN, y, CONTENT_W, course.title, 20, "B") + 1.5
    date = course.created_at.strftime("%d/%m/%Y" if lang == "fr" else "%d %b %Y")
    meta = tr("pdf_meta", lang, w=f"{m.canvas_width_cm:g}",
              h=f"{m.canvas_height_cm:g}", n=len(course.steps), date=date)
    y += pdf.block(MARGIN, y, CONTENT_W, meta, 9, "", MUTED) + 3
    pdf.set_draw_color(*OLIVE)
    pdf.set_line_width(0.6)
    pdf.line(MARGIN, y, MARGIN + 40, y)
    y += 5

    # Left: the original painting.
    img_w = 158.0
    _, h = pdf.picture(storage.artwork_image_path(course.artwork_id), MARGIN, y, img_w, BODY_BOTTOM - y - 8)
    pdf.block(MARGIN, y + h + 1.5, img_w, tr("pdf_original", lang), 7.5, "I", MUTED)

    # Right: paints, brushes, colours of the painting.
    x = MARGIN + img_w + 10
    w = CONTENT_W - img_w - 10
    ry = y

    def heading(text: str) -> None:
        nonlocal ry
        ry += pdf.block(x, ry, w, text, 10.5, "B") + 2

    def swatch_grid(items: list[tuple[str, str]]) -> None:
        nonlocal ry
        col_w = w / 2
        for i, (hex_, name) in enumerate(items):
            cx = x + (i % 2) * col_w
            cy = ry + (i // 2) * 7
            pdf.swatch(cx, cy, 5, hex_)
            pdf.block(cx + 7, cy + 0.6, col_w - 8, name, 8.5)
        ry += ((len(items) + 1) // 2) * 7 + 3

    heading(tr("pdf_paints", lang))
    pig = knowledge.pigments()
    swatch_grid([(pig[p].display_hex, knowledge.pigment_name(p, lang)) for p in m.pigment_ids if p in pig])
    heading(tr("pdf_brushes", lang))
    ry += pdf.block(x, ry, w, ", ".join(knowledge.brush_text(b, "name", lang) for b in m.brush_ids), 8.5) + 4
    if course.palette_mixes:
        heading(tr("pdf_colours", lang))
        swatch_grid([(mx.target_hex, mx.target_name.capitalize()) for mx in course.palette_mixes.values()])

    notes = [course.reconstruction_disclaimer or tr("disclaimer", lang)]
    if any(s.stage_source == "mock_reconstruction" for s in course.steps):
        notes.append(tr("pdf_preview_note", lang))
    if any(s.stage_source == "inverse_painting" for s in course.steps):
        notes.append(tr("pdf_model_credit", lang))
    note_text = " ".join(notes)
    nh = pdf.block(x, 0, w, note_text, 7.5, "I", MUTED, draw=False)
    pdf.block(x, max(ry + 2, BODY_BOTTOM - nh), w, note_text, 7.5, "I", MUTED)


# ---------------------------------------------------------------------- generic table


def _table(pdf: CoursePDF, title: str, lead: str, columns: list[tuple[str, float]], rows: list, render) -> None:
    """Draws rows of a table, one row per item, never splitting a row across pages.

    render(item, xs, y, draw, scale) -> row content height. If a row is too tall for a page,
    it is drawn with smaller text."""
    def new_page() -> float:
        pdf.add_page()
        y = MARGIN + 2
        y += pdf.block(MARGIN, y, CONTENT_W, title, 15, "B") + 1
        y += pdf.block(MARGIN, y, CONTENT_W, lead, 8.5, "", MUTED) + 3
        pdf.set_fill_color(*SAND)
        pdf.rect(MARGIN, y, CONTENT_W, 7, "F")
        x = MARGIN
        for label, w in columns:
            pdf.block(x + PAD, y + 1.6, w - 2 * PAD, label, 8, "B")
            x += w
        return y + 7

    xs, x = [], MARGIN
    for _, w in columns:
        xs.append((x, w))
        x += w

    y = new_page()
    for item in rows:
        for scale in (1.0, 0.88, 0.76, 0.66):
            h = render(item, xs, y, False, scale) + 2 * PAD
            if h <= BODY_BOTTOM - (MARGIN + 30):
                break
        if y + h > BODY_BOTTOM:
            y = new_page()
        render(item, xs, y + PAD, True, scale)
        pdf.set_draw_color(*LINE)
        pdf.set_line_width(0.25)
        pdf.line(MARGIN, y + h, MARGIN + CONTENT_W, y + h)
        y += h


# ---------------------------------------------------------------------- mixes


def _mix_row(pdf: CoursePDF, course: Course, lang: str):
    first = {c.key: c for step in reversed(course.steps) for c in step.colours if c.first}

    def render(key: str, xs, y, draw: bool, s: float) -> float:
        mx, colour = course.palette_mixes[key], first.get(key)
        (x1, w1), (x2, w2), (x3, w3) = xs
        # Colour: big swatch, name, confidence.
        d = 11 * s
        if draw:
            pdf.swatch(x1 + PAD, y, d, mx.target_hex)
            if colour:
                pdf.number(x1 + PAD + d / 2, y + d / 2, colour.number, 5.4 * s)
        tx, tw = x1 + PAD + d + 3, w1 - d - 3 - 2 * PAD
        h1 = pdf.block(tx, y, tw, mx.target_name.capitalize(), 9.5 * s, "B", draw=draw)
        h1 += pdf.block(tx, y + h1 + 0.5, tw, tr(f"conf_{mx.confidence}", lang), 7.5 * s, "I",
                        OLIVE if mx.confidence == "high" else MUTED, draw=draw) + 0.5
        h1 = max(h1, d)

        # Paints: what the amounts are for, one blob per paint, the exact proportions, then the specific notes.
        h2 = 0.0
        if colour:
            h2 += pdf.block(x2 + PAD, y, w2 - 2 * PAD, colour.scope, 7.8 * s, "B", OLIVE, draw=draw) + 0.8
        h2 += pdf.blobs(x2 + PAD, y + h2, w2 - 2 * PAD, mx, colour, s, draw=draw) + 0.5
        if colour:
            h2 += pdf.block(x2 + PAD, y + h2, w2 - 2 * PAD, colour.reuse, 7.8 * s, draw=draw) + 0.5
            if len(mx.components) > 1:
                h2 += pdf.block(x2 + PAD, y + h2, w2 - 2 * PAD, tr("dose_exact", lang, ratio=mx.proportions), 7 * s, "", MUTED, draw=draw) + 0.5
        notes = [n for n in mx.notes if n != tr("test_swatch", lang)]
        for n in notes:
            h2 += pdf.block(x2 + PAD, y + h2, w2 - 2 * PAD, "– " + n, 7.3 * s, "I", MUTED, draw=draw) + 0.5

        # Adjusting.
        h3 = 0.0
        for key, text in (("lbl_lighter", mx.how_to_lighten), ("lbl_darker", mx.how_to_darken),
                          ("lbl_temp", mx.warm_cool), ("lbl_dull", mx.reduce_saturation)):
            if text:
                h3 += pdf.block(x3 + PAD, y + h3, w3 - 2 * PAD, f"{tr(key, lang)} : {text}" if lang == "fr"
                                else f"{tr(key, lang)}: {text}", 7.5 * s, draw=draw) + 0.8
        return max(h1, h2, h3)

    return render


# ---------------------------------------------------------------------- steps


def _step_row(pdf: CoursePDF, course: Course, lang: str):
    base = storage.open_course_dir(course.id)
    colon = " : " if lang == "fr" else ": "

    def labelled(x: float, y: float, w: float, key: str, text: str, draw: bool, s: float) -> float:
        if not text:
            return 0.0
        h = pdf.block(x, y, w, tr(key, lang).upper(), 6.3 * s, "B", OLIVE, draw=draw)
        h += pdf.block(x, y + h, w, text, 7.8 * s, draw=draw)
        return h + 1.6

    def render(step: CourseStep, xs, y, draw: bool, s: float) -> float:
        (xa, wa), (xb, wb), (xc, wc), (xd, wd), (xe, we) = xs

        # A. Number, title, box to tick.
        ha = pdf.block(xa + PAD, y, wa - 2 * PAD, str(step.number), 20 * s, "B", OLIVE, draw=draw)
        ha += pdf.block(xa + PAD, y + ha, wa - 2 * PAD, step.title, 9.5 * s, "B", draw=draw) + 2.5
        if draw:
            pdf.set_draw_color(*CHARCOAL)
            pdf.set_line_width(0.3)
            pdf.rect(xa + PAD, y + ha, 3.6, 3.6)
            pdf.block(xa + PAD + 5.2, y + ha - 0.1, wa - 2 * PAD - 5, tr("lbl_done", lang), 7.8, draw=True)
        ha += 4.5

        # B. Illustration + what to aim for.
        path = base / step.stage_image if step.stage_image else None
        iw, ih = pdf.picture(path, xb + PAD, y, wb - 2 * PAD, 60 * s, draw=draw)
        if draw:
            for m in markers.of_step(course, step.number):
                pdf.number(xb + PAD + m.x * iw, y + m.y * ih, m.number, 4)
        hb = ih + 1.5
        hb += pdf.block(xb + PAD, y + hb, wb - 2 * PAD, f"{tr('lbl_expected', lang)}{colon}{step.expected_result}",
                        7.3 * s, "I", MUTED, draw=draw) + 1.5
        hb += labelled(xb + PAD, y + hb, wb - 2 * PAD, "lbl_drying", " ".join(filter(None, [step.wait and tr(f"wait_{step.wait}", lang), step.drying_advice])), draw, s * 0.94)

        # C. Goal, area, brush, technique.
        hc = 0.0
        for key, text in (("lbl_goal", step.objective), ("lbl_area", step.area), ("lbl_brush", ", ".join([tr("pencil", lang) if step.stage_position == -1 else step.brush_name,
                                                                                                    *(knowledge.tool_name(x, lang).lower() for x in step.tools)])),
                          ("lbl_technique", step.technique)):
            hc += labelled(xc + PAD, y + hc, wc - 2 * PAD, key, text, draw, s)

        # D. Mixes for this step.
        hd = 0.0
        for c in step.colours:
            mx = course.palette_mixes[c.key]
            if draw:
                pdf.swatch(xd + PAD, y + hd, 6 * s, mx.target_hex)
                pdf.number(xd + PAD + 3 * s, y + hd + 3 * s, c.number, 4 * s)
            title = pdf.block(xd + PAD + 7.5 * s, y + hd + 0.8 * s, wd - 2 * PAD - 7.5 * s, mx.target_name.capitalize(), 8.3 * s, "B", draw=draw)
            hd += max(title + 0.8 * s, 6 * s) + 0.8
            if c.first:  # later on, the pot is ready: the amounts are in the table of the mixes
                hd += pdf.blobs(xd + PAD, y + hd, wd - 2 * PAD, mx, c, s * 0.92, draw=draw) + 0.4
            hd += pdf.block(xd + PAD, y + hd, wd - 2 * PAD, c.reuse, 7 * s, "I", MUTED, draw=draw) + 2.6

        # E. Instructions, then mistakes to avoid.
        he = 0.0
        for i, line in enumerate(step.instructions):
            if step.numbered_instructions:
                line = "".join(text + (f" ({n})" if n else "") for text, n in step.numbered_instructions[i])
            he += pdf.block(xe + PAD, y + he, we - 2 * PAD, f"• {line}", 8 * s, draw=draw) + 0.9
        if step.common_mistakes:
            he += 0.8
            he += pdf.block(xe + PAD, y + he, we - 2 * PAD, tr("lbl_avoid", lang).upper(), 6.3 * s, "B", OLIVE,
                            draw=draw)
            for mistake in step.common_mistakes:
                he += pdf.block(xe + PAD, y + he, we - 2 * PAD, "– " + mistake, 7.3 * s, "", MUTED, draw=draw) + 0.4
        return max(ha, hb, hc, hd, he)

    return render


# ---------------------------------------------------------------------- model to trace


def _tracing(pdf: CoursePDF, course: Course) -> None:
    """One portrait sheet at the real size of the canvas."""
    m, lang = course.materials, course.materials.language
    w, h = m.canvas_width_cm * 10, m.canvas_height_cm * 10
    pdf.add_page(orientation="P")
    pdf.tracing_sheet = True  # after add_page, which writes the footer of the page before
    x, y = (PAGE_H - w) / 2, 34.0
    pdf.block(MARGIN, MARGIN, PAGE_H - 2 * MARGIN, course.title, 14, "B")
    pdf.block(MARGIN, MARGIN + 8, PAGE_H - 2 * MARGIN, tr("pdf_tracing", lang, w=f"{m.canvas_width_cm:g}", h=f"{m.canvas_height_cm:g}"), 8.5, "", MUTED)
    pdf.image(storage.course_file(course.id, course.tracing), x, y, w, h)
    pdf.set_draw_color(*MUTED)
    pdf.set_line_width(0.2)
    pdf.rect(x, y, w, h)


def tracing_pdf(course: Course) -> bytes:
    pdf = CoursePDF(course.title, course.materials.language)
    _tracing(pdf, course)
    return bytes(pdf.output())


PRINTS = {"13x18": (130, 180), "a4": (210, 297), "30x40": (300, 400)}  # mm: the sizes of ordinary frames
PRINT_EDGE = 5  # mm of white around the picture: home printers cannot reach the edge


def print_pdf(picture: Path, size: str) -> bytes:
    """The painting alone, as large as the sheet allows. Never cropped: the white border is wider on two sides if needed."""
    with Image.open(picture) as img:
        img = img.convert("RGB")
    short, long = PRINTS[size]
    w, h = (long, short) if img.width > img.height else (short, long)
    k = min((w - 2 * PRINT_EDGE) / img.width, (h - 2 * PRINT_EDGE) / img.height)
    pdf = FPDF(orientation="P", unit="mm", format=(w, h))
    pdf.set_auto_page_break(False)
    pdf.set_image_filter("DCTDecode")
    pdf.add_page()
    pdf.image(img, (w - img.width * k) / 2, (h - img.height * k) / 2, img.width * k, img.height * k)
    return bytes(pdf.output())


# ---------------------------------------------------------------------- entry point


def course_pdf(course: Course) -> bytes:
    lang = course.materials.language
    subject = course.title
    pdf = CoursePDF(subject or tr("pdf_eyebrow", lang).capitalize(), lang)
    _cover(pdf, course)
    numbers = {c.key: c.number for s in course.steps for c in s.colours}
    in_order = sorted(course.palette_mixes, key=lambda k: numbers.get(k, 99))
    if course.palette_mixes:
        _table(pdf, tr("pdf_mixes_title", lang), tr("pdf_mixes_lead", lang),
               [(tr("col_colour", lang), 62.0), (tr("col_recipe", lang), 105.0), (tr("col_adjust", lang), CONTENT_W - 167.0)],
               in_order, _mix_row(pdf, course, lang))
    _table(pdf, tr("pdf_steps_title", lang), tr("pdf_steps_lead", lang),
           [(tr("col_step", lang), 36.0), (tr("col_canvas", lang), 64.0), (tr("col_where", lang), 50.0),
            (tr("col_mixes", lang), 52.0), (tr("col_instructions", lang), CONTENT_W - 202.0)],
           course.steps, _step_row(pdf, course, lang))
    if course.tracing:
        _tracing(pdf, course)
    return bytes(pdf.output())
