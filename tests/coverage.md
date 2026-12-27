# 五十五阶段坏样本覆盖表

每次修改脚本或基底后重跑 `python tests/run_checks.py`。

| 检查路径 | 专属坏样本 | 预期 | 实测证据 | 结果 |
|---|---|---|---|---|
| 阶段1 结构基线 | golden 样本脱敏后逐格检查 | ([9, 2, 1], []) | ([9, 2, 1], []) | 通过 |
| 阶段2 只填正文且表单格清空 | 6 正文无占位符残留；13 表单格（含姓名/学号）既无填入值也无 {{占位符}} | ([9, 2, 1], [], []) | ([9, 2, 1], [], []) | 通过 |
| 阶段3 缺字段与表单键忽略 | 删正文字段须报错；仅给 6 正文键（无姓名学号）也能构建 | ('missing data key: 四_实验设计方案', True) | ('missing data key: 四_实验设计方案', True) | 通过 |
| 阶段4 特殊字符 | 正文含 & < > 换行；姓名格占位符已清成空白 | ('', True) | ('', True) | 通过 |
| 阶段5 长文本多段 | 60 行附录含 <iostream> 与 & | ([9, 2, 1], 60, True) | ([9, 2, 1], 60, True) | 通过 |
| 阶段6 错误路径 | 不存在的 golden 样本路径 | FileNotFoundError | FileNotFoundError | 通过 |
| 阶段7 标准流程图 | 含菱形/平行四边形/回环的 spec，嵌入后校验 VML+SVG+DOT；并验证结束居中、无红色标题 | ([9, 2, 1], 1, 12, True, True, True, True) | ([9, 2, 1], 1, 12, True, True, True, True) | 通过 |
| 阶段8 保留部件+幂等 | 连续嵌入两次后比对 header/styles/numbering/settings/fontTable/media | (True, True, 1, [9, 2, 1]) | (True, True, 1, [9, 2, 1]) | 通过 |
| 阶段9 正文排版规范 | 故意改成 line=312/auto、段前后100、eastAsia=微软雅黑、sz=24，再就地修复；并验证 --no-typography 保留样本原样 | (True, False, True, True, False, True, True) | (True, False, True, True, False, True, True) | 通过 |
| 阶段10 XML非法控制字符 | 正文混入 \x0b \x0c \x00，验证清洗后 document.xml 可解析、zip 完好、表格不退化 | (True, False, True, True, [9, 2, 1]) | (True, False, True, True, [9, 2, 1]) | 通过 |
| 阶段11 DOT语法合法 | label 混入 " 与真实换行与 \path，验证图声明/大括号配对/转义后无裸换行 | (True, True, True, True, True) | (True, True, True, True, True) | 通过 |
| 阶段12 out==base 保护 | --out 与 --base 指向同一文件，须抛 ValueError 且副本字节不变 | ('ValueError', True, [9, 2, 1]) | ('ValueError', True, [9, 2, 1]) | 通过 |
| 阶段13 原子覆写 | 注入 XML 非法字符模拟写入失败，验证目标字节不变、zip 完好、两入口均用 os.replace | ('ValueError', True, True, True) | ('ValueError', True, True, True) | 通过 |
| 阶段14 无效章节名 | 传入不存在的章节名，须抛 ValueError 且列出合法选项、不偷偷插到默认格 | ('ValueError', []) | ('ValueError', []) | 通过 |
| 阶段15 参数组合校验 | 只给 --table 须抛 ValueError（非 TypeError）；三者齐全仍能正常嵌入 | ('ValueError', '未抛错', [9, 2, 1]) | ('ValueError', '未抛错', [9, 2, 1]) | 通过 |
| 阶段16 排版校验不被绕过 | 正文含 {{学生姓名}} 字面量仍须 PASS；真正的 20 格占位符基底仍 SKIP | (False, True, True, True) | (False, True, True, True) | 通过 |
| 阶段17 正交折线 | 显式 down 且 x 不同须退化为正交折线；同 x 仍是直线；side_* 亦不得斜 | (True, 3, 'ortho_hv', 2, True, True) | (True, 3, 'ortho_hv', 2, True, True) | 通过 |
| 阶段18 全部件保全 | 篡改 docProps/custom.xml 须报 CHANGED 并列出部件；干净产物覆盖 25/26 | (True, True, True, True) | (True, True, True, True) | 通过 |
| 阶段19 显式路径加载 | 零 sys.path 子解释器按文件加载 build_report 并带流程图 build 成功 | (True, True, [9, 2, 1], False) | (True, True, [9, 2, 1], False) | 通过 |
| 阶段20 末道去AI痕迹 | ·/emoji/弯引号/NBSP/**加粗** 须清除；C++ 指针与代码不动；箭头默认保留、--strict 清除；无命中不重写且幂等 | (True, True, True, True, True, True, True, True, True) | (True, True, True, True, True, True, True, True, True) | 通过 |
| 阶段21 连接点与回环路由 | connector 在 SVG/VML 须画圆圈且无空文本；right_loop_top 外侧上行后从正上方进入 | (True, True, True, True, True, True) | (True, True, True, True, True, True) | 通过 |
| 阶段22 段落缩进与大纲方向 | 正文须首行缩进2字符/左右0字符/大纲正文文本/从左向右；破坏后须检出并能就地修复 | (True, True, True, True, True, True) | (True, True, True, True, True, True) | 通过 |
| 阶段23 表单格占位符清零与真实内容保留 | 占位符基底生成件表单格须空白；基底真实文本（年 月 日）须逐字保留，其余仍空白 | (True, True, True) | (True, True, True) | 通过 |
| 阶段24 命名空间声明保留 | serialize_document 须补回 mc:Ignorable 引用的 xmlns；无 Ignorable 时幂等 | (True, True, True) | (True, True, True) | 通过 |
| 阶段25 图片关系命名空间格式 | embed_png 写出的 rels/Content_Types 须为无前缀标准格式；r:embed 均能在 rels 命中 | (True, True, True, True) | (True, True, True, True) | 通过 |
| 阶段26 首行契约与退出码 | 首行不等于模板标题须抛 ValueError；破例产物 verify 须 section_titles=FAIL 且返回 False；正常数据 verdict=PASS | ('ValueError', False, True, True, True) | ('ValueError', False, True, True, True) | 通过 |
| 阶段27 一条命令出成品 | make_report.py 须 build + 出 PNG + 嵌图 + verify 一次完成；退出码 0、report_figures 有 1 张 PNG、附录多一个 inline 图；标题写错须在写盘前拦截 | (0, True, True, 1, True, 'SystemExit', False) | (0, True, True, 1, True, 'SystemExit', False) | 通过 |
| 阶段28 嵌图原子写与备份 | 坏 PNG 须抛 ValueError 且目标字节不变；--backup 须留 .bak；成功嵌图只新增 1 个 word/media 条目 | ('ValueError', True, True, 1) | ('ValueError', True, True, 1) | 通过 |
| 阶段29 SVG 限高 | 超过 --max-height 时只缩 width/height 且 viewBox 不变；未超过时原样返回 | (True, True, True, True, True) | (True, True, True, True, True) | 通过 |
| 阶段30 文本差异化只改正文 | data.json 安全模式：首行标题不动、正文连接词被替换、结果仍是合法 JSON | (True, True, True, True) | (True, True, True, True) | 通过 |
| 阶段31 标题破例开关对 verify 生效 | 不带开关仍 section_titles=FAIL 且返回 False；带 --allow-title-mismatch 时 section_titles=SKIP 且 verdict=PASS（严格模式未被削弱） | (False, True, True, True, True) | (False, True, True, True, True) | 通过 |
| 阶段32 图片命名空间与绘图 ID | 插入的图必须是 <pic:pic> 命名空间（不能是 a:pic）；wp:docPr 与 pic:cNvPr 的 id 全文档唯一 | (True, True, True) | (True, True, True) | 通过 |
| 阶段33 槽位扫描与内容覆盖提示 | inspect 能列出 [9,2,1] 与内置 key；内容齐全时 content_coverage=PASS；缺维度时 WARN 但不影响 verdict（advisory，不误杀变体措辞） | (True, True, True, True, True) | (True, True, True, True, True) | 通过 |
| 阶段34 独立校验与解包往返 | 干净文件 validate 无问题；把 pic:pic 改成 a:pic 必须被报出；unpack→pack 后结构仍是 [9, 2, 1] 且 validate 通过 | (True, True, True, True) | (True, True, True, True) | 通过 |
| 阶段35 正文不加粗与标题段间距 | 六节正文 b=0；二节标题段 beforeAutospacing=0；破坏成加粗+自动间距后 check 必须 FAIL，apply_typography 后 PASS | (True, True, False, True) | (True, True, False, True) | 通过 |
| 阶段36 旧文件命名空间修复 | 把 pic:pic 改回 a:pic 的旧文件 validate 必须报错；--fix-namespace 后 retagged=图片数×6 且 validate 通过 | (True, True, True, True) | (True, True, True, True) | 通过 |
| 阶段37 仅标题基底不继承粗体 | 基底每节只有标题一段时，正文不得继承标题粗体（关掉 typography 也能对） | (True, True) | (True, True) | 通过 |
| 阶段38 自定义标题旁车 | sanitize 记录原标题；标题不同的自定义基底不带 --allow-title-mismatch 也能 build/verify 通过；写错标题仍必须报错 | (True, True, True) | (True, True, True) | 通过 |
| 阶段39 画布自动扩展 | 回环通道超出 width 时 norm_spec 必须扩画布，且 SVG viewBox 与扩展后的宽高一致 | (True, True, True) | (True, True, True) | 通过 |
| 阶段40 三节标题保留 | build 后三节只剩标题一段（不得整格清空）；基底里用户已填的设备内容必须原样保留 | (True, True) | (True, True) | 通过 |
| 阶段41 三节内容保真 | 基底里三节已有标题+设备行时，先 --sanitize 再 build，两段都必须保留 | (True, True) | (True, True) | 通过 |
| 阶段42 设备环境自动填充 | 附录是 C++ 时填 Code::Blocks、Java 时填 IntelliJ IDEA；命中用户显式给出的三节内容时以用户为准 | (True, True, True) | (True, True, True) | 通过 |
| 阶段43 三节自定义标题不误判 | 基底三节标题写作「三、实验设备与环境（软件）」时，build/verify 必须通过且标题原样保留 | (True, True) | (True, True) | 通过 |
| 阶段44 首行标题拆分 | 默认原样保留文档里的标题（不注入样本的格式说明），--complete-titles 才补全为契约标题 | (True, True) | (True, True) | 通过 |
| 阶段45 编译检查 | 附录能拆出源码段；无编译器时 SKIP 返回 True；编译器返回 0/1 时分别 PASS/FAIL | (True, True, True, True) | (True, True, True, True) | 通过 |
| 阶段46 左回环不越界 | left_loop 的通道必须平移到画布内（不得出现负坐标），画布宽度同时扩展 | (True, True, True) | (True, True, True) | 通过 |
| 阶段47 带后缀标题切段 | 附录写成「实验一 描述（graph.cpp）：」时须切出 2 个源码单元，每段从 #include 开始 | (True, True, True) | (True, True, True) | 通过 |
| 阶段48 文风档案 | learn 写出 profile + card（含四/六两节）；对同一份报告 check 的 style_match=1.00 PASS | (True, True, True) | (True, True, True) | 通过 |
| 阶段49 相似度审计 | 同一份报告的副本放进 corpus：须报 max=100.00% 且判定 FAIL、退出码 1 | (True, True) | (True, True) | 通过 |
| 阶段50 原文装配 | compose_sections 原样装配 design/structure_code/flow，为 functions 与 procedure 自动补 1..n 编号；六节带五个标签；旧 --facts 入口不再可用 | (True, True, True, True) | (True, True, True, True) | 通过 |
| 阶段51 文风硬门禁 | 短篇干净正文在 1.4.1 门禁下 PASS（字数只打 info）；追加「综上所述」须 FAIL R3 且退出码 1 | (True, True) | (True, True) | 通过 |
| 阶段52 多实验分块与原文保真 | 两个实验各有一套四节；procedure 按 1..n 编号、每条独占一行；flow 原样出现 | (True, True, True, True) | (True, True, True, True) | 通过 |
| 阶段53 装配器拒绝嵌套说法/缺键 | functions 为嵌套数组、structure_code 为数组、缺 design 均须抛 ValueError，不静默取随机项 | (True, True, True) | (True, True, True) | 通过 |
| 阶段54 文风与编号门禁 | 「不仅……而且……」触发 R3；超过 100 字触发 R5；重复整句触发 R6；实验步骤缺编号触发 R7；算法描述缺编号触发 R8 | (True, True, True, True, True) | (True, True, True, True, True) | 通过 |
| 阶段55 示例与旧句式库清理 | assets/example_data.json 生成的报告通过 rules=8；phrasebook/render_sections 已移除；指南无旧变体/凑字规定 | (True, True, True, True) | (True, True, True, True) | 通过 |

## 说明

- 覆盖表按路径记录实测证据，不用通过率计数代替证据。
- 阶段 1/2/5/7/8 同时校验表格结构 `tables=3 rows=[9, 2, 1]`。
- 阶段 7 校验 6 种 GB/T 1526 符号生成的 VML 绘图、SVG well-formed 与 DOT 正交规则；
  并断言「结束」与判断框同 x（居中下方）、VML 内无多余「流程图」标题。
- 阶段 8 逐字节比对非正文部件，落实「保留封面/页眉页脚/样式，只替换正文」；
  连续嵌入两次只保留 1 个 VML group（幂等）。
- 阶段 9 校验正文排版（中文宋体 / 西文 TNR / 五号 21 半点 / 固定 20 磅 400 twips /
  段前后 0 行）；坏样本故意破坏后必须 FAIL，就地修复后 PASS，
  `--no-typography` 产物保持样本原样（预期不合规）。
- 阶段 10 校验 XML 1.0 非法控制字符（\x0b / \x0c / \x00）在写入 <w:t> 前被清洗，
  且落盘前自校验保证 document.xml 可解析；杜绝「zip 完好但 Word 报文档损坏」的静默缺陷。
- 阶段 11 校验 DOT 是合法 digraph（图声明、大括号配对、label 内无裸换行）；
  引号 / 反斜杠 / 真实换行统一转义，依据 Graphviz lang.html 与 graphviz / pydot 官方实现。
- 阶段 12 校验 --out 与 --base 同路径时抛 ValueError，且基底副本字节不变。
- 阶段 13 校验就地覆写走同目录临时文件 + os.replace；写入失败时目标文件完好、zip 可解析。
- 阶段 14 校验无效 --flowchart-cell 抛 ValueError 并列出合法选项，不静默回退默认格。
- 阶段 15 校验 --table/--row/--tc 必须三者齐全，单给时抛 ValueError 而非 TypeError。
- 阶段 16 校验正文含 {{学生姓名}} 字面量时 verify() 仍执行排版检查（PASS），
  而 20 格全占位符的基底仍 SKIP；判据基于字段单元格结构，非全文字符串包含。
- 阶段 17 校验所有边均为正交折线：显式 rule=down 且两端 x 不同时退化为 ortho_hv，
  同 x 仍保留直线，side_right / side_left 同族斜线亦被拆成 H-V 拐点；
  判据依据 Graphviz `splines=ortho` 的 axis-aligned segments 定义。
- 阶段 18 校验 verify() 比对除 word/document.xml 外的全部 25/26 个 zip 条目；
  篡改 docProps/custom.xml（旧 13 项白名单外）必须报 CHANGED 并列出差异部件。
- 阶段 19 校验「sys.path 不含 scripts/」的干净子解释器按文件路径加载 build_report 后
  仍能 build + 嵌入流程图；依据 CPython importlib「Importing a source file directly」配方。
- 阶段 20 校验末道去 AI 痕迹：`·` / emoji / 弯引号 / NBSP / 成对 `**加粗**` 被清除，
  C++ 指针声明（`int **p;`）与代码字面量原样保留，箭头属 strict 组默认保留、
  `--strict` 才清；无命中不重写（字节不变）、可幂等、`verify` 报 `deai_residual=CLEAN`。
  实现借鉴 clean-text 的可组合 fixer / exceptions 保护、ftfy 的定向 Unicode 修复，
  不使用会改变含义的 NFKC；措辞类套路不自动改写，避免破坏技术表述。
- 阶段 21 校验连接点与回环路由：`connector` 在 SVG 是 `<circle>`、在 VML 是 `<v:oval>`，
  空 `text` 不生成空 textbox（1.3.1 前掉进 rect 分支变成「不明原因的方框」）；
  `right_loop_top` 沿外侧通道上行后从目标正上方进入，折线不穿框。
- 阶段 25 校验 embed_png 写出的 rels 与 [Content_Types].xml 是无前缀标准格式，
  且每个 r:embed 都能在 rels 里命中（1.3.9 的「图片显示空框」回归）。
- 阶段 26 校验首行契约：正文首行不等于模板标题时 build 抛 ValueError；
  用 --allow-title-mismatch 破例后 verify 仍报 section_titles=FAIL 并返回 False，
  同时正常数据的 verdict=PASS，防止「一律 FAIL」的假修复。
- 阶段 27 校验 `make_report.py` 一条命令出成品：填表 → 出 PNG → 嵌附录 → 校验，
  退出码 0、`report_figures/` 有 PNG、附录 inline 图数增加、`verdict=PASS`。
- 阶段 28 校验 `embed_png` 走原子写：坏 PNG 抛错且目标字节不变；`--backup` 留 `.bak`；
  成功嵌图只新增一个 `word/media` 条目（1.3.13 起它不再直接覆盖 zip）。
- 阶段 29 校验 `flowchart.py --svg --max-height`：只缩 `width`/`height`，`viewBox` 不变，
  超过限制时按比例缩小、未超过时保持原尺寸（A4 收尺寸不再手改 SVG）。
- 阶段 30 校验 `diversify.py --text data.json`：只改 6 个正文键的正文行，每节首行标题逐字保留，替换后 JSON 仍可解析。
- 阶段 31 校验 `--allow-title-mismatch` 同时作用于 build 与 verify：不带开关时 section_titles=FAIL 并返回 False，带开关时 SKIP 且 verdict=PASS。
- 阶段 32 校验嵌图命名空间与绘图 ID：必须是 `<pic:pic>`（不是 `a:pic`），`wp:docPr` / `pic:cNvPr` 的 id 全文档唯一（1.3.16 之前的两个隐患）。
- 阶段 33 校验 `--inspect` 能列出表格行列与内置 key 映射；`content_coverage` 在正文齐全时 PASS、缺维度时 WARN，且 WARN 不影响 verdict（advisory）。
- 阶段 34 校验 `--validate`（不依赖基底的独立结构校验）与 `--unpack/--pack` 往返：把 `pic:pic` 改成 `a:pic` 必须被报出，往返后仍是 `[9,2,1]` 且 validate 通过。
- 阶段 35 校验正文不加粗（b=0）与标题段段前/段后为 0：破坏成加粗 + 自动间距后 `check_typography` 必须 FAIL，`apply_typography` 后 PASS。
- 阶段 36 校验 `--fix-namespace`：把 `pic:*` 改回 `a:*` 的旧文件 validate 必须报错，修复后 `retagged = 图片数×6` 且 validate 通过（用于救 1.3.15 及更早的产物）。
- 阶段 50 校验 v1.4.1 原文装配：只放标题与作者原句，函数说明与步骤自动编号；旧 `--facts` 入口不再可用。
- 阶段 51 校验新门禁：短而具体的正文 PASS，字数只打印 `[info]`；塞入「综上所述」FAIL R3。
- 阶段 52 校验多实验分块、步骤逐行从 1 连续编号、flow 原样保留。
- 阶段 53 校验装配器拒绝旧的嵌套说法数组、数组 structure_code 与缺键。
- 阶段 54 校验空话模板句、超过 100 字的句子、跨节重复整句分别触发 R3/R5/R6；实验步骤、算法描述缺编号分别触发 R7/R8。
- 阶段 55 校验仓库示例正文通过 rules=8，旧的 phrasebook/render_sections 与凑字规定已清除。
- 未验证项：VML 在 Word / WPS 中的目视渲染（本机无 Word COM 通道），
  需要 100% 保真时用 `--svg` 交用户手动插入。

