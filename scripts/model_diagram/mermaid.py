"""Mermaid / PlantUML 子集解析，转换为统一 spec。"""

from __future__ import annotations

import re

ARROW_RE = re.compile(r"(-->|---|-\.->|==>|--x|--o)")
NODE_RE = re.compile(
    r"^([^\s\[\]\(\)\{\}]+)\s*"
    r"(\[\[.*?\]\]|\[\(.*?\)\]|\(\(.*?\)\)|\(\[.*?\]\)|\[.*?\]|\(.*?\)|\{.*?\}|>.*?\])?\s*$"
)

SHAPE_MAP = [
    ("[[", "]]", "predefined"),
    ("[(", ")]", "cylinder"),
    ("((", "))", "ellipse"),
    ("([", "])", "stadium"),
    ("[", "]", "rect"),
    ("(", ")", "round"),
    ("{", "}", "diamond"),
    (">", "]", "parallelogram"),
]


def _clean_label(text: str) -> str:
    t = (text or "").strip()
    if t.startswith('"') and t.endswith('"'):
        t = t[1:-1]
    t = t.replace("<br/>", "\n").replace("<br>", "\n").replace("\\n", "\n")
    return t.strip()


def _parse_node(token: str, shape_hint: str = ""):
    token = token.strip()
    if not token:
        return None
    m = NODE_RE.match(token)
    if not m:
        return None
    nid, rest = m.group(1), (m.group(2) or "").strip()
    label, shape = nid, shape_hint or "rect"
    if rest:
        for left, right, shp in SHAPE_MAP:
            if rest.startswith(left) and rest.endswith(right):
                label = _clean_label(rest[len(left):-len(right)])
                shape = shp
                break
    return {"id": nid, "label": label, "kind": shape}


def _add_node(store: dict, node: dict, group: str = ""):
    if not node:
        return
    cur = store.get(node["id"])
    if cur is None:
        store[node["id"]] = {**node, "group": group}
    else:
        if node.get("label") and node["label"] != node["id"]:
            cur["label"] = node["label"]
        if node.get("kind") and node["kind"] not in ("rect",):
            cur["kind"] = node["kind"]
        if group:
            cur["group"] = group


def _split_chain(line: str):
    """解析 A --> B -->|yes| C 形式，返回 [(node, arrow, label), ...]。"""
    parts = ARROW_RE.split(line)
    result = []
    pending_arrow = ""
    label = ""
    for i, part in enumerate(parts):
        part = part.strip()
        if not part:
            continue
        if ARROW_RE.fullmatch(part):
            pending_arrow = part
            continue
        if part.startswith("|") and "|" in part[1:]:
            end = part.index("|", 1)
            label = _clean_label(part[1:end])
            part = part[end + 1:].strip()
            if not part:
                continue
        if "--" in part and i == 0:
            core, _, tail = part.partition("--")
            if core.strip():
                result.append((core.strip(), "", ""))
            label = _clean_label(tail.strip("-> "))
            pending_arrow = "-->"
            continue
        if not pending_arrow and i > 0:
            pending_arrow = "-->"
        result.append((part, pending_arrow, label))
        pending_arrow, label = "", ""
    return result


