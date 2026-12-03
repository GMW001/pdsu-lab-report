#!/usr/bin/env python
"""流程图 / BPMN / ER / 状态机 / 时序图渲染器。

用法:
    python render_flow.py spec.json --out ./out --formats svg,png,pptx
    python render_flow.py flow.mmd --type flow --out ./out --ddl
"""

from __future__ import annotations

import argparse
import json
import math
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import dk_model as M  # noqa: E402
import dk_office as office, dk_raster as raster, dk_svg as svg  # noqa: E402
import dk_graph as G  # noqa: E402
import mermaid  # noqa: E402


KIND_SHAPE = {
    "start": "stadium", "end": "stadium", "terminator": "stadium", "start_end": "stadium",
    "process": "round", "task": "round", "user_task": "round", "service_task": "round",
    "decision": "diamond", "gateway": "diamond", "exclusive": "diamond", "parallel": "diamond",
    "io": "parallelogram", "document": "document", "predefined": "predefined",
    "subprocess": "subprocess", "state": "stadium", "event_start": "ellipse",
    "event_end": "ellipse", "event": "ellipse", "start_state": "circle", "end_state": "circle",
    "note": "rect", "table": "table", "__start": "circle", "__end": "circle",
}

SIZES = {
    "start": (128, 46), "end": (128, 46), "terminator": (128, 46),
    "process": (156, 58), "task": (156, 62), "user_task": (156, 62), "service_task": (156, 62),
    "decision": (148, 88), "gateway": (88, 88), "exclusive": (88, 88), "parallel": (88, 88),
    "io": (166, 58), "document": (156, 66), "predefined": (156, 58),
    "subprocess": (166, 58), "state": (152, 56),
    "event_start": (46, 46), "event_end": (46, 46), "event": (46, 46),
    "start_state": (34, 34), "end_state": (38, 38),
    "note": (190, 58), "table": (0, 0), "__start": (28, 28), "__end": (32, 32),
    "rect": (156, 56), "round": (156, 56), "ellipse": (70, 70), "circle": (38, 38),
    "diamond": (150, 88), "stadium": (140, 48), "parallelogram": (166, 58),
    "cylinder": (120, 84), "hexagon": (156, 58),
}

GATEWAY_SYMBOL = {"exclusive": "×", "gateway": "×", "parallel": "＋"}

TYPES = ("flow", "bpmn", "er", "state", "sequence")


def _load_spec(path: str):
    with open(path, "r", encoding="utf-8") as fh:
        raw = fh.read()
    low = raw.lstrip().lower()
    if path.lower().endswith((".mmd", ".mermaid")) or low.startswith(
            ("flowchart", "graph ", "erdiagram", "sequencediagram", "statediagram")):
        return mermaid.parse(raw)
    if path.lower().endswith((".yaml", ".yml")):
        import yaml
        return yaml.safe_load(raw) or {}
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        import yaml
        return yaml.safe_load(raw) or {}


def _make_nodes(spec: dict, theme: M.Theme, default_kind: str) -> list:
    nodes, seen = [], set()
    for raw in spec.get("nodes") or []:
        if isinstance(raw, str):
            raw = {"id": raw, "label": raw}
        nid = str(raw.get("id") or raw.get("name") or "").strip()
        if not nid or nid in seen:
            continue
        seen.add(nid)
        kind = str(raw.get("kind") or raw.get("type") or default_kind).lower()
        shape = str(raw.get("shape") or KIND_SHAPE.get(kind, kind if kind in M.SHAPES else "round"))
        w, h = SIZES.get(kind, (152, 56))
        label = raw.get("label")
        if label is None:
            label = GATEWAY_SYMBOL.get(kind, nid)
        node = M.Node(
            id=nid, label=str(label), sublabel=str(raw.get("desc") or raw.get("sublabel") or ""),
            shape=shape, w=float(raw.get("w") or w), h=float(raw.get("h") or h),
            fill=raw.get("fill") or None, stroke=raw.get("stroke") or None,
            text=raw.get("color") or raw.get("text") or None,
            font_size=float(raw.get("font_size") or (
                22 if kind == "parallel" else (12 if kind in ("exclusive", "gateway") else 11.5))),
            bold=bool(raw.get("bold") or False),
            align=str(raw.get("align") or "center"),
            meta={"kind": kind, "owner": raw.get("owner"), "note": raw.get("note"),
                  "group": raw.get("group") or raw.get("subgraph")},
        )
        if node.fill is None and kind == "note":
            node.fill = "#FEF9C3"
            node.stroke = "#FACC15"
        if kind in ("__start", "__end"):
            # 状态图的 [*] 起止节点：实心圆 / 空心圆，不显示文字
            node.label = ""
            node.fill = "#334155" if kind == "__start" else theme.node_fill
            node.stroke = "#334155"
        nodes.append(node)
    return nodes


def _diagram(spec: dict, theme: M.Theme) -> M.Diagram:
    return M.Diagram(title=str(spec.get("title") or ""), subtitle=str(spec.get("subtitle") or ""),
                     footer=str(spec.get("footer") or ""), theme=theme,
                     padding=float(spec.get("padding") or 30))


