#!/usr/bin/env python3
"""iOS 6 Manager - sets up and boots iOS 6 on supported 64-bit Apple devices.

iPhone 5s: this port's own scripts. iPhone SE / 6s / 6s Plus: Skeuse Manager.
iPod touch 6: n0ir. Legacy iOS Kit: old devices ("May cu khac").
Standard-library Tk with a small design system (ui.py) and one State for the whole window (state.py)."""
import glob
import json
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
from tkinter import filedialog

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ui  # noqa: E402
from state import State  # noqa: E402
import gate as gatemod  # noqa: E402
import workspace  # noqa: E402
from gate_text import TEXT as GT  # noqa: E402

APP_NAME = "iOS 6 Manager"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KIT = os.environ.get("KIT", os.path.expanduser("~/Legacy-iOS-Kit"))
IRECOVERY = os.path.join(KIT, "bin", "macos", "irecovery") if sys.platform == "darwin" else os.path.join(KIT, "bin", "linux", "x86_64", "irecovery")
STATE_DIR = os.environ.get("IOS6_MANAGER_STATE_DIR", os.path.join(ROOT, "work"))
LANG_FILE = os.path.join(STATE_DIR, "manager_lang")
CONFIG_FILE = os.path.join(STATE_DIR, "manager_config.json")
NARROW_W = 1000

DEVICES = [
    {"key": "5s", "glyph": "5s", "name": "iPhone 5s", "model": "iPhone6,1 / n51ap", "ios": "iOS 6.1.4", "source": "ours", "power": "top"},
    {"key": "se", "glyph": "SE", "name": "iPhone SE", "model": "iPhone8,4 / n69ap", "ios": "iOS 6.1.4 · iOS 7.1.2", "source": "skeuse", "power": "top"},
    {"key": "6s", "glyph": "6s", "name": "iPhone 6s", "model": "iPhone8,1 / n71ap", "ios": "iOS 6.1.4", "source": "skeuse", "power": "side", "experimental": True},
    {"key": "6splus", "glyph": "6s+", "name": "iPhone 6s Plus", "model": "iPhone8,2 / n66ap", "ios": "iOS 6.1.4", "source": "skeuse", "power": "side", "experimental": True},
    {"key": "ipod6", "glyph": "iPod", "name": "iPod touch 6", "model": "iPod7,1 / n102ap", "ios": "iOS 6.1.4", "source": "n0ir", "power": "top"},
    {"key": "legacykitup", "glyph": "Kit", "name": "Legacy iOS Kit", "model": "LukeZGD · máy cũ khác", "ios": "Restore · SHSH · SSH ramdisk · Jailbreak", "source": "lik", "power": "top"},
]
DEV_BY_KEY = {d["key"]: d for d in DEVICES}

