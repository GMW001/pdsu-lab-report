#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""实验报告标准硬门禁：不合格就 FAIL（退出码 1）。

此前 `content_coverage` 只是 WARN，AI 腔词表也不存在。这里把它们变成必须过的关：

  R1 四节四维度  设计思想 / 算法描述 / 实验步骤 / 开发流程 一个都不能少
  R2 六节五维度  收获 / 心得 / 注意 / 问题 / 建议 至少 2 个
  R3 AI 腔词表   「综上所述」「值得注意的是」等，命中即 FAIL
  R4 符号         `·`、emoji、`**` 等 AI 排版符号不得残留
  R5 句长        最长句 > --max-sentence（默认 150 字）判 FAIL
  R6 字数        四节正文 < 1200 字或六节 < 400 字判 FAIL（--min-four/--min-six 可调）

用法::

    python standard_gate.py report.docx
    python standard_gate.py report.docx --max-sentence 100 --min-four 250
"""
import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_report as B  # noqa: E402

AI_TELLS = (
    "综上所述", "总而言之", "值得注意的是", "值得一提的是", "毫无疑问", "毋庸置疑",
    "不言而喻", "显而易见", "众所周知", "不容忽视", "举足轻重", "深远影响",
    "至关重要", "全方位", "有机融合", "赋能", "助力", "深入探讨", "不可或缺",
    "与此同时", "由此可见", "大幅提升", "全面提升", "在当今", "日益增长",
    "具有重要的理论意义", "具有重要的现实意义",
)
EMOJI_RE = re.compile("[\U0001F000-\U0001FAFF\u2600-\u27ff\u2b00-\u2bff\ufe0f]")

FOUR_SLOTS = ("设计思想", "算法描述", "实验步骤", "开发流程")
SIX_SLOTS = ("收获", "心得", "注意", "问题", "建议")


def section_body(root, key):
    """Paragraphs of a section cell without its title line."""
    for t, r, c, k in B.FIELDS:
        if k == key:
            cell = B.get_cell(root, t, r, c)
            break
    else:
        return ""
    paras = ["".join(x.text or "" for x in p.iter(B.W + "t")).strip()
             for p in cell.findall(B.W + "p")]
    paras = [p for p in paras if p]
    return "\n".join(paras[1:] if paras else [])


def _sentences(text):
    return [s.strip() for s in re.split(r"[。！？!?；;]+", text) if s.strip()]


def run_gate(docx_path, max_sentence=150, min_four=1200, min_six=400, verbose=True):
    root = B.read_xml(docx_path)
    four = section_body(root, "四_实验设计方案")
    six = section_body(root, "六_实验小结")
    results = []  # (ok, name, detail)

    missing4 = [w for w in FOUR_SLOTS if w not in four]
    results.append((not missing4, "R1 四节四维度",
                    "全部命中" if not missing4 else "缺 " + "、".join(missing4)))

    hit6 = [w for w in SIX_SLOTS if w in six]
    results.append((len(hit6) >= 2, "R2 六节五维度",
                    "命中 %d/5：%s" % (len(hit6), "、".join(hit6) or "无")))

    hits = [w for w in AI_TELLS if w in four or w in six]
    results.append((not hits, "R3 AI 腔词表",
                    "无" if not hits else "命中 " + "、".join(hits)))

    bad_symbols = []
    for label, text in (("四", four), ("六", six)):
        if "·" in text:
            bad_symbols.append("%s节有 ·" % label)
        if "**" in text:
            bad_symbols.append("%s节有 **" % label)
        if EMOJI_RE.search(text):
            bad_symbols.append("%s节有 emoji" % label)
    results.append((not bad_symbols, "R4 符号残留",
                    "无" if not bad_symbols else "；".join(bad_symbols)))

    longest, longest_sent = 0, ""
    for text in (four, six):
        for s in _sentences(text):
            if len(s) > longest:
                longest, longest_sent = len(s), s
    results.append((longest <= max_sentence, "R5 句长",
                    "最长 %d 字 ≤ %d" % (longest, max_sentence) if longest <= max_sentence
                    else "最长 %d 字 > %d：%s…" % (longest, max_sentence, longest_sent[:40])))

    ok_len = len(four) >= min_four and len(six) >= min_six
    results.append((ok_len, "R6 字数",
                    "四 %d / 六 %d 字" % (len(four), len(six))))

    failed = [r for r in results if not r[0]]
    if verbose:
        print("standard_gate=%s rules=%d failed=%d"
              % ("PASS" if not failed else "FAIL", len(results), len(failed)))
        for ok, name, detail in results:
            print("  [%s] %s: %s" % ("PASS" if ok else "FAIL", name, detail))
    return not failed


def main(argv=None):
    ap = argparse.ArgumentParser(description="实验报告标准硬门禁")
    ap.add_argument("docx")
    ap.add_argument("--max-sentence", type=int, default=150)
    ap.add_argument("--min-four", type=int, default=1200)
    ap.add_argument("--min-six", type=int, default=400)
    args = ap.parse_args(argv)
    ok = run_gate(args.docx, args.max_sentence, args.min_four, args.min_six)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
