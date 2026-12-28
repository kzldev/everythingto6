#!/usr/bin/env python3
"""iOS 6 Manager - sets up and boots iOS 6 on supported 64-bit Apple devices.

iPhone 5s: this port's own scripts. iPhone SE / 6s / 6s Plus: Skeuse Manager.
iPod touch 6: n0ir. Standard-library Tk, light cards with a dark steps sidebar.
English and Vietnamese."""
import os
import queue
import re
import shutil
import signal
import subprocess
import sys
import threading
import time
import tkinter as tk
from tkinter import filedialog, ttk

APP_NAME = "iOS 6 Manager"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KIT = os.environ.get("KIT", os.path.expanduser("~/Legacy-iOS-Kit"))
IRECOVERY = os.path.join(KIT, "bin", "macos", "irecovery") if sys.platform == "darwin" else os.path.join(KIT, "bin", "linux", "x86_64", "irecovery")
LANG_FILE = os.path.join(os.path.expanduser("~"), ".ios6_manager_lang")

# Palette: each foreground/background pair meets 4.5:1 or better.
BG, CARD, SIDE = "#f3f4f8", "#ffffff", "#171a22"
SIDE_CARD, SIDE_LINE = "#20242f", "#2b3140"
INK, MUTED, LINE = "#151823", "#565d70", "#dfe3ec"
ACCENT, ACCENT_HI, ACCENT_TEXT, OK, WARN = "#0b63e5", "#0a56c8", "#0a56c8", "#157a41", "#c9343b"
ACCENT_SOFT, OK_SOFT, WARN_SOFT, WARN_INK = "#e8f0fd", "#e3f4ea", "#fdebec", "#9f2a30"
SIDE_INK, SIDE_MUTED = "#f2f4fa", "#a6adc2"

SRC_BG = {"ours": "#e8f0fd", "skeuse": "#efeafd", "n0ir": "#e3f2f5", "lik": "#fdf1d7", "likup": "#e9eef4"}
SRC_FG = {"ours": ACCENT_TEXT, "skeuse": "#5b3fd6", "n0ir": "#0e6680", "lik": "#7a5200", "likup": "#2c4a66"}
SRC_TILE = {"ours": "#11131a", "skeuse": "#241f47", "n0ir": "#12313a", "lik": "#3a2c10", "likup": "#1f2d3d"}

DEVICES = [
    {"key": "5s", "glyph": "5s", "name": "iPhone 5s", "model": "iPhone6,1 / n51ap", "ios": "iOS 6.1.4",
     "source": "ours", "power": "top"},
    {"key": "se", "glyph": "SE", "name": "iPhone SE", "model": "iPhone8,4 / n69ap", "ios": "iOS 6.1.4 · iOS 7.1.2",
     "source": "skeuse", "power": "top"},
    {"key": "6s", "glyph": "6s", "name": "iPhone 6s", "model": "iPhone8,1 / n71ap", "ios": "iOS 6.1.4",
     "source": "skeuse", "power": "side", "experimental": True},
    {"key": "6splus", "glyph": "6s+", "name": "iPhone 6s Plus", "model": "iPhone8,2 / n66ap", "ios": "iOS 6.1.4",
     "source": "skeuse", "power": "side", "experimental": True},
    {"key": "ipod6", "glyph": "iPod", "name": "iPod touch 6", "model": "iPod7,1 / n102ap", "ios": "iOS 6.1.4",
     "source": "n0ir", "power": "top"},
    {"key": "legacykit", "glyph": "LKit", "name": "Legacy iOS Kit", "model": "Olsro fork · dualboot",
     "ios": "Erases the partition · boots iOS 6 only", "source": "lik", "power": "top", "disabled": True},
    {"key": "legacykitup", "glyph": "LKit", "name": "Legacy iOS Kit", "model": "LukeZGD upstream",
     "ios": "Restore · SHSH · SSH ramdisk · Jailbreak", "source": "likup", "power": "top", "disabled": True},
]
DEV_BY_KEY = {d["key"]: d for d in DEVICES}
STEP_KEYS = ["prepare", "build", "dfu", "flash", "boot"]

