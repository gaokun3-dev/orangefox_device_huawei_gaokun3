#!/usr/bin/env python3
"""检查recovery成品是否包含可加载的HIDL boot control实现。"""

import argparse
import gzip
from pathlib import Path, PurePosixPath
import struct
import sys


class CheckError(Exception):
    pass


class Entries(dict):
    def __init__(self):
        super().__init__()
        self.modes = {}


def read_cpio(path):
    data = path.read_bytes()
    if data.startswith(b"\x1f\x8b"):
        data = gzip.decompress(data)
    entries = Entries()
    pos = 0
    while pos + 110 <= len(data):
        header = data[pos:pos + 110]
        if header[:6] not in (b"070701", b"070702"):
            raise CheckError(f"Invalid newc header at {pos}")
        fields = [int(header[i:i + 8], 16) for i in range(6, 110, 8)]
        size, namesize = fields[6], fields[11]
        start = pos + 110
        if namesize < 1 or start + namesize > len(data):
            raise CheckError("Truncated cpio name")
        raw_name = data[start:start + namesize]
        if raw_name[-1] != 0:
            raise CheckError("Unterminated cpio name")
        name = raw_name[:-1].decode("utf-8")
        pos = (start + namesize + 3) & ~3
        if pos + size > len(data):
            raise CheckError(f"Truncated cpio entry: {name}")
        payload = data[pos:pos + size]
        pos = (pos + size + 3) & ~3
        if name == "TRAILER!!!":
            return entries
        while name.startswith("./"):
            name = name[2:]
        if name.startswith("/") or ".." in PurePosixPath(name).parts:
            raise CheckError(f"Unsafe cpio path: {name}")
        if name in entries:
            raise CheckError(f"Duplicate cpio entry: {name}")
        entries[name] = payload
        entries.modes[name] = fields[1]
    raise CheckError("Missing cpio trailer")


def elf_info(data, name):
    if len(data) < 64 or data[:6] != b"\x7fELF\x02\x01":
        raise CheckError(f"Not a little-endian ELF64 file: {name}")
    if struct.unpack_from("<H", data, 18)[0] != 183:
        raise CheckError(f"Not an AArch64 ELF file: {name}")
    shoff = struct.unpack_from("<Q", data, 40)[0]
    shentsize, shnum = struct.unpack_from("<HH", data, 58)
    if not shoff or not shnum:
        raise CheckError(f"ELF section headers are required by this checker: {name}")
    if shentsize < 64 or shoff + shentsize * shnum > len(data):
        raise CheckError(f"Invalid ELF section table: {name}")
    sections = [struct.unpack_from("<IIQQQQIIQQ", data, shoff + i * shentsize)
                for i in range(shnum)]

    def section_bytes(section):
        offset, size = section[4:6]
        if offset + size > len(data):
            raise CheckError(f"Truncated ELF section: {name}")
        return data[offset:offset + size]

    def text(table, offset):
        end = table.find(b"\0", offset)
        if offset >= len(table) or end == -1:
            raise CheckError(f"Invalid ELF string: {name}")
        return table[offset:end].decode("utf-8")

    needed, exports = [], set()
    for section in sections:
        kind, link, entsize = section[1], section[6], section[9]
        if kind not in (6, 11):
            continue
        if link >= len(sections):
            raise CheckError(f"Invalid ELF string table link: {name}")
        table = section_bytes(sections[link])
        contents = section_bytes(section)
        step = 16 if kind == 6 else 24
        if entsize != step or len(contents) % step:
            raise CheckError(f"Invalid ELF entry size: {name}")
        for offset in range(0, len(contents), step):
            if kind == 6:
                tag, value = struct.unpack_from("<qQ", contents, offset)
                if tag == 1:
                    needed.append(text(table, value))
            else:
                sym, info, other, index = struct.unpack_from("<IBBH", contents, offset)
                if index != 0 and info >> 4 in (1, 2) and other & 3 in (0, 3):
                    exports.add(text(table, sym))
    return needed, exports


def check(entries):
    library = "system/lib64/hw/android.hardware.boot@1.0-impl-1.2.so"
    service = "system/bin/android.hardware.boot@1.2-service"
    if library not in entries:
        raise CheckError(f"Missing HIDL passthrough implementation: {library}")
    if service not in entries:
        raise CheckError(f"Missing HIDL service: {service}")
    mode = entries.modes.get(service, 0)
    if mode & 0o170000 != 0o100000 or not mode & 0o111:
        raise CheckError("HIDL service is not an executable regular file")
    # 当前ramdisk的recovery命名空间只搜索/system/lib64；配置变化时要求重审。
    config = entries.get("system/etc/ld.config.txt", b"").decode("utf-8")
    section = ""
    search = []
    for raw_line in config.splitlines():
        line = raw_line.split("#", 1)[0].strip()
        if line.startswith("["):
            section = line
        elif section == "[recovery]" and line.startswith("namespace.default.search.paths"):
            key, separator, value = line.partition("=")
            if separator and key.strip() in ("namespace.default.search.paths", "namespace.default.search.paths +"):
                search.extend(value.strip().split(":"))
    if search != ["/system/${LIB}"]:
        raise CheckError(f"Unsupported recovery linker search paths: {search}")
    needed, exports = elf_info(entries[library], library)
    if "HIDL_FETCH_IBootControl" not in exports:
        raise CheckError("HIDL implementation does not export HIDL_FETCH_IBootControl")
    if "android.hardware.boot@1.2.so" not in needed:
        raise CheckError("HIDL implementation has no boot@1.2 dependency")
    # 检查服务与实现的传递依赖，避免只复制实现库却遗漏其依赖。
    visited = set()
    pending = [library, service]
    while pending:
        path = pending.pop()
        if path in visited:
            continue
        visited.add(path)
        deps, _ = elf_info(entries[path], path)
        for dependency in deps:
            candidates = [f"system/lib64/{dependency}"]
            found = next((candidate for candidate in candidates if candidate in entries), None)
            if found is None:
                raise CheckError(f"Missing dependency {dependency}, required by {path}")
            pending.append(found)
    required = {("interface", f"android.hardware.boot@{version}::IBootControl", "default")
                for version in ("1.0", "1.1", "1.2")}
    found_service = False
    for name, content in entries.items():
        if not name.startswith("system/etc/init/") or not name.endswith(".rc"):
            continue
        active = False
        interfaces = set()
        for raw_line in content.decode("utf-8").splitlines() + ["end"]:
            line = raw_line.split("#", 1)[0].strip()
            if not line:
                continue
            tokens = tuple(line.split())
            if raw_line[:1] not in (" ", "\t"):
                if active and required <= interfaces:
                    found_service = True
                active = tokens == ("service", "boot-hal-1-2", "/" + service)
                interfaces = set()
            elif active and tokens[0] == "interface":
                interfaces.add(tokens)
    if not found_service:
        raise CheckError("Missing recovery boot@1.2 init service declaration or inherited interfaces")
    print(f"PASS: boot@1.2 service, passthrough implementation and {len(visited)} ELF dependencies")
    print("Runtime service registration and complete OTA installation still require device tests.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ramdisk", type=Path, help="ramdisk-recovery.cpio or gzip ramdisk.img")
    args = parser.parse_args()
    try:
        check(read_cpio(args.ramdisk))
    except (CheckError, OSError, ValueError, struct.error) as error:
        print(f"FAIL: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
