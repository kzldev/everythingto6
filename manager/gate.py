"""First-run dependency gate: checked on every launch, on the platform the app runs on.

Only real blockers stop the gate: a missing tool (with an install action) or a disk that is too
full. The USB/DFU row is informational: it says whether a device is attached right now and never
blocks, because the phone is only connected later, at the DFU step."""
import os
import platform
import json
import shutil
import subprocess
import sys
import tempfile
import tarfile
import workspace
import ramdisk


def _gib(path):
    try:
        return shutil.disk_usage(path).free / (1024 ** 3)
    except Exception:
        return None


def _run(cmd, timeout=8):
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return p.returncode, (p.stdout or "") + (p.stderr or "")
    except Exception as ex:
        return 127, str(ex)


def _first(*paths):
    for p in paths:
        if p and os.path.exists(p):
            return p
    return None


def _mac_admin(cmd):
    """Run a shell command through the system password dialog (osascript)."""
    try:
        script = 'do shell script ' + repr(cmd) + ' with administrator privileges'
        p = subprocess.run(["osascript", "-e", script], capture_output=True, text=True, timeout=600)
        return p.returncode == 0, (p.stdout + p.stderr).strip()
    except Exception as ex:
        return False, str(ex)


def _linux_admin(cmd):
    if shutil.which("pkexec"):
        p = subprocess.run(["pkexec", "sh", "-c", cmd], capture_output=True, text=True, timeout=900)
        return p.returncode == 0, (p.stdout + p.stderr).strip()
    return False, "pkexec not found"


class Dep:
    def __init__(self, key, detail, raw="", ok=True, fix=None, blocking=True, state=""):
        self.key = key
        self.detail = detail    # friendly one-line status shown on the gate screen
        self.raw = raw          # technical detail, hidden behind "Xem chi tiết kỹ thuật"
        self.ok = ok
        self.fix = fix
        self.blocking = blocking
        self.state = state      # "", "wait" (neutral: no device yet), "err"
        self.busy = False


def _brew():
    return _first("/opt/homebrew/bin/brew", "/usr/local/bin/brew", shutil.which("brew"))


def _disk_dep(root, vi):
    try:
        status = workspace.inspect(root, backing=workspace.backing_directory(root))
    except OSError:
        return Dep("disk", "Không kiểm tra được ổ làm việc. Hãy đổi ổ/thư mục.", ok=False)
    location = f"Ổ đang dùng: {status['volume']} · {status['path']}"
    if workspace.resume_image_ready(root):
        enough = status["writable"] and status["free"] >= workspace.RESUME_GIB
        reserve = max(0., workspace.RESUME_GIB - status["free"])
        msg = (f"{location}\nCòn trống {status['free']:.1f} GiB. Bộ cài có sẵn; cần dự phòng {workspace.RESUME_GIB} GiB để tiếp tục, không dựng lại.")
        if not status["writable"]:
            msg += " Không ghi được."
        elif reserve > 0:
            msg += f" Cần thêm {reserve:.1f} GiB."
        return Dep("disk", msg, raw=f"resume=true free={status['free']:.1f} GiB writable={status['writable']}", ok=enough)
    capacity = f"Còn trống {status['free']:.1f} GB — cần ít nhất 30 GB."
    if not status["writable"]:
        detail = f"{location}\n{capacity} Không ghi được. Hãy chọn thư mục khác."
    elif status["need"] > 0:
        detail = f"{location}\n{capacity} Cần dọn thêm {status['need']:.1f} GB hoặc đổi ổ."
    else:
        detail = f"{location}\n{capacity} Đã kiểm tra ghi được."
    return Dep("disk", detail, raw=f"free={status['free']:.1f} GiB writable={status['writable']}", ok=status["ready"])


def _usb_dep(irc, vi):
    if not os.path.isfile(irc):
        return Dep("usb", "Chưa có irecovery — cài Legacy iOS Kit trước", raw=irc, ok=False, blocking=True)
    rc, out_txt = _run([irc, "-q"], timeout=6)
    low = out_txt.lower()
    if "mode: dfu" in low:
        return Dep("usb", "Đã thấy máy ở chế độ DFU", raw=out_txt.strip().splitlines()[0] if out_txt.strip() else "", ok=True,
                   blocking=False, state="ok")
    if "mode: recovery" in low:
        return Dep("usb", "Đã thấy máy ở Recovery", raw="", ok=True, blocking=False, state="ok")
    if any(w in low for w in ("permission", "open failed", "libusb", "unable to open", "access denied")):
        return Dep("usb", "Không mở được USB (thiếu quyền truy cập thiết bị)", raw=out_txt.strip()[-200:], ok=False,
                   blocking=True)
    return Dep("usb", "Chưa thấy máy — cắm cáp khi tới bước DFU", raw=f"irecovery -q rc={rc}", ok=True, blocking=False,
               state="wait")


