# -*- coding: utf-8 -*-
"""差异化生成：代码命名风格 + 文本安全同义替换。

代码部分只做「一致重命名」，不改变程序结构，替换后仍应能编译；文本部分
只动连接词 / 套话，专业术语一律不碰。

用法::

    python diversify.py --code graph.cpp --style camel --out graph_camel.cpp
    python diversify.py --text data.json --seed 42 --out data_varied.json
    python diversify.py --list-styles

``--text`` 给 ``.json`` 时走**安全模式**（1.3.15 起）：只改 6 个正文字段的
正文行，跳过每节首行（模板标题必须逐字保留），替换后重新序列化并自校验
JSON 合法；给其它后缀时按纯文本整体替换，请自行确认改的是正文。
"""
import argparse
import json
import random
from pathlib import Path

# 6 个正文字段；每节首行是模板标题，不能参与替换。
BODY_KEYS = (
    "一_实验目的及要求", "二_实验内容", "四_实验设计方案",
    "五_实验结果", "六_实验小结", "附录",
)

# 图 / 树 / 矩阵类实验常用标识符的三套命名风格。
# classic = 保持原样；camel / snake 只换标识符，不改算法结构。
# 注意：只登记「不会误伤其它标识符」的名字（短名如 mu / nu / tu 不收，
# 否则 "mu" 会把 "multiply" 改成 "rowsltiply"）。
NAMING_MAPS = {
    "classic": {},
    "camel": {
        # 图
        "CreateALGraph": "buildListGraph",
        "PrintALGraph": "printListGraph",
        "CreateMGraph": "buildMatrixGraph",
        "PrintMGraph": "printMatrixGraph",
        "MGraph": "MatrixGraph",
        "ALGraph": "ListGraph",
        "ArcNode": "EdgeNode",
        "VNode": "VertexNode",
        "vexs": "vertices",
        "arcs": "matrix",
        "vexnum": "vertexCount",
        "arcnum": "edgeCount",
        "adjvex": "toVertex",
        "weight": "edgeWeight",
        # 稀疏矩阵（三元组）
        "CreateSMatrix": "buildSparseMatrix",
        "PrintSMatrix": "printSparseMatrix",
        "TransposeTSMatrix": "transposeMatrix",
        "AddSMatrix": "addSparseMatrix",
        "MultSMatrix": "multiplySparseMatrix",
        "TSMatrix": "SparseMatrix",
        "Triple": "TripleEntry",
    },
    "snake": {
        # 图
        "CreateALGraph": "build_adj_list",
        "PrintALGraph": "print_adj_list",
        "CreateMGraph": "build_adj_matrix",
        "PrintMGraph": "print_adj_matrix",
        "MGraph": "adj_matrix_t",
        "ALGraph": "adj_list_t",
        "ArcNode": "edge_node",
        "VNode": "vertex_node",
        "vexs": "vertex_data",
        "arcs": "arc_matrix",
        "vexnum": "vertex_num",
        "arcnum": "arc_num",
        "adjvex": "adj_vertex",
        "weight": "arc_weight",
        # 稀疏矩阵（三元组）
        "CreateSMatrix": "build_sparse_matrix",
        "PrintSMatrix": "print_sparse_matrix",
        "TransposeTSMatrix": "transpose_matrix",
        "AddSMatrix": "add_sparse_matrix",
        "MultSMatrix": "multiply_sparse_matrix",
        "TSMatrix": "sparse_matrix_t",
        "Triple": "triple_t",
    },
}

# 只替换「怎么说」、不改变「说什么」的安全词。专业术语不在表内。
TEXT_SYNONYMS = [
    ("通过本次实验", ["通过这次实验", "经过本次实验"]),
    ("本次实验", ["这次实验"]),
    ("首先", ["先"]),
    ("其次", ["接着"]),
    ("最后", ["最终"]),
    ("掌握", ["学会"]),
    ("理解", ["弄懂"]),
    ("需要注意", ["要注意", "值得一提的是"]),
]


def diversify_code(code, style, extra_map=None):
    """按命名风格做一致重命名。返回 (新代码, 改动列表)。

    按 key 长度降序替换：CreateMGraph 必须先于 MGraph，否则短名会先吃掉
    长名的一部分，导致后续规则失效。
    """
    mapping = dict(NAMING_MAPS.get(style, {}))
    if extra_map:
        mapping.update(extra_map)
    if not mapping:
        return code, []
    changes = []
    for old in sorted(mapping, key=len, reverse=True):
        new = mapping[old]
        if old in code:
            n = code.count(old)
            code = code.replace(old, new)
            changes.append((old, new, n))
    return code, changes


