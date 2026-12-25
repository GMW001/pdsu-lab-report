# -*- coding: utf-8 -*-
"""生成 Code::Blocks 运行截图（Windows），两种版式：

compact（默认）：「左代码编辑器 + 右运行结果」紧凑并排图，按内容行数精确
裁剪，去掉桌面、工具栏、管理/底部面板和大片空白。

overlap：一张真实整屏截图——完整 Code::Blocks 窗口（标题栏/菜单/工具栏/
状态栏齐全），cb_console_runner 控制台窗口带自己的标题栏浮在 CB 窗口右侧
偏上，自然遮挡部分代码区，接近平时上机随手截屏的效果。

前置条件：
  1) 先跑 compile_codeblocks.py 得到 <bin-dir>/<name>.exe 与 <name>_output.txt；
  2) 源码放在**纯 ASCII 路径**下（Code::Blocks GUI 在中文路径下打不开）；
  3) 需要 Code::Blocks 17 与自带的 cb_console_runner.exe。

用法：
    python "<skill-dir>/scripts/capture_results.py" \
        --src-dir C:/path/to/src --bin-dir C:/path/to/bin --out-dir 截图 \
        [--style compact|overlap] \
        --job "exam3-1" --job "3-3=data structure and algorithm"

--job 可重复，格式 NAME 或 NAME=输入文本；不写 --job 时对 bin-dir 下的 *_output.txt 全做。
产物：compact 版式 <out-dir>/compact_<name>.png；overlap 版式 <out-dir>/overlap_<name>.png。
"""
import argparse
import ctypes
import subprocess
import sys
import time
from ctypes import wintypes
from pathlib import Path

import win_capture as C

u = ctypes.windll.user32
EnumWindowsProc = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
CB_ARGS = ["--safe-mode", "--no-dde", "--no-check-associations", "--no-splash-screen"]


def find_window(title_part, pid=None):
    found = []

    def cb(hwnd, lparam):
        if not u.IsWindowVisible(hwnd):
            return True
        n = u.GetWindowTextLengthW(hwnd)
        if not n:
            return True
        if pid is not None:
            p = wintypes.DWORD()
            u.GetWindowThreadProcessId(hwnd, ctypes.byref(p))
            if p.value != pid:
                return True
        buf = ctypes.create_unicode_buffer(n + 1)
        u.GetWindowTextW(hwnd, buf, n + 1)
        if title_part in buf.value:
            found.append(hwnd)
        return True

    u.EnumWindows(EnumWindowsProc(cb), 0)
    return found[0] if found else None


def place(hwnd, x, y, w, h):
    u.ShowWindow(hwnd, 9)
    u.MoveWindow(hwnd, x, y, w, h, True)
    u.SetWindowPos(hwnd, -1, 0, 0, 0, 0, 0x43)  # HWND_TOPMOST
    u.SwitchToThisWindow(hwnd, True)
    u.SetForegroundWindow(hwnd)
    time.sleep(0.35)


def untopmost(hwnd):
    u.SetWindowPos(hwnd, -2, 0, 0, 0, 0, 0x43)


def dark_title_bar(hwnd):
    """给窗口加深色标题栏（与样例截图观感一致）；不支持的系统静默回退浅色。"""
    try:
        d = ctypes.windll.dwmapi
        one = ctypes.c_int(1)
        for attr in (20, 19):  # DWMWA_USE_IMMERSIVE_DARK_MODE（旧版号 19）
            if d.DwmSetWindowAttribute(wintypes.HWND(hwnd), ctypes.c_uint(attr),
                                       ctypes.byref(one), ctypes.sizeof(one)) == 0:
                return True
    except Exception:
        pass
    return False


VK_SHIFT, VK_F2 = 0x10, 0x71


