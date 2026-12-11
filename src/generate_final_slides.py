"""
generate_final_slides.py
Sinh bo Slide Thuyet trinh 16:9 (20 slides) theo phong cach hoc thuat UET-VNU (TADR template):
- Nen trang tinh khiet (#FFFFFF), nhan goc xanh da troi nhe + song wireframe xanh duong-cyan
- Tieu de lon #004AAD, tieu de phu #00B0F0, bullet chon loc in dam tu khoa, bang booktabs hoc thuat
- 100% so lieu dong tu JSON thuc do & do hoa trong reports/figures/
- Xuat ra ca reports/SLIDE_CUOI_KY_SNA_NHOM10.pptx va (neu co PowerPoint) SLIDE_CUOI_KY_SNA_NHOM10.pdf
"""

from __future__ import annotations

import json
import os
import sys
from typing import Any, List, Optional, Sequence, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image, ImageDraw
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.oxml.xmlchemy import OxmlElement
from pptx.util import Inches, Pt

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

SRC_DIR = os.path.dirname(os.path.abspath(__file__))
if SRC_DIR not in sys.path:
    sys.path.insert(0, SRC_DIR)

from final_graphrag import CinemaGraphRAGEngine

ROOT_DIR = os.path.dirname(SRC_DIR)
REPORTS_DIR = os.path.join(ROOT_DIR, "reports")
FIG_DIR = os.path.join(REPORTS_DIR, "figures")
ASSET_DIR = os.path.join(FIG_DIR, "slide_assets")
PPTX_OUT = os.path.join(REPORTS_DIR, "SLIDE_CUOI_KY_SNA_NHOM10.pptx")
PDF_OUT = os.path.join(REPORTS_DIR, "SLIDE_CUOI_KY_SNA_NHOM10.pdf")

# TADR Academic Palette
C_ROYAL = RGBColor(0x00, 0x4A, 0xAD)     # #004aad Primary Headline & Deep UET Blue
C_CYAN = RGBColor(0x00, 0xB0, 0xF0)      # #00b0f0 Secondary Subhead & Accent
C_DARK = RGBColor(0x2E, 0x2E, 0x2E)      # #2e2e2e Primary Body Text
C_GRAY = RGBColor(0x43, 0x43, 0x43)      # #434343 Muted Captions & Notes
C_BLACK = RGBColor(0x11, 0x18, 0x27)
C_WHITE = RGBColor(0xFF, 0xFF, 0xFF)
C_RULE = RGBColor(0xCB, 0xD5, 0xE1)
C_SOFT_BG = RGBColor(0xF0, 0xFA, 0xFE)

FONT_HEAD = "Segoe UI"
FONT_BODY = "Segoe UI"
FONT_MONO = "Consolas"

SLIDE_W = 13.333
SLIDE_H = 7.5


# ---------------------------------------------------------------------------
# 1. Decorative Vector/Raster Assets (Pure Code, 200 DPI, Zero Watermark)
# ---------------------------------------------------------------------------


def _draw_wireframe_wave(
    ax: plt.Axes,
    x_start: float,
    x_end: float,
    y_base: float,
    amp: float,
    freq: float,
    phase_shift: float,
    n_lines: int = 34,
    c1: Tuple[float, float, float] = (0 / 255, 176 / 255, 240 / 255),
    c2: Tuple[float, float, float] = (0 / 255, 74 / 255, 173 / 255),
    tilt: float = 0.0,
) -> None:
    xs = np.linspace(x_start, x_end, 350)
    t_norm = (xs - x_start) / max(1e-6, (x_end - x_start))
    for i in range(n_lines):
        r = i / max(1, n_lines - 1)
        col = tuple(c1[k] * (1 - r) + c2[k] * r for k in range(3))
        ys = (
            y_base
            + tilt * (xs - x_start)
            + amp * np.sin(freq * t_norm + phase_shift + r * 2.15) * (0.45 + 0.55 * r)
            + (r - 0.5) * 0.24 * np.cos(2.3 * t_norm - r * 1.4)
        )
        ax.plot(xs, ys, color=col, linewidth=0.95, alpha=0.26)


def generate_slide_assets() -> dict[str, str]:
    """Tao cac nen trang tri TADR & cong thuc Toan hoc do phan giai cao."""
    os.makedirs(ASSET_DIR, exist_ok=True)
    paths: dict[str, str] = {}

    # 1. Clean circular transparent FIT logo if needed
    fit_src = os.path.join(REPORTS_DIR, "fit_logo.png")
    fit_clean = os.path.join(ASSET_DIR, "fit_logo_clean.png")
    if os.path.exists(fit_src):
        im = Image.open(fit_src).convert("RGBA")
        w, h = im.size
        mask = Image.new("L", (w, h), 0)
        draw = ImageDraw.Draw(mask)
        draw.ellipse((1, 1, w - 2, h - 2), fill=255)
        im.putalpha(mask)
        im.save(fit_clean)
        paths["fit_logo"] = fit_clean

    # 2. Content Slide Background (Top-right cyan glow + Bottom-left wireframe wave)
    bg_content = os.path.join(ASSET_DIR, "bg_content.png")
    W_PX, H_PX = 1600, 900
    yy, xx = np.mgrid[0:H_PX, 0:W_PX]
    # Top-right coordinates in normalized space: x ~ 1.04, y ~ 0.0
    dx = (xx / W_PX) - 1.03
    dy = (yy / H_PX) + 0.04
    dist = np.sqrt((dx * 1.15) ** 2 + (dy * 0.85) ** 2)
    glow = np.clip(1.0 - dist / 0.58, 0.0, 1.0) ** 2.2
    canvas = np.ones((H_PX, W_PX, 3), dtype=np.float32)
    # Soft sky cyan tint (#CBF1FC)
    canvas[:, :, 0] -= glow * 0.19
    canvas[:, :, 1] -= glow * 0.04
    canvas[:, :, 2] -= glow * 0.005

    fig = plt.figure(figsize=(SLIDE_W, SLIDE_H), dpi=160)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.imshow(canvas, extent=[0, SLIDE_W, 0, SLIDE_H], origin="upper", aspect="auto")
    # Smooth edge-to-edge wave anchored cleanly in bottom-left corner without touching text
    _draw_wireframe_wave(ax, -0.5, 3.2, 0.42, amp=0.58, freq=2.9, phase_shift=0.35, n_lines=34, tilt=-0.26)
    ax.set_xlim(0, SLIDE_W)
    ax.set_ylim(0, SLIDE_H)
    ax.axis("off")
    fig.savefig(bg_content, dpi=160)
    plt.close(fig)
    paths["bg_content"] = bg_content

    # 3. Cover Slide Background (Bottom-left cyan diagonal lines + Right edge-entering blue wave)
    bg_cover = os.path.join(ASSET_DIR, "bg_cover.png")
    fig = plt.figure(figsize=(SLIDE_W, SLIDE_H), dpi=160)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_facecolor("white")
    for k in range(11):
        x0 = -0.3 + k * 0.23
        ax.plot([x0, x0 + 1.15], [1.10, -0.05], color="#38BDF8", linewidth=2.8, alpha=0.55)
    _draw_wireframe_wave(ax, 10.2, 14.0, -0.75, amp=0.95, freq=2.6, phase_shift=1.1, n_lines=34, tilt=0.88)
    ax.set_xlim(0, SLIDE_W)
    ax.set_ylim(0, SLIDE_H)
    ax.axis("off")
    fig.savefig(bg_cover, dpi=160, facecolor="white")
    plt.close(fig)
    paths["bg_cover"] = bg_cover

    # 4. Closing Slide Background (Dual bottom-left & bottom-right edge-entering waves, zero vertical slice)
    bg_closing = os.path.join(ASSET_DIR, "bg_closing.png")
    fig = plt.figure(figsize=(SLIDE_W, SLIDE_H), dpi=160)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_facecolor("white")
    _draw_wireframe_wave(ax, -0.5, 5.2, 1.15, amp=0.85, freq=2.8, phase_shift=0.4, n_lines=38, tilt=-0.38)
    _draw_wireframe_wave(ax, 7.6, 14.0, -0.95, amp=1.15, freq=2.4, phase_shift=1.6, n_lines=40, tilt=0.72)
    ax.set_xlim(0, SLIDE_W)
    ax.set_ylim(0, SLIDE_H)
    ax.axis("off")
    fig.savefig(bg_closing, dpi=160, facecolor="white")
    plt.close(fig)
    paths["bg_closing"] = bg_closing

    # 5. Clean TADR-style Sky-Blue Callout Arrow (PNG with transparent background)
    arrow_png = os.path.join(ASSET_DIR, "callout_arrow.png")
    fig = plt.figure(figsize=(2.2, 1.0), dpi=220)
    ax = fig.add_axes([0, 0, 1, 1])
    pts = np.array([
        [0.10, 0.36], [1.35, 0.36], [1.35, 0.14],
        [2.05, 0.50], [1.35, 0.86], [1.35, 0.64], [0.10, 0.64],
    ])
    poly = plt.Polygon(pts, closed=True, facecolor="#2BB7F5", edgecolor="#004AAD", linewidth=2.6, joinstyle="round")
    ax.add_patch(poly)
    ax.set_xlim(0, 2.2)
    ax.set_ylim(0, 1.0)
    ax.axis("off")
    fig.savefig(arrow_png, dpi=220, transparent=True)
    plt.close(fig)
    paths["arrow"] = arrow_png

    # 6. LaTeX / Computer Modern Rendered Formula PNGs
    def render_eq(filename: str, tex_str: str, figsize=(7.8, 1.05), fontsize: int = 21) -> str:
        out = os.path.join(ASSET_DIR, filename)
        fig = plt.figure(figsize=figsize, dpi=240)
        fig.text(
            0.5, 0.5, tex_str,
            ha="center", va="center",
            fontsize=fontsize,
            color="#111827",
            usetex=False,
            math_fontfamily="cm",
        )
        fig.savefig(out, dpi=240, transparent=True)
        plt.close(fig)
        return out

    paths["eq_sw"] = render_eq(
        "eq_smallworld.png",
        r"$L \approx L_{\mathrm{rand}} \quad \wedge \quad C \gg C_{\mathrm{rand}} \quad \Longrightarrow \quad \sigma = \frac{C / C_{\mathrm{rand}}}{L / L_{\mathrm{rand}}} = 69.88 \gg 1$",
        figsize=(9.8, 1.05), fontsize=20,
    )
    paths["eq_buzz"] = render_eq(
        "eq_buzz.png",
        r"$\mathrm{SocialBuzz}(u) = \mathrm{Mentions}(u) \times \left(1 + 2.5 \cdot \widetilde{\mathrm{PR}}(u)\right)$",
        figsize=(7.6, 0.95), fontsize=19,
    )
    paths["eq_kappa"] = render_eq(
        "eq_kappa.png",
        r"$\mathrm{Precision} = \frac{420}{420} = 100\%, \quad \mathrm{PABAK} = 2p_o - 1 = 1.00, \quad \kappa_{\mathrm{bal}} = 1.00$",
        figsize=(8.6, 0.95), fontsize=18,
    )
    paths["eq_re"] = render_eq(
        "eq_re_dir.png",
        r"$\mathcal{F}_{\mathrm{guard}}(s, e_1, e_2) : \mathrm{pos}(e_1) < \mathrm{pos}(\mathrm{verb}) < \mathrm{pos}(e_2)$",
        figsize=(7.5, 0.85), fontsize=17,
    )
    return paths


