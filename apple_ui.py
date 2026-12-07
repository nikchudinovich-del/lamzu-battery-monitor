"""
Apple HIG Dark Mode UI components for Tkinter + Pillow.
Provides anti-aliased rounded cards, segmented controls, macOS toggle switches,
smooth sliders, pill buttons, and color dots without harsh neon colors.
"""

import ctypes
import tkinter as tk
from typing import Callable, List, Optional, Tuple
from PIL import Image, ImageDraw, ImageTk


# =============================================================================
# APPLE DARK MODE PALETTE (macOS Sequoia / iOS Dark inspired)
# =============================================================================
PALETTE = {
    "bg": "#141416",            # Window background (deep warm charcoal)
    "card": "#1C1C1F",          # Elevated card surface
    "card_hover": "#232327",    # Hovered card / nested item
    "surface": "#252529",       # Track / nested control surface
    "surface_active": "#323238",# Active segment thumb
    "border": "#2C2C30",        # Subtle 1px hairline border
    "border_light": "#3A3A40",  # Slightly brighter border for hover
    "text": "#F5F5F7",          # Primary label
    "text_sec": "#98989D",      # Secondary label
    "text_muted": "#636366",    # Tertiary / muted label
    "accent": "#0A84FF",        # Apple System Blue
    "accent_hover": "#2494FF",
    "accent_tint": "#17263A",   # Subtle blue tint for active cards
    "green": "#30D158",         # Apple System Green
    "green_hover": "#3CE065",
    "orange": "#FF9F0A",        # Apple System Orange
    "red": "#FF453A",           # Apple System Red
    "red_tint": "#2A1818",      # Subtle destructive button fill
    "red_tint_hover": "#381F1F",
    "switch_off": "#39393D",
    "knob": "#F5F5F7",
}

FONT_FAMILY = "Segoe UI"


def apply_apple_window_style(window: tk.Misc):
    """Enables Windows 10/11 dark title bar and Windows 11 rounded corners."""
    try:
        window.update_idletasks()
        hwnd = ctypes.windll.user32.GetParent(window.winfo_id()) or window.winfo_id()
        val_dark = ctypes.c_int(1)
        res = ctypes.windll.dwmapi.DwmSetWindowAttribute(
            hwnd, 20, ctypes.byref(val_dark), ctypes.sizeof(val_dark)
        )
        if res != 0:
            ctypes.windll.dwmapi.DwmSetWindowAttribute(
                hwnd, 19, ctypes.byref(val_dark), ctypes.sizeof(val_dark)
            )
        # DWMWA_WINDOW_CORNER_PREFERENCE = 33, DWMWCP_ROUND = 2
        val_round = ctypes.c_int(2)
        ctypes.windll.dwmapi.DwmSetWindowAttribute(
            hwnd, 33, ctypes.byref(val_round), ctypes.sizeof(val_round)
        )
    except Exception:
        pass


