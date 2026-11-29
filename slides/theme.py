"""Reusable Clean Light slide theme & layout helpers for ClickHouse Workshop."""

from __future__ import annotations

import re
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml import parse_xml
from pptx.oxml.ns import nsdecls
from pptx.util import Inches, Pt

# Slide dimensions: 16:9 Widescreen
SLIDE_W = Inches(13.333)
SLIDE_H = Inches(7.5)

# Clean Light Palette (ODT-template friendly + ClickHouse Gold accent)
C_WHITE = RGBColor(0xFF, 0xFF, 0xFF)
C_BG_SUBTLE = RGBColor(0xF8, 0xFA, 0xFC)  # Slate 50
C_BORDER = RGBColor(0xE2, 0xE8, 0xF0)     # Slate 200
C_TEXT = RGBColor(0x0F, 0x17, 0x2A)       # Slate 900
C_MUTED = RGBColor(0x47, 0x55, 0x69)      # Slate 600
C_LIGHT_TEXT = RGBColor(0x94, 0xA3, 0xB8) # Slate 400
C_GOLD = RGBColor(0xF5, 0xB8, 0x00)       # ClickHouse Gold
C_GOLD_BG = RGBColor(0xFF, 0xFB, 0xEB)    # Amber 50
C_BLUE = RGBColor(0x25, 0x63, 0xEB)       # Blue 600
C_BLUE_BG = RGBColor(0xEF, 0xF6, 0xFF)    # Blue 50
C_RED = RGBColor(0xDC, 0x26, 0x26)        # Red 600
C_RED_BG = RGBColor(0xFE, 0xF2, 0xF2)     # Red 50
C_GREEN = RGBColor(0x16, 0xA3, 0x4A)      # Green 600
C_GREEN_BG = RGBColor(0xF0, 0xFD, 0xF4)   # Green 50
C_DARK = RGBColor(0x0F, 0x17, 0x2A)       # Dark Navy for Cover / Code
C_CODE_BG = RGBColor(0x1E, 0x29, 0x3B)    # Slate 800
C_CODE_FG = RGBColor(0xF8, 0xFA, 0xFC)    # Slate 50

FONT_BODY = "Noto Sans"
FONT_THAI = "Noto Sans Thai"
FONT_MONO = "DejaVu Sans Mono"


def _apply_cs_font(run, cs_font: str = FONT_THAI):
    """Set Complex Script (<a:cs>) font so Thai uses Noto Sans Thai while Latin uses Noto Sans."""
    rPr = run._r.get_or_add_rPr()
    for child in list(rPr):
        if child.tag.endswith("}cs"):
            rPr.remove(child)
    rPr.append(parse_xml(f'<a:cs {nsdecls("a")} typeface="{cs_font}"/>'))

FOOTER_TEXT = "Real-Time Analytics with ClickHouse (v26.8 LTS) · ShopFlow Workshop"


def new_presentation() -> Presentation:
    prs = Presentation()
    prs.slide_width = SLIDE_W
    prs.slide_height = SLIDE_H
    return prs


def save_presentation(prs: Presentation, out_path) -> None:
    """Ensure every text run has <a:cs typeface='Noto Sans Thai'/> and save."""
    for slide in prs.slides:
        for shape in slide.shapes:
            if shape.has_text_frame:
                for p in shape.text_frame.paragraphs:
                    for r in p.runs:
                        _apply_cs_font(r)
            if shape.has_table:
                for row in shape.table.rows:
                    for cell in row.cells:
                        for p in cell.text_frame.paragraphs:
                            for r in p.runs:
                                _apply_cs_font(r)
    prs.save(str(out_path))


def _blank_slide(prs: Presentation):
    return prs.slides.add_slide(prs.slide_layouts[6])


def _set_bg(slide, color: RGBColor):
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = color


def _set_notes(slide, notes: str):
    if notes:
        notes_slide = slide.notes_slide
        notes_slide.notes_text_frame.text = notes.strip()


