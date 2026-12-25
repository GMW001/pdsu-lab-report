# 11 维评分（1.2.2）

证据以原文引用或文件位置为准，空泛好评不计分。本 Skill 目标为"自己能用"，不上架，因此上架合规维只作记录。

- **1.1.0 变更**：引入 GitHub 的 `word-flowchart`（MIT）、补齐标准流程图规范与零依赖生成器、对齐 `word-docx-writer` 工程特性（AGENTS.md / LICENSE / DSH 入口 / 保留部件核验）、修复 1.0.0 的两项 P2。
- **1.2.0 变更**：新增正文排版规范（中文宋体 / 西文 Times New Roman / 五号 / 固定 20 磅 / 段前后 0 行），`--build` 默认应用，`--no-typography` 保留样本原样，`--apply-typography` 就地修复，`--verify` 输出 `typography=PASS/FAIL`；九阶段坏样本 **9/9 通过**。
- **1.2.1 变更（用户反馈修正）**：流程图「结束」从右侧折回中轴正下方（新增 `down_left_down` 连线规则）；默认关闭红色「流程图」标题（教材原图有，但 Word 报告里是重复图题）。分数不变，仅补充实测证据。九阶段坏样本仍 **9/9 通过**。
- **1.2.2 变更（交接审查定版，2026-12-03）**：修复交接包登记的 **11 项确证缺陷 D-01~D-11**，新增产物定稿前的「去 AI 痕迹」末道步骤与 `--deai` / `--no-deai` / `--strict` 开关；回归从九阶段扩到**二十阶段**，覆盖表 20 行全部「通过」，独立审计报「确认缺陷 0 项」。本版仅修缺陷、加末道清洗，**不改变功能与格式基准**（`assets/report_base.docx` 未改动），故下表评分沿用 1.2.0 / 1.2.1 数值；证据列中涉及版本与阶段数的表述已更新为当前状态。完整前后对照见 `tests/REGRESSION-1.2.2.md`。

| 维度 | 1.0.0 | 1.1.0 | 1.2.0 / 1.2.1 / 1.2.2 | 证据 |
|---|---|---|---|---|
| 1 触发准确性 | 8 | 9 | 9 | `description` 补"按宋体五号固定20磅排版"；`## 触发说法` 9 条。仍未显式写"不用于数据库课程设计报告"，扣 1 分。 |
| 2 结构规范 | 10 | 10 | 10 | frontmatter `version: "1.2.2"` / `license: MIT`；`AGENTS.md`、`LICENSE`、`dsh/PLUGIN.md`、`skills/word-flowchart/` 齐备；交接时 `quick_validate.py` → `Skill is valid!`（该工具在交接包外层，本包不含，1.2.2 未重跑）。 |
| 3 内容成品度 | 9 | 10 | 10 | `references/format-spec.md` 新增「正文排版规范」换算表（21 半点 / 400 twips / 0 行）；`outputs/` 有 v1.2 带流程图 demo。 |
| 4 流程可执行性 | 9 | 10 | 10 | 工作流 7 步（含「5. 去 AI 痕迹」）；二十阶段覆盖表 20 行全部「通过」；本地编辑器 `open_file` + `doc_resolve_document_structure` 独立抽验通过。 |
| 5 输出规范 | 10 | 10 | 10 | `format-spec.md` 逐字列出章节首行、20 字段映射、`[9,2,1]` 与排版规范 OOXML 落点；`flowchart-standard.md` 列出 GB/T 1526 六符号表。 |
| 6 异常兜底 | 7 | 10 | 10 | `## 异常兜底话术` 5 种情况；阶段 3、6、12、14、15 实测异常路径；`typography=FAIL` 会列出前 5 条违规并给出修复命令；1.2.2 新增同路径保护、参数组合校验与写入失败回滚。 |
| 7 脚本质量 | 9 | 10 | 10 | 两个脚本均纯标准库；`ordered_child()` 按 OOXML schema 顺序插入元素；1.2.2 起就地覆写统一走 `atomic_replace_docx()`（同目录临时文件 + `os.replace`），并按 `importlib.util` 显式加载 `flowchart.py`。 |
| 8 安全边界 | 8 | 10 | 10 | `## 安全边界` 显式写死；`--apply-typography` / `--deai` / `--embed` 是仅有的会原地改写用户指定 docx 的入口，需用户显式传 `--docx`，且支持 `--backup`。 |
| 9 语言体验 | 8 | 9 | 9 | 规格与纠偏用表格；1.2.0 新增"为什么必须显式写入"解释样本混搭。VML / OOXML 术语未逐条展开，扣 1 分。 |
| 10 维护性 | 9 | 10 | 10 | 覆盖表随脚本自动重写；`TYPO` 常量集中管理数值；阶段 9 同时验证 `--no-typography` 未退化；1.2.2 新增「一项缺陷一条专属坏样本」，判定尽量改为真实行为验证而非静态扫描。 |
| 11 上架合规 | 5 | 6 | 6 | 真实 `LICENSE`（MIT）与第三方 LICENSE 原文齐备；仍未跑 `package_kit.py` 预检、未填多语言枚举字段。目标不含上架，仅记录。 |

