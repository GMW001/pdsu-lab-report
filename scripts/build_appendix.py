"""按附录规范生成可直接打印的 A4 附录页（HTML + Markdown）。

附录的形态是固定的：**只有二级标题 + 流程图 + 源码**，不加总标题、不加说明段、
不加「源程序（xxx.cpp）」小标题、不加运行结果。本脚本把这条规范固化成代码，
避免每次手工拼 HTML 时又漏回那些多余文字。

清单文件（JSON）::

    {
      "title": "附录",                       // 仅 HTML 的 <title>，不显示在纸面上
      "page": {"width": "210mm", "padding": "25mm 22mm"},
      "sections": [
        {
          "heading": "实验一  稀疏矩阵的三元组表示",   // 两个空格分隔，不用破折号
          "figures": [
            {"svg": "附录图/fig1_build.svg"},
            {"svg": "附录图/fig3_add.svg", "caption": "（a）加法 AddSMatrix"}
          ],
          "code": "附录源码/实验一_三元组表示.cpp"
        }
      ]
    }

用法::

    python scripts/build_appendix.py --manifest 附录.json --out-html 七_附录.html \
        --out-md 七_附录.md

--inline-svg 默认开启：SVG 内联进 HTML，单文件即可打印，不会丢图。
需要保持外链（便于单独改图）时加 --no-inline-svg。
"""

import argparse
import html as HTML
import io
import json
import os
import re
import sys


CSS = """
  :root{ --ink:#1a1a1a; }
  *{box-sizing:border-box;}
  html,body{margin:0;padding:0;}
  body{
    background:#e6e6e2;
    font-family:"Times New Roman","SimSun","Songti SC",serif;
    color:var(--ink);
    -webkit-font-smoothing:antialiased;
  }
  .page{
    width:%(width)s; min-height:297mm;
    margin:10mm auto; padding:%(padding)s;
    background:#fff;
    box-shadow:0 2px 14px rgba(0,0,0,.13);
  }
  h3{
    font-family:"Times New Roman","SimHei","Heiti SC",sans-serif;
    font-size:10.5pt; font-weight:700; line-height:20pt;
    margin:16pt 0 8pt; text-indent:0;
  }
  h3:first-child{margin-top:0;}
  .fig{margin:0 0 10pt; text-align:center;}
  .fig svg{display:inline-block; max-width:100%%; height:auto;}
  .figcap{
    font-size:10pt; line-height:18pt; text-align:center;
    margin:2pt 0 0; color:#333;
  }
  pre{
    margin:0 0 6pt;
    font-family:Consolas,"Courier New",monospace;
    font-size:8.4pt; line-height:13.6pt;
    white-space:pre; tab-size:4;
    background:none; border:none; padding:0;
  }
  @media print{
    body{background:#fff;}
    .page{width:auto; min-height:0; margin:0; padding:0; box-shadow:none;}
    h3{page-break-after:avoid;}
    .fig{page-break-inside:avoid;}
  }
"""


def _strip_xml_head(svg_text):
    svg_text = re.sub(r"<\?xml.*?\?>", "", svg_text, flags=re.S)
    svg_text = re.sub(r"<!DOCTYPE.*?>", "", svg_text, flags=re.S)
    return svg_text.strip()


def _code_text(path):
    # utf-8-sig: MSVC / 记事本保存的 .cpp 常带 BOM，不能把 BOM 贴进报告
    with io.open(path, encoding="utf-8-sig") as fh:
        return fh.read().rstrip("\n")


