# Pointer

为 Windows 和 Linux 换一套鼠标指针。喜欢通透的宝石，可以试试 **IceGem**。想让猫爪跟着鼠标走，可以在 Linux 上试试 **Cat Paw**。

| 主题 | Windows | Linux |
| --- | --- | --- |
| Crystal · 切面晶石 | [下载五色动态与静态指针（ZIP）](themes/crystal/dist/Crystal-Windows.zip?raw=true) | — |
| Lustre · 斜切彩宝 | [下载动态指针（ZIP）](themes/lustre/dist/Lustre-Windows.zip?raw=true) | — |
| IceGem · 五色冰晶 | [下载 4.7（ZIP）](themes/icegem/dist/IceGem-4.7-Color-Collection.zip?raw=true) | [下载 4.4（TAR.GZ）](themes/icegem/dist/IceGem-4.4-Linux.tar.gz?raw=true) |
| Cat Paw · 猫爪 | 暂未提供 | [下载 0.5.1（TAR.GZ）](themes/cat-paw/dist/CatPaw-0.5.1-Linux.tar.gz?raw=true) |

## Lustre · 斜切彩宝

六款宝石随光线轻轻转动，左上角的尖端始终指向点击位置。移到链接上时，尖端旁会展开三片小晶体。等待时，三枚菱形宝石依次升起。每套包含 17 种 Windows 动态指针，支持 32、48 和 64 像素。

![红宝石、黄钻、祖母绿、帕拉伊巴碧玺、蓝宝石和紫水晶的动态切面](themes/lustre/preview/Lustre.webp)

[下载 Windows 版](themes/lustre/dist/Lustre-Windows.zip?raw=true) · [17 种状态动图](themes/lustre/preview/Indicators.webp) · [六款全套对照](themes/lustre/preview/States.png) · [灰度和原尺寸对照](themes/lustre/preview/Materials.png) · [动态 SVG 源文件](themes/lustre/dist/Lustre-SVG.zip?raw=true)

完整解压 ZIP，双击 `Install.cmd`。在弹出的「鼠标属性 → 指针 → 方案」中选择喜欢的 Lustre 宝石，点击「应用」。

## IceGem · 五色冰晶

Windows 4.7 为五种宝石加了更细的刻面。转动时，彩光沿棱线闪现。等待时，三颗小宝石轮流亮起。后台运行时，三枚晶体从主指针分离，环绕后再合拢。

![IceGem 五种宝石的放大图和 32、48、64 像素实帧](themes/icegem/preview/gemstones-4.7.png)

[五色火彩](themes/icegem/preview/gemstones-4.7.webp) · [等待动图](themes/icegem/preview/busy-4.7.webp) · [后台运行动图](themes/icegem/preview/working-4.7.webp) · [全部 18 种状态](themes/icegem/preview/states-4.7.png)

### Windows

1. 完整解压 ZIP，打开 `IceGem-Colors-Preview.html` 预览五种配色。
2. 双击喜欢的颜色对应的安装文件。例如，海蓝宝选 `Install-IceBlue.cmd`，祖母绿选 `Install-Mint.cmd`。
3. 默认启用动态版。打开 **鼠标属性 → 指针 → 方案**，可切换已安装的颜色或选择静态版。

[查看全部配色的安装文件、恢复与卸载方法](themes/icegem/)

### Linux

解压后，在 `IceGem-Linux` 文件夹中打开终端，运行以下命令即可启用 32 像素的冰蓝动态版。

```bash
bash Install.sh
```

[更换颜色、尺寸或切换到静态版](themes/icegem/linux/)

## Cat Paw · 猫爪

暖白小猫搭配粉色或咖啡色肉垫。可以只换系统指针，也可以在支持合成的 X11 桌面上开启猫爪跟随和点击动画。

![Cat Paw 在 Linux 上的忙碌动画](themes/cat-paw/preview/Cat%20Paw%20Linux%20Animation.gif)

解压 Linux 安装包，在解压目录中打开终端。只安装粉色指针时运行以下命令，Wayland 用户也可以用这种方式。

```bash
bash Install.sh --color pink --size 32 --theme-only
```

把 `pink` 换成 `coffee` 即可选择咖啡色。在 X11 下，去掉 `--theme-only` 会同时开启猫爪跟随、点击动画和登录自启动。

[查看全部指针样式](themes/cat-paw/preview/Cat%20Paw%20Linux%20Roles.png) · [恢复原指针或卸载](themes/cat-paw/linux/)

## Crystal · 切面晶石

Crystal 1.4 的主石绕尖端轻轻摆动，回正后稍作停留。高光沿圆润的外缘滑过，正反两面的刻面在细亮的腰线处对称相接。指向链接时，三枚晶片在尖端展开。选择文字时，宝石悬在细晶柱上方，反光随它的摆动掠过托口和八角底座。

![Crystal 的 17 种 Windows 动态指针](themes/crystal/preview/Components.webp)

[下载五色安装包](themes/crystal/dist/Crystal-Windows.zip?raw=true) · [对照五色与 17 种状态](themes/crystal/preview/States.png) · [查看宝石切面与火彩](themes/crystal/preview/gemstones.webp) · [单独选取指针](themes/crystal/)

完整解压 ZIP，打开 `Crystal`，双击 `Install.cmd`。在「鼠标属性 → 指针 → 方案」里选择 Crystal 配色，点击「应用」。`Animated` 为动态版，`Static` 为静态版。