def _finalize(diag: M.Diagram, top: float, min_w: float = 720.0):
    xs = [n.x + n.w for n in diag.nodes] + [b.x + b.w for b in diag.bands]
    ys = [n.y + n.h for n in diag.nodes] + [b.y + b.h for b in diag.bands]
    for e in diag.edges:
        xs.extend(p[0] for p in e.points)
        ys.extend(p[1] for p in e.points)
        if e.label and e.label_xy:
            xs.append(e.label_xy[0] + 90)
            ys.append(e.label_xy[1] + 16)
    width = max(max(xs, default=0) + 30, min_w)
    height = max(max(ys, default=0) + 22, top + 120)
    diag.width = width
    diag.height = height + (26 if (diag.legend or diag.footer) else 0)


# ---------------------------------------------------------------- 图布局

def _route_ortho(p0, p1, vertical):
    if vertical:
        mid = (p0[1] + p1[1]) / 2
        return [p0, (p0[0], mid), (p1[0], mid), p1]
    mid = (p0[0] + p1[0]) / 2
    return [p0, (mid, p0[1]), (mid, p1[1]), p1]


def _label_point(points, vertical):
    if len(points) >= 3:
        segs = []
        for i in range(len(points) - 1):
            dx = abs(points[i + 1][0] - points[i][0])
            dy = abs(points[i + 1][1] - points[i][1])
            segs.append((dx + dy, i, dx > dy))
        segs.sort(reverse=True)
        _, idx, horizontal = segs[0]
        a, b = points[idx], points[idx + 1]
        cx, cy = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
        if horizontal:
            return (cx, cy - 9)
        return (cx + 12, cy)
    a, b = points[0], points[-1]
    return ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2 - 10)


def _poly_hits_node(poly, node):
    for i in range(len(poly) - 1):
        x0, y0 = poly[i]
        x1, y1 = poly[i + 1]
        for s in range(3, 14):
            t = s / 14.0
            x = x0 + (x1 - x0) * t
            y = y0 + (y1 - y0) * t
            if node.x + 3 < x < node.x + node.w - 3 and node.y + 3 < y < node.y + node.h - 3:
                return True
    return False


def _hits(diag: M.Diagram, points, src_id: str, dst_id: str) -> bool:
    poly = M.sample_polyline(points, False)
    for n in diag.nodes:
        if n.id in (src_id, dst_id) or n.w <= 0 or n.h <= 0:
            continue
        if _poly_hits_node(poly, n):
            return True
    return False


def _bypass(vertical, src, dst, lane):
    if vertical:
        return [src.anchor("right"), (lane, src.y + src.h / 2),
                (lane, dst.y + dst.h / 2), dst.anchor("right")]
    return [src.anchor("bottom"), (src.x + src.w / 2, lane),
            (dst.x + dst.w / 2, lane), dst.anchor("bottom")]


def _bypass_lane(diag: M.Diagram, src: M.Node, vertical: bool, lanes, counter: int,
                 fallback: float) -> float:
    if lanes:
        for b in diag.bands:
            if vertical:
                if b.x - 2 <= src.x + src.w / 2 <= b.x + b.w + 2:
                    return b.x + b.w - 10 + counter * 13
            else:
                if b.y - 2 <= src.y + src.h / 2 <= b.y + b.h + 2:
                    return b.y + b.h - 10 + counter * 13
    return fallback + 18 + counter * 15


