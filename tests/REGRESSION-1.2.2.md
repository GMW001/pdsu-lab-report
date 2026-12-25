# dsa-lab-report 1.2.2 定版回归证据汇总

> 日期：2026-12-03　　版本：`1.2.1 → 1.2.2`（PATCH，缺陷修复版）
> 数据来源：改后为**同一次完整运行** `/tmp/dsa_122_final.txt`（153 行），改前为
> `_backup_dsa-lab-report_原始/`（1.2.1 交接原件）重跑的同名审计 `/tmp/dsa_121_baseline.txt`。
> 本文所有数字均取自实际命令输出。按红线要求：`run_checks.py` 输出的是**覆盖表逐行「通过」**，
> 并不存在单独的「20/20 PASS」自报行，故本文按实际输出表述；不编造真实运行输出，
> 不沿用样本里的他人姓名学号。
> 逐项缺陷明细见根目录 `KNOWN_ISSUES.md`，评分与历史见 `tests/review.md`。

## 1. 版本与范围

| 项 | 内容 |
|---|---|
| 版本号 | `SKILL.md` frontmatter `version: "1.2.2"`（原 `1.2.1`） |
| 版本性质 | PATCH：只修缺陷、加末道清洗，不改功能与格式基准 |
| 产品代码改动 | 仅 `scripts/build_report.py`、`scripts/flowchart.py` 两个脚本 |
| 格式基准 | `assets/report_base.docx` **全程未改动**（审计输出 `原件安全 大小=666280`） |
| 第三方依赖 | 零（只借鉴 GitHub 写法，未安装任何包） |
| 最终状态 | 独立审计「确认缺陷 0 项」；二十阶段覆盖表 20 行全部「通过」 |

## 2. 六步推进时间线

| 步骤 | 处理对象 | 主要改动 | 新增/增强坏样本 |
|---|---|---|---|
| 1 | D-08 + D-01 | `resolve_golden()` 动态查找并落 `assets/golden_sample.docx`；XML 1.0 非法字符清洗 + 落盘前自校验 | 阶段 10 |
| 2 | D-02 / D-03 / D-07 | `to_dot()` 合法 digraph + DOT 转义；同路径保护；`atomic_replace_docx()` 原子替换 + `--backup` | 阶段 7 增强，新增 11 / 12 / 13 |
| 3 | D-04 / D-05 / D-06 | 去掉静默兜底 + CLI `choices`；参数组合校验；`verify()` 改结构化判据 | 阶段 14 / 15 / 16 |
| 4 | D-09 / D-10 / D-11 | `orthogonalize()` 正交化；全部 25 部件比对；`importlib.util` 按路径加载 | 阶段 17 / 18 / 19 |
| 5 | 末道去 AI 痕迹 | 产物定稿前自动清洗 + `--deai` / `--no-deai` / `--strict`；`SKILL.md` 新增步骤 5 | 阶段 20 |
| 6 | 定版 1.2.2 | 版本号、`KNOWN_ISSUES.md`、`review.md`、`SKILL.md`、审计标题、docstring 同步 | 无（仅文档与元数据） |

### GitHub 借鉴落点（零依赖，仅移植写法）

