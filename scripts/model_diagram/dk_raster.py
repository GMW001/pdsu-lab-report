"""PNG 渲染器（Pillow）。"""

from __future__ import annotations

import math
import os

from PIL import Image, ImageDraw

from dk_model import (
    Diagram,
    Edge,
    Node,
    Theme,
    arrow_triangle,
    blend,
    marker_segments,
    measure_text,
    pillow_font,
    sample_polyline,
    wrap_text,
)


def _hex(color: str, alpha: int = 255):
    c = (color or "#000000").lstrip("#")
    if len(c) == 3:
        c = "".join(ch * 2 for ch in c)
    try:
        return (int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16), alpha)
    except Exception:
        return (0, 0, 0, alpha)


class _Canvas:
    def __init__(self, size, scale: float):
        self.scale = scale
        self.img = Image.new("RGBA", (max(1, int(size[0] * scale)), max(1, int(size[1] * scale))),
                             (255, 255, 255, 255))
        self.d = ImageDraw.Draw(self.img, "RGBA")

    def s(self, v: float) -> float:
        return float(v) * self.scale

    def box(self, x, y, w, h):
        return [self.s(x), self.s(y), self.s(x + w), self.s(y + h)]

    def font(self, size, bold=False):
        return pillow_font(size * self.scale, bold)

    def text(self, xy, text, size, color, bold=False, anchor="mm", align="center", spacing=1.0):
        font = self.font(size, bold)
        self.d.text((self.s(xy[0]), self.s(xy[1])), str(text or ""), font=font,
                    fill=_hex(color), anchor=anchor, align=align)

    def rect(self, x, y, w, h, fill, outline=None, width=1, radius=0):
        b = self.box(x, y, w, h)
        if radius:
            self.d.rounded_rectangle(b, radius=self.s(radius), fill=_hex(fill) if fill else None,
                                     outline=_hex(outline) if outline else None,
                                     width=max(1, int(width * self.scale)))
        else:
            self.d.rectangle(b, fill=_hex(fill) if fill else None,
                             outline=_hex(outline) if outline else None,
                             width=max(1, int(width * self.scale)))

    def ellipse(self, x, y, w, h, fill, outline=None, width=1):
        self.d.ellipse(self.box(x, y, w, h), fill=_hex(fill) if fill else None,
                       outline=_hex(outline) if outline else None,
                       width=max(1, int(width * self.scale)))

    def polygon(self, pts, fill, outline=None, width=1):
        sp = [(self.s(a), self.s(b)) for a, b in pts]
        self.d.polygon(sp, fill=_hex(fill) if fill else None,
                       outline=_hex(outline) if outline else None)
        if outline:
            self.d.line(sp + [sp[0]], fill=_hex(outline), width=max(1, int(width * self.scale)),
                        joint="curve")

    def line(self, pts, color, width=1, dash=False):
        sp = [(self.s(a), self.s(b)) for a, b in pts]
        w = max(1, int(width * self.scale))
        if not dash:
            self.d.line(sp, fill=_hex(color), width=w, joint="curve")
            return
        for i in range(len(sp) - 1):
            x1, y1 = sp[i]
            x2, y2 = sp[i + 1]
            length = math.hypot(x2 - x1, y2 - y1)
            if length < 1:
                continue
            seg = max(2.0, 5.0 * self.scale)
            gap = max(2.0, 4.0 * self.scale)
            pos = 0.0
            while pos < length:
                end = min(pos + seg, length)
                t1, t2 = pos / length, end / length
                self.d.line([(x1 + (x2 - x1) * t1, y1 + (y2 - y1) * t1),
                             (x1 + (x2 - x1) * t2, y1 + (y2 - y1) * t2)], fill=_hex(color), width=w)
                pos += seg + gap

    def arc_text(self, cx, cy, text, size, color):
        font = self.font(size, True)
        w = int(self.d.textlength(str(text), font=font)) + 6
        h = int(size * self.scale * 1.6)
        tmp = Image.new("RGBA", (max(1, w), max(1, h)), (0, 0, 0, 0))
        td = ImageDraw.Draw(tmp)
        td.text((w / 2, h / 2), str(text), font=font, fill=_hex(color), anchor="mm")
        tmp = tmp.rotate(90, expand=True)
        self.img.alpha_composite(tmp, (int(self.s(cx) - tmp.width / 2), int(self.s(cy) - tmp.height / 2)))


