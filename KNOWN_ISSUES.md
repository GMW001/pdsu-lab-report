# 已知缺陷与未验证项（dsa-lab-report 1.4.2）

> **1.4.2 示例修订**：删除示例正文里两条虚构的“初版调试问题”，改为如实说明
> “本次实验未记录到需要单独说明的问题”；写作指南“不编造”的要求不变。
>
> **1.4.1 编号变更**：算法描述与实验步骤按用户要求改为逐条编号；`standard_gate.py` 的
> R7/R8 已反转为缺少编号即 FAIL。详见 `CHANGELOG.md` 1.4.1。
>
> **1.4.0 写作口径变更**：`references/phrasebook.json` 句式库与 `scripts/render_sections.py`
> 随机选句渲染已删除，第四、六节改为作者原文 + `compose_sections.py` 装配；
> `standard_gate.py` 取消字数/段长/步骤条数硬门槛，改为 8 条硬门禁（详见 `CHANGELOG.md` 1.4.0）。
> 下文提及 1.3.33 句式库的条目为历史记录，不代表当前实现。

> **1.3.31 新增 · 未验证项**：第 5 步的 `compile_codeblocks.py` / `capture_results.py` 只在
> Windows + Code::Blocks 17（自带 TDM-GCC 5.1.0）实机冒烟通过；其它 IDE 版本、macOS / Linux
> 及用户自备截图路径未做 GUI 实测，规范里的环境差异段落已注明降级方式。
>
> **1.3.30 修复 · D-13**：`--compile-check` 把附录拼成一行且只认独立标题，导致带描述标题的附录只切出 1 段、误报 FAIL。现按段落拼接并放宽标题匹配。
>
> **1.3.29 修复**：`--split-title` 默认保留原标题，补全需 `--complete-titles`。
>
> **1.3.28 修复**：`fit_canvas()` 平移负坐标，`left_loop` 不再越界。
>
> **1.3.27 新增**：`--split-title` 拆首行并生成 data.json 骨架；`--compile-check` 有编译器才验证，无则 SKIP。
>
> **1.3.26 修复**：`title_mismatches()` 只校验 6 个填充节，三节自定义标题不再误判。
>
> **1.3.25 新增**：按附录语言自动填三节编程环境（`--no-device-autofill` 可关）。
>
> **1.3.24 追加修复**：`--sanitize` 旁车升级 v2，保留三节已有内容；`data.json` 里的「三」会告警说明被忽略。
>
> **1.3.23 追加修复**：`clear_form_placeholders()` 对大节格保留标题，「三、实验设备与环境」不再整格被清空。
>
> **1.3.22 追加修复**：① `flowchart.norm_spec()` 自动扩展画布，回环通道不再被裁；② `--sanitize` 写 `<基底>.titles.json`，自定义基底无需 `--allow-title-mismatch`。
>
> **1.3.33 新增**：句式库 `phrasebook.json` + `render_sections.py`；标准硬门禁 `standard_gate.py`。
>
> **1.3.32 新增**：`scripts/anti_similarity.py` 防雷同（文风档案 + n-gram 审计 + 班级 corpus）。
>
> 状态：**D-01~D-12 全部修复**。
> 2026-12-03 定版：独立审计 `tests/audit_defects.py` 报「确认缺陷 0 项」，
> `tests/run_checks.py` 的**五十一阶段**覆盖表在 `tests/coverage.md` 中逐行标注「通过」。
> 本文保留每项缺陷的原始现象与根因作为历史取证，并补上「修复方式 / 验收证据」对照。
> 完整实测输出、改动范围与回滚方式见 `tests/REGRESSION-1.2.2.md`。
> 修复分五步完成，每步补专属坏样本并做改前/改后对照；产品代码改动仅限
> `scripts/build_report.py`、`scripts/flowchart.py` 两个脚本（1.3.13 起另有 `embed_png.py`、`make_report.py`）。
>
> **1.3.20 追加能力（2026-12-03，救旧文件）**：
> `--fix-namespace --docx X [--backup]` 把 1.3.15 及更早产物里的
> `a:pic` / `a:nvPicPr` / `a:cNvPr` / `a:cNvPicPr` / `a:blipFill` / `a:spPr`
> 改回 `pic:*`（每张图 6 个元素），写完立即 `--validate`；正确格式的文件不改写。
>
> **1.3.19 追加修复（2026-12-03，用户实测两处排版）**：
> ① 正文段显式写 `b=0` / `bCs=0`：基底由 sanitize 克隆而来，若样本该节第一个正文段是小标题
> （如「实验一」），克隆出的 body 模板带 `<w:b/>`，整节正文全变粗；样式也可能带粗体。
> ② 各节标题段新增 `apply_heading_spacing()`，只把段前/段后与自动间距归零（样本标题段带
> `beforeAutospacing=1`，Word 显示为「自动」），字体字号加粗保持样本原样。
> `check_typography()` 同步新增「正文被加粗」与「标题段段前/段后不为0」两类检查。
>
> **1.3.18 追加能力（2026-12-03，不依赖基底的自检）**：
> ① `--validate --docx X`：查 XML 可解析、content type 覆盖、关系不悬空、绘图 id 唯一、
> `graphicData(picture)` 首子元素是 `pic:pic`；输出 `validate=PASS|FAIL`，FAIL 退出码 1。
> ② `--unpack` / `--pack`：摊开部件（保留原 xmlns 前缀）与重新打包（保留目录条目），
> 供调试；重打包会重新缩进 XML，`preserved` 报 CHANGED 属预期。
> ③ `register_namespaces()` 跳过 ET 内部的 `ns0` / `ns1` 前缀，修复往返后
> "Prefix format reserved for internal use" 崩溃。
>
> **1.3.17 追加能力（2026-12-03，先看清再动手）**：
> ① `--inspect --docx <模板>` 打印表格/行/单元格网格与内置 key 映射（`--json` 出机器可读版），
> 换学校模板时先扫槽位再决定要不要 `--sanitize`。
> ② `--verify` 新增 `content_coverage=PASS|WARN`：四节要求四个维度齐全、六节至少命中 2 个维度、
> 五节非空；只统计首行标题之后的正文。**提示项，不进 verdict**，避免误杀变体与各校措辞。
>
> **1.3.16 追加修复（2026-12-03，两处开关/输出不符）**：
> ① `--allow-title-mismatch` 此前只作用于 build，破例产出的文件 verify 仍判 FAIL 并退出 1；
> 现 `verify(..., allow_title_mismatch=True)` 输出 `section_titles=SKIP(...)` 并通过，不带开关仍严格。
> ② `embed_png` 生成的图片把 `pic:pic` 等元素写成了 `a:*`（命名空间错误，WPS 可能显示空白框），
> 且 `wp:docPr` / `pic:cNvPr` 的 id 取自 media 序号、换基底可能撞号；现改为 `pic:*` + 全文档最大 id + 1。
>
> **1.3.15 追加变更（2026-12-03，触发边界与健壮性）**：
> ① `description` 补负向边界（不用于课程设计/毕业论文/其他课程实验），并写明「去 AI 痕迹」
> 只清符号、不改措辞、不规避查重；② JSON / 文件错误改成一行可读提示（含行列号），
> CLI 不再甩 traceback；③ `flowchart.py --svg --max-width/--max-height` 自动按 A4 收尺寸，
> 补 spec 字段速查表（`x`/`y` 是**中心**坐标）；④ `diversify.py --text data.json` 只改正文行、
> 跳过首行、自校验 JSON，命名表补稀疏矩阵；⑤ 测试改用 `tests/support.py::make_tmp()`
> 在受限 token 下可跑；⑥ `pick_variant.py` 拒绝写技能目录、`run_checks.py` 写覆盖表失败只警告。
>
> **1.3.14 追加变更（2026-12-03，只改文档，不动逻辑）**：
> ① 变体与模板/指南对齐——`design_section_template.*` 与 `writing-guide.md` 的
> 「设计思想不分点」绝对硬规则改为「默认 B/C 整段、变体 A 分条」，`SKILL.md` 明确变体优先。
> ② 附录顺序从变体里摘除（工具只支持「源码 → 流程图」），`variant_B.json` 与 README 同步。
> ③ `dsh/PLUGIN.md` 改成与机器无关的 PowerShell 安装说明（原写死 `C:\Users\Administrator\...`
> 与 `mkdir -p` / `cp -r`，本机直接跑不了），并补验证与卸载步骤。
> ④ `SKILL.md` 的 1.0.0～1.3.13 历史移到 `CHANGELOG.md`，主文件只留当前版本摘要。
>
> **1.3.13 追加修复（2026-12-03，流程图收成一条路）**：
> ① 新增 `scripts/make_report.py`：`--data/--out/--figure` 一条命令串完 build → 渲染
> PNG/SVG → 插附录 → verify，`verdict=FAIL` 返回 1；PNG/SVG 落到 `<out>_figures/`。
> ② VML 路径（`build_report.py --flowchart`、`flowchart.py --embed`）降为弃用，运行时会打印
> `[deprecated]` 警告；`verify` 新增 `flowchart_images=+N` 作为「附录有没有图」的判据
> （PNG 路径下 `flowchart_vml_groups` 恒为 0，不能当门槛）。
> ③ `embed_png.py` 改走新增的 `atomic_write_package()`：它能新增部件，而
> `atomic_replace_docx()` 只能替换已有部件——所以 1.3.5~1.3.12 期间它是唯一直接
> `ZipFile(out,'w')` 的脚本，D-07 没覆盖到。现在补了 `--backup`，失败不损坏目标（阶段 28）。
> ④ 附录表述与工具行为对齐：字段首行照抄模板标题、正文不再重复总标题（消掉
> `appendix-spec.md`「不要写这一行」与 `format-spec.md`「首行必须照抄」的冲突）；
> 流程图位置统一写成「该小节源码之后、下一小节标题之前」——早期文档的「源码之上」
> 与 `embed_png` 的实际插入位置矛盾，已作废。
> ⑤ `AGENTS.md` 的依赖说明改准确：正式出报告需要 Pillow（PNG 嵌图），只出 SVG 才零依赖。
>
> **1.3.12 追加修复（2026-12-03，四项「静默通过」与 Windows 适配）**：
> ① **D-12 收口**：`build()` 按 `format-spec.md` 的逐字表校验六节首行，不符抛
> `ValueError`；`verify()` 新增 `section_titles=PASS|FAIL checked=6`。
> ② **`--verify` 有退出码**：汇总 `verdict=PASS|FAIL failed=...`，FAIL 时以 1 退出；
> 此前 `typography=FAIL` 也返回 0，脚本与 CI 无法把关。
> ③ **BOM 兼容**：所有 JSON / 源码读取改 `utf-8-sig`，`split_lines()` 剥 `\r`；
> 此前记事本、PowerShell 5.1 另存的 `data.json` 一律 `JSONDecodeError`。
> ④ **`preserved` 区分预期变更**：嵌 PNG 流程图必然新增 `word/media/*` 并改动
> `document.xml.rels` / `[Content_Types].xml`，现在单列 `embedded-image parts (expected)`，
> 推荐路径终于能拿到 `preserved=OK`；`flowchart_vml_groups` 降为参考值。
> 另：`--build` 成功时打印 `saved`；`example_data.json` 精简为 6 个正文字段；
> 清理包内真实学号姓名与本机绝对路径；命令由 `python3` 改 `python`；回归扩到 26 阶段。
>
>
> **1.3.1 追加修复（2026-12-03）**：流程图 `connector` 在 SVG / VML 输出中掉进通用
> `rect` 分支，被画成无文字的空白方框（用户反馈「不明原因的方框」）。已补
> `connector` 专用分支（SVG `<circle>` / VML `<v:oval>`）、空文本不生成 textbox，
> 新增 `right_loop_top` 回环规则，并以阶段 21 专属坏样本锁定行为。产品代码改动
> 仅限 `scripts/flowchart.py`（另修 `附录图/fig2_transpose.json` 的分支逻辑错误）。
>
> **1.3.3 追加变更（2026-12-03）**：用户要求表单格（姓名/学号等 13 格）一律不由 skill
> 填写，只填 7 个正文字段，且不得改动其他地方。`build()` 跳过表单格并忽略其 data 键；
> `deai_scan()` / `deai_docx()` 新增 `body_text_nodes()` 把清理范围限定在正文；
> `verify()` 打印表单格为「保留基底原样，未填充」，`is_base` 改由 7 正文格判断。
> 阶段 2/3/4/10 测试相应改为验证「正文照常填、表单格逐字不动」。产品代码改动
> **1.3.4 追加修复**：脱敏基底的表单格占位符会留在交付件里（1.3.3「不碰」的副作用），
> 新增 `clear_form_placeholders()` 把整格恰好 `{{键名}}` 的清成空白、真实文本保留；
> 阶段 2/4 预期改为「占位符清零」，新增阶段 23。产品代码改动
> 仅限 `scripts/build_report.py`。
>
> **1.3.5 追加修复（2026-12-03）**：两个问题。① Word 打开用户 `.doc→docx` 模板填充后的
> 报告报「文件可能已经损坏」：根因是 ElementTree 重序列化剥掉了根元素上未被使用的
> `xmlns` 声明，而 Word 模板的 `mc:Ignorable` 列了这些前缀（skill 自带基底没有这些
> 声明所以一直没暴露）。新增 `serialize_document()` 补回声明，`write_xml` 与
> `rewrite_document_xml` 都走它；阶段 24 回归。实测修复后 Word 能打开。
> ② 附录流程图用 VML 嵌入，WPS/预览器里退化成挤成一行的文字；改用
> `scripts/embed_png.py` 插真正 PNG 图片（`--image 标题=路径`），Word 实测 5 张
> InlineShape、20 页。`build_appendix.py --out-html` 改可选、默认不出。
> 产品代码改动：`scripts/build_report.py`、`scripts/build_appendix.py`、
> 新增 `scripts/embed_png.py`。
>
> **1.3.2 追加修复（2026-12-03）**：正文段落规范漏了截图中的三项——首行缩进 2 字符、
> 大纲级别「正文文本」、方向「从左向右」。此前这些值只存在于 Word 默认值里，未写进
> `w:pPr` 直接格式；且模板遗留 `w:ind/@w:left=420`（2 字符 twips）会在 WPS 里露出
> 左边距。现已写入 `firstLineChars=200` / `firstLine=420`（兼容后备）、
> `leftChars=rightChars=0` 并把 `left/right` twips 同步归零、`outlineLvl=9`、`bidi=0`；
> `check_typography()` 与阶段 22 坏样本同步覆盖。产品代码改动仅限
> `scripts/build_report.py`。

