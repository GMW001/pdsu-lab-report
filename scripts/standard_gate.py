#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""实验报告标准硬门禁：不合格就 FAIL（退出码 1）。

此前 `content_coverage` 只是 WARN，AI 腔词表也不存在。这里把它们变成必须过的关：

  R1 四节四维度  设计思想 / 算法描述 / 实验步骤 / 开发流程 一个都不能少
  R2 六节五维度  收获 / 心得 / 注意 / 问题 / 建议 至少 2 个
  R3 AI 腔词表   「综上所述」「值得注意的是」等，命中即 FAIL
  R4 符号         `·`、emoji、`**` 等 AI 排版符号不得残留
  R5 句长        最长句 > --max-sentence（默认 150 字）判 FAIL
  R6 字数        四节正文 < 1200 字或六节 < 1000 字判 FAIL（--min-four/--min-six 可调）
  R7 设计思想    每个实验 150–250 字
  R8 实验步骤    每个实验 6–8 条
  R9 步骤不编号  实验步骤每行不得带 1. / （1） 之类编号
  R10 算法不编号 算法描述条目不得编号，且须有「存储结构定义：」与 typedef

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
    # 按行（段落）先拆，再拆句号——编号步骤每条独立成行时不能算成一句长句
    out = []
    for line in text.splitlines():
        out.extend(s.strip() for s in re.split(r"[。！？!?；;]+", line) if s.strip())
    return out


def _four_parts(text):
    """Return the bodies of 设计思想 / 实验步骤 for every experiment block."""
    designs = re.findall(r"1\.\s*设计思想\s*\n(.*?)(?=\n\s*2\.\s*算法描述)", text, re.S)
    steps = re.findall(r"3\.\s*实验步骤\s*\n(.*?)(?=\n\s*4\.\s*开发流程)", text, re.S)
    return designs, steps


def _four_algos(text):
    return re.findall(r"2\.\s*算法描述\s*\n(.*?)(?=\n\s*3\.\s*实验步骤)", text, re.S)


NUM_ITEM = re.compile(r"^\s*(?:\d+\s*[.、]|[（(]\s*\d+\s*[)）])")


def run_gate(docx_path, max_sentence=150, min_four=1200, min_six=1000,
             min_design=150, max_design=250, min_steps=6, max_steps=8, verbose=True):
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

    designs, steps = _four_parts(four)
    bad_design = [len(re.sub(r"\s", "", x)) for x in designs
                  if not (min_design <= len(re.sub(r"\s", "", x)) <= max_design)]
    results.append((bool(designs) and not bad_design, "R7 设计思想字数",
                    "各实验 %s 字（要求 %d–%d）" % (
                        ", ".join(str(len(re.sub(r"\s", "", x))) for x in designs) or "未识别",
                        min_design, max_design)))
    counts = [len([l for l in x.splitlines() if l.strip()]) for x in steps]
    bad_steps = [c for c in counts if not (min_steps <= c <= max_steps)]
    results.append((bool(steps) and not bad_steps, "R8 实验步骤条数",
                    "各实验 %s 条（要求 %d–%d）" % (
                        ", ".join(str(c) for c in counts) or "未识别", min_steps, max_steps)))

    numbered_steps = [i + 1 for i, x in enumerate(steps)
                      if any(NUM_ITEM.match(l) for l in x.splitlines())]
    results.append((not numbered_steps, "R9 实验步骤不编号",
                    "一行一条、无编号" if not numbered_steps
                    else "第 %s 个实验的步骤带了编号" % ",".join(map(str, numbered_steps))))

    algos = _four_algos(four)
    numbered_algos = [i + 1 for i, x in enumerate(algos)
                      if any(NUM_ITEM.match(l) for l in x.splitlines())]
    has_struct = bool(algos) and all(
        ("存储结构定义：" in x or "存储结构：" in x) for x in algos)
    results.append((bool(algos) and not numbered_algos and has_struct,
                    "R10 算法描述不编号+存储结构",
                    "无编号、有存储结构" if (algos and not numbered_algos and has_struct)
                    else "编号=%s 存储结构=%s" % (numbered_algos or "无", has_struct)))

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
    ap.add_argument("--min-six", type=int, default=1000)
    ap.add_argument("--min-design", type=int, default=150)
    ap.add_argument("--max-design", type=int, default=250)
    ap.add_argument("--min-steps", type=int, default=6)
    ap.add_argument("--max-steps", type=int, default=8)
    args = ap.parse_args(argv)
    ok = run_gate(args.docx, args.max_sentence, args.min_four, args.min_six,
                  args.min_design, args.max_design, args.min_steps, args.max_steps)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
