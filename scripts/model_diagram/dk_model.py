"""图形模型、主题、文本度量与几何工具。"""

from __future__ import annotations

import math
import os
import re
from dataclasses import dataclass, field
from typing import Optional

try:  # Pillow 用于文本度量与 PNG 输出
    from PIL import ImageFont
except Exception:  # pragma: no cover
    ImageFont = None

_FONT_CACHE: dict = {}

_FONT_PATHS = [
    (r"C:\Windows\Fonts\msyh.ttc", 0),
    (r"C:\Windows\Fonts\msyhbd.ttc", 0),
    (r"C:\Windows\Fonts\simhei.ttf", 0),
    (r"C:\Windows\Fonts\seguisb.ttf", 0),
    (r"C:\Windows\Fonts\segoeui.ttf", 0),
    ("/System/Library/Fonts/PingFang.ttc", 0),
    ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 0),
]

CJK_RE = re.compile(r"[\u2e80-\u9fff\uff00-\uffef\u3000-\u303f]")
TOKEN_RE = re.compile(r"[A-Za-z0-9@._+\-/#]+|\s+|.")


def _pick_font_path(bold: bool):
    if bold:
        for path, idx in _FONT_PATHS:
            if "segoeui" in path and "seguisb" not in path:
                continue
            if os.path.exists(path):
                return path, idx
    for path, idx in _FONT_PATHS:
        if os.path.exists(path):
            return path, idx
    return None, 0


def font_for(size: float, bold: bool = False):
    """返回 (path, index, size_int)，用于 PNG 渲染与文本度量。"""
    size_i = max(1, int(round(size)))
    key = (size_i, bold)
    if key in _FONT_CACHE:
        return _FONT_CACHE[key]
    path, idx = _pick_font_path(bold)
    entry = (path, idx, size_i)
    _FONT_CACHE[key] = entry
    return entry


def pillow_font(size: float, bold: bool = False):
    if ImageFont is None:
        return None
    key = ("pil", int(round(size)), bold)
    if key in _FONT_CACHE:
        return _FONT_CACHE[key]
    path, idx, size_i = font_for(size, bold)
    try:
        f = ImageFont.truetype(path, size_i, index=idx) if path else ImageFont.load_default()
    except Exception:
        f = ImageFont.load_default()
    _FONT_CACHE[key] = f
    return f


def measure_text(text: str, size: float, bold: bool = False) -> float:
    """以 pt 为单位估算单行宽度（尽量使用真实字体度量）。"""
    if not text:
        return 0.0
    f = pillow_font(size, bold)
    if f is not None and hasattr(f, "getlength"):
        try:
            return float(f.getlength(text))
        except Exception:
            pass
    width = 0.0
    for ch in text:
        if CJK_RE.match(ch) or ch in "，。、；：！？（）《》“”‘’":
            width += size
        elif ch.isspace():
            width += size * 0.32
        elif ch.isupper() or ch.isdigit():
            width += size * 0.62
        elif ch in "il.,:;'|!":
            width += size * 0.30
        else:
            width += size * 0.55
    return width


def wrap_text(text: str, size: float, bold: bool, max_width: float) -> list:
    """中英混排折行，返回每行文本。"""
    if text is None:
        return []
    lines: list = []
    for para in str(text).split("\n"):
        if para == "":
            lines.append("")
            continue
        tokens = TOKEN_RE.findall(para)
        cur = ""
        for tok in tokens:
            if not cur and tok.isspace():
                continue
            cand = cur + tok
            if measure_text(cand, size, bold) <= max_width or not cur:
                cur = cand
            else:
                lines.append(cur.rstrip())
                cur = tok.lstrip() if tok.isspace() else tok
        lines.append(cur.rstrip())
    return lines


def normalize_key(name: str) -> str:
    return re.sub(r"[\s\-_.·/]+", "", str(name or "").strip().lower())


# ---------------------------------------------------------------- 主题