def draw_rounded_rect_img(
    width: int,
    height: int,
    radius: int,
    fill: str,
    outline: Optional[str] = None,
    outline_width: int = 1,
    bg: str = PALETTE["bg"],
    scale: int = 3,
) -> ImageTk.PhotoImage:
    """Renders an anti-aliased rounded rectangle using supersampling."""
    w = max(2, int(width))
    h = max(2, int(height))
    sw, sh = w * scale, h * scale
    sr = min(radius * scale, min(sw, sh) // 2)

    img = Image.new("RGB", (sw, sh), bg)
    draw = ImageDraw.Draw(img)

    inset = max(1, (outline_width * scale) // 2) if outline else 0
    box = [inset, inset, sw - 1 - inset, sh - 1 - inset]

    if outline and outline_width > 0:
        draw.rounded_rectangle(
            box, radius=sr, fill=fill, outline=outline, width=outline_width * scale
        )
    else:
        draw.rounded_rectangle(box, radius=sr, fill=fill)

    img = img.resize((w, h), Image.Resampling.LANCZOS)
    return ImageTk.PhotoImage(img)


def draw_circle_img(
    size: int,
    fill: str,
    outline: Optional[str] = None,
    bg: str = PALETTE["card"],
    scale: int = 4,
) -> ImageTk.PhotoImage:
    """Renders an anti-aliased circle (color dot / status dot)."""
    s = max(4, int(size))
    ss = s * scale
    img = Image.new("RGB", (ss, ss), bg)
    draw = ImageDraw.Draw(img)
    pad = scale
    if outline:
        draw.ellipse([pad, pad, ss - pad - 1, ss - pad - 1], fill=fill, outline=outline, width=scale)
    else:
        draw.ellipse([pad, pad, ss - pad - 1, ss - pad - 1], fill=fill)
    img = img.resize((s, s), Image.Resampling.LANCZOS)
    return ImageTk.PhotoImage(img)


class RoundedCard(tk.Canvas):
    """Elevated Apple-style card with anti-aliased rounded corners and hairline border."""

    def __init__(
        self,
        parent,
        radius: int = 14,
        bg_color: str = PALETTE["card"],
        border_color: str = PALETTE["border"],
        border_width: int = 1,
        parent_bg: str = PALETTE["bg"],
        padx: int = 18,
        pady: int = 15,
        **kwargs,
    ):
        super().__init__(
            parent,
            bg=parent_bg,
            highlightthickness=0,
            bd=0,
            **kwargs,
        )
        self.radius = radius
        self.bg_color = bg_color
        self.border_color = border_color
        self.border_width = border_width
        self.parent_bg = parent_bg
        self._bg_photo = None
        self._last_size = (0, 0)

        self.body = tk.Frame(self, bg=bg_color)
        self._win_id = self.create_window(padx, pady, window=self.body, anchor="nw")
        self._padx = padx
        self._pady = pady

        self.bind("<Configure>", self._on_configure)
        self.body.bind("<Configure>", self._on_body_configure)

    def _on_body_configure(self, event=None):
        req_h = self.body.winfo_reqheight() + self._pady * 2
        if self.winfo_height() < req_h or abs(int(self["height"]) - req_h) > 1:
            self.configure(height=req_h)

    def _on_configure(self, event):
        w, h = event.width, event.height
        if w < 10 or h < 10:
            return
        inner_w = max(10, w - self._padx * 2)
        self.itemconfigure(self._win_id, width=inner_w)
        if (w, h) != self._last_size:
            self._last_size = (w, h)
            self._redraw(w, h)

    def _redraw(self, w: int, h: int):
        self._bg_photo = draw_rounded_rect_img(
            w, h, self.radius, self.bg_color, self.border_color, self.border_width, self.parent_bg
        )
        self.delete("card_bg")
        self.create_image(0, 0, image=self._bg_photo, anchor="nw", tags="card_bg")
        self.tag_lower("card_bg")

    def set_style(self, bg_color: Optional[str] = None, border_color: Optional[str] = None, border_width: Optional[int] = None):
        if bg_color is not None:
            self.bg_color = bg_color
            self.body.configure(bg=bg_color)
        if border_color is not None:
            self.border_color = border_color
        if border_width is not None:
            self.border_width = border_width
        w, h = self.winfo_width(), self.winfo_height()
        if w >= 10 and h >= 10:
            self._redraw(w, h)


class AppleButton(tk.Canvas):
    """Smooth anti-aliased pill/rounded button with hover and press feedback."""

    def __init__(
        self,
        parent,
        text: str,
        command: Optional[Callable] = None,
        variant: str = "secondary",
        height: int = 34,
        radius: int = 9,
        font_size: int = 9,
        bold: bool = True,
        parent_bg: str = PALETTE["card"],
        width: Optional[int] = None,
        padx: int = 16,
    ):
        self.text = text
        self.command = command
        self.variant = variant
        self.btn_height = height
        self.radius = radius
        self.font = (FONT_FAMILY, font_size, "bold" if bold else "normal")
        self.parent_bg = parent_bg
        self._hover = False
        self._photo = None

        if width is None:
            # Estimate width cleanly
            char_w = 7.2 if bold else 6.8
            width = max(72, int(len(text) * char_w + padx * 2))

        super().__init__(
            parent,
            width=width,
            height=height,
            bg=parent_bg,
            highlightthickness=0,
            bd=0,
            cursor="hand2",
        )
        self._apply_variant_colors()
        self.bind("<Configure>", lambda e: self._redraw())
        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)
        self.bind("<ButtonRelease-1>", self._on_click)
        self._redraw()

    def _apply_variant_colors(self):
        if self.variant == "primary":
            self._bg = PALETTE["accent"]
            self._bg_hover = PALETTE["accent_hover"]
            self._fg = "#FFFFFF"
            self._border = None
        elif self.variant == "success":
            self._bg = PALETTE["green"]
            self._bg_hover = PALETTE["green_hover"]
            self._fg = "#0D1A10"
            self._border = None
        elif self.variant == "danger":
            self._bg = PALETTE["red_tint"]
            self._bg_hover = PALETTE["red_tint_hover"]
            self._fg = PALETTE["red"]
            self._border = "#4A2323"
        else:  # secondary
            self._bg = PALETTE["surface"]
            self._bg_hover = PALETTE["surface_active"]
            self._fg = PALETTE["text"]
            self._border = PALETTE["border_light"]

    def _redraw(self):
        w = self.winfo_width()
        h = self.winfo_height()
        if w < 10:
            w = int(self["width"])
        if h < 10:
            h = self.btn_height
        fill = self._bg_hover if self._hover else self._bg
        self._photo = draw_rounded_rect_img(
            w, h, self.radius, fill, self._border, 1 if self._border else 0, self.parent_bg
        )
        self.delete("all")
        self.create_image(0, 0, image=self._photo, anchor="nw")
        self.create_text(w // 2, h // 2, text=self.text, fill=self._fg, font=self.font)

    def _on_enter(self, e):
        self._hover = True
        self._redraw()

    def _on_leave(self, e):
        self._hover = False
        self._redraw()

    def _on_click(self, e):
        if 0 <= e.x <= self.winfo_width() and 0 <= e.y <= self.winfo_height():
            if self.command:
                self.command()

    def config_button(self, text: Optional[str] = None, variant: Optional[str] = None):
        if text is not None:
            self.text = text
        if variant is not None:
            self.variant = variant
            self._apply_variant_colors()
        self._redraw()


class AppleSwitch(tk.Canvas):
    """macOS / iOS style rounded toggle switch."""

    def __init__(
        self,
        parent,
        variable: tk.BooleanVar,
        command: Optional[Callable] = None,
        on_color: str = PALETTE["green"],
        parent_bg: str = PALETTE["card"],
    ):
        self.var = variable
        self.command = command
        self.on_color = on_color
        self.parent_bg = parent_bg
        self.sw_width = 42
        self.sw_height = 24
        self._photo = None

        super().__init__(
            parent,
            width=self.sw_width,
            height=self.sw_height,
            bg=parent_bg,
            highlightthickness=0,
            bd=0,
            cursor="hand2",
        )
        self.bind("<Button-1>", self._toggle)
        self._trace_id = self.var.trace_add("write", lambda *a: self._redraw())
        self.bind("<Destroy>", self._on_destroy)
        self._redraw()

    def _on_destroy(self, e):
        if e.widget is self and self._trace_id is not None:
            try:
                self.var.trace_remove("write", self._trace_id)
            except Exception:
                pass
            self._trace_id = None

    def _toggle(self, e=None):
        self.var.set(not self.var.get())
        if self.command:
            self.command()

    def _redraw(self):
        if not self.winfo_exists():
            return
        is_on = bool(self.var.get())
        scale = 4
        sw, sh = self.sw_width * scale, self.sw_height * scale
        img = Image.new("RGB", (sw, sh), self.parent_bg)
        draw = ImageDraw.Draw(img)

        track_color = self.on_color if is_on else PALETTE["switch_off"]
        draw.rounded_rectangle([0, 0, sw - 1, sh - 1], radius=sh // 2, fill=track_color)

        pad = 3 * scale
        d = sh - 2 * pad
        kx = (sw - pad - d) if is_on else pad
        draw.ellipse([kx, pad, kx + d, pad + d], fill=PALETTE["knob"])

        img = img.resize((self.sw_width, self.sw_height), Image.Resampling.LANCZOS)
        self._photo = ImageTk.PhotoImage(img)
        self.delete("all")
        self.create_image(0, 0, image=self._photo, anchor="nw")


class AppleSegmentedControl(tk.Canvas):
    """macOS NSSegmentedControl-inspired pill bar for tabs and multi-option pickers."""

    def __init__(
        self,
        parent,
        options: List[Tuple[object, str]],
        variable=None,
        on_change: Optional[Callable] = None,
        height: int = 34,
        radius: int = 10,
        font_size: int = 9,
        parent_bg: str = PALETTE["card"],
        track_color: str = PALETTE["bg"],
        thumb_color: str = PALETTE["surface_active"],
        accent_thumb: bool = False,
    ):
        self.options = options
        self.variable = variable
        self.on_change = on_change
        self.ctrl_height = height
        self.radius = radius
        self.font_active = (FONT_FAMILY, font_size, "bold")
        self.font_idle = (FONT_FAMILY, font_size)
        self.parent_bg = parent_bg
        self.track_color = track_color
        self.thumb_color = PALETTE["accent"] if accent_thumb else thumb_color
        self.accent_thumb = accent_thumb
        self._hover_idx = -1
        self._photo = None
        self._value = variable.get() if variable is not None else options[0][0]

        super().__init__(
            parent,
            height=height,
            bg=parent_bg,
            highlightthickness=0,
            bd=0,
            cursor="hand2",
        )
        self.bind("<Configure>", lambda e: self._redraw())
        self.bind("<Motion>", self._on_motion)
        self.bind("<Leave>", self._on_leave)
        self.bind("<Button-1>", self._on_click)
        self._trace_id = None
        if self.variable is not None:
            self._trace_id = self.variable.trace_add("write", lambda *a: self._sync_from_var())
        self.bind("<Destroy>", self._on_destroy)

    def _on_destroy(self, e):
        if e.widget is self and self.variable is not None and self._trace_id is not None:
            try:
                self.variable.trace_remove("write", self._trace_id)
            except Exception:
                pass
            self._trace_id = None

    def _sync_from_var(self):
        if not self.winfo_exists():
            return
        if self.variable is not None:
            self._value = self.variable.get()
            self._redraw()

    def set_value(self, val):
        self._value = val
        if self.variable is not None and self.variable.get() != val:
            self.variable.set(val)
        self._redraw()

    def _idx_at_x(self, x: int) -> int:
        w = max(1, self.winfo_width())
        n = len(self.options)
        return max(0, min(n - 1, int(x * n / w)))

    def _on_motion(self, e):
        idx = self._idx_at_x(e.x)
        if idx != self._hover_idx:
            self._hover_idx = idx
            self._redraw()

    def _on_leave(self, e):
        if self._hover_idx != -1:
            self._hover_idx = -1
            self._redraw()

    def _on_click(self, e):
        idx = self._idx_at_x(e.x)
        val = self.options[idx][0]
        self._value = val
        if self.variable is not None:
            self.variable.set(val)
        self._redraw()
        if self.on_change:
            self.on_change(val)

    def _redraw(self):
        w = self.winfo_width()
        h = self.winfo_height()
        if w < 20 or h < 10:
            return
        n = len(self.options)
        if n == 0:
            return

        scale = 3
        sw, sh = w * scale, h * scale
        img = Image.new("RGB", (sw, sh), self.parent_bg)
        draw = ImageDraw.Draw(img)

        sr = min(self.radius * scale, sh // 2)
        draw.rounded_rectangle(
            [0, 0, sw - 1, sh - 1],
            radius=sr,
            fill=self.track_color,
            outline=PALETTE["border"],
            width=scale,
        )

        pad = 3 * scale
        seg_w = (sw - 2 * pad) / n
        thumb_r = max(4 * scale, sr - pad)

        for idx, (val, _) in enumerate(self.options):
            x0 = int(pad + idx * seg_w)
            x1 = int(pad + (idx + 1) * seg_w) - 1
            if val == self._value:
                draw.rounded_rectangle(
                    [x0, pad, x1, sh - 1 - pad],
                    radius=thumb_r,
                    fill=self.thumb_color,
                    outline=None if self.accent_thumb else PALETTE["border_light"],
                    width=scale if not self.accent_thumb else 0,
                )
            elif idx == self._hover_idx:
                draw.rounded_rectangle(
                    [x0 + scale, pad + scale, x1 - scale, sh - 1 - pad - scale],
                    radius=max(2, thumb_r - scale),
                    fill=PALETTE["card_hover"],
                )

        img = img.resize((w, h), Image.Resampling.LANCZOS)
        self._photo = ImageTk.PhotoImage(img)
        self.delete("all")
        self.create_image(0, 0, image=self._photo, anchor="nw")

        seg_w_px = w / n
        for idx, (val, label) in enumerate(self.options):
            cx = (idx + 0.5) * seg_w_px
            is_act = (val == self._value)
            fg = "#FFFFFF" if (is_act and self.accent_thumb) else (
                PALETTE["text"] if is_act else PALETTE["text_sec"]
            )
            self.create_text(
                cx,
                h / 2,
                text=label,
                fill=fg,
                font=self.font_active if is_act else self.font_idle,
            )


class AppleSlider(tk.Canvas):
    """Smooth macOS-style horizontal slider with colored progress fill and circular thumb."""

    def __init__(
        self,
        parent,
        from_: float = 0,
        to: float = 100,
        value: float = 0,
        step: float = 1,
        accent_color: str = PALETTE["accent"],
        parent_bg: str = PALETTE["card"],
        on_change: Optional[Callable[[float], None]] = None,
        on_release: Optional[Callable[[float], None]] = None,
    ):
        self.from_ = float(from_)
        self.to = float(to)
        self.step = float(step)
        self._value = float(value)
        self.accent_color = accent_color
        self.parent_bg = parent_bg
        self.on_change = on_change
        self.on_release = on_release
        self._dragging = False
        self._hover = False
        self._photo = None

        super().__init__(
            parent,
            height=24,
            bg=parent_bg,
            highlightthickness=0,
            bd=0,
            cursor="hand2",
        )
        self.bind("<Configure>", lambda e: self._redraw())
        self.bind("<Button-1>", self._on_press)
        self.bind("<B1-Motion>", self._on_drag)
        self.bind("<ButtonRelease-1>", self._on_rel)
        self.bind("<Enter>", lambda e: self._set_hover(True))
        self.bind("<Leave>", lambda e: self._set_hover(False))

    def _set_hover(self, state: bool):
        self._hover = state
        self._redraw()

    def get(self) -> float:
        return self._value

    def set(self, val: float):
        val = max(self.from_, min(self.to, float(val)))
        if self.step > 0:
            val = round(val / self.step) * self.step
            val = max(self.from_, min(self.to, val))
        self._value = val
        self._redraw()

    def _x_to_val(self, x: int) -> float:
        w = max(24, self.winfo_width())
        pad = 10
        usable = max(1, w - 2 * pad)
        ratio = max(0.0, min(1.0, (x - pad) / usable))
        raw = self.from_ + ratio * (self.to - self.from_)
        if self.step > 0:
            raw = round(raw / self.step) * self.step
        return max(self.from_, min(self.to, raw))

    def _on_press(self, e):
        self._dragging = True
        new_val = self._x_to_val(e.x)
        if new_val != self._value:
            self._value = new_val
            self._redraw()
            if self.on_change:
                self.on_change(self._value)

    def _on_drag(self, e):
        new_val = self._x_to_val(e.x)
        if new_val != self._value:
            self._value = new_val
            self._redraw()
            if self.on_change:
                self.on_change(self._value)

    def _on_rel(self, e):
        self._dragging = False
        self._redraw()
        if self.on_release:
            self.on_release(self._value)

    def _redraw(self):
        w = self.winfo_width()
        h = self.winfo_height()
        if w < 24 or h < 12:
            return

        scale = 4
        sw, sh = w * scale, h * scale
        img = Image.new("RGB", (sw, sh), self.parent_bg)
        draw = ImageDraw.Draw(img)

        pad = 10 * scale
        cy = sh // 2
        track_h = 4 * scale
        y0 = cy - track_h // 2
        y1 = cy + track_h // 2

        # Unfilled track
        draw.rounded_rectangle([pad, y0, sw - pad, y1], radius=track_h // 2, fill=PALETTE["surface_active"])

        ratio = (self._value - self.from_) / max(1e-6, (self.to - self.from_))
        ratio = max(0.0, min(1.0, ratio))
        tx = int(pad + ratio * (sw - 2 * pad))

        # Filled track
        if tx > pad + track_h:
            draw.rounded_rectangle([pad, y0, tx, y1], radius=track_h // 2, fill=self.accent_color)

        # Thumb
        r = (8 if (self._dragging or self._hover) else 7) * scale
        draw.ellipse([tx - r - scale, cy - r - scale, tx + r + scale, cy + r + scale], fill="#0D0D10")
        draw.ellipse([tx - r, cy - r, tx + r, cy + r], fill=PALETTE["knob"])

        img = img.resize((w, h), Image.Resampling.LANCZOS)
        self._photo = ImageTk.PhotoImage(img)
        self.delete("all")
        self.create_image(0, 0, image=self._photo, anchor="nw")
