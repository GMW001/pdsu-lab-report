#!/usr/bin/env python3
"""Standard GB/T 1526 program-flowchart generator, zero third-party dependencies.

Reproduces the textbook flowchart style used by the golden sample:
terminal (roundrect), I/O (parallelogram), process (rect), decision (diamond),
black/white, orthogonal arrows, 是/否 labels, outer-side loop lanes.

Outputs:
  *.dot   Graphviz / neato source, compatible with skills/word-flowchart/
  *.svg   standalone vector image (no Graphviz needed)
  --embed inserts an editable VML drawing into a .docx cell (Word renders the
          Chinese text itself, so no font rasterisation and no Pillow is needed)

spec.json (all coordinates optional; auto grid layout when omitted):
{
  "title": "",            // optional; empty = no title (default). The textbook
                          // sample had a red 流程图 caption, but inside a Word
                          // report it duplicates the figure caption, so we omit it.
  "width": 470, "height": 500,
  "nodes": [
    {"id":"start", "text":"开始",      "shape":"terminal", "x":200, "y":50},
    {"id":"input", "text":"输入 N",    "shape":"io",        "x":200, "y":130},
    {"id":"check", "text":"N > 0 ?",   "shape":"decision",  "x":200, "y":225}
  ],
  "edges": [
    {"from":"start", "to":"input"},
    {"from":"check", "to":"next", "rule":"down",  "label":"是"},
    {"from":"check", "to":"out",  "rule":"right_out", "label":"否"},
    {"from":"next",  "to":"check","rule":"left_loop"}
  ]
}

shape: terminal | io | process | decision | connector | predefined
rule : auto | down | ortho_hv | ortho_vh | right_out | left_out
       side_right | side_left | left_loop | right_loop | down_left_down
       right_loop_top
       (down_left_down = drop, turn left, then re-enter the target from above;
        used to bring 结束 back to the centre line from a right-side 输出 box)
       (right_loop_top = leave source on its right, run up the outer lane, then
        enter the target from above; used when the target's right side is taken)
       (loop rules accept optional "lane": x coordinate of the return channel)
"""

import argparse
import json
import os
import re
import shutil
import sys
import tempfile
import zipfile
from pathlib import Path
import xml.etree.ElementTree as ET

W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
V_NS = "urn:schemas-microsoft-com:vml"
O_NS = "urn:schemas-microsoft-com:office:office"
W = "{%s}" % W_NS
V = "{%s}" % V_NS
O = "{%s}" % O_NS
XML_SPACE = "{http://www.w3.org/XML/1998/namespace}space"

SHAPES = {
    "terminal":   ("起止框",     "oval",          100, 36),
    "io":         ("输入输出框", "parallelogram", 140, 40),
    "process":    ("处理框",     "box",           140, 40),
    "decision":   ("判断框",     "diamond",       150, 70),
    "connector":  ("连接点",     "circle",         24, 24),
    "predefined": ("预定义处理", "box,peripheries=2", 140, 40),
}
DOT_SHAPE = {k: v[1] for k, v in SHAPES.items()}
CELL_MAP = {
    "一_实验目的及要求": (1, 6, 1), "二_实验内容": (1, 7, 1),
    "三_实验设备与环境": (1, 8, 1), "四_实验设计方案": (1, 9, 1),
    "五_实验结果": (2, 1, 1), "六_实验小结": (2, 2, 1), "附录": (3, 1, 1),
}
DEFAULT_CELL = "四_实验设计方案"