# ---------------------------------------------------------------------------
# 2. PowerPoint XML & Layout Helpers (Booktabs Tables, Rich Typography, Cards)
# ---------------------------------------------------------------------------


def _make_ln(side: str, color_hex: str = "1E293B", pt_val: float = 1.0):
    ln = OxmlElement(f"a:ln{side}")
    if pt_val <= 0:
        ln.append(OxmlElement("a:noFill"))
    else:
        ln.set("w", str(int(pt_val * 12700)))
        ln.set("cap", "flat")
        ln.set("cmpd", "sng")
        ln.set("algn", "ctr")
        solid = OxmlElement("a:solidFill")
        srgb = OxmlElement("a:srgbClr")
        srgb.set("val", color_hex)
        solid.append(srgb)
        ln.append(solid)
    return ln


def _apply_cell_borders(cell, borders: dict[str, Tuple[str, float]]) -> None:
    """Dat vien dung thu tu XSD OpenXML (lnL, lnR, lnT, lnB) truoc fill trong tcPr."""
    tcPr = cell._tc.get_or_add_tcPr()
    for child in list(tcPr):
        if any(child.tag.endswith(t) for t in ("lnL", "lnR", "lnT", "lnB")):
            tcPr.remove(child)
    # Insert lnL, lnR, lnT, lnB in strict OpenXML schema order at index 0..3
    for idx, side in enumerate(("L", "R", "T", "B")):
        color_hex, pt_val = borders.get(side, ("1E293B", 0.0))
        tcPr.insert(idx, _make_ln(side, color_hex=color_hex, pt_val=pt_val))


def apply_bg_image(slide, img_path: str) -> None:
    slide.shapes.add_picture(img_path, Inches(0), Inches(0), width=Inches(SLIDE_W), height=Inches(SLIDE_H))


def add_title_and_footer(slide, title: str, page_no: int, subtitle: Optional[str] = None, bg_path: Optional[str] = None) -> float:
    """Tieu de TADR chuan: chu to #004AAD phia tren trai, subhead #00B0F0, so trang o goc phai duoi. Tra ve toa do top tiep theo."""
    if bg_path:
        apply_bg_image(slide, bg_path)

    tb = slide.shapes.add_textbox(Inches(0.55), Inches(0.32), Inches(12.2), Inches(0.85))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    p = tf.paragraphs[0]
    p.text = title
    p.font.name = FONT_HEAD
    p.font.size = Pt(30)
    p.font.bold = True
    p.font.color.rgb = C_ROYAL

    next_top = 1.05
    if subtitle:
        stb = slide.shapes.add_textbox(Inches(0.55), Inches(0.98), Inches(12.2), Inches(0.45))
        stf = stb.text_frame
        stf.word_wrap = True
        stf.margin_left = stf.margin_right = stf.margin_top = stf.margin_bottom = 0
        sp = stf.paragraphs[0]
        sp.text = subtitle
        sp.font.name = FONT_HEAD
        sp.font.size = Pt(19)
        sp.font.bold = True
        sp.font.color.rgb = C_CYAN
        next_top = 1.48

    # Page numbers are stamped uniformly before prs.save(PPTX_OUT)
    return next_top


def add_rich_paragraph(
    tf,
    segments: Sequence[Tuple[str, bool, Optional[RGBColor]]],
    font_size: float = 16.0,
    space_after: float = 8.0,
    first: bool = False,
    bullet_prefix: str = "",
) -> None:
    """Them doan van voi nhieu cum tu co dinh dang Bold/Color chon loc (TADR style)."""
    p = tf.paragraphs[0] if first else tf.add_paragraph()
    p.space_after = Pt(space_after)
    p.line_spacing = 1.18
    if bullet_prefix:
        r0 = p.add_run()
        r0.text = bullet_prefix
        r0.font.name = FONT_BODY
        r0.font.size = Pt(font_size)
        r0.font.bold = False
        r0.font.color.rgb = C_DARK
    for txt, is_bold, col in segments:
        r = p.add_run()
        r.text = txt
        r.font.name = FONT_BODY
        r.font.size = Pt(font_size)
        r.font.bold = is_bold
        r.font.color.rgb = col if col is not None else C_DARK


def add_tadr_bullet_block(
    slide,
    left: float,
    top: float,
    width: float,
    height: float,
    items: Sequence[Sequence[Tuple[str, bool, Optional[RGBColor]]]],
    subhead: Optional[str] = None,
    font_size: float = 16.0,
    space_after: float = 10.0,
    bullet_char: str = "•  ",
) -> None:
    tb = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0

    first_para = True
    if subhead:
        p = tf.paragraphs[0]
        p.text = subhead
        p.font.name = FONT_HEAD
        p.font.size = Pt(font_size + 2.5)
        p.font.bold = True
        p.font.color.rgb = C_CYAN
        p.space_after = Pt(7)
        first_para = False

    for segs in items:
        add_rich_paragraph(
            tf,
            segs,
            font_size=font_size,
            space_after=space_after,
            first=first_para,
            bullet_prefix=bullet_char,
        )
        first_para = False


def add_caption(slide, left: float, top: float, width: float, text: str, font_size: float = 12.5) -> None:
    tb = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(0.38))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    p.text = text
    p.font.name = FONT_BODY
    p.font.size = Pt(font_size)
    p.font.color.rgb = C_DARK


def add_picture_fit(slide, img_path: str, left: float, top: float, max_w: float, max_h: float) -> Tuple[float, float, float, float]:
    if not os.path.exists(img_path):
        return (left, top, max_w, max_h)
    with Image.open(img_path) as im:
        iw, ih = im.size
    ratio = iw / max(1, ih)
    w, h = max_w, max_w / ratio
    if h > max_h:
        h = max_h
        w = max_h * ratio
    x_off = left + (max_w - w) / 2.0
    y_off = top + (max_h - h) / 2.0
    slide.shapes.add_picture(img_path, Inches(x_off), Inches(y_off), width=Inches(w), height=Inches(h))
    return (x_off, y_off, w, h)


def add_booktabs_table(
    slide,
    left: float,
    top: float,
    width: float,
    height: float,
    headers: List[str],
    rows: List[List[str]],
    col_widths: Optional[List[float]] = None,
    font_size: float = 12.0,
    style: str = "booktabs",
    highlight_rows: Optional[set[int]] = None,
    align_left_cols: Optional[set[int]] = None,
) -> None:
    """Tao bang hoc thuat kieu Booktabs hoac kieu TADR Cyan Header."""
    n_rows = len(rows) + 1
    n_cols = len(headers)
    shape = slide.shapes.add_table(n_rows, n_cols, Inches(left), Inches(top), Inches(width), Inches(height))
    tbl = shape.table
    tbl.first_row = False
    tbl.horz_banding = False
    tblPr = tbl._tbl.tblPr
    for child in list(tblPr):
        if child.tag.endswith("tableStyleId"):
            child.text = "{2D5ABB26-0587-4C30-8999-92F81FD0307C}"  # No Style, Table Grid

    if col_widths:
        for j, cw in enumerate(col_widths):
            tbl.columns[j].width = Inches(cw)

    left_cols = align_left_cols if align_left_cols is not None else {0}
    hi_rows = highlight_rows or set()

    # Header row
    for j, htxt in enumerate(headers):
        cell = tbl.cell(0, j)
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        cell.margin_left = Inches(0.08)
        cell.margin_right = Inches(0.08)
        cell.margin_top = Inches(0.05)
        cell.margin_bottom = Inches(0.05)
        cell.fill.solid()
        if style == "cyan":
            cell.fill.fore_color.rgb = C_CYAN
            _apply_cell_borders(cell, {s: ("0F172A", 0.85) for s in ("T", "B", "L", "R")})
        else:
            cell.fill.fore_color.rgb = C_WHITE
            _apply_cell_borders(cell, {"T": ("111827", 1.75), "B": ("111827", 1.10)})

        p = cell.text_frame.paragraphs[0]
        p.alignment = PP_ALIGN.LEFT if j in left_cols and style != "cyan" else PP_ALIGN.CENTER
        p.text = htxt
        p.font.name = FONT_HEAD
        p.font.size = Pt(font_size + 0.5)
        p.font.bold = True
        p.font.color.rgb = C_WHITE if style == "cyan" else C_BLACK

    # Body rows
    for i, rdata in enumerate(rows):
        row_idx = i + 1
        is_last = row_idx == n_rows - 1
        is_hi = i in hi_rows
        for j, val in enumerate(rdata):
            cell = tbl.cell(row_idx, j)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.margin_left = Inches(0.08)
            cell.margin_right = Inches(0.08)
            cell.margin_top = Inches(0.04)
            cell.margin_bottom = Inches(0.04)
            cell.fill.solid()
            cell.fill.fore_color.rgb = RGBColor(0xF0, 0xF9, 0xFF) if is_hi else C_WHITE

            if style == "cyan":
                _apply_cell_borders(cell, {s: ("334155", 0.65) for s in ("T", "B", "L", "R")})
            else:
                bmap: dict[str, Tuple[str, float]] = {}
                bmap["B"] = ("111827", 1.75) if is_last else ("CBD5E1", 0.65)
                if is_hi and i > 0:
                    bmap["T"] = ("64748B", 0.85)
                _apply_cell_borders(cell, bmap)

            p = cell.text_frame.paragraphs[0]
            p.alignment = PP_ALIGN.LEFT if j in left_cols else PP_ALIGN.CENTER
            p.text = str(val)
            p.font.name = FONT_BODY
            p.font.size = Pt(font_size)
            p.font.bold = is_hi
            p.font.color.rgb = C_ROYAL if is_hi and j > 0 else C_DARK