def _add_rect(slide, left, top, width, height, fill_color: RGBColor, line_color: RGBColor | None = None, line_pt: float = 1.0):
    shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, left, top, width, height)
    shape.shadow.inherit = False
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill_color
    if line_color is not None:
        shape.line.color.rgb = line_color
        shape.line.width = Pt(line_pt)
    else:
        shape.line.fill.background()
    return shape


def _add_round_rect(slide, left, top, width, height, fill_color: RGBColor, line_color: RGBColor | None = None, line_pt: float = 1.0):
    shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, left, top, width, height)
    shape.shadow.inherit = False
    shape.adjustments[0] = 0.04
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill_color
    if line_color is not None:
        shape.line.color.rgb = line_color
        shape.line.width = Pt(line_pt)
    else:
        shape.line.fill.background()
    return shape


def _write_rich_runs(p, text: str, font_size: int, default_color: RGBColor = C_TEXT, font_name: str = FONT_BODY, base_bold: bool = False):
    """Supports **bold** and `code` inline markup."""
    tokens = re.split(r"(\*\*.*?\*\*|`.*?`)", text)
    for tok in tokens:
        if not tok:
            continue
        run = p.add_run()
        if tok.startswith("**") and tok.endswith("**"):
            run.text = tok[2:-2]
            run.font.name = font_name
            run.font.size = Pt(font_size)
            run.font.bold = True
            run.font.color.rgb = default_color
            _apply_cs_font(run)
        elif tok.startswith("`") and tok.endswith("`"):
            run.text = tok[1:-1]
            run.font.name = FONT_MONO
            run.font.size = Pt(max(font_size - 1, 11))
            run.font.bold = base_bold
            run.font.color.rgb = C_BLUE
            _apply_cs_font(run)
        else:
            run.text = tok
            run.font.name = font_name
            run.font.size = Pt(font_size)
            run.font.bold = base_bold
            run.font.color.rgb = default_color
            _apply_cs_font(run)


def _add_header_and_footer(prs: Presentation, slide, kicker: str, title: str):
    # Top thin gold accent strip
    _add_rect(slide, Inches(0), Inches(0), SLIDE_W, Inches(0.08), C_GOLD)

    # Kicker
    tb_k = slide.shapes.add_textbox(Inches(0.75), Inches(0.30), Inches(11.8), Inches(0.32))
    tf_k = tb_k.text_frame
    tf_k.word_wrap = True
    tf_k.margin_left = tf_k.margin_top = tf_k.margin_right = tf_k.margin_bottom = 0
    pk = tf_k.paragraphs[0]
    rk = pk.add_run()
    rk.text = kicker.upper()
    rk.font.name = FONT_BODY
    rk.font.size = Pt(12)
    rk.font.bold = True
    rk.font.color.rgb = C_BLUE

    # Title
    tb_t = slide.shapes.add_textbox(Inches(0.75), Inches(0.60), Inches(11.8), Inches(0.68))
    tf_t = tb_t.text_frame
    tf_t.word_wrap = True
    tf_t.margin_left = tf_t.margin_top = tf_t.margin_right = tf_t.margin_bottom = 0
    pt = tf_t.paragraphs[0]
    rt = pt.add_run()
    rt.text = title
    rt.font.name = FONT_BODY
    rt.font.size = Pt(28)
    rt.font.bold = True
    rt.font.color.rgb = C_TEXT

    # Divider line
    _add_rect(slide, Inches(0.75), Inches(1.32), Inches(11.83), Inches(0.02), C_BORDER)

    # Footer
    tb_f = slide.shapes.add_textbox(Inches(0.75), Inches(7.05), Inches(10.0), Inches(0.30))
    tf_f = tb_f.text_frame
    tf_f.margin_left = tf_f.margin_top = tf_f.margin_right = tf_f.margin_bottom = 0
    pf = tf_f.paragraphs[0]
    rf = pf.add_run()
    rf.text = FOOTER_TEXT
    rf.font.name = FONT_BODY
    rf.font.size = Pt(10)
    rf.font.color.rgb = C_LIGHT_TEXT

    # Slide number
    slide_num = len(prs.slides)
    tb_n = slide.shapes.add_textbox(Inches(11.5), Inches(7.05), Inches(1.08), Inches(0.30))
    tf_n = tb_n.text_frame
    tf_n.margin_left = tf_n.margin_top = tf_n.margin_right = tf_n.margin_bottom = 0
    pn = tf_n.paragraphs[0]
    pn.alignment = PP_ALIGN.RIGHT
    rn = pn.add_run()
    rn.text = str(slide_num)
    rn.font.name = FONT_BODY
    rn.font.size = Pt(10)
    rn.font.bold = True
    rn.font.color.rgb = C_MUTED


