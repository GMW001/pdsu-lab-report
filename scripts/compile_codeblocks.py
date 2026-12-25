# -*- coding: utf-8 -*-
"""编译实验源码并采集真实运行输出（Windows + Code::Blocks 自带 MinGW）。

普通 g++ 能用时直接调用；若 g++ 驱动无法派生 as/collect2 子进程（Code::Blocks 17
自带的 TDM-GCC 5.1.0 在部分环境会静默失败、不产出 exe），自动降级为分步调用
cc1plus.exe -> as.exe -> ld.exe。

产物：<bin-dir>/<name>.exe 与 <bin-dir>/<name>_output.txt（UTF-8 的真实运行输出），
供 capture_results.py 计算截图裁高，也供用户核对运行结果。

用法：
    python "<skill-dir>/scripts/compile_codeblocks.py" \
        --src-dir 源码 --bin-dir bin \
        --input "3-3=data structure and algorithm" \
        exam3-1 exam3-2 3-3
"""
import argparse
import subprocess
import sys
from pathlib import Path

DEFAULT_MINGW = Path("C:/Program Files/codeblocks17/MinGW")


def find_gcc_ver(cb):
    """从 lib/gcc/mingw32/<ver>/crtbegin.o 推断 gcc 版本目录名。"""
    hits = sorted((cb / "lib/gcc/mingw32").glob("*/crtbegin.o"))
    return hits[-1].parent.name if hits else "5.1.0"


def toolchain(cb):
    ver = find_gcc_ver(cb)
    gcc_lib = cb / "lib/gcc/mingw32" / ver
    return {
        "cc1": cb / "libexec/gcc/mingw32" / ver / "cc1plus.exe",
        "as": cb / "bin/as.exe",
        "ld": cb / "bin/ld.exe",
        "gxx": cb / "bin/g++.exe",
        "gcc_lib": gcc_lib,
        "lib_paths": ["-L" + str(gcc_lib), "-L" + str(cb / "lib/gcc"),
                      "-L" + str(cb / "mingw32/lib"), "-L" + str(cb / "lib")],
        "crt": [str(cb / "lib/crt2.o"), str(gcc_lib / "crtbegin.o")],
        "end": [str(gcc_lib / "crtend.o")],
        "libs": ["-Bstatic", "-lstdc++", "-Bdynamic", "-lmingw32", "-lgcc",
                 "-lmoldname", "-lmingwex", "-lmsvcrt", "-lpthread",
                 "-ladvapi32", "-lshell32", "-luser32", "-lkernel32",
                 "-lmingw32", "-lgcc", "-lmoldname", "-lmingwex", "-lmsvcrt"],
    }


def compile_direct(t, src, exe):
    cmd = [str(t["gxx"]), "-std=c++11", "-fexec-charset=GBK", str(src), "-o", str(exe)]
    r = subprocess.run(cmd, capture_output=True)
    return r.returncode == 0 and exe.exists(), r.stderr.decode("gbk", "replace")


def compile_stepwise(t, src, exe, obj_dir):
    name = src.stem
    asm = obj_dir / (name + ".s")
    obj = obj_dir / (name + ".o")
    cc1 = [str(t["cc1"]), "-quiet", "-iprefix", str(t["gcc_lib"]) + "/",
           "-D_REENTRANT", "-fexec-charset=GBK", str(src), "-quiet",
           "-dumpbase", src.name, "-mtune=generic", "-march=pentiumpro",
           "-auxbase", name, "-o", str(asm)]
    r = subprocess.run(cc1, capture_output=True)
    if r.returncode != 0:
        raise RuntimeError("cc1plus failed: " + r.stderr.decode("gbk", "replace"))
    r = subprocess.run([str(t["as"]), "-o", str(obj), str(asm)], capture_output=True)
    if r.returncode != 0:
        raise RuntimeError("as failed: " + r.stderr.decode("gbk", "replace"))
    cmd_ld = ([str(t["ld"]), "-o", str(exe)] + t["crt"] + t["lib_paths"] +
              [str(obj)] + t["libs"] + t["end"])
    r = subprocess.run(cmd_ld, capture_output=True)
    if r.returncode != 0:
        raise RuntimeError("ld failed: " + r.stderr.decode("gbk", "replace"))
    return exe.exists()


def main():
    ap = argparse.ArgumentParser(description="编译实验源码并采集真实运行输出")
    ap.add_argument("--src-dir", default="源码", help="源码目录（含 <name>.cpp）")
    ap.add_argument("--bin-dir", default="bin", help="exe 与 _output.txt 的输出目录")
    ap.add_argument("--mingw-dir", default=str(DEFAULT_MINGW), help="MinGW 根目录")
    ap.add_argument("--input", action="append", default=[],
                    metavar="NAME=TEXT", help="需要标准输入的程序，可重复")
    ap.add_argument("names", nargs="*", help="要编译的程序名；缺省为 src-dir 下全部 .cpp")
    a = ap.parse_args()

    src_dir, bin_dir = Path(a.src_dir), Path(a.bin_dir)
    obj_dir = bin_dir / "obj"
    bin_dir.mkdir(parents=True, exist_ok=True)
    obj_dir.mkdir(parents=True, exist_ok=True)
    t = toolchain(Path(a.mingw_dir))
    inputs = {}
    for item in a.input:
        if "=" not in item:
            ap.error("--input 需要 NAME=TEXT 格式：" + item)
        k, v = item.split("=", 1)
        inputs[k] = v + "\n"
    names = a.names or [p.stem for p in sorted(src_dir.glob("*.cpp"))]
    if not names:
        ap.error("src-dir 下没有 .cpp，也没有指定程序名")

    ok = True
    for name in names:
        src = src_dir / (name + ".cpp")
        exe = bin_dir / (name + ".exe")
        if not src.exists():
            print("[MISSING]", src, flush=True)
            ok = False
            continue
        good, err = compile_direct(t, src, exe)
        if not good:
            print("[FALLBACK] g++ 驱动失败，改用 cc1plus -> as -> ld：" + err.strip()[:120], flush=True)
            good = compile_stepwise(t, src, exe, obj_dir)
        if not good:
            print("[FAIL]", name, flush=True)
            ok = False
            continue
        print("[COMPILED]", exe.name, exe.stat().st_size, "bytes", flush=True)
        r = subprocess.run([str(exe)], input=inputs.get(name, "").encode("gbk"),
                           capture_output=True, timeout=30)
        out = r.stdout.decode("gbk", "replace")
        print("=== RUN %s (rc=%d) ===" % (name, r.returncode))
        print(out.rstrip())
        if r.stderr.strip():
            print("[STDERR]", r.stderr.decode("gbk", "replace").rstrip())
        (bin_dir / (name + "_output.txt")).write_text(out, encoding="utf-8")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
