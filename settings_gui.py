"""
Модуль графического интерфейса LAMZU Control Studio (Apple Dark Mode Edition).
Полный функционал оригинального ПО в эстетике macOS / iOS Dark Mode:
- Сглаженные антиалиасингом карточки, переключатели и ползунки без резких неоновых цветов
- Аппаратная оптимизация PAW3950 · 8K Nordic
- 20K FPS, High-Speed / Competition Mode, Motion Sync
- Debounce Time (0-20 мс)
- Сетка этапов DPI (1-5 этапов), выбор активного этапа, X-Y Split, цвет каждого этапа
- Polling Rate (500, 1000, 2000, 4000, 8000 Гц)
- Ripple Control, Angle Snap, Angle Tune (-30°..+30°)
- Высота отрыва (LOD 0.7, 1.0, 2.0 мм), Тайм-аут сна (10с..30мин)
- Factory Reset, Polling Rate Tester, Game Optimizer
- АВТОМАТИЧЕСКОЕ ПРИМЕНЕНИЕ (AUTO-APPLY) на лету
"""

import os
import sys
import time
import threading
import webbrowser
from datetime import datetime
from typing import Optional, Callable, Dict, Any, List

import tkinter as tk
from tkinter import messagebox, colorchooser

from config import load_config, save_config, CARD_NUMBER, CARD_HOLDER, GITHUB_URL
from apple_ui import (
    PALETTE, FONT_FAMILY,
    apply_apple_window_style, draw_circle_img, draw_rounded_rect_img,
    RoundedCard, AppleButton, AppleSwitch, AppleSegmentedControl, AppleSlider
)
from lamzu_battery import (
    get_mouse_polling_rate, set_mouse_polling_rate,
    get_mouse_hyper_mode, set_mouse_hyper_mode,
    get_mouse_tracking_mode, set_mouse_tracking_mode,
    get_mouse_lod, set_mouse_lod,
    get_mouse_sleep_time, set_mouse_sleep_time,
    get_mouse_dpi, set_mouse_dpi,
    get_mouse_led_color, set_mouse_led_color,
    get_mouse_debounce, set_mouse_debounce,
    get_mouse_motion_sync, set_mouse_motion_sync,
    get_mouse_ripple_control, set_mouse_ripple_control,
    get_mouse_angle_snap, set_mouse_angle_snap,
    get_mouse_angle_tune, set_mouse_angle_tune,
    get_mouse_dpi_detailed, set_mouse_full_dpi,
    get_mouse_bottom_button, set_mouse_bottom_button, BOTTOM_BUTTON_MODES,
    factory_reset_mouse, query_aurora_battery, get_control_device_path
)

_current_gui_instance = None


def notify_gui_hardware_change(event_type: str, val: Any):
    """Оповещает активное окно настроек об аппаратных событиях мыши."""
    global _current_gui_instance
    if _current_gui_instance and hasattr(_current_gui_instance, 'root') and _current_gui_instance.root.winfo_exists():
        try:
            _current_gui_instance.root.after(0, lambda: _current_gui_instance.on_hardware_event(event_type, val))
        except Exception:
            pass


def enable_dark_title_bar(window):
    """Совместимость: включает темный заголовок и скругленные углы Windows 11."""
    apply_apple_window_style(window)


def get_icon_path():
    if getattr(sys, 'frozen', False):
        base_dir = getattr(sys, '_MEIPASS', os.path.dirname(sys.executable))
    else:
        base_dir = os.path.dirname(os.path.abspath(__file__))
    p = os.path.join(base_dir, "app_icon.ico")
    if os.path.exists(p):
        return p
    scratch_p = r"C:\Users\NikCh\.gemini\antigravity\scratch\lamzu_battery_tray\app_icon.ico"
    return scratch_p if os.path.exists(scratch_p) else None


def rgb_to_hex(r: int, g: int, b: int) -> str:
    return f"#{int(r):02x}{int(g):02x}{int(b):02x}"


def format_card_number(raw_num: str) -> str:
    clean = "".join(c for c in raw_num if c.isdigit())
    if not clean:
        clean = "2204311017900938"
    return " ".join(clean[i:i + 4] for i in range(0, len(clean), 4))


