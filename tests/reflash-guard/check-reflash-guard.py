#!/usr/bin/env python3
"""自动回刷调用点的编译期回归。

本机没有 recovery 分区，OrangeFox 装完 ROM 后会把自身写回 boot_a/boot_b。设备树据此
定义 OF_NO_REFLASH_CURRENT_ORANGEFOX，并由补丁把那段自动调用编译掉。

脚本分两段：
  1. 静态段：从源码取出那段调用，核对它确实被 OF_NO_REFLASH_CURRENT_ORANGEFOX 包住。
     不需要编译器，任何环境都能跑。
  2. 编译段：把取出的片段套上桩件，在有无该宏两种编译选项下各编一次，比对
     Flash_Current_Twrp 的调用次数。需要 C++ 编译器。

桩件里的 tw_auto_reflashtwrp 取 1，对应机上已存的持久值：该值会盖过编译期默认值，
所以它等于 1 时仍然不能有调用。脚本只在内存里计数，不访问任何真实分区。

用法：
    python3 check-reflash-guard.py <OrangeFox源码树>
    python3 check-reflash-guard.py --source <orangefox.cpp路径>
    python3 check-reflash-guard.py --source <路径> --require-compiler

退出码：0 通过；1 不符；2 用法错误；3 缺编译器且未要求（跳过编译段）。
"""

import os
import shutil
import subprocess
import sys
import tempfile

for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(errors="replace")

MARKER = "//---- Virtual A/B compensations ----"
END_MARKER = "PartitionManager.Update_System_Details();"
GUARD = "OF_NO_REFLASH_CURRENT_ORANGEFOX"
CALL = "Flash_Current_Twrp"

PRELUDE = """\
#include <cstdio>
#include <cstdlib>

static int g_reflash = 0;
static bool g_overwritten = false;
static int g_flash_calls = 0;

#define TW_AUTO_REFLASHTWRP_VAR "tw_auto_reflashtwrp"

struct DataManager {
    static int GetIntValue(const char *) { return g_reflash; }
};

struct TWFunc {
    static bool IsRecoveryOverwritten() { return g_overwritten; }
    static void IsRecoveryOverwritten(bool) {}
};

struct twrpRepacker {
    void Flash_Current_Twrp() { ++g_flash_calls; }
};

static void run_guarded_block()
{
"""

EPILOGUE = """\
}

int main(int argc, char **argv)
{
    if (argc != 4) {
        std::fprintf(stderr, "usage: %s <tw_auto_reflashtwrp> <overwritten 0|1> <expected calls>\\n", argv[0]);
        return 2;
    }
    g_reflash = std::atoi(argv[1]);
    g_overwritten = std::atoi(argv[2]) != 0;
    run_guarded_block();
    int expected = std::atoi(argv[3]);
    std::printf("reflash=%d overwritten=%d flash_calls=%d expected=%d\\n",
                g_reflash, (int)g_overwritten, g_flash_calls, expected);
    return g_flash_calls == expected ? 0 : 1;
}
"""

# (说明, tw_auto_reflashtwrp, IsRecoveryOverwritten, 无宏时期望, 有宏时期望)
CASES = [
    ("持久值为1且boot已变", 1, 1, 1, 0),
    ("持久值为1但boot未变", 1, 0, 0, 0),
    ("持久值为0但boot已变", 0, 1, 0, 0),
]


def fail(msg, code=1):
    sys.stderr.write("失败：%s\n" % msg)
    sys.exit(code)


def locate_source(tree):
    path = os.path.join(tree, "bootable", "recovery", "orangefox.cpp")
    if not os.path.isfile(path):
        fail("未找到 %s，请确认路径指向有效的OrangeFox源码树" % path, 2)
    return path


def extract_block(source_path):
    with open(source_path, "r", encoding="utf-8", errors="replace") as f:
        lines = f.readlines()

    starts = [i for i, line in enumerate(lines) if MARKER in line]
    if len(starts) != 1:
        fail("%s 中标记 %r 出现 %d 次，期望 1 次" % (source_path, MARKER, len(starts)))
    start = starts[0]

    end = None
    for i in range(start + 1, len(lines)):
        if END_MARKER in lines[i]:
            end = i
            break
    if end is None:
        fail("%s 中未在标记之后找到 %r" % (source_path, END_MARKER))

    block = "".join(lines[start:end])
    if "#ifdef AB_OTA_UPDATER" not in block:
        fail("取出的片段不含 AB_OTA_UPDATER 条件，源码结构已变")
    if CALL not in block:
        fail("取出的片段不含 %s 调用，源码结构已变" % CALL)
    return block


