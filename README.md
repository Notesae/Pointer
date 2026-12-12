# Pointer

为 Windows 和 Linux 换一套鼠标指针。喜欢通透的宝石，可以试试 **IceGem**。想让猫爪跟着鼠标走，可以在 Linux 上试试 **Cat Paw**。

| 主题 | Windows | Linux |
| --- | --- | --- |
| IceGem · 五色冰晶 | [下载 4.5（ZIP）](themes/icegem/dist/IceGem-4.5-Color-Collection.zip?raw=true) | [下载 4.4（TAR.GZ）](themes/icegem/dist/IceGem-4.4-Linux.tar.gz?raw=true) |
| Cat Paw · 猫爪 | 暂未提供 | [下载 0.5.1（TAR.GZ）](themes/cat-paw/dist/CatPaw-0.5.1-Linux.tar.gz?raw=true) |

## IceGem · 五色冰晶

指针会轻轻转动，光线随之掠过晶面。忙碌时，三颗小晶体会依次亮起。喜欢静止的指针，可以选择 **Static** 方案。

![IceGem 4.5 冰蓝版的 18 种指针在深浅背景下的效果](themes/icegem/preview/all-components-4.5-tail-drop/icegem-all-components.png)

[查看 4.5 完整动图（20 MB）](themes/icegem/preview/all-components-4.5-tail-drop/icegem-all-components.gif) · [查看后台运行时的环绕动画](themes/icegem/preview/working-4.5-split-material/working-crystal-ring.gif)

### Windows

1. 完整解压 ZIP，打开 `IceGem-Colors-Preview.html` 预览五种配色。
2. 双击喜欢的颜色对应的安装文件。例如，冰蓝选 `Install-IceBlue.cmd`，薄荷绿选 `Install-Mint.cmd`。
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

## Crystal · 切面晶石（预览）

Crystal 采用更饱满的冰蓝宝石造型，目前还在开发中。可以先看看它在[浅色背景](themes/crystal/preview/crystal-motion-prototype.gif)和[深色背景](themes/crystal/preview/crystal-motion-prototype-dark.gif)下的转动效果。
