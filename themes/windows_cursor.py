"""Write 32-bit multi-resolution Windows cursors and fixed-rate animations."""

import struct


def encode_cur(images, hotspots):
    entries = bytearray(struct.pack("<HHH", 0, 2, len(images)))
    data = bytearray()
    for size, image in images.items():
        pixels = image.tobytes("raw", "BGRA", 0, -1)
        transparent = image.getchannel("A").point([255] + [0] * 255, mode="1")
        mask = transparent.tobytes("raw", "1", ((size + 31) // 32) * 4, -1)
        length = len(pixels) + len(mask)
        offset = 6 + 16 * len(images) + len(data)
        entries.extend(struct.pack("<BBBBHHII", size, size, 0, 0, *hotspots[size], 40 + length, offset))
        data.extend(struct.pack("<IiiHHIIiiII", 40, size, size * 2, 1, 32, 0, length, 0, 0, 0, 0))
        data.extend(pixels)
        data.extend(mask)
    return entries + data


def chunk(tag, data):
    return tag + struct.pack("<I", len(data)) + data + b"\0" * (len(data) % 2)


def encode_ani(cursors, rate):
    """Pack CUR frames at the specified number of 1/60-second ticks per frame."""
    count = len(cursors)
    frames = b"fram" + b"".join(chunk(b"icon", cursor) for cursor in cursors)
    header = struct.pack("<9I", 36, count, count, 0, 0, 32, 1, rate, 1)
    body = chunk(b"anih", header) + chunk(b"rate", struct.pack("<I", rate) * count)
    return chunk(b"RIFF", b"ACON" + body + chunk(b"LIST", frames))
