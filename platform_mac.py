"""macOS 上的系统交互：配置目录、登录自启、关机、提醒窗口置顶、卸载后删除程序。

只在 sys.platform == 'darwin' 时由 warningwork.py 导入；Windows 的同类实现留在 warningwork.py 原处，
两边对外的行为保持一致（自启只管下次登录、关机先弹倒计时、卸载只删自己写入的东西）。
这里不依赖 Qt，便于在 CI 上单独自检。
"""
import ctypes
import ctypes.util
import os
import plistlib
import shlex
import shutil
import subprocess
import sys
import threading

APP_NAME = "yisi-定时工具"
# launchd 的标签只用 ASCII，也是 LaunchAgents 里的文件名
LAUNCH_AGENT_LABEL = "com.yisi-code.yisi-timer"
DEFAULT_FILES = ("reminder_options.json", "reminders.json", "categories.json")


# -------------------- 配置目录 --------------------
def config_dir():
    """配置与日志放在用户的 Application Support 下：.app 包里不能写文件（会破坏签名）"""
    return os.path.join(os.path.expanduser("~/Library/Application Support"), APP_NAME)


def _defaults_dir():
    base = getattr(sys, "_MEIPASS", None) or os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base, "defaults")


def prepare_config_dir():
    """建好配置目录，缺哪份默认配置补哪份；已有的不动（等同 Windows 安装程序「只在缺失时写入」）"""
    folder = config_dir()
    os.makedirs(folder, exist_ok=True)
    source = _defaults_dir()
    for name in DEFAULT_FILES:
        target = os.path.join(folder, name)
        origin = os.path.join(source, name)
        if not os.path.exists(target) and os.path.isfile(origin):
            shutil.copyfile(origin, target)
    return folder


def app_bundle():
    """打包后的 .app 路径（…/yisi-定时工具.app）；源码运行时为 None"""
    if not getattr(sys, "frozen", False):
        return None
    path = os.path.abspath(sys.executable)          # …/X.app/Contents/MacOS/X
    for _ in range(3):
        path = os.path.dirname(path)
    return path if path.endswith(".app") else None


# -------------------- 登录自启（LaunchAgent） --------------------
def launch_agents_dir():
    return os.path.expanduser("~/Library/LaunchAgents")


def launch_agent_path():
    return os.path.join(launch_agents_dir(), LAUNCH_AGENT_LABEL + ".plist")


def launch_command(script_path):
    """登录时要执行的命令：打包版用 open 启动 .app（和双击一样），源码版直接跑脚本"""
    bundle = app_bundle()
    if bundle:
        return ["/usr/bin/open", bundle]
    return [sys.executable, os.path.abspath(script_path)]


def write_launch_agent(command):
    """写 LaunchAgent：下次登录时由 launchd 启动一次；不立即加载，免得现在再开一个进程"""
    os.makedirs(launch_agents_dir(), exist_ok=True)
    data = {
        "Label": LAUNCH_AGENT_LABEL,
        "ProgramArguments": list(command),
        "RunAtLoad": True,
        "LimitLoadToSessionType": "Aqua",     # 只在图形登录时启动，ssh 登录不拉起
        "ProcessType": "Interactive",
    }
    with open(launch_agent_path(), "wb") as handle:
        plistlib.dump(data, handle)


def read_launch_agent_command():
    try:
        with open(launch_agent_path(), "rb") as handle:
            return plistlib.load(handle).get("ProgramArguments")
    except (OSError, plistlib.InvalidFileException, ValueError):
        return None


def remove_launch_agent():
    path = launch_agent_path()
    if os.path.exists(path):
        os.remove(path)


# -------------------- 关机 --------------------
SHUTDOWN_SCRIPT = 'tell application "System Events" to shut down'