@dataclass
class Theme:
    name: str = "light"
    bg: str = "#FFFFFF"
    title: str = "#0F172A"
    subtitle: str = "#64748B"
    band_fill: str = "#F8FAFC"
    band_stroke: str = "#E2E8F0"
    band_label: str = "#475569"
    node_fill: str = "#FFFFFF"
    node_stroke: str = "#CBD5E1"
    node_text: str = "#0F172A"
    node_sub: str = "#64748B"
    edge: str = "#94A3B8"
    edge_label_bg: str = "#FFFFFF"
    edge_label_text: str = "#475569"
    accent: list = field(default_factory=lambda: [
        "#3B82F6", "#8B5CF6", "#0EA5E9", "#10B981", "#F59E0B", "#EF4444"])
    font: str = "Microsoft YaHei"

    def color_at(self, i: int) -> str:
        return self.accent[int(i) % len(self.accent)]


THEMES = {
    "light": Theme(),
    "dark": Theme(
        name="dark", bg="#0B1220", title="#E2E8F0", subtitle="#94A3B8",
        band_fill="#121B2B", band_stroke="#243149", band_label="#A5B4CB",
        node_fill="#1A2438", node_stroke="#334155", node_text="#E2E8F0",
        node_sub="#94A3B8", edge="#63788F", edge_label_bg="#0E1726",
        edge_label_text="#CBD5E1",
        accent=["#60A5FA", "#A78BFA", "#22D3EE", "#34D399", "#FBBF24", "#F87171"]),
    "tech-blue": Theme(
        name="tech-blue", bg="#F5F9FF", title="#0B2A5B", subtitle="#5B7CA6",
        band_fill="#E8F2FF", band_stroke="#C7DDFB", band_label="#1D4ED8",
        node_fill="#FFFFFF", node_stroke="#B9D5F8", node_text="#0B2A5B",
        node_sub="#5B7CA6", edge="#4C8DF6", edge_label_bg="#FFFFFF",
        edge_label_text="#1E40AF",
        accent=["#1D4ED8", "#0EA5E9", "#6366F1", "#0891B2", "#2563EB", "#7C3AED"]),
    "eye-green": Theme(
        name="eye-green", bg="#F7FBF6", title="#14532D", subtitle="#4B7A5A",
        band_fill="#EDF7E9", band_stroke="#CFE8C7", band_label="#166534",
        node_fill="#FFFFFF", node_stroke="#C3DFBB", node_text="#14532D",
        node_sub="#4B7A5A", edge="#6BA368", edge_label_bg="#F7FBF6",
        edge_label_text="#166534",
        accent=["#16A34A", "#65A30D", "#0D9488", "#84CC16", "#059669", "#4D7C0F"]),
}

THEME_NAMES = list(THEMES.keys())

SHAPES = {"rect", "round", "stadium", "ellipse", "circle", "diamond",
          "parallelogram", "document", "predefined", "subprocess", "hexagon",
          "cylinder", "table"}


def get_theme(name: str = "light") -> Theme:
    return THEMES.get((name or "light").strip().lower(), THEMES["light"])


def hex_to_rgb(color: str):
    c = (color or "#000000").lstrip("#")
    if len(c) == 3:
        c = "".join(ch * 2 for ch in c)
    try:
        return int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16)
    except Exception:
        return (0, 0, 0)


def rgb_to_hex(rgb) -> str:
    return "#%02X%02X%02X" % tuple(max(0, min(255, int(round(v)))) for v in rgb)


def blend(c1: str, c2: str, t: float) -> str:
    """c1 向 c2 混合 t（0~1）。"""
    r1, g1, b1 = hex_to_rgb(c1)
    r2, g2, b2 = hex_to_rgb(c2)
    return rgb_to_hex((r1 + (r2 - r1) * t, g1 + (g2 - g1) * t, b1 + (b2 - b1) * t))


def luminance(color: str) -> float:
    r, g, b = hex_to_rgb(color)
    return (0.299 * r + 0.587 * g + 0.114 * b) / 255.0


# ---------------------------------------------------------------- 图标

@dataclass
class Icon:
    kind: str = "mono"          # mono | file
    path: str = ""
    text: str = ""
    color: str = "#64748B"


def monogram(name: str) -> str:
    s = str(name or "").strip()
    if not s:
        return "?"
    if CJK_RE.search(s):
        return s[0]
    words = re.split(r"[\s\-_/]+", s)
    letters = "".join(w[0] for w in words if w)
    if len(letters) < 2:
        letters = s[:2]
    return letters[:2].upper()


