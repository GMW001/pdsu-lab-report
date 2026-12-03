"""SVG 渲染器。"""

from __future__ import annotations

import base64
import os
from xml.sax.saxutils import escape

from dk_model import (
    Diagram,
    Edge,
    Node,
    Theme,
    arrow_triangle,
    blend,
    marker_segments,
    measure_text,
    sample_polyline,
    wrap_text,
)

_IMG_CACHE: dict = {}


def _num(v) -> str:
    return ("%.2f" % float(v)).rstrip("0").rstrip(".")


def _xml(text) -> str:
    return escape(str(text or ""))


def _image_data(path: str) -> str:
    if path in _IMG_CACHE:
        return _IMG_CACHE[path]
    with open(path, "rb") as fh:
        data = base64.b64encode(fh.read()).decode("ascii")
    _IMG_CACHE[path] = data
    return data


def _shape_markup(n: Node, theme: Theme) -> str:
    x, y, w, h = n.x, n.y, n.w, n.h
    fill = n.fill or theme.node_fill
    stroke = n.stroke or theme.node_stroke
    common = f'fill="{fill}" stroke="{stroke}" stroke-width="1.2"'
    s = n.shape
    if s == "rect":
        return f'<rect x="{_num(x)}" y="{_num(y)}" width="{_num(w)}" height="{_num(h)}" rx="2" {common}/>'
    if s in ("round", "subprocess"):
        return (f'<rect x="{_num(x)}" y="{_num(y)}" width="{_num(w)}" height="{_num(h)}" '
                f'rx="{_num(n.radius)}" {common}/>')
    if s == "stadium":
        return (f'<rect x="{_num(x)}" y="{_num(y)}" width="{_num(w)}" height="{_num(h)}" '
                f'rx="{_num(h / 2)}" {common}/>')
    if s in ("ellipse", "circle"):
        return (f'<ellipse cx="{_num(x + w / 2)}" cy="{_num(y + h / 2)}" '
                f'rx="{_num(w / 2)}" ry="{_num(h / 2)}" {common}/>')
    if s == "diamond":
        pts = [(x + w / 2, y), (x + w, y + h / 2), (x + w / 2, y + h), (x, y + h / 2)]
        return f'<polygon points="{" ".join(f"{_num(a)},{_num(b)}" for a, b in pts)}" {common}/>'
    if s == "parallelogram":
        k = min(14.0, w * 0.18)
        pts = [(x + k, y), (x + w, y), (x + w - k, y + h), (x, y + h)]
        return f'<polygon points="{" ".join(f"{_num(a)},{_num(b)}" for a, b in pts)}" {common}/>'
    if s == "hexagon":
        k = min(16.0, w * 0.2)
        pts = [(x + k, y), (x + w - k, y), (x + w, y + h / 2),
               (x + w - k, y + h), (x + k, y + h), (x, y + h / 2)]
        return f'<polygon points="{" ".join(f"{_num(a)},{_num(b)}" for a, b in pts)}" {common}/>'
    if s == "document":
        y2 = y + h
        d = (f"M {_num(x)} {_num(y)} H {_num(x + w)} V {_num(y2 - 10)} "
             f"C {_num(x + w * 0.75)} {_num(y2 + 2)} {_num(x + w * 0.25)} {_num(y2 - 20)} "
             f"{_num(x)} {_num(y2 - 8)} Z")
        return f'<path d="{d}" {common}/>'
    if s == "cylinder":
        ry = min(9.0, h * 0.16)
        d = (f"M {_num(x)} {_num(y + ry)} A {_num(w / 2)} {_num(ry)} 0 0 1 {_num(x + w)} {_num(y + ry)} "
             f"V {_num(y + h - ry)} A {_num(w / 2)} {_num(ry)} 0 0 1 {_num(x)} {_num(y + h - ry)} Z")
        top = (f'<ellipse cx="{_num(x + w / 2)}" cy="{_num(y + ry)}" rx="{_num(w / 2)}" '
               f'ry="{_num(ry)}" fill="{fill}" stroke="{stroke}" stroke-width="1.2"/>')
        return f'<path d="{d}" {common}/>' + top
    if s == "predefined":
        inset = min(9.0, w * 0.1)
        return (f'<rect x="{_num(x)}" y="{_num(y)}" width="{_num(w)}" height="{_num(h)}" rx="2" {common}/>'
                f'<line x1="{_num(x + inset)}" y1="{_num(y)}" x2="{_num(x + inset)}" y2="{_num(y + h)}" '
                f'stroke="{stroke}" stroke-width="1"/>'
                f'<line x1="{_num(x + w - inset)}" y1="{_num(y)}" x2="{_num(x + w - inset)}" '
                f'y2="{_num(y + h)}" stroke="{stroke}" stroke-width="1"/>')
    if s == "table":
        head_fill = blend(fill, stroke, 0.35)
        rows = n.rows or []
        out = [f'<rect x="{_num(x)}" y="{_num(y)}" width="{_num(w)}" height="{_num(h)}" rx="4" {common}/>',
               f'<path d="M {_num(x)} {_num(y + n.header_h)} H {_num(x + w)}" stroke="{stroke}" stroke-width="1"/>',
               f'<path d="M {_num(x + n.name_col + 4)} {_num(y)} V {_num(y + n.h)}" '
               f'stroke="{blend(stroke, fill, 0.35)}" stroke-width="0.8"/>']
        out.insert(0, f'<path d="M {_num(x + 4)} {_num(y)} H {_num(x + w - 4)} '
                      f'A 4 4 0 0 1 {_num(x + w)} {_num(y + 4)} V {_num(y + n.header_h)} '
                      f'H {_num(x)} V {_num(y + 4)} A 4 4 0 0 1 {_num(x + 4)} {_num(y)} Z" '
                      f'fill="{head_fill}" stroke="none"/>')
        return "\n".join(out)
    return ""


