# IceGem · 冰晶宝石光标

[下载 Windows 4.7 五色安装包](dist/IceGem-4.7-Color-Collection.zip?raw=true) · [五色动图](preview/gemstones-4.7.webp) · [与 4.6 对照](preview/gemstones-4.6-vs-4.7.png) · [Linux 4.4](linux/)

![五种宝石在深浅背景下的放大图和原尺寸指针](preview/gemstones-4.7.png)

## 五种宝石

每种配色都保留了 IceGem 的长菱形。转动时，光点绕着台面的四个角移动，细小的彩光从相邻刻面上依次闪过。静态版使用动画首帧。

| 配色 | 宝石与切面 | Windows 安装入口 |
| --- | --- | --- |
| 冰蓝 | 海蓝宝，清透的水蓝长面和交错斜切 | `Install-IceBlue.cmd` |
| 薄荷绿 | 祖母绿，浓绿的多层阶梯和宽幅反光 | `Install-Mint.cmd` |
| 紫罗兰 | 紫水晶，蓝紫与红紫相间的角状色带 | `Install-Violet.cmd` |
| 玫瑰粉 | 粉色尖晶石，三角刻面和短促白闪 | `Install-RosePink.cmd` |
| 琥珀 | 金色锆石，金橙底色和较强的彩色火彩 | `Install-Amber.cmd` |

造型为小尺寸指针做了简化。颜色和光学特征参考 GIA 的[海蓝宝](https://www.gia.edu/aquamarine)、[祖母绿](https://www.gia.edu/emerald-quality-factor)、[紫水晶](https://www.gia.edu/amethyst-quality-factor)、[尖晶石](https://www.gia.edu/spinel)和[锆石](https://www.gia.edu/zircon)资料。

## 指针状态

等待时，三颗宝石从左到右轮流上浮，星芒随之亮起。后台运行时，三枚晶体从指针分离，在右上方环绕两圈后合拢。[等待动图](preview/busy-4.7.webp) · [后台运行动图](preview/working-4.7.webp)

![海蓝宝的 18 种指针状态与浅色背景下的 32 像素预览](preview/states-4.7.png)

## Windows 安装与恢复

1. 完整解压 ZIP，打开 `IceGem-Colors-Preview.html`。选一颗宝石可以预览 18 种状态。
2. 双击表中对应的安装文件。默认启用动态多分辨率方案。已安装的配色与静态版可以在「鼠标属性 → 指针 → 方案」里切换。
3. 如需跟随晶片、悬停和点击效果，运行 `Start-Companion.cmd`。[Companion 使用说明](companion/)

以海蓝宝为例，在解压目录运行 `Install-IceBlue.cmd -Mode Static` 可直接安装静态版。运行 `Install-IceBlue.cmd -Action Restore` 可恢复首次安装前的设置。`Install-IceBlue.cmd -Action Uninstall` 会恢复设置并卸载共同管理的全部配色。

安装包包含 32、48、64 像素及多分辨率资源。应用自绘指针可能沿用自己的样式。竖排文本供应用单独使用。

## Linux

[下载 Linux 4.4](dist/IceGem-4.4-Linux.tar.gz?raw=true) · [换色、尺寸与恢复说明](linux/)

## 从源码构建

需要 Python 3.10+ 与 Cairo 系统库。在 Windows 仓库根目录运行以下命令。

```powershell
python -m pip install -r themes/icegem/requirements.txt
python themes/icegem/tools/build_all.py
python themes/icegem/tools/test_motion.py
python themes/icegem/tools/preview_gemstones.py
powershell -File themes/icegem/companion/Build.ps1
python themes/icegem/tools/package.py
python themes/icegem/tools/test_package.py
```

## 早期版本

[4.0 原始安装包](dist/IceGem-4.0-Color-Collection.zip?raw=true) 的 **Static** 方案可恢复早期静态外观。使用前从托盘退出 Companion。