def _draw_band(c: _Canvas, b, theme: Theme):
    c.rect(b.x, b.y, b.w, b.h, b.fill or theme.band_fill, b.stroke or theme.band_stroke,
           1, radius=b.radius)
    if b.label:
        if b.label_side == "top":
            c.text((b.x + 12, b.y + 14), b.label, b.label_size, b.label_color or theme.band_label,
                   True, anchor="lm")
        else:
            c.arc_text(b.x + 19, b.y + b.h / 2, b.label, b.label_size, b.label_color or theme.band_label)


def _draw_shape(c: _Canvas, n: Node, theme: Theme):
    fill = n.fill or theme.node_fill
    stroke = n.stroke or theme.node_stroke
    x, y, w, h = n.x, n.y, n.w, n.h
    s = n.shape
    if s in ("rect", "table", "predefined"):
        c.rect(x, y, w, h, fill, stroke, 1.2, radius=2)
    elif s in ("round", "subprocess"):
        c.rect(x, y, w, h, fill, stroke, 1.2, radius=n.radius)
    elif s == "stadium":
        c.rect(x, y, w, h, fill, stroke, 1.2, radius=h / 2)
    elif s in ("ellipse", "circle"):
        c.ellipse(x, y, w, h, fill, stroke, 1.2)
    elif s == "diamond":
        c.polygon([(x + w / 2, y), (x + w, y + h / 2), (x + w / 2, y + h), (x, y + h / 2)],
                  fill, stroke, 1.2)
    elif s == "parallelogram":
        k = min(14.0, w * 0.18)
        c.polygon([(x + k, y), (x + w, y), (x + w - k, y + h), (x, y + h)], fill, stroke, 1.2)
    elif s == "hexagon":
        k = min(16.0, w * 0.2)
        c.polygon([(x + k, y), (x + w - k, y), (x + w, y + h / 2),
                   (x + w - k, y + h), (x + k, y + h), (x, y + h / 2)], fill, stroke, 1.2)
    elif s == "document":
        y2 = y + h
        pts = [(x, y), (x + w, y), (x + w, y2 - 10)]
        for i in range(1, 9):
            t = i / 8.0
            pts.append((x + w * (1 - t), y2 - 10 + 7 * math.sin(math.pi * t * 2)))
        pts += [(x, y2 - 8)]
        c.polygon(pts, fill, stroke, 1.2)
    elif s == "cylinder":
        ry = min(9.0, h * 0.16)
        c.rect(x, y + ry, w, h - 2 * ry, fill)
        c.d.pieslice(c.box(x, y + h - 2 * ry, w, 2 * ry), 0, 180, fill=_hex(fill))
        c.line([(x, y + ry), (x, y + h - ry)], stroke, 1.2)
        c.line([(x + w, y + ry), (x + w, y + h - ry)], stroke, 1.2)
        bbox = c.box(x, y + h - 2 * ry, w, 2 * ry)
        c.d.arc(bbox, 0, 180, fill=_hex(stroke), width=max(1, int(1.2 * c.scale)))
        c.ellipse(x, y, w, 2 * ry, fill, stroke, 1.2)
    elif s == "predefined":
        inset = min(9.0, w * 0.1)
        c.line([(x + inset, y), (x + inset, y + h)], stroke, 1)
        c.line([(x + w - inset, y), (x + w - inset, y + h)], stroke, 1)
    if s == "subprocess":
        plus = min(12.0, h * 0.2)
        cx, cy = x + w / 2, y + h - plus - 5
        c.line([(cx - plus / 2, cy), (cx + plus / 2, cy)], stroke, 1.4)
        c.line([(cx, cy - plus / 2), (cx, cy + plus / 2)], stroke, 1.4)
    if s == "table":
        head_fill = blend(fill, stroke, 0.35)
        c.d.rounded_rectangle(c.box(x, y, w, h), radius=c.s(4), fill=_hex(fill),
                              outline=_hex(stroke), width=max(1, int(1.2 * c.scale)))
        c.d.rounded_rectangle(c.box(x, y, w, n.header_h + 8), radius=c.s(4), fill=_hex(head_fill))
        c.rect(x, y + n.header_h - 4, w, 4, head_fill)
        c.line([(x, y + n.header_h), (x + w, y + n.header_h)], stroke, 1)
        c.line([(x + n.name_col + 4, y + n.header_h), (x + n.name_col + 4, y + h)],
               blend(stroke, fill, 0.35), 0.8)
        for i in range(1, len(n.rows or [])):
            ry = y + n.header_h + n.row_h * i
            c.line([(x + 4, ry), (x + w - 4, ry)], blend(stroke, fill, 0.55), 0.7)


