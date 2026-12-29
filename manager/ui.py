"""Design system for iOS 6 Manager: semantic tokens, system appearance, type scale,
8 px spacing grid, rounded shapes, one stroke-icon family and a few custom widgets.

Tk has no rounded frames, no shadows and no per-widget alpha; cards draw their own
rounded background on a Canvas behind the content, and modals use an in-window scrim
Frame over the app window instead of a separate system sheet."""
import os
import subprocess
import sys
import tkinter as tk
import tkinter.font as tkfont

SCALE = {22: 22, 17: 17, 13: 13, 12: 12, 11: 11}
SP = 8  # spacing grid unit

LIGHT = {
    "bg": "#F5F5F7", "surface": "#FFFFFF", "surface2": "#ECECF0", "text": "#1D1D1F",
    "text2": "#5F6368", "text3": "#6C6F76", "sep": "#D2D2D7",
    "accent": "#0A5FD6", "accent_hi": "#084FB3", "on_accent": "#FFFFFF",
    "accent_soft": "#E8F0FD", "accent_text": "#0A4FB5",
    "ok": "#147A3D", "ok_soft": "#E3F4EA", "warn": "#8A4B00", "warn_soft": "#FBEED8",
    "danger": "#B42318", "danger_hi": "#8F1C13", "danger_soft": "#FDECEA",
    "scrim": "#0E1116", "focus": "#0A5FD6", "log_bg": "#14161D", "log_fg": "#D4DAEA",
    "side": "#ECECF0", "side_ink": "#1D1D1F", "side_muted": "#5F6368", "side_on": "#FFFFFF",
    "card_on": "#FFFFFF", "chip": "#E8E8ED",
}
DARK = {
    "bg": "#0F1013", "surface": "#1C1C1E", "surface2": "#2C2C2E", "text": "#F5F5F7",
    "text2": "#A9A9AE", "text3": "#8E8E93", "sep": "#3A3A3C",
    "accent": "#1F6FE0", "accent_hi": "#2B7FF0", "on_accent": "#FFFFFF",
    "accent_soft": "#172B46", "accent_text": "#79B4FF",
    "ok": "#5CD68A", "ok_soft": "#163322", "warn": "#FFB454", "warn_soft": "#332614",
    "danger": "#FF8A80", "danger_hi": "#FFA9A1", "danger_soft": "#3A1A17",
    "scrim": "#000000", "focus": "#79B4FF", "log_bg": "#0B0C0F", "log_fg": "#D4DAEA",
    "side": "#16171A", "side_ink": "#F5F5F7", "side_muted": "#A9A9AE", "side_on": "#FFFFFF",
    "card_on": "#1C1C1E", "chip": "#2C2C2E",
}


def _run(cmd):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=4).stdout.strip()
    except Exception:
        return ""


def system_dark():
    if sys.platform == "darwin":
        return _run(["defaults", "read", "-g", "AppleInterfaceStyle"]).lower() == "dark"
    out = _run(["gsettings", "get", "org.gnome.desktop.interface", "color-scheme"]).lower()
    if "dark" in out:
        return True
    out = _run(["gsettings", "get", "org.gnome.desktop.interface", "gtk-theme"]).lower()
    return "dark" in out


def reduce_motion():
    if sys.platform == "darwin":
        return _run(["defaults", "read", "com.apple.universalaccess", "reduceMotion"]).strip() in ("1", "true")
    out = _run(["gsettings", "get", "org.gnome.desktop.interface", "enable-animations"]).lower()
    return out.strip() == "false"


_force_dark = os.environ.get("IOS6_MANAGER_APPEARANCE", "").lower()
if _force_dark == "dark":
    DARK_FLAG = True
elif _force_dark == "light":
    DARK_FLAG = False
else:
    DARK_FLAG = None


class Theme:
    """Resolved palette; rebuilt from the system appearance when it changes."""

    def __init__(self):
        self.dark = DARK_FLAG if DARK_FLAG is not None else system_dark()
        self.colors = dict(DARK if self.dark else LIGHT)
        self.motion = reduce_motion() and os.environ.get("IOS6_MANAGER_MOTION") != "1"
        self.family = self._family()
        self._fonts = {}

    @staticmethod
    def _family():
        if sys.platform == "darwin":
            return ".AppleSystemUIFont"
        return "DejaVu Sans"

    def font(self, size=13, weight="normal"):
        key = (size, weight)
        if key not in self._fonts:
            self._fonts[key] = tkfont.Font(family=self.family, size=size, weight=weight)
        return self._fonts[key]

    def __getitem__(self, key):
        return self.colors[key]

    def refresh(self):
        new_dark = DARK_FLAG if DARK_FLAG is not None else system_dark()
        new_motion = reduce_motion() and os.environ.get("IOS6_MANAGER_MOTION") != "1"
        changed = (new_dark != self.dark) or (new_motion != self.motion)
        if changed:
            self.dark = new_dark
            self.colors = dict(DARK if new_dark else LIGHT)
            self.motion = new_motion
        return changed


