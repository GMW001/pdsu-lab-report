# -*- coding: utf-8 -*-
"""随机挑选一个内容组织变体，并记录种子以便复现。

只影响「章节怎么组织」，不动字体 / 行距 / 封面 / 页眉页脚
（变体文件里 format_locked 恒为 true）。

用法::

    python pick_variant.py                    # 随机挑一个
    python pick_variant.py --seed 42          # 指定种子（可复现）
    python pick_variant.py --list             # 列出全部变体
    python pick_variant.py --out lock.json    # 写出选择结果
"""
import argparse
import json
import random
from datetime import datetime
from pathlib import Path

VARIANTS_DIR = Path(__file__).resolve().parents[1] / "references" / "variants"
# 技能根目录：安装后通常在 ~/.dsh/skills/dsa-lab-report。往这里写文件等于污染安装，
# 只读安装（asar / 系统级目录）下还会直接失败，所以默认拒绝。
SKILL_ROOT = Path(__file__).resolve().parents[1]


def load_variants():
    files = sorted(VARIANTS_DIR.glob("variant_*.json"))
    out = []
    for p in files:
        # utf-8-sig: 记事本 / PowerShell 5.1 另存的 JSON 带 BOM
        out.append(json.loads(p.read_text(encoding="utf-8-sig")))
    return out


def pick(seed=None):
    variants = load_variants()
    if not variants:
        raise SystemExit("no variants found in %s" % VARIANTS_DIR)
    if seed is None:
        seed = random.SystemRandom().randint(1, 2 ** 31 - 1)
    rng = random.Random(seed)
    return rng.choice(variants), seed


def main(argv=None):
    ap = argparse.ArgumentParser(description="挑选内容组织变体")
    ap.add_argument("--seed", type=int, help="随机种子；不填则用系统随机数")
    ap.add_argument("--list", action="store_true", help="列出全部变体")
    ap.add_argument("--out", help="把选择结果写成 JSON（含 seed，便于复现）")
    ap.add_argument("--force", action="store_true",
                    help="允许把 --out 写进技能目录（默认拒绝）")
    args = ap.parse_args(argv)

    if args.list:
        for v in load_variants():
            ds = v["design_section"]
            print("%s  %s" % (v["id"], v["label"]))
            print("    %s" % v["description"])
            print("    design: idea=%s algo=%s steps=%s flow=%s"
                  % (ds["design_idea"], ds["algo_desc"], ds["steps"], ds["flow"]))
            print("    summary=%s  appendix=%s  naming=%s"
                  % (v["summary"]["structure"], v["appendix"]["order"], v["code_naming"]))
        return 0

    v, seed = pick(args.seed)
    result = {
        "seed": seed,
        "variant": v["id"],
        "label": v["label"],
        "picked_at": datetime.now().isoformat(timespec="seconds"),
        "config": v,
    }
    print("variant=%s (%s) seed=%d" % (v["id"], v["label"], seed))
    ds = v["design_section"]
    print("  design: idea=%s algo=%s steps=%s flow=%s"
          % (ds["design_idea"], ds["algo_desc"], ds["steps"], ds["flow"]))
    print("  summary: %s" % v["summary"]["structure"])
    print("  appendix: %s" % v["appendix"]["order"])
    print("  code naming: %s" % v["code_naming"])
    if args.out:
        target = Path(args.out).resolve()
        if SKILL_ROOT in target.parents and not args.force:
            raise SystemExit(
                "拒绝把锁文件写进技能目录：%s\n"
                "技能目录里只放技能本身；请把 --out 指到你的工作目录"
                "（例如 `--out ./.variant.lock.json`，并在工作区里执行），"
                "确实要写在这里再加 --force。" % target)
        target.write_text(
            json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        print("written:", target)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