def resolve_icon(name: str, catalog: dict, logo_dir: Optional[str],
                 fallback_color: str = "#64748B", abbr: str = "",
                 color: str = "") -> Optional[Icon]:
    """按名称解析官方 Logo：本地 PNG 优先，其次品牌色字母徽标。"""
    key = normalize_key(name)
    meta = {}
    for k, v in (catalog or {}).items():
        if normalize_key(k) == key:
            meta = v or {}
            break
    key_color = color or meta.get("color") or fallback_color
    slug = meta.get("slug") or normalize_key(name)
    abbr_text = abbr or meta.get("abbr") or monogram(name)
    if logo_dir and os.path.isdir(logo_dir):
        for ext in (".png", ".jpg", ".jpeg", ".webp", ".svg"):
            for cand in (slug, normalize_key(name), str(name).strip()):
                path = os.path.join(logo_dir, f"{cand}{ext}")
                if os.path.exists(path):
                    if ext == ".svg":
                        continue  # SVG 无法直接嵌入 PNG/PPTX，回退徽标
                    return Icon(kind="file", path=path, text=abbr_text, color=key_color)
    return Icon(kind="mono", text=abbr_text, color=key_color)


# ---------------------------------------------------------------- 图元

@dataclass
class Row:
    name: str = ""
    type: str = ""
    key: str = ""          # PK / FK / UK / ""


@dataclass
class LegendItem:
    label: str = ""
    color: str = "#64748B"
    shape: str = "round"


@dataclass
class Node:
    id: str = ""
    label: str = ""
    sublabel: str = ""
    shape: str = "round"          # rect|round|stadium|ellipse|diamond|parallelogram|
                                  # document|predefined|subprocess|hexagon|cylinder|table
    x: float = 0.0
    y: float = 0.0
    w: float = 0.0
    h: float = 0.0
    fill: Optional[str] = None
    stroke: Optional[str] = None
    text: Optional[str] = None
    font_size: float = 12.0
    bold: bool = False
    pad: float = 9.0
    icon: Optional[Icon] = None
    icon_size: float = 26.0
    icon_pos: str = "top"          # top | left | none
    rows: list = field(default_factory=list)
    header_h: float = 28.0
    row_h: float = 20.0
    name_col: float = 90.0
    align: str = "center"          # center | left
    radius: float = 7.0
    lines: list = field(default_factory=list)
    sublines: list = field(default_factory=list)
    meta: dict = field(default_factory=dict)

    # -- 布局辅助 ------------------------------------------------------
    def inner_width(self) -> float:
        w = self.w - 2 * self.pad
        if self.icon and self.icon_pos == "left":
            w -= self.icon_size + 6
        if self.shape == "diamond":
            w *= 0.60
        elif self.shape in ("ellipse", "hexagon"):
            w *= 0.80
        elif self.shape == "parallelogram":
            w *= 0.82
        return max(24.0, w)

    def prepare(self, theme: Theme, min_w: float = 0.0, max_w: float = 200.0):
        if self.shape == "table":
            self._prepare_table(theme)
            return
        fs = self.font_size
        fs2 = max(8.0, fs - 2.0)
        if self.w <= 0:
            natural = max(measure_text(s, fs, self.bold) for s in self.label.split("\n")) + 2 * self.pad
            if self.icon and self.icon_pos == "left":
                natural += self.icon_size + 6
            self.w = max(min_w, min(max_w, natural))
        self.lines = wrap_text(self.label, fs, self.bold, self.inner_width())
        self.sublines = wrap_text(self.sublabel, fs2, False, self.inner_width()) if self.sublabel else []
        lh = fs * 1.32
        sub_h = len(self.sublines) * (fs2 * 1.34) + (3 if self.sublines else 0)
        block = len(self.lines) * lh + sub_h
        icon_h = (self.icon_size + 6) if (self.icon and self.icon_pos == "top") else 0
        need = block + 2 * self.pad + icon_h
        if self.h <= 0:
            self.h = max(44.0, need)
        elif need > self.h:
            self.h = need

    def _prepare_table(self, theme: Theme):
        fs = self.font_size
        hf = fs
        rf = max(8.0, fs - 1.5)
        self.header_h = max(26.0, hf * 1.35 + 12)
        self.row_h = max(18.0, rf * 1.35 + 7)
        name_w = measure_text("字段", rf, False)
        type_w = measure_text("类型", rf - 0.5, False)
        for r in self.rows:
            name_w = max(name_w, measure_text(r.name, rf, bool(r.key == "PK")) + 14)
            type_w = max(type_w, measure_text(r.type, rf - 0.5, False))
        self.name_col = name_w + 14
        need_w = self.name_col + type_w + 2 * self.pad + 10
        need_w = max(need_w, measure_text(self.label, hf, True) + 2 * self.pad + 10)
        if self.w <= 0:
            self.w = need_w
        else:
            self.w = max(self.w, need_w)
        self.h = self.header_h + self.row_h * max(1, len(self.rows)) + 2
        self.lines = [self.label]
        self.sublines = []

    def anchor(self, side: str, frac: float = 0.5):
        x, y, w, h = self.x, self.y, self.w, self.h
        if side == "top":
            return (x + w * frac, y)
        if side == "bottom":
            return (x + w * frac, y + h)
        if side == "left":
            return (x, y + h * frac)
        if side == "right":
            return (x + w, y + h * frac)
        return (x + w / 2, y + h / 2)