def toggle_cb_panels(hwnd):
    """对前台 CB 发 Shift+F2（Management）与 F2（Logs or others）切换面板显隐。"""
    u.SetForegroundWindow(hwnd)
    time.sleep(0.2)
    u.keybd_event(VK_SHIFT, 0, 0, 0)
    u.keybd_event(VK_F2, 0, 0, 0)
    u.keybd_event(VK_F2, 0, 2, 0)  # KEYEVENTF_KEYUP
    u.keybd_event(VK_SHIFT, 0, 2, 0)
    time.sleep(0.3)
    u.keybd_event(VK_F2, 0, 0, 0)
    u.keybd_event(VK_F2, 0, 2, 0)
    time.sleep(0.4)


def push_topmost_below(anchor, region, keep):
    """把区域内与截图无关的置顶窗口插到 anchor 下层，返回被移动的窗口列表。"""
    pushed = []
    h = u.GetTopWindow(0)
    while h:
        nxt = u.GetWindow(h, 2)  # GW_HWNDNEXT
        if h not in keep and u.IsWindowVisible(h):
            if u.GetWindowLongW(h, -20) & 0x8:  # WS_EX_TOPMOST
                r = wintypes.RECT()
                u.GetWindowRect(h, ctypes.byref(r))
                if (r.left < region[2] and r.right > region[0]
                        and r.top < region[3] and r.bottom > region[1]):
                    if u.SetWindowPos(h, anchor, 0, 0, 0, 0, 0x13):
                        pushed.append(h)
        h = nxt
    return pushed


def scroll_console_bottom(hwnd):
    """控制台视口滚到缓冲区底部（窗口在输出后才放大时视口不会自动跟到底）。"""
    u.SendMessageW(hwnd, 0x115, 7 << 16, 0)  # WM_VSCROLL, SB_BOTTOM


def kill_pid(proc):
    subprocess.run(["taskkill", "/F", "/T", "/PID", str(proc.pid)], capture_output=True)


def client_origin(hwnd):
    pt = wintypes.POINT(0, 0)
    u.ClientToScreen(hwnd, ctypes.byref(pt))
    return pt.x, pt.y