| 缺陷 / 能力 | 参考来源 | 移植的写法 |
|---|---|---|
| D-01 | W3C XML 1.0 §2.2；python-docx `illegal_xml_chars_RE` | 非法控制字符区间清洗 + 未配对代理项兜底；落盘前 `ET.fromstring` 自校验 |
| D-02 | Graphviz `doc/info/lang.html`；pydot `make_quoted()`；graphviz `quoting.escape()` | `digraph ID { }` 顶层语法；真实换行转字面 `\n`；反斜杠先翻倍防注入 |
| D-07 | `untitaker/python-atomicwrites` | 同目录 `mkstemp` → 校验 → `os.replace` → 失败清理 |
| D-04 / D-05 | CPython `Lib/argparse.py` | `choices` 报「列出合法值」；依赖参数「全给或全不给」组合校验 |
| D-06 | pallets/jinja `meta.find_undeclared_variables()` | 用结构化解析代替全文字符串包含判定 |
| D-09 | Graphviz `splines=ortho` 属性定义 | 「axis-aligned segments」→ 把斜线段拆成 H-V 拐点 |
| D-10 | python-docx `OpcPackage.iter_parts()` | OPC 包 = 全部 part 集合，比对除 `document.xml` 外全部条目 |
| D-11 | CPython `importlib.util` / `Doc/library/importlib.rst` | `spec_from_file_location` + `module_from_spec` + 注册 `sys.modules` + `exec_module` |
| 末道清洗 | `jfilter/clean-text`；`rspeer/python-ftfy`；本机 `humanizer-studio` / `stop-slop` | 可组合小 fixer + `exceptions` 保护；`uncurl_quotes()` / `fix_character_width()`；AI 腔特征表 |

## 3. 11 项确证缺陷：改前 / 改后对照

改前取自 1.2.1 原始备份审计（报「确认缺陷 11 项」），改后取自 1.2.2 审计（报「确认缺陷 0 项」）。两列均为脚本实际输出的证据摘要。

| 编号 | 改前（1.2.1） | 改后（1.2.2） |
|---|---|---|
| D-01 | `XML可解析=False (ParseError)`，静默产出损坏 docx | `build() 异常=None；zip容器完好=True；XML可解析=True` |
| D-02 | `大括号 { 0 / } 1；首语句是图声明=False；label 含裸换行=True` | `大括号 { 1 / } 1；首语句是图声明=True；label 含裸换行=False` |
| D-03 | `BadZipFile: Truncated file header；副本 666280 -> 22` | `ValueError: refuse to overwrite the base document；副本 666280 -> 666280` |
| D-04 | `传入无效章节名未报错；group 落在 ['四_实验设计方案']` | `ValueError: unknown flowchart cell ...; choose from: 一_实验目的及要求, ... 附录` |
| D-05 | `TypeError: '<' not supported between NoneType and int` | `ValueError: --table / --row / --tc must be supplied together ... got table=1, row=None, tc=None` |
| D-06 | `正文字面量触发 SKIP 判据=True；实际排版合格=True` | `verify 跳过=False；实际排版合格=True；verify 判定=PASS` |
| D-07 | `使用 os.replace=False；直接 ZipFile(path,'w')=True` | `两脚本均含 os.replace+atomic_replace_docx=True；就地直写=False` |
| D-08 | `GOLDEN=C:\Users\Administrator\...；当前存在=False（换机即失效）` | `模块级硬编码 GOLDEN=无；动态查找 resolve_golden=True` |
| D-09 | `points=[(100,70),(300,130)]；斜线=True` | `rule=ortho_hv；points=[(100,70),(300,70),(300,130)]；含斜线段=False；side_* 含斜线=False` |
| D-10 | `比对 13/26 部件；未比对 ['[Content_Types].xml', ...]` | `篡改 docProps/custom.xml -> verify 报 CHANGED=True；干净产物覆盖 parts=25/26` |
| D-11 | `build() 内裸 import flowchart=True（依赖调用方 sys.path）` | `干净解释器(sys.path 无 scripts/)build+embed 成功=True；裸 import=False` |

D-12 两版均为「已降级（非缺陷）」：首行契约已文档化，仅缺运行时校验，1.2.2 未实现。

**两处如实报备**：
1. 第四步顺带修掉了未登记的 `side_right` / `side_left` 同类斜线（通用正交兜底一并生效）。
2. 审计判定在修复过程中从「固定字符窗口静态扫描」升级为「真实行为验证」：D-07 曾因 `os.replace` 落在窗口外被误判、D-11 曾因 `build()` 加长把裸 import 推出窗口被误判为已修复，两次都改成更严的判据后如实报回；D-06 / D-09 / D-10 / D-11 最终均为真调函数或起干净子解释器实测。