SKEUSE_REF = "d1459a9"
SKEUSE_URL = "https://github.com/KiwiOnGit/Skeuse"
SKEUSE_REQUIRED = ("tools/port_kernel_n71.py", "tools/patch_kernelcache_p28.py", "tools/hfsx.py",
                   "tools/overlay.py", "tools/build_flash_image.py", "tools/vfdecrypt.py")


def skeuse_ready(root):
    dest = os.path.join(root, "third_party", "Skeuse")
    if not all(os.path.isfile(os.path.join(dest, f)) for f in SKEUSE_REQUIRED):
        return False
    rc, rev = _run(["git", "-C", dest, "rev-parse", "HEAD"])
    return rc == 0 and rev.strip().startswith(SKEUSE_REF)


def _skeuse_dep(root):
    ready = skeuse_ready(root)
    return Dep("skeuse_source", "Đã có mã nguồn Skeuse (" + SKEUSE_REF + ")" if ready else
               "Thiếu mã nguồn Skeuse đúng phiên bản " + SKEUSE_REF + " — bấm Cài trước khi tải/build.",
               raw=os.path.join(root, "third_party", "Skeuse"), ok=ready,
               fix=None if ready else lambda: _install_skeuse(root))


def _install_skeuse(root):
    # Only install when the user presses Cài on this gate row.
    parent = os.path.join(root, "third_party")
    dest = os.path.join(parent, "Skeuse")
    if skeuse_ready(root):
        return True, "Skeuse is ready"
    if os.path.lexists(dest):
        return False, "Thư mục Skeuse đã tồn tại nhưng không đúng phiên bản/thiếu file. Không ghi đè: " + dest
    try:
        os.makedirs(parent, exist_ok=True)
        stage = tempfile.mkdtemp(prefix="Skeuse-new-", dir=parent)
        env = dict(os.environ)
        env["GIT_TERMINAL_PROMPT"] = "0"
        subprocess.run(["git", "clone", "--no-checkout", "--filter=blob:none", SKEUSE_URL, stage],
                       env=env, check=True, capture_output=True, timeout=900)
        subprocess.run(["git", "-C", stage, "checkout", "--detach", SKEUSE_REF],
                       env=env, check=True, capture_output=True, timeout=900)
        rc, rev = _run(["git", "-C", stage, "rev-parse", "HEAD"])
        if rc != 0 or not rev.strip().startswith(SKEUSE_REF) or not all(os.path.isfile(os.path.join(stage, f)) for f in SKEUSE_REQUIRED):
            return False, "Skeuse không đủ file hoặc sai commit; chưa đưa vào workspace."
        os.rename(stage, dest)
        return True, "Skeuse " + SKEUSE_REF + " đã sẵn sàng"
    except (OSError, subprocess.SubprocessError) as exc:
        return False, "Cài mã nguồn Skeuse không thành công (" + type(exc).__name__ + "). Kiểm tra mạng rồi thử lại."


SDK_NAME = "iPhoneOS10.3.sdk"
SDK_URL = "https://github.com/theos/sdks/releases/download/master-146e41f/iPhoneOS10.3.sdk.tar.xz"
SDK_REQUIRED = ("SDKSettings.plist", "usr/include/stdio.h", "usr/lib/libSystem.tbd", "usr/lib/system/liblaunch.tbd",
                "System/Library/Frameworks/CoreFoundation.framework/Headers/CoreFoundation.h")


def theos_home():
    return os.environ.get("THEOS") or os.path.expanduser("~/theos")


def sdk_path():
    return os.path.join(theos_home(), "sdks", SDK_NAME)


def _sdk_valid(path):
    return all(os.path.isfile(os.path.join(path, member)) for member in SDK_REQUIRED)


def sdk_ready():
    return _sdk_valid(sdk_path())


