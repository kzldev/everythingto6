"""First-run dependency gate: checked on every launch, on the platform the app runs on.

macOS and Linux checks are both implemented; missing items get an install action that uses
the system's own installer / package manager, never a password prompt inside the app."""
import os
import shlex
import shutil
import subprocess
import sys

from gate_text import TEXT


def _gib(path):
    try:
        st = shutil.disk_usage(path)
        return st.free / (1024 ** 3)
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
    return False, "pkexec was not found; run in a terminal: " + cmd


class Dep:
    def __init__(self, key, ok, detail, fix=None, fix_label="", note=""):
        self.key = key          # text key in TEXT
        self.ok = ok
        self.detail = detail
        self.fix = fix          # callable returning (ok, message)
        self.fix_label = fix_label
        self.note = note
        self.busy = False


def _brew():
    return _first("/opt/homebrew/bin/brew", "/usr/local/bin/brew", shutil.which("brew"))


def check_macos(root, kit):
    T = TEXT
    out = []
    # Homebrew
    brew = _brew()
    out.append(Dep("brew", bool(brew), brew or T["missing"],
                   fix=lambda: _install_brew(), fix_label=T["install"]))
    # Python 3 with a real Tk import
    ok = False
    detail = ""
    for py in (sys.executable, shutil.which("python3.13"), shutil.which("python3")):
        if not py:
            continue
        rc, out_txt = _run([py, "-c", "import sys, tkinter; print(tkinter.TkVersion); sys.exit(1 if tkinter.TkVersion < 8.6 else 0)"])
        if rc == 0:
            ok = True
            detail = out_txt.strip().splitlines()[-1] if out_txt.strip() else "OK"
            break
        detail = out_txt.strip().splitlines()[-1] if out_txt.strip() else detail
    out.append(Dep("python_tk", ok, ("Tk " + detail) if ok else detail,
                   fix=lambda: _brew_run("install", "python-tk"), fix_label=T["install"]))
    # Xcode Command Line Tools (clang + ld for the build)
    rc, out_txt = _run(["xcode-select", "-p"])
    xc = out_txt.strip() if rc == 0 else ""
    clang = os.path.join(xc, "Toolchains/XcodeDefault.xctoolchain/usr/bin/clang") if xc else ""
    out.append(Dep("xcode", bool(xc) and os.path.exists(clang), xc or T["missing"],
                   fix=lambda: _install_xcode(), fix_label=T["install"]))
    # ldid
    ld = shutil.which("ldid") or _first(os.path.expanduser("~/theos/toolchain/darwin/arm64/bin/ldid"))
    out.append(Dep("ldid", bool(ld), ld or T["missing"],
                   fix=lambda: _brew_run("install", "ldid"), fix_label=T["install"]))
    # Legacy iOS Kit
    irc = os.path.join(kit, "bin", "macos", "irecovery")
    out.append(Dep("kit", os.path.isfile(irc), irc if os.path.isfile(irc) else T["missing_kit"],
                   fix=lambda: _clone_kit(kit), fix_label=T["install"]))
    # Python build dependencies inside the project venv
    ok, detail = _venv_deps(root, "darwin")
    out.append(Dep("pydeps", ok, detail, fix=lambda: _run_setup(root), fix_label=T["install"]))
    # Disk space: the full build needs about 30 GB unless the images are already built
    free = _gib(root)
    need = 30 if not os.path.isfile(os.path.join(root, "work", "rootfs", "image", "root.tar")) else 5
    out.append(Dep("disk", free is not None and free >= need,
                   (T["disk_ok"].format(g=free) if free is not None else T["missing"]), fix=None))
    # USB / DFU: irecovery can talk to the USB stack (no root on macOS)
    ok_usb, d_usb = _usb_probe(irc)
    out.append(Dep("usb", ok_usb, d_usb, fix=None))
    return out


