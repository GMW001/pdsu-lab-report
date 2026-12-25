# 标准程序流程图规范（复刻 golden 样本插图）

> 目标：产出的流程图与用户提供的《流程图》示例图**同一种规范**。
> 依据：GB/T 1526-1989 / ISO 5807 程序流程图符号约定 + 图片目视核实。
> 引入的 GitHub Skill：`skills/word-flowchart/`（WEN-JY/academic-research-skills，MIT）。

## 1. 图片核实结论（2026-12-03）

| 观察项 | 图片实际 | 本 Skill 落地 |
|---|---|---|
| 标题 | 原示例图有红色艺术字「流程图」，居中 | **默认不渲染**（Word 报告已有图题，重复即噪声）；`spec.title` 非空时才输出 `#C00000` 宋体加粗居中标题 |
| 起止框 | 圆角/椭圆，写「开始」「结束」 | `terminal` → `v:roundrect` / SVG `rect rx=50%` |
| 输入/输出框 | 平行四边形，写「输入 X」「输出 X」 | `io` → `v:path` 平行四边形 / SVG `polygon` |
| 判断框 | 菱形，带「是 / 否」分支标注 | `decision` → 菱形，`label` 独立标签节点 |
| 处理框 | 直角矩形，写赋值/运算 | `process` → `v:rect` / SVG `rect` |
| 连线 | 黑色实线、**正交折线**、末端实心箭头 | `splines=ortho`、每段折线只保留一个箭头 |
| 回环 | 沿最外侧通道绕行，不穿越任何节点 | `left_loop` / `right_loop` 显式通道列 |
| 配色 | 纯黑白（默认无标题，故无红色） | `color=black`、`fillcolor=white`、`fontcolor=black` |
| 布局 | 主流程竖直居中、严格对齐；**「结束」在中轴线正下方** | 固定栅格坐标，同一行同 `y`、同一列同 `x` |

原图是**教材式程序框图**，不是 Mermaid 现代圆角风、不是 UML 活动图、不是彩色架构图。
因此**禁止**用 `flowchart LR` 的默认 Mermaid 样式顶替。

### 1.1 布局修正（2026-12-03 用户反馈）

用户指出两点，已落地为默认行为：

1. **「结束」必须在中间下方**：旧版把「结束」放在右侧「输出 S」正下方（`x=370`），视觉上偏右。
   现改为 `end.x == check.x == 200`，用 `down_left_down` 规则让「输出 S → 结束」走
   「向下 → 向左折回中轴 → 再向下进入起止框」的正交折线，不穿越任何节点。
2. **去掉图片里的「流程图」三个字**：这三个字来自原示例图顶部的红色艺术字标题，
   上一版按"一模一样"照搬了；但插进 Word 报告后属于重复图题，默认关闭。
   需要复刻教材原图时，在 spec 里写 `"title": "流程图"` 即可恢复。

## 2. 标准符号表（脚本 `--list-shapes` 输出同源）

| shape | 中文名 | GB/T 1526 含义 | Graphviz `shape` | DrawingML `prstGeom` |
|---|---|---|---|---|
| `terminal` | 起止框 | 开始 / 结束 / 中断 | `oval`（或 `box,style=rounded`） | `roundRect` / `ellipse` |
| `io` | 输入输出框 | 数据的输入 / 输出 | `parallelogram` | `parallelogram` |
| `process` | 处理框 | 赋值、运算、调用 | `box` | `rect` |
| `decision` | 判断框 | 条件分支，必须两个出口 | `diamond` | `diamond` |
| `connector` | 连接点 | 页内连接（小圆） | `circle` | `ellipse` |
| `predefined` | 预定义处理 | 子程序 / 函数 | `box,peripheries=2` | `rect` 双线 |