def add_cover_slide(prs: Presentation, title: str, subtitle: str, meta: str, notes: str = ""):
    slide = _blank_slide(prs)
    _set_bg(slide, C_WHITE)

    # Left vertical accent bar
    _add_rect(slide, Inches(0), Inches(0), Inches(0.32), SLIDE_H, C_GOLD)
    _add_rect(slide, Inches(0.32), Inches(0), Inches(0.08), SLIDE_H, C_DARK)

    # Badge
    badge = _add_round_rect(slide, Inches(1.0), Inches(1.45), Inches(3.6), Inches(0.45), C_GOLD_BG, C_GOLD, 1.2)
    tf_b = badge.text_frame
    tf_b.vertical_anchor = MSO_ANCHOR.MIDDLE
    pb = tf_b.paragraphs[0]
    pb.alignment = PP_ALIGN.CENTER
    rb = pb.add_run()
    rb.text = "HANDS-ON PRODUCTION WORKSHOP"
    rb.font.name = FONT_BODY
    rb.font.size = Pt(12)
    rb.font.bold = True
    rb.font.color.rgb = C_TEXT

    # Main title
    tb = slide.shapes.add_textbox(Inches(1.0), Inches(2.15), Inches(11.3), Inches(1.9))
    tf = tb.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    r = p.add_run()
    r.text = title
    r.font.name = FONT_BODY
    r.font.size = Pt(42)
    r.font.bold = True
    r.font.color.rgb = C_TEXT

    # Subtitle
    tb2 = slide.shapes.add_textbox(Inches(1.0), Inches(4.15), Inches(11.0), Inches(1.0))
    tf2 = tb2.text_frame
    tf2.word_wrap = True
    p2 = tf2.paragraphs[0]
    r2 = p2.add_run()
    r2.text = subtitle
    r2.font.name = FONT_BODY
    r2.font.size = Pt(22)
    r2.font.color.rgb = C_MUTED

    # Meta strip
    _add_rect(slide, Inches(1.0), Inches(5.65), Inches(11.2), Inches(0.03), C_BORDER)
    tb3 = slide.shapes.add_textbox(Inches(1.0), Inches(5.85), Inches(11.2), Inches(0.8))
    tf3 = tb3.text_frame
    tf3.word_wrap = True
    p3 = tf3.paragraphs[0]
    r3 = p3.add_run()
    r3.text = meta
    r3.font.name = FONT_BODY
    r3.font.size = Pt(14)
    r3.font.color.rgb = C_MUTED

    _set_notes(slide, notes)
    return slide


