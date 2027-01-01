"""Validate the download links, native targets and checksum manifest locally."""

import hashlib
from pathlib import Path
import re
import tempfile
import unittest
from unittest.mock import patch

import package


class PackageTests(unittest.TestCase):
    def test_download_links_match_release_files(self):
        page = Path("docs/index.html").read_text(encoding="utf-8")
        links = re.findall(r'href="https://github\.com/shuichi/hizuke/releases/latest/download/([^"]+)"', page)
        self.assertSetEqual(set(links), {*package.TARGETS.values(), "SHA256SUMS"})

    def test_binary_targets(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "hizuke"
            pe = b"MZ".ljust(60, b"\0") + (128).to_bytes(4, "little") + bytes(64) + b"PE\0\0"
            headers = {
                "aarch64-apple-darwin": bytes.fromhex("cffaedfe 0c000001"),
                "x86_64-unknown-linux-gnu": b"\x7fELF\x02\x01" + bytes(12) + b"\x3e\x00",
                "x86_64-pc-windows-msvc": pe + b"\x64\x86",
                "aarch64-pc-windows-msvc": pe + b"\x64\xaa",
            }
            for host, header in headers.items():
                path.write_bytes(header)
                self.assertEqual(package.binary_target(path), host)
            path.write_bytes(pe + b"\x4c\x01")  # 32-bit x86
            with self.assertRaisesRegex(SystemExit, "Unsupported executable"):
                package.binary_target(path)

    def test_checksums_require_exactly_four_nonempty_archives(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(package, "DIST", Path(tmp)):
            archives = sorted(Path(tmp) / name for name in package.TARGETS.values())
            for archive in archives:
                archive.write_bytes(archive.name.encode())
            package.checksums()
            expected = "".join(
                f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.name}\n" for p in archives
            )
            self.assertEqual((Path(tmp) / "SHA256SUMS").read_bytes(), expected.encode())

            extra = Path(tmp) / "unexpected.zip"
            extra.write_bytes(b"old build")
            with self.assertRaisesRegex(SystemExit, "unexpected archives"):
                package.checksums()
            extra.unlink()
            archives[0].write_bytes(b"")
            with self.assertRaisesRegex(SystemExit, "empty file"):
                package.checksums()
            archives[0].unlink()
            with self.assertRaisesRegex(SystemExit, "Missing"):
                package.checksums()


if __name__ == "__main__":
    unittest.main()
