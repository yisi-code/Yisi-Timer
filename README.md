# yisi-定时工具

给 Windows 用的桌面小工具：按分类管理上下班打卡提醒、开机提醒和定时关机。提醒是全屏卡片，
带农历、干支年和生肖；到点弹出来，按 ESC 或点按钮关掉，没理会就隔几秒再弹一次，直到你确认。
macOS（Apple Silicon）版在测试中，差别见下文「macOS 版」。

**下载最新版：<https://github.com/yisi-code/Yisi-Timer/releases/latest>**
（GitHub 慢时可以用 Gitee 镜像：<https://gitee.com/yisi-code/yisi-timer/releases>，仓库名在 Gitee 上显示为「yisi-定时工具」，网址路径是 `yisi-timer`，内容相同）

## 能做什么

| 功能 | 说明 |
|---|---|
| 分类管理 | 提醒按分类分区显示（上下班提醒、开机提醒、定时关机只是建议的分类名，可以自己增删改）。每个分类里「＋ 新增」挑一个预设或自定义，按住卡片可以拖动排序、拖到别的分类就是换分类 |
| 两种触发类别 × 三种时间 | 触发类别分「定时」和「开机」；时间分「每日」「工作日」「自定义（勾星期）」，两边自由组合。定时再加具体时点（如 17:30，多个用逗号隔开）；开机在登录后弹一次 |
| 生效时段 | 每条规则都能限定只在某个时间段内触发（如 08:00–08:40），留空就是全天；支持跨零点。时段外不触发，开机提醒在时段外也不会弹 |
| 全屏提醒 | 深空、晨雾、暮色三套主题，可自定义强调色与字号；卡片显示提醒标题、内容、补充说明、角标、按钮文案，底部是当前日期时间、星期、农历、干支年、生肖（可在设置里逐项开关、改格式） |
| 首页计时 | 首页顶部一条计时区域，每秒刷新，格式跟随「设置 → 时间显示格式」，中英文都支持 |
| 稍后提醒 | 需要时给单条规则开「稍后提醒」，卡片上会多一个「稍后 N 分钟」，间隔按规则单独设置 |
| 定时关机 | 到点先弹全屏提醒，倒计时（每条规则单独设置秒数）结束才真正关机；这期间点「取消关机」就不关，点「立即关机」立刻关 |
| 开机自启 | 一键写启动文件夹快捷方式；有开机/定时规则却没开自启时，首页会提示并给一个「立即开启」按钮 |
| 托盘常驻 | 单击托盘图标打开首页；关窗口是收进托盘，退出在设置里或托盘右键菜单里 |
| 中英切换 | 设置里切换中文 / English，界面文案与提示即时更新（自己填的规则名、内容不翻译） |
| 自动更新 | 启动后与之后每天自动查一次，有新版本弹提示，点「立即更新」即可；也可以在「关于」里「检查更新」。同时问 GitHub 与 Gitee 取最新版本，下载安装包后核对 ECDSA 签名、大小与 SHA256，通过才安装并自动重启 |
| 卸载干净 | 设置页或「应用和功能」里卸载：删配置、日志（含 `%LOCALAPPDATA%` 里的日志副本）、开机自启、桌面快捷方式、注册表登记与整个程序目录，不留残余 |

> 早期版本尝试过「关机前拦截」（拦下系统关机、先弹打卡提醒）。在 Windows 11 上系统不会把关机
> 消息送到后台常驻程序，兜底轮询也赶不上，实测拦不住，所以整块功能已经移除——现在只在你自己
> 配的「定时关机」时关机，而且一定先弹提醒、有倒计时、可以取消。

## 下载与安装