def add_section_slide(prs: Presentation, module_code: str, title: str, time_str: str, objective: str, notes: str = ""):
    slide = _blank_slide(prs)
    _set_bg(slide, C_BG_SUBTLE)

    # Top gold bar
    _add_rect(slide, Inches(0), Inches(0), SLIDE_W, Inches(0.12), C_GOLD)

    # Module pill
    pill = _add_round_rect(slide, Inches(0.95), Inches(1.75), Inches(1.8), Inches(0.55), C_DARK)
    tf_p = pill.text_frame
    tf_p.vertical_anchor = MSO_ANCHOR.MIDDLE
    pp = tf_p.paragraphs[0]
    pp.alignment = PP_ALIGN.CENTER
    rp = pp.add_run()
    rp.text = module_code
    rp.font.name = FONT_BODY
    rp.font.size = Pt(18)
    rp.font.bold = True
    rp.font.color.rgb = C_GOLD

    # Time label next to pill
    tb_tm = slide.shapes.add_textbox(Inches(2.95), Inches(1.85), Inches(8.0), Inches(0.4))
    tf_tm = tb_tm.text_frame
    ptm = tf_tm.paragraphs[0]
    rtm = ptm.add_run()
    rtm.text = time_str
    rtm.font.name = FONT_BODY
    rtm.font.size = Pt(15)
    rtm.font.bold = True
    rtm.font.color.rgb = C_MUTED

    # Title
    tb = slide.shapes.add_textbox(Inches(0.95), Inches(2.55), Inches(11.4), Inches(1.5))
    tf = tb.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    r = p.add_run()
    r.text = title
    r.font.name = FONT_BODY
    r.font.size = Pt(38)
    r.font.bold = True
    r.font.color.rgb = C_TEXT

    # Objective box
    box = _add_round_rect(slide, Inches(0.95), Inches(4.45), Inches(11.4), Inches(1.55), C_WHITE, C_BORDER, 1.2)
    _add_rect(slide, Inches(0.95), Inches(4.45), Inches(0.10), Inches(1.55), C_BLUE)
    tf_o = box.text_frame
    tf_o.word_wrap = True
    tf_o.margin_left = Inches(0.32)
    tf_o.margin_right = Inches(0.28)
    tf_o.margin_top = Inches(0.22)
    po0 = tf_o.paragraphs[0]
    ro0 = po0.add_run()
    ro0.text = "LEARNING OBJECTIVE"
    ro0.font.name = FONT_BODY
    ro0.font.size = Pt(11)
    ro0.font.bold = True
    ro0.font.color.rgb = C_BLUE

    po1 = tf_o.add_paragraph()
    po1.space_before = Pt(6)
    _write_rich_runs(po1, objective, 18, C_TEXT)

    _set_notes(slide, notes)
    return slide


def add_bullets_slide(
    prs: Presentation,
    kicker: str,
    title: str,
    bullets: list[str],
    callout: tuple[str, str, str] | None = None,
    notes: str = "",
):
    """callout: (kind: 'tip'|'warn'|'info', label, text)"""
    slide = _blank_slide(prs)
    _set_bg(slide, C_WHITE)
    _add_header_and_footer(prs, slide, kicker, title)

    body_h = Inches(4.15) if callout else Inches(5.35)
    tb = slide.shapes.add_textbox(Inches(0.85), Inches(1.55), Inches(11.6), body_h)
    tf = tb.text_frame
    tf.word_wrap = True

    font_sz = 19 if len(bullets) <= 5 else 17
    for idx, item in enumerate(bullets):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        p.space_before = Pt(0 if idx == 0 else 12)
        p.space_after = Pt(4)
        bullet_run = p.add_run()
        bullet_run.text = "▪  "
        bullet_run.font.name = FONT_BODY
        bullet_run.font.size = Pt(font_sz)
        bullet_run.font.bold = True
        bullet_run.font.color.rgb = C_GOLD
        _write_rich_runs(p, item, font_sz, C_TEXT)

    if callout:
        kind, label, text = callout
        palette = {
            "tip": (C_GREEN_BG, C_GREEN),
            "warn": (C_RED_BG, C_RED),
            "info": (C_BLUE_BG, C_BLUE),
        }
        bg_c, ac_c = palette.get(kind, (C_GOLD_BG, C_GOLD))
        box = _add_round_rect(slide, Inches(0.85), Inches(5.78), Inches(11.63), Inches(1.08), bg_c, ac_c, 1.0)
        _add_rect(slide, Inches(0.85), Inches(5.78), Inches(0.10), Inches(1.08), ac_c)
        tf_c = box.text_frame
        tf_c.word_wrap = True
        tf_c.vertical_anchor = MSO_ANCHOR.MIDDLE
        tf_c.margin_left = Inches(0.28)
        tf_c.margin_right = Inches(0.24)
        pc = tf_c.paragraphs[0]
        rl = pc.add_run()
        rl.text = f"{label}: "
        rl.font.name = FONT_BODY
        rl.font.size = Pt(15)
        rl.font.bold = True
        rl.font.color.rgb = ac_c
        _write_rich_runs(pc, text, 15, C_TEXT)

    _set_notes(slide, notes)
    return slide


