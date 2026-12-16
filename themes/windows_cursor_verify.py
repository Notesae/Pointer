"""Validate each compiled animation, including native decoding in a memory DC."""

import ctypes as ct
import struct
import sys
from ctypes import wintypes as wt
from itertools import combinations
from statistics import correlation

from PIL import Image, ImageChops


def verify_materials(arrows):
    """Catch palette-only variants by comparing light patterns in opaque pixels."""
    for (a, left), (b, right) in combinations(arrows.items(), 2):
        for size, first in left.items():
            second = right[size]
            overlap = ImageChops.darker(first.getchannel("A"), second.getchannel("A"))
            pairs = [
                (x, y)
                for x, y, alpha in zip(
                    first.convert("L").tobytes(),
                    second.convert("L").tobytes(),
                    overlap.tobytes(),
                    strict=True,
                )
                if alpha > 245
            ]
            # The previous recoloured designs scored 0.886–0.986 across sizes.
            if correlation(*zip(*pairs)) >= 0.8:
                raise ValueError(f"{a} and {b} share a light pattern at {size}px")


class IconInfo(ct.Structure):
    _fields_ = [
        ("icon", wt.BOOL),
        ("x", wt.DWORD),
        ("y", wt.DWORD),
        ("mask", wt.HBITMAP),
        ("color", wt.HBITMAP),
    ]


if sys.platform == "win32":
    user = ct.WinDLL("user32", use_last_error=True)
    gdi = ct.WinDLL("gdi32", use_last_error=True)
    set_cursor_scaling = getattr(user, "SetThreadCursorCreationScaling", None)
    CURSOR_CREATION_SCALING_NONE = 1
    user.LoadImageW.argtypes = [
        wt.HINSTANCE,
        wt.LPCWSTR,
        wt.UINT,
        ct.c_int,
        ct.c_int,
        wt.UINT,
    ]
    user.LoadImageW.restype = wt.HANDLE
    user.GetIconInfo.argtypes = [wt.HANDLE, ct.POINTER(IconInfo)]
    user.DrawIconEx.argtypes = [
        wt.HDC,
        ct.c_int,
        ct.c_int,
        wt.HANDLE,
        ct.c_int,
        ct.c_int,
        wt.UINT,
        wt.HBRUSH,
        wt.UINT,
    ]
    user.DestroyCursor.argtypes = [wt.HANDLE]
    gdi.CreateCompatibleDC.argtypes = [wt.HDC]
    gdi.CreateCompatibleDC.restype = wt.HDC
    gdi.CreateDIBSection.argtypes = [
        wt.HDC,
        ct.c_void_p,
        wt.UINT,
        ct.POINTER(ct.c_void_p),
        wt.HANDLE,
        wt.DWORD,
    ]
    gdi.CreateDIBSection.restype = wt.HBITMAP
    gdi.SelectObject.argtypes = [wt.HDC, wt.HANDLE]
    gdi.SelectObject.restype = wt.HANDLE
    gdi.DeleteObject.argtypes = [wt.HANDLE]
    gdi.DeleteDC.argtypes = [wt.HDC]


def checked(result):
    if not result:
        raise ct.WinError(ct.get_last_error())
    return result