def _sdk_dep():
    ready = sdk_ready()
    detail = ("Đã có iPhoneOS 10.3 SDK" if ready else
              "Thiếu iPhoneOS 10.3 SDK để dựng thành phần iOS 6. Bấm Cài (tải 7,49 MB từ Theos).")
    return Dep("ios_sdk", detail, raw=sdk_path(), ok=ready, fix=None if ready else _install_sdk)


def _install_sdk():
    # A user-initiated gate action: only create a new SDK, never overwrite an existing one.
    dest = sdk_path()
    if sdk_ready():
        return True, "iPhoneOS 10.3 SDK ready"
    if os.path.lexists(dest):
        return False, "SDK đã tồn tại nhưng thiếu tệp; không ghi đè: " + dest
    parent = os.path.dirname(dest)
    try:
        os.makedirs(parent, exist_ok=True)
        with tempfile.TemporaryDirectory(prefix="sdk-new-", dir=parent) as stage:
            archive = os.path.join(stage, "sdk.tar.xz")
            subprocess.run(["curl", "--fail", "--location", "--retry", "3", "-o", archive, SDK_URL],
                           check=True, capture_output=True, timeout=900)
            with tarfile.open(archive, "r:xz") as tar:
                tar.extractall(stage, filter="data")
            unpacked = os.path.join(stage, SDK_NAME)
            if not _sdk_valid(unpacked):
                return False, "Gói SDK thiếu tệp cần thiết; chưa cài."
            if os.path.lexists(dest):
                return False, "SDK xuất hiện trong lúc tải; không ghi đè."
            os.rename(unpacked, dest)
        return True, "iPhoneOS 10.3 SDK đã sẵn sàng"
    except (OSError, subprocess.SubprocessError, tarfile.TarError) as exc:
        return False, "Cài SDK không thành công (" + type(exc).__name__ + "). Kiểm tra mạng và thử lại."


def toolchain_ready():
    platform = "darwin/arm64" if sys.platform == "darwin" else "linux/iphone"
    toolchain = os.path.join(theos_home(), "toolchain", platform, "bin")
    return all(os.path.isfile(os.path.join(toolchain, tool)) and os.access(os.path.join(toolchain, tool), os.X_OK)
               for tool in ("clang", "ld", "ldid"))


def _toolchain_dep(root):
    ready = toolchain_ready()
    return Dep("theos_toolchain", "Bộ biên dịch Theos đã có" if ready else
               "Thiếu clang/ld/ldid trong bộ biên dịch Theos. Bấm Cài để chuẩn bị.",
               raw=theos_home(), ok=ready, fix=None if ready else lambda: _run_setup(root))


def _sdk_fingerprint():
    platform = "darwin/arm64" if sys.platform == "darwin" else "linux/iphone"
    tools = os.path.join(theos_home(), "toolchain", platform, "bin")
    paths = [os.path.join(tools, name) for name in ("clang", "ld")]
    paths += [os.path.join(sdk_path(), member) for member in SDK_REQUIRED]
    try:
        return [[os.path.realpath(path), os.stat(path).st_size, os.stat(path).st_mtime_ns] for path in paths]
    except OSError:
        return None


def _sdk_link_marker(root):
    return os.path.join(root, "work", "sdk-link-check.json")


def sdk_link_ready(root):
    fingerprint = _sdk_fingerprint()
    if not fingerprint:
        return False
    try:
        with open(_sdk_link_marker(root), encoding="utf-8") as marker:
            return json.load(marker) == {"probe": 1, "files": fingerprint}
    except (OSError, ValueError):
        return False


def _sdk_link_dep(root):
    ready = sdk_link_ready(root)
    possible = sdk_ready() and toolchain_ready()
    detail = ("Đã thử biên dịch và liên kết ARMv7s thành công" if ready else
              "Cần thử bộ biên dịch với SDK trước khi dựng rootfs; có thể mất vài phút trên ổ ngoài." if possible else
              "Cài SDK và bộ biên dịch trước khi kiểm thử.")
    return Dep("sdk_link", detail, ok=ready,
               fix=(lambda: _test_sdk_link(root)) if possible and not ready else None)


