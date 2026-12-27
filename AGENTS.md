# AGENTS.md — dsa-lab-report

本目录是一个**中文《数据结构与算法》实验报告生成 Skill / Agent 能力包**。
当用户要求「写数据结构实验报告」「按模板生成实验报告」「做个和实验四样本一模一样的报告」时使用。

- 机器可读 Skill 入口：`SKILL.md`（WorkBuddy / Claude Skills / DSH 通用格式）。
- 本文件 `AGENTS.md`：给 Codex / DSH / 其它读 AGENTS.md 的 Agent 的规则与红线。
- 逐格格式规格：`references/format-spec.md`；流程图规范：`references/flowchart-standard.md`。
- 引入的第三方 Skill：`skills/word-flowchart/`（MIT，见 `skills/word-flowchart/SOURCE.md`）。

## 一、快速使用

```bash
# 1. 按 references/writing-guide.md 写正文并准备 data.json（只需 6 个正文字段；
#    13 个表单格由用户自行填写；三节由 skill 按语言自动补一行环境）
python scripts/build_report.py --list-fields   # 20 个字段名；build() 只写其中 6 个正文字段

# 2. 一条命令出成品（推荐，1.3.13+）：填表 + 出 PNG 流程图 + 嵌附录 + 校验
python scripts/make_report.py --data data.json --out report.docx \
  --figure "实验一=assets/flowchart_example.json"
# 不要流程图就去掉 --figure；100% 样本原样追加 --no-typography
# 老文档就地补规范：--apply-typography --docx old.docx

# 3. 分步（要单独调图时）：build -> 出图 -> embed_png -> verify
python scripts/build_report.py --build --data data.json --out report.docx
python scripts/flowchart.py --spec spec.json --png out/fig.png
python scripts/embed_png.py --docx report.docx --cell 附录 --image "实验一=out/fig.png" --in-place --backup
python scripts/build_report.py --verify --docx report.docx   # FAIL 时退出码 1

# 4. 单独出流程图（不需要 Graphviz）
python scripts/flowchart.py --spec spec.json --svg flow.svg --dot flow.gv
```

常用参数：`--base <基底.docx>`、`--figure 标题=spec.json[:宽度]`（可重复）、`--cell <大节名>`、`--sample <新样本.docx>`、`--no-typography`、`--apply-typography --docx`、`--allow-title-mismatch`（仅自定义基底标题不同时）。

## 二、必须遵守的红线

1. **表格骨架由基底保证，正文排版由脚本强制写入**：`assets/report_base.docx` 是 golden 样本逐格脱敏后的完整副本。
   脚本只替换 6 个正文字段所在单元格的文字，**不得**重建表格、不得改 `styles.xml` / `header1.xml` /
   `numbering.xml` / `settings.xml` / `fontTable.xml` / `word/media/*`。
   `--verify` 会逐字节比对这些非正文部件，输出 `preserved=OK` 才算通过
   （嵌 PNG 流程图时，新增的 `word/media/*` 与随之变更的 `document.xml.rels`、
   `[Content_Types].xml` 属预期变更，会单列成 `embedded-image parts (expected)`）。
   **唯一例外（1.2.0 起）**：用户给定的正文规范（中文宋体 / 西文 Times New Roman / 五号 21 半点 /
   固定 20 磅 400 twips / 段前后 0 行 / 左对齐 / 与网格对齐）由 `apply_typography()` 在写盘前
   强制写入各大节正文段的 `rPr` / `pPr`；表头 5 行、各节标题段、含 VML 绘图的段落**一律跳过**。
   原因：golden 样本各节正文格式是混搭的（小四宋体、微软雅黑、`line=312 auto`、段前后 100 twips），
   并不统一符合规范。`--no-typography` 可关闭，回到 100% 样本原样。
2. **绝不编造真实运行输出**：附录代码优先用用户本人程序；未提供时生成参考实现并加注释
   `// 参考实现，请替换为你本人调试通过的程序`。五、实验结果不得编造运行结果。
3. **三、实验设备与环境自动填，但不得编造不存在的语言**：按附录代码推断语言后填 `Windows 10 操作系统，<IDE> 编程环境`；判断不出语言时只留标题。
4. **绝不沿用样本个人信息**：`<学号>` / `<姓名>` 只出现在脱敏前的原始样本里，
   `example_data.json` 已替换为「张三 / 202600000000」。
5. **流程图必须是教材式标准程序框图**：起止框圆角/椭圆、I/O 平行四边形、判断菱形、
   处理矩形、黑白、正交箭头、是/否标注、回环走外侧通道。禁止用 Mermaid 默认圆角风替代。
   详见 `references/flowchart-standard.md`。
6. **报告结构不得破坏**：`tables=3 rows=[9, 2, 1]`；大节首行必须逐字照抄 `format-spec.md`。
7. **不删除、不安装、不上传**：不删用户 Downloads 原件、不装依赖、不对外发送、不提交仓库。

## 三、环境与依赖

