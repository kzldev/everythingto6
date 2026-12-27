#!/usr/bin/env python3
"""iOS 6 Manager - sets up and boots iOS 6.1.4 on the iPhone 5s (iPhone6,1).
Standard-library Tk, same look as Skeuse Manager: light cards, dark steps sidebar, blue accent.
English and Vietnamese."""
import os
import queue
import shutil
import subprocess
import sys
import threading
import tkinter as tk
from tkinter import ttk

APP_NAME = "iOS 6 Manager"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KIT = os.environ.get("KIT", os.path.expanduser("~/Legacy-iOS-Kit"))
IRECOVERY = os.path.join(KIT, "bin", "macos", "irecovery") if sys.platform == "darwin" else os.path.join(KIT, "bin", "linux", "x86_64", "irecovery")
LANG_FILE = os.path.join(os.path.expanduser("~"), ".ios6_manager_lang")

BG, CARD, SIDE = "#f4f5f8", "#ffffff", "#1d2029"
INK, MUTED, LINE = "#1c2030", "#6b7184", "#e3e6ee"
ACCENT, OK, WARN = "#3d7cf5", "#27ae60", "#e5484d"
SIDE_INK, SIDE_MUTED = "#f2f4fa", "#8b92a8"

STEP_KEYS = ["prepare", "build", "dfu", "flash", "boot"]

