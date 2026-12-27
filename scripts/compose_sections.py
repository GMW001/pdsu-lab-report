#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把作者已经写好的第四、六节原文装配成 data.json 字段（v1.4.1）。

本脚本不生成句子，不提供句式库，不做随机同义替换。正文写什么由作者决定，
脚本只负责按固定版式放置标题、标签和段落，避免漏项或改坏原话。

draft.json 结构::

    {
      "四_实验设计方案": [
        {
          "name": "实验一",
          "design": "设计思想整段",
          "structure_code": "typedef struct{ ... }Triple;",
          "functions": ["CreateMatrix：……", "PrintTSMatrix：……"],
          "procedure": ["……", "……"],
          "flow": "定义结构体 → …… → 核对结果。"
        }
      ],
      "六_实验小结": {
        "收获": "……",
        "心得体会": "……",
        "注意事项": "……",
        "存在问题及解决办法": "……",
        "建议": "……"
      }
    }

可选顶层键 ``"titles"`` 可以覆盖两节的标题（自定义模板时使用）。

``functions`` 与 ``procedure`` 只写条目正文，不写序号；装配器按顺序补上
``1. ``、``2. ``……，每条独占一行。作者已写序号时会先去掉再重排，避免重号。

用法::

    python compose_sections.py --draft draft.json --out sections.json
"""
import argparse
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build_report as B  # noqa: E402

FOUR_KEY = "四_实验设计方案"
SIX_KEY = "六_实验小结"
SIX_LABELS = ("收获", "心得体会", "注意事项", "存在问题及解决办法", "建议")
EXP_KEYS = ("name", "design", "structure_code", "functions", "procedure", "flow")
ITEM_PREFIX = re.compile(r"^\s*(?:(?:\d+)\s*[.、]|[（(]\s*\d+\s*[)）])\s*")


def _load_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def _text(value, where):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("%s 必须是非空字符串" % where)
    return value.strip()


def _text_list(value, where):
    # 只接受一维字符串列表。旧的「每种说法三条」嵌套数组会被明确拒绝，
    # 防止把多个版本的选择权重新交给随机数。
    if not isinstance(value, list) or not value:
        raise ValueError("%s 必须是非空字符串数组" % where)
    out = []
    for i, item in enumerate(value, 1):
        out.append(_text(item, "%s[%d]" % (where, i)))
    return out


def _numbered(value, where):
    """Return 1..n numbered lines from author-written item text (no numbering)."""
    out = []
    for i, item in enumerate(_text_list(value, where), 1):
        body = ITEM_PREFIX.sub("", item, count=1).strip()
        if not body:
            raise ValueError("%s[%d] 去掉编号后没有正文" % (where, i))
        out.append("%d. %s" % (i, body))
    return out


def compose(draft, titles=None):
    """Return ``{四_实验设计方案, 六_实验小结}`` built only from authored text."""
    titles = dict(titles or {})
    supplied = draft.get("titles")
    if supplied is not None:
        if not isinstance(supplied, dict):
            raise ValueError("titles 必须是 {节名: 标题} 对象")
        titles.update(supplied)
    t4 = _text(titles.get(FOUR_KEY) or B.SECTION_TITLES[FOUR_KEY], "四节标题")
    t6 = _text(titles.get(SIX_KEY) or B.SECTION_TITLES[SIX_KEY], "六节标题")

    exp_block = draft.get(FOUR_KEY)
    if isinstance(exp_block, dict):
        exp_block = exp_block.get("experiments")
    if not isinstance(exp_block, list) or not exp_block:
        raise ValueError("四_实验设计方案 必须给出实验对象数组（或 {experiments: [...]}）")

    lines = [t4]
    for ei, exp in enumerate(exp_block, 1):
        if not isinstance(exp, dict):
            raise ValueError("四_实验设计方案 第 %d 个实验必须是对象" % ei)
        unknown = sorted(set(exp) - set(EXP_KEYS))
        if unknown:
            raise ValueError("第 %d 个实验有未识别的键：%s" % (ei, "、".join(unknown)))
        missing = [k for k in EXP_KEYS if k not in exp]
        if missing:
            raise ValueError("第 %d 个实验缺键：%s" % (ei, "、".join(missing)))
        name = _text(exp["name"], "第 %d 个实验 name" % ei)
        lines += [
            name,
            "1. 设计思想",
            _text(exp["design"], "第 %d 个实验 design" % ei),
            "2. 算法描述",
            "存储结构定义：",
            _text(exp["structure_code"], "第 %d 个实验 structure_code" % ei),
        ]
        lines += _numbered(exp["functions"], "第 %d 个实验 functions" % ei)
        lines.append("3. 实验步骤")
        lines += _numbered(exp["procedure"], "第 %d 个实验 procedure" % ei)
        lines += ["4. 开发流程",
                  _text(exp["flow"], "第 %d 个实验 flow" % ei)]

    six_block = draft.get(SIX_KEY)
    if not isinstance(six_block, dict):
        raise ValueError("六_实验小结 必须是对象，含 %s 五个键" % "、".join(SIX_LABELS))
    unknown = sorted(set(six_block) - set(SIX_LABELS))
    if unknown:
        raise ValueError("六_实验小结 有未识别的键：%s" % "、".join(unknown))
    missing = [k for k in SIX_LABELS if k not in six_block]
    if missing:
        raise ValueError("六_实验小结 缺键：%s" % "、".join(missing))
    lines6 = [t6]
    for label in SIX_LABELS:
        body = _text(six_block[label], "六节 %s" % label)
        # 容忍作者把“收获：”也写进正文，避免输出“收获：收获：……”。
        prefix = label + "："
        if body.startswith(prefix):
            body = body[len(prefix):].strip()
            if not body:
                raise ValueError("六节 %s 不能只有标签" % label)
        # 单行写成「标签：正文」；多行时标签独占一行，其余各行按原样落成
        # 独立段落，供「存在问题及解决办法」按问题分写小标题与对应处理。
        parts = [p.strip() for p in body.splitlines() if p.strip()]
        if not parts:
            raise ValueError("六节 %s 不能为空" % label)
        if len(parts) == 1:
            lines6.append(prefix + parts[0])
        else:
            lines6.append(prefix)
            lines6.extend(parts)

    return {FOUR_KEY: "\n".join(lines), SIX_KEY: "\n".join(lines6)}


def main(argv=None):
    ap = argparse.ArgumentParser(description="按作者原文装配四、六两节")
    ap.add_argument("--draft", required=True, help="作者已经写完的 draft.json")
    ap.add_argument("--out", help="输出只含四、六两节的 JSON；不给则打印")
    args = ap.parse_args(argv)
    try:
        out = compose(_load_json(args.draft))
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print("compose_sections: %s" % exc, file=sys.stderr)
        return 2
    text = json.dumps(out, ensure_ascii=False, indent=2) + "\n"
    if args.out:
        Path(args.out).write_text(text, encoding="utf-8")
        print("sections_composed=2 out=%s" % args.out)
    else:
        print(text, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
