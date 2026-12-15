"""三枚同材质晶石从主指针分离并环绕：只生成设计预览，不修改正式资源。"""
import math
import re
from functools import lru_cache
from pathlib import Path

import preview_working_45 as preview


def ease(value):
    value = max(0, min(1, value))
    return value * value * (3 - 2 * value)


@lru_cache(maxsize=128)
def proposal(renderer, frame, size):
    """将分离、就位、双圈环绕、回收串成 6.4 秒闭环，保持主指针原有动画。"""
    time = frame / 25
    source_frame = round(frame * 2.4) % 96
    ops = renderer.geometry('working', source_frame, working_base=True)
    boundary = next(i for i, op in enumerate(ops)
                    if op[0] == 'ellipse' and op[1] == (25, 11.5, 4.1, 4.1))
    body = re.sub(r'^<svg[^>]*>|</svg>$', '', renderer.svg(ops[:boundary]))
    # 环绕在三枚全部抵达后才启动，两整圈后停在各自起点，方便原路回收。
    orbit = math.tau * 2 * ease((time - 1.6) / 3.2)
    pieces = []
    for index in range(3):
        departure = .12 + index * .24
        arrival = ease((time - departure) / .92)
        returning = ease((time - 4.85 - (2 - index) * .18) / .95)
        travel = arrival * (1 - returning)
        if travel < .001:
            continue
        angle = -math.pi / 2 + index * math.tau / 3 + orbit
        destination = (25 + 3.35 * math.cos(angle), 11.5 + 3.35 * math.sin(angle))
        # 起点位于主体内部；弧形路径依次向右侧三角阵位展开，不使用拖尾和碎屑。
        start = (12.4 + index * .45, 14.3 + index * 1.15)
        control = (19.5, 7.2 + index * 4.2)
        x = (1-travel)**2 * start[0] + 2*(1-travel)*travel*control[0] + travel**2*destination[0]
        y = (1-travel)**2 * start[1] + 2*(1-travel)*travel*control[1] + travel**2*destination[1]
        scale = .165 * ease(travel / .65)
        tilt = 24.624 + math.degrees(angle) * travel
        transform = f'translate({x} {y}) rotate({tilt}) scale({scale}) translate(-11.5 -15)'
        # 小晶石沿用主题配色，以专用的大切面材质保持原尺寸下的清晰度。
        gem = renderer.core.satellite_svg(renderer.STONE, (source_frame + index * 21) % 96,
                                          transform, f'shard{index}', tilt)
        pieces.append(f'<g opacity="{ease(travel / .3)}">{gem}</g>')
    document = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32">' + body + ''.join(pieces) + '</svg>'
    return renderer.raster(document, size)


if __name__ == '__main__':
    # 复用深浅背景、原尺寸及五色的统一预览画板，不触碰发布脚本和平台构建。
    preview.OUT = Path(__file__).resolve().parents[1] / 'preview/working-4.5-split-material'
    preview.FRAME_COUNT = 160
    preview.proposal = proposal
    preview.main()