def norm_spec(spec):
    nodes = []
    for i, n in enumerate(spec.get("nodes", [])):
        shape = n.get("shape", "process")
        if shape not in SHAPES:
            raise ValueError("unknown shape: %s (node %s)" % (shape, n.get("id")))
        _, _, dw, dh = SHAPES[shape]
        nodes.append({
            "id": str(n["id"]), "text": str(n.get("text", "")), "shape": shape,
            "x": float(n.get("x", 200 if n.get("col") != "right" else 370)),
            "y": float(n.get("y", 60 + i * 76)),
            "w": float(n.get("w", dw)), "h": float(n.get("h", dh)),
        })
    by_id = {n["id"]: n for n in nodes}
    if len(by_id) != len(nodes):
        raise ValueError("duplicate node id")
    edges = []
    for e in spec.get("edges", []):
        a, b = str(e["from"]), str(e["to"])
        if a not in by_id or b not in by_id:
            raise ValueError("edge references missing node: %s -> %s" % (a, b))
        edges.append({
            "from": a, "to": b, "rule": e.get("rule", "auto"),
            "label": str(e.get("label", "")), "lane": e.get("lane"),
            # 可选：手工指定标签落点 [x, y]，用于回环/汇合处自动落点不理想的情况
            "label_xy": e.get("label_xy"),
        })
    w = float(spec.get("width", 470))
    h = float(spec.get("height", max((n["y"] + n["h"] / 2 + 50 for n in nodes), default=300)))
    s = {"title": str(spec.get("title", "")), "nodes": nodes,
         "edges": edges, "by_id": by_id, "width": w, "height": h}
    return fit_canvas(s)


def orthogonalize(points):
    """Turn every diagonal segment into an axis-aligned H-V elbow (D-09).

    Graphviz defines ``splines=ortho`` as "polylines of axis-aligned segments"
    (https://graphviz.org/docs/attrs/splines/), and flowchart-standard.md
    requires 正交折线箭头. A segment whose endpoints differ in BOTH x and y is
    a diagonal, so insert a corner at (x2, y1): horizontal first, then vertical.
    Already-orthogonal polylines pass through unchanged, which keeps loop-rule
    point indices (pts[2]/pts[3] for label placement) stable.
    """
    out = [tuple(points[0])]
    for x2, y2 in points[1:]:
        x1, y1 = out[-1]
        if abs(x1 - x2) > 1e-6 and abs(y1 - y2) > 1e-6:
            out.append((x2, y1))
        out.append((x2, y2))
    return out


def route(s, edge):
    a, b = s["by_id"][edge["from"]], s["by_id"][edge["to"]]
    ax, ay, aw, ah = a["x"], a["y"], a["w"], a["h"]
    bx, by, bw, bh = b["x"], b["y"], b["w"], b["h"]
    xs = [n["x"] - n["w"] / 2 for n in s["nodes"]] + [n["x"] + n["w"] / 2 for n in s["nodes"]]
    left_lane = float(edge["lane"]) if edge["lane"] is not None else min(xs) - 30
    right_lane = float(edge["lane"]) if edge["lane"] is not None else max(xs) + 30
    rule = edge["rule"]
    if rule == "auto":
        rule = "down" if abs(ax - bx) < 3 else "ortho_hv"
    # An explicit "down" between two different x columns would be a diagonal.
    # Normalise it to the same ortho_hv elbow that "auto" already picks (D-09).
    if rule == "down" and abs(ax - bx) > 3:
        rule = "ortho_hv"
    table = {
        "down":        [(ax, ay + ah / 2), (bx, by - bh / 2)],
        "ortho_hv":    [(ax, ay + ah / 2), (bx, ay + ah / 2), (bx, by - bh / 2)],
        "ortho_vh":    [(ax, ay + ah / 2), (ax, by - bh / 2), (bx, by - bh / 2)],
        "right_out":   [(ax + aw / 2, ay), (bx, ay), (bx, by - bh / 2)],
        "left_out":    [(ax - aw / 2, ay), (bx, ay), (bx, by - bh / 2)],
        "side_right":  [(ax + aw / 2, ay), (bx - bw / 2, by)],
        "side_left":   [(ax - aw / 2, ay), (bx + bw / 2, by)],
        "left_loop":   [(ax - aw / 2, ay), (left_lane, ay), (left_lane, by), (bx - bw / 2, by)],
        "right_loop":  [(ax + aw / 2, ay), (right_lane, ay), (right_lane, by), (bx + bw / 2, by)],
        "down_left_down": [(ax, ay + ah / 2), (ax, by - bh / 2 - 18),
                           (bx, by - bh / 2 - 18), (bx, by - bh / 2)],
        # 从源右侧走外侧通道，绕到目标正上方再向下进入。用于目标右侧已被
        # 另一条输出线占用、回环只能从顶部汇入的情况（如普通转置的 c 循环）。
        "right_loop_top": [(ax + aw / 2, ay), (right_lane, ay),
                           (right_lane, by - bh / 2 - 18),
                           (bx, by - bh / 2 - 18), (bx, by - bh / 2)],
    }
    if rule not in table:
        raise ValueError("unknown edge rule: %s" % rule)
    # Final guard: no matter which rule was requested (side_right / side_left
    # used to be diagonals as well), the emitted polyline is axis-aligned.
    pts = orthogonalize(table[rule])
    label_at = (pts[0][0] + pts[1][0]) / 2 + 8, (pts[0][1] + pts[1][1]) / 2 - 10
    if "loop" in rule:
        label_at = ((pts[2][0] + pts[3][0]) / 2, pts[2][1] - 10)
    if edge.get("label_xy"):
        lx, ly = edge["label_xy"]
        label_at = (float(lx), float(ly))
    return {"points": pts, "label": edge["label"], "label_at": label_at, "rule": rule}