## 定版基线

| 项 | 1.2.1（交接时） | 1.2.2（定版） |
|---|---|---|
| 版本 | `version: "1.2.1"` | `version: "1.2.2"` |
| 静态检查 | `py_compile` 3 个脚本 OK | `py_compile` 4 个脚本 OK（含 `audit_defects.py`） |
| 坏样本回归 | 九阶段 9/9 | 二十阶段，覆盖表 20 行全部「通过」 |
| 独立审计 | 11 项确认缺陷 + 1 项降级 | **确认缺陷 0 项** |
| `--verify` | `preserved=OK parts=13`、`typography=PASS` | `preserved=OK parts=25/26`、`typography=PASS 389/389 violations=0`、`flowchart_vml_groups=1`、`deai_residual=CLEAN` |
| 结论 | 存在缺陷，"9/9 通过"不等于"无缺陷" | 11 项确证缺陷已收口；仍有「未验证项」，见文末 |

## 修复总览

| 编号 | 级别 | 缺陷 | 修复落点 | 改后验收证据（审计脚本实测） |
|---|---|---|---|---|
| D-01 | P1 | 字段含 XML 非法控制字符时静默产出损坏 docx | `make_text_element()` 清洗 + `write_xml()` 落盘前自校验 | `build() 异常=None；zip容器完好=True；XML可解析=True` |
| D-02 | P1 | `--dot` 产物不是合法 Graphviz 文件 | `to_dot()` 输出 digraph + `dot_escape()`/`dot_id()` | `大括号 { 1 / } 1；首语句是图声明=True；label 含裸换行=False` |
| D-03 | P1 | `--out` 与 `--base` 同路径会截断基底 | `build()` 入口 `resolve()` 比对并抛错 | `out==base -> ValueError ...；副本大小 666280 -> 666280` |
| D-04 | P2 | 无效章节名静默插到默认格 | 去掉 `CELL_MAP.get` 默认值兜底，两个 CLI 加 `choices` | `ValueError: unknown flowchart cell ...; choose from: 一_实验目的及要求, ... 附录` |
| D-05 | P2 | `--table` 单独给直接 `TypeError` | `embed()` 入口三者「全给或全不给」组合校验 | `ValueError: --table / --row / --tc must be supplied together ... got table=1, row=None, tc=None` |
| D-06 | P2 | 正文含 `{{学生姓名}}` 可绕过排版校验 | `verify()` 改判「20 个字段单元格全为占位符」 | `正文字面量触发 verify 跳过=False；实际排版合格=True；verify 判定=PASS` |
| D-07 | P2 | 就地覆写无原子替换、无备份 | `atomic_replace_docx()`：同目录 `mkstemp` → 校验 → `os.replace`；新增 `--backup` | `两脚本均含 os.replace+atomic_replace_docx=True；就地 ZipFile(path,'w')=False` |
| D-08 | P2 | 测试硬编码 Administrator 绝对路径，换机跑不了 | `resolve_golden()`：内置样本 → `DSA_GOLDEN` → 原路径兜底 | `模块级硬编码 GOLDEN=无；动态查找 resolve_golden=True` |
| D-09 | P3 | 显式 `rule="down"` 且 x 不同画出斜线 | `orthogonalize()` 通用正交化 + `down` 退化为 `ortho_hv` | `rule=ortho_hv；points=[(100,70),(300,70),(300,130)]；含斜线段=False；side_* 含斜线=False` |
| D-10 | P3 | `preserved=OK` 只比 13/26 部件 | `verify()` 比对除 `document.xml` 外全部 25 项 | `篡改 docProps/custom.xml -> verify 报 CHANGED=True；干净产物覆盖 parts=25/26` |
| D-11 | P3 | `build()` 裸 import 依赖调用方 `sys.path` | `load_flowchart()` 按文件路径用 `importlib.util` 显式加载 | `干净解释器(sys.path 无 scripts/)build+embed 成功=True；build() 内裸 import=False` |

