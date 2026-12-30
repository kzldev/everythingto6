"""Storage selection and source-only workspace creation. Never traverse or migrate user data."""
import json
import os
import plistlib
import re
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

MIN_GIB = 30
RESUME_GIB = 2
GIB = 1024 ** 3
DATA_DIRS = {"work", "boot", "ipsw", "venv", "third_party", "release", ".git", "data"}
SENSITIVE_NAMES = {".env", "keys.txt", "credentials.json", "token.json", "activation_record.plist"}
SENSITIVE_SUFFIX = {".pem", ".key", ".p12", ".pfx", ".shsh", ".shsh2"}


def volume_path(path):
    p = Path(path).resolve()
    while p.parent != p and not os.path.ismount(p):
        p = p.parent
    return str(p)


def filesystem_type(path):
    try:
        if sys.platform == "darwin":
            mountpoint = volume_path(path)
            result = subprocess.run(["/sbin/mount"], text=True, capture_output=True, timeout=5, check=True)
            needle = " on " + mountpoint + " ("
            for line in result.stdout.splitlines():
                if needle in line:
                    return line.split(needle, 1)[1].split(",", 1)[0].rstrip(")").lower()
        elif sys.platform.startswith("linux"):
            result = subprocess.run(["stat", "-f", "-c", "%T", str(path)],
                                    text=True, capture_output=True, timeout=5, check=True)
            return result.stdout.strip().lower()
    except (OSError, subprocess.SubprocessError):
        pass
    return ""


def needs_native_image(path):
    fs = filesystem_type(path)
    return fs in {"exfat", "msdos", "msdosfs", "vfat", "fat", "fat32", "ntfs", "fuseblk", "smbfs", "webdav"} or fs.startswith("ntfs")


def backing_directory(root):
    # A workspace created on exFAT uses a fresh APFS sparse image. Both the
    # logical volume and the file's physical backing volume must have room.
    marker = Path(root) / "work" / "storage.json"
    if marker.is_symlink() or not marker.is_file():
        return None
    try:
        data = json.loads(marker.read_text())
        p = Path(data["backing"]).resolve()
        image = Path(data["image"]).resolve()
        if (image.name == "Workspace.sparseimage" and image.parent.name.startswith("iOS6-Manager-")
                and image.parent.parent == p and not image.is_symlink() and image.is_file()
                and p.is_dir()):
            return p
    except (OSError, ValueError, KeyError, TypeError):
        return None
    return None


def write_probe(path):
    # Open exclusively, write one byte, close and remove ONLY this new probe.
    with tempfile.NamedTemporaryFile(dir=path, prefix=".ios6-write-test-", delete=True) as f:
        f.write(b"x")
        f.flush()
        os.fsync(f.fileno())


def inspect(path, backing=None, probe=True):
    p = Path(path).resolve()
    logical = shutil.disk_usage(p).free
    physical = shutil.disk_usage(backing).free if backing is not None else logical
    free = min(logical, physical) / GIB
    error = ""
    if probe:
        try:
            write_probe(p)
        except OSError as exc:
            error = exc.strerror or type(exc).__name__
    return {"path": str(p), "volume": volume_path(backing or p),
            "free": free, "need": max(0.0, MIN_GIB - free),
            "writable": not error, "error": error,
            "ready": not error and free >= MIN_GIB}


def resume_image_ready(root):
    """Existing build only: validate exact expected artifacts and manifest sizes.
    The flash script independently checks full SHA-256 before device writes.
    No file is created, transferred, or deleted here.
    """
    root = Path(root).resolve()
    names = ("iBSS.img4", "iBEC.img4", "iBEC.full.img4", "DeviceTree.img4",
             "kernel.stage1.img4", "kernel.stage2.img4", "kernel.stage3.img4")
    image = root / "work/rootfs/image"
    def regular(p):
        return p.is_file() and not p.is_symlink() and root in p.resolve().parents and p.stat().st_size > 0
    try:
        if not all(regular(root / "boot" / name) for name in names):
            return False
        manifest = image / "manifest.txt"
        if not regular(manifest) or manifest.stat().st_size > 4096:
            return False
        records = manifest.read_text().splitlines()
        if len(records) != 2:
            return False
        seen = set()
        for line in records:
            match = re.fullmatch(r"(root\.tar|data\.tar) entries=([1-9][0-9]*) bytes=([1-9][0-9]*) sha256=([a-fA-F0-9]{64})", line)
            if not match or match[1] in seen:
                return False
            path = image / match[1]
            if not regular(path) or path.stat().st_size != int(match[3]):
                return False
            seen.add(match[1])
        return seen == {"root.tar", "data.tar"}
    except (OSError, ValueError, UnicodeError):
        return False


