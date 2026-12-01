#!/usr/bin/env bash
# 将本仓库patches/下的补丁应用到OrangeFox源码树的bootable/recovery。
#
# 用法（在OrangeFox源码树根目录下执行）：
#   bash device/huawei/gaokun3/patches/apply.sh .
#   bash device/huawei/gaokun3/patches/apply.sh . --check   # 仅检查，不修改源码树
#
# 已应用的补丁会通过反向--check跳过，支持重复执行；不接受fuzz，匹配失败时显式报错。
set -uo pipefail

REPO=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
TREE=${1:-}
MODE=${2:-apply}
PROJECT=bootable/recovery

[ -n "$TREE" ] || { echo "用法：$0 <OrangeFox源码树> [--check]" >&2; exit 2; }
[ -d "$TREE/$PROJECT" ] || {
    echo "错误：未找到$TREE/$PROJECT，请确认路径指向有效的OrangeFox源码树" >&2; exit 2; }

TREE=$(cd "$TREE" && pwd)
PROJ="$TREE/$PROJECT"

gitp() { git -C "$PROJ" "$@"; }

gitp rev-parse --git-dir >/dev/null 2>&1 || {
    echo "错误：$PROJ不是git仓库，无法检查补丁状态" >&2; exit 2; }

# git apply按git仓库根目录解析路径。bootable/recovery作为独立仓库时前缀为空；
# 若整棵源码树位于同一个git仓库下，需通过--directory补齐相对前缀。
PREFIX=$(gitp rev-parse --show-prefix)
DIRARG=()
[ -n "$PREFIX" ] && DIRARG=("--directory=$PREFIX")

targets() { sed -n 's|^diff --git a/\(.*\) b/.*|\1|p' "$1"; }

fail=0
n_ok=0
n_skip=0
for p in "$REPO"/patches/*.patch; do
    [ -f "$p" ] || continue
    name=$(basename "$p")

    # 预先核对目标文件是否存在：git apply --check对不存在的文件正反方向均返回0并打印Skipped patch。
    missing=""
    while read -r f; do
        [ -n "$f" ] || continue
        [ -f "$PROJ/$f" ] || missing="$missing $f"
    done <<< "$(targets "$p")"
    if [ -n "$missing" ]; then
        echo "  [失败] $name：未找到目标文件：$missing"
        echo "      目标目录与该补丁对应的$PROJECT不匹配" >&2
        fail=$((fail + 1))
        continue
    fi

    if gitp apply "${DIRARG[@]}" --check -R "$p" >/dev/null 2>&1; then
        echo "  [跳过] $name：已应用"
        n_skip=$((n_skip + 1))
        continue
    fi

    if [ "$MODE" = "--check" ]; then
        if gitp apply "${DIRARG[@]}" --check "$p" >/dev/null 2>&1; then
            echo "  [待应用] $name（--check模式，未修改）"
        else
            echo "  [失败] $name：无法应用，上游$PROJECT代码可能已变更"
            fail=$((fail + 1))
        fi
        continue
    fi

    if out=$(gitp apply "${DIRARG[@]}" "$p" 2>&1); then
        echo "  [已应用] $name"
        n_ok=$((n_ok + 1))
    else
        echo "  [失败] $name：应用失败"
        echo "$out" | sed 's/^/      /'
        fail=$((fail + 1))
    fi
done

if [ "$fail" -ne 0 ]; then
    echo "失败：共$fail个补丁未能通过" >&2
    exit 1
fi
if [ "$MODE" = "--check" ]; then
    echo "检查通过：patches/与$PROJECT一致"
else
    echo "完成：新应用$n_ok个，已跳过$n_skip个"
fi