def geom(n):
    x, y, w, h = n["x"], n["y"], n["w"], n["h"]
    cx, cy = x, y
    if n["shape"] == "io":
        k = w * 0.18
        poly = [(x - w / 2 + k, y - h / 2), (x + w / 2, y - h / 2),
                (x + w / 2 - k, y + h / 2), (x - w / 2, y + h / 2)]
    elif n["shape"] == "decision":
        poly = [(cx, cy - h / 2), (cx + w / 2, cy), (cx, cy + h / 2), (cx - w / 2, cy)]
    else:
        poly = None
    return {"box": (x - w / 2, y - h / 2, w, h), "poly": poly}


def esc(t):
    return (str(t).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            .replace('"', "&quot;"))


# DOT quoted strings only interpret \" (see Graphviz lang.html), but layout
# engines also interpret \n / \l / \r inside labels. Following graphviz.escape()
# (double backslashes first so user text cannot inject escape sequences) and
# pydot.make_quoted() (real newlines become literal \n), we escape once here.
DOT_KEYWORDS = {"node", "edge", "graph", "digraph", "subgraph", "strict"}
DOT_ID_RE = re.compile(r"[_a-zA-Z][a-zA-Z0-9_]*")


def dot_escape(t):
    """Escape a string for use inside a quoted DOT label (D-02)."""
    s = str(t).replace("\\", "\\\\")       # must come first: neutralise \n, \l, \"
    s = s.replace('"', '\\"')
    s = s.replace("\r\n", "\\n").replace("\n", "\\n").replace("\r", "\\n")
    return s


def dot_id(t):
    """Return a legal DOT ID, quoting only when the grammar requires it."""
    s = str(t)
    if DOT_ID_RE.fullmatch(s) and s.lower() not in DOT_KEYWORDS:
        return s
    return '"%s"' % dot_escape(s)


def fit_canvas(s, margin=10):
    """Grow / shift the canvas so no node or routing lane is clipped.

    Loop rules route at ``max(x) + 30`` or ``min(x) - 30`` and never consult
    the canvas size, so a diagram could be cut on **any** edge: the right side
    was fixed by growing the canvas, the left side needs a translation instead
    (negative coordinates cannot be fixed by growing). ``width`` / ``height``
    in the spec are a lower bound, not a clip rectangle.
    """
    if not s["nodes"]:
        return s

    def bounds():
        xs, ys = [], []
        for node in s["nodes"]:
            x, y, node_w, node_h = geom(node)["box"]
            xs.extend((x, x + node_w))
            ys.extend((y, y + node_h))
        for edge in s["edges"]:
            for x, y in route(s, edge)["points"]:
                xs.append(x)
                ys.append(y)
        return min(xs), min(ys), max(xs), max(ys)

    min_x, min_y, max_x, max_y = bounds()
    shift_x = margin - min_x if min_x < margin else 0.0
    shift_y = margin - min_y if min_y < margin else 0.0
    if shift_x or shift_y:
        # 平移所有节点（route 由节点坐标推导，会跟着走）；显式 lane / label_xy 同步。
        for node in s["nodes"]:
            node["x"] += shift_x
            node["y"] += shift_y
        for edge in s["edges"]:
            lane = edge.get("lane")
            if isinstance(lane, (int, float)):
                edge["lane"] = lane + shift_x
            point = edge.get("label_xy")
            if isinstance(point, (list, tuple)) and len(point) == 2:
                edge["label_xy"] = [point[0] + shift_x, point[1] + shift_y]
        min_x, min_y, max_x, max_y = bounds()

    need_w = max_x + margin
    need_h = max_y + margin
    if need_w > s["width"] + 0.5 or need_h > s["height"] + 0.5:
        old_w, old_h = s["width"], s["height"]
        s["width"] = max(s["width"], need_w)
        s["height"] = max(s["height"], need_h)
        sys.stderr.write(
            "[warn] canvas %.0fx%.0f cannot hold the diagram (content %.0f..%.0f "
            "x %.0f..%.0f); expanded to %.0fx%.0f\n"
            % (old_w, old_h, min_x, max_x, min_y, max_y, s["width"], s["height"]))
    return s


