> **0.5.1 更新：安装脚本已集成 X11 猫爪跟随、点击回弹和开机启动。使用与限制见 [Companion](companion/README.md)。**

# Cat Paw / 猫爪动态光标

**Phase 2 · Linux 原生主题已交付，版本 0.5.1。** Pink / Coffee 两色各有动态／静态版，提供六档尺寸、安装／恢复／卸载工具。[下载 Linux 安装包](dist/CatPaw-0.5.1-Linux.tar.gz?raw=true) · [Zorin 安装说明](linux/) · [Linux 实际角色预览](preview/Cat%20Paw%20Linux%20Roles.png)。

已通过原生 Xcursor 加载和隔离安装测试；Zorin 桌面、多屏和 HiDPI 实机验收尚未完成。Windows 尚未实现；X11 Companion 已提供。

一个带小爪印与蝴蝶结铃铛装饰的传统箭头，身后跟着一只独立的暖白猫爪。箭头负责准确定位；猫爪负责姿态与反馈。与 IceGem 完全独立。

![造型与细节审核](preview/Cat%20Paw%20Detail%20Review.png)

![Cat Paw Cursor Theme Preview](preview/Cat%20Paw%20Cursor%20Theme%20Preview.png)

[原尺寸 PNG](preview/Cat%20Paw%20Cursor%20Theme%20Preview.png) · [矢量预览](preview/Cat%20Paw%20Cursor%20Theme%20Preview.svg) · [资源与热点清单](assets/manifest.json)

## Linux 动画预览

下图从发布安装包的真实 Xcursor 帧导出。**Animated 只让 Busy / Working 爪印环旋转；Normal、Link 和点击没有动态反馈。** 独立猫爪跟随与拍击由安装包中的 X11 Companion 提供。PNG 状态表是静态预览。

![Linux 实际忙碌动画](preview/Cat%20Paw%20Linux%20Animation.gif)

## 造型与点击

箭头尖端负责定位。Pink 和 Coffee 两套猫爪都采用暖白毛色、四个趾垫和一个掌垫。小尺寸简化毛发，保留蝴蝶结、铃铛和爪印。[母稿制作记录](assets/masters/ARTWORK.md)

Link 是指向链接时显示的指针。按下和松开鼠标时的拍击由 [X11 Companion](companion/) 播放。

## 构建与检查

需要 Python 3.10+、Node.js 20+ 和 npm。预览中文使用 Noto Sans CJK SC；可用的字体替代会改变排版，系统光标 SVG 本身全部是路径，不需要字体。

```sh
cd themes/cat-paw
npm install
npm run build
# 可选：安装 Pillow 以启用像素边界与热点落点校验
python3 -m pip install Pillow
npm run validate
```