def check_linux(root, kit):
    T = TEXT
    out = []
    pkg = _first(shutil.which("apt-get"), shutil.which("dnf"), shutil.which("pacman"))
    out.append(Dep("pkg", bool(pkg), pkg or T["missing"], fix=None))
    rc, out_txt = _run(["python3", "-c", "import tkinter, sys; sys.exit(1 if tkinter.TkVersion < 8.6 else 0)"])
    out.append(Dep("python_tk", rc == 0, "Tk OK" if rc == 0 else (out_txt.strip().splitlines()[-1] if out_txt.strip() else T["missing"]),
                   fix=lambda: _linux_apt("python3-tk"), fix_label=T["install"]))
    out.append(Dep("usbmuxd", bool(shutil.which("usbmuxd")), shutil.which("usbmuxd") or T["missing"],
                   fix=lambda: _linux_apt("usbmuxd"), fix_label=T["install"]))
    out.append(Dep("libimobiledevice", bool(_first(shutil.which("iproxy"), shutil.which("ideviceinfo"))),
                   shutil.which("iproxy") or shutil.which("ideviceinfo") or T["missing"],
                   fix=lambda: _linux_apt("libimobiledevice-utils"), fix_label=T["install"]))
    udev = _udev_ok()
    out.append(Dep("udev", udev, T["udev_ok"] if udev else T["udev_missing"],
                   fix=lambda: _linux_udev(), fix_label=T["install"]))
    irc = os.path.join(kit, "bin", "linux", "x86_64", "irecovery")
    out.append(Dep("kit", os.path.isfile(irc), irc if os.path.isfile(irc) else T["missing_kit"],
                   fix=lambda: _clone_kit(kit), fix_label=T["install"]))
    ok, detail = _venv_deps(root, "linux")
    out.append(Dep("pydeps", ok, detail, fix=lambda: _run_setup(root), fix_label=T["install"]))
    clang = shutil.which("clang") and shutil.which("make")
    out.append(Dep("clang", bool(clang), clang or T["missing"], fix=lambda: _linux_apt("clang make"), fix_label=T["install"]))
    free = _gib(root)
    need = 30 if not os.path.isfile(os.path.join(root, "work", "rootfs", "image", "root.tar")) else 5
    out.append(Dep("disk", free is not None and free >= need,
                   (T["disk_ok"].format(g=free) if free is not None else T["missing"]), fix=None))
    ok_usb, d_usb = _usb_probe(irc)
    out.append(Dep("usb", ok_usb, d_usb, fix=None))
    return out


def check(root, kit):
    return check_macos(root, kit) if sys.platform == "darwin" else check_linux(root, kit)


# ---------------------------------------------------------------- individual probes
def _venv_deps(root, plat):
    py = os.path.join(root, "venv", "bin", "python")
    if not os.path.isfile(py):
        return False, TEXT["missing_venv"]
    mods = "import pyimg4, numpy, capstone, unicorn, zstandard"
    rc, out_txt = _run([py, "-c", mods])
    if rc == 0:
        return True, py
    return False, out_txt.strip().splitlines()[-1] if out_txt.strip() else py


def _usb_probe(irc):
    if not os.path.isfile(irc):
        return False, TEXT["missing"]
    rc, out_txt = _run([irc, "-q"], timeout=6)
    if rc in (0, 1):
        return True, (TEXT["usb_ok"] if rc == 0 else TEXT["usb_no_device"])
    return False, out_txt.strip().splitlines()[-1] if out_txt.strip() else TEXT["usb_bad"]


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
        return False, TEXT["missing"]
    try:
        p = subprocess.run([brew, *args], capture_output=True, text=True, timeout=1200)
        return p.returncode == 0, ((p.stdout or "") + (p.stderr or "")).strip().splitlines()[-1] if (p.stdout or p.stderr) else ""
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
        return False, TEXT["xcode_waiting"]
    except Exception as ex:
        return False, str(ex)


def _clone_kit(kit):
    try:
        os.makedirs(os.path.dirname(kit) or ".", exist_ok=True)
        p = subprocess.run(["git", "clone", "--depth", "1", "https://github.com/LukeZGD/Legacy-iOS-Kit", kit],
                           capture_output=True, text=True, timeout=900)
        ok = p.returncode == 0
        return ok, (p.stdout + p.stderr).strip().splitlines()[-1] if (p.stdout or p.stderr) else kit
    except Exception as ex:
        return False, str(ex)


def _run_setup(root):
    script = "tools/setup-macos.sh" if sys.platform == "darwin" else "tools/setup-linux.sh"
    try:
        p = subprocess.run(["bash", script], cwd=root, capture_output=True, text=True, timeout=1800)
        ok = p.returncode == 0
        return ok, ((p.stdout or "") + (p.stderr or "")).strip().splitlines()[-1] if (p.stdout or p.stderr) else ""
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
    return False, TEXT["missing"]


def _linux_udev():
    rule = 'SUBSYSTEM=="usb", ATTR{idVendor}=="05ac", MODE="0666", GROUP="plugdev"'
    return _linux_admin("printf '%s\\n' '" + rule + "' > /etc/udev/rules.d/39-apple-ios6.rules && udevadm control --reload-rules && udevadm trigger")