- Python 3.8+，报告主链路**仅标准库**：`zipfile` / `xml.etree.ElementTree` / `json` / `argparse`。
- **不需要** `python-docx`、不需要 Office / Word COM、不需要 Graphviz。
- **只有嵌 PNG 流程图需要 Pillow**（`pip install pillow`）；`--pptx` 另需 `python-pptx`。只出 `--svg` 时仍零依赖，但附录图默认走 PNG，所以正式出报告需要 Pillow（1.3.13 起，`make_report.py --figure` 内部会用到）。
- 与 `RempleXI/word-docx-writer` 的差异（已核实其 AGENTS.md / SKILL.md）：
  该仓库主体也是 OOXML，但 COM 路径依赖 `pywin32`；本 Skill 全程纯 OOXML，
  连插图都是 `<wp:inline>` + 图片关系，不碰 COM。
- 本机 **没有 Graphviz `dot` / `neato`**（2026-12-03 核实）。`--dot` 只是输出源码供
  用户日后复核，不宣称已渲染 PNG；实际出图走 `--svg` / `--png`。

## 四、关键实现与常见坑

- **模板套用**：`word-docx-writer` 的做法是「定位首个标题 1 段落与末尾 `sectPr`，替换两者之间」。
  本 Skill 更彻底——整份样本原样保留，只改单元格文字，因此封面、页眉页脚、样式、
  内置图片全部原封不动，不存在"替换正文"的边界判断风险。
- **OOXML 命名空间**：用 ElementTree 重写 `document.xml` 会丢弃未使用的 `xmlns` 声明，
  而根标签 `mc:Ignorable="w14 w15 wp14"` 仍引用它们。`read_xml()` 会先从原 XML 头部
  重新注册所有前缀；新增 VML 绘图时额外注册 `v` / `o`。
- **样式子元素顺序**：`w:rPr` / `w:pPr` 子元素有固定顺序，克隆段落模板时不要重排。
  `apply_typography()` 用 `ordered_child()` 按 `PPR_ORDER` / `RPR_ORDER` 插入缺失元素，
  不能简单 `append` 到末尾，否则 Word 可能忽略或报修复。
- **同文件读写**：`--apply-typography` / `embed_png --in-place` 要在原 docx 上覆盖写。
  两者都走 `atomic_write_package()`（同目录 mkstemp → 校验 → `os.replace`），
  先读进内存、失败不损坏目标；`--backup` 保留 `.bak`。
- **加部件必须另走函数**：`atomic_replace_docx()` 只能替换已有部件；嵌 PNG 会新增
  `word/media/*`，所以 `embed_png.py` 用 `atomic_write_package()`（1.3.13 起）。
- **占位符误判**：附录 C++ 代码含 `a1={{1,0,3,0},...}`，`--verify` 判断"是不是基底模板"时
  必须只匹配 20 个字段的精确 `{{字段名}}`，不能用 `"{{" in text` 粗判。
- **单元格段落**：大节单元格用 `set_cell_section()` 克隆样本的标题段与正文段 rPr/pPr，
  换行用 `\n` 拆成多段，不能塞一个带 `\n` 的 `w:t`。
- **流程图用 PNG，不用 VML（1.3.5 起）**：`<wp:inline>` 嵌入型，插在对应源码之后；
  浮动图（`wp:anchor`）在单元格里锚点会塌缩、多图重叠（1.3.7 踩过）。
  VML 代码（`v:group`）只在弃用路径 `--flowchart` / `--embed` 里保留。
- **目标文件占用**：docx 被 Word 打开时写入会失败，输出到新文件即可。
- **待目视确认**：Word / WPS 里的实际观感本机无法用 COM 目视验证；
  需要 100% 保真时用 `--svg` 交用户手动插入。

## 五、DSH 插件入口

见 `dsh/PLUGIN.md`。本包自带入口说明，**不会自动写入** `~/.dsh`；
注册需用户显式执行该文件中的复制命令。

## 五·五、写作口径与语言审校（1.4.2）

- 第四、六节**自己组织完整句子**，先读 `references/writing-guide.md`。不要用句式库、槽位、随机同义词或“每个字段多种说法”拼正文；`references/phrasebook.json` 与 `scripts/render_sections.py` 已删除。
- 写完后把原文写进 `draft.json`，运行 `scripts/compose_sections.py --draft draft.json --out sections.json` 装配标题、标签与段落。装配器不生成句子、不改写原话。
- 算法描述与实验步骤逐条编号，统一用 `1. `、`2. `……：`functions` / `procedure` 只写条目正文，由装配器补连续编号；直接写 `data.json` 时自己编号，不能留成无编号行。
- 四条底线：不编运行输出，不编调试经历，不沿用他人信息，不把“提升能力/奠定基础/通过实验深刻认识到”这类空话当结论。没有实际调试问题就如实写“本次实验未记录到需要单独说明的问题”。
- 长度、设计思想段长、实验步骤条数**不设硬指标**，不要为过门禁凑字。`standard_gate.py report.docx` 必须 `standard_gate=PASS rules=8 failed=0`；`[info]` 只作参考。
- `anti_similarity.py` 是可选诊断，不是写作目标。有用户本人旧稿时可看统计偏差，但不得为降低重合率改掉准确的技术表述；不要主动扫描他人的稿子。
- 生成前自检：正文中能否找到函数名、字段名、循环/边界条件等具体信息？有没有一段删掉后不损失任何内容？有则删。


## 六、许可证

MIT，见 `LICENSE`。第三方组件 `skills/word-flowchart/` 同为 MIT
（Copyright (c) 2026 wen-jy），其 LICENSE 原文随包保留。