def parse_flow(lines, start_line: str):
    direction = "TD"
    m = re.match(r"^(flowchart|graph)\s+(TD|TB|BT|LR|RL)?", start_line, re.I)
    if m and m.group(2):
        d = m.group(2).upper()
        direction = {"TD": "TD", "TB": "TD", "BT": "TD", "LR": "LR", "RL": "LR"}.get(d, "TD")
    store, edges, groups = {}, [], []
    group = ""
    stack = []
    for raw in lines:
        line = raw.strip()
        if not line or line.startswith("%%"):
            continue
        low = line.lower()
        if low.startswith("subgraph"):
            name = line[len("subgraph"):].strip()
            name = re.sub(r"[\[\{\(].*$", "", name).strip().strip('"')
            stack.append(name or f"G{len(stack) + 1}")
            group = stack[-1]
            groups.append(group)
            continue
        if low == "end" or low.startswith("end "):
            if stack:
                stack.pop()
            group = stack[-1] if stack else ""
            continue
        if re.match(r"^(classDef|class|style|linkStyle|click|direction|accTitle|accDescr)\b", line, re.I):
            continue
        parts = _split_chain(line)
        if not parts:
            continue
        prev = None
        for tok, arrow, label in parts:
            node = _parse_node(tok)
            if node is None:
                continue
            _add_node(store, node, group)
            if prev and arrow:
                style = "ortho"
                dash = arrow.startswith("-.")
                if arrow == "==>":
                    style = "straight"
                edge = {"from": prev, "to": node["id"], "label": label, "style": style}
                if dash:
                    edge["dash"] = True
                edges.append(edge)
            prev = node["id"]
    return {
        "type": "flow",
        "direction": direction,
        "nodes": list(store.values()),
        "edges": edges,
        "groups": groups,
    }


CARD_RE = re.compile(r"^\s*(\S+)\s+([\|o\{\}]+)\s*--\s*([\|o\{\}]+)\s+(\S+)\s*:\s*(.*)$")


def _card(token: str) -> str:
    if token.startswith("||"):
        return "1"
    if token.startswith("o|") or token.startswith("|o"):
        return "0..1"
    if token.startswith("}|") or token.startswith("|{"):
        return "1..N"
    if token.startswith("}o") or token.startswith("o{"):
        return "0..N"
    return "1"


def _card_pair(a: str, b: str) -> str:
    if b in ("1..N", "0..N"):
        return "1:N" if a in ("1", "0..1") else "M:N"
    if a in ("1..N", "0..N"):
        return "N:1"
    return "1:1"


def parse_er(lines):
    entities, order, relations = {}, [], []
    current = None
    notation = "crowfoot"
    for raw in lines:
        line = raw.strip()
        if not line or line.startswith("%%"):
            continue
        if line.lower().startswith("erdiagram"):
            continue
        if current:
            if line == "}":
                current = None
                continue
            parts = line.split()
            if not parts:
                continue
            key = ""
            for token in parts:
                if token.upper() in ("PK", "FK", "UK"):
                    key = token.upper()
            quoted = re.findall(r'"([^"]*)"', line)
            ftype, name = parts[0], (parts[1] if len(parts) > 1 else f"field{len(entities[current]['fields'])}")
            if ftype.upper() in ("PK", "FK", "UK") and len(parts) > 1:
                ftype, name, key = parts[1], parts[0], ftype.upper()
            entities[current]["fields"].append({
                "name": name, "type": ftype, "key": key,
                "comment": quoted[0] if quoted else "",
            })
            continue
        m = re.match(r"^(\w+)\s*\{$", line)
        if m:
            current = m.group(1)
            if current not in entities:
                entities[current] = {"name": current, "fields": []}
                order.append(current)
            continue
        m = CARD_RE.match(line)
        if m:
            a, ca, cb, b, label = m.group(1), m.group(2), m.group(3), m.group(4), m.group(5)
            for name in (a, b):
                if name not in entities:
                    entities[name] = {"name": name, "fields": []}
                    order.append(name)
            relations.append({
                "from": a, "to": b, "label": _clean_label(label),
                "from_card": _card(ca), "to_card": _card(cb),
                "cardinality": _card_pair(_card(ca), _card(cb)),
            })
            continue
        if re.match(r"^[A-Za-z_]\w+$", line):
            if line not in entities:
                entities[line] = {"name": line, "fields": []}
                order.append(line)
    return {
        "type": "er",
        "notation": notation,
        "entities": [entities[n] for n in order],
        "relations": relations,
    }