## 逐项明细

### D-01 `build()` 静默写出 XML 非法的 docx（原 P1，最严重）

- **现象（1.2.1 取证）**：任一字段含 `\x0b` / `\x0c` / `\x00` 时 `build()` 不抛异常，返回 zip 完好的 `.docx`，但 `word/document.xml` 无法解析（`ParseError: not well-formed (invalid token)`），Word / WPS 会报"文档已损坏"。
- **根因**：`make_text_element()` 直接 `t.text = str(text)`；`ET.tostring()` 不校验控制字符。
- **修复方式**：写入 `<w:t>` 前过滤 W3C XML 1.0 §2.2 非法区间 `[\x00-\x08\x0b\x0c\x0e-\x1f]`，额外兜住未配对代理项与 `U+FFFE/U+FFFF`（对齐 python-docx `illegal_xml_chars_RE` 思路）；`write_xml()` 落盘前用 `ET.fromstring(ET.tostring(root))` 自校验，失败即抛错、**不写坏文件**。
- **验收证据**：见总览 D-01；专属坏样本为回归阶段 10。

### D-02 `to_dot()` 输出的 `.gv` 不是合法 Graphviz 文件（原 P1）

- **现象（1.2.1 取证）**：文件缺 `digraph {` 开头，只有结尾 `}`（`{` 计数 0、`}` 计数 1），开头却是只能在图块内使用的 `graph [layout=neato, ...];`；label 只转义双引号，反斜杠与裸换行会破坏解析。阶段 7 当时只断言三个字符串，无语法校验。
- **修复方式**：借鉴 Graphviz 官方 `lang.html` 顶层语法、`pydot.make_quoted()`（真实换行 → 字面 `\n`）与 graphviz 官方包 `quoting.escape()`（反斜杠先翻倍，防用户文本注入 `\l` / `\n` 布局转义）。`to_dot()` 现以 `digraph dsa_flowchart {` 开头、`}` 收尾，新增 `dot_escape()` / `dot_id()`。阶段 7 增加大括号配对与图声明断言，新增阶段 11。
- **验收证据**：见总览 D-02；`.gv` 前 4 行见回归证据汇总。

