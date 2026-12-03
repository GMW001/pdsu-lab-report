"""PPTX 渲染器：输出原生可编辑形状（矩形/圆角/菱形/连接线/表格/文本）。"""

from __future__ import annotations

import os

try:
    from pptx import Presentation
    from pptx.dml.color import RGBColor
    from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
    from pptx.enum.text import MSO_ANCHOR, MSO_AUTO_SIZE, PP_ALIGN
    from pptx.oxml.ns import qn
    from pptx.util import Emu, Pt
    PPTX_AVAILABLE = True
except ImportError:
    PPTX_AVAILABLE = False
    class _PptxStub:
        def __getattr__(self, name):
            return _PptxStub()
        def __call__(self, *a, **k):
            return _PptxStub()
    Presentation = RGBColor = MSO_CONNECTOR = MSO_SHAPE = _PptxStub()
    MSO_ANCHOR = MSO_AUTO_SIZE = PP_ALIGN = _PptxStub()
    qn = Emu = Pt = _PptxStub()

from dk_model import (
    Diagram,
    Edge,
    Node,
    Theme,
    arrow_triangle,
    blend,
    marker_segments,
    sample_polyline,
)

EMU_PER_PT = 12700


def _pt(v: float) -> Emu:
    return Emu(int(round(float(v) * EMU_PER_PT)))


def _rgb(color: str) -> RGBColor:
    c = (color or "#000000").lstrip("#")
    if len(c) == 3:
        c = "".join(ch * 2 for ch in c)
    try:
        return RGBColor(int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16))
    except Exception:
        return RGBColor(0, 0, 0)


def _fill_grad(shape, color: str):
    shape.fill.solid()
    shape.fill.fore_color.rgb = _rgb(color)


def _line(shape, color: str, width: float = 1.2, dash: bool = False):
    shape.line.color.rgb = _rgb(color)
    shape.line.width = Pt(width)
    if dash:
        from pptx.enum.dml import MSO_LINE_DASH_STYLE
        shape.line.dash_style = MSO_LINE_DASH_STYLE.DASH


def _no_shadow(shape):
    try:
        shape.shadow.inherit = False
    except Exception:
        pass


def _arrow(shape, start: bool = False, end: bool = False):
    ln = shape.line._get_or_add_ln()
    if start:
        ln.append(ln.makeelement(qn("a:headEnd"), {"type": "triangle", "w": "med", "len": "med"}))
    if end:
        ln.append(ln.makeelement(qn("a:tailEnd"), {"type": "triangle", "w": "med", "len": "med"}))


_SHAPES = {
    "rect": MSO_SHAPE.RECTANGLE,
    "round": MSO_SHAPE.ROUNDED_RECTANGLE,
    "stadium": MSO_SHAPE.ROUNDED_RECTANGLE,
    "ellipse": MSO_SHAPE.OVAL,
    "circle": MSO_SHAPE.OVAL,
    "diamond": MSO_SHAPE.DIAMOND,
    "parallelogram": MSO_SHAPE.PARALLELOGRAM,
    "document": MSO_SHAPE.FLOWCHART_DOCUMENT,
    "predefined": MSO_SHAPE.FLOWCHART_PREDEFINED_PROCESS,
    "subprocess": MSO_SHAPE.ROUNDED_RECTANGLE,
    "hexagon": MSO_SHAPE.HEXAGON,
    "cylinder": MSO_SHAPE.CAN,
}


def _add_textbox(slide, x, y, w, h, text, size, color, bold=False,
                 align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.MIDDLE, fill=None):
    box = slide.shapes.add_textbox(_pt(x), _pt(y), _pt(w), _pt(h))
    if fill:
        _fill_grad(box, fill)
        box.line.fill.background()
    tf = box.text_frame
    tf.word_wrap = True
    tf.auto_size = MSO_AUTO_SIZE.NONE
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = Pt(2)
    tf.margin_top = tf.margin_bottom = Pt(1)
    p = tf.paragraphs[0]
    p.alignment = align
    run = p.add_run()
    run.text = str(text or "")
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.name = "Microsoft YaHei"
    run.font.color.rgb = _rgb(color)
    return box


