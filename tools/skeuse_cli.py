#!/usr/bin/env python3
"""Headless CLI over Skeuse Manager's install/boot pipelines (no Tk).

Prints log lines, plus @@ markers the iOS 6 Manager reads:
  @@step N, @@progress pct|text, @@result ok|error|stopped
"""
import argparse
import os
import sys


def _emit(s):
    print(s, flush=True)


class HeadlessUI:
    def __init__(self, state, activation="hack", ssh_password=None):
        self.state = state
        self.activation = activation
        self.ssh_password = ssh_password
        self.failed = False
        self._subs = []
        self._names = {}

    def begin_run(self, kind):
        _emit(f"@@begin {kind}")

    def log(self, s):
        for line in str(s).splitlines() or [""]:
            _emit(line)

    def set_skipped(self, keys):
        _emit("@@skip " + ",".join(sorted(keys)))

    def pick_activation(self, options):
        from skeuse_installer import devices, stages
        dev = devices.current(self.state)
        self.state.set("mode", self.activation)
        enh = {k: True for k, _, _ in stages.ENHANCEMENTS}
        if dev.key in ("6s", "6splus"):
            enh["fullscreen"] = True
        self.state.set("enhancements", enh)
        self.log(f"Activation: {self.activation}")
        return self.activation

    def set_step(self, i):
        from skeuse_installer import stages
        keys = [k for k, _, _ in stages.STEPS]
        mapped = {"prep": 0, "build": 1, "ios15": 1, "activate": 1, "save": 1,
                  "ios1033": 3, "ios6": 3, "finish": 4}
        key = keys[i] if i < len(keys) else "done"
        _emit(f"@@step {mapped.get(key, 4)}")
        _emit(f"== step {i + 1}/{len(keys)}: {key}")

    def headline(self, title, sub=""):
        _emit(f"@@headline {title}|{sub}")

    def set_subs(self, items, active):
        if items is not None:
            self._subs = [k for k, _ in items]
            self._names = dict(items)
        if active == "done":
            _emit("   done")
        elif active:
            _emit("   > " + str(self._names.get(active, active)))

    def set_progress(self, pct, text=""):
        _emit(f"@@progress {'' if pct is None else int(pct)}|{text}")

    def say(self, title, text):
        self.log(f"[{title}] {text}")

    def confirm(self, title, text, ok="Continue", cancel_label="Cancel"):
        self.log(f"[{title}] {text} -> {ok}")
        return True

    def choice(self, title, text, options):
        return options[0][1]

    def ask_password(self):
        return self.ssh_password  # None turns SSH off

    def ask_sudo_password(self, prompt_text=""):
        return os.environ.get("SKEUSE_SUDO_PASSWORD")

    def dfu_wizard(self):
        return None

    def finished(self):
        _emit("@@progress 100|Done")
        _emit("@@result ok")

    def finished_update(self, version, booted=True):
        _emit("@@progress 100|Updated")
        _emit("@@result ok")

    def finished_check(self):
        _emit("@@result ok")

    def finished_debug(self, report_path):
        _emit(f"Debug report: {report_path}")
        _emit("@@result ok")

    def stopped(self):
        _emit("@@result stopped")

    def fatal(self, msg):
        self.failed = True
        self.log("ERROR: " + str(msg))
        _emit("@@result error")


def main():
    ap = argparse.ArgumentParser(prog="skeuse_cli")
    ap.add_argument("--dir", required=True, help="SkeuseManager checkout")
    ap.add_argument("command", choices=("doctor", "install", "boot", "check", "update", "build"))
    ap.add_argument("device", nargs="?", default="se", choices=("se", "6s", "6splus"))
    ap.add_argument("--ios", default="6", choices=("6", "7"))
    ap.add_argument("--activation", default="hack", choices=("hack", "activation"))
    ap.add_argument("--yes", action="store_true")
    a = ap.parse_args()

    sys.path.insert(0, os.path.abspath(a.dir))
    os.environ["SKEUSE_DEVICE"] = a.device
    try:
        from skeuse_installer import build, core, devices, restore, stages, toolchain
    except Exception as ex:
        _emit(f"Could not load Skeuse Manager from {a.dir}: {ex}")
        _emit("@@result error")
        return 1

    dev = devices.by_key(a.device)
    devices.select(dev)
    state = core.State()

    if a.command == "doctor":
        _emit(f"Skeuse Manager: {a.dir}")
        _emit(f"Target: {dev.name} ({dev.product_type})")
        try:
            libs = toolchain.libs_ready()
        except Exception as ex:
            libs = False
            _emit(f"helper libraries: error ({ex})")
        if libs:
            _emit("helper libraries: ready")
        else:
            _emit("helper libraries: not installed yet (run install)")
        _emit(f"data folder: {core.DATA}")
        rel = devices.installed_release(state, dev)
        _emit("installed: " + (rel if rel else "no"))
        _emit("boot files: " + ("ready" if restore.boot_files_ready(dev) else "not built yet"))
        _emit("@@result ok")
        return 0

    if a.command == "build":
        os.environ["SKEUSE_DEVICE"] = a.device
        os.environ["SKEUSE_IOS"] = a.ios
        try:
            if a.ios == "7":
                import threading
                from skeuse_installer import headless
                log = lambda s: _emit(s)
                cancel = threading.Event()

                def prog(label):
                    return lambda done, total, rate: _emit(f"  {label}: {int(done * 100 / total) if total else 0}%")
                if not toolchain.libs_ready():
                    toolchain.install_libs(log, cancel)
                se = devices.SE
                ipsw10 = toolchain.ensure_ipsw(toolchain.fw("10", se), prog("iOS 10.2.1"), cancel)
                ipsw7 = toolchain.ensure_ipsw(toolchain.IPSW7, prog("iOS 7.1.2"), cancel)
                out = build.build_ios7(ipsw10, ipsw7, log, lambda s: _emit("== " + s), cancel, prog("Skeuse"))
                _emit("BUILT " + str(out))
            else:
                from skeuse_installer import headless
                headless.build_only()
        except Exception as ex:
            _emit("ERROR: " + str(ex))
            _emit("@@result error")
            return 1
        _emit("@@progress 100|Built")
        _emit("@@result ok")
        return 0

    ui = HeadlessUI(state, a.activation, os.environ.get("SKEUSE_SSH_PASSWORD"))
    state.set("ios", a.ios)
    if a.command == "install":
        stages.Pipeline(ui, state, 0).run()
    elif a.command == "boot":
        _emit("@@step 4")
        stages.BootOnly(ui, state).run()
    elif a.command == "check":
        stages.CheckKey(ui, state).run()
    elif a.command == "update":
        stages.UpdatePhone(ui, state, None).run()
    return 1 if ui.failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
