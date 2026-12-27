# 更新记录

完整变更历史（1.0.0 起）。`SKILL.md` 只保留当前版本摘要，细节都在这里。

## 1.4.2（2026-12-25）

- **移除示例中虚构的调试问题**：`assets/example_data.json` 与 `assets/summary_sample.html`
  的「存在问题及解决办法」原本写了“初版相加为零的项残留”“初版转置未按新行号递增”等
  并未实际发生的调试经历，违反写作指南“不编造”的底线。现改为如实写明
  “本次实验未记录到需要单独说明的问题。”。
- 写作指南、模板和门禁中“遇到真实问题才按 1. 2. 编号分写”的规则不变；没有真实问题就
  不写问题条目，不为了填满标签而编造。

## 1.4.1（2026-12-25）

- **按用户要求恢复编号**：算法描述的每个函数、实验步骤的每一步统一逐条编号
  （`1. `、`2. `……），序号从 1 连续递增，每条独占一行。1.3.38 的“不编号”口径作废。
- `compose_sections.py` 自动为 `functions` / `procedure` 补编号：作者只写条目正文，
  已自带序号（`1.`、`1、`、`（1）`）时先去除再重排，避免重号；`1. 设计思想`…标题不受影响。
- `standard_gate.py` 的 R7/R8 反转为**要求编号**：缺号、不连续、有未编号行都 FAIL；
  存储结构代码与“存储结构定义：”不参与编号。仍为 8 条硬门禁，`rules=8`。
- 同步更新 `writing-guide.md`、示例正文、HTML 模板/样例、`SKILL.md`、`README.md`、
  `AGENTS.md` 与回归阶段 50–54（新增 R7/R8 坏样本）。示例与普通版式不变。

## 1.4.0（2026-12-25）

**重做写作口径：解决“读起来像模板拼出来的”问题。**

- 删除 `references/phrasebook.json` 与 `scripts/render_sections.py` 的句式库/随机选句渲染。
  四、六节改为先写完整的技术叙述，再用新增的 `scripts/compose_sections.py --draft draft.json`
  装配标题、小标题和五段标签；装配器不改写原句，也不再支持“每字段多种说法”的嵌套数组。
- 重写 `references/writing-guide.md`：以“客观、具体、简洁、可核对”为口径，删掉变体 A/B/C、
  “三层句模板”“150–250 字”“小结约 1500 字”等硬性凑字要求；新增不合适写法与改法的对照。
  明确“存在问题及解决办法”必须来自真实调试，没有就如实说明，不编“常见错误”。
- `scripts/standard_gate.py` 从 10 条门禁缩为 8 条硬门禁：新增空话套话与重复句检查，
  句长上限收紧到 100 字；**取消字数下限、设计思想 150–250 字、实验步骤 6–8 条三个硬项**，
  改为只在 `[info]` 中提示。空话/模板腔词表移至 `references/style-lexicon.json`。
- 重写 `assets/example_data.json` 的四、六节，使其与附录代码、子实验划分一致，
  并作为简洁学术写法的完整样例；同步重写 `assets/summary_sample.html`、
  `assets/design_section_plain_sample.html` 与两份 `design_section_template.*` 中的正文与提示。
- `SKILL.md` 第 0 步改为“写前必读 + 原文装配”，清理旧变体与句式库残留；
  删除已停用的 `references/variants/`、`scripts/pick_variant.py` 与旧的
  `assets/design_section_sample.html`（4.1 三级编号样稿，正文口径已过时）；
  `README.md`、`AGENTS.md` 同步。回归阶段 50–55 改为覆盖原文装配、空话/重复句门禁与示例自检。
- 修订「存在问题及解决办法」体例：标签独占一行，多个实际调试问题按 `1. `、`2. ` 编号
  分段立小标题，编号下各写一段，交代现象与原因和解决办法，去掉“若……应检查……”式的
  无解决办法排查句与无运行依据的验证句。`compose_sections.py` 支持多行正文落成独立段落；
  示例正文、HTML 样例、`writing-guide.md` 与 `SKILL.md` 同步。

## 1.3.41（2026-12-25）

- **六节每段开头加小标题**（用户指定）：`收获：` `心得体会：` `注意事项：` `存在问题及解决办法：` `建议：`。
  phrasebook 六节 5 个槽的模板改为「小标题 + 正文」单句；六节仍为 5 个自然段、不加序号。
- writing-guide §六 / SKILL 的体例 A 描述同步。

## 1.3.40（2026-12-25）

- **修 structure_code 数组渲染**：按第 0.6 步把 `structure_code` 写成 3 种说法数组时，
  原先把整个数组 `str()` 成了 Python 列表字面量；现在按 seed 选一条。
- 清理文档残留：
  - `SKILL.md` 第 143–144 行不再写「procedure 按 1.～n. 编号」「functions 输出 1.对象名」；
  - `phrasebook.json` 的 procedure 兜底骨架去掉（1）…（2）… 编号；
  - `standard_gate.py` 文件头 R6 改 1000 字并补 R7–R10；
  - `SKILL.md` 门禁规则数 6 → 10；版式硬规则与 `design_section_template.md` 的变体残留改为 golden 单一口径。
- 新增阶段 53：structure_code 数组 → 必须是一条 C 代码而不是列表字面量。

## 1.3.39（2026-12-25）

- SKILL 第 0.6 步改为硬要求：facts **每个字段给 3 种等价说法**（不是 2 种）。
- 实测（同一份 facts、10 个 seed）：1 种 91.45% → 2 种 62.64% → **3 种 44.31%**（min 27.20 / max 61.98）。
- 其余不变（golden 格式：不编号、存储结构定义、门禁 10 条）。

## 1.3.38（2026-12-25）

**格式定案：以 golden 样本为准。**

- `render_sections.py`：算法描述条目、实验步骤**去掉 `1.` 编号**（一行一条、原样不编号）；
  `存储结构：` → `存储结构定义：`。