def _set_text(shape, node: Node, theme: Theme):
    tf = shape.text_frame
    # 文本已按 pt 宽度折行，关闭自动换行，避免 PowerPoint 按内接矩形再次折行
    tf.word_wrap = False
    tf.auto_size = MSO_AUTO_SIZE.NONE
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    pad = node.pad
    tf.margin_left = _pt(pad + (node.icon_size + 6 if node.icon and node.icon_pos == "left" else 0))
    tf.margin_right = _pt(pad)
    tf.margin_top = _pt(pad + (node.icon_size + 4 if node.icon and node.icon_pos == "top" else 0))
    tf.margin_bottom = _pt(pad)
    al = PP_ALIGN.CENTER if node.align == "center" else PP_ALIGN.LEFT
    first = True
    for line in node.lines:
        p = tf.paragraphs[0] if first else tf.add_paragraph()
        first = False
        p.alignment = al
        p.space_before = Pt(0)
        p.space_after = Pt(0)
        p.line_spacing = 1.12
        r = p.add_run()
        r.text = line
        r.font.size = Pt(node.font_size)
        r.font.bold = node.bold
        r.font.name = theme.font
        r.font.color.rgb = _rgb(node.text or theme.node_text)
    if node.sublines:
        for i, line in enumerate(node.sublines):
            p = tf.add_paragraph()
            p.alignment = al
            p.space_before = Pt(3 if i == 0 else 0)
            p.space_after = Pt(0)
            p.line_spacing = 1.1
            r = p.add_run()
            r.text = line
            r.font.size = Pt(max(8.0, node.font_size - 2))
            r.font.name = theme.font
            r.font.color.rgb = _rgb(theme.node_sub)


def _add_icon(slide, node: Node):
    ic = node.icon
    if not ic:
        return
    size = node.icon_size
    if node.icon_pos == "top":
        x = node.x + (node.w - size) / 2
        y = node.y + node.pad
    else:
        x = node.x + node.pad
        y = node.y + (node.h - size) / 2
    if ic.kind == "file" and ic.path and os.path.exists(ic.path):
        try:
            pic = slide.shapes.add_picture(ic.path, _pt(x), _pt(y), _pt(size), _pt(size))
            pic.name = f"logo-{node.id}"
            return
        except Exception:
            pass
    badge = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, _pt(x), _pt(y), _pt(size), _pt(size))
    badge.name = f"logo-{node.id}"
    _fill_grad(badge, ic.color)
    badge.line.fill.background()
    _no_shadow(badge)
    try:
        badge.adjustments[0] = 0.26
    except Exception:
        pass
    tf = badge.text_frame
    tf.word_wrap = False
    tf.auto_size = MSO_AUTO_SIZE.NONE
    tf.margin_left = tf.margin_right = 0
    tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = ic.text
    r.font.size = Pt(size * 0.40)
    r.font.bold = True
    r.font.name = "Segoe UI"
    r.font.color.rgb = RGBColor(255, 255, 255)