STR = {
    "vi": {
        "settings": "Cài đặt", "close": "Đóng", "cancel": "Huỷ", "back": "Quay lại", "ok": "OK",
        "lang_switch": "English", "continue": "Tiếp tục", "select": "Chọn", "coming_soon": "Sắp ra mắt",
        "experimental": "Thử nghiệm",
        "brand_sub": "Đa thiết bị",
        "pick_title": "Chọn thiết bị", "pick_sub": "Mỗi máy dùng công cụ dựng riêng cho phần cứng của nó.",
        "src_ours": "Bản port của mình", "src_skeuse": "Skeuse Manager", "src_n0ir": "n0ir", "src_lik": "Legacy iOS Kit",
        "blurb_5s": "Giao diện cổ điển, trên chip A7 của Apple.", "blurb_se": "iOS 6.1.4 hoặc iOS 7.1.2 phẳng, trên chip A9.",
        "blurb_6s": "iOS 6 trên 6s. Đã thử chip A9 Samsung; không có sóng di động.",
        "blurb_6splus": "iOS 6 trên 6s Plus. Đã thử chip A9 Samsung; không có sóng di động.",
        "blurb_ipod6": "iOS 6 trên iPod touch 6G, nạp vào bộ nhớ mỗi lần bật.",
        "blurb_lik": "Khôi phục bằng SHSH blobs, SSH ramdisk, lưu blobs, jailbreak.",
        "legacy_section": "Máy cũ khác", "legacy_title": "Legacy iOS Kit", "legacy_hint": "Khôi phục · SHSH · SSH ramdisk · Jailbreak",
        "pick_note": "Tethered: mỗi lần bật nguội cần máy tính này và chế độ DFU.",
        "credit": "Thực hiện bởi kzldev — dựa trên Skeuse của KiwiOnGit, n0ir của Dani-error.",
        "ready": "SẴN SÀNG", "first_time": "LẦN ĐẦU",
        "home_title_dev": "iOS {ios} trên {device} của bạn",
        "home_sub_ready": "Khởi động iOS 6 không xoá dữ liệu. Cả hai nút cài đều xoá toàn bộ dữ liệu, không thể hoàn tác.",
        "home_sub_first": "Thiếu tệp khởi động: nút Khởi động iOS 6 chưa dùng được. Cả hai nút cài đều xoá toàn bộ dữ liệu, không thể hoàn tác. Hãy sao lưu trước.",
        "boot_files": "File boot", "built": "sẵn sàng", "not_built": "chưa build",
        "phone": "Thiết bị", "ios_label": "iOS", "engine": "Công cụ", "mode": "Chế độ",
        "mode_value": "tethered: mỗi lần bật nguội cần DFU",
        "engine_ours": "Bản port iPhone 5s (repo này)", "engine_skeuse": "Skeuse Manager của KiwiOnGit",
        "engine_n0ir": "n0ir của Dani-error", "engine_lik": "Legacy iOS Kit của LukeZGD",
        "setup_phone": "Cài iOS 6 · Xoá dữ liệu", "boot_phone": "Khởi động iOS 6",
        "erase_section": "Xoá máy và cài lại", "erase_warn": "Thao tác này xoá toàn bộ iOS, dữ liệu và phân vùng trên {device}. Không thể hoàn tác.",
        "erase_btn": "Cài lại xoá máy · Không hoàn tác",
        "erase_title": "Xoá {device} và cài iOS 6?", "erase_text": "Toàn bộ iOS, dữ liệu và phân vùng trên {device} sẽ bị xoá. Hãy sao lưu dữ liệu quan trọng trước. Tiếp tục?",
        "erase_ok": "Tiếp tục", "erase2_title": "Xác nhận lần cuối", "erase2_text": "Không thể hoàn tác. Xoá toàn bộ {device} và ghi iOS 6?",
        "erase2_ok": "Xoá toàn bộ và cài",
        "one_step": "Từng bước một", "one_step_locked": "Luồng đang chạy — các ô chỉ để theo dõi.", "one_step_idle": "Bấm một ô để chạy riêng bước đó.",
        "btn_prepare": "Chuẩn bị", "btn_iboot": "Tạo bộ khởi động", "btn_kernel": "Tạo nhân hệ thống", "btn_rootfs": "Đóng gói iOS 6",
        "btn_check": "Kiểm tra bộ nhớ", "btn_flash": "Flash · Xoá dữ liệu", "btn_boot": "Khởi động iOS 6",
        "btn_doctor": "Kiểm tra công cụ (doctor)", "btn_build_system": "Dựng hệ thống iOS 6", "btn_install_phone": "Cài lên máy (xoá máy)",
        "btn_check_phone": "Kiểm tra kích hoạt", "btn_update_phone": "Cập nhật không xoá", "btn_boot_skeuse": "Khởi động iOS 6",
        "btn_prepare_files": "Chuẩn bị file", "btn_install_ipod": "Cài iOS 6 (xoá máy)", "btn_info": "Xem iPod đang cắm", "btn_jailbreak": "Thêm jailbreak (Cydia)",
        "btn_lik_restore": "Khôi phục bằng SHSH", "btn_lik_sshrd": "Boot SSH ramdisk", "btn_lik_jailbreak": "Jailbreak thiết bị",
        "btn_lik_update": "Cập nhật kit", "btn_lik_shsh": "Lưu SHSH blobs",
        "cell_run": "đang chạy", "cell_wait": "chờ bạn", "cell_done": "xong", "cell_err": "lỗi", "cell_todo": "chưa tới",
        "step_counter": "BƯỚC {n} / {total}", "running_now": "Đang chạy: {what}",
        "stop_safe": "Dừng (chưa ghi gì)", "stop_wait": "Dừng (máy chưa đổi)", "stop_boot": "Dừng (máy vẫn ở DFU)",
        "card_need": "CẦN BẠN THAO TÁC", "card_now": "ĐANG CHẠY", "card_open_guide": "Mở hướng dẫn DFU", "card_hide": "Ẩn thẻ",
        "details_show": "Xem chi tiết kỹ thuật ▸", "details_hide": "Ẩn chi tiết kỹ thuật ▾",
        "setting_up": "Đang cài iOS 6", "setting_up_sub": "Dựng ảnh cài đặt rồi ghi vào máy. Mọi dữ liệu trên máy sẽ bị xoá.",
        "starting": "Đang khởi động iOS 6", "starting_sub": "Đưa máy vào DFU khi được nhắc, máy tính gửi chuỗi boot.",
        "st_prepare": "Đang chuẩn bị…", "st_prepare_sub": "Kiểm tra máy, dung lượng và các file cần thiết.",
        "st_download": "Đang tải dữ liệu iOS 6…", "st_download_sub": "Đã tải {pct}%",
        "st_build": "Đang dựng hệ thống iOS 6…", "st_build_sub": "Thời gian tùy tốc độ ổ đĩa; đừng tắt ứng dụng.",
        "st_iboot": "Đang dựng iBoot…", "st_iboot_sub": "Tạo bộ khởi động để máy có thể nạp iOS 6.",
        "st_kernel": "Đang dựng kernel…", "st_kernel_sub": "Chuẩn bị phần lõi điều khiển phần cứng của máy.",
        "st_rootfs": "Đang dựng rootfs…", "st_rootfs_sub": "Gom các tệp hệ thống và ứng dụng có sẵn vào bộ cài.",
        "st_save_act": "Đang lưu thông tin kích hoạt…", "st_save_act_sub": "Đọc activation record từ máy trước khi ghi đè.",
        "st_save_act_fail": "Không lưu được thông tin kích hoạt",
        "st_save_act_fail_sub": "Đã dừng trước khi xoá máy. Cần máy đang chạy iOS 6 và SSH qua USB (cổng 2262). Bấm Thử lại sau khi kiểm tra.",
        "st_dfu1": "DFU 1/3 · kiểm tra dung lượng + flash lượt 1", "st_dfu2": "DFU 2/3 · flash lượt 2", "st_dfu3": "DFU 3/3 · boot lần đầu",
        "st_dfu_wait": "Đang chờ máy vào DFU…", "st_dfu_wait_sub": "Làm theo hướng dẫn cửa sổ DFU: giữ Power + Home khoảng 10 giây, thả Power, giữ Home khoảng 10 giây nữa.",
        "st_dfu_ok": "Đã nhận máy ở DFU. Chuẩn bị cài đặt…",
        "st_check_storage": "Đang kiểm tra dung lượng…", "st_check_storage_sub": "Chỉ đọc, chưa ghi gì lên máy.",
        "st_write1": "Đang ghi iOS 6, lượt 1/2. Không rút cáp.", "st_write2": "Đang ghi iOS 6, lượt 2/2. Sắp xong rồi.",
        "st_boot": "Đang khởi động máy lần đầu…", "st_boot_sub": "Đưa máy vào DFU lần 3/3 để gửi chuỗi boot.",
        "st_restore_act": "Đang khôi phục thông tin kích hoạt…", "st_restore_act_sub": "Ghi lại activation record vào iOS 6 vừa cài.",
        "st_restore_act_fail": "Không khôi phục được thông tin kích hoạt",
        "st_restore_act_fail_sub": "iOS 6 đã được ghi nhưng chưa có activation record. Chạy lại bước khôi phục khi máy đã boot xong.",
        "st_done": "Xong. iOS 6 đã chạy trên máy.",
        "st_build_storage_sub": "Bộ cài chưa đủ. Dựng mới cần ít nhất 30 GiB trống; hãy đổi ổ hoặc dọn đủ dung lượng.",
        "st_fail": "Có lỗi xảy ra", "st_fail_sub": "Xem thông báo rồi bấm Thử lại.",
        "st_usb_stall": "Đang chờ thiết bị nhận lại USB. Giữ nguyên cáp, không tắt ứng dụng.",
        "sub_usb_reenum": "Đang chờ USB nhận lại iPhone sau khi chuyển chế độ.",
        "st_usb_reenum_fail": "Mất kết nối USB khi chuyển iBSS / iBEC",
        "st_usb_reenum_fail_sub": "Chưa hoàn thành bước boot. Giữ nguyên bộ cài. Nếu máy không nhận, cắm lại cáp iPhone (không rút ổ làm việc), đưa máy về DFU theo hướng dẫn rồi bấm Thử lại.",
        "st_stall": "Đang chờ công cụ xử lý; trên ổ ngoài có thể mất hàng chục phút. Không tắt ứng dụng.",
        "st_need_dfu": "Đưa máy về DFU để tiếp tục.",
        "st_need_dfu_sub": "Giữ Power + Home khoảng 10 giây, thả Power, giữ Home khoảng 10 giây nữa.",
        "st_dfu_fail": "Vào DFU chưa thành công.",
        "st_dfu_fail_sub": "Làm lại đúng bước DFU này thôi — không tải lại, không dựng lại.",
        "st_usb": "Chưa kết nối được với máy.", "st_usb_sub": "Rút cáp USB, cắm lại (nên cắm thẳng vào Mac), đưa máy vào DFU rồi thử lại.",
        "st_boot_dfu": "Đưa máy về DFU để khởi động.", "st_boot_go": "Đã nhận máy. Đang gửi chuỗi boot…",
        "st_boot_done": "Xong. Máy đã lên màn hình chính.",
        "writing": "Đang ghi vào máy, lượt {n}/2", "on_phone": "Đã ghi xong iOS 6",
        "boot_exit": "boot xong, mã thoát {rc}", "exit_code": "Xong, mã thoát {rc}",
        "done_title": "iOS 6 đã lên!", "done_text": "{device} đã chạy iOS 6. Cảm ứng, Wi-Fi, âm thanh dùng được.",
        "done_btn_home": "Về trang chính", "done_btn_issues": "Lỗi đã biết", "done_btn_details": "Xem chi tiết kỹ thuật",
        "boot_fail_title": "Boot thất bại", "boot_fail_text": "Boot chưa xong. Xem log, đưa máy về DFU rồi thử lại.",
        "known_title": "Lỗi đã biết trên iPhone 5s",
        "known_tag_fixed": "Đã sửa", "known_tag_staged": "Chờ kiểm chứng", "known_tag_open": "Chưa có bản sửa",
        "known_1_t": "Cảm ứng sau khi khoá màn hình", "known_1_d": "Đã sửa: boot-ios6.sh khởi động lại SpringBoard sau khi boot.",
        "known_2_t": "Import nhạc qua Finder / iTunes", "known_2_d": "Đã staged (itdbprepserver + escrow entitlement), chờ dựng lại rootfs và flash lại để kiểm chứng.",
        "known_3_t": "Báo pin sai (BatteryHealth báo Fair / Check Battery)", "known_3_d": "Đang nghiên cứu riêng; chưa có bản sửa kiểm chứng.",
        "dfu_title": "Đưa {device} vào chế độ DFU",
        "dfu_part": "DFU {n}/3 · {purpose}",
        "dfu_intro": "1. Cắm {device} vào máy tính bằng cáp USB.\n2. Tắt hẳn máy.\n3. Tìm {power} và nút HOME tròn.\n\nBấm Bắt đầu rồi làm theo đếm ngược.",
        "power_top": "nút Power (cạnh trên)", "power_side": "nút Power (cạnh phải)",
        "start": "Bắt đầu", "start_over": "Làm lại", "try_again": "Thử lại",
        "dfu_p2": "Giữ Power + Home", "dfu_p2h": "Nhấn cùng lúc Power và Home, giữ cả hai nút.",
        "dfu_p3": "Thả Power, vẫn giữ Home", "dfu_p3h": "Thả nút Power ra, tay vẫn giữ nút HOME.",
        "dfu_step_of": "Bước {i}/{n}", "dfu_looking": "Đang tìm máy trong DFU…", "dfu_live_dfu_ok": "Đã thấy máy ở chế độ DFU ✓",
        "dfu_release": "Thả nút Home", "dfu_checking": "Đang tìm máy…",
        "dfu_plan": "Giữ Power + Home 10 giây. Thả Power, tiếp tục giữ Home 10 giây. Màn hình DFU sẽ tối đen.",
        "dfu_start_btn": "Bắt đầu đếm ngược",
        "dfu_fail": "Máy chưa vào chế độ DFU. Lần đầu hay bị vậy: nếu thấy logo Apple là giữ Power lâu quá; nếu thấy 'Connect to iTunes' là máy đã vào Recovery.",
        "dfu_step_1": "kiểm tra dung lượng + flash lượt 1", "dfu_step_2": "flash lượt 2", "dfu_step_3": "boot lần đầu", "dfu_step_boot": "DFU · Khởi động iOS 6 hằng ngày",
        "settings_sub": "Thư mục, công cụ và đường dẫn kit.", "language": "Ngôn ngữ",
        "project_folder": "Thư mục dự án", "kit_dir": "Thư mục Legacy iOS Kit", "choose": "Chọn…", "update_kit": "Cập nhật kit",
        "open_folder": "Mở thư mục dự án", "clone_upstream": "Tải / cập nhật công cụ gốc", "skeuse_tools": "Skeuse Manager", "n0ir_tools": "n0ir",
        "needs_title": "Máy này còn thiếu gì", "run_setup": "Chạy script setup",
        "missing_title": "Không tìm thấy {tool}", "missing_text": "Chưa có {tool} tại {path}.\n\nMở Cài đặt và kiểm tra đường dẫn, hoặc đặt {env} trỏ tới thư mục mã nguồn.",
        "lik_detect": "Dò thiết bị", "lik_device_row": "Thiết bị kết nối", "lik_no_device": "chưa thấy thiết bị",
        "lik_restore_ok": "Khôi phục", "lik_ipsw_label": "File IPSW", "lik_shsh_label": "SHSH blob",
        "restore_dialog_title": "Khôi phục bằng SHSH blobs",
        "restore_dialog_text": "Chọn file IPSW và SHSH blob của phiên bản muốn khôi phục. Máy sẽ bị xoá. Legacy iOS Kit hướng dẫn vào DFU trong log.",
        "runs": "Chạy ",
        "step_update": "Cập nhật công cụ", "btn_update": "Cập nhật công cụ",
        "gate_title": "Chuẩn bị máy tính", "gate_sub": "Kiểm tra mọi thứ cần có trước khi cài iOS 6. Thiếu mục nào thì cài đúng mục đó.",
        "gate_check_again": "Kiểm tra lại", "gate_continue": "Tiếp tục: chọn máy",
        "gate_wait": "Còn {n} điều kiện cần xử lý trước khi tiếp tục", "install": "Cài", "installing": "Đang cài…", "retry": "Thử lại",
        "gate_ok": "Đã có", "gate_missing": "Còn thiếu", "gate_install_fail": "Cài chưa được: {msg}", "other_device": "Chọn máy khác",
        "details_show_gate": "Chi tiết kỹ thuật", "details_hide_gate": "Ẩn chi tiết kỹ thuật",
        "elapsed": "đã chạy {t}", "sub_wait_ssh": "Đang chờ SSH trên máy…", "sub_ssh_ok": "Đã có SSH — đang kiểm tra dung lượng…",
        "sub_ssh_fail": "Không lên SSH", "sub_pwn_ok": "Đã pwn xong, chuẩn bị gửi iBSS…",
        "sub_sending": "Đang gửi {what} lên máy…",
        "sub_ssh_retry": "Đang thử lại kết nối SSH — giữ nguyên cáp, chưa phải lỗi dừng.",
        "sub_ssh_long_wait": "Đang chờ SSH lâu hơn dự kiến. Giữ nguyên cáp, chờ công cụ hoàn tất.",
        "sub_transport_ready": "Đã xác nhận cầu SSH. Đang chuẩn bị ghi dữ liệu, không rút cáp.",
        "sub_transfer": "Đã truyền nguồn {part}.tar: {done} / {total} MiB · {speed} · ETA {eta}. Không rút cáp.",
        "sub_transfer_done": "Đã truyền nguồn {part}.tar; đang chờ xác nhận từ thiết bị. Không rút cáp.",
        "sub_transfer_wait": "Đang chờ dữ liệu được tiếp nhận; giữ nguyên cáp, không tắt ứng dụng.",
        "sub_flash_verify": "Đang xác minh dữ liệu trên iPhone; không rút cáp.",
        "sub_flash_complete": "Đã xác minh và ghi xong; đang khởi động lại thiết bị.",
        "st_flash_mount_fail": "Không thể gắn phân vùng iOS 6",
        "st_flash_mount_fail_sub": "Đã dừng trước khi chuyển root.tar hoặc data.tar. Phân vùng có thể đã được định dạng; không bấm cài lại khi chưa kiểm tra chi tiết kỹ thuật.",
        "st_flash_transport_fail": "Kết nối ghi iOS 6 đã dừng",
        "st_flash_transport_fail_sub": "Công cụ đã dừng; dữ liệu có thể chưa ghi đủ. Xem chi tiết kỹ thuật trước khi thử lại. Không tự tiếp tục hoặc rút cáp khi app còn đang ghi.",
        "sub_ssh_replug": "Chưa thấy SSH sau 60 giây — rút cáp USB cắm lại (nên cắm thẳng vào máy tính), rồi đợi thêm ít phút.",
        "sub_port62078": "Máy chưa mở được cổng 62078 — thử đổi cổng USB khác hoặc cáp khác, rồi đợi thêm.",
        "st_port_fail": "Không nối được SSH: kẹt cổng 62078",
        "st_port_fail_sub": "Máy có lên nhưng chưa nối được vào dịch vụ cổng 62078. Đổi cổng USB khác hoặc cáp khác (cắm thẳng vào máy tính), rồi bấm Thử lại — app làm tiếp từ DFU đang lỗi, không dựng lại.",
        "dev_mismatch_title": "Sai máy đang cắm",
        "dev_mismatch_text": "Máy đang cắm là {got}, nhưng thẻ đang chọn là {want}. Chưa chạy gì cả — hãy chọn đúng máy hoặc cắm đúng máy rồi thử lại.",
        "unsupported_title": "Rất tiếc",
        "unsupported_text": "Máy đang cắm là {got} — bản này chưa hỗ trợ máy đó. Các máy đang hỗ trợ: iPhone 5s, iPhone SE, iPhone 6s, iPhone 6s Plus, iPod touch 6.",
        "st_pwn_fail": "Chưa xác nhận được bước chuẩn bị DFU",
        "st_pwn_fail_sub": "Công cụ chưa xác nhận pwned DFU của đúng 5s. Chưa gửi iBSS. Xem chi tiết kỹ thuật; nếu công cụ đã dừng, kiểm tra cáp, đưa máy về DFU rồi bấm Thử lại — giữ nguyên bộ cài.",
        "st_ssh_fail": "Máy không lên SSH sau khi flash",
        "st_ssh_fail_sub": "Đã gửi ramdisk nhưng chưa vào được SSH. Rút cáp USB, cắm lại (nên cắm thẳng vào máy tính, tránh hub), đưa máy về DFU lại rồi bấm Thử lại — app làm lại từ DFU 1/3, không dựng lại gì.",
        "st_err_hdr": "Có lỗi xảy ra", "st_err_hdr_sub": "Xem hộp thoại để biết chi tiết và cách xử lý.",
        "bypass_skip": "Đã bỏ qua vì máy bypass", "bypass_title": "Chưa lưu được kích hoạt",
        "bypass_text": "Không lưu được dữ liệu kích hoạt của {device}. Chỉ chọn bỏ qua khi {device} đã được bypass sẵn và không cần dữ liệu kích hoạt này. Nếu chưa chắc, hãy quay lại thử lưu lần nữa.",
        "bypass_btn": "Máy này đã bypass, bỏ qua lưu kích hoạt", "bypass_no": "Quay lại, thử lại",
        "bypass2_title": "Xác nhận lần 2: bỏ qua kích hoạt",
        "bypass2_text": "Bước lưu kích hoạt và bước khôi phục kích hoạt sẽ bị bỏ qua. {device} phải tự vào được màn hình chính sau khi cài; Manager sẽ không tự làm việc này. Không bỏ qua nếu máy đang bị khóa kích hoạt.",
        "bypass2_ok": "Tôi chắc chắn, bỏ qua",
        "dfu_live_none": "Chưa thấy máy", "dfu_live_dfu": "Đã thấy máy ở chế độ DFU",
        "dfu_live_recovery": "Đã thấy máy ở chế độ Recovery",
        "gate_device_help": "Kiểm tra máy / Hướng dẫn DFU", "gate_device_title": "Kiểm tra máy",
        "gate_wait_device": "Chưa thấy máy",
        "gate_device_dfu": "Đang thấy {model} ở chế độ DFU. Cứ để nguyên cáp, bấm tiếp tục để chọn máy.",
        "gate_device_recovery": "Đang thấy {model} ở chế độ Recovery. Cứ để nguyên cáp, bấm tiếp tục để chọn máy.",
        "gate_device_none": "Chưa thấy máy nào ở chế độ DFU hay Recovery. Cắm cáp USB vào máy tính, rồi làm theo các bước dưới đây khi tới bước DFU.",
        "gate_device_steps": "Giữ Power + Home 10 giây. Thả Power, tiếp tục giữ Home 10 giây. Màn hình DFU sẽ tối đen.",
        "gate_unknown_device": "máy của bạn",
        "dep_brew": "Homebrew", "dep_python_tk": "Python có giao diện (Tk)", "dep_xcode": "Công cụ biên dịch của macOS (Xcode CLT)",
        "dep_ldid": "ldid (ký app)", "dep_kit": "Legacy iOS Kit", "dep_pydeps": "Thư viện Python (pyimg4, pymobiledevice3)",
        "dep_ios_sdk": "iPhoneOS 10.3 SDK", "dep_theos_toolchain": "Bộ biên dịch Theos", "dep_sdk_link": "Thử biên dịch và liên kết (ARMv7s)", "dep_ssh_ramdisk": "Bộ SSH ramdisk (iPhone 5s)",
        "ramdisk_missing_title": "Thiếu bộ khởi động SSH ramdisk", "ramdisk_missing_sub": "Chưa ghi gì vào iPhone. Về cổng Chuẩn bị, bấm Dựng ở hàng Bộ SSH ramdisk để có đủ 7 file. Bộ rootfs đã dựng sẽ được giữ.",
        "sdk_missing_title": "Thiếu SDK hoặc bộ biên dịch", "sdk_missing_sub": "Chưa ghi gì vào iPhone. Về cổng Chuẩn bị, cài SDK / bộ biên dịch còn thiếu và bấm Kiểm thử. Các tệp đã tải vẫn được giữ.",
        "dep_skeuse_source": "Mã nguồn Skeuse (d1459a9)", "source_missing_title": "Thiếu mã nguồn Skeuse",
        "source_missing_sub": "Chưa ghi gì vào iPhone. Quay về cổng Chuẩn bị, bấm Cài tại hàng Mã nguồn Skeuse, rồi mở lại luồng cài. Các tệp đã tải vẫn được giữ.",
        "back_gate": "Về cổng chuẩn bị",
        "dep_disk": "Dung lượng ổ đĩa trống", "dep_usb": "Kết nối USB / DFU", "dep_pkg": "Công cụ gói cài đặt",
        "dep_usbmuxd": "usbmuxd", "dep_libimobiledevice": "libimobiledevice", "dep_udev": "Quyền USB (udev)", "dep_clang": "clang",
    },
    "en": {
        "settings": "Settings", "close": "Close", "cancel": "Cancel", "back": "Back", "ok": "OK",
        "lang_switch": "Tiếng Việt", "continue": "Continue", "select": "Select", "coming_soon": "Coming soon",
        "experimental": "Experimental",
        "brand_sub": "Multi-device",
        "pick_title": "Which device is this for?", "pick_sub": "Pick the device to put iOS 6 on. Each uses the tool built for its hardware.",
        "src_ours": "Our port", "src_skeuse": "Skeuse Manager", "src_n0ir": "n0ir", "src_lik": "Legacy iOS Kit",
        "blurb_5s": "The classic look, on Apple's A7.", "blurb_se": "iOS 6.1.4 or the flat iOS 7.1.2, on Apple's A9.",
        "blurb_6s": "iOS 6 on the 6s. Samsung A9 tested; cellular doesn't work.",
        "blurb_6splus": "iOS 6 on the 6s Plus. Samsung A9 tested; cellular doesn't work.",
        "blurb_ipod6": "iOS 6 on the iPod touch 6G, in memory at every start.",
        "blurb_lik": "Restore with SHSH blobs, SSH ramdisk, save blobs, jailbreak.",
        "legacy_section": "Older devices", "legacy_title": "Legacy iOS Kit", "legacy_hint": "Restore · SHSH · SSH ramdisk · Jailbreak",
        "pick_note": "Tethered: every cold boot needs this computer and DFU mode.",
        "credit": "Made by kzldev — based on Skeuse by KiwiOnGit, n0ir by Dani-error.",
        "ready": "READY", "first_time": "FIRST TIME",
        "home_title_dev": "iOS {ios} on your {device}",
        "home_sub_ready": "Boot keeps your data. Installation permanently erases all data.",
        "home_sub_first": "Boot files missing. Installation permanently erases all data. Back up first.",
        "boot_files": "Boot files", "built": "ready", "not_built": "not built yet",
        "phone": "Device", "ios_label": "iOS", "engine": "Tool", "mode": "Mode",
        "mode_value": "tethered: every cold boot needs DFU",
        "engine_ours": "iPhone 5s port (this repo)", "engine_skeuse": "Skeuse Manager by KiwiOnGit",
        "engine_n0ir": "n0ir by Dani-error", "engine_lik": "Legacy iOS Kit by LukeZGD",
        "setup_phone": "Install iOS 6 · Erase all data", "boot_phone": "Boot iOS 6",
        "erase_section": "Erase the device and install", "erase_warn": "This erases all of iOS, the data and the partitions on {device}. It cannot be undone.",
        "erase_btn": "Reinstall · Erase all permanently",
        "erase_title": "Erase this {device} and install iOS 6?", "erase_text": "All of iOS, the data and the partitions on {device} will be erased. Back up anything important first. Continue?",
        "erase_ok": "Continue", "erase2_title": "Final confirmation", "erase2_text": "This cannot be undone. Erase all of {device} and write iOS 6?",
        "erase2_ok": "Erase all and install",
        "one_step": "One step at a time", "one_step_locked": "A flow is running — these cells only show progress.", "one_step_idle": "Click a cell to run that step on its own.",
        "btn_prepare": "Prepare", "btn_iboot": "Build iBoot", "btn_kernel": "Build kernel", "btn_rootfs": "Build rootfs",
        "btn_check": "Check storage", "btn_flash": "Flash · Erase data", "btn_boot": "Boot iOS 6",
        "btn_doctor": "Check the tools (doctor)", "btn_build_system": "Build the iOS 6 system", "btn_install_phone": "Install (erases phone)",
        "btn_check_phone": "Check activation", "btn_update_phone": "Update without erasing", "btn_boot_skeuse": "Boot iOS 6",
        "btn_prepare_files": "Prepare files", "btn_install_ipod": "Install iOS 6 (erases)", "btn_info": "Show the connected iPod", "btn_jailbreak": "Add jailbreak (Cydia)",
        "btn_lik_restore": "Restore with SHSH", "btn_lik_sshrd": "Boot SSH ramdisk", "btn_lik_jailbreak": "Jailbreak device",
        "btn_lik_update": "Update kit", "btn_lik_shsh": "Save SHSH blobs",
        "cell_run": "running", "cell_wait": "waiting for you", "cell_done": "done", "cell_err": "failed", "cell_todo": "not yet",
        "step_counter": "STEP {n} / {total}", "running_now": "Running: {what}",
        "stop_safe": "Stop (nothing written yet)", "stop_wait": "Stop (device unchanged)", "stop_boot": "Stop (device stays in DFU)",
        "card_need": "NEEDS YOU", "card_now": "RUNNING", "card_open_guide": "Open DFU guide", "card_hide": "Hide card",
        "details_show": "Technical details ▸", "details_hide": "Hide technical details ▾",
        "setting_up": "Setting up iOS 6", "setting_up_sub": "Builds the image, then writes it to the device. Everything on it is erased.",
        "starting": "Starting iOS 6", "starting_sub": "Put the device in DFU mode when asked; the computer sends the boot chain.",
        "st_prepare": "Preparing…", "st_prepare_sub": "Checking the device, the free space and the files we need.",
        "st_download": "Downloading the iOS 6 files…", "st_download_sub": "Downloaded {pct}%",
        "st_build": "Building the iOS 6 system…", "st_build_sub": "Duration depends on storage speed; keep the app open.",
        "st_iboot": "Building iBoot…", "st_iboot_sub": "Patching the kernel and making the boot image.",
        "st_kernel": "Building the kernel…", "st_kernel_sub": "Joining the A7 kernel and KPP.",
        "st_rootfs": "Building the rootfs…", "st_rootfs_sub": "Packing the iOS 6 system into the rootfs.",
        "st_save_act": "Saving activation information…", "st_save_act_sub": "Reading the activation record from the device before it is overwritten.",
        "st_save_act_fail": "Could not save the activation information",
        "st_save_act_fail_sub": "Stopped before erasing anything. The device must be running iOS 6 with SSH over USB (port 2262). Press Try again after checking.",
        "st_dfu1": "DFU 1/3 · storage check + flash pass 1", "st_dfu2": "DFU 2/3 · flash pass 2", "st_dfu3": "DFU 3/3 · first boot",
        "st_dfu_wait": "Waiting for the device in DFU mode…", "st_dfu_wait_sub": "Follow the DFU window: hold Power + Home about 10 s, release Power, keep Home about 10 s more.",
        "st_dfu_ok": "Device accepted in DFU. Preparing the installation…",
        "st_check_storage": "Checking storage…", "st_check_storage_sub": "Read-only, nothing is written to the device yet.",
        "st_write1": "Writing iOS 6, pass 1 of 2. Keep the cable in.", "st_write2": "Writing iOS 6, pass 2 of 2. Almost done.",
        "st_boot": "Booting the device for the first time…", "st_boot_sub": "DFU 3/3 to send the boot chain.",
        "st_restore_act": "Restoring activation information…", "st_restore_act_sub": "Writing the activation record back into the new iOS 6.",
        "st_restore_act_fail": "Could not restore the activation information",
        "st_restore_act_fail_sub": "iOS 6 is written but has no activation record yet. Run the restore step again once the device has booted.",
        "st_done": "Done. iOS 6 is running on the device.",
        "st_build_storage_sub": "Existing install files are incomplete. A new build needs at least 30 GiB free; choose another drive or free space.",
        "st_fail": "Something went wrong", "st_fail_sub": "Read the message and press Try again.",
        "st_usb_stall": "Waiting for the device to reconnect over USB. Keep the cable connected.",
        "sub_usb_reenum": "Waiting for the iPhone to reconnect after switching modes.",
        "st_usb_reenum_fail": "USB disconnected during iBSS / iBEC handoff",
        "st_usb_reenum_fail_sub": "Boot did not complete. Keep the existing build. If the device is not detected, reconnect the iPhone cable (not the work drive), enter DFU as instructed and press Try again.",
        "st_stall": "Waiting for the build tool; external drives can take tens of minutes. Keep the app open.",
        "st_need_dfu": "Put the device back into DFU mode to continue.",
        "st_need_dfu_sub": "Hold Power + Home for about 10 s, release Power, keep Home about 10 s more.",
        "st_dfu_fail": "DFU did not succeed.",
        "st_dfu_fail_sub": "Redo this same DFU step only — nothing is downloaded or rebuilt again.",
        "st_usb": "Cannot reach the device.", "st_usb_sub": "Unplug the USB cable, plug it back in, put the device into DFU mode and try again.",
        "st_boot_dfu": "Put the device into DFU mode to boot.", "st_boot_go": "Device received. Sending the boot chain…",
        "st_boot_done": "Done. The device is on the home screen.",
        "writing": "Writing the device, pass {n} of 2", "on_phone": "iOS 6 is written",
        "boot_exit": "boot finished, exit {rc}", "exit_code": "Finished, exit {rc}",
        "done_title": "iOS 6 is up!", "done_text": "{device} is running iOS 6. Touch, Wi-Fi and audio work.",
        "done_btn_home": "Back to home", "done_btn_issues": "Known issues", "done_btn_details": "Technical details",
        "boot_fail_title": "Boot failed", "boot_fail_text": "The boot did not finish. Check the log, put the device back in DFU mode and try again.",
        "known_title": "Known issues on iPhone 5s",
        "known_tag_fixed": "Fixed", "known_tag_staged": "Awaiting verification", "known_tag_open": "No fix yet",
        "known_1_t": "Touch after the screen locks", "known_1_d": "Fixed: boot-ios6.sh restarts SpringBoard after boot.",
        "known_2_t": "Music import via Finder / iTunes", "known_2_d": "Fix staged (itdbprepserver + escrow entitlement), waiting for a rootfs rebuild and reflash to verify.",
        "known_3_t": "Wrong battery reading (BatteryHealth says Fair / Check Battery)", "known_3_d": "Separate research; no verified fix yet.",
        "dfu_title": "Put your {device} into DFU mode",
        "dfu_part": "DFU {n}/3 · {purpose}",
        "dfu_intro": "1. Connect the {device} to this computer with a USB cable.\n2. Turn the device completely off.\n3. Find the {power} and the round HOME button.\n\nPress Start, then follow the countdown.",
        "power_top": "Power button (top)", "power_side": "Power button (right side)",
        "start": "Start", "start_over": "Start over", "try_again": "Try again",
        "dfu_p2": "Hold Power + Home", "dfu_p2h": "Press Power and Home together and hold both.",
        "dfu_p3": "Release Power, keep holding Home", "dfu_p3h": "Let go of Power; the finger stays on HOME.",
        "dfu_step_of": "Step {i}/{n}", "dfu_looking": "Looking for the device in DFU…", "dfu_live_dfu_ok": "Device seen in DFU mode ✓",
        "dfu_release": "Release the Home button", "dfu_checking": "Checking for the device…",
        "dfu_plan": "Hold Power + Home for 10 seconds. Release Power and keep holding Home for 10 seconds. The DFU screen stays black.",
        "dfu_start_btn": "Start the countdown",
        "dfu_fail": "The device did not enter DFU mode. This is common on the first try: if you see the Apple logo, the Power button was held too long; if you see 'Connect to iTunes', it went into Recovery instead.",
        "dfu_step_1": "storage check + flash pass 1", "dfu_step_2": "flash pass 2", "dfu_step_3": "first boot", "dfu_step_boot": "boot iOS 6 from flash",
        "settings_sub": "Folders, tools and the kit path.", "language": "Language",
        "project_folder": "Project folder", "kit_dir": "Legacy iOS Kit folder", "choose": "Choose…", "update_kit": "Update kit",
        "open_folder": "Open project folder", "clone_upstream": "Clone / update upstream tools", "skeuse_tools": "Skeuse Manager", "n0ir_tools": "n0ir",
        "needs_title": "What this computer still needs", "run_setup": "Run the setup script",
        "missing_title": "{tool} was not found", "missing_text": "{tool} is not installed at {path}.\n\nOpen Settings and check the path, or set {env} to your checkout.",
        "lik_detect": "Detect device", "lik_device_row": "Connected device", "lik_no_device": "not detected yet",
        "lik_restore_ok": "Restore", "lik_ipsw_label": "IPSW file", "lik_shsh_label": "SHSH blob",
        "restore_dialog_title": "Restore with SHSH blobs",
        "restore_dialog_text": "Pick the IPSW and the SHSH blob for the version to restore. The device is erased. Legacy iOS Kit guides DFU mode in the log.",
        "runs": "Runs ",
        "step_update": "Update tools", "btn_update": "Update tools",
        "gate_title": "Prepare this computer", "gate_sub": "Check everything the install needs. Anything missing gets its own install button.",
        "gate_check_again": "Check again", "gate_continue": "Continue: choose a device",
        "gate_wait": "{n} requirements still need attention", "install": "Install", "installing": "Installing…", "retry": "Try again",
        "gate_ok": "Ready", "gate_missing": "Missing", "gate_install_fail": "Install failed: {msg}", "other_device": "Choose another device",
        "details_show_gate": "Technical details", "details_hide_gate": "Hide technical details",
        "elapsed": "running {t}", "sub_wait_ssh": "Waiting for SSH on the device…", "sub_ssh_ok": "SSH is up — checking storage…",
        "sub_ssh_fail": "SSH did not come up", "sub_pwn_ok": "pwn done, sending iBSS…",
        "sub_sending": "Sending {what} to the device…",
        "sub_ssh_retry": "Retrying SSH connection — keep the cable connected; this is not a terminal error.",
        "sub_ssh_long_wait": "SSH is taking longer than expected. Keep the cable connected while the tool finishes.",
        "sub_transport_ready": "SSH forwarding confirmed. Preparing to write data; keep the cable connected.",
        "sub_transfer": "Source {part}.tar: {done} / {total} MiB · {speed} · ETA {eta}. Do not unplug.",
        "sub_transfer_done": "Source {part}.tar sent; waiting for device confirmation. Do not unplug.",
        "sub_transfer_wait": "Waiting for data to be accepted. Keep the cable connected and app open.",
        "sub_flash_verify": "Verifying data on iPhone; do not unplug.",
        "sub_flash_complete": "Write and verification completed; rebooting device.",
        "st_flash_mount_fail": "Unable to mount iOS 6 partitions",
        "st_flash_mount_fail_sub": "Stopped before transferring root.tar or data.tar. Partitions may already be formatted; do not retry until technical details have been checked.",
        "st_flash_transport_fail": "iOS 6 write connection stopped",
        "st_flash_transport_fail_sub": "The tool stopped; data may be incomplete. Review technical details before retrying. Do not automatically resume or unplug while the app is writing.",
        "sub_ssh_replug": "No SSH after 60 seconds — unplug and replug the USB cable (straight into the Mac), then wait a little longer.",
        "sub_port62078": "The device did not open port 62078 yet — try another USB port or cable, then wait a little longer.",
        "st_port_fail": "SSH is not reachable: port 62078 is stuck",
        "st_port_fail_sub": "The device booted but the port 62078 service did not answer. Try another USB port or cable (straight into the computer) and press Try again — the app continues from the failed DFU part without rebuilding.",
        "dev_mismatch_title": "Wrong device connected",
        "dev_mismatch_text": "The connected device is {got}, but the selected card is {want}. Nothing was run — select the right device or plug in the right one and try again.",
        "unsupported_title": "Sorry",
        "unsupported_text": "The connected device is {got} — this build does not support it yet. Supported devices: iPhone 5s, iPhone SE, iPhone 6s, iPhone 6s Plus, iPod touch 6.",
        "st_pwn_fail": "Could not confirm DFU preparation",
        "st_pwn_fail_sub": "The tool did not confirm pwned DFU for the selected 5s. iBSS was not sent. Review the technical details; once the tool has stopped, check the cable, enter DFU and press Try again without rebuilding.",
        "st_ssh_fail": "The device did not come up on SSH after the flash",
        "st_ssh_fail_sub": "The ramdisk was sent but SSH never answered. Unplug and replug the USB cable (straight into the Mac, no hub), put the device into DFU again and press Try again — the app continues from DFU 1/3 without rebuilding.",
        "st_err_hdr": "Something went wrong", "st_err_hdr_sub": "See the dialog for the details and how to fix it.",
        "bypass_skip": "Skipped because the device is bypassed", "bypass_title": "Activation could not be saved",
        "bypass_text": "The activation data of {device} could not be saved. Only skip this when {device} is already bypassed and does not need that activation data. If unsure, go back and try saving again.",
        "bypass_btn": "This device is bypassed, skip activation save", "bypass_no": "Go back, try again",
        "bypass2_title": "Second confirmation: skip activation",
        "bypass2_text": "The activation save step and the activation restore step will be skipped. {device} must reach the home screen by itself after the install; the Manager will not do that for you. Do not skip if the device is locked to activation.",
        "bypass2_ok": "I am sure, skip",
        "dfu_live_none": "No device yet", "dfu_live_dfu": "Device seen in DFU mode",
        "dfu_live_recovery": "Device seen in Recovery mode",
        "gate_device_help": "Check device / DFU guide", "gate_device_title": "Device check",
        "gate_wait_device": "No device yet",
        "gate_device_dfu": "{model} is visible in DFU mode. Keep the cable plugged in and press continue to choose the device.",
        "gate_device_recovery": "{model} is visible in Recovery mode. Keep the cable plugged in and press continue to choose the device.",
        "gate_device_none": "No device in DFU or Recovery mode yet. Plug the USB cable into the computer, then follow the steps below when the DFU step arrives.",
        "gate_device_steps": "Hold Power + Home for 10 seconds. Release Power and keep holding Home for 10 seconds. The DFU screen stays black.",
        "gate_unknown_device": "your device",
        "dep_brew": "Homebrew", "dep_python_tk": "Python with GUI (Tk)", "dep_xcode": "macOS build tools (Xcode CLT)",
        "dep_ldid": "ldid (app signing)", "dep_kit": "Legacy iOS Kit", "dep_pydeps": "Python libraries (pyimg4, pymobiledevice3)",
        "dep_ios_sdk": "iPhoneOS 10.3 SDK", "dep_theos_toolchain": "Theos toolchain", "dep_sdk_link": "Compile and link test (ARMv7s)", "dep_ssh_ramdisk": "SSH ramdisk (iPhone 5s)",
        "ramdisk_missing_title": "SSH ramdisk files missing", "ramdisk_missing_sub": "Nothing has been written to the iPhone. Return to Preparation and build the SSH ramdisk (7 files). Your existing rootfs remains.",
        "sdk_missing_title": "SDK or toolchain missing", "sdk_missing_sub": "Nothing has been written to the iPhone. Return to Preparation to install the missing SDK/toolchain and run Verify; existing downloads remain.",
        "dep_skeuse_source": "Skeuse source (d1459a9)", "source_missing_title": "Skeuse source is missing",
        "source_missing_sub": "Nothing has been written to the iPhone. Return to the preparation gate, install Skeuse source and restart the setup flow. Existing downloads remain.",
        "back_gate": "Back to preparation",
        "dep_disk": "Free disk space", "dep_usb": "USB / DFU connection", "dep_pkg": "Package tools",
        "dep_usbmuxd": "usbmuxd", "dep_libimobiledevice": "libimobiledevice", "dep_udev": "USB permissions (udev)", "dep_clang": "clang",
    },
}


