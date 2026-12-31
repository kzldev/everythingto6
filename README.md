# iOS 6 on the iPhone 5s

iOS 6.1.4 running natively on the iPhone 5s (iPhone6,1 / n51ap, A7), a phone that shipped with iOS 7 — ported from [Skeuse](https://github.com/KiwiOnGit/Skeuse) and packaged for macOS and Linux.

**iOS 6 Manager** is the app that drives the whole job: pick the device, run the one-click setup, and follow every step in plain Vietnamese (English is one click away in the header). The raw tool log stays in a file behind "Xem chi tiết kỹ thuật" instead of scrolling past on the main screen.

| Picker | Device screen |
| --- | --- |
| ![Device picker](docs/picker.png) | ![Device screen](docs/home.png) |
| **Setup running — Build** | **Waiting for DFU** |
| ![Build state](docs/state-build.png) | ![DFU state](docs/state-dfu.png) |
| **Flash** | **First-use gate (macOS and Linux)** |
| ![Flash state](docs/state-flash.png) | ![Dependency gate](docs/gate.png) |
| **Done** | **Narrow window** |
| ![Done dialog](docs/dialog-success.png) | ![Narrow window](docs/narrow.png) |

Dark mode follows the system: ![Device picker, dark](docs/picker-dark.png)

## First run

The app checks its dependencies every time it opens (Python with Tk, Legacy iOS Kit, zstandard, free disk, USB/DFU access; on macOS also Homebrew, Xcode Command Line Tools; on Ubuntu apt, python3-tk, udev rules, usbmuxd). Anything missing shows a button to install just that item; nothing else runs until every line is green.

## What the screen tells you

- One source of truth: the stage column on the left, the headline, the step grid and the floating reminder all read the same state — there are no two counters disagreeing.
- The step grid (Chuẩn bị, Build iBoot, Build kernel, Build rootfs, Kiểm tra bộ nhớ, Flash, Boot) shows where the work really is: a spinner on the running step, a green tick when it is done, dim when not reached yet, and a red mark on failure.
- A single overall progress bar under the headline. Percentages appear only where the work is actually measurable (downloads, writes).
- Exactly three DFU rounds for the 5s — 1/3 storage check and pass one, 2/3 pass two, 3/3 first boot — each named with its purpose. A failed DFU drops back to that same round and guides you through the button timing again; nothing is re-downloaded or rebuilt.
- Activation is saved before anything is erased and restored at the end; if saving fails the run stops before the phone is wiped.
- Popups appear only when a person has to do something (DFU timing, erase confirmation, retry after an error) and once at the end, when the phone really boots.

## Read this first

## Read this first

- **Installing erases the whole phone**: iOS, all data, the partition table. Going back means a full restore.
- **Tethered.** Every cold boot needs the computer and DFU mode.
- **Only iPhone6,1 (n51ap).** The scripts refuse other models. iPhone6,2 is untested.
- **Weak security.** No working SEP, so keychain items are only obfuscated. Code signing checks are off. Do not keep real accounts or private data on it.
- Tested on one phone. No warranty.

## Status

| Part | State |
| --- | --- |
| Boot from flash, tethered | works |
| Display | works, correct colours at 640x1136 |
| 32-bit programs with 4K pages | works |
| Audio | works |
| Wi-Fi | works, also after a reboot |
| Bluetooth | works, no sound over Bluetooth yet |
| Touch | works; dying after a screen lock is fixed; `boot-ios6.sh` restarts SpringBoard after boot |
| Battery | the 10.2.1 gas gauge fills the icon and updates slowly; `BatteryHealth` reports `Fair`/`Check Battery` on the test phone and it can shut down early |
| Location | not ported |
| GPU acceleration | works: the screen and OpenGL ES 2.0 run on Apple's native A7 driver (`device/`); games not tested |
| Installing IPAs | works over USB: `./install-ipa.sh APP.ipa` (32-bit, iOS 6 or older, not App Store encrypted) |
| Music upload (Finder / iTunes) | fix staged: `itdbprepserver` restored in the rootfs and `lockdownd` signed with `com.apple.keystore.escrow.create`; rebuild and reflash to test |
| Camera | front works (preview and photos); rear takes 8 MP frames and focuses, picture not checked yet; no flash or torch |
| Touch ID | SEP runs, sensor answers and is calibrated, unlock tweak installed; enrolling a finger not tested yet |
| Video decoding | works in hardware: H.264 on the A7's own decoder, 1080p at about 97 pictures/s; MPEG-4 part not tested |
| Cellular | partly: the modem starts by itself, reads the SIM and stays registered; calls, SMS and mobile internet not tested |
| Everything else (sensors) | not tested |

Step-by-step guide (English and Tiếng Việt): [TUTORIAL.md](TUTORIAL.md).

## Manager app (macOS and Linux)

`manager/ios6_manager.py` is a multi-device Tk app in the style of Skeuse Manager (Python 3, standard library only; runs on macOS and Linux). Pick a device card, then walk through Prepare / Build / DFU / Flash / Boot with the five-step sidebar, a DFU wizard with the Power + Home countdown and a live log.

| Device card | iOS | Tool behind it |
| --- | --- | --- |
| iPhone 5s (iPhone6,1 / n51ap) | 6.1.4 | this repo's scripts |
| iPhone SE (iPhone8,4 / n69ap) | 6.1.4, 7.1.2 | [Skeuse Manager](https://github.com/KiwiOnGit/SkeuseManager) |
| iPhone 6s (iPhone8,1 / n71ap) | 6.1.4 (experimental) | Skeuse Manager |
| iPhone 6s Plus (iPhone8,2 / n66ap) | 6.1.4 (experimental) | Skeuse Manager |
| iPod touch 6 (iPod7,1 / n102ap) | 6.1.4 | [n0ir](https://github.com/Dani-error/n0ir) |
| Legacy iOS Kit (Olsro fork, dualboot) | erases the partition, single iOS 6 target, boots only into iOS 6 | [Olsro/Legacy-iOS-Kit](https://github.com/Olsro/Legacy-iOS-Kit) |
| Legacy iOS Kit (LukeZGD upstream) | restores with SHSH blobs, SSH ramdisk, save blobs, jailbreak | [LukeZGD/Legacy-iOS-Kit](https://github.com/LukeZGD/Legacy-iOS-Kit) |

```sh
python3 manager/ios6_manager.py
```

- **iPhone 5s**: **Boot my phone** runs `./boot-ios6.sh full`; **Set up my phone** runs prepare, build, storage check, both flash passes and boot.
- **iPhone SE / 6s / 6s Plus**: the manager calls `tools/skeuse.sh`, a headless wrapper over Skeuse Manager's own install, boot, check and update pipelines. **Set up my phone** runs Skeuse Manager's install (hacktivation, erases the phone); **Boot my phone** tethers it; one-step buttons run doctor, build the system, check activation, update in place and boot.
- **iPod touch 6**: the manager calls `tools/n0ir.sh`, a wrapper around n0ir's CLI (`install --erase --yes`, `boot`, `prepare`, `doctor`, `info`, `jailbreak`).
- **Legacy iOS Kit (both sources)**: the manager has two cards, currently marked **Coming soon** (disabled) for now:
  - **Olsro fork (dualboot)** calls `tools/legacy-ios-kit.sh` — the fork erases the partition, leaves a single iOS 6 target and boots only into iOS 6.
  - **LukeZGD upstream** calls `tools/legacy-ios-kit-upstream.sh` — the original kit.
  Both use the same headless driver (`tools/lik_cli.py`) over the kit's own `restore.sh` in `--old-menu` mode. Buttons: **Restore with SHSH** (pick IPSW + SHSH blob), **Boot SSH ramdisk** (`--sshrd`), **Save SHSH blobs**, **Jailbreak device** (menu option, 32-bit devices), **Update kit** (`git pull`) and doctor.
  - **Device detect + iOS version picker** on both cards: the page probes the connected device (`lik_cli.py detect`: irecovery for DFU/Recovery, ideviceinfo for Normal) and lists the iOS versions the kit offers for that product (`lik_cli.py versions`: olsn0w's own `list` for the Olsro fork, ipsw.me otherwise). Picking a version downloads the matching IPSW into `ipsw/` (`lik_cli.py ipsw`) and fills the Restore dialog with it.
- `legacy_kit_dir()` in `tools/upstream-dirs.sh` prefers the Olsro fork checkout when present (`LEGACY_KIT_FORK_DIR`, `OLSRO_KIT_DIR`, `~/.capy/work/Legacy-iOS-Kit`, `~/Olsro-Legacy-iOS-Kit`, `~/Legacy-iOS-Kit`, `third_party/Legacy-iOS-Kit`); `legacy_kit_upstream_dir()` resolves LukeZGD (`LEGACY_KIT_UPSTREAM_DIR`, `LEGACY_KIT_DIR`, `KIT`, `~/Legacy-iOS-Kit`).
- The other wrappers find their checkouts via `SKEUSE_DIR` / `N0IR_DIR`, `~/.capy/work/…`, `~/…`, or `third_party/`. **Settings → Clone / update upstream tools** (`tools/fetch-upstream.sh`) clones or updates Skeuse Manager, n0ir and both Legacy iOS Kit sources, and creates n0ir's venv.
- **One step at a time**: on the 5s, `Prepare`, `Build iBoot`, `Build kernel`, `Build rootfs`, `Check storage`, `Flash (one pass)`, `Boot iOS 6`, `Update tools` (`git pull` + `tools/setup-macos.sh`); on the other devices the matching upstream steps.
- **Language**: English / Tiếng Việt (saved in `~/.ios6_manager_lang`).
- **Settings** runs `tools/setup-macos.sh` on macOS and `tools/setup-linux.sh` on Linux.
- **Windows**: not supported natively; WSL2 notes are in [docs/WINDOWS.md](docs/WINDOWS.md).
- **Show details** reveals the log; **Settings** shows the folders and a checklist of what this Mac still needs (Xcode tools, ldid, Legacy iOS Kit, firmware, boot keys, Skeuse Manager, n0ir, both Legacy iOS Kit checkouts) with buttons to run the setup, download firmware, write the keys, open the project folder and clone the upstream tools.
- After booting the 5s, `./boot-ios6.sh full` waits for SSH and restarts SpringBoard so touch works.

## Requirements

- macOS arm64 (Apple silicon) or x86_64 Linux, about 30 GB free, `python3`, Tk (for the manager), `libimobiledevice` (`iproxy`), `usbmuxd`
- [Legacy iOS Kit](https://github.com/LukeZGD/Legacy-iOS-Kit) in `~/Legacy-iOS-Kit` (or `KIT=`; Olsro's fork also works in `~/.capy/work/Legacy-iOS-Kit`): gaster, irecovery, img4, iBoot64Patcher, sshpass
- Python packages in `venv/`: `pyimg4 remotezip numpy capstone unicorn zstandard`
- On macOS: `tools/setup-macos.sh` builds the Theos toolchain dir from Xcode's clang/ld and Homebrew's ldid
- iPhoneOS 10.3 SDK from [Theos SDK Release 1](https://github.com/theos/sdks/releases/tag/master-146e41f), installed in `$THEOS/sdks/iPhoneOS10.3.sdk` (or `~/theos/sdks/iPhoneOS10.3.sdk`). The Manager preparation gate installs it only when requested and runs an actual ARMv7s compile/link smoke test before building. It is not bundled.

No Apple files are included. The scripts work on firmware you download from Apple.

## Build

```sh
git clone https://github.com/KiwiOnGit/Skeuse third_party/Skeuse
git -C third_party/Skeuse checkout d1459a9
python3 -m venv venv && venv/bin/pip install pyimg4 remotezip numpy capstone unicorn zstandard
```

1. Put these in `ipsw/`: `iPhone5,1_6.1.4_10B350.ipsw`, `iPhone6,1_10.2.1_14D27.ipsw`, `iPhone8,4_10.2.1_14D27.ipsw`.
2. Create `boot/keys.txt` with the 5s 10.2.1 iBSS and iBEC keys (format at the top of `prepare.sh`).
3. Run:

```sh
./prepare.sh
./build-iboot.sh
./build-kernel.sh
./build-rootfs.sh
```

4. On Mac, use **Build** in Manager's 5s SSH ramdisk preparation row. It uses Legacy iOS Kit no-device mode with iOS 12.0 (16A366) in an isolated temporary checkout, verifies all seven images and never writes the iPhone. For manual preparation use `./prepare.sh ssh DIR` with the generic matching ramdisk assets.

## Install (erases the phone)

Each step starts from DFU: hold Power+Home for 10 s, release Power, keep Home about 10 s more. If gaster asks, replug the cable.

```sh
./boot-ssh.sh check && ./disk-check.sh        # read-only
```

The report must show one GPT with a single APFS container and "primary and backup agree". Only then accept it:

```sh
echo "checked" > work/flash/CHECK_OK
./boot-ssh.sh install && ./flash-ios6.sh      # new partition table, reboots
./boot-ssh.sh install && ./flash-ios6.sh      # DFU again: formats and writes iOS 6
```

`./usb-ssh.sh undo` puts the normal usbmuxd back afterwards.

## Boot and apps

```sh
./boot-ios6.sh full          # boot iOS 6 from flash
./install-ipa.sh APP.ipa     # install a 32-bit IPA while the phone is booted
```

`./boot-ios6.sh screen` runs a display test from RAM and leaves flash alone.

## macOS (Apple silicon)

- `tools/platform.sh` is sourced by every script: it picks `$KIT/bin/macos`, the Theos toolchain at `~/theos/toolchain/darwin/arm64/bin`, and host shims (`port_open`, `usb_serial` via `ioreg`, no apple_mfi_fastcharge check).
- `tools/setup-macos.sh` creates that toolchain dir from Xcode's clang/ld and Homebrew's ldid, makes the venv and warns when the volume is too small.
- `./usb-ssh.sh` runs a private usbmuxd on `/tmp/a5s-usbmuxd.sock`; `tools/ssh6.sh` falls back to `/var/run/usbmuxd` once iOS 6 is up.
- `boot-ssh.sh` and `boot-ios6.sh` wait up to three minutes for the phone to enter DFU mode.
- `device/build.sh` adds `-not_for_dyld_shared_cache` for `libA5sTouch.dylib` (Xcode's linker rejects shared-cache-eligible dylibs).
- The iOS 9.3 SDK ships IOKit only as a `.tbd`: `device/build_video.py` generates a minimal `IOKit/IOKitLib.h`, and `device/build*.sh` link small local copies of `memcpy`/`memset`/`strcmp`.

Build outputs (`work/rootfs/image/*`, `boot/*.img4`) stay untracked.

## Credits

- [KiwiOnGit/Skeuse](https://github.com/KiwiOnGit/Skeuse) — the original port, kernel patches, overlay and tools
- [Legacy iOS Kit](https://github.com/LukeZGD/Legacy-iOS-Kit) and [Olsro's fork](https://github.com/Olsro/Legacy-iOS-Kit), and the authors of the tools they bundle
- 5s port by RosemaryDude, written with Claude Code
- macOS support, the iOS 6 Manager UI and the docs screenshots by kzldev, with Capy

GPL-2.0, like Skeuse. Not affiliated with Apple.