def _connect(diag: M.Diagram, spec: dict, ranks: dict, back: set, direction: str,
             theme: M.Theme, lanes=None):
    vertical = direction == "TD"
    raw_edges = spec.get("edges") or spec.get("connections") or []
    spread_src, used = {}, {}
    prepared = []
    for raw in raw_edges:
        if not isinstance(raw, dict):
            continue
        src = diag.get(raw.get("from") or raw.get("source") or "")
        dst = diag.get(raw.get("to") or raw.get("target") or "")
        if not src or not dst:
            print(f"[warn] 跳过无法解析的连线: {raw.get('from')} -> {raw.get('to')}", file=sys.stderr)
            continue
        prepared.append((raw, src, dst))
        key = (src.id, "v" if vertical else "h")
        spread_src[key] = spread_src.get(key, 0) + 1

    max_right = max((n.x + n.w for n in diag.nodes), default=0) + 26
    max_bottom = max((n.y + n.h for n in diag.nodes), default=0) + 26
    bypass = 0
    for raw, src, dst in prepared:
        style = str(raw.get("style") or spec.get("edge_style") or "ortho").lower()
        rs, rd = ranks.get(src.id, 0), ranks.get(dst.id, 0)
        same = rs == rd
        is_back = (src.id, dst.id) in back or rd < rs
        span = abs(rd - rs)
        p0 = p1 = (0, 0)
        if vertical:
            if dst.y >= src.y:
                p0, p1 = src.anchor("bottom"), dst.anchor("top")
            else:
                p0, p1 = src.anchor("top"), dst.anchor("bottom")
        else:
            if dst.x >= src.x:
                p0, p1 = src.anchor("right"), dst.anchor("left")
            else:
                p0, p1 = src.anchor("left"), dst.anchor("right")

        key = (src.id, "v" if vertical else "h")
        total = spread_src.get(key, 1)
        idx = used.get(key, 0)
        used[key] = idx + 1
        if total > 1:
            offset = (idx - (total - 1) / 2) * min(18.0, (src.w if vertical else src.h) * 0.6 / total)
            if vertical:
                p0 = (p0[0] + offset, p0[1])
            else:
                p0 = (p0[0], p0[1] + offset)

        points = []
        bypass_lane = None
        if style == "straight":
            points = [p0, p1]
        elif style == "curve" and not same and not is_back:
            if vertical:
                dy = p1[1] - p0[1]
                points = [p0, (p0[0], p0[1] + dy * 0.45), (p1[0], p1[1] - dy * 0.45), p1]
            else:
                dx = p1[0] - p0[0]
                points = [p0, (p0[0] + dx * 0.45, p0[1]), (p1[0] - dx * 0.45, p1[1]), p1]
            if _hits(diag, points, src.id, dst.id):
                bypass += 1
                lane = _bypass_lane(diag, src, vertical, lanes, bypass,
                                    max_right if vertical else max_bottom)
                points = _bypass(vertical, src, dst, lane)
                bypass_lane = lane
        elif is_back or span >= 3:
            bypass += 1
            lane = _bypass_lane(diag, src, vertical, lanes, bypass,
                                max_right if vertical else max_bottom)
            points = _bypass(vertical, src, dst, lane)
            bypass_lane = lane
        elif same:
            if vertical:
                if src.x <= dst.x:
                    p0, p1 = src.anchor("right"), dst.anchor("left")
                else:
                    p0, p1 = src.anchor("left"), dst.anchor("right")
                mid = (p0[0] + p1[0]) / 2
                points = [p0, (mid, p0[1]), (mid, p1[1]), p1]
            else:
                if src.y <= dst.y:
                    p0, p1 = src.anchor("bottom"), dst.anchor("top")
                else:
                    p0, p1 = src.anchor("top"), dst.anchor("bottom")
                mid = (p0[1] + p1[1]) / 2
                points = [p0, (p0[0], mid), (p1[0], mid), p1]
        else:
            cand = _route_ortho(p0, p1, vertical)
            if _hits(diag, cand, src.id, dst.id):
                bypass += 1
                lane = _bypass_lane(diag, src, vertical, lanes, bypass,
                                    max_right if vertical else max_bottom)
                points = _bypass(vertical, src, dst, lane)
                bypass_lane = lane
            else:
                points = cand

        edge = M.Edge(src=src.id, dst=dst.id, points=points, style=style,
                      color=raw.get("color") or None,
                      width=float(raw.get("width") or 1.6),
                      dash=bool(raw.get("dash") or raw.get("dashed") or False),
                      label=str(raw.get("label") or ""))
        arrow = str(raw.get("arrow") or "end")
        edge.arrow_end = arrow in ("end", "both", "target")
        edge.arrow_start = arrow in ("both", "start", "source")
        if bypass_lane is not None and vertical and edge.label:
            # 右侧绕行的竖线外侧常紧邻另一条回边，把标签放到左侧空白处。
            lw = M.measure_text(edge.label, 9.0, False) + 12
            mid_y = (src.y + src.h / 2 + dst.y + dst.h / 2) / 2
            blocked = [n.x + n.w for n in diag.nodes
                       if n.id not in (src.id, dst.id) and n.y - 2 <= mid_y <= n.y + n.h + 2]
            left = max(blocked, default=0) + 8
            if bypass_lane - 8 - lw >= left:
                edge.label_xy = (bypass_lane - 8 - lw / 2, mid_y)
            else:
                edge.label_xy = (bypass_lane + 8 + lw / 2, mid_y)
        else:
            edge.label_xy = _label_point(points, vertical)
        diag.edges.append(edge)
        diag._max_right = max(getattr(diag, "_max_right", 0), max(p[0] for p in points))
        diag._max_bottom = max(getattr(diag, "_max_bottom", 0), max(p[1] for p in points))
    return max(max_right, getattr(diag, "_max_right", 0)), max(max_bottom, getattr(diag, "_max_bottom", 0))


def _separate_groups(nodes, groups, vertical: bool):
    """把与子图框重叠的非成员节点挪开，避免分组框压住外部节点。"""
    for members in groups.values():
        member_ids = {id(m) for m in members}
        x0 = min(m.x for m in members) - 14
        y0 = min(m.y for m in members) - 24
        x1 = max(m.x + m.w for m in members) + 14
        y1 = max(m.y + m.h for m in members) + 12
        for _ in range(6):
            moved = False
            for n in list(nodes):
                if id(n) in member_ids or (n.meta or {}).get("group"):
                    continue
                if not (n.x < x1 and n.x + n.w > x0 and n.y < y1 and n.y + n.h > y0):
                    continue
                if vertical:
                    rank = lambda m: m.y + m.h / 2
                    if n.x + n.w / 2 >= (x0 + x1) / 2:
                        delta = (x1 + 10) - n.x
                        group_nodes = [m for m in nodes
                                       if not (m.meta or {}).get("group")
                                       and abs(rank(m) - rank(n)) < 1.5 and m.x >= n.x - 1]
                    else:
                        delta = (x0 - 10) - (n.x + n.w)
                        group_nodes = [m for m in nodes
                                       if not (m.meta or {}).get("group")
                                       and abs(rank(m) - rank(n)) < 1.5 and m.x + m.w <= n.x + n.w + 1]
                    for m in group_nodes:
                        m.x += delta
                else:
                    rank = lambda m: m.x + m.w / 2
                    if n.y + n.h / 2 >= (y0 + y1) / 2:
                        delta = (y1 + 10) - n.y
                        group_nodes = [m for m in nodes
                                       if not (m.meta or {}).get("group")
                                       and abs(rank(m) - rank(n)) < 1.5 and m.y >= n.y - 1]
                    else:
                        delta = (y0 - 10) - (n.y + n.h)
                        group_nodes = [m for m in nodes
                                       if not (m.meta or {}).get("group")
                                       and abs(rank(m) - rank(n)) < 1.5 and m.y + m.h <= n.y + n.h + 1]
                    for m in group_nodes:
                        m.y += delta
                moved = True
                break
            if not moved:
                break


