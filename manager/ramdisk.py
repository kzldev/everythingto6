"""Offline iPhone 5s SSH ramdisk preparation. Never communicates with a device."""
import os
from pathlib import Path
import subprocess
import tarfile
import tempfile
import sys

REQUIRED = ("iBSS.img4", "iBEC.check.img4", "iBEC.install.img4", "RestoreRamdisk.img4",
            "DeviceTree.img4", "Kernelcache.img4", "Trustcache.img4")


def ready(root):
    folder = Path(root) / "boot" / "ssh"
    return all((folder / name).is_file() and (folder / name).stat().st_size > 0 for name in REQUIRED)


def adapt_upstream(text):
    """Use the kit's no-device builder in a new private checkout; retain only generic boot components."""
    replacements = (
        ('cp *.img4 iBEC.im4p iBSS.im4p $ramdisk_path/saved/',
         'cp *.img4 iBEC.im4p iBSS.im4p iBEC.dec $ramdisk_path/saved/'),
        ('        /usr/bin/xattr -cr ../bin/macos', '        : # Preserve quarantine metadata'),
        ('        killall -STOP AMPDevicesAgent AMPDeviceDiscoveryAgent MobileDeviceUpdater 2>/dev/null',
         '        : # Offline preparation does not suspend system services'),
        ('        killall -CONT AMPDevicesAgent AMPDeviceDiscoveryAgent MobileDeviceUpdater 2>/dev/null',
         '        : # Offline preparation does not change system services'),
        ('            xcode-select --install', '            : # Missing tools must be installed in Manager gate'),
        ('    if [[ ! -s ../saved/firstrun || $(cat ../saved/firstrun) != "$platform_ver" || $check_fail == 1 ]]; then\n        install_depends\n    fi',
         '    if [[ $check_fail == 1 ]]; then error "Missing build tools; return to Manager preparation gate"; fi'),
        ('    version_check\n\n    device_get_info',
         '    # Use the archived checkout, do not update it in this action.\n    [[ $device_argmode == "none" && $device_type == "iPhone6,1" && $device_rd_build == "16A366" && $main_argmode == "device_enter_ramdisk" ]] || error "Offline builder requires fixed 5s model and no-device mode"\n    device_get_info'),
        ('    elif [[ $device_proc == 7 ]]; then\n        input "Version Select Option"',
         '    elif [[ $device_proc == 7 && $device_argmode == "none" && $device_rd_build == "16A366" ]]; then\n        device_ramdisk_ios8=0\n    elif [[ $device_proc == 7 ]]; then\n        input "Version Select Option"'),
    )
    for old, new in replacements:
        expected = 2 if old.strip() in ("/usr/bin/xattr -cr ../bin/macos", "xcode-select --install") else 1
        if text.count(old) != expected:
            raise ValueError("Unsupported Legacy iOS Kit source; offline adapter refused.")
        text = text.replace(old, new)
    return text


def build(root, kit):
    if ready(root):
        return True, "SSH ramdisk ready"
    if sys.platform != "darwin":
        return False, "Chỉ đã kiểm quy trình dựng offline này trên Mac."
    root, kit = Path(root), Path(kit)
    boot = root / "boot" / "ssh"
    # Never overwrite any existing partial set or borrow files from another device.
    if boot.exists() and any((boot / name).exists() for name in REQUIRED + ("iBEC.dec",)):
        return False, "Bộ boot/ssh cũ chưa đầy đủ; không ghi đè. Cần thư mục mới hoặc sao lưu thủ công."
    if not (kit / "restore.sh").is_file():
        return False, "Cài Legacy iOS Kit trước."
    try:
        work = root / "work"
        work.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(prefix="sshrd-offline-", dir=work) as stage_name:
            stage = Path(stage_name)
            # Only tracked generic source/tools from the existing kit; never copy its saved/ or device files.
            archive = stage / "source.tar"
            with archive.open("wb") as out:
                subprocess.run(["git", "-C", str(kit), "archive", "HEAD", "restore.sh", "bin", "resources"],
                               stdout=out, stderr=subprocess.DEVNULL, timeout=600, check=True)
            with tarfile.open(archive) as tar:
                tar.extractall(stage, filter="data")
            source = stage / "restore.sh"
            source.write_text(adapt_upstream(source.read_text(encoding="utf-8")), encoding="utf-8")
            env = dict(os.environ)
            env.update({"TERM": "xterm", "TMPDIR": str(stage)})
            # No USB operations: upstream no-device mode returns after generating generic assets.
            result = subprocess.run(["/bin/bash", "./restore.sh", "--no-device", "--device=iPhone6,1",
                                     "--model=n51", "--sshrd", "--build-id=16A366", "--old-menu", "--no-color",
                                     "--no-version-check"], cwd=stage, env=env, stdin=subprocess.DEVNULL,
                                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=1800)
            if result.returncode:
                return False, "Legacy iOS Kit offline dựng ramdisk chưa thành công (mã %d)." % result.returncode
            assets = stage / "saved" / "iPhone6,1" / "ramdisk_16A366" / "saved"
            expected = ("iBSS.im4p", "iBEC.dec", "RestoreRamdisk.img4", "DeviceTree.img4",
                        "Kernelcache.img4", "Trustcache.img4")
            if not all((assets / name).is_file() and (assets / name).stat().st_size > 0 for name in expected):
                return False, "Legacy iOS Kit offline chưa xuất đủ thành phần."
            # Existing task script converts generic assets; no device communication.
            env["KIT"] = str(kit)
            result = subprocess.run(["/bin/bash", "./prepare.sh", "ssh", str(assets)], cwd=root, env=env,
                                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=600)
            if result.returncode or not ready(root):
                return False, "Chưa chuẩn bị được đủ 7 file boot/ssh. Không tiếp tục DFU."
        return True, "Đã dựng đủ 7 file SSH ramdisk offline cho iPhone 5s."
    except (OSError, subprocess.SubprocessError, tarfile.TarError, ValueError) as err:
        return False, "Dựng SSH ramdisk offline không thành công (%s)." % type(err).__name__