def to_svg(s):
    W, H = s["width"], s["height"]
    out = ['<?xml version="1.0" encoding="UTF-8"?>',
           '<svg xmlns="http://www.w3.org/2000/svg" width="%.0fpt" height="%.0fpt" '
           'viewBox="0 0 %.0f %.0f">' % (W, H, W, H),
           '<rect width="100%" height="100%" fill="white"/>',
           '<defs><marker id="arw" markerWidth="8" markerHeight="8" refX="7" refY="3" '
           'orient="auto"><path d="M0,0 L0,6 L7,3 z" fill="black"/></marker></defs>']
    if s["title"]:
        out.append('<text x="%.0f" y="30" text-anchor="middle" font-family="SimSun,宋体,serif" '
                   'font-size="20" font-weight="bold" fill="#C00000">%s</text>'
                   % (W / 2, esc(s["title"])))
    for n in s["nodes"]:
        g = geom(n)
        x, y, w, h = g["box"]
        stroke = 'fill="white" stroke="black" stroke-width="1.2"'
        if n["shape"] == "connector":
            # GB/T 1526 连接点是小圆圈。旧版没处理这个分支，让它掉进通用
            # rect，于是在图上变成一个没有文字的 24×24 空白方框，看着像 bug。
            out.append('<circle cx="%.1f" cy="%.1f" r="%.1f" %s/>'
                       % (n["x"], n["y"], min(w, h) / 2.0, stroke))
        elif n["shape"] == "terminal":
            out.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="%.1f" %s/>'
                       % (x, y, w, h, h / 2, stroke))
        elif g["poly"]:
            pts = " ".join("%.1f,%.1f" % p for p in g["poly"])
            out.append('<polygon points="%s" %s/>' % (pts, stroke))
        else:
            extra = ('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="none" '
                     'stroke="black" stroke-width="0.8"/>' % (x + 3, y + 3, w - 6, h - 6)
                     ) if n["shape"] == "predefined" else ""
            out.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" %s/>' % (x, y, w, h, stroke))
            out.append(extra)
        # 空文字不产生 text 节点，否则连接点里会留一个不可见但碍事的空文本框
        if n["text"]:
            out.append('<text x="%.1f" y="%.1f" text-anchor="middle" dominant-baseline="central" '
                       'font-family="SimSun,宋体,serif" font-size="11" fill="black">%s</text>'
                       % (n["x"], n["y"], esc(n["text"])))
    for e in s["edges"]:
        r = route(s, e)
        pts = " ".join("%.1f,%.1f" % p for p in r["points"])
        out.append('<polyline points="%s" fill="none" stroke="black" stroke-width="1.2" '
                   'marker-end="url(#arw)"/>' % pts)
        if r["label"]:
            lx, ly = r["label_at"]
            out.append('<text x="%.1f" y="%.1f" text-anchor="middle" '
                       'font-family="SimSun,宋体,serif" font-size="10" fill="black">%s</text>'
                       % (lx, ly, esc(r["label"])))
    out.append("</svg>")
    return "\n".join(x for x in out if x)