- `standard_gate.py` 新增 **R9 实验步骤不编号**、**R10 算法描述不编号+存储结构**（共 10 条规则）。
- `writing-guide.md` §四、`design_section_template.md` 去掉 `1.` 编号的写法（与 golden 冲突的那套），
  统一为「存储结构定义： + 代码 + 函数名：说明」与「一行一条、不编号」。
- 变体系统（A/B/C）标注停用：从未接入渲染器，且其（1）编号写法与 golden 冲突。
- 小节标题 `1. 设计思想 / 2. 算法描述 / 3. 实验步骤 / 4. 开发流程` 保留编号（golden 原文如此）。

## 1.3.37（2026-12-25）

- **facts 支持多版本**：字段值为数组时按 seed 选一个（如 `why` 给 2–3 种说法）；
  `functions` / `procedure` 可写成「数组的数组」，整列表二选一。
- 实测（用户 10 seed 重复实验同一份 facts）：
  单版本 avg 5-gram Jaccard **91.45%** → 每条 2 种说法 **62.64%**（min 44.41 / max 87.45）。
- SKILL 第 0.6 步补说明：这是降雷同的主要手段；仍建议再加第 3 种说法/接变体。

## 1.3.36（2026-12-25）

**按 skill 自己的规范重做句式库**（`references/writing-guide.md` §四/§六 +
`assets/design_section_template.md`）：

- 设计思想：新增 `why` / `approach` / `purpose` 三层句模板（150–250 字）；
- 算法描述：`functions` 数组 → `1.对象名：做法`（编号后不加空格），可选 `structure_code` 先贴存储结构；
- 实验步骤：`procedure` 数组改按 `1.`～`n.` 编号（原来是（1），与指南不符）；
- 标准门禁新增 **R7 设计思想字数（150–250）**、**R8 实验步骤条数（6–8）**；
  R6 六节字数门槛 400 → **1000**（指南：样本约 1500 字）。

## 1.3.35（2026-12-25）

- **实验步骤逐条换行**：`facts.experiments[i].procedure` 为数组时，每项单独成段并加
  `（1）（2）…` 编号（写入 data.json 后就是独立段落）；不再用模板把 (1)(2)(3) 拼成一段。
- **开发流程不再空泛**：四条 flow 模板全部改用 `{flow}`（原模板有两三条与 facts 无关，
  会退化成「从需求分析开始…共五个阶段」）；`flow` 要求写成具体箭头链。
- **R5 句长改为按行先拆**：编号步骤每条独立成行后，原先会把整个步骤块算成一句（216 字）而误判 FAIL；现在先按段落拆、再按句号拆。
- SKILL 第 0.6 步补充 procedure/flow 的写法。

## 1.3.34（2026-12-25）

- **修复句式库 insight 槽位占位符**：四条模板原来写 `{detail}`，应写 `{insight}`，
  导致六节「心得体会」重复四节的 detail。
- **标准门禁字数门槛上调**：R6 由 200/150 字改为 **四节 1200 字、六节 400 字**
  （`--min-four` / `--min-six` 可调）。此前 300 字的「设计思想」也能 PASS。
- **多子实验**：SKILL 第 0.6 步写明 `facts.experiments` 要按子实验逐条填写
  （创建 / 转置 / 加法乘法 三条），否则只渲染一个「实验一」块。

## 1.3.33（2026-12-25）

- **新增句式库 + 句式渲染器（受控随机）**：
  - `references/phrasebook.json`：四节 4 槽（设计思想/算法描述/实验步骤/开发流程）、
    六节 5 槽（收获/心得/注意事项/存在问题及解决办法/建议），每槽 4–5 条句式骨架；
  - `scripts/render_sections.py --facts facts.json --seed N --out sections.json`：
    按 seed 选句、填占位符，四节可带 `experiments` 分块；
  - 随机只发生在审核过的句式里，措辞永远是实验报告体（无 · / emoji / 排比）。
- **新增标准硬门禁 `scripts/standard_gate.py`**：R1 四节四维度、R2 六节≥2 维度、
  R3 AI 腔词表（综上所述/值得注意的是/…）、R4 符号残留、R5 句长≤150、R6 字数；
  任一 FAIL 退出码 1。此前 content_coverage 只是 WARN，挡不住不合格文本。
- SKILL.md 新增「第 0.6 步 · 句式库渲染」，第 7 步加入标准硬门禁。
- 回归扩到 51 阶段（阶段 50 渲染可复现、阶段 51 门禁 PASS/FAIL）。

## 1.3.32（2026-12-25）

- **新增防雷同工具 `scripts/anti_similarity.py`**（只针对「四、实验设计方案」「六、实验小结」）：
  - `--learn 旧报告.docx --out style_profile.json --card style_card.md`：从本人历史报告提取
    表达指纹（段长、句长、分条率、第一人称、连接词、标点），只存统计量、不存原文；
  - `--check report.docx --profile style_profile.json [--against 旧稿...]`：比对文风偏离
    （逐指标给出偏差）并计算字符 5-gram 重合（Jaccard / 包含度，>1% WARN、>5% FAIL）；
  - `--corpus 交稿目录/ [--out similarity.md]`：全班两两比对，列出最像的十对。
- SKILL.md 增加「第 0.5 步 · 个人文风档案」与第 7 步相似度自检；
  与既有变体（骨架）、diversify（表层用词）互补。
- 回归扩到 49 阶段（阶段 48 文风档案、阶段 49 相似度审计）。

## 1.3.31（2026-12-25）

- **流水线由六阶段扩为七阶段**：新增「第 5 步 · 填写实验结果（五）：小标题 + 真实运行截图」，
  原第 5 步（实验小结）顺延为第 6 步、原第 6 步（去痕与校验）顺延为第 7 步；
  `description`、定位、用途、触发说法、第 1 步验收清单、交叉引用、资源清单、安全边界同步更新。
- **第五节内容边界**（新增 `references/result-section.md`）：默认只写各子实验小标题与真实运行截图，
  **不写任何描述文字**（不写「运行结果截图如下。」、结果摘要、测试数据说明）；用户明确要求写文字时
  才按真实运行输出如实叙述，绝不编造；截图用 `embed_png.py --cell 五_实验结果 --width 440` 按小标题锚点嵌入。
  括号里的「设计效果、测试数据、运行结果」是范围说明，不是四个必写小标题（与附录括号同理）。