def add_two_col_slide(
    prs: Presentation,
    kicker: str,
    title: str,
    left_title: str,
    left_items: list[str],
    right_title: str,
    right_items: list[str],
    left_color: RGBColor = C_BLUE,
    right_color: RGBColor = C_GOLD,
    footer_note: str | None = None,
    notes: str = "",
):
    slide = _blank_slide(prs)
    _set_bg(slide, C_WHITE)
    _add_header_and_footer(prs, slide, kicker, title)

    card_h = Inches(4.55) if footer_note else Inches(5.15)
    col_w = Inches(5.65)

    for col_idx, (c_left, c_title, c_items, accent) in enumerate([
        (Inches(0.75), left_title, left_items, left_color),
        (Inches(6.93), right_title, right_items, right_color),
    ]):
        card = _add_round_rect(slide, c_left, Inches(1.58), col_w, card_h, C_BG_SUBTLE, C_BORDER, 1.0)
        _add_rect(slide, c_left, Inches(1.58), col_w, Inches(0.08), accent)

        tb_ct = slide.shapes.add_textbox(c_left + Inches(0.28), Inches(1.80), col_w - Inches(0.56), Inches(0.45))
        tf_ct = tb_ct.text_frame
        tf_ct.word_wrap = True
        pct = tf_ct.paragraphs[0]
        rct = pct.add_run()
        rct.text = c_title
        rct.font.name = FONT_BODY
        rct.font.size = Pt(19)
        rct.font.bold = True
        rct.font.color.rgb = C_TEXT

        tb_ci = slide.shapes.add_textbox(c_left + Inches(0.28), Inches(2.35), col_w - Inches(0.56), card_h - Inches(0.95))
        tf_ci = tb_ci.text_frame
        tf_ci.word_wrap = True
        fs = 16 if max(len(left_items), len(right_items)) <= 5 else 14
        for idx, item in enumerate(c_items):
            p = tf_ci.paragraphs[0] if idx == 0 else tf_ci.add_paragraph()
            p.space_before = Pt(0 if idx == 0 else 9)
            r_b = p.add_run()
            r_b.text = "• "
            r_b.font.name = FONT_BODY
            r_b.font.size = Pt(fs)
            r_b.font.bold = True
            r_b.font.color.rgb = accent
            _write_rich_runs(p, item, fs, C_TEXT)

    if footer_note:
        box = _add_round_rect(slide, Inches(0.75), Inches(6.25), Inches(11.83), Inches(0.65), C_GOLD_BG, C_GOLD, 1.0)
        tf_n = box.text_frame
        tf_n.word_wrap = True
        tf_n.vertical_anchor = MSO_ANCHOR.MIDDLE
        tf_n.margin_left = Inches(0.22)
        pn = tf_n.paragraphs[0]
        _write_rich_runs(pn, footer_note, 14, C_TEXT)

    _set_notes(slide, notes)
    return slide