### D-03 `--out` 与 `--base` 指向同一文件会破坏它（原 P1）

- **现象（1.2.1 取证）**：`B.build(data, p, p)` → `BadZipFile: Truncated file header`；`write_xml()` 同时以 `"w"` 打开输出把基底 truncate 成 22 字节。
- **修复方式**：`build()` 开头 `Path(out).resolve() != Path(base).resolve()` 断言，相等即抛 `ValueError`；同时全链路改为原子替换（见 D-07）。
- **验收证据**：见总览 D-03；`assets/report_base.docx` 审计全程只读、大小恒为 666280 B（审计输出 `D-03b 原件安全`）；专属坏样本为阶段 12。

### D-04 无效 `--flowchart-cell` 静默回退（原 P2）

- **现象（1.2.1 取证）**：传入不存在的章节名不报错，绘图悄悄插到默认 `四_实验设计方案`。根因是 `CELL_MAP.get(cell, CELL_MAP[DEFAULT_CELL])` 默认值兜底。
- **修复方式**：命中失败即抛 `ValueError` 并列出全部合法章节名（借鉴 CPython `argparse` 的 `choices` 报错格式）；`flowchart.py` 的 `--cell` 与 `build_report.py` 的 `--flowchart-cell` 都加 `choices`，后者的 `SECTION_CELLS` 由 `FIELDS` 派生避免两处维护。
- **验收证据**：见总览 D-04；阶段 14。