def build(manifest, inline_svg=True):
    """返回 (html, markdown)。"""
    sections = manifest.get("sections") or []
    if not sections:
        raise SystemExit("manifest 里没有 sections")

    base = manifest.get("_base") or "."
    page = manifest.get("page") or {}
    css = CSS % {"width": page.get("width", "210mm"),
                 "padding": page.get("padding", "25mm 22mm")}

    body, md = [], []
    for sec in sections:
        heading = str(sec.get("heading", "")).strip()
        if not heading:
            raise SystemExit("section 缺少 heading")
        body.append("  <h3>%s</h3>" % HTML.escape(heading))
        md.append("## %s" % heading)
        md.append("")

        for fig in sec.get("figures") or []:
            svg_path = os.path.join(base, fig["svg"]) if base != "." else fig["svg"]
            if not os.path.exists(svg_path):
                raise SystemExit("找不到流程图：%s" % svg_path)
            caption = fig.get("caption") or ""
            if inline_svg:
                body.append("  <div class=\"fig\">\n    %s%s\n  </div>"
                            % (_strip_xml_head(open(svg_path, encoding="utf-8").read()),
                               ("\n    <p class=\"figcap\">%s</p>" % HTML.escape(caption))
                               if caption else ""))
            else:
                rel = fig["svg"].replace(os.sep, "/")
                body.append("  <div class=\"fig\">\n    <img src=\"%s\" alt=\"%s\">%s\n  </div>"
                            % (HTML.escape(rel), HTML.escape(caption or heading),
                               ("\n    <p class=\"figcap\">%s</p>" % HTML.escape(caption))
                               if caption else ""))
            md.append("![%s](%s)" % (caption or heading, fig["svg"].replace(os.sep, "/")))
            md.append("")

        code_rel = sec.get("code")
        if code_rel:
            code_path = os.path.join(base, code_rel) if base != "." else code_rel
            if not os.path.exists(code_path):
                raise SystemExit("找不到源码：%s" % code_path)
            body.append("  <pre>%s</pre>" % HTML.escape(_code_text(code_path)))
            md.append("```cpp")
            md.append(_code_text(code_path))
            md.append("```")
            md.append("")

    title = HTML.escape(str(manifest.get("title") or "附录"))
    page_html = (
        "<!DOCTYPE html>\n<html lang=\"zh-CN\">\n<head>\n<meta charset=\"UTF-8\">\n"
        "<title>%s</title>\n<style>%s</style>\n</head>\n<body>\n<div class=\"page\">\n\n"
        "%s\n\n</div>\n</body>\n</html>\n" % (title, css, "\n\n".join(body))
    )
    page_md = "\n".join(md).rstrip() + "\n"
    return page_html, page_md


def main(argv=None):
    ap = argparse.ArgumentParser(description="按附录规范生成 A4 附录页")
    ap.add_argument("--manifest", required=True, help="清单 JSON")
    ap.add_argument("--out-html", default=None,
                    help="可选：A4 HTML 预览页。默认不生成——最终交付是 docx，"
                         "HTML 只是多余的中间文件")
    ap.add_argument("--out-md", default=None)
    ap.add_argument("--no-inline-svg", action="store_true",
                    help="SVG 保持外链，不内联")
    args = ap.parse_args(argv)
    if not args.out_html and not args.out_md:
        ap.error("至少要给 --out-md（HTML 默认为不需要）；"
                 "确需 HTML 预览时再显式传 --out-html")

    # utf-8-sig: 记事本 / PowerShell 5.1 另存的 JSON 带 BOM
    with open(args.manifest, encoding="utf-8-sig") as fh:
        manifest = json.load(fh)
    manifest["_base"] = os.path.dirname(os.path.abspath(args.manifest))

    doc_html, doc_md = build(manifest, inline_svg=not args.no_inline_svg)
    if args.out_html:
        with open(args.out_html, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(doc_html)
        print("OK html %s (%.1f KB)" % (args.out_html, len(doc_html.encode("utf-8")) / 1024))
    if args.out_md:
        with open(args.out_md, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(doc_md)
        print("OK md   %s (%.1f KB)" % (args.out_md, len(doc_md.encode("utf-8")) / 1024))

    # 自检：附录里不该出现的文字
    banned = ["附录（包括作品", "下面按实验一", "源程序（", "运行结果", "命令清单"]
    hits = [w for w in banned if w in doc_html]
    if hits:
        print("警告：出现规范外的文字 %s" % hits)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