def _add_table(slide, node: Node, theme: Theme):
    rows = 1 + max(1, len(node.rows or []))
    gf = slide.shapes.add_table(rows, 2, _pt(node.x), _pt(node.y), _pt(node.w), _pt(node.h))
    gf.name = f"table-{node.id}"
    tbl = gf.table
    tbl.first_row = False
    tbl.horz_banding = False
    name_w = node.name_col + node.pad + 6
    tbl.columns[0].width = _pt(name_w)
    tbl.columns[1].width = _pt(max(40.0, node.w - name_w))
    tbl.rows[0].height = _pt(node.header_h)
    for i in range(1, rows):
        tbl.rows[i].height = _pt(node.row_h)
    head_fill = blend(node.fill or theme.node_fill, node.stroke or theme.node_stroke, 0.35)
    head = tbl.cell(0, 0)
    if rows > 1:
        try:
            head.merge(tbl.cell(0, 1))
        except Exception:
            pass
    head.fill.solid()
    head.fill.fore_color.rgb = _rgb(head_fill)
    head.margin_left = _pt(node.pad)
    head.vertical_anchor = MSO_ANCHOR.MIDDLE
    tf = head.text_frame
    tf.word_wrap = False
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.LEFT
    r = p.add_run()
    r.text = node.label
    r.font.size = Pt(node.font_size)
    r.font.bold = True
    r.font.name = theme.font
    r.font.color.rgb = _rgb(node.text or theme.node_text)
    rf = max(8.0, node.font_size - 1.5)
    for i, row in enumerate(node.rows or []):
        c0, c1 = tbl.cell(i + 1, 0), tbl.cell(i + 1, 1)
        body_fill = node.fill or theme.node_fill
        for c in (c0, c1):
            c.fill.solid()
            c.fill.fore_color.rgb = _rgb(body_fill)
            c.vertical_anchor = MSO_ANCHOR.MIDDLE
            c.margin_left = c.margin_right = Pt(4)
            c.margin_top = c.margin_bottom = Pt(1)
        p0 = c0.text_frame.paragraphs[0]
        p0.alignment = PP_ALIGN.LEFT
        if row.key:
            key_color = "#F59E0B" if row.key == "PK" else "#8B5CF6"
            rk = p0.add_run()
            rk.text = row.key + "  "
            rk.font.size = Pt(rf - 1)
            rk.font.name = theme.font
            rk.font.bold = True
            rk.font.color.rgb = _rgb(key_color)
        r0 = p0.add_run()
        r0.text = row.name
        r0.font.size = Pt(rf)
        r0.font.name = theme.font
        r0.font.bold = row.key == "PK"
        r0.font.color.rgb = _rgb(node.text or theme.node_text)
        p1 = c1.text_frame.paragraphs[0]
        p1.alignment = PP_ALIGN.RIGHT
        r1 = p1.add_run()
        r1.text = row.type
        r1.font.size = Pt(rf - 0.5)
        r1.font.name = theme.font
        r1.font.color.rgb = _rgb(theme.node_sub)


def _add_node(slide, node: Node, theme: Theme):
    if node.shape == "table":
        _add_table(slide, node, theme)
        return
    prst = _SHAPES.get(node.shape, MSO_SHAPE.ROUNDED_RECTANGLE)
    shape = slide.shapes.add_shape(prst, _pt(node.x), _pt(node.y), _pt(node.w), _pt(node.h))
    shape.name = node.label or node.id
    _fill_grad(shape, node.fill or theme.node_fill)
    _line(shape, node.stroke or theme.node_stroke, 1.2)
    _no_shadow(shape)
    try:
        if node.shape == "round":
            shape.adjustments[0] = min(0.5, node.radius / max(1.0, min(node.w, node.h)))
        elif node.shape == "stadium":
            shape.adjustments[0] = 0.5
    except Exception:
        pass
    _set_text(shape, node, theme)
    _add_icon(slide, node)


def _add_edge(slide, edge: Edge, theme: Theme):
    color = edge.resolved_color(theme)
    width = edge.width
    poly = sample_polyline(edge.points, edge.style == "curve")
    if len(poly) < 2:
        return
    xs = [p[0] for p in poly]
    ys = [p[1] for p in poly]
    flat = (max(xs) - min(xs)) < 0.6 or (max(ys) - min(ys)) < 0.6
    if len(poly) == 2 or flat:
        shape = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, _pt(poly[0][0]), _pt(poly[0][1]),
                                           _pt(poly[-1][0]), _pt(poly[-1][1]))
    else:
        builder = slide.shapes.build_freeform(_pt(poly[0][0]), _pt(poly[0][1]), scale=1.0)
        builder.add_line_segments([(_pt(x), _pt(y)) for x, y in poly[1:]], close=False)
        shape = builder.convert_to_shape()
        shape.fill.background()
    _line(shape, color, width, dash=edge.dash)
    _no_shadow(shape)
    if edge.arrow_start:
        _arrow(shape, start=True)
    if edge.arrow_end:
        _arrow(shape, end=True)
    for kind, at_end in ((edge.start_marker, False), (edge.end_marker, True)):
        for seg in marker_segments(poly, at_end, kind, 9.0):
            if len(seg) < 2:
                continue
            closed = seg[0] == seg[-1] and len(seg) > 2
            fb = slide.shapes.build_freeform(_pt(seg[0][0]), _pt(seg[0][1]), scale=1.0)
            fb.add_line_segments([(_pt(x), _pt(y)) for x, y in seg[1:]], close=closed)
            mk = fb.convert_to_shape()
            mk.fill.background()
            _line(mk, color, width)
            _no_shadow(mk)