def _symlink_supported(folder):
    base = Path(folder)
    probe = tempfile.mkdtemp(prefix=".ios6-symlink-test-", dir=base)
    p = Path(probe)
    target, link = p / "target", p / "link"
    try:
        target.write_text("test")
        link.symlink_to("target")
        return link.is_symlink()
    except OSError:
        return False
    finally:
        # Only names in our newly created private probe directory.
        if link.is_symlink():
            link.unlink()
        if target.is_file():
            target.unlink()
        p.rmdir()


def _source_entries(root):
    manifest = root / "manager" / "workspace-files.txt"
    for raw in manifest.read_text().splitlines():
        relative = Path(raw)
        if not raw or relative.is_absolute() or ".." in relative.parts or relative.parts[0] in DATA_DIRS:
            raise ValueError("Invalid source manifest entry: " + raw)
        if relative.name.lower() in SENSITIVE_NAMES or relative.suffix.lower() in SENSITIVE_SUFFIX:
            raise ValueError("Sensitive source path: " + raw)
        src = root / relative
        # Refuse symlinks and anything resolving outside the repository.
        if not src.is_file() or src.is_symlink() or root not in src.resolve().parents:
            raise ValueError("Source unavailable or unsafe: " + raw)
        yield relative, src


def create(source, selected, allow_image=False):
    source, selected = Path(source).resolve(), Path(selected).resolve()
    status = inspect(selected)
    if not status["ready"]:
        raise OSError("Selected folder is not writable or below 30 GiB")
    entries = list(_source_entries(source))
    # A new dot-owned task subdirectory. Never reuse or overwrite a prior directory.
    container = Path(tempfile.mkdtemp(prefix="iOS6-Manager-", dir=selected))
    work = container / "project"
    backing = None
    image = None
    # exFAT implementations may emulate symlinks but cannot reliably provide
    # POSIX ownership and permission semantics needed for the rootfs staging.
    native = not needs_native_image(selected) and _symlink_supported(container)
    if native:
        work.mkdir()
    elif sys.platform == "darwin" and allow_image:
        # exFAT cannot preserve the filesystem symlinks required by the build.
        # Create a NEW sparse image file; never format or repartition the disk.
        image = container / "Workspace.sparseimage"
        size = max(MIN_GIB + 2, min(64, int(status["free"])))
        subprocess.run(["/usr/bin/hdiutil", "create", "-size", str(size) + "g",
                        "-type", "SPARSE", "-fs", "APFS", "-volname", "iOS6 Manager Workspace",
                        str(image)], check=True, capture_output=True, timeout=180)
        # macOS may reject mountpoints on exFAT itself. Ask Disk Arbitration to
        # mount this newly-created image normally, and use only its returned mount.
        result = subprocess.run(["/usr/bin/hdiutil", "attach", "-nobrowse", "-plist", str(image)],
                                check=True, capture_output=True, timeout=180)
        mounts = [Path(e["mount-point"]) for e in plistlib.loads(result.stdout).get("system-entities", [])
                  if e.get("mount-point")]
        if len(mounts) != 1 or not os.path.ismount(mounts[0]):
            raise OSError("Không xác định được điểm gắn ảnh APFS mới: " + str(image))
        work = mounts[0] / "project"
        work.mkdir()
        backing = selected
    else:
        raise OSError("Selected volume does not support symbolic links; select APFS or a suitable filesystem")
    if not inspect(work, backing=backing)["ready"]:
        raise OSError("New workspace does not have 30 GiB usable space")
    for relative, src in entries:
        dst = work / relative
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
    (work / "work").mkdir(exist_ok=True)
    if backing is not None:
        (work / "work" / "storage.json").write_text(json.dumps({"backing": str(backing), "image": str(image)}))
    return work
