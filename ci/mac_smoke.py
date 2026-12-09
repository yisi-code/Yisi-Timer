"""macOS 自检，在 GitHub Actions 的 macOS 机器上跑（见 .github/workflows/macos.yml）。

source 模式：用源码核对配置目录、登录启动项、挑更新附件、关机演练、调度步长、提醒窗置顶，并截图。
bundle 模式：启动打好的 .app，核对 Info.plist、默认配置与验签组件已打进包、能起来、到点弹提醒，并截图。

用法：python ci/mac_smoke.py source <输出目录>
      python ci/mac_smoke.py bundle <输出目录> <.app 路径>
任何一项不符都以非零退出。绝不真正关机：关机一律 DRY_RUN，并把 platform_mac.shutdown 换成会报错的桩。
"""
import os
import plistlib
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timedelta

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APP_NAME = "yisi-定时工具"
FAILURES = []


def check(ok, what):
    print(("OK   " if ok else "FAIL ") + what, flush=True)
    if not ok:
        FAILURES.append(what)


def isolated_home():
    """换一个空的 HOME：配置目录、LaunchAgents 都落在这里，不碰机器上已有的东西"""
    home = tempfile.mkdtemp(prefix="yisi-home-")
    os.environ["HOME"] = home
    os.environ["WARNINGWORK_DRY_RUN"] = "1"
    return home


def screencapture(out, name):
    path = os.path.join(out, name)
    result = subprocess.run(["screencapture", "-x", path], capture_output=True, text=True)
    check(result.returncode == 0 and os.path.isfile(path), f"整屏截图 {name}")


def old_pick_asset(assets, want_sig):
    """v1.3.2 及以前客户端挑附件的原样逻辑：已经发到用户手里，改不了"""
    for name in sorted(assets):
        lower = name.lower()
        if lower.endswith(".exe.sig") or lower.endswith(".sig"):
            if want_sig:
                return assets[name]
            continue
        if not want_sig and lower.endswith(".exe"):
            return assets[name]
    return None


def import_app():
    sys.path.insert(0, ROOT)
    import platform_mac
    import warningwork
    return platform_mac, warningwork


