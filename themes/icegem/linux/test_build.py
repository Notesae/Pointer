"""Check Xcursor animation selection without a display or native symlinks."""

import json
import struct
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import build


class AnimationTests(unittest.TestCase):
    def test_static_uses_each_sizes_first_frame(self):
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work)
            tools = folder / "variants/IceBlue/tools"
            tools.mkdir(parents=True)
            (tools / "build.py").write_text(
                """from PIL import Image
NAMES = [('unavailable', '', ''), ('alternate', '', ''), ('working', '', '')]
ANIMATIONS = {'unavailable': (2, 3, 2), 'alternate': (1, 2)}
def hotspot(role, n): return (n // 2, n // 2)
def geometry(role, frame): return frame
def render(frame, n): return Image.new('RGBA', (n, n), (frame, n, 17, 255))
""",
                encoding="utf-8",
            )
            roles = {"unavailable": 3, "alternate": 2, "working": 1}
            aliases = {role: (role,) for role in roles}
            with patch.multiple(build, COLORS=("IceBlue",), ALIASES=aliases):
                build.build(folder / "variants", folder / "themes")
            timing = json.loads((folder / "manifest.json").read_text())["animation"]
            for role, count in roles.items():
                self.assertEqual(timing[role]["frames"], count)
                for mode in ("Static", "Animated"):
                    path = folder / f"themes/IceGem-IceBlue-{mode}/cursors" / role
                    data = path.read_bytes()
                    frames = count if mode == "Animated" else 1
                    self.assertEqual(struct.unpack_from("<I", data, 12)[0], frames * len(build.SIZES))
                    for index, size in enumerate(build.SIZES):
                        elapsed = 0
                        for frame in range(frames):
                            offset = struct.unpack_from("<I", data, 24 + 12 * (index * frames + frame))[0]
                            elapsed += struct.unpack_from("<I", data, offset + 32)[0]
                            self.assertEqual(data[offset + 36 : offset + 40], bytes((17, size, frame, 255)))
                        self.assertEqual(elapsed, timing[role]["periodMs"] if frames > 1 else 0)


if __name__ == "__main__":
    unittest.main()