def build_graph(spec: dict, theme: M.Theme) -> M.Diagram:
    typ = str(spec.get("type") or "flow").lower()
    default_kind = "state" if typ == "state" else ("task" if typ == "bpmn" else "process")
    nodes = _make_nodes(spec, theme, default_kind)
    for n in nodes:
        n.prepare(theme)
    for sg in spec.get("subgraphs") or spec.get("groups") or []:
        if isinstance(sg, str):
            sg = {"name": sg, "nodes": []}
        gname = str(sg.get("name") or "")
        if not gname:
            continue
        wanted = {str(x) for x in (sg.get("nodes") or [])}
        for n in nodes:
            if n.id in wanted:
                n.meta["group"] = gname
    ids = {n.id for n in nodes}
    pairs = []
    for raw in spec.get("edges") or []:
        a, b = raw.get("from"), raw.get("to")
        if a in ids and b in ids:
            pairs.append((str(a), str(b)))
    lanes = []
    lane_of = {}
    if typ == "bpmn" and spec.get("lanes"):
        for i, lane in enumerate(spec["lanes"]):
            if isinstance(lane, str):
                lanes.append(lane)
                continue
            lanes.append(str(lane.get("name") or f"泳道{i + 1}"))
            for nid in lane.get("nodes") or []:
                lane_of[str(nid)] = i
    direction = str(spec.get("direction") or ("LR" if typ == "bpmn" else "TD")).upper()
    direction = "LR" if direction in ("LR", "RL") else "TD"
    info = G.layout(nodes, pairs, direction=direction, lanes=lanes, lane_of=lane_of)
    groups = {}
    for n in nodes:
        g = (n.meta or {}).get("group") if n.meta else None
        if not g and getattr(n, "group", None):
            g = n.group
        if g:
            groups.setdefault(g, []).append(n)
    if not lanes:
        _separate_groups(nodes, groups, direction == "TD")
    top = 74.0
    for n in nodes:
        n.x += 30.0
        n.y += top
    diag = _diagram(spec, theme)
    for n in nodes:
        diag.add_node(n)
    for i, box in enumerate(info["lane_boxes"]):
        diag.bands.append(M.Band(
            x=box["x"] + 30, y=box["y"] + top, w=box["w"], h=box["h"], label=lanes[i],
            fill=M.blend(theme.band_fill, theme.accent[i % len(theme.accent)], 0.06),
            stroke=theme.band_stroke,
            label_side="left" if direction == "LR" else "top",
        ))
    # 子图（subgraph）分组框
    if not lanes:
        for i, (gname, members) in enumerate(groups.items()):
            x0 = min(m.x for m in members) - 14
            y0 = min(m.y for m in members) - 24
            x1 = max(m.x + m.w for m in members) + 14
            y1 = max(m.y + m.h for m in members) + 12
            diag.bands.append(M.Band(x=x0, y=y0, w=x1 - x0, h=y1 - y0, label=gname,
                                    fill=M.blend(theme.band_fill, theme.accent[i % len(theme.accent)], 0.05),
                                    stroke=theme.band_stroke, label_side="top"))
    right, bottom = _connect(diag, spec, info["ranks"], info["back"], direction, theme, lanes)
    legend = spec.get("legend")
    if legend is True:
        names = lanes or list(groups.keys())
        for i, name in enumerate(names):
            diag.legend.append(M.LegendItem(label=str(name), color=theme.accent[i % len(theme.accent)]))
    elif isinstance(legend, list):
        for item in legend:
            if isinstance(item, str):
                diag.legend.append(M.LegendItem(label=item))
            elif isinstance(item, dict):
                diag.legend.append(M.LegendItem(label=str(item.get("label") or ""),
                                                color=str(item.get("color") or theme.edge)))
    diag.width = max(right + 30, info["width"] + 60, 720)
    diag.height = max(bottom + 24, info["height"] + top + 20)
    if diag.footer or diag.legend:
        diag.height += 26
    return diag


# ---------------------------------------------------------------- ER / DDL