def _add_band(slide, band, theme: Theme):
    shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, _pt(band.x), _pt(band.y),
                                   _pt(band.w), _pt(band.h))
    shape.name = band.label or "band"
    _fill_grad(shape, band.fill or theme.band_fill)
    _line(shape, band.stroke or theme.band_stroke, 1)
    _no_shadow(shape)
    try:
        shape.adjustments[0] = min(0.5, band.radius / max(1.0, min(band.w, band.h)))
    except Exception:
        pass
    if not band.label:
        return
    color = band.label_color or theme.band_label
    if band.label_side == "top":
        _add_textbox(slide, band.x + 8, band.y + 4, min(240.0, band.w - 16), 20,
                     band.label, band.label_size, color, True)
    else:
        h = 22.0
        w = band.h - 8
        box = _add_textbox(slide, band.x + 19 - w / 2, band.y + band.h / 2 - h / 2, w, h,
                           band.label, band.label_size, color, True, align=PP_ALIGN.CENTER)
        box.rotation = 270


def _add_edge_label(slide, edge: Edge, theme: Theme):
    for text, xy in edge.label_items():
        fs = 9.0
        tw = min(160.0, max(36.0, len(text) * fs * (0.95 if any(ord(ch) > 127 for ch in text) else 0.6)))
        lines = max(1, text.count("\n") + 1)
        h = fs * 1.5 * lines + 3
        cx, cy = xy
        box = _add_textbox(slide, cx - tw / 2 - 4, cy - h / 2 - 1, tw + 8, h,
                           text.replace("\n", " "), fs, theme.edge_label_text,
                           align=PP_ALIGN.CENTER, fill=theme.edge_label_bg)
        box.name = "edge-label"


def render(diagram: Diagram, path: str):
    if not PPTX_AVAILABLE:
        raise ImportError(
            "PPTX 输出需要 python-pptx，当前环境未安装。请运行 pip install python-pptx；"
            "或使用 svg/png 格式（不受影响）。"
        )
    theme = diagram.theme
    prs = Presentation()
    prs.slide_width = _pt(diagram.width)
    prs.slide_height = _pt(diagram.height)
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    try:
        bg = slide.background
        bg.fill.solid()
        bg.fill.fore_color.rgb = _rgb(theme.bg)
    except Exception:
        pass
    for band in diagram.bands:
        _add_band(slide, band, theme)
    for edge in diagram.edges:
        _add_edge(slide, edge, theme)
    for node in diagram.nodes:
        _add_node(slide, node, theme)
    for edge in diagram.edges:
        _add_edge_label(slide, edge, theme)
    if diagram.title:
        _add_textbox(slide, diagram.padding, 12, max(200.0, diagram.width - 2 * diagram.padding), 30,
                     diagram.title, 18, theme.title, True)
    if diagram.subtitle:
        _add_textbox(slide, diagram.padding, 36, max(200.0, diagram.width - 2 * diagram.padding), 18,
                     diagram.subtitle, 10.5, theme.subtitle)
    if diagram.legend:
        x = diagram.padding
        for item in diagram.legend:
            sq = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, _pt(x), _pt(diagram.height - 21),
                                        _pt(13), _pt(13))
            _fill_grad(sq, item.color)
            sq.line.fill.background()
            _no_shadow(sq)
            _add_textbox(slide, x + 17, diagram.height - 22, len(item.label) * 12 + 20, 15,
                         item.label, 9.5, theme.node_sub)
            x += 30 + len(item.label) * 12
    if diagram.footer:
        _add_textbox(slide, diagram.width - diagram.padding - 280, diagram.height - 22, 280, 15,
                     diagram.footer, 9, theme.subtitle, align=PP_ALIGN.RIGHT)
    prs.save(path)
    return path