## 4. 二十阶段坏样本覆盖表

`python tests/run_checks.py` 输出并覆写 `tests/coverage.md`。最终日志中 `| 通过 |` 计数为 **20**（无「未通过」行）。

| 阶段 | 检查路径 | 实测证据（摘要） |
|---|---|---|
| 1 | 结构基线 | `([9, 2, 1], [])` |
| 2 | 正常填充 | `([9, 2, 1], [])` |
| 3 | 缺字段 | `missing data key: 学号` |
| 4 | 特殊字符 | `('张<三>&"', True)` |
| 5 | 长文本多段 | `([9, 2, 1], 60, True)` |
| 6 | 错误路径 | `FileNotFoundError` |
| 7 | 标准流程图 | `([9, 2, 1], 1, 12, True, True, True, True)` |
| 8 | 保留部件 + 幂等 | `(True, True, 1, [9, 2, 1])` |
| 9 | 正文排版规范 | `(True, False, True, True, False, True, True)` |
| 10 | XML 非法控制字符 | `('张三四', False, True, True, [9, 2, 1])` |
| 11 | DOT 语法合法 | `(True, True, True, True, True)` |
| 12 | out == base 保护 | `('ValueError', True, [9, 2, 1])` |
| 13 | 原子覆写 | `('ValueError', True, True, True)` |
| 14 | 无效章节名 | `('ValueError', [])` |
| 15 | 参数组合校验 | `('ValueError', '未抛错', [9, 2, 1])` |
| 16 | 排版校验不被绕过 | `(False, True, True, True)` |
| 17 | 正交折线 | `(True, 3, 'ortho_hv', 2, True, True)` |
| 18 | 全部件保全 | `(True, True, True, True)` |
| 19 | 显式路径加载 | `(True, True, [9, 2, 1], False)` |
| 20 | 末道去 AI 痕迹 | `(True, True, True, True, True, True, True, True, True)` |

完整「专属坏样本 / 预期 / 实测证据 / 结果」四列见 `tests/coverage.md`。

## 5. 正常生成 + `--verify` 输出

命令：

```bash
python scripts/build_report.py --build --data assets/example_data.json \
       --out out.docx --flowchart assets/flowchart_example.json
python scripts/build_report.py --verify --docx out.docx
```

`--verify` 关键行（[5] 段实际输出）：

```
tables=3 rows=[9, 2, 1]
[学生姓名] '张三'
[学号] '202600000000'
...（20 个字段逐项打印）...
flowchart_vml_groups=1
preserved=OK parts=25/26 (all entries except word/document.xml; 19 files + 6 dirs)
typography=PASS body_paragraphs=389 violations=0
deai_residual=CLEAN kinds=0 hits=0 (默认组)
```

`--dot` 产物前 4 行（合法 digraph，[6] 段）：

```
// Generated by dsa-lab-report/scripts/flowchart.py
// Compatible with skills/word-flowchart (Graphviz neato -n2 -Tpng).
digraph dsa_flowchart {
    graph [layout=neato, splines=ortho, ...
```

## 6. 专项实测

### 6.1 末道去 AI 痕迹（脏数据对照）

脏样本在「四_实验设计方案」注入 `实验四·稀疏矩阵 ✅ “综上所述” **加粗** NBSP`、
`定义结构 → 编写函数`、`int **pp = nullptr;`。`--no-deai` 为关闭清洗的对照组。

| 符号 | `--no-deai`（对照） | 默认生成 | `--strict` |
|---|---|---|---|
| 中点 / emoji / 弯引号 / NBSP / 成对 `**加粗**` | 全部存在 | 全部不存在 | — |
| 箭头 `→` | 存在 | 存在（默认保留） | 清除 |
| `int **pp`、代码字面量 | 存在 | 存在（未误伤） | 存在 |

