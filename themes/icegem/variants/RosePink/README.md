# IceGem 4.7 · 玫瑰粉 · 粉色尖晶石

完整解压后双击 `Install.cmd` 使用动态版。切换到 **IceGem RosePink Static (multi)** 可使用静态版。各配色可在鼠标属性的「指针」页切换。更新时从新目录重新安装。

- `Install.cmd -Mode Static` 安装静态版。
- `Install.cmd -Action Restore` 恢复首次安装前的指针。
- `Install.cmd -Action Uninstall` 恢复指针并移除共同管理的全部配色。
- `Check-Link.cmd` 检查正在使用的链接指针。

资源和备份分别位于当前用户的 `%LocalAppData%\IceGem-Managed` 和 `%LocalAppData%\IceGem-Backups`。32、48、64 代表资源分辨率。竖排文本由应用选择。

运行 `python tools/build.py` 可从完整源码重建本色资源，需要 Pillow、CairoSVG 及 Cairo。