def load_lang():
    try:
        v = open(LANG_FILE).read().strip()
        if v in ("vi", "en"):
            return v
    except Exception:
        pass
    return "vi"


def save_lang(lang):
    try:
        os.makedirs(os.path.dirname(LANG_FILE), exist_ok=True)
        open(LANG_FILE, "w").write(lang)
    except Exception:
        pass


def load_config():
    try:
        return json.load(open(CONFIG_FILE))
    except Exception:
        return {}


def save_config(cfg):
    try:
        os.makedirs(os.path.dirname(CONFIG_FILE), exist_ok=True)
        json.dump(cfg, open(CONFIG_FILE, "w"))
    except Exception:
        pass


def kit_dir_from_config():
    return load_config().get("kit_dir") or KIT


def skeuse_dir():
    for d in (os.environ.get("SKEUSE_DIR"), os.path.expanduser("~/.capy/work/SkeuseManager"),
              os.path.expanduser("~/SkeuseManager"), os.path.join(ROOT, "third_party", "SkeuseManager")):
        if d and os.path.isdir(os.path.join(d, "skeuse_installer")):
            return d
    return os.environ.get("SKEUSE_DIR") or os.path.expanduser("~/SkeuseManager")


def n0ir_dir():
    for d in (os.environ.get("N0IR_DIR"), os.path.expanduser("~/.capy/work/n0ir"),
              os.path.expanduser("~/n0ir"), os.path.join(ROOT, "third_party", "n0ir")):
        if d and os.path.isdir(os.path.join(d, "n0ir")):
            return d
    return os.environ.get("N0IR_DIR") or os.path.expanduser("~/n0ir")


def legacy_kit_dir():
    env = os.environ.get("LEGACY_KIT_DIR")
    if env:
        return env
    cfg = load_config().get("lik_dir")
    return cfg or kit_dir_from_config()


def legacy_kit_upstream_dir():
    env = os.environ.get("LEGACY_KIT_UPSTREAM_DIR")
    if env:
        return env
    cfg = load_config().get("likup_dir")
    return cfg or os.path.expanduser("~/Legacy-iOS-Kit")


def lik_blobs(kit=None):
    root = kit or legacy_kit_dir()
    out = []
    for d in (os.path.join(root, "saved", "shsh"), os.path.join(root, "shsh")):
        out += glob.glob(os.path.join(d, "**", "*.shsh*"), recursive=True)
    return out


def close_finder_windows():
    if sys.platform != "darwin":
        return
    try:
        subprocess.run(["osascript", "-e", 'tell application "Finder" to close every window'], capture_output=True, timeout=5)
    except Exception:
        pass


# Same idea as the FinderPause guard in sqmrak/rust-ios-kit (docs/architecture.md): while a phone sits
# in DFU/Recovery, SIGSTOP the macOS device discovery agents so Finder cannot grab it mid-restore,
# and SIGCONT them again once the device is back in a normal mode or the app closes.
FINDER_AGENTS = ("AMPDevicesAgent", "AMPDeviceDiscoveryAgent", "MobileDeviceUpdater")
_finder_paused = False


def pause_finder_discovery():
    global _finder_paused
    if sys.platform != "darwin" or _finder_paused:
        return
    _finder_paused = True
    try:
        subprocess.run(["killall", "-STOP", *FINDER_AGENTS], capture_output=True, timeout=5)
    except Exception:
        pass


def resume_finder_discovery():
    global _finder_paused
    if sys.platform != "darwin" or not _finder_paused:
        return
    _finder_paused = False
    try:
        subprocess.run(["killall", "-CONT", *FINDER_AGENTS], capture_output=True, timeout=5)
    except Exception:
        pass


def device_mode():
    try:
        out = subprocess.run([IRECOVERY, "-q"], capture_output=True, text=True, timeout=5).stdout
    except Exception:
        return None
    if "MODE: DFU" in out:
        return "dfu"
    if "MODE: Recovery" in out:
        return "recovery"
    return None


def detected_device():
    """Read the device currently visible to irecovery (DFU or Recovery). Returns {product, model, name, mode} or None."""
    try:
        out = subprocess.run([IRECOVERY, "-q"], capture_output=True, text=True, timeout=5).stdout
    except Exception:
        return None
    info = {}
    for ln in out.splitlines():
        if ":" in ln:
            k, _, v = ln.partition(":")
            info[k.strip().upper()] = v.strip()
    if "PRODUCT" not in info and "MODEL" not in info:
        return None
    mode = info.get("MODE", "")
    return {"product": info.get("PRODUCT", ""), "model": info.get("MODEL", ""),
            "name": info.get("NAME", "") or info.get("PRODUCT", ""), "mode": mode}


