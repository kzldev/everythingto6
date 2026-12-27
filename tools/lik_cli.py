#!/usr/bin/env python3
"""Headless driver over Legacy iOS Kit's restore.sh (old-menu mode, via a pty).

Works with both Olsro's fork (https://github.com/Olsro/Legacy-iOS-Kit) and
LukeZGD's upstream (https://github.com/LukeZGD/Legacy-iOS-Kit).

Commits: doctor, update, restore (SHSH blobs), sshrd, jailbreak, shsh.
Emits log lines plus @@step / @@progress / @@result markers for the iOS 6 Manager.
"""
import argparse
import os
import pty
import re
import select
import shutil
import signal
import subprocess
import sys
import time

MENU_LINE = re.compile(r"(\d+)\)\s*(.*?)(?=\s{2,}\d+\)|$)")
YESNO = re.compile(r"\((Y/n|y/N)\):?\s*$")
PAUSE = "Press Enter/Return to continue"


def emit(s):
    try:
        print(str(s), flush=True)
    except BrokenPipeError:
        raise SystemExit(0)


def marker(kind, value=""):
    emit(f"@@{kind} {value}".rstrip())


def find_kit():
    return os.environ.get("LEGACY_KIT_DIR") or os.environ.get("KIT") or os.path.expanduser("~/Legacy-iOS-Kit")


def git(kit, *args):
    try:
        return subprocess.run(["git", "-C", kit, *args], text=True, capture_output=True, timeout=60)
    except Exception as ex:
        return subprocess.CompletedProcess(["git"], 1, "", str(ex))


def blobs_for(kit, device=None):
    d = os.path.join(kit, "saved", "shsh")
    if not os.path.isdir(d):
        return []
    out = []
    for f in sorted(os.listdir(d)):
        p = os.path.join(d, f)
        if os.path.isfile(p) and "shsh" in f.lower() and (not device or device in f or device.lower() in f.lower()):
            out.append(p)
    return out


def cmd_doctor(kit, a):
    restore_sh = os.path.join(kit, "restore.sh")
    ok = os.path.isfile(restore_sh)
    flavor = "Olsro fork, dualboot" if "Olsro" in a.repo else "LukeZGD upstream"
    emit(f"Legacy iOS Kit ({flavor}): {kit}")
    emit(f"restore.sh: {'found' if ok else 'missing'}")
    if ok:
        r = git(kit, "rev-parse", "--short", "HEAD")
        if r.returncode == 0:
            emit(f"git revision: {r.stdout.strip()}")
            b = git(kit, "rev-parse", "--abbrev-ref", "HEAD")
            if b.returncode == 0:
                emit(f"branch: {b.stdout.strip()}")
    bindir = os.path.join(kit, "bin", "macos" if sys.platform == "darwin" else "linux")
    emit(f"tools ({os.path.basename(bindir)}): {'present' if os.path.isdir(bindir) else 'missing'}")
    blobs = blobs_for(kit)
    emit(f"saved SHSH blobs: {len(blobs)}")
    for b in blobs[-5:]:
        emit("  " + os.path.basename(b))
    if not ok:
        marker("result", "error")
        return 1
    marker("result", "ok")
    return 0


def cmd_update(kit, a):
    marker("step", "0")
    marker("headline", "Updating Legacy iOS Kit|Fetching the latest restore.sh and resources.")
    if not os.path.isdir(kit):
        os.makedirs(os.path.dirname(os.path.abspath(kit)) or ".", exist_ok=True)
        r = subprocess.run(["git", "clone", "--depth", "1", a.repo, kit])
        if r.returncode != 0:
            marker("result", "error")
            return 1
    elif not os.path.isdir(os.path.join(kit, ".git")):
        emit(f"{kit} is not a git checkout; update it by hand.")
        marker("result", "error")
        return 1
    else:
        r = git(kit, "pull", "--ff-only")
        if r.stdout:
            emit(r.stdout.rstrip())
        if r.stderr:
            emit(r.stderr.rstrip())
        if r.returncode != 0:
            emit("git pull failed.")
            marker("result", "error")
            return 1
    marker("step", "4")
    marker("progress", "100|Kit updated")
    marker("result", "ok")
    return 0


