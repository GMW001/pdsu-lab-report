#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""防雷同：个人文风档案 + 相似度审计（仅标准库）。

雷同只发生在「四、实验设计方案」「六、实验小结」两节——其余节由模板与题目
决定，变不出花来。本脚本针对这两节做两件事：

  学（每人一次）
      python anti_similarity.py --learn 我的旧报告.docx --out style_profile.json \
             --card style_card.md
      从本人旧报告里提取表达指纹：段长、句长、分条率、第一人称、连接词、标点。

  查（每次生成后）
      python anti_similarity.py --check report.docx --profile style_profile.json
      python anti_similarity.py --check report.docx --profile style_profile.json \
             --against 我的旧报告.docx ...          # 和自己交过的文档比 n-gram 重合
      python anti_similarity.py --corpus 全班交稿/   # 两两比，找最像的一对

它只量「像不像同一个人写的」「有没有和别的稿子撞句子」，不评价内容好坏。
阈值：n-gram Jaccard > 1% 提示、> 5% 判失败（可用 --warn/--fail 改）。
"""
import argparse
import datetime
import json
import math
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_report as B

SECTION_KEYS = ("四_实验设计方案", "六_实验小结")

CONNECTORS = ("首先", "其次", "然后", "接着", "最后", "因此", "所以", "但是", "然而",
              "另外", "此外", "综上", "总之", "同时", "并且", "而且", "由于", "为了",
              "通过", "如果", "若", "当")

PUNCT = "、；：——……“”‘’（）"

NUMERIC_METRICS = (
    "chars_per_para", "sentences_per_para", "chars_per_sentence", "sd_sentence",
    "bullet_ratio", "first_person_per_1000", "connector_total_per_1000",
    "punctuation_total_per_1000", "numbers_per_1000",
)

BULLET_RE = re.compile(r"^\s*([（(]?\d+[）).、]|[一二三四五六七八九十]+[、.]|[•\-*])")


# --------------------------------------------------------------------------- 读取
def section_texts(docx_path):
    """Return {section_key: [paragraph, ...]} with the template title dropped."""
    root = B.read_xml(docx_path)
    out = {}
    for table_no, row_no, tc_no, key in B.FIELDS:
        if key not in SECTION_KEYS:
            continue
        cell = B.get_cell(root, table_no, row_no, tc_no)
        paras = ["".join(t.text or "" for t in p.iter(B.W + "t")).strip()
                 for p in cell.findall(B.W + "p")]
        paras = [p for p in paras if p]
        if paras:
            paras = paras[1:]  # 第一段是模板标题
        out[key] = paras
    return out


def _norm(text):
    """Drop whitespace and punctuation so n-grams compare wording, not layout."""
    return re.sub(r"[\s\W_]+", "", text)


def _per1000(count, chars):
    return round(count * 1000.0 / chars, 2) if chars else 0.0


def measure(paras):
    """Numeric style fingerprint of one section."""
    text = "".join(paras)
    chars = len(_norm(text))
    if chars == 0 or not paras:
        return None
    sentences = []
    for para in paras:
        sentences.extend(s.strip() for s in re.split(r"[。！？!?；;]+", para) if s.strip())
    lens = [len(_norm(s)) for s in sentences]
    bullets = sum(1 for p in paras if BULLET_RE.match(p))
    conn = {c: _per1000(text.count(c), chars) for c in CONNECTORS if text.count(c)}
    punct = {c: _per1000(text.count(c), chars) for c in PUNCT if text.count(c)}
    heads = {}
    for p in paras:
        m = BULLET_RE.match(p)
        if m:
            heads[m.group(1)] = heads.get(m.group(1), 0) + 1
    return {
        "chars": chars,
        "paragraphs": len(paras),
        "chars_per_para": round(chars / len(paras), 1),
        "sentences_per_para": round(len(sentences) / len(paras), 2),
        "chars_per_sentence": round(sum(lens) / len(lens), 1) if lens else 0.0,
        "sd_sentence": round(_pstdev(lens), 1) if len(lens) > 1 else 0.0,
        "bullet_ratio": round(bullets / len(paras), 2),
        "first_person_per_1000": _per1000(
            len(re.findall(r"我们|我|本人|笔者", text)), chars),
        "connector_total_per_1000": _per1000(
            sum(text.count(c) for c in CONNECTORS), chars),
        "punctuation_total_per_1000": _per1000(
            sum(text.count(c) for c in PUNCT), chars),
        "numbers_per_1000": _per1000(len(re.findall(r"\d+", text)), chars),
        "connectors": conn,
        "punct": punct,
        "bullet_style": max(heads, key=heads.get) if heads else "",
    }


def _pstdev(values):
    if not values:
        return 0.0
    mean = sum(values) / len(values)
    return math.sqrt(sum((v - mean) ** 2 for v in values) / len(values))


def extract_profile(docx_path):
    texts = section_texts(docx_path)
    return {key: measure(paras) for key, paras in texts.items()}


# --------------------------------------------------------------------------- 学
def learn(docs, out_path, card_path=None):
    per = [extract_profile(d) for d in docs]
    sections = {}
    for key in SECTION_KEYS:
        entries = [p[key] for p in per if p.get(key)]
        if not entries:
            continue
        merged = {"samples": len(entries)}
        for name in NUMERIC_METRICS + ("paragraphs", "chars"):
            merged[name] = round(sum(e[name] for e in entries) / len(entries), 2)
        conn = {}
        for e in entries:
            for c, v in e["connectors"].items():
                conn[c] = conn.get(c, 0) + v
        merged["connectors"] = {c: round(v / len(entries), 2)
                                for c, v in sorted(conn.items(),
                                                   key=lambda kv: -kv[1])[:12]}
        punct = {}
        for e in entries:
            for c, v in e["punct"].items():
                punct[c] = punct.get(c, 0) + v
        merged["punct"] = {c: round(v / len(entries), 2)
                           for c, v in sorted(punct.items(), key=lambda kv: -kv[1])[:8]}
        styles = [e["bullet_style"] for e in entries if e["bullet_style"]]
        merged["bullet_style"] = max(set(styles), key=styles.count) if styles else ""
        sections[key] = merged

    profile = {
        "version": 1,
        "kind": "dsa-lab-report/style-profile",
        "created": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "sources": [str(d) for d in docs],
        "sections": sections,
    }
    Path(out_path).write_text(json.dumps(profile, ensure_ascii=False, indent=2) + "\n",
                              encoding="utf-8")
    print("style_profile_written=%s sections=%d" % (out_path, len(sections)))
    if card_path:
        Path(card_path).write_text(render_card(profile), encoding="utf-8")
        print("style_card_written=%s" % card_path)
    return 0


def render_card(profile):
    lines = ["# 个人文风档案（style_card）", "",
             "> 生成前读一遍；只学**表达习惯**，不抄内容。来源：",
             ""]
    for s in profile.get("sources", []):
        lines.append("- " + s)
    lines.append("")
    for key, m in profile["sections"].items():
        lines += ["## " + key, "",
                  "- 段落：平均 %.0f 字/段；每段 %.1f 句" % (m["chars_per_para"], m["sentences_per_para"]),
                  "- 句长：平均 %.0f 字，标准差 %.0f" % (m["chars_per_sentence"], m["sd_sentence"]),
                  "- 分条率：%.0f%%%s" % (m["bullet_ratio"] * 100,
                                     "（编号体例 %s）" % m["bullet_style"] if m["bullet_style"] else ""),
                  "- 第一人称：%.1f 次/千字" % m["first_person_per_1000"],
                  "- 连接词：%.1f 次/千字%s" % (
                      m["connector_total_per_1000"],
                      "；常用：" + "、".join("%s(%s)" % (c, v) for c, v in list(m["connectors"].items())[:6])
                      if m["connectors"] else ""),
                  "- 标点：%.1f 次/千字" % m["punctuation_total_per_1000"],
                  ""]
        lines.append("写这一节时：句子长度向 %.0f 字靠（±30%%），%s，少用没用过的口头禅。" % (
            m["chars_per_sentence"],
            "保持分条（%s）" % (m["bullet_style"] or "（1）") if m["bullet_ratio"] >= 0.5
            else "保持整段叙述，不要突然分条"))
        lines.append("")
    lines += ["## 注意", "",
              "- 学的是统计特征，**不是照抄句子**；文风像，用词不要重复。",
              "- 生成后跑 `anti_similarity.py --check report.docx --profile style_profile.json`，",
              "  再跑 `--corpus` 看和别人撞不撞。", ""]
    return "\n".join(lines)


# --------------------------------------------------------------------------- 查
def _load_profile(path):
    data = json.loads(Path(path).read_text(encoding="utf-8-sig"))
    return data.get("sections", data)


def compare_style(metrics, target):
    """Return (score 0..1, rows[(name, target, now, deviation)])."""
    rows = []
    devs = []
    for name in NUMERIC_METRICS:
        if name not in metrics or name not in target:
            continue
        t = float(target[name])
        v = float(metrics[name])
        dev = abs(v - t) / max(abs(t), 1.0)
        if name == "bullet_ratio":
            dev = abs(v - t)                      # 比例用绝对差，0.83 vs 0.55 = 0.28
        devs.append(min(1.0, dev))
        rows.append((name, t, v, dev))
    score = 1.0 - (sum(devs) / len(devs) if devs else 1.0)
    return max(0.0, min(1.0, score)), rows


def ngram_similarity(a, b, n=5):
    """Char n-gram Jaccard between two texts (punctuation/whitespace removed)."""
    sa = _norm(a)
    sb = _norm(b)
    if len(sa) < n or len(sb) < n:
        return 0.0, 0.0
    ga = {sa[i:i + n] for i in range(len(sa) - n + 1)}
    gb = {sb[i:i + n] for i in range(len(sb) - n + 1)}
    inter = len(ga & gb)
    return inter / len(ga | gb), (inter / min(len(ga), len(gb)) if ga and gb else 0.0)


def _doc_text(docx_path):
    texts = section_texts(docx_path)
    return "\n".join("\n".join(texts.get(k, [])) for k in SECTION_KEYS)


def check(docx_path, profile_path, against=(), warn=0.01, fail=0.05):
    profile = _load_profile(profile_path)
    now = extract_profile(docx_path)
    worst = 1.0
    for key in SECTION_KEYS:
        if key not in profile or not now.get(key):
            continue
        score, rows = compare_style(now[key], profile[key])
        worst = min(worst, score)
        print("style_match[%s]=%.2f %s" % (key, score, "PASS" if score >= 0.75 else "WARN"))
        for name, t, v, dev in rows:
            flag = "" if dev <= 0.25 else "  <-- 偏差 %.0f%%" % (dev * 100)
            print("   %-26s 档案 %8.2f  本次 %8.2f%s" % (name, t, v, flag))
    print("style_match=%.2f %s" % (worst, "PASS" if worst >= 0.75 else "WARN"))

    texts = section_texts(docx_path)
    for other in against:
        ot = section_texts(other)
        for key in SECTION_KEYS:
            a = "\n".join(texts.get(key, []))
            b = "\n".join(ot.get(key, []))
            if not a or not b:
                continue
            jac, cont = ngram_similarity(a, b)
            verdict = "FAIL" if jac >= fail else ("WARN" if jac >= warn else "PASS")
            print("overlap[%s] vs %s: jaccard=%.2f%% containment=%.2f%% %s"
                  % (key, Path(other).name, jac * 100, cont * 100, verdict))
    return 0


def corpus(directory, warn=0.01, fail=0.05, out_path=None):
    docs = sorted(Path(directory).rglob("*.docx"))
    docs = [d for d in docs if not d.name.startswith("~$")]
    if len(docs) < 2:
        print("corpus: 需要至少 2 个 .docx（找到 %d 个）" % len(docs))
        return 1
    texts = {d: _doc_text(d) for d in docs}
    pairs = []
    for i in range(len(docs)):
        for j in range(i + 1, len(docs)):
            jac, cont = ngram_similarity(texts[docs[i]], texts[docs[j]])
            pairs.append((jac, cont, docs[i], docs[j]))
    pairs.sort(reverse=True)
    top = pairs[:10]
    print("corpus_docs=%d pairs=%d max=%.2f%% (%s <-> %s)"
          % (len(docs), len(pairs), pairs[0][0] * 100,
             pairs[0][2].name, pairs[0][3].name))
    for jac, cont, a, b in top:
        verdict = "FAIL" if jac >= fail else ("WARN" if jac >= warn else "PASS")
        print("  %.2f%% containment %.2f%%  %-28s <-> %-28s %s"
              % (jac * 100, cont * 100, a.name, b.name, verdict))
    if out_path:
        lines = ["# 相似度报告（四、实验设计方案 + 六、实验小结）", "",
                 "文档 %d 篇，最大 5-gram Jaccard %.2f%%。" % (len(docs), pairs[0][0] * 100),
                 "", "| Jaccard | 包含度 | A | B | 判定 |", "|---|---|---|---|---|"]
        for jac, cont, a, b in top:
            verdict = "FAIL" if jac >= fail else ("WARN" if jac >= warn else "PASS")
            lines.append("| %.2f%% | %.2f%% | %s | %s | %s |"
                         % (jac * 100, cont * 100, a.name, b.name, verdict))
        Path(out_path).write_text("\n".join(lines) + "\n", encoding="utf-8")
        print("similarity_report=%s" % out_path)
    return 1 if pairs[0][0] >= fail else 0


# --------------------------------------------------------------------------- CLI
def main(argv=None):
    ap = argparse.ArgumentParser(description="dsa-lab-report 防雷同：文风档案 + 相似度审计")
    ap.add_argument("--learn", nargs="+", metavar="DOCX",
                    help="从这些本人历史报告里学识文风档案")
    ap.add_argument("--out", help="档案 JSON 输出路径（--learn）")
    ap.add_argument("--card", help="人读的 style_card.md 输出路径")
    ap.add_argument("--profile", help="已学好的 style_profile.json")
    ap.add_argument("--check", metavar="DOCX", help="检查这份报告与档案的偏离")
    ap.add_argument("--against", nargs="*", default=[],
                    help="与这些文档做 n-gram 重合检查（可多个）")
    ap.add_argument("--corpus", metavar="DIR", help="两两相似度审计整个目录")
    ap.add_argument("--warn", type=float, default=0.01)
    ap.add_argument("--fail", type=float, default=0.05)
    args = ap.parse_args(argv)

    if args.learn:
        if not args.out:
            ap.error("--learn 需要 --out profile.json")
        return learn(args.learn, args.out, args.card)
    if args.corpus:
        return corpus(args.corpus, args.warn, args.fail,
                      args.out or None)
    if args.check:
        if not args.profile:
            ap.error("--check 需要 --profile style_profile.json")
        return check(args.check, args.profile, args.against, args.warn, args.fail)
    ap.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