@dataclass
class Edge:
    src: str = ""
    dst: str = ""
    points: list = field(default_factory=list)
    style: str = "ortho"        # ortho | straight | curve
    arrow_end: bool = True
    arrow_start: bool = False
    color: Optional[str] = None
    width: float = 1.6
    dash: bool = False
    label: str = ""
    label_xy: Optional[tuple] = None
    extra_labels: list = field(default_factory=list)   # [(text, (x, y)), ...]
    start_marker: str = ""      # one | many | zero_one | zero_many
    end_marker: str = ""
    meta: dict = field(default_factory=dict)

    def resolved_color(self, theme: Theme) -> str:
        return self.color or theme.edge

    def label_point(self):
        if self.label_xy:
            return self.label_xy
        pts = self.points
        if not pts:
            return (0, 0)
        return (pts[len(pts) // 2][0], pts[len(pts) // 2][1])

    def label_items(self):
        """返回所有需要绘制的标签 (text, center)。"""
        items = []
        if self.label:
            items.append((self.label, self.label_point()))
        for text, xy in self.extra_labels:
            if text:
                items.append((str(text), xy))
        return items


@dataclass
class Band:
    x: float = 0.0
    y: float = 0.0
    w: float = 0.0
    h: float = 0.0
    label: str = ""
    fill: Optional[str] = None
    stroke: Optional[str] = None
    label_color: Optional[str] = None
    label_side: str = "left"     # left | top
    radius: float = 10.0
    label_size: float = 11.0
    meta: dict = field(default_factory=dict)


@dataclass
class Diagram:
    title: str = ""
    subtitle: str = ""
    footer: str = ""
    width: float = 0.0
    height: float = 0.0
    theme: Theme = field(default_factory=get_theme)
    nodes: list = field(default_factory=list)
    edges: list = field(default_factory=list)
    bands: list = field(default_factory=list)
    legend: list = field(default_factory=list)
    padding: float = 24.0
    node_map: dict = field(default_factory=dict)

    def add_node(self, node: Node) -> Node:
        self.nodes.append(node)
        self.node_map[node.id] = node
        return node

    def get(self, key: str) -> Optional[Node]:
        key = str(key)
        if key in self.node_map:
            return self.node_map[key]
        nk = normalize_key(key)
        for node in self.nodes:
            if normalize_key(node.id) == nk or normalize_key(node.label) == nk:
                return node
        return None

    def prepare(self):
        for n in self.nodes:
            n.prepare(self.theme)
        if not self.width:
            self.width = max((b.x + b.w for b in self.bands), default=0)
            self.width = max(self.width, max((n.x + n.w for n in self.nodes), default=0)) + 2 * self.padding
        if not self.height:
            self.height = max((b.y + b.h for b in self.bands), default=0)
            self.height = max(self.height, max((n.y + n.h for n in self.nodes), default=0)) + 2 * self.padding

    def all_points(self):
        pts = []
        for e in self.edges:
            pts.extend(e.points)
        return pts


# ---------------------------------------------------------------- 几何工具

def sample_polyline(points, curve: bool = False, samples: int = 18):
    """把（可能的）贝塞尔曲线采样为折线，供 PNG/PPTX 使用。"""
    pts = [(float(p[0]), float(p[1])) for p in points]
    if not curve or len(pts) < 3:
        return pts
    if len(pts) == 4:
        p0, p1, p2, p3 = pts
        out = []
        for i in range(samples + 1):
            t = i / samples
            u = 1 - t
            out.append((
                u ** 3 * p0[0] + 3 * u ** 2 * t * p1[0] + 3 * u * t ** 2 * p2[0] + t ** 3 * p3[0],
                u ** 3 * p0[1] + 3 * u ** 2 * t * p1[1] + 3 * u * t ** 2 * p2[1] + t ** 3 * p3[1],
            ))
        return out
    if len(pts) == 3:
        p0, p1, p2 = pts
        out = []
        for i in range(samples + 1):
            t = i / samples
            u = 1 - t
            out.append((u * u * p0[0] + 2 * u * t * p1[0] + t * t * p2[0],
                        u * u * p0[1] + 2 * u * t * p1[1] + t * t * p2[1]))
        return out
    # Catmull-Rom 平滑折线
    pad = [pts[0]] + pts + [pts[-1]]
    out = []
    for i in range(len(pad) - 3):
        p0, p1, p2, p3 = pad[i], pad[i + 1], pad[i + 2], pad[i + 3]
        for j in range(samples // 3 or 1):
            t = j / max(1, (samples // 3))
            t2, t3 = t * t, t * t * t
            x = 0.5 * ((2 * p1[0]) + (-p0[0] + p2[0]) * t +
                       (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * t2 +
                       (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * t3)
            y = 0.5 * ((2 * p1[1]) + (-p0[1] + p2[1]) * t +
                       (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t2 +
                       (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t3)
            out.append((x, y))
    out.append(pts[-1])
    return out


def _unit(dx: float, dy: float):
    d = math.hypot(dx, dy)
    if d < 1e-6:
        return (1.0, 0.0), d
    return (dx / d, dy / d), d


def arrow_triangle(points, at_end: bool = True, size: float = 8.0):
    if len(points) < 2:
        return []
    if at_end:
        tip, prev = points[-1], points[-2]
    else:
        tip, prev = points[0], points[1]
    (ux, uy), _ = _unit(tip[0] - prev[0], tip[1] - prev[1])
    if at_end:
        (ux, uy) = (-ux, -uy)  # 从 tip 指向内部
    bx, by = tip[0] + ux * size, tip[1] + uy * size
    px, py = -uy, ux
    half = size * 0.5
    return [(tip[0], tip[1]), (bx + px * half, by + py * half), (bx - px * half, by - py * half)]


def marker_segments(points, at_end: bool = True, kind: str = "", size: float = 10.0):
    """ER 基数标记（Crow's Foot / UML）的线段集合。"""
    if not kind or len(points) < 2:
        return []
    if at_end:
        p, prev = points[-1], points[-2]
    else:
        p, prev = points[0], points[1]
    (dx, dy), _ = _unit(p[0] - prev[0], p[1] - prev[1])
    if at_end:
        dx, dy = -dx, -dy
    px, py = -dy, dx
    segs = []
    if kind in ("one", "zero_one"):
        cx, cy = p[0], p[1]
        segs.append([(cx + px * size * 0.6, cy + py * size * 0.6),
                     (cx - px * size * 0.6, cy - py * size * 0.6)])
    if kind in ("many", "zero_many"):
        apex = (p[0] + dx * size * 1.3, p[1] + dy * size * 1.3)
        segs.append([apex, (p[0] + px * size * 0.55, p[1] + py * size * 0.55)])
        segs.append([apex, p])
        segs.append([apex, (p[0] - px * size * 0.55, p[1] - py * size * 0.55)])
    if kind in ("zero_one", "zero_many"):
        c = (p[0] + dx * (size * 1.3 + 6), p[1] + dy * (size * 1.3 + 6))
        segs.append(_circle_points(c, 4.5))
    return segs


def _circle_points(center, radius: float, n: int = 14):
    cx, cy = center
    return [(cx + radius * math.cos(2 * math.pi * i / n),
             cy + radius * math.sin(2 * math.pi * i / n)) for i in range(n + 1)]