**硬性规则**
1. 判断框必须有且仅有两个出口，标注「是 / 否」（或 `Y / N`），标签不得压线、不得压框。
2. 「是」分支优先正下方直连；「否」分支先水平后竖直展开，但最终「结束」必须回到中轴线正下方（用 `down_left_down` 折回）。
3. 回环通道放在最外侧**最小可行列**，与目标节点水平净距 ≥ 节点半宽 + 10pt。画布不足时 `flowchart.py` 会自动扩展 `viewBox` 并打印 `[warn]`，spec 里的 `width` / `height` 只是下限，不是裁剪框；左侧回环若产生负坐标会整体平移到画布内（1.3.28）。
4. 每条逻辑边只有一个箭头；折线用不可见 bend 点，不许出现多段箭头。
5. 所有节点白底黑边黑字；连线黑色实线；仅对应关系线用虚线。
6. 默认栅格：纵向间距 60pt、横向 100pt；仅在重叠时等比放大，上限 1.2×。
7. **连接点（`connector`）必须画成小圆圈，不能画成方框。** SVG 用 `<circle>`、
   VML 用 `<v:oval>`；`text` 为空时不生成任何 `<text>` / textbox（空白方框曾被误认为 bug）。
   单页图里若某条回环能直接用 `left_loop` / `right_loop` 汇入目标框，就**不要加连接点**——
   多一个节点就多一处可能的视觉噪声。1.3.1 之前的实现漏了 `connector` 分支，
   让它掉进通用 `rect`，于是出现"不明原因的空白方框"，已修。
8. **回环目标右侧已被占用时**，用 `right_loop_top`（源右侧出 → 外侧通道上行 →
   从目标正上方进入），不要强行复用目标右侧，否则两条线重叠或穿框。

### 2.1 路由规则速查（含 1.3.1 新增）

| rule | 走法 | 典型用途 |
|---|---|---|
| `down` / `auto` | 正上 → 正下 | 同一列顺序流程 |
| `ortho_hv` / `ortho_vh` | 先横后竖 / 先竖后横 | 不同列的普通连接 |
| `right_out` / `left_out` | 侧面出 → 目标正上方 | "否"分支去右侧处理框 |
| `side_right` / `side_left` | 侧面直接连侧面（自动正交化） | 同一行两框 |
| `left_loop` / `right_loop` | 外侧通道绕回目标侧面 | 循环回边、汇合 |
| `down_left_down` | 下→左→下，回到中轴 | 「输出」在右侧时把「结束」拉回中轴 |
| `right_loop_top`（1.3.1+） | 右侧出→外侧上行→目标正上方进入 | 目标右侧已被输出占用时的回环 |

所有规则的输出都经 `orthogonalize()`，保证正交无斜线。`loop` 类规则可用
`lane` 指定通道列、`label_xy` 手工指定标签落点，避免标签压线。

## 3. 与 word-flowchart 的分工

| | `skills/word-flowchart/`（原仓库） | 本 Skill 的 `scripts/flowchart.py` |
|---|---|---|
| 定位 | 规范与高阶布局参考（DOT / neato 固定坐标 / 正交绕线 / 模块框） | 零依赖落地实现 |
| 依赖 | Graphviz `dot` / `neato`（**本机未安装**） | 仅 Python 标准库 |
| 符号 | 默认 `shape=box`，面向技术路线图，未覆盖起止/IO 框 | 完整实现上表 6 种 GB/T 符号 |
| 输出 | `.gv` + PNG | `.dot` + `.svg` + 直接嵌入 `.docx` 的 VML 绘图 |
| 触发 | 用户已有 Graphviz、需要复杂多层模块框时 | 每次生成报告默认路径 |

**结论**：原仓库 Skill 作为「规范来源」内置；实际出图走本地零依赖脚本。
生成的 `.dot` 与原仓库的黑白/正交/固定栅格规则完全兼容，装了 Graphviz 后可
用 `neato -n2 -Tpng flow.gv -o flow.png` 复核，两套结果应一致。

## 4. Word 风格 DOT 默认头（与引入 Skill 对齐）