def round_rect(c, x1, y1, x2, y2, r, **kw):
    pts = [x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r, x2, y2 - r, x2, y2,
           x2 - r, y2, x1 + r, y2, x1, y2, x1, y2 - r, x1, y1 + r, x1, y1]
    return c.create_polygon(pts, smooth=True, **kw)


def contrast_ratio(a, b):
    def lum(h):
        h = h.lstrip("#")
        r, g, bl = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
        f = lambda ch: ch / 12.92 if ch <= 0.03928 else ((ch + 0.055) / 1.055) ** 2.4
        r, g, bl = f(r), f(g), f(bl)
        return 0.2126 * r + 0.7152 * g + 0.0722 * bl
    l1, l2 = sorted((lum(a), lum(b)), reverse=True)
    return (l1 + 0.05) / (l2 + 0.05)


# ---------------------------------------------------------------- icons (one stroke family, 2 px, round caps)
def draw_icon(c, x, y, name, color, size=16, width=2):
    """Draw a 16-grid stroke icon with its top-left at (x, y). Returns the canvas items."""
    s = size / 16.0
    P = lambda px, py: (x + px * s, y + py * s)
    items = []

    def line(*pts):
        flat = []
        for px, py in pts:
            flat.extend(P(px, py))
        items.append(c.create_line(*flat, fill=color, width=width, capstyle="round", joinstyle="round", smooth=False))

    def oval(x1, y1, x2, y2):
        a, b = P(x1, y1), P(x2, y2)
        items.append(c.create_oval(a[0], a[1], b[0], b[1], outline=color, width=width))

    def poly(*pts):
        flat = []
        for px, py in pts:
            flat.extend(P(px, py))
        items.append(c.create_polygon(flat, outline=color, fill="", width=width, joinstyle="round"))

    if name == "check":
        line((3, 8.5), (6.5, 12), (13, 4.5))
    elif name == "x":
        line((4, 4), (12, 12)); line((12, 4), (4, 12))
    elif name == "warning":
        poly((8, 2.5), (14.5, 13.5), (1.5, 13.5)); line((8, 6.5), (8, 9.5)); items.append(c.create_oval(*P(7.2, 11.2), *P(8.8, 12.8), fill=color, outline=color))
    elif name == "error":
        oval(1.5, 1.5, 14.5, 14.5); line((5.5, 5.5), (10.5, 10.5)); line((10.5, 5.5), (5.5, 10.5))
    elif name == "info":
        oval(1.5, 1.5, 14.5, 14.5); line((8, 7.5), (8, 11.5)); items.append(c.create_oval(*P(7.2, 4.6), *P(8.8, 6.2), fill=color, outline=color))
    elif name == "chevron":
        line((6, 3.5), (10.5, 8), (6, 12.5))
    elif name == "back":
        line((10, 3.5), (5.5, 8), (10, 12.5))
    elif name == "gear":
        oval(3, 3, 13, 13); oval(6, 6, 10, 10)
        for a, b in ((8, 1), (8, 15), (1, 8), (15, 8), (3, 3), (13, 3), (3, 13), (13, 13)):
            pass
        line((8, 1.5), (8, 3.2)); line((8, 12.8), (8, 14.5)); line((1.5, 8), (3.2, 8)); line((12.8, 8), (14.5, 8))
    elif name == "lock":
        round_rect(c, *P(3, 7), *P(13, 14), 2, outline=color, width=width)
        items.append(c.create_arc(*P(5, 3), *P(11, 10), start=0, extent=180, style="arc", outline=color, width=width))
    elif name == "download":
        line((8, 2.5), (8, 10)); line((4.5, 6.5), (8, 10), (11.5, 6.5)); line((3, 13.5), (13, 13.5))
    elif name == "play":
        items.append(c.create_polygon(list(P(4.5, 2.5)) + list(P(13, 8)) + list(P(4.5, 13.5)), fill=color, outline=color, width=1))
    elif name == "stop":
        round_rect(c, *P(4, 4), *P(12, 12), 2, fill=color, outline=color)
    elif name == "phone":
        round_rect(c, *P(4.5, 1.5), *P(11.5, 14.5), 2, outline=color, width=width)
        line((7, 12), (9, 12))
    elif name == "clock":
        oval(1.5, 1.5, 14.5, 14.5); line((8, 4), (8, 8), (10.5, 9.5))
    elif name == "dot":
        items.append(c.create_oval(*P(5.5, 5.5), *P(10.5, 10.5), fill=color, outline=color))
    elif name == "refresh":
        r = P(3, 3); items.append(c.create_arc(r[0], r[1], P(13, 13)[0], P(13, 13)[1], start=40, extent=280, style="arc", outline=color, width=width))
        line((11.5, 2.5), (12.5, 5), (10, 5.5))
    elif name == "home":
        line((2.5, 7.5), (8, 2.5), (13.5, 7.5)); line((4, 6.5), (4, 13.5), (12, 13.5), (12, 6.5))
    elif name == "wrench":
        line((3, 13), (9.5, 6.5)); oval(9, 2, 14, 7)
    elif name == "copy":
        round_rect(c, *P(5, 5), *P(13.5, 13.5), 2, outline=color, width=width)
        line((3, 10.5), (3, 2.5), (10.5, 2.5))
    return items