def capture_one(name, input_text, src_dir, bin_dir, out_dir, cb_dir, style="compact"):
    src = src_dir / (name + ".cpp")
    exe = bin_dir / (name + ".exe")
    out_file = bin_dir / (name + "_output.txt")
    if not src.exists() or not exe.exists() or not out_file.exists():
        raise RuntimeError("缺少 %s / %s / %s，先跑 compile_codeblocks.py" % (src, exe, out_file))
    code_lines = len(src.read_text(encoding="utf-8").splitlines())
    out_text = out_file.read_text(encoding="utf-8")
    # +4：console runner 额外输出空行、"Process returned ..." 与 "Press any key ..."
    out_lines = len(out_text.rstrip("\n").splitlines()) + (2 if input_text else 1) + 4
    runner = cb_dir / "cb_console_runner.exe"
    cb_exe = cb_dir / "codeblocks17.exe"
    marker = "PDSU_CAP_" + name

    cb_proc = subprocess.Popen([str(cb_exe)] + CB_ARGS + [str(src)])
    try:
        cb_hwnd = None
        for _ in range(80):
            cb_hwnd = find_window(name + ".cpp", pid=cb_proc.pid)
            if cb_hwnd:
                break
            time.sleep(0.2)
        if not cb_hwnd:
            raise RuntimeError("Code::Blocks 窗口未找到：" + name +
                               "（GUI 需 --safe-mode --no-dde 才能启动）")

        if input_text:
            inp = bin_dir / ("input_" + name + ".txt")
            inp.write_text(input_text, encoding="ascii")
            cmdline = ('cmd.exe /K chcp 936 >nul & title %s & echo 输入：%s & "%s" "%s" < "%s"'
                       % (marker, input_text, runner, exe, inp))
        else:
            cmdline = ('cmd.exe /K chcp 936 >nul & title %s & "%s" "%s"'
                       % (marker, runner, exe))
        con_proc = subprocess.Popen(cmdline, creationflags=subprocess.CREATE_NEW_CONSOLE)
        try:
            con_hwnd = None
            for _ in range(50):
                # cb_console_runner.exe 会把控制台标题设成 exe 路径（覆盖 title），
                # 所以按程序名定位；marker 仅用于区分 cmd 进程。
                con_hwnd = find_window(name + ".exe")
                if con_hwnd:
                    break
                time.sleep(0.1)
            if not con_hwnd:
                raise RuntimeError("运行结果窗口未找到：" + name)

            if style == "overlap":
                # 真实整屏截图：完整 CB 窗口（隐藏 Management / Logs 面板，
                # 保留标题栏、菜单、工具栏与状态栏），控制台浮于右侧偏上遮挡，
                # 版式对齐用户样例（窗口 880x560，控制台 348,72 起 442x390）。
                place(cb_hwnd, 0, 0, 880, 560)
                toggle_cb_panels(cb_hwnd)
                dark_title_bar(con_hwnd)
                place(con_hwnd, 348, 72, 442, 445)
                time.sleep(0.9)
                place(cb_hwnd, 0, 0, 880, 560)
                # 关键：两个窗口都在 TOPMOST 带内，谁后激活谁在上；
                # 把 CB 插到控制台之后（z-order 上紧贴其下），控制台即在最前
                # （hWndInsertAfter 语义：被定位窗口放到该窗口的下层）
                u.SetWindowPos(cb_hwnd, con_hwnd, 0, 0, 0, 0, 0x13)  # NOMOVE|NOSIZE|NOACTIVATE
                region = (0, 0, 880, 560)
                pushed = push_topmost_below(cb_hwnd, region, (cb_hwnd, con_hwnd))
                # 自检：控制台客户区（标题栏之下，x≈460..700, y≈110..140）
                # 应为近黑；若是浅色编辑器背景，说明又被 CB 盖住，重新插层
                rows = None
                for _attempt in range(6):
                    scroll_console_bottom(con_hwnd)
                    time.sleep(0.15)
                    rows = C.bgra_to_rgb_rows(*C.grab(0, 0, 880, 560))
                    band = rows[110:140]
                    xs = range(460, 700, 4)
                    dark = sum(1 for r in band for x in xs
                               if r[x * 3] < 80 and r[x * 3 + 1] < 80 and r[x * 3 + 2] < 80)
                    if dark >= len(band) * len(list(xs)) * 0.5:
                        break
                    time.sleep(0.3)
                    u.SetWindowPos(cb_hwnd, con_hwnd, 0, 0, 0, 0, 0x13)
                    push_topmost_below(cb_hwnd, region, (cb_hwnd, con_hwnd))
                    time.sleep(0.3)
                out = out_dir / ("overlap_" + name + ".png")
                size = C.save_rgb_png(rows, 880, 560, str(out))
                print("CAPTURED", out.name, "880x560", size, "bytes", flush=True)
                toggle_cb_panels(cb_hwnd)  # 恢复面板，避免影响 compact 版式坐标
                for h in pushed:  # 恢复被压下去的无关置顶窗口
                    u.SetWindowPos(h, -1, 0, 0, 0, 0, 0x13)
                untopmost(cb_hwnd)
                untopmost(con_hwnd)
            else:
                place(cb_hwnd, 0, 0, 950, 1040)
                place(con_hwnd, 950, 0, 970, 1040)
                time.sleep(0.9)
                place(con_hwnd, 950, 0, 970, 1040)
                # 截图前再置顶一次，避免其他应用浮层盖住左侧代码窗口
                place(cb_hwnd, 0, 0, 950, 1040)
                place(con_hwnd, 950, 0, 970, 1040)

                # 左侧：只截代码编辑器（行号 + 源码），按行数精确裁高
                left_x0, left_x1 = 240, 915
                left_y0 = 98
                left_h = min(38 + code_lines * 17, 730)  # 730 以内不含底部 Logs 面板
                cb_rows = C.bgra_to_rgb_rows(C.grab_window(cb_hwnd, 950, 1040), 950, 1040)
                left = [r[left_x0 * 3:left_x1 * 3] for r in cb_rows[left_y0:left_y0 + left_h]]
                lw, lh = left_x1 - left_x0, len(left)

                # 右侧：只截黑底运行输出，按输出行数精确裁高与最长行宽
                cx, cy = client_origin(con_hwnd)

                def line_px(s):
                    return sum(16 if ord(c) > 127 else 8.5 for c in s)

                all_lines = out_text.rstrip("\n").splitlines() + [
                    "输入：" + (input_text or ""),
                    "Process returned 0 (0x0)   execution time : 0.042 s",
                    "Press any key to continue.",
                ]
                cap_w = max(500, min(880, int(max(line_px(l) for l in all_lines)) + 60))
                rh = min(560, 40 + out_lines * 20)
                con_rows = C.bgra_to_rgb_rows(*C.grab(cx, cy, cap_w, rh))
                # 按实际文字行裁掉底部空白（扫描上限 450px，避开输入法浮窗）
                last_y = 0
                for i, row in enumerate(con_rows[:450]):
                    if any(row[x * 3] > 50 or row[x * 3 + 1] > 50 or row[x * 3 + 2] > 50
                           for x in range(0, cap_w, 2)):
                        last_y = i
                con_rows = con_rows[:last_y + 22]
                right = [b"\x00" * 36 + r[:cap_w * 3] for r in con_rows]  # 12px 黑边
                right = [b"\x00" * ((cap_w + 12) * 3)] * 8 + right
                rw = cap_w + 12

                H = max(lh, len(right))
                sep = b"\xc8\xc8\xc8" * 6
                rows = []
                for i in range(H):
                    l = left[i] if i < lh else b"\xff" * (lw * 3)
                    r = right[i] if i < len(right) else b"\x00" * (rw * 3)
                    rows.append(l + sep + r)
                out = out_dir / ("compact_" + name + ".png")
                size = C.save_rgb_png(rows, lw + 6 + rw, H, str(out))
                print("CAPTURED", out.name, "%dx%d" % (lw + 6 + rw, H), size, "bytes", flush=True)
                untopmost(cb_hwnd)
                untopmost(con_hwnd)
        finally:
            kill_pid(con_proc)
    finally:
        # 只结束自己启动的 IDE，不 taskkill /IM 误杀用户已打开的 Code::Blocks
        kill_pid(cb_proc)
    time.sleep(0.25)


