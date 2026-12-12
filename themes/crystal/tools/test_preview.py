"""Check the approved Crystal outline and the separate functional cursor studies."""

import io
import unittest
from xml.etree import ElementTree

import cairosvg
import preview_motion
import preview_roles
from PIL import Image


class PreviewTests(unittest.TestCase):
    def test_fixed_silhouette_and_clipped_light(self):
        self.assertEqual(preview_motion.PERIODS, [96, 48, 48, 36])
        for role, frames in enumerate(preview_motion.PERIODS):
            shapes = set()
            for frame in range(frames):
                doc = ElementTree.fromstring(preview_motion.document(role, frame))
                polygons = doc.findall(".//{*}polygon")
                shapes.add(tuple(p.attrib["points"] for p in polygons))
                self.assertEqual(polygons[-1].attrib["points"], preview_motion.points(preview_motion.OUTER))
                self.assertIsNotNone(doc.find('.//{*}g[@clip-path="url(#tableClip)"]/{*}rect'))
            self.assertEqual(len(shapes), 1)

    def test_approved_master_and_centered_roles(self):
        preview = preview_roles.ROOT / "preview"
        roles = preview / "roles-02"
        self.assertEqual(
            (roles / "normal.svg").read_text(encoding="utf-8"),
            (preview / "static-study-14.svg").read_text(encoding="utf-8"),
        )
        for role in ("text", "size-we", "size-ns", "size-nwse", "size-nesw"):
            svg = preview_roles.document(role)
            self.assertEqual(svg, (roles / f"{role}.svg").read_text(encoding="utf-8"))
            for size in (32, 48, 64):
                data = cairosvg.svg2png(bytestring=svg.encode(), output_width=size, output_height=size)
                alpha = Image.open(io.BytesIO(data)).getchannel("A")
                self.assertGreater(alpha.getpixel((size // 2, size // 2)), 0)


if __name__ == "__main__":
    unittest.main()
