#!/usr/bin/env python3
"""Bad-sample regression checks for dsa-lab-report (55 stages).

Each check uses its own bad sample and records evidence in tests/coverage.md.
No third-party dependencies; all outputs are temporary and cleaned up.
Stages 1-9 cover the original golden/fill/flowchart/preservation/typography
regression; stages 10-19 each guard one of the ten confirmed defects (D-01..D-07
and D-09..D-11) and stage 20 guards the final de-AI-tell cleanup pass.
"""

import json
import argparse
import os
import re
import shutil
import sys
import traceback
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(HERE))
import build_report as B  # noqa: E402
import support  # noqa: E402

EXAMPLE = ROOT / "assets" / "example_data.json"
BASE = ROOT / "assets" / "report_base.docx"
RESULTS = []


def resolve_golden():
    """Locate the golden sample without assuming one particular machine (D-08).

    Priority: bundled sample -> DSA_GOLDEN env var -> bundled base. The public
    repository ships no original sample (privacy), so the last fallback keeps
    the suite runnable; --sanitize on a sanitized base is idempotent.
    """
    candidates = [ROOT / "assets" / "golden_sample.docx"]
    env = os.environ.get("DSA_GOLDEN")
    if env:
        candidates.append(Path(env))
    # 公开版不带原始学生样本；退回已脱敏基底。--sanitize 对已脱敏基底是幂等的，
    # 阶段 1 仍然在验证字段映射与结构。
    candidates.append(ROOT / "assets" / "report_base.docx")
    for path in candidates:
        if path.is_file():
            return path
    raise FileNotFoundError(
        "找不到 golden 样本。请把 <golden-sample>.docx 放到 "
        "assets/golden_sample.docx，或设置环境变量 DSA_GOLDEN 指向它。"
        "已尝试：\n  " + "\n  ".join(str(p) for p in candidates)
    )


GOLDEN = resolve_golden()


def cell_text(docx, key):
    for ti, ri, ci, k in B.FIELDS:
        if k == key:
            root = B.read_xml(docx)
            cell = B.get_cell(root, ti, ri, ci)
            return "".join(t.text or "" for t in cell.iter(B.W + "t"))
    raise KeyError(key)


def structure(docx):
    root = B.read_xml(docx)
    return [len(t.findall(B.W + "tr")) for t in B.get_tables(root)]


def record(name, sample, expected, fn):
    try:
        actual = fn()
        status = "通过" if str(actual) == str(expected) else "未通过"
        evidence = str(actual)
    except Exception as exc:
        status = "未通过"
        evidence = f"{type(exc).__name__}: {exc}"
        traceback.print_exc(file=sys.stderr)
    RESULTS.append((name, sample, expected, evidence, status))


