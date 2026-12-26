---
name: dsa-lab-report
description: （数据结构课程专用旧版/领域包；通用实验报告生成助手见 https://github.com/GMW001/generic-lab-report-skill）数据结构实验报告的内容生成与格式化 Skill。按七阶段流水线工作 - ①了解实验任务与模板要求 ②依题目要求生成实验代码 ③撰写实验设计方案（实验步骤、设计思想、算法描述、开发流程）④把源码与标准程序流程图填入第七项附录 ⑤把真实运行截图按子实验填入第五节实验结果 ⑥生成并填充实验小结（收获、心得体会、注意事项、存在问题及解决办法、建议）⑦去 AI 痕迹并检查格式错误。流程图可导出 SVG、高清 PNG 与原生可编辑 PPTX；Windows + Code::Blocks 环境可生成「左代码 + 右运行结果」紧凑截图。产出与模板逐格一致、正文符合宋体五号固定 20 磅规范的 Word。当用户要求写或生成数据结构实验报告、按模板补全实验设计方案或实验小结、给实验结果补运行截图或用 Code::Blocks 跑一遍并截图、生成实验代码与流程图、给附录加流程图、把流程图导出成 PPT/PPTX/PNG/SVG、去 AI 痕迹、检查报告格式错误时使用。**不适用于**课程设计报告、毕业论文、实习报告或其他课程的实验报告（模板只对应数据结构实验 1-4）；「去 AI 痕迹」只清理 ·、emoji、弯引号等格式符号，不改写措辞，也不提供规避查重或 AIGC 检测的功能。
agent_created: true
version: "1.3.42"
license: MIT
---

# 数据结构实验报告生成