- **截图规范**：左侧 Code::Blocks 代码编辑器，右侧 Code::Blocks 自带 `cb_console_runner.exe` 的运行结果窗口
  （须能看到 `Process returned 0 …` 与 `Press any key to continue.`），**不用普通 cmd 窗口冒充**；
  按内容紧凑裁剪，去掉桌面、工具栏、管理/底部面板与大片空白。
- **新增三个零依赖脚本**：
  - `scripts/compile_codeblocks.py`：Windows + Code::Blocks 自带 MinGW 下编译并采集真实运行输出；
    普通 `g++` 驱动静默失败时自动降级 `cc1plus.exe → as.exe → ld.exe`；产出 `<name>.exe` 与 `<name>_output.txt`。
  - `scripts/capture_results.py`：生成「左代码 + 右运行结果」紧凑并排 PNG（`--src-dir` 需纯 ASCII、
    `--job NAME[=INPUT]` 可重复）；只结束自己启动的 IDE 与控制台进程，不 `taskkill /IM` 误杀用户窗口。
  - `scripts/win_capture.py`：纯 ctypes 截图底层（BitBlt / `PrintWindow(PW_RENDERFULLCONTENT)` + 手写 PNG）。
- **overlap 版式（`capture_results.py --style overlap`，2026-12-25 用户样例对齐）**：
  完整 Code::Blocks 窗口（标题栏/菜单/工具栏/状态栏，880×560）居左，控制台经
  `cb_console_runner.exe` 浮于右侧偏上（442×445），DWM 强制深色标题栏；
  自动发 Shift+F2 / F2 隐藏 Management 与 Logs 面板、`push_topmost_below()` 压掉区域内
  无关置顶浮窗；z-order 用 `SetWindowPos(cb_hwnd, con_hwnd, …)` 保证代码不被完全遮挡；
  `WM_VSCROLL(SB_BOTTOM)` 让输出从首行完整显示；像素自检 + 重试，截后恢复面板状态。
- **实测**：`cb_console_runner.exe` 会把控制台标题设为 exe 路径（覆盖 `title` 标记），故按 `<name>.exe` 定位窗口；
  新脚本用实验 3 源码冒烟，产出截图与原版一致。`tests/audit_defects.py` 确认缺陷 0 项，
  `tests/coverage.md` 与上一版无差异（本机无 Pillow 导致 `run_checks.py` 的 PNG 渲染阶段跳过，属既有环境限制）。

## 1.3.30（2026-12-03）

- **修复 `--compile-check` 的源码切段**（两个叠加的 bug）：
  1. 提取附录时把整格所有 `w:t` 拼成一行，519 行正文变成 1 行——现在按 `w:p` 用换行拼接；
  2. 分隔正则只认「实验一」独立成行，带描述的标题（`实验一 带权图（graph.cpp）：`）
     切不出来——现在允许标题后跟任意描述。
  实测：同一份报告从 `units=1`（整篇当一段，必然误报 FAIL）变为 `units=3`，
  每段都从 `#include` 开始；模拟编译器 PASS/FAIL 均按预期。
- 审计新增 D-13（带后缀标题切段），`KNOWN_ISSUES.md` 记录该缺陷。

## 1.3.29（2026-12-03）

- **`--split-title` 默认不再改写标题**。1.3.27 会把「一、实验目的及要求」补全成内置样本的
  「一、实验目的及要求（格式：宋体，五号字体，行间距：固定值20磅）」，而学校模板原文并没有
  这句格式说明——`--out-data` 生成的 data.json 首行因此与模板不符。
  现在默认原样输出文档里的标题（`split`），补全改为显式 `--complete-titles`。
- 占位符单元格（`{{二_实验内容}}`）不再被当成标题打印。
- 回归阶段 44 改为双向断言：默认保持原文、`--complete-titles` 才补全。

## 1.3.28（2026-12-03）

- **修复左侧回环越界**。1.3.22 的 `fit_canvas()` 只向右/下扩画布，
  `left_loop` 的通道在 `min(x) - 30`，当节点靠左时通道坐标为负（实测 x=-40），
  仍会被裁。现在先算完整包围盒：出现负坐标就把所有节点、显式 `lane`、`label_xy`
  整体平移，再按包围盒扩宽高。左右上下四个方向都不会被裁。
- 回归扩到 46 阶段（阶段 46：left_loop 不得出现负坐标）。

## 1.3.27（2026-12-03）

- **新增 `--inspect --split-title [--out-data data.json]`**：按内置/旁车标题表把
  「一、实验目的及要求1.能够…」拆成标题与正文。标题比契约短时自动补全
  （`completed`），并可直接写出 `data.json` 骨架，避免手工切字切坏。
- **新增 `--compile-check --docx X`**：从附录抽出 `#include` + `main` 的源码段，
  逐段 `g++/clang++ -fsyntax-only`。有编译器时输出 `compile_check=PASS/FAIL`；
  没有编译器时输出 `compile_check=SKIP(未找到 g++/clang++)` 并返回 0——不宣称已验证。
- 文档同步：`SKILL.md` 的「可编译」改为「有编译器时用 `--compile-check` 验证」。
- 回归扩到 45 阶段（阶段 44 拆分、阶段 45 编译检查的 SKIP/PASS/FAIL 三态）。

## 1.3.26（2026-12-03）

- **修复三节自定义标题被首行契约误判**。1.3.23 把「三」加进 `SECTION_TITLES` 后，
  `title_mismatches()` 开始把三节也纳入逐字比对；基底里若写的是
  「三、实验设备与环境（软件）」，build 成功但 verify 报 `section_titles=FAIL`。
  现在只校验 `FILL_KEYS`（skill 真正写入的 6 节），`checked` 回到 6。
- 回归扩到 43 阶段（阶段 43：三节自定义标题 + 保留）。

