# 来源与核实记录 — word-flowchart

## 来源

- 仓库：https://github.com/WEN-JY/academic-research-skills
- 子目录：`skills/word-flowchart/`
- 引入文件（2026-12-03 通过 `raw.githubusercontent.com` 下载，字节数与 GitHub API 一致）：
  | 文件 | 字节 | 说明 |
  |---|---|---|
  | `SKILL.md` | 8642 | 原仓库原文，未改写 |
  | `references/graphviz-layout.md` | 1899 | 原仓库原文，未改写 |
  | `LICENSE` | 1063 | 仓库根 LICENSE 原文，未改写 |
- 许可证：**MIT**，Copyright (c) 2026 wen-jy（已核实 LICENSE 原文）。
- 仓库 README 对它的定位：「使用 Graphviz DOT 绘制 Word 风格流程图，强调黑白样式、
  正交连线与严格对齐，适合研究技术路线与复杂流程整理」。

## 为什么选它（对比其它 GitHub 候选）

| 候选 | 匹配度 | 判断 |
|---|---|---|
| **WEN-JY/word-flowchart** | ✅ 最高 | 黑白、正交连线、严格栅格对齐、Word 风格、MIT、纯 SKILL.md；与用户给的教材流程图规范最接近 |
| Agents365-ai/drawio-skill | ⚠️ 中 | 明确支持「平行四边形 I/O、菱形判断」，符号覆盖更全，但依赖 draw.io 桌面版 CLI，且默认彩色现代风，与黑白教材图不符 |
| intelboy188/patent-disclosure-skill 的 mermaid_render.py | ⚠️ 低 | 依赖 Node + mmdc + Puppeteer + python-docx；Mermaid 默认圆角风，不是标准程序框图 |
| superpowers-zh/writing-skills 的 graphviz-conventions | ⚠️ 低 | 只是写技能时的内联流程图约定，不产出成品图 |

## 核实出的三处「不能照搬」

1. **本机没有 Graphviz**：`command -v dot` → NOT FOUND（2026-12-03，Python 3.13.14）。
   原 Skill 的 `dot` / `neato -n2 -Tpng` 路径在这台机器跑不通。
2. **符号覆盖不全**：原 SKILL.md 的默认节点是 `node [shape=box, ...]`，
   面向技术路线图，只偶尔提到 "Decision (diamond)" / "Rectangle/ellipse"，
   **没有**起止框与平行四边形 I/O 框的约定。用户给的图是 GB/T 1526 程序框图。
3. **无 Word 插图通道**：原 Skill 只交付 DOT 源码 + 图片，不负责把图放进 `.docx`。

## 本包的补强（不改动原仓库文件）

- `references/flowchart-standard.md`：补齐 GB/T 1526 符号表，固化图片里的
  起止/IO/判断/处理框、黑白、正交箭头、是/否标注、外侧回环通道规范。
- `scripts/flowchart.py`：**纯标准库**实现，输出兼容原 Skill 的 `.dot`、独立 `.svg`，
  以及可直接嵌入报告 `.docx` 的可编辑 VML 绘图；不需要 Graphviz / Pillow / python-docx。
- 生成的 DOT 保留原 Skill 的 `layout=neato, splines=ortho, bgcolor="white"` 与
  固定 `pos="x,y!" pin=true` 栅格写法，装了 Graphviz 后两套结果可交叉复核。

## 引用方式

本 Skill 主流程默认走 `scripts/flowchart.py`；只有用户明确需要复杂多层模块框、
且本机已装 Graphviz 时，才按 `skills/word-flowchart/SKILL.md` 的规则手写 DOT。
原文件一律只读引用，不得覆盖；修改请改本包的 `references/flowchart-standard.md`。