def _text_block(node: Node, theme: Theme) -> str:
    if node.shape == "table":
        return _table_text(node, theme)
    fs = node.font_size
    fs2 = max(8.0, fs - 2.0)
    lh = fs * 1.32
    sub_lh = fs2 * 1.34
    sub_h = len(node.sublines) * sub_lh + (3 if node.sublines else 0)
    block_h = len(node.lines) * lh + sub_h
    top = node.y
    left = node.x + node.pad
    width = node.w - 2 * node.pad
    if node.icon and node.icon_pos == "top":
        top += node.icon_size + 6
    elif node.icon and node.icon_pos == "left":
        left += node.icon_size + 6
        width -= node.icon_size + 6
    area_h = node.h - (top - node.y) - node.pad
    block_top = top + max(0.0, (area_h - block_h) / 2)
    anchor = "middle" if node.align == "center" else "start"
    tx = left + width / 2 if node.align == "center" else left
    out = []
    y = block_top
    for line in node.lines:
        out.append(f'<text x="{_num(tx)}" y="{_num(y + lh * 0.5 + fs * 0.35)}" text-anchor="{anchor}" '
                   f'font-family="{_xml(theme.font)}" font-size="{_num(fs)}" '
                   f'font-weight="{700 if node.bold else 400}" fill="{node.text or theme.node_text}">'
                   f'{_xml(line)}</text>')
        y += lh
    if node.sublines:
        y += 3
        for line in node.sublines:
            out.append(f'<text x="{_num(tx)}" y="{_num(y + sub_lh * 0.5 + fs2 * 0.35)}" '
                       f'text-anchor="{anchor}" font-family="{_xml(theme.font)}" '
                       f'font-size="{_num(fs2)}" fill="{theme.node_sub}">{_xml(line)}</text>')
            y += sub_lh
    return "\n".join(out)


def _table_text(node: Node, theme: Theme) -> str:
    out = []
    hf = node.font_size
    rf = max(8.0, hf - 1.5)
    out.append(f'<text x="{_num(node.x + node.pad + 2)}" y="{_num(node.y + node.header_h / 2 + hf * 0.35)}" '
               f'font-family="{_xml(theme.font)}" font-size="{_num(hf)}" font-weight="700" '
               f'fill="{node.text or theme.node_text}">{_xml(node.label)}</text>')
    for i, r in enumerate(node.rows or []):
        cy = node.y + node.header_h + node.row_h * i
        base = cy + node.row_h / 2 + rf * 0.34
        if r.key:
            key_color = "#F59E0B" if r.key == "PK" else "#8B5CF6"
            mw = measure_text(r.key, rf - 2, True) + 6
            out.append(f'<rect x="{_num(node.x + node.pad)}" y="{_num(base - rf * 0.78)}" '
                       f'width="{_num(mw)}" height="{_num(rf + 2)}" rx="2.5" fill="{key_color}" opacity="0.14"/>')
            out.append(f'<text x="{_num(node.x + node.pad + 3)}" y="{_num(base)}" '
                       f'font-family="{_xml(theme.font)}" font-size="{_num(rf - 2)}" font-weight="700" '
                       f'fill="{key_color}">{_xml(r.key)}</text>')
        name_x = node.x + node.pad + (measure_text("PK", rf - 2, True) + 10 if r.key else 0)
        out.append(f'<text x="{_num(name_x)}" y="{_num(base)}" font-family="{_xml(theme.font)}" '
                   f'font-size="{_num(rf)}" font-weight="{700 if r.key == "PK" else 400}" '
                   f'fill="{node.text or theme.node_text}">{_xml(r.name)}</text>')
        if r.type:
            out.append(f'<text x="{_num(node.x + node.w - node.pad)}" y="{_num(base)}" text-anchor="end" '
                       f'font-family="{_xml(theme.font)}" font-size="{_num(rf - 0.5)}" '
                       f'fill="{theme.node_sub}">{_xml(r.type)}</text>')
        if i < len(node.rows) - 1:
            ry = cy + node.row_h
            out.append(f'<line x1="{_num(node.x + 4)}" y1="{_num(ry)}" x2="{_num(node.x + node.w - 4)}" '
                       f'y2="{_num(ry)}" stroke="{blend(node.stroke or theme.node_stroke, theme.node_fill, 0.55)}" '
                       f'stroke-width="0.7"/>')
    return "\n".join(out)