## 1.3.25（2026-12-03）

- **自动填写「三、实验设备与环境」**。按附录 / 四节 / 五节里的代码关键词判断语言，
  生成 `Windows 10 操作系统，<IDE> 编程环境`：

  | 语言 | 编程环境 |
  |---|---|
  | C++ / C | Code::Blocks |
  | Java | IntelliJ IDEA |
  | C# | Visual Studio 2022 |
  | Python | PyCharm |
  | Go | GoLand |
  | JavaScript | VS Code |

  优先级：基底里已有内容 > `data.json` 的 `三_实验设备与环境` > `操作系统`/`编程环境`
  两个字段 > 语言推断 > 只留标题（判断不出语言时不编）。
  `--no-device-autofill` 可关闭自动填充。
- 1.3.24 的「data.json 忽略三」告警已移除（现在会被真正使用）。
- 回归扩到 42 阶段（阶段 42：C++/Java 推断 + 用户显式内容优先）。

## 1.3.24（2026-12-03）

- **`--sanitize` 不再丢掉「三、实验设备与环境」里已有的内容**。此前 sanitize 把整格
  替换成占位符，只把第一段当标题记进旁车，用户模板里已经写好的
  「[操作系统] 操作系统，[编程环境] 编程环境」会被丢弃。
  现在旁车升级为 v2：`{"version": 2, "titles": {...}, "bodies": {...}}`，
  `bodies` 保存三节的正文段，build 时与标题一起恢复。v1 的扁平旁车仍可读。
- **`data.json` 写「三」会给出警告**：该字段由用户自行填写，skill 不写，
  过去会被静默忽略，现在打印 `[warn] ... 会被忽略`。
- 回归扩到 41 阶段（阶段 41：标题 + 设备行在 sanitize→build 后都保留）。

## 1.3.23（2026-12-03）

- **修复「三、实验设备与环境」标题丢失**。`--sanitize` 会把该格整格（含标题）
  替换成占位符，而 `clear_form_placeholders()` 在 build 时把纯占位符的格子整格清空，
  于是成品里这一行连「三、实验设备与环境」都没有了，只剩空白。
  现在大节格只清正文、保留标题（标题优先取 `<基底>.titles.json`，其次内置表），
  单元格只写标题一段，正文留给用户。
- `verify` 新增检查：三节若整格为空且缺标题即为问题（`三 标题丢失`），
  正常时报 `(标题保留，内容由用户填写)`。
- 基底里用户自己填过的设备内容仍逐字保留，不会被覆盖。
- 回归扩到 40 阶段（阶段 40：标题保留 + 用户内容不被覆盖）。

## 1.3.22（2026-12-03）

用户实测反馈的两处修复：

- **流程图回环不再被画布裁切**。`right_loop` / `right_loop_top` 的通道按 `max(x) + 30`
  布线，从不参考 `width`；窄画布下整段回环线落在 `viewBox` 之外被裁掉，且没有任何提示。
  现在 `norm_spec()` 调用 `fit_canvas()`：按节点与所有通道的真实包围盒扩展
  `width` / `height`，并打印 `[warn] canvas ... expanded to ...`。spec 里的
  `width` / `height` 变成「下限」，不再是裁剪框。
- **自定义基底不再需要 `--allow-title-mismatch`**。`--sanitize` 会把样本原来的七节标题
  写进 `<基底>.titles.json`，`build()` 与 `verify()` 自动读取；换成「七、附录…」这类
  措辞不同的学校模板时可以照文档标准命令直接跑。该开关保留给没有旁车的手工基底。
- 回归扩到 39 阶段：阶段 38（标题旁车：不带开关通过、写错标题仍报错）、
  阶段 39（回环越界时画布扩展且 `viewBox` 一致）。

## 1.3.21（2026-12-03）

修复「章节只有标题一段时，正文继承标题粗体」的根因：

- **根因**：`set_cell_section()` 里 `body_p = ps[1] if len(ps) > 1 else ps[0]`。
  当章节单元格只有标题一段（学校模板常见）时，正文模板回退成标题段，正文因此
  继承 `<w:b/>`。1.3.19 只是靠 `set_rpr` 写 `b val="0"` 兜底，`--no-typography`
  时仍会变粗。
- **修复**：`set_cell_section()` 在 `body_p is head_p` 时，从 body 模板的
  `rPr` 与段落标记 `rPr` 中剥离 `b`/`bCs`，源头不再继承标题字重。
- **回归**：新增阶段 37——用「仅标题」基底构建、并关掉 typography，断言正文
  `b`/`bCs` 要么缺失要么 `val=0`。37 阶段全过。

## 1.3.20（2026-12-03）

- **新增 `--fix-namespace --docx X [--backup]`**：把 1.3.15 及更早产物里的
  `a:pic` / `a:nvPicPr` / `a:cNvPr` / `a:cNvPicPr` / `a:blipFill` / `a:spPr`
  改回 picture 命名空间，写完立即跑 `--validate`。每张图固定 retag 6 个元素，
  已经是正确格式的文件不会被改写。用于救手上已有的旧 docx，不必重新生成。
- 回归扩到 36 阶段（新增「旧文件命名空间修复」）。

## 1.3.19（2026-12-03）

两处排版修正（用户实测反馈）：

- **正文统一不加粗（p1）**。用户反馈「六、实验小结的填充内容仍是加粗」。根因是基底由
  `sanitize()` 克隆而来：如果原样本某节第一个正文段正好是小标题（如「实验一」），克隆出的
  body 模板就带 `<w:b/>`，整节正文全变粗；样式（如 `Normal (Web)`）也可能带来粗体。
  现在 `set_rpr()` 对正文段与段落标记显式写 `<w:b w:val="0"/>` / `<w:bCs w:val="0"/>`，
  盖住两种继承；`check_typography()` 新增「正文被加粗」检查。
  **注意**：这也会让第四节里「实验一」「1. 设计思想」这类小标题不再加粗——它们在我们的数据
  模型里属于正文段（第 2 段起）。要保留小标题加粗需要另外的机制，暂不做。