### D-05 `--table` 单独给直接 TypeError（原 P2）

- **现象（1.2.1 取证）**：`F.embed(out, spec, cell, table=1)` → `TypeError: '<' not supported between NoneType and int`。
- **修复方式**：`embed()` 入口做 `--table/--row/--tc`「全给或全不给」组合校验，参数不全时抛带实际取值的 `ValueError`。
- **验收证据**：见总览 D-05；阶段 15。

### D-06 `verify()` 的基底判定可被正文内容绕过（原 P2）

- **现象（1.2.1 取证）**：正文出现字面量 `{{学生姓名}}` 就打印 `typography=SKIP`，排版校验被整段跳过。根因是全文字符串包含判据。
- **修复方式**：借鉴 Jinja2 `meta.find_undeclared_variables()` 的**结构化解析**思路，`is_base` 改为「20 个字段单元格全部仍是纯占位符」。正文里写占位符字面量不再能绕过，真正的基底仍正确 SKIP。
- **验收证据**：见总览 D-06；阶段 16。

### D-07 就地覆写无原子替换、无备份（原 P2）

- **现象（1.2.1 取证）**：`rewrite_document_xml()` 与 `flowchart.embed()` 都先 `ZipFile(path,"w")` 直接覆盖目标，写入中途失败即不可逆数据丢失。
- **修复方式**：借鉴 `python-atomicwrites` 的「同目录 `mkstemp` → 临时 zip/XML 校验 → `os.replace` → 失败清理」；两个脚本共用 `atomic_replace_docx()`；新增 `backup` 参数与 CLI `--backup`（实测生成 `.bak`）。
- **验收证据**：见总览 D-07；阶段 13 用注入非法字符模拟写入失败，目标字节不变、zip 仍可解析。

