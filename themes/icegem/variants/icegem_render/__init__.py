import base64
import io
import json
import math
import re
import struct
from functools import lru_cache
from pathlib import Path

import cairosvg
from PIL import Image, ImageDraw, ImageFont

from .gemstones import STONES, coords, mix, stone_svg

VERSION = "4.6"
SIZES = (32, 48, 64)
# 每个角色分别定义 ANI 的 1/60 秒帧时长；静止停留帧避免反复扫光。
ANIMATIONS = {
    # 不可用状态固定尖端、尾部下垂：125 帧 / 5 秒，累计取整保持时长精确。
    "unavailable": tuple(round((i + 1) * 300 / 125) - round(i * 300 / 125) for i in range(125)),
    "normal": (1,) * 96 + (96,),
    # 三晶分离循环共 160 帧 / 6.4 秒，累计 jiffy 取整避免周期漂移。
    "working": tuple(round((i + 1) * 384 / 160) - round(i * 384 / 160) for i in range(160)),
    "busy": (2,) * 36,
    "link": (1,) * 96 + (24,),
    "help": (1,) * 144,
    "location": (1,) * 144,
    "person": (1,) * 144,
    # 展台文本动画为 75 帧 / 3 秒；累计取整到 ANI jiffy，帧误差不累积。
    **{
        name: tuple(round((i + 1) * 180 / 75) - round(i * 180 / 75) for i in range(75))
        for name in ("text", "vertical-text")
    },
    **{name: (3,) * 36 for name in ("move", "resize-ew", "resize-ns", "resize-nwse", "resize-nesw")},
}
# 每种系统动作使用独立的固定摆转幅度；方向型光标幅度更小，避免削弱功能辨识。
ROTATION_AMPLITUDES = {
    "normal": 6,
    "working": 8,
    "link": 14,
    "help": 9,
    "location": 10,
    "person": 10,
    "move": 8,
    "resize-ew": 4,
    "resize-ns": 4,
    "resize-nwse": 4,
    "resize-nesw": 4,
}
NAMES = [
    ("normal", "正常选择", "Arrow"),
    ("working", "后台忙碌", "AppStarting"),
    ("busy", "忙碌 / 等待", "Wait"),
    ("help", "帮助选择", "Help"),
    ("link", "链接选择", "Hand"),
    ("unavailable", "不可用", "No"),
    ("text", "文本选择", "IBeam"),
    ("vertical-text", "竖排文本选择", ""),
    ("precision", "精准选择", "Crosshair"),
    ("resize-nwse", "对角调整 ↖↘", "SizeNWSE"),
    ("resize-nesw", "对角调整 ↗↙", "SizeNESW"),
    ("resize-ew", "水平调整", "SizeWE"),
    ("resize-ns", "垂直调整", "SizeNS"),
    ("move", "移动", "SizeAll"),
    ("alternate", "替代选择", "UpArrow"),
    ("handwriting", "手写", "NWPen"),
    ("location", "位置选择", "Pin"),
    ("person", "人员选择", "Person"),
]
OUTLINE = "#334f7b"
LIGHT = "#edfaff"
MID = "#70bce7"


def motion_phase(name, frame):
    """统一摆动与自转时钟；带停留动作使用两端速度、加速度归零的五次缓动。"""
    rates = ANIMATIONS.get(name, (1,))
    index = frame % len(rates)
    if name in ("normal", "link"):
        if index == len(rates) - 1:
            return 0.0
        progress = index / (len(rates) - 1)
        return progress**3 * (10 - 15 * progress + 6 * progress**2)
    return index / len(rates)


@lru_cache(maxsize=512)
def raster(document, size):
    """缓存相同 SVG 的超采样结果，供单尺寸及多尺寸光标共用；调用者不得修改图像。"""
    return (
        Image.open(
            io.BytesIO(
                cairosvg.svg2png(bytestring=document.encode(), output_width=size * 4, output_height=size * 4)
            )
        )
        .convert("RGBA")
        .resize((size, size), Image.Resampling.LANCZOS)
    )


def hotspot(name, size):
    x, y = (
        (6, 3)
        if name in ("normal", "working", "help", "link", "unavailable", "alternate", "location", "person")
        else ((7, 26) if name == "handwriting" else (16, 16))
    )
    return round(x * size / 32), round(y * size / 32)


def chunk(tag, data):
    return tag + struct.pack("<I", len(data)) + data + (b"\0" if len(data) % 2 else b"")


def ease(value):
    value = max(0, min(1, value))
    return value * value * (3 - 2 * value)


