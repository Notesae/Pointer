"""Show the five cuts at large scale and the actual native cursor sizes."""

import importlib.util
import struct
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
STONES = {
    "IceBlue": "Aquamarine",
    "Mint": "Emerald",
    "Violet": "Amethyst",
    "RosePink": "Pink Spinel",
    "Amber": "Golden Zircon",
}


def load(color):
    spec = importlib.util.spec_from_file_location(color, ROOT / f"variants/{color}/tools/build.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def font(size, bold=False):
    for name in ("msyhbd.ttc", "NotoSansCJK-Bold.ttc") if bold else ("msyh.ttc", "NotoSansCJK-Regular.ttc"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default(size=size)


def native_frames(renderer, size):
    data = (renderer.ROOT / f"cursors/{size}/icegem-normal.ani").read_bytes()
    pos = data.index(b"fram") + 4
    for _ in renderer.ANIMATIONS["normal"]:
        tag, length = struct.unpack_from("<4sI", data, pos)
        if tag != b"icon":
            raise ValueError("Missing ANI image frame")
        offset = struct.unpack_from("<I", data, pos + 8 + 18)[0]
        pixels = pos + 8 + offset + 40
        yield Image.frombytes(
            "RGBA", (size, size), data[pixels : pixels + size * size * 4], "raw", "BGRA", 0, -1
        )
        pos += 8 + length + length % 2


def preview():
    renderers = [load(color) for color in STONES]
    native = {(r, size): native_frames(r, size) for r in renderers for size in r.SIZES}
    width = 204
    template = Image.new("RGB", (width * 5, 444), "#101b2b")
    draw = ImageDraw.Draw(template)
    draw.rectangle((0, 342, template.width, 443), fill="#f3f6fa")
    title, label, small = font(20, True), font(14), font(12)
    for index, (renderer, english) in enumerate(zip(renderers, STONES.values())):
        x = width * index + width // 2
        draw.text((x, 203), renderer.STONE.name, font=title, fill="#f0f6ff", anchor="mm")
        draw.text((x, 232), english, font=label, fill="#a7bcd4", anchor="mm")
        for offset, size in zip((-62, -5, 58), renderer.SIZES):
            draw.text((x + offset, 422), f"{size} px", font=small, fill="#50627a", anchor="mm")

    frames = []
    durations = []
    elapsed = 0
    for frame, rate in enumerate(renderers[0].ANIMATIONS["normal"]):
        sheet = template.copy()
        for index, renderer in enumerate(renderers):
            x = width * index + width // 2
            ops = renderer.geometry("normal", frame)
            enlarged = renderer.render(ops, 202)
            sheet.paste(enlarged, (x - 78, -1), enlarged)
            for offset, size in zip((-62, -5, 58), renderer.SIZES):
                cursor = next(native[renderer, size])
                for y in (296, 378):
                    sheet.paste(cursor, (x + offset - round(0.39 * size), y - round(0.47 * size)), cursor)
        frames.append(sheet)
        durations.append(round((elapsed + rate) * 1000 / 60) - round(elapsed * 1000 / 60))
        elapsed += rate
    target = ROOT / "preview"
    target.mkdir(exist_ok=True)
    frames[0].save(target / "gemstones-4.6.png")
    frames[0].save(
        target / "gemstones-4.6.webp",
        save_all=True,
        append_images=frames[1:],
        duration=durations,
        loop=0,
        lossless=True,
        method=4,
    )


if __name__ == "__main__":
    preview()