STR = {
    "en": {
        "settings": "Settings", "close": "Close", "select": "Select", "coming_soon": "Coming soon",
        "brand_sub": "Multi-device", "lang_switch": "Tiếng Việt",
        "pick_title": "Which device is this for?",
        "pick_sub": "Pick the device to put iOS 6 on. Each uses the tool built for its hardware.",
        "src_ours": "Our port", "src_skeuse": "Skeuse Manager", "src_n0ir": "n0ir", "src_lik": "Olsro fork", "src_likup": "LukeZGD upstream",
        "experimental": "Experimental",
        "blurb_5s": "The classic look, on Apple's A7.",
        "blurb_se": "iOS 6.1.4 or the flat iOS 7.1.2, on Apple's A9.",
        "blurb_6s": "iOS 6 on the 6s. Samsung A9 tested; cellular doesn't work.",
        "blurb_6splus": "iOS 6 on the 6s Plus. Samsung A9 tested; cellular doesn't work.",
        "blurb_ipod6": "iOS 6 on the iPod touch 6G, in memory at every start.",
        "blurb_lik": "Dualboot fork: erases the partition, single iOS 6 target, boots only iOS 6.",
        "blurb_likup": "Upstream kit: restore with SHSH blobs, SSH ramdisk, save blobs, jailbreak.",
        "pick_note": "Tethered: every cold boot needs this computer and DFU mode.",
        "pick_note_5s": "Tethered: every cold boot needs this computer and DFU mode.",
        "credit": "Made by kzldev, with Capy — based on Skeuse by KiwiOnGit, n0ir by Dani-error.",
        "settings_sub": "Folders, tools and what this computer still needs.",
        "project_folder": "Project folder", "build_output": "Build output", "boot_images": "Boot images",
        "skeuse_tools": "Skeuse Manager", "n0ir_tools": "n0ir",
        "language": "Language", "device_label": "Device",
        "open_folder": "Open project folder", "clone_upstream": "Clone / update upstream tools",
        "steps_lang": "iOS 6.1.4 · 7.1.2",
        "step_prepare": "Prepare", "step_prepare_d": "Download tools and firmware",
        "step_build": "Build", "step_build_d": "Create the iOS 6 system",
        "step_dfu": "DFU mode", "step_dfu_d": "Put the device in DFU",
        "step_flash": "Flash", "step_flash_d": "Writes iOS 6 to the device",
        "step_boot": "Boot", "step_boot_d": "Starts iOS 6 from flash",
        "ready": "READY", "first_time": "FIRST TIME",
        "home_title_dev": "iOS {ios} on your {device}",
        "home_sub_ready": "Plug in the device, put it in DFU mode and press Boot my phone.",
        "home_sub_ready_5s": "Plug in the phone, put it in DFU mode and press Boot my phone.",
        "home_sub_first": "Press Set up my phone to build iOS 6 and write it to the device. This erases it.",
        "home_sub_first_5s": "Press Set up my phone to build iOS 6 and write it to the phone. This erases the phone.",
        "boot_files": "Boot files", "built": "ready", "not_built": "not built yet",
        "phone": "Device", "ios_label": "iOS", "engine": "Tool", "mode": "Mode",
        "mode_value": "tethered: every cold boot needs DFU",
        "engine_ours": "iPhone 5s port (this repo)",
        "engine_skeuse": "Skeuse Manager by KiwiOnGit",
        "engine_n0ir": "n0ir by Dani-error",
        "engine_lik": "Legacy iOS Kit, Olsro fork (dualboot)",
        "engine_likup": "Legacy iOS Kit by LukeZGD",
        "home_title_lik": "Legacy iOS Kit (Olsro fork)",
        "home_title_likup": "Legacy iOS Kit (LukeZGD)",
        "lik_fork_label": "Legacy iOS Kit (Olsro fork)",
        "lik_upstream_label": "Legacy iOS Kit (LukeZGD)",
        "erase_text_lik": "Legacy iOS Kit (Olsro fork) erases the partition, leaves a single iOS 6 target and boots only "
                          "into iOS 6. Everything on the {device} is erased. Continue?",
        "lik_blobs": "SHSH blobs", "lik_saved": "{n} saved", "lik_none": "none yet",
        "mode_lik": "restores use SHSH blobs; DFU when the kit asks",
        "need_lik": "Legacy iOS Kit, Olsro fork (restore.sh)",
        "need_likup": "Legacy iOS Kit, LukeZGD upstream (restore.sh)",
        "home_sub_ready_skeuse": "Plug in the phone, put it in DFU mode when asked and press Boot my phone.",
        "home_sub_first_skeuse": "Press Set up my phone to build iOS 6 and write it to the phone. This erases the phone.",
        "home_sub_ready_n0ir": "Plug in the iPod, put it in DFU mode when asked and press Boot my phone.",
        "home_sub_first_n0ir": "Press Install iOS 6 to erase the iPod and install iOS 6.",
        "home_sub_ready_lik": "Connect the device and pick Restore with SHSH, SSH ramdisk or Jailbreak.",
        "home_sub_first_lik": "Pick Restore with SHSH blobs, boot the SSH ramdisk, or check the kit first.",
        "btn_lik_restore": "Restore with SHSH", "btn_lik_sshrd": "Boot SSH ramdisk",
        "btn_lik_jailbreak": "Jailbreak device", "btn_lik_update": "Update kit", "btn_lik_shsh": "Save SHSH blobs",
        "step_lik_restore": "Restoring with SHSH blobs", "step_lik_sshrd": "Booting the SSH ramdisk",
        "step_lik_jailbreak": "Jailbreaking the device", "step_lik_update": "Updating Legacy iOS Kit",
        "step_lik_shsh": "Saving SHSH blobs",
        "step_lik_build": "Restore", "step_lik_build_d": "Pick the IPSW and SHSH blobs",
        "step_lik_flash": "Write", "step_lik_flash_d": "Restores iOS from the blobs",
        "restore_dialog_title": "Restore with SHSH blobs",
        "restore_dialog_text": "Pick the IPSW and the SHSH blob for the version to restore. The device is erased. "
                               "Legacy iOS Kit guides DFU mode in the log.",
        "lik_ipsw_label": "IPSW file", "lik_shsh_label": "SHSH blob",
        "lik_browse": "Browse…", "lik_restore_ok": "Restore",
        "lik_pick_files": "Choose both an IPSW file and an SHSH blob.",
        "lik_detect": "Detect device", "lik_device_row": "Connected device",
        "lik_no_device": "not detected yet", "lik_version_row": "iOS version",
        "lik_version_pick": "Choose a version…", "lik_versions_hint": "versions the kit offers for this device",
        "step_lik_ipsw": "Fetching the IPSW",
        "lik_ipsw_ready": "IPSW ready: {path}",
        "setup_phone": "Set up my phone", "boot_phone": "Boot my phone", "install_ipod": "Install iOS 6 (erases)",
        "stop": "Stop",
        "ios_switch_7": "Switch to iOS 7.1.2", "ios_switch_6": "Switch to iOS 6.1.4",
        "one_step": "One step at a time", "one_step_lbl": "ONE STEP",
        "step_check": "Check storage (read-only)", "step_flash_one": "Flash iOS 6 (one pass)", "step_update": "Update tools",
        "btn_prepare": "Prepare", "btn_iboot": "Build iBoot", "btn_kernel": "Build kernel", "btn_rootfs": "Build rootfs",
        "btn_check": "Check storage", "btn_flash": "Flash (one pass)", "btn_boot": "Boot iOS 6", "btn_update": "Update tools",
        "btn_doctor": "Check tools (doctor)", "btn_build_system": "Build iOS 6 system",
        "btn_install_phone": "Install (erases phone)", "btn_check_phone": "Check activation",
        "btn_update_phone": "Update without erasing", "btn_boot_skeuse": "Boot iOS 6",
        "step_doctor": "Check the tools", "step_build_system": "Build the iOS 6 system",
        "step_install_phone": "Install iOS 6 (erases the phone)", "step_check_phone": "Check activation files",
        "step_update_phone": "Update Skeuse without erasing",
        "btn_prepare_files": "Prepare files", "btn_install_ipod": "Install iOS 6 (erases)",
        "btn_info": "Show connected iPod", "btn_jailbreak": "Add jailbreak (Cydia)",
        "step_prepare_files": "Prepare the iOS 6 files", "step_install_ipod": "Install iOS 6 (erases the iPod)",
        "step_info": "Show the connected iPod", "step_jailbreak": "Add jailbreak (Cydia)",
        "runs": "Runs ", "show_details": "Technical details ▸", "hide_details": "Hide technical details ▾", "done_label": "Done",
        "starting": "Starting iOS 6", "starting_sub": "Put the device in DFU mode when asked; the computer sends the boot chain.",
        "setting_up": "Setting up iOS 6", "setting_up_sub": "Builds the image, then writes it to the device. Everything on it is erased.",
        "st_prepare": "Preparing...", "st_prepare_sub": "Checking the device, the free space and the files we need.",
        "st_download": "Downloading the iOS 6 files...", "st_download_sub": "Downloaded {pct}%",
        "st_build": "Building the installer for your phone...", "st_build_sub": "This step takes a few minutes, do not close the app.",
        "st_dfu": "Ready. Put the phone into DFU mode as shown.",
        "st_dfu_ok": "Phone is in DFU mode. Preparing the installation...",
        "st_write1": "Installing iOS 6, pass 1 of 2. Keep the cable in.",
        "st_write2": "Installing iOS 6, pass 2 of 2. Almost done.",
        "st_boot": "Booting the phone for the first time...",
        "st_done": "Done. iOS 6 is running. Next time: power off, plug in, press Boot my phone.",
        "st_stall": "This step usually takes a few minutes, just leave things alone.",
        "st_fail": "Something went wrong", "st_fail_sub": "Read the message below and try again.",
        "st_boot_dfu": "Put the phone into DFU mode as shown.",
        "st_boot_go": "Phone received. Booting iOS 6...",
        "st_boot_done": "Done. The phone is on the home screen.",
        "st_sshrd": "Preparing the SSH ramdisk (first run only)...",
        "st_sshrd_sub": "Legacy iOS Kit builds and boots a small iOS 12 ramdisk; keep the phone connected.",
        "step_counter": "STEP {n} / 5", "card_total": "Overall", "card_step": "This step",
        "st_dfu_fail": "DFU did not succeed.",
        "st_dfu_fail_sub": "Enter DFU again (Power+Home about 10 s, release Power, keep Home about 10 s), then press Try again.",
        "st_need_dfu": "Put the phone into DFU mode to continue.",
        "st_need_dfu_sub": "Hold Power+Home for about 10 s, release Power, keep Home about 10 s more.",
        "st_usb": "Cannot reach the phone.",
        "st_usb_sub": "Unplug the USB cable, plug it back in (straight into the Mac if you can), put the phone into DFU mode and try again.",
        "writing": "Writing the device, pass {n} of 2", "on_phone": "iOS 6 is on the phone",
        "boot_exit": "boot finished, exit {rc}", "exit_code": "Finished, exit {rc}",
        "back_devices": "Change device",
        "boot_done_title": "iOS 6 is up",
        "boot_done_text": "{device} booted iOS 6 successfully. Touch works; enjoy.",
        "boot_fail_title": "Boot failed",
        "boot_fail_text": "The boot did not finish. Check the log, put the device back in DFU mode and try again.",
        "erase_title": "Erase this {device}?",
        "erase_text": "Installing iOS 6 erases everything on the {device}: iOS, data and partitions. "
                      "Back up anything important first. Continue?",
        "erase_ok": "Erase and install",
        "missing_title": "{tool} was not found",
        "missing_text": "{tool} is not installed at {path}.\n\nOpen Settings and press Clone / update upstream tools, "
                        "or set {env} to your checkout.",
        "dfu_title": "Put your {device} into DFU mode",
        "dfu_intro": "1. Connect the {device} to this computer with a USB cable (a USB-A cable works best in DFU).\n"
                     "2. Turn the device completely off.\n"
                     "3. Find the {power} and the round HOME button.\n\n"
                     "Press Start, then follow the countdown.",
        "power_top": "Power button (top)", "power_side": "Power button (right side)",
        "start": "Start", "cancel": "Cancel", "start_over": "Start over", "try_again": "Try again",
        "dfu_p1": "Get ready", "dfu_p1h": "Have the phone in your hand; the button countdown starts next.",
        "dfu_p2": "Keep holding Power and also press and hold HOME", "dfu_p2h": "Hold both buttons together.",
        "dfu_p3": "Let go of Power, keep holding HOME", "dfu_p3h": "Keep holding the Home button.",
        "dfu_release": "Release the Home button", "dfu_checking": "Checking for the device...",
        "dfu_fail": "The device did not enter DFU mode. This is common on the first try: if you see the Apple logo, "
                    "the Power button was held too long; if you see 'Connect to iTunes', it went into Recovery instead.",
        "needs_title": "What this computer still needs",
        "need_xcode": "Xcode command line tools", "need_clang": "clang and make",
        "need_ldid": "ldid", "need_kit": "Legacy iOS Kit",
        "need_fw": "Firmware files in ipsw/", "need_keys": "Boot keys (boot/keys.txt)",
        "need_skeuse": "Skeuse Manager checkout (iPhone SE · 6s · 6s Plus)",
        "need_n0ir": "n0ir checkout with venv (iPod touch 6)",
        "run_setup": "Run the setup script", "dl_fw": "Download firmware", "write_keys": "Write boot keys",
    },
    "vi": {
        "settings": "Cài đặt", "close": "Đóng", "select": "Chọn", "coming_soon": "Sắp ra mắt",
        "brand_sub": "Đa thiết bị", "lang_switch": "English",
        "pick_title": "Bạn muốn cài cho thiết bị nào?",
        "pick_sub": "Chọn thiết bị để cài iOS 6. Mỗi máy dùng công cụ dựng riêng cho phần cứng của nó.",
        "src_ours": "Bản port của mình", "src_skeuse": "Skeuse Manager", "src_n0ir": "n0ir", "src_lik": "Olsro fork", "src_likup": "LukeZGD upstream",
        "experimental": "Thử nghiệm",
        "blurb_5s": "Giao diện cổ điển, trên chip A7 của Apple.",
        "blurb_se": "iOS 6.1.4 hoặc iOS 7.1.2 phẳng, trên chip A9 của Apple.",
        "blurb_6s": "iOS 6 trên 6s. Đã thử chip A9 Samsung; không có sóng di động.",
        "blurb_6splus": "iOS 6 trên 6s Plus. Đã thử chip A9 Samsung; không có sóng di động.",
        "blurb_ipod6": "iOS 6 trên iPod touch 6G, nạp vào bộ nhớ mỗi lần bật.",
        "blurb_lik": "Bản fork dualboot: xoá phân vùng, chỉ còn một iOS 6, chỉ boot vào iOS 6.",
        "blurb_likup": "Bản gốc: khôi phục bằng SHSH blobs, SSH ramdisk, lưu blobs, jailbreak.",
        "pick_note": "Tethered: mỗi lần bật nguội cần máy tính này và chế độ DFU.",
        "pick_note_5s": "Tethered: mỗi lần bật nguội cần máy tính này và chế độ DFU.",
        "credit": "Thực hiện bởi kzldev, cùng Capy — dựa trên Skeuse của KiwiOnGit, n0ir của Dani-error.",
        "settings_sub": "Thư mục, công cụ và những gì máy này còn thiếu.",
        "project_folder": "Thư mục dự án", "build_output": "Thư mục build", "boot_images": "Ảnh boot",
        "skeuse_tools": "Skeuse Manager", "n0ir_tools": "n0ir",
        "language": "Ngôn ngữ", "device_label": "Thiết bị",
        "open_folder": "Mở thư mục dự án", "clone_upstream": "Tải / cập nhật công cụ gốc",
        "steps_lang": "iOS 6.1.4 · 7.1.2",
        "step_prepare": "Chuẩn bị", "step_prepare_d": "Tải công cụ và firmware",
        "step_build": "Build", "step_build_d": "Tạo hệ thống iOS 6",
        "step_dfu": "DFU mode", "step_dfu_d": "Đưa máy vào DFU",
        "step_flash": "Flash", "step_flash_d": "Ghi iOS 6 vào máy",
        "step_boot": "Boot", "step_boot_d": "Khởi động iOS 6 từ flash",
        "ready": "SẴN SÀNG", "first_time": "LẦN ĐẦU",
        "home_title_dev": "iOS {ios} trên {device} của bạn",
        "home_sub_ready": "Cắm thiết bị, đưa vào DFU rồi bấm Boot my phone.",
        "home_sub_ready_5s": "Cắm điện thoại, đưa vào DFU rồi bấm Boot my phone.",
        "home_sub_first": "Bấm Set up my phone để build iOS 6 và ghi vào thiết bị. Thao tác này xoá toàn bộ thiết bị.",
        "home_sub_first_5s": "Bấm Set up my phone để build iOS 6 và ghi vào máy. Thao tác này xoá toàn bộ điện thoại.",
        "boot_files": "File boot", "built": "sẵn sàng", "not_built": "chưa build",
        "phone": "Thiết bị", "ios_label": "iOS", "engine": "Công cụ", "mode": "Chế độ",
        "mode_value": "tethered: mỗi lần bật nguội cần DFU",
        "engine_ours": "Bản port iPhone 5s (repo này)",
        "engine_skeuse": "Skeuse Manager của KiwiOnGit",
        "engine_n0ir": "n0ir của Dani-error",
        "engine_lik": "Legacy iOS Kit, bản Olsro (dualboot)",
        "engine_likup": "Legacy iOS Kit của LukeZGD",
        "home_title_lik": "Legacy iOS Kit (Olsro fork)",
        "home_title_likup": "Legacy iOS Kit (LukeZGD)",
        "lik_fork_label": "Legacy iOS Kit (Olsro fork)",
        "lik_upstream_label": "Legacy iOS Kit (LukeZGD)",
        "erase_text_lik": "Legacy iOS Kit (Olsro fork) xoá phân vùng, chỉ để lại một iOS 6 và chỉ boot vào iOS 6. "
                          "Mọi thứ trên {device} sẽ bị xoá. Tiếp tục?",
        "lik_blobs": "SHSH blobs", "lik_saved": "đã lưu {n}", "lik_none": "chưa có",
        "mode_lik": "khôi phục bằng SHSH blobs; vào DFU khi công cụ nhắc",
        "need_lik": "Legacy iOS Kit, bản Olsro (restore.sh)",
        "need_likup": "Legacy iOS Kit, bản LukeZGD (restore.sh)",
        "home_sub_ready_skeuse": "Cắm điện thoại, vào DFU khi được nhắc rồi bấm Boot my phone.",
        "home_sub_first_skeuse": "Bấm Set up my phone để build iOS 6 và ghi vào điện thoại. Thao tác này xoá toàn bộ điện thoại.",
        "home_sub_ready_n0ir": "Cắm iPod, vào DFU khi được nhắc rồi bấm Boot my phone.",
        "home_sub_first_n0ir": "Bấm Cài iOS 6 để xoá iPod và cài iOS 6.",
        "home_sub_ready_lik": "Cắm thiết bị rồi chọn Khôi phục bằng SHSH, SSH ramdisk hoặc Jailbreak.",
        "home_sub_first_lik": "Chọn Khôi phục bằng SHSH blobs, boot SSH ramdisk, hoặc kiểm tra công cụ trước.",
        "btn_lik_restore": "Khôi phục bằng SHSH", "btn_lik_sshrd": "Boot SSH ramdisk",
        "btn_lik_jailbreak": "Jailbreak thiết bị", "btn_lik_update": "Cập nhật kit", "btn_lik_shsh": "Lưu SHSH blobs",
        "step_lik_restore": "Đang khôi phục bằng SHSH blobs", "step_lik_sshrd": "Đang boot SSH ramdisk",
        "step_lik_jailbreak": "Đang jailbreak thiết bị", "step_lik_update": "Đang cập nhật Legacy iOS Kit",
        "step_lik_shsh": "Đang lưu SHSH blobs",
        "step_lik_build": "Khôi phục", "step_lik_build_d": "Chọn IPSW và SHSH blobs",
        "step_lik_flash": "Ghi", "step_lik_flash_d": "Khôi phục iOS từ blobs",
        "restore_dialog_title": "Khôi phục bằng SHSH blobs",
        "restore_dialog_text": "Chọn file IPSW và SHSH blob của phiên bản muốn khôi phục. Thiết bị sẽ bị xoá. "
                               "Legacy iOS Kit hướng dẫn vào DFU trong log.",
        "lik_ipsw_label": "File IPSW", "lik_shsh_label": "SHSH blob",
        "lik_browse": "Chọn…", "lik_restore_ok": "Khôi phục",
        "lik_pick_files": "Hãy chọn cả file IPSW và SHSH blob.",
        "lik_detect": "Dò thiết bị", "lik_device_row": "Thiết bị kết nối",
        "lik_no_device": "chưa thấy thiết bị", "lik_version_row": "Phiên bản iOS",
        "lik_version_pick": "Chọn phiên bản…", "lik_versions_hint": "các bản kit hỗ trợ cho thiết bị này",
        "step_lik_ipsw": "Đang tải IPSW",
        "lik_ipsw_ready": "Đã có IPSW: {path}",
        "setup_phone": "Set up my phone", "boot_phone": "Boot my phone", "install_ipod": "Cài iOS 6 (xoá máy)",
        "stop": "Dừng",
        "ios_switch_7": "Chuyển sang iOS 7.1.2", "ios_switch_6": "Chuyển sang iOS 6.1.4",
        "one_step": "Từng bước một", "one_step_lbl": "TỪNG BƯỚC",
        "step_check": "Kiểm tra bộ nhớ (chỉ đọc)", "step_flash_one": "Flash iOS 6 (một lượt)", "step_update": "Cập nhật công cụ",
        "btn_prepare": "Chuẩn bị", "btn_iboot": "Build iBoot", "btn_kernel": "Build kernel", "btn_rootfs": "Build rootfs",
        "btn_check": "Kiểm tra bộ nhớ", "btn_flash": "Flash (một lượt)", "btn_boot": "Boot iOS 6", "btn_update": "Cập nhật công cụ",
        "btn_doctor": "Kiểm tra công cụ (doctor)", "btn_build_system": "Build hệ thống iOS 6",
        "btn_install_phone": "Cài lên máy (xoá máy)", "btn_check_phone": "Kiểm tra kích hoạt",
        "btn_update_phone": "Cập nhật không xoá", "btn_boot_skeuse": "Boot iOS 6",
        "step_doctor": "Kiểm tra công cụ", "step_build_system": "Build hệ thống iOS 6",
        "step_install_phone": "Cài iOS 6 (xoá điện thoại)", "step_check_phone": "Kiểm tra file kích hoạt",
        "step_update_phone": "Cập nhật Skeuse không xoá dữ liệu",
        "btn_prepare_files": "Chuẩn bị file", "btn_install_ipod": "Cài iOS 6 (xoá iPod)",
        "btn_info": "Xem iPod đang cắm", "btn_jailbreak": "Thêm jailbreak (Cydia)",
        "step_prepare_files": "Chuẩn bị file iOS 6", "step_install_ipod": "Cài iOS 6 (xoá iPod)",
        "step_info": "Xem iPod đang cắm", "step_jailbreak": "Thêm jailbreak (Cydia)",
        "runs": "Chạy ", "show_details": "Xem chi tiết kỹ thuật ▸", "hide_details": "Ẩn chi tiết kỹ thuật ▾", "done_label": "Xong",
        "starting": "Đang khởi động iOS 6", "starting_sub": "Đưa thiết bị vào DFU khi được nhắc, máy tính gửi chuỗi boot.",
        "setting_up": "Đang cài iOS 6", "setting_up_sub": "Build ảnh rồi ghi vào thiết bị. Mọi dữ liệu trên thiết bị sẽ bị xoá.",
        "st_prepare": "Đang chuẩn bị...", "st_prepare_sub": "Kiểm tra máy, dung lượng và các file cần thiết.",
        "st_download": "Đang tải dữ liệu iOS 6...", "st_download_sub": "Đã tải {pct}%",
        "st_build": "Đang dựng bản cài đặt cho máy của bạn...", "st_build_sub": "Bước này lâu, đừng tắt app.",
        "st_dfu": "Sẵn sàng. Đưa máy vào DFU theo hướng dẫn.",
        "st_dfu_ok": "Đã nhận máy ở DFU. Đang chuẩn bị cài đặt...",
        "st_write1": "Đang cài iOS 6, lượt 1/2. Đừng rút cáp, đừng tắt máy.",
        "st_write2": "Đang cài iOS 6, lượt 2/2. Sắp xong rồi.",
        "st_boot": "Đang khởi động máy lần đầu...",
        "st_done": "Xong. Máy đã vào iOS 6. Lần sau tắt máy, cắm cáp, bấm Boot my phone.",
        "st_stall": "Bước này thường mất vài phút, cứ để máy yên.",
        "st_fail": "Có lỗi xảy ra", "st_fail_sub": "Xem thông báo bên dưới rồi thử lại.",
        "st_boot_dfu": "Đưa máy vào DFU theo hướng dẫn.",
        "st_boot_go": "Đã nhận máy. Đang khởi động iOS 6...",
        "st_boot_done": "Xong. Máy đã lên màn hình chính.",
        "st_sshrd": "Đang chuẩn bị SSH ramdisk (chỉ lần đầu)...",
        "st_sshrd_sub": "Legacy iOS Kit dựng và khởi động một ramdisk iOS 12 nhỏ; cứ để máy kết nối.",
        "step_counter": "BƯỚC {n} / 5", "card_total": "Tổng tiến trình", "card_step": "Bước đang làm",
        "st_dfu_fail": "Vào DFU chưa thành công.",
        "st_dfu_fail_sub": "Hãy vào lại DFU (giữ Power+Home khoảng 10 giây, nhả Power, giữ Home khoảng 10 giây nữa) rồi bấm Thử lại.",
        "st_need_dfu": "Đưa máy về DFU để tiếp tục.",
        "st_need_dfu_sub": "Giữ Power+Home khoảng 10 giây, nhả Power, giữ Home khoảng 10 giây nữa.",
        "st_usb": "Chưa kết nối được với máy.",
        "st_usb_sub": "Rút cáp USB, cắm lại (nên cắm thẳng vào Mac), đưa máy về DFU rồi thử lại.",
        "writing": "Đang ghi vào máy, lượt {n}/2", "on_phone": "iOS 6 đã có trên máy",
        "boot_exit": "boot xong, mã thoát {rc}", "exit_code": "Xong, mã thoát {rc}",
        "back_devices": "Chọn máy khác",
        "boot_done_title": "iOS 6 đã lên",
        "boot_done_text": "{device} đã boot iOS 6 thành công. Cảm ứng chạy rồi nhé.",
        "boot_fail_title": "Boot thất bại",
        "boot_fail_text": "Boot chưa xong. Xem log, đưa máy về DFU rồi thử lại.",
        "erase_title": "Xoá {device} này?",
        "erase_text": "Cài iOS 6 sẽ xoá mọi thứ trên {device}: iOS, dữ liệu và phân vùng. Hãy sao lưu dữ liệu quan trọng trước. Tiếp tục?",
        "erase_ok": "Xoá và cài",
        "missing_title": "Không tìm thấy {tool}",
        "missing_text": "Chưa có {tool} tại {path}.\n\nMở Cài đặt và bấm Tải / cập nhật công cụ gốc, hoặc đặt {env} trỏ tới thư mục mã nguồn.",
        "dfu_title": "Đưa {device} vào chế độ DFU",
        "dfu_intro": "1. Cắm {device} vào máy tính bằng cáp USB (cáp USB-A vào DFU ổn định nhất).\n"
                     "2. Tắt hẳn thiết bị.\n"
                     "3. Tìm {power} và nút HOME tròn.\n\n"
                     "Bấm Bắt đầu rồi làm theo đếm ngược.",
        "power_top": "nút Power (cạnh trên)", "power_side": "nút Power (cạnh phải)",
        "start": "Bắt đầu", "cancel": "Huỷ", "start_over": "Làm lại", "try_again": "Thử lại",
        "dfu_p1": "Chuẩn bị nào", "dfu_p1h": "Cầm máy sẵn, 3 giây nữa mình bắt đầu giữ nút.",
        "dfu_p2": "Giữ Power, đồng thời nhấn và giữ nút HOME", "dfu_p2h": "Giữ cả hai nút cùng lúc.",
        "dfu_p3": "Thả nút Power, vẫn giữ nút HOME", "dfu_p3h": "Tiếp tục giữ nút Home.",
        "dfu_release": "Thả nút Home", "dfu_checking": "Đang tìm thiết bị...",
        "dfu_fail": "Thiết bị chưa vào chế độ DFU. Lần đầu hay bị vậy: nếu thấy logo Apple là giữ Power lâu quá; "
                    "nếu thấy 'Connect to iTunes' là máy đã vào Recovery.",
        "needs_title": "Máy này còn thiếu gì",
        "need_xcode": "Xcode command line tools", "need_clang": "clang và make",
        "need_ldid": "ldid", "need_kit": "Legacy iOS Kit",
        "need_fw": "Firmware trong ipsw/", "need_keys": "Key boot (boot/keys.txt)",
        "need_skeuse": "Mã nguồn Skeuse Manager (iPhone SE · 6s · 6s Plus)",
        "need_n0ir": "Mã nguồn n0ir kèm venv (iPod touch 6)",
        "run_setup": "Chạy script setup", "dl_fw": "Tải firmware", "write_keys": "Ghi key boot",
    },
}