def check_guard_wraps_call(block):
    """核对调用点位于 OF_NO_REFLASH_CURRENT_ORANGEFOX 的 #ifndef 之内。"""
    lines = block.splitlines()
    guard_at = [i for i, line in enumerate(lines)
                if line.strip().startswith("#ifndef") and GUARD in line]
    if len(guard_at) != 1:
        fail("片段中 %s 的 #ifndef 出现 %d 次，期望 1 次" % (GUARD, len(guard_at)))

    start = guard_at[0]
    depth = 0
    closed_at = None
    for i in range(start, len(lines)):
        token = lines[i].strip()
        if token.startswith("#ifdef") or token.startswith("#ifndef") or token.startswith("#if "):
            depth += 1
        elif token.startswith("#endif"):
            depth -= 1
            if depth == 0:
                closed_at = i
                break
    if closed_at is None:
        fail("%s 的 #ifndef 没有配对的 #endif" % GUARD)

    call_at = [i for i, line in enumerate(lines) if CALL in line]
    if len(call_at) != 1:
        fail("片段中 %s 出现 %d 次，期望 1 次" % (CALL, len(call_at)))
    if not (start < call_at[0] < closed_at):
        fail("%s 不在 %s 的 #ifndef 块内（%d..%d，调用在 %d）"
             % (CALL, GUARD, start, closed_at, call_at[0]))

    print("  静态段通过：%s 位于 %s 的 #ifndef 块内" % (CALL, GUARD))


def build_harness(workdir, block):
    path = os.path.join(workdir, "harness.cpp")
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(PRELUDE)
        f.write(block)
        f.write(EPILOGUE)
    return path


def find_compiler():
    for name in ("g++", "c++", "clang++"):
        if shutil.which(name):
            return name
    return None


def compile_harness(cxx, workdir, source, define_macro):
    tag = "guard" if define_macro else "base"
    exe = os.path.join(workdir, "harness-%s" % tag)
    cmd = [cxx, "-std=c++17", "-O0", "-DAB_OTA_UPDATER"]
    if define_macro:
        cmd.append("-D%s" % GUARD)
    cmd += ["-o", exe, source]
    proc = subprocess.run(cmd, capture_output=True, text=True, errors="replace")
    if proc.returncode != 0:
        sys.stderr.write(proc.stdout)
        sys.stderr.write(proc.stderr)
        fail("编译失败（%s）：%s" % ("定义宏" if define_macro else "未定义宏", " ".join(cmd)))
    return exe


def run_case(exe, reflash, overwritten, expected):
    proc = subprocess.run([exe, str(reflash), str(overwritten), str(expected)],
                          capture_output=True, text=True, errors="replace")
    sys.stdout.write("    " + proc.stdout)
    return proc.returncode == 0


def main():
    args = sys.argv[1:]
    if not args:
        fail(__doc__, 2)

    require_compiler = "--require-compiler" in args
    args = [a for a in args if a != "--require-compiler"]

    if not args:
        fail(__doc__, 2)

    if args[0] == "--source":
        if len(args) < 2:
            fail(__doc__, 2)
        source = os.path.abspath(args[1])
        if not os.path.isfile(source):
            fail("未找到 %s" % source, 2)
    else:
        source = locate_source(args[0])

    print("源码：%s" % source)
    block = extract_block(source)
    check_guard_wraps_call(block)

    cxx = os.environ.get("CXX") or find_compiler()
    if not cxx:
        if require_compiler:
            fail("未找到C++编译器，而调用方要求必须执行编译段")
        print("跳过编译段：未找到C++编译器（本机不支持，需在构建机上运行）")
        return 3
    print("编译器：%s" % cxx)

    workdir = tempfile.mkdtemp(prefix="reflash-guard-")
    try:
        harness = build_harness(workdir, block)
        base_exe = compile_harness(cxx, workdir, harness, False)
        guard_exe = compile_harness(cxx, workdir, harness, True)

        failed = 0
        for name, reflash, overwritten, expect_base, expect_guard in CASES:
            print("  用例：%s" % name)
            if not run_case(base_exe, reflash, overwritten, expect_base):
                print("    [失败] 未定义宏时的行为不符合预期")
                failed += 1
            if not run_case(guard_exe, reflash, overwritten, expect_guard):
                print("    [失败] 定义宏时的行为不符合预期")
                failed += 1

        if failed:
            fail("共 %d 项不符" % failed)
        print("通过：定义 %s 后不再调用 %s" % (GUARD, CALL))
        return 0
    finally:
        shutil.rmtree(workdir, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