## 修复清单

- **P1（不修不能用 / 安全风险）**：无。
- **P2（1.0.0 遗留，1.1.0 已全部修完）**：
  1. ✅ 补异常兜底话术 → `SKILL.md ## 异常兜底话术`（5 种情况 + 对用户回复）。
  2. ✅ 把"以上都不涉及"落成文字 → `SKILL.md ## 安全边界（显式写死）` + `AGENTS.md` 红线第 6 条。
- **P2（1.2.0 新增，已修完）**：
  1. ✅ 用户给定的正文排版规范与 golden 样本混搭格式冲突 → 新增 `apply_typography()` / `check_typography()`，默认应用、可关闭、可就地修复，并在 `format-spec.md` 说明范围与原因。
  2. ✅ `--verify` 曾把 C++ 初始化列表 `a1={{1,0,3,0},...}` 误判为占位符 → 改为只匹配 20 个字段的精确 `{{字段名}}`。
- **1.2.2 已修完的 11 项确证缺陷（交接审查登记，逐项有专属坏样本）**：
  - P1：D-01 XML 非法控制字符静默损坏 docx、D-02 `.gv` 非合法 Graphviz、D-03 `--out == --base` 截断基底。
  - P2：D-04 无效章节名静默回退、D-05 参数组合 `TypeError`、D-06 `verify()` 判定被正文绕过、D-07 就地覆写无原子替换/无备份、D-08 测试硬编码 Administrator 路径。
  - P3：D-09 `rule=down` 斜线违反正交、D-10 `preserved` 只比 13/26 部件、D-11 `build()` 裸 import 依赖 `sys.path`。
  - 逐项「现象 / 根因 / 修复方式 / 改后验收证据」见根目录 `KNOWN_ISSUES.md`；改动范围与全量实测见 `tests/REGRESSION-1.2.2.md`。D-12 复核后降级为非缺陷（首行契约已文档化，仅缺运行时校验），本版未实现。
- **P3（锦上添花，等用户点头）**：
  1. 跑一次上架包预检并补多语言字段。
  2. 补蓝色文档头像图片资产（本版仍只有风格约定）。
  3. 用 Word / WPS 目视确认 VML 浮动绘图的环绕方式；若需严格内联，改用 `--svg` 手动插入或调整 `v:group` 的 position 策略。
  4. 在 Word 里打开产物，目视确认「段落」对话框显示「段前 0 行 / 段后 0 行 / 固定值 20 磅」；本机无 COM 目视通道，目前只核到 OOXML 数值。
  5. 安装 Graphviz 后用 `dot -Tsvg` 实渲染 `--dot` 产物（1.2.2 已修成合法 digraph，但本机无 `dot`，未实渲染）。
  6. 补 D-12 的首行运行时校验（健壮性建议，非缺陷）。

## 口径纠偏记录（2026-12-03，以官方文件为准）