def _font(size, weight="normal"):
    return ("Helvetica Neue" if sys.platform == "darwin" else "DejaVu Sans", size, weight)


def _mono(size):
    return ("Menlo" if sys.platform == "darwin" else "DejaVu Sans Mono", size)


def _run(cmd, **kw):
    return subprocess.run(cmd, cwd=ROOT, text=True, capture_output=True, **kw)


def _load_lang():
    try:
        l = open(LANG_FILE).read().strip()
        return l if l in STR else "en"
    except Exception:
        return "en"


def _pick_dir(env_name, marker, candidates):
    for d in [os.environ.get(env_name, "")] + candidates:
        if d and os.path.exists(os.path.join(d, marker)):
            return d
    return candidates[0]


def skeuse_dir():
    return _pick_dir("SKEUSE_DIR", "skeuse_installer", [
        os.path.expanduser("~/.capy/work/SkeuseManager"), os.path.expanduser("~/SkeuseManager"),
        os.path.join(ROOT, "third_party", "SkeuseManager")])


def n0ir_dir():
    return _pick_dir("N0IR_DIR", "n0ir", [
        os.path.expanduser("~/.capy/work/n0ir"), os.path.expanduser("~/n0ir"),
        os.path.join(ROOT, "third_party", "n0ir")])


def _is_olsro_kit(d):
    if not d:
        return False
    if os.path.isfile(os.path.join(d, "VERSION")):
        return True
    try:
        with open(os.path.join(d, "README.md"), errors="ignore") as f:
            return "Olsro" in f.read()
    except OSError:
        return False


def _lik_candidates():
    return [os.environ.get("LEGACY_KIT_FORK_DIR", ""), os.environ.get("OLSRO_KIT_DIR", ""),
            os.path.expanduser("~/.capy/work/Legacy-iOS-Kit"), os.path.expanduser("~/Olsro-Legacy-iOS-Kit"),
            os.path.expanduser("~/Legacy-iOS-Kit"), os.path.join(ROOT, "third_party", "Legacy-iOS-Kit")]


def legacy_kit_dir():
    cands = [d for d in _lik_candidates() if d and os.path.isfile(os.path.join(d, "restore.sh"))]
    for d in cands:
        if _is_olsro_kit(d):
            return d
    if cands:
        return cands[0]
    return os.environ.get("LEGACY_KIT_FORK_DIR") or os.environ.get("OLSRO_KIT_DIR") or os.path.expanduser("~/.capy/work/Legacy-iOS-Kit")


def legacy_kit_upstream_dir():
    cands = [os.environ.get("LEGACY_KIT_UPSTREAM_DIR", ""), os.environ.get("LEGACY_KIT_DIR", ""),
             os.environ.get("KIT", ""), os.path.expanduser("~/Legacy-iOS-Kit"),
             os.path.expanduser("~/.capy/work/Legacy-iOS-Kit"), os.path.join(ROOT, "third_party", "Legacy-iOS-Kit")]
    for d in cands:
        if d and os.path.isfile(os.path.join(d, "restore.sh")) and not _is_olsro_kit(d):
            return d
    for d in cands:
        if d and os.path.isfile(os.path.join(d, "restore.sh")):
            return d
    return os.environ.get("LEGACY_KIT_UPSTREAM_DIR") or os.environ.get("LEGACY_KIT_DIR") or os.environ.get("KIT") or os.path.expanduser("~/Legacy-iOS-Kit")


def lik_blobs(kit=None):
    d = os.path.join(kit or legacy_kit_dir(), "saved", "shsh")
    try:
        return sorted(os.path.join(d, f) for f in os.listdir(d) if os.path.isfile(os.path.join(d, f)) and "shsh" in f.lower())
    except OSError:
        return []


def close_finder_windows():
    if sys.platform != "darwin":
        return
    try:
        subprocess.run(["osascript", "-e", 'tell application "Finder" to close every window'],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=5)
    except Exception:
        pass


def device_mode():
    try:
        out = _run([IRECOVERY, "-q"], timeout=10).stdout
    except Exception:
        return None
    if "MODE: DFU" in out:
        return "dfu"
    if "MODE: Recovery" in out:
        return "recovery"
    return None


def round_rect(c, x1, y1, x2, y2, r, **kw):
    pts = [x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r, x2, y2 - r, x2, y2,
           x2 - r, y2, x1 + r, y2, x1, y2, x1, y2 - r, x1, y1 + r, x1, y1]
    return c.create_polygon(pts, smooth=True, **kw)


class Dialog(tk.Toplevel):
    """Modal card used for every question the app asks."""

    def __init__(self, app, title, width=460):
        super().__init__(app, bg=CARD)
        self.app = app
        self.title(title)
        self.resizable(False, False)
        self.transient(app)
        self.result = None
        self.protocol("WM_DELETE_WINDOW", lambda: None)
        self.body = tk.Frame(self, bg=CARD, padx=28, pady=24)
        self.body.pack(fill="both", expand=True)
        tk.Label(self.body, text=title, font=_font(17, "bold"), bg=CARD, fg=INK, anchor="w", justify="left",
                 wraplength=width - 60).pack(fill="x")
        self.width = width

    def text(self, t):
        tk.Label(self.body, text=t, font=_font(12), bg=CARD, fg=MUTED, anchor="w", justify="left",
                 wraplength=self.width - 60).pack(fill="x", pady=(10, 0))

    def buttons(self, items):
        row = tk.Frame(self.body, bg=CARD)
        row.pack(fill="x", pady=(22, 0))
        for label, value, primary in reversed(items):
            style = "Danger.TButton" if primary == "danger" else ("Accent.TButton" if primary else "Quiet.TButton")
            b = ttk.Button(row, text=label, style=style, command=lambda v=value: self.done(v))
            b.pack(side="right", padx=(8, 0))

    def done(self, v):
        self.result = v
        self.grab_release()
        self.destroy()

    def show(self):
        self.update_idletasks()
        x = self.app.winfo_rootx() + (self.app.winfo_width() - self.winfo_reqwidth()) // 2
        y = self.app.winfo_rooty() + (self.app.winfo_height() - self.winfo_reqheight()) // 2
        self.geometry(f"+{max(x, 0)}+{max(y, 0)}")
        self.grab_set()
        self.wait_window()
        return self.result