class Driver:
    def __init__(self, kit, script, device, ecid, plan, yes=True, ipsw=None, shsh=None, extra=None, tag=""):
        self.kit = kit
        self.script = script
        self.device = device
        self.ecid = ecid
        self.plan = list(plan)
        self.yes = yes
        self.ipsw = os.path.abspath(ipsw) if ipsw else None
        self.shsh = os.path.abspath(shsh) if shsh else None
        self.extra = list(extra or [])
        self.tag = tag
        self.ipsw_base = os.path.basename(self.ipsw) if self.ipsw else None
        self.shsh_link = None
        self.version = self._version_from_ipsw()
        self.master = None
        self.p = None
        self.failed = False
        self.menu_seen = 0
        self.done = False
        self.recent = []

    def _version_from_ipsw(self):
        if not self.ipsw:
            return None
        m = re.search(r"_(\d+(?:\.\d+)+)_", self.ipsw_base)
        return m.group(1) if m else None

    def _stage_ipsw(self):
        if not self.ipsw:
            return
        base = self.ipsw_base
        dst = os.path.join(self.kit, base)
        if not os.path.exists(dst) and not os.path.islink(dst):
            try:
                os.symlink(self.ipsw, dst)
            except OSError:
                pass
        if not re.search(rf"{re.escape(self.device)}.*restore\.ipsw$", base, re.I):
            alt = f"{self.device}_{self.version or 'lik'}_Restore.ipsw"
            if alt.lower() == base.lower():
                alt = "iPhone6,1_lik_Restore.ipsw"
            dst2 = os.path.join(self.kit, alt)
            if not os.path.exists(dst2) and not os.path.islink(dst2):
                try:
                    os.symlink(self.ipsw, dst2)
                except OSError:
                    pass
            self.ipsw_base = alt

    def _stage_shsh(self):
        if not self.shsh or self.shsh_link or not self.ecid:
            return
        d = os.path.join(self.kit, "saved", "shsh")
        os.makedirs(d, exist_ok=True)
        name = f"{self.ecid}_{self.device}_{self.version or 'lik'}_lik_{os.path.basename(self.shsh)}"
        dst = os.path.join(d, name)
        if not os.path.exists(dst) and not os.path.islink(dst):
            try:
                os.symlink(self.shsh, dst)
            except OSError:
                pass
        self.shsh_link = name

    def _on_line(self, line):
        self.recent.append(line)
        if len(self.recent) > 60:
            self.recent = self.recent[-60:]
        if self.ecid is None:
            m = re.search(r"ECID:\s*(\d+)", line)
            if m:
                self.ecid = m.group(1)
                self._stage_shsh()
        if self.tag == "restore":
            if "DFU" in line and ("mode" in line.lower() or "enter" in line.lower()):
                marker("step", "2")
            elif "Start Restore" in line or "Restoring" in line:
                marker("step", "3")
        elif self.tag == "sshrd":
            if "Loading" in line or "ramdisk" in line.lower():
                marker("step", "3")
        if PAUSE in line:
            self._answer("")

    def _options(self):
        opts = {}
        for ln in self.recent:
            for m in MENU_LINE.finditer(ln):
                num, label = int(m.group(1)), m.group(2).strip()
                if label:
                    opts[num] = label
        return opts

    def _pick(self, opts):
        if self.plan:
            want = self.plan[0]
            if want == "@ipsw":
                for n, l in opts.items():
                    if os.path.basename(l.strip()) == self.ipsw_base:
                        self.plan.pop(0)
                        return n
                for n, l in opts.items():
                    if l.strip() == "Enter Path":
                        self.plan.pop(0)
                        return n
                return None
            if want == "@shsh":
                for n, l in opts.items():
                    if self.shsh_link and self.shsh_link in l:
                        self.plan.pop(0)
                        return n
                for n, l in opts.items():
                    if l.strip() == "Enter Path":
                        self.plan.pop(0)
                        return n
                return None
            for n, l in opts.items():
                if want.lower() in l.lower():
                    self.plan.pop(0)
                    return n
            if want == "Jailbreak Device" and not any("Jailbreak" in l for l in opts.values()):
                emit("Legacy iOS Kit has no 'Jailbreak Device' option for this device/version "
                     "(it is offered for 32-bit devices). Nothing was changed.")
            return None
        for safe in ("Exit", "Go Back"):
            for n, l in opts.items():
                if l.strip() == safe:
                    return n
        return None

    def _answer(self, text):
        if self.master is None:
            return
        try:
            os.write(self.master, (text + "\n").encode())
        except OSError:
            pass

    def _prompt(self, cur):
        s = cur.strip()
        if s in ("#?", "#? "):
            opts = self._options()
            if not opts:
                return False
            n = self._pick(opts)
            if n is None:
                emit("Unexpected Legacy iOS Kit menu; stopping.")
                self.failed = True
                if self.p and self.p.poll() is None:
                    try:
                        os.killpg(os.getpgid(self.p.pid), signal.SIGTERM)
                    except Exception:
                        pass
                return True
            emit(f"   -> {n}) {opts[n]}")
            self.recent = []
            self._answer(str(n))
            return True
        if "Path to Target IPSW file" in cur:
            if self.ipsw:
                self._answer(self.ipsw)
                return True
        if "Path to Target SHSH file" in cur:
            if self.shsh:
                self._answer(self.shsh)
                return True
        if YESNO.search(cur):
            self._answer("y" if self.yes else "n")
            return True
        if cur.rstrip().endswith(PAUSE + " (or press Ctrl+C to cancel)") or cur.rstrip().endswith(PAUSE):
            self._answer("")
            return True
        if "[Input] Enter device type" in cur and self.device:
            self._answer(self.device)
            return True
        if "[Input] Enter device ECID" in cur and self.ecid:
            self._answer(str(self.ecid))
            return True
        return False

    def run(self):
        self._stage_ipsw()
        args = ["bash", self.script, "--no-color", "--old-menu", f"--device={self.device}"]
        if self.ecid:
            args.append(f"--ecid={self.ecid}")
        args += self.extra
        self.master, slave = pty.openpty()
        env = dict(os.environ, TERM="dumb", COLUMNS="100", LINES="40", NO_COLOR="1")
        self.p = subprocess.Popen(args, cwd=self.kit, stdin=slave, stdout=slave, stderr=slave,
                                  env=env, close_fds=True, start_new_session=True)
        os.close(slave)
        cur = ""
        last = time.time()
        try:
            while True:
                if self.p.poll() is not None:
                    while True:
                        try:
                            r, _, _ = select.select([self.master], [], [], 0.05)
                            if not r:
                                break
                            data = os.read(self.master, 8192)
                            if not data:
                                break
                            cur += data.decode("utf-8", "replace").replace("\r\n", "\n").replace("\r", "\n")
                        except OSError:
                            break
                    break
                r, _, _ = select.select([self.master], [], [], 0.1)
                if not r:
                    if time.time() - last > 4 * 3600:
                        self.failed = True
                        break
                    continue
                try:
                    data = os.read(self.master, 8192)
                except OSError:
                    break
                if not data:
                    break
                cur += data.decode("utf-8", "replace").replace("\r\n", "\n").replace("\r", "\n")
                last = time.time()
                while "\n" in cur:
                    line, cur = cur.split("\n", 1)
                    emit(line)
                    self._on_line(line)
                if cur and self._prompt(cur):
                    cur = ""
            rc = self.p.wait()
        finally:
            try:
                os.close(self.master)
            except OSError:
                pass
        if self.failed:
            return 1
        return rc

    def stop(self):
        if self.p and self.p.poll() is None:
            try:
                os.killpg(os.getpgid(self.p.pid), signal.SIGTERM)
            except Exception:
                pass


