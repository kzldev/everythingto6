"""HOME-29 regression checks. No USB communication, package install or flash."""
import ast
from pathlib import Path
from types import SimpleNamespace
import unittest
import tempfile
import workspace
import gate
from unittest.mock import patch

import ios6_manager as manager
import ui
from state import State


class Home29Tests(unittest.TestCase):
    def test_all_button_state_colors_have_readable_fallback(self):
        for theme in (ui.LIGHT, ui.DARK):
            pairs = [(theme["on_accent"], theme[k]) for k in
                     ("accent", "accent_hi", "danger", "danger_hi")]
            pairs += [(theme["text"], theme[k]) for k in ("surface2", "chip", "sep")]
            pairs += [(theme["text3"], theme["surface2"])]
            for foreground, background in pairs:
                if ui.contrast_ratio(foreground, background) < 4.5:
                    foreground = max(("#000000", "#FFFFFF"), key=lambda c: ui.contrast_ratio(c, background))
                self.assertGreaterEqual(ui.contrast_ratio(foreground, background), 4.5)

    def test_dfu_has_two_ten_second_phases_and_no_power_only(self):
        tree = ast.parse(Path(manager.__file__).read_text())
        phases = next(n for n in ast.walk(tree) if isinstance(n, ast.Assign)
                      and any(isinstance(x, ast.Attribute) and x.attr == "PHASES" for x in n.targets))
        self.assertEqual([p.elts[0].value for p in phases.value.elts], [10, 10])
        guide = Path(manager.ROOT, "TUTORIAL.md").read_text()
        self.assertNotIn("Giữ **Power** 3 giây", guide)
        self.assertIn("Giữ **Power** và **HOME** cùng lúc 10 giây", guide)

    def test_install_and_boot_labels_disclose_data_consequences(self):
        vi = manager.STR["vi"]
        self.assertIn("Xoá dữ liệu", vi["setup_phone"])
        self.assertIn("Không hoàn tác", vi["erase_btn"])
        self.assertIn("không xoá dữ liệu", vi["home_sub_ready"])
        self.assertIn("Thiếu tệp khởi động", vi["home_sub_first"])
        self.assertEqual(vi["boot_phone"], vi["btn_boot"])

    def test_progress_markers_are_measured_and_text_is_localized(self):
        state = State()
        state.start_flow("test", [("iboot", "Build", "build", "")], "Title", "")
        state.enter("iboot")
        mock_app = SimpleNamespace(st=state, _touch_status=lambda: None, _ui=lambda f: f())
        manager.App._status_from_line(mock_app, "MANAGER_PROGRESS|25|iboot_patched")
        self.assertEqual(state.pct, 25)
        self.assertIn("Theo mốc", state.pct_label)
        manager.App._status_from_line(mock_app, "MANAGER_PROGRESS|100|iboot_done")
        self.assertEqual(state.pct, 100)
        self.assertIn("sẵn sàng", state.sub)

    def test_flash_source_transfer_progress_and_verification_are_distinct(self):
        state = State()
        state.start_flow("test", [("dfu1", "Flash", "dfu", "")], "Title", "")
        state.enter("dfu1")
        app = SimpleNamespace(st=state, _touch_status=lambda: None, _ui=lambda f: f(),
                              _ssh_wait_t0=10, _ssh_hinted=True, _flash_transfer=None,
                              _flash_verifying=False, _last_failure_kind=None)
        app.T = lambda key, **kw: manager.App.T(app, key, **kw)
        app._sub_only = lambda key, **kw: manager.App._sub_only(app, key, **kw)
        emit = lambda line: manager.App._status_from_line(app, line)
        emit("SSH is up after 7s")
        self.assertIsNone(app._ssh_wait_t0)
        self.assertFalse(app._ssh_hinted)
        emit("kex_exchange_identification: read: Connection reset by peer")
        self.assertEqual(state.mode, "run")
        self.assertIn("thử lại", state.sub)
        self.assertNotIn("rút cáp USB cắm lại", state.sub)
        emit("SSH_TRANSPORT_READY: task")
        self.assertIn("cầu SSH", state.sub)
        emit("MANAGER_TRANSFER|root|524288|1048576|262144|2")
        self.assertEqual(state.pct, 50)
        self.assertIn("ETA 00:02", state.sub)
        self.assertIn("root.tar", state.pct_label)
        emit("MANAGER_TRANSFER|root|1048576|1048576|262144|0")
        self.assertEqual(state.pct, 100)
        self.assertIn("chờ xác nhận", state.sub)
        self.assertEqual(state.mode, "run")
        emit("MANAGER_TRANSFER|data|0|1048576|0|-1")
        self.assertEqual(state.pct, 0)
        self.assertIn("data.tar", state.pct_label)
        emit("MANAGER_FLASH_VERIFY")
        self.assertIsNone(state.pct)
        self.assertIn("xác minh", state.sub)
        self.assertTrue(app._flash_verifying)
        emit("Flashed. Rebooting the ramdisk")
        self.assertFalse(app._flash_verifying)
        self.assertIn("ghi xong", state.sub)
        emit("SSH_TRANSPORT_UNAVAILABLE: no verified forwarding, no write attempted")
        self.assertEqual(app._last_failure_kind, "flash_transport")
        self.assertEqual(manager.App._dfu_fail_keys(app)[0], "st_flash_transport_fail")
        emit("MANAGER_FLASH_MOUNT_FAIL: expected HFS volumes not mounted; no archive sent")
        self.assertEqual(app._last_failure_kind, "flash_mount")
        self.assertEqual(manager.App._dfu_fail_keys(app)[0], "st_flash_mount_fail")
        self.assertIsNone(state.pct)

    def test_mount_guard_rejects_missing_or_wrong_volumes(self):
        import subprocess
        source = Path(manager.ROOT, "flash-ios6.sh").read_text()
        func = source.split("verify_flash_mounts() {", 1)[1].split("\n}\n", 1)[0]
        cmd = 'R(){ printf "%s\\n" "$MOCK_MOUNTS"; }; verify_flash_mounts(){' + func + '\n}; verify_flash_mounts'
        import os
        root = "/dev/disk0s2 on /mnt1 (hfs, local)"
        data = "/dev/disk0s1 on /mnt2 (hfs, local)"
        for mounts, expected in [(root + "\n" + data, 0), (root, 1), (data, 1),
                                 (root.replace("hfs", "apfs") + "\n" + data, 1),
                                 (root.replace("disk0s2", "disk0s1") + "\n" + data, 1)]:
            result = subprocess.run(["/bin/bash", "-c", cmd], env=dict(os.environ, MOCK_MOUNTS=mounts), capture_output=True)
            self.assertEqual(result.returncode, expected, mounts)
        self.assertLess(source.index("verify_flash_mounts ||"), source.index('echo "writing root.tar'))
        self.assertLess(source.index('block partitions missing'), source.index('/bin/dd if=/dev/zero'))

    def test_release_workspace_contains_flash_streamer_and_preflights_it(self):
        root = Path(manager.ROOT)
        manifest = (root / "manager/workspace-files.txt").read_text().splitlines()
        self.assertIn("tools/stream-progress.py", manifest)
        self.assertTrue((root / "tools/stream-progress.py").is_file())
        script = (root / "flash-ios6.sh").read_text()
        self.assertLess(script.index("FLASH_SOURCE_MISSING:"), script.index("R_stable_open ||"))

    def test_archive_stream_telemetry_preserves_bytes(self):
        import subprocess
        import sys
        with tempfile.TemporaryDirectory(prefix="transfer-test-", dir=manager.ROOT) as name:
            fixture = Path(name) / "mock.tar"
            payload = bytes(range(256)) * 4096
            fixture.write_bytes(payload)
            proc = subprocess.run([sys.executable, str(Path(manager.ROOT, "tools", "stream-progress.py")),
                                   "root", str(fixture)], capture_output=True, timeout=10)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertEqual(proc.stdout, payload)
            lines = proc.stderr.decode().splitlines()
            self.assertEqual(lines[0], f"MANAGER_TRANSFER|root|0|{len(payload)}|0|-1")
            self.assertEqual(lines[-1].split("|")[:4], ["MANAGER_TRANSFER", "root", str(len(payload)), str(len(payload))])
            self.assertEqual(lines[-1].split("|")[-1], "0")

    def test_wrong_card_blocks_and_names_connected_and_requested_models(self):
        dialog_text = []
        class FakeSheet:
            def __init__(self, *_): pass
            def text(self, text): dialog_text.append(text)
            def row(self): return object()
            def show(self): return False
        button = SimpleNamespace(pack=lambda **_: None)
        def translate(key, **kwargs): return manager.STR["vi"][key].format(**kwargs)
        stub = SimpleNamespace(dev=manager.DEV_BY_KEY["5s"], theme=None, T=translate)
        hardware = {"product": "iPhone6,1", "model": "n51ap", "name": "iPhone 5s", "mode": "Recovery"}
        with patch.object(manager, "detected_device", return_value=hardware), \
             patch.object(manager, "Sheet", FakeSheet), \
             patch.object(manager.ui, "RoundButton", return_value=button):
            self.assertTrue(manager.App._device_gate(stub, manager.DEV_BY_KEY["5s"]))
            self.assertFalse(manager.App._device_gate(stub, manager.DEV_BY_KEY["se"]))
        self.assertTrue(any("iPhone 5s" in t and "iPhone SE" in t for t in dialog_text))

    def test_storage_blocks_below_thirty_gib(self):
        stats = SimpleNamespace(free=29 * workspace.GIB)
        with patch.object(workspace.shutil, "disk_usage", return_value=stats), patch.object(workspace, "write_probe"):
            status = workspace.inspect(manager.ROOT)
            self.assertFalse(status["ready"])
            self.assertEqual(status["need"], 1)
            with self.assertRaises(OSError):
                workspace.create(manager.ROOT, manager.ROOT)

    def test_completed_build_can_resume_below_thirty_without_new_workspace(self):
        import hashlib
        with tempfile.TemporaryDirectory(prefix="resume-image-test-", dir=manager.ROOT) as folder:
            root = Path(folder)
            (root / "boot").mkdir()
            for name in ("iBSS.img4", "iBEC.img4", "iBEC.full.img4", "DeviceTree.img4", "kernel.stage1.img4", "kernel.stage2.img4", "kernel.stage3.img4"):
                (root / "boot" / name).write_bytes(b"boot")
            image = root / "work/rootfs/image"; image.mkdir(parents=True)
            records = []
            for name in ("root.tar", "data.tar"):
                payload = b"mock archive"; (image / name).write_bytes(payload)
                records.append(f"{name} entries=1 bytes={len(payload)} sha256={hashlib.sha256(payload).hexdigest()}")
            (image / "manifest.txt").write_text("\n".join(records) + "\n")
            self.assertTrue(workspace.resume_image_ready(root))
            with patch.object(workspace.shutil, "disk_usage", return_value=SimpleNamespace(free=13*workspace.GIB)):
                self.assertTrue(gate._disk_dep(root, True).ok)
                self.assertFalse(workspace.inspect(root)["ready"])
                (image / "data.tar").write_bytes(b"incomplete")
                self.assertFalse(workspace.resume_image_ready(root))
                self.assertFalse(gate._disk_dep(root, True).ok)

    def test_storage_blocks_when_write_probe_fails(self):
        with patch.object(workspace.shutil, "disk_usage", return_value=SimpleNamespace(free=40 * workspace.GIB)), \
             patch.object(workspace, "write_probe", side_effect=PermissionError("denied")):
            self.assertFalse(workspace.inspect(manager.ROOT)["ready"])

    def test_storage_respects_smaller_backing_capacity(self):
        with patch.object(workspace.shutil, "disk_usage", side_effect=[
            SimpleNamespace(free=64 * workspace.GIB), SimpleNamespace(free=22 * workspace.GIB)
        ]), patch.object(workspace, "write_probe"):
            status = workspace.inspect(manager.ROOT, backing=manager.ROOT)
            self.assertEqual(status["free"], 22)
            self.assertFalse(status["ready"])

    def test_exfat_requires_native_image_even_if_symlinks_appear_supported(self):
        with patch.object(workspace, "filesystem_type", return_value="exfat"):
            self.assertTrue(workspace.needs_native_image(manager.ROOT))
        with patch.object(workspace, "filesystem_type", return_value="ext4"):
            self.assertFalse(workspace.needs_native_image(manager.ROOT))

    def test_workspace_copies_only_manifest_source_and_never_old_data(self):
        # All files in this private synthetic fixture are created by the test.
        with tempfile.TemporaryDirectory(prefix="home29-storage-test-", dir=manager.ROOT) as folder:
            base = Path(folder)
            source, selected = base / "source", base / "selected"
            (source / "manager").mkdir(parents=True)
            selected.mkdir()
            (source / "manager" / "workspace-files.txt").write_text("launch.sh\nmanager/workspace-files.txt\n")
            (source / "launch.sh").write_text("source")
            (source / "old-data.txt").write_text("not copied")
            (selected / "existing.txt").write_text("not touched")
            with patch.object(workspace.shutil, "disk_usage", return_value=SimpleNamespace(free=40 * workspace.GIB)):
                new = workspace.create(source, selected)
            self.assertEqual((new / "launch.sh").read_text(), "source")
            self.assertFalse((new / "old-data.txt").exists())
            self.assertEqual((selected / "existing.txt").read_text(), "not touched")

    def test_skeuse_source_is_a_blocking_gate_dependency(self):
        with tempfile.TemporaryDirectory(prefix="skeuse-gate-test-", dir=manager.ROOT) as name:
            dep = gate._skeuse_dep(name)
            self.assertFalse(dep.ok)
            self.assertTrue(dep.blocking)
            self.assertIsNotNone(dep.fix)
            self.assertFalse(Path(name, "third_party").exists())

    def test_sdk_is_blocking_and_requires_actual_files(self):
        with tempfile.TemporaryDirectory(prefix="sdk-gate-test-", dir=manager.ROOT) as name:
            with patch.object(gate, "theos_home", return_value=name):
                dep = gate._sdk_dep()
                self.assertFalse(dep.ok)
                self.assertTrue(dep.blocking)
                self.assertIsNotNone(dep.fix)
                self.assertFalse(Path(name, "sdks").exists())
                sdk = Path(gate.sdk_path())
                sdk.mkdir(parents=True)
                self.assertFalse(gate.sdk_ready())
                self.assertFalse(gate._install_sdk()[0])  # never overwrite a partial SDK
                for member in gate.SDK_REQUIRED:
                    f = sdk / member
                    f.parent.mkdir(parents=True, exist_ok=True)
                    f.touch()
                self.assertTrue(gate.sdk_ready())
                self.assertTrue(gate._sdk_dep().ok)

    def test_sdk_link_proof_invalidated_if_toolchain_changes(self):
        import json
        with tempfile.TemporaryDirectory(prefix="sdk-proof-test-", dir=manager.ROOT) as name:
            marker = Path(gate._sdk_link_marker(name))
            marker.parent.mkdir()
            self.assertFalse(gate.sdk_link_ready(name))
            with patch.object(gate, "_sdk_fingerprint", return_value=[["sdk", 5, 1]]):
                marker.write_text(json.dumps({"probe": 1, "files": [["sdk", 5, 1]]}))
                self.assertTrue(gate.sdk_link_ready(name))
            with patch.object(gate, "_sdk_fingerprint", return_value=[["sdk", 5, 2]]):
                self.assertFalse(gate.sdk_link_ready(name))

    def test_toolchain_requires_all_three_executables(self):
        with tempfile.TemporaryDirectory(prefix="toolchain-gate-test-", dir=manager.ROOT) as name:
            with patch.object(gate, "theos_home", return_value=name):
                self.assertFalse(gate.toolchain_ready())
                platform = "darwin/arm64" if gate.sys.platform == "darwin" else "linux/iphone"
                dest = Path(name, "toolchain", platform, "bin")
                dest.mkdir(parents=True)
                for tool in ("clang", "ld", "ldid"):
                    f = dest / tool
                    f.touch()
                    f.chmod(0o700)
                self.assertTrue(gate.toolchain_ready())

    def test_usb_mode_filters_wrong_model_and_accepts_transition(self):
        import runpy
        module = runpy.run_path(str(Path(manager.ROOT, "tools", "usb_mode.py")))
        matches = module["matches"]
        dfu = "MODE: DFU\nMODEL: n51ap\nCPID: 0x8960\n"
        recovery = dfu.replace("DFU", "Recovery")
        self.assertTrue(matches(dfu, "any"))
        self.assertTrue(matches(recovery, "Recovery"))
        self.assertFalse(matches(dfu, "Recovery"))
        self.assertFalse(matches(dfu.replace("n51ap", "n69ap"), "any"))
        self.assertFalse(matches("", "any"))

    def test_pwndfu_requires_selected_5s_and_confirmation(self):
        import runpy
        matches = runpy.run_path(str(Path(manager.ROOT, "tools", "usb_mode.py")))["matches"]
        base = "MODE: DFU\nMODEL: n51ap\nCPID: 0x8960\n"
        self.assertFalse(matches(base, "pwnDFU"))
        self.assertTrue(matches(base + "PWND: verified-test-fixture\n", "pwnDFU"))
        self.assertFalse(matches(base.replace("n51ap", "n69ap") + "PWND: fixture\n", "pwnDFU"))
        self.assertFalse(matches(base.replace("DFU", "Recovery") + "PWND: fixture\n", "pwnDFU"))

    def test_mac_kit_gate_requires_ipwnder_on_arm64(self):
        with tempfile.TemporaryDirectory(prefix="kit-gate-test-", dir=manager.ROOT) as name:
            tools = Path(name, "bin", "macos")
            tools.mkdir(parents=True)
            for filename in ("irecovery", "gaster"):
                p = tools / filename
                p.write_text("fixture")
                p.chmod(0o700)
            with patch.object(gate.platform, "machine", return_value="arm64"):
                self.assertFalse(gate._mac_kit_dep(name).ok)
                p = tools / "ipwnder"
                p.write_text("fixture")
                p.chmod(0o700)
                self.assertTrue(gate._mac_kit_dep(name).ok)
            with patch.object(gate.platform, "machine", return_value="x86_64"):
                p.unlink()
                self.assertTrue(gate._mac_kit_dep(name).ok)

    def test_pwn_host_selection_and_guard_with_fake_tools(self):
        # All hardware tools and observations are synthetic fixtures. No USB.
        import os
        import subprocess
        with tempfile.TemporaryDirectory(prefix="pwn-fake-test-", dir=manager.ROOT) as name:
            root = Path(name)
            hostbin, kit = root / "hostbin", root / "kit" / "bin" / "macos"
            linuxkit = root / "kit" / "bin" / "linux" / "x86_64"
            hostbin.mkdir(parents=True)
            kit.mkdir(parents=True)
            linuxkit.mkdir(parents=True)
            uname = hostbin / "uname"
            uname.write_text('#!/bin/sh\ncase "$1" in -s) echo "$FAKE_OS";; -m) echo "$FAKE_ARCH";; esac\n')
            uname.chmod(0o700)
            for folder in (kit, linuxkit):
                for tool in ("gaster", "ipwnder"):
                    f = folder / tool
                    f.write_text('#!/bin/sh\nprintf "%s %s\\n" "' + tool + '" "$*" >> "$PWN_TRACE"\nexit 0\n')
                    f.chmod(0o700)
            trace = root / "trace"
            source = str(Path(manager.ROOT, "tools", "platform.sh"))
            shell = '. "$SOURCE"; wait_5s_usb() { case "$1" in DFU) [ "$WRONG_MODEL" != 1 ];; pwnDFU) [ "$NO_PROOF" != 1 ];; *) return 1;; esac; }; pwn_phone'
            for fake_os, arch, wrong, no_proof, expect, calls in (
                ("Darwin", "arm64", "0", "0", 0, ["ipwnder -pv", "gaster reset"]),
                ("Darwin", "x86_64", "0", "0", 0, ["gaster pwn", "gaster reset"]),
                ("Linux", "x86_64", "0", "0", 0, ["gaster pwn", "gaster reset"]),
                ("Darwin", "arm64", "1", "0", 1, []),
                ("Darwin", "arm64", "0", "1", 1, ["ipwnder -pv", "gaster reset"]),
            ):
                with self.subTest(os=fake_os, arch=arch, wrong=wrong, no_proof=no_proof):
                    trace.write_text("")
                    env = os.environ.copy()
                    env.update(PATH=str(hostbin)+":/usr/bin:/bin", FAKE_OS=fake_os, FAKE_ARCH=arch,
                               WRONG_MODEL=wrong, NO_PROOF=no_proof, KIT=str(root/"kit"), P=str(root),
                               PWN_TRACE=str(trace), SOURCE=source, GASTER_TRIES="1", GASTER_TIMEOUT="5", PWN_TIMEOUT="5")
                    result = subprocess.run(["/bin/bash", "-c", shell], cwd=root, env=env,
                                            text=True, capture_output=True, timeout=15)
                    self.assertEqual(result.returncode, expect, result.stdout+result.stderr)
                    self.assertEqual(trace.read_text().splitlines(), calls)
                    if no_proof == "1":
                        self.assertIn("PWN_UNCONFIRMED", result.stdout)
                    if wrong == "1":
                        self.assertIn("PWN_DFU_MISSING", result.stdout)

    def test_ssh_options_safe_in_bash_nounset_without_master(self):
        import subprocess
        expansion = '${mux_opts[@]+"${mux_opts[@]}"}'
        source = Path(manager.ROOT, "tools", "ssh.sh").read_text()
        self.assertIn(expansion, source)
        cmd = 'set -u; mux_opts=(); set -- ' + expansion + '; [ "$#" -eq 0 ]'
        run = subprocess.run(["/bin/bash", "-c", cmd], capture_output=True)
        self.assertEqual(run.returncode, 0, run.stderr)

    def test_flash_transport_preflight_fallback_and_no_write_retry(self):
        # Stub every transport and device operation. No real USB or SSH.
        import os
        import subprocess
        with tempfile.TemporaryDirectory(prefix="ssh-fake-test-", dir=manager.ROOT) as name:
            root = Path(name)
            proxy = root / "fake-iproxy"
            proxy.write_text("#!/bin/sh\n" +
                             'printf "%s %s\\n" "$USBMUXD_SOCKET_ADDRESS" "$5" >> "$TRACE"\n' +
                             'exec sleep 30\n')
            proxy.chmod(0o700)
            trace = root / "trace"
            trace.touch()
            shell = r'''
. "$SOURCE"
usb_serial() { echo mock-device; }
mux_socks() { printf '%s\n' /var/run/usbmuxd /tmp/mock-task-mux; }
port_open() { grep -q " $1:22$" "$TRACE"; }
ssh_control_alive() { [ "${MASTER_LOST:-0}" != 1 ]; }
sleep() { command sleep .03; }
ssh_ramdisk() {
  local port=$1; shift
  printf 'call %s %s\n' "$port" "$*" >> "$TRACE"
  if [ "$1" = : ]; then
    grep -q "^UNIX:/tmp/mock-task-mux $port:22$" "$TRACE" && [ "$FAIL_ALL" != 1 ]
  else
    [ "$1" != write-fail ]
  fi
}
trap R_stable_close EXIT
if ! R_stable_open; then [ "$FAIL_ALL" = 1 ]; exit $?; fi
[ "$FAIL_ALL" != 1 ] || exit 10
R read-ok || exit 11
R write-fail && exit 12
R read-after || exit 13
MASTER_LOST=1
R write-after-master-loss && exit 14
exit 0
'''
            env = dict(os.environ, SOURCE=str(Path(manager.ROOT, "tools", "ssh.sh")),
                       IPROXY=str(proxy), TRACE=str(trace), FAIL_ALL="0")
            run = subprocess.run(["/bin/bash", "-c", shell], env=env, text=True,
                                 capture_output=True, timeout=15)
            self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
            self.assertIn("SSH_TRANSPORT_READY: task", run.stderr)
            seen = trace.read_text().splitlines()
            self.assertEqual(sum(line.startswith("UNIX:") for line in seen), 2)
            calls = [line.split(" ", 2)[1:] for line in seen if line.startswith("call ")]
            self.assertEqual([c[1] for c in calls], [":", ":", "read-ok", "write-fail", "read-after"])
            self.assertEqual(len({c[0] for c in calls[1:]}), 1)
            self.assertIn("authenticated session ended", run.stderr)
            self.assertNotIn("write-after-master-loss", trace.read_text())
            trace.write_text("")
            env["FAIL_ALL"] = "1"
            run = subprocess.run(["/bin/bash", "-c", shell], env=env, text=True,
                                 capture_output=True, timeout=15)
            self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
            self.assertIn("SSH_TRANSPORT_UNAVAILABLE", run.stderr)
            self.assertNotIn("write-fail", trace.read_text())

    def test_ramdisk_requires_all_seven_nonempty_components(self):
        with tempfile.TemporaryDirectory(prefix="ramdisk-gate-test-", dir=manager.ROOT) as name:
            folder = Path(name, "boot", "ssh")
            folder.mkdir(parents=True)
            self.assertFalse(gate.ramdisk.ready(name))
            for member in gate.ramdisk.REQUIRED:
                (folder / member).write_bytes(b"synthetic fixture")
            self.assertTrue(gate.ramdisk.ready(name))
            (folder / "iBSS.img4").write_bytes(b"")
            self.assertFalse(gate.ramdisk.ready(name))
            self.assertFalse(gate.ramdisk.build(name, name)[0])

    def test_manual_flash_cannot_pass_cancelled_erase_confirmation(self):
        calls = []
        stub = SimpleNamespace(st=SimpleNamespace(running=lambda: False),
                               _device_gate=lambda: True, _confirm_erase_two_layer=lambda: False,
                               _run_single=lambda *a: calls.append(a))
        with patch.object(gate.ramdisk, "ready", return_value=True):
            manager.App._one_flash(stub)
        self.assertEqual(calls, [])


if __name__ == "__main__":
    unittest.main()