def _icon_markup(n: Node) -> str:
    ic = n.icon
    if not ic:
        return ""
    if n.icon_pos == "top":
        size = n.icon_size
        x = n.x + (n.w - size) / 2
        y = n.y + n.pad
    else:
        size = n.icon_size
        x = n.x + n.pad
        y = n.y + (n.h - size) / 2
    if ic.kind == "file" and ic.path and os.path.exists(ic.path):
        data = _image_data(ic.path)
        return (f'<image x="{_num(x)}" y="{_num(y)}" width="{_num(size)}" height="{_num(size)}" '
                f'preserveAspectRatio="xMidYMid meet" href="data:image/png;base64,{data}"/>')
    r = size * 0.26
    fs = size * 0.40
    return (f'<rect x="{_num(x)}" y="{_num(y)}" width="{_num(size)}" height="{_num(size)}" '
            f'rx="{_num(r)}" fill="{ic.color}"/>'
            f'<text x="{_num(x + size / 2)}" y="{_num(y + size / 2 + fs * 0.34)}" text-anchor="middle" '
            f'font-family="Segoe UI, Arial" font-size="{_num(fs)}" font-weight="700" '
            f'fill="#FFFFFF">{_xml(ic.text)}</text>')


def _edge_path(edge: Edge) -> str:
    pts = edge.points
    if len(pts) < 2:
        return ""
    if edge.style == "curve" and len(pts) == 4:
        p0, p1, p2, p3 = pts
        return (f'M {_num(p0[0])} {_num(p0[1])} C {_num(p1[0])} {_num(p1[1])} '
                f'{_num(p2[0])} {_num(p2[1])} {_num(p3[0])} {_num(p3[1])}')
    if edge.style == "curve" and len(pts) == 3:
        p0, p1, p2 = pts
        return f'M {_num(p0[0])} {_num(p0[1])} Q {_num(p1[0])} {_num(p1[1])} {_num(p2[0])} {_num(p2[1])}'
    poly = sample_polyline(pts, edge.style == "curve")
    return "M " + " L ".join(f"{_num(x)} {_num(y)}" for x, y in poly)


def _edge_markup(edge: Edge, theme: Theme) -> str:
    color = edge.resolved_color(theme)
    dash = ' stroke-dasharray="5 4"' if edge.dash else ""
    out = [f'<path d="{_edge_path(edge)}" fill="none" stroke="{color}" '
           f'stroke-width="{_num(edge.width)}" stroke-linejoin="round" '
           f'stroke-linecap="round"{dash}/>']
    poly = sample_polyline(edge.points, edge.style == "curve")
    if edge.arrow_end:
        tri = arrow_triangle(poly, True, max(7.0, edge.width * 4.2))
        out.append(f'<polygon points="{" ".join(f"{_num(a)},{_num(b)}" for a, b in tri)}" fill="{color}"/>')
    if edge.arrow_start:
        tri = arrow_triangle(poly, False, max(7.0, edge.width * 4.2))
        out.append(f'<polygon points="{" ".join(f"{_num(a)},{_num(b)}" for a, b in tri)}" fill="{color}"/>')
    for kind, at_end in ((edge.start_marker, False), (edge.end_marker, True)):
        for seg in marker_segments(poly, at_end, kind, 9.0):
            out.append(f'<polyline points="{" ".join(f"{_num(a)},{_num(b)}" for a, b in seg)}" '
                       f'fill="none" stroke="{color}" stroke-width="{_num(edge.width)}"/>')
    return "\n".join(out)