### D-08 测试硬编码样本绝对路径，交接后跑不起来（原 P2，原交接第一阻塞项）

- **现象（1.2.1 取证）**：`GOLDEN = Path(r"<golden-sample>.docx")`，换机器 / 换用户即阶段 1 失败。
- **修复方式**：`resolve_golden()` 按 `assets/report_base.docx（公开版不含原始样本）` → 环境变量 `DSA_GOLDEN` → 原绝对路径优先级查找，找不到时给明确的安装提示；交接包 `04-source-materials/` 里的样本已落进 `assets/`。
- **验收证据**：见总览 D-08；本机开箱即跑，无需改路径。

### D-09 显式 `rule="down"` 且两端 x 不同会画出斜线（原 P3）

- **现象（1.2.1 取证）**：`x=100 → x=300` 时 points = `[(100.0, 70.0), (300.0, 130.0)]`，违反 GB/T 1526「正交折线箭头」；`auto` 规则已正确退化，只有显式 `down` 漏掉。
- **修复方式**：依据 Graphviz 官方 `splines=ortho` 定义（"polylines of axis-aligned segments"），新增 `orthogonalize()` 把任何 x/y 同时变化的斜线段拆成 H-V 拐点；`down` 在 x 不同时先规范化成 `ortho_hv`，末尾对所有规则兜底。**顺带治掉未登记的 `side_right` / `side_left` 同类斜线**（SVG/VML 本就按点列逐段画线，已正交的 loop 点列不变）。
- **验收证据**：见总览 D-09；阶段 17。