def native(path, size, count, hotspot):
    if sys.platform != "win32":
        return
    # Load the requested embedded size even when Windows magnifies the desktop cursor.
    if set_cursor_scaling:
        previous_scaling = checked(set_cursor_scaling(CURSOR_CREATION_SCALING_NONE))
    try:
        cursor = checked(user.LoadImageW(None, str(path), 2, size, size, 0x10))
    finally:
        if set_cursor_scaling:
            set_cursor_scaling(previous_scaling)
    info = IconInfo()
    dc = bitmap = previous = None
    try:
        checked(user.GetIconInfo(cursor, ct.byref(info)))
        if info.icon or (info.x, info.y) != hotspot:
            raise ValueError(f"{path} {size}px native hotspot {(info.x, info.y)} != {hotspot}")
        dc = checked(gdi.CreateCompatibleDC(None))
        pixels = ct.c_void_p()
        header = struct.pack("<IiiHHIIiiII", 40, size, -size, 1, 32, 0, size * size * 4, 0, 0, 0, 0)
        bitmap = checked(gdi.CreateDIBSection(dc, header, 0, ct.byref(pixels), None, 0))
        previous = checked(gdi.SelectObject(dc, bitmap))
        previous_frame = None
        for index in dict.fromkeys((0, count // 2, count - 1)):
            ct.memset(pixels, 0, size * size * 4)
            checked(user.DrawIconEx(dc, 0, 0, cursor, size, size, index, None, 3))
            gdi.GdiFlush()
            raw = ct.string_at(pixels, size * size * 4)
            if raw[4 * (info.y * size + info.x) + 3] < 128 or raw == previous_frame:
                raise ValueError(f"{path} {size}px failed native playback at frame {index}")
            previous_frame = raw
    finally:
        if previous:
            gdi.SelectObject(dc, previous)
        for handle in (bitmap, info.color, info.mask):
            if handle:
                gdi.DeleteObject(handle)
        if dc:
            gdi.DeleteDC(dc)
        user.DestroyCursor(cursor)


def chunks(data):
    offset = 0
    while offset < len(data):
        tag, n = struct.unpack_from("<4sI", data, offset)
        offset += 8
        if offset + n > len(data):
            raise ValueError("Truncated RIFF chunk")
        yield tag, data[offset : offset + n]
        offset += n + (n & 1)


def verify(path, count, rate, sizes, hotspot, preview=None, *, shape_motion=True):
    data = path.read_bytes()
    assert struct.unpack_from("<4sI4s", data) == (b"RIFF", len(data) - 8, b"ACON")
    sections = dict(chunks(data[12:]))
    assert struct.unpack("<9I", sections[b"anih"]) == (
        36,
        count,
        count,
        0,
        0,
        32,
        1,
        rate,
        1,
    )
    assert sections[b"rate"] == struct.pack("<I", rate) * count
    assert sections[b"LIST"][:4] == b"fram"
    frames = list(chunks(sections[b"LIST"][4:]))
    assert len(frames) == count
    samples = {}
    moved = set()
    for i, (tag, cur) in enumerate(frames):
        assert tag == b"icon" and struct.unpack_from("<HHH", cur) == (0, 2, len(sizes))
        end = 6 + 16 * len(sizes)
        for j, size in enumerate(sizes):
            w, h, _, _, x, y, n, start = struct.unpack_from("<BBBBHHII", cur, 6 + j * 16)
            assert w == h == size and start == end and (x, y) == hotspot(path.stem, size)
            assert struct.unpack_from("<IiiHHII", cur, start) == (
                40,
                w,
                h * 2,
                1,
                32,
                0,
                n - 40,
            )
            end = start + n
            split = start + 40 + 4 * w * h
            raw = cur[start + 40 : split]
            alpha = raw[3::4]
            assert alpha[(h - 1 - y) * w + x] >= 128, (path, i, w, x, y)
            assert min(alpha) == 0 and max(alpha) == 255
            mask = Image.frombytes("1", (w, h), cur[split:end], "raw", "1", ((w + 31) // 32) * 4, 1)
            assert mask.convert("L").tobytes() == alpha.translate(bytes([255]) + bytes(255))
            image = Image.frombytes("RGBA", (w, h), raw, "raw", "BGRA", 0, -1)
            if preview is not None and size == 64:
                preview.append(image)
            if i == 0:
                samples[w] = image
            elif size not in moved:
                # A colour sweep alone leaves the alpha silhouette unchanged.
                change = ImageChops.difference(image.getchannel("A"), samples[w].getchannel("A"))
                if not shape_motion and change.getbbox():
                    raise ValueError(f"{path} {size}px silhouette moved on frame {i}")
                if sum(change.tobytes()) >= 255 * 5 * (w / 32) ** 2:
                    moved.add(size)
        assert end == len(cur)
    for size in sizes:
        if shape_motion and size not in moved:
            raise ValueError(f"{path} {size}px has no visible shape motion")
        native(path, size, count, hotspot(path.stem, size))
    return samples