def cmd_restore(kit, a):
    if not a.ipsw or not os.path.isfile(a.ipsw):
        emit("IPSW file not found: " + str(a.ipsw))
        marker("result", "error")
        return 1
    if not a.shsh or not os.path.isfile(a.shsh):
        emit("SHSH blob not found: " + str(a.shsh))
        marker("result", "error")
        return 1
    extra = []
    if a.skip_blob:
        extra.append("--skip-blob")
    if a.use_pwndfu:
        extra.append("--use-pwndfu")
    plan = ["Restore/Downgrade", "Other (Use SHSH Blobs)", "Select Target IPSW", "@ipsw",
            "Select Target SHSH", "@shsh", "Start Restore"]
    marker("step", "1")
    marker("headline", "Restoring with SHSH blobs|Legacy iOS Kit drives the restore; follow the DFU prompts in the log.")
    d = Driver(kit, a.script or os.path.join(kit, "restore.sh"), a.device, a.ecid, plan, a.yes,
               ipsw=a.ipsw, shsh=a.shsh, extra=extra, tag="restore")
    rc = d.run()
    if rc == 0:
        marker("step", "4")
        marker("progress", "100|Restore finished")
        marker("result", "ok")
    else:
        marker("result", "error")
    return rc


def cmd_sshrd(kit, a):
    marker("step", "2")
    marker("headline", "Booting the SSH ramdisk|Legacy iOS Kit sends its ramdisk; the SSH details are printed in the log.")
    extra = ["--sshrd"]
    if a.build_id:
        extra.append(f"--build-id={a.build_id}")
    plan = []
    d = Driver(kit, a.script or os.path.join(kit, "restore.sh"), a.device, a.ecid, plan, a.yes, extra=extra, tag="sshrd")
    rc = d.run()
    if rc == 0:
        marker("step", "3")
        marker("progress", "100|SSH ramdisk booted")
        marker("result", "ok")
    else:
        marker("result", "error")
    return rc