```dot
graph [layout=neato, splines=ortho, overlap=false, outputorder=edgesfirst,
       bgcolor="white"];
node  [style="filled", color="black", fontcolor="black", fillcolor="white",
       fontsize=11, fontname="SimSun", margin="0.12,0.05"];
edge  [color="black", arrowsize=0.7, fontsize=11];
```

形状覆盖示例（本 Skill 生成时按符号表自动加 `shape=`）：

```dot
start   [shape=oval,          label="开始",       pos="200,50!",  pin=true];
input   [shape=parallelogram, label="输入 N",    pos="200,130!", pin=true];
check   [shape=diamond,       label="N > 0 ?",   pos="200,225!", pin=true];
output  [shape=parallelogram, label="输出 S",    pos="370,330!", pin=true];
```

## 5. 用法

```bash
# 列出标准符号
python "<skill-dir>/scripts/flowchart.py" --list-shapes

# 生成 DOT + SVG，并按 A4 收尺寸（1.3.15 起可用 --max-* 自动缩）
python "<skill-dir>/scripts/flowchart.py" --spec assets/flowchart_example.json \
  --dot out/flow.gv --svg out/flow.svg --max-width 470 --max-height 660

# 一条命令出成品并嵌图（推荐，1.3.13 起）
python "<skill-dir>/scripts/make_report.py" --data data.json --out report.docx \
  --figure "实验一=assets/flowchart_example.json"

# 单独给已有 docx 嵌入 PNG（VML 的 --embed 已弃用）
python "<skill-dir>/scripts/embed_png.py" --docx report.docx --cell 附录 \
  --image "实验一=out/fig.png" --in-place --backup
```

### spec 字段速查

| 字段 | 作用 | 默认值 |
|---|---|---|
| `width` / `height` | 画布尺寸（pt），即 SVG 的 `viewBox` | 470 / 由节点自动推算 |
| `title` | 图顶部的红色标题 | 空（不渲染；Word 里重复图题是噪音） |
| `nodes[].id` | 唯一标识，供 `edges` 引用 | 必填、不可重复 |
| `nodes[].text` | 框内文字（只写主干动作） | 空 |
| `nodes[].shape` | `terminal` / `io` / `process` / `decision` / `connector` / `predefined` | `process` |
| `nodes[].x` / `y` | **节点中心坐标**（不是左上角） | `x`=200（`col=right` 时 370），`y`=60+76×序号 |
| `nodes[].w` / `h` | 覆盖该形状的默认宽高 | 按 `--list-shapes` 的默认值 |
| `nodes[].col` | 写 `right` 时把默认 x 放到右列 | 无 |
| `edges[].from` / `to` | 两端节点 id | 必填 |
| `edges[].rule` | 路由规则，见 `flowchart.py` 顶部注释（11 种） | `auto` |
| `edges[].label` | 线上文字（`是` / `否`） | 空 |
| `edges[].lane` | 回环通道的 x 坐标 | 由最外侧节点自动推算 |
| `edges[].label_xy` | 手工指定标签落点 `[x, y]` | 自动 |

> `x`/`y` 是**中心**坐标：`route()` 用 `x ± w/2`、`y ± h/2` 求框边。按左上角写会让框整体偏半格、连线和框对不上。

## 6. 已验证 / 待确认（不夸大）

- ✅ 已验证：DOT / SVG / VML 三种输出均由标准库生成；XML well-formed；zip 完整；
  嵌入后三张表 `rows=[9, 2, 1]` 不退化。
- ✅ 已验证：PNG 内联图嵌进附录后关系与 `[Content_Types].xml` 完整，`verify` 报
  `flowchart_images=+N`、`preserved=OK`（1.3.13 起）。
- ⚠️ 待目视确认：VML 绘图与 PNG 图在 Word / WPS 中的实际观感（本机无 Word COM 目视通道）。
  如需 100% 保真，请用 `--svg` 产出后由用户手动插入，或安装 Graphviz 用 DOT 复核。
- ❌ 不宣称：本机没有 `dot`，所以「Graphviz 已渲染 PNG」不是本 Skill 的已完成事实。