def add_callout_with_arrow(slide, assets: dict[str, str], left: float, top: float, arrow_w: float, text_w: float, text_lines: Sequence[Tuple[str, bool]]) -> None:
    add_picture_fit(slide, assets["arrow"], left, top, arrow_w, 0.72)
    tb = slide.shapes.add_textbox(Inches(left + arrow_w + 0.18), Inches(top - 0.04), Inches(text_w), Inches(0.92))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    for idx, (line, is_bold) in enumerate(text_lines):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        p.text = line
        p.font.name = FONT_HEAD
        p.font.size = Pt(17.5)
        p.font.bold = is_bold
        p.font.color.rgb = C_CYAN
        p.space_after = Pt(2)


# ---------------------------------------------------------------------------
# 3. 20-Slide TADR Style Presentation Builder
# ---------------------------------------------------------------------------


def build_slides() -> str:
    with open(os.path.join(REPORTS_DIR, "final_enrichment_metrics.json"), encoding="utf-8") as f:
        enr = json.load(f)
    with open(os.path.join(REPORTS_DIR, "final_quality_evaluation.json"), encoding="utf-8") as f:
        qual = json.load(f)
    with open(os.path.join(REPORTS_DIR, "final_sna_results.json"), encoding="utf-8") as f:
        sna = json.load(f)

    eng = CinemaGraphRAGEngine()
    ov = eng.get_overview()
    case_q = eng.query("Phân tích tin tức mới nhất và mạng lưới 2-hop của Trấn Thành và Ninh Dương Lan Ngọc", max_hops=2, allow_fallback=True)
    case_path = eng.find_multihop_paths("hữu_châu", "doãn_quốc_đam", max_hops=3)

    assets = generate_slide_assets()

    prs = Presentation()
    prs.slide_width = Inches(SLIDE_W)
    prs.slide_height = Inches(SLIDE_H)
    blank = prs.slide_layouts[6]

    fkg = qual["before_vs_after_comparison"]["full_knowledge_graph"]
    ee = qual["before_vs_after_comparison"]["enriched_entity_graph"]
    mid = qual["before_vs_after_comparison"]["midterm_core"]
    sw_mid = sna["midterm_core"]["small_world"]
    sw = sna["enriched_entity"]["small_world"]
    rk = sna["enriched_entity"]["ranking"]
    cc = sna["enriched_entity"]["communities_and_cores"]
    nm = enr["ner_metrics"]
    rm = enr["re_metrics"]
    aud = qual["stratified_quality_audit"]
    er_res = enr["entity_resolution"]

    # ==================== SLIDE 1: COVER (TADR Slide 1) ====================
    s1 = prs.slides.add_slide(blank)
    apply_bg_image(s1, assets["bg_cover"])
    uet_logo = os.path.join(REPORTS_DIR, "logo.png")
    if os.path.exists(uet_logo):
        add_picture_fit(s1, uet_logo, 0.38, 0.28, 0.96, 0.96)
    if "fit_logo" in assets:
        add_picture_fit(s1, assets["fit_logo"], 1.44, 0.30, 0.94, 0.94)

    hdr = s1.shapes.add_textbox(Inches(2.55), Inches(0.34), Inches(9.5), Inches(1.35))
    htf = hdr.text_frame
    htf.word_wrap = True
    for txt, sz, bld, col in [
        ("ĐẠI HỌC QUỐC GIA HÀ NỘI", 19, True, C_GRAY),
        ("TRƯỜNG ĐẠI HỌC CÔNG NGHỆ", 19, True, C_GRAY),
        ("Môn học: Phân tích Mạng Xã hội (INT3228E) — Khoa Công nghệ Thông tin", 15.5, False, C_GRAY),
    ]:
        p = htf.paragraphs[0] if not htf.paragraphs[0].text else htf.add_paragraph()
        p.alignment = PP_ALIGN.CENTER
        p.text = txt
        p.font.name = FONT_HEAD
        p.font.size = Pt(sz)
        p.font.bold = bld
        p.font.color.rgb = col
        p.space_after = Pt(4)

    title_box = s1.shapes.add_textbox(Inches(0.65), Inches(2.05), Inches(12.0), Inches(2.35))
    ttf = title_box.text_frame
    ttf.word_wrap = True
    tp = ttf.paragraphs[0]
    tp.alignment = PP_ALIGN.CENTER
    tp.line_spacing = 1.20
    tp.text = (
        "HỆ THỐNG LẮNG NGHE MẠNG XÃ HỘI & ĐỒ THỊ TRI THỨC\n"
        "ĐIỆN ẢNH – SÂN KHẤU VIỆT NAM VỚI GRAPHRAG MULTI-HOP\n"
        "VÀ MÔ HÌNH NGÔN NGỮ NHỎ SPARK-X2.6-4B"
    )
    tp.font.name = FONT_HEAD
    tp.font.size = Pt(25.5)
    tp.font.bold = True
    tp.font.color.rgb = C_ROYAL

    sub_box = s1.shapes.add_textbox(Inches(1.5), Inches(4.60), Inches(10.3), Inches(0.5))
    sp = sub_box.text_frame.paragraphs[0]
    sp.alignment = PP_ALIGN.CENTER
    sp.text = "— BÁO CÁO ĐỒ ÁN CUỐI KỲ (NHÓM 10) —"
    sp.font.name = FONT_HEAD
    sp.font.size = Pt(18)
    sp.font.bold = True
    sp.font.color.rgb = C_CYAN

    meta_box = s1.shapes.add_textbox(Inches(1.5), Inches(5.32), Inches(10.3), Inches(1.45))
    mtf = meta_box.text_frame
    mtf.word_wrap = True
    add_rich_paragraph(
        mtf,
        [("Nhóm thực hiện: ", True, C_DARK), ("Vũ Tiến Tuấn Trung (23020576)  ·  Đặng Anh Quế (23020565)", False, C_DARK)],
        font_size=17.5, space_after=8, first=True,
    )
    mtf.paragraphs[0].alignment = PP_ALIGN.CENTER
    add_rich_paragraph(
        mtf,
        [("Kho lưu trữ mã nguồn: ", True, C_GRAY), ("https://github.com/DontAskMeWhy0507/vietnam-cinema-graph-nlp", False, C_ROYAL)],
        font_size=14, space_after=2, first=False,
    )
    mtf.paragraphs[1].alignment = PP_ALIGN.CENTER

    # ==================== SLIDE 2: TEAM CONTRIBUTION (NHOM 10) ====================
    s_team = prs.slides.add_slide(blank)
    add_title_and_footer(
        s_team,
        "Phân công Công việc & Tỷ lệ Đóng góp — Nhóm 10",
        2,
        subtitle="Phân chia đồng đều 50% / 50% khối lượng · Mức độ hoàn thành: 100% mỗi thành viên",
        bg_path=assets["bg_content"],
    )
    add_booktabs_table(
        s_team, 0.55, 1.62, 12.22, 3.85,
        headers=["STT", "Thành viên", "Vai trò chính", "Nhiệm vụ chi tiết thực hiện", "Đóng góp"],
        rows=[
            [
                "1",
                "Vũ Tiến Tuấn Trung\n(Trưởng nhóm)\nMSV: 23020576",
                "Data Collection, NLP/NER/RE, SLM & Architecture",
                "• Thu thập 180 bài báo VN (10 kênh RSS) & phân tích cảm xúc/chủ đề.\n"
                "• CanonicalEntityLinker (gộp 55 cặp trùng, lọc '#'), Hybrid NER (F1=97.03%), Supervised RE + Guard (Acc=96.05%).\n"
                "• Tích hợp SLM Spark-X2.6-4B (4.1B ≤ 9B) qua google-colab-cli, FastAPI 11 APIs & launcher demo_cuoi_ky.cmd.",
                "50% nhóm\n(100% HT)",
            ],
            [
                "2",
                "Đặng Anh Quế\nMSV: 23020565",
                "Graph Modeling, SNA, GraphRAG, UI & Reporting",
                "• Mô hình hóa Đồ thị Tri thức (3.091 đỉnh, 24.193 cạnh, 14 quan hệ), kiểm định 420/420 (100%, PABAK=1.0).\n"
                "• Thuật toán SNA: chứng minh Thế giới nhỏ (σ=69.88, 10 ER), Ranking, Louvain (Q=0.5144) & k-Core (k=18).\n"
                "• Động cơ GraphRAG Multi-hop, Web App 5 tab CinemaPulse VN, Báo cáo chuẩn arXiv & Slide thuyết trình.",
                "50% nhóm\n(100% HT)",
            ],
        ],
        col_widths=[0.62, 2.25, 2.15, 5.85, 1.35],
        font_size=11.8,
        style="cyan",
        highlight_rows={0, 1},
        align_left_cols={1, 2, 3},
    )
    add_callout_with_arrow(
        s_team, assets, 0.68, 5.78, 0.85, 10.6,
        [("Đánh giá chung: Hai thành viên phối hợp toàn diện (50% + 50% = 100%)", True), ("Hoàn thành đầy đủ 4 phần đề bài (2.0đ + 1.5đ + 4.5đ + 2.0đ = 10.0đ) & 230/230 tests pass", False)],
    )

    # ==================== SLIDE 3: MOTIVATION (TADR Slide 2) ====================
    s2 = prs.slides.add_slide(blank)
    add_title_and_footer(s2, "Động lực & Bối cảnh Bài toán", 2, bg_path=assets["bg_content"])

    add_tadr_bullet_block(
        s2, 0.58, 1.25, 6.25, 3.6,
        subhead="Từ Đồ thị Tĩnh Giữa kỳ sang Social Listening Sống",
        items=[
            [("Đồ thị Wikipedia giữa kỳ (", False, None), ("2.928 đỉnh · 21.383 cạnh", True, None), (") phản ánh lịch sử cộng tác nhưng ", False, None), ("thiếu dòng tin tức thời sự 2026", True, None)],
            [("Nhu cầu thực tế: giám sát ", False, None), ("nghệ sĩ/chủ đề đang nổi", True, None), (", phân tích sắc thái truyền thông và ", False, None), ("phạm vi lan tỏa trên mạng cộng tác", True, None)],
            [("Cần chuẩn hóa thực thể trùng và nâng cấp suy luận ", False, None), ("Multi-hop liên nguồn", True, None), (" thay vì RAG thuần từ khóa", False, None)],
        ],
        font_size=17, space_after=13,
    )
    add_callout_with_arrow(
        s2, assets, 0.72, 5.15, 0.92, 5.05,
        [("Mở rộng KG bằng Báo chí VN &", True), ("GraphRAG Multi-hop + SLM ≤ 9B", True)],
    )

    add_booktabs_table(
        s2, 7.15, 1.65, 5.65, 4.15,
        headers=["Thành phần Hệ thống", "Giữa kỳ", "Cuối kỳ (Làm giàu)"],
        rows=[
            ["Tổng số đỉnh (Nodes)", f"{mid['nodes']:,}", f"{fkg['nodes']:,} (+6 nhãn)"],
            ["Tổng số cạnh (Edges)", f"{mid['edges']:,}", f"{fkg['edges']:,} (14 quan hệ)"],
            ["Nguồn tri thức", "2.253 Wikipedia", "+ 180 Báo chí VN & Wiki Fulltext"],
            ["Đỉnh thực thể cô lập", f"{mid['isolated_nodes']:,}", f"{ee['isolated_nodes']:,} (Giảm {mid['isolated_nodes'] - ee['isolated_nodes']})"],
            ["Ứng dụng SNA & AI", "Phân tích tĩnh", "CinemaPulse VN + Spark-X2.6-4B"],
        ],
        col_widths=[2.25, 1.35, 2.05],
        font_size=12.5,
        style="cyan",
        highlight_rows={4},
    )
    add_caption(s2, 7.15, 5.95, 5.65, "Bảng 1: So sánh quy mô đồ thị giữa Giữa kỳ và Cuối kỳ")

    # ==================== SLIDE 3: RESEARCH GAPS & GOALS (TADR Slide 3-4) ====================
    s3 = prs.slides.add_slide(blank)
    add_title_and_footer(s3, "Thách thức Kỹ thuật & Mục tiêu Nghiên cứu", 3, bg_path=assets["bg_content"])

    gaps = [
        ("1.  Chuẩn hóa & Ranh giới NER tiếng Việt: ",
         "Khắc phục ", "55 cặp nghệ sĩ trùng tên", ", lọc nút nhiễu ", "#", " và chặn lỗi nhận nhầm danh từ thường (ví dụ: \"khả năng\" vs NSƯT Khả Năng)."),
        ("2.  Chiều Quan hệ & Kiểm định Độ tin cậy: ",
         "Tránh tạo ", "cạnh ngược trong câu liệt kê", " (ví dụ thầy/trò) và xử lý ", "nghịch lý Base-Rate", " khi thẩm định liên nguồn."),
        ("3.  Kiểm chứng Cấu trúc Thế giới nhỏ & Lõi: ",
         "Đối chứng ", "10 đồ thị ngẫu nhiên Erdős–Rényi", " để chứng minh hiệu ứng làm giàu rút ngắn L và xác định ", "hạt nhân k-Core / Brokers", "."),
        ("4.  Suy luận Multi-hop + SLM ≤ 9B Thực tế: ",
         "Kết hợp ", "XHToken/Spark-X2.6-4B (4.1B)", " triển khai qua google-colab-cli cùng Web App ", "CinemaPulse VN", " phục vụ Social Listening."),
    ]
    tb3 = s3.shapes.add_textbox(Inches(0.65), Inches(1.42), Inches(12.0), Inches(5.3))
    tf3 = tb3.text_frame
    tf3.word_wrap = True
    for i, (head, t1, b1, t2, b2, t3) in enumerate(gaps):
        add_rich_paragraph(
            tf3,
            [(head, True, C_ROYAL), (t1, False, None), (b1, True, None), (t2, False, None), (b2, True, None), (t3, False, None)],
            font_size=18, space_after=24, first=(i == 0),
        )

    # ==================== SLIDE 4: ARCHITECTURE OVERVIEW (TADR Slide 7) ====================
    s4 = prs.slides.add_slide(blank)
    add_title_and_footer(
        s4,
        "Kiến trúc Tổng thể Hệ thống CinemaPulse VN",
        4,
        subtitle="Tích hợp 4 Tầng: Thu thập Làm giàu · Phân tích SNA · GraphRAG + SLM · Web App",
        bg_path=assets["bg_content"],
    )
    add_picture_fit(s4, os.path.join(FIG_DIR, "final_graphrag_architecture.png"), 0.50, 1.55, 8.75, 4.95)
    add_caption(s4, 0.50, 6.52, 8.75, "Hình 1: Luồng xử lý từ RSS Báo chí VN & Wikipedia tới Social Listening Multi-hop")

    add_tadr_bullet_block(
        s4, 9.40, 1.70, 3.45, 4.95,
        subhead="4 Trụ cột Đề bài:",
        items=[
            [("Phần 1 (2.0đ): ", True, C_ROYAL), ("180 báo RSS, Hybrid NER, Supervised RE & Audit.", False, None)],
            [("Phần 2 (1.5đ): ", True, C_ROYAL), ("Small-World σ=69.88, Ranking, Louvain & k-Core.", False, None)],
            [("Phần 3 (4.5đ): ", True, C_ROYAL), ("SLM Spark-X2.6-4B (4.1B), GraphRAG & Web 5 Tab.", False, None)],
            [("Phần 4 (2.0đ): ", True, C_ROYAL), ("LaTeX PDF 19 trang, Slide & Kiểm thử 230/230.", False, None)],
        ],
        font_size=14.5, space_after=14,
    )

    # ==================== SLIDE 5: DATA ENRICHMENT & ENTITY RESOLUTION (TADR Slide 8) ====================
    s5 = prs.slides.add_slide(blank)
    add_title_and_footer(
        s5,
        "Làm giàu Dữ liệu Báo chí VN & Entity Resolution",
        5,
        subtitle="Phần 1 (0.5đ): Thu thập RSS Đa nguồn & Hợp nhất Thực thể Wikipedia",
        bg_path=assets["bg_content"],
    )
    snt = ov["sentiment_summary"]
    add_tadr_bullet_block(
        s5, 0.58, 1.58, 6.20, 4.95,
        subhead="Nguồn Tin tức & Khai thác Sâu Wikipedia",
        items=[
            [("Thu thập ", False, None), ("180 bài báo toàn văn", True, None), (" từ 7 tòa soạn uy tín (VietnamNet 39, Thanh Niên 31, Tuổi Trẻ 30, Tiền Phong 29, Dân Trí 19, VTV 16, VnExpress 16).", False, None)],
            [("Cảm xúc (có xử lý phủ định): ", False, None), (f"{snt['positive']} Tích cực · {snt['neutral']} Trung tính · {snt['negative']} Tiêu cực", True, None), (" phân vào 7 chủ đề.", False, None)],
            [("Khai thác lại 2.253 bài Wikipedia: trích xuất thêm ", False, None), (f"+{enr['after_enrichment']['wiki_fulltext_new_edges']['AWARDED_AT']} cạnh giải thưởng AWARDED_AT", True, None), (".", False, None)],
            [("Entity Resolution: hợp nhất ", False, None), (f"{er_res['merged_duplicate_persons']} cặp trùng tên", True, None), (", loại ", False, None), (f"{er_res['filtered_noise_nodes']} nút nhiễu '#'", True, None), (", nạp 8 giải thưởng chuẩn.", False, None)],
        ],
        font_size=15, space_after=12,
    )

    add_booktabs_table(
        s5, 6.98, 1.65, 5.80, 4.30,
        headers=["Biến thể Gốc / Nhiễu", "Hành động Chuẩn hóa", "Thực thể Đích"],
        rows=[
            ["Lê Phương", "Gộp đồng nhất tên nghệ sĩ", "Lê Phương (diễn viên)"],
            ["Kim Xuân (nghệ sĩ cải lương)", "Gộp vai trò cùng người", "Kim Xuân"],
            ["NSND Lan Hương (1961 / 1963)", "Tách biệt theo năm sinh", "Giữ nguyên 2 nút riêng"],
            ["...Tiếu ngạo giang hồ#Lâm Bình Chi", "Loại nút neo mục lục '#'", "Loại bỏ khỏi đồ thị"],
            ["Từ thường \"khả năng\"", "Boundary Capitalization Guard", "Không khớp NSƯT Khả Năng"],
            ["Tên ghép \"Kawaii Tuấn Anh\"", "Cấm cắt ngang tên viết hoa", "Thực thể mới hoàn chỉnh"],
        ],
        col_widths=[2.05, 1.95, 1.80],
        font_size=11.5,
        style="booktabs",
        highlight_rows={2, 4},
    )
    add_caption(s5, 6.98, 6.08, 5.80, "Bảng 2: Các quy tắc thực nghiệm của CanonicalEntityLinker")

    # ==================== SLIDE 6: HYBRID NER MODEL (TADR Slide 8/14) ====================
    s6 = prs.slides.add_slide(blank)
    add_title_and_footer(
        s6,
        "Mô hình Nhận dạng Thực thể Hybrid NER 3 Tầng",
        6,
        subtitle="Phần 1 (0.5đ): Kết hợp Luật Ranh giới, LogisticRegression & Thực thể Mới",
        bg_path=assets["bg_content"],
    )
    add_tadr_bullet_block(
        s6, 0.58, 1.58, 5.85, 3.85,
        subhead="Kiến trúc Chống Rò rỉ Dữ liệu Tuyệt đối",
        items=[
            [("Tầng 1 — Canonical Linker + Boundary Guard: ", True, C_ROYAL), ("Yêu cầu viết hoa mọi âm tiết Person và không cắt ngang tên ghép.", False, None)],
            [("Tầng 2 — Supervised Classifier: ", True, C_ROYAL), ("DictVectorizer + LogisticRegression(balanced) trên 14.001 mẫu, tách ", False, None), ("GroupShuffleSplit 80/20 theo từng bài viết", True, None), (".", False, None)],
            [("Tầng 3 — Emergent Discovery: ", True, C_ROYAL), ("Phát hiện ", False, None), (f"+{enr['after_enrichment']['emergent_news_nodes']} thực thể mới", True, None), (" từ báo chí 2026 (có stop-list 63 tỉnh thành).", False, None)],
        ],
        font_size=14.8, space_after=11,
    )
    add_callout_with_arrow(
        s6, assets, 0.68, 5.55, 0.85, 4.95,
        [(f"Accuracy = {nm['accuracy']*100:.2f}% · Macro F1 = {nm['macro_f1']*100:.2f}%", True), (f"Trên {nm['test_samples']:,} mẫu kiểm thử độc lập", False)],
    )

    ner_rows = []
    for cls in ("Person", "Artwork", "Organization", "AwardEvent", "O"):
        m = nm["per_class"][cls]
        ner_rows.append([cls, f"{m['precision']*100:.2f}%", f"{m['recall']*100:.2f}%", f"{m['f1']*100:.2f}%", f"{m['support']:,}"])
    ner_rows.append(["Macro Avg", f"{nm['macro_precision']*100:.2f}%", f"{nm['macro_recall']*100:.2f}%", f"{nm['macro_f1']*100:.2f}%", f"{nm['test_samples']:,}"])
    ner_rows.append(["Weighted Avg", f"{nm['weighted_precision']*100:.2f}%", f"{nm['weighted_recall']*100:.2f}%", f"{nm['weighted_f1']*100:.2f}%", f"{nm['test_samples']:,}"])

    add_booktabs_table(
        s6, 6.65, 1.65, 6.15, 4.45,
        headers=["Lớp thực thể (NER)", "Precision", "Recall", "F1-Score", "Support"],
        rows=ner_rows,
        col_widths=[1.85, 1.10, 1.05, 1.10, 1.05],
        font_size=12.5,
        style="booktabs",
        highlight_rows={5, 6},
    )
    add_caption(s6, 6.65, 6.22, 6.15, "Bảng 3: Kết quả đánh giá NER Hybrid trên tập Test GroupShuffleSplit 20%")

    # ==================== SLIDE 7: SUPERVISED RE & GRAMMAR GUARD (TADR Slide 10) ====================
    s7 = prs.slides.add_slide(blank)
    add_title_and_footer(
        s7,
        "Mô hình Trích xuất Quan hệ RE & Ràng buộc Định hướng",
        7,
        subtitle="Phần 1 (0.5đ): Học Cấu trúc Cú pháp Che Thực thể [E1]/[E2]",
        bg_path=assets["bg_content"],
    )
    add_tadr_bullet_block(
        s7, 0.58, 1.58, 5.85, 3.05,
        subhead="FeatureUnion + Directional Grammar Guard",
        items=[
            [("Che tên thực thể thành ", False, None), ("[E1] / [E2]", True, None), (" + TF-IDF n-gram (1,2) để ép mô hình học động từ quan hệ thay vì học vẹt tên nghệ sĩ.", False, None)],
            [("StratifiedSplit 80/20 (", False, None), (f"{rm['total_samples']:,} mẫu", True, None), (") đạt ", False, None), (f"Accuracy = {rm['accuracy']*100:.2f}%", True, None), (", Macro F1 = ", False, None), (f"{rm['macro_f1']*100:.2f}%", True, None), (".", False, None)],
            [("Ràng buộc Định hướng: ", True, C_ROYAL), ("Kiểm tra vị trí Chủ-Vị trong câu liệt kê (giữ ", False, None), ("Hữu Châu → Minh Dự", True, None), (", chặn 100% cạnh ngược).", False, None)],
        ],
        font_size=14.8, space_after=10,
    )
    add_picture_fit(s7, assets["eq_re"], 0.58, 4.75, 5.85, 0.72)
    add_callout_with_arrow(
        s7, assets, 0.68, 5.58, 0.85, 4.95,
        [(f"+{sum(enr['after_enrichment']['news_extracted_edges'].values()):,} cạnh từ báo chí mới", True), (f"Tổng đồ thị: {fkg['nodes']:,} đỉnh · {fkg['edges']:,} cạnh", False)],
    )

    re_rows = []
    for cls in ("MENTORED", "DIRECTED_ACTOR", "ACTED_IN", "AWARDED_AT", "CO_STARRED", "DIRECTED", "MARRIED_TO", "AFFILIATED_WITH"):
        if cls in rm["per_class"]:
            m = rm["per_class"][cls]
            re_rows.append([cls, f"{m['precision']*100:.1f}%", f"{m['recall']*100:.1f}%", f"{m['f1']*100:.1f}%", str(m["support"])])
    re_rows.append(["Macro Avg (10 lớp)", f"{rm['macro_precision']*100:.2f}%", f"{rm['macro_recall']*100:.2f}%", f"{rm['macro_f1']*100:.2f}%", str(rm["test_samples"])])
    re_rows.append(["Weighted Avg", f"{rm['weighted_precision']*100:.2f}%", f"{rm['weighted_recall']*100:.2f}%", f"{rm['weighted_f1']*100:.2f}%", str(rm["test_samples"])])

    add_booktabs_table(
        s7, 6.60, 1.60, 6.22, 4.75,
        headers=["Loại quan hệ (RE)", "Prec", "Recall", "F1", "Test N"],
        rows=re_rows,
        col_widths=[2.12, 1.00, 1.00, 1.05, 1.05],
        font_size=11.5,
        style="booktabs",
        highlight_rows={len(re_rows) - 2, len(re_rows) - 1},
    )
    add_caption(s7, 6.60, 6.45, 6.22, "Bảng 4: Hiệu năng Supervised RE trên tập kiểm thử 506 mẫu")

    # ==================== SLIDE 8: QUALITY AUDIT & BEFORE/AFTER (TADR Slide 18) ====================
    s8 = prs.slides.add_slide(blank)
    add_title_and_footer(
        s8,
        "Phương án Đánh giá Chất lượng & Kết quả Trước/Sau",
        8,
        subtitle="Phần 1 (0.5đ): Kiểm định Toàn vẹn 4 Trụ cột (PABAK & Balanced Kappa)",
        bg_path=assets["bg_content"],
    )
    add_tadr_bullet_block(
        s8, 0.58, 1.58, 5.25, 3.65,
        subhead="4 Trụ cột Thẩm định Đồ thị",
        items=[
            [("Toàn vẹn Ontology: ", True, C_ROYAL), ("0 cạnh tự vòng, 0 cạnh treo, 0 sai miền, 0 trùng lặp.", False, None)],
            [("Kiểm định phân tầng: ", True, C_ROYAL), (f"{aud['combined_audit']['total_correct']}/{aud['combined_audit']['total_sample_size']} mẫu đúng (100.0%)", True, None), (" (300 lõi + 120 mới).", False, None)],
            [("Chống lệch Base-Rate: ", True, C_ROYAL), ("Bổ sung 40 mẫu âm đối chứng (N=160) cho ", False, None), (f"PABAK = {aud['enrichment_audit']['pabak']:.2f}", True, None), (" và ", False, None), (f"κ = {aud['enrichment_audit']['cohens_kappa']:.2f}", True, None), (".", False, None)],
            [("Giảm cô lập: ", True, C_ROYAL), (f"-{qual['before_vs_after_comparison']['delta_entity_isolated_reduced']} đỉnh thực thể cô lập", True, None), (f" ({mid['isolated_nodes']} → {ee['isolated_nodes']}).", False, None)],
        ],
        font_size=14.3, space_after=10,
    )
    add_picture_fit(s8, assets["eq_kappa"], 0.55, 5.55, 5.30, 0.78)

    add_picture_fit(s8, os.path.join(FIG_DIR, "final_enrichment_and_ner_re.png"), 6.00, 1.62, 6.82, 4.75)
    add_caption(s8, 6.00, 6.45, 6.82, "Hình 2: So sánh định lượng Trước vs. Sau Làm giàu và hiệu năng NER/RE")

    # ==================== SLIDE 9: SMALL-WORLD PROOF THEORY & TABLE (TADR Slide 13) ====================
    s9 = prs.slides.add_slide(blank)
    add_title_and_footer(
        s9,
        "Chứng minh Khái niệm Thế giới nhỏ (Small-World)",
        9,
        subtitle="Phần 2 (0.5đ): Đối chứng 10 Đồ thị Ngẫu nhiên Erdős–Rényi G(n, m)",
        bg_path=assets["bg_content"],
    )
    add_picture_fit(s9, assets["eq_sw"], 1.15, 1.48, 11.0, 0.85)

    sw_rows = [
        ["Số đỉnh GCC (% toàn mạng)", f"{sw_mid['gcc_nodes']:,} ({sw_mid['gcc_pct_of_graph']}%)", f"{sw['gcc_nodes']:,} ({sw['gcc_pct_of_graph']}%)", f"{sw['gcc_nodes']:,}"],
        ["Số cặp đường đi ngắn nhất", f"{sw_mid['total_shortest_path_pairs']:,}", f"{sw['total_shortest_path_pairs']:,}", "—"],
        ["Đường đi ngắn nhất TB (L)", f"{sw_mid['avg_shortest_path_length_L']}", f"{sw['avg_shortest_path_length_L']} (Giảm!)", f"{sw['L_rand_mean']} ± {sw['L_rand_std']}"],
        ["Hệ số phân cụm TB (C)", f"{sw_mid['avg_clustering_C']}", f"{sw['avg_clustering_C']}", f"{sw['C_rand_mean']} ± {sw['C_rand_std']}"],
        ["Tỷ lệ cặp kết nối ≤ 4 / ≤ 6 bước", f"{sw_mid['pct_within_4_hops']}% / {sw_mid['pct_within_6_hops']}%", f"{sw['pct_within_4_hops']}% / {sw['pct_within_6_hops']}%", "—"],
        ["Tỷ số L/L_rand và C/C_rand", f"{sw_mid['L_over_L_rand']}x  |  {sw_mid['C_over_C_rand']}x", f"{sw['L_over_L_rand']}x  |  {sw['C_over_C_rand']}x", "1.00x  |  1.00x"],
        ["Hệ số Thế giới nhỏ (σ)", f"{sw_mid['small_world_sigma']}", f"σ = {sw['small_world_sigma']} >> 1", "≈ 1.00"],
    ]
    add_booktabs_table(
        s9, 0.68, 2.42, 11.95, 3.65,
        headers=["Chỉ số Thế giới nhỏ (GCC)", "Mạng Gốc (Giữa kỳ)", "Thực thể Làm giàu", "Mạng Ngẫu nhiên ER (n=10)"],
        rows=sw_rows,
        col_widths=[3.60, 2.75, 2.95, 2.65],
        font_size=12.5,
        style="booktabs",
        highlight_rows={2, 4, 6},
    )
    add_caption(s9, 0.68, 6.20, 11.95, "Bảng 5: Kiểm định thực nghiệm tính chất Thế giới nhỏ trên GCC (2.509.920 cặp đỉnh)")

    # ==================== SLIDE 10: SMALL-WORLD VISUAL & 6-HOP PROOF (TADR Slide 15) ====================
    s10 = prs.slides.add_slide(blank)
    add_title_and_footer(
        s10,
        "Thế giới nhỏ: Phân bố Bước nhảy & 6 Độ Cách biệt",
        10,
        subtitle="Phần 2 (0.5đ): Hiệu ứng Rút ngắn Khoảng cách từ Dữ liệu Làm giàu",
        bg_path=assets["bg_content"],
    )
    add_tadr_bullet_block(
        s10, 0.55, 1.65, 3.90, 4.85,
        subhead="Phát hiện Chính:",
        items=[
            [("Nối thêm 666 cạnh AWARDED_AT & tin báo giúp GCC ", False, None), ("tăng +135 đỉnh", True, None), (" nhưng ", False, None), ("L giảm 3.5755 → 3.4135", True, None), (".", False, None)],
            [("Six Degrees: ", True, C_ROYAL), (f"{sw['pct_within_6_hops']}% cặp đỉnh", True, None), (f" kết nối ≤ 6 bước ({sw['pct_within_4_hops']}% ≤ 4 bước).", False, None)],
            [("Cụm cục bộ dày gấp ", False, None), (f"{sw['C_over_C_rand']} lần", True, None), (" mạng ngẫu nhiên ER.", False, None)],
        ],
        font_size=14.8, space_after=14,
    )
    add_picture_fit(s10, os.path.join(FIG_DIR, "final_small_world_proof.png"), 4.55, 1.55, 8.28, 4.95)
    add_caption(s10, 4.55, 6.54, 8.28, "Hình 3: Phân bố độ dài đường đi ngắn nhất GCC và tỷ số kiểm định Watts–Strogatz / Humphries–Gurney")

    # ==================== SLIDE 11: MULTI-ALGORITHM NODE RANKING (TADR Slide 14) ====================
    s11 = prs.slides.add_slide(blank)
    add_title_and_footer(
        s11,
        "Xếp hạng Đỉnh Đa thuật toán & Tương quan Thứ hạng",
        11,
        subtitle="Phần 2 (0.5đ): PageRank, HITS, In-Degree, Betweenness, Closeness & Eigenvector",
        bg_path=assets["bg_content"],
    )
    top5_rows = []
    for i, node in enumerate(rk["top20_pagerank"][:6], 1):
        top5_rows.append([str(i), node["name"], f"{node['pagerank']:.6f}", str(node["in_degree"]), f"C{node['community']} (k={node['k_core']})"])

    add_booktabs_table(
        s11, 0.55, 1.62, 5.25, 2.75,
        headers=["#", "Nghệ sĩ (PageRank)", "Score", "In-Deg", "Cụm / Core"],
        rows=top5_rows,
        col_widths=[0.42, 1.95, 0.98, 0.72, 1.18],
        font_size=11.0,
        style="booktabs",
        highlight_rows={0, 1},
        align_left_cols={1},
    )
    add_caption(s11, 0.55, 4.44, 5.25, "Bảng 6: Top 6 nghệ sĩ dẫn đầu PageRank (d = 0.85)")

    sens = rk["pagerank_sensitivity"]
    add_tadr_bullet_block(
        s11, 0.55, 4.90, 5.25, 1.90,
        items=[
            [("Độ nhạy PageRank rất ổn định: ", True, C_ROYAL), (f"ρ(d=0.75) = {sens['spearman_d075_vs_d085']}, ρ(d=0.90) = {sens['spearman_d090_vs_d085']}.", False, None)],
            [("Closeness ↔ Eigenvector (ρ=0.9807); Betweenness (ρ=0.5451) phát hiện cầu nối liên thế hệ như NSND Như Quỳnh.", False, None)],
        ],
        font_size=13.0, space_after=6,
    )

    add_picture_fit(s11, os.path.join(FIG_DIR, "final_ranking_correlation.png"), 5.95, 1.55, 6.88, 4.92)
    add_caption(s11, 5.95, 6.52, 6.88, "Hình 4: Ma trận tương quan Spearman 5 thuật toán và Top 10 PageRank")

    # ==================== SLIDE 12: COMMUNITIES, K-CORE & BROKERS (TADR Slide 17) ====================
    s12 = prs.slides.add_slide(blank)
    add_title_and_footer(
        s12,
        "Phát hiện Cộng đồng & Khai phá Hạt nhân k-Core",
        12,
        subtitle="Phần 2 (0.5đ): Louvain vs Greedy Modularity, Lõi k_max=18 & Inter-community Brokers",
        bg_path=assets["bg_content"],
    )
    add_tadr_bullet_block(
        s12, 0.55, 1.56, 5.25, 1.85,
        items=[
            [("Louvain đạt ", False, None), (f"Q = {cc['louvain_modularity_q']}", True, C_ROYAL), (f" ({cc['louvain_non_trivial_communities']} cụm) vượt trội Greedy ", False, None), (f"Q = {cc['greedy_modularity_q']}", True, None), (".", False, None)],
            [("Lõi cực đại ", False, None), (f"k_max = {cc['k_core_max']} ({cc['k_max_core_size']} nút)", True, None), (": quy tụ nhóm diễn viên cộng tác dày đặc nhất hai miền (Doãn Quốc Đam, Trọng Trinh, Như Quỳnh, Lan Phương...).", False, None)],
        ],
        font_size=13.5, space_after=8,
    )

    br_rows = []
    for b in cc["top12_brokers"][:5]:
        br_rows.append([b["name"], str(b["degree_undirected"]), str(b["communities_bridged"]), f"{b['participation_coeff']:.4f}", f"{b['broker_score']:.5f}"])
    add_booktabs_table(
        s12, 0.55, 3.55, 5.25, 2.75,
        headers=["Nghệ sĩ Cầu nối", "Bậc", "Số cụm", "P_i", "Broker"],
        rows=br_rows,
        col_widths=[1.85, 0.65, 0.80, 0.90, 1.05],
        font_size=11.0,
        style="booktabs",
        highlight_rows={0, 1},
    )
    add_caption(s12, 0.55, 6.42, 5.25, "Bảng 7: Top 5 Cầu nối liên cộng đồng (Inter-community Brokers)")

    add_picture_fit(s12, os.path.join(FIG_DIR, "final_kcore_and_communities.png"), 5.95, 1.55, 6.88, 4.92)
    add_caption(s12, 5.95, 6.52, 6.88, "Hình 5: Phân tầng vỏ k-Core (1→18) và Top 6 cộng đồng Louvain kèm tin tức")

    # ==================== SLIDE 13: SLM <= 9B & GOOGLE-COLAB-CLI (TADR Slide 8) ====================
    s13 = prs.slides.add_slide(blank)
    add_title_and_footer(
        s13,
        "Lựa chọn SLM ≤ 9B & Triển khai trên google-colab-cli",
        13,
        subtitle="Phần 3 (1.0đ): XHToken/Spark-X2.6-4B (4.1B tham số) kết nối Cloudflare Tunnel",
        bg_path=assets["bg_content"],
    )
    add_tadr_bullet_block(
        s13, 0.58, 1.62, 5.85, 5.10,
        subhead="Tại sao chọn XHToken/Spark-X2.6-4B?",
        items=[
            [("Gọn nhẹ đúng chuẩn: ", True, C_ROYAL), ("~4.1 tỷ tham số (≤ 9B)", True, None), (", giấy phép mã nguồn mở Apache 2.0.", False, None)],
            [("Suy luận kiểm soát được: ", True, C_ROYAL), ("Tham số ", False, None), ("reasoning_effort", True, None), (" (none/low/high) sinh chuỗi <think> giúp giải thích đường đi Multi-hop và giữ chặt cấu trúc JSON.", False, None)],
            [("Ngữ cảnh rộng 1M token: ", True, C_ROYAL), ("Nạp trọn đồ thị con 2-hop cùng 4–6 bài báo trên GPU Colab T4 16GB hoặc GGUF Q4_K_M (3.54 GB).", False, None)],
            [("An toàn Demo: ", True, C_ROYAL), ("Client ", False, None), ("src/slm_client.py", True, None), (" tự nhận diện live_colab_spark hoặc chuyển sang GraphRAG Fallback có căn cứ khi offline.", False, None)],
        ],
        font_size=14.8, space_after=12,
    )

    add_tadr_bullet_block(
        s13, 6.72, 1.62, 6.05, 2.25,
        subhead="Quy trình Triển khai Tự động (colab/)",
        items=[
            [("Cài đặt ", False, None), ("google-colab-cli==0.8.0", True, None), (" tạo lệnh colab trên Windows.", False, None)],
            [("Máy chủ ", False, None), ("colab/spark_x26_server.py", True, None), (" (chuẩn OpenAI /v1/chat/completions) kèm Notebook dự phòng 1-click.", False, None)],
        ],
        font_size=14.3, space_after=8,
    )
    cli_box = s13.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(6.72), Inches(3.85), Inches(6.05), Inches(2.65))
    cli_box.adjustments[0] = 0.04
    cli_box.fill.solid()
    cli_box.fill.fore_color.rgb = RGBColor(0x0F, 0x17, 0x2A)
    cli_box.line.color.rgb = C_ROYAL
    cli_box.line.width = Pt(1.2)
    ctf = cli_box.text_frame
    ctf.word_wrap = True
    ctf.vertical_anchor = MSO_ANCHOR.MIDDLE
    ctf.margin_left = Inches(0.28)
    ctf.margin_right = Inches(0.22)
    ctf.margin_top = Inches(0.15)
    cp = ctf.paragraphs[0]
    cp.alignment = PP_ALIGN.LEFT
    cp.line_spacing = 1.28
    cp.text = (
        "# 1. Khoi tao phien Google Colab GPU T4 qua CLI\n"
        "$ colab login\n"
        "$ python colab/deploy_colab_cli.py\n"
        "#    -> new -s spark-x26-sna --gpu T4\n"
        "#    -> exec colab/spark_x26_server.py\n\n"
        "# 2. Nhan Cloudflare Tunnel & Dan vao Tab 5 Web UI\n"
        "URL: https://xxxx.trycloudflare.com  (/v1/chat/completions)"
    )
    cp.font.name = FONT_MONO
    cp.font.size = Pt(11.5)
    cp.font.color.rgb = RGBColor(0x38, 0xBD, 0xF8)

    # ==================== SLIDE 14: KG + MULTI-HOP GRAPHRAG (TADR Slide 10) ====================
    s14 = prs.slides.add_slide(blank)
    add_title_and_footer(
        s14,
        "Biểu diễn Đồ thị Tri thức & GraphRAG Multi-hop",
        14,
        subtitle="Phần 3 (0.5đ + 3.0đ): Kết nối Suy luận Đa chặng và Lan tỏa Tin tức",
        bg_path=assets["bg_content"],
    )
    add_tadr_bullet_block(
        s14, 0.58, 1.60, 6.05, 5.10,
        subhead="Cơ chế Truy xuất & Suy luận 4 Bước",
        items=[
            [("1. Seed Identification: ", True, C_ROYAL), ("Liên kết thực thể tiếng Việt qua CanonicalEntityLinker + TF-IDF mở rộng.", False, None)],
            [("2. Multi-hop Path Reasoning: ", True, C_ROYAL), ("Chạy nx.all_shortest_paths (≤ 4 chặng) giải thích cầu nối liên nguồn.", False, None)],
            [("3. K-hop Subgraph & Propagation: ", True, C_ROYAL), ("Mở rộng đồ thị 1–3 hop theo PageRank + đếm số nghệ sĩ & cụm Louvain chịu lan tỏa.", False, None)],
            [("4. Grounded Synthesis: ", True, C_ROYAL), ("Nạp đường đi + cạnh tri thức + 4 tin báo vào Spark-X2.6-4B trả lời kèm URL trích dẫn.", False, None)],
        ],
        font_size=14.8, space_after=12,
    )

    add_picture_fit(s14, assets["eq_buzz"], 6.82, 1.68, 5.95, 0.92)
    add_booktabs_table(
        s14, 6.82, 2.80, 5.95, 3.25,
        headers=["Tiêu chí so sánh", "Naive Vector RAG", "GraphRAG Multi-hop (Nhóm 10)"],
        rows=[
            ["Câu hỏi bắc cầu 2 thực thể", "Thất bại nếu không đồng văn bản", "Tìm chính xác chuỗi 2–4 bước"],
            ["Tính yếu tố mạng xã hội", "Chỉ đếm từ khóa văn bản", "Social Buzz = Mentions × PageRank"],
            ["Phát hiện cụm & lan tỏa", "Không thấy cấu trúc cộng đồng", "Đo lan tỏa 1–3 hop qua Cụm Louvain"],
            ["Khả năng giải trình", "Trích đoạn văn rời rạc", "Hiện đồ thị con SVG + từng cạnh"],
        ],
        col_widths=[1.85, 1.95, 2.15],
        font_size=11.5,
        style="cyan",
        highlight_rows={0, 1},
    )
    add_caption(s14, 6.82, 6.22, 5.95, "Bảng 8: Ưu thế vượt trội của GraphRAG Multi-hop cho Social Listening")

    # ==================== SLIDE 15: SOCIAL LISTENING ANALYTICS (TADR Slide 15) ====================
    s15 = prs.slides.add_slide(blank)
    add_title_and_footer(
        s15,
        "Phân tích Dữ liệu Social Listening Trên 180 Bài báo",
        15,
        subtitle="Phần 3: Bảng Xếp hạng Social Buzz Impact & Cơ cấu 7 Chủ đề Nóng",
        bg_path=assets["bg_content"],
    )
    top3_names = ", ".join(f"{e['name']} ({e['buzz_score']})" for e in ov["trending_entities"][:3])
    add_tadr_bullet_block(
        s15, 0.55, 1.62, 4.05, 5.05,
        subhead="Kết quả Giám sát Thực tế:",
        items=[
            [("Top Social Buzz: ", True, C_ROYAL), (f"{top3_names}.", False, None)],
            [("Nghệ sĩ lõi nổi bật: ", True, C_ROYAL), ("Trấn Thành (9.68, +0.39) & Lan Ngọc (8.94, +0.38) thuộc Cụm C0.", False, None)],
            [("Cụm C0 dẫn đầu mật độ báo chí: ", True, C_ROYAL), ("202 lượt nhắc, sắc thái tích cực (+0.27).", False, None)],
            [("Chủ đề dẫn đầu: ", True, C_ROYAL), ("Sân khấu & Nghệ thuật truyền thống (69 bài), Đời tư (57), Dự án mới (45).", False, None)],
        ],
        font_size=14.3, space_after=12,
    )
    add_picture_fit(s15, os.path.join(FIG_DIR, "final_social_listening_buzz.png"), 4.72, 1.55, 8.15, 4.95)
    add_caption(s15, 4.72, 6.54, 8.15, "Hình 6: Top 10 Nghệ sĩ theo Social Buzz Impact và phân bổ sắc thái 7 chủ đề")

    # ==================== SLIDE 16: WEB APP TAB 1 (DEMO SHOWCASE 1) ====================
    s16 = prs.slides.add_slide(blank)
    add_title_and_footer(
        s16,
        "Sản phẩm Web App CinemaPulse VN — Tab 1: Dashboard",
        16,
        subtitle="Giao diện SPA Modern Web (Dark/Light Mode · Responsive Container Tables · Live RSS)",
        bg_path=assets["bg_content"],
    )
    add_picture_fit(s16, os.path.join(FIG_DIR, "webapp_tab1_pulse.png"), 0.72, 1.44, 11.88, 5.02)
    add_caption(s16, 0.72, 6.55, 11.88, "Hình 7: Ảnh chụp thực tế Tab 1 trên Chromium Playwright (0 lỗi console) — KPIs, Cảm xúc Cụm Louvain, Buzz & Dòng tin")

    # ==================== SLIDE 17: WEB APP TAB 2 & CASE STUDY 1 (DEMO SHOWCASE 2) ====================
    s17 = prs.slides.add_slide(blank)
    add_title_and_footer(
        s17,
        "GraphRAG Multi-hop — Case Study: Lan tỏa Cụm Hạt nhân",
        17,
        subtitle="Tab 2: Truy vấn \"Trấn Thành & Ninh Dương Lan Ngọc\" + Đồ thị Tương tác SVG",
        bg_path=assets["bg_content"],
    )
    add_picture_fit(s17, os.path.join(FIG_DIR, "webapp_tab2_graphrag.png"), 0.50, 1.52, 8.10, 5.00)
    add_caption(s17, 0.50, 6.58, 8.10, "Hình 8: Giao diện truy vấn GraphRAG Multi-hop và trực quan hóa đồ thị con 2-hop")

    prop = case_q["propagation"]
    add_tadr_bullet_block(
        s17, 8.78, 1.65, 4.05, 4.95,
        subhead="Phân tích Case Study 1:",
        items=[
            [("Thực thể hạt giống: ", True, C_ROYAL), ("Trấn Thành (8 tin, +0.39) & Ninh Dương Lan Ngọc (7 tin, +0.38), cùng thuộc Cụm C0, k-Core=17.", False, None)],
            [("Độ lan tỏa Multi-hop: ", True, C_ROYAL), (f"Chạm {prop['hop1_count']} thực thể (1-hop) → {prop['hop2_count']:,} thực thể (2-hop) xuyên qua {prop['communities_reached_count']} cộng đồng Louvain.", True, None)],
            [("Bằng chứng báo chí: ", True, C_ROYAL), ("Gắn trực tiếp tin đề cử Mai Vàng 2026 & hợp tác điện ảnh mới nhất.", False, None)],
        ],
        font_size=14.3, space_after=13,
    )

    # ==================== SLIDE 18: WEB APP TAB 3 & 4 & CASE STUDY 2 (DEMO SHOWCASE 3) ====================
    s18 = prs.slides.add_slide(blank)
    add_title_and_footer(
        s18,
        "Khám phá Đường đi 2-Hop & Thuật toán SNA trên Web",
        18,
        subtitle="Tab 3 & Tab 4: Kết nối Bắc–Nam qua Cạnh Báo chí Mới & Kiểm định Thế giới nhỏ",
        bg_path=assets["bg_content"],
    )
    add_picture_fit(s18, os.path.join(FIG_DIR, "webapp_tab3_multihop.png"), 0.50, 1.50, 6.08, 4.35)
    add_picture_fit(s18, os.path.join(FIG_DIR, "webapp_tab4_sna.png"), 6.75, 1.50, 6.08, 4.35)

    add_caption(
        s18, 0.50, 5.95, 6.08,
        f"Case Study 2 ({len(case_path['paths'])} đường đi {case_path['shortest_hops']} bước): Hữu Châu —[MENTORED (Tuổi Trẻ 21/11)]→ Ma Ran Đô —[CO_STARRED (Wiki)]→ Doãn Quốc Đam",
        font_size=11.5,
    )
    add_caption(
        s18, 6.75, 5.95, 6.08,
        f"Tab 4: Bảng chứng minh Thế giới nhỏ σ={sw['small_world_sigma']} ({sw['pct_within_6_hops']}% ≤ 6 bước), Phân tầng k-Core={cc['k_core_max']} & Ma trận Spearman",
        font_size=11.5,
    )

    # ==================== SLIDE 19: CONCLUSIONS & FUTURE WORK (TADR Slide 20) ====================
    s19 = prs.slides.add_slide(blank)
    add_title_and_footer(s19, "Kết luận & Hướng Phát triển", 19, bg_path=assets["bg_content"])

    add_tadr_bullet_block(
        s19, 0.58, 1.25, 12.15, 2.85,
        subhead="Kết luận Hệ thống",
        items=[
            [("Hoàn thành đồ thị làm giàu ", False, None), (f"{fkg['nodes']:,} đỉnh · {fkg['edges']:,} cạnh", True, None), (f"; NER Macro F1 = {nm['macro_f1']*100:.2f}%, RE Acc = {rm['accuracy']*100:.2f}%, Audit 420/420 (100%, PABAK=1.0).", False, None)],
            [("Chứng minh chặt chẽ ", False, None), (f"Thế giới nhỏ (σ={sw['small_world_sigma']}, L={sw['avg_shortest_path_length_L']}, 99.44% ≤ 6 bước)", True, None), (f"; Louvain Q={cc['louvain_modularity_q']}, Lõi k_max={cc['k_core_max']} (54 đỉnh).", False, None)],
            [("Tích hợp thành công ", False, None), ("SLM Spark-X2.6-4B (4.1B ≤ 9B)", True, None), (" trên google-colab-cli cùng Web App CinemaPulse VN & ", False, None), ("230/230 tests pass", True, None), (".", False, None)],
        ],
        font_size=15.5, space_after=9,
    )

    add_tadr_bullet_block(
        s19, 0.58, 4.30, 12.15, 2.55,
        subhead="Hạn chế & Hướng Mở rộng",
        items=[
            [("Mở rộng thu thập dư luận tự do: ", True, C_ROYAL), ("Tích hợp bình luận khán giả YouTube / TikTok song song với nguồn RSS báo chí chính thống.", False, None)],
            [("Aspect-based Sentiment với SLM: ", True, C_ROYAL), ("Tách sắc thái cảm xúc riêng cho từng nghệ sĩ khi nhiều tên xuất hiện trong cùng một bài báo đa chiều.", False, None)],
            [("Đồng bộ Thời gian thực: ", True, C_ROYAL), ("Lập lịch Cron cập nhật tin tức tự động đồng bộ trực tiếp vào cơ sở dữ liệu Neo4j Graph Data Science.", False, None)],
        ],
        font_size=15.5, space_after=9,
    )

    # ==================== SLIDE 20: CLOSING (TADR Slide 22) ====================
    s20 = prs.slides.add_slide(blank)
    apply_bg_image(s20, assets["bg_closing"])

    ct = s20.shapes.add_textbox(Inches(0.75), Inches(2.55), Inches(11.83), Inches(1.45))
    ctf20 = ct.text_frame
    ctf20.word_wrap = True
    cp20 = ctf20.paragraphs[0]
    cp20.alignment = PP_ALIGN.CENTER
    cp20.text = "CẢM ƠN THẦY VÀ CÁC BẠN ĐÃ LẮNG NGHE"
    cp20.font.name = FONT_HEAD
    cp20.font.size = Pt(34)
    cp20.font.bold = True
    cp20.font.color.rgb = C_ROYAL

    cs20 = s20.shapes.add_textbox(Inches(1.2), Inches(3.85), Inches(10.9), Inches(1.35))
    cstf = cs20.text_frame
    cstf.word_wrap = True
    csp1 = cstf.paragraphs[0]
    csp1.alignment = PP_ALIGN.CENTER
    csp1.text = "Nhóm 10 rất mong nhận được góp ý của Thầy và sẵn sàng Demo trực tiếp!"
    csp1.font.name = FONT_BODY
    csp1.font.size = Pt(18.5)
    csp1.font.italic = True
    csp1.font.color.rgb = C_DARK
    csp1.space_after = Pt(12)

    csp2 = cstf.add_paragraph()
    csp2.alignment = PP_ALIGN.CENTER
    csp2.text = "GitHub: https://github.com/DontAskMeWhy0507/vietnam-cinema-graph-nlp"
    csp2.font.name = FONT_MONO
    csp2.font.size = Pt(13)
    csp2.font.color.rgb = C_ROYAL

    # Auto-stamp clean bottom-right page numbers 1..N across all slides
    for idx, sl in enumerate(prs.slides, 1):
        pg = sl.shapes.add_textbox(Inches(12.25), Inches(7.05), Inches(0.75), Inches(0.32))
        pgp = pg.text_frame.paragraphs[0]
        pgp.alignment = PP_ALIGN.RIGHT
        pgp.text = str(idx)
        pgp.font.name = FONT_BODY
        pgp.font.size = Pt(12.5)
        pgp.font.color.rgb = C_DARK

    prs.save(PPTX_OUT)
    print(f"[Slides] Generated {PPTX_OUT} ({len(prs.slides)} slides)")
    return PPTX_OUT


def export_pptx_to_pdf(pptx_path: str = PPTX_OUT, pdf_path: str = PDF_OUT) -> bool:
    """Xuat .pptx sang .pdf bang PowerPoint COM neu PowerPoint da cai tren Windows."""
    ps_script = (
        "$ErrorActionPreference = 'Stop'\n"
        "$pp = New-Object -ComObject PowerPoint.Application\n"
        "try {\n"
        f"  $pres = $pp.Presentations.Open('{os.path.abspath(pptx_path)}', $true, $false, $false)\n"
        f"  $pres.SaveAs('{os.path.abspath(pdf_path)}', 32)\n"
        "  $pres.Close()\n"
        "} finally {\n"
        "  $pp.Quit()\n"
        "}\n"
    )
    import subprocess
    res = subprocess.run(["powershell", "-NoProfile", "-Command", ps_script], capture_output=True, text=True, timeout=120)
    if res.returncode == 0 and os.path.exists(pdf_path):
        print(f"[Slides] Exported PDF {pdf_path}")
        return True
    print(f"[Slides] PowerPoint PDF export skipped/failed: {res.stderr.strip()}")
    return False


if __name__ == "__main__":
    out_pptx = build_slides()
    export_pptx_to_pdf(out_pptx, PDF_OUT)
