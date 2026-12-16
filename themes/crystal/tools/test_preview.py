"""Check the approved Crystal outline and the separate functional cursor studies."""

import math
import re
import subprocess
import sys
import unittest
from collections import Counter
from unittest.mock import patch
from xml.etree import ElementTree

import preview_motion
import preview_roles
import static_trace
from components import CURSORS, POINTERS, hotspot
from gemstones import CULET, GEMS, GIRDLE, Cut, pavilion
from optics import double_cut
from PIL import Image, ImageChops, ImageSequence, ImageStat
from raster import render


class PreviewTests(unittest.TestCase):
    def test_frame_api_without_system_cairo(self):
        probe = """
import sys
sys.modules["cairosvg"] = None
import preview_motion
preview_motion.document(0, 0)
"""
        subprocess.run(
            [sys.executable, "-c", probe],
            cwd=preview_motion.ROOT / "tools",
            check=True,
        )

    def test_rolling_master_and_distinct_cuts(self):
        self.assertEqual(set(GEMS), {"IceBlue", "Mint", "Violet", "RosePink", "Amber"})
        self.assertEqual(len(pavilion(Cut.ZIRCON)), len(pavilion(Cut.BRILLIANT)) + 8)
        master = (preview_motion.OUT / "static-study-14.svg").read_text(encoding="utf-8")
        self.assertIn(static_trace.OUTLINE, master)
        self.assertIn(static_trace.TABLE, master)
        self.assertEqual(render(master, 32).size, (32, 32))
        self.assertEqual(preview_motion.PERIODS, [96, 48, 48, 36])
        cuts = set()
        for color in GEMS:
            for role, spec in CURSORS.items():
                first = preview_motion.document(role, 0, color)
                self.assertEqual(first, preview_motion.document(role, spec.frames, color))
                if role not in POINTERS:
                    continue
                for frame in (0, spec.frames // 3):
                    doc = ElementTree.fromstring(preview_motion.document(role, frame, color))
                    body = doc.find('.//{*}g[@clip-path="url(#bodyClip)"]')
                    self.assertIsNotNone(body.find('.//{*}g[@clip-path="url(#tableClip)"]/{*}rect'))
                    clips = [
                        doc.find(f'.//{{*}}clipPath[@id="{name}"]/{{*}}path').get("d")
                        for name in ("bodyClip", "tableClip")
                    ]
                    planes = tuple(p.get("points") for p in body.findall(".//{*}polygon"))
                    if frame == 0:
                        rest_clips = clips
                        rest = planes
                        cuts.add(rest)
                    else:
                        for before, after in zip(rest_clips, clips, strict=True):
                            self.assertNotEqual(before, after)
                        self.assertNotEqual(planes, rest)
                if role == "Arrow":
                    self.assertEqual(first, preview_motion.document(role, spec.frames - 1, color))
        self.assertEqual(len(cuts), len(GEMS))

    def test_compact_pointer_and_fine_accents(self):
        def alpha(role, frame):
            return render(preview_motion.document(role, frame), 384).getchannel("A")

        def footprint(channel):
            small = channel.resize((32, 32), Image.Resampling.LANCZOS)
            return small.point(lambda a: 255 if a >= 128 else 0).getbbox()

        # The tip stays put when entering a link. Its three shards sit outside the gem.
        self.assertEqual(hotspot("Hand", 32), hotspot("Arrow", 32))
        for frame in range(0, 48, 6):
            arrow = alpha("Arrow", 2 * frame)
            left, top, right, bottom = footprint(arrow)
            self.assertLessEqual(right - left, 21)
            self.assertGreaterEqual(bottom - top, 18)
            # Compare before resampling, when separate rays cannot affect neighbouring pixels.
            self.assertIsNone(ImageChops.subtract(arrow, alpha("Hand", frame)).getbbox())
            # Each resize stone fits a seven-pixel strip at standard scale.
            box = footprint(alpha("SizeWE", frame))
            self.assertLessEqual(box[3] - box[1], 7)
            self.assertGreaterEqual(box[2] - box[0], 20)

    def test_polished_silhouette(self):
        # Compare the rendered edge against the compact 1.2 design, including its bowed sides.
        outline = static_trace.polished_outline(
            points=GIRDLE, center=CULET, trims=((42, 46), (42, 48), (36, 44), (70, 87))
        )
        reference = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">
            <path d="{outline}" stroke="black" stroke-width="14"
              transform="translate(11 11) rotate(51) scale(.065 .05915) rotate(-36.27) translate(-54 -45)"/>
            </svg>"""
        expected = render(reference, 512).getchannel("A")
        actual = render(preview_motion.document("Arrow", 0), 512).getchannel("A")
        difference = ImageChops.difference(expected, actual)
        self.assertLess(sum(difference.tobytes()), 0.02 * sum(expected.tobytes()))

    def test_original_rocking_motion(self):
        # The pointer rocks about its tip, with a shorter return stroke and a pause.
        angles, rolls = [], []
        with patch("optics.double_cut", return_value="") as cut:
            for frame in range(CURSORS["Arrow"].frames):
                svg = preview_motion.document("Arrow", frame)
                angles.append(float(re.search(r"rotate\(([-.\d]+)\)", svg)[1]))
                rolls.append(math.degrees(cut.call_args.args[1]))

        for values, high, low in ((angles, 59, 46), (rolls, 48, -28)):
            self.assertEqual(values.index(max(values)), 31)
            self.assertEqual(values.index(min(values)), 57)
            self.assertAlmostEqual(max(values), high, delta=0.1)
            self.assertAlmostEqual(min(values), low, delta=0.1)
            self.assertNotEqual(values[87], values[0])
            self.assertEqual(values[88:], [values[0]] * 8)

    def test_matching_cuts_on_both_faces(self):
        # Compare actual projected vertices in the stone's local coordinates.
        # At 90 and 270 degrees, the waist passes through y=0.
        def facets(color, degrees, sign):
            doc = ElementTree.fromstring(f"<svg>{double_cut(GEMS[color], math.radians(degrees))}</svg>")
            body = doc.find('.//{*}g[@clip-path="url(#bodyClip)"]')
            planes = Counter()
            for face in body.findall("./{*}polygon"):
                points = (p.split(",") for p in face.get("points").split())
                planes[tuple((float(x), sign * float(y)) for x, y in points)] += 1
            return planes

        def span(planes):
            ys = [y for plane in planes for x, y in plane]
            return max(ys) - min(ys)

        for color in GEMS:
            for front, back in ((0, 180), (45, 135), (90, 90), (225, 315), (270, 270)):
                with self.subTest(color=color, degrees=front):
                    actual = facets(color, front, 1)
                    self.assertTrue(actual)
                    self.assertEqual(actual, facets(color, back, -1))
            thickness = span(facets(color, 90, 1)) / span(facets(color, 0, 1))
            self.assertAlmostEqual(thickness, 0.61, delta=0.04)

    def test_volume_at_both_roll_extremes(self):
        for color in GEMS:
            frames = [
                render(preview_motion.document("Arrow", frame, color), 384).getchannel("A")
                for frame in (0, 31, 57, 22, 66)
            ]
            for size in preview_motion.SIZES:
                with self.subTest(color=color, size=size):
                    rest, right, left, outward, returning = [
                        alpha.resize((size, size), Image.Resampling.LANCZOS) for alpha in frames
                    ]
                    area = sum(rest.tobytes())
                    for turned in (right, left, outward, returning):
                        self.assertGreater(sum(turned.tobytes()), 0.78 * area)
                        self.assertLess(sum(turned.tobytes()), area)
                        self.assertGreaterEqual(turned.getpixel(hotspot("Arrow", size)), 128)
                    self.assertLess(sum(right.tobytes()), 0.86 * area)
                    delta = ImageChops.difference(right, left)
                    self.assertGreater(sum(delta.tobytes()), 0.2 * area)

    def test_pedestal_reflects_the_turn_without_sliding(self):
        for color in GEMS:
            feet = []
            for frame in (31, 57):
                beam = render(preview_motion.document("IBeam", frame, color), 384)
                small = beam.resize((32, 32), Image.Resampling.LANCZOS)
                feet.append(small.crop((10, 24, 22, 30)).convert("RGBa"))
            with self.subTest(color=color):
                outlines = [
                    foot.getchannel("a").point(lambda a: 255 if a >= 128 else 0) for foot in feet
                ]
                self.assertEqual(outlines[0].tobytes(), outlines[1].tobytes())
                change = ImageChops.difference(*feet)
                self.assertGreater(sum(ImageStat.Stat(change).sum[:3]), 1000)

    def test_dispersion_at_32_pixels(self):
        # Compare the same lighting with and without spectral returns.
        def small(svg):
            return render(svg, 384).resize((32, 32), Image.Resampling.LANCZOS).convert("RGBa")

        fire = {}
        for color in GEMS:
            svg = preview_motion.document(0, 0, color)
            difference = ImageChops.difference(small(svg), small(svg.replace("url(#spectrum)", "none")))
            fire[color] = sum(ImageStat.Stat(difference).sum)
            self.assertGreater(max(high for low, high in difference.getextrema()), 20)
        self.assertEqual(max(fire, key=fire.get), "Amber")
        self.assertEqual(min(fire, key=fire.get), "Mint")

    def test_sparkle_survives_resampling(self):
        self.assertEqual(preview_motion.SIZES, [32, 48, 64])
        for color in GEMS:
            for role, frames in enumerate(preview_motion.PERIODS):
                samples = [
                    render(preview_motion.document(role, f, color), 384)
                    for f in (0, frames // 3, frames // 2, frames - 1)
                ]
                for size in preview_motion.SIZES:
                    with self.subTest(color=color, role=role, size=size):
                        images = [im.resize((size, size), Image.Resampling.LANCZOS) for im in samples]
                        xy = hotspot(preview_motion.PREVIEW_ROLES[role], size)
                        for im in images:
                            self.assertGreaterEqual(im.getpixel(xy)[3], 128)
                        first = images[0].convert("L")
                        changes = [
                            ImageChops.difference(first, im.convert("L")).getextrema()[1]
                            for im in images[1:]
                        ]
                        self.assertGreater(max(changes), 70)
                        if role == 0:
                            light = sorted(
                                first.getpixel((x, y))
                                for x in range(size)
                                for y in range(size)
                                if images[0].getpixel((x, y))[3] > 240
                            )
                            self.assertGreater(light[-1], 235)
                            decile = len(light) // 10
                            self.assertGreater(light[-1 - decile] - light[decile], 95)

    def test_encoded_loops(self):
        for name, milliseconds in (
            ("gemstones.webp", 3200),
            ("Components.webp", 9600),
            ("crystal-motion-prototype.gif", 9600),
            ("crystal-motion-prototype-dark.gif", 9600),
        ):
            with Image.open(preview_motion.OUT / name) as image:
                self.assertEqual(image.info["loop"], 0)
                self.assertTrue(image.is_animated)
                duration = 0
                for frame in ImageSequence.Iterator(image):
                    frame.load()
                    duration += frame.info["duration"]
                self.assertEqual(duration, milliseconds)

    def test_individual_cursor_assets(self):
        folder = preview_motion.OUT / "gemstones"
        for color in GEMS:
            svg = (folder / f"{color}.svg").read_text(encoding="utf-8")
            self.assertEqual(svg, preview_motion.document(0, 0, color))
            first = render(svg, 384).resize((64, 64), Image.Resampling.LANCZOS)
            with Image.open(folder / f"{color}.webp") as image:
                self.assertEqual(image.size, (64, 64))
                self.assertEqual(image.info["loop"], 0)
                self.assertTrue(image.is_animated)
                self.assertEqual(image.convert("RGBa").tobytes(), first.convert("RGBa").tobytes())
                duration = 0
                silhouettes = set()
                for frame in ImageSequence.Iterator(image):
                    silhouettes.add(frame.getchannel("A").tobytes())
                    duration += frame.info["duration"]
                self.assertGreater(len(silhouettes), 48)
                self.assertEqual(duration, 3200)

    def test_insertion_bar_and_link_shards(self):
        for frame in (0, 12, 24, 36):
            beam = render(preview_motion.document("IBeam", frame), 384).resize((32, 32))
            # At the insertion point only the narrow, stationary stem crosses the text.
            row = [x for x in range(32) if beam.getpixel((x, 16))[3] > 127]
            self.assertEqual(row, [15, 16])
            link = render(preview_motion.document("Hand", frame), 384).resize((64, 64))
            # The three click rays surround the stone and leave the tip visible.
            mask = link.getchannel("A")
            for box in ((0, 0, 9, 9), (16, 0, 34, 12), (0, 16, 12, 34)):
                self.assertGreater(mask.crop(box).getextrema()[1], 220)
            self.assertGreaterEqual(mask.getpixel(hotspot("Hand", 64)), 128)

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
                alpha = render(svg, size).getchannel("A")
                self.assertGreater(alpha.getpixel((size // 2, size // 2)), 0)


if __name__ == "__main__":
    unittest.main()
