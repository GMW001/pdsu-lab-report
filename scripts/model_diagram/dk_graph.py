"""分层有向图布局（流程图 / 状态机 / BPMN 共用）。"""

from __future__ import annotations

from dk_model import Node


def _detect_back_edges(ids, pairs):
    adj = {i: [] for i in ids}
    for a, b in pairs:
        if a in adj and b in adj:
            adj[a].append(b)
    state, back = {}, set()

    def dfs(u):
        state[u] = 1
        for v in adj[u]:
            if state.get(v) == 1:
                back.add((u, v))
            elif not state.get(v):
                dfs(v)
        state[u] = 2

    for i in ids:
        if not state.get(i):
            dfs(i)
    return back


def _ranks(ids, pairs, back):
    fwd = [(a, b) for a, b in pairs if (a, b) not in back and a in ids and b in ids]
    indeg = {i: 0 for i in ids}
    adj = {i: [] for i in ids}
    for a, b in fwd:
        adj[a].append(b)
        indeg[b] += 1
    rank = {i: 0 for i in ids}
    queue = [i for i in ids if indeg[i] == 0] or [ids[0]]
    for q in queue:
        indeg[q] = min(indeg[q], 0)
    while queue:
        u = queue.pop(0)
        for v in adj[u]:
            rank[v] = max(rank[v], rank[u] + 1)
            indeg[v] -= 1
            if indeg[v] == 0:
                queue.append(v)
    for i in ids:  # 兜底：仍在环中的节点
        if indeg[i] > 0:
            rank[i] = max(rank[i], 1)
    return rank, fwd


def _order(ids, pairs, rank, passes=2):
    layers = {}
    for i in ids:
        layers.setdefault(rank[i], []).append(i)
    preds = {i: [] for i in ids}
    succs = {i: [] for i in ids}
    for a, b in pairs:
        succs[a].append(b)
        preds[b].append(a)
    for _ in range(passes):
        for r in sorted(layers):
            cur = {nid: idx for idx, nid in enumerate(layers[r])}
            def key(nid):
                near = [cur[n] for n in preds[nid] if n in cur] if r > 0 else []
                if not near:
                    near = [idx for idx, n in enumerate(layers.get(r + 1, []))
                            if nid in preds.get(n, [])]
                    return sum(near) / len(near) if near else cur[nid]
                return sum(near) / len(near)
            # 邻层位置
            neighbor = layers.get(r - 1, []) if r > 0 else layers.get(r + 1, [])
            npos = {n: idx for idx, n in enumerate(neighbor)}
            def key2(nid):
                ns = [npos[n] for n in (preds[nid] if r > 0 else succs[nid]) if n in npos]
                return (sum(ns) / len(ns)) if ns else cur[nid]
            layers[r] = sorted(layers[r], key=key2)
    return layers


def layout(nodes, pairs, direction="TD", lanes=None, lane_of=None,
           rank_gap=62.0, node_gap=30.0, lane_pad=18.0):
    """返回 {ranks, back, layers, lane_boxes, width, height, primary_max, cross_max}。

    direction: TD（自上而下）/ LR（自左向右）。nodes 需已 prepare（有 w/h）。
    lanes: 泳道名列表；lane_of: {node_id: lane_index}
    """
    ids = [n.id for n in nodes]
    if not ids:
        return {"ranks": {}, "back": set(), "layers": {}, "lane_boxes": [],
                "width": 0, "height": 0, "nodes": {}}
    by_id = {n.id: n for n in nodes}
    back = _detect_back_edges(ids, pairs)
    rank, fwd = _ranks(ids, pairs, back)
    layers = _order(ids, pairs, rank)
    vertical = str(direction).upper() != "LR"
    node_by_id = by_id

    def primary_size(node: Node) -> float:
        return node.h if vertical else node.w

    def cross_size(node: Node) -> float:
        return node.w if vertical else node.h

    # 主方向：每个 rank 的厚度与起点
    rank_start, rank_thick = {}, {}
    cursor = 0.0
    for r in sorted(layers):
        thick = max(primary_size(node_by_id[n]) for n in layers[r])
        rank_start[r] = cursor
        rank_thick[r] = thick
        cursor += thick + rank_gap
    total_primary = max(0.0, cursor - rank_gap)

    lane_boxes = []
    if lanes:
        lane_of = lane_of or {}
        # 每条泳道内，同一 rank 的节点沿交叉方向堆叠
        lane_thick = []
        for li in range(len(lanes)):
            need = lane_pad * 2
            for r in sorted(layers):
                members = [n for n in layers[r] if lane_of.get(n, 0) == li]
                if members:
                    s = sum(cross_size(node_by_id[n]) for n in members) + node_gap * (len(members) - 1)
                    need = max(need, s + lane_pad * 2)
            lane_thick.append(need)
        cross_cursor = 0.0
        for li, name in enumerate(lanes):
            if vertical:  # TD：泳道为纵向列
                lane_boxes.append({"name": name, "x": cross_cursor, "y": 0.0,
                                   "w": lane_thick[li], "h": total_primary})
            else:  # LR：泳道为横向行
                lane_boxes.append({"name": name, "x": 0.0, "y": cross_cursor,
                                   "w": total_primary, "h": lane_thick[li]})
            cross_cursor += lane_thick[li]
        total_cross = cross_cursor
        # 节点坐标
        for r in sorted(layers):
            for li in range(len(lanes)):
                members = [n for n in layers[r] if lane_of.get(n, 0) == li]
                if not members:
                    continue
                box = lane_boxes[li]
                total = sum(cross_size(node_by_id[n]) for n in members) + node_gap * (len(members) - 1)
                start = (box["x"] if vertical else box["y"]) + (lane_thick[li] - total) / 2
                pos = start
                for n in members:
                    node = node_by_id[n]
                    p = rank_start[r] + (rank_thick[r] - primary_size(node)) / 2
                    if vertical:
                        node.x, node.y = pos, p
                    else:
                        node.x, node.y = p, pos
                    pos += cross_size(node) + node_gap
    else:
        max_total = 0.0
        for r in sorted(layers):
            total = sum(cross_size(node_by_id[n]) for n in layers[r]) + node_gap * (len(layers[r]) - 1)
            max_total = max(max_total, total)
        for r in sorted(layers):
            total = sum(cross_size(node_by_id[n]) for n in layers[r]) + node_gap * (len(layers[r]) - 1)
            pos = (max_total - total) / 2
            for n in layers[r]:
                node = node_by_id[n]
                p = rank_start[r] + (rank_thick[r] - primary_size(node)) / 2
                if vertical:
                    node.x, node.y = pos, p
                else:
                    node.x, node.y = p, pos
                pos += cross_size(node) + node_gap
        total_cross = max_total
        total_primary = max(total_primary, cursor - rank_gap if rank_start else 0)

    return {
        "ranks": rank,
        "back": back,
        "layers": layers,
        "lane_boxes": lane_boxes,
        "width": total_cross + 2 * 30 if vertical else total_primary + 2 * 30,
        "height": total_primary + 2 * 30 if vertical else total_cross + 2 * 30,
        "primary": total_primary,
        "cross": total_cross,
        "direction": "TD" if vertical else "LR",
        "fwd": fwd,
    }