### D-10 `preserved=OK` 只覆盖 13 / 26 个部件（原 P3）

- **现象（1.2.1 取证）**：只比 `header1/styles/numbering/settings/fontTable + word/media/*`，漏掉 `[Content_Types].xml`、`_rels/.rels`、`docProps/*`、`word/theme/*` 等；这些被误改时仍会通过。
- **修复方式**：依据 python-docx `OpcPackage.iter_parts()` 的「OPC 包 = 全部 part 集合」模型，`verify()` 改为比对除 `word/document.xml` 外的全部 25 个条目（19 文件 + 6 目录），并打印 `missing/changed/extra` 差异清单。
- **验收证据**：见总览 D-10；阶段 18（篡改 `docProps/custom.xml` 必须报 `CHANGED`）。

### D-11 `build()` 内 `import flowchart as F` 依赖调用方 `sys.path`（原 P3）

- **现象（1.2.1 取证）**：裸导入只有在 `sys.path` 含 `scripts/` 时成立，被其他包 import 或用 `python -m` 调用可能 `ModuleNotFoundError`。
- **修复方式**：依据 CPython `importlib` 官方「Importing a source file directly」配方，`load_flowchart()` 按 `Path(__file__).with_name("flowchart.py")` 用 `spec_from_file_location` / `module_from_spec` / 注册 `sys.modules` / `exec_module` 显式加载，失败回滚，模块级缓存。
- **验收证据**：见总览 D-11；阶段 19 在「`sys.path` 不含 `scripts/`」的干净子解释器里实测 build + 嵌入流程图成功。

## 新增能力：末道「去 AI 痕迹」步骤（阶段 20，非缺陷修复）

1.2.2 在生成链路末尾新增一步：填 20 字段 → 套排版 → 嵌流程图 → **末道清洗** → 校验。

- **默认组（自动清）**：`·` 及中点/项目符号系列、emoji 与装饰符、弯引号转直引号、NBSP/全角空格/零宽字符/BOM、制表框线、成对 `**加粗**`。
- **strict 组（默认保留，`--strict` 才清）**：箭头、破折号、省略号、全角波浪号。样本原文里的 `→` 属正常流程串写，故不默认清除。
- **不自动改写**：措辞套路（综上所述 / 首先其次 / 赋能闭环等），只提示不改写，避免破坏技术表述并守住「不编造」红线。
- **安全边界**：不碰任何 ASCII 语法字符；`**` 仅在成对闭合且内容不含分号、等号、星号、换行时才剥（避开 `int **pp;`）；不用会改变省略号/圈号含义的 NFKC 规范化。命中才写盘，无命中字节不变、可幂等；复用原子替换，只改 `word/document.xml` 文本节点。
- **入口**：`--build` 默认执行；`--no-deai` 关闭；`--deai --docx 报告.docx [--backup] [--strict]` 对已有 docx 单独补跑；`--verify` 增加只读复核 `deai_residual=CLEAN`。
- **借鉴**：`jfilter/clean-text` 的可组合小 fixer + `exceptions` 保护片段、`rspeer/python-ftfy` 的 `uncurl_quotes()` / `fix_character_width()` / `remove_control_chars()`，以及本机 `humanizer-studio` / `stop-slop` 的特征表。零第三方依赖。

## 降级与已排除

### D-12 首行契约：文档已声明，1.3.12 补上运行时校验（已修复）

复核确认初稿「未写进文档的隐式契约」判断有误：`SKILL.md`、`references/format-spec.md`、`references/writing-guide.md`、`AGENTS.md` 均已明确声明。