def to_dot(s):
    """Emit a syntactically valid Graphviz digraph (D-02).

    Graphviz requires [strict] (graph|digraph) [ID] '{' stmt_list '}';
    a bare `graph [layout=neato, ...];` is an attr_stmt and is only legal
    INSIDE the graph block. Labels go through dot_escape() so quotes,
    backslashes and real newlines cannot break the quoted string.
    """
    out = ["// Generated by dsa-lab-report/scripts/flowchart.py",
           "// Render with: neato -n2 -Tpng flow.gv -o flow.png",
           "// (syntax is valid; this machine has no `dot` binary, so it is not rendered here)",
           "digraph dsa_flowchart {",
           '  graph [layout=neato, splines=ortho, overlap=false, '
           'outputorder=edgesfirst, bgcolor="white"];',
           '  node  [style="filled", color="black", fontcolor="black", fillcolor="white", '
           'fontname="SimSun", fontsize=11, margin="0.12,0.05"];',
           '  edge  [color="black", arrowsize=0.7, fontsize=11];']
    for n in s["nodes"]:
        out.append('  %s [shape=%s, label="%s", pos="%.0f,%.0f!", pin=true, '
                   'width=%.2f, height=%.2f];'
                   % (dot_id(n["id"]), DOT_SHAPE[n["shape"]], dot_escape(n["text"]),
                      n["x"], s["height"] - n["y"], n["w"] / 72, n["h"] / 72))
    for i, e in enumerate(s["edges"]):
        r = route(s, e)
        attrs = []
        if r["label"]:
            attrs.append('label="%s"' % dot_escape(r["label"]))
        if "loop" in r["rule"]:
            attrs.append("constraint=false")
        out.append("  %s -> %s%s;" % (dot_id(e["from"]), dot_id(e["to"]),
                                      " [" + ", ".join(attrs) + "]" if attrs else ""))
        if r["label"]:
            lx, ly = r["label_at"]
            out.append('  _lbl%d [shape=none, label="%s", pos="%.0f,%.0f!", pin=true, '
                       'color=none, fillcolor=none, penwidth=0];'
                       % (i, dot_escape(r["label"]), lx, s["height"] - ly))
    out.append("}")
    return "\n".join(out) + "\n"


def register_namespaces(xml_bytes):
    head = xml_bytes[:4000].decode("utf-8", errors="ignore")
    for prefix, uri in re.findall(r'xmlns:([A-Za-z0-9_]+)="([^"]+)"', head):
        ET.register_namespace(prefix, uri)
    m = re.search(r'xmlns="([^"]+)"', head)
    if m:
        ET.register_namespace("", m.group(1))
    ET.register_namespace("v", V_NS)
    ET.register_namespace("o", O_NS)
    ET.register_namespace("w", W_NS)


def textbox(parent, text, red=False, size=20):
    tb = ET.SubElement(parent, V + "textbox", {"inset": "0,0,0,0",
                                               "style": "mso-fit-shape-to-text:f"})
    tx = ET.SubElement(tb, W + "txbxContent")
    p = ET.SubElement(tx, W + "p")
    ppr = ET.SubElement(p, W + "pPr")
    ET.SubElement(ppr, W + "jc", {W + "val": "center"})
    r = ET.SubElement(p, W + "r")
    rpr = ET.SubElement(r, W + "rPr")
    ET.SubElement(rpr, W + "rFonts", {W + "ascii": "宋体", W + "eastAsia": "宋体", W + "hAnsi": "宋体"})
    if red:
        ET.SubElement(rpr, W + "color", {W + "val": "C00000"})
        ET.SubElement(rpr, W + "b")
    ET.SubElement(rpr, W + "sz", {W + "val": str(size)})
    t = ET.SubElement(r, W + "t")
    t.set(XML_SPACE, "preserve")
    t.text = text


