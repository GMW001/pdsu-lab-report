# model_diagram —— 内置的流程图渲染器

来源：WorkBuddy 技能 `flowchart-model-diagram` v1.0.0 的 `scripts/` 目录，原样引入。

| 文件 | 作用 |
|---|---|
| `render_flow.py` | 原技能的命令行入口（Mermaid / JSON → SVG/PNG/PPTX），本包不直接调用，保留备查 |
| `dk_model.py` | 数据模型 `Node` / `Edge` / `Diagram`、配色主题、文本度量与折行 |
| `dk_graph.py` | 布局辅助（分层、绕行） |
| `dk_svg.py` | SVG 输出 |
| `dk_raster.py` | PNG 输出（Pillow） |
| `dk_office.py` | PPTX 输出（python-pptx），全部为 PowerPoint 原生图形 |
| `mermaid.py` | Mermaid 子集解析 |

## 为什么内置

`dsa-lab-report` 原来只有 `scripts/flowchart.py` 一套零依赖渲染，只能出 SVG，且只能
塞进 Word 的 VML。要出**可编辑 PPTX** 和**高清 PNG**时不必再另装一个技能：本目录直接
复用它的三个输出器，几何仍由 `flowchart.py` 计算，因此四种产物（Word 里的图、SVG、
PNG、PPTX）坐标完全一致，不会出现两套图。

调用入口是 `scripts/export_figures.py`（`flowchart.py --png/--pptx` 也转到这里）。

## 对原文件的改动（仅两处，均为向后兼容的可选项）

`dk_svg.py` 与 `dk_raster.py` 的边标签绘制原来把字号写死 9pt，并且强制在文字底下铺一块
白底矩形。教材式黑白框图里这块白底会把「是 / 否」所在的连线切断一小段，看着像断线。
现在改为读边的 `meta`：

| 键 | 默认 | 说明 |
|---|---|---|
| `label_size` | `9.0` | 标签字号，导出时用 10 与 `flowchart.py` 的 SVG 对齐 |
| `label_bg` | `True` | 是否铺白底；导出时置 `False` |

不传 `meta` 时行为与原来完全一致，`render_flow.py` 不受影响。

## 许可

`flowchart-model-diagram` 随 WorkBuddy 技能包分发；此处保留原文件与来源说明，未做功能改写。