**1.3.12 之前**的弱点：`build()` 不校验首行是否等于逐字标题，给错首行会静默产出——首行被当成标题段加粗、不套正文排版，而 `check_typography()` 恰好跳过标题段，于是 `typography=PASS`、`preserved=OK`、`deai=CLEAN` 四项全绿。实测（1.3.11）：把「四」的首行写成 `四、实验设计方案`，`--build` 与 `--verify` 都返回 0。

**1.3.12 的修复**：

- `SECTION_TITLES` 固化 `format-spec.md` 的 6 条逐字标题（一/二/四/五/六/附录；二、四、附录样本里没有数字前缀）；
- `build()` 逐节比对首行，不符直接抛 `ValueError` 并打印 `expected` / `got`；自定义基底可用 `--allow-title-mismatch` 破例；
- `verify()` 新增 `section_titles=PASS|FAIL checked=6`，破例产物仍会被判 FAIL；
- 回归新增阶段 26（`tests/coverage.md`）。

顺带修正文档里两处把模板标题写成带前缀的笔误（`SKILL.md` 第 3 步、`writing-guide.md` §四 的层级块都曾写「四、实验设计方案」）。

### 已排除（不是缺陷，勿浪费接手时间）

| 疑点 | 核实结果 |
|---|---|
| "数据首行 = 节标题"是未文档化的隐式契约 | 判断有误，四处文档均已明确声明；运行时校验已在 1.3.12 补上（见 D-12） |
| `mc:Ignorable` 命名空间前缀在 ET 重序列化后丢失 | 基底 `document.xml` 根元素**没有** `mc:Ignorable`（审计输出 `含 mc:Ignorable=False`），风险不成立 |
| `apply_typography` 误改表头 5 行 | 表头仍为 `jc=center` / `sz=24`，保持样本原样，符合设计 |
| `set_cell_section` 空行 / 60 行长文本 | 阶段 5 实测 60 段、结构 `[9,2,1]` 不漂移 |
| XML 敏感字符 `& < > "` | 阶段 4 实测原样保留（ET 自动转义），与 D-01 的控制字符是两类问题 |

## 未验证项（非代码缺陷，交给接手方确认）

1. 本机**无 Graphviz `dot` / `neato`**。1.2.2 已把 `.gv` 修成合法 digraph（大括号配对、图声明、label 转义），阶段 11 做了语法断言，但**从未真正渲染成 PNG/SVG**；需要时用 `--svg` 产物或安装 Graphviz 后 `dot -Tsvg` 复核。
2. 本机**无 Word COM 目视通道**：VML 浮动绘图与 PNG 内联图在 Word / WPS 里的观感、段落对话框是否显示「段前 0 行 / 段后 0 行 / 固定值 20 磅」，均未在 GUI 目视确认。已验证的是 zip/XML 合法、关系与 content-type 完整、编辑器可解析、文本框文字正确、表格不退化。
3. `assets/report_base.docx` 是 golden 样本逐格脱敏后的**唯一**格式基准，不可重建、不可覆盖；1.2.2 / 1.3.12 全程未改动它。
4. `assets/example_data.json` 是脱敏示例，**只含 6 个正文字段**（1.3.12 起；此前误留 13 个表单键，写了也不生效）；生成正式报告必须替换为学生本人真实内容、真实代码与**真实运行输出**（`AGENTS.md` 红线：绝不编造）。
5. 原始样本含他人真实姓名学号，仅作格式基准，禁止写入新报告；1.3.12 已把包内所有分发文件（含 `LICENSE`）里的姓名学号替换为 `<姓名>` / `<学号>` / `<golden-sample>.docx`。

## 复现方式

```bash
python tests/audit_defects.py     # 只读审计：临时目录操作，不改产品文件
python tests/run_checks.py        # 五十一阶段回归，覆写 tests/coverage.md（只读安装加 --no-write-coverage）
python scripts/build_report.py --build --data assets/example_data.json \
       --out out.docx --flowchart assets/flowchart_example.json
python scripts/build_report.py --verify --docx out.docx   # FAIL 时退出码 1
```

审计脚本逐条打印 `编号 / 判定 / 证据`，可直接作为验收对照。改前基线可在
`_backup_dsa-lab-report_原始/`（1.2.1 原始交接文件）里重跑同一脚本做前后对照。