- **各节标题段段前/段后归零（p2）**。用户反馈「二、实验内容（或实验原理、实验拓扑）」的间距
  显示为「自动」。根因是样本标题段带 `before/after=100` + `beforeAutospacing=1`，而
  `apply_typography()` 一直只处理正文段（第 2 段起）。现在新增 `apply_heading_spacing()`：
  **只**把标题段的段前/段后与自动间距归零，字体、字号、加粗保持样本原样；
  `check_typography()` 同步检查标题段四项。
- 回归扩到 35 阶段（新增「正文不加粗与标题段间距」，含破坏→检出→修复三向对照）。

## 1.3.18（2026-12-03）

对照官方 docx skill 的 `ooxml/scripts/{unpack,pack,validate}.py` 三件套，补上「不依赖基底的自检」：

- **`--validate --docx X`**：结构与包级校验，**不需要基底**——以前的 `--verify` 要和可信基底
  逐字节比对，拿到一份来路不明的 docx 就没有参照物。检查项：
  XML 可解析、每个部件都有 content type、关系不悬空、`wp:docPr` / `pic:cNvPr` 的 id 唯一、
  `graphicData(picture)` 的首子元素必须是 `pic:pic`（1.3.16 那个命名空间 bug 现在有了独立哨兵）。
  输出 `validate=PASS|FAIL parts=N problems=M`，FAIL 时退出码 1。
- **`--unpack --docx X --out dir`**：把每个部件摊开，XML 按原前缀重新缩进（先注册原文件的
  xmlns，避免整份文档变成 `ns0`/`ns1`）。**`--pack --dir dir --out X`** 重新打包，
  保留目录条目（否则 `--verify` 会以为丢了 6 个部件），打完后自校验 zip 与 `document.xml`。
  重打包会重新缩进 XML，所以对基底跑 `--verify` 会报 `preserved=CHANGED`，属预期——
  结构用 `--validate` 看。
- 顺带修 `register_namespaces()`：遇到 ET 自己产生的 `ns0` / `ns1` 前缀不再调用
  `register_namespace`（它会抛 "Prefix format reserved for internal use"）。
- 回归扩到 34 阶段（新增「独立校验与解包往返」）。

## 1.3.17（2026-12-03）

两个「先看清再动手」的工具，参照同类项目的 `inspect` / reviewer 设计：

- **`--inspect`（换模板前先扫槽位）**：`build_report.py --inspect --docx <模板.docx>`
  打印 `tables=… rows=… structure_matches_builtin=…` 以及每个单元格的
  `[表/行/格] key=<内置字段名> span=… chars=… '文本'`；`--json` 输出机器可读版。
  换一份学校模板时先看它，就能判断是直接套内置映射，还是必须 `--sanitize` 建临时基底，
  不用再靠猜。
- **`content_coverage`（内容覆盖提示）**：`--verify` 新增一行。`四_实验设计方案` 要求
  设计思想 / 算法描述 / 实验步骤 / 开发流程 四项齐全；`六_实验小结` 要求至少命中
  收获 / 心得 / 注意 / 问题 / 建议 中的 2 个；`五` 不能为空。**只统计首行标题之后的正文**
  （标题里本来就写着这些词，算进去等于永远满分）。它是 `PASS|WARN` 的**提示项**，
  不进 `verdict`——各校与各变体的措辞差异太大，硬判会误杀。
- 回归扩到 33 阶段（新增「槽位扫描与内容覆盖提示」）。

## 1.3.16（2026-12-03）

两处修正，都是「开关/输出与实际不符」类：

- **`--allow-title-mismatch` 现在也作用于 `--verify`**。此前它只对 `--build` 生效：用自定义基底
  （标题措辞不同）破例构建出的文件，`--verify` 仍按内置逐字表判 `section_titles=FAIL` 并以 1 退出，
  这个开关等于白开。现在 `verify(..., allow_title_mismatch=True)` 输出
  `section_titles=SKIP(--allow-title-mismatch, custom base titles accepted)` 且计入 `verdict=PASS`；
  不带开关时严格行为不变（仍 FAIL + 退出码 1）。`make_report.py` 把同一个开关同时传给 build 与 verify。
- **嵌图命名空间与绘图 ID**。`embed_png.py` 生成的图片此前把 `pic:pic` / `pic:nvPicPr` /
  `pic:cNvPr` / `pic:blipFill` / `pic:spPr` 全部写成了 `a:*`（drawingml main）。按 ISO/IEC 29500，
  `graphicData/@uri` 声明 picture 时这些元素必须在 picture 命名空间——Word 宽容，但 WPS / 预览器
  可能当成无法识别的图形（正是 1.3.5～1.3.9 反复出现的「空白框」症状）。已改为 `pic:*`，
  并只让 `a:blip` / `a:stretch` / `a:xfrm` / `a:prstGeom` / `a:avLst` 留在 `a:`。
  同时 `wp:docPr` 与 `pic:cNvPr` 的 id 改为「文档内已有最大 id + 1」，不再拿 `imageN.png`
  的序号凑——换基底时可能撞号，Word 会提示「需要修复」。
- 回归扩到 32 阶段（新增「标题破例开关对 verify 生效」「图片命名空间与绘图 ID」）。

## 1.3.15（2026-12-03）

触发边界、输入健壮性与两个小工具的收尾：

- **触发描述补负向边界**：`description` 末尾明确「不适用于课程设计报告、毕业论文、
  实习报告或其他课程的实验报告（模板只对应数据结构实验 1-4）」，并把「去 AI 痕迹」写准：
  只清 `·` / emoji / 弯引号等**格式符号**，不改写措辞，也不提供规避查重或 AIGC 检测的功能。
  正文第 6 步同步。
- **输入错误给人话**：新增 `read_json_file()`，JSON 语法错会报「第 N 行第 M 列：…」，
  文件不存在 / 指向目录也各有提示；`build_report.py` / `flowchart.py` / `make_report.py` 的
  `__main__` 捕获 `ValueError` 后只打一行 `错误: …` 并以 2 退出，不再甩 traceback。
