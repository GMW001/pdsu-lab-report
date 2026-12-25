# 在 DSH 里安装本 Skill

本包是**目录型技能**：`SKILL.md` 在包根目录，脚本与参考都在它下面。DSH 从用户技能目录
`~/.dsh/skills/<技能名>/SKILL.md` 读取，所以安装就是把包解压成这样一个目录。

> 安装必须由你手动执行；本 Skill 不会自己写 `~/.dsh`、不改全局配置、不装依赖、不联网。

## 一、安装（Windows PowerShell）

```powershell
# 解压到技能目录；解压后 SKILL.md 必须落在该目录第一层
$dest = "$env:USERPROFILE\.dsh\skills\dsa-lab-report"
New-Item -ItemType Directory -Force -Path $dest | Out-Null
# 换成你下载的文件名后执行
Expand-Archive -Path .\dsa-lab-report_v1.3.14.zip -DestinationPath $dest -Force

# 结构自检：应输出 True / SKILL.md
Test-Path "$dest\SKILL.md"
(Get-Content "$dest\SKILL.md" -TotalCount 5) -join "`n"
```

macOS / Linux：

```bash
mkdir -p ~/.dsh/skills/dsa-lab-report
unzip -o dsa-lab-report_v1.3.14.zip -d ~/.dsh/skills/dsa-lab-report
ls ~/.dsh/skills/dsa-lab-report/SKILL.md
```

## 二、验证

1. 开一个**新会话**（技能列表在会话开始时加载），列表里应出现「数据结构实验报告生成」（内部名 `dsa-lab-report`）。
2. 说一句触发词，例如「写一份数据结构实验四报告」，模型应加载本技能。
3. 真跑一次最省事的冒烟测试：

   ```powershell
   python "$env:USERPROFILE\.dsh\skills\dsa-lab-report\scripts\make_report.py" `
       --data "$env:USERPROFILE\.dsh\skills\dsa-lab-report\assets\example_data.json" `
       --out "$PWD\smoke.docx"
   ```

   末尾应打印 `verdict=PASS`。

**列表里没有这个技能时**，按顺序排查：

- `SKILL.md` 是否在第一层？多套一层目录（`dsa-lab-report\dsa-lab-report\SKILL.md`）就读不到。
- 压缩包解压时是否多建了一层以 zip 命名的目录？同上。
- `SKILL.md` 开头的 `---` frontmatter 是否被编辑器改坏（`name:` 与 `description:` 必须存在）。
- 是否重启了会话。

## 三、包内目录说明

| 路径 | 作用 |
|---|---|
| `SKILL.md` | 机器可读的 Skill 主入口（frontmatter + 六阶段工作流） |
| `AGENTS.md` | 给 Codex / DSH 等读 AGENTS.md 的 Agent 的红线与实现坑 |
| `scripts/` | 全部脚本（`make_report.py` 是推荐入口） |
| `references/` | 逐格规格、写作指南、附录规范、流程图规范、变体 |
| `assets/` | 脱敏基底 docx、示例数据、第四节模板 |
| `tests/` | 28 阶段回归与缺陷审计（可选，维护用） |
| `skills/word-flowchart/` | **第三方规范参考**（MIT，含自己的 `SKILL.md`），不是本技能的第二入口 |

> 若你的加载器**递归**扫描 `skills/` 目录，`skills/word-flowchart/` 会被当成另一个技能
> `word-flowchart`（Graphviz 路线，与本技能「不用 Graphviz」相反）。忽略它即可；不需要时
> 直接删掉 `skills/` 子目录，不影响本技能的任何功能。

## 四、卸载

删除整个目录即可，不会留下配置：

```powershell
Remove-Item -Recurse -Force "$env:USERPROFILE\.dsh\skills\dsa-lab-report"
```
