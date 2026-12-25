"""把 flowchart.py 的 spec.json 导出成 SVG / PNG / PPTX。

几何完全复用 flowchart.py 的 norm_spec() 与 route()：节点坐标、折线拐点、
标签落点都取自同一份计算，所以三种格式与 Word 附录里的图逐点一致，
不会出现"报告里的图和 PPT 里的图长得不一样"。

节点与连线在 PPTX 里是 PowerPoint 原生形状（矩形 / 菱形 / 平行四边形 /
圆角矩形 / 椭圆 + 连接线 / 自由折线），可以直接在 PowerPoint 里拖动、
改字、改字号，不是贴图。

用法::

    python scripts/export_figures.py --spec spec.json --out ./fig
    python scripts/export_figures.py --spec spec.json --out ./fig \
        --formats svg,png,pptx --scale 2 --font SimSun

--out 可以给目录（按 spec 里的输出名，或用 --name 指定），也可以给带后缀的
单个文件路径；给目录时三种格式同名前缀。
"""

import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "model_diagram"))

import flowchart as FC  # noqa: E402


# dsa spec 形状 -> model_diagram 形状
SHAPE_MAP = {
    "terminal": "stadium",       # 起止框：两端全圆角，等价 SVG 的 rx = h/2
    "process": "rect",
    "decision": "diamond",
    "io": "parallelogram",
    "connector": "circle",
    "predefined": "predefined",
}


def _model():
    """延迟导入渲染器，--svg 独占时不必加载 Pillow / python-pptx。"""
    try:
        import dk_model as M
        import dk_office as office
        import dk_raster as raster
        import dk_svg as svg
    except ImportError as exc:      # pragma: no cover
        raise SystemExit(
            "缺少渲染依赖：%s\n"
            "PNG 需要 Pillow，PPTX 需要 python-pptx：\n"
            "    pip install pillow python-pptx" % exc
        )
    return M, office, raster, svg


def bw_theme(M, font="SimSun"):
    """黑白主题：白底、黑线、黑字，与 Word 附录里的教材式框图一致。"""
    return M.Theme(
        name="bw",
        bg="#FFFFFF",
        title="#000000", subtitle="#000000",
        band_fill="#FFFFFF", band_stroke="#000000", band_label="#000000",
        node_fill="#FFFFFF", node_stroke="#000000",
        node_text="#000000", node_sub="#000000",
        edge="#000000", edge_label_bg="#FFFFFF", edge_label_text="#000000",
        accent=["#000000"] * 6,
        font=font,
    )


def build_diagram(spec, font="SimSun", font_size=11.0, stroke=1.2):
    """spec（flowchart.py 格式）-> model_diagram.Diagram，坐标逐点沿用。"""
    M = _model()[0]
    s = FC.norm_spec(spec)
    theme = bw_theme(M, font)

    diag = M.Diagram(theme=theme, width=s["width"], height=s["height"],
                     title="", subtitle="", footer="", padding=0.0)

    for n in s["nodes"]:
        node = M.Node(
            id=n["id"],
            label=n["text"],
            shape=SHAPE_MAP.get(n["shape"], "rect"),
            # flowchart.py / SVG 用中心点记账，model_diagram 用左上角
            x=n["x"] - n["w"] / 2.0,
            y=n["y"] - n["h"] / 2.0,
            w=n["w"],
            h=n["h"],
            fill="#FFFFFF",
            stroke="#000000",
            text="#000000",
            font_size=font_size,
            bold=False,
            pad=2.0,
            align="center",
            radius=min(n["h"] / 2.0, 12.0),
        )
        # 与 SVG 一致：不折行，单行居中。prepare() 会按内接矩形折行，
        # 这里直接给定 lines，避免菱形里被切成两行。
        node.lines = [n["text"]] if n["text"] else []
        node.sublines = []
        diag.nodes.append(node)
        diag.node_map[node.id] = node

    for e in s["edges"]:
        r = FC.route(s, e)
        edge = M.Edge(
            src=e["from"],
            dst=e["to"],
            points=[tuple(p) for p in r["points"]],
            style="ortho",
            arrow_end=True,
            arrow_start=False,
            color="#000000",
            width=stroke,
            dash=False,
            label=r["label"] or "",
            # 与 flowchart.py 的 SVG 同口径：字号 10，且不加文字底色，
            # 否则"是/否"的白底会把连线切断一小段
            meta={"label_size": 10.0, "label_bg": False},
        )
        if r["label"]:
            edge.label_xy = tuple(r["label_at"])
        diag.edges.append(edge)

    return diag


def _targets(out, formats, name):
    """把 --out 解析成 {格式: 路径}。"""
    base, ext = os.path.splitext(out)
    single = ext.lower().lstrip(".") in ("svg", "png", "pptx")
    out_dir = os.path.dirname(os.path.abspath(out if not single else base))
    stem = os.path.basename(out if not single else base) or name
    if not single:
        os.makedirs(out, exist_ok=True)
        out_dir = os.path.abspath(out)
        stem = name
    else:
        os.makedirs(out_dir, exist_ok=True)
    return {f: os.path.join(out_dir, "%s.%s" % (stem, f)) for f in formats}


def export(spec, out, formats=("svg", "png", "pptx"), scale=2.0,
           font="SimSun", font_size=11.0, stroke=1.2, name=None):
    """导出并返回 {格式: 绝对路径}。"""
    M, office, raster, svg = _model()
    diag = build_diagram(spec, font=font, font_size=font_size, stroke=stroke)
    stem = name or str(spec.get("output") or "figure")
    targets = _targets(out, formats, stem)

    writers = {"svg": lambda p: svg.render(diag, p),
               "png": lambda p: raster.render(diag, p, scale=scale),
               "pptx": lambda p: office.render(diag, p)}

    done = {}
    for fmt in formats:
        if fmt not in writers:
            raise SystemExit("unsupported format: %s (可选 svg / png / pptx)" % fmt)
        path = targets[fmt]
        writers[fmt](path)
        done[fmt] = os.path.abspath(path)
    return done


def main(argv=None):
    ap = argparse.ArgumentParser(
        description="由 flowchart.py 的 spec.json 导出 SVG / PNG / PPTX")
    ap.add_argument("--spec", required=True, help="flowchart.py 使用的 spec.json")
    ap.add_argument("--out", required=True, help="输出目录，或带后缀的单个文件路径")
    ap.add_argument("--formats", default="svg,png,pptx",
                    help="逗号分隔，可选 svg / png / pptx，默认三者都出")
    ap.add_argument("--name", default=None, help="输出文件名（不含后缀）")
    ap.add_argument("--scale", type=float, default=2.0, help="PNG 缩放倍数，默认 2")
    ap.add_argument("--font", default="SimSun", help="字体，默认 SimSun")
    ap.add_argument("--font-size", type=float, default=11.0, help="框内字号，默认 11")
    ap.add_argument("--stroke", type=float, default=1.2, help="线宽，默认 1.2")
    args = ap.parse_args(argv)

    import json
    with open(args.spec, encoding="utf-8") as fh:
        spec = json.load(fh)

    formats = tuple(f.strip().lower() for f in args.formats.split(",") if f.strip())
    done = export(spec, args.out, formats=formats, scale=args.scale,
                  font=args.font, font_size=args.font_size,
                  stroke=args.stroke, name=args.name)
    for fmt in formats:
        print("OK %-5s %s" % (fmt, done[fmt]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