class RoundButton(tk.Canvas):
    """Rounded (10 px) button; primary is 44 px tall, others 32 px; min hit target 28 px."""

    def __init__(self, parent, theme, text, command, kind="secondary", icon=None, width=None, height=None):
        self.t = theme
        self.text = text
        self.command = command
        self.kind = kind
        self.icon = icon
        self.enabled = True
        self._hover = False
        self._down = False
        self._focus = False
        self._h = height if height is not None else (44 if kind == "primary" else 32)
        super().__init__(parent, highlightthickness=0, bd=0, bg=theme["bg"], takefocus=1, cursor="hand2",
                         width=width or 10, height=self._h)
        self.bind("<Configure>", lambda e: self._draw())
        self.bind("<Enter>", lambda e: self._set(hover=True))
        self.bind("<Leave>", lambda e: self._set(hover=False, down=False))
        self.bind("<ButtonPress-1>", lambda e: self._set(down=True))
        self.bind("<ButtonRelease-1>", self._release)
        self.bind("<FocusIn>", lambda e: self._set(focus=True))
        self.bind("<FocusOut>", lambda e: self._set(focus=False))
        self.bind("<Return>", lambda e: self._invoke())
        self.bind("<space>", lambda e: self._invoke())
        self._label = tk.Label(self, text=text, bd=0, highlightthickness=0, padx=0, pady=0)
        self._label.bind("<Enter>", lambda e: self._set(hover=True))
        self._label.bind("<Leave>", lambda e: self._set(hover=False, down=False))
        self._label.bind("<ButtonPress-1>", lambda e: self._set(down=True))
        self._label.bind("<ButtonRelease-1>", self._label_release)
        self._fit()

    def _label_release(self, e):
        try:
            was = self._down and self.enabled
            self._down = False
            if was:
                self._invoke()
            if self.winfo_exists():
                self._draw()
        except tk.TclError:
            pass

    def _fit(self):
        f = self.t.font(13 if self.kind in ("primary", "danger", "secondary") else 12,
                        "bold" if self.kind in ("primary", "danger") else "normal")
        w = f.measure(self.text) + 36 + (24 if self.icon else 0)
        self.config(width=max(w, 76), height=self._h)
        self._draw()

    def _set(self, hover=None, down=None, focus=None):
        if hover is not None:
            self._hover = hover
        if down is not None:
            self._down = down
        if focus is not None:
            self._focus = focus
        self._draw()

    def _invoke(self):
        if self.enabled and self.command:
            self.command()

    def _release(self, e):
        try:
            was = self._down and self.enabled
            self._down = False
            if was and 0 <= e.x <= self.winfo_width() and 0 <= e.y <= self.winfo_height():
                self._invoke()
            if self.winfo_exists():
                self._draw()
        except tk.TclError:
            pass

    def set_enabled(self, on):
        self.enabled = bool(on)
        self.config(cursor="hand2" if on else "arrow")
        self._label.configure(cursor="hand2" if on else "arrow")
        self._draw()

    def set_text(self, text):
        if text != self.text:
            self.text = text
            self._label.configure(text=text)
            self._fit()

    def set_kind(self, kind):
        self.kind = kind
        self._h = 44 if kind == "primary" else 32
        self.configure(height=self._h)
        self._fit()

    def _draw(self):
        try:
            self._draw_inner()
        except tk.TclError:
            pass

    def _draw_inner(self):
        c = self
        c.delete("all")
        w, h = max(self.winfo_width(), 4), max(self.winfo_height(), 4)
        t = self.t
        bg = t["bg"]
        if self.kind in ("primary", "danger"):
            fill = t["accent"] if self.kind == "primary" else t["danger"]
            if self._hover and self.enabled:
                fill = t["accent_hi"] if self.kind == "primary" else t["danger_hi"]
            if not self.enabled:
                fill = t["surface2"]
            fg = t["on_accent"] if self.enabled else t["text3"]
            font = t.font(13, "bold")
        elif self.kind == "quiet":
            fill = t["surface2"] if not self._hover else t["chip"]
            if not self.enabled:
                fill = t["surface2"]
            fg = t["text"] if self.enabled else t["text3"]
            font = t.font(12)
        else:
            fill = t["surface2"] if not (self._hover and self.enabled) else t["chip"]
            if not self.enabled:
                fill = t["surface2"]
            fg = t["text"] if self.enabled else t["text3"]
            font = t.font(13)
        if self._down and self.enabled:
            fill = t["accent_hi"] if self.kind == "primary" else (t["danger_hi"] if self.kind == "danger" else t["sep"])
        round_rect(c, 0.5, 0.5, w - 0.5, h - 0.5, 10, fill=fill, outline=fill)
        if self._focus:
            round_rect(c, 1.5, 1.5, w - 1.5, h - 1.5, 10, outline=t["focus"], width=2)
        if self.icon:
            icw = 16
            total = icw + 6 + font.measure(self.text)
            ix = (w - total) / 2
            draw_icon(c, ix, (h - 16) / 2, self.icon, fg, 16)
            self._label.place_forget()
            c.create_text(ix + icw + 6, h / 2, text=self.text, fill=fg, font=font, anchor="w")
        else:
            self._label.configure(text=self.text, fg=fg, bg=fill, font=font,
                                  cursor="hand2" if self.enabled else "arrow")
            self._label.place(relx=0.5, rely=0.5, anchor="center")