def add_code_slide(
    prs: Presentation,
    kicker: str,
    title: str,
    subtitle: str,
    code: str,
    takeaway: str | None = None,
    notes: str = "",
):
    slide = _blank_slide(prs)
    _set_bg(slide, C_WHITE)
    _add_header_and_footer(prs, slide, kicker, title)

    if subtitle:
        tb_s = slide.shapes.add_textbox(Inches(0.75), Inches(1.42), Inches(11.83), Inches(0.40))
        tf_s = tb_s.text_frame
        tf_s.word_wrap = True
        ps = tf_s.paragraphs[0]
        _write_rich_runs(ps, subtitle, 15, C_MUTED)
        code_top = Inches(1.88)
    else:
        code_top = Inches(1.55)

    code_h = Inches(4.05) if takeaway else Inches(5.05)
    box = _add_round_rect(slide, Inches(0.75), code_top, Inches(11.83), code_h, C_CODE_BG)
    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_left = Inches(0.28)
    tf.margin_right = Inches(0.28)
    tf.margin_top = Inches(0.22)
    tf.margin_bottom = Inches(0.20)

    lines = code.strip("\n").split("\n")
    code_font_sz = 13 if len(lines) <= 15 else (11 if len(lines) <= 21 else 10)
    for idx, line in enumerate(lines):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        p.space_before = Pt(0)
        p.space_after = Pt(2)
        r = p.add_run()
        r.text = line
        r.font.name = FONT_MONO
        r.font.size = Pt(code_font_sz)
        if line.lstrip().startswith("--") or line.lstrip().startswith("#"):
            r.font.color.rgb = C_LIGHT_TEXT
        else:
            r.font.color.rgb = C_CODE_FG

    if takeaway:
        tbox = _add_round_rect(slide, Inches(0.75), Inches(6.05), Inches(11.83), Inches(0.85), C_BLUE_BG, C_BLUE, 1.0)
        _add_rect(slide, Inches(0.75), Inches(6.05), Inches(0.10), Inches(0.85), C_BLUE)
        tf_t = tbox.text_frame
        tf_t.word_wrap = True
        tf_t.vertical_anchor = MSO_ANCHOR.MIDDLE
        tf_t.margin_left = Inches(0.26)
        pt = tf_t.paragraphs[0]
        _write_rich_runs(pt, takeaway, 14, C_TEXT)

    _set_notes(slide, notes)
    return slide


def add_table_slide(
    prs: Presentation,
    kicker: str,
    title: str,
    headers: list[str],
    rows: list[list[str]],
    col_widths: list[float] | None = None,
    footnote: str | None = None,
    notes: str = "",
):
    slide = _blank_slide(prs)
    _set_bg(slide, C_WHITE)
    _add_header_and_footer(prs, slide, kicker, title)

    n_rows = len(rows) + 1
    n_cols = len(headers)
    total_w = 11.83
    table_h = min(4.85, 0.52 + len(rows) * 0.62)

    table_shape = slide.shapes.add_table(n_rows, n_cols, Inches(0.75), Inches(1.58), Inches(total_w), Inches(table_h))
    table = table_shape.table

    if col_widths:
        for i, w in enumerate(col_widths):
            table.columns[i].width = Inches(w)
    else:
        eq = total_w / n_cols
        for i in range(n_cols):
            table.columns[i].width = Inches(eq)

    # Header row
    for c_idx, h_text in enumerate(headers):
        cell = table.cell(0, c_idx)
        cell.fill.solid()
        cell.fill.fore_color.rgb = C_DARK
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        tf = cell.text_frame
        tf.word_wrap = True
        p = tf.paragraphs[0]
        r = p.add_run()
        r.text = h_text
        r.font.name = FONT_BODY
        r.font.size = Pt(14)
        r.font.bold = True
        r.font.color.rgb = C_WHITE

    # Body rows
    body_fs = 14 if len(rows) <= 6 else 12
    for r_idx, row in enumerate(rows):
        bg = C_WHITE if r_idx % 2 == 0 else C_BG_SUBTLE
        for c_idx, val in enumerate(row):
            cell = table.cell(r_idx + 1, c_idx)
            cell.fill.solid()
            cell.fill.fore_color.rgb = bg
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            tf = cell.text_frame
            tf.word_wrap = True
            p = tf.paragraphs[0]
            _write_rich_runs(p, val, body_fs, C_TEXT, base_bold=(c_idx == 0))

    if footnote:
        tb_fn = slide.shapes.add_textbox(Inches(0.75), Inches(6.48), Inches(11.83), Inches(0.45))
        tf_fn = tb_fn.text_frame
        tf_fn.word_wrap = True
        pfn = tf_fn.paragraphs[0]
        _write_rich_runs(pfn, footnote, 13, C_MUTED)

    _set_notes(slide, notes)
    return slide


