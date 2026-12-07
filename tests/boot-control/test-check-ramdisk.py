#!/usr/bin/env python3
"""用真实成品的内存变异验证检查器能够拒绝加载条件缺失。"""
import contextlib
import copy
import importlib.util
import io
from pathlib import Path
import sys
import unittest

spec = importlib.util.spec_from_file_location('ramdisk_check', Path(__file__).with_name('check-ramdisk.py'))
checker = importlib.util.module_from_spec(spec)
spec.loader.exec_module(checker)
artifact = Path(sys.argv.pop(1)) if len(sys.argv) > 1 else None
if artifact is None:
    print('SKIP: no artifact given; usage: test-check-ramdisk.py <ramdisk-recovery.cpio>')
    sys.exit(0)
if not artifact.is_file():
    print(f'FAIL: artifact not found: {artifact}', file=sys.stderr)
    sys.exit(1)


class ArtifactRegression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.original = checker.read_cpio(artifact)

    def setUp(self):
        self.entries = copy.deepcopy(self.original)

    def check(self):
        with contextlib.redirect_stdout(io.StringIO()):
            checker.check(self.entries)

    def test_original(self):
        self.check()

    def test_missing_implementation(self):
        del self.entries['system/lib64/hw/android.hardware.boot@1.0-impl-1.2.so']
        with self.assertRaisesRegex(checker.CheckError, 'Missing HIDL'):
            self.check()

    def test_commented_interfaces(self):
        path = 'system/etc/init/android.hardware.boot@1.2-service.rc'
        self.entries[path] = self.entries[path].replace(b'    interface ', b'    # interface ')
        with self.assertRaisesRegex(checker.CheckError, 'init service'):
            self.check()

    def test_missing_base_interface(self):
        path = 'system/etc/init/android.hardware.boot@1.2-service.rc'
        self.entries[path] = b'\n'.join(line for line in self.entries[path].splitlines()
                                      if b'boot@1.0::' not in line)
        with self.assertRaisesRegex(checker.CheckError, 'init service'):
            self.check()

    def test_service_not_executable(self):
        self.entries.modes['system/bin/android.hardware.boot@1.2-service'] = 0o100644
        with self.assertRaisesRegex(checker.CheckError, 'not an executable'):
            self.check()

    def test_interfaces_in_wrong_service(self):
        path = 'system/etc/init/android.hardware.boot@1.2-service.rc'
        self.entries[path] = self.entries[path].replace(
            b'    interface android.hardware.boot@1.0',
            b'service unrelated /system/bin/false\n    interface android.hardware.boot@1.0')
        with self.assertRaisesRegex(checker.CheckError, 'init service'):
            self.check()

    def test_no_section_headers(self):
        path = 'system/lib64/hw/android.hardware.boot@1.0-impl-1.2.so'
        content = bytearray(self.entries[path])
        content[40:48] = bytes(8)
        content[60:62] = bytes(2)
        self.entries[path] = bytes(content)
        with self.assertRaisesRegex(checker.CheckError, 'section headers are required'):
            self.check()

    def test_vendor_only_dependency(self):
        self.entries['vendor/lib64/libbase.so'] = self.entries.pop('system/lib64/libbase.so')
        with self.assertRaisesRegex(checker.CheckError, 'Missing dependency'):
            self.check()

    def test_bootstrap_only_dependency(self):
        self.entries['system/lib64/bootstrap/libbase.so'] = self.entries.pop('system/lib64/libbase.so')
        with self.assertRaisesRegex(checker.CheckError, 'Missing dependency'):
            self.check()


if __name__ == '__main__':
    unittest.main()