class ProgressBar(tk.Canvas):
    """Single determinate/indeterminate bar; motion stops under Reduce Motion."""

    def __init__(self, parent, theme, height=8):
        super().__init__(parent, height=height, highlightthickness=0, bd=0, bg=theme["bg"])
        self.t = theme
        self.value = 0.0
        self.indeterminate = False
        self._off = 0.0
        self._job = None
        self.bind("<Configure>", lambda e: self._draw())
        self._draw()

    def set(self, value=None, indeterminate=False):
        self.indeterminate = indeterminate
        if value is not None:
            self.value = max(0.0, min(100.0, float(value)))
        self._draw()
        if indeterminate and not self.t.motion:
            self._start()
        else:
            self._stop()

    def _start(self):
        if self._job is None:
            self._tick()

    def _stop(self):
        if self._job is not None:
            try:
                self.after_cancel(self._job)
            except Exception:
                pass
            self._job = None

    def _tick(self):
        self._off = (self._off + 1.6) % 100.0
        self._job = None
        self._draw()
        if self.indeterminate and not self.t.motion:
            self._job = self.after(33, self._tick)

    def _draw(self):
        c = self
        c.delete("all")
        w = max(c.winfo_width(), 4)
        h = max(c.winfo_height(), 6)
        t = self.t
        c.configure(bg=t["bg"])
        round_rect(c, 0, 0, w, h, h / 2, fill=t["sep"], outline=t["sep"])
        if self.indeterminate:
            if t.motion:
                seg = w * 0.35
                round_rect(c, 0, 0, seg, h, h / 2, fill=t["accent"], outline=t["accent"])
            else:
                seg = w * 0.30
                x = (w - seg) * (self._off / 100.0)
                round_rect(c, x, 0, x + seg, h, h / 2, fill=t["accent"], outline=t["accent"])
        else:
            if self.value > 0:
                fw = max(h, w * self.value / 100.0)
                round_rect(c, 0, 0, fw, h, h / 2, fill=t["accent"], outline=t["accent"])


class Spinner(tk.Canvas):
    """Rotating arc; under Reduce Motion it is a still ring (state is also in words)."""

    def __init__(self, parent, theme, size=16, color=None):
        super().__init__(parent, width=size, height=size, highlightthickness=0, bd=0, bg=theme["surface"])
        self.t = theme
        self.size = size
        self.color = color or theme["accent"]
        self.angle = 0
        self.spinning = False
        self._job = None
        self.configure(bg=theme["surface"])

    def start(self, bg=None):
        if bg is not None:
            self.configure(bg=bg)
        self.spinning = True
        if not self.t.motion:
            if self._job is None:
                self._tick()

    def stop(self):
        self.spinning = False
        if self._job is not None:
            try:
                self.after_cancel(self._job)
            except Exception:
                pass
            self._job = None

    def _tick(self):
        self.angle = (self.angle + 30) % 360
        self._draw()
        self._job = None
        if self.spinning:
            self._job = self.after(90, self._tick)

    def _draw(self):
        c = self
        c.delete("all")
        s = self.size
        c.create_oval(2, 2, s - 2, s - 2, outline=self.t["sep"], width=2)
        c.create_arc(2, 2, s - 2, s - 2, start=90 - self.angle, extent=-110, style="arc", outline=self.color, width=2)