def main(argv=None):
    ap = argparse.ArgumentParser(description="dsa-lab-report 回归")
    ap.add_argument("--no-write-coverage", action="store_true",
                    help="只打印覆盖表，不覆写 tests/coverage.md（只读安装时用）")
    args = ap.parse_args(argv)
    tmp = support.make_tmp("dsa-lab-report-check-")
    try:
        base_data = json.loads(EXAMPLE.read_text(encoding="utf-8-sig"))

        # 阶段 1：结构基线坏样本 —— 样本被脱敏后不应丢表/丢行/丢字段
        def s1():
            out = tmp / "base.docx"
            B.sanitize(GOLDEN, out)
            rows = structure(out)
            missing = [k for _, _, _, k in B.FIELDS if "{{" + k + "}}" not in cell_text(out, k)]
            return (rows, missing)
        record("阶段1 结构基线", "golden 样本脱敏后逐格检查", "([9, 2, 1], [])", s1)

        # 阶段 2：正常填充坏样本 —— 6 个正文字段不得留下占位符，
        # 13 表单格必须逐字保留基底原样（v1.3.3）
        def s2():
            import xml.etree.ElementTree as ET
            out = tmp / "normal.docx"
            data = tmp / "normal.json"
            data.write_text(json.dumps(base_data, ensure_ascii=False), encoding="utf-8")
            B.build(data, out, BASE)
            leftovers = [k for _, _, _, k in B.FIELDS
                         if k in B.SECTION_KEYS and ("{{" + k + "}}") in cell_text(out, k)]
            out_root = B.read_xml(out)
            # 1.3.4: form placeholders are cleared to blank; the cells must
            # hold NO data.json value and NO leftover {{...}} marker.
            form_written = []
            for ti, ri, ci, key in B.FIELDS:
                if key in B.SECTION_KEYS:
                    continue
                txt = "".join(t.text or "" for t in B.get_cell(out_root, ti, ri, ci).iter(B.W + "t"))
                if txt.strip() or "{{" in txt:
                    form_written.append(key)
            return (structure(out), leftovers, form_written)
        record("阶段2 只填正文且表单格清空",
               "6 正文无占位符残留；13 表单格（含姓名/学号）既无填入值也无 {{占位符}}",
               "([9, 2, 1], [], [])", s2)

        # 阶段 3：缺正文字段必须报错；缺/多表单字段一律忽略（v1.3.3）
        def s3():
            data = dict(base_data)
            del data["四_实验设计方案"]
            p = tmp / "missing.json"
            p.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
            err = "未抛错"
            try:
                B.build(p, tmp / "missing.docx", BASE)
            except ValueError as exc:
                err = str(exc)
            only_body = {k: v for k, v in base_data.items() if k in B.SECTION_KEYS}
            p2 = tmp / "body_only.json"
            p2.write_text(json.dumps(only_body, ensure_ascii=False), encoding="utf-8")
            body_ok = True
            try:
                B.build(p2, tmp / "body_only.docx", BASE)
            except Exception:
                body_ok = False
            return (err, body_ok)
        record("阶段3 缺字段与表单键忽略",
               "删正文字段须报错；仅给 6 正文键（无姓名学号）也能构建",
               "('missing data key: 四_实验设计方案', True)", s3)

        # 阶段 4：正文 XML 敏感字符与换行必须原样保留；表单格不被写入
        def s4():
            data = dict(base_data)
            data["一_实验目的及要求"] = "一、实验目的及要求（格式：宋体，五号字体，行间距：固定值20磅）\n1. A & B < C > D"
            p = tmp / "special.json"
            p.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
            out = tmp / "special.docx"
            B.build(p, out, BASE)
            return (cell_text(out, "学生姓名"),
                    "A & B < C > D" in cell_text(out, "一_实验目的及要求"))
        record("阶段4 特殊字符", "正文含 & < > 换行；姓名格占位符已清成空白",
               "('', True)", s4)

        # 阶段 5：长文本坏样本 —— 60 行含代码尖括号，表格结构不得漂移
        def s5():
            data = dict(base_data)
            lines = ["附录（包括作品、流程图、源程序及命令清单等）"]
            lines += [f"line {i}: #include <iostream> & val" for i in range(2, 61)]
            data["附录"] = "\n".join(lines)
            p = tmp / "long.json"
            p.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
            out = tmp / "long.docx"
            B.build(p, out, BASE)
            root = B.read_xml(out)
            cell = B.get_cell(root, 3, 1, 1)
            return (structure(out), len(cell.findall(B.W + "p")), "#include <iostream> & val" in cell_text(out, "附录"))
        record("阶段5 长文本多段", "60 行附录含 <iostream> 与 &", "([9, 2, 1], 60, True)", s5)

        # 阶段 6：错误路径坏样本 —— 不存在的样本路径必须干净报错
        def s6():
            try:
                B.sanitize(tmp / "no-such-file.docx", tmp / "nope.docx")
            except FileNotFoundError:
                return "FileNotFoundError"
            return "未抛错"
        record("阶段6 错误路径", "不存在的 golden 样本路径", "FileNotFoundError", s6)

        # 阶段 7：流程图坏样本 —— 标准符号、正交折线、SVG/DOT 合法、表格不退化
        def s7():
            import xml.etree.ElementTree as ET
            import flowchart as F
            spec = json.loads((ROOT / "assets" / "flowchart_example.json").read_text(encoding="utf-8-sig"))
            out = tmp / "flow.docx"
            B.build(EXAMPLE, out, BASE)
            F.embed(out, spec, "四_实验设计方案")
            root = B.read_xml(out)
            VML = "{urn:schemas-microsoft-com:vml}"
            groups = list(root.iter(VML + "group"))
            lines = list(root.iter(VML + "line"))
            shapes = (len(list(root.iter(VML + "rect")))
                      + len(list(root.iter(VML + "roundrect")))
                      + len(list(root.iter(VML + "shape"))))
            svgp = tmp / "flow.svg"
            svgp.write_text(F.to_svg(F.norm_spec(spec)), encoding="utf-8")
            ET.parse(str(svgp))
            dotp = tmp / "flow.gv"
            dotp.write_text(F.to_dot(F.norm_spec(spec)), encoding="utf-8")
            dot_text = dotp.read_text(encoding="utf-8")
            first = next(l for l in dot_text.splitlines()
                         if l.strip() and not l.strip().startswith("//"))
            dot_ok = (all(k in dot_text
                          for k in ("splines=ortho", "shape=diamond", "shape=parallelogram"))
                      and dot_text.count("{") == dot_text.count("}")
                      and bool(re.match(r"^\s*(strict\s+)?(di)?graph\b[^\[]*\{", first)))
            s = F.norm_spec(spec)
            centred = s["by_id"]["end"]["x"] == s["by_id"]["check"]["x"]
            vml_text = "".join(t.text or "" for t in groups[0].iter(B.W + "t")) if groups else ""
            no_caption = "流程图" not in vml_text
            return (structure(out), len(groups), len(lines), shapes >= 8, dot_ok,
                    centred, no_caption)
        record("阶段7 标准流程图",
               "含菱形/平行四边形/回环的 spec，嵌入后校验 VML+SVG+DOT；并验证结束居中、无红色标题",
               "([9, 2, 1], 1, 12, True, True, True, True)", s7)

        # 阶段 8：保留部件坏样本 —— 重复嵌入后，非正文部件仍与基底逐字节一致
        def s8():
            import zipfile
            import flowchart as F
            spec = json.loads((ROOT / "assets" / "flowchart_example.json").read_text(encoding="utf-8-sig"))
            out = tmp / "preserved.docx"
            B.build(EXAMPLE, out, BASE)
            F.embed(out, spec)
            F.embed(out, spec)  # idempotency: no duplicated group
            with zipfile.ZipFile(out) as z1, zipfile.ZipFile(BASE) as z2:
                keys = ["word/header1.xml", "word/styles.xml", "word/numbering.xml",
                        "word/settings.xml", "word/fontTable.xml"]
                media = sorted(n for n in z2.namelist()
                               if n.startswith("word/media/") and not n.endswith("/"))
                same = all(n in z1.namelist() and z1.read(n) == z2.read(n)
                           for n in keys + media)
                zip_ok = z1.testzip() is None
            root = B.read_xml(out)
            VML = "{urn:schemas-microsoft-com:vml}"
            return (same, zip_ok, len(list(root.iter(VML + "group"))), structure(out))
        record("阶段8 保留部件+幂等", "连续嵌入两次后比对 header/styles/numbering/settings/fontTable/media",
               "(True, True, 1, [9, 2, 1])", s8)

        # 阶段 9：正文排版规范坏样本 —— 故意破坏行距/字体/段前后，必须能检出并修复
        def s9():
            out = tmp / "typo.docx"
            B.build(EXAMPLE, out, BASE)                       # 默认应用规范
            ok0, n0, _ = B.check_typography(B.read_xml(out))
            root = B.read_xml(out)
            _, p = next(iter(B.body_paragraphs(root)))
            ppr = p.find(B.W + "pPr")
            sp = ppr.find(B.W + "spacing")
            sp.set(B.W + "line", "312")
            sp.set(B.W + "lineRule", "auto")
            sp.set(B.W + "before", "100")
            sp.set(B.W + "after", "100")
            run = next(p.iter(B.W + "r"))
            rpr = run.find(B.W + "rPr")
            rpr.find(B.W + "rFonts").set(B.W + "eastAsia", "微软雅黑")
            rpr.find(B.W + "sz").set(B.W + "val", "24")
            B.rewrite_document_xml(out, root)
            ok_bad, n_bad, violations = B.check_typography(B.read_xml(out))
            B.apply_typography_docx(out)
            ok_fix, n_fix, _ = B.check_typography(B.read_xml(out))
            raw = tmp / "typo_raw.docx"
            B.build(EXAMPLE, raw, BASE, typography=False)    # 100% 样本原样应不合规
            ok_raw = B.check_typography(B.read_xml(raw))[0]
            return (ok0, ok_bad, len(violations) >= 2, ok_fix, ok_raw,
                    n0 == n_bad == n_fix, n0 > 0)
        record("阶段9 正文排版规范",
               "故意改成 line=312/auto、段前后100、eastAsia=微软雅黑、sz=24，再就地修复；并验证 --no-typography 保留样本原样",
               "(True, False, True, True, False, True, True)", s9)

        # 阶段 10：正文混入 XML 非法控制字符 —— 不得静默写出损坏 docx（D-01）
        def s10():
            import zipfile
            data = dict(base_data)
            # 控制字符改放正文（表单格 skill 不碰，放那里测不到清洗）。
            # 首行仍必须是模板标题，否则 build() 会按首行契约直接拒绝（D-12）。
            data["四_实验设计方案"] = (
                "实验设计方案（包括实验步骤、设计思想、算法描述或开发流程等）\n"
                "张\x0b三\x0c\x00四")
            p = tmp / "ctrl.json"
            p.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
            out = tmp / "ctrl.docx"
            B.build(p, out, BASE)
            root = B.read_xml(out)                  # 非法 XML 会在此抛 ParseError
            with zipfile.ZipFile(out) as z:
                zip_ok = z.testzip() is None
            txt = cell_text(out, "四_实验设计方案")
            return ("张三四" in txt, any(c in txt for c in "\x0b\x0c\x00"),
                    zip_ok, root is not None, structure(out))
        record("阶段10 XML非法控制字符",
               "正文混入 \\x0b \\x0c \\x00，验证清洗后 document.xml 可解析、zip 完好、表格不退化",
               "(True, False, True, True, [9, 2, 1])", s10)

        # 阶段 11：DOT 语法坏样本 —— 引号/真实换行/反斜杠混入 label 仍须合法（D-02）
        def s11():
            import flowchart as F
            bad = {"nodes": [
                {"id": "a", "text": 'say "hi"\nnext\\path', "shape": "process",
                 "x": 100, "y": 50},
                {"id": "b", "text": "结束", "shape": "terminal", "x": 300, "y": 150}],
                "edges": [{"from": "a", "to": "b", "rule": "down"}]}
            dot = F.to_dot(F.norm_spec(bad))
            first = next(l for l in dot.splitlines()
                         if l.strip() and not l.strip().startswith("//"))
            declared = bool(re.match(r"^\s*(strict\s+)?(di)?graph\b[^\[]*\{", first))
            labels = re.findall(r'label="((?:\\.|[^"\\])*)"', dot, re.S)
            return (dot.count("{") == dot.count("}"), declared,
                    all("\n" not in x for x in labels),
                    '\\"' in dot, "\\n" in dot)
        record("阶段11 DOT语法合法",
               "label 混入 \" 与真实换行与 \\path，验证图声明/大括号配对/转义后无裸换行",
               "(True, True, True, True, True)", s11)

        # 阶段 12：同路径覆写坏样本 —— 不得截断基底（D-03）
        def s12():
            dup = tmp / "same.docx"
            shutil.copy2(BASE, dup)
            before = dup.read_bytes()
            err = "未抛错"
            try:
                B.build(EXAMPLE, dup, dup)
            except ValueError:
                err = "ValueError"
            return (err, dup.read_bytes() == before, structure(dup))
        record("阶段12 out==base 保护",
               "--out 与 --base 指向同一文件，须抛 ValueError 且副本字节不变",
               "('ValueError', True, [9, 2, 1])", s12)

        # 阶段 13：原子覆写坏样本 —— 写入失败不得截断目标文件（D-07）
        def s13():
            import zipfile
            out = tmp / "atomic.docx"
            B.build(EXAMPLE, out, BASE)
            before = out.read_bytes()
            root = B.read_xml(out)
            for t in root.iter(B.W + "t"):
                t.text = "bad\x0btext"       # 让落盘前自校验失败
                break
            err = "未抛错"
            try:
                B.rewrite_document_xml(out, root)
            except ValueError:
                err = "ValueError"
            with zipfile.ZipFile(out) as z:
                zip_ok = z.testzip() is None
            src_b = (ROOT / "scripts" / "build_report.py").read_text(encoding="utf-8")
            src_f = (ROOT / "scripts" / "flowchart.py").read_text(encoding="utf-8")
            atomic = "os.replace" in src_b and "os.replace" in src_f
            return (err, out.read_bytes() == before, zip_ok, atomic)
        record("阶段13 原子覆写",
               "注入 XML 非法字符模拟写入失败，验证目标字节不变、zip 完好、两入口均用 os.replace",
               "('ValueError', True, True, True)", s13)

        # 阶段 14：无效章节名坏样本 —— 不得静默回退（D-04）
        def s14():
            import flowchart as F
            VML = "{urn:schemas-microsoft-com:vml}"
            spec_data = json.loads((ROOT / "assets" / "flowchart_example.json")
                                   .read_text(encoding="utf-8"))
            out = tmp / "d04cell.docx"
            B.build(EXAMPLE, out, BASE)
            err = "未抛错"
            try:
                F.embed(out, spec_data, "不存在的章节名")
            except ValueError as exc:
                err = "ValueError" if "choose from" in str(exc) else "ValueError(缺选项列表)"
            root = B.read_xml(out)
            hit = [k for ti, ri, ci, k in B.FIELDS
                   if B.get_cell(root, ti, ri, ci).find(".//" + VML + "group") is not None]
            return (err, hit)
        record("阶段14 无效章节名",
               "传入不存在的章节名，须抛 ValueError 且列出合法选项、不偷偷插到默认格",
               "('ValueError', [])", s14)

        # 阶段 15：参数组合坏样本 —— --table 单给须明确报错（D-05）
        def s15():
            import flowchart as F
            spec_data = json.loads((ROOT / "assets" / "flowchart_example.json")
                                   .read_text(encoding="utf-8"))
            out = tmp / "d05args.docx"
            B.build(EXAMPLE, out, BASE)
            err = "未抛错"
            try:
                F.embed(out, spec_data, "四_实验设计方案", table=1)
            except ValueError:
                err = "ValueError"
            except TypeError:
                err = "TypeError"
            full = "未抛错"
            try:
                F.embed(out, spec_data, "四_实验设计方案", table=1, row=9, tc=1)
            except Exception as exc:
                full = type(exc).__name__
            return (err, full, structure(out))
        record("阶段15 参数组合校验",
               "只给 --table 须抛 ValueError（非 TypeError）；三者齐全仍能正常嵌入",
               "('ValueError', '未抛错', [9, 2, 1])", s15)

        # 阶段 16：模板字面量坏样本 —— 排版校验不得被绕过（D-06）
        def s16():
            import contextlib
            import io
            data = dict(base_data)
            data["附录"] = ("附录（包括作品、流程图、源程序及命令清单等）\n"
                          "示例模板字面量 {{学生姓名}} 不是占位符")
            p = tmp / "d06.json"
            p.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
            out = tmp / "d06.docx"
            B.build(p, out, BASE)
            real_ok = B.check_typography(B.read_xml(out))[0]
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                B.verify(out)
            vout = buf.getvalue()
            buf2 = io.StringIO()
            with contextlib.redirect_stdout(buf2):
                B.verify(BASE)          # 真正的 20 格占位符基底仍应 SKIP
            return ("typography=SKIP" in vout, "typography=PASS" in vout,
                    real_ok, "typography=SKIP" in buf2.getvalue())
        record("阶段16 排版校验不被绕过",
               "正文含 {{学生姓名}} 字面量仍须 PASS；真正的 20 格占位符基底仍 SKIP",
               "(False, True, True, True)", s16)

        # 阶段 17：正交折线坏样本 —— 显式 down 且两端 x 不同不得画斜线（D-09）
        def s17():
            import flowchart as F
            nodes = [
                {"id": "a", "text": "A", "shape": "process", "x": 100, "y": 50},
                {"id": "b", "text": "B", "shape": "process", "x": 300, "y": 150},
            ]

            def axis(points):
                return all(abs(p[0] - q[0]) < 1e-6 or abs(p[1] - q[1]) < 1e-6
                           for p, q in zip(points, points[1:]))

            s = F.norm_spec({"nodes": nodes, "edges": [
                {"from": "a", "to": "b", "rule": "down"}]})
            r = F.route(s, s["edges"][0])
            same_x = [dict(n, x=100) for n in nodes]
            s0 = F.norm_spec({"nodes": same_x, "edges": [
                {"from": "a", "to": "b", "rule": "down"}]})
            r0 = F.route(s0, s0["edges"][0])
            sides = []
            for rule in ("side_right", "side_left"):
                ss = F.norm_spec({"nodes": nodes, "edges": [
                    {"from": "a", "to": "b", "rule": rule}]})
                sides.append(axis(F.route(ss, ss["edges"][0])["points"]))
            return (axis(r["points"]), len(r["points"]), r["rule"],
                    len(r0["points"]), all(sides), "<polyline" in F.to_svg(s))
        record("阶段17 正交折线",
               "显式 down 且 x 不同须退化为正交折线；同 x 仍是直线；side_* 亦不得斜",
               "(True, 3, 'ortho_hv', 2, True, True)", s17)

        # 阶段 18：全部件保全坏样本 —— 篡改旧白名单外部件须被 verify 抓到（D-10）
        def s18():
            import contextlib
            import io
            import zipfile
            out = tmp / "d10.docx"
            B.build(EXAMPLE, out, BASE)
            victim = "docProps/custom.xml"
            with zipfile.ZipFile(out) as zin:
                parts = [(i, b"" if i.is_dir() else zin.read(i.filename))
                         for i in zin.infolist()]
            with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zout:
                for i, data in parts:
                    zout.writestr(i, data + b"\n" if i.filename == victim else data)
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                B.verify(out, base=BASE)
            vout = buf.getvalue()
            clean = tmp / "d10_clean.docx"
            B.build(EXAMPLE, clean, BASE)
            buf2 = io.StringIO()
            with contextlib.redirect_stdout(buf2):
                B.verify(clean, base=BASE)
            return ("preserved=CHANGED" in vout, victim in vout,
                    "preserved=OK parts=25/26" in buf2.getvalue(),
                    "parts=25/26" in vout)
        record("阶段18 全部件保全",
               "篡改 docProps/custom.xml 须报 CHANGED 并列出部件；干净产物覆盖 25/26",
               "(True, True, True, True)", s18)

        # 阶段 19：干净解释器坏样本 —— sys.path 无 scripts/ 仍能 build+embed（D-11）
        def s19():
            import subprocess
            out = tmp / "d11.docx"
            code = """
import importlib.util, sys
from pathlib import Path
root, data, outp, base, flow = [Path(x) for x in sys.argv[1:6]]
scripts = (root / 'scripts').resolve()
sys.path[:] = [p for p in sys.path if Path(p).resolve() != scripts]
spec = importlib.util.spec_from_file_location('br_under_test', root / 'scripts' / 'build_report.py')
m = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = m
spec.loader.exec_module(m)
m.build(str(data), str(outp), str(base), flowchart_spec=str(flow))
print('EMBED_OK')
"""
            r = subprocess.run(
                [sys.executable, "-c", code, str(ROOT), str(EXAMPLE),
                 str(out.resolve()), str(BASE.resolve()),
                 str((ROOT / "assets" / "flowchart_example.json").resolve())],
                cwd=str(tmp), capture_output=True, text=True, encoding="utf-8")
            return (r.returncode == 0, "EMBED_OK" in r.stdout,
                    structure(out) if out.exists() else None,
                    "ModuleNotFoundError" in r.stderr)
        record("阶段19 显式路径加载",
               "零 sys.path 子解释器按文件加载 build_report 并带流程图 build 成功",
               "(True, True, [9, 2, 1], False)", s19)

        # 阶段 20：末道去 AI 痕迹坏样本 —— 含 · / emoji / 弯引号 / NBSP /
        # **加粗** 的字段须被清除；C++ 指针声明与代码不许被改；箭头默认
        # 保留、--strict 才清；无命中不重写且幂等；verify 只读复核 CLEAN
        def s20():
            import contextlib
            import io
            data = dict(base_data)
            head = base_data["四_实验设计方案"].split("\n", 1)[0]
            bad = ("实验四·稀疏矩阵✅ 用“综上所述”收尾\n"
                   "这里用 **加粗** 标记，还有\u00a0不间断空格\n"
                   "int **pp = nullptr; int **qq = nullptr;  // 指针声明不许被改\n"
                   "a1={{1,0,3,0},<iostream>}\n"
                   "定义结构 → 编写函数")
            data["四_实验设计方案"] = head + "\n" + bad
            p = tmp / "d20.json"
            p.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
            out = tmp / "d20.docx"
            B.build(p, out, BASE)          # build 末尾自动执行末道清洗
            body = "".join(t.text or "" for t in B.read_xml(out).iter(B.W + "t"))
            removed = all(ch not in body for ch in
                          ("\u00b7", "\u201c", "\u201d", "\u00a0"))
            emoji_left = bool(re.search(
                "[\U0001F000-\U0001FAFF\u2600-\u27ff\ufe0f]", body))
            bold_left = "**加粗**" in body
            code_ok = ("int **pp = nullptr; int **qq = nullptr;" in body
                       and "a1={{1,0,3,0}," in body and "<iostream>" in body)
            arrow_kept = "\u2192" in body
            strict_out = tmp / "d20_strict.docx"
            B.build(p, strict_out, BASE, deai_strict=True)
            sbody = "".join(t.text or "" for t in B.read_xml(strict_out).iter(B.W + "t"))
            strict_removed = "\u2192" not in sbody
            clean = tmp / "d20_clean.docx"
            B.build(EXAMPLE, clean, BASE)
            before = clean.read_bytes()
            r = B.deai_docx(clean)
            unchanged = (r[0] is False and clean.read_bytes() == before)
            r2 = B.deai_docx(out)
            idempotent = r2[0] is False
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                B.verify(out, base=BASE)
            vclean = "deai_residual=CLEAN" in buf.getvalue()
            return (removed, not emoji_left, not bold_left, code_ok,
                    arrow_kept, strict_removed, unchanged, idempotent, vclean)
        record("阶段20 末道去AI痕迹",
               "·/emoji/弯引号/NBSP/**加粗** 须清除；C++ 指针与代码不动；"
               "箭头默认保留、--strict 清除；无命中不重写且幂等",
               "(True, True, True, True, True, True, True, True, True)", s20)

        def s21():
            # 1.3.1 回归：connector 在 SVG/VML 画成圆圈而非空白方框；
            # right_loop_top 走外侧上行、从目标正上方进入（不穿框）。
            import xml.etree.ElementTree as ET
            import flowchart as F
            spec = {
                "width": 400, "height": 300,
                "nodes": [
                    {"id": "a", "text": "A", "shape": "process", "x": 100, "y": 60},
                    {"id": "j", "text": "", "shape": "connector", "x": 100, "y": 140},
                    {"id": "b", "text": "B", "shape": "decision", "x": 100, "y": 220},
                ],
                "edges": [{"from": "a", "to": "j"}, {"from": "j", "to": "b"}],
            }
            svg = F.to_svg(F.norm_spec(spec))
            svg_circle = ('<circle cx="100.0" cy="140.0" r="12.0"' in svg)
            svg_no_box = ('<rect x="88.0" y="128.0" width="24.0" height="24.0"' not in svg)
            svg_no_empty_text = ('font-size="11" fill="black"></text>' not in svg)
            root = ET.fromstring(svg)
            circles = [e for e in root.iter() if e.tag.endswith("circle")]
            vml_el = F.vml_paragraph(F.norm_spec(spec))
            ovals = [e for e in vml_el.iter() if e.tag.endswith("oval")]
            # 三个节点里只有 connector 该是 oval（process→rect、decision→shape），
            # 且 oval 里不该挂 textbox（空文字）
            vml_oval_ok = (len(ovals) == 1
                           and not any(e.tag.endswith("textbox") for e in ovals[0].iter()))
            # right_loop_top 的折线末段必须从正上方进入目标（x 与目标同列）
            s = F.norm_spec({
                "nodes": [
                    {"id": "x", "text": "X", "shape": "process", "x": 100, "y": 60},
                    {"id": "y", "text": "Y", "shape": "decision", "x": 100, "y": 200},
                ],
                "edges": [{"from": "x", "to": "y", "rule": "right_loop_top", "lane": 300}],
            })
            pts = F.route(s, s["edges"][0])["points"]
            top_entry = (pts[-1] == (100, 165) and pts[-2] == (100, 147)
                         and pts[1] == (300, 60))
            return (svg_circle, svg_no_box, svg_no_empty_text, len(circles) == 1,
                    vml_oval_ok, top_entry)
        record("阶段21 连接点与回环路由",
               "connector 在 SVG/VML 须画圆圈且无空文本；right_loop_top 外侧上行后从正上方进入",
               "(True, True, True, True, True, True)", s21)

        def s22():
            # 1.3.2 回归：正文段落的缩进/大纲级别/方向须写进直接格式；
            # check_typography 能检出破坏，apply_typography_docx 能修复。
            out = tmp / "para.docx"
            B.build(EXAMPLE, out, BASE)
            ok0, n0, _ = B.check_typography(B.read_xml(out))
            root = B.read_xml(out)
            _, p = next(iter(B.body_paragraphs(root)))
            ppr = p.find(B.W + "pPr")
            ind = ppr.find(B.W + "ind")
            ol = ppr.find(B.W + "outlineLvl")
            bd = ppr.find(B.W + "bidi")
            direct_ok = (
                ind is not None
                and ind.get(B.W + "left") == "0"
                and ind.get(B.W + "right") == "0"
                and ind.get(B.W + "leftChars") == "0"
                and ind.get(B.W + "rightChars") == "0"
                and ind.get(B.W + "firstLineChars") == "200"
                and ind.get(B.W + "firstLine") == "420"
                and ol is not None and ol.get(B.W + "val") == "9"
                and bd is not None and bd.get(B.W + "val") == "0"
            )
            # 故意破坏：首行缩进归零、大纲级别改成标题1、方向改成 RTL
            ind.set(B.W + "firstLineChars", "0")
            ind.set(B.W + "firstLine", "0")
            ol.set(B.W + "val", "0")
            bd.set(B.W + "val", "1")
            B.rewrite_document_xml(out, root)
            ok_bad, _, violations = B.check_typography(B.read_xml(out))
            B.apply_typography_docx(out)
            ok_fix, _, _ = B.check_typography(B.read_xml(out))
            return (ok0, direct_ok, n0 > 0, not ok_bad,
                    len(violations) >= 3, ok_fix)
        record("阶段22 段落缩进与大纲方向",
               "正文须首行缩进2字符/左右0字符/大纲正文文本/从左向右；破坏后须检出并能就地修复",
               "(True, True, True, True, True, True)", s22)

        def s23():
            # 1.3.4 回归：sanitize 基底里的 {{键名}} 是脚手架，生成件里须清成空白；
            # 基底里真实填的内容（如“年 月 日”）必须逐字保留。
            out = tmp / "form_blank.docx"
            B.build(EXAMPLE, out, BASE)
            root = B.read_xml(out)
            all_blank = all(
                "".join(t.text or "" for t in B.get_cell(root, ti, ri, ci).iter(B.W + "t")).strip() == ""
                for ti, ri, ci, key in B.FIELDS if key not in B.SECTION_KEYS
            )
            # 造一个基底：把“实验日期”格写真实文本，其余保持占位符
            real_base = tmp / "real_base.docx"
            r2 = B.read_xml(BASE)
            for ti, ri, ci, key in B.FIELDS:
                if key == "实验日期":
                    B.set_cell_single(B.get_cell(r2, ti, ri, ci), "年 月 日")
            B.write_xml(r2, real_base, src_docx=BASE)
            out2 = tmp / "form_keep.docx"
            B.build(EXAMPLE, out2, real_base)
            r3 = B.read_xml(out2)
            kept = "".join(
                t.text or "" for t in
                B.get_cell(r3, [ti for ti, ri, ci, k in B.FIELDS if k == "实验日期"][0],
                           [ri for ti, ri, ci, k in B.FIELDS if k == "实验日期"][0],
                           [ci for ti, ri, ci, k in B.FIELDS if k == "实验日期"][0]).iter(B.W + "t")
            )
            others_blank = all(
                "".join(t.text or "" for t in B.get_cell(r3, ti, ri, ci).iter(B.W + "t")).strip() == ""
                for ti, ri, ci, key in B.FIELDS
                if key not in B.SECTION_KEYS and key != "实验日期"
            )
            return (all_blank, kept == "年 月 日", others_blank)
        record("阶段23 表单格占位符清零与真实内容保留",
               "占位符基底生成件表单格须空白；基底真实文本（年 月 日）须逐字保留，其余仍空白",
               "(True, True, True)", s23)

        def s24():
            import xml.etree.ElementTree as ET
            import re
            # 1.3.5 回归：Word 模板根元素 mc:Ignorable 列了未使用的前缀，
            # ET 重序列化会剥掉它们的 xmlns -> Word 报「文件已损坏」。
            # serialize_document 须把 mc:Ignorable 引用的声明全部补回；
            # write_xml 与 rewrite_document_xml 两条写盘路径都要过。
            import zipfile as _zf
            raw = (
                '<?xml version="1.0"?>'
                '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
                ' xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006"'
                ' xmlns:w14="http://schemas.microsoft.com/office/word/2010/wordml"'
                ' xmlns:w15="http://schemas.microsoft.com/office/word/2012/wordml"'
                ' xmlns:wp14="http://schemas.microsoft.com/office/word/2010/wordprocessingDrawing"'
                ' mc:Ignorable="w14 w15 wp14"><w:body><w:p/></w:body></w:document>'
            ).encode('utf-8')
            r = ET.fromstring(raw)
            out = B.serialize_document(r, raw)
            text = out.decode('utf-8')
            declared = set(re.findall(r'xmlns:([A-Za-z0-9_]+)=', text))
            missing = [p for p in ('w14', 'w15', 'wp14') if p not in declared]
            wellformed = ET.fromstring(out) is not None
            # 无 mc:Ignorable 的原文档不应被改动（幂等）
            raw2 = b'<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body/></w:document>'
            same = B.serialize_document(ET.fromstring(raw2), raw2) == B.serialize_document(ET.fromstring(raw2), raw2)
            return (not missing, wellformed, same)
        record("阶段24 命名空间声明保留",
               "serialize_document 须补回 mc:Ignorable 引用的 xmlns；无 Ignorable 时幂等",
               "(True, True, True)", s24)

        # 阶段 25：embed_png 写出的 rels / Content_Types 必须是标准无前缀格式。
        # 1.3.9：ET 未注册默认命名空间会写成 <ns0:Relationships>，Word 按 URI
        # 解析仍可打开，但预览器按标签名匹配失败 -> 图片显示空框。
        def s25():
            import base64
            import zipfile
            import embed_png as E
            png_b64 = ("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk"
                       "YPhfDwAChwGA60e6kgAAAABJRU5ErkJggg==")
            png = tmp / "tiny.png"
            png.write_bytes(base64.b64decode(png_b64))
            out = tmp / "embed.docx"
            data = tmp / "embed.json"
            data.write_text(json.dumps(base_data, ensure_ascii=False), encoding="utf-8")
            B.build(data, out, BASE)
            E.main(["--docx", str(out), "--cell", "附录",
                    "--image", "实验一=%s" % png, "--width", "120", "--in-place"])
            with zipfile.ZipFile(out) as z:
                rels = z.read("word/_rels/document.xml.rels").decode("utf-8")
                ct = z.read("[Content_Types].xml").decode("utf-8")
                doc = z.read("word/document.xml").decode("utf-8")
                media = [n for n in z.namelist() if n.startswith("word/media/")]
            embeds = re.findall(r'r:embed="([^"]+)"', doc)
            rel_ids = re.findall(r'Id="(rId\d+)"', rels)
            return ("ns0:" not in rels and "<Relationships" in rels[:300],
                    "ns0:" not in ct and "<Types" in ct[:300],
                    all(e in rel_ids for e in embeds),
                    len(media) >= 2)
        record("阶段25 图片关系命名空间格式",
               "embed_png 写出的 rels/Content_Types 须为无前缀标准格式；r:embed 均能在 rels 命中",
               "(True, True, True, True)", s25)

        # 阶段 26：首行契约与 verify 退出码（1.3.12）。
        # 首行不等于模板标题时 build 必须拒绝；--allow-title-mismatch 破例后
        # verify 仍须报 section_titles=FAIL 并返回 False（否则只是换个地方静默）。
        def s26():
            import contextlib
            import io
            data = dict(base_data)
            data["四_实验设计方案"] = "四、实验设计方案\n正文"
            p = tmp / "title.json"
            p.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
            out = tmp / "title.docx"
            rejected = "未拒绝"
            try:
                B.build(p, out, BASE)
            except ValueError:
                rejected = "ValueError"
            B.build(p, out, BASE, allow_title_mismatch=True)
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                ok = B.verify(out, base=BASE)
            vout = buf.getvalue()
            # 对照：正常数据必须 verdict=PASS，避免「一律 FAIL」的假修复
            good_json = tmp / "title_ok.json"
            good_json.write_text(json.dumps(base_data, ensure_ascii=False), encoding="utf-8")
            good = tmp / "title_ok.docx"
            B.build(good_json, good, BASE)
            buf2 = io.StringIO()
            with contextlib.redirect_stdout(buf2):
                ok2 = B.verify(good, base=BASE)
            return (rejected, ok, "section_titles=FAIL" in vout,
                    ok2, "verdict=PASS" in buf2.getvalue())
        record("阶段26 首行契约与退出码",
               "首行不等于模板标题须抛 ValueError；破例产物 verify 须 section_titles=FAIL 且返回 False；"
               "正常数据 verdict=PASS",
               "('ValueError', False, True, True, True)", s26)

        # 阶段 27：make_report.py 一条命令出成品（1.3.13）。
        # 填表 -> 出 PNG -> 嵌附录 -> 校验，四步必须一次跑通且退出码为 0。
        def s27():
            import contextlib
            import io
            import make_report as M
            out = tmp / "make" / "report.docx"
            out.parent.mkdir(parents=True, exist_ok=True)
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                rc = M.main(["--data", str(EXAMPLE), "--out", str(out),
                             "--figure", "实验一=%s" % (ROOT / "assets" / "flowchart_example.json")])
            text = buf.getvalue()
            figs = list((out.parent / "report_figures").glob("*.png"))
            root = B.read_xml(out)
            inlines = len([1 for _ in root.iter(
                "{http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing}inline")])
            # 标题写错必须在动手前拦住：不能留下「docx 已生成、图没进去」的半成品
            bad_out = tmp / "make" / "bad.docx"
            early = "未拦截"
            try:
                with contextlib.redirect_stdout(io.StringIO()):
                    M.main(["--data", str(EXAMPLE), "--out", str(bad_out),
                            "--figure", "实验九=%s" % (ROOT / "assets" / "flowchart_example.json")])
            except SystemExit:
                early = "SystemExit"
            return (rc, "flowchart_images=+1" in text, "verdict=PASS" in text,
                    len(figs), inlines >= 2, early, bad_out.exists())
        record("阶段27 一条命令出成品",
               "make_report.py 须 build + 出 PNG + 嵌图 + verify 一次完成；退出码 0、"
               "report_figures 有 1 张 PNG、附录多一个 inline 图；标题写错须在写盘前拦截",
               "(0, True, True, 1, True, 'SystemExit', False)", s27)

        # 阶段 28：embed_png 原子写 + 备份 + 失败不损坏（1.3.13）。
        # 1.3.12 之前它是唯一直接 ZipFile(out, 'w') 的脚本（D-07 没覆盖到）。
        def s28():
            import base64
            import hashlib
            import zipfile
            import embed_png as E2
            out = tmp / "atomic.docx"
            B.build(EXAMPLE, out, BASE)
            before = hashlib.sha256(out.read_bytes()).hexdigest()
            bad = tmp / "not-a-png.png"
            bad.write_bytes(b"not a png at all")
            raised = "未抛错"
            try:
                E2.embed_images(out, [("实验一", str(bad), None)], in_place=True)
            except ValueError:
                raised = "ValueError"
            unchanged = hashlib.sha256(out.read_bytes()).hexdigest() == before
            good = tmp / "tiny.png"
            good.write_bytes(base64.b64decode(
                "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk"
                "YPhfDwAChwGA60e6kgAAAABJRU5ErkJggg=="))
            E2.embed_images(out, [("实验一", str(good), 120)],
                            in_place=True, backup=True)
            bak = Path(str(out) + ".bak")
            with zipfile.ZipFile(out) as z, zipfile.ZipFile(bak) as zb:
                added = (len([n for n in z.namelist() if n.startswith("word/media/")])
                         - len([n for n in zb.namelist() if n.startswith("word/media/")]))
            return (raised, unchanged, bak.is_file(), added)
        record("阶段28 嵌图原子写与备份",
               "坏 PNG 须抛 ValueError 且目标字节不变；--backup 须留 .bak；"
               "成功嵌图只新增 1 个 word/media 条目",
               "('ValueError', True, True, 1)", s28)

        # 阶段 29：SVG 限高（1.3.15）——A4 收尺寸不必再手改 SVG 字符串。
        def s29():
            import flowchart as F
            spec = json.loads((ROOT / "assets" / "flowchart_example.json")
                              .read_text(encoding="utf-8-sig"))
            svg = F.to_svg(F.norm_spec(spec))
            scaled, factor = F.scale_svg_to_fit(svg, None, 300)
            m = re.search(r'width="([\d.]+)pt" height="([\d.]+)pt"', scaled)
            view = re.search(r'viewBox="[^"]+"', svg).group(0)
            untouched, f2 = F.scale_svg_to_fit(svg, None, 10000)
            return (factor < 1.0, abs(float(m.group(2)) - 300) < 0.5,
                    view in scaled, f2 == 1.0, untouched == svg)
        record("阶段29 SVG 限高",
               "超过 --max-height 时只缩 width/height 且 viewBox 不变；未超过时原样返回",
               "(True, True, True, True, True)", s29)

        # 阶段 30：diversify 安全模式（1.3.15）——只改正文行，首行标题必须逐字保留。
        def s30():
            import diversify as D
            data = dict(base_data)
            head = base_data["六_实验小结"].split("\n")[0]
            data["六_实验小结"] = head + "\n首先我需要掌握三元组运算。\n其次要注意边界。"
            new, changes = D.diversify_data(data, seed=1, probability=2.0)
            body = new["六_实验小结"].split("\n")
            return (body[0] == head,
                    "首先" not in new["六_实验小结"],
                    json.loads(json.dumps(new, ensure_ascii=False))["六_实验小结"] == new["六_实验小结"],
                    len(changes) > 0)
        record("阶段30 文本差异化只改正文",
               "data.json 安全模式：首行标题不动、正文连接词被替换、结果仍是合法 JSON",
               "(True, True, True, True)", s30)

        # 阶段 31：--allow-title-mismatch 必须同时作用于 verify（1.3.16）。
        def s31():
            import contextlib
            import io
            data = dict(base_data)
            data["四_实验设计方案"] = "四、实验设计方案\n正文"
            p = tmp / "titleflag.json"
            p.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
            out = tmp / "titleflag.docx"
            B.build(p, out, BASE, allow_title_mismatch=True)
            strict = io.StringIO()
            with contextlib.redirect_stdout(strict):
                ok_strict = B.verify(out, base=BASE)
            relaxed = io.StringIO()
            with contextlib.redirect_stdout(relaxed):
                ok_relaxed = B.verify(out, base=BASE, allow_title_mismatch=True)
            return (ok_strict, "section_titles=FAIL" in strict.getvalue(),
                    ok_relaxed,
                    "section_titles=SKIP(--allow-title-mismatch" in relaxed.getvalue(),
                    "verdict=PASS" in relaxed.getvalue())
        record("阶段31 标题破例开关对 verify 生效",
               "不带开关仍 section_titles=FAIL 且返回 False；带 --allow-title-mismatch 时"
               " section_titles=SKIP 且 verdict=PASS（严格模式未被削弱）",
               "(False, True, True, True, True)", s31)

        # 阶段 32：嵌图的命名空间与绘图 id（1.3.16）。
        # graphicData/@uri 是 picture，子元素必须 pic:*；id 必须全文档唯一。
        def s32():
            import base64
            import zipfile
            import embed_png as E2
            png = tmp / "tiny32.png"
            png.write_bytes(base64.b64decode(
                "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk"
                "YPhfDwAChwGA60e6kgAAAABJRU5ErkJggg=="))
            out = tmp / "picns.docx"
            B.build(EXAMPLE, out, BASE)
            E2.embed_images(out, [("实验一", str(png), 120)], in_place=True)
            with zipfile.ZipFile(out) as z:
                doc = z.read("word/document.xml").decode("utf-8")
            # 注意别用 "<a:pic" 粗判：基底里的 <a:picLocks> 也会命中。
            pic_ns_ok = "<pic:pic>" in doc and "<a:pic>" not in doc
            docpr = re.findall(r'<wp:docPr[^>]*\bid="(\d+)"', doc)
            cnvpr = re.findall(r'<pic:cNvPr[^>]*\bid="(\d+)"', doc)
            ids_ok = (docpr and len(docpr) == len(set(docpr))
                      and len(cnvpr) == len(set(cnvpr)))
            return (pic_ns_ok, bool(ids_ok), len(docpr) == len(cnvpr))
        record("阶段32 图片命名空间与绘图 ID",
               "插入的图必须是 <pic:pic> 命名空间（不能是 a:pic）；"
               "wp:docPr 与 pic:cNvPr 的 id 全文档唯一",
               "(True, True, True)", s32)

        # 阶段 33：槽位扫描与内容覆盖提示（1.3.17）。
        def s33():
            import contextlib
            import io
            info = B.docx_grid(BASE)
            grid_ok = (info["tables"] == [9, 2, 1]
                       and any(c["key"] == "附录" for c in info["cells"]))
            out = tmp / "content.docx"
            B.build(EXAMPLE, out, BASE)
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                B.verify(out, base=BASE)
            good = "content_coverage=PASS" in buf.getvalue()
            data = dict(base_data)
            head = base_data["六_实验小结"].split("\n")[0]
            data["六_实验小结"] = head + "\n本次实验做完了。"
            p = tmp / "content_bad.json"
            p.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
            bad_doc = tmp / "content_bad.docx"
            B.build(p, bad_doc, BASE)
            buf2 = io.StringIO()
            with contextlib.redirect_stdout(buf2):
                ok = B.verify(bad_doc, base=BASE)
            text = buf2.getvalue()
            return (grid_ok, good, "content_coverage=WARN" in text, ok,
                    "verdict=PASS" in text)
        record("阶段33 槽位扫描与内容覆盖提示",
               "inspect 能列出 [9,2,1] 与内置 key；内容齐全时 content_coverage=PASS；"
               "缺维度时 WARN 但不影响 verdict（advisory，不误杀变体措辞）",
               "(True, True, True, True, True)", s33)

        # 阶段 34：不依赖基底的 --validate + unpack/pack 往返（1.3.18）。
        def s34():
            import zipfile
            good = tmp / "val.docx"
            B.build(EXAMPLE, good, BASE)
            p0, _ = B.validate_docx(good)
            broken = tmp / "val_broken.docx"
            with zipfile.ZipFile(good) as zi, zipfile.ZipFile(broken, "w") as zo:
                for info in zi.infolist():
                    data = zi.read(info.filename)
                    if info.filename == "word/document.xml":
                        data = data.replace(b"<pic:pic>", b"<a:pic>")
                        data = data.replace(b"</pic:pic>", b"</a:pic>")
                    zo.writestr(info, data)
            p1, _ = B.validate_docx(broken)
            up = tmp / "unpacked34"
            B.unpack_docx(good, up)
            back = tmp / "repacked34.docx"
            B.pack_docx(up, back)
            p2, _ = B.validate_docx(back)
            return (not p0,
                    any("a:pic" in item for item in p1),
                    not p2,
                    structure(back) == [9, 2, 1])
        record("阶段34 独立校验与解包往返",
               "干净文件 validate 无问题；把 pic:pic 改成 a:pic 必须被报出；"
               "unpack→pack 后结构仍是 [9, 2, 1] 且 validate 通过",
               "(True, True, True, True)", s34)

        # 阶段 35：正文不加粗 + 标题段段前/段后为 0（1.3.19）。
        def s35():
            import zipfile
            out = tmp / "typo35.docx"
            B.build(EXAMPLE, out, BASE)
            root = B.read_xml(out)
            six = B.get_cell(root, 2, 2, 1)
            vals = []
            for p in six.findall(B.W + "p")[1:]:
                for run in p.iter(B.W + "r"):
                    rpr = run.find(B.W + "rPr")
                    b = rpr.find(B.W + "b") if rpr is not None else None
                    vals.append(None if b is None else (b.get(B.W + "val") or "on"))
            body_not_bold = bool(vals) and all(v in ("0", "false", "off") for v in vals)
            two = B.get_cell(root, 1, 7, 1)
            p0 = two.findall(B.W + "p")[0]
            sp = p0.find(B.W + "pPr").find(B.W + "spacing")
            head_ok = (sp.get(B.W + "beforeAutospacing") == "0"
                       and sp.get(B.W + "afterAutospacing") == "0"
                       and sp.get(B.W + "before") == "0")
            bad = tmp / "typo35_bad.docx"
            with zipfile.ZipFile(out) as zi, zipfile.ZipFile(bad, "w") as zo:
                for info in zi.infolist():
                    data = zi.read(info.filename)
                    if info.filename == "word/document.xml":
                        text = data.decode("utf-8")
                        text = text.replace('<w:b w:val="0" />', '<w:b w:val="1" />')
                        text = text.replace('w:beforeAutospacing="0"',
                                            'w:beforeAutospacing="1"')
                        data = text.encode("utf-8")
                    zo.writestr(info, data)
            bad_root = B.read_xml(bad)
            ok_bad = B.check_typography(bad_root)[0]
            B.apply_typography(bad_root)
            ok_fix = B.check_typography(bad_root)[0]
            return (body_not_bold, head_ok, ok_bad, ok_fix)
        record("阶段35 正文不加粗与标题段间距",
               "六节正文 b=0；二节标题段 beforeAutospacing=0；破坏成加粗+自动间距后"
               " check 必须 FAIL，apply_typography 后 PASS",
               "(True, True, False, True)", s35)

        # 阶段 36：--fix-namespace 修复 1.3.15 及更早产物的 a:pic（1.3.20）。
        def s36():
            import zipfile
            good = tmp / "fix36_good.docx"
            B.build(EXAMPLE, good, BASE)
            bad = tmp / "fix36_bad.docx"
            with zipfile.ZipFile(good) as zi, zipfile.ZipFile(bad, "w") as zo:
                for info in zi.infolist():
                    data = zi.read(info.filename)
                    if info.filename == "word/document.xml":
                        text = data.decode("utf-8")
                        for tag in ("pic", "nvPicPr", "cNvPr", "cNvPicPr",
                                    "blipFill", "spPr"):
                            text = text.replace("<pic:%s" % tag, "<a:%s" % tag)
                            text = text.replace("</pic:%s>" % tag, "</a:%s>" % tag)
                        data = text.encode("utf-8")
                    zo.writestr(info, data)
            before, _ = B.validate_docx(bad)
            pics, tags = B.fix_picture_namespace(bad)
            after, _ = B.validate_docx(bad)
            return (bool(before), pics >= 1, tags == pics * 6, not after)
        record("阶段36 旧文件命名空间修复",
               "把 pic:pic 改回 a:pic 的旧文件 validate 必须报错；"
               "--fix-namespace 后 retagged=图片数×6 且 validate 通过",
               "(True, True, True, True)", s36)

        # 阶段 37：章节只有标题一段的基底（如学校模板），正文不得继承标题粗体。
        # 关掉 typography，专门验证 set_cell_section 的源头修复（1.3.21），
        # 而不是靠 set_rpr( b=0 ) 兜底。
        def s37():
            import xml.etree.ElementTree as ET
            root = B.read_xml(BASE)
            for ti, ri, ci, key in B.FIELDS:
                if key not in B.SECTION_KEYS:
                    continue
                cell = B.get_cell(root, ti, ri, ci)
                for p in cell.findall(B.W + "p")[1:]:
                    cell.remove(p)
            thin = tmp / "thin_base.docx"
            B.write_xml(root, thin, src_docx=BASE)
            data = tmp / "bold.json"
            data.write_text(json.dumps(base_data, ensure_ascii=False), encoding="utf-8")
            out = tmp / "bold.docx"
            B.build(data, out, thin, typography=False)
            root2 = B.read_xml(out)
            bad = 0
            checked = 0
            for ti, ri, ci, key in B.FIELDS:
                if key not in B.FILL_KEYS:
                    continue
                cell = B.get_cell(root2, ti, ri, ci)
                for p in list(cell.findall(B.W + "p"))[1:]:
                    checked += 1
                    for tag in ("b", "bCs"):
                        for el in p.iter(B.W + tag):
                            if el.get(B.W + "val") not in ("0", "false", "off"):
                                bad += 1
            return (bad == 0, checked > 0)
        record("阶段37 仅标题基底不继承粗体",
               "基底每节只有标题一段时，正文不得继承标题粗体（关掉 typography 也能对）",
               "(True, True)", s37)

        # 阶段 38：自定义基底的标题旁车（1.3.22）。
        def s38():
            custom = tmp / "s38_custom.docx"
            root = B.read_xml(BASE)
            coord = next((a, b, c) for a, b, c, k in B.FIELDS
                         if k == "四_实验设计方案")
            B.set_cell_section(B.get_cell(root, *coord),
                               ["四、实验设计方案（自定义）", "占位"])
            B.write_xml(root, custom, src_docx=BASE)
            sanitized = tmp / "s38_base.docx"
            B.sanitize(custom, sanitized)
            sidecar = Path(str(sanitized) + ".titles.json")
            recorded = (sidecar.is_file()
                        and "自定义" in sidecar.read_text(encoding="utf-8"))
            data = json.loads(EXAMPLE.read_text(encoding="utf-8-sig"))
            first = data["四_实验设计方案"].split("\n")
            first[0] = "四、实验设计方案（自定义）"
            data["四_实验设计方案"] = "\n".join(first)
            good = tmp / "s38_data.json"
            good.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
            out = tmp / "s38_out.docx"
            B.build(str(good), out, sanitized)
            rc = B.verify(str(out), base=sanitized)
            bad = dict(data)
            bad["四_实验设计方案"] = "四、方案（错）\n" + "\n".join(first[1:])
            badp = tmp / "s38_bad.json"
            badp.write_text(json.dumps(bad, ensure_ascii=False), encoding="utf-8")
            try:
                B.build(str(badp), tmp / "s38_bad.docx", sanitized)
                rejected = False
            except ValueError:
                rejected = True
            return (recorded, bool(rc), rejected)
        record("阶段38 自定义标题旁车",
               "sanitize 记录原标题；标题不同的自定义基底不带 --allow-title-mismatch 也能"
               " build/verify 通过；写错标题仍必须报错",
               "(True, True, True)", s38)

        # 阶段 39：画布不足时自动扩展（1.3.22）。
        def s39():
            F = B.load_flowchart()
            spec = {"width": 470, "height": 420, "nodes": [
                {"id": "c", "text": "i<=n?", "shape": "decision", "x": 380, "y": 120},
                {"id": "p", "text": "处理", "shape": "process", "x": 380, "y": 260},
            ], "edges": [{"from": "c", "to": "p", "rule": "right_loop_top",
                          "label": "是"}]}
            s = F.norm_spec(spec)
            svg = F.to_svg(s)
            box = re.search(r'viewBox="0 0 (\d+) (\d+)"', svg)
            return (s["width"] > 470, s["height"] >= 420,
                    bool(box) and int(box.group(1)) >= int(s["width"]))
        record("阶段39 画布自动扩展",
               "回环通道超出 width 时 norm_spec 必须扩画布，且 SVG viewBox 与扩展后的宽高一致",
               "(True, True, True)", s39)

        # 阶段 40：三、实验设备与环境 的标题不能连带被清掉（1.3.23）。
        def s40():
            out = tmp / "s40.docx"
            B.build(EXAMPLE, out, BASE)
            coord = next((a, b, c) for a, b, c, k in B.FIELDS
                         if k == "三_实验设备与环境")
            root = B.read_xml(out)
            cell = B.get_cell(root, *coord)
            ps = cell.findall(B.W + "p")
            head = "".join(x.text or "" for x in ps[0].iter(B.W + "t")) if ps else ""
            # 1.3.25 起三节会自动补一行编程环境，这里只要求标题仍在、且不在首段之后出现重复标题
            only_head = head == "三、实验设备与环境"
            base2 = tmp / "s40_base.docx"
            r2 = B.read_xml(BASE)
            B.set_cell_section(B.get_cell(r2, *coord), [
                "三、实验设备与环境",
                "Windows 11 操作系统，MinGW-w64 (GCC) 编程环境"])
            B.write_xml(r2, base2, src_docx=BASE)
            out2 = tmp / "s40b.docx"
            B.build(EXAMPLE, out2, base2)
            txt2 = "".join(x.text or ""
                           for x in B.get_cell(B.read_xml(out2), *coord).iter(B.W + "t"))
            return (only_head, "Windows 11" in txt2)
        record("阶段40 三节标题保留",
               "build 后三节只剩标题一段（不得整格清空）；基底里用户已填的设备内容必须原样保留",
               "(True, True)", s40)

        # 阶段 41：sanitize 不能丢掉三节已有的设备内容（1.3.24）。
        def s41():
            coord = next((a, b, c) for a, b, c, k in B.FIELDS
                         if k == "三_实验设备与环境")
            base = tmp / "s41_base.docx"
            root = B.read_xml(BASE)
            B.set_cell_section(B.get_cell(root, *coord), [
                "三、实验设备与环境",
                "Windows 11 操作系统，MinGW-w64 (GCC) 编程环境"])
            B.write_xml(root, base, src_docx=BASE)
            san = tmp / "s41_san.docx"
            B.sanitize(base, san)
            out = tmp / "s41_out.docx"
            B.build(EXAMPLE, out, san)
            cell = B.get_cell(B.read_xml(out), *coord)
            paras = ["".join(x.text or "" for x in p.iter(B.W + "t"))
                     for p in cell.findall(B.W + "p")]
            return (len(paras) == 2,
                    len(paras) > 1 and "MinGW-w64" in paras[1])
        record("阶段41 三节内容保真",
               "基底里三节已有标题+设备行时，先 --sanitize 再 build，两段都必须保留",
               "(True, True)", s41)

        # 阶段 42：三节按附录语言自动填充编程环境（1.3.25）。
        def s42():
            coord = next((a, b, c) for a, b, c, k in B.FIELDS
                         if k == "三_实验设备与环境")

            def paras(path):
                cell = B.get_cell(B.read_xml(path), *coord)
                return ["".join(x.text or "" for x in p.iter(B.W + "t"))
                        for p in cell.findall(B.W + "p")]

            cpp = tmp / "s42_cpp.docx"
            B.build(EXAMPLE, cpp, BASE)
            cpp_ok = len(paras(cpp)) == 2 and "Code::Blocks" in paras(cpp)[1]

            data = json.loads(EXAMPLE.read_text(encoding="utf-8-sig"))
            data["四_实验设计方案"] = ("实验设计方案（包括实验步骤、设计思想、算法描述或开发流程等）"
                                   "\n设计思想：略。\n实验步骤：略。")
            data["五_实验结果"] = "五、实验结果（包括设计效果、测试数据、运行结果等）\n略。"
            data["附录"] = ("附录（包括作品、流程图、源程序及命令清单等）\n实验一\n"
                          "public class Main { public static void main(String[] a) { "
                          "System.out.println(1); } }")
            jp = tmp / "s42_java.json"
            jp.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
            java = tmp / "s42_java.docx"
            B.build(str(jp), java, BASE)
            java_ok = "IntelliJ IDEA" in "".join(paras(java))

            data["附录"] = "附录（包括作品、流程图、源程序及命令清单等）\n（无代码）"
            data["三_实验设备与环境"] = ("三、实验设备与环境\n"
                                       "Ubuntu 22.04 操作系统，GCC 编译器 + VS Code 编程环境")
            op = tmp / "s42_over.json"
            op.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
            over = tmp / "s42_over.docx"
            B.build(str(op), over, BASE)
            over_ok = "Ubuntu 22.04" in "".join(paras(over))
            return (cpp_ok, java_ok, over_ok)
        record("阶段42 设备环境自动填充",
               "附录是 C++ 时填 Code::Blocks、Java 时填 IntelliJ IDEA；命中用户显式给出的三节内容时以用户为准",
               "(True, True, True)", s42)

        # 阶段 43：三节自定义标题不得被首行契约误判（1.3.26）。
        def s43():
            coord = next((a, b, c) for a, b, c, k in B.FIELDS
                         if k == "三_实验设备与环境")
            base = tmp / "s43_base.docx"
            root = B.read_xml(BASE)
            B.set_cell_section(B.get_cell(root, *coord), ["三、实验设备与环境（软件）"])
            B.write_xml(root, base, src_docx=BASE)
            out = tmp / "s43_out.docx"
            B.build(EXAMPLE, out, base)
            ok = B.verify(str(out), base=base)
            text = "".join(x.text or ""
                           for x in B.get_cell(B.read_xml(out), *coord).iter(B.W + "t"))
            return (bool(ok), "（软件）" in text)
        record("阶段43 三节自定义标题不误判",
               "基底三节标题写作「三、实验设备与环境（软件）」时，build/verify 必须通过且标题原样保留",
               "(True, True)", s43)

        # 阶段 44：标题与正文连写时拆分；默认不改写标题（1.3.29）。
        def s44():
            coord = next((a, b, c) for a, b, c, k in B.FIELDS
                         if k == "一_实验目的及要求")
            root = B.read_xml(BASE)
            B.set_cell_section(B.get_cell(root, *coord), [
                "一、实验目的及要求1.能够运用数组、稀疏矩阵三元组压缩存储相关知识。"])
            doc = tmp / "s44_glued.docx"
            B.write_xml(root, doc, src_docx=BASE)
            row = {r["key"]: r for r in B.split_title_cells(doc)}["一_实验目的及要求"]
            verbatim = (row["note"] == "split"
                        and row["title"] == "一、实验目的及要求"
                        and row["body"].startswith("1.能够运用"))
            row2 = {r["key"]: r for r in B.split_title_cells(doc, complete=True)}[
                "一_实验目的及要求"]
            completed = (row2["note"] == "completed"
                         and row2["title"] == B.SECTION_TITLES["一_实验目的及要求"])
            return (verbatim, completed)
        record("阶段44 首行标题拆分",
               "默认原样保留文档里的标题（不注入样本的格式说明），--complete-titles 才补全为契约标题",
               "(True, True)", s44)

        # 阶段 45：编译检查在无编译器时明确 SKIP，有编译器时按返回码判定（1.3.27）。
        def s45():
            out = tmp / "s45.docx"
            B.build(EXAMPLE, out, BASE)
            units = B.split_code_units(
                "".join(t.text or "" for t in
                        B.get_cell(B.read_xml(out), *next(
                            (a, b, c) for a, b, c, k in B.FIELDS if k == "附录")
                        ).iter(B.W + "t")))
            original_find = B.find_compiler
            original_run = B._run_compile
            try:
                B.find_compiler = lambda: (None, "")
                skip_ok = B.compile_check(out) is True
                B.find_compiler = lambda: ("fake", "fake")
                B._run_compile = lambda cc, path: (0, "")
                pass_ok = B.compile_check(out) is True
                B._run_compile = lambda cc, path: (1, "error: expected ';'")
                fail_ok = B.compile_check(out) is False
            finally:
                B.find_compiler = original_find
                B._run_compile = original_run
            return (len(units) >= 1, skip_ok, pass_ok, fail_ok)
        record("阶段45 编译检查",
               "附录能拆出源码段；无编译器时 SKIP 返回 True；编译器返回 0/1 时分别 PASS/FAIL",
               "(True, True, True, True)", s45)

        # 阶段 46：左侧回环的负坐标必须平移回画布内（1.3.28）。
        def s46():
            F = B.load_flowchart()
            spec = {"width": 300, "height": 300, "nodes": [
                {"id": "a", "text": "A", "shape": "process", "x": 200, "y": 100},
                {"id": "b", "text": "B", "shape": "process", "x": 60, "y": 220},
            ], "edges": [{"from": "b", "to": "a", "rule": "left_loop"}]}
            s = F.norm_spec(spec)
            xs = [p[0] for p in F.route(s, s["edges"][0])["points"]]
            return (min(xs) >= 0, max(xs) <= s["width"], s["width"] >= 300)
        record("阶段46 左回环不越界",
               "left_loop 的通道必须平移到画布内（不得出现负坐标），画布宽度同时扩展",
               "(True, True, True)", s46)

        # 阶段 47：带后缀的附录标题也要正确切段（1.3.30）。
        def s47():
            data = json.loads(EXAMPLE.read_text(encoding="utf-8-sig"))
            data["附录"] = "\n".join([
                "附录（包括作品、流程图、源程序及命令清单等）",
                "实验一 带权图（graph.cpp）：",
                "#include <stdio.h>",
                "int main(){return 0;}",
                "实验二 邻接表（bfs.cpp）：",
                "#include <stdio.h>",
                "int main(){return 0;}",
            ])
            dp = tmp / "s47.json"
            dp.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
            out = tmp / "s47.docx"
            B.build(str(dp), out, BASE)
            seen = []
            original_find, original_run = B.find_compiler, B._run_compile
            try:
                B.find_compiler = lambda: ("fake", "fake")
                B._run_compile = lambda cc, path: (
                    seen.append(open(path, encoding="utf-8").read()) or (0, ""))
                ok = B.compile_check(out)
            finally:
                B.find_compiler, B._run_compile = original_find, original_run
            two = len(seen) == 2
            clean = all(u.startswith("#include") for u in seen)
            return (ok, two, clean)
        record("阶段47 带后缀标题切段",
               "附录写成「实验一 描述（graph.cpp）：」时须切出 2 个源码单元，每段从 #include 开始",
               "(True, True, True)", s47)

        # 阶段 48：个人文风档案 --learn / --check（1.3.32）。
        def s48():
            import subprocess
            out = tmp / "s48.docx"
            B.build(EXAMPLE, out, BASE)
            script = ROOT / "scripts" / "anti_similarity.py"
            prof = tmp / "s48_profile.json"
            card = tmp / "s48_card.md"
            r = subprocess.run([sys.executable, str(script), "--learn", str(out),
                                "--out", str(prof), "--card", str(card)],
                               capture_output=True, text=True, encoding="utf-8",
                               errors="replace")
            learned = r.returncode == 0 and prof.is_file() and card.is_file()
            data = json.loads(prof.read_text(encoding="utf-8")) if prof.is_file() else {}
            has = all(k in data.get("sections", {}) for k in ("四_实验设计方案", "六_实验小结"))
            r2 = subprocess.run([sys.executable, str(script), "--check", str(out),
                                 "--profile", str(prof)],
                                capture_output=True, text=True, encoding="utf-8",
                                errors="replace")
            ok = "style_match=1.00 PASS" in r2.stdout
            return (learned, has, ok)
        record("阶段48 文风档案",
               "learn 写出 profile + card（含四/六两节）；对同一份报告 check 的 style_match=1.00 PASS",
               "(True, True, True)", s48)

        # 阶段 49：相似度审计 --corpus（1.3.32）。
        def s49():
            import subprocess
            sub = tmp / "s49"
            sub.mkdir(exist_ok=True)
            a = sub / "a.docx"
            B.build(EXAMPLE, a, BASE)
            shutil.copyfile(a, sub / "b.docx")   # 100% 相同
            script = ROOT / "scripts" / "anti_similarity.py"
            r = subprocess.run([sys.executable, str(script), "--corpus", str(sub)],
                               capture_output=True, text=True, encoding="utf-8",
                               errors="replace")
            hit = "max=100.00%" in r.stdout and "FAIL" in r.stdout
            rc = r.returncode == 1
            return (hit, rc)
        record("阶段49 相似度审计",
               "同一份报告的副本放进 corpus：须报 max=100.00% 且判定 FAIL、退出码 1",
               "(True, True)", s49)

        # v1.4.1 的原文装配测试数据：全部是作者已写好的完整句子，不含模板选句。
        clean_exp = {
            "name": "实验一",
            "design": "本实验用三元组顺序表保存稀疏矩阵，只记录非零元素的行号、列号和值。",
            "structure_code": "typedef struct{\n    int row,col,val;\n}Triple;\ntypedef struct{\n    Triple data[MAXSIZE];\n    int mu,nu,tu;\n}TSMatrix;",
            "functions": [
                "CreateMatrix：按行优先扫描二维数组；元素不为 0 时写入 data[tu]，然后执行 tu++。",
                "PrintTSMatrix：输出 mu、nu、tu，再逐项输出三元组的 row、col、val。",
            ],
            "procedure": [
                "定义 Triple、TSMatrix 和 MAXSIZE。",
                "编写 CreateMatrix。",
                "编写 PrintTSMatrix。",
                "用一个 4×4 矩阵调用两个函数。",
                "对照输入矩阵核对三元组。",
            ],
            "flow": "定义结构体 → 编写建表函数 → 编写输出函数 → 调用并核对结果。",
        }
        clean_draft = {
            "四_实验设计方案": [clean_exp],
            "六_实验小结": {
                "收获": "学会用三元组顺序表存储非零元素，并分清了 data 下标与 row、col 编号的差别。",
                "心得体会": "CreateMatrix 的循环按行优先扫描，PrintTSMatrix 用 tu 作为循环上界。",
                "注意事项": "data 下标从 0 开始，row、col 从 1 开始，tu 要与非零元个数一致。",
                "存在问题及解决办法": "本次实验未记录到需要单独说明的问题。",
                "建议": "可以补一组全零矩阵，检查 tu 是否为 0。",
            },
        }

        # 阶段 50：原文装配（1.4.1）。只放标题和段落；函数说明与步骤自动编号。
        def s50():
            import subprocess
            script = ROOT / "scripts" / "compose_sections.py"
            dp = tmp / "s50_draft.json"
            dp.write_text(json.dumps(clean_draft, ensure_ascii=False), encoding="utf-8")
            op = tmp / "s50_sections.json"
            r = subprocess.run([sys.executable, str(script), "--draft", str(dp),
                                "--out", str(op)], capture_output=True, text=True,
                               encoding="utf-8", errors="replace")
            out = json.loads(op.read_text(encoding="utf-8")) if op.is_file() else {}
            four = out.get("四_实验设计方案", "")
            six = out.get("六_实验小结", "")
            lines = four.splitlines()
            numbered_functions = ["%d. %s" % (i, x) for i, x in enumerate(clean_exp["functions"], 1)]
            numbered_procedure = ["%d. %s" % (i, x) for i, x in enumerate(clean_exp["procedure"], 1)]
            exact = (clean_exp["structure_code"] in four
                     and all(x in lines for x in [clean_exp["design"], *numbered_functions,
                                                   *numbered_procedure, clean_exp["flow"]]))
            labels = all(("\n" + label + "：") in six for label in
                         ("收获", "心得体会", "注意事项", "存在问题及解决办法", "建议"))
            # 旧的 --facts 入口必须失败，不能悄悄退回句式库。
            old = subprocess.run([sys.executable, str(script), "--facts", str(dp)],
                                 capture_output=True, text=True, encoding="utf-8",
                                 errors="replace")
            return (r.returncode == 0, exact, labels, old.returncode != 0)
        record("阶段50 原文装配",
               "compose_sections 原样装配 design/structure_code/flow，为 functions 与 procedure 自动补 1..n 编号；六节带五个标签；旧 --facts 入口不再可用",
               "(True, True, True, True)", s50)

        # 阶段 51：文风门禁（1.4.1）。短而干净的正文应 PASS，不再因字数不足 FAIL。
        def s51():
            import subprocess
            sys.path.insert(0, str(ROOT / "scripts"))
            import compose_sections as C
            gate = ROOT / "scripts" / "standard_gate.py"
            good = dict(base_data)
            good.update(C.compose(clean_draft))
            gp = tmp / "s51_good.json"
            gp.write_text(json.dumps(good, ensure_ascii=False), encoding="utf-8")
            good_doc = tmp / "s51_good.docx"
            B.build(gp, good_doc, BASE)
            r = subprocess.run([sys.executable, str(gate), str(good_doc)],
                               capture_output=True, text=True, encoding="utf-8",
                               errors="replace")
            good_ok = (r.returncode == 0
                       and "standard_gate=PASS rules=8 failed=0" in r.stdout
                       and "[info] 字数" in r.stdout)
            bad = json.loads(json.dumps(good, ensure_ascii=False))
            bad["六_实验小结"] += "\n综上所述，本实验意义重大。"
            bp = tmp / "s51_bad.json"
            bp.write_text(json.dumps(bad, ensure_ascii=False), encoding="utf-8")
            bad_doc = tmp / "s51_bad.docx"
            B.build(bp, bad_doc, BASE)
            rb = subprocess.run([sys.executable, str(gate), str(bad_doc)],
                                capture_output=True, text=True, encoding="utf-8",
                                errors="replace")
            return (good_ok, rb.returncode == 1 and "[FAIL] R3" in rb.stdout)
        record("阶段51 文风硬门禁",
               "短篇干净正文在 1.4.1 门禁下 PASS（字数只打 info）；追加「综上所述」须 FAIL R3 且退出码 1",
               "(True, True)", s51)

        # 阶段 52：多个子实验的原文分块、步骤逐行、flow 原样保留。
        def s52():
            sys.path.insert(0, str(ROOT / "scripts"))
            import compose_sections as C
            two = json.loads(json.dumps(clean_draft, ensure_ascii=False))
            second = json.loads(json.dumps(clean_exp, ensure_ascii=False))
            second["name"] = "实验二"
            second["design"] = "本实验用三列循环计算矩阵乘法，结果只保存非零项。"
            second["functions"] = ["MultTSMatrix：三层循环累加 a 的第 i 行与 b 的第 j 列。"]
            second["procedure"] = ["定义结果三元组。", "逐位置累加。", "写入非零项。"]
            second["flow"] = "定义结构体 → 三重循环 → 写入非零项 → 核对结果。"
            two["四_实验设计方案"].append(second)
            out = C.compose(two)["四_实验设计方案"]
            lines = out.splitlines()
            blocks = out.count("1. 设计思想") == 2 and "\n实验二\n" in out
            numbered_steps = ["%d. %s" % (i, x) for i, x in enumerate(second["procedure"], 1)]
            steps_exact = all(x in lines for x in numbered_steps)
            flow_exact = second["flow"] in lines
            no_bare_lines = not any(line in second["procedure"] for line in lines)
            return (blocks, steps_exact, flow_exact, no_bare_lines)
        record("阶段52 多实验分块与原文保真",
               "两个实验各有一套四节；procedure 按 1..n 编号、每条独占一行；flow 原样出现",
               "(True, True, True, True)", s52)

        # 阶段 53：装配器拒绝旧的“多说法数组”和缺键，不把 list repr 写进正文。
        def s53():
            sys.path.insert(0, str(ROOT / "scripts"))
            import compose_sections as C

            def fails(mutator):
                d = json.loads(json.dumps(clean_draft, ensure_ascii=False))
                mutator(d)
                try:
                    C.compose(d)
                except ValueError:
                    return True
                return False

            nested = fails(lambda d: d["四_实验设计方案"][0].update(
                {"functions": [["CreateMatrix：甲"], ["CreateMatrix：乙"]]}))
            missing = fails(lambda d: d["四_实验设计方案"][0].pop("design"))
            list_code = fails(lambda d: d["四_实验设计方案"][0].update(
                {"structure_code": ["typedef int A;", "typedef int B;"]}))
            return (nested, missing, list_code)
        record("阶段53 装配器拒绝嵌套说法/缺键",
               "functions 为嵌套数组、structure_code 为数组、缺 design 均须抛 ValueError，不静默取随机项",
               "(True, True, True)", s53)

        # 阶段 54：空话、超长句、重复句、实验步骤缺编号、算法描述缺编号分别触发 R3/R5/R6/R7/R8。
        def s54():
            import subprocess
            sys.path.insert(0, str(ROOT / "scripts"))
            import compose_sections as C
            gate = ROOT / "scripts" / "standard_gate.py"
            base = dict(base_data)
            base.update(C.compose(clean_draft))

            def runs_bad(mutator, rule):
                d = json.loads(json.dumps(base, ensure_ascii=False))
                mutator(d)
                dp = tmp / ("s54_%s.json" % rule)
                dp.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
                dp_doc = tmp / ("s54_%s.docx" % rule)
                B.build(dp, dp_doc, BASE)
                r = subprocess.run([sys.executable, str(gate), str(dp_doc)],
                                   capture_output=True, text=True, encoding="utf-8",
                                   errors="replace")
                return r.returncode == 1 and ("[FAIL] " + rule) in r.stdout

            cliché = runs_bad(lambda d: d.__setitem__(
                "四_实验设计方案", d["四_实验设计方案"] + "\n本次实现不仅节省空间，而且便于输出。"), "R3")
            long_sent = runs_bad(lambda d: d.__setitem__(
                "四_实验设计方案", d["四_实验设计方案"] + "\n" + "这是一条用于测试句长上限的很长句子" + "内容" * 60 + "。"), "R5")
            dup_text = "这一句在第四节和第六节中完全相同，用来检查重复句门禁。"
            dup = runs_bad(lambda d: (d.__setitem__("四_实验设计方案", d["四_实验设计方案"] + "\n" + dup_text),
                                       d.__setitem__("六_实验小结", d["六_实验小结"] + "\n" + dup_text)), "R6")
            no_step_no = runs_bad(lambda d: d.__setitem__(
                "四_实验设计方案", d["四_实验设计方案"].replace(
                    "1. 定义 Triple、TSMatrix 和 MAXSIZE。", "定义 Triple、TSMatrix 和 MAXSIZE。")), "R7")
            no_algo_no = runs_bad(lambda d: d.__setitem__(
                "四_实验设计方案", d["四_实验设计方案"].replace(
                    "1. CreateMatrix：", "CreateMatrix：", 1)), "R8")
            return (cliché, long_sent, dup, no_step_no, no_algo_no)
        record("阶段54 文风与编号门禁",
               "「不仅……而且……」触发 R3；超过 100 字触发 R5；重复整句触发 R6；实验步骤缺编号触发 R7；算法描述缺编号触发 R8",
               "(True, True, True, True, True)", s54)

        # 阶段 55：仓库自带的示例正文是新写法的完整样例，须通过新门禁；旧句式库文件已移除。
        def s55():
            import subprocess
            gate = ROOT / "scripts" / "standard_gate.py"
            out = tmp / "s55_example.docx"
            B.build(EXAMPLE, out, BASE)
            r = subprocess.run([sys.executable, str(gate), str(out)],
                               capture_output=True, text=True, encoding="utf-8",
                               errors="replace")
            example_ok = r.returncode == 0 and "standard_gate=PASS rules=8 failed=0" in r.stdout
            removed = (not (ROOT / "references" / "phrasebook.json").exists()
                       and not (ROOT / "scripts" / "render_sections.py").exists())
            added = ((ROOT / "scripts" / "compose_sections.py").is_file()
                     and (ROOT / "references" / "style-lexicon.json").is_file())
            guide = (ROOT / "references" / "writing-guide.md").read_text(encoding="utf-8")
            no_stale = all(x not in guide for x in ("变体 A", "150–250 字", "小结约 1500 字"))
            return (example_ok, removed, added, no_stale)
        record("阶段55 示例与旧句式库清理",
               "assets/example_data.json 生成的报告通过 rules=8；phrasebook/render_sections 已移除；指南无旧变体/凑字规定",
               "(True, True, True, True)", s55)

        lines = [
            "# 五十五阶段坏样本覆盖表",
            "",
            "每次修改脚本或基底后重跑 `python tests/run_checks.py`。",
            "",
            "| 检查路径 | 专属坏样本 | 预期 | 实测证据 | 结果 |",
            "|---|---|---|---|---|",
        ]
        for name, sample, expected, evidence, status in RESULTS:
            lines.append(f"| {name} | {sample} | {expected} | {evidence} | {status} |")
        lines += ["", "## 说明", "",
                  "- 覆盖表按路径记录实测证据，不用通过率计数代替证据。",
                  "- 阶段 1/2/5/7/8 同时校验表格结构 `tables=3 rows=[9, 2, 1]`。",
                  "- 阶段 7 校验 6 种 GB/T 1526 符号生成的 VML 绘图、SVG well-formed 与 DOT 正交规则；",
                  "  并断言「结束」与判断框同 x（居中下方）、VML 内无多余「流程图」标题。",
                  "- 阶段 8 逐字节比对非正文部件，落实「保留封面/页眉页脚/样式，只替换正文」；",
                  "  连续嵌入两次只保留 1 个 VML group（幂等）。",
                  "- 阶段 9 校验正文排版（中文宋体 / 西文 TNR / 五号 21 半点 / 固定 20 磅 400 twips /",
                  "  段前后 0 行）；坏样本故意破坏后必须 FAIL，就地修复后 PASS，",
                  "  `--no-typography` 产物保持样本原样（预期不合规）。",
                  "- 阶段 10 校验 XML 1.0 非法控制字符（\\x0b / \\x0c / \\x00）在写入 <w:t> 前被清洗，",
                  "  且落盘前自校验保证 document.xml 可解析；杜绝「zip 完好但 Word 报文档损坏」的静默缺陷。",
                  "- 阶段 11 校验 DOT 是合法 digraph（图声明、大括号配对、label 内无裸换行）；",
                  "  引号 / 反斜杠 / 真实换行统一转义，依据 Graphviz lang.html 与 graphviz / pydot 官方实现。",
                  "- 阶段 12 校验 --out 与 --base 同路径时抛 ValueError，且基底副本字节不变。",
                  "- 阶段 13 校验就地覆写走同目录临时文件 + os.replace；写入失败时目标文件完好、zip 可解析。",
                  "- 阶段 14 校验无效 --flowchart-cell 抛 ValueError 并列出合法选项，不静默回退默认格。",
                  "- 阶段 15 校验 --table/--row/--tc 必须三者齐全，单给时抛 ValueError 而非 TypeError。",
                  "- 阶段 16 校验正文含 {{学生姓名}} 字面量时 verify() 仍执行排版检查（PASS），",
                  "  而 20 格全占位符的基底仍 SKIP；判据基于字段单元格结构，非全文字符串包含。",
                  "- 阶段 17 校验所有边均为正交折线：显式 rule=down 且两端 x 不同时退化为 ortho_hv，",
                  "  同 x 仍保留直线，side_right / side_left 同族斜线亦被拆成 H-V 拐点；",
                  "  判据依据 Graphviz `splines=ortho` 的 axis-aligned segments 定义。",
                  "- 阶段 18 校验 verify() 比对除 word/document.xml 外的全部 25/26 个 zip 条目；",
                  "  篡改 docProps/custom.xml（旧 13 项白名单外）必须报 CHANGED 并列出差异部件。",
                  "- 阶段 19 校验「sys.path 不含 scripts/」的干净子解释器按文件路径加载 build_report 后",
                  "  仍能 build + 嵌入流程图；依据 CPython importlib「Importing a source file directly」配方。",
                  "- 阶段 20 校验末道去 AI 痕迹：`·` / emoji / 弯引号 / NBSP / 成对 `**加粗**` 被清除，",
                  "  C++ 指针声明（`int **p;`）与代码字面量原样保留，箭头属 strict 组默认保留、",
                  "  `--strict` 才清；无命中不重写（字节不变）、可幂等、`verify` 报 `deai_residual=CLEAN`。",
                  "  实现借鉴 clean-text 的可组合 fixer / exceptions 保护、ftfy 的定向 Unicode 修复，",
                  "  不使用会改变含义的 NFKC；措辞类套路不自动改写，避免破坏技术表述。",
                  "- 阶段 21 校验连接点与回环路由：`connector` 在 SVG 是 `<circle>`、在 VML 是 `<v:oval>`，",
                  "  空 `text` 不生成空 textbox（1.3.1 前掉进 rect 分支变成「不明原因的方框」）；",
                  "  `right_loop_top` 沿外侧通道上行后从目标正上方进入，折线不穿框。",
                  "- 阶段 25 校验 embed_png 写出的 rels 与 [Content_Types].xml 是无前缀标准格式，",
                  "  且每个 r:embed 都能在 rels 里命中（1.3.9 的「图片显示空框」回归）。",
                  "- 阶段 26 校验首行契约：正文首行不等于模板标题时 build 抛 ValueError；",
                  "  用 --allow-title-mismatch 破例后 verify 仍报 section_titles=FAIL 并返回 False，",
                  "  同时正常数据的 verdict=PASS，防止「一律 FAIL」的假修复。",
                  "- 阶段 27 校验 `make_report.py` 一条命令出成品：填表 → 出 PNG → 嵌附录 → 校验，",
                  "  退出码 0、`report_figures/` 有 PNG、附录 inline 图数增加、`verdict=PASS`。",
                  "- 阶段 28 校验 `embed_png` 走原子写：坏 PNG 抛错且目标字节不变；`--backup` 留 `.bak`；",
                  "  成功嵌图只新增一个 `word/media` 条目（1.3.13 起它不再直接覆盖 zip）。",
                  "- 阶段 29 校验 `flowchart.py --svg --max-height`：只缩 `width`/`height`，`viewBox` 不变，",
                  "  超过限制时按比例缩小、未超过时保持原尺寸（A4 收尺寸不再手改 SVG）。",
                  "- 阶段 30 校验 `diversify.py --text data.json`：只改 6 个正文键的正文行，"
                  "每节首行标题逐字保留，替换后 JSON 仍可解析。",
                  "- 阶段 31 校验 `--allow-title-mismatch` 同时作用于 build 与 verify："
                  "不带开关时 section_titles=FAIL 并返回 False，带开关时 SKIP 且 verdict=PASS。",
                  "- 阶段 32 校验嵌图命名空间与绘图 ID：必须是 `<pic:pic>`（不是 `a:pic`），"
                  "`wp:docPr` / `pic:cNvPr` 的 id 全文档唯一（1.3.16 之前的两个隐患）。",
                  "- 阶段 33 校验 `--inspect` 能列出表格行列与内置 key 映射；`content_coverage`"
                  " 在正文齐全时 PASS、缺维度时 WARN，且 WARN 不影响 verdict（advisory）。",
                  "- 阶段 34 校验 `--validate`（不依赖基底的独立结构校验）与 `--unpack/--pack` 往返："
                  "把 `pic:pic` 改成 `a:pic` 必须被报出，往返后仍是 `[9,2,1]` 且 validate 通过。",
                  "- 阶段 35 校验正文不加粗（b=0）与标题段段前/段后为 0：破坏成加粗 + 自动间距后"
                  " `check_typography` 必须 FAIL，`apply_typography` 后 PASS。",
                  "- 阶段 36 校验 `--fix-namespace`：把 `pic:*` 改回 `a:*` 的旧文件 validate 必须报错，"
                  "修复后 `retagged = 图片数×6` 且 validate 通过（用于救 1.3.15 及更早的产物）。",
                  "- 阶段 50 校验 v1.4.1 原文装配：只放标题与作者原句，函数说明与步骤自动编号；"
                  "旧 `--facts` 入口不再可用。",
                  "- 阶段 51 校验新门禁：短而具体的正文 PASS，字数只打印 `[info]`；"
                  "塞入「综上所述」FAIL R3。",
                  "- 阶段 52 校验多实验分块、步骤逐行从 1 连续编号、flow 原样保留。",
                  "- 阶段 53 校验装配器拒绝旧的嵌套说法数组、数组 structure_code 与缺键。",
                  "- 阶段 54 校验空话模板句、超过 100 字的句子、跨节重复整句分别触发 R3/R5/R6；"
                  "实验步骤、算法描述缺编号分别触发 R7/R8。",
                  "- 阶段 55 校验仓库示例正文通过 rules=8，旧的 phrasebook/render_sections 与凑字规定已清除。",
                  "- 未验证项：VML 在 Word / WPS 中的目视渲染（本机无 Word COM 通道），",
                  "  需要 100% 保真时用 `--svg` 交用户手动插入。", ""]
        table = "\n".join(lines)
        print(table)
        if args.no_write_coverage:
            print("\n[skip] --no-write-coverage：未覆写 tests/coverage.md")
        else:
            try:
                (HERE / "coverage.md").write_text(table + "\n", encoding="utf-8")
            except OSError as exc:
                # 只读安装（asar / 系统级目录）下不应让回归本身失败
                print("\n[warning] 无法写 tests/coverage.md（%s）；已跳过，"
                      "需要时用 --no-write-coverage 显式关闭。" % exc)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()