# -------------------- 源码自检 --------------------
def run_source(out):
    home = isolated_home()
    from PyQt5.QtCore import Qt
    from PyQt5.QtGui import QFontDatabase
    from PyQt5.QtTest import QTest
    from PyQt5.QtWidgets import QApplication

    pm, w = import_app()
    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling, True)
    QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps, True)
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    w.apply_mac_app_style(app)   # 与 main() 相同
    w.app = app

    def pump(seconds):
        end = time.time() + seconds
        while time.time() < end:
            app.processEvents()
            time.sleep(0.02)

    def grab(widget, name):
        path = os.path.join(out, name)
        check(widget.grab().save(path), f"窗口截图 {name}")

    # 配置目录与默认配置
    folder = pm.config_dir()
    check(folder == os.path.join(home, "Library", "Application Support", APP_NAME)
          and os.path.dirname(w.CONFIG_FILE) == folder, f"配置目录在 Application Support 下：{folder}")
    for name in pm.DEFAULT_FILES:
        with open(os.path.join(ROOT, "defaults", name), "rb") as a, open(os.path.join(folder, name), "rb") as b:
            check(a.read() == b.read(), f"首次运行补上默认配置 {name}")
    rules_path = os.path.join(folder, "reminders.json")
    with open(rules_path, "w", encoding="utf-8") as handle:
        handle.write('[{"keep": 1}]')
    pm.prepare_config_dir()
    with open(rules_path, encoding="utf-8") as handle:
        check(handle.read() == '[{"keep": 1}]', "已有配置不会被默认配置覆盖")
    with open(rules_path, "w", encoding="utf-8") as handle:
        handle.write("[]")
    w.load_options()
    w.load_categories()
    w.load_rules()
    check(w._log_paths() == [os.path.join(folder, "shutdown_guard.log")], "日志只写配置目录里一份")

    # 登录启动项
    plist = pm.launch_agent_path()
    check(not w.is_startup_enabled(), "初始未开自启")
    w.create_shortcut()
    with open(plist, "rb") as handle:
        data = plistlib.load(handle)
    check(w.is_startup_enabled(), "开自启后识别为已开启")
    check(data.get("Label") == pm.LAUNCH_AGENT_LABEL and data.get("RunAtLoad") is True,
          "LaunchAgent 的标签与 RunAtLoad")
    check(data.get("ProgramArguments") == [sys.executable, os.path.join(ROOT, "warningwork.py")],
          f"源码运行时启动命令指向 warningwork.py：{data.get('ProgramArguments')}")
    lint = subprocess.run(["plutil", "-lint", plist], capture_output=True, text=True)
    check(lint.returncode == 0, f"plutil 校验 LaunchAgent：{lint.stdout.strip()}")
    check(w.shortcut_files() == [plist], "卸载清单里的启动项就是这份 plist")
    pm.write_launch_agent(["/usr/bin/open", "/nowhere/old.app"])
    w.refresh_launch_agent()
    check(pm.read_launch_agent_command() == pm.launch_command(w.__file__), "启动项里的路径过期时，启动会自动更正")
    w.delete_shortcut()
    check(not os.path.exists(plist) and not w.is_startup_enabled(), "关自启后启动项已删除")
    names = [name for name, _, _ in w.app_folders()]
    check(names == ["配置目录", "登录启动项"], f"设置页列出的文件夹：{names}")

    # 挑更新附件：新旧客户端都不能拿错
    assets = {"yisi-timer-1.4.0.exe": "exe", "yisi-timer-1.4.0.exe.sig": "exe.sig",
              "yisi-timer-mac-1.4.0.dmg": "dmg", "yisi-timer-mac-1.4.0.dmg.sig": "dmg.sig"}
    check(w._pick_asset(assets, False) == "dmg" and w._pick_asset(assets, True) == "dmg.sig",
          "macOS 客户端挑 .dmg 与 .dmg.sig")
    w.IS_MAC = False
    try:
        check(w._pick_asset(assets, False) == "exe" and w._pick_asset(assets, True) == "exe.sig",
              "新 Windows 客户端挑 .exe 与 .exe.sig")
    finally:
        w.IS_MAC = True
    check(old_pick_asset(assets, False) == "exe" and old_pick_asset(assets, True) == "exe.sig",
          "已发出的 v1.3.2 客户端仍拿到 .exe 与 .exe.sig")
    wrong = {"yisi-timer-1.4.0.exe": "exe", "yisi-timer-1.4.0.exe.sig": "exe.sig",
             "yisi-timer-1.4.0-mac.dmg": "dmg", "yisi-timer-1.4.0-mac.dmg.sig": "dmg.sig"}
    check(old_pick_asset(wrong, True) == "dmg.sig",
          "（对照）附件若命名为 -mac.dmg.sig，老客户端会拿错签名，所以命名规则必要")
    release = w.parse_release({"tag_name": "v1.4.0", "assets": [
        {"name": name, "browser_download_url": url} for name, url in assets.items()]})
    check(release["version"] == "1.4.0" and release["exe"] == "dmg" and release["manifest"] == "dmg.sig",
          "parse_release 在 macOS 上取 .dmg")

    # 关机演练：只写日志
    real_calls = []

    def forbidden_shutdown(*args, **kwargs):
        real_calls.append(args)
        raise RuntimeError("自检中不许真正关机")

    pm.shutdown = forbidden_shutdown
    check(w.DRY_RUN, "DRY_RUN 已打开")
    w._shutdown_rule = {"name": "自检关机"}
    w.finish_shutdown()
    w.cancel_shutdown()
    with open(w._log_paths()[0], encoding="utf-8") as handle:
        log = handle.read()
    check("DRY_RUN：已确认关机（自检关机），不真正执行" in log and not real_calls,
          "DRY_RUN 下确认关机只写日志、不调用系统关机")
    check("用户取消了定时关机" in log, "取消关机写日志")

    # 调度步长：两小时后的提醒，定时器也最多等 30 秒
    later = (datetime.now() + timedelta(hours=2)).strftime("%H:%M")
    w.rules = [w.make_rule("自检提醒", w.schedule_trigger([later]), w.remind_action("自检", "两小时后"))]
    w.schedule_rules()
    interval = w.rule_timer.interval() if w.rule_timer is not None else None
    check(interval is not None and interval <= w.MAC_TIMER_STEP_SECONDS * 1000 + 500,
          f"调度定时器每次最多等 30 秒（实际 {interval} 毫秒）")
    w.rule_timer.stop()
    w.rules = []

    # 界面
    check("PingFang SC" in QFontDatabase().families(), "系统有苹方字体")
    opened = []
    w.open_in_browser = opened.append
    # 首页放两个分类、两条提醒（只在内存里，不写回配置），截图才看得出版式
    w.categories = [{"id": "commute", "name": "上下班提醒"}, {"id": "shutdown", "name": "定时关机"}]
    w.rules = [
        w.make_rule("下班打卡", w.schedule_trigger(["17:30"], w.WORKDAYS),
                    w.remind_action("下班打卡", "请确认手机已打卡", badge="下班提醒"), category="commute"),
        w.make_rule("定时关机", w.schedule_trigger(["23:30"]), {"type": w.ACTION_SHUTDOWN}, category="shutdown"),
    ]
    w.open_settings()
    home_window = w._settings_window
    pump(1.0)
    grab(home_window, "01-首页.png")
    from PyQt5.QtGui import QFontInfo
    from PyQt5.QtWidgets import QPushButton, QToolButton
    add_btn = next(b for b in home_window.findChildren(QToolButton) if b.text().startswith("＋ 新增"))
    rename_btn = next(b for b in home_window.findChildren(QPushButton) if b.text() == "重命名")
    add_px, rename_px = QFontInfo(add_btn.font()).pixelSize(), QFontInfo(rename_btn.font()).pixelSize()
    check(add_px == rename_px, f"「＋ 新增」与「重命名」字号一致（{add_px}px / {rename_px}px）")
    prefs = w.PreferencesDialog(home_window)
    prefs.show()
    pump(0.8)
    boxes = [prefs.weekday_check, prefs.lunar_check, prefs.ganzhi_check, prefs.zodiac_check]
    for box in boxes:
        need = box.fontMetrics().horizontalAdvance(box.text()) + 16 + 8
        check(box.width() >= need, f"勾选框「{box.text()}」放得下文字（宽 {box.width()}，至少 {need}）")
    for left, right in zip(boxes, boxes[1:]):
        check(left.geometry().right() < right.geometry().left(),
              f"勾选框「{left.text()}」与「{right.text()}」不重叠（{left.geometry().right()} < {right.geometry().left()}）")
    grab(prefs, "02-设置-顶部.png")
    bar = prefs.scroll.verticalScrollBar()
    bar.setValue(bar.maximum())
    pump(0.5)
    grab(prefs, "02b-设置-文件夹与卸载.png")
    prefs.close()
    about = w.open_about(home_window)
    about._on_checked({"version": "9.9.9"})
    pump(0.5)
    check(about.install_btn.text() == "前往下载" and about.install_btn.isVisible(), "关于页发现新版本时按钮是「前往下载」")
    grab(about, "03-关于-发现新版本.png")
    about.download_and_install()
    check(opened == [w.APP_RELEASES_URL], f"「前往下载」打开发布页：{opened}")
    about.close()

    # 全屏提醒：铺满屏幕、层级 25、拿到焦点、ESC 能关
    rule = w.make_rule("下班打卡", w.schedule_trigger(["17:30"]),
                       w.remind_action("下班打卡", "请确认手机已打卡", hint="自检提醒", badge="下班提醒"))
    w.show_reminder(rule)
    pump(1.5)
    win = w._reminder_window
    check(win is not None and win.isVisible(), "提醒窗已显示")
    screen = app.primaryScreen().geometry()
    check(win.geometry() == screen, f"提醒窗铺满屏幕：{win.geometry()} / {screen}")
    level = pm.window_level(win.winId())
    check(level == pm.NS_STATUS_WINDOW_LEVEL, f"提醒窗层级为 25（实际 {level}）")
    check(app.activeWindow() is win, f"提醒窗是活动窗口（实际 {app.activeWindow()}）")
    screencapture(out, "04-提醒窗-整屏.png")
    grab(win, "05-提醒窗-窗口内容.png")
    QTest.keyClick(win, Qt.Key_Escape)
    pump(0.5)
    check(not win.isVisible(), "按 ESC 关闭提醒")
    w.stop_retry()

    # 定时关机预览（按钮和 ESC 都只关预览）
    shutdown_rule = w.make_rule("定时关机", w.schedule_trigger(["18:30"]), {"type": w.ACTION_SHUTDOWN})
    w.preview_shutdown(shutdown_rule)
    pump(1.5)
    preview = w._shutdown_window
    check(preview is not None and preview.isVisible(), "定时关机预览已显示")
    screencapture(out, "06-定时关机预览-整屏.png")
    grab(preview, "07-定时关机预览-窗口内容.png")
    QTest.keyClick(preview, Qt.Key_Escape)
    pump(0.5)
    check(not real_calls, "关闭预览没有触发关机")

    with open(w._log_paths()[0], encoding="utf-8") as handle:
        log = handle.read()
    check("置顶失败" not in log, "日志里没有「提醒窗置顶失败」")
    home_window.close()
    pump(0.3)


