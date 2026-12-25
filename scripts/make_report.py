# -*- coding: utf-8 -*-
"""一条命令出成品：填表 -> 套排版 -> 出流程图 PNG -> 嵌进附录 -> 校验。

把原先要手工串的四步收成一个入口，避免「先 build、再 flowchart、再 embed_png、
再 verify」的顺序失误，也避免误用已弃用的 VML 路径（WPS 里显示不出来）。

用法::

    # 只填表（等价于 build_report.py --build + --verify）
    python make_report.py --data data.json --out report.docx

    # 带流程图：每张图一个 --figure，格式 小节标题前缀=spec.json[:宽度pt]
    python make_report.py --data data.json --out report.docx \
        --figure "实验一=图/fig1.json" \
        --figure "实验二=图/fig2.json:300" \
        --figure "实验三=图/fig3.json"

产物：

- ``report.docx`` —— 可提交的 Word；
- ``report_figures/`` —— 同目录下的流程图 PNG 与 SVG（可直接插 PPT、交付留档）。

退出码：``--verify`` 未通过时为 1。
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_report as B
import embed_png as E


def render_figures(figures, figures_dir, scale=2.0):
    """Render each spec to PNG (and SVG) under ``figures_dir``.

    ``figures`` is a list of ``(heading, spec_path, width_pt)``. Returns a list
    of ``(heading, png_path, width_pt)`` ready for :func:`embed_png.embed_images`.
    """
    fc = B.load_flowchart()
    figures_dir.mkdir(parents=True, exist_ok=True)
    rendered = []
    for i, (heading, spec_path, width) in enumerate(figures, 1):
        spec_file = Path(spec_path)
        spec = B.read_json_file(spec_file, "流程图 spec（%s）" % spec_file.name)
        stem = "%02d_%s" % (i, spec_file.stem)
        png = figures_dir / (stem + ".png")
        svg = figures_dir / (stem + ".svg")
        svg.write_text(fc.to_svg(fc.norm_spec(spec)), encoding="utf-8")
        # 延迟导入渲染器：只填表时不需要 Pillow。
        import export_figures as EX
        EX.export(spec, str(png), formats=("png",), scale=scale)
        print("figure %s -> %s (+ .svg)" % (heading, png.name))
        rendered.append((heading, str(png), width))
    return rendered


def parse_figure(spec, default_width):
    """``标题=spec.json[:宽度pt]`` -> ``(标题, spec路径, 宽度)``."""
    if "=" not in spec:
        raise ValueError("bad --figure: %s (expect 标题前缀=spec.json[:宽度pt])" % spec)
    heading, path = spec.split("=", 1)
    width = default_width
    tail = path.rsplit(":", 1)
    if len(tail) == 2 and tail[1].replace(".", "", 1).isdigit():
        width = float(tail[1])
        path = tail[0]
    return heading, path, width


def check_headings(data_path, cell, figures):
    """Fail before writing anything when a ``--figure`` heading is not in the data.

    ``embed_images`` would otherwise discover it only after the docx and the PNGs
    were already produced, leaving a half-finished report on disk.
    """
    if not figures:
        return
    data = B.read_json_file(data_path, "data.json")
    value = data.get(cell)
    if value is None:
        raise SystemExit("data.json 缺少 %r 字段，无法定位流程图小节" % cell)
    lines = [line.strip() for line in str(value).split("\n")]
    missing = [h for h, _, _ in figures if not any(l.startswith(h) for l in lines)]
    if missing:
        known = [l for l in lines if l.startswith("实验")][:8]
        raise SystemExit(
            "data.json 的 %r 字段里找不到小节标题：%s\n现有小节：%s\n"
            "--figure 的标题前缀必须与该字段里的小节标题一致（如 实验一）"
            % (cell, "、".join(missing), "、".join(known) or "（无）"))


def main(argv=None):
    ap = argparse.ArgumentParser(
        description="一条命令出成品：填表 + 套排版 + 出 PNG 流程图 + 校验",
        formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data", required=True, help="data.json（6 个正文字段）")
    ap.add_argument("--out", required=True, help="输出 .docx")
    ap.add_argument("--base", help="基底 docx，默认 assets/report_base.docx")
    ap.add_argument("--figure", action="append", default=[],
                    help="小节标题前缀=spec.json[:宽度pt]，可重复；图会渲染成 PNG "
                         "并插在该小节源码之后")
    ap.add_argument("--cell", default="附录",
                    help="流程图所在的大节，默认附录")
    ap.add_argument("--width", type=float, default=280,
                    help="流程图默认宽度 pt，默认 280")
    ap.add_argument("--scale", type=float, default=2.0, help="PNG 缩放倍数，默认 2")
    ap.add_argument("--figures-dir",
                    help="流程图输出目录，默认 <out 同级>/<out 名>_figures")
    ap.add_argument("--no-typography", action="store_true")
    ap.add_argument("--no-deai", action="store_true")
    ap.add_argument("--strict", action="store_true",
                    help="de-AI 时也清箭头 / 破折号 / 省略号")
    ap.add_argument("--no-device-autofill", action="store_true",
                    help="do not infer 三、实验设备与环境 from the appendix language")
    ap.add_argument("--allow-title-mismatch", action="store_true",
                    help="仅当 --base 是标题措辞不同的自定义模板时使用")
    ap.add_argument("--no-verify", action="store_true", help="跳过收尾校验（不推荐）")
    args = ap.parse_args(argv)

    out = Path(args.out)
    base = args.base or str(B.BUNDLED_BASE)
    if not out.parent.exists():
        raise SystemExit("输出目录不存在：%s" % out.parent)

    figures = [parse_figure(spec, args.width) for spec in args.figure]
    figures_dir = Path(args.figures_dir) if args.figures_dir else \
        out.parent / (out.stem + "_figures")
    # 标题写错时在动手之前就报错，别留下「docx 已生成、图没进去」的半成品。
    check_headings(args.data, args.cell, figures)

    # 1) 填表 + 排版 + 末道清洗
    B.build(args.data, str(out), base,
            typography=not args.no_typography,
            deai=not args.no_deai, deai_strict=args.strict,
            allow_title_mismatch=args.allow_title_mismatch,
            device_autofill=not args.no_device_autofill)
    print("built %s (%d bytes)" % (out, out.stat().st_size))

    # 2) 出图并嵌进附录（PNG 走真正的图片，不是 VML）
    if figures:
        rendered = render_figures(figures, figures_dir, args.scale)
        _, count = E.embed_images(out, rendered, args.cell, args.width,
                                  in_place=True)
        print("embedded %d figure(s) into %s" % (count, args.cell))
    else:
        print("no --figure given: report has no flowchart")

    # 3) 收尾校验：FAIL 直接非零退出
    if args.no_verify:
        print("verify skipped (--no-verify)")
        return 0
    ok = B.verify(str(out), base, allow_title_mismatch=args.allow_title_mismatch)
    return 0 if ok else 1


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except ValueError as exc:
        print("错误:", exc, file=sys.stderr)
        raise SystemExit(2)
