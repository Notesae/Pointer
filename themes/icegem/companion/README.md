# IceGem Companion · Windows

晶光随行交互层：双晶片跟随、链接悬停点亮、按下聚光、释放折射、拖动收束、一次性待机高光。主指针仍由 Windows 绘制，位置和点击热点不变。

## 使用

先安装 IceGem 原生主题，再双击本目录 `Start.cmd`（完整安装包入口为 `Start-Companion.cmd`）。托盘显示与当前配色一致的冰晶图标，暂停时附带暂停标记。右键菜单按运行状态、暂停控制、效果设置及退出分组；跟随与点击使用勾选显示开关，动效强度和五种中文配色放在子菜单中并标出当前选择。程序不自动开机启动，不修改原生光标方案；退出后装饰立即消失。

更新后请先从旧程序的托盘菜单退出，再运行新包的启动入口，避免单实例检查继续保留旧程序。

源码环境下首次启动使用 Windows 自带 .NET Framework 4.x x64 编译器生成程序；发行包已包含 EXE。偏好保存在 `%LOCALAPPDATA%\IceGem-Companion\settings.txt`。

## 效果

晶片在拖动时靠拢，松开后散开。悬停链接时出现折光，单击会在释放位置闪光。拖动结束时只恢复晶片位置。文本、精确定位、缩放、移动和忙碌时会隐藏装饰。关闭系统客户端动画也会隐藏交互层。

## 验证

```powershell
.\Build.ps1
.\IceGem-Companion.exe --self-test
.\IceGem-Companion.exe --smoke-test C:\path\smoke.txt
.\IceGem-Companion.exe --render-preview C:\path\frames
```
