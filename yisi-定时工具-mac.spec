# -*- mode: python ; coding: utf-8 -*-
# macOS 打包配置：只能在 macOS 上跑（CI 用 GitHub Actions 的 macOS 机器，见 .github/workflows/macos.yml），
# 产出 dist/yisi-定时工具.app。用 onedir + BUNDLE：PyInstaller 6 不建议把 onefile 打成 .app。
import re

with open('warningwork.py', encoding='utf-8') as handle:
    APP_VERSION = re.search(r'^APP_VERSION = "([^"]+)"', handle.read(), re.M).group(1)

a = Analysis(
    ['warningwork.py'],
    pathex=[],
    binaries=[],
    # 首次运行时 platform_mac.prepare_config_dir() 从这里补默认配置（等同 Windows 安装程序写入的那几份）
    datas=[('defaults/*.json', 'defaults')],
    hiddenimports=['platform_mac'],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='yisi-定时工具',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
coll = COLLECT(exe, a.binaries, a.datas, strip=False, upx=False, name='yisi-定时工具')
app = BUNDLE(
    coll,
    name='yisi-定时工具.app',
    icon=None,
    bundle_identifier='com.yisi-code.yisi-timer',
    version=APP_VERSION,
    info_plist={
        'CFBundleDisplayName': 'yisi-定时工具',
        'CFBundleShortVersionString': APP_VERSION,
        'CFBundleVersion': APP_VERSION,
        'LSMinimumSystemVersion': '11.0',
        'NSHighResolutionCapable': True,
        # 只在菜单栏常驻，不在程序坞显示图标
        'LSUIElement': True,
        # 关掉 App Nap：后台程序被降频后定时器会延后，提醒就不准时
        'NSAppSleepDisabled': True,
        # 定时关机要让「系统事件」执行关机，首次会弹系统授权框，这句话显示在框里
        'NSAppleEventsUsageDescription': '定时关机需要让「系统事件」执行关机。',
    },
)