- `--deai --docx 报告.docx --backup`：`deai=CLEANED hits=6 text_nodes=1`，逐项列出命中
  （`Markdown **加粗` / `MIDDLE DOT` / `emoji` / 左右弯引号 / `NBSP` 各 1），并生成
  `报告.docx.bak`（实测 674994 B，原文件 674976 B）。
- `--strict`：`deai=CLEANED hits=1 text_nodes=1`（`→ 箭头` x1）。
- 干净产物 `--verify`：`preserved=OK parts=25/26`、`typography=PASS body_paragraphs=311 violations=0`、
  `deai_residual=CLEAN`。该样本未嵌流程图，故 `flowchart_vml_groups=0`（预期）。

### 6.2 其他开关

- `--backup` 在 `--apply-typography` 与 `flowchart.py --embed` 两条就地覆写入口均生效。
- `--verify` 对篡改 `docProps/custom.xml` 的产物报 `CHANGED` 并列出差异部件（阶段 18）。
- 本机 `command -v dot` → `NOT_INSTALLED`，`.gv` 只做语法校验，**未实渲染**。

## 7. 独立审计结论

```
# 缺陷复现证据（dsa-lab-report 1.2.2）
...
确认缺陷 0 项；详见 KNOWN_ISSUES.md。
```

D-01~D-11 全部为「已修复/变化」，D-12「已降级（非缺陷）」，两项「已排除-1/-2」为「非缺陷」，
另有 `D-03b 原件安全` 确认 `assets/report_base.docx` 大小恒为 666280 B。

## 8. 改动范围与回滚

改动范围以 SHA-256 逐文件比对 `_backup_dsa-lab-report_原始/`（1.2.1 交接原件，23 个文件，与
`MANIFEST.txt` 全吻合）得出。**统计时本文尚未创建**，故清单为 8 改 + 1 增；加上本文共
**8 改 + 2 增**。

| 类别 | 文件 |
|---|---|
| 产品代码（2） | `scripts/build_report.py`、`scripts/flowchart.py` |
| 测试（3） | `tests/run_checks.py`、`tests/audit_defects.py`、`tests/coverage.md`（脚本自动覆写） |
| 文档与元数据（3） | `SKILL.md`、`KNOWN_ISSUES.md`、`tests/review.md` |
| 新增（2） | `assets/golden_sample.docx`（交接包样本）、`tests/REGRESSION-1.2.2.md`（本文） |

**未改动**：`assets/report_base.docx`、`references/` 规范正文、`LICENSE`、`AGENTS.md`、
`dsh/`、`skills/word-flowchart/`、原始 zip、临时解压目录。

**回滚**：把 `_backup_dsa-lab-report_原始/` 整个目录复制回 `dsa-lab-report/` 即为 1.2.1 原始状态；
该备份全程只读，可随时重跑审计做前后对照（改前实证即来自此处）。

## 9. 未验证项与红线

1. 本机无 Graphviz `dot` / `neato`：1.2.2 的 `.gv` 已是合法 digraph 并通过语法断言，但**未实渲染**。
2. 本机无 Word COM 目视通道：VML 环绕观感、段落对话框数值显示未做 GUI 目视确认；已验证的是
   zip/XML 合法、编辑器可解析、文本框文字正确、表格不退化。
3. `assets/example_data.json` 是脱敏示例；生成正式报告必须替换为学生本人真实内容、真实代码与
   **真实运行输出**，绝不编造。
4. 原始样本含他人真实姓名学号，仅作格式基准，禁止写入新报告。
5. `D-12` 首行运行时校验为可选健壮性建议，1.2.2 未实现。

## 10. 复现命令

```bash
cd dsa-lab-report
python -m py_compile scripts/build_report.py scripts/flowchart.py tests/run_checks.py tests/audit_defects.py
python tests/run_checks.py          # 覆写 tests/coverage.md
python tests/audit_defects.py       # 只读，临时目录操作，不改产品文件
python scripts/build_report.py --build --data assets/example_data.json \
       --out out.docx --flowchart assets/flowchart_example.json
python scripts/build_report.py --verify --docx out.docx
```
