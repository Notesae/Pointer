"""Make the state sheets from the actual compiled cursor images."""

import math

from build import LOOSE, TICKS, verify
from components import CURSORS, hotspot
from gemstones import GEMS
from PIL import Image, ImageDraw
from preview_motion import OUT, SIZES, font, save_webp

# Put related tools next to each other in the animation.
DEMO = [
    ("Arrow", "IceBlue"),
    ("Hand", "Mint"),
    ("IBeam", "Violet"),
    ("NWPen", "RosePink"),
    ("Crosshair", "Amber"),
    ("AppStarting", "Violet"),
    ("Wait", "IceBlue"),
    ("Help", "Amber"),
    ("No", "RosePink"),
    ("Pin", "Mint"),
    ("Person", "IceBlue"),
    ("SizeAll", "Amber"),
    ("SizeNS", "Mint"),
    ("SizeWE", "Violet"),
    ("SizeNWSE", "IceBlue"),
    ("SizeNESW", "RosePink"),
    ("UpArrow", "Violet"),
]
DARK = "#101624"
LIGHT = "#f1f5fa"


def overview(samples):
    width = 132 + 78 * len(CURSORS)
    sheet = Image.new("RGB", (width, 50 + 128 * len(GEMS)), DARK)
    draw = ImageDraw.Draw(sheet)
    heading, label, small = font(17, True), font(13), font(12)
    draw.text((18, 25), "Crystal", fill="white", font=heading, anchor="lm")
    for i, spec in enumerate(CURSORS.values()):
        draw.text((162 + 78 * i, 25), spec.label, fill="#d9e3f4", font=label, anchor="mm")
    for row, (color, gem) in enumerate(GEMS.items()):
        y = 50 + 128 * row
        draw.rectangle((0, y, width, y + 78), fill="#192437")
        draw.rectangle((0, y + 79, width, y + 127), fill=LIGHT)
        draw.text((18, y + 27), gem.name, font=heading, fill="#" + gem.tones[4], anchor="lm")
        draw.text((18, y + 54), "64 px", font=small, fill="#c3d1e6", anchor="lm")
        draw.text((18, y + 103), "32 px", font=small, fill="#3a4f6d", anchor="lm")
        for i, role in enumerate(CURSORS):
            for size, center in ((64, 39), (32, 103)):
                icon = samples[color, role][size]
                sheet.paste(icon, (162 + 78 * i - size // 2, y + center - size // 2), icon)
    sheet.save(OUT / "States.png")


def animation(clips):
    width, height = 138, 122
    template = Image.new("RGB", (6 * width, 3 * height), DARK)
    draw = ImageDraw.Draw(template)
    draw.rectangle((0, height, template.width, 2 * height - 1), fill="#161f30")
    draw.text((width // 2, 46), "Crystal", font=font(24, True), fill="white", anchor="mm")
    draw.text((width // 2, 78), "64 px  ·  30 fps", font=font(13), fill="#a8bdd5", anchor="mm")
    label = font(15)
    positions = []
    for i, (role, color) in enumerate(DEMO, 1):
        x, y = (i % 6) * width + width // 2, (i // 6) * height
        draw.text((x, y + 97), CURSORS[role].label, font=label, fill="#e9f1ff", anchor="mm")
        positions.append(((x - 32, y + 13), clips[color, role]))
    frames = []
    for frame in range(math.lcm(*(len(clip) for clip in clips.values()))):
        sheet = template.copy()
        for xy, clip in positions:
            cursor = clip[frame % len(clip)]
            sheet.paste(cursor, xy, cursor)
        frames.append(sheet)
    save_webp(OUT / "Components.webp", frames)


def build():
    samples = {}
    clips = {(color, role): [] for role, color in DEMO}
    for color in GEMS:
        for role, spec in CURSORS.items():
            samples[color, role] = verify(
                LOOSE / color / f"{role}.ani",
                spec.frames,
                TICKS,
                SIZES,
                hotspot,
                clips.get((color, role)),
            )
    OUT.mkdir(exist_ok=True)
    overview(samples)
    animation(clips)


if __name__ == "__main__":
    build()