def parse_sequence(lines):
    participants, order, messages, notes = {}, [], [], []
    for raw in lines:
        line = raw.strip()
        if not line or line.startswith("%%") or line.lower().startswith("sequencediagram"):
            continue
        m = re.match(r"^(participant|actor)\s+(\S+)(?:\s+as\s+(.+))?$", line, re.I)
        if m:
            pid, name = m.group(2), _clean_label(m.group(3) or m.group(2))
            if pid not in participants:
                participants[pid] = {"id": pid, "name": name, "kind": m.group(1).lower()}
                order.append(pid)
            continue
        m = re.match(r"^([A-Za-z0-9_\u4e00-\u9fff]+)\s*(-->>|->>|-->|->|-\)|--\)|--x|-x)\s*"
                     r"([A-Za-z0-9_\u4e00-\u9fff]+)\s*:\s*(.+)$", line)
        if m:
            src, arrow, dst, text = m.group(1), m.group(2), m.group(3), _clean_label(m.group(4))
            if src == "Note":
                continue
            for pid in (src, dst):
                if pid not in participants:
                    participants[pid] = {"id": pid, "name": pid, "kind": "participant"}
                    order.append(pid)
            messages.append({
                "from": src, "to": dst, "label": text,
                "kind": "return" if arrow.startswith("--") else ("async" if ")" in arrow else "sync"),
                "dash": arrow.startswith("--"),
            })
            continue
        m = re.match(r"^Note\s+(over|left of|right of)\s+([^:]+):\s*(.+)$", line, re.I)
        if m:
            ids = [x.strip() for x in m.group(2).split(",") if x.strip()]
            notes.append({"over": ids, "label": _clean_label(m.group(3))})
            continue
        m = re.match(r"^(loop|alt|else|opt|par|end|activate|deactivate|destroy|rect|critical|break)\b", line, re.I)
        if m:
            continue
    return {"type": "sequence", "participants": [participants[p] for p in order],
            "messages": messages, "notes": notes}


def parse_state(lines):
    nodes, edges = {}, []
    start_id, end_id = "__start", "__end"
    for raw in lines:
        line = raw.strip()
        if not line or line.startswith("%%") or re.match(r"^stateDiagram", line, re.I):
            continue
        if line.startswith("state ") or line in ("}", "{"):
            continue
        m = re.match(r"^(\[\*\]|[A-Za-z0-9_\u4e00-\u9fff]+)\s*-->\s*(\[\*\]|[A-Za-z0-9_\u4e00-\u9fff]+)\s*(?::\s*(.+))?$", line)
        if not m:
            continue
        src, dst, label = m.group(1), m.group(2), _clean_label(m.group(3) or "")
        for name, special in ((src, start_id), (dst, end_id)):
            if name == "[*]":
                nodes.setdefault(special, {"id": special, "label": "", "kind": special})
            elif name not in nodes:
                nodes[name] = {"id": name, "label": name, "kind": "state"}
        s = start_id if src == "[*]" else src
        d = end_id if dst == "[*]" else dst
        edges.append({"from": s, "to": d, "label": label, "style": "ortho"})
    return {"type": "state", "nodes": list(nodes.values()), "edges": edges}


def parse(text: str) -> dict:
    """解析 Mermaid 文本，返回统一 spec（含 type）。"""
    lines = [l.rstrip() for l in text.splitlines()]
    first = next((l.strip() for l in lines if l.strip() and not l.strip().startswith("%%")), "")
    low = first.lower()
    if low.startswith(("flowchart", "graph")):
        return parse_flow(lines, first)
    if low.startswith("erdiagram"):
        return parse_er(lines)
    if low.startswith("sequencediagram"):
        return parse_sequence(lines)
    if low.startswith("statediagram"):
        return parse_state(lines)
    raise ValueError("无法识别的 Mermaid 图表类型（支持 flowchart/graph、erDiagram、sequenceDiagram、stateDiagram）")
