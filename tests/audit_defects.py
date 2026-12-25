#!/usr/bin/env python3
"""Read-only defect reproduction / post-fix acceptance for dsa-lab-report 1.2.2.

Prints one evidence line per known issue in KNOWN_ISSUES.md. All writes go to a
temporary directory; NO product file (especially assets/report_base.docx) is
ever modified. Safe to run before and after a fix as an acceptance checklist;
as of 1.2.2 all eleven confirmed defects report 已修复/变化 (0 remaining).

Usage:  python tests/audit_defects.py
"""

import json
import re
import shutil
import sys
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(HERE))
import build_report as B  # noqa: E402
import flowchart as F  # noqa: E402
import support  # noqa: E402

BASE = ROOT / "assets" / "report_base.docx"
EXAMPLE = ROOT / "assets" / "example_data.json"
FLOW_SPEC = ROOT / "assets" / "flowchart_example.json"
VML = "{urn:schemas-microsoft-com:vml}"
LINES = []


def say(code, verdict, evidence):
    LINES.append("| %s | %s | %s |" % (code, verdict, evidence.replace("|", "\\|")[:230]))


def fresh_data():
    return json.loads(EXAMPLE.read_text(encoding="utf-8-sig"))


def spec():
    return json.loads(FLOW_SPEC.read_text(encoding="utf-8-sig"))