class TaskCard(tk.Frame):
    """Overlay task card: step counter, per-step checklist with spinners, status and progress bars."""

    BG = "#1c2537"
    BORDER = "#5b9bff"
    DIM = "#7b869c"
    DONE = "#57d38c"
    ERR = "#ff6b6b"

    def __init__(self, app):
        super().__init__(app, bg=TaskCard.BORDER, padx=2, pady=2)
        self.app = app
        inner = tk.Frame(self, bg=TaskCard.BG, padx=18, pady=14)
        inner.pack(fill="both", expand=True)
        self.counter = tk.Label(inner, text="", fg=TaskCard.BORDER, bg=TaskCard.BG, font=_font(15, "bold"),
                                anchor="w")
        self.counter.pack(fill="x")
        self.items = []
        for key in STEP_KEYS:
            row = tk.Frame(inner, bg=TaskCard.BG)
            row.pack(fill="x", pady=1)
            cv = tk.Canvas(row, width=20, height=20, bg=TaskCard.BG, highlightthickness=0)
            cv.pack(side="left")
            lb = tk.Label(row, text=app.T("step_" + key), fg=TaskCard.DIM, bg=TaskCard.BG, font=_font(12), anchor="w")
            lb.pack(side="left", padx=(8, 0))
            self.items.append((cv, lb))
        self.title = tk.Label(inner, text="", fg="#ffffff", bg=TaskCard.BG, font=_font(15, "bold"), anchor="w",
                              justify="left", wraplength=380)
        self.title.pack(fill="x", pady=(12, 0))
        self.sub = tk.Label(inner, text="", fg="#c8cedd", bg=TaskCard.BG, font=_font(11), anchor="w",
                            justify="left", wraplength=380)
        self.sub.pack(fill="x", pady=(2, 0))
        self.overall_lbl = tk.Label(inner, text="", fg="#9fb0c9", bg=TaskCard.BG, font=_font(10), anchor="w")
        self.overall_lbl.pack(fill="x", pady=(12, 2))
        self.overall = ttk.Progressbar(inner, maximum=len(STEP_KEYS), length=380)
        self.overall.pack(fill="x")
        self.bar_lbl = tk.Label(inner, text="", fg="#9fb0c9", bg=TaskCard.BG, font=_font(10), anchor="w")
        self.bar_lbl.pack(fill="x", pady=(10, 2))
        self.bar = ttk.Progressbar(inner, maximum=100, length=380)
        self.bar.pack(fill="x")
        self.step = 1
        self.mode = "run"
        self.angle = 0
        self._indet = False
        self._tick()

    def place_for(self, app, width=None):
        w = width or max(360, min(460, app.winfo_width() - 48))
        self.title.config(wraplength=w - 44)
        self.sub.config(wraplength=w - 44)
        self.place(relx=1.0, rely=1.0, x=-24, y=-16, anchor="se", width=w)
        self.lift()

    def _glyph(self, i, state):
        cv, lb = self.items[i]
        cv.delete("all")
        if state == "done":
            cv.create_text(10, 10, text="✓", fill=TaskCard.DONE, font=_font(13, "bold"))
        elif state == "err":
            cv.create_text(10, 10, text="✗", fill=TaskCard.ERR, font=_font(13, "bold"))
        elif state == "wait":
            cv.create_oval(3, 3, 17, 17, outline=TaskCard.BORDER, width=2)
        elif state == "todo":
            cv.create_oval(7, 7, 13, 13, fill=TaskCard.DIM, outline="")
        lb.config(fg={True: TaskCard.DONE, False: TaskCard.DIM}.get(state == "done"),
                  font=_font(12, "bold" if state in ("run", "wait", "err") else "normal"))

    def _labels(self, pct=None):
        try:
            self.overall_lbl.config(text=self.app.T("card_total") + f"  {self.step - 1}/{len(self.items)}")
            base = self.app.T("card_step")
            self.bar_lbl.config(text=base + (f"  {int(pct)}%" if pct is not None else ""))
        except tk.TclError:
            pass

    def _draw_items(self):
        for i in range(len(self.items)):
            idx = i + 1
            if idx < self.step:
                state = "done"
            elif idx == self.step:
                state = self.mode
            else:
                state = "todo"
            self._glyph(i, state)

    def set_step(self, n):
        self.step = max(1, min(len(self.items), n))
        self.counter.config(text=self.app.T("step_counter", n=self.step))
        self.overall["value"] = self.step - 1
        self._labels()
        self._draw_items()

    def set(self, title, sub, pct=None, spinning=True, mode=None):
        self.title.config(text=title)
        self.sub.config(text=sub or "")
        self._labels(pct)
        if mode is not None:
            self.mode = mode
        elif not spinning:
            self.mode = "done"
        elif self.mode == "done":
            self.mode = "run"
        self._draw_items()
        if self.mode == "run":
            if pct is None:
                if not self._indet:
                    self.bar.configure(mode="indeterminate")
                    self.bar.start(14)
                    self._indet = True
            else:
                if self._indet:
                    self.bar.stop()
                    self.bar.configure(mode="determinate")
                    self._indet = False
                self.bar["value"] = pct
        else:
            if self._indet:
                self.bar.stop()
                self.bar.configure(mode="determinate")
                self._indet = False
        try:
            self.lift()
        except tk.TclError:
            pass

    def _tick(self):
        try:
            self.angle = (self.angle + 30) % 360
            i = self.step - 1
            if self.mode == "run" and 0 <= i < len(self.items):
                cv = self.items[i][0]
                cv.delete("all")
                cv.create_arc(2, 2, 18, 18, start=90 - self.angle, extent=-110, style="arc",
                              outline=TaskCard.BORDER, width=3)
            self.after(90, self._tick)
        except tk.TclError:
            pass


class Toast(tk.Toplevel):
    """Floating iOS-style notice; disappears on its own."""

    def __init__(self, app, text, ms=4000):
        super().__init__(app)
        self.overrideredirect(True)
        try:
            self.attributes("-topmost", True)
        except tk.TclError:
            pass
        tk.Label(self, text=text, bg="#1c1f27", fg="#ffffff", font=_font(13, "bold"), padx=18, pady=12,
                 wraplength=380, justify="left").pack()
        self.update_idletasks()
        x = app.winfo_rootx() + app.winfo_width() - self.winfo_reqwidth() - 24
        y = app.winfo_rooty() + 56
        self.geometry(f"+{max(x, 0)}+{max(y, 0)}")
        self.after(ms, self.destroy)


class DfuWizard(Dialog):
    """Guide the owner through DFU timing: Power 3 s, Power+Home 10 s, release Power, keep Home 10 s."""

    def __init__(self, app):
        T = app.T
        dev = app.dev
        super().__init__(app, T("dfu_title", device=dev["name"]), 500)
        self.power = T("power_" + dev["power"])
        self.text(T("dfu_intro", device=dev["name"], power=self.power))
        self.PHASES = [(3, T("dfu_p1", power=self.power), T("dfu_p1h")),
                       (10, T("dfu_p2"), T("dfu_p2h")),
                       (10, T("dfu_p3"), T("dfu_p3h"))]
        self.cv = tk.Canvas(self.body, width=180, height=180, bg=CARD, highlightthickness=0)
        self.num = self.phase = self.hint = None
        self.btns = None
        self._buttons_start()
        self.running = False
        self.alive = True
        self.found = False

    def _buttons_start(self):
        T = self.app.T
        row = tk.Frame(self.body, bg=CARD)
        row.pack(fill="x", pady=(22, 0))
        self.row = row
        ttk.Button(row, text=T("start"), style="Accent.TButton", command=self.start).pack(side="right")
        ttk.Button(row, text=T("cancel"), style="Quiet.TButton", command=lambda: self.done("cancel")).pack(side="right", padx=8)

    def start(self):
        T = self.app.T
        for w in self.body.winfo_children()[1:]:
            w.destroy()
        self.phase = tk.Label(self.body, text="", font=_font(15, "bold"), bg=CARD, fg=INK, wraplength=440, justify="center")
        self.phase.pack(pady=(14, 0))
        self.cv = tk.Canvas(self.body, width=180, height=180, bg=CARD, highlightthickness=0)
        self.cv.pack(pady=6)
        self.hint = tk.Label(self.body, text="", font=_font(12), bg=CARD, fg=MUTED)
        self.hint.pack()
        row = tk.Frame(self.body, bg=CARD)
        row.pack(pady=(14, 0))
        ttk.Button(row, text=T("start_over"), style="Quiet.TButton", command=lambda: (setattr(self, "alive", False), self.done("again"))).pack(side="left", padx=6)
        ttk.Button(row, text=T("cancel"), style="Quiet.TButton", command=self._cancel).pack(side="left", padx=6)
        self.running = True
        self.i, self.left = 0, self.PHASES[0][0]
        close_finder_windows()
        threading.Thread(target=self._watch, daemon=True).start()
        self._tick()

    def _watch(self):
        while self.alive and not self.found:
            if device_mode() == "dfu":
                close_finder_windows()
                self.found = True
                return
            time.sleep(0.7)

    def _cancel(self):
        self.alive = False
        self.done("cancel")

    def _draw(self, frac, label):
        c = self.cv
        c.delete("all")
        c.create_oval(10, 10, 170, 170, outline=LINE, width=10)
        c.create_arc(10, 10, 170, 170, start=90, extent=-359.9 * frac, style="arc", outline=ACCENT, width=10)
        c.create_text(90, 90, text=label, font=_font(44, "bold"), fill=INK)

    def _tick(self):
        if not self.alive:
            return
        if self.found:
            self.alive = False
            self.done("ok")
            return
        total, title, hint = self.PHASES[self.i]
        self.phase.config(text=f"{self.i + 1}.  {title}")
        self.hint.config(text=hint)
        self._draw(1 - self.left / total, str(self.left))
        if self.left > 0:
            self.left -= 1
            self.after(1000, self._tick)
            return
        if self.i + 1 < len(self.PHASES):
            self.i += 1
            self.left = self.PHASES[self.i][0]
            self.after(0, self._tick)
            return
        T = self.app.T
        self.phase.config(text=T("dfu_release"))
        self.hint.config(text=T("dfu_checking"))
        self._draw(1, "✓")
        self.after(500, lambda: self._check(0))

    def _check(self, n):
        if not self.alive:
            return
        if self.found:
            self.alive = False
            self.done("ok")
        elif n < 10:
            self.after(1000, lambda: self._check(n + 1))
        else:
            T = self.app.T
            self.alive = False
            for w in self.body.winfo_children()[1:]:
                w.destroy()
            tk.Label(self.body, text=T("dfu_fail"),
                     font=_font(12), bg=CARD, fg=MUTED, wraplength=440, justify="left").pack(pady=10)
            row = tk.Frame(self.body, bg=CARD)
            row.pack(fill="x")
            ttk.Button(row, text=T("try_again"), style="Accent.TButton", command=lambda: self.done("again")).pack(side="right")
            ttk.Button(row, text=T("cancel"), style="Quiet.TButton", command=lambda: self.done("cancel")).pack(side="right", padx=8)