def vml_paragraph(s):
    """Build a <w:p> containing one editable VML flowchart drawing."""
    for prefix, uri in (("v", V_NS), ("o", O_NS), ("w", W_NS)):
        ET.register_namespace(prefix, uri)
    p = ET.Element(W + "p")
    ppr = ET.SubElement(p, W + "pPr")
    ET.SubElement(ppr, W + "jc", {W + "val": "center"})
    r = ET.SubElement(p, W + "r")
    pict = ET.SubElement(r, W + "pict")
    grp = ET.SubElement(pict, V + "group", {
        "id": "dsa_flowchart", "coordorigin": "0,0",
        "coordsize": "%.0f,%.0f" % (s["width"], s["height"]),
        "style": ("position:absolute;left:0;top:0;width:%.0fpt;height:%.0fpt;"
                  "mso-position-horizontal:center;z-index:1" % (s["width"], s["height"])),
    })
    # Custom shapetypes for parallelogram and diamond.
    for sid, cs, path in (
        ("dsa_io", "100,40", "m 20,0 l 100,0 l 80,40 l 0,40 x e"),
        ("dsa_diamond", "100,40", "m 50,0 l 100,20 l 50,40 l 0,20 x e"),
    ):
        st = ET.SubElement(grp, V + "shapetype", {"id": sid, "coordsize": cs})
        ET.SubElement(st, V + "path", {"v": path})
    # Optional red caption. Omitted by default: the Word report already has its
    # own figure caption, so a second 流程图 title inside the drawing is noise.
    if s["title"]:
        title = ET.SubElement(grp, V + "rect", {
            "style": "position:absolute;left:0pt;top:8pt;width:%.0fpt;height:30pt" % s["width"],
            "stroked": "f", "filled": "f",
        })
        textbox(title, s["title"], red=True, size=20)
    # Nodes.
    for n in s["nodes"]:
        x, y, w, h = geom(n)["box"]
        style = "position:absolute;left:%.1fpt;top:%.1fpt;width:%.1fpt;height:%.1fpt" % (x, y, w, h)
        attrs = {"style": style, "fillcolor": "white", "strokecolor": "black",
                 "strokeweight": "1pt"}
        if n["shape"] == "connector":
            # 连接点在 VML 里用 oval（正方形宽高即正圆），与 SVG circle 对应
            el = ET.SubElement(grp, V + "oval", attrs)
        elif n["shape"] == "terminal":
            el = ET.SubElement(grp, V + "roundrect", dict(attrs, arcsize="50%"))
        elif n["shape"] == "io":
            el = ET.SubElement(grp, V + "shape", dict(attrs, type="#dsa_io"))
        elif n["shape"] == "decision":
            el = ET.SubElement(grp, V + "shape", dict(attrs, type="#dsa_diamond"))
        else:
            el = ET.SubElement(grp, V + "rect", attrs)
            if n["shape"] == "predefined":
                ET.SubElement(el, V + "stroke", {"dashstyle": "dash"})
        if n["text"]:
            textbox(el, n["text"], size=20)
    # Orthogonal edges: only the last segment carries an arrowhead.
    for e in s["edges"]:
        rr = route(s, e)
        pts = rr["points"]
        for i in range(len(pts) - 1):
            x1, y1 = pts[i]
            x2, y2 = pts[i + 1]
            if abs(x1 - x2) < 0.01 and abs(y1 - y2) < 0.01:
                continue
            line = ET.SubElement(grp, V + "line", {
                "from": "%.1f,%.1f" % (x1, y1), "to": "%.1f,%.1f" % (x2, y2),
                "strokecolor": "black", "strokeweight": "1pt",
            })
            ET.SubElement(line, V + "stroke", {"endarrow": "block"} if i == len(pts) - 2
                          else {"endarrow": "none", "dashstyle": "solid"})
        if rr["label"]:
            lx, ly = rr["label_at"]
            lab = ET.SubElement(grp, V + "rect", {
                "style": "position:absolute;left:%.1fpt;top:%.1fpt;width:34pt;height:16pt"
                         % (lx - 17, ly - 8),
                "stroked": "f", "filled": "f",
            })
            textbox(lab, rr["label"], size=18)
    return p