TYPE_MAP = {
    "string": "varchar(255)", "str": "varchar(255)", "varchar": "varchar(255)",
    "int": "int", "integer": "int", "long": "bigint", "bigint": "bigint",
    "number": "int", "float": "double", "double": "double", "decimal": "decimal(10,2)",
    "bool": "tinyint(1)", "boolean": "tinyint(1)", "date": "date",
    "datetime": "datetime", "timestamp": "datetime", "text": "text", "json": "json",
    "uuid": "char(36)", "blob": "blob",
}


def _sql_type(raw: str) -> str:
    t = (raw or "varchar(255)").strip().lower()
    if t in TYPE_MAP:
        return TYPE_MAP[t]
    return re.sub(r"[^a-z0-9_(),\s]", "", t) or "varchar(255)"


def generate_ddl(spec: dict, dialect: str = "mysql") -> str:
    entities = spec.get("entities") or []
    relations = spec.get("relations") or []
    quote = "`" if dialect in ("mysql", "mariadb") else '"'
    lines = [f"-- 由 flowchart-model-diagram 自动生成（{dialect}）"]
    fields_by_ent = {}
    for ent in entities:
        fields_by_ent[str(ent.get("name") or "")] = {
            str(f.get("name") or "").lower() for f in (ent.get("fields") or [])}
    fks = []
    for ent in entities:
        name = str(ent.get("name") or "TABLE")
        fields = ent.get("fields") or []
        cols = []
        pk, uk = [], []
        for f in fields:
            fname = str(f.get("name") or "col")
            ftype = _sql_type(f.get("type"))
            key = str(f.get("key") or "").upper()
            notnull = f.get("pk") or f.get("not_null") or key == "PK"
            auto = f.get("auto_increment") or (f.get("pk") and ftype.endswith("int"))
            piece = f"  {quote}{fname}{quote} {ftype}"
            if notnull:
                piece += " NOT NULL"
            if auto and dialect in ("mysql", "mariadb"):
                piece += " AUTO_INCREMENT"
            if f.get("comment"):
                piece += f" COMMENT '{str(f['comment']).replace(chr(39), chr(39) * 2)}'"
            cols.append(piece)
            if f.get("pk") or key == "PK":
                pk.append(fname)
            elif key == "UK":
                uk.append(fname)
        if pk:
            cols.append("  PRIMARY KEY (" + ", ".join(f"{quote}{p}{quote}" for p in pk) + ")")
        if uk:
            cols.append("  UNIQUE (" + ", ".join(f"{quote}{p}{quote}" for p in uk) + ")")
        lines.append(f"CREATE TABLE {quote}{name}{quote} (")
        lines.append(",\n".join(cols) if cols else "  id bigint NOT NULL")
        lines.append(");")
        lines.append("")
    for rel in relations:
        src = str(rel.get("from") or "")
        ref = str(rel.get("ref") or rel.get("to") or "")
        fk_field = str(rel.get("fk_field") or "")
        fk_table = src
        if not fk_field and src and ref:
            # 外键在子表：优先看 from 侧是否有 <to>_id，否则看 to 侧是否有 <from>_id
            guess = f"{ref.lower()}_id"
            if guess in fields_by_ent.get(src, set()):
                fk_field = guess
            else:
                guess = f"{src.lower()}_id"
                if guess in fields_by_ent.get(ref, set()):
                    fk_field, fk_table = guess, ref
                    src, ref = ref, src
        if not fk_field:
            continue
        ref_field = str(rel.get("ref_field") or "id")
        fks.append(f"ALTER TABLE {quote}{fk_table}{quote} ADD CONSTRAINT "
                   f"fk_{fk_table}_{fk_field} FOREIGN KEY "
                   f"({quote}{fk_field}{quote}) REFERENCES "
                   f"{quote}{ref}{quote} ({quote}{ref_field}{quote});")
    if fks:
        lines.extend(fks)
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def _shrink(points, d: float = 6.0):
    """把关系线两端沿线段方向内缩，给 Crow's Foot 标记留出空隙。"""
    pts = [[float(p[0]), float(p[1])] for p in points]
    if len(pts) < 2:
        return [tuple(p) for p in pts]

    def _move(anchor, other):
        seg = math.hypot(other[0] - anchor[0], other[1] - anchor[1]) or 1.0
        k = min(d, seg / 3.0) / seg
        return [anchor[0] + (other[0] - anchor[0]) * k,
                anchor[1] + (other[1] - anchor[1]) * k]

    pts[0] = _move(pts[0], pts[1])
    pts[-1] = _move(pts[-1], pts[-2])
    return [tuple(p) for p in pts]


def _short_card(card: str) -> str:
    """把 0..N / 1..N 之类的基数压缩成 Chen 图常用的 1 / N。"""
    return "N" if _card_marker(card) in ("many", "zero_many") else "1"


def _card_marker(card: str) -> str:
    c = str(card or "1").strip().upper()
    if c in ("N", "M", "1..N", "MANY", "0..N"):
        return "zero_many" if c.startswith("0") else "many"
    if c in ("0..1", "0..ONE", "ZERO_ONE"):
        return "zero_one"
    return "one"