- **`--svg` 自动按 A4 收尺寸**：`flowchart.py` 新增 `--max-width` / `--max-height`，
  只缩 `width`/`height`、保留 `viewBox`，缩完打印 `(scaled x0.xx…)`。之前要按
  `appendix-spec.md` §4.3 手改 SVG 字符串。同时补了 **spec 字段速查表**，写明 `x`/`y` 是
  **节点中心坐标**（按左上角写会让框偏半格）。
- **文本差异化安全模式**：`diversify.py --text data.json` 只改 6 个正文键的**正文行**，
  跳过每节首行（模板标题必须逐字保留），写盘前自校验 JSON；`.json` 以外仍是纯文本模式但会提示。
  代码命名表补了稀疏矩阵一套（`TSMatrix` / `Triple` / `AddSMatrix` / `MultSMatrix` …），
  此前只覆盖图/树，对本题全不匹配。
- **测试在受限 token 下可跑**：新增 `tests/support.py` 的 `make_tmp()`，用 `mkdir()` 默认权限
  建临时目录——`tempfile.mkdtemp()` 的 `0700` 在 Windows 上会写限制性 DACL，DSH 沙箱 /
  AppContainer 里建得出目录却写不进文件。
- **不再往技能目录写**：`pick_variant.py` 拒绝把 `.variant.lock.json` 写进技能目录
  （`--force` 可破例）；`run_checks.py` 新增 `--no-write-coverage`，覆盖表写失败只警告不中断。
- 回归扩到 30 阶段（新增「SVG 限高」「文本差异化只改正文」）。

## 1.3.14（2026-12-03）

本轮只改文档与变体定义，不动填表/排版/嵌图逻辑：

- **变体与模板对齐**：`assets/design_section_template.md` / `.html` 与
  `references/writing-guide.md` 里「设计思想必须连续一整段、不拆多段不分点」的绝对硬规则，
  改为「默认（变体 B / C）整段；抽到变体 A 时改成 `（1）小标题：说明` 分条」。
  `SKILL.md` 第 3 步同步，并明确「第 0 步选定的变体优先于模板默认写法」。
  此前 1/3 的概率抽到 A，而模板硬规则直接禁止 A 的写法。
- **附录顺序从变体里摘除**：`embed_png` / `make_report` 只支持「图插在该小节源码之后」，
  所以三套变体统一为 `code_then_figure`。`variant_B.json` 的 `figure_then_code` 改掉，
  `references/variants/README.md` 三张表同步，并注明附录顺序不参与变体。
- **`dsh/PLUGIN.md` 重写**：删掉 `C:\Users\Administrator\...` 与 `mkdir -p` / `cp -r`，
  改用 `$env:USERPROFILE\.dsh\skills\dsa-lab-report` + PowerShell；补安装后验证（新会话看技能
  列表、`make_report.py` 冒烟）、卸载、以及「`skills/word-flowchart/` 是第三方参考，递归扫描会
  多出一个技能」的说明。
- **`SKILL.md` 瘦身**：1.0.0～1.3.13 的完整版本历史（约 5.6k 字符，占主文件 30%）移到
  本文件，`SKILL.md` 只保留当前版本摘要 + 指针；触发时少加载约 30% 的固定上下文。
- 修正 `SKILL.md` 第 0 步残留的旧变体名（「A 经典版 / B 条目版 / C 阶段版」→
  「A 条目式 / B 整段式 / C 混合式」）。

## 1.3.13 及更早
- **1.3.13（2026-12-03）**：流程图收成一条路。
  ① **新增 `scripts/make_report.py`**：`--data/--out/--figure` 一条命令串完 build → 渲染 PNG/SVG → 插附录 → verify，`verdict=FAIL` 返回 1；PNG/SVG 落到 `<out>_figures/`。
  ② **VML 路径降为弃用**：`build_report.py --flowchart` 与 `flowchart.py --embed` 仍可用但打印 `[deprecated]` 警告，文档里不再教这两条命令；判断「附录有没有图」改看 `verify` 新增的 `flowchart_images=+N`（比 VML group 数可靠，PNG 路径下 group 恒为 0）。
  ③ **`embed_png.py` 走原子写**：新增 `build_report.atomic_write_package()`，支持新增部件（`word/media/*`）后仍原子替换；`embed_png` 补 `--backup`，失败不损坏目标（阶段 28）。
  ④ 附录表述与工具行为对齐：字段首行照抄模板标题、正文不再重复总标题（消掉 `appendix-spec.md` 与 `format-spec.md` 的冲突）；流程图位置统一写成「该小节源码之后、下一小节标题之前」——早期文档的「源码之上」与实际插入位置矛盾，已作废。
  回归扩到 28 阶段（新增「一条命令出成品」「嵌图原子写与备份」）。
- **1.3.12（2026-12-03）**：修「静默通过」与 Windows 适配，四项：
  ① **首行契约有运行时校验**——`build()` 按 `format-spec.md` 的逐字表校验六节首行，不符直接抛 `ValueError` 并打印 expected / got（自定义基底可加 `--allow-title-mismatch`）；`verify()` 新增 `section_titles=PASS|FAIL checked=6`。此前错首行会静默产出，而标题段又正好被排版检查跳过，四项绿灯全过。
  ② **`--verify` 有退出码**——汇总 `verdict=PASS|FAIL failed=...`，FAIL 时以 1 退出；四表结构与失败项也纳入同一判定。
  ③ **BOM 兼容**——所有 JSON / 源码读取改用 `utf-8-sig`（记事本、PowerShell 5.1 另存的默认编码），`split_lines()` 同时剥掉 CRLF 残留的 `\r`。
  ④ **`preserved` 区分预期变更**——嵌 PNG 流程图必然新增 `word/media/*` 并改动 `document.xml.rels` / `[Content_Types].xml`，现在单列为 `embedded-image parts (expected)`，其余部件仍严格逐字节比对；推荐路径（PNG）终于能拿到 `preserved=OK`，`flowchart_vml_groups` 降为参考值。
  另外：`--build` 成功时打印 `saved <path> (<bytes>)`；`assets/example_data.json` 精简为 6 个正文字段（此前仍带 13 个表单键，会诱导用户填无效值）；清理全包内的真实学号姓名与本机绝对路径；所有命令由 `python3` 改为 `python` 并补 Windows 路径说明。回归扩到 26 阶段（新增「首行契约与退出码」）。