def _replace(text, rng, probability):
    changes = []
    for old, options in sorted(TEXT_SYNONYMS, key=lambda x: len(x[0]), reverse=True):
        if old not in text:
            continue
        if rng.random() < probability:
            new = rng.choice(options)
            n = text.count(old)
            text = text.replace(old, new)
            changes.append((old, new, n))
    return text, changes


def diversify_text(text, seed=0, probability=0.65):
    """按概率替换安全同义词。返回 (新文本, 改动列表)。"""
    return _replace(text, random.Random(seed), probability)


def diversify_data(data, seed=0, probability=0.65):
    """只改 6 个正文键的正文行，跳过每节首行。

    Returns ``(new_data, changes)``. 首行是模板标题，`build()` 会逐字校验，
    所以这里必须整行跳过；不改列表型字段，也不碰表单格。
    """
    rng = random.Random(seed)
    out = dict(data)
    changes = []
    for key in BODY_KEYS:
        value = data.get(key)
        if not isinstance(value, str):
            continue
        lines = value.split("\n")
        if len(lines) < 2:
            continue
        head, body = lines[0], "\n".join(lines[1:])
        new_body, ch = _replace(body, rng, probability)
        if ch:
            out[key] = head + "\n" + new_body
            changes.extend(ch)
    return out, changes


def main(argv=None):
    ap = argparse.ArgumentParser(description="差异化生成：代码命名 / 文本措辞")
    ap.add_argument("--code", help="代码文件")
    ap.add_argument("--style", default="classic", choices=sorted(NAMING_MAPS))
    ap.add_argument("--text", help="文本或 data.json 文件")
    ap.add_argument("--seed", type=int, default=0, help="文本替换随机种子")
    ap.add_argument("--probability", type=float, default=0.65,
                    help="每个安全词被替换的概率，默认 0.65")
    ap.add_argument("--out", help="输出文件；不填则只打印改动")
    ap.add_argument("--list-styles", action="store_true")
    args = ap.parse_args(argv)

    if args.list_styles:
        for name, m in NAMING_MAPS.items():
            print("%s: %d 条映射" % (name, len(m)))
            for k, v in list(m.items())[:6]:
                print("    %s -> %s" % (k, v))
        return 0

    if not args.code and not args.text:
        ap.error("at least one of --code / --text is required")

    if args.code:
        src = Path(args.code)
        code = src.read_text(encoding="utf-8-sig")
        new_code, changes = diversify_code(code, args.style)
        print("[code] %s style=%s, %d 处替换" % (src.name, args.style, len(changes)))
        for old, new, n in changes:
            print("    %s -> %s  x%d" % (old, new, n))
        if args.out:
            Path(args.out).write_text(new_code, encoding="utf-8")
            print("    written:", args.out)

    if args.text:
        src = Path(args.text)
        raw = src.read_text(encoding="utf-8-sig")
        if src.suffix.lower() == ".json":
            try:
                data = json.loads(raw)
            except json.JSONDecodeError as exc:
                raise SystemExit("不是合法 JSON（第 %d 行第 %d 列：%s）"
                                 % (exc.lineno, exc.colno, exc.msg))
            new_data, changes = diversify_data(data, args.seed, args.probability)
            print("[text] %s seed=%d, %d 类替换（只改 6 个正文键的正文行，"
                  "每节首行标题不动）" % (src.name, args.seed, len(changes)))
            for old, new, n in changes:
                print("    %s -> %s  x%d" % (old, new, n))
            if args.out:
                text = json.dumps(new_data, ensure_ascii=False, indent=2) + "\n"
                json.loads(text)  # 自校验：写坏 JSON 不如不写
                Path(args.out).write_text(text, encoding="utf-8")
                print("    written:", args.out)
        else:
            new_text, changes = diversify_text(raw, args.seed, args.probability)
            print("[text] %s seed=%d, %d 类替换（纯文本模式，请自行确认改的是正文）"
                  % (src.name, args.seed, len(changes)))
            for old, new, n in changes:
                print("    %s -> %s  x%d" % (old, new, n))
            if args.out:
                Path(args.out).write_text(new_text, encoding="utf-8")
                print("    written:", args.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