| 上一轮说法 | 核实结果 |
|---|---|
| "内置 DSH 插件入口" | 原仓库 AGENTS.md 原文是「SKILL.md（DSH / Claude Skills 格式）」，指**格式约定**，不是独立插件目录；本包才显式落成 `dsh/PLUGIN.md`。 |
| "MIT" | 原仓库 AGENTS.md 写「许可证 MIT，见 LICENSE」，但 GitHub API 列出的根目录文件中**未见 LICENSE**；本包已补真实 LICENSE 文本。 |
| "OOXML 路径不需要 python-docx" | ✅ 主体成立，但原仓库 SKILL.md 第七节明确列出 `pywin32`、`Pillow` 依赖（插图/COM）；本包连插图都走 VML，依赖面更小。 |
| "保留封面/目录/页眉页脚，只替换正文" | ✅ 核实属实（定位首个标题 1 段落与末尾 `sectPr`）；本包更彻底：整份样本原样保留，只改 20 个单元格，`--verify` 逐字节可验。 |
| "样本本身即符合宋体五号固定20磅" | ❌ 不成立。`docDefaults` / `Normal` 样式确实是宋体 + TNR + 21 半点，但各节段落被显式覆盖成 `宋体小四 24`、`微软雅黑 21`、`line=312 auto`、`before/after=100 + Autospacing` 等；必须生成时强制写入。 |

## 1.2.1 用户反馈修正记录

| 反馈 | 核实 | 落地 |
|---|---|---|
| 「结束」应在中间下方 | 旧 spec `end.x=370` 与 `output.x=370` 同列，确实偏右 | 改 `end.x=200 == check.x`；新增 `down_left_down` 规则（下→左→下）折回中轴，不穿节点；`assets/flowchart_example.json` 画布 470×560 |
| 为什么图里有「流程图」三个字 | 教材原图顶部确有红色艺术字标题，1.1.0 按"一模一样"照搬；`flowchart-standard.md` 第 1 节有记录 | 默认 `title=""`，`to_svg()` / `vml_paragraph()` 条件渲染；需要复刻原图时 spec 写 `"title": "流程图"` |

阶段 7 增强为 7 项断言：`lines=12`、`end.x == check.x`、VML 文本中无「流程图」。

## 独立交叉抽验（1.2.0 / 1.2.1）

- 用与 `check_typography()` 不同的通道复核：解压 `word/document.xml` 后按正则/独立脚本抽样统计 `w:rFonts`、`w:sz`、`w:spacing` 取值。
- 用本地编辑器 `open_file` + `doc_resolve_document_structure` 打开 v1.2 / v1.3 产物，确认表格结构与流程图文本框未退化。
- 1.2.1 追加：独立解析 v1.3 的 VML —— `结束` 与 `判断框` 中心 x 均为 200（居中）、`输出 S` 为 370（右侧）、VML 文本仅 9 个（开始/输入 N/N > 0 ?/S = S + N/N = N - 1/输出 S/结束/是/否，**无「流程图」**）、`vml_lines=12`、`groups=1`；本地编辑器同样只解析出 9 个 TextBox。
- 自报结果不采信：以上均来自产物本身，不是脚本自述。

## 1.2.2 定版回归证据（摘要）

- `py_compile` 4 个脚本 OK；`tests/run_checks.py` 覆盖表 20 行全部「通过」；`tests/audit_defects.py` 报「确认缺陷 0 项」。
- 正常生成 + `--verify`：`tables=3 rows=[9, 2, 1]`、`flowchart_vml_groups=1`、`preserved=OK parts=25/26`、`typography=PASS body_paragraphs=389 violations=0`、`deai_residual=CLEAN`。
- 去 AI 痕迹专项：脏数据默认生成清掉 `·` / emoji / 弯引号 / NBSP / 成对 `**加粗**`，`int **pp` 与代码字面量原样保留；`--no-deai` 对照证明默认确实在做事；`--deai --backup` 生成 `.bak`；`--strict` 才清 `→`。
- 完整日志、11 项前后对照、改动范围与回滚方式：`tests/REGRESSION-1.2.2.md`。

## 未验证 / 不宣称

- 本机 **无 Graphviz `dot` / `neato`**，不宣称"已渲染 PNG"；1.2.2 的 `--dot` 已输出合法 digraph 源码并通过语法断言，但**未实渲染**。
- 本机 **无 Word COM 目视通道**，不宣称 VML 渲染 100% 保真；已验证的是 zip/XML 合法、编辑器可解析、文本框文字正确、表格不退化。
- 未宣称"Word 段落对话框目视显示已确认"；OOXML 属性与对话框数值一一对应，但目视确认仍需用户在 Word / WPS 里完成。
- `run_checks.py` 输出的是**覆盖表逐行「通过」**，不是单独的「20/20 PASS」汇总行；本文按实际输出表述，不把概括当脚本自报。