- **1.3.11（2026-12-03）**：按用户给出的「类型一 / 类型二」样例重定义变体。A 条目式：设计思想与算法描述都用 `（1）小标题：说明` 分条；B 整段式：设计思想一整段、算法描述先贴结构体代码再按函数分点；C 混合式：设计思想整段、算法描述 `（1）…` 分条但不写小标题、开发流程分阶段。三套的实验步骤统一为 `（1）…`、开发流程统一箭头链。同步更新 `references/variants/README.md` 与 `sample.md`。实测按 A/B 各生成一份完整报告（A 21 页 / B 20 页，各 5 张图），Word 均能正常打开。
- **1.3.10（2026-12-03）**：增加内容组织变体与差异化生成。
- **1.3.9（2026-12-03）**：修复流程图在预览器里显示为空白框。`scripts/embed_png.py` 用 ElementTree 重写 `document.xml.rels` 与 `[Content_Types].xml` 时，未注册默认命名空间，输出成了 `<ns0:Relationships>` / `<ns0:Types>`；Word 按命名空间 URI 解析仍然能打开，但许多 OOXML 预览器按**标签名**匹配，找不到 `Relationship` → 图片关系解析失败 → 图片显示空框。修复：tostring 前 `ET.register_namespace('', NS_REL)` / `ET.register_namespace('', CT_NS)`，输出标准无前缀的 `<Relationships xmlns=...>` / `<Types xmlns=...>`。
- **1.3.8（2026-12-03）**：「三、实验设备与环境」不再填充。新增 `NO_FILL_KEYS` / `FILL_KEYS`：`build()` 只写 6 个正文字段，三节保留基底空白、由用户自行填写；`clear_form_placeholders()` 覆盖到三节（sanitize 会写两个占位符段落，改为「整格只由占位符组成即清空」）；`verify()` 对三节单独标注「不填充：由用户自行填写」。测试与文档同步（data.json 只需 6 键）。
- **1.3.7（2026-12-03）**：流程图改回嵌入型、放到源码之后。1.3.6 改用上下型环绕浮动图（`wp:anchor`）后，在表格单元格里锚点塌缩到顶部、4 张图互相重叠，且只缩了第一张图。1.3.7 改回 `<wp:inline>` 嵌入型（独占一行、居中，不重叠），并把插入位置从「标题后」改为「对应源码之后、下一小节标题之前」，默认宽度统一 280pt。同时修了两个定位 bug：① 用 `list(cell)` 而非 `findall(W+'p')` 定位，避免 `tcPr` 造成索引偏移 1；② 多图插入时用全局累计数补偿索引，避免同一标题第二张图漂到下一节标题之后。Word 实测 5 张内联图、0 浮动图、20 页、四图均在各自代码 `}` 之后。
- **1.3.6（2026-12-03）**：正文去「盘古之白」+ 流程图上下型环绕与单图缩放。① 正文字段（三/四/五/六/附录注释）里中英文/数字之间的空格是 AI 生成文本的典型痕迹，`build_data` 侧新增 `de_pangu()` 正则去掉「中文↔半角字母数字」边界的空格，保留英文单词间、数字与单位间（8 GB、Windows 11）的空格，一、二节模板原文不动。② `scripts/embed_png.py` 图片从内联改为上下型环绕（`wp:anchor` + `wrapTopAndBottom`，水平相对栏居中、垂直相对段落），并支持 `--image 标题=图.png[:宽度pt]` 单图指定宽度，解决流程图过大与文字环绕方式。
- **1.3.5（2026-12-03）**：修复 Word 报「文件损坏」+ 流程图改用 PNG 图片。根因：`read_xml`/`write_xml` 用 ElementTree 重序列化时剥掉了根元素上未被使用的 `xmlns` 声明，而 Word 模板的 `mc:Ignorable` 列了这些前缀，导致 Word 判文件损坏（你的 `.doc→docx` 模板触发，skill 自带基底没触发所以一直没暴露）。新增 `serialize_document()` 统一在写盘时补回 `mc:Ignorable` 引用的声明，`write_xml` 与 `rewrite_document_xml` 两条路径都走它；阶段 24 回归。另外：流程图不再用 VML 嵌 docx（WPS 里退化成挤成一行的文字），改用 `scripts/embed_png.py` 插真正 PNG 图片，Word/WPS 100% 显示；`build_appendix.py` 的 `--out-html` 改为可选、默认不生成，最终交付只出 docx + md 源文本。
- **1.3.4（2026-12-03）**：修复表单格占位符残留。`sanitize()` 生成的基底把 13 个表单格写成 `{{键名}}`，1.3.3 起 `build()` 跳过这些格，导致占位符原样留在交付件里，看起来像被改过。新增 `clear_form_placeholders()`：整格恰好是 `{{键名}}` 的清成空白，含其它真实文本的格逐字不动。阶段 2/4 预期同步改为「占位符清零」，`verify()` 表单格说明改准确；新增阶段 23 验证「占位符清空 + 真实内容保留」。
- **1.3.3（2026-12-03）**：写入范围收窄到 7 个正文字段。
  `build()` 跳过 13 个表单格（姓名/学号/成绩/专业/班级/日期/课程/教师/
  实验名称/序号/地点/台号/指导教师），保留基底原文（脱敏基底里是
  `{{学生姓名}}` 等占位符）交给用户自行填写；`data.json` 即使带了这些键也
  忽略，缺失也不报错，只需 7 个正文字段。`deai_scan()` / `deai_docx()` 新增
  `body_text_nodes()`，清理范围同样限定在正文，不碰表单格与节标题段。
  `verify()` 对表单格打印「保留基底原样，未填充」，是否为未填充基底改由
  7 个正文格判断。阶段 2/3/4/10 测试改为验证「正文照常填、表单格逐字不动」。
