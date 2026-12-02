# WolkaraForever 国服指南（iPad 和 iPhone）

[English](README.md) · [完整文档索引](docs/README.md) · [实测记录](COMPATIBILITY.md)

本仓库是 [icechriszen/wolkaraforever](https://github.com/icechriszen/wolkaraforever)，
默认上游为 [jklock/wolkaraforever](https://github.com/jklock/wolkaraforever)。
简体中文启动器与国服正式服账号切换功能随源码提交 `043aeba` 提供。合并进度见 [PR #4](https://github.com/icechriszen/wolkaraforever/pull/4)。

## 已验证范围

**iPad 正式服（2026-11-30）**：iPad Pro 12.9 英寸（第六代）、iPadOS 27.3、Developer service。覆盖安装后，首页自动显示简体中文，识别出国服正式服 12.1.5.70961，显示“可以开始游戏”。安装前后核对了 1,947 个游戏文件（含 126 个 CASC 归档），路径、大小和修改时间一致。此次验收到启动器就绪。

**iPhone Forever（2026-11-23）**：使用 iPhone 17、iOS 27.2.1、付费开发者的 Developer service
模式和国服 Forever 1.60.1.71037，已完成人工操作验证：

- 国服与简体中文客户端、应用内网页登录、复用有效的网站会话及自动启动。
- 角色选择、图形设置及进入世界；包含跨库分配、地址映射和事件监控修复。
- 中文 WolkaraRoue 标准布局、快捷按钮、聊天关闭、技能位添加和轮盘手势。
- 触屏摇杆与轮盘避让，以及 USB GameSir-X5 Lite 摇杆和按键。
- 启动时有外置手柄便隐藏触屏插件和底部工具栏，拔下后下次启动恢复。
- 中文聊天进入输入框、发送一次、收到本人消息回显并显示。

尚未完成规定的两台模拟器验证、TW 客户端对照或长时间稳定性测试。
其他设备、系统、账号或客户端版本不能直接套用上述结论，详见[兼容性记录](COMPATIBILITY.md)。

## 安装与更新

需要 Apple 芯片 Mac、Xcode 及命令行工具、XcodeGen、Python 3、已生效的付费
Apple Developer 团队，以及开启开发者模式并信任 Mac 的 iPhone / iPad。
Forever 建议预留约 70 GB。国服正式服占用更大：上述 iPad 上仅 126 个数据归档就约占 124.9 GiB，还需为其他游戏文件和更新留出空间。源码和构建可以放在外置 SSD 上。

```sh
git clone https://github.com/icechriszen/wolkaraforever.git
cd wolkaraforever
cp local.env.example local.env
```

如需安装本指南中的简中版本，在 PR #4 合入前，先在源码目录执行 `git switch cn-retail-web-login`；合入后使用包含 `043aeba` 对应改动的 `main`。

先编辑私有 `local.env`：填写自己的开发者团队、唯一 Bundle ID 和 Keychain group，
保留 `TOLKARA_MODE=developer-service`。随后运行：

```sh
wolkaraforever/tools/install_prerequisites.sh --check
wolkaraforever/tools/device_variables.sh --write
wolkaraforever/tools/preflight.sh
wolkaraforever/tools/install.sh
```

Xcode 应显示已生效的付费团队；仅有 **Personal Team** 不是本指南的配置。
安装与登记时保持手机解锁并通过 USB 连接。本地开发者服务 VPN 是应用连接设备
开发者服务的通道；当前实现只路由本地服务地址，不设置外部服务器、默认互联网路由或 DNS。

以后更新：正常退出游戏、等待保存，再从后台关闭 Wolkara。在源码目录执行
`git pull --ff-only` 和同一个 `install.sh`。保持原签名团队、Bundle ID、Keychain group
和 `local.env`，不要卸载应用。工具检测到游戏运行或更新写入时会拒绝覆盖，先退出再重试。
应用与插件分别更新，插件步骤见下文。

## 启动器界面语言

在 iPad 或 iPhone 首页的 **Game Settings Manager → App language** 选择 **简体中文**，菜单会立即切换。中文界面中的入口是 **游戏设置 → 应用语言**。选择 **跟随系统** 后，设备首选语言为简体中文时会自动使用中文界面。

如果只想更改启动器，首次切换时选择 **保留当前游戏语言**。这样无需重新下载游戏，现有客户端、战网账号和插件配置会保留。

## 国服下载与网页登录

1. 在首页 **游戏设置 → 游戏版本** 选 **正式服**（Retail）或 **Forever**。再到 **地区与语言**，分别选择 **中国大陆** 和 **简体中文**。已导入国服正式服客户端时，先核对首页显示 **正式服**、**CN 简体中文** 和已安装版本。校验通过后会显示 **进入游戏**。
2. 打开 **游戏设置 → 战网登录 → 启用网页登录**。回到首页点 **进入游戏**，在应用内的战网页面完成登录和验证。网页登录状态有效时，下次启动可以复用会话，每次启动仍会取得新的单次凭据。
3. **换账号**：当游戏已就绪且网页登录已开启时，点 **游戏设置 → 战网登录 → 切换账号**，在随后打开的战网页面登录另一个账号。这会清除内置网页会话、待用启动凭据及本机通过此功能保存的游戏密码。已下载的客户端、游戏设置和插件会保留。

如果应用内网页无法完成登录，点 **改用 Safari 登录…**。登录后若 Safari 提示无法打开 `localhost`，复制地址栏中的完整最终地址，回到 Wolkara 的遮蔽输入框粘贴并点 **继续**。该地址含一次性登录凭据，请只粘贴到应用内。Safari 的登录状态独立；**清除登录数据** 作用于 Wolkara 保存的会话和凭据。

一个应用内的游戏目录不按区域隔离。现有国服客户端不要直接切成台服做对照；
TW / `zhTW` 已实现选项，但完整对照需另一个独立安装和对应账号资格。

## 插件、标准布局与手柄

退出游戏后，在首页 **插件管理 → 安装插件（CurseForge 或直接导入）→ 我的插件** 找到 **WolkaraRoue（内置）**，点 **更新**（首次使用点 **安装**），确认版本为 **1.0.5-cn.7**。
应用升级不会自动替换已安装插件；内置包更新不会覆盖账号的 SavedVariables。

| 需要调整的内容 | 操作 |
| --- | --- |
| 默认技能轮盘布局 | `/mobile` → General / 常规 → Layout / 布局 → **Standard** |
| 插件中文 | Language 选简体中文，或在 zhCN 客户端选 Follow game；保存并关闭设置 |
| 顶部快捷按钮 | `/mobile` → 技能轮盘 → 快捷按钮 → 开启 |
| 移动摇杆没有显示 | 展开底部工具栏，点手柄图标；轮盘负责技能，移动由原生摇杆提供 |
| 外置手柄按键失效 | 在启动器 **界面管理** 检查 **手柄界面**；此开关与触屏显示切换分开 |
| 左轮加号点不到 | 检查聊天栏是否覆盖轮盘；用 `/mobile edit` 移开后完成编辑 |

启动器界面模式和插件的 **Standard / Duo** 是不同设置；标准轮盘不需要改成 Duo。
启动前接好手柄，应用关闭本轮 WolkaraRoue 自动加载及底部触屏工具栏。
正常退出、拔下手柄后再启动，两者恢复，中文、技能和原布局保留。
运行中插拔不会立即改变本轮模式。

固定紧凑摇杆的位置会在点 **进入游戏** 时同步给标准轮盘用于避让。
改动摇杆位置后需重新启动游戏；浮动摇杆和 Duo 不属于此次标准布局验证范围。

## 恢复默认设置

- 原生摇杆与工具栏：底部工具栏 → 齿轮 → **恢复默认设置** → **完成**。
- 只调整插件位置：`/mobile edit`，移动后完成；也可用插件的 **Reset positions**。
- 插件默认配置：`/mobile reset`，然后按需 `/reload`。普通轮盘和自由按钮技能保留，
  其他插件设置恢复默认。zhCN 客户端默认跟随游戏，中文包仍在。
- 启动器 **界面管理 → 恢复魔兽世界默认界面设置** 针对游戏图形与显示配置，不是插件恢复按钮。

升级不需要重置布局。游戏分辨率通过官方图形选项调整；上述触控修复不会强行替换分辨率。

## 聊天与故障信息

标准布局使用底部键盘；“轻点输入”属于 Duo 聊天按钮。已验证发送方式为 **Classic direct**。
中文输入修复位于应用运行层，单独更新 Lua 插件不能获得这项修复。

`/mobile error` 显示插件记录的 Lua 错误；“没有错误”不代表消息已发送。
`/mobile chatdiag` 显示入口、文字、回车、发送调用、本人回显和显示处理计数。
发送调用不等于已收到回显。cn.7 只保存有限计数、长度和状态，不记录聊天正文。
诊断时复现一次、正常退出保存，先不要重开，下一次加载会重置记录。

在[本 fork 的 Issues](https://github.com/icechriszen/wolkaraforever/issues)提供版本、
设备与系统、执行模式、复现步骤和现象，日志步骤见[帮助说明](docs/SENDING_LOGS.md)。
不要公开密码、票据、完整回调地址、账号文件路径、设备标识、签名或配对文件。

本项目不包含游戏客户端、账号或签名材料。来源与许可见 [NOTICE](NOTICE.md) 和 [CONTRIBUTORS](CONTRIBUTORS.md)。
