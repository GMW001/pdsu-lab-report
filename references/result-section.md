# 五、实验结果（包括设计效果、测试数据、运行结果等）· 内容边界与操作步骤

**本文是「第 5 步 · 填写实验结果（五）」的完整规范，动手前先读。**

这一节与四、六、附录不同：**它不是写作任务，而是「真实运行结果 + 截图」的装配任务**。
`data.json` 里既有 `五_实验结果` 字段，但本 Skill 从不代写运行结果——真实输出只能来自用户本人程序的实际运行，或本机编译运行采集到的输出。

## 1. 内容边界（硬规则）

- 首行逐字照抄模板标题：`五、实验结果（包括设计效果、测试数据、运行结果等）`。`build()` 会按 `references/format-spec.md` 的逐字表校验，不符直接报错。
- **默认只写两样东西**：每个子实验的小标题（`实验一` / `实验二` / `实验三`，与四、附录的子实验名一致）＋ 该实验的运行截图。
- **默认不写任何描述文字**：不写「运行结果截图如下。」之类引导语，不写「依次与元素 3、6、2…比较」之类结果摘要，不写测试数据说明、设计效果评价。括号里的「设计效果、测试数据、运行结果」是范围说明，**不是四个必写小标题**（与附录括号同理）。
- **用户明确要求写文字时才写**：例如「把运行结果写进第五节」「加一段结果分析」。此时只按**真实运行输出**如实叙述，不得臆测数据、不得编造输出；写不出真实结果就留空并提示用户补，绝不代写。
- 小标题下可挂多张截图（同一实验有多个程序时一程序一张），图片为**嵌入型（inline）、独占一行居中**，不写图注、不写文件名。
- 没有截图时该小标题保持独立一段，不插占位文字；在交付说明里告诉用户「第五节截图待补」，不要用文字块充数。

`data.json` 示例（三个子实验）：

```json
"五_实验结果": "五、实验结果（包括设计效果、测试数据、运行结果等）\n实验一\n实验二\n实验三"
```

截图的段落结构由 `embed_png.py` 生成，不要在 `data.json` 里写图片标记。`--verify` 的 `content_coverage` 对本节规则为 `([], 0)`，即无维度覆盖要求，上述写法不会触发 FAIL。

## 2. 截图规范

- **左右并排**：左侧是 Code::Blocks 代码编辑器（行号 + 语法高亮的源码），右侧是 **Code::Blocks 自带 `cb_console_runner.exe`** 的运行结果窗口——窗口里应能看到它特有的 `Process returned 0 (0x0)   execution time : …` 和 `Press any key to continue.`。**不要用普通 `cmd.exe` 窗口冒充**，那不是 Code::Blocks 的运行结果。
- **按内容紧凑裁剪**：只保留代码区与黑底输出区，去掉桌面、标题栏/工具栏、管理与底部面板、大片空白；裁高按源码行数与输出行数计算，最长输出行决定右侧宽度。
- **真实运行**：截图必须来自第 2 步那份源码编译出的 exe 的本次实际运行；程序需要键盘输入时，把输入内容回显在右侧（`echo 输入：…`）。
- 无 Pillow 也能出图：`win_capture.py` 用纯 ctypes（BitBlt / PrintWindow + 手写 PNG），左侧用 `PrintWindow(PW_RENDERFULLCONTENT)` 抓后台窗口，避开浮层遮挡。

## 3. 操作步骤

### (1) 编译并采集真实输出

Windows + Code::Blocks 17 环境：

```bash
python "<skill-dir>/scripts/compile_codeblocks.py" --src-dir 源码 --bin-dir bin --input "3-3=data structure and algorithm" exam3-1 exam3-2 3-3 exam3-4 exam3-5
```

产出 `bin/<name>.exe`、`bin/<name>_output.txt`。普通 `g++` 驱动可用时直接编译；若 Code::Blocks 17 自带 TDM-GCC 无法派生 `as`/`collect2` 子进程（静默失败、不产 exe），脚本自动降级为 `cc1plus.exe → as.exe → ld.exe` 分步调用。其他环境用本机编译器编译即可，只要保证每个程序都有真实输出文本。

### (2) 生成紧凑并排截图

```bash
python "<skill-dir>/scripts/capture_results.py" --src-dir C:/path/to/src --bin-dir C:/path/to/bin --out-dir 截图 --job "exam3-1" --job "3-3=data structure and algorithm"
```

`--src-dir` 必须是**纯 ASCII 路径**（Code::Blocks GUI 在中文路径下打不开文件）；`--job` 可重复，`NAME=输入文本` 用于需要标准输入的程序。脚本只结束自己启动的 IDE 与控制台进程，不会 `taskkill /IM` 误杀用户已打开的 Code::Blocks。产物 `截图/compact_<name>.png`。

### (3) 把截图嵌入第五节

先按第 4 步/第 6 步把 `data.json` 填好并 `--build` 出 docx，再以小标题为锚点嵌图：

```bash
python "<skill-dir>/scripts/embed_png.py" --docx report.docx --cell 五_实验结果 --width 440 --image "实验一=截图/compact_exam3-1.png" --image "实验一=截图/compact_exam3-2.png" --image "实验二=截图/compact_3-3.png" --in-place
```

`--image` 格式为 `小节标题前缀=PNG路径[:宽度pt]`，可重复；同一小标题多写几次即按给定顺序依次插在该段之后。推荐宽度 **440pt**（并排图在 A4 正文宽度内可读性最好；附录流程图仍用 250pt）。

### (4) 校验

```bash
python "<skill-dir>/scripts/build_report.py" --verify --docx report.docx
python "<skill-dir>/scripts/build_report.py" --validate --docx report.docx
```

`--verify` 的 `flowchart_images=+N` 会把附录流程图和第五节截图一起计入，`N` 应等于两次 `embed_png.py` 的 `--image` 条数之和；`typography=PASS`、`deai_residual=CLEAN`、`verdict=PASS` 为通过。

## 4. 交付前自检清单

- [ ] 第五节首行与模板标题逐字一致。
- [ ] 每个子实验都是「小标题 → 若干张截图 → 下一个小标题」，中间没有描述文字段落（用户明确要求写文字时除外）。
- [ ] 每张截图右侧都有 `Process returned …` / `Press any key to continue.`，即确实来自 `cb_console_runner.exe`。
- [ ] 截图里的源码与附录源码是同一份，运行结果与 `_output.txt` 一致。
- [ ] 截图无桌面、工具栏、底部面板与大片空白；宽度 440pt 时文字仍可辨。
- [ ] `--verify` verdict=PASS、`--validate` PASS；未拿到真实运行结果的实验在交付说明里明确列出，未用文字填充冒充。

## 5. 环境差异

上述 (1)(2) 只在 **Windows + Code::Blocks 17** 且用户要求「用 Code::Blocks 运行的截图」时使用；macOS / Linux 或用户自己提供截图时，直接跳到 (3)，把用户截图放进 `--image` 即可。内容边界（第 1 节）与嵌入/校验步骤在所有环境都适用。