def shutdown(on_done=None):
    """像菜单「关机…」一样关机，在后台线程里等结果，不卡界面。

    第一次会弹「允许控制 System Events」的系统授权框（Info.plist 里有说明文字），没允许就关不了；
    有未保存文档的程序也可能拦下这次关机。结果通过 on_done(ok, 错误说明) 回报，供写日志。
    """
    def run():
        try:
            result = subprocess.run(["/usr/bin/osascript", "-e", SHUTDOWN_SCRIPT],
                                    capture_output=True, text=True, timeout=300)
            ok = result.returncode == 0
            error = "" if ok else ((result.stderr or "").strip() or f"exit {result.returncode}")
        except (OSError, subprocess.SubprocessError) as exc:
            ok, error = False, str(exc)
        if on_done is not None:
            on_done(ok, error)

    threading.Thread(target=run, name="mac-shutdown", daemon=True).start()


# -------------------- 提醒窗口置顶 --------------------
NS_STATUS_WINDOW_LEVEL = 25          # 高于菜单栏（24）和程序坞（20）
CAN_JOIN_ALL_SPACES = 1 << 0
FULL_SCREEN_AUXILIARY = 1 << 8       # 允许出现在别的程序的全屏空间里

_objc = None


def _objc_lib():
    global _objc
    if _objc is None:
        lib = ctypes.cdll.LoadLibrary(ctypes.util.find_library("objc") or "/usr/lib/libobjc.A.dylib")
        lib.objc_getClass.restype = ctypes.c_void_p
        lib.objc_getClass.argtypes = [ctypes.c_char_p]
        lib.sel_registerName.restype = ctypes.c_void_p
        lib.sel_registerName.argtypes = [ctypes.c_char_p]
        _objc = lib
    return _objc


def _send(receiver, selector, restype=ctypes.c_void_p, argtypes=(), *args):
    """调 objc_msgSend：每次按实际参数类型声明原型（Apple Silicon 上不能当变参函数调）"""
    lib = _objc_lib()
    address = ctypes.cast(lib.objc_msgSend, ctypes.c_void_p).value
    prototype = ctypes.CFUNCTYPE(restype, ctypes.c_void_p, ctypes.c_void_p, *argtypes)
    return prototype(address)(receiver, lib.sel_registerName(selector.encode("ascii")), *args)


def activate_app():
    """把本程序切到前台：菜单栏程序平时不是活动程序，不切过来提醒窗收不到 ESC"""
    ns_app = _send(_objc_lib().objc_getClass(b"NSApplication"), "sharedApplication")
    if ns_app:
        _send(ns_app, "activateIgnoringOtherApps:", None, (ctypes.c_bool,), True)


def float_over_everything(win_id):
    """让窗口盖在所有桌面空间、菜单栏和别的程序的全屏窗口之上，并成为键盘焦点窗口。

    win_id 是 Qt 顶层窗口的 winId()，在 macOS 上就是它的 NSView。返回是否设置成功。
    """
    view = int(win_id or 0)
    if not view:
        return False
    window = _send(view, "window")
    if not window:
        return False
    _send(window, "setLevel:", None, (ctypes.c_long,), NS_STATUS_WINDOW_LEVEL)
    _send(window, "setCollectionBehavior:", None, (ctypes.c_ulong,),
          CAN_JOIN_ALL_SPACES | FULL_SCREEN_AUXILIARY)
    activate_app()
    _send(window, "makeKeyAndOrderFront:", None, (ctypes.c_void_p,), None)
    return True


def window_level(win_id):
    """读回窗口层级，供自检核对"""
    window = _send(int(win_id), "window") if win_id else None
    return _send(window, "level", ctypes.c_long) if window else None


# -------------------- 卸载 --------------------
def schedule_bundle_delete(bundle, pid):
    """本进程退出后删掉 .app（运行中的程序包删了也会留着打开的文件）；只认以 .app 结尾的路径"""
    if not bundle or not bundle.endswith(".app") or not os.path.isabs(bundle):
        return False
    script = (f"while kill -0 {int(pid)} 2>/dev/null; do sleep 0.5; done\n"
              f"rm -rf {shlex.quote(bundle)}\n")
    try:
        subprocess.Popen(["/bin/sh", "-c", script], start_new_session=True,
                         stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL)
        return True
    except OSError:
        return False