def _edge_label(edge: Edge, theme: Theme) -> str:
    out = []
    # meta 可选：label_size 改字号，label_bg=False 去掉文字底色
    fs = float(edge.meta.get("label_size", 9.0))
    bg = bool(edge.meta.get("label_bg", True))
    for text, xy in edge.label_items():
        lines = wrap_text(text, fs, False, 140)
        tw = max(measure_text(l, fs, False) for l in lines)
        bh = len(lines) * fs * 1.3
        cx, cy = xy
        x, y = cx - tw / 2 - 5, cy - bh / 2 - 2.5
        if bg:
            out.append(f'<rect x="{_num(x)}" y="{_num(y)}" width="{_num(tw + 10)}" height="{_num(bh + 5)}" '
                       f'rx="4" fill="{theme.edge_label_bg}" fill-opacity="0.94"/>')
        for i, line in enumerate(lines):
            out.append(f'<text x="{_num(cx)}" y="{_num(y + 2.5 + fs * 1.3 * (i + 0.5) + fs * 0.34)}" '
                       f'text-anchor="middle" font-family="{_xml(theme.font)}" font-size="{_num(fs)}" '
                       f'fill="{theme.edge_label_text}">{_xml(line)}</text>')
    return "\n".join(out)


def _band(b: "object", theme: Theme) -> str:
    fill = b.fill or theme.band_fill
    stroke = b.stroke or theme.band_stroke
    label_color = b.label_color or theme.band_label
    out = [f'<rect x="{_num(b.x)}" y="{_num(b.y)}" width="{_num(b.w)}" height="{_num(b.h)}" '
           f'rx="{_num(b.radius)}" fill="{fill}" stroke="{stroke}" stroke-width="1"/>']
    if b.label:
        if b.label_side == "top":
            out.append(f'<text x="{_num(b.x + 12)}" y="{_num(b.y + 17)}" '
                       f'font-family="{_xml(theme.font)}" font-size="{_num(b.label_size)}" '
                       f'font-weight="700" fill="{label_color}">{_xml(b.label)}</text>')
        else:
            cx, cy = b.x + 19, b.y + b.h / 2
            out.append(f'<g transform="translate({_num(cx)},{_num(cy)}) rotate(-90)">'
                       f'<text x="0" y="0" text-anchor="middle" dominant-baseline="middle" '
                       f'font-family="{_xml(theme.font)}" font-size="{_num(b.label_size)}" '
                       f'font-weight="700" letter-spacing="3" fill="{label_color}">{_xml(b.label)}</text></g>')
    return "\n".join(out)


def _legend_markup(diagram: Diagram, x: float, y: float) -> str:
    if not diagram.legend:
        return ""
    theme = diagram.theme
    fs = 9.5
    out = []
    cx = x
    for item in diagram.legend:
        out.append(f'<rect x="{_num(cx)}" y="{_num(y - 9)}" width="13" height="13" rx="4" '
                   f'fill="{item.color}" opacity="0.85"/>')
        out.append(f'<text x="{_num(cx + 18)}" y="{_num(y + 1)}" font-family="{_xml(theme.font)}" '
                   f'font-size="{_num(fs)}" fill="{theme.node_sub}">{_xml(item.label)}</text>')
        cx += 26 + measure_text(item.label, fs, False)
    return "\n".join(out)


def render(diagram: Diagram, path: str):
    theme = diagram.theme
    width, height = diagram.width, diagram.height
    parts = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
        f'width="{_num(width)}pt" height="{_num(height)}pt" viewBox="0 0 {_num(width)} {_num(height)}">',
        f'<rect x="0" y="0" width="{_num(width)}" height="{_num(height)}" fill="{theme.bg}"/>',
    ]
    for b in diagram.bands:
        parts.append(_band(b, theme))
    for e in diagram.edges:
        parts.append(_edge_markup(e, theme))
    for n in diagram.nodes:
        if n.shape == "table":
            parts.append(_shape_markup(n, theme))
            parts.append(_text_block(n, theme))
        else:
            parts.append(_shape_markup(n, theme))
            parts.append(_icon_markup(n))
            parts.append(_text_block(n, theme))
    for e in diagram.edges:
        parts.append(_edge_label(e, theme))
    if diagram.title:
        parts.append(f'<text x="{_num(diagram.padding)}" y="{_num(28)}" '
                     f'font-family="{_xml(theme.font)}" font-size="18" font-weight="700" '
                     f'fill="{theme.title}">{_xml(diagram.title)}</text>')
    if diagram.subtitle:
        parts.append(f'<text x="{_num(diagram.padding)}" y="{_num(46)}" '
                     f'font-family="{_xml(theme.font)}" font-size="10.5" '
                     f'fill="{theme.subtitle}">{_xml(diagram.subtitle)}</text>')
    if diagram.legend:
        parts.append(_legend_markup(diagram, diagram.padding, height - 16))
    if diagram.footer:
        parts.append(f'<text x="{_num(width - diagram.padding)}" y="{_num(height - 16)}" '
                     f'text-anchor="end" font-family="{_xml(theme.font)}" font-size="9" '
                     f'fill="{theme.subtitle}">{_xml(diagram.footer)}</text>')
    parts.append('</svg>')
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(parts))
    return path