def _draw_node_text(c: _Canvas, n: Node, theme: Theme):
    if n.shape == "table":
        hf = n.font_size
        rf = max(8.0, hf - 1.5)
        c.text((n.x + n.pad + 2, n.y + n.header_h / 2), n.label, hf, n.text or theme.node_text,
               True, anchor="lm")
        for i, r in enumerate(n.rows or []):
            cy = n.y + n.header_h + n.row_h * (i + 0.5)
            if r.key:
                key_color = "#F59E0B" if r.key == "PK" else "#8B5CF6"
                kw = measure_text(r.key, rf - 2, True) + 6
                c.rect(n.x + n.pad, cy - rf * 0.62, kw, rf + 2, key_color, radius=2.5)
                c.text((n.x + n.pad + kw / 2, cy), r.key, rf - 2, "#FFFFFF", True, anchor="mm")
            name_x = n.x + n.pad + (measure_text("PK", rf - 2, True) + 10 if r.key else 0)
            c.text((name_x, cy), r.name, rf, n.text or theme.node_text, r.key == "PK", anchor="lm")
            if r.type:
                c.text((n.x + n.w - n.pad, cy), r.type, rf - 0.5, theme.node_sub, False, anchor="rm")
        return
    fs = n.font_size
    fs2 = max(8.0, fs - 2.0)
    lh = fs * 1.32
    sub_lh = fs2 * 1.34
    sub_h = len(n.sublines) * sub_lh + (3 if n.sublines else 0)
    block_h = len(n.lines) * lh + sub_h
    top = n.y
    left = n.x + n.pad
    width = n.w - 2 * n.pad
    if n.icon and n.icon_pos == "top":
        top += n.icon_size + 6
    elif n.icon and n.icon_pos == "left":
        left += n.icon_size + 6
        width -= n.icon_size + 6
    area_h = n.h - (top - n.y) - n.pad
    block_top = top + max(0.0, (area_h - block_h) / 2)
    cx = left + width / 2
    anchor = "mm" if n.align == "center" else "lm"
    tx = cx if n.align == "center" else left
    y = block_top
    for line in n.lines:
        c.text((tx, y + lh / 2), line, fs, n.text or theme.node_text, n.bold, anchor=anchor)
        y += lh
    if n.sublines:
        y += 3
        for line in n.sublines:
            c.text((tx, y + sub_lh / 2), line, fs2, theme.node_sub, False, anchor=anchor)
            y += sub_lh