def atomic_replace_docx(docx_path, new_xml, parts, backup=False):
    """Rebuild a .docx atomically: sibling temp file -> validate -> os.replace.

    Same pattern as build_report.atomic_replace_docx (borrowed from
    python-atomicwrites), kept local so this script stays standalone.
    Never open the target with mode "w" — that truncates it before the
    replacement content is even built (D-07).
    """
    target = Path(docx_path).resolve()
    if backup and target.exists():
        shutil.copy2(target, str(target) + ".bak")
    fd, tmp_name = tempfile.mkstemp(prefix=".dsa-embed-", suffix=".docx",
                                    dir=str(target.parent))
    os.close(fd)
    tmp = Path(tmp_name)
    try:
        with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zout:
            for info, data in parts:
                zout.writestr(info, new_xml if info.filename == "word/document.xml" else data)
        with zipfile.ZipFile(tmp) as z:
            if z.testzip() is not None:
                raise ValueError("temporary docx failed zip integrity check")
            ET.fromstring(z.read("word/document.xml"))
        os.replace(str(tmp), str(target))
    except BaseException:
        tmp.unlink(missing_ok=True)
        raise


def embed(docx_path, spec, cell=DEFAULT_CELL, table=None, row=None, tc=None, backup=False):
    # --table / --row / --tc are a triplet: all or nothing (argparse-style
    # mutually dependent options). A lone --table used to hit `None < 1` and
    # raise a bare TypeError (D-05).
    supplied = [x is not None for x in (table, row, tc)]
    if any(supplied) and not all(supplied):
        raise ValueError(
            "--table / --row / --tc must be supplied together (or none of them); "
            f"got table={table}, row={row}, tc={tc}"
        )
    s = norm_spec(spec)
    with zipfile.ZipFile(docx_path) as z:
        xml_bytes = z.read("word/document.xml")
        parts = [(i, z.read(i.filename)) for i in z.infolist()]
    register_namespaces(xml_bytes)
    root = ET.fromstring(xml_bytes)
    body = root.find(W + "body")
    tables = body.findall(W + "tbl")
    if table is None:
        # argparse choices-style: reject unknown values and list valid ones
        # instead of silently falling back to the default cell (D-04).
        if cell not in CELL_MAP:
            raise ValueError(
                "unknown flowchart cell %r; choose from: %s"
                % (cell, ", ".join(CELL_MAP))
            )
        table, row, tc = CELL_MAP[cell]
    if table < 1 or table > len(tables):
        raise ValueError("table %s not found" % table)
    rows = tables[table - 1].findall(W + "tr")
    if row < 1 or row > len(rows):
        raise ValueError("row %s not found" % row)
    tcs = rows[row - 1].findall(W + "tc")
    if tc < 1 or tc > len(tcs):
        raise ValueError("tc %s not found" % tc)
    cell_el = tcs[tc - 1]
    # Remove a previously embedded drawing so re-running is idempotent.
    for old in list(cell_el.findall(W + "p")):
        if old.find(".//" + V + "group[@id='dsa_flowchart']") is not None:
            cell_el.remove(old)
    cell_el.append(vml_paragraph(s))
    new_xml = ET.tostring(root, encoding="utf-8", xml_declaration=True)
    try:
        ET.fromstring(new_xml)
    except ET.ParseError as exc:
        raise ValueError(
            f"refuse to embed into invalid word/document.xml: {exc}"
        ) from exc
    atomic_replace_docx(docx_path, new_xml, parts, backup=backup)
    return s


