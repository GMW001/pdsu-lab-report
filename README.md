# 平顶山学院人工智能学院 / 软件学院实验报告助手

> 别名：**PDSU 实验报告助手**、**PDSU 实验报告 Skill**。在 GitHub 搜索其中任意一个名字都能找到本仓库。
>
> 按学校 Word 模板生成《数据结构与算法》实验报告的 Agent Skill（DSH / Claude Code / Codex / WorkBuddy 通用）。
> 逐格填充，正文宋体五号、固定 20 磅、段前段后 0 行；代码、附录、流程图一次出齐。

**给 AI 的一句话安装**（把下面整段复制给任意 Agent）：

```text
请把 https://github.com/GMW001/pdsu-lab-report 安装成技能：
克隆到 ~/.dsh/skills/dsa-lab-report（Windows 若用 WorkBuddy 则克隆到 %USERPROFILE%\.workbuddy\skills\dsa-lab-report），
装好后在新会话里确认技能列表出现 dsa-lab-report，然后用 assets/example_data.json 跑一次冒烟测试。
```

---

## 它做什么

| 阶段 | 产出 |
|---|---|
| ① 了解任务 | 读实验任务书 / 模板，确认四、六、七节的要求清单 |
| ② 生成代码 | 与程序清单一一对应的完整源码 |
| ③ 实验设计方案（四） | 设计思想 / 算法描述 / 实验步骤 / 开发流程 |
| ④ 附录（七） | 二级标题 + 源码 + 标准流程图（PNG 嵌入，Word/WPS 都能显示） |
| ⑤ 实验结果（五） | 各子实验小标题 + 真实运行截图，不编造输出 |
| ⑥ 实验小结（六） | 收获 / 心得体会 / 注意事项 / 存在问题及解决办法 / 建议 |
| ⑦ 语言审校与校验 | 查空话套话、重复句、步骤编号、首行、排版与结构 |

产物：可直接提交的 `.docx`，外加 `report_figures/` 里的流程图 PNG / SVG。

## 正文写作（1.4.2）

第四、六节按 `references/writing-guide.md` 直接写成完整的技术叙述，不用句式库拼句，也不靠同义词随机替换凑差异化。写作时以事实为准：

- 只写程序里真实存在的结构、函数、循环和边界；不编造运行结果或调试经历。
- 语言以技术内容为主语，简洁、客观、可核对；不写“通过本次实验我深刻认识到”“为后续学习奠定基础”一类空话。
- 不设字数和固定步骤数门槛。宁可少写一句，也不重复解释同一个事实。
- 写完原文后用 `scripts/compose_sections.py --draft draft.json --out sections.json` 套入标题和段落；装配器不改写句子。
- 算法描述与实验步骤逐条编号（`1. `、`2. `……）：`draft.json` 里只写条目正文，装配器会自动补齐连续编号。

交稿前运行 `python scripts/standard_gate.py report.docx`：R1–R8 为硬门禁，空话套话词表在 `references/style-lexicon.json`；字数、段长、步骤条数只打印为 `[info]`，不作 FAIL 条件。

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

# 文风与结构门禁
python "<skill-dir>/scripts/standard_gate.py" report.docx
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
SKILL.md              技能主入口（frontmatter + 七阶段工作流）
AGENTS.md             Agent 规则与实现坑
scripts/              make_report.py（推荐入口）、build_report.py、flowchart.py、embed_png.py…
references/           逐格格式规格、写作指南、文风词表、附录规范、流程图规范
assets/               脱敏模板基底 report_base.docx、示例数据、第四节模板
tests/                55 阶段回归与缺陷审计（维护用）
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