def _draw_icon(c: _Canvas, n: Node):
    ic = n.icon
    if not ic:
        return
    size = n.icon_size
    if n.icon_pos == "top":
        x = n.x + (n.w - size) / 2
        y = n.y + n.pad
    else:
        x = n.x + n.pad
        y = n.y + (n.h - size) / 2
    if ic.kind == "file" and ic.path and os.path.exists(ic.path):
        try:
            im = Image.open(ic.path).convert("RGBA")
            im = im.resize((max(1, int(c.s(size))), max(1, int(c.s(size)))), Image.LANCZOS)
            c.img.alpha_composite(im, (int(c.s(x)), int(c.s(y))))
            return
        except Exception:
            pass
    c.rect(x, y, size, size, ic.color, radius=size * 0.26)
    c.text((x + size / 2, y + size / 2), ic.text, size * 0.40, "#FFFFFF", True, anchor="mm")


def _draw_edge(c: _Canvas, e: Edge, theme: Theme):
    color = e.resolved_color(theme)
    poly = sample_polyline(e.points, e.style == "curve")
    if len(poly) >= 2:
        c.line(poly, color, e.width, dash=e.dash)
    if e.arrow_end:
        c.polygon(arrow_triangle(poly, True, max(7.0, e.width * 4.2)), color)
    if e.arrow_start:
        c.polygon(arrow_triangle(poly, False, max(7.0, e.width * 4.2)), color)
    for kind, at_end in ((e.start_marker, False), (e.end_marker, True)):
        for seg in marker_segments(poly, at_end, kind, 9.0):
            c.line(seg, color, e.width)


def _draw_edge_label(c: _Canvas, e: Edge, theme: Theme):
    # meta 可选：label_size 改字号，label_bg=False 去掉文字底色
    # （教材式黑白框图要求"是/否"直接压在图上，底色会把连线切断一段）
    fs = float(e.meta.get("label_size", 9.0))
    bg = bool(e.meta.get("label_bg", True))
    for text, xy in e.label_items():
        lines = wrap_text(text, fs, False, 140)
        tw = max(measure_text(l, fs, False) for l in lines)
        bh = len(lines) * fs * 1.3
        cx, cy = xy
        if bg:
            c.rect(cx - tw / 2 - 5, cy - bh / 2 - 2.5, tw + 10, bh + 5, theme.edge_label_bg, radius=4)
        for i, line in enumerate(lines):
            c.text((cx, cy - bh / 2 + fs * 1.3 * (i + 0.5)), line, fs, theme.edge_label_text,
                   False, anchor="mm")


def render(diagram: Diagram, path: str, scale: float = 2.0):
    theme = diagram.theme
    c = _Canvas((diagram.width, diagram.height), scale)
    c.img.paste(_hex(theme.bg), (0, 0, c.img.width, c.img.height))
    for b in diagram.bands:
        _draw_band(c, b, theme)
    for e in diagram.edges:
        _draw_edge(c, e, theme)
    for n in diagram.nodes:
        _draw_shape(c, n, theme)
        _draw_icon(c, n)
        _draw_node_text(c, n, theme)
    for e in diagram.edges:
        _draw_edge_label(c, e, theme)
    if diagram.title:
        c.text((diagram.padding, 22), diagram.title, 18, theme.title, True, anchor="lm")
    if diagram.subtitle:
        c.text((diagram.padding, 40), diagram.subtitle, 10.5, theme.subtitle, False, anchor="lm")
    if diagram.legend:
        x = diagram.padding
        y = diagram.height - 14
        for item in diagram.legend:
            c.rect(x, y - 6.5, 13, 13, item.color, radius=4)
            c.text((x + 30, y), item.label, 9.5, theme.node_sub, False, anchor="lm")
            x += 30 + measure_text(item.label, 9.5, False)
    if diagram.footer:
        c.text((diagram.width - diagram.padding, diagram.height - 14), diagram.footer, 9,
               theme.subtitle, False, anchor="rm")
    out = c.img.convert("RGB")
    out.save(path, "PNG", dpi=(72 * scale, 72 * scale))
    return path