def main():
    ap = argparse.ArgumentParser(description="生成 Code::Blocks 代码 + 运行结果紧凑并排截图")
    ap.add_argument("--src-dir", required=True, help="纯 ASCII 路径的源码目录")
    ap.add_argument("--bin-dir", required=True, help="compile_codeblocks.py 的产物目录")
    ap.add_argument("--out-dir", default="截图", help="PNG 输出目录")
    ap.add_argument("--cb-dir", default="C:/Program Files/codeblocks17", help="Code::Blocks 安装目录")
    ap.add_argument("--style", choices=["compact", "overlap"], default="compact",
                    help="compact=左代码右结果紧凑并排；overlap=完整 CB 窗口+控制台浮于右侧的真实整屏截图")
    ap.add_argument("--job", action="append", default=[],
                    metavar="NAME[=INPUT]", help="要截图的程序，可重复")
    a = ap.parse_args()
    src_dir, bin_dir, out_dir, cb_dir = (Path(a.src_dir), Path(a.bin_dir),
                                         Path(a.out_dir), Path(a.cb_dir))
    out_dir.mkdir(parents=True, exist_ok=True)
    if a.job:
        jobs = []
        for j in a.job:
            n, _, inp = j.partition("=")
            jobs.append((n, inp or None))
    else:
        jobs = [(p.name[:-len("_output.txt")], None)
                for p in sorted(bin_dir.glob("*_output.txt"))]
    if not jobs:
        ap.error("没有可截图的程序，用 --job NAME 指定")
    ok = True
    for name, inp in jobs:
        try:
            capture_one(name, inp, src_dir, bin_dir, out_dir, cb_dir, style=a.style)
        except Exception as e:
            print("[FAIL]", name, e, flush=True)
            ok = False
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