def _test_sdk_link(root):
    """Compile/link a synthetic library only. Never access an iPhone or install anything."""
    if not sdk_ready() or not toolchain_ready():
        return False, "Thiếu SDK hoặc bộ biên dịch."
    platform = "darwin/arm64" if sys.platform == "darwin" else "linux/iphone"
    tools = os.path.join(theos_home(), "toolchain", platform, "bin")
    sdk = sdk_path()
    start = _sdk_fingerprint()
    try:
        parent = os.path.join(root, "work")
        os.makedirs(parent, exist_ok=True)
        with tempfile.TemporaryDirectory(prefix="sdk-probe-", dir=parent) as stage:
            src = os.path.join(stage, "probe.c")
            obj = os.path.join(stage, "probe.o")
            out = os.path.join(stage, "probe.dylib")
            with open(src, "w", encoding="utf-8") as f:
                f.write('#include <CoreFoundation/CoreFoundation.h>\n#include <stdio.h>\nlong probe(CFStringRef s) { return CFStringGetLength(s) + puts("SDK probe"); }\n')
            for cmd in ([os.path.join(tools, "clang"), "-target", "armv7s-apple-ios6.0", "-isysroot", sdk, "-c", src, "-o", obj],
                        [os.path.join(tools, "ld"), "-arch", "armv7s", "-dylib", "-ios_version_min", "6.0",
                         "-syslibroot", sdk, "-install_name", "/usr/lib/libSDKProbe.dylib", "-o", out, obj,
                         "-framework", "CoreFoundation", "-lSystem"]):
                proc = subprocess.run(cmd, capture_output=True, text=True, timeout=900)
                if proc.returncode:
                    lines = (proc.stderr or proc.stdout or "").strip().splitlines()
                    return False, (" | ".join(lines[-2:]) or "Compiler returned an error")[-500:]
            if not os.path.isfile(out) or os.path.getsize(out) < 100 or start != _sdk_fingerprint():
                return False, "Bài thử không tạo được thư viện hợp lệ hoặc công cụ đã thay đổi."
            marker = os.path.join(stage, "sdk-link-check.json")
            with open(marker, "w", encoding="utf-8") as f:
                json.dump({"probe": 1, "files": start}, f)
            os.replace(marker, _sdk_link_marker(root))
        return True, "Thử ARMv7s thành công"
    except (OSError, subprocess.SubprocessError) as exc:
        return False, "Không hoàn thành bài thử biên dịch (" + type(exc).__name__ + ")."


def _ramdisk_dep(root, kit):
    ready = ramdisk.ready(root)
    return Dep("ssh_ramdisk", "Đã có đủ 7 file SSH ramdisk iPhone 5s" if ready else
               "Chỉ cần cho iPhone 5s: dựng SSH ramdisk iOS 12 offline trước khi cài. Có tải tệp nguồn, không ghi máy.",
               raw=os.path.join(root, "boot", "ssh"), ok=ready, blocking=False,
               fix=None if ready or not os.path.isfile(os.path.join(kit, "restore.sh")) else lambda: ramdisk.build(root, kit))


def _mac_kit_dep(kit):
    names = ["irecovery", "gaster"]
    if platform.machine().lower() == "arm64":
        names.append("ipwnder")
    folder = os.path.join(kit, "bin", "macos")
    missing = [name for name in names if not os.path.isfile(os.path.join(folder, name))
               or not os.access(os.path.join(folder, name), os.X_OK)]
    if not missing:
        return Dep("kit", "Legacy iOS Kit đã có", raw=folder, ok=True)
    return Dep("kit", "Thiếu công cụ Legacy iOS Kit: " + ", ".join(missing),
               raw=folder, ok=False, fix=None if os.path.isdir(kit) else (lambda: _clone_kit(kit)))