STR = {
    "en": {
        "settings": "Settings", "close": "Close", "select": "Select",
        "pick_title": "Which iOS version would you like?",
        "pick_sub": "Pick the version to put on your iPhone 5s, or to start one you installed before.",
        "pick_blurb": "The classic look, on Apple's A7.",
        "pick_note": "Tethered: every cold boot needs this computer and DFU mode.",
        "settings_sub": "Where things live. Nothing here is required to change.",
        "project_folder": "Project folder", "build_output": "Build output", "boot_images": "Boot images",
        "iphone_only": "iPhone 5s (iPhone6,1, n51ap) only", "open_folder": "Open project folder",
        "language": "Language",
        "step_prepare": "Prepare", "step_prepare_d": "Firmware and boot files",
        "step_build": "Build", "step_build_d": "iOS 6 rootfs and flash image",
        "step_dfu": "DFU mode", "step_dfu_d": "Put the phone in DFU",
        "step_flash": "Flash", "step_flash_d": "Writes iOS 6 to the phone",
        "step_boot": "Boot", "step_boot_d": "Starts iOS 6 from flash",
        "ready": "READY", "first_time": "FIRST TIME",
        "home_title": "iOS 6.1.4 on your iPhone 5s",
        "home_sub_ready": "Plug in the phone, put it in DFU mode and press Boot my phone.",
        "home_sub_first": "Press Set up my phone to build iOS 6 and write it to the phone. This erases the phone.",
        "boot_files": "Boot files", "built": "built", "not_built": "not built yet",
        "phone": "Phone", "mode": "Mode", "mode_value": "tethered: every cold boot needs DFU",
        "setup_phone": "Set up my phone", "boot_phone": "Boot my phone", "stop": "Stop",
        "one_step": "One step at a time", "one_step_lbl": "ONE STEP",
        "step_check": "Check storage (read-only)", "step_flash_one": "Flash iOS 6 (one pass)", "step_update": "Update tools",
        "btn_prepare": "Prepare", "btn_iboot": "Build iBoot", "btn_kernel": "Build kernel", "btn_rootfs": "Build rootfs",
        "btn_check": "Check storage", "btn_flash": "Flash (one pass)", "btn_boot": "Boot iOS 6", "btn_update": "Update tools",
        "runs": "Runs ", "show_details": "Show details ▸", "hide_details": "Hide details ▾",
        "starting": "Starting iOS 6", "starting_sub": "Put the phone in DFU mode, then the computer sends the boot chain.",
        "setting_up": "Setting up iOS 6", "setting_up_sub": "Builds the image, then writes it to the phone. Everything on the phone is erased.",
        "writing": "Writing the phone, pass {n} of 2", "on_phone": "iOS 6 is on the phone",
        "boot_exit": "boot finished, exit {rc}",
        "dfu_title": "Put your iPhone 5s into DFU mode",
        "dfu_intro": "1. Connect the iPhone 5s to this computer with a USB cable (a USB-A cable works best in DFU).\n"
                     "2. Turn the phone completely off.\n"
                     "3. Find the Power button (top) and the round HOME button.\n\n"
                     "Press Start, then follow the countdown.",
        "start": "Start", "cancel": "Cancel", "start_over": "Start over", "try_again": "Try again",
        "dfu_p1": "Hold the Power button", "dfu_p1h": "Keep holding it.",
        "dfu_p2": "Keep holding Power and also press and hold HOME", "dfu_p2h": "Hold both buttons together.",
        "dfu_p3": "Let go of Power, keep holding HOME", "dfu_p3h": "Keep holding the Home button.",
        "dfu_release": "Release the Home button", "dfu_checking": "Checking for the phone...",
        "dfu_fail": "The phone did not enter DFU mode. This is common on the first try: if you see the Apple logo, "
                    "the Power button was held too long; if you see 'Connect to iTunes', it went into Recovery instead.",
        "lang_switch": "Tiếng Việt",
        "credit": "Made by kzldev, with Capy — based on Skeuse by KiwiOnGit.",
        "needs_title": "What this computer still needs",
        "need_xcode": "Xcode command line tools", "need_clang": "clang and make",
        "need_ldid": "ldid", "need_kit": "Legacy iOS Kit",
        "need_fw": "Firmware files in ipsw/", "need_keys": "Boot keys (boot/keys.txt)",
        "run_setup": "Run the setup script", "dl_fw": "Download firmware", "write_keys": "Write boot keys",
    },
    "vi": {
        "settings": "Cài đặt", "close": "Đóng", "select": "Chọn",
        "pick_title": "Bạn muốn cài phiên bản iOS nào?",
        "pick_sub": "Chọn phiên bản để cài lên iPhone 5s, hoặc để khởi động bản đã cài trước đó.",
        "pick_blurb": "Giao diện cổ điển, trên chip A7 của Apple.",
        "pick_note": "Tethered: mỗi lần bật nguội cần máy tính này và chế độ DFU.",
        "settings_sub": "Vị trí các file. Không cần thay đổi gì ở đây.",
        "project_folder": "Thư mục dự án", "build_output": "Thư mục build", "boot_images": "Ảnh boot",
        "iphone_only": "Chỉ iPhone 5s (iPhone6,1 / n51ap)", "open_folder": "Mở thư mục dự án",
        "language": "Ngôn ngữ",
        "step_prepare": "Chuẩn bị", "step_prepare_d": "Firmware và file boot",
        "step_build": "Build", "step_build_d": "rootfs iOS 6 và ảnh flash",
        "step_dfu": "DFU mode", "step_dfu_d": "Đưa máy vào DFU",
        "step_flash": "Flash", "step_flash_d": "Ghi iOS 6 vào máy",
        "step_boot": "Boot", "step_boot_d": "Khởi động iOS 6 từ flash",
        "ready": "SẴN SÀNG", "first_time": "LẦN ĐẦU",
        "home_title": "iOS 6.1.4 trên iPhone 5s của bạn",
        "home_sub_ready": "Cắm điện thoại, đưa vào DFU rồi bấm Boot my phone.",
        "home_sub_first": "Bấm Set up my phone để build iOS 6 và ghi vào máy. Thao tác này xoá toàn bộ điện thoại.",
        "boot_files": "File boot", "built": "đã build", "not_built": "chưa build",
        "phone": "Điện thoại", "mode": "Chế độ", "mode_value": "tethered: mỗi lần bật nguội cần DFU",
        "setup_phone": "Set up my phone", "boot_phone": "Boot my phone", "stop": "Dừng",
        "one_step": "Từng bước một", "one_step_lbl": "TỪNG BƯỚC",
        "step_check": "Kiểm tra bộ nhớ (chỉ đọc)", "step_flash_one": "Flash iOS 6 (một lượt)", "step_update": "Cập nhật công cụ",
        "btn_prepare": "Chuẩn bị", "btn_iboot": "Build iBoot", "btn_kernel": "Build kernel", "btn_rootfs": "Build rootfs",
        "btn_check": "Kiểm tra bộ nhớ", "btn_flash": "Flash (một lượt)", "btn_boot": "Boot iOS 6", "btn_update": "Cập nhật công cụ",
        "runs": "Chạy ", "show_details": "Hiện chi tiết ▸", "hide_details": "Ẩn chi tiết ▾",
        "starting": "Đang khởi động iOS 6", "starting_sub": "Đưa máy vào DFU, sau đó máy tính gửi chuỗi boot.",
        "setting_up": "Đang cài iOS 6", "setting_up_sub": "Build ảnh rồi ghi vào máy. Mọi dữ liệu trên máy sẽ bị xoá.",
        "writing": "Đang ghi vào máy, lượt {n}/2", "on_phone": "iOS 6 đã có trên máy",
        "boot_exit": "boot xong, mã thoát {rc}",
        "dfu_title": "Đưa iPhone 5s vào chế độ DFU",
        "dfu_intro": "1. Cắm iPhone 5s vào máy tính bằng cáp USB (cáp USB-A vào DFU ổn định nhất).\n"
                     "2. Tắt hẳn điện thoại.\n"
                     "3. Tìm nút Power (cạnh trên) và nút HOME (nút tròn).\n\n"
                     "Bấm Bắt đầu rồi làm theo đếm ngược.",
        "start": "Bắt đầu", "cancel": "Huỷ", "start_over": "Làm lại", "try_again": "Thử lại",
        "dfu_p1": "Giữ nút Power", "dfu_p1h": "Tiếp tục giữ.",
        "dfu_p2": "Giữ Power, đồng thời nhấn và giữ nút HOME", "dfu_p2h": "Giữ cả hai nút cùng lúc.",
        "dfu_p3": "Thả nút Power, vẫn giữ nút HOME", "dfu_p3h": "Tiếp tục giữ nút Home.",
        "dfu_release": "Thả nút Home", "dfu_checking": "Đang tìm điện thoại...",
        "dfu_fail": "Điện thoại chưa vào chế độ DFU. Lần đầu hay bị vậy: nếu thấy logo Apple là giữ Power lâu quá; "
                    "nếu thấy 'Connect to iTunes' là máy đã vào Recovery.",
        "lang_switch": "English",
        "credit": "Thực hiện bởi kzldev, cùng Capy — dựa trên Skeuse của KiwiOnGit.",
        "needs_title": "Máy này còn thiếu gì",
        "need_xcode": "Xcode command line tools", "need_clang": "clang và make",
        "need_ldid": "ldid", "need_kit": "Legacy iOS Kit",
        "need_fw": "Firmware trong ipsw/", "need_keys": "Key boot (boot/keys.txt)",
        "run_setup": "Chạy script setup", "dl_fw": "Tải firmware", "write_keys": "Ghi key boot",
    },
}