def scale_svg_to_fit(svg, max_width=None, max_height=None):
    """Shrink an SVG's ``width``/``height`` attributes so it fits a paper area.

    ``viewBox`` is left untouched, so the drawing and its font sizes scale
    together and the file stays vector: this is the A4 fit described in
    ``references/appendix-spec.md`` §4.3, without hand-editing the SVG string.
    Returns ``(svg, factor)``; ``factor`` is 1.0 when nothing was shrunk.
    """
    m = re.search(r'width="([\d.]+)pt" height="([\d.]+)pt"', svg)
    if not m:
        return svg, 1.0
    w0, h0 = float(m.group(1)), float(m.group(2))
    factor = 1.0
    if max_width:
        factor = min(factor, float(max_width) / w0)
    if max_height:
        factor = min(factor, float(max_height) / h0)
    if factor >= 1.0:
        return svg, 1.0
    new = 'width="%.1fpt" height="%.1fpt"' % (w0 * factor, h0 * factor)
    return svg[:m.start()] + new + svg[m.end():], factor


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--spec", help="flowchart spec .json")
    ap.add_argument("--dot", help="write Graphviz DOT")
    ap.add_argument("--svg", help="write standalone SVG")
    ap.add_argument("--max-height", type=float,
                    help="SVG 限高（pt）：等比缩小 width/height，viewBox 不变")
    ap.add_argument("--max-width", type=float,
                    help="SVG 限宽（pt）：A4 内容宽约 470pt")
    ap.add_argument("--png", help="write PNG (needs Pillow); scale via --scale")
    ap.add_argument("--pptx", help="write editable PPTX (needs python-pptx)")
    ap.add_argument("--scale", type=float, default=2.0, help="PNG 缩放倍数，默认 2")
    ap.add_argument("--embed", help="insert VML drawing into an existing .docx")
    ap.add_argument("--cell", default=DEFAULT_CELL, choices=sorted(CELL_MAP),
                    help="target section cell name")
    ap.add_argument("--table", type=int, help="target table ordinal (overrides --cell)")
    ap.add_argument("--row", type=int, help="target row ordinal (overrides --cell)")
    ap.add_argument("--tc", type=int, help="target cell ordinal (overrides --cell)")
    ap.add_argument("--backup", action="store_true",
                    help="with --embed, keep a .bak copy before rewriting in place")
    ap.add_argument("--list-shapes", action="store_true")
    args = ap.parse_args()

    if args.list_shapes:
        for k, (cn, dot, w, h) in SHAPES.items():
            print("%-11s %-8s shape=%-22s default=%dx%dpt" % (k, cn, dot, w, h))
        return
    if not args.spec:
        ap.error("--spec is required (or use --list-shapes)")
    spec_path = Path(args.spec)
    try:
        spec = json.loads(spec_path.read_text(encoding="utf-8-sig"))
    except FileNotFoundError:
        raise ValueError("spec 文件不存在：%s" % spec_path)
    except json.JSONDecodeError as exc:
        raise ValueError(
            "spec 不是合法 JSON（第 %d 行第 %d 列：%s）。若用记事本另存过，"
            "请确认编码是 UTF-8、且没有多余的逗号。" % (exc.lineno, exc.colno, exc.msg))
    s = norm_spec(spec)
    if args.dot:
        Path(args.dot).write_text(to_dot(s), encoding="utf-8")
        print("dot ->", args.dot)
    if args.svg:
        svg, factor = scale_svg_to_fit(to_svg(s), args.max_width, args.max_height)
        Path(args.svg).write_text(svg, encoding="utf-8")
        print("svg ->", args.svg,
              ("(scaled x%.2f；请确认图内字号仍 ≥7pt，低于就拆图)" % factor)
              if factor < 1.0 else "")
    if args.png or args.pptx:
        # 延迟导入：只出 SVG 时不需要 Pillow / python-pptx
        import export_figures as EX
        for fmt, dest in (("png", args.png), ("pptx", args.pptx)):
            if not dest:
                continue
            if Path(dest).suffix.lower() != "." + fmt:
                dest = str(Path(dest) / ("%s.%s" % (
                    spec.get("output") or Path(args.spec).stem, fmt)))
            done = EX.export(spec, dest, formats=(fmt,), scale=args.scale)
            print("%s -> %s" % (fmt, done[fmt]))
    if args.embed:
        embed(args.embed, spec, args.cell, args.table, args.row, args.tc,
              backup=args.backup)
        print("embedded into", args.embed, "cell", args.cell)
    if not (args.dot or args.svg or args.png or args.pptx or args.embed):
        print("nodes=%d edges=%d canvas=%.0fx%.0f (nothing written; pass --dot/--svg/--png/--pptx/--embed)"
              % (len(s["nodes"]), len(s["edges"]), s["width"], s["height"]))


if __name__ == "__main__":
    try:
        main()
    except ValueError as exc:
        print("错误:", exc, file=sys.stderr)
        raise SystemExit(2)