def check_macos(root, kit):
    out = []
    brew = _brew()
    out.append(Dep("brew", "Homebrew đã có" if brew else "Chưa có Homebrew", raw=brew or "not found", ok=bool(brew),
                   fix=(lambda: _install_brew()) if not brew else None))
    ok = False
    raw = ""
    for py in (sys.executable, shutil.which("python3.13"), shutil.which("python3")):
        if not py:
            continue
        rc, txt = _run([py, "-c", "import sys, tkinter; print(tkinter.TkVersion); sys.exit(1 if tkinter.TkVersion < 8.6 else 0)"])
        raw = (txt.strip().splitlines()[-1] if txt.strip() else "") or raw
        if rc == 0:
            ok = True
            raw = "Tk " + raw
            break
    out.append(Dep("python_tk", "Python 3 + Tk 8.6 đã có" if ok else "Thiếu Tk 8.6+", raw=raw, ok=ok,
                   fix=None if ok else (lambda: _brew_run("install", "python-tk"))))
    rc, txt = _run(["xcode-select", "-p"])
    xc = txt.strip() if rc == 0 else ""
    clang = os.path.join(xc, "Toolchains/XcodeDefault.xctoolchain/usr/bin/clang") if xc else ""
    ok = bool(xc) and os.path.exists(clang)
    out.append(Dep("xcode", "Xcode Command Line Tools đã có" if ok else "Chưa có Xcode Command Line Tools", raw=xc or "not found",
                   ok=ok, fix=None if ok else (lambda: _install_xcode())))
    ld = shutil.which("ldid") or _first(os.path.expanduser("~/theos/toolchain/darwin/arm64/bin/ldid"))
    out.append(Dep("ldid", "ldid đã có" if ld else "Thiếu ldid", raw=ld or "not found", ok=bool(ld),
                   fix=None if ld else (lambda: _brew_run("install", "ldid"))))
    irc = os.path.join(kit, "bin", "macos", "irecovery")
    out.append(_mac_kit_dep(kit))
    ok, raw = _venv_deps(root)
    out.append(Dep("pydeps", "Thư viện Python của dự án đã có" if ok else "Thiếu thư viện Python (venv)", raw=raw, ok=ok,
                   fix=None if ok else (lambda: _run_setup(root))))
    out.append(_skeuse_dep(root))
    out.append(_toolchain_dep(root))
    out.append(_sdk_dep())
    out.append(_sdk_link_dep(root))
    out.append(_ramdisk_dep(root, kit))
    out.append(_disk_dep(root, None))
    out.append(_usb_dep(irc, None))
    return out


def check_linux(root, kit):
    out = []
    pkg = _first(shutil.which("apt-get"), shutil.which("dnf"), shutil.which("pacman"))
    out.append(Dep("pkg", "Trình quản lý gói đã có" if pkg else "Thiếu trình quản lý gói (apt/dnf/pacman)", raw=pkg or "not found", ok=bool(pkg)))
    rc, txt = _run(["python3", "-c", "import tkinter, sys; sys.exit(1 if tkinter.TkVersion < 8.6 else 0)"])
    out.append(Dep("python_tk", "Python 3 + Tk 8.6 đã có" if rc == 0 else "Thiếu Tk 8.6+",
                   raw=(txt.strip().splitlines()[-1] if txt.strip() else "python3 -c import tkinter"), ok=rc == 0,
                   fix=None if rc == 0 else (lambda: _linux_apt("python3-tk"))))
    out.append(Dep("usbmuxd", "usbmuxd đã có" if shutil.which("usbmuxd") else "Thiếu usbmuxd",
                   raw=shutil.which("usbmuxd") or "not found", ok=bool(shutil.which("usbmuxd")),
                   fix=None if shutil.which("usbmuxd") else (lambda: _linux_apt("usbmuxd"))))
    imob = _first(shutil.which("iproxy"), shutil.which("ideviceinfo"))
    out.append(Dep("libimobiledevice", "libimobiledevice đã có" if imob else "Thiếu libimobiledevice (iproxy)",
                   raw=imob or "not found", ok=bool(imob),
                   fix=None if imob else (lambda: _linux_apt("libimobiledevice-utils"))))
    udev = _udev_ok()
    out.append(Dep("udev", "Đã có rule udev cho thiết bị Apple" if udev else "Chưa có rule udev cho thiết bị Apple",
                   raw="/etc/udev/rules.d (05ac)", ok=udev, fix=None if udev else (lambda: _linux_udev())))
    irc = os.path.join(kit, "bin", "linux", "x86_64", "irecovery")
    out.append(Dep("kit", "Legacy iOS Kit đã có" if os.path.isfile(irc) else "Chưa có Legacy iOS Kit", raw=irc, ok=os.path.isfile(irc),
                   fix=None if os.path.isfile(irc) else (lambda: _clone_kit(kit))))
    ok, raw = _venv_deps(root)
    out.append(Dep("pydeps", "Thư viện Python của dự án đã có" if ok else "Thiếu thư viện Python (venv)", raw=raw, ok=ok,
                   fix=None if ok else (lambda: _run_setup(root))))
    clang = bool(shutil.which("clang") and shutil.which("make"))
    out.append(Dep("clang", "clang + make đã có" if clang else "Thiếu clang + make",
                   raw=f"{shutil.which('clang')} {shutil.which('make')}", ok=clang,
                   fix=None if clang else (lambda: _linux_apt("clang make"))))
    out.append(_skeuse_dep(root))
    out.append(_toolchain_dep(root))
    out.append(_sdk_dep())
    out.append(_sdk_link_dep(root))
    out.append(_disk_dep(root, None))
    out.append(_usb_dep(irc, None))
    return out


