#!/usr/bin/env python3
"""为recovery ramdisk构建生成占位内核与DTB。"""

import struct
import sys
from pathlib import Path

PE_STUB_SIZE = 4096


def write_pe_stub(path: Path) -> None:
    image = bytearray(PE_STUB_SIZE)
    image[0:2] = b"MZ"
    struct.pack_into("<I", image, 0x3C, 64)
    image[64:68] = b"PE\0\0"
    struct.pack_into("<H", image, 68, 0xAA64)
    path.write_bytes(image)


def write_dtb_stub(path: Path) -> None:
    path.write_bytes(struct.pack(">10I", 0xD00DFEED, 40, 0, 0, 0, 0, 0, 0, 0, 0))


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print("usage: fox-prebuilt-placeholder.py <prebuilt-boot-dir>", file=sys.stderr)
        return 2

    root = Path(argv[1])
    dtb_dir = root / "dtb"
    dtb_dir.mkdir(parents=True, exist_ok=True)

    kernel = root / "vmlinuz.efi"
    if kernel.is_file():
        print(f"keep existing {kernel}")
    else:
        write_pe_stub(kernel)
        print(f"created build-only kernel placeholder {kernel}")

    existing = sorted(dtb_dir.glob("*.dtb"))
    if len(existing) > 1:
        print(f"error: expected at most one DTB in {dtb_dir}, found {len(existing)}", file=sys.stderr)
        return 1
    if existing:
        print(f"keep existing {existing[0]}")
    else:
        target = dtb_dir / "gaokun3.dtb"
        write_dtb_stub(target)
        print(f"created build-only DTB placeholder {target}")

    print("warning: recovery.img is not flashable; use its ramdisk only")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