# -------------------- 打包版自检 --------------------
def run_bundle(out, bundle):
    home = isolated_home()
    exe = os.path.join(bundle, "Contents", "MacOS", APP_NAME)
    check(os.path.isfile(exe), f"程序包里有可执行文件：{exe}")
    with open(os.path.join(bundle, "Contents", "Info.plist"), "rb") as handle:
        info = plistlib.load(handle)
    check(info.get("LSUIElement") is True and info.get("NSAppSleepDisabled") is True
          and bool(info.get("NSAppleEventsUsageDescription")),
          "Info.plist 有 LSUIElement、NSAppSleepDisabled、关机授权说明")
    check(any(os.path.isfile(os.path.join(bundle, "Contents", sub, "defaults", "reminder_options.json"))
              for sub in ("Frameworks", "Resources")), "默认配置打进了程序包")

    env = dict(os.environ)
    work = tempfile.mkdtemp(prefix="yisi-verify-")
    manifest = os.path.join(work, "x.sig")
    installer = os.path.join(work, "x.dmg")
    with open(manifest, "w", encoding="utf-8") as handle:
        handle.write("yisi-timer update v1\nsignature: 00\n")
    with open(installer, "wb") as handle:
        handle.write(b"x")
    result = subprocess.run([exe, "--verify-update", manifest, installer, "1.0.0"],
                            capture_output=True, text=True, timeout=120, env=env)
    output = (result.stdout + result.stderr).strip()
    check("UPDATE VERIFY FAILED" in output and "缺少验签组件" not in output,
          f"打包版带上了验签组件（坏清单被正常拒绝）：{output[-200:]}")

    # 写一条一两分钟后触发的提醒，再启动程序包
    pm, w = import_app()
    now = datetime.now()
    due = (now + timedelta(minutes=1 if now.second < 30 else 2)).replace(second=0, microsecond=0)
    w.load_options()
    w.rules = [w.make_rule("自检提醒", w.schedule_trigger([due.strftime("%H:%M")]),
                           w.remind_action("打包版自检", f"{due:%H:%M} 到点弹出", badge="自检"))]
    w.save_rules()
    log_path = os.path.join(pm.config_dir(), "shutdown_guard.log")
    process = subprocess.Popen([exe], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        time.sleep(8)
        check(process.poll() is None, "程序包启动后保持运行")
        screencapture(out, "11-打包版-启动后.png")
        log = open(log_path, encoding="utf-8").read() if os.path.exists(log_path) else ""
        check("启动：规则 1 条" in log, "打包版读到了预先写好的 1 条规则")
        wait = (due - datetime.now()).total_seconds() + 4
        if wait > 0:
            time.sleep(wait)
        check(process.poll() is None, "到点后程序仍在运行")
        screencapture(out, "12-打包版-到点提醒.png")
        time.sleep(6)
        screencapture(out, "13-打包版-5秒后重弹.png")
        log = open(log_path, encoding="utf-8").read() if os.path.exists(log_path) else ""
        check("置顶失败" not in log, "打包版日志里没有「提醒窗置顶失败」")
        with open(os.path.join(out, "bundle-log.txt"), "w", encoding="utf-8") as handle:
            handle.write(log)
    finally:
        process.terminate()
        try:
            process.wait(10)
        except subprocess.TimeoutExpired:
            process.kill()


def main():
    mode, out = sys.argv[1], os.path.abspath(sys.argv[2])
    os.makedirs(out, exist_ok=True)
    if mode == "source":
        run_source(out)
    elif mode == "bundle":
        run_bundle(out, os.path.abspath(sys.argv[3]))
    else:
        raise SystemExit(f"未知模式：{mode}")
    print(f"\n{len(FAILURES)} 项不符" if FAILURES else "\n全部通过", flush=True)
    sys.exit(1 if FAILURES else 0)


if __name__ == "__main__":
    main()