def _diamond_edge(dia, target, pad: float = 2.0):
    """从菱形中心指向 target 的射线与菱形边界的交点。"""
    cx, cy = dia.x + dia.w / 2, dia.y + dia.h / 2
    dx, dy = target[0] - cx, target[1] - cy
    denom = abs(dx) / (dia.w / 2) + abs(dy) / (dia.h / 2)
    t = 0.0 if denom == 0 else min(1.0, (1.0 + pad / max(dia.w, dia.h)) / denom)
    return (cx + dx * t, cy + dy * t)


def _spoke_label(a, b):
    """Chen 关系连线上的基数标签位置，沿垂直方向挑开避免压线。"""
    mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
    dx, dy = b[0] - a[0], b[1] - a[1]
    seg = math.hypot(dx, dy) or 1.0
    return (mx - dy / seg * 9, my + dx / seg * 9 - 3)


def _end_label_xy(points, at_end: bool, back: float = 17.0, off: float = 10.0):
    """UML 基数标签：靠近端点、离线一点，避免压住实体边框。"""
    if len(points) < 2:
        return (0.0, 0.0)
    if at_end:
        p, prev = points[-1], points[-2]
    else:
        p, prev = points[0], points[1]
    seg = math.hypot(p[0] - prev[0], p[1] - prev[1]) or 1.0
    # prev 指向线段内部，因此从端点朝内部退 back 距离即落在间隙里
    ux, uy = (prev[0] - p[0]) / seg, (prev[1] - p[1]) / seg
    bx, by = p[0] + ux * back, p[1] + uy * back
    nx, ny = -uy, ux
    if ny > 0:
        nx, ny = -nx, -ny
    return (bx + nx * off, by + ny * off)