def main():
    tmp = support.make_tmp("dsa-defect-audit-")
    try:
        # D-01 silent invalid XML -------------------------------------------
        try:
            d = fresh_data()
            d["二_实验内容"] = ("实验内容（或实验原理、实验拓扑）\n"
                             "含垂直制表符 \x0b 的代码行")
            p = tmp / "d01.json"
            p.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
            out = tmp / "d01.docx"
            err = None
            try:
                B.build(p, out, BASE)
            except Exception as exc:
                err = "%s: %s" % (type(exc).__name__, exc)
            if out.exists():
                z = zipfile.ZipFile(out)
                zip_ok = z.testzip() is None
                try:
                    ET.fromstring(z.read("word/document.xml"))
                    xml_ok = True
                except Exception as exc:
                    xml_ok = False
                    parse_err = type(exc).__name__
                say("D-01", "确认缺陷" if err is None and zip_ok and not xml_ok else "已修复/变化",
                    "build() 异常=%s；zip容器完好=%s；XML可解析=%s%s" %
                    (err, zip_ok, xml_ok, "" if xml_ok else " (%s)" % parse_err))
            else:
                say("D-01", "已修复/变化", "未产出文件，err=%s" % err)
        except Exception as exc:
            say("D-01", "审计异常", "%s: %s" % (type(exc).__name__, exc))

        # D-02 invalid DOT ---------------------------------------------------
        try:
            s = F.norm_spec(spec())
            dot = F.to_dot(s)
            braces = (dot.count("{"), dot.count("}"))
            body = [l for l in dot.splitlines() if l.strip() and not l.strip().startswith("//")]
            declared = bool(body) and bool(re.match(r"^\s*(strict\s+)?(di)?graph\b[^\[]*\{", body[0]))
            s2 = F.norm_spec({"nodes": [{"id": "a", "text": 'say "hi"\nnext', "shape": "process"}],
                              "edges": []})
            dot2 = F.to_dot(s2)
            # Allow escaped quotes inside the label; a real (unescaped) newline
            # inside a quoted DOT label is a syntax error.
            labels = re.findall(r'label="((?:\\.|[^"\\])*)"', dot2, re.S)
            raw_newline_in_label = any("\n" in x for x in labels)
            bad = (braces[0] == 0 or not declared or raw_newline_in_label)
            say("D-02", "确认缺陷" if bad else "已修复/变化",
                "大括号 { %d / } %d；首语句是图声明=%s；label 含裸换行=%s" %
                (braces[0], braces[1], declared, raw_newline_in_label))
        except Exception as exc:
            say("D-02", "审计异常", "%s: %s" % (type(exc).__name__, exc))

        # D-03 out == base ---------------------------------------------------
        try:
            dup = tmp / "same.docx"
            shutil.copy2(BASE, dup)
            before = dup.stat().st_size
            try:
                B.build(EXAMPLE, dup, dup)
                res = "无异常"
            except Exception as exc:
                res = "%s: %s" % (type(exc).__name__, exc)
            say("D-03", "确认缺陷" if "BadZipFile" in res else "已修复/变化",
                "out==base -> %s；副本大小 %d -> %d" % (res, before, dup.stat().st_size))
            say("D-03b", "原件安全", "assets/report_base.docx 大小=%d（审计全程只读）" % BASE.stat().st_size)
        except Exception as exc:
            say("D-03", "审计异常", "%s: %s" % (type(exc).__name__, exc))

        # D-04 invalid cell silently falls back ------------------------------
        try:
            out = tmp / "d04.docx"
            B.build(EXAMPLE, out, BASE)
            F.embed(out, spec(), "不存在的章节名")
            root = B.read_xml(out)
            hit = [k for ti, ri, ci, k in B.FIELDS
                   if B.get_cell(root, ti, ri, ci).find(".//" + VML + "group") is not None]
            say("D-04", "确认缺陷" if hit == ["四_实验设计方案"] else "已修复/变化",
                "传入无效章节名未报错；group 落在 %s" % hit)
        except Exception as exc:
            say("D-04", "已修复/变化" if "ValueError" in str(type(exc)) else "审计异常",
                "%s: %s" % (type(exc).__name__, exc))

        # D-05 partial --table ----------------------------------------------
        try:
            out = tmp / "d05.docx"
            B.build(EXAMPLE, out, BASE)
            F.embed(out, spec(), "四_实验设计方案", table=1)
            say("D-05", "已修复/变化", "未抛异常")
        except Exception as exc:
            say("D-05", "确认缺陷" if isinstance(exc, TypeError) else "已修复/变化",
                "%s: %s" % (type(exc).__name__, exc))

        # D-06 verify() is_base false positive -------------------------------
        try:
            import contextlib
            import io
            d = fresh_data()
            d["附录"] = ("附录（包括作品、流程图、源程序及命令清单等）\n"
                        "示例模板字面量 {{学生姓名}} 不是占位符")
            p = tmp / "d06.json"
            p.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
            out = tmp / "d06.docx"
            B.build(p, out, BASE)
            real_ok = B.check_typography(B.read_xml(out))[0]
            # Behavioural check: call verify() and observe its verdict instead
            # of recomputing the old substring heuristic here.
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                B.verify(out)
            skipped = "typography=SKIP" in buf.getvalue()
            say("D-06", "确认缺陷" if (skipped and real_ok) else "已修复/变化",
                "正文字面量触发 verify 跳过=%s；实际排版合格=%s；verify 判定=%s" %
                (skipped, real_ok, "SKIP" if skipped else "PASS"))
        except Exception as exc:
            say("D-06", "审计异常", "%s: %s" % (type(exc).__name__, exc))

        # D-07 no atomic replace / backup (static) ---------------------------
        try:
            bsrc = (ROOT / "scripts" / "build_report.py").read_text(encoding="utf-8")
            fsrc = (ROOT / "scripts" / "flowchart.py").read_text(encoding="utf-8")
            esrc = (ROOT / "scripts" / "embed_png.py").read_text(encoding="utf-8")

            def seg(src, name):
                i = src.find("def " + name)
                return src[i:i + 1600]

            rw, emb = seg(bsrc, "rewrite_document_xml"), seg(fsrc, "embed")
            direct_w = ('ZipFile(docx_path, "w"' in emb
                        or 'ZipFile(docx_path, "w"' in rw)
            # The atomic commit may live in a helper outside the window, so
            # require every in-place writer to reach an atomic commit, then still
            # check the two older functions for a direct truncating write.
            # 1.3.13: embed_png.py is the third in-place writer and must go
            # through atomic_write_package() (it ADDS parts, which
            # atomic_replace_docx cannot do).
            has_atomic = (all(k in src for src in (bsrc, fsrc)
                              for k in ("os.replace", "atomic_replace_docx"))
                          and "atomic_write_package" in esrc)
            say("D-07", "确认缺陷" if (not has_atomic or direct_w) else "已修复/变化",
                "三脚本均走原子替换=%s；就地 ZipFile(path,'w')=%s" %
                (has_atomic, direct_w))
        except Exception as exc:
            say("D-07", "审计异常", "%s: %s" % (type(exc).__name__, exc))

        # D-08 hardcoded GOLDEN ---------------------------------------------
        try:
            t = (ROOT / "tests" / "run_checks.py").read_text(encoding="utf-8")
            hardcoded = re.search(r'^\s*GOLDEN\s*=\s*Path\(r?"([^"]+)"', t, re.M)
            has_resolver = "def resolve_golden" in t
            say("D-08", "确认缺陷" if (hardcoded and not has_resolver) else "已修复/变化",
                "模块级硬编码 GOLDEN=%s；动态查找 resolve_golden=%s" %
                (hardcoded.group(1) if hardcoded else "无", has_resolver))
        except Exception as exc:
            say("D-08", "审计异常", "%s: %s" % (type(exc).__name__, exc))

        # D-09 every edge segment must be axis-aligned ------------------------
        try:
            nodes = [
                {"id": "a", "text": "A", "shape": "process", "x": 100, "y": 50},
                {"id": "b", "text": "B", "shape": "process", "x": 300, "y": 150}]

            def axis_aligned(points):
                return all(abs(p[0] - q[0]) < 1e-6 or abs(p[1] - q[1]) < 1e-6
                           for p, q in zip(points, points[1:]))

            s = F.norm_spec({"nodes": nodes, "edges": [
                {"from": "a", "to": "b", "rule": "down"}]})
            r = F.route(s, s["edges"][0])
            pts = r["points"]
            diag = not axis_aligned(pts)
            # Same-family rules used to be diagonals too.
            side_bad = []
            for rule in ("side_right", "side_left"):
                sx = F.norm_spec({"nodes": nodes, "edges": [
                    {"from": "a", "to": "b", "rule": rule}]})
                side_bad.append(not axis_aligned(F.route(sx, sx["edges"][0])["points"]))
            say("D-09", "确认缺陷" if (diag or any(side_bad)) else "已修复/变化",
                "rule=%s；points=%s；含斜线段=%s；side_* 含斜线=%s" %
                (r["rule"], pts, diag, any(side_bad)))
        except Exception as exc:
            say("D-09", "审计异常", "%s: %s" % (type(exc).__name__, exc))

        # D-10 verify() must detect a tampered non-whitelisted part ----------
        try:
            import contextlib
            import io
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
            detected = "preserved=CHANGED" in vout and victim in vout
            clean = tmp / "d10_clean.docx"
            B.build(EXAMPLE, clean, BASE)
            buf2 = io.StringIO()
            with contextlib.redirect_stdout(buf2):
                B.verify(clean, base=BASE)
            m = re.search(r"parts=(\d+)/(\d+)", buf2.getvalue())
            cov = m.group(0) if m else "?"
            say("D-10", "已修复/变化" if detected else "确认缺陷",
                "篡改 %s -> verify 报 CHANGED=%s；干净产物覆盖 %s" %
                (victim, detected, cov))
        except Exception as exc:
            say("D-10", "审计异常", "%s: %s" % (type(exc).__name__, exc))

        # D-11 clean-interpreter behavioural check ----------------------------
        try:
            import ast
            import subprocess
            bsrc = (ROOT / "scripts" / "build_report.py").read_text(encoding="utf-8")
            tree = ast.parse(bsrc)
            fn = next((n for n in tree.body
                       if isinstance(n, ast.FunctionDef) and n.name == "build"), None)
            bare = False
            if fn is not None:
                for node in ast.walk(fn):
                    if isinstance(node, ast.Import):
                        bare |= any(a.name == "flowchart" for a in node.names)
                    elif isinstance(node, ast.ImportFrom):
                        bare |= (node.module or "").startswith("flowchart")
            # Behavioural: load build_report.py by file path in a FRESH
            # interpreter whose sys.path explicitly excludes scripts/, then
            # build with a flowchart. A bare `import flowchart` would fail here.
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
                 str(out.resolve()), str(BASE.resolve()), str(FLOW_SPEC.resolve())],
                cwd=str(tmp), capture_output=True, text=True, encoding="utf-8")
            ok = r.returncode == 0 and "EMBED_OK" in r.stdout
            tail = (r.stderr.strip().splitlines() or [""])[-1][:80]
            say("D-11", "已修复/变化" if (ok and not bare) else "确认缺陷",
                "干净解释器(sys.path 无 scripts/)build+embed 成功=%s；"
                "build() 内裸 import=%s；stderr 末行=%s" % (ok, bare, tail))
        except Exception as exc:
            say("D-11", "审计异常", "%s: %s" % (type(exc).__name__, exc))

        # D-12 first-line-heading contract (runtime check added in 1.3.12) ---
        try:
            import contextlib
            import io
            d = fresh_data()
            d["四_实验设计方案"] = "四、实验设计方案\n这是错的标题"
            p = tmp / "d12.json"
            p.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
            escaped = tmp / "d12.docx"
            rejected = "未拒绝"
            try:
                B.build(p, escaped, BASE)
            except ValueError as exc:
                rejected = "ValueError: " + str(exc).splitlines()[0]
            # 允许绕过时仍要能被 verify 抓出来（否则等于换个地方静默）
            B.build(p, escaped, BASE, allow_title_mismatch=True)
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                verdict_ok = B.verify(escaped, base=BASE)
            vout = buf.getvalue()
            fixed = (rejected.startswith("ValueError") and not verdict_ok
                     and "section_titles=FAIL" in vout)
            say("D-12", "已修复/变化" if fixed else "确认缺陷",
                "首行不符 -> %s；破例产物 verify 判定=%s，报 section_titles=FAIL=%s"
                % (rejected.split(":")[0] if rejected != "未拒绝" else rejected,
                   "PASS" if verdict_ok else "FAIL",
                   "section_titles=FAIL" in vout))
        except Exception as exc:
            say("D-12", "审计异常", "%s: %s" % (type(exc).__name__, exc))

        # Excluded: mc:Ignorable ---------------------------------------------
        try:
            raw = zipfile.ZipFile(BASE).read("word/document.xml").decode("utf-8")
            head = raw[:raw.find(">") + 1]
            say("已排除-1", "非缺陷", "基底根元素含 mc:Ignorable=%s" %
                bool(re.search(r"mc:Ignorable=", head)))
        except Exception as exc:
            say("已排除-1", "审计异常", "%s: %s" % (type(exc).__name__, exc))

        # Excluded: header paragraph unchanged -------------------------------
        try:
            out = tmp / "excl.docx"
            B.build(EXAMPLE, out, BASE)
            root = B.read_xml(out)
            h = B.get_cell(root, 1, 1, 2).find(B.W + "p")
            jc = h.find(B.W + "pPr").find(B.W + "jc")
            sz = h.find(B.W + "r").find(B.W + "rPr").find(B.W + "sz")
            jcv = jc.get(B.W + "val") if jc is not None else None
            szv = sz.get(B.W + "val") if sz is not None else None
            say("已排除-2", "非缺陷", "表头段保持样本原样 jc=%s sz=%s" % (jcv, szv))
        except Exception as exc:
            say("已排除-2", "审计异常", "%s: %s" % (type(exc).__name__, exc))

        # D-13 appendix unit splitting with suffixed headings (1.3.30) ---------
        try:
            sample = "\n".join([
                "七、附录（包括作品、流程图、源程序及命令清单等）",
                "实验一 带权图（graph.cpp）：",
                "#include <stdio.h>",
                "int main(){return 0;}",
                "实验二 遍历（bfs.cpp）：",
                "#include <stdio.h>",
                "int main(){return 0;}",
            ])
            units = B.split_code_units(sample)
            ok = len(units) == 2 and all(u.startswith("#include") for u in units)
            say("D-13", "已修复/变化" if ok else "确认缺陷",
                "带后缀标题（实验一 描述（x.cpp））切出 %d 段；首段起始 %r"
                % (len(units),
                   units[0].splitlines()[0][:24] if units else ""))
        except Exception as exc:
            say("D-13", "审计异常", "%s: %s" % (type(exc).__name__, exc))

        print("# 缺陷复现证据（dsa-lab-report 1.3.12）")
        print()
        print("只读审计；所有输出位于临时目录，产品文件未改动。")
        print()
        print("| 编号 | 判定 | 证据 |")
        print("|---|---|---|")
        print("\n".join(LINES))
        print()
        confirmed = sum(1 for l in LINES if "确认缺陷" in l)
        print("确认缺陷 %d 项；详见 KNOWN_ISSUES.md。" % confirmed)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()