class RestoreDialog(Dialog):
    """Pick the IPSW and SHSH blob to restore with Legacy iOS Kit."""

    def __init__(self, app):
        T = app.T
        super().__init__(app, T("restore_dialog_title"), 560)
        self.text(T("restore_dialog_text"))
        self.ipsw_var = tk.StringVar(value=self._default_ipsw())
        self.shsh_var = tk.StringVar(value=self._default_shsh())
        for label, var in ((T("lik_ipsw_label"), self.ipsw_var), (T("lik_shsh_label"), self.shsh_var)):
            tk.Label(self.body, text=label, font=_font(11, "bold"), bg=CARD, fg=INK, anchor="w").pack(fill="x", pady=(12, 3))
            row = tk.Frame(self.body, bg=CARD)
            row.pack(fill="x")
            ttk.Entry(row, textvariable=var, font=_font(11)).pack(side="left", fill="x", expand=True)
            ttk.Button(row, text=T("lik_browse"), style="Quiet.TButton",
                       command=lambda v=var: self._browse(v)).pack(side="left", padx=(8, 0))
        self.err = tk.Label(self.body, text="", font=_font(11, "bold"), bg=CARD, fg=WARN, anchor="w")
        self.err.pack(fill="x", pady=(8, 0))
        row = tk.Frame(self.body, bg=CARD)
        row.pack(fill="x", pady=(12, 0))
        ttk.Button(row, text=T("lik_restore_ok"), style="Danger.TButton", command=self._ok).pack(side="right")
        ttk.Button(row, text=T("cancel"), style="Quiet.TButton", command=lambda: self.done(None)).pack(side="right", padx=8)

    def _default_ipsw(self):
        import glob
        if self.app.lik_ipsw and os.path.isfile(self.app.lik_ipsw):
            return self.app.lik_ipsw
        for pattern in (os.path.join(ROOT, "ipsw", "iPhone6,1_*Restore.ipsw"),
                        os.path.join(self.app._kit_dir(), "*iPhone6,1*Restore.ipsw"),
                        os.path.expanduser("~/Downloads/*iPhone6,1*Restore.ipsw")):
            hits = sorted(glob.glob(pattern))
            if hits:
                return hits[-1]
        return ""

    def _default_shsh(self):
        hits = [b for b in lik_blobs(self.app._kit_dir()) if "iPhone6,1" in os.path.basename(b) or "n51ap" in os.path.basename(b)]
        return hits[-1] if hits else ""

    def _browse(self, var):
        kind = "IPSW" if var is self.ipsw_var else "SHSH"
        patterns = [("IPSW", "*.ipsw")] if kind == "IPSW" else [("SHSH", "*.shsh*"), ("All", "*")]
        p = filedialog.askopenfilename(parent=self, title=self.app.T("lik_" + kind.lower() + "_label"),
                                       filetypes=patterns, initialdir=os.path.dirname(var.get()) or None)
        if p:
            var.set(p)

    def _ok(self):
        ipsw, shsh = self.ipsw_var.get().strip(), self.shsh_var.get().strip()
        if not (os.path.isfile(ipsw) and os.path.isfile(shsh)):
            self.err.config(text=self.app.T("lik_pick_files"))
            return
        if not re.search(r"_\d+(?:\.\d+)+_", os.path.basename(ipsw)):
            self.err.config(text="IPSW name must include the iOS version (e.g. iPhone6,1_10.3.3_14G60_Restore.ipsw).")
            return
        self.done((ipsw, shsh))


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(APP_NAME)
        geo = os.environ.get("IOS6_MANAGER_GEOMETRY", "1040x800")
        self.geometry(geo)
        self.minsize(1000, 720)
        self.configure(bg=BG)
        self.lang = _load_lang()
        self.q = queue.Queue()
        self.logpath = os.path.join(ROOT, "work", "manager.log")
        os.makedirs(os.path.dirname(self.logpath), exist_ok=True)
        try:
            open(self.logpath, "w").close()
        except OSError:
            pass
        self._status_ts = time.time()
        self._stalled = False
        self.proc = None
        self.cur = -1
        self.details_open = False
        self._hidden = True
        self.dev = DEVICES[0]
        self.se_ios = "6"
        self.lik_dev = None
        self.lik_vers = []
        self.lik_version = None
        self.lik_ipsw = None
        self._style()
        self._build()
        self.after(40, self._pump)
        self.protocol("WM_DELETE_WINDOW", self._close)
        self._build_picker()
        self._build_settings()
        self.settings.place_forget()
        self._hide_main()
        initial = os.environ.get("IOS6_MANAGER_DEVICE", "")
        if initial in DEV_BY_KEY:
            self._choose(initial)
        self.bind("<Escape>", lambda e: self._close_settings() if self.settings.winfo_ismapped() else None)
        if os.environ.get("IOS6_MANAGER_FRONT"):
            self.lift()
            self.attributes("-topmost", True)
            self.focus_force()
            self.after(3000, lambda: self.attributes("-topmost", False))

    def T(self, key, **kw):
        s = STR.get(self.lang, STR["en"]).get(key, STR["en"].get(key, key))
        return s.format(**kw) if kw else s

    # ------------------------------------------------------------ look
    def _style(self):
        s = ttk.Style(self)
        s.theme_use("clam")
        s.configure("Accent.TButton", background=ACCENT, foreground="white", borderwidth=0,
                    focusthickness=1, focuscolor="white", padding=(18, 10), font=_font(12, "bold"))
        s.map("Accent.TButton", background=[("active", ACCENT_HI), ("disabled", "#a9bfe8")],
              foreground=[("disabled", "#f2f6fd")])
        s.configure("Danger.TButton", background=WARN, foreground="white", borderwidth=0,
                    focusthickness=1, focuscolor="white", padding=(18, 10), font=_font(12, "bold"))
        s.map("Danger.TButton", background=[("active", "#b22c33"), ("disabled", "#e3b1b4")])
        s.configure("Quiet.TButton", background="#e7eaf2", foreground=INK, borderwidth=0,
                    focusthickness=1, focuscolor=ACCENT, padding=(16, 10), font=_font(12))
        s.map("Quiet.TButton", background=[("active", "#dbe0ee"), ("disabled", "#eef0f5")],
              foreground=[("disabled", "#8b91a2")])
        s.configure("Card.TButton", background=ACCENT, foreground="white", borderwidth=0,
                    focusthickness=1, focuscolor="white", padding=(10, 5), font=_font(11, "bold"))
        s.map("Card.TButton", background=[("active", ACCENT_HI), ("disabled", "#a9bfe8")])
        s.configure("Step.TButton", background=CARD, foreground=INK, borderwidth=1, bordercolor=LINE,
                    focusthickness=1, focuscolor=ACCENT, padding=(14, 10), font=_font(12))
        s.map("Step.TButton", background=[("active", "#f1f4fb")], bordercolor=[("active", ACCENT)])
        s.configure("Bar.Horizontal.TProgressbar", troughcolor=LINE, background=ACCENT, borderwidth=0, thickness=8,
                    lightcolor=ACCENT, darkcolor=ACCENT)

    def _build(self):
        side = tk.Frame(self, bg=SIDE, width=300)
        self.side = side
        side.pack(side="left", fill="y")
        side.pack_propagate(False)

        head = tk.Frame(side, bg=SIDE)
        head.pack(fill="x", padx=24, pady=(24, 0))
        mark = tk.Canvas(head, width=28, height=28, bg=SIDE, highlightthickness=0)
        mark.pack(side="left")
        round_rect(mark, 1, 1, 27, 27, 8, fill=ACCENT, outline=ACCENT)
        mark.create_text(14, 15, text="6", fill="white", font=_font(15, "bold"))
        tk.Label(head, text=APP_NAME, font=_font(15, "bold"), bg=SIDE, fg=SIDE_INK, anchor="w").pack(side="left", padx=(10, 0))

        self.plate = tk.Frame(side, bg=SIDE_CARD, highlightbackground=SIDE_LINE, highlightthickness=1, padx=12, pady=10)
        self.plate.pack(fill="x", padx=24, pady=(20, 0))
        self.plate_glyph = tk.Label(self.plate, text="5s", font=_font(12, "bold"), bg="#2c3242", fg=SIDE_INK,
                                    width=4, pady=6)
        self.plate_glyph.pack(side="left")
        ptxt = tk.Frame(self.plate, bg=SIDE_CARD)
        ptxt.pack(side="left", padx=(10, 0), fill="x", expand=True)
        self.plate_name = tk.Label(ptxt, text="", font=_font(13, "bold"), bg=SIDE_CARD, fg=SIDE_INK, anchor="w")
        self.plate_name.pack(fill="x")
        self.plate_src = tk.Label(ptxt, text="", font=_font(10), bg=SIDE_CARD, fg=SIDE_MUTED, anchor="w")
        self.plate_src.pack(fill="x")
        ttk.Button(side, text=self.T("back_devices"), style="Quiet.TButton",
                   command=self._show_picker).pack(fill="x", padx=24, pady=(10, 0))

        self.steps_cv = tk.Canvas(side, bg=SIDE, highlightthickness=0, width=300)
        self.steps_cv.pack(fill="both", expand=True, pady=(18, 10))
        self._draw_steps()
        tk.Label(side, text="iOS 6.1.4", font=_font(10, "bold"), bg=SIDE, fg=SIDE_MUTED, anchor="w").pack(fill="x", padx=24, pady=(0, 18))

        main = tk.Frame(self, bg=BG)
        self.main_frame = main
        main.pack(side="left", fill="both", expand=True)
        foot = tk.Frame(main, bg=BG)
        foot.pack(side="bottom", fill="x")
        self.step_lbl = tk.Label(main, text="", font=_font(11, "bold"), bg=BG, fg=ACCENT_TEXT, anchor="w")
        self.step_lbl.pack(fill="x", padx=36, pady=(28, 0))
        self.title_lbl = tk.Label(main, text="", font=_font(25, "bold"), bg=BG, fg=INK, anchor="w", justify="left", wraplength=600)
        self.title_lbl.pack(fill="x", padx=36)
        self.sub_lbl = tk.Label(main, text="", font=_font(13), bg=BG, fg=MUTED, anchor="w", justify="left", wraplength=600)
        self.sub_lbl.pack(fill="x", padx=36, pady=(4, 0))

        self.card = tk.Frame(main, bg=CARD, highlightbackground=LINE, highlightthickness=1)
        self.card.pack_forget()
        self.subs_frame = tk.Frame(self.card, bg=CARD)
        self.subs_frame.pack(fill="x", padx=22, pady=(12, 2))
        self.bar = ttk.Progressbar(self.card, style="Bar.Horizontal.TProgressbar", mode="determinate", maximum=100)
        self.bar.pack(fill="x", padx=22, pady=(8, 4))
        self.bar_lbl = tk.Label(self.card, text="", font=_font(11), bg=CARD, fg=MUTED, anchor="w", justify="left", wraplength=600)
        self.bar_lbl.pack(fill="x", padx=22, pady=(0, 12))

        self.action = tk.Frame(main, bg=BG)
        self.step_frame = tk.Frame(main, bg=BG)
        self.det_btn = tk.Label(foot, text=self.T("show_details"), font=_font(11, "bold"), bg=BG, fg=MUTED, cursor="hand2", anchor="w")
        self.det_btn.pack(fill="x", padx=36, pady=(14, 4))
        self.det_btn.bind("<Button-1>", lambda e: self._toggle_details())
        logwrap = tk.Frame(foot, bg="#14161d")
        self.details = tk.Text(logwrap, height=7, font=_mono(10), bg="#14161d",
                               fg="#d4daea", relief="flat", padx=12, pady=10, state="disabled", wrap="word",
                               cursor="arrow", insertwidth=0, takefocus=0)
        self.details.pack(fill="both", expand=True)
        self._logwrap = logwrap
        self.details_open = False

    def _draw_steps(self):
        c = self.steps_cv
        c.delete("all")
        y = 6
        for i, key in enumerate(STEP_KEYS):
            done, active = i < self.cur, i == self.cur
            if active:
                round_rect(c, 12, y - 6, 288, y + 54, 10, fill="#252b3a", outline="#252b3a")
            col = OK if done else (ACCENT if active else "#3d465a")
            c.create_oval(28, y, 56, y + 28, fill=col if (done or active) else SIDE, outline=col, width=2)
            c.create_text(42, y + 14, text="✓" if done else str(i + 1), fill="white" if (done or active) else SIDE_MUTED, font=_font(12, "bold"))
            c.create_text(72, y + 8, text=self._step_text(key), anchor="w", fill=SIDE_INK if (done or active) else SIDE_MUTED,
                          font=_font(13, "bold" if active else "normal"))
            c.create_text(72, y + 28, text=self._step_text(key, True), anchor="w", fill=SIDE_MUTED, font=_font(10))
            if i < len(STEP_KEYS) - 1:
                c.create_line(42, y + 34, 42, y + 58, fill=OK if done else "#3d465a", width=2)
            y += 66

    def _step_text(self, key, desc=False):
        k = key
        if self.dev["source"] in ("lik", "likup"):
            if k == "build":
                k = "lik_build"
            elif k == "flash":
                k = "lik_flash"
        return self.T("step_" + k + ("_d" if desc else ""))

    # ------------------------------------------------------------ pages
    def _full_page(self):
        f = tk.Frame(self, bg=BG)
        f.place(x=0, y=0, relwidth=1, relheight=1)
        return f

    def _brand_mark(self, parent, bg):
        c = tk.Canvas(parent, width=28, height=28, bg=bg, highlightthickness=0)
        round_rect(c, 1, 1, 27, 27, 8, fill=ACCENT, outline=ACCENT)
        c.create_text(14, 15, text="6", fill="white", font=_font(15, "bold"))
        return c

    def _top_bar(self, page, right_text, right_cmd):
        bar = tk.Frame(page, bg=BG)
        bar.pack(fill="x", padx=40, pady=(20, 0))
        self._brand_mark(bar, BG).pack(side="left")
        tk.Label(bar, text=APP_NAME, font=_font(17, "bold"), bg=BG, fg=INK).pack(side="left", padx=(10, 0))
        tk.Label(bar, text=self.T("brand_sub"), font=_font(11, "bold"), bg=ACCENT_SOFT, fg=ACCENT_TEXT, padx=8, pady=2).pack(side="left", padx=(10, 0))
        ttk.Button(bar, text=right_text, style="Quiet.TButton", command=right_cmd).pack(side="right")
        ttk.Button(bar, text=self.T("lang_switch"), style="Quiet.TButton", command=self._toggle_lang).pack(side="right", padx=8)
        return bar

    def _draw_device_tile(self, c, dev, size="card"):
        c.delete("all")
        w, h = (48, 58) if size == "card" else (36, 46)
        round_rect(c, 3, 1, w - 3, h - 1, 10 if size == "card" else 7, fill=SRC_TILE[dev["source"]], outline="#3a4054", width=1)
        c.create_line(w * 0.36, 7, w * 0.64, 7, fill="#4a5168", width=2)
        fs = 15 if size == "card" else 11
        c.create_text(w / 2, h / 2 + 2, text=dev["glyph"], fill="#ffffff", font=_font(fs, "bold"))

    def _bind_click(self, widget, fn):
        if isinstance(widget, ttk.Button):
            return
        widget.bind("<Button-1>", lambda e: fn())
        for ch in widget.winfo_children():
            self._bind_click(ch, fn)

    def _device_card(self, parent, dev):
        off = bool(dev.get("disabled"))
        fg_title = "#9aa1b3" if off else INK
        fg_sub = "#a8aebd" if off else MUTED
        fg_ios = "#9aa1b3" if off else ACCENT_TEXT
        card = tk.Frame(parent, bg=CARD, highlightbackground=LINE, highlightthickness=1, padx=12, pady=9,
                        cursor="arrow" if off else "hand2")
        top = tk.Frame(card, bg=CARD)
        top.pack(fill="x")
        tile = tk.Canvas(top, width=48, height=58, bg=CARD, highlightthickness=0)
        tile.pack(side="left")
        self._draw_device_tile(tile, dev)
        if off:
            tile.create_rectangle(0, 0, 48, 58, fill=CARD, outline=CARD, stipple="gray50")
        txt = tk.Frame(top, bg=CARD)
        txt.pack(side="left", padx=(14, 0), fill="x", expand=True)
        tk.Label(txt, text=dev["name"], font=_font(16, "bold"), bg=CARD, fg=fg_title, anchor="w", justify="left", wraplength=185).pack(fill="x")
        model_text = dev["model"] + (" · " + self.T("experimental") if dev.get("experimental") else "")
        tk.Label(txt, text=model_text, font=_font(11), bg=CARD, fg=fg_sub, anchor="w", justify="left", wraplength=185).pack(fill="x", pady=(1, 0))
        tk.Label(txt, text=dev["ios"], font=_font(12, "bold"), bg=CARD, fg=fg_ios, anchor="w", justify="left", wraplength=185).pack(fill="x", pady=(4, 0))

        blurb_key = "blurb_" + dev["source"] if dev["source"] in ("lik", "likup") else "blurb_" + dev["key"]
        blurb = tk.Label(card, text=self.T(blurb_key), font=_font(11), bg=CARD, fg=fg_sub,
                         anchor="w", justify="left", wraplength=200)
        blurb.pack(fill="x", pady=(6, 0))

        bottom = tk.Frame(card, bg=CARD)
        bottom.pack(fill="x", pady=(7, 0))
        tk.Label(bottom, text=self.T("coming_soon") if off else self.T("src_" + dev["source"]),
                 font=_font(10, "bold"),
                 bg="#eef0f5" if off else SRC_BG[dev["source"]],
                 fg="#7c8497" if off else SRC_FG[dev["source"]], padx=8, pady=2).pack(side="left")
        btn = ttk.Button(bottom, text=self.T("coming_soon") if off else self.T("select"), style="Card.TButton",
                         command=lambda k=dev["key"]: self._choose(k))
        if off:
            btn.state(["disabled"])
        btn.pack(side="right")

        if not off:
            def hover(on):
                card.config(highlightbackground=ACCENT if on else LINE)
            card.bind("<Enter>", lambda e: hover(True))
            card.bind("<Leave>", lambda e: hover(False))
            self._bind_click(card, lambda k=dev["key"]: self._choose(k))
        return card

    def _build_picker(self):
        pg = self.picker = self._full_page()
        self._top_bar(pg, self.T("settings"), self._show_settings)
        tk.Label(pg, text=self.T("pick_title"), font=_font(28, "bold"), bg=BG, fg=INK, anchor="w").pack(fill="x", padx=40, pady=(16, 0))
        tk.Label(pg, text=self.T("pick_sub"), font=_font(13), bg=BG, fg=MUTED, anchor="w", justify="left",
                 wraplength=820).pack(fill="x", padx=40, pady=(2, 12))
        grid = tk.Frame(pg, bg=BG)
        grid.pack(fill="x", padx=40)
        for i, dev in enumerate(DEVICES):
            card = self._device_card(grid, dev)
            card.grid(row=i // 3, column=i % 3, sticky="nsew", padx=(0, 12), pady=(0, 10))
        for c in range(3):
            grid.columnconfigure(c, weight=1, uniform="card")
        tk.Label(pg, text=self.T("pick_note"), font=_font(11), bg=BG, fg=MUTED, anchor="w").pack(fill="x", padx=40, pady=(2, 0))
        tk.Label(pg, text=self.T("credit"), font=_font(11), bg=BG, fg=MUTED, anchor="w").pack(side="bottom", fill="x", padx=40, pady=(0, 14))

    def _build_settings(self):
        pg = self.settings = self._full_page()
        self._top_bar(pg, self.T("close"), self._close_settings)
        tk.Label(pg, text=self.T("settings"), font=_font(24, "bold"), bg=BG, fg=INK, anchor="w").pack(fill="x", padx=40, pady=(20, 2))
        tk.Label(pg, text=self.T("settings_sub"), font=_font(12), bg=BG, fg=MUTED, anchor="w").pack(fill="x", padx=40)

        card = tk.Frame(pg, bg=CARD, highlightbackground=LINE, highlightthickness=1)
        card.pack(fill="x", padx=40, pady=(14, 0))
        rows = [
            (self.T("project_folder"), ROOT),
            (self.T("lik_fork_label"), legacy_kit_dir()),
            (self.T("lik_upstream_label"), legacy_kit_upstream_dir()),
            (self.T("skeuse_tools"), skeuse_dir()),
            (self.T("n0ir_tools"), n0ir_dir()),
            (self.T("build_output"), os.path.join(ROOT, "work", "rootfs", "image")),
            (self.T("boot_images"), os.path.join(ROOT, "boot")),
        ]
        for k, v in rows:
            r = tk.Frame(card, bg=CARD)
            r.pack(fill="x", padx=18, pady=6)
            tk.Label(r, text=k, font=_font(11, "bold"), bg=CARD, fg=INK, width=16, anchor="w").pack(side="left")
            tk.Label(r, text=v, font=_font(10), bg=CARD, fg=MUTED, anchor="w").pack(side="left")

        row = tk.Frame(pg, bg=BG)
        row.pack(anchor="w", padx=40, pady=(12, 0))
        ttk.Button(row, text=self.T("open_folder"), style="Quiet.TButton",
                   command=lambda: subprocess.Popen(["open" if sys.platform == "darwin" else "xdg-open", ROOT])).pack(side="left")
        ttk.Button(row, text=self.T("clone_upstream"), style="Quiet.TButton",
                   command=lambda: self._run_step("step_update", [["bash", "tools/fetch-upstream.sh"]])).pack(side="left", padx=8)

        tk.Label(pg, text=self.T("needs_title"), font=_font(14, "bold"), bg=BG, fg=INK, anchor="w").pack(fill="x", padx=40, pady=(14, 4))
        checks = tk.Frame(pg, bg=BG)
        checks.pack(fill="x", padx=40)
        items = self._needs()
        for idx, (key, ok) in enumerate(items):
            col = idx % 2
            r = idx // 2
            rowf = tk.Frame(checks, bg=BG)
            rowf.grid(row=r, column=col, sticky="w", padx=(0, 24), pady=1)
            tk.Label(rowf, text="✓" if ok else "•", font=_font(12, "bold"), bg=BG, fg=OK if ok else WARN, width=2).pack(side="left")
            tk.Label(rowf, text=self.T(key), font=_font(11), bg=BG, fg=INK if ok else MUTED, anchor="w").pack(side="left")

        brow = tk.Frame(pg, bg=BG)
        brow.pack(anchor="w", padx=40, pady=(12, 0))
        ttk.Button(brow, text=self.T("run_setup"), style="Quiet.TButton",
                   command=lambda: self._run_step("run_setup", [["bash", self._setup_script()]])).pack(side="left")
        ttk.Button(brow, text=self.T("dl_fw"), style="Quiet.TButton",
                   command=lambda: self._run_step("dl_fw", [["bash", "tools/fetch-ipsw.sh"]])).pack(side="left", padx=8)
        ttk.Button(brow, text=self.T("write_keys"), style="Quiet.TButton",
                   command=lambda: self._run_step("write_keys", [["bash", "tools/keys-5s.sh"]])).pack(side="left")
        tk.Label(pg, text=self.T("credit"), font=_font(11), bg=BG, fg=MUTED, anchor="w").pack(side="bottom", fill="x", padx=40, pady=(0, 20))

    def _setup_script(self):
        return "tools/setup-macos.sh" if sys.platform == "darwin" else "tools/setup-linux.sh"

    def _needs(self):
        fw = [os.path.join(ROOT, "ipsw", f) for f in ("iPhone5,1_6.1.4_10B350.ipsw", "iPhone6,1_10.2.1_14D27.ipsw", "iPhone8,4_10.2.1_14D27.ipsw")]
        if sys.platform == "darwin":
            compilers = shutil.which("xcode-select") is not None
            ckey = "need_xcode"
        else:
            compilers = shutil.which("clang") is not None and shutil.which("make") is not None
            ckey = "need_clang"
        return [
            (ckey, compilers),
            ("need_ldid", shutil.which("ldid") is not None),
            ("need_kit", os.path.exists(IRECOVERY)),
            ("need_fw", all(os.path.exists(f) for f in fw)),
            ("need_keys", os.path.exists(os.path.join(ROOT, "boot", "keys.txt"))),
            ("need_skeuse", os.path.isdir(os.path.join(skeuse_dir(), "skeuse_installer"))),
            ("need_n0ir", os.path.isdir(os.path.join(n0ir_dir(), "n0ir"))),
            ("need_lik", os.path.isfile(os.path.join(legacy_kit_dir(), "restore.sh"))),
            ("need_likup", os.path.isfile(os.path.join(legacy_kit_upstream_dir(), "restore.sh"))),
        ]

    def _toggle_lang(self):
        self.lang = "vi" if self.lang == "en" else "en"
        try:
            open(LANG_FILE, "w").write(self.lang)
        except Exception:
            pass
        self._rebuild_ui()

    def _rebuild_ui(self):
        for w in self.winfo_children():
            w.destroy()
        self.cur = -1
        self.details_open = False
        self._hidden = True
        self._style()
        self._build()
        self._build_picker()
        self._build_settings()
        self.settings.place_forget()
        self._hide_main()

    def _show_settings(self):
        self.settings.place(x=0, y=0, relwidth=1, relheight=1)
        self.settings.lift()

    def _close_settings(self):
        self.settings.place_forget()
        if self.picker.winfo_ismapped():
            self.picker.lift()

    def _hide_main(self):
        self.side.pack_forget()
        self.main_frame.pack_forget()
        self._hidden = True

    def _restore_main(self):
        if not self._hidden:
            return
        self.picker.place_forget()
        self.settings.place_forget()
        self.side.pack(side="left", fill="y")
        self.main_frame.pack(side="left", fill="both", expand=True)
        self._hidden = False

    def _show_picker(self):
        self._stop()
        self.picker.place(x=0, y=0, relwidth=1, relheight=1)
        self.picker.lift()

    def _boot_popup(self, ok):
        T = self.T
        d = Dialog(self, T("boot_done_title") if ok else T("boot_fail_title"), 440)
        d.text(T("boot_done_text" if ok else "boot_fail_text", device=self.dev["name"]))
        d.buttons([("OK", True, True)])
        d.show()

    # ------------------------------------------------------------ device pages
    def _choose(self, key):
        if key not in DEV_BY_KEY:
            return
        self.dev = DEV_BY_KEY[key]
        if self.dev["source"] == "skeuse" and not os.path.isdir(os.path.join(skeuse_dir(), "skeuse_installer")):
            self._missing("Skeuse Manager", skeuse_dir(), "SKEUSE_DIR")
            return
        if self.dev["source"] == "n0ir" and not os.path.isdir(os.path.join(n0ir_dir(), "n0ir")):
            self._missing("n0ir", n0ir_dir(), "N0IR_DIR")
            return
        if self.dev["source"] in ("lik", "likup") and not os.path.isfile(os.path.join(self._kit_dir(), "restore.sh")):
            envname = "LEGACY_KIT_FORK_DIR" if self.dev["source"] == "lik" else "LEGACY_KIT_UPSTREAM_DIR"
            self._missing("Legacy iOS Kit", self._kit_dir(), envname)
            return
        self._restore_main()
        self.cur = -1
        self._draw_steps()
        self.plate_glyph.config(text=self.dev["glyph"])
        self.plate_name.config(text=self.dev["name"])
        self.plate_src.config(text=self.T("src_" + self.dev["source"]))
        ready = self._device_ready()
        self.step_lbl.config(text=("● " if ready else "○ ") + (self.T("ready") if ready else self.T("first_time")),
                             fg=OK if ready else WARN)
        ios_ver = "7.1.2" if (self.dev["key"] == "se" and self.se_ios == "7") else "6.1.4"
        ios = "iOS " + ios_ver
        if self.dev["source"] in ("lik", "likup"):
            self.title_lbl.config(text=self.T("home_title_" + self.dev["source"]))
        else:
            self.title_lbl.config(text=self.T("home_title_dev", ios=ios_ver, device=self.dev["name"]))
        suffix = self.dev["key"] if self.dev["source"] == "ours" else self.dev["source"]
        if self.dev["source"] in ("lik", "likup"):
            suffix = "lik"
        sub_key = ("home_sub_ready_" if ready else "home_sub_first_") + suffix
        if sub_key not in STR.get(self.lang, STR["en"]):
            sub_key = "home_sub_ready" if ready else "home_sub_first"
        self.sub_lbl.config(text=self.T(sub_key))

        for w in self.subs_frame.winfo_children():
            w.destroy()
        if self.dev["source"] in ("lik", "likup"):
            n_blobs = len(lik_blobs(self._kit_dir()))
            rows = [
                (self.T("lik_blobs"), self.T("lik_saved", n=n_blobs) if n_blobs else self.T("lik_none")),
                (self.T("phone"), self.dev["model"]),
                (self.T("ios_label"), self.dev["ios"]),
                (self.T("engine"), self.T("engine_" + self.dev["source"])),
                (self.T("mode"), self.T("mode_lik")),
            ]
        else:
            rows = [
                (self.T("boot_files"), self.T("built") if ready else self.T("not_built")),
                (self.T("phone"), f"{self.dev['name']} ({self.dev['model']})"),
                (self.T("ios_label"), ios),
            (self.T("engine"), self.T("engine_" + self.dev["source"])),
            (self.T("mode"), self.T("mode_lik") if self.dev["source"] in ("lik", "likup") else self.T("mode_value")),
        ]
        for i, (k, v) in enumerate(rows):
            tk.Label(self.subs_frame, text=k, font=_font(11, "bold"), bg=CARD, fg=INK, width=12, anchor="w").grid(row=i, column=0, sticky="w", pady=4)
            tk.Label(self.subs_frame, text=v, font=_font(12), bg=CARD, fg=MUTED, anchor="w").grid(row=i, column=1, sticky="w", pady=4)
        if self.dev["key"] == "se":
            label = self.T("ios_switch_7") if self.se_ios == "6" else self.T("ios_switch_6")
            ttk.Button(self.subs_frame, text=label, style="Quiet.TButton", command=self._toggle_se_ios).grid(
                row=2, column=2, sticky="e", padx=(16, 0))
        if self.dev["source"] in ("lik", "likup"):
            self._build_lik_device_ui(len(rows))
        self.subs_frame.grid_columnconfigure(1, weight=1)

        self.bar.pack_forget()
        self.bar_lbl.pack_forget()
        self.bar_lbl.config(text="")
        self.bar["value"] = 0
        self.card.pack(fill="x", padx=36, pady=(20, 0))
        self._build_actions()
        self._build_one_step()
        self.step_frame.pack(fill="x", padx=36, pady=(16, 0))

    def _toggle_se_ios(self):
        self.se_ios = "7" if self.se_ios == "6" else "6"
        self._choose("se")

    # ------------------------------------------------------------ legacy kit device / version picker
    @staticmethod
    def _lik_ver_label(v):
        return f"{v['version']} ({v.get('build', '')})"

    def _lik_dev_text(self):
        d = self.lik_dev or {}
        if not d.get("product"):
            return self.T("lik_no_device")
        bits = [d["product"]]
        if d.get("mode"):
            bits.append(d["mode"])
        if d.get("ios"):
            bits.append("iOS " + d["ios"])
        if d.get("ecid"):
            bits.append("ECID " + d["ecid"])
        return " · ".join(bits)

    def _build_lik_device_ui(self, row):
        tk.Label(self.subs_frame, text=self.T("lik_device_row"), font=_font(11, "bold"), bg=CARD, fg=INK,
                 width=12, anchor="w").grid(row=row, column=0, sticky="w", pady=4)
        self.lik_dev_lbl = tk.Label(self.subs_frame, text=self._lik_dev_text(), font=_font(12), bg=CARD, fg=MUTED,
                                    anchor="w")
        self.lik_dev_lbl.grid(row=row, column=1, sticky="w", pady=4)
        ttk.Button(self.subs_frame, text=self.T("lik_detect"), style="Quiet.TButton",
                   command=self._lik_detect).grid(row=row, column=2, sticky="e", padx=(16, 0))
        tk.Label(self.subs_frame, text=self.T("lik_version_row"), font=_font(11, "bold"), bg=CARD, fg=INK,
                 width=12, anchor="w").grid(row=row + 1, column=0, sticky="w", pady=4)
        self.lik_ver_var = tk.StringVar(value=self.lik_version or self.T("lik_version_pick"))
        self.lik_ver_cb = ttk.Combobox(self.subs_frame, textvariable=self.lik_ver_var, state="readonly",
                                       values=[self._lik_ver_label(v) for v in self.lik_vers])
        self.lik_ver_cb.grid(row=row + 1, column=1, sticky="ew", pady=4)
        self.lik_ver_cb.bind("<<ComboboxSelected>>", self._lik_version_chosen)
        self._lik_detect()

    def _lik_detect(self):
        w = self._lik_wrapper()

        def work():
            info = {}
            try:
                out = subprocess.run([w, "detect"], cwd=ROOT, text=True, capture_output=True, timeout=40).stdout
                for ln in out.splitlines():
                    if ln.startswith("@@detect "):
                        import json
                        info = json.loads(ln[len("@@detect "):] or "{}")
            except Exception:
                info = {}
            self.q.put(("lik_detect", info))

        threading.Thread(target=work, daemon=True).start()

    def _lik_detect_done(self, info):
        self.lik_dev = info or None
        lbl = getattr(self, "lik_dev_lbl", None)
        if lbl is not None and lbl.winfo_exists():
            lbl.config(text=self._lik_dev_text())
        product = (info or {}).get("product")
        if product:
            self.lik_vers = []
            w = self._lik_wrapper()

            def work():
                vers = []
                try:
                    out = subprocess.run([w, "versions", "--device", product], cwd=ROOT, text=True,
                                         capture_output=True, timeout=300).stdout
                    for ln in out.splitlines():
                        if ln.startswith("@@versions "):
                            import json
                            vers = json.loads(ln[len("@@versions "):] or "[]")
                except Exception:
                    vers = []
                self.q.put(("lik_vers", (product, vers)))

            threading.Thread(target=work, daemon=True).start()

    def _lik_vers_done(self, product, vers):
        if (self.lik_dev or {}).get("product") != product:
            return
        self.lik_vers = vers or []
        cb = getattr(self, "lik_ver_cb", None)
        if cb is not None and cb.winfo_exists():
            cb.config(values=[self._lik_ver_label(v) for v in self.lik_vers])

    def _lik_version_chosen(self, event=None):
        sel = self.lik_ver_var.get()
        ver = sel.split(" ")[0]
        build = sel.partition("(")[2].rstrip(")")
        self.lik_version = ver
        product = (self.lik_dev or {}).get("product") or self._lik_device()
        w = self._lik_wrapper()
        cmd = [w, "ipsw", "--device", product, "--version", ver]
        if build:
            cmd += ["--build-id", build]
        self.lik_ipsw = None
        self._run_upstream("step_lik_ipsw", cmd, 1, lik_kind=True)

    def _build_actions(self):
        for w in self.action.winfo_children():
            w.destroy()
        self.action.pack(fill="x", padx=36, pady=(16, 0))
        src = self.dev["source"]
        if src == "ours":
            main_text, main_cmd = self.T("setup_phone"), self._setup
            boot_cmd = self._boot_only
        elif src == "skeuse":
            main_text, main_cmd = self.T("setup_phone"), self._skeuse_install
            boot_cmd = self._skeuse_boot
        elif src in ("lik", "likup"):
            main_text, main_cmd = self.T("btn_lik_restore"), self._lik_restore
            boot_cmd = self._lik_sshrd
        else:
            main_text, main_cmd = self.T("install_ipod"), self._n0ir_install
            boot_cmd = self._n0ir_boot
        self.btn_main = ttk.Button(self.action, text=main_text, style="Accent.TButton", command=main_cmd)
        boot_text = self.T("btn_lik_sshrd") if src in ("lik", "likup") else self.T("boot_phone")
        self.btn_boot = ttk.Button(self.action, text=boot_text, style="Quiet.TButton", command=boot_cmd)
        self.btn_stop = ttk.Button(self.action, text=self.T("stop"), style="Quiet.TButton", command=self._stop)
        self.btn_main.pack(side="left", padx=(0, 10))
        self.btn_boot.pack(side="left", padx=(0, 10))
        self.btn_stop.pack(side="left")

    def _build_one_step(self):
        for w in self.step_frame.winfo_children():
            w.destroy()
        tk.Label(self.step_frame, text=self.T("one_step"), font=_font(12, "bold"), bg=BG, fg=INK, anchor="w").pack(fill="x", pady=(0, 8))
        grid = tk.Frame(self.step_frame, bg=BG)
        grid.pack(fill="x")
        src = self.dev["source"]
        if src == "ours":
            buttons = [
                ("btn_prepare", lambda: self._run_step("btn_prepare", [["./prepare.sh"]])),
                ("btn_iboot", lambda: self._run_step("btn_iboot", [["./build-iboot.sh"]])),
                ("btn_kernel", lambda: self._run_step("btn_kernel", [["./build-kernel.sh"]])),
                ("btn_rootfs", lambda: self._run_step("btn_rootfs", [["./build-rootfs.sh"]])),
                ("btn_check", self._check_storage),
                ("btn_flash", self._flash_once),
                ("btn_boot", self._boot_only),
                ("btn_update", self._update_tools),
            ]
        elif src == "skeuse":
            key = self.dev["key"]
            buttons = [
                ("btn_doctor", lambda: self._run_upstream("step_doctor", self._skeuse_cmd("doctor", key), 0)),
                ("btn_build_system", lambda: self._run_upstream("step_build_system", self._skeuse_cmd("build", key), 1)),
                ("btn_install_phone", self._skeuse_install),
                ("btn_check_phone", lambda: self._run_upstream("step_check_phone", self._skeuse_cmd("check", key), 0)),
                ("btn_update_phone", self._skeuse_update),
                ("btn_boot_skeuse", self._skeuse_boot),
            ]
        elif src in ("lik", "likup"):
            w = self._lik_wrapper()
            buttons = [
                ("btn_doctor", lambda: self._run_upstream("step_doctor", [w, "doctor"], 0)),
                ("btn_lik_restore", self._lik_restore),
                ("btn_lik_sshrd", lambda: self._run_upstream("step_lik_sshrd", [w, "sshrd"], 2, lik_kind=True)),
                ("btn_lik_shsh", lambda: self._run_upstream("step_lik_shsh", [w, "shsh"], 0, lik_kind=True)),
                ("btn_lik_jailbreak", lambda: self._run_upstream("step_lik_jailbreak", [w, "jailbreak"], 3, lik_kind=True)),
                ("btn_lik_update", lambda: self._run_upstream("step_lik_update", [w, "update"], 0, lik_kind=True)),
            ]
        else:
            buttons = [
                ("btn_doctor", lambda: self._run_upstream("step_doctor", ["./tools/n0ir.sh", "doctor"], 0)),
                ("btn_prepare_files", lambda: self._run_upstream("step_prepare_files", ["./tools/n0ir.sh", "prepare", "--yes"], 0)),
                ("btn_install_ipod", self._n0ir_install),
                ("btn_info", lambda: self._run_upstream("step_info", ["./tools/n0ir.sh", "info"], 0)),
                ("btn_jailbreak", lambda: self._run_upstream("step_jailbreak", ["./tools/n0ir.sh", "jailbreak"], 0)),
                ("btn_boot_skeuse", self._n0ir_boot),
            ]
        cols = 3
        for i, (label_key, fn) in enumerate(buttons):
            ttk.Button(grid, text=self.T(label_key), style="Step.TButton", command=fn).grid(
                row=i // cols, column=i % cols, sticky="ew", padx=(0, 8), pady=4)
        for c in range(cols):
            grid.columnconfigure(c, weight=1, uniform="step")

    def _device_ready(self):
        src = self.dev["source"]
        if src == "ours":
            return all(os.path.exists(os.path.join(ROOT, "boot", f)) for f in ("iBSS.img4", "iBEC.full.img4", "kernel.stage3.img4", "DeviceTree.img4"))
        if src == "skeuse":
            import json
            try:
                with open(os.path.join(skeuse_dir(), "data", "state.json")) as f:
                    d = json.load(f)
            except Exception:
                return False
            return bool((d.get("installed_releases") or {}).get(self.dev["key"]))
        if src in ("lik", "likup"):
            return os.path.isfile(os.path.join(self._kit_dir(), "restore.sh")) and bool(lik_blobs(self._kit_dir()))
        return os.path.isfile(os.path.join(n0ir_dir(), "work", "boot", "kernelcache.img4"))

    def _missing(self, tool, path, env):
        d = Dialog(self, self.T("missing_title", tool=tool), 460)
        d.text(self.T("missing_text", tool=tool, path=path, env=env))
        d.buttons([("OK", True, True)])
        d.show()

    def _confirm_erase(self):
        d = Dialog(self, self.T("erase_title", device=self.dev["name"]), 480)
        key = "erase_text_lik" if self.dev["source"] == "lik" else "erase_text"
        d.text(self.T(key, device=self.dev["name"]))
        d.buttons([(self.T("cancel"), False, False), (self.T("erase_ok"), True, "danger")])
        return bool(d.show())

    def _touch_status(self):
        self._status_ts = time.time()
        self._stalled = False

    def _status(self, key, sub_key=None, pct=None, label=None):
        T = self.T
        self._sub_fixed = key in ("st_need_dfu", "st_dfu_fail")
        mode = "wait" if key == "st_need_dfu" else ("err" if key == "st_dfu_fail" else "run")
        self.q.put(("text", (T(key), T(sub_key) if sub_key else "")))
        self.after(0, lambda: self._card_set(T(key), T(sub_key) if sub_key else "", pct, mode))
        if pct is not None:
            self.q.put(("bar", (pct, T(label) if label else "")))
        self._touch_status()
        if key in ("st_write1", "st_write2", "st_boot", "st_done"):
            txt = T(key)
            self.after(0, lambda: self._toast(txt))

    def _retry_setup(self):
        d = Dialog(self, self.T("st_fail"), 460)
        d.text(self.T("st_fail_sub"))
        d.buttons([(self.T("cancel"), False, False), (self.T("try_again"), True, True)])
        if d.show():
            self.title_lbl.config(text=self.T("setting_up"))
            self.sub_lbl.config(text=self.T("setting_up_sub"))
            self._setup()

    def _open_dfu_hint(self):
        try:
            DfuWizard(self).show()
        finally:
            self._dfu_hint_open = False

    def _card_set(self, title, sub, pct=None, mode="run"):
        try:
            if getattr(self, "taskcard", None) is None:
                self.taskcard = TaskCard(self)
                self.taskcard.set_step(getattr(self, "cur", 0) or 1)
                self.bind("<Configure>", self._card_reposition)
                self.taskcard.place_for(self)
            self.taskcard.set(title, sub, pct, True, mode)
        except tk.TclError:
            pass

    def _card_reposition(self, event=None):
        card = getattr(self, "taskcard", None)
        if card is None:
            return
        w = getattr(event, "width", None) or self.winfo_width()
        try:
            card.place_for(self, width=max(360, min(460, w - 48)))
        except tk.TclError:
            pass

    def _card_stop(self):
        card = getattr(self, "taskcard", None)
        if card is not None:
            try:
                card.set(card.title.cget("text"), card.sub.cget("text"), None, False, "done")
                card.overall["value"] = len(STEP_KEYS)
            except tk.TclError:
                pass

    def _toast(self, text):
        try:
            Toast(self, text)
        except Exception:
            pass

    def _status_from_line(self, line):
        s = line.strip()
        low = s.lower()
        if "gaster pwn did not finish" in low or "the phone is not in dfu mode" in low:
            self._status("st_dfu_fail", "st_dfu_fail_sub")
            self.after(0, lambda: self._toast(self.T("st_dfu_fail")))
            return
        if "waiting for the phone in dfu" in low:
            self._status("st_need_dfu", "st_need_dfu_sub")
            if not getattr(self, "_dfu_hint_open", False):
                self._dfu_hint_open = True
                self.after(0, self._open_dfu_hint)
            return
        if "kex_exchange_identification" in low or "connection reset by peer" in low or "connection refused" in low:
            self._status("st_usb", "st_usb_sub")
            return
        m = re.search(r"(\d{1,3}(?:\.\d+)?)\s*%", s)
        if m and any(k in getattr(self, "_cur_cmd", "") for k in ("curl", "prepare.sh", "fetch")):
            pct = min(100, int(float(m.group(1))))
            self.q.put(("text", (self.T("st_download"), self.T("st_download_sub", pct=pct))))
            self.q.put(("bar", (pct, self.T("st_download"))))
            self._touch_status()
            return
        if s.startswith("$ "):
            if "prepare.sh" in s:
                self._status("st_prepare", "st_prepare_sub", 0, "st_prepare")
            elif "build-" in s:
                self._status("st_build", "st_build_sub", 0, "st_build")
            elif "boot-ssh.sh" in s or "boot-ios6.sh" in s:
                self._status("st_dfu_ok")

    def _toggle_details(self):
        self.details_open = not self.details_open
        if self.details_open:
            self._logwrap.pack(fill="x")
            self.det_btn.config(text=self.T("hide_details"))
        else:
            self._logwrap.pack_forget()
            self.det_btn.config(text=self.T("show_details"))

    def _log(self, s):
        try:
            with open(self.logpath, "a") as f:
                f.write(s + "\n")
        except OSError:
            pass
        self.q.put(("log", s))

    def _pump(self):
        try:
            while True:
                kind, val = self.q.get_nowait()
                if kind == "log":
                    self.details.config(state="normal")
                    self.details.insert("end", val + "\n")
                    self.details.see("end")
                    self.details.config(state="disabled")
                elif kind == "step":
                    self.cur = val
                    self._draw_steps()
                    card = getattr(self, "taskcard", None)
                    if card is not None:
                        card.set_step(val)
                    if val >= 1:
                        self.step_lbl.config(text=self.T("step_counter", n=val))
                elif kind == "text":
                    self.title_lbl.config(text=val[0])
                    self.sub_lbl.config(text=val[1])
                elif kind == "bar":
                    self.bar["value"] = val[0]
                    self.bar_lbl.config(text=val[1])
                elif kind == "done":
                    self._card_stop()
                    self.btn_main.config(state="normal")
                    self.btn_boot.config(state="normal")
                    self.btn_stop.config(state="normal")
                elif kind == "boot_popup":
                    self._boot_popup(bool(val))
                elif kind == "lik_detect":
                    self._lik_detect_done(val)
                elif kind == "lik_vers":
                    self._lik_vers_done(*val)
        except queue.Empty:
            pass
        if (self.proc is not None and not self._stalled and not getattr(self, "_sub_fixed", False)
                and time.time() - self._status_ts > 30):
            self._stalled = True
            self.sub_lbl.config(text=self.T("st_stall"))
        self.after(40, self._pump)

    def _spawn(self, cmd, env=None, step=0, on_line=None):
        self._cur_cmd = " ".join(cmd)
        self._log(f"$ {' '.join(cmd)}")
        e = dict(os.environ)
        if env:
            e.update(env)
        p = subprocess.Popen(cmd, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1,
                             env=e, start_new_session=True)
        self.proc = p
        for line in p.stdout:
            text = line.rstrip()
            self._status_from_line(text)
            if on_line is not None:
                text = on_line(text)
                if text is None:
                    continue
            self._log(text)
        rc = p.wait()
        self.proc = None
        return rc

    def _worker(self, job):
        try:
            job()
        except Exception as ex:
            self._log(f"error: {ex}")
            self.q.put(("done", None))

    def _start_job(self, job):
        self._touch_status()
        if not self.bar.winfo_ismapped():
            self.bar.pack(fill="x", padx=22, pady=(8, 4))
            self.bar_lbl.pack(fill="x", padx=22, pady=(0, 12))
        self.btn_main.config(state="disabled")
        self.btn_boot.config(state="disabled")
        self.btn_stop.config(state="normal")
        threading.Thread(target=self._worker, args=(job,), daemon=True).start()

    def _stop(self):
        p = self.proc
        if p:
            try:
                os.killpg(os.getpgid(p.pid), signal.SIGTERM)
            except Exception:
                try:
                    p.terminate()
                except Exception:
                    pass

    # ------------------------------------------------------------ 5s flow (unchanged behaviour)
    def _run_step(self, title_key, cmds, dfu=False):
        if self.picker.winfo_ismapped() or self.settings.winfo_ismapped():
            self._restore_main()
        self.card.pack_forget()
        self.step_lbl.config(text=self.T("one_step_lbl"))
        self.title_lbl.config(text=self.T(title_key))
        self.sub_lbl.config(text=self.T("runs") + ", ".join(" ".join(c) if isinstance(c, list) else c.__name__ for c in cmds) + ".")

        def job():
            if dfu and not self._ask_dfu():
                self.q.put(("done", None))
                return
            for c in cmds:
                rc = c() if callable(c) else self._spawn(c)
                if rc != 0:
                    self.q.put(("done", rc))
                    return
            self.q.put(("done", 0))
        self._start_job(job)

    def _check_storage(self):
        def write_ok():
            os.makedirs(os.path.join(ROOT, "work", "flash"), exist_ok=True)
            open(os.path.join(ROOT, "work", "flash", "CHECK_OK"), "w").write("checked")
            return 0
        self._run_step("step_check", [["./boot-ssh.sh", "check"], ["./disk-check.sh"], write_ok], dfu=True)

    def _flash_once(self):
        self._run_step("step_flash_one", [["./boot-ssh.sh", "install"], ["./flash-ios6.sh"]], dfu=True)

    def _update_tools(self):
        self._run_step("step_update", [["git", "pull", "--ff-only"], ["bash", self._setup_script()]])

    def _ask_dfu(self):
        out = {}
        ev = threading.Event()

        def ask():
            while True:
                r = DfuWizard(self).show()
                if r == "ok":
                    out["ok"] = True
                    break
                if r != "again":
                    out["ok"] = False
                    break
            ev.set()

        self.after(0, ask)
        ev.wait()
        return out.get("ok", False)

    def _boot_only(self):
        if self.picker.winfo_ismapped():
            self._restore_main()
        self.card.pack_forget()
        self.title_lbl.config(text=self.T("starting"))
        self.sub_lbl.config(text=self.T("starting_sub"))
        self.step_lbl.config(text="BOOT", fg=ACCENT_TEXT)

        def job():
            self._status("st_boot_dfu")
            if not self._ask_dfu():
                return
            self.q.put(("step", 4))
            self._status("st_boot_go")
            rc = self._spawn(["./boot-ios6.sh", "full"])
            self._log(self.T("boot_exit", rc=rc))
            if rc == 0:
                self._status("st_boot_done")
            self.q.put(("done", rc))
            self.q.put(("boot_popup", rc == 0))
        self._start_job(job)

    def _setup(self):
        if self.picker.winfo_ismapped():
            self._restore_main()
        self.card.pack_forget()

        def fail(rc=1):
            self.q.put(("text", (self.T("st_fail"), self.T("st_fail_sub"))))
            self.q.put(("done", rc))
            self.after(0, self._retry_setup)
            return rc

        def job():
            built = all(os.path.exists(os.path.join(ROOT, p)) for p in ("boot/iBEC.img4", "work/rootfs/root.tar"))
            self.q.put(("text", (self.T("setting_up"), self.T("setting_up_sub"))))
            self.q.put(("step", 1))
            if not built:
                for script in ("./prepare.sh", "./build-iboot.sh", "./build-kernel.sh", "./build-rootfs.sh"):
                    if self._spawn([script]) != 0:
                        return fail()
            self.q.put(("step", 2))
            self._status("st_dfu")
            if not self._ask_dfu():
                return fail()
            self.q.put(("step", 3))
            self._status("st_dfu_ok")
            if not os.path.exists(os.path.join(ROOT, "boot", "ssh", "iBSS.img4")):
                self._status("st_sshrd", "st_sshrd_sub")
                if self._spawn(self._lik_cmd("sshrd")) != 0:
                    return fail()
                if self._spawn(["./prepare.sh"]) != 0:
                    return fail()
            if self._spawn(["./boot-ssh.sh", "check"]) != 0:
                return fail()
            self._spawn(["./disk-check.sh"])
            os.makedirs(os.path.join(ROOT, "work", "flash"), exist_ok=True)
            open(os.path.join(ROOT, "work", "flash", "CHECK_OK"), "w").write("checked")
            for n in (1, 2):
                self.q.put(("text", (self.T("st_write1" if n == 1 else "st_write2"), "")))
                self.q.put(("bar", (50 * (n - 1), self.T("writing", n=n))))
                self._touch_status()
                if n == 2 and not self._ask_dfu():
                    return fail()
                if self._spawn(["./boot-ssh.sh", "install"]) != 0:
                    return fail()
                if self._spawn(["./flash-ios6.sh"]) != 0:
                    return fail()
            self.q.put(("bar", (100, self.T("on_phone"))))
            self.q.put(("step", 4))
            self._status("st_boot")
            if not self._ask_dfu():
                return fail()
            rc = self._spawn(["./boot-ios6.sh", "full"])
            if rc == 0:
                self._status("st_done")
            self.q.put(("done", rc))
            self.q.put(("boot_popup", rc == 0))
        self._start_job(job)

    # ------------------------------------------------------------ upstream flows
    def _skeuse_cmd(self, command, key, *extra):
        if command == "build":
            ios = self.se_ios if key == "se" else "6"
            return ["./tools/skeuse.sh", "build", key, "--ios", ios]
        if command == "install":
            ios = self.se_ios if key == "se" else "6"
            return ["./tools/skeuse.sh", "install", key, "--ios", ios, "--yes"]
        return ["./tools/skeuse.sh", command, key, *extra]

    def _run_upstream(self, title_key, cmd, initial_step=0, n0ir_kind=False, lik_kind=False, popup=False):
        if self.picker.winfo_ismapped() or self.settings.winfo_ismapped():
            self._restore_main()
        self.card.pack_forget()
        self.step_lbl.config(text=self.T("one_step_lbl"), fg=ACCENT_TEXT)
        self.title_lbl.config(text=self.T(title_key))
        self.sub_lbl.config(text=self.T("runs") + " ".join(cmd) + ".")
        self.q.put(("bar", (0, "")))
        self.q.put(("step", initial_step))

        def on_line(line):
            if line.startswith("@@"):
                tag, _, rest = line[2:].partition(" ")
                if tag == "step":
                    try:
                        self.q.put(("step", int(rest.strip())))
                    except ValueError:
                        pass
                elif tag == "progress":
                    pct, _, label = rest.partition("|")
                    try:
                        p = int(pct.strip())
                    except ValueError:
                        p = None
                    self.q.put(("bar", (p if p is not None else 0, label.strip())))
                elif tag == "headline":
                    title, _, sub = rest.partition("|")
                    self.q.put(("text", (title, sub)))
                elif tag == "ipsw":
                    self.lik_ipsw = rest.strip()
                return None
            if n0ir_kind:
                low = line.lower()
                if "dfu mode" in low:
                    self.q.put(("step", 2))
                elif "partition table" in low or "formatted" in low or "copying" in low or "writing" in low:
                    self.q.put(("step", 3))
                elif "ios 6 is installed" in low:
                    self.q.put(("step", 4))
            elif lik_kind:
                low = line.lower()
                if "dfu" in low and ("mode" in low or "enter" in low):
                    self.q.put(("step", 2))
                elif "restoring" in low or "sending" in low or "flashing" in low:
                    self.q.put(("step", 3))
                elif "restore finished" in low or "jailbreak finished" in low or "ramdisk booted" in low:
                    self.q.put(("step", 4))
            return line

        def job():
            rc = self._spawn(cmd, on_line=on_line)
            if rc == 0:
                self.q.put(("step", 4))
                self.q.put(("bar", (100, self.T("done_label"))))
            else:
                self._log(self.T("exit_code", rc=rc))
            self.q.put(("done", rc))
            if popup:
                self.q.put(("boot_popup", rc == 0))
        self._start_job(job)

    def _skeuse_install(self):
        if not self._confirm_erase():
            return
        self._run_upstream("setting_up", self._skeuse_cmd("install", self.dev["key"]), 0)

    def _skeuse_boot(self):
        self._run_upstream("starting", self._skeuse_cmd("boot", self.dev["key"]), 4, popup=True)

    def _skeuse_update(self):
        self._run_upstream("step_update_phone", self._skeuse_cmd("update", self.dev["key"]), 0)

    def _n0ir_install(self):
        if not self._confirm_erase():
            return
        self._run_upstream("setting_up", ["./tools/n0ir.sh", "install", "--erase", "--yes"], 0, n0ir_kind=True)

    def _n0ir_boot(self):
        self._run_upstream("starting", ["./tools/n0ir.sh", "boot"], 4, popup=True)

    def _kit_dir(self):
        return legacy_kit_upstream_dir() if self.dev["source"] == "likup" else legacy_kit_dir()

    def _lik_wrapper(self):
        return "./tools/legacy-ios-kit-upstream.sh" if self.dev["source"] == "likup" else "./tools/legacy-ios-kit.sh"

    def _lik_device(self):
        return (self.lik_dev or {}).get("product") or os.environ.get("LIK_DEVICE", "iPhone6,1")

    def _lik_cmd(self, *args):
        return [self._lik_wrapper(), *args, "--device", self._lik_device()]

    def _lik_restore(self):
        r = RestoreDialog(self).show()
        if not r:
            return
        ipsw, shsh = r
        if not self._confirm_erase():
            return
        self._run_upstream("step_lik_restore", self._lik_cmd("restore", "--ipsw", ipsw, "--shsh", shsh), 1, lik_kind=True)

    def _lik_sshrd(self):
        self._run_upstream("step_lik_sshrd", self._lik_cmd("sshrd"), 2, lik_kind=True)

    def _lik_jailbreak(self):
        self._run_upstream("step_lik_jailbreak", self._lik_cmd("jailbreak"), 3, lik_kind=True)

    def _lik_update(self):
        self._run_upstream("step_lik_update", [self._lik_wrapper(), "update"], 0, lik_kind=True)

    def _close(self):
        self._stop()
        self.destroy()


def main():
    App().mainloop()


if __name__ == "__main__":
    main()