class Renderer:
    def __init__(self, root: Path):
        self.root = root
        self.stone = STONES[root.name]

    def text_pedestal_svg(self, frame, vertical=False):
        """以固定六角晶台和棱柱承托浮动晶石，上端叠加纵轴自转与中心倾摆。"""
        # 每轮 75 帧、3 秒；归一化索引保证跨周期首帧完全一致。
        frame %= len(ANIMATIONS["text"])
        phase = frame / len(ANIMATIONS["text"]) * math.tau
        # 平滑周期运动只作用于上端；中心热点所在支撑柱与底座始终固定。
        lift = -0.7 * math.sin(phase)
        tilt = 7 * math.sin(phase + 0.6)
        # 同一组透色材质用于台面、倒角与棱柱；各切面的明暗随朝向而非宽幅白带变化。
        stand = self.theme_svg("""<defs>
          <linearGradient id="ice" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#e7fbff" stop-opacity=".82"/><stop offset=".45" stop-color="#a6d9ef" stop-opacity=".38"/><stop offset="1" stop-color="#6395cd" stop-opacity=".64"/></linearGradient>
          <linearGradient id="lilac" x1="0" y1="1" x2="1" y2="0"><stop stop-color="#6878b6" stop-opacity=".7"/><stop offset=".55" stop-color="#bbc7ed" stop-opacity=".32"/><stop offset="1" stop-color="#e7eaff" stop-opacity=".72"/></linearGradient>
          <linearGradient id="refract" x1="0" y1="0" x2="1" y2=".8"><stop stop-color="#7bb9e1" stop-opacity=".16"/><stop offset=".48" stop-color="#ecffff" stop-opacity=".82"/><stop offset=".53" stop-color="#9cd2e9" stop-opacity=".27"/><stop offset="1" stop-color="#a1a5e0" stop-opacity=".48"/></linearGradient>
          <!-- 固定左上光源：各表面独立明暗，底缘压暗，柱身使用连续色阶表现透光深度。 -->
          <linearGradient id="tableLight" x1="0" y1="0" x2=".8" y2="1"><stop stop-color="#ecffff" stop-opacity=".9"/><stop offset=".58" stop-color="#b6e0f4" stop-opacity=".62"/><stop offset="1" stop-color="#86a7d1" stop-opacity=".65"/></linearGradient>
          <linearGradient id="frontLight" x1="0" y1="0" x2=".25" y2="1"><stop stop-color="#d7f7ff" stop-opacity=".88"/><stop offset=".3" stop-color="#94c4e5" stop-opacity=".66"/><stop offset="1" stop-color="#496d9e" stop-opacity=".78"/></linearGradient>
          <linearGradient id="rightShade" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#84a9d5" stop-opacity=".7"/><stop offset=".65" stop-color="#46689b" stop-opacity=".8"/><stop offset="1" stop-color="#797bb7" stop-opacity=".66"/></linearGradient>
          <linearGradient id="columnLight" x1="0" y1="0" x2=".8" y2="1"><stop stop-color="#d2f5ff" stop-opacity=".84"/><stop offset=".3" stop-color="#8bbbe0" stop-opacity=".5"/><stop offset=".62" stop-color="#e4faff" stop-opacity=".9"/><stop offset="1" stop-color="#88a9d4" stop-opacity=".72"/></linearGradient>
          <linearGradient id="columnShade" x1="0" y1="0" x2=".7" y2="1"><stop stop-color="#5378a8" stop-opacity=".78"/><stop offset=".45" stop-color="#a3b8e0" stop-opacity=".5"/><stop offset="1" stop-color="#4b699c" stop-opacity=".8"/></linearGradient>
          </defs>
          <!-- 仅保留外壳与互不重叠的表面切面，去掉内部骨架和交叉光带产生的杂质重影。 -->
          <!-- 底座在上版基础上再缩小 15%，累计为原尺寸的 72.25%，固定柱脚连接点。 -->
          <g transform="translate(16 25) scale(.7225) translate(-16 -25)">
          <path d="M10 25 L13 23.8 L19 23.8 L22 25 L22 27.1 L19.4 28.5 L12.6 28.5 L10 27.1 Z" fill="#aed9ed" fill-opacity=".25"/>
          <!-- 台面仅通过大块透色切面表现折射，不叠加柱脚或内部零件形状。 -->
          <path d="M10 25 L13 23.8 L15.6 25.6 L13 26.4 Z" fill="url(#tableLight)"/>
          <path d="M13 23.8 L19 23.8 L15.6 25.6 Z" fill="#d8f6ff" fill-opacity=".68"/>
          <path d="M19 23.8 L22 25 L19 26.4 L15.6 25.6 Z" fill="url(#lilac)"/>
          <path d="M13 26.4 L15.6 25.6 L19 26.4 Z" fill="#82b6da" fill-opacity=".6"/>
          <path d="M10 25 L13 26.4 L12.6 28.5 L10 27.1 Z" fill="url(#frontLight)"/>
          <path d="M13 26.4 L19 26.4 L16.8 27.45 L12.6 28.5 Z" fill="url(#frontLight)"/>
          <path d="M19 26.4 L19.4 28.5 L12.6 28.5 L16.8 27.45 Z" fill="url(#rightShade)"/>
          <path d="M19 26.4 L22 25 L22 27.1 L19.4 28.5 Z" fill="url(#rightShade)"/>
          <path d="M10 25 L13 23.8 L19 23.8 L22 25 L22 27.1 L19.4 28.5 L12.6 28.5 L10 27.1 Z" fill="none" stroke="#476d99" stroke-opacity=".72" stroke-width=".25"/>
          <path d="M10.2 25 L13.1 23.95 L18.8 23.95 M10.15 25.1 L13 26.4 L19 26.4 L21.85 25.1 M12.8 28.25 L19.3 28.25" fill="none" stroke="#efffff" stroke-opacity=".87" stroke-width=".2"/>
          <path d="M13 26.4 L12.6 28.3 M19 26.4 L19.4 28.3" fill="none" stroke="#b4d9f6" stroke-width=".16"/>
          <!-- 柱体直接连接台面，连续纵向切面代替内部三角碎片与独立底脚。 -->
          </g>
          <path d="M15.05 14.5 L16 14.1 L16.95 14.5 L17.1 24.4 L16 25 L14.9 24.4 Z" fill="#b0ddef" fill-opacity=".35"/>
          <path d="M15.05 14.5 L15.5 14.75 L15.65 24.65 L14.9 24.4 Z" fill="#648bb9" fill-opacity=".7"/>
          <path d="M15.5 14.75 L16 14.1 L16 25 L15.65 24.65 Z" fill="url(#columnLight)"/>
          <path d="M16 14.1 L16.95 14.5 L16.45 24.7 L16 25 Z" fill="url(#columnShade)"/>
          <path d="M16.95 14.5 L17.1 24.4 L16.45 24.7 Z" fill="#5679ad" fill-opacity=".62"/>
          <path d="M15.05 14.5 L16 14.1 L16.95 14.5 L17.1 24.4 L16 25 L14.9 24.4 Z" fill="none" stroke="#6383ac" stroke-opacity=".68" stroke-width=".19"/>
          <path d="M15.12 14.7 L14.99 24.2 M15.55 14.9 L15.68 24.5" fill="none" stroke="#f0ffff" stroke-opacity=".9" stroke-width=".14"/>
          <!-- 柱顶承托台与底座共享透明斜面，保持材料连续。 -->
          <path d="M13.9 14.2 L16 13.55 L18.1 14.2 L17.6 15.05 L16 15.5 L14.4 15.05 Z" fill="url(#lilac)" stroke="#6383ab" stroke-width=".2"/>
          <path d="M13.9 14.2 L16 13.55 L16.25 14.6 L16 14.9 Z" fill="url(#ice)"/>
          <path d="M16 13.55 L18.1 14.2 L16 14.9 L16.25 14.6 Z" fill="url(#refract)"/>
          <path d="M14.15 14.3 L16 14.9 L17.85 14.3 M14.45 15 L16 15.35" fill="none" stroke="#efffff" stroke-opacity=".8" stroke-width=".16"/>""")
        # 柔和反光仅落在现有表面，以连续透明度变化呼应晶石运动，不添加内部物体或交叉光带。
        reflection = 0.1 + 0.1 * (0.5 + 0.5 * math.sin(phase - 0.4))
        stand += self.theme_svg(f'''<defs>
          <linearGradient id="surfaceReflection" x1="0" y1="0" x2=".8" y2="1"><stop stop-color="#f0ffff" stop-opacity=".8"/><stop offset=".55" stop-color="#c8eeff" stop-opacity=".18"/><stop offset="1" stop-color="#b4c4ef" stop-opacity="0"/></linearGradient>
          </defs><g opacity="{reflection:.4f}">
          <path d="M15.5 14.75 L16 14.1 L16 25 L15.65 24.65 Z" fill="url(#surfaceReflection)"/>
          <path d="M15.55 14.9 L15.68 24.5" fill="none" stroke="#efffff" stroke-width=".22"/>
          <!-- 表面反光与底座共用缩放中心，避免高光越出缩小后的轮廓。 -->
          <g transform="translate(16 25) scale(.7225) translate(-16 -25)">
          <path d="M10 25 L13 23.8 L15.6 25.6 L13 26.4 Z" fill="url(#surfaceReflection)"/>
          <path d="M10.2 25.1 L13 26.4 L18.8 26.4" fill="none" stroke="#efffff" stroke-width=".22"/>
          </g>
          </g>''')
        # 自转复用已认可的主晶石材质，浮动与倾摆围绕晶石中点，不牵动展台。
        transform = (
            f"translate(0 {lift:.4f}) rotate({tilt:.4f} 16 7.4) "
            "translate(16 2.3) rotate(24.624) scale(.39) translate(-6 -3)"
        )
        # 复用主晶石切面，移除主指针外晕及整体摆动，并隔离渐变标识。
        ops = [
            op
            for op in self.geometry("normal", int(frame * 96 / len(ANIMATIONS["text"])))
            if op[0] not in ("ellipse", "group-start", "group-end")
        ]
        body = re.sub(r"^<svg[^>]*>|</svg>$", "", self.svg(ops))
        body = re.sub(r'id="([^"]+)"', lambda match: f'id="text_{match[1]}"', body)
        body = re.sub(r"url\(#([^)]+)\)", lambda match: f"url(#text_{match[1]})", body)
        top = f'<g transform="{transform}">{body}</g>'
        # 竖排文本围绕固定热点旋转完整展台，材质只换色一次。
        body = f'<g transform="rotate(90 16 16)">{stand}{top}</g>' if vertical else stand + top
        return (
            '<svg xmlns="http://www.w3.org/2000/svg" width="32" height="32" viewBox="0 0 32 32">'
            + body
            + "</svg>"
        )

    def working_crystal_svg(self, frame, transform, prefix, tilt):
        """为小尺寸重绘大块透光切面，以固定左上光源计算转动中的亮面和窄棱反射。"""
        # 保持同源晶石轮廓，减少缩小后会互相干扰的细线；中间台面与深侧面表现厚度。
        turn = math.radians(tilt)
        spin = frame / 96 * math.tau
        ridge = 12.3 + 1.1 * math.sin(spin)
        vertices = [(6, 3), (19, 16.8), (17, 27), (6.7, 19.8), (ridge, 12.8), (15.2, 18.2), (12.4, 21.6)]
        facets = ((0, 1, 5, 4), (0, 4, 6, 3), (4, 5, 6), (1, 2, 5), (5, 2, 6), (3, 6, 2))
        normals = (-1.2, -2.8, -0.7, 0.1, 1.2, 2.5)
        shapes = []
        for index, indices in enumerate(facets):
            # 法线随整体转向及自转偏移，反光保持连续，避免随机闪烁。
            facing = 0.5 + 0.5 * math.cos(turn + normals[index] + 0.35 * math.sin(spin) + 2.35)
            brightness = 0.22 + 0.64 * facing
            base = (45, 88, 151) if index in (3, 4, 5) else (77, 142, 190)
            tint = "#" + "".join(f"{round(c + (245 - c) * brightness):02x}" for c in base)
            points = " ".join(f"{vertices[i][0]},{vertices[i][1]}" for i in indices)
            shapes.append(f'<polygon points="{points}" fill="{tint}"/>')
        # 透射层沿长轴渐变，只覆盖中央台面，保留深色厚度边而不把整颗晶石漂白。
        sheen = 0.18 + 0.38 * max(0, math.cos(turn + 0.3 * math.sin(spin) + 2.1)) ** 6
        material = f'''<defs><linearGradient id="{prefix}_transmit" x1="0" y1="0" x2=".8" y2="1">
          <stop stop-color="#efffff" stop-opacity=".8"/>
          <stop offset=".48" stop-color="#b5e8ff" stop-opacity=".2"/>
          <stop offset="1" stop-color="#748cce" stop-opacity=".5"/>
          </linearGradient></defs>
          {"".join(shapes)}
          <path d="M6 3 L{ridge} 12.8 L15.2 18.2 L12.4 21.6 Z" fill="url(#{prefix}_transmit)"/>
          <path d="M6 3 L19 16.8 L17 27 L6.7 19.8 Z" fill="none" stroke="#426597" stroke-width=".7" stroke-linejoin="round"/>
          <path d="M6.5 4.4 L{ridge} 12.8 L12.4 21.6 L7.1 19.5 M{ridge} 12.8 L15.2 18.2 L18.5 16.8" fill="none" stroke="#eeffff" stroke-opacity=".72" stroke-width=".6"/>
          <path d="M6.8 4.5 L{ridge} 12.8 L15.2 18.2" fill="none" stroke="#f3ffff" stroke-opacity="{sheen}" stroke-width="1.1"/>
          <path d="M15.2 18.2 L17 26.5" stroke="#a0b6ec" stroke-width=".6"/>
          '''
        return f'<g transform="{transform}">{self.theme_svg(material)}</g>'

    def working_split_svg(self, frame):
        """将分离、就位、双圈环绕、回收串成 6.4 秒闭环，保持主指针原有动画。"""
        frame %= len(ANIMATIONS["working"])
        time = frame / 25
        source_frame = round(frame * 2.4) % 96
        ops = self.geometry("working", source_frame, working_base=True)
        boundary = next(i for i, op in enumerate(ops) if op[0] == "ellipse" and op[1] == (25, 11.5, 4.1, 4.1))
        body = re.sub(r"^<svg[^>]*>|</svg>$", "", self.svg(ops[:boundary]))
        # 环绕在三枚全部抵达后才启动，两整圈后停在各自起点，方便原路回收。
        orbit = math.tau * 2 * ease((time - 1.6) / 3.2)
        pieces = []
        for index in range(3):
            departure = 0.12 + index * 0.24
            arrival = ease((time - departure) / 0.92)
            returning = ease((time - 4.85 - (2 - index) * 0.18) / 0.95)
            travel = arrival * (1 - returning)
            if travel < 0.001:
                continue
            angle = -math.pi / 2 + index * math.tau / 3 + orbit
            destination = (25 + 3.35 * math.cos(angle), 11.5 + 3.35 * math.sin(angle))
            # 起点位于主体内部；弧形路径依次向右侧三角阵位展开，不使用拖尾和碎屑。
            start = (12.4 + index * 0.45, 14.3 + index * 1.15)
            control = (19.5, 7.2 + index * 4.2)
            x = (
                (1 - travel) ** 2 * start[0]
                + 2 * (1 - travel) * travel * control[0]
                + travel**2 * destination[0]
            )
            y = (
                (1 - travel) ** 2 * start[1]
                + 2 * (1 - travel) * travel * control[1]
                + travel**2 * destination[1]
            )
            scale = 0.165 * ease(travel / 0.65)
            tilt = 24.624 + math.degrees(angle) * travel
            transform = f"translate({x} {y}) rotate({tilt}) scale({scale}) translate(-11.5 -15)"
            # 小晶石沿用主题配色，以专用的大切面材质保持原尺寸下的清晰度。
            gem = self.working_crystal_svg((source_frame + index * 21) % 96, transform, f"shard{index}", tilt)
            pieces.append(f'<g opacity="{ease(travel / 0.3)}">{gem}</g>')
        document = (
            '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32">' + body + "".join(pieces) + "</svg>"
        )
        return document

    def unavailable_tail_svg(self, frame=0):
        """分离光照与位姿时间轴，使失能下垂和恢复倾角存在自然滞后，禁止符号固定。"""
        time = frame % 125 / 25
        falling = max(0, min(1, (time - 0.3) / 1.3))
        rising = max(0, min(1, (time - 2.4) / 1.5))
        falling = falling**3 * (10 - 15 * falling + 6 * falling**2)
        rising = rising**3 * (10 - 15 * rising + 6 * rising**2)
        level = falling * (1 - rising)
        # 转动滞后于光线：先失去能量再下垂，先蓄光再恢复倾角；五次曲线两端速度归零。
        descent = max(0, min(1, (time - 0.65) / 1.3))
        ascent = max(0, min(1, (time - 2.95) / 1.6))
        descent = descent**3 * (10 - 15 * descent + 6 * descent**2)
        ascent = ascent**3 * (10 - 15 * ascent + 6 * ascent**2)
        drop = descent * (1 - ascent)
        normal = self.geometry("normal", 0)
        symbol_ops = [
            ("ellipse", (25.5, 12, 4.4, 4.4), None, "#ec647f", 1.05),
            ("line", [(22.5, 15), (28.5, 9)], None, "#ec647f", 1.05),
        ]
        body = re.sub(r"^<svg[^>]*>|</svg>$", "", self.svg([op for op in normal if op[0] != "ellipse"]))
        ambient = re.sub(r"^<svg[^>]*>|</svg>$", "", self.svg(symbol_ops))

        def dim_color(match):
            """保留每个切面的相对明暗及主题色，降低亮度和饱和度而非覆盖一层灰板。"""
            rgb = [int(match[0][i : i + 2], 16) for i in (1, 3, 5)]
            luminance = 0.2126 * rgb[0] + 0.7152 * rgb[1] + 0.0722 * rgb[2]
            return "#" + "".join(
                f"{round((0.55 * c + 0.45 * luminance) * 0.54 + offset):02x}"
                for c, offset in zip(rgb, (14, 18, 24))
            )

        dim = re.sub(r"#[0-9a-fA-F]{6}(?![0-9a-fA-F])", dim_color, body)
        dim = re.sub(r'id="([^"]+)"', lambda m: f'id="dim_{m[1]}"', dim)
        dim = re.sub(r"url\(#([^)]+)\)", lambda m: f"url(#dim_{m[1]})", dim)
        # 渐变前沿沿尖端到尾端推进，12px 过渡带避免扫描线或突然整面闪灭。
        edge = -7 + 44 * level
        mask = f'<defs><linearGradient id="fade" gradientUnits="userSpaceOnUse" x1="0" y1="{edge - 6}" x2="0" y2="{edge + 6}"><stop stop-color="white" stop-opacity="0"/><stop offset="1" stop-color="white" stop-opacity="1"/></linearGradient><mask id="energy" maskUnits="userSpaceOnUse" x="0" y="0" width="32" height="32"><rect width="32" height="32" fill="url(#fade)"/></mask></defs>'
        # 阴影沿尾部投影向热点下方移动；尖端固定，不平移主体。
        shadow = self.theme_svg(
            f'<defs><radialGradient id="ground"><stop stop-color="#405f88" stop-opacity="{0.22 + 0.15 * drop}"/><stop offset="1" stop-color="#6b91b5" stop-opacity="0"/></radialGradient></defs><ellipse cx="{13.5 - 7.5 * drop}" cy="30" rx="{6.7 - 2 * drop}" ry="{2.1 - 0.85 * drop}" fill="url(#ground)"/>'
        )
        # 尾端 (17,27) 围绕热点 (6,3) 转至正下方；轻微侧转收窄避免左切面越界。
        angle = math.degrees(math.atan2(11, 24)) * drop
        transform = f"translate(6 3) scale({1 - 0.2 * drop} 1) rotate({angle}) translate(-6 -3)"
        document = (
            '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32">'
            + shadow
            + ambient
            + f'<g transform="{transform}">'
            + dim
            + mask
            + '<g mask="url(#energy)">'
            + body
            + "</g></g></svg>"
        )
        return document

    def geometry(self, name, frame=0, working_base=False):
        """生成固定热点的角色几何，叠加主体纵轴自转、角色摆动及三晶体等待动画。"""
        # 失能文档保留固定热点，静态资源与减少动态预览均使用首帧。
        if name == "unavailable":
            return [("document", self.unavailable_tail_svg(frame), None, None, 0)]
        # working_base 仅供合成时取出原主体，避免嵌套生成三晶文档。
        if name == "working" and not working_base:
            return [("document", self.working_split_svg(frame), None, None, 0)]
        # 展台复用现有 CUR/ANI、Xcursor 和预览导出路径。
        if name in ("text", "vertical-text"):
            return [("document", self.text_pedestal_svg(frame, name == "vertical-text"), None, None, 0)]
        # 帧数跟随角色，所有几何运动均周期化；第零帧也是静态方案的基准。
        rates = ANIMATIONS.get(name, (1,))
        phase = (frame % 96) / 96 if name == "working" and working_base else motion_phase(name, frame)
        level = math.sin(math.pi * phase) ** 2
        rotation = ROTATION_AMPLITUDES.get(name, 0) * math.sin(phase * math.tau)
        ops = []

        def poly(p, c, stroke=OUTLINE, w=0.7):
            ops.append(("poly", p, c, stroke, w))

        def line(p, c=OUTLINE, w=0.85):
            ops.append(("line", p, None, c, w))

        def curve(d, c=OUTLINE, w=1):
            ops.append(("path", d, None, c, w))

        def rotated(cx, cy, angle):
            """创建只包裹晶体本体的旋转分组，使阴影、状态符号与热点保持稳定。"""

            class RotationGroup:
                """在上下文范围内向绘制列表写入成对的 SVG 旋转分组标记。"""

                def __enter__(self):
                    if abs(angle) > 1e-8:
                        ops.append(("group-start", (cx, cy, angle), None, None, 0))

                def __exit__(self, *_):
                    if abs(angle) > 1e-8:
                        ops.append(("group-end", None, None, None, 0))

            return RotationGroup()

        def gem(p, animated=False):
            # On tiny arrowheads the four dominant planes survive downsampling.
            a, b, c, d = p
            q = mix(a, c, 0.57)
            poly(p, "#459edf", None)
            poly([a, b, q], "#d7f8ff", None)
            poly([b, c, q], "#245593", None)
            poly([c, d, q], "#90edff", None)
            poly([d, a, q], "#318bcb", None)
            if self.stone.cut == "step":
                inner = [mix(v, q, 0.35) for v in p]
                poly(inner, "#57b8e2", "#e3fbff", 0.2)
            else:
                poly([q, b, mix(a, b, 0.49)], "#ffffff", None)
                poly([q, d, mix(c, d, 0.6)], "#3c6eb5", None)
            line([a, q, c], "#f7ffff", 0.27)
            line([d, q, b], "#e3fbff", 0.24)
            if animated:
                ops.append(("sweep", p, (a, c, phase, level), None, 0))
            line(p + [a], "#233e79", 0.65)
            inset = [mix(v, q, 0.12) for v in p]
            line([inset[3], inset[0], inset[1]], "#e7fbff", 0.26)

        def orbit(cx, cy, radius, double=False):
            """用匀速旋转的渐亮弧和晶体端点指示忙碌，保持中心与热点不动。"""
            # 按该角色的完整帧数匀速转一周，保持最后一帧到第一帧的角速度。
            angle = 2 * math.pi * phase - math.pi / 2
            ops.append(("ellipse", (cx, cy, radius, radius), None, "#528cdd70", 0.55))
            for offset in (0, math.pi) if double else (0,):
                # 相接的短弧形成由暗到亮的尾迹，避免整圈闪烁。
                for step in range(8):
                    start = angle + offset - math.radians(112 - step * 14)
                    end = start + math.radians(15)
                    arc = (
                        f"M {cx + radius * math.cos(start):.4f} {cy + radius * math.sin(start):.4f} "
                        f"A {radius} {radius} 0 0 1 {cx + radius * math.cos(end):.4f} {cy + radius * math.sin(end):.4f}"
                    )
                    curve(arc, "#233e79" + f"{100 + step * 20:02x}", 1.55)
                    curve(arc, "#9bdcff" + f"{95 + step * 22:02x}", 1.05)
                    curve(arc, "#edfaff" + f"{45 + step * 28:02x}", 0.4)
                # 菱形亮点强调旋转方向，并延续冰晶切面语言。
                x = cx + radius * math.cos(angle + offset)
                y = cy + radius * math.sin(angle + offset)
                tip = 1.05 if double else 0.85
                poly([(x, y - tip), (x + tip, y), (x, y + tip), (x - tip, y)], LIGHT, OUTLINE, 0.45)

        def main():
            p = [(6, 3), (19, 16.8), (17, 27), (6.7, 19.8)]
            # Radial-gradient shadows keep every export deterministic; no unsupported SVG blur.
            ops.append(("ellipse", (13.5, 28.3, 6.7, 2.2), "url(#shadow)", None, 0))
            ops.append(("ellipse", (14.5, 22, 7, 8), "url(#halo)", None, 0))
            with rotated(6, 3, rotation):
                ops.append(("stone", stone_svg(self.stone, p, phase, rotation), None, None, 0))

        def arm(angle, inner=1.25, outer=10, width=2.6):
            def tr(x, y):
                return (
                    16 + x * math.cos(angle) - y * math.sin(angle),
                    16 + x * math.sin(angle) + y * math.cos(angle),
                )

            with rotated(16, 16, rotation):
                gem(
                    [tr(outer, 0), tr(inner + 2.7, width), tr(inner, 0), tr(inner + 2.7, -width)],
                    animated=name in ANIMATIONS and level > 1e-8,
                )

        if name in ["normal", "working", "help", "alternate", "location", "person"]:
            main()
            if name == "working":
                # 小型单弧与主指针分离，后台工作时仍能辨认点击位置。
                orbit(25, 11.5, 4.1)
            if name == "help":
                curve("M 22 10 C 22 6.3 28.8 6.3 28.8 10 C 28.8 12.1 25.4 12.5 25.4 14.7", w=1.12)
                ops.append(("ellipse", (25.4, 17.3, 0.68, 0.68), OUTLINE, None, 0))
            if name == "location":
                poly([(25, 9), (28, 12), (25, 19), (22, 12)], LIGHT)
                poly([(25, 11), (26, 12), (25, 13), (24, 12)], MID, None)
            if name == "person":
                gem([(25, 8), (27, 10), (25, 12), (23, 10)])
                line([(21, 18), (22, 15), (25, 14), (28, 15), (29, 18)], w=1)
        elif name == "link":
            main()
            # Three detached click rays surround the original gem tip; fixed hotspot.
            for ray in [[(1.5, 1.5), (3.2, 2.2)], [(11, 2), (16.5, 2)], [(1.6, 11), (3.3, 6.6)]]:
                line(ray, "#ffffff", 2.8)
                line(ray, "#244780", 1.85)
                # 保留原始射线轮廓；仅提高内部高光，保证静态帧和点击定位不变。
                line(ray, "#91e3ff", 0.72)
                if level > 1e-8:
                    line(ray, "#ffffff" + f"{round(210 * level):02x}", 0.5)
        elif name == "busy":
            # 三颗横向晶体按相位依次放大、上浮并亮起，循环首尾保持连续。
            for index, cx in enumerate((8, 16, 24)):
                # 在每个帧区间的中点采样，避免三次接力交界都生成完全相同的静止帧。
                progress = ((((frame % len(rates)) + 0.5) / len(rates)) * 3 - index) % 3
                if progress < 0.42:
                    pulse = math.sin(math.pi * 0.5 * progress / 0.42) ** 2
                elif progress < 1:
                    pulse = math.cos(math.pi * 0.5 * (progress - 0.42) / 0.58) ** 2
                else:
                    pulse = 0
                scale = 0.78 + 0.34 * pulse
                cy = 16 - 1.1 * pulse
                alpha = round(18 + 58 * pulse)
                ops.append(("ellipse", (cx, cy, 3.8 * scale, 5.8 * scale), f"#9bdcff{alpha:02x}", None, 0))
                gem(
                    [
                        (cx, cy - 5.2 * scale),
                        (cx + 2.8 * scale, cy),
                        (cx, cy + 5.2 * scale),
                        (cx - 2.8 * scale, cy),
                    ]
                )
                poly(
                    [
                        (cx, cy - 4.1 * scale),
                        (cx + 1.7 * scale, cy),
                        (cx, cy + scale),
                        (cx - 1.7 * scale, cy),
                    ],
                    f"#ffffff{round(22 + 150 * pulse):02x}",
                    None,
                )
        elif name in ("precision", "move", "resize-ew", "resize-ns", "resize-nwse", "resize-nesw"):
            angles = {
                "precision": [0, 90, 180, 270],
                "move": [0, 90, 180, 270],
                "resize-ew": [0, 180],
                "resize-ns": [90, 270],
                "resize-nwse": [45, 225],
                "resize-nesw": [135, 315],
            }[name]
            for deg in angles:
                a = math.radians(deg)
                line([(16, 16), (16 + 4 * math.cos(a), 16 + 4 * math.sin(a))], OUTLINE, 0.8)
                arm(a, 1.2, 9 if name == "precision" else 11, 1.8 if name == "precision" else 2.7)
            poly([(15.5, 15.5), (16.5, 15.5), (16.5, 16.5), (15.5, 16.5)], LIGHT, w=0.55)
        elif name == "handwriting":
            gem([(7, 26), (13, 9), (18, 6), (17, 13)])
            line([(7, 26), (9, 23)], OUTLINE, 1)
        return ops

    def render(self, ops, size):
        return raster(self.svg(ops), size)

    def svg(self, ops):
        """All cursor sizes share the same cut and lighting."""
        # Composite documents already include their material colours.
        if ops and ops[0][0] == "document":
            return ops[0][1]
        defs = """<defs>
        <radialGradient id="shadow"><stop stop-color="#578cdb" stop-opacity=".25"/><stop offset=".55" stop-color="#6ca4e2" stop-opacity=".10"/><stop offset="1" stop-color="#8db5ed" stop-opacity="0"/></radialGradient>
        <radialGradient id="halo"><stop stop-color="#bec7ff" stop-opacity=".10"/><stop offset=".6" stop-color="#a7dfff" stop-opacity=".07"/><stop offset="1" stop-color="#d4edff" stop-opacity="0"/></radialGradient>
        </defs>"""
        parts = [
            '<svg xmlns="http://www.w3.org/2000/svg" width="32" height="32" viewBox="0 0 32 32">',
            self.theme_svg(defs),
        ]

        def paint(c, prop):
            if c and c.startswith("#"):
                c = self.theme_svg(c[:7]) + c[7:]
            if c and c.startswith("#") and len(c) == 9:
                return f'{prop}="{c[:7]}" {prop}-opacity="{int(c[7:9], 16) / 255:.4f}"'
            return f'{prop}="{c or "none"}"'

        for idx, (typ, p, f, s, w) in enumerate(ops):
            if typ == "stone":
                parts.append(p)
                continue
            if typ == "group-start":
                cx, cy, angle = p
                parts.append(f'<g transform="rotate({angle:.4f} {cx} {cy})">')
                continue
            if typ == "group-end":
                parts.append("</g>")
                continue
            if typ == "sweep":
                a, c, phase, level = f
                # The reflection follows the long axis.
                start = (a[0] + (c[0] - a[0]) * (phase - 0.25), a[1] + (c[1] - a[1]) * (phase - 0.25))
                end = (a[0] + (c[0] - a[0]) * (phase + 0.25), a[1] + (c[1] - a[1]) * (phase + 0.25))
                parts.append(
                    self.theme_svg(
                        f'<defs><linearGradient id="sweep{idx}" gradientUnits="userSpaceOnUse" x1="{start[0]}" y1="{start[1]}" x2="{end[0]}" y2="{end[1]}"><stop stop-color="#fff" stop-opacity="0"/><stop offset=".3" stop-color="#def9ff" stop-opacity="{0.2 * level}"/><stop offset=".5" stop-color="#fff" stop-opacity="{0.8 * level}"/><stop offset=".7" stop-color="#e7f5ff" stop-opacity="{0.2 * level}"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient></defs><polygon points="{coords(p)}" fill="url(#sweep{idx})"/>'
                    )
                )
                continue
            style = f'{paint(f, "fill")} {paint(s, "stroke")} stroke-width="{w}" stroke-linejoin="round" stroke-linecap="round"'
            if typ == "ellipse":
                x, y, rx, ry = p
                parts.append(f'<ellipse cx="{x}" cy="{y}" rx="{rx}" ry="{ry}" {style}/>')
            elif typ == "path":
                parts.append(f'<path d="{p}" {style}/>')
            else:
                parts.append(f'<{"polygon" if typ == "poly" else "polyline"} points="{coords(p)}" {style}/>')

        return "".join(parts) + "</svg>"

    def theme_svg(self, document):
        def recolor(match):
            value = match[0]
            r, g, b = bytes.fromhex(value[1:])
            if b - r < 3:
                return value
            return self.stone.tint((0.21 * r + 0.72 * g + 0.07 * b) / 255)

        return re.sub(r"#[0-9a-fA-F]{6}(?![0-9a-fA-F])", recolor, document)

    def svg_image(self, ops):
        # Isolate gradient IDs for every frame and state in the HTML preview.
        return (
            '<img alt="cursor" src="data:image/svg+xml;base64,'
            + base64.b64encode(self.svg(ops).encode()).decode()
            + '">'
        )

    def cur(self, name, frame=0, sizes=SIZES):
        entries = []
        data = []
        offset = 6 + 16 * len(sizes)
        document = self.svg(self.geometry(name, frame))
        for n in sizes:
            im = raster(document, n)
            raw = im.tobytes("raw", "BGRA", 0, -1)
            stride = ((n + 31) // 32) * 4
            mask = bytearray(stride * n)
            for yy in range(n):
                for xx in range(n):
                    if im.getpixel((xx, n - 1 - yy))[3] == 0:
                        mask[yy * stride + xx // 8] |= 128 >> (xx % 8)
            dib = (
                struct.pack("<IiiHHIIiiII", 40, n, n * 2, 1, 32, 0, len(raw) + len(mask), 0, 0, 0, 0)
                + raw
                + mask
            )
            hx, hy = hotspot(name, n)
            entries.append(struct.pack("<BBBBHHII", n, n, 0, 0, hx, hy, len(dib), offset))
            data.append(dib)
            offset += len(dib)
        return struct.pack("<HHH", 0, 2, len(sizes)) + b"".join(entries + data)

    def ani(self, name, sizes=SIZES):
        """按角色的实际帧数及变长停留时间编码 ANI，原生文件与预览共享时间表。"""
        rates = ANIMATIONS[name]
        count = len(rates)
        body = (
            b"ACON"
            + chunk(b"anih", struct.pack("<9I", 36, count, count, 0, 0, 32, 1, rates[0], 1))
            + chunk(b"rate", struct.pack(f"<{count}I", *rates))
            + chunk(
                b"LIST", b"fram" + b"".join(chunk(b"icon", self.cur(name, i, sizes)) for i in range(count))
            )
        )
        return b"RIFF" + struct.pack("<I", len(body)) + body

    def build(self, text_only=False, working_only=False, unavailable_only=False):
        """导出资源和同源预览；专项构建只重编码所选 ANI，保留其他角色动画。"""
        for d in ["src/svg", "src/animation", "cursors/multi", "preview", "docs"] + [
            f"cursors/{s}" for s in SIZES
        ]:
            (self.root / d).mkdir(parents=True, exist_ok=True)
        manifest = []
        for name, cn, slot in NAMES:
            (self.root / f"src/svg/icegem-{name}.svg").write_text(
                self.svg(self.geometry(name)), encoding="utf-8", newline="\n"
            )
            (self.root / f"cursors/multi/icegem-{name}.cur").write_bytes(self.cur(name))
            for n in SIZES:
                (self.root / f"cursors/{n}/icegem-{name}.cur").write_bytes(self.cur(name, sizes=(n,)))
                self.render(self.geometry(name), n).save(self.root / f"preview/icegem-{name}-{n}.png")
            manifest.append(
                {
                    "name": name,
                    "label": cn,
                    "slot": slot or None,
                    "hotspots": {str(n): hotspot(name, n) for n in SIZES},
                }
            )
        for name, rates in ANIMATIONS.items():
            print(f"{self.root.name}: {name}", flush=True)
            if text_only and name not in ("text", "vertical-text"):
                continue
            if working_only and name != "working":
                continue
            if unavailable_only and name != "unavailable":
                continue
            (self.root / f"cursors/multi/icegem-{name}.ani").write_bytes(self.ani(name))
            for n in SIZES:
                (self.root / f"cursors/{n}/icegem-{name}.ani").write_bytes(self.ani(name, (n,)))
            for i in range(len(rates)):
                (self.root / f"src/animation/{name}-{i:02}.svg").write_text(
                    self.svg(self.geometry(name, i)), encoding="utf-8", newline="\n"
                )
        (self.root / "manifest.json").write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8", newline="\n"
        )
        sheet = Image.new("RGB", (1200, 700), "#f5f8fc")
        d = ImageDraw.Draw(sheet)
        # Linux 优先使用原预览字体；Windows 等环境缺失时使用 Pillow 内置字体。
        try:
            font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 17)
        except OSError:
            font = ImageFont.load_default(size=17)
        d.text((32, 22), f"ICEGEM {VERSION} / {self.root.name.upper()}", fill="#334f7b", font=font)
        for i, (name, _, _) in enumerate(NAMES):
            x = 30 + (i % 6) * 195
            y = 80 + (i // 6) * 200
            d.rounded_rectangle((x, y, x + 180, y + 185), 12, fill="white")
            sheet.paste(
                self.render(self.geometry(name), 96), (x + 42, y + 10), self.render(self.geometry(name), 96)
            )
            d.text((x + 10, y + 115), name, fill="#334f7b", font=font)
            for j, bg in enumerate(["#ffffff", "#152238", "#b9c5ce"]):
                tile = Image.new("RGBA", (40, 40), bg)
                tile.alpha_composite(self.render(self.geometry(name), 32), (4, 4))
                sheet.paste(tile.convert("RGB"), (x + 10 + j * 54, y + 139))
        sheet.save(self.root / "preview/IceGem-Overview.png")
        # 通过逐帧关键帧时间点表达不同帧率和停留时间，静态模式只显示第一帧。
        cards = []
        styles = []
        for name, cn, slot in NAMES:
            rates = ANIMATIONS.get(name, (1,))
            elapsed = 0
            frames = []
            for i, rate in enumerate(rates):
                start = elapsed / sum(rates) * 100
                end = (elapsed + rate) / sum(rates) * 100
                key = f"{name}-{i}"
                styles.append(
                    f"@keyframes {key}{{0%,100%{{opacity:0}}{start:.8f}%{{opacity:1}}{end:.8f}%{{opacity:0}}}}"
                )
                frames.append(
                    f'<span style="animation:{key} {sum(rates) / 60}s steps(1) infinite">{self.svg_image(self.geometry(name, i))}</span>'
                )
                elapsed += rate
            cards.append(
                '<article><div class="large anim">'
                + "".join(frames)
                + f'</div><h3>{cn}</h3><small>{name} · {slot or "应用专用"}</small><div class="samples">'
                + "".join(
                    f'<div style="background:{bg}">{self.svg_image(self.geometry(name))}</div>'
                    for bg in ["white", "#172638", "#afb9c8"]
                )
                + "</div></article>"
            )
        html = (
            '<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>IceGem {VERSION} 光标预览</title><style>body{margin:40px auto;max-width:1100px;padding:20px;background:#f3f6fa;color:#294261;font:16px system-ui}main{display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:16px}article{padding:22px;background:white;border-radius:16px}h3{font-weight:500}small{color:#6a7c95}.large{height:96px;position:relative}.large img{width:80px;height:80px}.samples{display:flex;gap:8px}.samples img{width:32px;height:32px}.samples div{width:44px;height:44px;display:grid;place-items:center}.anim span{position:absolute;opacity:0}'
            + "".join(styles)
            + "@media(prefers-reduced-motion:reduce){.anim span{animation:none!important}.anim span:first-child{opacity:1}}</style><h1>IceGem {VERSION} · "
            + self.stone.name
            + "</h1><p>晶光随行 / 15 种原生动效 / 文本水晶展台</p><p>后台三晶分离为 25fps / 6.4 秒，不可用下垂为 25fps / 5 秒，其他主体自转为 60fps，三晶体等待为 30fps。此处为原生帧预览；点击与跟随需要单独启动 Companion。</p><main>"
            + "".join(cards)
            + "</main></html>"
        )
        html = html.replace("{VERSION}", VERSION)
        (self.root / "preview/IceGem-Preview.html").write_text(html, encoding="utf-8", newline="\n")


def main(renderer):
    # 专用入口只缩小动画重建范围，静态造型、概览和 HTML 仍由同一渲染器刷新。
    import argparse

    parser = argparse.ArgumentParser(description="IceGem 原生光标构建")
    parser.add_argument("--text-only", action="store_true", help="仅重建文本状态 ANI；其余动画保留现有资源")
    parser.add_argument(
        "--working-only", action="store_true", help="仅重建后台运行 ANI，其他角色保持现有资源"
    )
    parser.add_argument(
        "--unavailable-only", action="store_true", help="仅重建不可用 ANI，其余动画保持现有资源"
    )
    args = parser.parse_args()
    if sum((args.text_only, args.working_only, args.unavailable_only)) > 1:
        parser.error("专项构建选项不能同时使用")
    renderer.build(args.text_only, args.working_only, args.unavailable_only)