def cmd_jailbreak(kit, a):
    marker("step", "3")
    marker("headline", "Jailbreaking the device|Using Legacy iOS Kit's Jailbreak Device option.")
    plan = ["Jailbreak Device"]
    d = Driver(kit, a.script or os.path.join(kit, "restore.sh"), a.device, a.ecid, plan, a.yes, tag="jailbreak")
    rc = d.run()
    if rc == 0 and not d.plan:
        marker("step", "4")
        marker("progress", "100|Jailbreak finished")
        marker("result", "ok")
    else:
        marker("result", "error")
        if rc == 0:
            rc = 1
    return rc


def cmd_shsh(kit, a):
    """Save the latest signed SHSH blobs from the main menu's Save SHSH Blobs option."""
    marker("step", "0")
    marker("headline", "Saving SHSH blobs|Legacy iOS Kit reads the connected device.")
    plan = ["Save SHSH Blobs", "Latest iOS"]
    d = Driver(kit, a.script or os.path.join(kit, "restore.sh"), a.device, a.ecid, plan, a.yes, tag="shsh")
    rc = d.run()
    if rc == 0:
        marker("progress", "100|SHSH saved")
        marker("result", "ok")
    else:
        marker("result", "error")
    return rc


def main():
    ap = argparse.ArgumentParser(prog="legacy_ios_kit")
    ap.add_argument("--dir", default=find_kit())
    ap.add_argument("--repo", default="https://github.com/Olsro/Legacy-iOS-Kit")
    ap.add_argument("--script", default=None, help=argparse.SUPPRESS)
    ap.add_argument("command", choices=("doctor", "update", "restore", "sshrd", "jailbreak", "shsh"))
    ap.add_argument("--device", default=os.environ.get("LIK_DEVICE", "iPhone6,1"))
    ap.add_argument("--ecid", default=os.environ.get("LIK_ECID"))
    ap.add_argument("--ipsw")
    ap.add_argument("--shsh")
    ap.add_argument("--build-id")
    ap.add_argument("--skip-blob", action="store_true")
    ap.add_argument("--use-pwndfu", action="store_true")
    ap.add_argument("--no", action="store_true", help="answer no to yes/no prompts")
    a = ap.parse_args()
    a.yes = not a.no
    kit = os.path.abspath(a.dir)
    if a.command in ("doctor", "update"):
        return cmd_doctor(kit, a) if a.command == "doctor" else cmd_update(kit, a)
    if not os.path.isfile(os.path.join(kit, "restore.sh")):
        emit(f"Legacy iOS Kit not found at {kit} (set LEGACY_KIT_DIR or run tools/fetch-upstream.sh).")
        marker("result", "error")
        return 127
    return {"restore": cmd_restore, "sshrd": cmd_sshrd, "jailbreak": cmd_jailbreak, "shsh": cmd_shsh}[a.command](kit, a)


if __name__ == "__main__":
    raise SystemExit(main())