1. 打开 [最新版本](https://github.com/yisi-code/Yisi-Timer/releases/latest)，下载安装包
   （发版里的资产名是 `yisi-timer-<版本>.exe`，因为平台会改写中文文件名；下载后可以随便改名再安装）；
   同一个发版里还有它的 `.sig` 签名清单，程序更新时会自动下载并校验。
2. 双击安装包，选一个安装位置（默认 `%LOCALAPPDATA%\Programs`）。安装程序会在你选的位置下再建一个
   `倚肆工具` 文件夹，程序、配置都放在里面；可选「创建桌面快捷方式」「开机自动启动」。
   选的位置要管理员才能写（如 `C:\Program Files`）时，会请求一次管理员授权，给你的账户这个文件夹的修改权限，之后运行、更新、卸载都不再需要；取消了可以再点「开始安装」。
3. 打开后先在首页「＋ 新建分类」建几个分类，再到分类里「＋ 新增」添加提醒。
4. 配置就在程序目录里：`reminders.json`（规则）、`categories.json`（分类）、`reminder_options.json`
   （显示格式、主题、语言、字号）。升级安装不会覆盖已有配置；想恢复默认就删掉这几个文件。
   「设置 → 文件夹」里列着安装目录、开机启动文件夹和日志副本的位置，点「打开」直接在资源管理器里打开。

也可以静默安装（给批量部署用）：

```powershell
.\安装 yisi-定时工具.exe --silent --dir="D:\Apps"
```

装完是 `D:\Apps\倚肆工具\yisi-定时工具.exe`；无声卸载用 `yisi-定时工具.exe --uninstall --yes`。

## macOS 版（测试中）

目前只打 Apple Silicon（M 系列芯片）的包，需要 macOS 11 或更新。

1. 在发布页下载 `yisi-timer-mac-<版本>.dmg`，打开后把「yisi-定时工具」拖进「应用程序」。
2. 程序没有 Apple 开发者签名，第一次打开会提示无法验证开发者：到「系统设置 → 隐私与安全性」
   最下面点「仍要打开」（较早的系统也可以在「应用程序」里右键程序 →「打开」）。只需一次。
3. 程序常驻在屏幕顶部的菜单栏（不在程序坞里）；点图标出菜单，「打开设置」进首页。

和 Windows 版的差别：

| 项目 | macOS 上的做法 |
|---|---|
| 配置位置 | `~/Library/Application Support/yisi-定时工具/`（提醒、分类、显示设置、关机日志）；设置页「文件夹」里能直接在访达打开 |
| 开机自启 | 写登录启动项 `~/Library/LaunchAgents/com.yisi-code.yisi-timer.plist`，下次登录生效；程序挪了位置会自动更正 |
| 定时关机 | 倒计时结束后让「系统事件」执行关机；第一次会弹系统授权框，要点「好」，否则关不了机。有未保存文档的程序可能会拦下这次关机 |
| 全屏提醒 | 盖在菜单栏、程序坞和别的程序的全屏窗口之上，所有桌面空间都能看到 |
| 合盖睡眠 | 醒着时到点照常提醒；睡眠期间错过的提醒不补弹（和 Windows 一致） |
| 更新 | 能自动检查新版本，但不自动安装：点「前往下载」到发布页下载新的 .dmg，拖进「应用程序」替换即可，配置保留 |
| 卸载 | 设置页「卸载」：删配置、日志与登录启动项，退出后删除程序本身 |

## 从源码构建

需要 Windows 与 Python 3.14（只用标准库 + PyQt5 + zhdate + cryptography，没有其它运行时依赖）。

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install PyQt5 zhdate cryptography pyinstaller
.venv\Scripts\python.exe -m PyInstaller --noconfirm --clean yisi-定时工具.spec
.venv\Scripts\python.exe -m PyInstaller --noconfirm --clean "安装 yisi-定时工具.spec"
```

直接跑源码看效果：`.venv\Scripts\python.exe warningwork.py`；调试时加 `--dry-run` 或环境变量
`WARNINGWORK_DRY_RUN=1`，所有关机动作只写日志、不真执行。

`打包.ps1` 是维护者本机用的脚本（里面是本机的 Python 与密钥路径），不随仓库分发。

macOS 版只能在 macOS 上打包。仓库里的 GitHub Actions（`.github/workflows/macos.yml`）在推
`feat/macos-*` 分支或手动触发时，用 macOS 机器跑自检（`ci/mac_smoke.py`）、打 `.app` 与 `.dmg`，
产物在 Actions 页的 Artifacts 里。自己在 Mac 上打包：

```bash
python3 -m pip install PyQt5 zhdate cryptography pyinstaller
python3 ci/mac_smoke.py source ci-out/source          # 源码自检（关机只写日志）
python3 -m PyInstaller --noconfirm --clean "yisi-定时工具-mac.spec"   # 产出 dist/yisi-定时工具.app
```

## 更新签名

发版时的安装包用 P-256 私钥签一份清单，程序里内置对应公钥，只接受签名、大小与 SHA256 都对得上的包：

```powershell
python -I 发布签名.py keygen <密钥目录>                                 # 首次：生成密钥对
python -I 发布签名.py sign <私钥.pem> "安装 yisi-定时工具.exe" 1.2.0      # 发版：生成 .sig
python -I 发布签名.py verify <公钥.txt> "安装 yisi-定时工具.exe"           # 核对
```

私钥不进仓库（保存在维护者本机的密钥目录里）。清单格式与校验细节见 `发布签名.py` 顶部说明。

发版时把安装包与 `.sig` 一起上传；客户端按**扩展名**挑资产（Windows 挑 `.exe` / `.exe.sig`，
macOS 挑 `.dmg` / `.dmg.sig`），所以资产名用 ASCII 最稳（GitHub 会把中文名改写成 `yisi-.-<版本>.exe`）。

macOS 的 `.dmg` 签名时用 `yisi-定时工具.dmg` 这个名字签（清单里记的文件名），上传时改名为
**`yisi-timer-mac-<版本>.dmg`** 与 `yisi-timer-mac-<版本>.dmg.sig`。名字必须以 `yisi-timer-mac-` 开头：
v1.3.2 及以前的 Windows 客户端会挑「排序后第一个 `.sig`」，写成 `yisi-timer-<版本>-mac.dmg.sig`
会排在 `.exe.sig` 前面，老客户端拿错签名，自动更新就失败了。

## 目录

```text
warningwork.py            主程序：界面、规则调度、提醒窗口、关于与更新
installer.py              安装程序：选目录、写默认配置、建快捷方式、登记卸载信息
yisi-定时工具.spec        主程序打包配置
安装 yisi-定时工具.spec    安装程序打包配置（内嵌主程序与默认配置）
defaults/                 安装时写入的默认配置（空规则、空分类、默认选项）
发布签名.py               发版签名工具（keygen / sign / verify）
platform_mac.py           macOS 的系统交互：配置目录、登录自启、关机、提醒置顶、卸载
yisi-定时工具-mac.spec    macOS 打包配置（.app，含 Info.plist）
ci/mac_smoke.py           macOS 自检（CI 上跑）
.github/workflows/        macOS 构建与自检的 GitHub Actions
```

## 许可

源码公开，但**禁止商业使用**：[PolyForm Noncommercial License 1.0.0](LICENSE.md)。
公司内部或商业场景使用请先联系作者取得授权。

作者：倚肆 · 微信 `m1751250104` · QQ `1751250104` · 邮箱 `xiejing0520@petalmail.com`
