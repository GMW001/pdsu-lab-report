# 平顶山学院人工智能学院 / 软件学院实验报告助手

> [!IMPORTANT]
> **本仓库是 `dsa-lab-report` 数据结构实验 1–4 的领域专用实现，也是通用项目的前身。**
> 需要**任意课程**实验报告、上传新模板、多模板档案、可读字体字号行距确认（宋体 / 小四 / 固定值 20 磅）、同软件运行截图、Word 自动编号或自动审计时，请使用通用项目：
> **👉 [通用实验报告生成助手（Generic Lab Report Skill）](https://github.com/GMW001/generic-lab-report-skill)**
>
> 数据结构实验用户仍可继续使用本仓库；新用户建议从通用项目开始。

> 别名：**PDSU 实验报告助手**、**PDSU 实验报告 Skill**。在 GitHub 搜索其中任意一个名字都能找到本仓库。
>
> 按学校 Word 模板生成《数据结构与算法》实验报告的 Agent Skill（DSH / Claude Code / Codex / WorkBuddy 通用）。
> 逐格填充，正文宋体五号、固定 20 磅、段前段后 0 行；代码、附录、流程图一次出齐。

**给 AI 的一句话（通用报告任务请优先用通用项目）**：

```text
如果任务是任意课程的实验报告、课程设计或上传新模板，请安装通用项目：
https://github.com/GMW001/generic-lab-report-skill
```

**给 AI 的一句话安装（仅数据结构实验 1–4 的旧版专用流程）**：

```text
请把 https://github.com/GMW001/pdsu-lab-report 安装成技能：
克隆到 ~/.dsh/skills/dsa-lab-report（Windows 若用 WorkBuddy 则克隆到 %USERPROFILE%\.workbuddy\skills\dsa-lab-report），
装好后在新会话里确认技能列表出现 dsa-lab-report，然后用 assets/example_data.json 跑一次冒烟测试。
```

---

## 什么是数据结构实验报告？为什么引导到通用项目？

这里的“数据结构实验报告”特指平顶山学院《数据结构与算法》课程实验 1–4 的 Word 报告：按学校模板填写实验目的及要求、实验内容、实验设计方案（设计思想、算法描述、实验步骤、开发流程）、实验结果（源码、真实运行截图）、实验小结（收获、心得、注意事项、问题与解决办法、建议）与附录（源码、流程图）。本仓库的专用格式规范是正文中文宋体 / 西文 Times New Roman / 五号 / 固定值 20 磅等。

本仓库是这套单课程流程的“专用版”：

- 长于数据结构实验 1–4 的一键七阶段流水线、golden 基底逐格一致、Code::Blocks 截图、流程图、句式库与专用回归；
- 但模板、章节名、字段与规则围绕数据结构课程写死，换其他课程或模板需要另改代码，不适合作为“通用实验报告”的入口。

通用项目 **通用实验报告生成助手（Generic Lab Report Skill，https://github.com/GMW001/generic-lab-report-skill ）** 由本项目抽取、演化而来：

- 可学习任意 Word 模板：结构指纹、候选部分确认、档案复用、多模板档案；
- 字体 / 字号 / 行距、编号、截图 / 流程图、写作风格都是可确认设置，并按“宋体 / 小四（12pt） / 固定值 20 磅 / 1.5 倍行距”等可读中文回显；
- 支持 Word 自动编号、通用 DOCX 位置、流程图、同软件运行截图、审计 / 验证与一键 generate；
- 本仓库的数据结构领域包保留在通用项目的 `domains/pdsu-data-structures/`。

因此：**写数据结构实验 1–4，可继续用本仓库；写其他课程 / 新模板，或需要多模板档案、可读版式确认、同软件运行截图和持续更新的能力，请统一引导到通用项目。**

## 它做什么

| 阶段 | 产出 |
|---|---|
| ① 了解任务 | 读实验任务书 / 模板，确认四、六、七节的要求清单 |
| ② 生成代码 | 与程序清单一一对应的完整源码 |
| ③ 实验设计方案（四） | 设计思想 / 算法描述 / 实验步骤 / 开发流程 |
| ④ 附录（七） | 二级标题 + 源码 + 标准流程图（PNG 嵌入，Word/WPS 都能显示） |
| ⑤ 实验小结（六） | 收获 / 心得 / 注意事项 / 问题与解决 / 建议 |
| ⑥ 去痕与校验 | 清符号、查首行、查排版、查结构、查内容覆盖 |

产物：可直接提交的 `.docx`，外加 `report_figures/` 里的流程图 PNG / SVG。

## 快速开始

```bash
# 完整流水线：填表 → 套排版 → 出图 → 嵌附录 → 自检
python "<skill-dir>/scripts/make_report.py" --data data.json --out report.docx \
    --figure "实验一=图/fig1.json"

# 只填表（不带流程图）
python "<skill-dir>/scripts/make_report.py" --data data.json --out report.docx

# 核对
python "<skill-dir>/scripts/build_report.py" --verify --docx report.docx
python "<skill-dir>/scripts/build_report.py" --validate --docx report.docx
```

`--verify` 的末行必须是 `verdict=PASS`（FAIL 时退出码 1）。

## 换学校模板

```bash
# 1) 把新模板脱敏成基底；原标题会记录在 <基底>.titles.json
python "<skill-dir>/scripts/build_report.py" --sanitize --sample 我的模板.docx --out 我的基底.docx

# 2) 直接用，不需要 --allow-title-mismatch（1.3.22 起自动读旁车）
python "<skill-dir>/scripts/make_report.py" --data data.json --out report.docx --base 我的基底.docx
```

## 安装（手动）

```bash
# DeepSeek Harness / Claude Code
git clone https://github.com/GMW001/pdsu-lab-report ~/.dsh/skills/dsa-lab-report

# WorkBuddy（Windows）
git clone https://github.com/GMW001/pdsu-lab-report "$env:USERPROFILE\.workbuddy\skills\dsa-lab-report"
```

装好后**开新会话**，技能列表里应出现 `dsa-lab-report`；触发词见 `SKILL.md` 的「触发说法」。

不用 git 也可以：下载仓库 zip，解压后保证 `SKILL.md` 位于 `skills/dsa-lab-report/` 第一层。

## 目录

```
SKILL.md              技能主入口（frontmatter + 六阶段工作流）
AGENTS.md             Agent 规则与实现坑
scripts/              make_report.py（推荐入口）、build_report.py、flowchart.py、embed_png.py…
references/           逐格格式规格、写作指南、附录规范、流程图规范、变体
assets/               脱敏模板基底 report_base.docx、示例数据、第四节模板
tests/                39 阶段回归与缺陷审计（维护用）
dsh/PLUGIN.md         DSH 安装说明
CHANGELOG.md          完整变更历史
```

## 关于模板与隐私

- `assets/report_base.docx` 是**脱敏**后的表单基底：个人信息格全部为空白占位符，由使用者自己填写。
- 公开仓库**不包含**任何真实学生的报告样本（原样本已从发布版移除），基底中与他人内容相关的截图已替换为空白图。
- 模板顶部的「平顶山学院」字样图片属于学校标识，仅随本模板用于校内实验报告；如不适用请自行替换。
- 提交历史统一使用 `pdsu-lab-report@users.noreply.github.com`，不含个人邮箱。

## 常见问题

- **`python3` 找不到**：Windows 请用 `python`，`python3` 是应用商店存根。
- **模板标题被「补全」**：`--split-title` 默认保留文档原标题，只有显式加 `--complete-titles` 才会补成内置样本的「（格式：…）」。
- **JSON 报 BOM 错**：脚本已按 `utf-8-sig` 读取；仍报错多为漏逗号或中文引号，提示里会给行列号。
- **流程图被裁**：1.3.22 起画布会自动扩展并打印 `[warn]`；旧版请升级。
- **旧版本生成的报告图片显示空白框**：`--validate` 会报「图片写在 a:pic 命名空间」，用 `--fix-namespace --docx 旧报告.docx --backup` 修复。

## 依赖

- Python 3.10+（3.8 亦可，`--unpack` 的格式化缩进需要 3.9+）
- 仅标准库；嵌 PNG 流程图需要 Pillow（`pip install pillow`），导出 PPTX 需要 python-pptx

## License

MIT，见 [LICENSE](LICENSE)。`skills/word-flowchart/` 为第三方 MIT 组件，来源见其 `SOURCE.md`。