> [!IMPORTANT]
> **通用版入口**：本 Skill 是数据结构实验 1–4 的课程专用旧版/领域包；如果任务是**任意课程**实验报告、课程设计、上传新模板，或需要多模板档案、可读字体字号行距确认（如宋体 / 小四 / 固定值 20 磅）、同软件运行截图、Word 自动编号、自动审计与验证，请改用：
> **👉 [通用实验报告生成助手（Generic Lab Report Skill）](https://github.com/GMW001/generic-lab-report-skill)**
>
> 通用项目由本 Skill 的流程抽取、演化而来，并在 `domains/pdsu-data-structures/` 保留数据结构领域包。本仓库继续作为数据结构实验 1–4 的专用领域包维护；新用户优先从通用项目开始。两个项目不要混装覆盖同一技能目录。

## 什么是“数据结构实验报告”？为什么引导到通用项目？

本 Skill 针对的是平顶山学院《数据结构与算法》课程实验 1–4 的 Word 报告（实验设计方案、实验结果源码与真实运行截图、实验小结、附录源码与流程图，按固定 golden 模板逐格填充，正文宋体五号、固定 20 磅等）。它把字段、章节、模板规范和专用流水线写死在这门课的一套样本上，因此不适合直接拿去写其他课程或新模板。

通用项目从这套专用流程抽取而来：支持学习任意 DOCX 模板、确认候选部分、保存可复用档案（可保存多个同类型模板）、字体/字号/行距与截图方式确认及中文可读回显、Word 自动编号、通用区域填充、流程图/截图、审计/验证和一键 generate；同时保留本课程领域包。**写数据结构实验 1–4 可以继续用本仓库；任何通用/其他课程/新模板任务去通用项目。**

## 品牌信息

- 展示名：数据结构实验报告生成
- 内部名：`dsa-lab-report`
- 头像风格：蓝色文档 + 表格线稿（本 Skill 不分发图片资产，仅记录风格约定）
- 定位：七阶段内容生成流水线（了解任务、生成代码、填写实验设计方案、填写第七项附录的代码与流程图、把真实运行截图填入第五节实验结果、生成并填充实验小结、去 AI 痕迹与格式校验），产出可直接提交的 Word。

## 用途

按用户给的实验任务，逐节创作代码、实验设计方案、附录源码与流程图、第五节的真实运行截图、实验小结，再统一填入从 golden 样本脱敏得到的 Word 基底，生成格式与模板逐格一致、且经过去 AI 痕迹与格式校验的实验报告。

基底 `assets/report_base.docx` 来自 `<golden-sample>.docx`，只把 20 个可变单元格替换为 `{{字段名}}`。因此：

- **封面、页眉页脚、样式表、编号、页面设置、原有 7 张插图全部原样保留**——比"只替换正文"更彻底，因为根本不存在正文边界判断。
- 表格几何、边框、行高、字体、加粗标题段、模板提示语全部保留。
- `--verify` 会逐字节比对这些非正文部件，输出 `preserved=OK` 才算通过。

格式「一模一样」由基底保证；正文内容由前六步创作（第五节是真实运行结果的装配，不是代写），脚本只负责逐格填充、清洗与校验。

**唯一例外（1.2.0 起，1.3.2 补齐）**：正文段落会被强制套用排版规范（中文宋体 / 西文 Times New Roman / 五号 / 行距固定值 20 磅 / 段前 0 行段后 0 行 / 左对齐 / 大纲级别正文文本 / 从左向右 / 文本前后缩进 0 字符 / 首行缩进 2 字符 / 与网格对齐且自动调整右缩进）。原因是 golden 样本各节的正文格式本身是混搭的（小四宋体、微软雅黑、`line=312 auto`、段前后 100 twips 混用），并不统一符合该规范。表头 5 行、各节标题段、表格几何与行高仍与样本逐格一致。需要 100% 样本原样时用 `--no-typography`。详见 `references/format-spec.md`。

## 触发说法

- "写一份数据结构实验四报告"
- "按这个模板生成实验报告"
- "做个和实验四样本一模一样的报告"
- "把稀疏矩阵实验写成人工智能学院实验报告"
- "生成实验 1-4 的报告 Word"
- "帮我把项目卡变成实验报告"
- "给报告加一张标准流程图 / 画流程图"
- "给实验结果补上运行截图 / 用 Code::Blocks 跑一遍并截图"
- "实验结果那一节只留小标题和截图，别写文字"
- "正文按宋体、Times New Roman、五号、固定值 20 磅排版"
- "段前 0 行段后 0 行，检查排版是否合格"
- "首行缩进 2 字符 / 大纲级别正文文本 / 从左向右 / 文本前后 0 字符"

## 工作流（第 0 步选变体 + 七阶段，严格按序执行）

本 Skill 只做下面这七件事。前六步负责**创作/装配正文内容**，第七步负责**去 AI 痕迹与校验**；所有内容统一写进 `data.json` 的对应字段，最后由 `build_report.py` 一次性逐格填入 Word 基底。不额外收集与任务无关的信息，不改动基底与格式规范。

**共用数据通道**：`data.json` 为 UTF-8 JSON，**只需 6 个正文字段**：`一_实验目的及要求`、`二_实验内容`、`四_实验设计方案`、`五_实验结果`、`六_实验小结`、`附录`（**三、实验设备与环境由用户自行填写，skill 不写入**，1.3.8 起）。大节字段用 `\n` 分行，**首行必须逐字照抄用户模板对应节的标题**（含括号里的要求文字）。字段与单元格的对应关系：四 = `四_实验设计方案`、六 = `六_实验小结`、七 = `附录`（表 3 行 1 格 1）。逐格规格见 `references/format-spec.md`。

**表单格一律不碰（1.3.3 起硬规则）**：`学生姓名`、`学号`、`实验成绩`、`专业`、`班级`、`实验日期`、`课程名称`、`任课教师`、`实验名称`、`实验序号`、`实验地点`、`实验台号`、`指导教师` 这 13 个格由用户在 Word / WPS 中自行填写。`data.json` 里即使给了这些键也会被忽略，缺这些键也不报错。排版规范与去 AI 痕迹同样只作用于 6 个正文段，不触碰表单格与「三、实验设备与环境」。

**占位符清零（1.3.4 起）**：脱敏基底里表单格是 `{{学生姓名}}` 这类脚手架标记。`build()` 会把「整格恰好等于 `{{键名}}`」的格清成真正空白，交付件封面与空白纸质表一致；若基底该格填了真实内容（如 `年 月 日`），则逐字保留、绝不动。也就是说 skill 从不写入表单信息，也不留下占位符痕迹。

**运行路径（Windows / macOS / Linux 通用）**：下文 `<skill-dir>` 指本 `SKILL.md` 所在目录。技能可能装在 `~/.dsh/skills/dsa-lab-report/`，而命令的工作目录是用户工作区，所以**脚本一律用绝对路径调用**，产物写到用户工作区，不要写回技能目录：

```bash
python "<skill-dir>/scripts/build_report.py" --build --data data.json --out report.docx
```

- 用 `python`，**不要用 `python3`**：Windows 的 `python3.exe` 是应用商店存根，会直接报「系统找不到指定的路径」。
- 命令都写成单行；PowerShell 直接粘贴同一行即可，不要用行尾 `\` 当续行符（那是 bash 语法）。
- `data.json`、流程图 spec、附录清单 JSON 允许带 UTF-8 BOM（记事本 / PowerShell 5.1 另存的默认行为），脚本按 `utf-8-sig` 读取；源码文件里的 BOM 也会被剥掉。

### 第 0 步 · 选内容组织变体（1.3.10 起）

> ⚠️ **1.3.38 起变体系统停用**：A/B/C 的（1）编号格式与 golden 冲突，且从未接入渲染器。一律按 golden：小节标题 `1. 设计思想`… 保留；算法描述条目与实验步骤不编号。

同一道题多人使用同一个 skill 时，最大的雷同来源是**章节组织方式完全一致**。生成正文前先随机挑一套变体，并记录种子：

```bash
python "<skill-dir>/scripts/pick_variant.py" --out ./.variant.lock.json
```

在**用户工作区**里执行（不要把锁文件写进技能目录；`pick_variant.py` 默认会拒绝这种写法）。

- 变体只改**四、六两节的表达方式**；字体、行距、封面、页眉页脚、编号体例全部锁定不变（`format_locked: true`），**附录顺序也不参与变体**（一律「源码 → 流程图」）。
- 三套变体（A 条目式 / B 整段式 / C 混合式）及各节具体写法见 `references/variants/README.md`。
- 用 `--seed N` 可复现；`.variant.lock.json` 里存了种子与变体名。
- 选定后**严格按该变体的表格组织内容，不要混用两套写法**；变体与模板默认写法冲突时（如变体 A 的设计思想分条），**以变体为准**。

需要进一步拉开差异时，用 `scripts/diversify.py`（可选）：

```bash
# 代码：按变体的 code_naming 做一致重命名，只换标识符、不改语法结构
# 覆盖图（ALGraph/MGraph/…）与稀疏矩阵（TSMatrix/Triple/AddSMatrix/…）两套标识符
python "<skill-dir>/scripts/diversify.py" --code 源码/graph.cpp --style camel --out 源码/graph_camel.cpp

# 文本：data.json 走安全模式——只改 6 个正文键的正文行，跳过每节首行（模板标题必须逐字保留），
# 写盘前自校验 JSON 合法；专业术语与数值不动
python "<skill-dir>/scripts/diversify.py" --text data.json --seed 42 --out data_varied.json
```

变体文件（`.variant.lock.json`）、`data_varied.json` 都写在工作区；`pick_variant.py` 与
`run_checks.py` 不会把产物写进技能目录（只读安装下也不会失败）。

### 第 0.5 步 · 个人文风档案（1.3.32 起，可选但推荐）

同一道题、同一个变体，不同人写出来的「四、实验设计方案」「六、实验小结」仍然可能撞句子。
如果用户有自己的旧报告（或愿意给一份自己写过的文档），先学一份**文风档案**，写这两节时照着它的统计特征写：

```bash
# 学：只需一次（可给多份本人文档）
python "<skill-dir>/scripts/anti_similarity.py" --learn 我的旧报告.docx --out style_profile.json --card style_card.md

# 查：每次生成后，把成品和档案比（偏差 > 25% 的指标会标出来）
python "<skill-dir>/scripts/anti_similarity.py" --check report.docx --profile style_profile.json

# 查：和本人之前交过的稿子比 n-gram 重合（>1% WARN，>5% FAIL）
python "<skill-dir>/scripts/anti_similarity.py" --check report.docx --profile style_profile.json --against 我的旧报告.docx

# 班级互查：把全班交稿放一个目录，两两比，按重合度排序
python "<skill-dir>/scripts/anti_similarity.py" --corpus 交稿/ --out similarity.md
```

- 档案只存**统计量**（段长、句长、分条率、第一人称、连接词、标点），不存原文句子；`style_card.md` 是人/模型看的写作提示。
- 只对比「四、实验设计方案」「六、实验小结」两节——雷同只会发生在这两节。
- 没有旧报告就跳过这一步；`--corpus` 需要用户提供别人的稿子（本地计算，不上传）。
- **只学表达习惯，不抄句子**：文风像可以，措辞不许复用。

### 第 0.6 步 · 句式库渲染（1.3.33 起）

四、六 两节**不要**让模型自由成句。先写 `facts.json`（只填事实），再用脚本从
`references/phrasebook.json` 的审核过的句式骨架里按 seed 随机选句、填槽：

```bash
python "<skill-dir>/scripts/render_sections.py" --facts facts.json --seed 7 --out sections.json
# 把 sections.json 里的「四_实验设计方案」「六_实验小结」两个键合并进 data.json
```

`facts.json` 需要的键（有哪些写哪些，缺占位符的句式会被跳过）：

```text
topic, structure, operations, goal, steps, detail, flow,           ← 四节
gain, insight, caution, problem, solution, advice                ← 六节
```

- 句式库 9 个槽位（四节 设计思想/算法描述/实验步骤/开发流程；六节 收获/心得/注意事项/问题/建议），每槽 4–5 条骨架；
- 同一个 seed 结果固定，换 seed 换一套；每次只换措辞，不换事实；
- `--facts` 里可加 `"experiments": [{...}, ...]`，四节会按「实验一/实验二…」分块渲染——**一道题有几个子实验就写几条**（如创建 / 转置 / 加法乘法 各一条），只写一条就只出一个「实验一」块。
- `procedure` 写成**数组**时，每项单独一段、**不编号**（6–8 条，golden 体例）；
- `functions` 写成**数组**时，算法描述逐条输出 `对象名：做法`（**不编号**），可同时给 `structure_code` 贴出存储结构（`structure_code` 也可写成数组给 3 种说法，按 seed 选一条）；
- `why` / `approach` / `purpose` 三个键驱动设计思想的**三层句**（为什么这样存 → 算法怎么做 → 理解到什么），整段 150–250 字；
- **每个字段都必须写成数组：每种说法 3 条**（同义改写，事实不变）：渲染时按 seed 逐字段选一条——这是降雷同的主要手段。实测同一份 facts、10 个 seed 的 5-gram 平均重合：1 种说法 91.45% → 2 种 62.64% → **3 种 44.31%**（不同约 56%）。`functions` / `procedure` 写成「数组的数组」（每种说法一整个列表，也要 3 套）。
- `flow` 必须写成**具体箭头链**，如 `定义结构 → 编写创建函数 → 实现转置 → 代入测试矩阵验证`；模板不会再用「共五个阶段」这种空话。

### 第 1 步 · 了解任务

- 读用户给的实验任务书或模板（`.doc`、`.docx` 或文字），提取：实验目的、题目原文、需实现的程序清单、给定数据（矩阵 / 边集 / 图）、运行环境。
- 逐字记下四、五、六、七节标题括号里的**要求清单**，它们是第 3～6 步的验收标准，不得漏项。
- 拿到新的学校模板时，**先扫槽位再决定**：`python "<skill-dir>/scripts/build_report.py" --inspect --docx <用户模板>.docx`（加 `--json` 出机器可读版）。它会打印 `tables=… rows=… structure_matches_builtin=…` 与每个单元格的 `表/行/格`、内置 key、合并跨度、文字长度，据此判断是直接用内置映射，还是要先 `--sanitize` 建临时基底。
- 比对模板表格结构与内置字段映射；结构不同时以用户模板为临时基底：`python "<skill-dir>/scripts/build_report.py" --sanitize --sample <用户模板>.docx --out <临时基底>.docx`，后续 `--build` 与 `--verify` 都带 `--base <临时基底>.docx`。**不覆盖** `assets/report_base.docx`。
- 红线：题目没给的数据不臆测；**姓名、学号、班级、成绩、日期等表单信息一律不填**，占位符清成空白后交用户自行填写，不读、不写、不沿用样本里的他人姓名学号；五、实验结果不得编造真实运行输出。

### 第 2 步 · 按任务要求生成代码

- 依据题目生成完整、与程序清单一一对应的源码（有编译器时用 `--compile-check` 验证可编译性）（例如 `graph.cpp` / `exam2-2-1.cpp` / `exam2-2-2.cpp`），覆盖题目全部功能点：建图与输出、DFS / BFS 遍历、最短路径或最小费用求解等。
- 这份代码是**唯一一份**：第 3 步的算法描述、第 4 步附录里的源码都引用它，不写第二版。
- **注释只写功能**：每个函数上方一行中文说明它干什么、有什么前提；易错语句最多 2～3 处行尾短语。注释行占非空行 4%～8%，**不写**文件头大块注释、不逐行解释、不加 `·`/emoji/分隔线。附录里贴的就是这份带精简注释的代码，见 `references/appendix-spec.md` §三。
- 注释和字符串里不写 `·`、emoji、弯引号等装饰符号。
- 红线：优先采用用户本人程序；用户未提供时生成参考实现，并在源码首行注明「参考实现，请替换为你本人调试通过的程序」。

### 第 3 步 · 填写实验设计方案（四）

- 写进 `四_实验设计方案` 字段；首行逐字照抄模板的「实验设计方案（包括实验步骤、设计思想、算法描述或开发流程等）」。注意样本里**没有「四、」前缀**，二与附录同理；`build()` 会按 `format-spec.md` 的逐字表校验首行，不符直接报错而不是静默产出。
- 正文必须覆盖括号里的四项：**实验步骤、设计思想、算法描述、开发流程**；算法描述要与第 2 步代码一致（存储结构、核心算法、时间与空间复杂度）。
- 推荐结构：**设计思想、算法描述、实验步骤、开发流程**四节，顺序不动（"数据结构设计"已并入算法描述开头，不再单独成节）。
- **直接套模板，不要从零排版**：复制 `assets/design_section_template.html`（A4 版面，样式与字号已调好；灰色填写提示在屏幕可见、打印自动隐藏）或 `assets/design_section_template.md`，把提示段落替换成实际内容即可。已填好的完整样例见 `assets/design_section_plain_sample.html`（实验二 稀疏矩阵普通转置）。
- **版式硬规则**（详见 `references/writing-guide.md` §四「版式约定」）：默认沿用 golden 样本结构 `实验一 / 1. 设计思想 / 2. 算法描述 / 3. 实验步骤 / 4. 开发流程`；设计思想一整段（150–250 字，不拆多段、不分点）；算法描述 = `存储结构定义：` + typedef 代码 + 逐条 `对象名：做法`（**不编号**）；实验步骤一行一条、**不编号**、6–8 条；开发流程一行箭头链；代码块与示意图**不加底色、不加边框、不加左侧竖线**，层次只靠等宽字体与缩进；表格非必需。变体系统（A/B/C）已停用。只有出现不同题目（任务一 / 二 / 三）才升级为 `4.1 / 4.1.1`。

### 第 4 步 · 填写第七项附录（代码 + 流程图）

完整规范见 `references/appendix-spec.md`，**动手前先读**。要点：

- **附录单元格的组成**：首行是模板标题（逐字照抄 `附录（包括作品、流程图、源程序及命令清单等）`，`build()` 会校验），之后是「二级标题 → 流程图 → 源码」按实验重复。**正文里不要再写一遍总标题**，也不要开头说明段、「源程序（xxx.cpp）」小标题、运行结果、「命令清单」小节；括号里那四个词是范围说明，不是四个小标题。
- 标题写 `实验一  稀疏矩阵的三元组表示`（与第四节子实验名一致，中间**两个空格**）；同一实验有两个算法时配 `（a）加法 AddSMatrix` `（b）乘法 MultSMatrix` 图注，其余不加图注。
- **代码**：把第 2 步那份源码原样写入（带精简注释）；三段各自独立可编译，公共结构体各写一遍；有 g++/clang++ 时 `--compile-check` 会逐段做 `-fsyntax-only` 检查，无编译器则明确 SKIP。
- **流程图位置**：`make_report.py` / `embed_png.py` 会把图插在**该小节源码之后、下一小节标题之前**（嵌入型、独占一行居中）。按 `references/flowchart-standard.md` 画 GB/T 1526 程序框图（起止圆角框、I/O 平行四边形、判断菱形、处理矩形、纯黑白、正交箭头、是/否标注、回环走外侧）。形状与字段见 `python "<skill-dir>/scripts/flowchart.py" --list-shapes`。
- **一条命令出成品（推荐，1.3.13 起）**：填表、出图、嵌图、校验四步由 `make_report.py` 串好，不要手工按顺序敲四条命令：

```bash
python "<skill-dir>/scripts/make_report.py" --data data.json --out report.docx \
    --figure "实验一=图/fig1.json" \
    --figure "实验二=图/fig2.json" \
    --figure "实验三=图/fig3.json"
```

`--figure` 格式为 `小节标题前缀=spec.json[:宽度pt]`，可重复；同一实验两张图就写两行同标题的 `--figure`（如 `（a）`/`（b）` 两个算法）。脚本依次执行 build → 渲染 PNG → 插在对应源码之后 → `--verify`，`verdict=PASS` 才返回 0。PNG 与 SVG 默认落到 `<out>_figures/`，可直接留档或插 PPT。

- **也可以分步做**（要单独调图时）：

```bash
# 同一份 spec 出 SVG / PNG / PPTX，几何完全一致（都来自 norm_spec + route）
python "<skill-dir>/scripts/flowchart.py" --spec spec.json --svg out/fig.svg --png out/fig.png --pptx out/fig.pptx --scale 2

# 已生成好的 docx 单独补图；--in-place 原地写、--backup 先留 .bak（原子替换）
python "<skill-dir>/scripts/embed_png.py" --docx report.docx --cell 附录 \
    --image "实验一=out/fig.png" --image "实验二=out/fig2.png" --in-place --backup

python "<skill-dir>/scripts/build_report.py" --verify --docx report.docx

# 附录源文本（可选；HTML 是多余中间文件，默认不出）
python "<skill-dir>/scripts/build_appendix.py" --manifest 附录清单.json --out-md 七_附录.md
```

- `--png` 需要 Pillow、`--pptx` 需要 python-pptx（`pip install pillow python-pptx`）；**只出 `--svg` 时仍是零依赖**。PPTX 里每个框都是 PowerPoint 原生自选图形、连线是真箭头，可直接改字改尺寸。
- 图片是**嵌入型**（inline），插在对应源码之后、下一小节标题之前，独占一行居中，默认 280pt；**不要用浮动图**——单元格里锚点会塌缩到顶部、多图互相重叠（1.3.7 实测踩过）。
- 流程图**必须按 A4 收尺寸**：`--svg` 默认输出按 pt 计的绝对尺寸（原图 580×980 会超出纸面宽 470pt）。直接加 `--max-width 470 --max-height 660`，脚本会等比缩小 `width`/`height` 并保留 `viewBox`（1.3.15 起，不用再手改 SVG 字符串）；缩完图内字号不得低于 7pt（低于就拆图）。原理见 `appendix-spec.md` §4.3。
- **VML 路径已弃用**：`build_report.py --flowchart` 与 `flowchart.py --embed` 仍能跑（兼容旧命令），但会打印 `[deprecated]` 警告——VML 在 WPS / 部分预览器里会退化成一行文字。新流程一律用 `make_report.py --figure` 或 `embed_png.py`。
- 第 1 步若用了临时基底，`--base <临时基底>.docx` 同样要带上。出图不需要 Graphviz（`--svg` 供目视核对，`--dot` 只作源码留档）。

### 第 5 步 · 填写实验结果（五）：小标题 + 真实运行截图

完整规范见 `references/result-section.md`，**动手前先读**。要点：

- **这一节是装配任务，不是写作任务**：写进 `五_实验结果` 字段；首行逐字照抄模板的「五、实验结果（包括设计效果、测试数据、运行结果等）」。
- **默认只写两样东西**：各子实验的小标题（`实验一`/`实验二`/`实验三`，与四、附录一致）＋ 该实验的运行截图。**不写任何描述文字**——不写「运行结果截图如下。」「依次与元素 … 比较」等引导语或结果摘要；括号里的「设计效果、测试数据、运行结果」是范围说明，不是四个必写小标题。用户明确要求写文字时才写，且只能依据真实运行输出，**不得编造**（第 1 步红线）。拿不到真实结果就留空并在交付说明里提示用户补。
- 小标题下可挂多张截图（一程序一张），图片嵌入型、独占一行居中；不写图注、不写文件名。`data.json` 里不要写图片标记，只有标题与小标题，例如 `"五、实验结果（包括设计效果、测试数据、运行结果等）\n实验一\n实验二\n实验三"`。
- **截图规范**：左侧 Code::Blocks 代码编辑器（行号 + 源码），右侧 **Code::Blocks 自带 `cb_console_runner.exe`** 的运行结果窗口（应能看到 `Process returned 0 …` 与 `Press any key to continue.`）；**不要用普通 cmd 窗口冒充**。按内容紧凑裁剪，去掉桌面、工具栏、管理/底部面板与大片空白，只留代码和运行结果。
- **Windows + Code::Blocks 17 环境（用户要求「用 Code::Blocks 运行并截图」时）**：

```bash
# ① 源码放到纯 ASCII 路径，编译并采集真实输出（g++ 驱动失败时自动降级 cc1plus→as→ld）
python "<skill-dir>/scripts/compile_codeblocks.py" --src-dir 源码 --bin-dir bin --input "3-3=data structure and algorithm" exam3-1 exam3-2 3-3

# ② 生成「左代码 + 右运行结果」紧凑并排 PNG（纯 ctypes，无 Pillow 依赖）
python "<skill-dir>/scripts/capture_results.py" --src-dir C:/path/to/src --bin-dir C:/path/to/bin --out-dir 截图 --job "exam3-1" --job "3-3=data structure and algorithm"

# ③ 以小标题为锚点嵌入第五节，推荐 440pt；可重复同一小标题
python "<skill-dir>/scripts/embed_png.py" --docx report.docx --cell 五_实验结果 --width 440 --image "实验一=截图/compact_exam3-1.png" --image "实验一=截图/compact_exam3-2.png" --image "实验二=截图/compact_3-3.png" --in-place
```

  其它环境或用户自己提供截图时，直接跳到 ③。`--src-dir` 必须纯 ASCII（Code::Blocks GUI 在中文路径下打不开文件）；脚本只结束自己启动的 IDE 与控制台进程，不会误杀用户已打开的 Code::Blocks。
- **验收**：`--verify` 的 `flowchart_images=+N` 会把附录流程图与本节截图一起计入，`N` 应等于两次 `embed_png.py` 的 `--image` 条数之和；`content_coverage` 对本节规则为 `([], 0)`，只写小标题不会触发 FAIL。交付前逐项目视核对 `references/result-section.md` §4 自检清单。

### 第 6 步 · 生成并填充实验小结（六）

- 写进 `六_实验小结` 字段；首行逐字照抄模板的「六、实验小结（包括收获、心得体会、注意事项、存在问题及解决办法、建议等）」。
- 正文必须**逐项覆盖**括号里的五个维度，缺一不可：
  1. **收获**：掌握了哪些结构 / 算法，对应到本次实验的具体内容；
  2. **心得体会**：实现与调试过程中的具体体会，不空泛；
  3. **注意事项**：编号、边界、溢出、连通性、重边等易错点；
  4. **存在问题及解决办法**：问题与改法成对写，写清楚怎么定位、怎么改；
  5. **建议**：对实验内容、指导书或后续改进的建议。
- 用学生自己的语气平实叙述，不堆套话（综上所述 / 首先其次 / 赋能闭环之类），不喊口号。末道清洗只清符号，**措辞质量由这一步自己把住**。
- **两种体例二选一**（详见 `references/writing-guide.md` §六）。**选哪个先看第 0 步的变体**，用户明确指定时以用户为准：
  - **变体 A → 体例 B（两级编号）**；**变体 B → 总述 + 分条**；**变体 C → 分块（收获 / 注意 / 问题 / 改进）**。变体与本节说法冲突时，以变体为准。
  - **体例 A（默认）**：5 个自然段连续排，每段开头加小标题（`收获：`、`心得体会：`、`注意事项：`、`存在问题及解决办法：`、`建议：`），不加序号，段序为「收获→心得体会→注意事项→存在问题及解决办法→建议」；六节句式库已按此输出。
  - **体例 B（学生常用体，定稿为两级编号）**：开头一段不带编号的总述，随后四个一级标题 `1. 实验收获与心得` `2. 注意事项` `3. 存在问题与解决方法` `4. 改进建议`（**编号后一个半角空格、末尾不加冒号**），每个标题下用 `（1）（2）…` 全角括号分条、一条一段、段间不空行；第 3、4 节每条以「问题名：」「短标签：」开头。每节 3～7 条，每条 40～110 字。用户说「添加编号」时就是指这一层。若某节只写一整段，则降级为 `1.实验收获与心得：` ＋一段，同一篇里两种粒度不混用。
  - 用户若贴了自己学校的样稿，**以样稿的标题措辞与顺序为准**，但要把样稿里的编号缺失、冒号缺失补齐，不照抄笔误。

### 第 7 步 · 去 AI 痕迹 + 检查格式错误

- **标准硬门禁**：`python "<skill-dir>/scripts/standard_gate.py" report.docx` 必须输出 `standard_gate=PASS rules=10 failed=0`（R1 四节四维度 / R2 六节≥2 维度 / R3 AI 腔词表 / R4 符号残留 / R5 句长≤150 / R6 字数 / R7 设计思想 150–250 字 / R8 步骤 6–8 条 / R9 步骤不编号 / R10 算法描述不编号+存储结构）。FAIL 就回到第 3、6 步改写，改到过为止。
- **相似度自检（防雷同）**：`python "<skill-dir>/scripts/anti_similarity.py" --check report.docx --profile style_profile.json --against <本人旧稿>`；没有档案时可只跑 `--corpus <交稿目录>`。`overlap[...] ... PASS` 才算过；WARN 换表达重写该段，FAIL 必须重写。
- **去 AI 痕迹（只清格式符号）**：清的是 `·`、emoji、弯引号、NBSP、成对 `**加粗**` 这类**排版痕迹**，**不改写措辞**，也不是用来规避查重或 AIGC 检测的——措辞质量由第 6 步自己把住。`--build` 默认已在写盘前自动清洗，也可对已有成品补跑：

```bash
python scripts/build_report.py --deai --docx report.docx --backup
python scripts/build_report.py --deai --docx report.docx --strict
```

  默认清 `·` 及中点 / 项目符号、emoji、弯引号、NBSP / 全角空格 / 零宽字符、框线、成对 `**加粗**`；箭头 `→`、破折号、省略号属 strict 组，默认保留（数据结构报告串流程的正常写法），要一并清用 `--strict`。**绝不碰 ASCII 语法字符**，代码里的 `int **pp`、`a1={{...}}`、`#include <iostream>` 原样保留；绝不用 NFKC。

- **检查有没有格式错误**（一条命令统一复核）：

```bash
python scripts/build_report.py --verify --docx report.docx
```

  必须看到：`tables=3 rows=[9, 2, 1]`、6 正文字段内容正确（三、实验设备与环境留空）、13 表单格为空白（占位符已清）或基底真实内容原样、`preserved=OK`（非正文部件逐字节保留；嵌 PNG 流程图新增的 `word/media/*`、`word/_rels/document.xml.rels`、`[Content_Types].xml` 会单独列为 `embedded-image parts (expected)`）、`flowchart_images=+N`（附录插了几张图，应等于 `--figure` 的条数）、`section_titles=PASS checked=6`（六节首行逐字等于模板标题）、`content_coverage=PASS sections=3 below=0`（`四` 要覆盖设计思想/算法描述/实验步骤/开发流程，`六` 至少命中 2 个维度；这是**提示项**，`WARN` 不影响 verdict）、`typography=PASS violations=0`（中文宋体 / 西文 TNR / 五号 / 固定 20 磅 / 段前后 0 行）、`deai_residual=CLEAN kinds=0 hits=0`，最后一行必须是 `verdict=PASS`。用了临时基底时同样带 `--base`。
  用自定义基底且标题措辞不同时，`--build` 与 `--verify` **都要**带 `--allow-title-mismatch`（1.3.16 起 verify 也认这个开关，输出 `section_titles=SKIP(--allow-title-mismatch, custom base titles accepted)`）；不带开关时仍是逐字严格校验、FAIL 并以 1 退出。**1.3.22 起**：`--sanitize` 会在基底旁写 `<基底>.titles.json` 记录原标题，`build` / `verify` 自动采用，用 sanitize 生成的基底通常不再需要这个开关。
  `flowchart_vml_groups` 只是兼容旧路径的诊断值：PNG 嵌图时恒为 `0`，VML 路径才是 `1`，不要拿它当验收门槛；判断「附录有没有图」看 `flowchart_images`。
  `--verify` 现在会在任一 FAIL 时以退出码 1 结束，`verdict=FAIL failed=...` 会列出失败项；不再需要人眼逐行数绿灯。
  结构自检（不依赖基底）：`python "<skill-dir>/scripts/build_report.py" --validate --docx report.docx`。旧版本（1.3.15 及更早）生成的报告如果 `--validate` 报「图片写在 a:pic 命名空间」，用 `--fix-namespace --docx 旧报告.docx --backup` 就地修复，查 XML 可解析、content-type 覆盖、关系不悬空、绘图 ID 唯一、图片命名空间正确，输出 `validate=PASS|FAIL`，FAIL 时退出码 1。需要看底层 XML 时用 `--unpack --docx report.docx --out unpacked/`，改完 `--pack --dir unpacked/ --out fixed.docx`（重打包会重新缩进，`preserved` 报 CHANGED 属预期）。
  任一 FAIL 先定位再改：`section_titles=FAIL` 说明某节首行没照抄模板（按提示里的 expected 逐字改 data.json，改完重跑 `--build`）；`typography=FAIL` 用 `python "<skill-dir>/scripts/build_report.py" --apply-typography --docx report.docx` 就地修复；`deai_residual` 有残留用 `--deai` 补跑；改完重跑 `--verify` 直到 `verdict=PASS`。

- 全绿后用 `present_files` 打开 docx（附 `flow.svg`），并说明代码 / 结果是否为用户本人内容、流程图是否经过 Word 目视确认、第五节截图是否补齐（未补的明确列出，不用文字冒充）。

## 更换 golden 样本

用户指定新的"一模一样"样本时，先用脱敏模式重建基底：

```bash
python scripts/build_report.py --sanitize --sample <新样本>.docx --out assets/report_base.docx
python scripts/build_report.py --verify --docx assets/report_base.docx
```

重建后按 `format-spec.md` 更新字段映射与首行文字（若新样本的表格结构不同）。若新样本的节标题措辞与内置基线不同，`--build` 会因首行契约报错，此时 `--build` 与 `--verify` 都加 `--allow-title-mismatch`（两个入口必须一致，否则破例产出的文件永远过不了校验），并同步更新 `format-spec.md` 的逐字表；不要删掉校验。若走 `--sanitize` 生成基底，1.3.22 起会自动记录原标题，无需手动加开关。

## 异常兜底话术

| 情况 | 处理方式 | 对用户的回复 |
|---|---|---|
| 缺姓名/学号/实验日期/实验序号 | **不用填**，这几格本来就由用户手写；直接生成 | "封面与表头的 13 个表单格按空白交付，请用 Word / WPS 自行填写" |
| `data.json` 解析失败（含 BOM、缺键） | 先看报错行号；BOM 已自动兼容，仍失败多为 JSON 语法或漏了 6 个正文字段之一 | "data.json 第 N 行解析失败 / 缺少 `四_实验设计方案` 字段，我按模板补一版再生成" |
| 大节首行不是模板标题 | `build()` 直接报 `section title mismatch`，按提示里的 expected 逐字改首行 | "第 X 节首行必须与模板完全一致（含括号里的要求文字），我已按模板改好" |
| 目标 docx 被 Word 占用、路径只读、无写权限 | 不重试覆盖，改输出到同目录新文件名（加 `_v2` 后缀） | "原文件正在被占用，已另存为 X，未覆盖任何文件" |
| 超出范围（要写实验 5、换课程、换题型） | 不硬套基底 | "本 Skill 的基底只对应实验 1-4；请提供新项目卡/新样本，我先重建基底再生成" |
| 用户要求装 Graphviz / 装依赖 / 上传 / 提交 | 一律不执行 | 说明零依赖路径已够用，并给出 `--svg` + 手动插入的替代方案 |
| VML 在 Word 里渲染异常 | 不再走 VML；改 `make_report.py --figure` 出 PNG | "已改用 PNG 图片嵌入，Word/WPS 都能显示；原图另存为 SVG 供核对" |

## 安全边界（显式写死）

**不自动删除用户文件、不安装任何依赖、不对外发送消息/邮件、不上传或发布、不提交仓库、不写 `~/.dsh`。**
只在本机生成 `.docx` / `.svg` / `.gv` / `.png`；输出路径由用户指定，默认不覆盖已有文件。第 5 步的截图脚本只在用户明确要求时启动本机 Code::Blocks 与控制台进程，且只结束自己启动的进程，不 `taskkill /IM` 误杀用户已打开的 IDE。

## 工程特性（对齐 RempleXI/word-docx-writer，已逐条核实）

| 特性 | 本 Skill 状态 | 核实说明 |
|---|---|---|
| 保留封面/目录/页眉页脚，只替换正文 | ✅ 已实现且更强 | 整份模板原样保留，只改 6 个正文字段；`--verify` 逐字节核验 |
| 内置 `SKILL.md` + `AGENTS.md` | ✅ 已具备 | 根目录两份，`AGENTS.md` 面向 Codex / DSH |
| DSH 插件入口 | ✅ 已具备 | `dsh/PLUGIN.md` + SKILL.md 采用 DSH/Claude Skills 格式；**不自动写 `~/.dsh`** |
| MIT 许可证 | ✅ 已具备 | `LICENSE`；第三方 `skills/word-flowchart/LICENSE` 原文保留 |
| OOXML 路径不需 python-docx | ✅ 已具备 | 纯标准库；插图走 `<wp:inline>` PNG（1.3.5 起不再用 VML），比原仓库（COM 需 pywin32）依赖更少；只有 `--png` 需 Pillow |

**纠偏（上一轮表述过度的地方，以官方文件为准）**：
- 原仓库所谓的"DSH 入口"其实是 AGENTS.md 里一句「SKILL.md（DSH / Claude Skills 格式）」，
  并不是独立的插件目录；本包才把它显式落成 `dsh/PLUGIN.md`。
- 原仓库 AGENTS.md 写「许可证 MIT，见 LICENSE」，但 GitHub API 列出的根目录文件中
  **未见 LICENSE 文件**；本包已补上真实 LICENSE 文本。
- 原仓库并非"零依赖"：SKILL.md 第七节明确列出 `pywin32`、`Pillow`。

## 引入的第三方流程图 Skill

`skills/word-flowchart/`：来自 WEN-JY/academic-research-skills（MIT，© 2026 wen-jy），
原文下载、未改写，来源与核实结论见 `skills/word-flowchart/SOURCE.md`。
作为**规范来源**保留；实际出图走本包零依赖的 `scripts/flowchart.py`（本机无 Graphviz）。

## 自检

- `tests/coverage.md`：三十阶段坏样本实测与覆盖表（含流程图、连接点与回环路由、保留部件、正文排版与段落缩进/大纲/方向、末道去 AI 痕迹、首行契约与 verify 退出码、一条命令出成品、嵌图原子写、SVG 限高、文本差异化安全模式）。
- `tests/REGRESSION-1.2.2.md`：1.2.2 定版回归证据汇总（11 项缺陷前后对照、改动范围、全量实测输出）。
- `KNOWN_ISSUES.md`（根目录）：缺陷的修复状态与未验证项（含 1.3.12 的首行校验与编码修复）。
- `CHANGELOG.md`（根目录）：1.0.0 起的完整变更历史；本文件只留当前版本摘要。
- 每次修改脚本或基底后，重跑 `python tests/run_checks.py`，确认覆盖表没有退化项；
  再用 `python tests/audit_defects.py` 复核「确认缺陷 0 项」。
- `tests/review.md`：11 维评分与 P1/P2/P3 清单（**停在 1.2.2，为历史档案**，当前状态以本文件和 `KNOWN_ISSUES.md` 为准）。

## 版本历史

当前 **1.3.42**（新增通用实验报告生成助手入口与“为什么引导到通用项目”的说明；不改变数据结构实验 1–4 的流水线与模板）。完整历史见 `CHANGELOG.md`。

- **1.3.32**：新增 `scripts/anti_similarity.py`（防雷同）——`--learn` 学个人文风档案、`--check` 比对文风偏离与 n-gram 重合、`--corpus` 班级两两审计；阶段 48/49。
- **1.3.31**：新增「第 5 步 · 填写实验结果（五）」与 `references/result-section.md`（默认只写小标题 + 截图、用户可指定才写文字、绝不编造运行结果）；新增 `scripts/compile_codeblocks.py`（g++ 驱动失效自动降级 cc1plus→as→ld）、`scripts/capture_results.py`、`scripts/win_capture.py`；description / 定位 / 阶段编号 / 交叉引用 / 资源 / 安全边界同步。
- **1.3.30**：`compile_check` 按段落提取附录（不再拼成一行），分隔正则支持「实验一 描述（x.cpp）」这类带后缀标题；阶段 47、审计 D-13。
- **1.3.29**：`--split-title` 默认保留文档原标题，不再自动补成内置样本的「（格式：宋体…）」；需要补全时显式加 `--complete-titles`；阶段 44 更新。
- **1.3.28**：`fit_canvas()` 对负坐标做平移，`left_loop` 不再画到画布左侧之外；阶段 46。
- **1.3.27**：新增 `--inspect --split-title [--out-data]` 拆「标题+正文连写」并生成 data.json 骨架；新增 `--compile-check`（有 g++/clang++ 时逐段 `-fsyntax-only`，无编译器时明确 SKIP）；阶段 44/45。
- **1.3.26**：`title_mismatches()` 只校验 skill 真正写入的节，三节自定义标题（如「三、实验设备与环境（软件）」）不再被判 FAIL；阶段 43。
- **1.3.25**：按附录代码推断语言，自动填写「三、实验设备与环境」（C++→Code::Blocks、Java→IntelliJ IDEA 等），`--no-device-autofill` 可关闭；阶段 42。
- **1.3.24**：`--sanitize` 的旁车升级为 v2，额外记录「三」里用户已填的内容，sanitize→build 不再丢失；`data.json` 里写「三」会打印警告说明被忽略；阶段 41。
- **1.3.23**：`clear_form_placeholders()` 对大节格只清正文、保留标题，修复「三、实验设备与环境」整格被清空后连标题都丢失；`verify` 新增标题缺失检查；阶段 40。
- **1.3.22**：`--sanitize` 把样本原标题写进 `<基底>.titles.json`，标题措辞不同的自定义基底不再需要 `--allow-title-mismatch`；`flowchart.norm_spec()` 按节点与通道包围盒自动扩展画布并打印 `[warn]`；阶段 38/39。
- **1.3.21**：章节单元格只有标题一段时，`set_cell_section()` 在源头剥掉正文模板的 `b`/`bCs`，`--no-typography` 下也不会整节加粗；阶段 37。
- **1.3.20**：新增 `--fix-namespace --docx X [--backup]`，把旧产物里的 `a:pic` 图片容器改回 `pic:pic` 并重跑 `--validate`；阶段 36。
- **1.3.19**：正文段显式 `b=0`（盖住样本/样式继承的粗体），各节标题段只把段前/段后归零、字体字号与加粗保持样本原样；`check_typography` 同步新增两项检查。
- **1.3.18**：新增 `--validate`（不依赖基底的结构校验：XML、content-type、关系、绘图 ID、图片命名空间）与 `--unpack/--pack` 调试往返。
- **1.3.17**：新增 `--inspect`（打印表格/单元格与内置 key 映射，换模板先扫槽位）与 `content_coverage`（四/六节维度覆盖提示，`WARN` 不影响 verdict）。
- **1.3.16**：`--allow-title-mismatch` 现在同时作用于 build 与 verify（破例产物 verify 输出 `section_titles=SKIP(...)`，不带开关仍是严格 FAIL）；修正嵌图命名空间（`pic:pic` 而非 `a:pic`）与 `wp:docPr` / `pic:cNvPr` 全文档唯一。
- **1.3.15**：`description` 补负向边界并把「去 AI 痕迹」写准；JSON / 文件错误给可读提示；`--svg --max-width/--max-height` 自动按 A4 收尺寸；`diversify --text data.json` 只改正文行、跳过首行并自校验；测试在受限 token 下可跑；`pick_variant` / `run_checks` 不再往技能目录写。
- **1.3.14**：变体与模板/指南对齐（A 分条、B/C 整段）；附录顺序从变体里摘除；`dsh/PLUGIN.md` 改成与机器无关的安装说明；版本历史移出本文件。
- **1.3.13**：流程图收成一条路（新增 `make_report.py`，VML 弃用，`embed_png` 原子写，`flowchart_images` 判据）。

## 资源

- `scripts/make_report.py`：**一条命令出成品**（1.3.13 起，推荐入口）——填表 → 套排版 → 按 `--figure 标题=spec.json[:宽度]` 渲染 PNG/SVG → 插进附录 → 跑 `--verify`；`verdict=FAIL` 时退出码 1。
- `scripts/build_report.py`：OOXML 直接填充器，支持 `--sanitize` / `--build` / `--verify` / `--list-fields` / `--flowchart`（**已弃用**，VML）/ `--inspect` / `--unpack` / `--pack` / `--dir` / `--validate` / `--fix-namespace` / `--allow-title-mismatch` / `--no-typography` / `--apply-typography` / `--deai` / `--no-deai` / `--strict`。`atomic_write_package()` 供嵌图脚本复用，加/改部件也是原子替换。
- `scripts/flowchart.py`：零依赖标准流程图生成器（`--list-shapes` / `--dot` / `--svg` / `--embed`（**已弃用**，VML）/ `--png` / `--pptx` / `--scale`）。`--png` 与 `--pptx` 转交 `export_figures.py`，只出 SVG 时仍是零依赖。11 种路由规则含 `right_loop_top`（1.3.1+），`connector` 在 SVG / VML 均按圆圈绘制。
- `scripts/export_figures.py`：把同一份 spec 导出 **SVG / PNG / PPTX**，几何与 Word 里的图逐点一致；PPTX 为原生可编辑图形。可选 `--scale` / `--font` / `--font-size` / `--stroke`。
- `scripts/build_appendix.py`：按附录规范由清单 JSON 生成附录 Markdown 源文本（HTML 预览需显式 `--out-html`，默认不出），并自检有没有混进「附录（包括作品…）」「运行结果」等规范外文字。
- `scripts/embed_png.py`：把 PNG 流程图作为真正图片插入 docx 指定单元格（`--docx X --cell 附录 --image 标题前缀=图.png[:宽度pt]`，可重复，`--in-place` 可加 `--backup`），图片为**嵌入型**（inline），插在对应源码之后、下一小节标题之前，默认 280pt，Word/WPS 100% 显示。`--cell 五_实验结果` 同样适用（推荐 `--width 440`）。1.3.13 起走 `atomic_write_package()`，失败不会损坏目标文件；模块入口 `embed_images()` 供 `make_report.py` 复用。
- `scripts/compile_codeblocks.py`：Windows + Code::Blocks 自带 MinGW 下编译实验源码并采集真实运行输出（`--src-dir` / `--bin-dir` / `--input NAME=TEXT`），`g++` 驱动失效时自动降级 `cc1plus → as → ld`；产出 `<name>.exe` 与 `<name>_output.txt`。
- `scripts/capture_results.py`：生成「左 Code::Blocks 代码 + 右 `cb_console_runner.exe` 运行结果」紧凑并排 PNG（`--src-dir` 纯 ASCII / `--bin-dir` / `--out-dir` / `--job NAME[=INPUT]` 可重复）；依赖同目录的 `win_capture.py`。
- `scripts/win_capture.py`：纯 ctypes 截图工具（BitBlt / `PrintWindow(PW_RENDERFULLCONTENT)` + 手写 PNG），零依赖，`capture_results.py` 的底层模块，也可单独 `python win_capture.py out.png` 抓全屏。
- `scripts/anti_similarity.py`：**防雷同**（1.3.32 起）——`--learn` 学个人文风档案、`--check` 比对文风与 n-gram 重合、`--corpus` 班级两两审计；只统计四/六两节，只存统计量不存原文。
- `scripts/render_sections.py`：按 seed 从 `references/phrasebook.json` 渲染四/六两节（`--facts facts.json --seed N --out sections.json`）。
- `scripts/standard_gate.py`：实验报告标准硬门禁（R1–R10，FAIL 退出码 1）。
- `references/phrasebook.json`：四节 4 槽 + 六节 5 槽的句式骨架库（9 槽 × 4–5 条）。
- `serialize_document()`（在 `build_report.py`）：序列化时补回 `mc:Ignorable` 引用的 xmlns 声明，防止 Word 判文件损坏。
- `scripts/model_diagram/`：内置的流程图渲染器（来自 `flowchart-model-diagram` v1.0.0），提供 PNG/PPTX 输出与文本度量；两处对边标签的向后兼容改动见其 `SOURCE.md`。
- `assets/report_base.docx`：脱敏后的 golden 基底。
- `assets/example_data.json`：脱敏示例数据。
- `assets/flowchart_example.json`：复刻示例图的流程图 spec（1.2.1 起「结束」居中下方、默认无红色标题）。
- `assets/design_section_template.html` / `.md`：第四节「实验设计方案」**可直接填写的模板**（1.2.5 起）。HTML 版为 A4 版面，灰色 `.hint` 填写提示打印时自动隐藏；含三个子实验槽位与四节骨架。
- `assets/design_section_plain_sample.html`：单一实验的**已填样例**（实验二 稀疏矩阵普通转置）。
- `assets/design_section_sample.html`：多题目场景的版式参考（`4.1 / 4.1.1` 三级编号）。
- `references/project-card.md`：实验 1-4 原始要求。
- `references/format-spec.md`：逐格格式规格与标题怪癖。
- `references/writing-guide.md`：写作指南与诚信红线。
- `references/sample_fulltext.md`：golden 样本全文。
- `references/flowchart-standard.md`：GB/T 1526 标准程序流程图规范。
- `references/appendix-spec.md`：**第七项附录的内容边界与出图规范**——只保留标题/流程图/源码、代码注释政策（每函数一行、4%～8%）、A4 尺寸换算、SVG/PNG/PPTX 三格式用法、交付前自检清单。
- `references/result-section.md`：**第五节实验结果的内容边界与操作步骤**——默认只写小标题 + 真实运行截图、不写描述文字；左代码右 Code::Blocks 运行结果的截图规范；编译→截图→嵌入→校验四步命令与交付自检清单。
- `skills/word-flowchart/`：引入的第三方 Skill（MIT，原文 + 来源记录）。
- `AGENTS.md` / `LICENSE` / `dsh/PLUGIN.md`：工程与合规文件。
