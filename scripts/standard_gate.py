#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""实验报告文风与格式门禁（v1.4.1）。

门禁只检查能客观判定的东西，不用字数、段长或步骤条数逼作者凑内容。

  R1 四节四维度  设计思想 / 算法描述 / 实验步骤 / 开发流程
  R2 六节五标签  收获 / 心得体会 / 注意事项 / 存在问题及解决办法 / 建议
  R3 空话套话    references/style-lexicon.json 中的字面词与模板句
  R4 符号         ·、emoji、** 等排版残留
  R5 句长         最长句 > --max-sentence（默认 100 字）判 FAIL
  R6 重复句       四、六两节中重复出现的整句（≥16 个非空白字符）
  R7 步骤编号     实验步骤逐条编号，序号从 1 连续到 n
  R8 算法编号     算法描述逐条编号，序号从 1 连续到 n，且有「存储结构定义：」与代码

字数、设计思想段长、步骤条数只在末尾作为 advisory 打印，供作者判断是否
过度展开或过于简略，不参与 PASS/FAIL。

用法::

    python standard_gate.py report.docx
    python standard_gate.py report.docx --max-sentence 120
"""
import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_report as B  # noqa: E402

LEXICON = Path(__file__).resolve().parent.parent / "references" / "style-lexicon.json"

# 兼容旧代码/文档对这个常量的引用；真正的检测词表在 style-lexicon.json 中扩展。
AI_TELLS = (
    "综上所述", "总而言之", "值得注意的是", "值得一提的是", "毫无疑问",
    "由此可见", "具有重要的理论意义", "具有重要的现实意义",
)

EMOJI_RE = re.compile("[\U0001F000-\U0001FAFF\u2600-\u27ff\u2b00-\u2bff\ufe0f]")

FOUR_SLOTS = ("设计思想", "算法描述", "实验步骤", "开发流程")
SIX_LABELS = ("收获：", "心得体会：", "注意事项：", "存在问题及解决办法：", "建议：")
CODE_HINTS = (";", "{", "}", "#include", "typedef", "int ", "return ", "cout", "cin",
              "for(", "for (", "while", "void ", "bool ", "MAXSIZE")


def _load_lexicon(path=None):
    data = json.loads(Path(path or LEXICON).read_text(encoding="utf-8-sig"))
    regexes = []
    for item in data.get("regexes", []):
        regexes.append((item["label"], re.compile(item["pattern"])))
    return tuple(data.get("phrases", [])), regexes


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
    # 按行（段落）先拆，再在句号/问号/叹号/分号处断开；步骤逐行写时不会粘成一句。
    # 开发流程是一行箭头链，不是散文化的句子，不参与句长判定。
    out = []
    for line in text.splitlines():
        if "→" in line:
            continue
        out.extend(s.strip() for s in re.split(r"[。！？!?；;]+", line) if s.strip())
    return out


def _four_parts(text):
    """Return the bodies of 设计思想 / 实验步骤 for every experiment block."""
    designs = re.findall(r"1\.\s*设计思想\s*\n(.*?)(?=\n\s*2\.\s*算法描述)", text, re.S)
    steps = re.findall(r"3\.\s*实验步骤\s*\n(.*?)(?=\n\s*4\.\s*开发流程)", text, re.S)
    return designs, steps


def _four_algos(text):
    return re.findall(r"2\.\s*算法描述\s*\n(.*?)(?=\n\s*3\.\s*实验步骤)", text, re.S)


def _lexicon_hits(text, phrases, regexes):
    hits = [p for p in phrases if p in text]
    for label, rx in regexes:
        if rx.search(text):
            hits.append(label)
    return hits


def _duplicate_sentences(four, six):
    """Return repeated complete sentences from the prose (code lines excluded)."""
    seen = {}
    dups = []
    for text in (four, six):
        for line in text.splitlines():
            line = line.strip()
            if not line or any(hint in line for hint in CODE_HINTS):
                continue
            for sent in re.split(r"[。！？!?]+", line):
                norm = re.sub(r"\s+", "", sent)
                if len(norm) < 16:
                    continue
                if norm in seen:
                    dups.append(sent.strip())
                else:
                    seen[norm] = True
    return dups


ITEM_RE = re.compile(r"^\s*(?:(\d+)\s*[.、]|[（(]\s*(\d+)\s*[)）])\s*(.*)$")


def _item_number(line):
    match = ITEM_RE.match(line)
    if not match:
        return None
    return int(match.group(1) or match.group(2))


def _numbering_error(lines):
    if not lines:
        return "没有可编号的条目"
    numbers = []
    for line in lines:
        number = _item_number(line)
        if number is None:
            return "未编号：%s" % line[:28]
        numbers.append(number)
    if numbers != list(range(1, len(numbers) + 1)):
        return "序号为 %s，应为 1..%d" % (", ".join(map(str, numbers)), len(numbers))
    return ""


def _algo_items(block):
    """Lines after the storage code that describe functions/operations."""
    lines = [line.strip() for line in block.splitlines() if line.strip()]
    for i, line in enumerate(lines):
        if line in ("存储结构定义：", "存储结构："):
            continue
        # 代码行不带中文；第一条带中文的说明（可带 1. 前缀）就是算法条目起点。
        if re.search(r"[\u4e00-\u9fff]", line):
            return lines[i:]
    return []


def run_gate(docx_path, max_sentence=100, verbose=True, lexicon_path=None):
    root = B.read_xml(docx_path)
    four = section_body(root, "四_实验设计方案")
    six = section_body(root, "六_实验小结")
    phrases, regexes = _load_lexicon(lexicon_path)
    results = []  # (ok, name, detail)

    missing4 = [w for w in FOUR_SLOTS if w not in four]
    results.append((not missing4, "R1 四节四维度",
                    "全部命中" if not missing4 else "缺 " + "、".join(missing4)))

    hit6 = [w for w in SIX_LABELS if w in six]
    results.append((len(hit6) == len(SIX_LABELS), "R2 六节五标签",
                    "命中 5/5" if len(hit6) == 5 else
                    "缺 " + "、".join(w.rstrip("：") for w in SIX_LABELS if w not in hit6)))

    hits = _lexicon_hits(four, phrases, regexes) + _lexicon_hits(six, phrases, regexes)
    # 保留顺序去重
    hits = list(dict.fromkeys(hits))
    results.append((not hits, "R3 空话套话",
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

    dups = _duplicate_sentences(four, six)
    results.append((not dups, "R6 重复句",
                    "无" if not dups else "重复 %d 处：%s…" % (
                        len(dups), "；".join(d[:24] for d in dups[:3]))))

    designs, steps = _four_parts(four)
    step_problems = []
    step_counts = []
    for i, block in enumerate(steps, 1):
        lines = [line.strip() for line in block.splitlines() if line.strip()]
        step_counts.append(len(lines))
        err = _numbering_error(lines)
        if err:
            step_problems.append("第 %d 个实验：%s" % (i, err))
    results.append((bool(steps) and not step_problems, "R7 实验步骤编号",
                    "各实验 1..n 编号，共 %s 条" % step_counts
                    if steps and not step_problems
                    else "；".join(step_problems) or "未找到实验步骤"))

    algos = _four_algos(four)
    algo_problems = []
    algo_counts = []
    for i, block in enumerate(algos, 1):
        if "存储结构定义：" not in block and "存储结构：" not in block:
            algo_problems.append("第 %d 个实验缺存储结构定义" % i)
        items = _algo_items(block)
        algo_counts.append(len(items))
        err = _numbering_error(items)
        if err:
            algo_problems.append("第 %d 个实验算法描述：%s" % (i, err))
    results.append((bool(algos) and not algo_problems,
                    "R8 算法描述编号+存储结构",
                    "各实验 1..n 编号、有存储结构，共 %s 条" % algo_counts
                    if algos and not algo_problems
                    else "；".join(algo_problems) or "未找到算法描述"))

    failed = [r for r in results if not r[0]]
    if verbose:
        print("standard_gate=%s rules=%d failed=%d"
              % ("PASS" if not failed else "FAIL", len(results), len(failed)))
        for ok, name, detail in results:
            print("  [%s] %s: %s" % ("PASS" if ok else "FAIL", name, detail))
        # 以下数字仅供参考，不作 FAIL 条件。
        design_lens = [len(re.sub(r"\s", "", x)) for x in designs]
        step_counts = [len([line for line in x.splitlines() if line.strip()]) for x in steps]
        print("  [info] 字数: 四 %d / 六 %d（不设下限）"
              % (len(re.sub(r"\s", "", four)), len(re.sub(r"\s", "", six))))
        print("  [info] 设计思想段长: %s 字；实验步骤: %s 条（均仅参考）"
              % (", ".join(map(str, design_lens)) or "未识别",
                 ", ".join(map(str, step_counts)) or "未识别"))
    return not failed


def main(argv=None):
    ap = argparse.ArgumentParser(description="实验报告文风与格式门禁")
    ap.add_argument("docx")
    ap.add_argument("--max-sentence", type=int, default=100,
                    help="最长句字数上限（默认 100）")
    ap.add_argument("--lexicon", default=None,
                    help="替换 references/style-lexicon.json 的词表路径")
    args = ap.parse_args(argv)
    ok = run_gate(args.docx, args.max_sentence, lexicon_path=args.lexicon)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
