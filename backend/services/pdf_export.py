"""Printable PDF export of a finished course (A4 landscape).

Layout:
1. Cover: the original painting, the user's paints and brushes, the colours of the painting.
2. Colour mixes: one line per colour (swatch, the mix drawn as a sum of paint dots, how to adjust).
3. Steps: one line per step (illustration, area and tools, mixes, instructions, a box to tick).

All texts come from the saved course, so the PDF is in the course's language.
"""

from __future__ import annotations

import logging
from pathlib import Path

from fpdf import FPDF
from PIL import Image

from backend.schemas.course import Course, CourseStep, MixRecipe
from backend.services import knowledge, storage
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
MAX_DOTS = 6  # a paint with more parts is drawn as one dot with "×N"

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

    def equation(self, x: float, y: float, w: float, mx: "MixRecipe", s: float = 1.0, draw: bool = True,
                 names: bool = True) -> float:
        """A mix drawn as a sum: one dot per part of each paint (a big dot with "×N" when there are
        many), "+" between paints, "=" and the target colour. Short paint names under the dots,
        so the right tube is used. Wraps onto several lines; returns the height."""
        d = 3.6 * s  # dot diameter
        gap = 0.9 * s
        name_size = 5.6 * s
        sign_w = 4.2 * s
        groups: list[tuple[float, list[str], str, int]] = []  # (width, dot colours, name, parts)
        self.font(name_size)
        for c in mx.components:
            n_dots = c.parts if c.parts <= MAX_DOTS else 1
            dots_w = n_dots * d + (n_dots - 1) * gap + (self.get_string_width(f"×{c.parts}") + 1 if c.parts > MAX_DOTS else 0)
            name_w = min(22 * s, self.get_string_width(self.clean(c.name)) + 1) if names else 0
            groups.append((max(dots_w, name_w), [c.display_hex] * n_dots, c.name, c.parts))
        target_d = d * 1.7
        row_h = target_d + (name_size * PT * 2.7 if names else 0) + 1
        cx, cy = x, y
        items: list[tuple[str, object]] = []
        for i, g in enumerate(groups):
            items.append(("group", g))
            items.append(("sign", "+" if i < len(groups) - 1 else "="))
        items.append(("target", None))
        for kind, item in items:
            iw = item[0] if kind == "group" else sign_w if kind == "sign" else target_d
            if cx + iw > x + w and cx > x:
                cx, cy = x, cy + row_h
            mid = cy + target_d / 2
            if kind == "group":
                gw, colours, name, parts = item
                dx = cx
                for hex_ in colours:
                    if draw:
                        self.swatch(dx, mid - d / 2, d, hex_)
                    dx += d + gap
                if parts > MAX_DOTS and draw:
                    self.font(7.5 * s, "B")
                    self.set_xy(dx - gap + 0.4, mid - 2 * s)
                    self.cell(10, 4 * s, f"×{parts}")
                if names and draw:
                    self.block(cx - 0.5, mid + d / 2 + 0.6, gw + 1, name, name_size, "", MUTED, align="L")
            elif kind == "sign":
                if draw:
                    self.font(10 * s, "B", OLIVE)
                    self.set_xy(cx, mid - 2.4 * s)
                    self.cell(sign_w, 4.8 * s, item, align="C")
            elif draw:
                self.swatch(cx, cy, target_d, mx.target_hex)
            cx += iw + 1.2 * s
        if not mx.components:
            return self.block(x, y, w, mx.proportions, 7.5 * s, "I", MUTED, draw=draw)
        return cy - y + row_h

    def footer(self) -> None:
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
    meta = tr("pdf_meta", lang, level=tr(m.level.value, lang), w=f"{m.canvas_width_cm:g}",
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


def _mix_row(pdf: CoursePDF, lang: str):
    def render(mx: MixRecipe, xs, y, draw: bool, s: float) -> float:
        (x1, w1), (x2, w2), (x3, w3) = xs
        # Colour: big swatch, name, confidence.
        d = 11 * s
        if draw:
            pdf.swatch(x1 + PAD, y, d, mx.target_hex)
        tx, tw = x1 + PAD + d + 3, w1 - d - 3 - 2 * PAD
        h1 = pdf.block(tx, y, tw, mx.target_name.capitalize(), 9.5 * s, "B", draw=draw)
        h1 += pdf.block(tx, y + h1 + 0.5, tw, tr(f"conf_{mx.confidence}", lang), 7.5 * s, "I",
                        OLIVE if mx.confidence == "high" else MUTED, draw=draw) + 0.5
        h1 = max(h1, d)

        # Paints: drawn as a sum of dots (one dot per part), then the specific notes.
        h2 = pdf.equation(x2 + PAD, y, w2 - 2 * PAD, mx, s, draw=draw) + 1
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
        _, ih = pdf.picture(path, xb + PAD, y, wb - 2 * PAD, 60 * s, draw=draw)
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
        for k in step.color_keys:
            mx = course.palette_mixes.get(k)
            if not mx:
                continue
            hd += pdf.block(xd + PAD, y + hd, wd - 2 * PAD, mx.target_name.capitalize(), 8.3 * s, "B", draw=draw) + 0.8
            hd += pdf.equation(xd + PAD, y + hd, wd - 2 * PAD, mx, s * 0.85, draw=draw) + 2.2

        # E. Instructions, then mistakes to avoid.
        he = 0.0
        for i, line in enumerate(step.instructions, 1):
            he += pdf.block(xe + PAD, y + he, we - 2 * PAD, f"{i}. {line}", 8 * s, draw=draw) + 0.9
        if step.common_mistakes:
            he += 0.8
            he += pdf.block(xe + PAD, y + he, we - 2 * PAD, tr("lbl_avoid", lang).upper(), 6.3 * s, "B", OLIVE,
                            draw=draw)
            for mistake in step.common_mistakes:
                he += pdf.block(xe + PAD, y + he, we - 2 * PAD, "– " + mistake, 7.3 * s, "", MUTED, draw=draw) + 0.4
        return max(ha, hb, hc, hd, he)

    return render


# ---------------------------------------------------------------------- entry point


def course_pdf(course: Course) -> bytes:
    lang = course.materials.language
    subject = course.title
    pdf = CoursePDF(subject or tr("pdf_eyebrow", lang).capitalize(), lang)
    _cover(pdf, course)
    if course.palette_mixes:
        _table(pdf, tr("pdf_mixes_title", lang), tr("pdf_mixes_lead", lang),
               [(tr("col_colour", lang), 62.0), (tr("col_recipe", lang), 105.0), (tr("col_adjust", lang), CONTENT_W - 167.0)],
               list(course.palette_mixes.values()), _mix_row(pdf, lang))
    _table(pdf, tr("pdf_steps_title", lang), tr("pdf_steps_lead", lang),
           [(tr("col_step", lang), 36.0), (tr("col_canvas", lang), 64.0), (tr("col_where", lang), 50.0),
            (tr("col_mixes", lang), 52.0), (tr("col_instructions", lang), CONTENT_W - 202.0)],
           course.steps, _step_row(pdf, course, lang))
    return bytes(pdf.output())
