"""Validate the files users download, including Windows decoding and the quick installer."""

import hashlib
import json
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile

from build import ARCHIVE, INSTALLER, LOOSE, ROLES, TICKS, native, verify
from components import CURSORS, hotspot
from gemstones import GEMS
from PIL import Image
from preview_motion import SIZES, document
from raster import render

SCHEME_ORDER = [
    "Arrow",
    "Help",
    "AppStarting",
    "Wait",
    "Crosshair",
    "IBeam",
    "NWPen",
    "No",
    "SizeNS",
    "SizeWE",
    "SizeNWSE",
    "SizeNESW",
    "SizeAll",
    "UpArrow",
    "Hand",
    "Pin",
    "Person",
]


class WindowsCursors(unittest.TestCase):
    def test_exported_files(self):
        self.assertEqual(ROLES, SCHEME_ORDER)
        self.assertEqual(ROLES, list(CURSORS))
        with ZipFile(ARCHIVE) as package:
            manifest = json.loads(package.read("Crystal/Crystal.json"))
            self.assertEqual(manifest["roles"], SCHEME_ORDER)
            self.assertEqual(manifest["gems"], {name: gem.name for name, gem in GEMS.items()})
            self.assertEqual(len(manifest["files"]), 170)
            self.assertEqual(len(package.namelist()), 173)
            for name in (*INSTALLER, "Crystal.json"):
                self.assertEqual(package.read("Crystal/" + name), (LOOSE / name).read_bytes())
            for color in GEMS:
                for role in ROLES:
                    base = f"{color}/{role}"
                    with self.subTest(cursor=base):
                        for ext in ("ani", "cur"):
                            path = f"{base}.{ext}"
                            data = package.read("Crystal/" + path)
                            self.assertEqual(data, (LOOSE / path).read_bytes())
                            self.assertEqual(hashlib.sha256(data).hexdigest(), manifest["files"][path])
                        still = (LOOSE / f"{base}.cur").read_bytes()
                        loop = (LOOSE / f"{base}.ani").read_bytes()
                        self.assertEqual(struct.unpack_from("<HHH", still), (0, 2, len(SIZES)))
                        first = loop.index(b"fram") + 4
                        self.assertEqual(struct.unpack_from("<4sI", loop, first), (b"icon", len(still)))
                        self.assertEqual(loop[first + 8 : first + 8 + len(still)], still)
                        source = render(document(role, 0, color), 384)
                        for i, size in enumerate(SIZES):
                            w, h, x, y, offset = struct.unpack_from("<BB2xHH4xI", still, 6 + 16 * i)
                            self.assertEqual((w, h), (size, size))
                            image = source.resize((size, size), Image.Resampling.LANCZOS)
                            pixels = image.tobytes("raw", "BGRA", 0, -1)
                            self.assertEqual(still[offset + 40 : offset + 40 + len(pixels)], pixels)
                            self.assertEqual((x, y), hotspot(role, size))
                            if role == "Arrow":
                                tip = min(
                                    (px + py, px, py)
                                    for px in range(size)
                                    for py in range(size)
                                    if image.getpixel((px, py))[3] >= 128
                                )
                                self.assertLessEqual(max(abs(x - tip[1]), abs(y - tip[2])), 1)

    def test_motion_and_playback(self):
        for color in GEMS:
            for role, spec in CURSORS.items():
                folder = LOOSE / color
                with self.subTest(color=color, role=role):
                    verify(folder / f"{role}.ani", spec.frames, TICKS, SIZES, hotspot)
                    for size in SIZES:
                        native(folder / f"{role}.cur", size, 1, hotspot(role, size))

    @unittest.skipUnless(sys.platform == "win32", "Windows installer")
    def test_extracted_installer(self):
        with tempfile.TemporaryDirectory(prefix="Crystal 预览 ") as temp:
            with ZipFile(ARCHIVE) as package:
                package.extractall(temp)
            folder = Path(temp) / "Crystal"
            command = ["cmd.exe", "/d", "/c", "Install.cmd", "--check"]
            result = subprocess.run(command, check=False, cwd=folder, capture_output=True, timeout=45)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn(b"verified 10 schemes", result.stdout)
            (folder / "IceBlue/IBeam.ani").write_bytes(b"broken")
            result = subprocess.run(command, check=False, cwd=folder, capture_output=True, timeout=45)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(b"verification failed", result.stderr)


if __name__ == "__main__":
    unittest.main()