- **1.3.2（2026-12-03）**：正文段落规范补齐截图中的三项空白。
  此前脚本已覆盖宋体五号 / Times New Roman 五号 / 左对齐 / 段前后 0 行 /
  固定值 20 磅 / 两个网格勾选项，但「特殊格式：首行缩进 2 字符」「大纲级别：
  正文文本」「方向：从左向右」三项没有写进直接格式，Word 里打开是对话框默认
  值而不是显式值。现在 `w:ind` 写入 `firstLineChars=200`（`firstLine=420` twips
  作兼容后备）、`leftChars/rightChars=0` 并把模板遗留的 `left=420` twips 同步
  归零（避免 WPS 按绝对值另渲染出 2 字符左边距），`w:outlineLvl=9`、`w:bidi=0`。
  `check_typography()` 同步校验五项，`--apply-typography` 可就地修复已有文档。
  新增阶段 22 坏样本防退化；实测样例报告 389 个正文段落 violations=0。
- **1.3.1（2026-12-03）**：修复流程图的「空白方框」与回环路由。
  `to_svg()` / `vml_paragraph()` 补上 `connector` 分支——连接点画成小圆圈
  （SVG `<circle>` / VML `<v:oval>`），空文本不再生成空 textbox；此前它掉进
  通用 `rect`，在图上表现为一个没有文字的 24×24 方框。新增 `right_loop_top`
  规则（源右侧出→外侧上行→目标正上方进入），用于目标右侧已被输出占用的回环。
  `flowchart-standard.md` §2 硬性规则第 7、8 条与 §2.1 路由速查表同步：单页图能用
  `left_loop` / `right_loop` 直连就不要加连接点。附带修正普通转置流程图分支——
  `c ≤ A.nu?` 的「否」改为直达输出（旧版接 `c←c+1` 成死循环），`c←c+1` 改到
  p 循环结束后执行。四张图的 SVG / DOT / PNG / PPTX 与附录页全部重生成。
  填充器与基底未改动。
- **1.3.0（2026-12-03）**：附录独立成规范并补齐出图能力。
  新增 `references/appendix-spec.md`（内容边界：只要标题/流程图/源码；代码注释政策：
  每函数一行、占非空行 4%～8%；A4 尺寸换算；三格式用法；交付前自检）；
  新增 `scripts/build_appendix.py`（清单 JSON → A4 附录页，自带规范外文字自检）；
  内置 `flowchart-model-diagram` 的渲染器到 `scripts/model_diagram/`，新增
  `scripts/export_figures.py`，`flowchart.py` 增加 `--png` / `--pptx` / `--scale`——
  同一份 spec 可出 **SVG / PNG / 原生可编辑 PPTX**，几何与 Word 里的图逐点一致，
  只出 SVG 时仍零依赖。`spec` 新增可选 `label_xy`，用于回环汇合处手工指定标签落点。
  第 2 步补「注释只写功能」的密度要求。填充器与基底未改动。
- **1.2.6（2026-12-03）**：第六节体例 B 定稿为**两级编号**——一级标题
  `1. 实验收获与心得`（编号后一个半角空格、**末尾不加冒号**），二级用 `（1）（2）…`
  全角括号分条、一条一段、段间不空行；第 3、4 节每条以「问题名：」「短标签：」开头。
  明确「用户说『添加编号』即指升到条目这一层」；同篇内不许与「一节一整段」混用。
  `references/writing-guide.md` §六 同步改写。填充器与基底未改动。
- **1.2.5（2026-12-03）**：新增第四节**可直接填写的模板**——
  `assets/design_section_template.html`（A4 版面，样式字号已调；灰色 `.hint` 填写提示屏幕上可见、
  打印与导出 PDF 时自动 `display:none`，不会出现在纸面上）与 `assets/design_section_template.md`
  （同结构 Markdown 版，含 Word 排版参数表）。第 3 步改为「直接套模板，不从零排版」。
  三个子实验槽位、四节骨架、结构体预填，多余子实验整段删除即可。填充器与基底未改动。
- **1.2.4（2026-12-03）**：补「设计思想」写法——**连续一整段**（150–250 字，不拆多段、不分点），
  段内顺序为「用什么存→怎么做→理解到什么」；删除 SKILL 第 3 步残留的错误结构
  「设计思想、数据结构设计、算法描述…」（"数据结构设计"早已并入算法描述）；
  新增单运算实验的算法描述粒度说明（5 条左右，第 1 条交代规模关系，不列全部辅助函数、不插逐项演算）。
  参考稿 `实验二_稀疏矩阵_设计方案.html`。填充器与基底未改动。
- **1.2.3（2026-12-03）**：按用户提供的样本校订第四节版式约定——默认层级为
  `实验一 / 1. 设计思想 / 2. 算法描述 / 3. 实验步骤 / 4. 开发流程`，结构体定义并入算法描述开头；
  算法描述用「编号 + 对象名 + 冒号 + 做法」，开发流程写成一行箭头链；
  保留去底纹去边框的「无色块」硬规则；三线表降为可选；不同题目场景才用 `4.1／4.1.1`。
  参考稿 `assets/design_section_sample.html`。填充器与基底未改动。
- **1.2.2（2026-12-03）**：修复交接审查登记的 11 项确证缺陷（D-01~D-11），
  新增产物定稿前的「去 AI 痕迹」末道步骤与 `--deai` / `--no-deai` / `--strict` 开关；
  纯标准库、零第三方依赖。格式基准与功能不变，`assets/report_base.docx` 未改动。
- **1.2.1**：流程图「结束」居中下方（新增 `down_left_down` 连线规则）、默认关闭红色「流程图」标题。
- **1.2.0**：新增正文排版规范与 `--no-typography` / `--apply-typography` / `typography=PASS|FAIL`。
- **1.1.0 / 1.0.0**：见 `tests/review.md`。