# ====================================================================== widgets for the gate grid
class Sheet(tk.Toplevel):
    """Centered modal sheet over the app window (grab) used for every question the app asks."""

    def __init__(self, app, title, width=460):
        super().__init__(app)
        self.app = app
        self.previous_focus = app.focus_get()
        self.withdraw()
        self.transient(app)
        self.title(title)
        self.resizable(False, False)
        self.result = None
        self.width = width
        t = app.theme
        self.configure(bg=t["sep"])
        outer = tk.Frame(self, bg=t["surface"], padx=24, pady=20)
        outer.pack(fill="both", expand=True, padx=1, pady=1)
        self.body = outer
        tk.Label(outer, text=title, font=t.font(17, "bold"), fg=t["text"], bg=t["surface"], anchor="w",
                 justify="left", wraplength=width - 48).pack(fill="x")
        self.protocol("WM_DELETE_WINDOW", lambda: self.done(self.esc_value))
        self.esc_value = None
        self.bind("<Escape>", lambda e: self.done(self.esc_value))

    def text(self, s):
        return tk.Label(self.body, text=s, font=self.app.theme.font(13), fg=self.app.theme["text2"],
                        bg=self.app.theme["surface"], anchor="w", justify="left", wraplength=self.width - 48).pack(fill="x", pady=(10, 0))

    def row(self):
        r = tk.Frame(self.body, bg=self.app.theme["surface"])
        r.pack(fill="x", pady=(20, 0))
        return r

    def done(self, v):
        self.result = v
        try:
            self.grab_release()
        except Exception:
            pass
        self._clear_scrim()
        previous = self.previous_focus
        self.destroy()
        def restore_focus():
            try:
                (previous if previous is not None and previous.winfo_exists() else self.app).focus_set()
            except tk.TclError:
                pass
        self.app.after_idle(restore_focus)

    def _clear_scrim(self):
        sc = getattr(self, "_scrim", None)
        if sc is not None:
            try:
                sc.destroy()
            except Exception:
                pass
            self._scrim = None

    def show(self):
        self.update_idletasks()
        w = max(self.winfo_reqwidth(), self.width)
        h = self.winfo_reqheight()
        x = self.app.winfo_rootx() + max(0, (self.app.winfo_width() - w) // 2)
        y = self.app.winfo_rooty() + max(0, (self.app.winfo_height() - h) // 2)
        self._scrim = None
        self.geometry(f"{w}x{h}+{x}+{y}")
        self.deiconify()
        try:
            self.wait_visibility()
            self.lift()
            self.focus_force()
            self.grab_set()
        except Exception:
            pass
        self.wait_window()
        self._clear_scrim()
        return self.result


def draw_keys(parent, theme, power):
    c = tk.Canvas(parent, width=210, height=82, highlightthickness=0, bg=parent.cget("bg"))
    c.pack()
    ink = theme["accent_text"]
    c.create_rectangle(45, 8, 85, 79, outline=theme["text"], width=2)
    c.create_oval(61, 67, 69, 75, outline=ink, width=2)
    c.create_line(71, 71, 115, 71, fill=ink)
    c.create_text(120, 71, text="Home", anchor="w", fill=ink)
    x, y = (74, 5) if power == "top" else (88, 27)
    c.create_line(x, y, 115, y, width=3, fill=ink)
    c.create_text(120, max(y, 10), text="Power", anchor="w", fill=ink)


class DfuWizard(Sheet):
    """Guided DFU countdown for one DFU part (1/3, 2/3, 3/3). Returns ok / again / cancel."""

    def __init__(self, app, part, purpose):
        T = app.T
        self.part, self.purpose = part, purpose
        super().__init__(app, T("dfu_title", device=app.dev["name"]), 520)
        self.power = T("power_" + app.dev["power"])
        self.text(T("dfu_intro", device=app.dev["name"], power=self.power))
        draw_keys(self.body, app.theme, app.dev["power"])
        self.part_lbl = tk.Label(self.body, text=T("dfu_part", n=part, purpose=purpose) if part else purpose, font=app.theme.font(13, "bold"),
                                 fg=app.theme["accent_text"], bg=app.theme["surface"], anchor="w")
        self.part_lbl.pack(fill="x", pady=(10, 0))
        self.status_lbl = tk.Label(self.body, text=T("dfu_live_none"), font=app.theme.font(12, "bold"),
                                   fg=app.theme["text2"], bg=app.theme["surface"], anchor="w")
        self.status_lbl.pack(fill="x", pady=(6, 0))
        self.plan_lbl = tk.Label(self.body, text=T("dfu_plan"), font=app.theme.font(12), fg=app.theme["text2"],
                                 bg=app.theme["surface"], anchor="w", justify="left", wraplength=460)
        self.plan_lbl.pack(fill="x", pady=(6, 0))
        self.PHASES = [(10, T("dfu_p2"), T("dfu_p2h")), (10, T("dfu_p3"), T("dfu_p3h"))]
        self.dyn = tk.Frame(self.body, bg=app.theme["surface"])
        self.dyn.pack(fill="x", pady=(12, 0))
        self.phase = self.hint = self.cv = None
        self.alive = True
        self.found = False
        self.running = False
        self._watch_last = "?"
        self._phase_t0 = 0.0
        self._chk_t0 = 0.0
        self.i = 0
        self.row_buttons()
        self._fit_size()
        pause_finder_discovery()
        threading.Thread(target=self._watch, daemon=True).start()

    def _fit_size(self):
        try:
            self.update_idletasks()
            w = max(self.winfo_reqwidth(), self.width)
            h = self.winfo_reqheight()
            x = self.app.winfo_rootx() + max(0, (self.app.winfo_width() - w) // 2)
            y = self.app.winfo_rooty() + max(0, (self.app.winfo_height() - h) // 2)
            self.geometry(f"{w}x{h}+{x}+{y}")
        except tk.TclError:
            pass

    def row_buttons(self):
        T, th = self.app.T, self.app.theme
        for w in self.dyn.winfo_children():
            w.destroy()
        row = tk.Frame(self.dyn, bg=th["surface"])
        row.pack(fill="x")
        if not self.running:
            ui.RoundButton(row, th, T("dfu_start_btn"), self.start, "primary").pack(side="right")
            ui.RoundButton(row, th, T("cancel"), lambda: self.done("cancel"), "quiet").pack(side="right", padx=(0, 8))
        else:
            ui.RoundButton(row, th, T("start_over"), lambda: self._again(), "secondary").pack(side="left")
            ui.RoundButton(row, th, T("cancel"), lambda: self._cancel(), "quiet").pack(side="left", padx=(8, 0))

    def start(self):
        th = self.app.theme
        if self.running:
            return
        for w in self.dyn.winfo_children():
            w.destroy()
        self.phase = tk.Label(self.dyn, text="", font=th.font(16, "bold"), bg=th["surface"], fg=th["text"],
                              wraplength=460, justify="center")
        self.phase.pack(pady=(2, 0))
        self.cv = tk.Canvas(self.dyn, width=180, height=180, bg=th["surface"], highlightthickness=0)
        self.cv.pack(pady=6)
        self.hint = tk.Label(self.dyn, text="", font=th.font(13), bg=th["surface"], fg=th["text2"], wraplength=460, justify="center")
        self.hint.pack()
        row = tk.Frame(self.dyn, bg=th["surface"])
        row.pack(pady=(12, 0))
        ui.RoundButton(row, th, self.app.T("start_over"), self._again, "secondary").pack(side="left", padx=(0, 8))
        ui.RoundButton(row, th, self.app.T("cancel"), self._cancel, "quiet").pack(side="left")
        self.running = True
        self.i = 0
        self._phase_t0 = time.time()
        self._set_phase()
        self._fit_size()
        self._tick()

    def _set_phase(self):
        total, title, hint = self.PHASES[self.i]
        T = self.app.T
        self.phase.config(text=f"{T('dfu_step_of', i=self.i + 1, n=len(self.PHASES))} · {title}")
        self.hint.config(text=hint)
        self._draw(1.0, str(total))

    def _again(self):
        self.alive = False
        self.done("again")

    def _cancel(self):
        self.alive = False
        self.done("cancel")

    def _set_status(self, mode):
        th = self.app.theme
        T = self.app.T
        if not self.alive:
            return
        try:
            if mode == "dfu":
                self.status_lbl.config(text=T("dfu_live_dfu_ok"), fg=th["ok"])
            elif mode == "recovery":
                self.status_lbl.config(text=T("dfu_live_recovery"), fg=th["warn"])
            else:
                self.status_lbl.config(text=T("dfu_live_none"), fg=th["text2"])
        except tk.TclError:
            pass

    def _watch(self):
        while self.alive and not self.found:
            try:
                mode = device_mode()
            except Exception:
                mode = None
            if mode != self._watch_last:
                self._watch_last = mode
                try:
                    self.after(0, lambda m=mode: self._set_status(m))
                except Exception:
                    pass
                if mode == "dfu":
                    pause_finder_discovery()
                    close_finder_windows()
                    self.app.bring_to_front()
                    self.found = True
                    try:
                        self.after(0, self._found_dfu)
                    except Exception:
                        pass
                    return
            time.sleep(0.5)

    def _found_dfu(self):
        if not self.alive:
            return
        self._set_status("dfu")
        self.after(900, self._finish_ok)

    def _finish_ok(self):
        if self.alive:
            self.alive = False
            self.done("ok")

    def _draw(self, frac, label):
        c, th = self.cv, self.app.theme
        c.delete("all")
        c.create_oval(10, 10, 170, 170, outline=th["sep"], width=10)
        if frac > 0:
            c.create_arc(10, 10, 170, 170, start=90, extent=-359.9 * min(1.0, frac), style="arc", outline=th["accent"], width=10)
        c.create_text(90, 90, text=label, font=th.font(44, "bold"), fill=th["text"])

    def _tick(self):
        if not self.alive or self.found or not self.running:
            return
        total, title, hint = self.PHASES[self.i]
        left = max(0, total - int(time.time() - self._phase_t0))
        self._draw(left / float(total) if total else 0, str(left))
        if left <= 0:
            if self.i + 1 < len(self.PHASES):
                self.i += 1
                self._phase_t0 = time.time()
                self._set_phase()
                self.after(60, self._tick)
                return
            self._start_check()
            return
        self.after(100, self._tick)

    def _start_check(self):
        T = self.app.T
        self.phase.config(text=T("dfu_looking"))
        self.hint.config(text=T("dfu_checking"))
        self._chk_t0 = time.time()
        self._tick_check()

    def _tick_check(self):
        if not self.alive or self.found:
            return
        left = max(0, 10 - int(time.time() - self._chk_t0))
        self._draw(left / 10.0, str(left))
        if left <= 0:
            self._show_fail()
            return
        self.after(200, self._tick_check)

    def _show_fail(self):
        th = self.app.theme
        for w in self.dyn.winfo_children():
            w.destroy()
        tk.Label(self.dyn, text=self.app.T("dfu_fail"), font=th.font(13), bg=th["surface"], fg=th["text2"],
                 wraplength=460, justify="left").pack(pady=10, anchor="w")
        row = tk.Frame(self.dyn, bg=th["surface"])
        row.pack(fill="x")
        ui.RoundButton(row, th, self.app.T("try_again"), lambda: self.done("again"), "primary").pack(side="right")
        ui.RoundButton(row, th, self.app.T("cancel"), lambda: self.done("cancel"), "quiet").pack(side="right", padx=(0, 8))
        self._fit_size()

    def done(self, v):
        self.alive = False
        super().done(v)


class RestoreDialog(Sheet):
    """Pick the IPSW and SHSH blob to restore with Legacy iOS Kit."""

    def __init__(self, app):
        T = app.T
        super().__init__(app, T("restore_dialog_title"), 560)
        th = app.theme
        self.text(T("restore_dialog_text"))
        self.ipsw_var = tk.StringVar(value=self._default_ipsw(app))
        self.shsh_var = tk.StringVar(value=self._default_shsh(app))
        for label, var in ((T("lik_ipsw_label"), self.ipsw_var), (T("lik_shsh_label"), self.shsh_var)):
            tk.Label(self.body, text=label, font=th.font(12, "bold"), fg=th["text"], bg=th["surface"], anchor="w").pack(fill="x", pady=(12, 3))
            row = tk.Frame(self.body, bg=th["surface"])
            row.pack(fill="x")
            tk.Entry(row, textvariable=var, font=th.font(12), bg=th["surface2"], fg=th["text"], relief="flat",
                     insertbackground=th["text"]).pack(side="left", fill="x", expand=True, ipady=4)
            ui.RoundButton(row, th, T("choose"), lambda v=var: self._browse(v), "secondary").pack(side="left", padx=(8, 0))
        self.err = tk.Label(self.body, text="", font=th.font(12, "bold"), fg=th["danger"], bg=th["surface"], anchor="w")
        self.err.pack(fill="x", pady=(8, 0))
        row = tk.Frame(self.body, bg=th["surface"])
        row.pack(fill="x", pady=(12, 0))
        ui.RoundButton(row, th, T("cancel"), lambda: self.done(None), "quiet").pack(side="right", padx=(8, 0))
        ui.RoundButton(row, th, T("lik_restore_ok"), self._ok, "danger").pack(side="right")

    @staticmethod
    def _default_ipsw(app):
        if app.lik_ipsw and os.path.isfile(app.lik_ipsw):
            return app.lik_ipsw
        for pattern in (os.path.join(ROOT, "ipsw", "iPhone6,1_*Restore.ipsw"),
                        os.path.join(app._kit_dir(), "*iPhone6,1*Restore.ipsw")):
            hits = sorted(glob.glob(pattern))
            if hits:
                return hits[-1]
        return ""

    @staticmethod
    def _default_shsh(app):
        hits = [b for b in lik_blobs(app._kit_dir()) if "iPhone6,1" in os.path.basename(b) or "n51ap" in os.path.basename(b)]
        return hits[-1] if hits else ""

    def _browse(self, var):
        from tkinter import filedialog
        kind = "IPSW" if var is self.ipsw_var else "SHSH"
        patterns = [("IPSW", "*.ipsw")] if kind == "IPSW" else [("SHSH", "*.shsh*"), ("All", "*")]
        p = filedialog.askopenfilename(parent=self, title=kind, filetypes=patterns, initialdir=os.path.dirname(var.get()) or None)
        if p:
            var.set(p)

    def _ok(self):
        ipsw, shsh = self.ipsw_var.get().strip(), self.shsh_var.get().strip()
        if not (os.path.isfile(ipsw) and os.path.isfile(shsh)):
            self.err.config(text=self.app.T("lik_shsh_label") + " / " + self.app.T("lik_ipsw_label"))
            return
        self.done((ipsw, shsh))


# ====================================================================== app
class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.theme = ui.Theme()
        self.st = State()
        self.st.lang = load_lang()
        self.title(APP_NAME)
        self.geometry(os.environ.get("IOS6_MANAGER_GEOMETRY", "1120x780"))
        self.minsize(860, 620)
        self.configure(bg=self.theme["bg"])
        self.q = queue.Queue()
        self.logpath = os.path.join(STATE_DIR, "manager.log")
        try:
            os.makedirs(os.path.dirname(self.logpath), exist_ok=True)
            open(self.logpath, "w").close()
        except OSError:
            pass
        self.proc = None
        self._status_ts = time.time()
        self._stalled = False
        self._cur_cmd = ""
        self._sub_fixed = False
        self._built_key = None
        self._grid_mode = None
        self._angle = 0
        self._card = None
        self._card_action = None
        self._lik_dev = None
        self._lik_vers = []
        self.lik_ipsw = None
        self._dfu_hint_open = False
        self._log_visible = False
        self._details_cache = []
        self._frame = 0
        self._step_t0 = None
        self._last_active = -1
        self._sub_base = ""
        self._bypass = False
        self._ssh_wait_t0 = None
        self._ssh_hinted = False
        self._flash_transfer = None
        self._flash_verifying = False
        self._last_ssh_failed = False
        self._last_failure_kind = None
        self.dev = DEVICES[0]
        self.st.device_key = None
        self.st.subscribe(self._render)
        self._build_shell()
        self.st.screen = os.environ.get("IOS6_MANAGER_SCREEN", "gate")
        if self.st.screen == "device":
            key = os.environ.get("IOS6_MANAGER_DEVICE", "5s")
            self.dev = DEV_BY_KEY.get(key, DEVICES[0])
            self.st.device_key = self.dev["key"]
            self.st.ready = self._device_ready()
        self._render()
        self.after(40, self._pump)
        self.after(90, self._tick)
        self._dev_last_mode = None
        threading.Thread(target=self._watch_device, daemon=True).start()
        self.after(1200, self._poll_appearance)
        self.protocol("WM_DELETE_WINDOW", self._close)
        self.bind("<Configure>", self._on_configure)
        if os.environ.get("IOS6_MANAGER_DEMO"):
            self.after(300, self._demo_state)
        if os.environ.get("IOS6_MANAGER_DETAILS"):
            self.after(500, self._toggle_details)
        if os.environ.get("IOS6_MANAGER_FRONT"):
            self.lift()
            self.attributes("-topmost", True)
            self.focus_force()
            self.after(2500, lambda: self.attributes("-topmost", False))

    # ------------------------------------------------------------ translation
    def T(self, key, **kw):
        s = STR.get(self.st.lang, STR["vi"]).get(key, STR["vi"].get(key, key))
        return s.format(**kw) if kw else s

    # ------------------------------------------------------------ shell (persistent overlay card)
    def _build_shell(self):
        self.container = tk.Frame(self, bg=self.theme["bg"])
        self.container.pack(fill="both", expand=True)
        self._build_card()

    def _build_card(self):
        if self._card is not None:
            try:
                self._card.destroy()
            except Exception:
                pass
        th = self.theme
        self._card = tk.Frame(self, bg=th["surface"], highlightthickness=1, highlightbackground=th["sep"], padx=16, pady=12)
        self._card_body = tk.Frame(self._card, bg=th["surface"])
        self._card_body.pack(fill="both", expand=True)
        self._card_icon = tk.Canvas(self._card_body, width=18, height=18, bg=th["surface"], highlightthickness=0)
        self._card_title = tk.Label(self._card_body, text="", font=th.font(13, "bold"), fg=th["text"], bg=th["surface"],
                                    anchor="w", justify="left", wraplength=280)
        self._card_sub = tk.Label(self._card_body, text="", font=th.font(12), fg=th["text2"], bg=th["surface"],
                                  anchor="w", justify="left", wraplength=300)
        self._card_btn_row = tk.Frame(self._card_body, bg=th["surface"])

    # ------------------------------------------------------------ device watcher (any device, any screen)
    def bring_to_front(self):
        def apply():
            try:
                self.deiconify()
                self.lift()
                self.attributes("-topmost", True)
                self.focus_force()
                self.after(1400, lambda: self.attributes("-topmost", False))
            except tk.TclError:
                pass
            if sys.platform == "darwin":
                try:
                    subprocess.run(["osascript", "-e",
                                    'tell application "System Events" to set frontmost of (first process whose unix id is %d) to true' % os.getpid()],
                                   capture_output=True, timeout=5)
                except Exception:
                    pass
        self._ui(apply)

    def _watch_device(self):
        while True:
            try:
                mode = device_mode()
            except Exception:
                mode = None
            # The picker is read-only; do not interfere with Finder before an active user-approved flow.
            if mode in ("dfu", "recovery") and self.st.running():
                pause_finder_discovery()
                if self._dev_last_mode is None:
                    self.bring_to_front()
            elif _finder_paused:
                resume_finder_discovery()
            self._dev_last_mode = mode
            time.sleep(0.8)

    # ------------------------------------------------------------ appearance poll
    def _poll_appearance(self):
        def work():
            try:
                new_dark = ui.DARK_FLAG if ui.DARK_FLAG is not None else ui.system_dark()
                new_motion = ui.reduce_motion() and os.environ.get("IOS6_MANAGER_MOTION") != "1"
            except Exception:
                new_dark, new_motion = self.theme.dark, self.theme.motion

            def apply():
                try:
                    if new_dark != self.theme.dark or new_motion != self.theme.motion:
                        self.theme.dark = new_dark
                        self.theme.colors = dict(ui.DARK if new_dark else ui.LIGHT)
                        self.theme.motion = new_motion
                        self._built_key = None
                        self._build_shell()
                        self._render()
                    self.after(1500, self._poll_appearance)
                except tk.TclError:
                    pass
            self._ui(apply)
        threading.Thread(target=work, daemon=True).start()

    def _on_configure(self, e):
        if e.widget is self:
            self._update_card()

    # ------------------------------------------------------------ build the current screen
    def _clear(self):
        for w in self.container.winfo_children():
            w.destroy()
        self._grid_mode = None
        self._cells = []
        self._gate_rows = {}

    def _render(self):
        st = self.st
        key = (st.screen, st.device_key, self.theme.dark, st.lang)
        if key != self._built_key:
            self._built_key = key
            self._clear()
            self._build_screen()
        if st.screen == "device":
            self._update_device()
        if st.screen == "gate":
            self._update_gate()
        self._update_card()

    def _build_screen(self):
        if self.st.screen == "gate":
            self._build_gate()
        elif self.st.screen == "picker":
            self._build_picker()
        elif self.st.screen == "device":
            self._build_device()
        elif self.st.screen == "settings":
            self._build_settings()

    def _lbl(self, parent, text="", size=13, weight="normal", color="text", bg="bg", wrap=0, anchor="w"):
        th = self.theme
        return tk.Label(parent, text=text, font=th.font(size, weight), fg=th[color], bg=th[bg], anchor=anchor,
                        justify="left", wraplength=wrap or 0)

    def _brand(self, parent, bg="bg"):
        row = tk.Frame(parent, bg=self.theme[bg])
        tk.Label(row, text="6", font=self.theme.font(13, "bold"), fg=self.theme["on_accent"], bg=self.theme["accent"],
                 width=2, height=1).pack(side="left")
        tk.Label(row, text=APP_NAME, font=self.theme.font(17, "bold"), fg=self.theme["text"], bg=self.theme[bg]).pack(side="left", padx=(8, 0))
        return row

    # ==================================================================== gate screen
    def _build_gate(self):
        th = self.theme
        self._gate_deps = None
        self._workspace_busy = False
        self._gate_details = False
        wrap = tk.Frame(self._scroll_page(), bg=th["bg"])
        wrap.pack(fill="both", expand=True, padx=40, pady=28)
        top = tk.Frame(wrap, bg=th["bg"])
        top.pack(fill="x")
        self._brand(top).pack(side="left")
        ui.RoundButton(top, th, self.T("lang_switch"), self._toggle_lang, "quiet").pack(side="right")
        ui.RoundButton(top, th, self.T("settings"), self._open_settings, "quiet").pack(side="right", padx=(0, 8))
        self._lbl(wrap, self.T("gate_title"), 22, "bold").pack(fill="x", pady=(20, 0))
        self._lbl(wrap, self.T("gate_sub"), 13, "normal", "text2", wrap=760).pack(fill="x", pady=(4, 14))
        self._gate_list = tk.Frame(wrap, bg=th["bg"])
        self._gate_list.pack(fill="both", expand=True)
        bottom = tk.Frame(wrap, bg=th["bg"])
        bottom.pack(fill="x", pady=(14, 0))
        self._gate_hint = self._lbl(bottom, "", 12, "normal", "text2")
        self._gate_hint.pack(fill="x", pady=(0, 8))
        controls = tk.Frame(bottom, bg=th["bg"])
        controls.pack(fill="x")
        for column in (0, 1):
            controls.columnconfigure(column, weight=1, uniform="gate")
        self._gate_help = ui.RoundButton(controls, th, self.T("gate_device_help"), self._gate_device_help, "secondary", height=44)
        self._gate_help.grid(row=0, column=0, sticky="ew", padx=(0, 4), pady=4)
        self._gate_det = ui.RoundButton(controls, th, self.T("details_show_gate"), self._toggle_gate_details, "quiet", height=44)
        self._gate_det.grid(row=0, column=1, sticky="ew", padx=(4, 0), pady=4)
        self._gate_again = ui.RoundButton(controls, th, self.T("gate_check_again"), self._refresh_gate, "secondary", height=44)
        self._gate_again.grid(row=1, column=0, sticky="ew", padx=(0, 4), pady=4)
        self._gate_go = ui.RoundButton(controls, th, self.T("gate_continue"), self._gate_continue, "primary", height=44)
        self._gate_go.grid(row=1, column=1, sticky="ew", padx=(4, 0), pady=4)
        self._refresh_gate()

    def _refresh_gate(self):
        if self._workspace_busy or any(d.busy for d in (self._gate_deps or [])):
            return
        for w in self._gate_list.winfo_children():
            w.destroy()
        self._gate_rows = {}
        self._gate_deps = gatemod.check(ROOT, kit_dir_from_config())
        for dep in self._gate_deps:
            self._gate_row(dep)
        self._update_gate()

    def _dep_name(self, key):
        return self.T("dep_" + key) if ("dep_" + key) in STR.get(self.st.lang, {}) else GT.get("dep_" + key, key)

    def _gate_row(self, dep):
        th = self.theme
        row = tk.Frame(self._gate_list, bg=th["surface"], highlightthickness=1, highlightbackground=th["sep"], padx=14, pady=8)
        row.pack(fill="x", pady=(0, 6))
        icon = tk.Canvas(row, width=18, height=18, bg=th["surface"], highlightthickness=0)
        icon.pack(side="left")
        left = tk.Frame(row, bg=th["surface"])
        left.pack(side="left", padx=(12, 0), fill="x", expand=True)
        tk.Label(left, text=self._dep_name(dep.key), font=th.font(13, "bold"), fg=th["text"], bg=th["surface"], anchor="w").pack(fill="x")
        detail = tk.Label(left, text="", font=th.font(12), fg=th["text2"], bg=th["surface"], anchor="w", justify="left", wraplength=620)
        detail.pack(fill="x")
        left.bind("<Configure>", lambda event: detail.configure(wraplength=max(100, event.width - 4)))
        right = tk.Frame(row, bg=th["surface"])
        right.pack(side="right")
        data = {"row": row, "icon": icon, "detail": detail, "right": right, "dep": dep}
        self._gate_rows[dep.key] = data
        self._paint_gate_row(data)

    def _toggle_gate_details(self):
        self._gate_details = not self._gate_details
        self._gate_det.set_text(self.T("details_hide_gate") if self._gate_details else self.T("details_show_gate"))
        for data in self._gate_rows.values():
            self._paint_gate_row(data)

    def _paint_gate_row(self, data):
        th = self.theme
        dep = data["dep"]
        c = data["icon"]
        c.delete("all")
        right = data["right"]
        for w in right.winfo_children():
            w.destroy()
        detail = dep.detail
        if self._gate_details and dep.raw:
            detail = detail + " · " + dep.raw
        if dep.busy:
            ui.draw_icon(c, 1, 1, "clock", th["accent"])
            timer = tk.Label(right, bg=th["surface"], fg=th["accent_text"], font=th.font(12, "bold"))
            timer.pack(side="right")
            def tick():
                if not dep.busy:
                    return
                seconds = int(time.monotonic() - dep.started_at)
                rows = list(self._gate_rows.values())
                done = sum(bool(row["dep"].ok) for row in rows)
                timer.config(text=f"{seconds // 60:02}:{seconds % 60:02}")
                status = f"{done}/{len(rows)} mục đã sẵn sàng" if self.st.lang == "vi" else f"{done}/{len(rows)} items ready"
                verb = self.T("installing")
                if dep.key == "sdk_link":
                    verb = "Đang kiểm thử…" if self.st.lang == "vi" else "Testing…"
                elif dep.key == "ssh_ramdisk":
                    verb = "Đang dựng offline…" if self.st.lang == "vi" else "Building offline…"
                data["detail"].config(text=f"{verb} · {status}", fg=th["accent_text"])
                timer.after(1000, tick)
            tick()
            return
        if dep.state == "wait":
            ui.draw_icon(c, 1, 1, "info", th["accent_text"])
            data["detail"].config(text=detail, fg=th["text2"])
            tk.Label(right, text=self.T("gate_wait_device"), font=th.font(12, "bold"), fg=th["text2"], bg=th["surface"]).pack(side="right")
            return
        if dep.key == "disk":
            ui.draw_icon(c, 1, 1, "check" if dep.ok else "warning", th["ok"] if dep.ok else th["warn"])
            data["detail"].config(text=detail, fg=th["text2"])
            self._gate_change = ui.RoundButton(right, th, "Đổi ổ / thư mục" if self.st.lang == "vi" else "Change drive / folder",
                                               self._choose_workspace, "secondary", height=44)
            self._gate_change.pack(side="right")
            self._gate_change.set_enabled(not self._workspace_busy and not any(d.busy for d in (self._gate_deps or [])))
            return
        if dep.ok:
            ui.draw_icon(c, 1, 1, "check", th["ok"])
            data["detail"].config(text=detail, fg=th["text2"])
            tk.Label(right, text=self.T("gate_ok"), font=th.font(12, "bold"), fg=th["ok"], bg=th["surface"]).pack(side="right")
        else:
            ui.draw_icon(c, 1, 1, "warning", th["warn"])
            data["detail"].config(text=detail, fg=th["text2"])
            if dep.fix:
                lbl = self.T("retry") if getattr(self, "_gate_last_fail", None) == dep.key else self.T("install")
                if dep.key == "sdk_link":
                    lbl = "Kiểm thử" if self.st.lang == "vi" else "Verify"
                elif dep.key == "ssh_ramdisk":
                    lbl = "Dựng" if self.st.lang == "vi" else "Build"
                button = ui.RoundButton(right, th, lbl, lambda d=dep: self._run_gate_fix(d), "secondary")
                button.pack(side="right")
                button.set_enabled(not any(d.busy for d in (self._gate_deps or [])))
            else:
                tk.Label(right, text=self.T("gate_missing"), font=th.font(12, "bold"), fg=th["warn"], bg=th["surface"]).pack(side="right")

    def _run_gate_fix(self, dep):
        if dep.busy or any(d.busy for d in (self._gate_deps or [])):
            return
        dep.started_at = time.monotonic()
        dep.busy = True
        for data in self._gate_rows.values():
            self._paint_gate_row(data)
        self._update_gate()

        def work():
            try:
                ok, msg = dep.fix()
            except Exception as ex:
                ok, msg = False, str(ex)
            self.q.put(("call", lambda: self._gate_fix_done(dep, ok, msg)))
        threading.Thread(target=work, daemon=True).start()

    def _gate_fix_done(self, dep, ok, msg):
        dep.busy = False
        self._gate_last_fail = None if ok else dep.key
        self._refresh_gate()
        if not ok:
            data = self._gate_rows.get(dep.key)
            if data is not None:
                data["detail"].config(text=self.T("gate_install_fail", msg=(msg or "")[:160]), fg=self.theme["danger"])

    def _update_gate(self):
        if not hasattr(self, "_gate_go") or self._gate_deps is None:
            return
        bad = [d for d in self._gate_deps if d.blocking and not d.ok]
        any_busy = self._workspace_busy or any(d.busy for d in self._gate_deps)
        self._gate_again.set_enabled(not any_busy)
        if bad:
            self._gate_hint.config(text=self.T("gate_wait", n=len(bad)))
            self._gate_go.set_enabled(False)
        else:
            self._gate_hint.config(text="")
            self._gate_go.set_enabled(not any_busy)

    def _choose_workspace(self):
        if self._workspace_busy or any(d.busy for d in (self._gate_deps or [])):
            return
        vi = self.st.lang == "vi"
        selected = filedialog.askdirectory(parent=self, initialdir=ROOT, mustexist=True,
                  title="Chọn thư mục trên ổ làm việc" if vi else "Choose a folder on the work drive")
        if not selected:
            return
        try:
            status = workspace.inspect(selected)
        except OSError:
            status = None
        th = self.theme
        if not status or not status["ready"]:
            d = Sheet(self, "Chưa thể dùng thư mục này" if vi else "Folder unavailable", 510)
            if not status:
                msg = "Không kiểm tra được ổ." if vi else "Unable to check the drive."
            elif vi:
                msg = f"Còn trống {status['free']:.1f} GB, cần ít nhất 30 GB."
                msg += f" Cần dọn thêm {status['need']:.1f} GB hoặc đổi ổ." if status["need"] > 0 else ""
                msg += " Không ghi được vào thư mục; hãy chọn nơi khác." if not status["writable"] else ""
            else:
                msg = f"{status['free']:.1f} GiB free; 30 GiB required. Free {status['need']:.1f} GiB or change drives."
                if not status["writable"]: msg += " This folder is not writable."
            d.text(selected + "\n" + msg)
            ui.RoundButton(d.row(), th, self.T("ok"), lambda: d.done(True), "primary").pack(side="right")
            d.show()
            return
        d = Sheet(self, "Tạo khu làm việc mới" if vi else "Create a new workspace", 540)
        msg = (f"{selected}\nCòn trống {status['free']:.1f} GB; đã thử ghi được. "
               "App chỉ tạo thư mục mới và sao chép mã nguồn, không chuyển hoặc xoá file cũ. "
               "Nếu ổ không hỗ trợ liên kết tệp (exFAT), app sẽ tạo một file ảnh APFS mới, không định dạng ổ.")
        if not vi:
            msg = (f"{selected}\n{status['free']:.1f} GiB free and writable. "
                   "Create a new folder with source files only. No old data is moved or deleted. "
                   "On exFAT, a new APFS disk image is created without formatting the drive.")
        d.text(msg)
        row = d.row()
        ui.RoundButton(row, th, "Tạo và mở" if vi else "Create and open", lambda: d.done(True), "primary").pack(side="right")
        ui.RoundButton(row, th, self.T("cancel"), lambda: d.done(False), "quiet").pack(side="right", padx=8)
        if not d.show():
            return
        self._workspace_busy = True
        self._gate_go.set_enabled(False)
        self._gate_again.set_enabled(False)
        self._gate_change.set_enabled(False)
        self._gate_hint.config(text="Đang tạo khu làm việc mới…" if vi else "Creating new workspace…")
        kit = kit_dir_from_config()
        def worker():
            try:
                dest = workspace.create(ROOT, selected, allow_image=True)
                self._ui(lambda: self._open_workspace(dest, kit))
            except Exception as exc:
                message = str(exc)
                self._ui(lambda: self._workspace_failed(message))
        threading.Thread(target=worker, daemon=True).start()

    def _workspace_failed(self, message):
        self._workspace_busy = False
        self._refresh_gate()
        d = Sheet(self, "Không tạo được khu làm việc" if self.st.lang == "vi" else "Workspace creation failed", 500)
        d.text(message)
        ui.RoundButton(d.row(), self.theme, self.T("ok"), lambda: d.done(True), "primary").pack(side="right")
        d.show()

    def _open_workspace(self, dest, kit):
        env = dict(os.environ)
        for key in ("IOS6_MANAGER_SCREEN", "IOS6_MANAGER_DEMO", "IOS6_MANAGER_DEVICE", "IOS6_MANAGER_STATE_DIR", "IOS6_MANAGER_DETAILS"):
            env.pop(key, None)
        env["KIT"] = kit
        try:
            langfile = dest / "work" / "manager_lang"
            langfile.write_text(self.st.lang)
            subprocess.Popen([sys.executable, str(dest / "manager" / "ios6_manager.py")],
                             cwd=dest, env=env, start_new_session=True)
        except OSError as exc:
            self._workspace_failed(str(exc))
            return
        self._workspace_busy = False
        self._close()

    def _gate_continue(self):
        if self._workspace_busy or any(d.blocking and not d.ok for d in (self._gate_deps or [])):
            return
        # Re-check right before leaving the gate; free capacity can change after the last scan.
        if not gatemod._disk_dep(ROOT, None).ok:
            self._refresh_gate()
            return
        self.st.screen = "picker"
        self._render()

    def _gate_device_help(self):
        """Check the USB cable / device and show the DFU steps right from the gate screen."""
        th = self.theme
        irc = os.path.join(kit_dir_from_config(), "bin", "macos" if sys.platform == "darwin" else "linux", "irecovery")
        try:
            out = subprocess.run([irc, "-q"], capture_output=True, text=True, timeout=6).stdout
        except Exception:
            out = ""
        mode = None
        model = None
        for ln in out.splitlines():
            if ln.startswith("MODE:"):
                mode = ln.split(":", 1)[1].strip()
            if ln.startswith("NAME:"):
                model = ln.split(":", 1)[1].strip()
        d = Sheet(self, self.T("gate_device_title"), 500)
        if mode == "DFU":
            d.text(self.T("gate_device_dfu").format(model=model or self.T("gate_unknown_device")))
        elif mode == "Recovery":
            d.text(self.T("gate_device_recovery").format(model=model or self.T("gate_unknown_device")))
        else:
            d.text(self.T("gate_device_none"))
        draw_keys(d.body, th, "top")
        tk.Label(d.body, text=self.T("gate_device_steps"), font=th.font(13), fg=th["text"], bg=th["surface"],
                 anchor="w", justify="left", wraplength=440).pack(fill="x", pady=(10, 0))
        row = d.row()
        ui.RoundButton(row, th, self.T("ok"), lambda: d.done(True), "primary").pack(side="right")
        d.show()

    # ==================================================================== picker screen
    def _scroll_page(self, **pack):
        frame = tk.Frame(self.container, bg=self.theme["bg"])
        frame.pack(fill="both", expand=True, **pack)
        view = tk.Canvas(frame, highlightthickness=0, bg=self.theme["bg"])
        bar = tk.Scrollbar(frame, command=view.yview)
        bar.pack(side="right", fill="y")
        view.configure(yscrollcommand=bar.set)
        view.pack(fill="both", expand=True)
        page = tk.Frame(view, bg=self.theme["bg"])
        item = view.create_window(0, 0, window=page, anchor="nw")
        page.bind("<Configure>", lambda e: view.configure(scrollregion=view.bbox("all")))
        view.bind("<Configure>", lambda e: view.itemconfigure(item, width=e.width))

        def wheel(event):
            if str(event.widget).startswith(str(page)) and not isinstance(event.widget, tk.Text):
                view.yview_scroll(-int(event.delta), "units")
        handle = self.bind("<MouseWheel>", wheel, add="+")
        def reveal(event):
            if not str(event.widget).startswith(str(page)):
                return
            view.update_idletasks()
            height = max(1, page.winfo_height())
            top = event.widget.winfo_rooty() - page.winfo_rooty()
            bottom = top + event.widget.winfo_height()
            y = view.canvasy(0)
            if top < y:
                view.yview_moveto(max(0, top - 8) / height)
            elif bottom > y + view.winfo_height():
                view.yview_moveto(max(0, bottom - view.winfo_height() + 8) / height)
        focus_handle = self.bind("<FocusIn>", reveal, add="+")
        def cleanup(event):
            if event.widget is view:
                self.unbind("<MouseWheel>", handle)
                self.unbind("<FocusIn>", focus_handle)
        view.bind("<Destroy>", cleanup)
        page.scroll_view = view
        return page

    def _guide(self):
        vi = self.st.lang == "vi"
        d = Sheet(self, "Hướng dẫn iPhone 5s" if vi else "iPhone 5s guide", 540)
        th = self.theme
        chapters = [
            ("USB", "Cắm cáp USB trực tiếp. Kiểm tra tên máy trước khi chọn thẻ. Sao lưu trước khi cài vì máy sẽ bị xoá." if vi else
             "Connect directly over USB. Check the device name. Back up before installing as this erases the phone."),
            ("DFU", self.T("dfu_plan")),
            ("Cài đặt" if vi else "Install", "Cài mới cần ba lượt DFU. Lượt 1 kiểm tra và ghi phân vùng. Lượt 2 ghi iOS. Lượt 3 khởi động lần đầu." if vi else
             "Three DFU sessions for installation. Check and partition, write iOS, then boot for the first time."),
            ("Mở lại" if vi else "Restart", "Mỗi lần bật lại cần một lượt DFU riêng. Mở Manager từ thư mục dự án bằng lệnh sau rồi chọn Khởi động iOS 6." if vi else
             "Each cold boot needs its own DFU session. Run this in the project folder and choose Boot iOS 6.")
        ]
        nav = d.row()
        draw_keys(d.body, th, "top")
        body = tk.Text(d.body, height=6, width=46, wrap="word", font=th.font(13),
                       bg=th["surface"], fg=th["text"], selectbackground=th["accent"],
                       selectforeground=th["on_accent"], relief="flat")
        body.pack(fill="x", pady=10)
        def select(index):
            body.config(state="normal")
            body.delete("1.0", "end")
            body.insert("end", chapters[index][1] + ("\n\n./launch.sh" if index == 3 else ""))
            body.config(state="disabled")
        for i, (title, _) in enumerate(chapters):
            ui.RoundButton(nav, th, title, lambda n=i: select(n), "secondary").pack(side="left", padx=3)
        select(0)
        actions = d.row()
        def copy_command():
            d.clipboard_clear()
            d.clipboard_append("./launch.sh")
        ui.RoundButton(actions, th, "Sao chép lệnh mở app" if vi else "Copy launch command", copy_command, "secondary").pack(side="left")
        ui.RoundButton(actions, th, self.T("ok"), lambda: d.done(True), "primary").pack(side="right")
        d.show()

    def _build_picker(self):
        th = self.theme
        wrap = tk.Frame(self._scroll_page(), bg=th["bg"])
        wrap.pack(fill="both", expand=True, padx=40, pady=28)
        top = tk.Frame(wrap, bg=th["bg"])
        top.pack(fill="x")
        self._brand(top).pack(side="left")
        ui.RoundButton(top, th, self.T("lang_switch"), self._toggle_lang, "quiet").pack(side="right")
        ui.RoundButton(top, th, self.T("settings"), self._open_settings, "quiet").pack(side="right", padx=(0, 8))
        self._lbl(wrap, self.T("pick_title"), 22, "bold").pack(fill="x", pady=(20, 0))
        self._lbl(wrap, self.T("pick_sub"), 13, "normal", "text2", wrap=760).pack(fill="x", pady=(4, 12))
        vi = self.st.lang == "vi"
        ui.RoundButton(top, th, "Hướng dẫn 5s" if vi else "5s guide", self._guide, "quiet").pack(side="right", padx=8)
        live = self._lbl(wrap, "", 13, "bold", "accent_text")
        live.pack(fill="x")
        def refresh_info(info):
            if info:
                name = " · ".join(info[k] for k in ("name", "product", "model", "mode") if info.get(k))
                live.config(text=("Đang cắm " if vi else "Connected ") + name)
            else:
                live.config(text="Chưa thấy máy ở Recovery hoặc DFU" if vi else "No Recovery or DFU device detected")
            live.after(2500, poll)
        def poll():
            def read():
                result = detected_device()
                self.q.put(("call", lambda: refresh_info(result) if live.winfo_exists() else None))
            threading.Thread(target=read, daemon=True).start()
        poll()
        self._lbl(wrap, "Recovery là chế độ khôi phục có hình cáp. DFU là chế độ nạp phần mềm với màn hình đen." if vi else
                  "Recovery shows a cable. DFU loads firmware with a black screen.", 12, wrap=730).pack(fill="x", pady=6)
        draw_keys(wrap, th, "top")
        grid = tk.Frame(wrap, bg=th["bg"])
        grid.pack(fill="x")
        mains = [d for d in DEVICES if d["source"] != "lik"]
        for i, dev in enumerate(mains):
            card = self._device_card(grid, dev)
            card.grid(row=i // 3, column=i % 3, sticky="nsew", padx=(0, 12), pady=(0, 12))
        for c in range(3):
            grid.columnconfigure(c, weight=1, uniform="card")
        self._lbl(wrap, self.T("legacy_section"), 17, "bold").pack(fill="x", pady=(8, 6))
        kit = DEV_BY_KEY["legacykitup"]
        card = self._device_card(wrap, kit)
        card.pack(fill="x")
        self._lbl(wrap, self.T("pick_note"), 12, "normal", "text2").pack(fill="x", pady=(12, 0))
        self._lbl(wrap, self.T("credit"), 12, "normal", "text3").pack(side="bottom", fill="x", pady=(8, 0))

    def _device_card(self, parent, dev):
        th = self.theme
        card = tk.Frame(parent, bg=th["surface"], highlightthickness=1, highlightbackground=th["sep"], padx=16, pady=14, cursor="hand2")
        top = tk.Frame(card, bg=th["surface"])
        top.pack(fill="x")
        icon = tk.Canvas(top, width=34, height=44, bg=th["surface"], highlightthickness=0)
        icon.pack(side="left")
        ui.round_rect(icon, 2, 1, 32, 43, 6, fill=th["surface2"], outline=th["sep"])
        icon.create_text(17, 23, text=dev["glyph"], fill=th["text"], font=th.font(11, "bold"))
        txt = tk.Frame(top, bg=th["surface"])
        txt.pack(side="left", padx=(12, 0), fill="x", expand=True)
        name = dev["name"] + (" · " + self.T("experimental") if dev.get("experimental") else "")
        tk.Label(txt, text=name, font=th.font(13, "bold"), fg=th["text"], bg=th["surface"], anchor="w", justify="left", wraplength=200).pack(fill="x")
        tk.Label(txt, text=dev["model"], font=th.font(12), fg=th["text2"], bg=th["surface"], anchor="w").pack(fill="x")
        tk.Label(txt, text=dev["ios"], font=th.font(12, "bold"), fg=th["accent_text"], bg=th["surface"], anchor="w").pack(fill="x", pady=(2, 0))
        blurb = self.T("blurb_" + dev["key"]) if ("blurb_" + dev["key"]) in STR.get(self.st.lang, {}) else self.T("blurb_lik")
        tk.Label(card, text=blurb, font=th.font(12), fg=th["text2"], bg=th["surface"], anchor="w", justify="left", wraplength=230).pack(fill="x", pady=(8, 0))
        bot = tk.Frame(card, bg=th["surface"])
        bot.pack(fill="x", pady=(10, 0))
        tk.Label(bot, text=self.T("src_" + dev["source"]), font=th.font(11, "bold"), fg=th["accent_text"], bg=th["accent_soft"],
                 padx=8, pady=2).pack(side="left")
        ui.RoundButton(bot, th, self.T("select"), lambda k=dev["key"]: self._choose(k), "primary", height=32).pack(side="right")

        def click(_e=None, k=dev["key"]):
            self._choose(k)

        for w in (card, top, txt, icon):
            w.bind("<Button-1>", click)
        return card

    # ==================================================================== device screen
    def _main_label(self):
        src = self.dev["source"]
        if src == "skeuse":
            return self.T("btn_install_phone")
        if src == "n0ir":
            return self.T("btn_install_ipod")
        if src == "lik":
            return self.T("btn_lik_restore")
        return self.T("setup_phone")

    def _boot_label(self):
        src = self.dev["source"]
        if src == "skeuse" or src == "n0ir":
            return self.T("btn_boot_skeuse")
        if src == "lik":
            return self.T("btn_lik_sshrd")
        return self.T("boot_phone")

    def _device_gate(self, selected=None):
        """Before Cài/Boot: show which device is connected, block a mismatch, decline unsupported models."""
        dev = selected or self.dev
        info = detected_device()
        known = {d["model"].split(" / ")[0]: d for d in DEVICES}
        if info is None:
            return True
        prod = info.get("product", "")
        model = info.get("model", "")
        parts = [x.strip() for x in dev["model"].split(" / ")]
        want = parts[0]
        want_model = parts[1] if len(parts) > 1 else ""
        if (not prod or prod == want) and (not model or not want_model or model.lower() == want_model.lower()):
            return True
        if dev["source"] == "lik":
            return True
        if selected or "iPod" in info.get("name", "") or prod in known:
            other = known.get(prod)
            nm = other["name"] if other else info.get("name")
            d = Sheet(self, self.T("dev_mismatch_title"), 500)
            d.esc_value = False
            d.text(self.T("dev_mismatch_text", got=f"{info.get('name') or prod} ({prod} {model})", want=f"{dev['name']} ({dev['model']})"))
            row = d.row()
            ui.RoundButton(row, th := self.theme, self.T("ok"), lambda: d.done(True), "primary").pack(side="right")
            d.show()
            return False
        d = Sheet(self, self.T("unsupported_title"), 500)
        d.esc_value = False
        d.text(self.T("unsupported_text", got=f"{info.get('name') or prod} ({prod} {model})"))
        row = d.row()
        ui.RoundButton(row, self.theme, self.T("ok"), lambda: d.done(True), "primary").pack(side="right")
        d.show()
        return False

    def _do_main(self, confirm=True):
        if not self._device_gate():
            return
        src = self.dev["source"]
        if src == "skeuse":
            return self._skeuse_install()
        if src == "n0ir":
            return self._n0ir_install()
        if src == "lik":
            return self._lik_restore()
        return self._setup_flow()

    def _do_boot(self, confirm=True):
        if not self._device_gate():
            return
        src = self.dev["source"]
        if src == "skeuse":
            return self._skeuse_boot()
        if src == "n0ir":
            return self._n0ir_boot()
        if src == "lik":
            return self._lik_sshrd()
        return self._boot_only()

    def _build_device(self):
        th = self.theme
        self.dev = DEV_BY_KEY.get(self.st.device_key, DEVICES[0])
        self._side = tk.Frame(self.container, bg=th["side"], width=236)
        self._side.pack(side="left", fill="y")
        self._side.pack_propagate(False)
        self._build_sidebar()
        main = self._scroll_page(side="left")
        head = tk.Frame(main, bg=th["bg"])
        head.pack(fill="x", padx=28, pady=(20, 0))
        self._head_top = tk.Frame(head, bg=th["bg"])
        self._head_top.pack(fill="x")
        self._step_lbl = tk.Label(self._head_top, text="", font=th.font(12, "bold"), fg=th["ok"], bg=th["bg"], anchor="w")
        self._step_lbl.pack(side="left")
        self._head_btns = tk.Frame(self._head_top, bg=th["bg"])
        self._head_btns.pack(side="right")
        ui.RoundButton(self._head_btns, th, self.T("lang_switch"), self._toggle_lang, "quiet").pack(side="right")
        ui.RoundButton(self._head_btns, th, self.T("settings"), self._open_settings, "quiet").pack(side="right", padx=(0, 8))
        self._title_lbl = tk.Label(head, text="", font=th.font(22, "bold"), fg=th["text"], bg=th["bg"], anchor="w",
                                   justify="left", wraplength=620)
        self._title_lbl.pack(fill="x", pady=(4, 0))
        self._sub_lbl = tk.Label(head, text="", font=th.font(13), fg=th["text2"], bg=th["bg"], anchor="w",
                                 justify="left", wraplength=620)
        self._sub_lbl.pack(fill="x", pady=(2, 0))
        def wrap_header(event):
            width = max(120, event.width - 4)
            self._title_lbl.configure(wraplength=width)
            self._sub_lbl.configure(wraplength=width)
        head.bind("<Configure>", wrap_header)
        self._bar_wrap = tk.Frame(head, bg=th["bg"])
        self._bar = ui.ProgressBar(self._bar_wrap, th, height=8)
        self._bar.pack(side="top", fill="x", expand=True, pady=8)
        self._pct_lbl = tk.Label(self._bar_wrap, text="", font=th.font(12, "bold"), fg=th["accent_text"], bg=th["bg"], anchor="w", justify="left", wraplength=500)
        self._pct_lbl.pack(side="bottom", fill="x")
        self._info = tk.Frame(main, bg=th["bg"])
        self._info.pack(fill="x", padx=28, pady=(14, 0))
        self._build_info_card()
        self._actions = tk.Frame(main, bg=th["bg"])
        self._actions.pack(fill="x", padx=28, pady=(12, 0))
        self._run_lbl = tk.Label(self._actions, text="", font=th.font(12, "bold"), fg=th["accent_text"], bg=th["bg"], anchor="w")
        self._btn_boot = ui.RoundButton(self._actions, th, self._boot_label(), self._do_boot, "secondary")
        self._btn_boot.pack(side="top", anchor="w", pady=(0, 6))
        self._btn_main = ui.RoundButton(self._actions, th, self._main_label(), self._do_main, "primary")
        self._btn_main.pack(side="top", anchor="w")
        self._btn_stop = ui.RoundButton(self._actions, th, self.T("stop_safe"), self._stop, "secondary")
        self._erase_card = tk.Frame(main, bg=th["danger_soft"], highlightthickness=1, highlightbackground=th["danger"], padx=14, pady=10)
        self._erase_card.pack(fill="x", padx=28, pady=(10, 0))
        erow = tk.Frame(self._erase_card, bg=th["danger_soft"])
        erow.pack(fill="x")
        ec = tk.Canvas(erow, width=18, height=18, bg=th["danger_soft"], highlightthickness=0)
        ec.pack(side="left", anchor="n")
        ui.draw_icon(ec, 1, 1, "warning", th["danger"])
        warning = tk.Label(erow, text=self.T("erase_warn", device=self.dev["name"]), font=th.font(12), fg=th["text"],
                           bg=th["danger_soft"], anchor="w", justify="left", wraplength=420)
        warning.pack(side="left", padx=(10, 0), fill="x", expand=True)
        erow.bind("<Configure>", lambda event: warning.configure(wraplength=max(120, event.width - 32)))
        self._btn_erase = ui.RoundButton(self._erase_card, th, self.T("erase_btn"), self._do_main, "danger", height=44)
        self._btn_erase.pack(anchor="w", pady=(10, 0))
        self._grid_wrap = tk.Frame(main, bg=th["bg"])
        self._grid_wrap.pack(fill="x", padx=28, pady=(14, 0))
        self._grid_title = tk.Label(self._grid_wrap, text=self.T("one_step"), font=th.font(13, "bold"), fg=th["text"], bg=th["bg"], anchor="w")
        self._grid_title.pack(fill="x")
        self._grid_hint = tk.Label(self._grid_wrap, text="", font=th.font(12), fg=th["text2"], bg=th["bg"], anchor="w")
        self._grid_hint.pack(fill="x", pady=(0, 6))
        self._grid = tk.Frame(self._grid_wrap, bg=th["bg"])
        self._grid.pack(fill="x")
        for c in range(3):
            self._grid.columnconfigure(c, weight=1, uniform="cell")
        self._device_scroll = main.scroll_view
        foot = tk.Frame(main, bg=th["bg"])
        foot.pack(side="bottom", fill="x", padx=28, pady=(8, 12))
        self._det_btn = ui.RoundButton(foot, th, self.T("details_show"), self._toggle_details, "quiet", height=44)
        self._det_btn.pack(anchor="w")
        self._logwrap = tk.Frame(foot, bg=th["log_bg"])
        self._details = tk.Text(self._logwrap, height=6, font=(self.theme.family, 10), bg=th["log_bg"], fg=th["log_fg"],
                                relief="flat", padx=12, pady=8, state="disabled", wrap="word", cursor="arrow", insertwidth=0, takefocus=0)
        self._details.pack(fill="both", expand=True)
        if self.st.details_open:
            self._logwrap.pack(fill="x", pady=(8, 0))
            self._det_btn.set_text(self.T("details_hide"))

    def _build_sidebar(self):
        th = self.theme
        side = self._side
        head = tk.Frame(side, bg=th["side"])
        head.pack(fill="x", padx=16, pady=(18, 0))
        tk.Label(head, text="6", font=th.font(13, "bold"), fg=th["on_accent"], bg=th["accent"], width=2).pack(side="left")
        tk.Label(head, text=APP_NAME, font=th.font(13, "bold"), fg=th["side_ink"], bg=th["side"]).pack(side="left", padx=(8, 0))
        plate = tk.Frame(side, bg=th["bg"], highlightthickness=1, highlightbackground=th["sep"], padx=10, pady=8)
        plate.pack(fill="x", padx=16, pady=(14, 0))
        tk.Label(plate, text=self.dev["glyph"], font=th.font(12, "bold"), fg=th["text"], bg=th["surface2"], width=4, pady=4).pack(side="left")
        ptext = tk.Frame(plate, bg=th["bg"])
        ptext.pack(side="left", padx=(8, 0), fill="x", expand=True)
        tk.Label(ptext, text=self.dev["name"], font=th.font(13, "bold"), fg=th["text"], bg=th["bg"], anchor="w").pack(fill="x")
        tk.Label(ptext, text=self.T("src_" + self.dev["source"]), font=th.font(11), fg=th["text2"], bg=th["bg"], anchor="w").pack(fill="x")
        ui.RoundButton(side, th, self.T("other_device"), self._back_to_picker, "quiet").pack(fill="x", padx=16, pady=(10, 0))
        self._phase_cv = tk.Canvas(side, bg=th["side"], highlightthickness=0, width=236)
        self._phase_cv.pack(fill="both", expand=True, pady=(12, 0))
        tk.Label(side, text="iOS 6.1.4", font=th.font(11, "bold"), fg=th["side_muted"], bg=th["side"], anchor="w").pack(fill="x", padx=18, pady=(0, 14))

    def _phase_label(self, key):
        m = {"prepare": "btn_prepare", "build": "step_build", "dfu": "step_dfu", "flash": "step_flash", "boot": "step_boot"}
        names = {"prepare": {"vi": "Chuẩn bị", "en": "Prepare"}, "build": {"vi": "Build", "en": "Build"},
                 "dfu": {"vi": "DFU mode", "en": "DFU mode"}, "flash": {"vi": "Flash", "en": "Flash"}, "boot": {"vi": "Boot", "en": "Boot"}}
        desc = {"prepare": {"vi": "Tải và kiểm tra đầu vào", "en": "Download and check inputs"},
                "build": {"vi": "Dựng hệ thống iOS 6", "en": "Build the iOS 6 system"},
                "dfu": {"vi": "Đưa máy vào DFU", "en": "Put the device in DFU"},
                "flash": {"vi": "Ghi iOS 6 vào máy", "en": "Write iOS 6 to the device"},
                "boot": {"vi": "Khởi động iOS 6 từ flash", "en": "Boot iOS 6 from flash"}}
        return names[key][self.st.lang], desc[key][self.st.lang]

    def _draw_phases(self):
        th = self.theme
        st = self.st
        c = self._phase_cv
        c.delete("all")
        states = st.phase_states() if st.flow is not None else {k: "todo" for k in ("prepare", "build", "dfu", "flash", "boot")}
        y = 4
        for i, key in enumerate(["prepare", "build", "dfu", "flash", "boot"]):
            s = states.get(key, "todo")
            name, desc = self._phase_label(key)
            if s == "active":
                ui.round_rect(c, 10, y - 4, 226, y + 50, 10, fill=th["bg"], outline=th["bg"])
            col = th["ok"] if s == "done" else (th["danger"] if s == "err" else (th["accent"] if s == "active" else th["sep"]))
            c.create_oval(20, y + 4, 44, y + 28, fill=col if s != "todo" else th["side"], outline=col, width=2)
            if s == "done":
                ui.draw_icon(c, 24, y + 8, "check", th["side"] if self.theme.dark else "#FFFFFF", 16, 2)
            elif s == "err":
                ui.draw_icon(c, 24, y + 8, "error", th["side"] if self.theme.dark else "#FFFFFF", 16, 2)
            else:
                c.create_text(32, y + 16, text=str(i + 1), fill=th["side"] if s == "active" else th["side_muted"], font=th.font(12, "bold"))
            c.create_text(56, y + 10, text=name, anchor="w", fill=th["text"] if s != "todo" else th["text2"], font=th.font(13, "bold" if s == "active" else "normal"))
            c.create_text(56, y + 28, text=desc, anchor="w", fill=th["danger"] if s == "err" else th["text2"], font=th.font(11))
            if i < 4:
                c.create_line(32, y + 30, 32, y + 54, fill=th["ok"] if s == "done" else th["sep"], width=2)
            y += 60

    def _build_info_card(self):
        th = self.theme
        for w in self._info.winfo_children():
            w.destroy()
        ready = self.st.ready
        src = self.dev["source"]
        if src == "ours":
            rows = [
                (self.T("boot_files"), self.T("built") if ready else self.T("not_built")),
                (self.T("phone"), f"{self.dev['name']} ({self.dev['model']})"),
                (self.T("ios_label"), "iOS 6.1.4"),
                (self.T("engine"), self.T("engine_ours")),
                (self.T("mode"), self.T("mode_value")),
            ]
        elif src == "skeuse":
            rows = [
                (self.T("phone"), f"{self.dev['name']} ({self.dev['model']})"), (self.T("ios_label"), self.dev["ios"]),
                (self.T("engine"), self.T("engine_skeuse")), (self.T("mode"), self.T("mode_value")),
            ]
        elif src == "n0ir":
            rows = [
                (self.T("phone"), f"{self.dev['name']} ({self.dev['model']})"), (self.T("ios_label"), "iOS 6.1.4"),
                (self.T("engine"), self.T("engine_n0ir")), (self.T("mode"), self.T("mode_value")),
            ]
        else:
            blobs = len(lik_blobs(self._kit_dir()))
            rows = [
                (self.T("lik_shsh_label"), f"{blobs}"),
                (self.T("phone"), self.dev["model"]), (self.T("ios_label"), self.dev["ios"]),
                (self.T("engine"), self.T("engine_lik")),
            ]
        card = tk.Frame(self._info, bg=th["surface"], highlightthickness=1, highlightbackground=th["sep"], padx=16, pady=8)
        card.pack(fill="x")
        for i, (k, v) in enumerate(rows):
            tk.Label(card, text=k, font=th.font(12, "bold"), fg=th["text"], bg=th["surface"], width=14, anchor="w").grid(row=i, column=0, sticky="w", pady=2)
            tk.Label(card, text=v, font=th.font(12), fg=th["text2"], bg=th["surface"], anchor="w", justify="left").grid(row=i, column=1, sticky="w", pady=2)
        card.grid_columnconfigure(1, weight=1)

    # ------------------------------------------------------------ device state → widgets
    def _cells_for_dev(self):
        src = self.dev["source"]
        if src == "ours":
            return [
                {"key": "prepare", "label": "btn_prepare", "phase": "prepare", "action": self._one_prepare},
                {"key": "iboot", "label": "btn_iboot", "phase": "build", "action": self._one_iboot},
                {"key": "kernel", "label": "btn_kernel", "phase": "build", "action": self._one_kernel},
                {"key": "rootfs", "label": "btn_rootfs", "phase": "build", "action": self._one_rootfs},
                {"key": "check", "label": "btn_check", "phase": "dfu", "action": self._one_check},
                {"key": "flash", "label": "btn_flash", "phase": "flash", "action": self._one_flash},
                {"key": "boot", "label": "btn_boot", "phase": "boot", "action": self._boot_only},
            ]
        if src == "skeuse":
            k = self.dev["key"]
            return [
                {"key": "doctor", "label": "btn_doctor", "phase": "prepare", "action": lambda: self._one_upstream("btn_doctor", self._skeuse_cmd("doctor", k), "doctor")},
                {"key": "build_system", "label": "btn_build_system", "phase": "build", "action": lambda: self._one_upstream("btn_build_system", self._skeuse_cmd("build", k), "build_system")},
                {"key": "check_phone", "label": "btn_check_phone", "phase": "dfu", "action": lambda: self._one_upstream("btn_check_phone", self._skeuse_cmd("check", k), "check_phone")},
                {"key": "install_phone", "label": "btn_install_phone", "phase": "flash", "action": self._skeuse_install},
                {"key": "update_phone", "label": "btn_update_phone", "phase": "prepare", "action": self._skeuse_update},
                {"key": "boot", "label": "btn_boot_skeuse", "phase": "boot", "action": self._skeuse_boot},
            ]
        if src == "n0ir":
            return [
                {"key": "doctor", "label": "btn_doctor", "phase": "prepare", "action": lambda: self._one_upstream("btn_doctor", ["./tools/n0ir.sh", "doctor"], "doctor")},
                {"key": "prepare_files", "label": "btn_prepare_files", "phase": "prepare", "action": lambda: self._one_upstream("btn_prepare_files", ["./tools/n0ir.sh", "prepare", "--yes"], "prepare_files")},
                {"key": "info", "label": "btn_info", "phase": "prepare", "action": lambda: self._one_upstream("btn_info", ["./tools/n0ir.sh", "info"], "info")},
                {"key": "install_ipod", "label": "btn_install_ipod", "phase": "flash", "action": self._n0ir_install},
                {"key": "jailbreak", "label": "btn_jailbreak", "phase": "flash", "action": lambda: self._one_upstream("btn_jailbreak", ["./tools/n0ir.sh", "jailbreak"], "jailbreak")},
                {"key": "boot", "label": "btn_boot_skeuse", "phase": "boot", "action": self._n0ir_boot},
            ]
        w = self._lik_wrapper()
        return [
            {"key": "doctor", "label": "btn_doctor", "phase": "prepare", "action": lambda: self._one_upstream("btn_doctor", [w, "doctor"], "doctor")},
            {"key": "shsh", "label": "btn_lik_shsh", "phase": "prepare", "action": lambda: self._one_upstream("btn_lik_shsh", [w, "shsh", "--device", self._lik_device()], "shsh")},
            {"key": "restore", "label": "btn_lik_restore", "phase": "build", "action": self._lik_restore},
            {"key": "sshrd", "label": "btn_lik_sshrd", "phase": "dfu", "action": self._lik_sshrd},
            {"key": "jailbreak", "label": "btn_lik_jailbreak", "phase": "flash", "action": self._lik_jailbreak},
            {"key": "update", "label": "btn_lik_update", "phase": "prepare", "action": self._lik_update},
        ]

    def _update_device(self):
        th = self.theme
        st = self.st
        if not hasattr(self, "_title_lbl"):
            return
        # header
        ctr = st.counter()
        if ctr is not None:
            self._step_lbl.config(text=self.T("step_counter", n=ctr[0], total=ctr[1]), fg=th["accent_text"])
        else:
            ready = st.ready
            self._step_lbl.config(text=("● " if ready else "○ ") + (self.T("ready") if ready else self.T("first_time")),
                                  fg=th["ok"] if ready else th["warn"])
        if st.flow is not None and st.title:
            self._title_lbl.config(text=st.title)
            if st.active != self._last_active:
                self._last_active = st.active
                self._step_t0 = time.time() if st.running() else None
            self._sub_base = st.sub
            txt = st.sub
            if st.running() and self._step_t0 is not None:
                el = int(time.time() - self._step_t0)
                el_txt = f"{el // 60:02d}:{el % 60:02d}"
                txt = (txt + "  ·  " + self.T("elapsed", t=el_txt)) if txt else self.T("elapsed", t=el_txt)
            self._sub_lbl.config(text=txt)
        else:
            self._last_active = -1
            self._step_t0 = None
            self._sub_base = ""
            ios_ver = "6.1.4"
            self._title_lbl.config(text=self.T("home_title_dev", ios=ios_ver, device=self.dev["name"]) if self.dev["source"] != "lik" else self.T("legacy_title"))
            self._sub_base = self.T("home_sub_ready") if st.ready else self.T("home_sub_first")
            if self.dev["source"] != "ours":
                self._sub_base = self.dev["ios"]
            self._sub_lbl.config(text=self._sub_base)
        # progress bar
        if st.flow is not None and (st.running() or st.mode == "done"):
            if not self._bar_wrap.winfo_ismapped():
                self._bar_wrap.pack(fill="x", pady=(10, 0))
            if st.pct is not None:
                self._bar.set(st.pct, False)
                pct_txt = f"{int(round(st.pct))}%"
                label = st.pct_label or (st.active_step() or {}).get("label") or st.title
                pct_txt = f"{pct_txt} · {label}"
                self._pct_lbl.config(text=pct_txt)
            else:
                self._bar.set(None, True)
                current = (st.active_step() or {}).get("label") or st.title
                msg = "Chưa có số phần trăm từ công cụ" if self.st.lang == "vi" else "Tool reports no percentage yet"
                self._pct_lbl.config(text=f"{current} · {msg}")
        else:
            if self._bar_wrap.winfo_ismapped():
                self._bar_wrap.pack_forget()
            self._bar.set(0, False)
            self._pct_lbl.config(text="")
        # info & erase cards only when idle (not during a run)
        idle = st.flow is None
        if idle:
            if not self._info.winfo_ismapped():
                self._info.pack(fill="x", padx=28, pady=(14, 0), after=self._bar_wrap.master if False else None)
                self._info.pack_forget()
            self._info.pack(fill="x", padx=28, pady=(14, 0), before=self._actions)
            if self.dev["source"] == "ours":
                self._erase_card.pack(fill="x", padx=28, pady=(10, 0), before=self._grid_wrap)
            else:
                self._erase_card.pack_forget()
        else:
            self._info.pack_forget()
            self._erase_card.pack_forget()
        # actions
        running = st.running()
        self._btn_main.set_enabled(not running)
        self._btn_boot.set_enabled(not running and (self.dev["source"] != "ours" or st.ready))
        self._btn_erase.set_enabled(not running)
        want_main = "primary"
        want_boot = "primary" if st.ready else "secondary"
        if (getattr(self, "_btn_main_kind", None), getattr(self, "_btn_boot_kind", None)) != (want_main, want_boot):
            self._btn_main_kind, self._btn_boot_kind = want_main, want_boot
            self._btn_main.set_kind(want_main)
            self._btn_boot.set_kind(want_boot)
        if running:
            step = st.active_step()
            self._run_lbl.config(text=self.T("running_now", what=step["label"] if step else st.title))
            if not self._run_lbl.winfo_ismapped():
                self._run_lbl.pack(side="top", anchor="w", pady=(0, 6), before=self._btn_boot)
            if st.stop_label:
                self._btn_stop.set_text(st.stop_label)
                if not self._btn_stop.winfo_ismapped():
                    self._btn_stop.pack(side="top", anchor="w", pady=(6, 0))
            elif self._btn_stop.winfo_ismapped():
                self._btn_stop.pack_forget()
        else:
            self._run_lbl.pack_forget()
            self._btn_stop.pack_forget()
        # grid
        want = "cells" if (st.flow is not None) else "buttons"
        if self._grid_mode != want or not self._grid.winfo_children():
            self._build_grid(want)
        if want == "cells":
            self._update_cells()
        self._grid_title.config(text=self.T("one_step"))
        self._grid_hint.config(text=self.T("one_step_locked") if want == "cells" else self.T("one_step_idle"))
        self._draw_phases()
        if self._log_visible and not self._logwrap.winfo_ismapped():
            self._logwrap.pack(fill="x", pady=(8, 0))
        if st.flow is not None and self._log_visible is False:
            pass

    def _build_grid(self, kind):
        th = self.theme
        for w in self._grid.winfo_children():
            w.destroy()
        self._grid_mode = kind
        self._cells = []
        if kind == "buttons":
            cells = self._cells_for_dev()
            if self.dev["source"] == "ours":
                cells = [cell for cell in cells if cell["key"] != "boot"]
            for i, cell in enumerate(cells):
                b = ui.RoundButton(self._grid, th, self.T(cell["label"]), cell["action"], "secondary", height=44)
                b.grid(row=i // 3, column=i % 3, sticky="ew", padx=(0, 8), pady=4)
                b.set_enabled(self.st.flow is None)
            return
        # display cells driven by state.steps
        for i, step in enumerate(self.st.steps):
            f = tk.Frame(self._grid, bg=th["surface"], highlightthickness=1, highlightbackground=th["sep"], padx=10, pady=8)
            f.grid(row=i // 3, column=i % 3, sticky="nsew", padx=(0, 8), pady=4)
            cv = tk.Canvas(f, width=22, height=22, bg=th["surface"], highlightthickness=0)
            cv.grid(row=0, column=0, rowspan=2, sticky="nw")
            lb = tk.Label(f, text=step["label"], font=th.font(12, "bold"), fg=th["text"], bg=th["surface"], anchor="nw",
                          justify="left", wraplength=196)
            lb.grid(row=0, column=1, sticky="w", padx=(8, 0))
            sub = tk.Label(f, text="", font=th.font(11), fg=th["text2"], bg=th["surface"], anchor="w")
            sub.grid(row=1, column=1, sticky="w", padx=(8, 0))
            self._cells.append({"frame": f, "icon": cv, "label": lb, "sub": sub, "step": step})

    def _cell_icon(self, cv, status):
        th = self.theme
        cv.delete("all")
        if status == "done":
            ui.draw_icon(cv, 3, 3, "check", th["ok"], 16, 2)
        elif status == "err":
            ui.draw_icon(cv, 3, 3, "error", th["danger"], 16, 2)
        elif status == "wait":
            cv.create_oval(3, 3, 19, 19, outline=th["accent"], width=2)
            cv.create_line(11, 7, 11, 11, fill=th["accent"], width=2)
            cv.create_line(11, 11, 14, 14, fill=th["accent"], width=2)
        elif status == "run":
            cv.create_oval(3, 3, 19, 19, outline=th["sep"], width=2)
            cv.create_arc(3, 3, 19, 19, start=90 - self._angle, extent=-110, style="arc", outline=th["accent"], width=2)
        else:
            cv.create_oval(7, 7, 15, 15, fill=th["sep"], outline=th["sep"])

    def _update_cells(self):
        th = self.theme
        for i, cw in enumerate(self._cells):
            if i >= len(self.st.steps):
                break
            step = self.st.steps[i]
            s = step["status"]
            f, cv, lb, sub = cw["frame"], cw["icon"], cw["label"], cw["sub"]
            bg = th["surface"]
            border = th["sep"]
            fg = th["text"] if s != "todo" else th["text2"]
            if s in ("run", "wait"):
                border = th["accent"]
            elif s == "done":
                border = th["ok"]
            elif s == "err":
                border = th["danger"]
                bg = th["danger_soft"]
            for w in (f, cv, lb, sub):
                w.configure(bg=bg)
            f.configure(highlightbackground=border)
            lb.configure(text=step["label"], fg=fg)
            self._cell_icon(cv, s)
            sub_txt = self.T("cell_" + s)
            if s == "run" and self.st.pct is not None:
                sub_txt = f"{sub_txt} · {int(round(self.st.pct))}%"
            sub.configure(text=sub_txt, fg=th["danger"] if s == "err" else th["text2"])

    # ------------------------------------------------------------ card (reminder overlay)
    def _update_card(self):
        st = self.st
        th = self.theme
        card = self._card
        if card is None:
            return
        try:
            need = st.running() and st.mode == "wait"
            sig = (st.flow, st.active, st.mode, st.title)
            if sig != getattr(self, "_card_sig", None):
                self._card_sig = sig
                self._card_hidden = False
            if not need or getattr(self, "_card_hidden", False):
                card.place_forget()
                return
            for child in self._card_body.winfo_children():
                child.pack_forget()
            self._card_icon.pack(side="left", anchor="n", pady=2)
            self._card_icon.delete("all")
            self._card_icon.create_oval(2, 2, 16, 16, outline=th["accent"], width=2)
            self._card_icon.create_line(9, 6, 9, 10, fill=th["accent"], width=2)
            self._card_icon.create_line(9, 10, 12, 12, fill=th["accent"], width=2)
            body = tk.Frame(self._card_body, bg=th["surface"])
            body.pack(side="left", fill="x", expand=True, padx=(10, 0))
            tk.Label(body, text=self.T("card_need"), font=th.font(11, "bold"), fg=th["accent_text"],
                     bg=th["surface"], anchor="w", justify="left").pack(fill="x")
            tk.Label(body, text=st.title, font=th.font(13, "bold"), fg=th["text"], bg=th["surface"], anchor="w",
                     justify="left", wraplength=300).pack(fill="x", pady=(2, 0))
            tk.Label(body, text=st.sub, font=th.font(12), fg=th["text2"], bg=th["surface"], anchor="w",
                     justify="left", wraplength=300).pack(fill="x", pady=(2, 0))
            row = tk.Frame(body, bg=th["surface"])
            row.pack(fill="x", pady=(8, 0))
            ui.RoundButton(row, th, self.T("card_open_guide"), self._open_dfu_hint, "primary", height=32).pack(side="left")
            ui.RoundButton(row, th, self.T("card_hide"), self._hide_card, "quiet", height=32).pack(side="left", padx=(8, 0))
            if getattr(self, "_logwrap", None) is not None and self._logwrap.winfo_ismapped():
                card.place(relx=1.0, rely=0.0, x=-20, y=74, anchor="ne")
            else:
                card.place(relx=1.0, rely=1.0, x=-20, y=-16, anchor="se")
            card.lift()
        except tk.TclError:
            pass

    def _hide_card(self):
        self._card_hidden = True
        try:
            self._card.place_forget()
        except Exception:
            pass

    def _toggle_details(self):
        self.st.details_open = not self.st.details_open
        self._log_visible = self.st.details_open
        th = self.theme
        if self.st.details_open:
            self._logwrap.pack(fill="x", pady=(8, 0))
            self._det_btn.set_text(self.T("details_hide"))
            def reveal_log():
                view = self._device_scroll
                if not view.winfo_exists() or not self.st.details_open:
                    return
                view.update_idletasks()
                view.configure(scrollregion=view.bbox("all"))
                view.yview_moveto(1.0)
            self.after(100, reveal_log)
        else:
            self._logwrap.pack_forget()
            self._det_btn.set_text(self.T("details_show"))
        self._update_card()

    def _log(self, s):
        try:
            with open(self.logpath, "a") as f:
                f.write(s + "\n")
        except OSError:
            pass
        self.q.put(("log", s))

    def _append_log(self, val):
        self._details.config(state="normal")
        self._details.insert("end", val + "\n")
        self._details.see("end")
        self._details.config(state="disabled")

    # ==================================================================== settings screen
    def _open_settings(self):
        self.st.screen = "settings"
        self._built_key = None
        self._render()

    def _build_settings(self):
        th = self.theme
        wrap = tk.Frame(self.container, bg=th["bg"])
        wrap.pack(fill="both", expand=True, padx=40, pady=28)
        top = tk.Frame(wrap, bg=th["bg"])
        top.pack(fill="x")
        self._brand(top).pack(side="left")
        ui.RoundButton(top, th, self.T("close"), self._close_settings, "secondary").pack(side="right")
        self._lbl(wrap, self.T("settings"), 22, "bold").pack(fill="x", pady=(20, 0))
        self._lbl(wrap, self.T("settings_sub"), 13, "normal", "text2").pack(fill="x", pady=(2, 12))
        card = tk.Frame(wrap, bg=th["surface"], highlightthickness=1, highlightbackground=th["sep"], padx=16, pady=12)
        card.pack(fill="x")
        rows = [
            (self.T("project_folder"), ROOT),
            (self.T("kit_dir"), kit_dir_from_config()),
            (self.T("skeuse_tools"), skeuse_dir()),
            (self.T("n0ir_tools"), n0ir_dir()),
            (self.T("skeuse_tools") + " · shsh", legacy_kit_dir()),
        ]
        for i, (k, v) in enumerate(rows):
            tk.Label(card, text=k, font=th.font(12, "bold"), fg=th["text"], bg=th["surface"], width=18, anchor="w").grid(row=i, column=0, sticky="w", pady=4)
            tk.Label(card, text=v, font=th.font(12), fg=th["text2"], bg=th["surface"], anchor="w").grid(row=i, column=1, sticky="w", pady=4)
        row = tk.Frame(card, bg=th["surface"])
        row.grid(row=0, column=2, sticky="e")
        ui.RoundButton(row, th, self.T("choose"), self._choose_kit, "secondary", height=28).pack(side="right")
        btns = tk.Frame(wrap, bg=th["bg"])
        btns.pack(anchor="w", pady=(12, 0))
        ui.RoundButton(btns, th, self.T("open_folder"), self._open_project_folder, "secondary").pack(side="left", padx=(0, 8))
        ui.RoundButton(btns, th, self.T("update_kit"), self._update_kit, "secondary").pack(side="left", padx=(0, 8))
        ui.RoundButton(btns, th, self.T("lang_switch"), self._toggle_lang, "secondary").pack(side="left")
        self._lbl(wrap, self.T("credit"), 12, "normal", "text3").pack(side="bottom", fill="x", pady=(10, 0))

    def _choose_kit(self):
        from tkinter import filedialog
        p = filedialog.askdirectory(parent=self, initialdir=kit_dir_from_config(), title=self.T("kit_dir"))
        if p:
            cfg = load_config()
            cfg["kit_dir"] = p
            save_config(cfg)
            self._built_key = None
            self._render()

    def _open_project_folder(self):
        subprocess.Popen(["open" if sys.platform == "darwin" else "xdg-open", ROOT])

    def _update_kit(self):
        self._close_settings()
        self._to_device()
        self._one_upstream("step_update", ["git", "-C", kit_dir_from_config(), "pull", "--ff-only"], None)

    def _close_settings(self):
        if self.st.device_key:
            self.st.screen = "device"
        elif self.st.screen == "settings":
            self.st.screen = "picker"
        self._built_key = None
        self._render()

    def _to_device(self):
        self.st.screen = "device"
        self._built_key = None
        self._render()

    # ------------------------------------------------------------ language
    def _toggle_lang(self):
        self.st.lang = "en" if self.st.lang == "vi" else "vi"
        save_lang(self.st.lang)
        self._built_key = None
        self._render()

    # ------------------------------------------------------------ navigation
    def _back_to_gate(self):
        if self.st.running():
            return
        self.st.screen = "gate"
        self.st.device_key = None
        self.st.reset_flow()
        self._built_key = None
        self._render()

    def _back_to_picker(self):
        if self.st.running():
            return
        self.st.screen = "picker"
        self.st.device_key = None
        self.st.reset_flow()
        self._built_key = None
        self._render()

    def _choose(self, key):
        if key not in DEV_BY_KEY:
            return
        dev = DEV_BY_KEY[key]
        if not self._device_gate(dev):
            return
        if dev["source"] == "skeuse" and not os.path.isdir(os.path.join(skeuse_dir(), "skeuse_installer")):
            self._missing("Skeuse Manager", skeuse_dir(), "SKEUSE_DIR")
            return
        if dev["source"] == "n0ir" and not os.path.isdir(os.path.join(n0ir_dir(), "n0ir")):
            self._missing("n0ir", n0ir_dir(), "N0IR_DIR")
            return
        if dev["source"] == "lik" and not os.path.isfile(os.path.join(legacy_kit_upstream_dir(), "restore.sh")):
            self._missing("Legacy iOS Kit", legacy_kit_upstream_dir(), "LEGACY_KIT_UPSTREAM_DIR")
            return
        self.dev = dev
        self.st.device_key = key
        self.st.reset_flow()
        self.st.ready = self._device_ready()
        self.st.screen = "device"
        self._built_key = None
        self._render()

    def _missing(self, tool, path, env):
        th = self.theme
        d = Sheet(self, self.T("missing_title", tool=tool), 460)
        d.text(self.T("missing_text", tool=tool, path=path, env=env))
        row = d.row()
        ui.RoundButton(row, th, self.T("ok"), lambda: d.done(True), "primary").pack(side="right")
        d.show()

    def _device_ready(self):
        src = self.dev["source"]
        if src == "ours":
            return all(os.path.exists(os.path.join(ROOT, "boot", f)) for f in ("iBSS.img4", "iBEC.full.img4", "kernel.stage3.img4", "DeviceTree.img4"))
        if src == "skeuse":
            try:
                with open(os.path.join(skeuse_dir(), "data", "state.json")) as f:
                    d = json.load(f)
            except Exception:
                return False
            return bool((d.get("installed_releases") or {}).get(self.dev["key"]))
        if src == "lik":
            return os.path.isfile(os.path.join(self._kit_dir(), "restore.sh")) and bool(lik_blobs(self._kit_dir()))
        return os.path.isfile(os.path.join(n0ir_dir(), "work", "boot", "kernelcache.img4"))

    # ==================================================================== queue pump + tick
    def _ui(self, fn):
        self.q.put(("call", fn))

    def _ev(self, fn):
        self.q.put(("call", fn))

    def _pump(self):
        try:
            while True:
                kind, val = self.q.get_nowait()
                if kind == "log":
                    self._append_log(val)
                elif kind == "call":
                    try:
                        val()
                    except Exception as ex:
                        self._append_log(f"ui error: {ex}")
                elif kind == "lik_detect":
                    self._lik_detect_done(val)
                elif kind == "lik_vers":
                    self._lik_vers_done(*val)
        except queue.Empty:
            pass
        try:
            st = self.st
            if (self.proc is not None and not self._stalled and not self._sub_fixed
                    and time.time() - self._status_ts > 30):
                self._stalled = True
                if st.screen == "device" and st.running():
                    phase = st.steps[st.active]["phase"] if st.active is not None and st.steps else ""
                    if self._flash_transfer:
                        st.set_status(sub=self.T("sub_transfer_wait"))
                    elif self._flash_verifying:
                        st.set_status(sub=self.T("sub_flash_verify"))
                    else:
                        st.set_status(sub=self.T("st_usb_stall" if phase in ("dfu", "flash", "boot") else "st_stall"))
            if (self._ssh_wait_t0 is not None and not self._ssh_hinted
                    and self.proc is not None and not self._flash_transfer and not self._flash_verifying
                    and time.time() - self._ssh_wait_t0 > 60 and st.screen == "device"):
                self._ssh_hinted = True
                st.set_status(sub=self.T("sub_ssh_long_wait"))
            self.after(40, self._pump)
        except tk.TclError:
            pass

    def _tick(self):
        try:
            self._frame += 1
            if not self.theme.motion:
                self._angle = (self._angle + 8) % 360
            if self.st.screen == "device" and self._grid_mode == "cells":
                for cw in self._cells:
                    if cw["step"]["status"] == "run":
                        self._cell_icon(cw["icon"], "run")
            if self._frame % 30 == 0:
                if self._card is not None and self._card.winfo_ismapped():
                    self._update_card()
                self._refresh_elapsed()
            self.after(33, self._tick)
        except tk.TclError:
            pass

    def _refresh_elapsed(self):
        st = self.st
        if not hasattr(self, "_sub_lbl") or st.screen != "device":
            return
        if st.running() and self._step_t0 is not None:
            el = int(time.time() - self._step_t0)
            el_txt = f"{el // 60:02d}:{el % 60:02d}"
            txt = (self._sub_base + "  ·  " + self.T("elapsed", t=el_txt)) if self._sub_base else self.T("elapsed", t=el_txt)
            try:
                self._sub_lbl.config(text=txt)
            except tk.TclError:
                pass
        elif self._sub_lbl.cget("text") != self._sub_base:
            try:
                self._sub_lbl.config(text=self._sub_base)
            except tk.TclError:
                pass

    # ==================================================================== spawn / status
    def _spawn(self, cmd, env=None, on_line=None):
        self._cur_cmd = " ".join(cmd)
        self._ssh_wait_t0 = None
        self._ssh_hinted = False
        self._flash_transfer = None
        self._flash_verifying = False
        self._touch_status()
        self._log(f"$ {' '.join(cmd)}")
        e = dict(os.environ)
        e["KIT"] = kit_dir_from_config()
        if env:
            e.update(env)
        p = subprocess.Popen(cmd, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1,
                             env=e, start_new_session=True)
        self.proc = p
        buf = ""

        def handle(text):
            self._status_from_line(text)
            if on_line is not None:
                out = on_line(text)
                if out is None:
                    return
                text = out
            self._log(text)

        try:
            while True:
                ch = p.stdout.read(1)
                if not ch:
                    break
                if ch in "\r\n":
                    if buf:
                        handle(buf)
                        buf = ""
                else:
                    buf += ch
            if buf:
                handle(buf)
        finally:
            rc = p.wait()
            self.proc = None
            if rc and (self._flash_transfer or self._flash_verifying) and self._cur_cmd.startswith("./flash-ios6.sh"):
                self._last_failure_kind = "flash_transport"
            self._ssh_wait_t0 = None
            self._ssh_hinted = False
            self._flash_transfer = None
            self._flash_verifying = False
        return rc

    def _touch_status(self):
        self._status_ts = time.time()
        self._stalled = False

    def _status(self, key, sub_key=None, pct=None, label=None):
        """Worker-thread status update → applied on the UI thread through State."""
        T = self.T
        title, sub = T(key), (T(sub_key) if sub_key else "")
        mode = "wait" if key in ("st_need_dfu", "st_dfu_wait") else ("err" if key in ("st_dfu_fail", "st_usb", "st_save_act_fail", "st_restore_act_fail") else "run")
        lab = T(label) if label else ""

        def apply():
            stop = self.T("stop_wait") if mode == "wait" else (None if mode == "err" else Ellipsis)
            self.st.set_status(title, sub, pct if pct is not None else self.st.pct,
                               lab if label else None, mode=mode, stop=stop)
        self.q.put(("call", apply))
        self._touch_status()
        if key in ("st_write1", "st_write2", "st_boot", "st_done"):
            pass

    def _sub_only(self, key, **kw):
        txt = self.T(key, **kw)
        self._ui(lambda: self.st.set_status(sub=txt))

    def _status_from_line(self, line):
        s = line.strip()
        if not s:
            return
        marker = re.fullmatch(r"MANAGER_PROGRESS\|(\d{1,3})\|([a-z_]+)", s)
        if marker:
            labels = {
                "iboot_patched": ("Đã tạo bộ khởi động", "Bootloader prepared"),
                "iboot_packaged": ("Đã đóng gói tập tin boot", "Boot files packaged"),
                "iboot_verified": ("Đã kiểm tra bộ khởi động", "Bootloader verified"),
                "iboot_done": ("Bộ khởi động sẵn sàng", "Bootloader ready"),
                "kernel_prepared": ("Đã chuẩn bị nhân hệ thống", "Kernel prepared"),
                "kernel_checked": ("Đã kiểm tra nhân", "Kernel checked"),
                "kernel_image": ("Đã đóng gói ảnh nhân hệ thống", "Kernel image packaged"),
                "rootfs_extracted": ("Đã trích xuất iOS 6", "iOS 6 extracted"),
                "rootfs_systems": ("Đã chuẩn bị tệp hệ thống nguồn", "Source system files ready"),
                "rootfs_overlay": ("Đã ghép hệ thống iOS 6", "iOS 6 system combined"),
                "rootfs_components": ("Đã dựng các thành phần thiết bị", "Device components built"),
                "rootfs_staged": ("Đã chuẩn bị cây hệ thống", "System tree staged"),
                "rootfs_done": ("Bộ cài iOS 6 sẵn sàng", "iOS 6 image ready"),
            }
            key = marker.group(2)
            if key in labels:
                value = min(100, int(marker.group(1)))
                text = labels[key][0 if self.st.lang == "vi" else 1]
                label = ("Theo mốc: " if self.st.lang == "vi" else "Milestone: ") + text
                self._touch_status()
                self._ui(lambda: self.st.set_status(sub=text, pct=value, pct_label=label))
            return
        low = s.lower()
        transfer = re.fullmatch(r"MANAGER_TRANSFER\|(root|data)\|(\d+)\|(\d+)\|(\d+)\|(-?\d+)", s)
        if transfer:
            part = transfer.group(1)
            done, total, speed, eta = map(int, transfer.groups()[1:])
            if total <= 0 or done > total or eta < -1:
                return
            self._ssh_wait_t0 = None
            self._ssh_hinted = False
            self._flash_transfer = part
            self._flash_verifying = False
            self._touch_status()
            percent = 100 * done / total
            rate = f"{speed / 1048576:.1f} MiB/s" if speed else "…"
            left = f"{eta // 60:02d}:{eta % 60:02d}" if eta >= 0 else "…"
            text = self.T("sub_transfer_done", part=part) if done == total else self.T(
                "sub_transfer", part=part, done=f"{done / 1048576:.1f}", total=f"{total / 1048576:.1f}", speed=rate, eta=left)
            label = ("Dữ liệu nguồn " if self.st.lang == "vi" else "Source data ") + part + ".tar"
            self._ui(lambda: self.st.set_status(sub=text, pct=percent, pct_label=label, mode="run", stop=None))
            return
        if low.startswith("manager_flash_mount_fail:"):
            self._last_failure_kind = "flash_mount"
            self._ssh_wait_t0 = None
            self._flash_transfer = None
            self._flash_verifying = False
            self._touch_status()
            self._ui(lambda: self.st.set_status(sub=self.T("st_flash_mount_fail_sub"), pct=None, pct_label="", stop=None))
            return
        if low == "manager_flash_verify" or low.startswith("root entries"):
            self._ssh_wait_t0 = None
            self._flash_transfer = None
            self._flash_verifying = True
            self._touch_status()
            self._ui(lambda: self.st.set_status(sub=self.T("sub_flash_verify"), pct=None, pct_label="", mode="run", stop=None))
            return
        if low.startswith("flashed."):
            self._ssh_wait_t0 = None
            self._flash_transfer = None
            self._flash_verifying = False
            self._touch_status()
            self._ui(lambda: self.st.set_status(sub=self.T("sub_flash_complete"), pct=None, pct_label="", mode="run", stop=None))
            return
        if low.startswith("ssh_transport_ready:"):
            self._ssh_wait_t0 = None
            self._ssh_hinted = False
            self._touch_status()
            self._ui(lambda: self.st.set_status(sub=self.T("sub_transport_ready"), pct=None, pct_label="", mode="run", stop=None))
            return
        if low.startswith(("ssh_transport_unavailable:", "ssh_transport_lost:", "manager_transfer_failed:")):
            self._last_failure_kind = "flash_transport"
            self._ssh_wait_t0 = None
            self._touch_status()
            return
        if low.startswith("usb_reenumerating:"):
            self._ui(lambda: self.st.set_status(pct=None, pct_label=""))
            self._sub_only("sub_usb_reenum")
            self._touch_status()
            return
        if low.startswith(("usb_reenumeration_timeout:", "ibec_transfer_failed:")):
            self._last_failure_kind = "usb_reenum"
            self._ui(lambda: self.st.set_status(pct=None, pct_label=""))
            self._sub_only("st_usb_reenum_fail_sub")
            self._touch_status()
            return
        if low.startswith(("pwn_timeout:", "pwn_unconfirmed:", "pwn_reset_failed:", "pwn_dfu_missing:", "pwn_tool_missing:")) or "gaster pwn did not finish" in low or "the phone is not in dfu mode" in low:
            self._last_failure_kind = "pwn"
            self._status("st_dfu_fail", "st_dfu_fail_sub")
            return
        if "waiting for the phone in dfu" in low:
            self._status("st_need_dfu", "st_need_dfu_sub")
            return
        if "kex_exchange_identification" in low or "connection reset by peer" in low or "connection refused" in low:
            # Socket probes may fail before another socket succeeds. Never mark
            # the whole phase failed until the subprocess exits nonzero.
            self._touch_status()
            if not getattr(self, "_flash_transfer", None) and not getattr(self, "_flash_verifying", False):
                self._sub_only("sub_ssh_retry")
            return
        if low.startswith("pwn_confirmed:") or "now you can boot untrusted images" in low:
            self._sub_only("sub_pwn_ok")
            return
        if low.startswith("waiting for ssh") or "waiting for ios 6 ssh" in low:
            self._ssh_wait_t0 = time.time()
            self._ssh_hinted = False
            self._ui(lambda: self.st.set_status(pct=None, pct_label=""))
            self._sub_only("sub_wait_ssh")
            return
        if re.match(r"^ssh is up(?: after \d+(?:\.\d+)?s)?$", low) or low.startswith(">> springboard restarted:"):
            self._ssh_wait_t0 = None
            self._ssh_hinted = False
            self._touch_status()
            if not low.startswith(">> springboard restarted:"):
                self._sub_only("sub_ssh_ok")
            return
        if "62078" in low:
            self._last_failure_kind = "port62078"
            self._last_ssh_failed = True
            self._sub_only("sub_port62078")
            return
        if "ssh did not come up" in low:
            self._ssh_wait_t0 = None
            self._last_ssh_failed = True
            self._last_failure_kind = "ssh"
            self._sub_only("sub_ssh_fail")
            return
        mm = re.match(r"^\[(\d)/(\d)\]\s*(.+)$", s)
        if mm:
            what = mm.group(3).split("(")[0].strip()
            self._last_sending = what
            self._ui(lambda: self.st.set_status(pct=None, pct_label=""))
            self._sub_only("sub_sending", what=what)
            return
        mp = re.search(r"(\d+(?:\.\d+)?)\s*%\s*$", s)
        if mp and len(s) < 90:
            try:
                v = min(99.0, float(mp.group(1)))
            except ValueError:
                v = None
            if v is not None:
                what = getattr(self, "_last_sending", "")
                lbl = f"Đang gửi {what}" if what else ""
                self._ui(lambda vv=v, ll=lbl: self.st.set_status(pct=vv, pct_label=ll))
            return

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

    def _close(self):
        self._stop()
        resume_finder_discovery()
        self.destroy()

    # ==================================================================== DFU helpers
    def _ssh_alive(self):
        """True when the SSH ramdisk is already up, so a resumed part needs no fresh DFU cycle."""
        try:
            r = subprocess.run(["bash", "-c", '. tools/platform.sh; . tools/ssh.sh; out=$(R "echo ok" 2>/dev/null || true); case "$out" in *ok*) exit 0;; esac; exit 1'],
                               cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=40)
            return r.returncode == 0
        except Exception:
            return False

    def _ask_dfu(self, part, purpose):
        """Called from a worker thread: opens the wizard on the UI thread, retries the same DFU part."""
        ev = threading.Event()
        out = {}

        def open_ui():
            def run():
                res = None
                while True:
                    res = DfuWizard(self, part, purpose).show()
                    if res == "ok":
                        break
                    if res == "again":
                        continue
                    break
                out["ok"] = (res == "ok")
                ev.set()
            try:
                run()
            except Exception:
                out["ok"] = False
                ev.set()

        self._touch_status()
        self.after(0, open_ui)
        ev.wait()
        return out.get("ok", False)

    def _open_dfu_hint(self):
        if getattr(self, "_dfu_hint_open", False):
            return
        self._dfu_hint_open = True
        try:
            step = self.st.active_step()
            part = None if self.st.flow == "boot" else 1
            purpose = ""
            if step is not None:
                m = re.match(r"dfu(\d)", step.get("key", ""))
                if m:
                    part = int(m.group(1))
                purpose = step.get("label", "")
            DfuWizard(self, part, purpose).show()
        finally:
            self._dfu_hint_open = False

    def _apply_dfu_mode(self, mode):
        st = self.st
        if mode == "wait":
            st.set_status(self.T("st_dfu_wait"), self.T("st_dfu_wait_sub"), mode="wait")
        else:
            st.set_status(mode="run")

    # ==================================================================== 5s flows
    def _flow_begin(self, flow_id, steps, title_key, sub_key=None):
        self.st.start_flow(flow_id, [(c["key"], self.T(c["label"]) if isinstance(c["label"], str) else c["label"], c["phase"], c.get("purpose", "")) for c in steps],
                           self.T(title_key), self.T(sub_key) if sub_key else "")
        if self.st.screen != "device":
            self.st.screen = "device"
            self._built_key = None
            self._render()
        if self.picker_mapped():
            pass

    def picker_mapped(self):
        return False

    def _single_steps(self, key):
        cells = self._cells_for_dev()
        steps = []
        for c in cells:
            label = self.T(c["label"]) if isinstance(c["label"], str) else c["label"]
            steps.append({"key": c["key"], "label": label, "phase": c["phase"], "purpose": "", "action": c.get("action")})
        return steps

    def _start_single(self, key, title_key, sub=None):
        cells = self._cells_for_dev()
        i = next((k for k, c in enumerate(cells) if c["key"] == key), 0)
        chosen = cells[i]
        steps = [(c["key"], self.T(c["label"]), c["phase"], "") for c in cells]
        self.st.start_flow("single:" + key, steps, self.T(title_key), self.T(sub) if sub else "")
        for j in range(i):
            self.st.steps[j]["status"] = "done"
        self.st.steps[i]["status"] = "run"
        self.st.active = i
        self.st.mode = "run"
        self.st.stop_label = self.T("stop_safe")
        self.st.emit()

    # ---- single cell actions (5s)
    def _one_prepare(self):
        self._run_single("prepare", "st_prepare", "st_prepare_sub", lambda: self._spawn(["./prepare.sh"]))

    def _one_iboot(self):
        self._run_single("iboot", "st_iboot", "st_iboot_sub", lambda: self._spawn(["./build-iboot.sh"]))

    def _one_kernel(self):
        self._run_single("kernel", "st_kernel", "st_kernel_sub", lambda: self._spawn(["./build-kernel.sh"]))

    def _one_rootfs(self):
        self._run_single("rootfs", "st_rootfs", "st_rootfs_sub", lambda: self._spawn(["./build-rootfs.sh"]))

    def _one_check(self):
        if not gatemod.ramdisk.ready(ROOT):
            self._show_retry("ramdisk_missing_title", "ramdisk_missing_sub", self._back_to_gate, button_label=self.T("back_gate"))
            return
        def job():
            self._ui(lambda: self.st.set_status(self.T("st_need_dfu"), self.T("st_need_dfu_sub"), mode="wait"))
            if not self._ask_dfu(1, self.T("dfu_step_1")):
                self._ui(lambda: self.st.finish(False))
                return
            self._ui(lambda: self.st.set_status(self.T("st_check_storage"), self.T("st_check_storage_sub"), mode="run"))
            rc = self._spawn(["./boot-ssh.sh", "check"]) or self._spawn(["./disk-check.sh"])
            if rc == 0:
                os.makedirs(os.path.join(ROOT, "work", "flash"), exist_ok=True)
                open(os.path.join(ROOT, "work", "flash", "CHECK_OK"), "w").write("checked")
            self._ui(lambda: self.st.finish(rc == 0))
        self._run_single("check", "st_check_storage", "st_check_storage_sub", None, job)

    def _one_flash(self):
        if self.st.running() or not self._device_gate():
            return
        if not gatemod.ramdisk.ready(ROOT):
            self._show_retry("ramdisk_missing_title", "ramdisk_missing_sub", self._back_to_gate, button_label=self.T("back_gate"))
            return
        if not self._confirm_erase_two_layer():
            return
        def job():
            self._ui(lambda: self.st.set_status(self.T("st_need_dfu"), self.T("st_need_dfu_sub"), mode="wait"))
            if not self._ask_dfu(1, self.T("dfu_step_1")):
                self._ui(lambda: self.st.finish(False))
                return
            rc = self._spawn(["./boot-ssh.sh", "install"])
            if rc == 0:
                rc = self._spawn(["./flash-ios6.sh"])
            self._ui(lambda: self.st.finish(rc == 0))
        self._run_single("flash", "st_write1", None, None, job)

    def _run_single(self, key, title_key, sub_key, first_cmd, job=None):
        self._start_single(key, title_key, sub_key)

        def work():
            self._touch_status()
            if job is not None:
                job()
                return
            rc = first_cmd()
            self._ui(lambda: self.st.finish(rc == 0))
        threading.Thread(target=work, daemon=True).start()

    # ---- 5s Set up: prepare → build → save activation → DFU1 (check + flash1) → DFU2 (flash2) → DFU3 (boot) → restore activation
    SETUP_ORDER = ["save_act", "build", "dfu1", "dfu2", "dfu3", "restore_act"]

    def _dfu_fail_keys(self):
        if self._last_failure_kind == "flash_mount":
            return "st_flash_mount_fail", "st_flash_mount_fail_sub"
        if self._last_failure_kind == "flash_transport":
            return "st_flash_transport_fail", "st_flash_transport_fail_sub"
        if self._last_failure_kind == "usb_reenum":
            return "st_usb_reenum_fail", "st_usb_reenum_fail_sub"
        if self._last_failure_kind == "port62078":
            return "st_port_fail", "st_port_fail_sub"
        if self._last_failure_kind == "ssh" or self._ssh_wait_t0 is not None:
            return "st_ssh_fail", "st_ssh_fail_sub"
        if self._last_failure_kind == "pwn":
            return "st_pwn_fail", "st_pwn_fail_sub"
        return "st_fail", "st_fail_sub"

    def _setup_flow(self, confirm=True, resume_from=None):
        if self.st.running():
            return
        if not gatemod.skeuse_ready(ROOT):
            self._show_retry("source_missing_title", "source_missing_sub", self._back_to_gate, button_label=self.T("back_gate"))
            return
        if not gatemod.sdk_ready() or not gatemod.toolchain_ready() or not gatemod.sdk_link_ready(ROOT):
            self._show_retry("sdk_missing_title", "sdk_missing_sub", self._back_to_gate, button_label=self.T("back_gate"))
            return
        if not gatemod.ramdisk.ready(ROOT):
            self._show_retry("ramdisk_missing_title", "ramdisk_missing_sub", self._back_to_gate, button_label=self.T("back_gate"))
            return
        if confirm and not self._confirm_erase_two_layer():
            return
        steps = [
            {"key": "prepare", "label": self.T("btn_prepare"), "phase": "prepare", "purpose": ""},
            {"key": "save_act", "label": self.T("st_save_act").rstrip("…"), "phase": "prepare", "purpose": ""},
            {"key": "iboot", "label": self.T("btn_iboot"), "phase": "build", "purpose": ""},
            {"key": "kernel", "label": self.T("btn_kernel"), "phase": "build", "purpose": ""},
            {"key": "rootfs", "label": self.T("btn_rootfs"), "phase": "build", "purpose": ""},
            {"key": "dfu1", "label": self.T("dfu_part", n=1, purpose=self.T("dfu_step_1")), "phase": "dfu", "purpose": ""},
            {"key": "dfu2", "label": self.T("dfu_part", n=2, purpose=self.T("dfu_step_2")), "phase": "flash", "purpose": ""},
            {"key": "dfu3", "label": self.T("dfu_part", n=3, purpose=self.T("dfu_step_3")), "phase": "boot", "purpose": ""},
            {"key": "restore_act", "label": self.T("st_restore_act").rstrip("…"), "phase": "boot", "purpose": ""},
        ]
        self.st.start_flow("setup", [(x["key"], x["label"], x["phase"], "") for x in steps], self.T("setting_up"), self.T("setting_up_sub"))
        if resume_from in self.SETUP_ORDER:
            before = {"save_act": ["prepare", "save_act"], "build": ["iboot", "kernel", "rootfs"],
                      "dfu1": ["dfu1"], "dfu2": ["dfu2"], "dfu3": ["dfu3"], "restore_act": ["restore_act"]}
            mark = []
            for k in self.SETUP_ORDER[:self.SETUP_ORDER.index(resume_from)]:
                mark += before[k]
            for k in mark:
                i = self.st.index_of(k)
                if i is not None:
                    self.st.steps[i]["status"] = "done"
        if self._bypass:
            for k in ("save_act", "restore_act"):
                i = self.st.index_of(k)
                if i is not None:
                    self.st.steps[i]["label"] = self.T("bypass_skip")
        self.st.stop_label = self.T("stop_safe")
        self.st.emit()
        threading.Thread(target=self._job_setup, args=(resume_from,), daemon=True).start()

    def _job_setup(self, resume_from=None):
        st = self.st
        start_idx = self.SETUP_ORDER.index(resume_from) if resume_from in self.SETUP_ORDER else 0

        def enter(key, title=None, sub=None, stop=None, mode="run"):
            def apply():
                st.enter(key, mode)
                if title:
                    st.set_status(self.T(title), self.T(sub) if sub else "", mode=mode, stop=stop if stop is not None else self._stop_for(key))
            self._ui(apply)

        def fail(key, title, sub, resume_key=None):
            def apply():
                if key:
                    st.mark(key, "err")
                st.set_status(self.T("st_err_hdr"), self.T("st_err_hdr_sub"), mode="err", stop=None)
                st.finish(False)
                rk = resume_key if resume_key is not None else key
                if title == "st_flash_mount_fail":
                    self._show_retry(title, sub, button_label=self.T("close"))
                else:
                    self._show_retry(title, sub, lambda: self._setup_flow(confirm=False, resume_from=rk))
            self._ui(apply)

        # activation save (skipped once the user opted in for a bypassed device, kept for the whole run)
        if start_idx <= 0:
            if self._bypass:
                self._ui(lambda: self._mark_bypass("save_act"))
            else:
                enter("save_act", "st_save_act", "st_save_act_sub", stop=self.T("stop_safe"))
                self._touch_status()
                rc = self._spawn(["bash", "tools/activation-5s.sh", "save"])
                if rc != 0:
                    if self._ask_bypass():
                        self._bypass = True
                        self._ui(lambda: self._mark_bypass("save_act"))
                    else:
                        fail("save_act", "st_save_act_fail", "st_save_act_fail_sub", resume_key=None)
                        return
                else:
                    self._ui(lambda: st.mark("save_act", "done"))

        # build
        if start_idx <= 1:
            built = workspace.resume_image_ready(ROOT)
            if not built and not workspace.inspect(ROOT, backing=workspace.backing_directory(ROOT))["ready"]:
                self._log("BUILD_STORAGE_BLOCKED: new build needs 30 GiB; existing artifacts incomplete")
                fail("prepare", "st_fail", "st_build_storage_sub", resume_key="build")
                return
            if built:
                for k in ("prepare", "iboot", "kernel", "rootfs"):
                    self._ui(lambda kk=k: st.mark(kk, "done"))
            else:
                for key, script, tt, ss in (("prepare", "./prepare.sh", "st_prepare", "st_prepare_sub"),
                                             ("iboot", "./build-iboot.sh", "st_iboot", "st_iboot_sub"),
                                             ("kernel", "./build-kernel.sh", "st_kernel", "st_kernel_sub"),
                                             ("rootfs", "./build-rootfs.sh", "st_rootfs", "st_rootfs_sub")):
                    enter(key, tt, ss, stop=self.T("stop_safe"))
                    self._touch_status()
                    if self._spawn([script]) != 0:
                        fail(key, "st_fail", "st_fail_sub", resume_key="build")
                        return
                    self._ui(lambda kk=key: st.mark(kk, "done"))

        # DFU 1/3: check + flash pass 1 in the same ramdisk session
        if start_idx <= 2:
            ssh_ok = self._ssh_alive()
            if not ssh_ok:
                enter("dfu1", "st_need_dfu", "st_need_dfu_sub", stop=self.T("stop_wait"), mode="wait")
                if not self._ask_dfu(1, self.T("dfu_step_1")):
                    fail("dfu1", "st_dfu_fail", "st_dfu_fail_sub", resume_key="dfu1")
                    return
                ssh_ok = False
            enter("dfu1", "st_check_storage", "st_check_storage_sub", stop=None)
            self._last_ssh_failed = False
            self._last_failure_kind = None
            self._touch_status()
            rc = 0 if ssh_ok else self._spawn(["./boot-ssh.sh", "install"])
            if rc == 0:
                rc = self._spawn(["./disk-check.sh"])
            if rc == 0:
                os.makedirs(os.path.join(ROOT, "work", "flash"), exist_ok=True)
                open(os.path.join(ROOT, "work", "flash", "CHECK_OK"), "w").write("checked")
                self._ui(lambda: st.set_status(self.T("st_write1"), "", None, None, mode="run", stop=None))
                rc = self._spawn(["./flash-ios6.sh"])
            if rc != 0:
                tk_, sk_ = self._dfu_fail_keys()
                fail("dfu1", tk_, sk_, resume_key="dfu1")
                return
            self._ui(lambda: st.mark("dfu1", "done"))

        # DFU 2/3: flash pass 2
        if start_idx <= 3:
            ssh_ok = start_idx == 3 and self._ssh_alive()
            if not ssh_ok:
                enter("dfu2", "st_need_dfu", "st_need_dfu_sub", stop=self.T("stop_wait"), mode="wait")
                if not self._ask_dfu(2, self.T("dfu_step_2")):
                    fail("dfu2", "st_dfu_fail", "st_dfu_fail_sub", resume_key="dfu2")
                    return
                ssh_ok = False
            enter("dfu2", "st_write2", None, stop=None)
            self._last_ssh_failed = False
            self._last_failure_kind = None
            self._touch_status()
            rc = 0 if ssh_ok else self._spawn(["./boot-ssh.sh", "install"])
            if rc == 0:
                rc = self._spawn(["./flash-ios6.sh"])
            if rc != 0:
                tk_, sk_ = self._dfu_fail_keys()
                fail("dfu2", tk_, sk_, resume_key="dfu2")
                return
            self._ui(lambda: st.mark("dfu2", "done"))

        # DFU 3/3: first boot
        if start_idx <= 4:
            enter("dfu3", "st_need_dfu", "st_need_dfu_sub", stop=self.T("stop_wait"), mode="wait")
            if not self._ask_dfu(3, self.T("dfu_step_3")):
                fail("dfu3", "st_dfu_fail", "st_dfu_fail_sub", resume_key="dfu3")
                return
            enter("dfu3", "st_boot", "st_boot_sub", stop=self.T("stop_boot"))
            self._last_ssh_failed = False
            self._last_failure_kind = None
            self._touch_status()
            rc = self._spawn(["./boot-ios6.sh", "full"])
            if rc != 0:
                tk_, sk_ = self._dfu_fail_keys()
                fail("dfu3", tk_, sk_, resume_key="dfu3")
                return
            self._ui(lambda: st.mark("dfu3", "done"))

        # restore activation on the freshly booted iOS 6 (skipped only when the device is already bypassed)
        if self._bypass:
            self._ui(lambda: self._mark_bypass("restore_act"))
        else:
            enter("restore_act", "st_restore_act", "st_restore_act_sub", stop=self.T("stop_safe"))
            self._touch_status()
            rc = self._spawn(["bash", "tools/activation-5s.sh", "restore"])
            if rc != 0:
                fail("restore_act", "st_restore_act_fail", "st_restore_act_fail_sub", resume_key="restore_act")
                return
            self._ui(lambda: st.mark("restore_act", "done"))
        self._ui(lambda: (st.set_status(self.T("st_done"), "", None, None, mode="run", stop=None), st.finish(True, complete=True)))
        self._ui(lambda: self._show_success(True))

    def _mark_bypass(self, key):
        st = self.st
        i = st.index_of(key)
        if i is None:
            return
        st.steps[i]["label"] = self.T("bypass_skip")
        st.steps[i]["status"] = "done"
        st.emit()

    def _ask_bypass(self):
        """Called from a worker thread: two-layer opt-in to skip activation save/restore on an already-bypassed device."""
        ev = threading.Event()
        out = {}

        def open_ui():
            try:
                out["ok"] = self._bypass_dialogs()
            except Exception:
                out["ok"] = False
            ev.set()

        self.after(0, open_ui)
        ev.wait()
        return out.get("ok", False)

    def _bypass_dialogs(self):
        th = self.theme
        d = Sheet(self, self.T("bypass_title"), 500)
        d.esc_value = False
        d.text(self.T("bypass_text", device=self.dev["name"]))
        row = d.row()
        ui.RoundButton(row, th, self.T("bypass_btn"), lambda: d.done(True), "danger").pack(side="right")
        ui.RoundButton(row, th, self.T("bypass_no"), lambda: d.done(False), "primary").pack(side="right", padx=(0, 8))
        if not d.show():
            return False
        d2 = Sheet(self, self.T("bypass2_title"), 500)
        d2.esc_value = False
        d2.text(self.T("bypass2_text", device=self.dev["name"]))
        row = d2.row()
        ui.RoundButton(row, th, self.T("bypass2_ok"), lambda: d2.done(True), "danger").pack(side="right")
        ui.RoundButton(row, th, self.T("bypass_no"), lambda: d2.done(False), "primary").pack(side="right", padx=(0, 8))
        return bool(d2.show())

    def _stop_for(self, key):
        if key in ("dfu1", "dfu2", "dfu3"):
            return self.T("stop_wait")
        if key == "boot":
            return self.T("stop_boot")
        return self.T("stop_safe")

    def _boot_only(self, confirm=True):
        if self.st.running():
            return
        st = self.st
        steps = [("prepare", self.T("btn_prepare"), "prepare", ""), ("dfu", self.T("dfu_step_boot"), "dfu", ""),
                 ("send", self.T("st_boot_go"), "boot", ""), ("wait", self.T("st_boot_done"), "boot", "")]
        st.start_flow("boot", steps, self.T("starting"), self.T("starting_sub"))
        st.stop_label = self.T("stop_wait")
        st.emit()
        threading.Thread(target=self._job_boot, daemon=True).start()

    def _job_boot(self):
        st = self.st
        self._ui(lambda: (st.enter("prepare"), st.set_status(self.T("st_prepare"), self.T("st_prepare_sub"), mode="run", stop=self.T("stop_safe"))))
        missing = [f for f in ("iBSS.img4", "iBEC.full.img4", "kernel.stage3.img4", "DeviceTree.img4") if not os.path.exists(os.path.join(ROOT, "boot", f))]
        if missing:
            self._ui(lambda: (st.mark("prepare", "err"), st.set_status(self.T("st_err_hdr"), self.T("st_err_hdr_sub"), mode="err", stop=None), st.finish(False)))
            self._ui(lambda: self._show_retry("st_fail", "st_fail_sub", lambda: self._boot_only(confirm=False)))
            return
        self._ui(lambda: st.mark("prepare", "done"))
        self._ui(lambda: (st.enter("dfu"), st.set_status(self.T("st_boot_dfu"), self.T("st_need_dfu_sub"), mode="wait", stop=self.T("stop_wait"))))
        if not self._ask_dfu(None, self.T("dfu_step_boot")):
            self._ui(lambda: (st.mark("dfu", "err"), st.set_status(self.T("st_err_hdr"), self.T("st_err_hdr_sub"), mode="err", stop=None), st.finish(False)))
            self._ui(lambda: self._show_retry("st_fail", "st_fail_sub", lambda: self._boot_only()))
            return
        self._ui(lambda: st.mark("dfu", "done"))
        self._ui(lambda: (st.enter("send"), st.set_status(self.T("st_boot_go"), "", mode="run", stop=self.T("stop_boot"))))
        self._touch_status()
        rc = self._spawn(["./boot-ios6.sh", "full"])
        self._log(self.T("boot_exit", rc=rc))
        if rc != 0:
            self._ui(lambda: (st.mark("send", "err"), st.set_status(self.T("st_err_hdr"), self.T("st_err_hdr_sub"), mode="err", stop=None), st.finish(False)))
            self._ui(lambda: self._show_retry("st_fail", "st_fail_sub", lambda: self._boot_only(confirm=False)))
            return
        self._ui(lambda: st.mark("send", "done"))
        self._ui(lambda: (st.enter("wait"), st.set_status(self.T("st_boot_done"), "", None, None, mode="run", stop=None)))
        self._ui(lambda: (st.mark("wait", "done"), st.finish(True, complete=True)))
        self._ui(lambda: self._show_success(True))

    # ---- erase confirmation, two layers
    def _confirm_erase_two_layer(self):
        th = self.theme
        d = Sheet(self, self.T("erase_title", device=self.dev["name"]), 480)
        d.text(self.T("erase_text", device=self.dev["name"]))
        row = d.row()
        ui.RoundButton(row, th, self.T("erase_ok"), lambda: d.done(True), "danger").pack(side="right")
        ui.RoundButton(row, th, self.T("cancel"), lambda: d.done(False), "quiet").pack(side="right", padx=(0, 8))
        if not d.show():
            return False
        d2 = Sheet(self, self.T("erase2_title"), 480)
        d2.text(self.T("erase2_text", device=self.dev["name"]))
        row = d2.row()
        ui.RoundButton(row, th, self.T("erase2_ok"), lambda: d2.done(True), "danger").pack(side="right")
        ui.RoundButton(row, th, self.T("cancel"), lambda: d2.done(False), "quiet").pack(side="right", padx=(0, 8))
        return bool(d2.show())

    def _show_retry(self, title_key, sub_key, action=None, button_label=None):
        th = self.theme
        d = Sheet(self, self.T(title_key), 460)
        d.text(self.T(sub_key))
        d.esc_value = False
        row = d.row()
        ui.RoundButton(row, th, button_label or self.T("retry"), lambda: d.done(True), "primary").pack(side="right")
        ui.RoundButton(row, th, self.T("cancel"), lambda: d.done(False), "quiet").pack(side="right", padx=(0, 8))
        if d.show() and action is not None:
            action()

    # ---- success popup with known issues
    def _show_success(self, ok=True):
        th = self.theme
        T = self.T
        d = Sheet(self, T("done_title") if ok else T("boot_fail_title"), 500)
        d.esc_value = True if ok else False
        d.text(T("done_text", device=self.dev["name"]) if ok else T("boot_fail_text"))
        known = tk.Frame(d.body, bg=th["surface"])
        issues = [
            (T("known_1_t"), T("known_1_d"), T("known_tag_fixed"), th["ok"], th["ok_soft"]),
            (T("known_2_t"), T("known_2_d"), T("known_tag_staged"), th["warn"], th["warn_soft"]),
            (T("known_3_t"), T("known_3_d"), T("known_tag_open"), th["text2"], th["surface2"]),
        ]

        def show_known():
            if known.winfo_ismapped():
                known.pack_forget()
                return
            for w in known.winfo_children():
                w.destroy()
            tk.Label(known, text=T("known_title"), font=th.font(13, "bold"), fg=th["text"], bg=th["surface"], anchor="w").pack(fill="x", pady=(12, 4))
            for title, desc, tag, col, bg in issues:
                row = tk.Frame(known, bg=th["surface"])
                row.pack(fill="x", pady=3)
                tk.Label(row, text=title, font=th.font(12, "bold"), fg=th["text"], bg=th["surface"], anchor="w", justify="left", wraplength=300).pack(side="left")
                tk.Label(row, text=tag, font=th.font(11, "bold"), fg=col, bg=bg, padx=6, pady=1).pack(side="right")
                tk.Label(known, text=desc, font=th.font(12), fg=th["text2"], bg=th["surface"], anchor="w", justify="left", wraplength=450).pack(fill="x", padx=(0, 0))
            known.pack(fill="x")

        def go_home():
            d.done(True)

        row = d.row()
        if ok:
            ui.RoundButton(row, th, T("done_btn_details"), lambda: d.done("details"), "quiet").pack(side="left")
            ui.RoundButton(row, th, T("done_btn_issues"), lambda: show_known(), "secondary").pack(side="left", padx=(8, 0))
        ui.RoundButton(row, th, T("done_btn_home") if ok else T("ok"), go_home, "primary").pack(side="right")
        res = d.show()
        if res == "details":
            self.st.details_open = True
            self._log_visible = True
            self._render()
            if self.st.screen == "device":
                self._logwrap.pack(fill="x", pady=(8, 0))
                self._det_btn.set_text(self.T("details_hide"))
        elif ok:
            self._reset_after_success()

    def _reset_after_success(self):
        st = self.st
        st.ready = self._device_ready()
        self._render()

    # ==================================================================== upstream tools (skeuse / n0ir / lik)
    def _skeuse_cmd(self, command, key, *extra):
        if command == "build":
            ios = "6"
            return ["./tools/skeuse.sh", "build", key, "--ios", ios]
        if command == "install":
            return ["./tools/skeuse.sh", "install", key, "--ios", "6", "--yes"]
        return ["./tools/skeuse.sh", command, key, *extra]

    def _one_upstream(self, title_key, cmd, cell_key, n0ir_kind=False, lik_kind=False, popup=False, completion=None):
        cells = self._cells_for_dev()
        chosen = next((c for c in cells if c["key"] == cell_key), None)
        if chosen is None:
            chosen = cells[0]
        steps = [(chosen["key"], self.T(chosen["label"]), chosen["phase"], "")]
        self.st.start_flow("upstream", steps, self.T(title_key), "")
        self.st.steps[0]["status"] = "run"
        self.st.active = 0
        self.st.stop_label = self.T("stop_safe")
        if self.st.screen != "device":
            self.st.screen = "device"
            self._built_key = None
            self._render()
        self.st.emit()

        def on_line(line):
            if line.startswith("@@"):
                tag, _, rest = line[2:].partition(" ")
                if tag == "step":
                    try:
                        n = int(rest.strip())
                    except ValueError:
                        return None
                    self._ui(lambda nn=n: self.st.enter_phase(["prepare", "build", "dfu", "flash", "boot"][max(0, min(4, nn))]))
                elif tag == "progress":
                    pct, _, label = rest.partition("|")
                    try:
                        p = int(pct.strip())
                    except ValueError:
                        p = None
                    self._ui(lambda pp=p, ll=label.strip(): self.st.set_status(pct=pp if pp is not None else 0, pct_label=ll))
                elif tag == "headline":
                    title, _, sub = rest.partition("|")
                    self._ui(lambda tt=title, ss=sub: self.st.set_status(tt, ss))
                elif tag == "ipsw":
                    self.lik_ipsw = rest.strip()
                return None
            return line

        def job():
            rc = self._spawn(cmd, on_line=on_line)
            if rc == 0:
                self._ui(lambda: (self.st.set_status(pct=100, pct_label=self.T("done_label") if "done_label" in STR[self.st.lang] else "100%"), self.st.finish(True, complete=True)))
                if popup:
                    self._ui(lambda: self._show_success(True))
                if completion:
                    self._ui(completion)
            else:
                self._log(self.T("exit_code", rc=rc))
                self._ui(lambda: self.st.finish(False))
        threading.Thread(target=job, daemon=True).start()

    def _skeuse_install(self):
        if self.st.running():
            return
        if not self._confirm_erase_two_layer():
            return
        self._one_upstream("setting_up", self._skeuse_cmd("install", self.dev["key"]), "install_phone")

    def _skeuse_boot(self):
        self._one_upstream("starting", self._skeuse_cmd("boot", self.dev["key"]), "boot", popup=True)

    def _skeuse_update(self):
        self._one_upstream("btn_update_phone", self._skeuse_cmd("update", self.dev["key"]), "update_phone")

    def _n0ir_install(self):
        if self.st.running():
            return
        if not self._confirm_erase_two_layer():
            return
        self._one_upstream("setting_up", ["./tools/n0ir.sh", "install", "--erase", "--yes"], "install_ipod", n0ir_kind=True)

    def _n0ir_boot(self):
        self._one_upstream("starting", ["./tools/n0ir.sh", "boot"], "boot", popup=True)

    def _kit_dir(self):
        return legacy_kit_upstream_dir() if self.dev["source"] == "lik" else legacy_kit_dir()

    def _lik_wrapper(self):
        return "./tools/legacy-ios-kit-upstream.sh" if self.dev["source"] == "lik" else "./tools/legacy-ios-kit.sh"

    def _lik_device(self):
        return (self._lik_dev or {}).get("product") or os.environ.get("LIK_DEVICE", "iPhone6,1")

    def _lik_cmd(self, *args):
        return [self._lik_wrapper(), *args, "--device", self._lik_device()]

    def _lik_restore(self):
        if self.st.running():
            return
        r = RestoreDialog(self).show()
        if not r:
            return
        ipsw, shsh = r
        if not self._confirm_erase_two_layer():
            return
        self._one_upstream("btn_lik_restore", self._lik_cmd("restore", "--ipsw", ipsw, "--shsh", shsh), "restore", lik_kind=True)

    def _lik_sshrd(self):
        self._one_upstream("btn_lik_sshrd", self._lik_cmd("sshrd"), "sshrd", lik_kind=True)

    def _lik_jailbreak(self):
        self._one_upstream("btn_lik_jailbreak", self._lik_cmd("jailbreak"), "jailbreak", lik_kind=True)

    def _lik_update(self):
        self._one_upstream("btn_lik_update", [self._lik_wrapper(), "update"], "update", lik_kind=True)

    def _lik_detect(self):
        w = self._lik_wrapper()

        def work():
            info = {}
            try:
                out = subprocess.run([w, "detect"], cwd=ROOT, text=True, capture_output=True, timeout=40).stdout
                for ln in out.splitlines():
                    if ln.startswith("@@detect "):
                        info = json.loads(ln[len("@@detect "):] or "{}")
            except Exception:
                info = {}
            self.q.put(("lik_detect", info))
        threading.Thread(target=work, daemon=True).start()

    def _lik_detect_done(self, info):
        self._lik_dev = info or None

    def _lik_vers_done(self, product, vers):
        self._lik_vers = vers or []

    # ==================================================================== demo states (screenshots only)
    def _demo_state(self):
        demo = os.environ.get("IOS6_MANAGER_DEMO", "")
        st = self.st
        base = [
            ("prepare", self.T("btn_prepare"), "prepare", ""), ("save_act", self.T("st_save_act").rstrip("…"), "prepare", ""),
            ("iboot", self.T("btn_iboot"), "build", ""), ("kernel", self.T("btn_kernel"), "build", ""),
            ("rootfs", self.T("btn_rootfs"), "build", ""),
            ("dfu1", self.T("dfu_part", n=1, purpose=self.T("dfu_step_1")), "dfu", ""),
            ("dfu2", self.T("dfu_part", n=2, purpose=self.T("dfu_step_2")), "flash", ""),
            ("dfu3", self.T("dfu_part", n=3, purpose=self.T("dfu_step_3")), "boot", ""),
            ("restore_act", self.T("st_restore_act").rstrip("…"), "boot", ""),
        ]
        if demo == "build":
            st.start_flow("setup", base, self.T("st_kernel"), self.T("st_kernel_sub"))
            for i in (0, 1, 2):
                st.steps[i]["status"] = "done"
            st.active, st.mode = 3, "run"
            st.steps[3]["status"] = "run"
            st.pct = None
            st.stop_label = self.T("stop_safe")
        elif demo == "dfu":
            st.start_flow("setup", base, self.T("st_need_dfu"), self.T("st_need_dfu_sub"))
            for i in range(5):
                st.steps[i]["status"] = "done"
            st.active, st.mode = 5, "wait"
            st.steps[5]["status"] = "wait"
            st.pct = None
            st.stop_label = self.T("stop_wait")
        elif demo == "flash":
            st.start_flow("setup", base, self.T("st_write2"), "")
            for i in range(6):
                st.steps[i]["status"] = "done"
            st.active, st.mode = 6, "run"
            st.steps[6]["status"] = "run"
            st.pct, st.pct_label = 50, self.T("writing", n=2)
            st.stop_label = None
        st.emit()


def main():
    App().mainloop()


if __name__ == "__main__":
    main()