def add_lab_slide(
    prs: Presentation,
    kicker: str,
    title: str,
    duration: str,
    command: str,
    steps: list[str],
    expected: list[str],
    notes: str = "",
    steps_heading: str = "ขั้นตอนลงมือทำ (Hands-On Steps)",
    expected_heading: str = "จุดตรวจ & ผลที่ต้องเห็น (Checkpoint)",
):
    slide = _blank_slide(prs)
    _set_bg(slide, C_WHITE)
    _add_header_and_footer(prs, slide, kicker, title)

    # Duration + Command bar
    bar = _add_round_rect(slide, Inches(0.75), Inches(1.48), Inches(11.83), Inches(0.62), C_DARK)
    tf_b = bar.text_frame
    tf_b.vertical_anchor = MSO_ANCHOR.MIDDLE
    tf_b.margin_left = Inches(0.24)
    pb = tf_b.paragraphs[0]
    r1 = pb.add_run()
    r1.text = f"⏱ {duration}   |   "
    r1.font.name = FONT_BODY
    r1.font.size = Pt(14)
    r1.font.bold = True
    r1.font.color.rgb = C_GOLD
    r2 = pb.add_run()
    r2.text = command
    r2.font.name = FONT_MONO
    r2.font.size = Pt(13)
    r2.font.color.rgb = C_CODE_FG

    # Left: Steps
    l_card = _add_round_rect(slide, Inches(0.75), Inches(2.28), Inches(6.35), Inches(4.55), C_BG_SUBTLE, C_BORDER, 1.0)
    _add_rect(slide, Inches(0.75), Inches(2.28), Inches(6.35), Inches(0.08), C_BLUE)
    tb_l = slide.shapes.add_textbox(Inches(1.0), Inches(2.48), Inches(5.85), Inches(4.2))
    tf_l = tb_l.text_frame
    tf_l.word_wrap = True
    pl0 = tf_l.paragraphs[0]
    rl0 = pl0.add_run()
    rl0.text = steps_heading
    rl0.font.name = FONT_BODY
    rl0.font.size = Pt(17)
    rl0.font.bold = True
    rl0.font.color.rgb = C_BLUE
    for idx, st in enumerate(steps, start=1):
        p = tf_l.add_paragraph()
        p.space_before = Pt(10)
        rn = p.add_run()
        rn.text = f"{idx}. "
        rn.font.name = FONT_BODY
        rn.font.size = Pt(15)
        rn.font.bold = True
        rn.font.color.rgb = C_TEXT
        _write_rich_runs(p, st, 15, C_TEXT)

    # Right: Expected / Checkpoint
    r_card = _add_round_rect(slide, Inches(7.35), Inches(2.28), Inches(5.23), Inches(4.55), C_GREEN_BG, C_GREEN, 1.0)
    _add_rect(slide, Inches(7.35), Inches(2.28), Inches(5.23), Inches(0.08), C_GREEN)
    tb_r = slide.shapes.add_textbox(Inches(7.60), Inches(2.48), Inches(4.73), Inches(4.2))
    tf_r = tb_r.text_frame
    tf_r.word_wrap = True
    pr0 = tf_r.paragraphs[0]
    rr0 = pr0.add_run()
    rr0.text = expected_heading
    rr0.font.name = FONT_BODY
    rr0.font.size = Pt(17)
    rr0.font.bold = True
    rr0.font.color.rgb = C_GREEN
    for ex in expected:
        p = tf_r.add_paragraph()
        p.space_before = Pt(10)
        rc = p.add_run()
        rc.text = "✓ "
        rc.font.name = FONT_BODY
        rc.font.size = Pt(15)
        rc.font.bold = True
        rc.font.color.rgb = C_GREEN
        _write_rich_runs(p, ex, 15, C_TEXT)

    _set_notes(slide, notes)
    return slide
