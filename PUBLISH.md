# 发布说明（维护者用）

本文件不参与技能运行，只记录「本地安装版 → 公开发布版」的差异与发布流程。

## 一、发布版与本地版的差异

发布版由 `_skill_review\_tmp\build_repo.py` 从本地安装版
（`%USERPROFILE%\.workbuddy\skills\dsa-lab-report`）生成，**刻意**改三处：

| 改动 | 原因 |
|---|---|
| 删除 `assets/golden_sample.docx`、`references/sample_fulltext.md` | 原样本是真实学生的完整报告 |
| `report_base.docx` 里 6 张未被引用的截图替换为 1×1 空白 PNG（`image2–7`） | 那是原作者的 IDE / 程序输出截图；仅保留模板顶部的学校字样图 `image1` |
| `tests/run_checks.py` 的 `resolve_golden()` 增加「退回 report_base」 | 没有样本也能跑 39 阶段回归 |

另外本目录的 `README.md` / `PUBLISH.md` / `.gitignore` 只属于仓库，不同步回本地安装版。

## 二、发布流程

1. 改本地安装版，跑 `python tests/run_checks.py`（39 阶段全过）与 `--validate`；
2. 运行 `build_repo.py` 重新生成发布目录；
3. 跑发布目录自己的回归（无样本，验证 `resolve_golden` 回退）；
4. 提交并推送。

## 三、推送注意

这台机器上 `git push` 走本地 MITM 代理会返回 502，只有 `git fetch` / `ls-remote` 正常。
因此上传走 GitHub REST API（blobs → tree → commit → ref），commit 作者固定为
`平顶山学院实验报告助手 <pdsu-lab-report@users.noreply.github.com>`，避免把个人邮箱写进历史。

## 四、仓库元信息

- 名称：`pdsu-lab-report`（GitHub 仓库名只允许 ASCII，中文名放在标题/描述里）
- 描述：平顶山学院数据结构实验报告助手（领域专用旧版；通用实验报告生成助手见 https://github.com/GMW001/generic-lab-report-skill ）（别名：PDSU 实验报告助手）
- homepage：https://github.com/GMW001/generic-lab-report-skill
- topics：`dsh` `agent-skill` `claude-skill` `docx` `ooxml` `lab-report` `pdsu` `pingdingshan-university` `data-structures` `experiment-report` `report-generator` `pycharm`
