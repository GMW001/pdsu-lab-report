#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""按 seed 从句式库渲染「四、实验设计方案」「六、实验小结」两节。

用法::

    python render_sections.py --facts facts.json --seed 7 --out sections.json

facts.json 由 AI/用户填「事实」，措辞由 references/phrasebook.json 的审核过的句式
骨架决定（seed 选哪一条）。输出是一个只含这两个字段的 JSON，合并进 data.json 即可。

facts.json 结构::

    {
      "topic": "带权图的邻接矩阵与邻接表",
      "structure": "邻接矩阵和邻接表",
      "operations": "创建、输出",
      "goal": "掌握图的两种存储结构与建图算法",
      "steps": "读入顶点与边、建立存储结构、输出结果",
      "detail": "建表时按输入顺序写顶点表与边表",
      "flow": "每个函数单独调试",
      "gain": "对图的两种存储结构有了具体认识",
      "insight": "下标基准要先约定好",
      "caution": "顶点编号从 0 还是 1 开始要统一",
      "problem": "输出顺序和预期不一致",
      "solution": "统一编号基准后重新测试",
      "advice": "增加带权图最短路径的选做内容",
      "procedure": ["第一项", "第二项"],
      "experiments": [ {"name": "实验一", "topic": "...", ...}, ... ]
    }

`experiments` 可选：给了就按「实验一/实验二…」分块渲染四节，每块的字段覆盖顶层同名键。
缺某个占位符的句式会被跳过；一个可用的句式都没有时该槽留空。
"""
import argparse
import json
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build_report as B  # noqa: E402

PHRASEBOOK = HERE.parent / "references" / "phrasebook.json"
CN_NUM = "一二三四五六七八九十"


def _load_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def _fill(pattern, facts, rng=None):
    """Fill a template. A fact may be a str, a list of alternatives (seed picks one),
    or a list of lists (alternatives for a whole list-valued field)."""
    if rng is not None:
        vals = {}
        for k, v in facts.items():
            if isinstance(v, list) and v and isinstance(v[0], list):
                v = rng.choice(v)
            elif isinstance(v, list) and v:
                v = rng.choice(v)
            vals[k] = v
        facts = vals
    try:
        return pattern.format(**facts)
    except (KeyError, IndexError, ValueError):
        return ""


def _choose(rng, slot, facts):
    """Pick a sentence. Rich three-layer templates win when their facts exist."""
    for key in ("rich_patterns", "patterns"):
        pats = slot.get(key) if isinstance(slot, dict) else None
        if not pats:
            continue
        usable = [t for t in (_fill(p, facts, rng) for p in pats) if t]
        if usable:
            return rng.choice(usable)
    return ""


def render(facts, seed=0, titles=None, book=None):
    book = book or _load_json(PHRASEBOOK)
    rng = random.Random(seed)
    titles = titles or {}
    out = {}

    # ---- 四、实验设计方案 ----
    t4 = titles.get("四_实验设计方案") or B.SECTION_TITLES["四_实验设计方案"]
    slots4 = book["sections"]["四_实验设计方案"]["slots"]
    exps = facts.get("experiments") or [facts]
    common = {k: v for k, v in facts.items() if k != "experiments"}
    blocks = []
    for i, exp in enumerate(exps, 1):
        merged = dict(common)
        merged.update(exp)
        # 嵌套数组 = 整个字段的多个版本（functions / procedure），按 seed 选一个
        for key, val in list(merged.items()):
            if isinstance(val, list) and val and isinstance(val[0], list):
                merged[key] = rng.choice(val)
        name = merged.get("name") or ("实验" + (CN_NUM[i - 1] if i <= len(CN_NUM) else str(i)))
        lines = [str(name)]
        for slot in slots4:
            lines.append(slot["label"])
            if slot["id"] == "procedure" and isinstance(merged.get("procedure"), list):
                for item in merged["procedure"]:
                    lines.append(str(item).strip())
                continue
            if slot["id"] == "algorithm" and isinstance(merged.get("functions"), list):
                sc = merged.get("structure_code")
                if isinstance(sc, list):   # 3 种说法：按 seed 选一条，不能 str(list) 贴出
                    sc = rng.choice(sc) if sc else ""
                if sc:
                    lines.append("存储结构定义：")
                    lines.append(str(sc).strip())
                for fn in merged["functions"]:
                    lines.append(str(fn).strip())
                continue
            text = _choose(rng, slot, merged)
            if text:
                lines.append(text)
        blocks.append("\n".join(lines))
    out["四_实验设计方案"] = t4 + "\n" + "\n".join(blocks)

    # ---- 六、实验小结 ----
    t6 = titles.get("六_实验小结") or B.SECTION_TITLES["六_实验小结"]
    slots6 = book["sections"]["六_实验小结"]["slots"]
    paras = [t6]
    for slot in slots6:
        text = _choose(rng, slot, facts)
        if text:
            paras.append(text)
    out["六_实验小结"] = "\n".join(paras)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description="按 seed 从句式库渲染四/六两节")
    ap.add_argument("--facts", required=True, help="事实 JSON（AI 填）")
    ap.add_argument("--seed", type=int, default=None, help="随机种子（默认随机）")
    ap.add_argument("--out", help="输出 JSON（只含四/六两个字段）；不给则打印")
    ap.add_argument("--phrasebook", default=str(PHRASEBOOK))
    args = ap.parse_args(argv)

    facts = _load_json(args.facts)
    seed = args.seed if args.seed is not None else random.randrange(1 << 30)
    book = _load_json(args.phrasebook)
    out = render(facts, seed, book=book)

    if args.out:
        Path(args.out).write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n",
                                  encoding="utf-8")
        print("sections_rendered=%d seed=%d out=%s"
              % (len(out), seed, args.out))
    else:
        print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