def check(root, kit):
    return check_macos(root, kit) if sys.platform == "darwin" else check_linux(root, kit)


# ---------------------------------------------------------------- individual probes
def _venv_deps(root):
    py = os.path.join(root, "venv", "bin", "python")
    if not os.path.isfile(py):
        return False, "venv/bin/python not found"
    rc, out_txt = _run([py, "-c", "import pyimg4, numpy, capstone, unicorn, zstandard"], timeout=60)
    if rc == 0:
        return True, os.path.realpath(py)
    return False, out_txt.strip().splitlines()[-1] if out_txt.strip() else py


def _udev_ok():
    d = "/etc/udev/rules.d"
    if not os.path.isdir(d):
        return False
    for n in os.listdir(d):
        try:
            txt = open(os.path.join(d, n), errors="ignore").read()
        except OSError:
            continue
        if "05ac" in txt and ("usbmux" in txt.lower() or "iphone" in txt.lower() or "apple" in txt.lower()):
            return True
    return False


# ---------------------------------------------------------------- install actions
def _brew_run(*args):
    brew = _brew()
    if not brew:
        return False, "Homebrew not found"
    try:
        p = subprocess.run([brew, *args], capture_output=True, text=True, timeout=1200)
        tail = ((p.stdout or "") + (p.stderr or "")).strip().splitlines()
        return p.returncode == 0, tail[-1] if tail else ""
    except Exception as ex:
        return False, str(ex)


def _install_brew():
    cmd = 'NONINTERACTIVE=1 /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"'
    ok, msg = _mac_admin(cmd)
    if not ok:
        return False, msg
    brew = _brew()
    return bool(brew), brew or msg


def _install_xcode():
    try:
        subprocess.Popen(["xcode-select", "--install"])
        return False, "The Xcode CLT installer dialog is open; finish it, then check again."
    except Exception as ex:
        return False, str(ex)


def _clone_kit(kit):
    try:
        os.makedirs(os.path.dirname(kit) or ".", exist_ok=True)
        p = subprocess.run(["git", "clone", "--depth", "1", "https://github.com/LukeZGD/Legacy-iOS-Kit", kit],
                           capture_output=True, text=True, timeout=900)
        ok = p.returncode == 0
        tail = (p.stdout + p.stderr).strip().splitlines()
        return ok, tail[-1] if tail else kit
    except Exception as ex:
        return False, str(ex)


def _run_setup(root):
    script = "tools/setup-macos.sh" if sys.platform == "darwin" else "tools/setup-linux.sh"
    try:
        p = subprocess.run(["bash", script], cwd=root, capture_output=True, text=True, timeout=1800)
        ok = p.returncode == 0
        tail = ((p.stdout or "") + (p.stderr or "")).strip().splitlines()
        return ok, tail[-1] if tail else ""
    except Exception as ex:
        return False, str(ex)


def _linux_apt(pkgs):
    if shutil.which("apt-get"):
        return _linux_admin("DEBIAN_FRONTEND=noninteractive apt-get install -y " + pkgs)
    if shutil.which("dnf"):
        name = {"python3-tk": "python3-tkinter"}.get(pkgs, pkgs)
        return _linux_admin("dnf install -y " + name)
    if shutil.which("pacman"):
        name = {"python3-tk": "tk", "libimobiledevice-utils": "libimobiledevice"}.get(pkgs, pkgs)
        return _linux_admin("pacman -S --noconfirm " + name)
    return False, "no package manager"


def _linux_udev():
    rule = 'SUBSYSTEM=="usb", ATTR{idVendor}=="05ac", MODE="0666", GROUP="plugdev"'
    return _linux_admin("printf '%s\\n' '" + rule + "' > /etc/udev/rules.d/39-apple-ios6.rules && udevadm control --reload-rules && udevadm trigger")