def build_er(spec: dict, theme: M.Theme) -> M.Diagram:
    diag = _diagram(spec, theme)
    k = float(spec.get("font_scale") or 1.0)   # 字号缩放系数：实体/菱形/边标签/间距同步放大
    ents = spec.get("entities") or []
    nodes = []
    for ent in ents:
        if isinstance(ent, str):
            ent = {"name": ent, "fields": []}
        fields = ent.get("fields") or []
        rows = []
        for f in fields:
            if isinstance(f, str):
                f = {"name": f}
            rows.append(M.Row(name=str(f.get("name") or ""), type=str(f.get("type") or ""),
                              key=str(f.get("key") or "").upper()))
        node = M.Node(id=str(ent.get("name")), label=str(ent.get("name")),
                      shape="table", rows=rows, font_size=11.5 * k, align="left")
        node.prepare(theme)
        nodes.append(node)
    if not nodes:
        return diag
    notation = str(spec.get("notation") or "crowfoot").lower()
    # Chen 表示法要在实体之间放菱形，间隙需要留得更宽；间距按字号温和放大（0.75+0.25k），提升字号/画布比
    gap_x, gap_y = (138.0, 104.0) if notation == "chen" else (80.0, 64.0)
    gap_x *= (0.75 + 0.25 * k)
    gap_y *= (0.75 + 0.25 * k)
    cols = int(spec.get("columns") or max(1, round(math.sqrt(len(nodes)))))
    rows_n = math.ceil(len(nodes) / cols)
    row_widths = {}
    for i, n in enumerate(nodes):
        r = i // cols
        row_widths[r] = row_widths.get(r, 0) + n.w
    total_w = max(row_widths.values(), default=0) + gap_x * (cols - 1)
    top = 78.0
    y = top
    for r in range(rows_n):
        members = nodes[r * cols:(r + 1) * cols]
        row_w = sum(n.w for n in members) + gap_x * (len(members) - 1)
        x = 30 + (total_w - row_w) / 2
        row_h = max(n.h for n in members)
        for n in members:
            n.x, n.y = x, y
            diag.add_node(n)
            x += n.w + gap_x
        y += row_h + gap_y
        if r == rows_n - 1:
            y -= gap_y
    right_limit = 30 + total_w + 30
    for i, rel in enumerate(spec.get("relations") or []):
        src = diag.get(rel.get("from"))
        dst = diag.get(rel.get("to"))
        if not src or not dst:
            continue
        if abs(src.x + src.w / 2 - (dst.x + dst.w / 2)) > abs(src.y + src.h / 2 - (dst.y + dst.h / 2)):
            if src.x < dst.x:
                p0, p1 = src.anchor("right"), dst.anchor("left")
            else:
                p0, p1 = src.anchor("left"), dst.anchor("right")
            mid = (p0[0] + p1[0]) / 2
            points = [p0, (mid, p0[1]), (mid, p1[1]), p1]
        else:
            if src.y < dst.y:
                p0, p1 = src.anchor("bottom"), dst.anchor("top")
            else:
                p0, p1 = src.anchor("top"), dst.anchor("bottom")
            mid = (p0[1] + p1[1]) / 2
            points = [p0, (p0[0], mid), (p1[0], mid), p1]
        edge = M.Edge(src=src.id, dst=dst.id, points=points, style="ortho",
                      arrow_end=False, arrow_start=False,
                      label=str(rel.get("label") or ""),
                      color=rel.get("color") or None)
        from_card = str(rel.get("from_card") or "")
        to_card = str(rel.get("to_card") or "")
        if not from_card and not to_card:
            card = str(rel.get("cardinality") or "1:N").upper()
            from_card = "1"
            to_card = "N" if card.endswith("N") else "1"
        if notation in ("crowfoot", "foot"):
            edge.points = _shrink(points, 7.0)
            edge.start_marker = _card_marker(from_card)
            edge.end_marker = _card_marker(to_card)
            edge.label_xy = _label_point(points, True)
        elif notation in ("uml",):
            edge.label = str(rel.get("label") or "")
            lx, ly = _label_point(points, True)
            edge.label_xy = (lx, ly - 12)
            edge.extra_labels = [(from_card, _end_label_xy(points, False)),
                                 (to_card, _end_label_xy(points, True))]
        else:  # chen
            edge.start_marker = ""
            edge.end_marker = ""
            edge.arrow_end = False
            edge.label = ""
            edge.label_xy = _label_point(points, True)
        if notation == "chen":
            cx, cy = (p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2
            dia = M.Node(id=f"__rel_{i}", label=str(rel.get("label") or "关系"),
                         shape="diamond", w=92 * k, h=54 * k, font_size=10.5 * k,
                         fill=M.blend(theme.node_fill, theme.accent[i % len(theme.accent)], 0.06),
                         stroke=M.blend(theme.node_stroke, theme.accent[i % len(theme.accent)], 0.4))
            dia.prepare(theme)
            dia.x, dia.y = cx - dia.w / 2, cy - dia.h / 2
            diag.add_node(dia)
            for anchor_pt, card in ((p0, from_card), (p1, to_card)):
                q1 = _diamond_edge(dia, anchor_pt)
                e2 = M.Edge(src=dia.id, dst=dst.id, points=[anchor_pt, q1], style="straight",
                            arrow_end=False, arrow_start=False, label=_short_card(card))
                e2.label_xy = _spoke_label(anchor_pt, q1)
                diag.edges.append(e2)
        else:
            diag.edges.append(edge)
    diag.padding = 30
    diag.width = max(right_limit, 720)
    diag.height = y + 60 if not (diag.footer or diag.legend) else y + 86
    for e in diag.edges:            # ER 边标签（关系名/基数）随字号缩放
        e.label_size = 11.0 * k
    return diag


# ---------------------------------------------------------------- 时序图

def build_sequence(spec: dict, theme: M.Theme) -> M.Diagram:
    diag = _diagram(spec, theme)
    parts = spec.get("participants") or []
    if not parts:
        parts = [{"id": m.get("from"), "name": m.get("from")}
                 for m in spec.get("messages") or [] if m.get("from")]
        seen, uniq = set(), []
        for p in parts:
            if p["id"] not in seen:
                seen.add(p["id"])
                uniq.append(p)
        parts = uniq
    boxes = []
    top = 88.0
    gap = 46.0
    x = 40.0
    for p in parts:
        if isinstance(p, str):
            p = {"id": p, "name": p}
        label = str(p.get("name") or p.get("id"))
        node = M.Node(id=str(p.get("id")), label=label, shape="rect",
                      w=max(110.0, M.measure_text(label, 11.5, False) + 34), h=44,
                      fill=M.blend(theme.node_fill, theme.accent[len(boxes) % len(theme.accent)], 0.10),
                      stroke=M.blend(theme.node_stroke, theme.accent[len(boxes) % len(theme.accent)], 0.4),
                      font_size=11.5, bold=True)
        node.prepare(theme)
        node.x, node.y = x, top
        boxes.append(node)
        diag.add_node(node)
        x += node.w + gap
    right = x - gap + 40
    bottom_start = top + 44 + 34
    y = bottom_start
    for node in boxes:
        lifeline = M.Edge(src=node.id, dst=node.id,
                          points=[(node.x + node.w / 2, node.y + node.h),
                                  (node.x + node.w / 2, 0)], style="straight",
                          arrow_end=False, arrow_start=False, dash=True)
        lifeline.meta["lifeline"] = True
        diag.edges.append(lifeline)
        lifeline.label_xy = None
    messages = spec.get("messages") or []
    for i, msg in enumerate(messages):
        a, b = diag.get(msg.get("from")), diag.get(msg.get("to"))
        if not a or not b:
            continue
        if i > 0:
            y += 44
        self_msg = a.id == b.id
        if self_msg:
            x0 = a.x + a.w / 2
            points = [(x0, y), (x0 + 46, y), (x0 + 46, y + 16), (x0 + 8, y + 16)]
            label_xy = (x0 + 26, y - 10)
        else:
            points = [(a.x + a.w / 2, y), (b.x + b.w / 2, y)]
            label_xy = ((points[0][0] + points[1][0]) / 2, y - 11)
        kind = str(msg.get("kind") or "sync")
        edge = M.Edge(src=a.id, dst=b.id, points=points, style="straight",
                      arrow_end=True, arrow_start=False,
                      dash=(kind == "return") or bool(msg.get("dash")),
                      label=str(msg.get("label") or ""),
                      color=msg.get("color") or None)
        edge.label_xy = label_xy
        diag.edges.append(edge)
        if msg.get("activate"):
            bar = M.Node(id=f"__act_{i}", label="", shape="rect", w=10, h=40,
                         fill=theme.accent[2], stroke=theme.accent[0])
            bar.x, bar.y = b.x + b.w / 2 - 5, y - 4
            bar.prepare(theme)
            diag.add_node(bar)
    notes = spec.get("notes") or []
    for i, note in enumerate(notes):
        over = note.get("over") or []
        target = diag.get(over[0]) if over else boxes[0]
        if not target:
            continue
        node = M.Node(id=f"__note_{i}", label=str(note.get("label") or ""), shape="rect",
                      w=220, h=0, fill="#FEF9C3", stroke="#FACC15", font_size=10, align="left")
        node.prepare(theme)
        node.x = min(max(30, target.x + target.w / 2 - node.w / 2), right - node.w - 20)
        node.y = y + 34 + i * (node.h + 16)
        diag.add_node(node)
    end_y = max(max((n.y + n.h for n in diag.nodes), default=bottom_start), y + 52)
    for e in diag.edges:
        if e.meta.get("lifeline"):
            e.points[1] = (e.points[0][0], end_y - 10)
    diag.padding = 30
    diag.width = max(right, 640)
    diag.height = end_y + (26 if (diag.footer or diag.legend) else 10)
    return diag


def build(spec: dict, theme_name: str) -> M.Diagram:
    theme = M.get_theme(spec.get("theme") or theme_name)
    typ = str(spec.get("type") or "").lower()
    if typ == "er" or spec.get("entities"):
        return build_er(spec, theme)
    if typ == "sequence" or spec.get("participants") or spec.get("messages"):
        return build_sequence(spec, theme)
    return build_graph(spec, theme)


def main(argv=None):
    parser = argparse.ArgumentParser(description="生成流程图 / BPMN / ER / 状态机 / 时序图（SVG / PNG / 可编辑 PPTX）")
    parser.add_argument("spec", nargs="?", help="JSON/YAML 描述文件或 Mermaid 文本文件")
    parser.add_argument("--out", default=".", help="输出目录")
    parser.add_argument("--name", default="", help="输出文件名（不含扩展名）")
    parser.add_argument("--formats", default="svg,png,pptx", help="导出格式：svg,png,pptx")
    parser.add_argument("--theme", default="light", help="主题：light/dark/tech-blue/eye-green")
    parser.add_argument("--type", default="", choices=["", *TYPES], help="强制图表类型")
    parser.add_argument("--direction", default="", help="TD / LR")
    parser.add_argument("--notation", default="", choices=["", "crowfoot", "uml", "chen"],
                        help="ER 表示法")
    parser.add_argument("--ddl", action="store_true", help="ER 图同时导出建表 SQL")
    parser.add_argument("--dialect", default="mysql", help="DDL 方言：mysql/postgresql")
    parser.add_argument("--scale", type=float, default=2.0, help="PNG 缩放倍数")
    parser.add_argument("--font-scale", type=float, default=1.0, help="字号缩放系数（ER 图：实体/菱形/标签/间距）")
    parser.add_argument("--list-themes", action="store_true", help="列出内置主题")
    args = parser.parse_args(argv)
    if args.list_themes:
        print("\n".join(M.THEME_NAMES))
        return 0
    if not args.spec:
        parser.error("缺少描述文件（或用 --list-themes 查看主题）")
    if not os.path.exists(args.spec):
        print(f"[error] 找不到描述文件: {args.spec}", file=sys.stderr)
        return 2
    spec = _load_spec(args.spec)
    if args.type:
        spec["type"] = args.type
    if args.direction:
        spec["direction"] = args.direction.upper()
    if args.notation:
        spec["notation"] = args.notation
    if args.dialect:
        spec["dialect"] = args.dialect
    if args.font_scale != 1.0:
        spec["font_scale"] = args.font_scale
    diag = build(spec, args.theme)
    if not diag.nodes:
        print("[error] 描述文件中没有可绘制的节点", file=sys.stderr)
        return 2
    os.makedirs(args.out, exist_ok=True)
    base = args.name or spec.get("output") or os.path.splitext(os.path.basename(args.spec))[0]
    base = re.sub(r"\s+", "_", base)
    for fmt in [f.strip().lower() for f in args.formats.split(",") if f.strip()]:
        path = os.path.join(args.out, f"{base}.{fmt}")
        if fmt == "svg":
            svg.render(diag, path)
        elif fmt in ("png", "jpg", "jpeg"):
            path = os.path.join(args.out, f"{base}.png")
            raster.render(diag, path, args.scale)
        elif fmt in ("ppt", "pptx"):
            path = os.path.join(args.out, f"{base}.pptx")
            office.render(diag, path)
        else:
            print(f"[warn] 不支持的格式: {fmt}", file=sys.stderr)
            continue
        print(f"[ok] {path}  ({diag.width:.0f}x{diag.height:.0f}pt)")
    if args.ddl:
        if str(spec.get("type") or "").lower() != "er" and not spec.get("entities"):
            print("[warn] 只有 ER 图可以导出 DDL，已跳过", file=sys.stderr)
        else:
            sql_path = os.path.join(args.out, f"{base}.sql")
            with open(sql_path, "w", encoding="utf-8") as fh:
                fh.write(generate_ddl(spec, str(spec.get("dialect") or "mysql")))
            print(f"[ok] {sql_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