def _font(size, weight="normal"):
    return ("Helvetica Neue" if sys.platform == "darwin" else "DejaVu Sans", size, weight)


def _run(cmd, **kw):
    return subprocess.run(cmd, cwd=ROOT, text=True, capture_output=True, **kw)


def _load_lang():
    try:
        l = open(LANG_FILE).read().strip()
        return l if l in STR else "en"
    except Exception:
        return "en"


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


class DfuWizard(Dialog):
    """The user's DFU timing on the iPhone 5s: Power 3 s, Power+Home 10 s, release Power, keep Home 10 s."""

    def __init__(self, app):
        T = app.T
        super().__init__(app, T("dfu_title"), 500)
        self.text(T("dfu_intro"))
        self.PHASES = [(3, T("dfu_p1"), T("dfu_p1h")), (10, T("dfu_p2"), T("dfu_p2h")), (10, T("dfu_p3"), T("dfu_p3h"))]
        self.cv = tk.Canvas(self.body, width=180, height=180, bg=CARD, highlightthickness=0)
        self.num = self.phase = self.hint = None
        self.btns = None
        self._buttons_start()
        self.running = False
        self.alive = True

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
        self._tick()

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
        if device_mode() == "dfu":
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
        if device_mode() == "dfu":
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


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(APP_NAME)
        self.geometry("1000x780")
        self.minsize(900, 700)
        self.configure(bg=BG)
        self.lang = _load_lang()
        self.q = queue.Queue()
        self.proc = None
        self.cur = -1
        self.details_open = False
        self._hidden = True
        self._style()
        self._build()
        self.after(40, self._pump)
        self.protocol("WM_DELETE_WINDOW", self._close)
        self._build_picker()
        self._build_settings()
        self.settings.place_forget()
        self._hide_main()
        self.bind("<Escape>", lambda e: self._close_settings() if self.settings.winfo_ismapped() else None)

    def T(self, key, **kw):
        s = STR.get(self.lang, STR["en"]).get(key, STR["en"].get(key, key))
        return s.format(**kw) if kw else s

    # ------------------------------------------------------------ look
    def _style(self):
        s = ttk.Style(self)
        s.theme_use("clam")
        s.configure("Accent.TButton", background=ACCENT, foreground="white", borderwidth=0, focusthickness=0,
                    padding=(18, 9), font=_font(12, "bold"))
        s.map("Accent.TButton", background=[("active", "#2f6be0"), ("disabled", "#b9c6e6")])
        s.configure("Danger.TButton", background=WARN, foreground="white", borderwidth=0, focusthickness=0,
                    padding=(18, 9), font=_font(12, "bold"))
        s.map("Danger.TButton", background=[("active", "#cc383d"), ("disabled", "#e8a5a7")])
        s.configure("Quiet.TButton", background="#e9ecf4", foreground=INK, borderwidth=0, focusthickness=0,
                    padding=(16, 9), font=_font(12))
        s.map("Quiet.TButton", background=[("active", "#dce1ee")])
        s.configure("Bar.Horizontal.TProgressbar", troughcolor=LINE, background=ACCENT, borderwidth=0, thickness=10,
                    lightcolor=ACCENT, darkcolor=ACCENT)

    def _build(self):
        side = tk.Frame(self, bg=SIDE, width=310)
        self.side = side
        side.pack(side="left", fill="y")
        side.pack_propagate(False)
        tk.Label(side, text="5s", font=_font(22, "bold"), bg=SIDE, fg=SIDE_INK, anchor="w").pack(fill="x", padx=28, pady=(28, 0))
        tk.Label(side, text=APP_NAME, font=_font(20, "bold"), bg=SIDE, fg=SIDE_INK, anchor="w").pack(fill="x", padx=28, pady=(10, 0))
        self.steps_cv = tk.Canvas(side, bg=SIDE, highlightthickness=0, width=310)
        self.steps_cv.pack(fill="both", expand=True, pady=(26, 10))
        self._draw_steps()

        main = tk.Frame(self, bg=BG)
        self.main_frame = main
        main.pack(side="left", fill="both", expand=True)
        foot = tk.Frame(main, bg=BG)
        foot.pack(side="bottom", fill="x")
        self.step_lbl = tk.Label(main, text="", font=_font(11, "bold"), bg=BG, fg=ACCENT, anchor="w")
        self.step_lbl.pack(fill="x", padx=36, pady=(30, 0))
        self.title_lbl = tk.Label(main, text="", font=_font(25, "bold"), bg=BG, fg=INK, anchor="w", justify="left", wraplength=540)
        self.title_lbl.pack(fill="x", padx=36)
        self.sub_lbl = tk.Label(main, text="", font=_font(13), bg=BG, fg=MUTED, anchor="w", justify="left", wraplength=540)
        self.sub_lbl.pack(fill="x", padx=36, pady=(4, 0))

        self.card = tk.Frame(main, bg=CARD, highlightbackground=LINE, highlightthickness=1)
        self.card.pack_forget()
        self.subs_frame = tk.Frame(self.card, bg=CARD)
        self.subs_frame.pack(fill="x", padx=22, pady=(12, 2))
        self.bar = ttk.Progressbar(self.card, style="Bar.Horizontal.TProgressbar", mode="determinate", maximum=100)
        self.bar.pack(fill="x", padx=22, pady=(8, 4))
        self.bar_lbl = tk.Label(self.card, text="", font=_font(11), bg=CARD, fg=MUTED, anchor="w", justify="left", wraplength=560)
        self.bar_lbl.pack(fill="x", padx=22, pady=(0, 12))

        self.action = tk.Frame(main, bg=BG)
        self.step_frame = tk.Frame(main, bg=BG)
        self.btn_main = ttk.Button(self.action, text=self.T("setup_phone"), style="Accent.TButton", command=self._setup)
        self.btn_boot = ttk.Button(self.action, text=self.T("boot_phone"), style="Quiet.TButton", command=self._boot_only)
        self.btn_stop = ttk.Button(self.action, text=self.T("stop"), style="Quiet.TButton", command=self._stop)
        self.det_btn = tk.Label(foot, text=self.T("show_details"), font=_font(11), bg=BG, fg=MUTED, cursor="hand2", anchor="w")
        self.det_btn.pack(fill="x", padx=36, pady=(14, 4))
        self.det_btn.bind("<Button-1>", lambda e: self._toggle_details())
        self.details = tk.Text(foot, height=7, font=("Menlo" if sys.platform == "darwin" else "DejaVu Sans Mono", 10), bg="#14161d",
                               fg="#cdd3e4", relief="flat", padx=10, pady=8, state="disabled", wrap="word",
                               cursor="arrow", insertwidth=0, takefocus=0)

    def _draw_steps(self):
        c = self.steps_cv
        c.delete("all")
        y = 8
        for i, key in enumerate(STEP_KEYS):
            done, active = i < self.cur, i == self.cur
            col = OK if done else ACCENT if active else "#3a4054"
            c.create_oval(28, y, 56, y + 28, fill=col if (done or active) else SIDE, outline=col, width=2)
            c.create_text(42, y + 14, text="✓" if done else str(i + 1), fill="white" if (done or active) else SIDE_MUTED, font=_font(12, "bold"))
            c.create_text(70, y + 8, text=self.T("step_" + key), anchor="w", fill=SIDE_INK if (done or active) else SIDE_MUTED,
                          font=_font(13, "bold" if active else "normal"))
            c.create_text(70, y + 27, text=self.T("step_" + key + "_d"), anchor="w", fill=SIDE_MUTED, font=_font(10))
            if i < len(STEP_KEYS) - 1:
                c.create_line(42, y + 32, 42, y + 56, fill=OK if done else "#3a4054", width=2)
            y += 64

    # ------------------------------------------------------------ pages
    def _full_page(self):
        f = tk.Frame(self, bg=BG)
        f.place(x=0, y=0, relwidth=1, relheight=1)
        return f

    def _top_bar(self, page, right_text, right_cmd):
        bar = tk.Frame(page, bg=BG)
        bar.pack(fill="x", padx=40, pady=(26, 0))
        tk.Label(bar, text="5s", font=_font(20, "bold"), bg="#ffffff", fg=INK, padx=12, pady=6).pack(side="left")
        tk.Label(bar, text=APP_NAME, font=_font(18, "bold"), bg=BG, fg=INK).pack(side="left", padx=12)
        ttk.Button(bar, text=right_text, style="Quiet.TButton", command=right_cmd).pack(side="right")
        ttk.Button(bar, text=self.T("lang_switch"), style="Quiet.TButton", command=self._toggle_lang).pack(side="right", padx=8)
        return bar

    def _build_picker(self):
        pg = self.picker = self._full_page()
        self._top_bar(pg, self.T("settings"), self._show_settings)
        tk.Label(pg, text=self.T("pick_title"), font=_font(28, "bold"), bg=BG, fg=INK, anchor="w").pack(fill="x", padx=40, pady=(36, 0))
        tk.Label(pg, text=self.T("pick_sub"),
                 font=_font(13), bg=BG, fg=MUTED, anchor="w").pack(fill="x", padx=40, pady=(4, 22))
        row = tk.Frame(pg, bg=BG)
        row.pack(fill="x", padx=40)
        card = tk.Frame(row, bg=CARD, highlightbackground=LINE, highlightthickness=1)
        card.pack(side="left", anchor="n")
        tk.Label(card, text="5s", font=_font(46, "bold"), bg="#11131a", fg="#fff", width=4).pack(side="left", padx=24, pady=30)
        txt = tk.Frame(card, bg=CARD)
        txt.pack(side="left", padx=(0, 30), pady=24)
        tk.Label(txt, text="iOS 6.1.4", font=_font(20, "bold"), bg=CARD, fg=INK, anchor="w").pack(fill="x")
        tk.Label(txt, text="iPhone 5s (iPhone6,1 / n51ap)", font=_font(12), bg=CARD, fg=MUTED, anchor="w").pack(fill="x", pady=(4, 8))
        tk.Label(txt, text=self.T("pick_blurb"), font=_font(12), bg=CARD, fg=MUTED, anchor="w").pack(fill="x")
        ttk.Button(txt, text=self.T("select"), style="Accent.TButton", command=self._choose).pack(anchor="w", pady=(14, 0))
        tk.Label(row, text=self.T("pick_note"), font=_font(12), bg=BG, fg=MUTED, anchor="nw").pack(side="left", padx=32, pady=8)
        tk.Label(pg, text=self.T("credit"), font=_font(11), bg=BG, fg=MUTED, anchor="w").pack(side="bottom", fill="x", padx=40, pady=(0, 22))

    def _build_settings(self):
        pg = self.settings = self._full_page()
        self._top_bar(pg, self.T("close"), self._close_settings)
        tk.Label(pg, text=self.T("settings"), font=_font(26, "bold"), bg=BG, fg=INK, anchor="w").pack(fill="x", padx=40, pady=(24, 4))
        tk.Label(pg, text=self.T("settings_sub"), font=_font(12), bg=BG, fg=MUTED, anchor="w").pack(fill="x", padx=40)
        card = tk.Frame(pg, bg=CARD, highlightbackground=LINE, highlightthickness=1)
        card.pack(fill="x", padx=40, pady=18)
        for k, v in ((self.T("project_folder"), ROOT), ("Legacy iOS Kit", KIT), (self.T("build_output"), os.path.join(ROOT, "work", "rootfs", "image")),
                     (self.T("boot_images"), os.path.join(ROOT, "boot")), ("iPhone", self.T("iphone_only"))):
            r = tk.Frame(card, bg=CARD)
            r.pack(fill="x", padx=20, pady=10)
            tk.Label(r, text=k, font=_font(12, "bold"), bg=CARD, fg=INK, width=18, anchor="w").pack(side="left")
            tk.Label(r, text=v, font=_font(11), bg=CARD, fg=MUTED, anchor="w").pack(side="left")
        row = tk.Frame(pg, bg=BG)
        row.pack(anchor="w", padx=40)
        ttk.Button(row, text=self.T("open_folder"), style="Quiet.TButton",
                   command=lambda: subprocess.Popen(["open" if sys.platform == "darwin" else "xdg-open", ROOT])).pack(side="left")
        ttk.Button(row, text=self.T("lang_switch"), style="Quiet.TButton", command=self._toggle_lang).pack(side="left", padx=8)
        tk.Label(pg, text=self.T("needs_title"), font=_font(14, "bold"), bg=BG, fg=INK, anchor="w").pack(fill="x", padx=40, pady=(14, 4))
        for key, ok in self._needs():
            r = tk.Frame(pg, bg=BG)
            r.pack(fill="x", padx=40, pady=1)
            tk.Label(r, text="✓" if ok else "•", font=_font(12, "bold"), bg=BG, fg=OK if ok else WARN, width=2).pack(side="left")
            tk.Label(r, text=self.T(key), font=_font(12), bg=BG, fg=INK if ok else MUTED, anchor="w").pack(side="left")
        brow = tk.Frame(pg, bg=BG)
        brow.pack(anchor="w", padx=40, pady=(12, 0))
        ttk.Button(brow, text=self.T("run_setup"), style="Quiet.TButton",
                   command=lambda: self._run_step("run_setup", [["bash", self._setup_script()]])).pack(side="left")
        ttk.Button(brow, text=self.T("dl_fw"), style="Quiet.TButton",
                   command=lambda: self._run_step("dl_fw", [["bash", "tools/fetch-ipsw.sh"]])).pack(side="left", padx=8)
        ttk.Button(brow, text=self.T("write_keys"), style="Quiet.TButton",
                   command=lambda: self._run_step("write_keys", [["bash", "tools/keys-5s.sh"]])).pack(side="left")
        tk.Label(pg, text=self.T("credit"), font=_font(11), bg=BG, fg=MUTED, anchor="w").pack(side="bottom", fill="x", padx=40, pady=(0, 22))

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
                    self.q.put(("done", None))
                    return
            self.q.put(("done", None))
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
        self._run_step("step_update", [["git", "pull", "--ff-only"], ["bash", "tools/setup-macos.sh"]])

    def _choose(self):
        self._restore_main()
        self.cur = -1
        self._draw_steps()
        ready = self._boot_ready()
        self.step_lbl.config(text=self.T("ready") if ready else self.T("first_time"))
        self.title_lbl.config(text=self.T("home_title"))
        self.sub_lbl.config(text=self.T("home_sub_ready") if ready else self.T("home_sub_first"))
        for w in self.subs_frame.winfo_children():
            w.destroy()
        rows = [(self.T("boot_files"), self.T("built") if ready else self.T("not_built")),
                (self.T("phone"), "iPhone 5s (iPhone6,1 / n51ap)"),
                (self.T("mode"), self.T("mode_value"))]
        for k, v in rows:
            r = tk.Frame(self.subs_frame, bg=CARD)
            r.pack(fill="x", pady=4)
            tk.Label(r, text=k, font=_font(12, "bold"), bg=CARD, fg=INK, width=14, anchor="w").pack(side="left")
            tk.Label(r, text=v, font=_font(12), bg=CARD, fg=MUTED, anchor="w").pack(side="left")
        self.bar.pack_forget()
        self.bar_lbl.pack_forget()
        self.bar_lbl.config(text="")
        self.bar["value"] = 0
        self.card.pack(fill="x", padx=36, pady=(24, 0))
        self.action.pack(fill="x", padx=36, pady=(18, 0))
        for b in (self.btn_main, self.btn_boot, self.btn_stop):
            b.pack(side="left", padx=(0, 10))
        if not self.step_frame.winfo_children():
            self.step_frame.pack(fill="x", padx=36, pady=(18, 0))
            tk.Label(self.step_frame, text=self.T("one_step"), font=_font(12, "bold"), bg=BG, fg=INK, anchor="w").pack(fill="x", pady=(0, 6))
            grid = tk.Frame(self.step_frame, bg=BG)
            grid.pack(fill="x")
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
            for i, (label_key, fn) in enumerate(buttons):
                ttk.Button(grid, text=self.T(label_key), style="Quiet.TButton", command=fn).grid(row=i // 4, column=i % 4, sticky="w", padx=(0, 10), pady=4)

    # ------------------------------------------------------------ welcome / run
    def _boot_ready(self):
        return all(os.path.exists(os.path.join(ROOT, "boot", f)) for f in ("iBSS.img4", "iBEC.full.img4", "kernel.stage3.img4", "DeviceTree.img4"))

    def _toggle_details(self):
        self.details_open = not self.details_open
        if self.details_open:
            self.details.pack(fill="x")
            self.det_btn.config(text=self.T("hide_details"))
        else:
            self.details.pack_forget()
            self.det_btn.config(text=self.T("show_details"))

    def _log(self, s):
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
                elif kind == "text":
                    self.title_lbl.config(text=val[0])
                    self.sub_lbl.config(text=val[1])
                elif kind == "bar":
                    self.bar["value"] = val[0]
                    self.bar_lbl.config(text=val[1])
                elif kind == "done":
                    self.btn_main.config(state="normal")
                    self.btn_boot.config(state="normal")
        except queue.Empty:
            pass
        self.after(40, self._pump)

    def _spawn(self, cmd, env=None, step=0):
        self._log(f"$ {' '.join(cmd)}")
        e = dict(os.environ)
        if env:
            e.update(env)
        p = subprocess.Popen(cmd, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1, env=e)
        self.proc = p
        for line in p.stdout:
            self._log(line.rstrip())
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
        if not self.bar.winfo_ismapped():
            self.bar.pack(fill="x", padx=22, pady=(8, 4))
            self.bar_lbl.pack(fill="x", padx=22, pady=(0, 12))
        self.btn_main.config(state="disabled")
        self.btn_boot.config(state="disabled")
        threading.Thread(target=self._worker, args=(job,), daemon=True).start()

    def _stop(self):
        if self.proc:
            self.proc.terminate()

    def _ask_dfu(self):
        while True:
            r = DfuWizard(self).show()
            if r == "ok":
                return True
            if r != "again":
                return False

    def _boot_only(self):
        if self.picker.winfo_ismapped():
            self._restore_main()
        self.card.pack_forget()
        self.title_lbl.config(text=self.T("starting"))
        self.sub_lbl.config(text=self.T("starting_sub"))
        self.step_lbl.config(text="BOOT")

        def job():
            if not self._ask_dfu():
                return
            self.q.put(("step", 4))
            rc = self._spawn(["./boot-ios6.sh", "full"])
            self._log(self.T("boot_exit", rc=rc))
        self._start_job(job)

    def _setup(self):
        if self.picker.winfo_ismapped():
            self._restore_main()
        self.card.pack_forget()

        def job():
            self.q.put(("text", (self.T("setting_up"), self.T("setting_up_sub"))))
            self.q.put(("step", 1))
            for script in ("./prepare.sh", "./build-iboot.sh", "./build-kernel.sh", "./build-rootfs.sh"):
                if self._spawn([script]) != 0:
                    return
            self.q.put(("step", 2))
            if not self._ask_dfu():
                return
            self.q.put(("step", 3))
            if self._spawn(["./boot-ssh.sh", "check"]) != 0:
                return
            self._spawn(["./disk-check.sh"])
            os.makedirs(os.path.join(ROOT, "work", "flash"), exist_ok=True)
            open(os.path.join(ROOT, "work", "flash", "CHECK_OK"), "w").write("checked")
            for n in (1, 2):
                self.q.put(("bar", (50 * (n - 1), self.T("writing", n=n))))
                if n == 2 and not self._ask_dfu():
                    return
                if self._spawn(["./boot-ssh.sh", "install"]) != 0:
                    return
                if self._spawn(["./flash-ios6.sh"]) != 0:
                    return
            self.q.put(("bar", (100, self.T("on_phone"))))
            self.q.put(("step", 4))
            if not self._ask_dfu():
                return
            self._spawn(["./boot-ios6.sh", "full"])
            self.q.put(("done", None))
        self._start_job(job)

    def _close(self):
        self._stop()
        self.destroy()


def main():
    App().mainloop()


if __name__ == "__main__":
    main()