def show_donation_dialog(parent=None, cfg: dict = None):
    """Окно поддержки автора проекта в спокойном стиле Apple Dark Mode."""
    is_standalone = False
    if parent is None:
        dlg = tk.Tk()
        is_standalone = True
    else:
        dlg = tk.Toplevel(parent)
        dlg.transient(parent)
        dlg.grab_set()

    dlg.title("Поддержать проект")
    dlg.geometry("460x350")
    dlg.resizable(False, False)
    dlg.configure(bg=PALETTE["bg"])

    apply_apple_window_style(dlg)
    ico = get_icon_path()
    if ico:
        try:
            dlg.iconbitmap(ico)
        except Exception:
            pass

    dlg.update_idletasks()
    if parent is not None:
        x = parent.winfo_x() + (parent.winfo_width() // 2) - 230
        y = parent.winfo_y() + (parent.winfo_height() // 2) - 175
    else:
        x = (dlg.winfo_screenwidth() // 2) - 230
        y = (dlg.winfo_screenheight() // 2) - 175
    dlg.geometry(f"460x350+{x}+{y}")

    wrap = tk.Frame(dlg, bg=PALETTE["bg"], padx=24, pady=20)
    wrap.pack(fill=tk.BOTH, expand=True)

    tk.Label(
        wrap,
        text="Поддержать разработчика",
        font=(FONT_FAMILY, 14, "bold"),
        fg=PALETTE["text"],
        bg=PALETTE["bg"],
    ).pack(anchor="w")

    tk.Label(
        wrap,
        text="Если приложение полезно для вас, вы можете отправить благодарность\nпо номеру карты через СБП:",
        font=(FONT_FAMILY, 9),
        fg=PALETTE["text_sec"],
        bg=PALETTE["bg"],
        justify="left",
    ).pack(anchor="w", pady=(4, 14))

    card = RoundedCard(wrap, radius=14, bg_color=PALETTE["card"], border_color=PALETTE["border"], parent_bg=PALETTE["bg"], padx=18, pady=14)
    card.pack(fill=tk.X)

    c_head = tk.Frame(card.body, bg=PALETTE["card"])
    c_head.pack(fill=tk.X)
    tk.Label(c_head, text="Яндекс Банк · СБП", font=(FONT_FAMILY, 9, "bold"), fg=PALETTE["accent"], bg=PALETTE["card"]).pack(side=tk.LEFT)
    tk.Label(c_head, text="Без комиссии", font=(FONT_FAMILY, 8), fg=PALETTE["text_muted"], bg=PALETTE["card"]).pack(side=tk.RIGHT)

    raw_card = CARD_NUMBER
    tk.Label(
        card.body,
        text=format_card_number(raw_card),
        font=("Consolas", 16, "bold"),
        fg=PALETTE["text"],
        bg=PALETTE["card"],
        pady=10,
    ).pack(anchor="w")

    tk.Label(
        card.body,
        text=f"Банк: {CARD_HOLDER}",
        font=(FONT_FAMILY, 9),
        fg=PALETTE["text_sec"],
        bg=PALETTE["card"],
    ).pack(anchor="w")

    copy_status = tk.Label(wrap, text="", font=(FONT_FAMILY, 8), fg=PALETTE["green"], bg=PALETTE["bg"])
    copy_status.pack(anchor="w", pady=(8, 8))

    btn_row = tk.Frame(wrap, bg=PALETTE["bg"])
    btn_row.pack(fill=tk.X, side=tk.BOTTOM)

    def on_copy_card():
        clean_num = "".join(c for c in raw_card if c.isdigit())
        dlg.clipboard_clear()
        dlg.clipboard_append(clean_num)
        copy_status.config(text="Номер карты скопирован в буфер обмена")
        copy_btn.config_button(text="Скопировано", variant="success")
        dlg.after(2400, lambda: (
            copy_status.config(text="") if copy_status.winfo_exists() else None,
            copy_btn.config_button(text="Скопировать номер карты", variant="primary") if copy_btn.winfo_exists() else None,
        ))

    copy_btn = AppleButton(
        btn_row,
        text="Скопировать номер карты",
        command=on_copy_card,
        variant="primary",
        height=36,
        width=230,
        parent_bg=PALETTE["bg"],
    )
    copy_btn.pack(side=tk.LEFT)

    close_btn = AppleButton(
        btn_row,
        text="Закрыть",
        command=dlg.destroy,
        variant="secondary",
        height=36,
        width=100,
        parent_bg=PALETTE["bg"],
    )
    close_btn.pack(side=tk.RIGHT)

    if is_standalone:
        dlg.mainloop()


class LamzuControlSuiteGUI:
    def __init__(self, root, on_change_callback: Optional[Callable[[str, Any], None]] = None):
        self.root = root
        self.on_change_callback = on_change_callback
        self.root.title("LAMZU Maya X — Control Studio")
        self.root.geometry("1040x730")
        self.root.minsize(980, 680)
        self.root.configure(bg=PALETTE["bg"])

        apply_apple_window_style(root)
        ico = get_icon_path()
        if ico:
            try:
                root.iconbitmap(ico)
            except Exception:
                pass

        self.cfg = load_config()
        self.active_tab = "performance"
        self._dpi_apply_timer = None
        self._toast_timer = None
        self._img_refs = []

        self.stage_cards: List[RoundedCard] = []
        self.stage_val_labels: List[tk.Label] = []
        self.stage_title_labels: List[tk.Label] = []
        self.stage_top_rows: List[tk.Frame] = []
        self.stage_dot_labels: List[tk.Label] = []
        self.bb_rows = {}

        # Состояние тестера герцовки
        self.hz_history = []
        self.last_mouse_time = None
        self.peak_hz = 0
        self.avg_hz = 0
        self.live_hz = 0

        # Считываем текущее аппаратное состояние с мыши
        self.read_live_mouse_state()

        # Построение UI
        self.create_header()
        self.create_navigation()

        self.container = tk.Frame(self.root, bg=PALETTE["bg"])
        self.container.pack(fill=tk.BOTH, expand=True, padx=24, pady=(10, 6))

        self.create_footer()
        self.switch_tab("performance")
        self.root.after(2500, self.periodic_sync)

    def read_live_mouse_state(self):
        """Считывает текущие аппаратные параметры мыши."""
        try:
            dpi_info = get_mouse_dpi_detailed()
            if dpi_info:
                self.cfg["active_dpi_stage"] = dpi_info.get("active_index", self.cfg.get("active_dpi_stage", 2))
                self.cfg["xy_split"] = dpi_info.get("xy_split", False)
                if dpi_info.get("stages"):
                    self.cfg["dpi_stages"] = dpi_info["stages"]
                    self.cfg["stage_count"] = len(dpi_info["stages"])
                    act_idx = self.cfg["active_dpi_stage"]
                    if act_idx < len(dpi_info["stages"]):
                        self.cfg["current_dpi"] = dpi_info["stages"][act_idx]["x"]

            d_rate = get_mouse_polling_rate()
            if d_rate:
                self.cfg["polling_rate"] = d_rate
            d_deb = get_mouse_debounce()
            if d_deb is not None:
                self.cfg["debounce_time"] = d_deb
            d_ms = get_mouse_motion_sync()
            if d_ms is not None:
                self.cfg["motion_sync"] = d_ms
            d_rc = get_mouse_ripple_control()
            if d_rc is not None:
                self.cfg["ripple_control"] = d_rc
            d_as = get_mouse_angle_snap()
            if d_as is not None:
                self.cfg["angle_snap"] = d_as
            d_at = get_mouse_angle_tune()
            if d_at is not None:
                self.cfg["angle_tune"] = d_at
            d_lod = get_mouse_lod()
            if d_lod is not None:
                self.cfg["mouse_lod"] = d_lod
            d_sl = get_mouse_sleep_time()
            if d_sl is not None:
                self.cfg["mouse_sleep_time"] = d_sl
            d_hyp = get_mouse_hyper_mode()
            if d_hyp is not None:
                self.cfg["hyper_mode"] = (d_hyp == 1)
            d_tr = get_mouse_tracking_mode()
            if d_tr is not None:
                self.cfg["tracking_20k"] = (d_tr == 1)
            d_bb = get_mouse_bottom_button()
            self.cfg["bottom_button"] = d_bb or self.cfg.get("bottom_button", "competition")
        except Exception:
            pass

    # =========================================================================
    # AUTO-APPLY SYSTEM
    # =========================================================================
    def auto_apply(self, param_name: str, setter_func: Callable, *args):
        """Мгновенно применяет настройку к мыши в фоне и сохраняет конфиг."""
        def worker():
            try:
                setter_func(*args)
            except Exception as e:
                print(f"Error applying {param_name}: {e}")

        threading.Thread(target=worker, daemon=True).start()
        save_config(self.cfg)
        self.show_toast(f"Применено: {param_name}")

        if self.on_change_callback:
            try:
                self.on_change_callback(param_name, args[0] if args else None)
            except Exception:
                pass

    def show_toast(self, text: str):
        if not hasattr(self, "toast_lbl") or not self.toast_lbl.winfo_exists():
            return
        now_time = datetime.now().strftime("%H:%M:%S")
        self.toast_lbl.config(text=f"{now_time} · {text}", fg=PALETTE["green"])
        if self._toast_timer:
            try:
                self.root.after_cancel(self._toast_timer)
            except Exception:
                pass
        self._toast_timer = self.root.after(
            2800,
            lambda: self.toast_lbl.config(
                text="Изменения применяются автоматически", fg=PALETTE["text_muted"]
            ) if self.toast_lbl.winfo_exists() else None,
        )

    # =========================================================================
    # HEADER & NAVIGATION
    # =========================================================================
    def create_header(self):
        header = tk.Frame(self.root, bg=PALETTE["bg"], padx=24, pady=14)
        header.pack(fill=tk.X)

        left = tk.Frame(header, bg=PALETTE["bg"])
        left.pack(side=tk.LEFT)

        tk.Label(
            left,
            text="LAMZU Maya X",
            font=(FONT_FAMILY, 16, "bold"),
            fg=PALETTE["text"],
            bg=PALETTE["bg"],
        ).pack(side=tk.LEFT)

        tk.Label(
            left,
            text="Control Studio",
            font=(FONT_FAMILY, 13),
            fg=PALETTE["text_sec"],
            bg=PALETTE["bg"],
        ).pack(side=tk.LEFT, padx=(8, 12))

        hw_pill = RoundedCard(
            left, radius=9, bg_color=PALETTE["surface"], border_color=PALETTE["border"],
            parent_bg=PALETTE["bg"], padx=10, pady=4, width=132, height=26
        )
        hw_pill.pack(side=tk.LEFT)
        tk.Label(
            hw_pill.body,
            text="PAW3950 · 8K",
            font=(FONT_FAMILY, 8, "bold"),
            fg=PALETTE["text_sec"],
            bg=PALETTE["surface"],
        ).pack()

        # Правая часть: сглаженная капсула батареи
        right = tk.Frame(header, bg=PALETTE["bg"])
        right.pack(side=tk.RIGHT)

        self.bat_pill = RoundedCard(
            right, radius=11, bg_color=PALETTE["card"], border_color=PALETTE["border"],
            parent_bg=PALETTE["bg"], padx=12, pady=5, width=210, height=30
        )
        self.bat_pill.pack(side=tk.RIGHT)

        bat_inner = tk.Frame(self.bat_pill.body, bg=PALETTE["card"])
        bat_inner.pack()

        self._bat_dot_img = draw_circle_img(9, PALETTE["green"], bg=PALETTE["card"])
        self.bat_dot = tk.Label(bat_inner, image=self._bat_dot_img, bg=PALETTE["card"], bd=0)
        self.bat_dot.pack(side=tk.LEFT, padx=(0, 7))

        self.bat_lbl = tk.Label(
            bat_inner,
            text="Заряд: ...",
            font=(FONT_FAMILY, 9, "bold"),
            fg=PALETTE["text"],
            bg=PALETTE["card"],
        )
        self.bat_lbl.pack(side=tk.LEFT)

        self.update_header_battery()

    def _set_battery_ui(self, text: str, dot_color: str, text_color: str):
        if not self.root.winfo_exists():
            return
        self._bat_dot_img = draw_circle_img(9, dot_color, bg=PALETTE["card"])
        if hasattr(self, "bat_dot") and self.bat_dot.winfo_exists():
            self.bat_dot.config(image=self._bat_dot_img)
        if hasattr(self, "bat_lbl") and self.bat_lbl.winfo_exists():
            self.bat_lbl.config(text=text, fg=text_color)

    def update_header_battery(self):
        def worker():
            p = get_control_device_path()
            if p:
                res = query_aurora_battery(p)
                if res and self.root.winfo_exists():
                    bat, st = res
                    st_str = "Зарядка" if st == 1 else "Разряжается"
                    dot_col = PALETTE["green"] if bat > 25 else PALETTE["red"]
                    self.root.after(0, lambda: self._set_battery_ui(f"{bat}% · {st_str}", dot_col, PALETTE["text"]))
                elif self.root.winfo_exists():
                    self.root.after(0, lambda: self._set_battery_ui("Спящий режим", PALETTE["text_muted"], PALETTE["text_sec"]))
        threading.Thread(target=worker, daemon=True).start()

    def create_navigation(self):
        nav_wrap = tk.Frame(self.root, bg=PALETTE["bg"], padx=24)
        nav_wrap.pack(fill=tk.X)

        self.nav_var = tk.StringVar(value=self.active_tab)
        tabs = [
            ("performance", "Производительность"),
            ("customize", "Сенсор и кнопки"),
            ("tools", "Тестер и система"),
            ("support", "Поддержка"),
        ]
        self.nav_ctrl = AppleSegmentedControl(
            nav_wrap,
            options=tabs,
            variable=self.nav_var,
            on_change=self.switch_tab,
            height=36,
            radius=11,
            font_size=9,
            parent_bg=PALETTE["bg"],
            track_color=PALETTE["card"],
            thumb_color=PALETTE["surface_active"],
            accent_thumb=False,
        )
        self.nav_ctrl.pack(fill=tk.X)

    def switch_tab(self, tab_id: str):
        self.active_tab = tab_id
        if hasattr(self, "nav_ctrl") and self.nav_var.get() != tab_id:
            self.nav_ctrl.set_value(tab_id)

        for w in self.container.winfo_children():
            w.destroy()
        self._img_refs.clear()

        if tab_id == "performance":
            self.render_performance_tab()
        elif tab_id == "customize":
            self.render_customize_tab()
        elif tab_id == "tools":
            self.render_tools_tab()
        elif tab_id == "support":
            self.render_support_tab()

    def reload_all_tabs(self):
        self.read_live_mouse_state()
        self.switch_tab(self.active_tab)

    # =========================================================================
    # HELPERS FOR CLEAN APPLE ROWS
    # =========================================================================
    def _section_title(self, parent, title: str, subtitle: Optional[str] = None, bg: str = PALETTE["card"]):
        tk.Label(
            parent, text=title, font=(FONT_FAMILY, 11, "bold"), fg=PALETTE["text"], bg=bg
        ).pack(anchor="w")
        if subtitle:
            tk.Label(
                parent, text=subtitle, font=(FONT_FAMILY, 8), fg=PALETTE["text_sec"], bg=bg
            ).pack(anchor="w", pady=(2, 10))

    def _switch_row(
        self,
        parent,
        title: str,
        subtitle: str,
        variable: tk.BooleanVar,
        command: Callable,
        on_color: str = PALETTE["green"],
        divider: bool = True,
    ):
        row = tk.Frame(parent, bg=PALETTE["card"], pady=6)
        row.pack(fill=tk.X)

        txt_col = tk.Frame(row, bg=PALETTE["card"])
        txt_col.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 12))

        tk.Label(txt_col, text=title, font=(FONT_FAMILY, 9, "bold"), fg=PALETTE["text"], bg=PALETTE["card"]).pack(anchor="w")
        tk.Label(txt_col, text=subtitle, font=(FONT_FAMILY, 8), fg=PALETTE["text_sec"], bg=PALETTE["card"]).pack(anchor="w", pady=(1, 0))

        sw = AppleSwitch(row, variable=variable, command=command, on_color=on_color, parent_bg=PALETTE["card"])
        sw.pack(side=tk.RIGHT)

        if divider:
            tk.Frame(parent, bg=PALETTE["border"], height=1).pack(fill=tk.X, pady=4)
        return sw

    # =========================================================================
    # TAB 1: ПРОИЗВОДИТЕЛЬНОСТЬ
    # =========================================================================
    def render_performance_tab(self):
        panes = tk.Frame(self.container, bg=PALETTE["bg"])
        panes.pack(fill=tk.BOTH, expand=True)

        left_col = tk.Frame(panes, bg=PALETTE["bg"])
        left_col.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 8))

        right_col = tk.Frame(panes, bg=PALETTE["bg"])
        right_col.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=(8, 0))

        # --- КАРТОЧКА 1: ЧАСТОТА ОПРОСА ---
        c_rate = RoundedCard(left_col, parent_bg=PALETTE["bg"])
        c_rate.pack(fill=tk.X, pady=(0, 12))
        self._section_title(c_rate.body, "Частота опроса", "Количество обновлений позиции мыши в секунду")

        rates = [(500, "500 Гц"), (1000, "1000 Гц"), (2000, "2000 Гц"), (4000, "4000 Гц"), (8000, "8000 Гц")]
        self.rate_var = tk.IntVar(value=self.cfg.get("polling_rate", 1000))
        self.rate_ctrl = AppleSegmentedControl(
            c_rate.body,
            options=rates,
            variable=self.rate_var,
            on_change=lambda v: self.on_rate_changed(),
            height=34,
            radius=9,
            parent_bg=PALETTE["card"],
            track_color=PALETTE["bg"],
            accent_thumb=True,
        )
        self.rate_ctrl.pack(fill=tk.X)

        # --- КАРТОЧКА 2: ЭТАПЫ DPI ---
        c_dpi = RoundedCard(left_col, parent_bg=PALETTE["bg"])
        c_dpi.pack(fill=tk.BOTH, expand=True)

        dpi_head = tk.Frame(c_dpi.body, bg=PALETTE["card"])
        dpi_head.pack(fill=tk.X, pady=(0, 10))
        tk.Label(dpi_head, text="Чувствительность (DPI)", font=(FONT_FAMILY, 11, "bold"), fg=PALETTE["text"], bg=PALETTE["card"]).pack(side=tk.LEFT)

        split_box = tk.Frame(dpi_head, bg=PALETTE["card"])
        split_box.pack(side=tk.RIGHT)
        tk.Label(split_box, text="Раздельный X / Y", font=(FONT_FAMILY, 8), fg=PALETTE["text_sec"], bg=PALETTE["card"]).pack(side=tk.LEFT, padx=(0, 8))
        self.xy_split_var = tk.BooleanVar(value=self.cfg.get("xy_split", False))
        AppleSwitch(
            split_box, variable=self.xy_split_var, command=self.on_xy_split_toggled,
            on_color=PALETTE["accent"], parent_bg=PALETTE["card"]
        ).pack(side=tk.LEFT)

        stages = self.cfg.get("dpi_stages", [
            {"x": 800, "y": 800, "color": [255, 69, 58]},
            {"x": 1200, "y": 1200, "color": [48, 209, 88]},
            {"x": 1600, "y": 1600, "color": [10, 132, 255]},
            {"x": 2400, "y": 2400, "color": [94, 92, 230]},
            {"x": 3200, "y": 3200, "color": [255, 159, 10]},
        ])
        active_idx = self.cfg.get("active_dpi_stage", 2)

        self.stage_cards_frame = tk.Frame(c_dpi.body, bg=PALETTE["card"])
        self.stage_cards_frame.pack(fill=tk.X, pady=(0, 14))

        self.stage_cards = []
        self.stage_val_labels = []
        self.stage_title_labels = []
        self.stage_top_rows = []
        self.stage_dot_labels = []

        for idx, s in enumerate(stages):
            is_active = (idx == active_idx)
            card_bg = PALETTE["accent_tint"] if is_active else PALETTE["surface"]
            card_border = PALETTE["accent"] if is_active else PALETTE["border"]

            card = RoundedCard(
                self.stage_cards_frame,
                radius=11,
                bg_color=card_bg,
                border_color=card_border,
                border_width=1,
                parent_bg=PALETTE["card"],
                padx=8,
                pady=8,
                height=62,
            )
            card.pack(side=tk.LEFT, expand=True, fill=tk.X, padx=3)
            card.configure(cursor="hand2")
            self.stage_cards.append(card)

            top_row = tk.Frame(card.body, bg=card_bg, cursor="hand2")
            top_row.pack(fill=tk.X)
            self.stage_top_rows.append(top_row)

            c_rgb = s.get("color", [10, 132, 255])
            dot_img = draw_circle_img(10, rgb_to_hex(*c_rgb), bg=card_bg)
            self._img_refs.append(dot_img)
            dot_lbl = tk.Label(top_row, image=dot_img, bg=card_bg, bd=0, cursor="hand2")
            dot_lbl.pack(side=tk.LEFT, padx=(0, 5))
            dot_lbl.bind("<Button-1>", lambda e, i=idx: self.pick_stage_color(i))
            self.stage_dot_labels.append(dot_lbl)

            lbl_title = tk.Label(
                top_row, text=f"Этап {idx + 1}", font=(FONT_FAMILY, 8, "bold"),
                fg=PALETTE["text"] if is_active else PALETTE["text_sec"], bg=card_bg, cursor="hand2"
            )
            lbl_title.pack(side=tk.LEFT)
            self.stage_title_labels.append(lbl_title)

            dpi_val_str = f"{s['x']}" if not self.xy_split_var.get() else f"{s['x']} / {s['y']}"
            val_lbl = tk.Label(
                card.body, text=dpi_val_str, font=(FONT_FAMILY, 11, "bold"),
                fg=PALETTE["accent"] if is_active else PALETTE["text"], bg=card_bg, cursor="hand2"
            )
            val_lbl.pack(anchor="w", pady=(4, 0))
            self.stage_val_labels.append(val_lbl)

            for w in (card, card.body, top_row, lbl_title, val_lbl):
                w.bind("<Button-1>", lambda e, i=idx: self.select_dpi_stage(i))

        cur_stage = stages[active_idx] if active_idx < len(stages) else stages[0]
        self.dpi_heading_lbl = tk.Label(
            c_dpi.body,
            text=f"Этап {active_idx + 1} · {cur_stage['x']} DPI",
            font=(FONT_FAMILY, 9, "bold"),
            fg=PALETTE["text_sec"],
            bg=PALETTE["card"],
        )
        self.dpi_heading_lbl.pack(anchor="w", pady=(0, 4))

        # X Slider
        x_row = tk.Frame(c_dpi.body, bg=PALETTE["card"])
        x_row.pack(fill=tk.X, pady=(2, 4))
        tk.Label(x_row, text="X", font=(FONT_FAMILY, 9, "bold"), fg=PALETTE["text_sec"], bg=PALETTE["card"], width=2, anchor="w").pack(side=tk.LEFT)
        self.dpi_x_slider = AppleSlider(
            x_row, from_=100, to=30000, value=cur_stage["x"], step=50,
            accent_color=PALETTE["accent"], parent_bg=PALETTE["card"],
            on_change=self.on_x_slider_change, on_release=lambda v: self.flush_dpi_apply_now()
        )
        self.dpi_x_slider.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=8)
        self.dpi_x_lbl = tk.Label(x_row, text=f"{cur_stage['x']}", font=(FONT_FAMILY, 10, "bold"), fg=PALETTE["text"], bg=PALETTE["card"], width=6, anchor="e")
        self.dpi_x_lbl.pack(side=tk.RIGHT)

        # Y Slider
        self.y_row = tk.Frame(c_dpi.body, bg=PALETTE["card"])
        if self.xy_split_var.get():
            self.y_row.pack(fill=tk.X, pady=(2, 4))
        tk.Label(self.y_row, text="Y", font=(FONT_FAMILY, 9, "bold"), fg=PALETTE["text_sec"], bg=PALETTE["card"], width=2, anchor="w").pack(side=tk.LEFT)
        self.dpi_y_slider = AppleSlider(
            self.y_row, from_=100, to=30000, value=cur_stage["y"], step=50,
            accent_color="#5E5CE6", parent_bg=PALETTE["card"],
            on_change=self.on_y_slider_change, on_release=lambda v: self.flush_dpi_apply_now()
        )
        self.dpi_y_slider.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=8)
        self.dpi_y_lbl = tk.Label(self.y_row, text=f"{cur_stage['y']}", font=(FONT_FAMILY, 10, "bold"), fg=PALETTE["text"], bg=PALETTE["card"], width=6, anchor="e")
        self.dpi_y_lbl.pack(side=tk.RIGHT)

        # Быстрые пресеты
        presets_row = tk.Frame(c_dpi.body, bg=PALETTE["card"])
        presets_row.pack(fill=tk.X, pady=(10, 0))
        tk.Label(presets_row, text="Пресеты:", font=(FONT_FAMILY, 8), fg=PALETTE["text_muted"], bg=PALETTE["card"]).pack(side=tk.LEFT, padx=(0, 6))
        for p_val in [400, 800, 1200, 1600, 2400, 3200, 6400]:
            AppleButton(
                presets_row, text=f"{p_val}", variant="secondary", height=26, radius=7, font_size=8, bold=False,
                width=46, parent_bg=PALETTE["card"], command=lambda v=p_val: self.apply_quick_preset_dpi(v)
            ).pack(side=tk.LEFT, padx=2)

        # --- КАРТОЧКА 3: LOD & СОН ---
        c_lod_sleep = RoundedCard(right_col, parent_bg=PALETTE["bg"])
        c_lod_sleep.pack(fill=tk.X, pady=(0, 12))

        self._section_title(c_lod_sleep.body, "Высота отрыва (LOD)", "Дистанция, на которой сенсор отключается от коврика")
        self.lod_var = tk.DoubleVar(value=self.cfg.get("mouse_lod", 1.0))
        self.lod_ctrl = AppleSegmentedControl(
            c_lod_sleep.body,
            options=[(0.7, "0.7 мм · Low"), (1.0, "1.0 мм · Mid"), (2.0, "2.0 мм · High")],
            variable=self.lod_var,
            on_change=lambda v: self.on_lod_changed(),
            height=32, radius=9, parent_bg=PALETTE["card"], track_color=PALETTE["bg"], accent_thumb=True
        )
        self.lod_ctrl.pack(fill=tk.X, pady=(0, 14))

        self._section_title(c_lod_sleep.body, "Тайм-аут сна", "Время бездействия до перехода в режим ожидания")
        self.sleep_var = tk.IntVar(value=self.cfg.get("mouse_sleep_time", 60))
        self.sleep_ctrl = AppleSegmentedControl(
            c_lod_sleep.body,
            options=[(10, "10 с"), (30, "30 с"), (60, "1 м"), (300, "5 м"), (600, "10 м"), (1800, "30 м")],
            variable=self.sleep_var,
            on_change=lambda v: self.on_sleep_changed(),
            height=32, radius=9, font_size=8, parent_bg=PALETTE["card"], track_color=PALETTE["bg"], accent_thumb=True
        )
        self.sleep_ctrl.pack(fill=tk.X)

        # --- КАРТОЧКА 4: АППАРАТНАЯ КОРРЕКЦИЯ ---
        c_sens = RoundedCard(right_col, parent_bg=PALETTE["bg"])
        c_sens.pack(fill=tk.BOTH, expand=True)
        self._section_title(c_sens.body, "Коррекция сенсора")

        self.ripple_var = tk.BooleanVar(value=self.cfg.get("ripple_control", False))
        self._switch_row(
            c_sens.body, "Ripple Control", "Сглаживание микро-джиттера на DPI > 5000",
            self.ripple_var, self.on_ripple_changed, on_color=PALETTE["accent"]
        )

        self.snap_var = tk.BooleanVar(value=self.cfg.get("angle_snap", False))
        self._switch_row(
            c_sens.body, "Angle Snap", "Аппаратная доводка прямых горизонтальных линий",
            self.snap_var, self.on_snap_changed, on_color=PALETTE["accent"]
        )

        tune_box = tk.Frame(c_sens.body, bg=PALETTE["card"])
        tune_box.pack(fill=tk.X, pady=(8, 0))
        tk.Label(tune_box, text="Angle Tune", font=(FONT_FAMILY, 9, "bold"), fg=PALETTE["text"], bg=PALETTE["card"]).pack(anchor="w")
        tk.Label(tune_box, text="Компенсация угла наклона хвата (-30° .. +30°)", font=(FONT_FAMILY, 8), fg=PALETTE["text_sec"], bg=PALETTE["card"]).pack(anchor="w", pady=(1, 6))

        t_row = tk.Frame(tune_box, bg=PALETTE["card"])
        t_row.pack(fill=tk.X)
        self.angle_slider = AppleSlider(
            t_row, from_=-30, to=30, value=self.cfg.get("angle_tune", 0), step=1,
            accent_color=PALETTE["green"], parent_bg=PALETTE["card"],
            on_change=lambda v: self.angle_lbl.config(text=f"{int(round(v))}°"),
            on_release=self.on_angle_tune_release
        )
        self.angle_slider.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 8))

        self.angle_lbl = tk.Label(t_row, text=f"{self.cfg.get('angle_tune', 0)}°", font=(FONT_FAMILY, 10, "bold"), fg=PALETTE["text"], bg=PALETTE["card"], width=4)
        self.angle_lbl.pack(side=tk.LEFT, padx=(0, 8))

        AppleButton(
            t_row, text="Сброс", variant="secondary", height=26, radius=7, font_size=8, bold=False, width=64,
            parent_bg=PALETTE["card"], command=self.reset_angle_tune
        ).pack(side=tk.RIGHT)

    # Handlers Tab 1
    def on_rate_changed(self):
        hz = self.rate_var.get()
        self.cfg["polling_rate"] = hz
        self.auto_apply(f"Частота {hz} Гц", set_mouse_polling_rate, hz)

    def on_xy_split_toggled(self):
        split = self.xy_split_var.get()
        self.cfg["xy_split"] = split
        self.save_and_sync_dpi_stages(f"Раздельный X-Y: {'Вкл' if split else 'Выкл'}")
        self.switch_tab("performance")

    def on_x_slider_change(self, val_num: float):
        val = int(round(float(val_num) / 50.0) * 50)
        val = max(100, min(30000, val))
        self.dpi_x_lbl.config(text=str(val))
        act_idx = self.cfg.get("active_dpi_stage", 0)
        stages = self.cfg.get("dpi_stages", [])
        if act_idx < len(stages):
            stages[act_idx]["x"] = val
            if not self.xy_split_var.get():
                stages[act_idx]["y"] = val
                self.dpi_y_slider.set(val)
                self.dpi_y_lbl.config(text=str(val))
        self.cfg["current_dpi"] = val

        if hasattr(self, "dpi_heading_lbl"):
            self.dpi_heading_lbl.config(text=f"Этап {act_idx + 1} · {val} DPI")
        if act_idx < len(self.stage_val_labels):
            txt = str(val) if not self.xy_split_var.get() else f"{val} / {stages[act_idx].get('y', val)}"
            self.stage_val_labels[act_idx].config(text=txt)

        if self._dpi_apply_timer:
            self.root.after_cancel(self._dpi_apply_timer)
        self._dpi_apply_timer = self.root.after(80, self.flush_dpi_apply_now)

    def on_y_slider_change(self, val_num: float):
        val = int(round(float(val_num) / 50.0) * 50)
        val = max(100, min(30000, val))
        self.dpi_y_lbl.config(text=str(val))
        act_idx = self.cfg.get("active_dpi_stage", 0)
        stages = self.cfg.get("dpi_stages", [])
        if act_idx < len(stages):
            stages[act_idx]["y"] = val
        if act_idx < len(self.stage_val_labels):
            self.stage_val_labels[act_idx].config(text=f"{stages[act_idx].get('x', val)} / {val}")

        if self._dpi_apply_timer:
            self.root.after_cancel(self._dpi_apply_timer)
        self._dpi_apply_timer = self.root.after(80, self.flush_dpi_apply_now)

    def flush_dpi_apply_now(self):
        if self._dpi_apply_timer:
            self.root.after_cancel(self._dpi_apply_timer)
            self._dpi_apply_timer = None
        stages = self.cfg.get("dpi_stages", [])
        act_idx = self.cfg.get("active_dpi_stage", 0)
        split = self.xy_split_var.get()
        cur_val = self.cfg.get("current_dpi", 800)
        self.auto_apply(f"DPI {cur_val}", set_mouse_full_dpi, stages, act_idx, split)

    def _refresh_stage_cards_visual(self, stage_idx: int):
        stages = self.cfg.get("dpi_stages", [])
        for idx, card in enumerate(self.stage_cards):
            is_act = (idx == stage_idx)
            card_bg = PALETTE["accent_tint"] if is_act else PALETTE["surface"]
            card_border = PALETTE["accent"] if is_act else PALETTE["border"]
            card.set_style(bg_color=card_bg, border_color=card_border)

            if idx < len(self.stage_top_rows):
                self.stage_top_rows[idx].config(bg=card_bg)
            if idx < len(self.stage_title_labels):
                self.stage_title_labels[idx].config(bg=card_bg, fg=PALETTE["text"] if is_act else PALETTE["text_sec"])
            if idx < len(self.stage_val_labels):
                self.stage_val_labels[idx].config(bg=card_bg, fg=PALETTE["accent"] if is_act else PALETTE["text"])
            if idx < len(self.stage_dot_labels) and idx < len(stages):
                c_rgb = stages[idx].get("color", [10, 132, 255])
                dot_img = draw_circle_img(10, rgb_to_hex(*c_rgb), bg=card_bg)
                self._img_refs.append(dot_img)
                self.stage_dot_labels[idx].config(image=dot_img, bg=card_bg)

    def select_dpi_stage(self, stage_idx: int):
        stages = self.cfg.get("dpi_stages", [])
        if stage_idx >= len(stages):
            return
        self.cfg["active_dpi_stage"] = stage_idx
        cur_x = stages[stage_idx]["x"]
        cur_y = stages[stage_idx].get("y", cur_x)
        self.cfg["current_dpi"] = cur_x

        self._refresh_stage_cards_visual(stage_idx)

        if hasattr(self, "dpi_heading_lbl"):
            self.dpi_heading_lbl.config(text=f"Этап {stage_idx + 1} · {cur_x} DPI")
        if hasattr(self, "dpi_x_slider"):
            self.dpi_x_slider.set(cur_x)
            self.dpi_x_lbl.config(text=str(cur_x))
        if hasattr(self, "dpi_y_slider"):
            self.dpi_y_slider.set(cur_y)
            self.dpi_y_lbl.config(text=str(cur_y))

        split = self.xy_split_var.get()
        self.auto_apply(f"Этап {stage_idx + 1} ({cur_x} DPI)", set_mouse_full_dpi, stages, stage_idx, split)

    def apply_quick_preset_dpi(self, dpi_val: int):
        act_idx = self.cfg.get("active_dpi_stage", 0)
        stages = self.cfg.get("dpi_stages", [])
        if act_idx < len(stages):
            stages[act_idx]["x"] = dpi_val
            if not self.xy_split_var.get():
                stages[act_idx]["y"] = dpi_val
        self.cfg["current_dpi"] = dpi_val

        if hasattr(self, "dpi_heading_lbl"):
            self.dpi_heading_lbl.config(text=f"Этап {act_idx + 1} · {dpi_val} DPI")
        if hasattr(self, "dpi_x_slider"):
            self.dpi_x_slider.set(dpi_val)
            self.dpi_x_lbl.config(text=str(dpi_val))
        if hasattr(self, "dpi_y_slider") and not self.xy_split_var.get():
            self.dpi_y_slider.set(dpi_val)
            self.dpi_y_lbl.config(text=str(dpi_val))

        if act_idx < len(self.stage_val_labels):
            txt = str(dpi_val) if not self.xy_split_var.get() else f"{dpi_val} / {stages[act_idx].get('y', dpi_val)}"
            self.stage_val_labels[act_idx].config(text=txt)

        split = self.xy_split_var.get()
        self.auto_apply(f"DPI {dpi_val}", set_mouse_full_dpi, stages, act_idx, split)

    def pick_stage_color(self, stage_idx: int):
        stages = self.cfg.get("dpi_stages", [])
        if stage_idx >= len(stages):
            return
        cur_c = stages[stage_idx].get("color", [10, 132, 255])
        chosen = colorchooser.askcolor(rgb_to_hex(*cur_c), title=f"Цвет этапа {stage_idx + 1}")
        if chosen and chosen[0]:
            stages[stage_idx]["color"] = [int(chosen[0][0]), int(chosen[0][1]), int(chosen[0][2])]
            self.save_and_sync_dpi_stages(f"Цвет этапа {stage_idx + 1}")
            self._refresh_stage_cards_visual(self.cfg.get("active_dpi_stage", 0))

    def save_and_sync_dpi_stages(self, desc: str):
        stages = self.cfg.get("dpi_stages", [])
        act_idx = self.cfg.get("active_dpi_stage", 0)
        split = self.cfg.get("xy_split", False)
        self.auto_apply(desc, set_mouse_full_dpi, stages, act_idx, split)

    def on_lod_changed(self):
        lod = self.lod_var.get()
        self.cfg["mouse_lod"] = lod
        self.auto_apply(f"LOD {lod} мм", set_mouse_lod, lod)

    def on_sleep_changed(self):
        sec = self.sleep_var.get()
        self.cfg["mouse_sleep_time"] = sec
        lbl = f"{sec} с" if sec < 60 else f"{sec // 60} мин"
        self.auto_apply(f"Сон {lbl}", set_mouse_sleep_time, sec)

    def on_ripple_changed(self):
        val = self.ripple_var.get()
        self.cfg["ripple_control"] = val
        self.auto_apply(f"Ripple Control: {'Вкл' if val else 'Выкл'}", set_mouse_ripple_control, val)

    def on_snap_changed(self):
        val = self.snap_var.get()
        self.cfg["angle_snap"] = val
        self.auto_apply(f"Angle Snap: {'Вкл' if val else 'Выкл'}", set_mouse_angle_snap, val)

    def reset_angle_tune(self):
        self.angle_slider.set(0)
        self.angle_lbl.config(text="0°")
        self.cfg["angle_tune"] = 0
        self.auto_apply("Angle Tune: 0°", set_mouse_angle_tune, 0)

    def on_angle_tune_release(self, val_num: float):
        angle = int(round(val_num))
        self.angle_lbl.config(text=f"{angle}°")
        self.cfg["angle_tune"] = angle
        self.auto_apply(f"Angle Tune: {angle}°", set_mouse_angle_tune, angle)

    # =========================================================================
    # TAB 2: СЕНСОР И КНОПКИ
    # =========================================================================
    def render_customize_tab(self):
        panes = tk.Frame(self.container, bg=PALETTE["bg"])
        panes.pack(fill=tk.BOTH, expand=True)

        left_col = tk.Frame(panes, bg=PALETTE["bg"])
        left_col.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 8))

        right_col = tk.Frame(panes, bg=PALETTE["bg"])
        right_col.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=(8, 0))

        # --- КАРТОЧКА 1: РЕЖИМЫ КОНТРОЛЛЕРА ---
        c_modes = RoundedCard(left_col, parent_bg=PALETTE["bg"])
        c_modes.pack(fill=tk.X, pady=(0, 12))
        self._section_title(c_modes.body, "Режимы производительности", "Аппаратные профили Nordic и PixArt 3950")

        self.hyp_var = tk.BooleanVar(value=self.cfg.get("hyper_mode", False))
        self._switch_row(
            c_modes.body, "Competition Mode", "Максимальный отклик радиоканала без энергосбережения",
            self.hyp_var, self.on_hyper_toggled, on_color=PALETTE["green"]
        )

        self.tr_var = tk.BooleanVar(value=self.cfg.get("tracking_20k", False))
        self._switch_row(
            c_modes.body, "Режим 20K FPS", "Повышенная частота сканирования матрицы сенсора",
            self.tr_var, self.on_20k_toggled, on_color=PALETTE["accent"]
        )

        self.ms_var = tk.BooleanVar(value=self.cfg.get("motion_sync", True))
        self._switch_row(
            c_modes.body, "Motion Sync", "Аппаратная синхронизация отчетов с USB SOF",
            self.ms_var, self.on_motion_sync_toggled, on_color=PALETTE["accent"], divider=False
        )

        # --- КАРТОЧКА 2: DEBOUNCE TIME ---
        c_deb = RoundedCard(left_col, parent_bg=PALETTE["bg"])
        c_deb.pack(fill=tk.BOTH, expand=True)
        self._section_title(c_deb.body, "Время отклика кнопок (Debounce)", "Защита от двойного нажатия переключателей")

        deb_cur = self.cfg.get("debounce_time", 0)
        self.deb_lbl = tk.Label(c_deb.body, text=f"{deb_cur} мс", font=(FONT_FAMILY, 22, "bold"), fg=PALETTE["text"], bg=PALETTE["card"])
        self.deb_lbl.pack(anchor="w", pady=(2, 12))

        self.deb_var = tk.IntVar(value=deb_cur)
        self.deb_ctrl = AppleSegmentedControl(
            c_deb.body,
            options=[(v, f"{v} мс") for v in [0, 1, 2, 4, 8, 12, 16, 20]],
            variable=self.deb_var,
            on_change=self.apply_debounce,
            height=34, radius=9, font_size=8, parent_bg=PALETTE["card"], track_color=PALETTE["bg"], accent_thumb=True
        )
        self.deb_ctrl.pack(fill=tk.X)

        # --- КАРТОЧКА 3: ЦВЕТ СВЕТОДИОДА ---
        c_led = RoundedCard(right_col, parent_bg=PALETTE["bg"])
        c_led.pack(fill=tk.X, pady=(0, 12))
        self._section_title(c_led.body, "Индикатор на корпусе", "Цвет светодиода состояния мыши")

        cur_c = tuple(self.cfg.get("led_color", [48, 209, 88]))
        led_row = tk.Frame(c_led.body, bg=PALETTE["card"])
        led_row.pack(fill=tk.X, pady=(0, 12))

        self._led_dot_img = draw_circle_img(26, rgb_to_hex(*cur_c), outline=PALETTE["border_light"], bg=PALETTE["card"])
        self.led_swatch = tk.Label(led_row, image=self._led_dot_img, bg=PALETTE["card"], bd=0)
        self.led_swatch.pack(side=tk.LEFT, padx=(0, 12))

        AppleButton(
            led_row, text="Выбрать оттенок...", variant="secondary", height=30, radius=8, font_size=9, bold=False, width=155,
            parent_bg=PALETTE["card"], command=self.on_pick_custom_led
        ).pack(side=tk.LEFT)

        presets_box = tk.Frame(c_led.body, bg=PALETTE["card"])
        presets_box.pack(fill=tk.X)
        presets = [
            ("Зеленый", 48, 209, 88),
            ("Синий", 10, 132, 255),
            ("Индиго", 94, 92, 230),
            ("Красный", 255, 69, 58),
            ("Янтарь", 255, 159, 10),
            ("Белый", 245, 245, 247),
        ]
        for name, r, g, b in presets:
            chip = tk.Frame(presets_box, bg=PALETTE["card"], cursor="hand2")
            chip.pack(side=tk.LEFT, expand=True)
            c_img = draw_circle_img(16, rgb_to_hex(r, g, b), outline=PALETTE["border_light"], bg=PALETTE["card"])
            self._img_refs.append(c_img)
            dot = tk.Label(chip, image=c_img, bg=PALETTE["card"], bd=0, cursor="hand2")
            dot.pack()
            lbl = tk.Label(chip, text=name, font=(FONT_FAMILY, 7), fg=PALETTE["text_sec"], bg=PALETTE["card"], cursor="hand2")
            lbl.pack(pady=(2, 0))
            for w in (chip, dot, lbl):
                w.bind("<Button-1>", lambda e, vr=r, vg=g, vb=b: self.apply_led_preset(vr, vg, vb))

        # --- КАРТОЧКА 4: НИЖНЯЯ КНОПКА И СБРОС ---
        c_btns = RoundedCard(right_col, parent_bg=PALETTE["bg"])
        c_btns.pack(fill=tk.BOTH, expand=True)
        self._section_title(c_btns.body, "Нижняя кнопка мыши", "Действие физического переключателя на основании")

        cur_bb = self.cfg.get("bottom_button", "competition")
        self.bb_var = tk.StringVar(value=cur_bb)
        self.bb_rows = {}

        bb_options = [
            ("competition", "Competition Mode", "Режим киберспорта (по умолчанию)"),
            ("dpi_loop", "DPI Loop", "Циклическое переключение этапов DPI"),
            ("polling_rate", "Polling Rate", "Переключение частоты 1000–8000 Гц"),
            ("lod", "LOD", "Переключение высоты отрыва 1.0 / 2.0 мм"),
        ]

        for val, title, desc in bb_options:
            is_sel = (val == cur_bb)
            r_bg = PALETTE["accent_tint"] if is_sel else PALETTE["surface"]
            r_brd = PALETTE["accent"] if is_sel else PALETTE["border"]
            opt_card = RoundedCard(
                c_btns.body, radius=9, bg_color=r_bg, border_color=r_brd,
                parent_bg=PALETTE["card"], padx=12, pady=7, height=34
            )
            opt_card.pack(fill=tk.X, pady=3)
            opt_card.configure(cursor="hand2")

            dot_c = PALETTE["accent"] if is_sel else PALETTE["text_muted"]
            d_img = draw_circle_img(9, dot_c, bg=r_bg)
            self._img_refs.append(d_img)
            d_lbl = tk.Label(opt_card.body, image=d_img, bg=r_bg, bd=0, cursor="hand2")
            d_lbl.pack(side=tk.LEFT, padx=(0, 8))

            t_lbl = tk.Label(opt_card.body, text=title, font=(FONT_FAMILY, 9, "bold"), fg=PALETTE["text"], bg=r_bg, cursor="hand2")
            t_lbl.pack(side=tk.LEFT)

            s_lbl = tk.Label(opt_card.body, text=f"· {desc}", font=(FONT_FAMILY, 8), fg=PALETTE["text_sec"], bg=r_bg, cursor="hand2")
            s_lbl.pack(side=tk.LEFT, padx=(6, 0))

            self.bb_rows[val] = (opt_card, d_lbl, t_lbl, s_lbl)
            for w in (opt_card, opt_card.body, d_lbl, t_lbl, s_lbl):
                w.bind("<Button-1>", lambda e, v=val: self._select_bottom_button(v))

        reset_wrap = tk.Frame(c_btns.body, bg=PALETTE["card"])
        reset_wrap.pack(fill=tk.X, pady=(12, 0))
        AppleButton(
            reset_wrap, text="Заводской сброс мыши", variant="danger", height=34, radius=9,
            parent_bg=PALETTE["card"], command=self.on_factory_reset_click
        ).pack(fill=tk.X)

    # Handlers Tab 2
    def _select_bottom_button(self, new_val: str):
        self.bb_var.set(new_val)
        for val, (opt_card, d_lbl, t_lbl, s_lbl) in self.bb_rows.items():
            is_sel = (val == new_val)
            r_bg = PALETTE["accent_tint"] if is_sel else PALETTE["surface"]
            r_brd = PALETTE["accent"] if is_sel else PALETTE["border"]
            opt_card.set_style(bg_color=r_bg, border_color=r_brd)
            d_img = draw_circle_img(9, PALETTE["accent"] if is_sel else PALETTE["text_muted"], bg=r_bg)
            self._img_refs.append(d_img)
            d_lbl.config(image=d_img, bg=r_bg)
            t_lbl.config(bg=r_bg)
            s_lbl.config(bg=r_bg)
        self.on_bottom_button_changed()

    def on_bottom_button_changed(self):
        new_val = self.bb_var.get()
        self.cfg["bottom_button"] = new_val
        name = BOTTOM_BUTTON_MODES.get(new_val, {}).get("name", new_val)
        self.auto_apply(f"Нижняя кнопка: {name}", set_mouse_bottom_button, new_val)

    def on_hyper_toggled(self):
        v = self.hyp_var.get()
        self.cfg["hyper_mode"] = v
        self.auto_apply(f"Competition Mode: {'Вкл' if v else 'Выкл'}", set_mouse_hyper_mode, v)

    def on_20k_toggled(self):
        v = self.tr_var.get()
        self.cfg["tracking_20k"] = v
        self.auto_apply(f"20K FPS: {'Вкл' if v else 'Выкл'}", set_mouse_tracking_mode, v)

    def on_motion_sync_toggled(self):
        v = self.ms_var.get()
        self.cfg["motion_sync"] = v
        self.auto_apply(f"Motion Sync: {'Вкл' if v else 'Выкл'}", set_mouse_motion_sync, v)

    def apply_debounce(self, ms: int):
        self.cfg["debounce_time"] = ms
        if hasattr(self, "deb_lbl") and self.deb_lbl.winfo_exists():
            self.deb_lbl.config(text=f"{ms} мс")
        self.auto_apply(f"Debounce: {ms} мс", set_mouse_debounce, ms)

    def on_pick_custom_led(self):
        cur_c = tuple(self.cfg.get("led_color", [48, 209, 88]))
        chosen = colorchooser.askcolor(rgb_to_hex(*cur_c), title="Цвет светодиода мыши")
        if chosen and chosen[0]:
            r, g, b = int(chosen[0][0]), int(chosen[0][1]), int(chosen[0][2])
            self.apply_led_preset(r, g, b)

    def apply_led_preset(self, r: int, g: int, b: int):
        self.cfg["led_color"] = [r, g, b]
        self._led_dot_img = draw_circle_img(26, rgb_to_hex(r, g, b), outline=PALETTE["border_light"], bg=PALETTE["card"])
        if hasattr(self, "led_swatch") and self.led_swatch.winfo_exists():
            self.led_swatch.config(image=self._led_dot_img)
        self.auto_apply(f"Цвет LED ({r},{g},{b})", set_mouse_led_color, r, g, b)

    def on_factory_reset_click(self):
        if messagebox.askyesno("Сброс настроек", "Выполнить аппаратный сброс мыши LAMZU Maya X к заводским параметрам?"):
            self.auto_apply("Заводской сброс", factory_reset_mouse)
            self.root.after(1500, self.reload_all_tabs)

    # =========================================================================
    # TAB 3: ТЕСТЕР И СИСТЕМА
    # =========================================================================
    def render_tools_tab(self):
        panes = tk.Frame(self.container, bg=PALETTE["bg"])
        panes.pack(fill=tk.BOTH, expand=True)

        left_col = tk.Frame(panes, bg=PALETTE["bg"])
        left_col.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 8))

        right_col = tk.Frame(panes, bg=PALETTE["bg"])
        right_col.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=(8, 0))

        # --- КАРТОЧКА 1: POLLING RATE TESTER ---
        c_test = RoundedCard(left_col, parent_bg=PALETTE["bg"])
        c_test.pack(fill=tk.BOTH, expand=True)
        self._section_title(c_test.body, "Тестер частоты опроса", "Двигайте курсор внутри поля для замера реальной герцовки")

        stats_row = tk.Frame(c_test.body, bg=PALETTE["card"])
        stats_row.pack(fill=tk.X, pady=(0, 10))

        def _metric_box(title: str, val_color: str):
            box = RoundedCard(stats_row, radius=10, bg_color=PALETTE["surface"], border_color=PALETTE["border"], parent_bg=PALETTE["card"], padx=10, pady=8, height=58)
            box.pack(side=tk.LEFT, expand=True, fill=tk.X, padx=3)
            tk.Label(box.body, text=title, font=(FONT_FAMILY, 7, "bold"), fg=PALETTE["text_muted"], bg=PALETTE["surface"]).pack()
            lbl = tk.Label(box.body, text="0 Гц", font=(FONT_FAMILY, 15, "bold"), fg=val_color, bg=PALETTE["surface"])
            lbl.pack()
            return lbl

        self.lbl_live_hz = _metric_box("ТЕКУЩАЯ", PALETTE["green"])
        self.lbl_peak_hz = _metric_box("ПИКОВАЯ", PALETTE["accent"])
        self.lbl_avg_hz = _metric_box("СРЕДНЯЯ", PALETTE["text"])

        self.test_canvas = tk.Canvas(
            c_test.body, bg=PALETTE["bg"], highlightbackground=PALETTE["border"], highlightthickness=1, height=200
        )
        self.test_canvas.pack(fill=tk.BOTH, expand=True, pady=(0, 10))
        self.test_canvas.create_text(
            220, 100,
            text="Двигайте мышь здесь для измерения",
            fill=PALETTE["text_muted"],
            font=(FONT_FAMILY, 10),
            tags="hint",
        )
        self.test_canvas.bind("<Motion>", self.on_tester_mouse_move)

        AppleButton(
            c_test.body, text="Сбросить показатели", variant="secondary", height=30, radius=8, font_size=8, bold=False, width=150,
            parent_bg=PALETTE["card"], command=self.reset_tester
        ).pack(anchor="e")

        # --- КАРТОЧКА 2: АВТОНОМНОСТЬ ---
        c_bat = RoundedCard(right_col, parent_bg=PALETTE["bg"])
        c_bat.pack(fill=tk.X, pady=(0, 12))
        self._section_title(c_bat.body, "Оценка автономности", "Ориентировочное время работы от полного заряда")

        estimates = [
            ("1000 Гц (Стандарт)", "50–70 часов"),
            ("2000 Гц", "28–35 часов"),
            ("4000 Гц", "16–20 часов"),
            ("8000 Гц (Максимум)", "8–10 часов"),
        ]
        for idx, (mode_title, est_val) in enumerate(estimates):
            row = tk.Frame(c_bat.body, bg=PALETTE["card"], pady=4)
            row.pack(fill=tk.X)
            tk.Label(row, text=mode_title, font=(FONT_FAMILY, 9), fg=PALETTE["text_sec"], bg=PALETTE["card"]).pack(side=tk.LEFT)
            tk.Label(row, text=est_val, font=(FONT_FAMILY, 9, "bold"), fg=PALETTE["text"], bg=PALETTE["card"]).pack(side=tk.RIGHT)
            if idx < len(estimates) - 1:
                tk.Frame(c_bat.body, bg=PALETTE["border"], height=1).pack(fill=tk.X, pady=2)

        # --- КАРТОЧКА 3: СИСТЕМА И ОПТИМИЗАЦИЯ ---
        c_opt = RoundedCard(right_col, parent_bg=PALETTE["bg"])
        c_opt.pack(fill=tk.BOTH, expand=True)
        self._section_title(c_opt.body, "Система и игры", "Поведение фонового мониторинга")

        self.pause_game_var = tk.BooleanVar(value=self.cfg.get("pause_in_game", True))
        self._switch_row(
            c_opt.body, "Пауза опроса в играх", "Исключает любую нагрузку при запуске полноэкранных игр",
            self.pause_game_var, self.on_pause_game_toggled, on_color=PALETTE["green"]
        )

        self.notif_var = tk.BooleanVar(value=self.cfg.get("notify_on_switch", True))
        self._switch_row(
            c_opt.body, "Системные уведомления", "Показывать тост Windows при переключении кнопкой на мыши",
            self.notif_var, self.on_notif_toggled, on_color=PALETTE["accent"], divider=False
        )

    def on_tester_mouse_move(self, event):
        now = time.perf_counter()
        if self.last_mouse_time is not None:
            dt = now - self.last_mouse_time
            if 0.00005 < dt < 0.1:
                hz = int(round(1.0 / dt))
                self.hz_history.append(hz)
                if len(self.hz_history) > 40:
                    self.hz_history.pop(0)
                self.live_hz = hz
                if hz > self.peak_hz and hz < 12000:
                    self.peak_hz = hz
                self.avg_hz = int(sum(self.hz_history) / len(self.hz_history))

                self.lbl_live_hz.config(text=f"{self.live_hz} Гц")
                self.lbl_peak_hz.config(text=f"{self.peak_hz} Гц")
                self.lbl_avg_hz.config(text=f"{self.avg_hz} Гц")

                self.test_canvas.create_oval(
                    event.x - 3, event.y - 3, event.x + 3, event.y + 3,
                    fill=PALETTE["accent"], outline="",
                )
                items = self.test_canvas.find_all()
                if len(items) > 55:
                    for it in items:
                        if "hint" not in self.test_canvas.gettags(it):
                            self.test_canvas.delete(it)
                            break
        self.last_mouse_time = now

    def reset_tester(self):
        self.hz_history.clear()
        self.peak_hz = 0
        self.avg_hz = 0
        self.live_hz = 0
        self.lbl_live_hz.config(text="0 Гц")
        self.lbl_peak_hz.config(text="0 Гц")
        self.lbl_avg_hz.config(text="0 Гц")
        self.test_canvas.delete("all")
        self.test_canvas.create_text(
            220, 100,
            text="Двигайте мышь здесь для измерения",
            fill=PALETTE["text_muted"],
            font=(FONT_FAMILY, 10),
            tags="hint",
        )

    def on_pause_game_toggled(self):
        v = self.pause_game_var.get()
        self.cfg["pause_in_game"] = v
        self.auto_apply("Пауза опроса в играх", lambda x: None, v)

    def on_notif_toggled(self):
        v = self.notif_var.get()
        self.cfg["notify_on_switch"] = v
        self.auto_apply("Уведомления Windows", lambda x: None, v)

    # =========================================================================
    # TAB 4: ПОДДЕРЖКА
    # =========================================================================
    def render_support_tab(self):
        wrap = tk.Frame(self.container, bg=PALETTE["bg"])
        wrap.pack(fill=tk.BOTH, expand=True)

        card_box = RoundedCard(wrap, radius=16, parent_bg=PALETTE["bg"], padx=26, pady=24)
        card_box.pack(fill=tk.X, pady=(8, 10))

        tk.Label(card_box.body, text="Поддержка проекта", font=(FONT_FAMILY, 15, "bold"), fg=PALETTE["text"], bg=PALETTE["card"]).pack(anchor="w")
        tk.Label(
            card_box.body,
            text="Если LAMZU Control Studio помогает вам в повседневной работе и играх, вы можете поддержать разработку:",
            font=(FONT_FAMILY, 9), fg=PALETTE["text_sec"], bg=PALETTE["card"]
        ).pack(anchor="w", pady=(4, 16))

        bank_card = RoundedCard(
            card_box.body, radius=14, bg_color=PALETTE["surface"], border_color=PALETTE["border_light"],
            parent_bg=PALETTE["card"], padx=22, pady=18
        )
        bank_card.pack(fill=tk.X, pady=(0, 18))

        c_head = tk.Frame(bank_card.body, bg=PALETTE["surface"])
        c_head.pack(fill=tk.X)
        tk.Label(c_head, text="Яндекс Банк · СБП", font=(FONT_FAMILY, 9, "bold"), fg=PALETTE["accent"], bg=PALETTE["surface"]).pack(side=tk.LEFT)
        tk.Label(c_head, text="Перевод без комиссии", font=(FONT_FAMILY, 8), fg=PALETTE["text_muted"], bg=PALETTE["surface"]).pack(side=tk.RIGHT)

        tk.Label(
            bank_card.body,
            text=format_card_number(CARD_NUMBER),
            font=("Consolas", 19, "bold"),
            fg=PALETTE["text"],
            bg=PALETTE["surface"],
            pady=12,
        ).pack(anchor="w")

        tk.Label(
            bank_card.body,
            text=f"Получатель: {CARD_HOLDER}",
            font=(FONT_FAMILY, 9),
            fg=PALETTE["text_sec"],
            bg=PALETTE["surface"],
        ).pack(anchor="w")

        btn_row = tk.Frame(card_box.body, bg=PALETTE["card"])
        btn_row.pack(fill=tk.X)

        def copy_card():
            clean = "".join(c for c in CARD_NUMBER if c.isdigit())
            self.root.clipboard_clear()
            self.root.clipboard_append(clean)
            c_btn.config_button(text="Номер скопирован", variant="success")
            self.root.after(2400, lambda: c_btn.config_button(text="Скопировать номер карты", variant="primary") if c_btn.winfo_exists() else None)

        c_btn = AppleButton(
            btn_row, text="Скопировать номер карты", variant="primary", height=36, width=220,
            parent_bg=PALETTE["card"], command=copy_card
        )
        c_btn.pack(side=tk.LEFT, padx=(0, 10))

        AppleButton(
            btn_row, text="Открыть GitHub", variant="secondary", height=36, width=155, bold=False,
            parent_bg=PALETTE["card"], command=lambda: webbrowser.open(GITHUB_URL)
        ).pack(side=tk.LEFT)

    # =========================================================================
    # FOOTER
    # =========================================================================
    def create_footer(self):
        footer = tk.Frame(self.root, bg=PALETTE["bg"], padx=24, pady=12)
        footer.pack(fill=tk.X, side=tk.BOTTOM)

        left = tk.Frame(footer, bg=PALETTE["bg"])
        left.pack(side=tk.LEFT)

        self._dongle_dot = draw_circle_img(8, PALETTE["green"], bg=PALETTE["bg"])
        tk.Label(left, image=self._dongle_dot, bg=PALETTE["bg"], bd=0).pack(side=tk.LEFT, padx=(0, 6))
        tk.Label(left, text="8K Dongle", font=(FONT_FAMILY, 8, "bold"), fg=PALETTE["text_sec"], bg=PALETTE["bg"]).pack(side=tk.LEFT, padx=(0, 14))

        self.toast_lbl = tk.Label(
            left,
            text="Изменения применяются автоматически",
            font=(FONT_FAMILY, 9),
            fg=PALETTE["text_muted"],
            bg=PALETTE["bg"],
        )
        self.toast_lbl.pack(side=tk.LEFT)

        AppleButton(
            footer, text="Готово", variant="primary", height=32, radius=9, width=104,
            parent_bg=PALETTE["bg"], command=self.root.destroy
        ).pack(side=tk.RIGHT)

    def periodic_sync(self):
        if not self.root.winfo_exists():
            return
        self.update_header_battery()
        self.root.after(3000, self.periodic_sync)

    def on_hardware_event(self, event_type: str, val: Any):
        """Обрабатывает аппаратные события, приходящие от HID прерываний мыши."""
        try:
            if event_type == "dpi":
                stage_idx, dpi_x, dpi_y = val
                self.cfg["active_dpi_stage"] = stage_idx
                self.cfg["current_dpi"] = dpi_x
                if self.active_tab == "performance":
                    self._refresh_stage_cards_visual(stage_idx)
                    if hasattr(self, "dpi_heading_lbl") and self.dpi_heading_lbl.winfo_exists():
                        self.dpi_heading_lbl.config(text=f"Этап {stage_idx + 1} · {dpi_x} DPI")
                    if hasattr(self, "dpi_x_slider") and self.dpi_x_slider.winfo_exists():
                        self.dpi_x_slider.set(dpi_x)
                        self.dpi_x_lbl.config(text=str(dpi_x))
                    if hasattr(self, "dpi_y_slider") and self.dpi_y_slider.winfo_exists():
                        self.dpi_y_slider.set(dpi_y)
                        self.dpi_y_lbl.config(text=str(dpi_y))

            elif event_type == "rate":
                self.cfg["polling_rate"] = val
                if hasattr(self, "rate_var"):
                    self.rate_var.set(val)

            elif event_type == "lod":
                self.cfg["mouse_lod"] = val
                if hasattr(self, "lod_var"):
                    self.lod_var.set(val)

            elif event_type == "mode":
                hs, tr = val
                self.cfg["hyper_mode"] = hs
                self.cfg["tracking_20k"] = tr
                if hasattr(self, "hyp_var"):
                    self.hyp_var.set(hs)
                if hasattr(self, "tr_var"):
                    self.tr_var.set(tr)

            elif event_type == "bottom_button":
                self.cfg["bottom_button"] = val
                if self.active_tab == "customize" and self.bb_rows:
                    self._select_bottom_button(val)

            elif event_type == "battery":
                bat_data = val
                bat = bat_data.get("battery")
                online = bat_data.get("online", True)
                charging = bat_data.get("charging", False)
                if online and bat is not None:
                    st_str = "Зарядка" if charging else "Разряжается"
                    dot_col = PALETTE["green"] if bat > 25 else PALETTE["red"]
                    self._set_battery_ui(f"{bat}% · {st_str}", dot_col, PALETTE["text"])
                elif bat is not None:
                    self._set_battery_ui(f"{bat}% · Ожидание", PALETTE["text_muted"], PALETTE["text_sec"])

            if event_type != "battery":
                self.show_toast(f"Синхронизировано с мыши ({event_type})")
        except Exception as e:
            print(f"Error updating UI on hardware event: {e}")


def show_settings_dialog(on_change_callback: Optional[Callable[[str, Any], None]] = None):
    global _current_gui_instance
    root = tk.Tk()
    app = LamzuControlSuiteGUI(root, on_change_callback)
    _current_gui_instance = app
    try:
        root.mainloop()
    finally:
        _current_gui_instance = None


if __name__ == "__main__":
    show_settings_dialog()
