
import customtkinter as ctk
import tkinter.font as tkfont
import ctypes
from ctypes import wintypes

from ctkfontawesome import icon_to_ctkimage

mic_icon = icon_to_ctkimage(
    "microphone",
    fill="#FFFFFF",
    scale_to_width=16,
)

mic_muted_icon = icon_to_ctkimage(
    "microphone-slash",
    fill="#FFFFFF",
    scale_to_width=26,
)

activation_wait_icon = icon_to_ctkimage(
    "ear-listen",
    fill="#FFFFFF",
    scale_to_width=20,
)

command_mode_icon = icon_to_ctkimage(
    "terminal",
    fill="#FFFFFF",
    scale_to_width=20,
)

settings_icon = icon_to_ctkimage(
    "gear",
    fill="#FFFFFF",
    scale_to_width=20,
)

close_icon = icon_to_ctkimage(
    "xmark",
    fill="#FFFFFF",
    scale_to_width=16,
)

class OverlayToolbar(ctk.CTkToplevel):

    STATUS_CONFIG = {
        "Зупинено": "#9CA3AF",
        "Ініціалізація...": "#60A5FA",
        "Очікую на ключову фразу": "#FFBF00",
        "Слухаю": "#4ADE80",
        "Обробляю": "#60A5FA",
        "Говорю": "#C084FC",
        "Зупиняюсь...": "#FBBF24",
        "Помилка": "#F87171",
    }

    def __init__(
        self,
        master,
        on_microphone=None,
        on_manual_command=None,
    ):
        super().__init__(master)

        self.withdraw()

        self.on_microphone = on_microphone
        self.on_manual_command = on_manual_command
        self.on_visibility_change = None
        self.mic_enabled = True

        self.overrideredirect(True)
        self.attributes("-topmost", True)

        # Main rounded container
        self.container = ctk.CTkFrame(
            self,
            corner_radius=12,
            fg_color="#1E1E1E",
            border_width=1,
            border_color="#444444",
        )
        self.container.pack(
            fill="both",
            expand=True,
            padx=3,
            pady=3,
        )

        self.row = ctk.CTkFrame(
            self.container,
            fg_color="transparent",
        )
        self.row.pack(
            fill="both",
            expand=True,
            padx=5,
            pady=5,
        )

        self.bind("<Configure>", self._on_toolbar_configure)

        # Drag handle
        self.drag_area = ctk.CTkLabel(
            self.row,
            text="⠿",
            font=("Arial", 20),
            text_color="#888888",
            width=25,
            cursor="fleur",
        )
        self.drag_area.pack(side="left", padx=(0, 3))

        # Status indicator
        self.status_frame = ctk.CTkFrame(
            self.row,
            fg_color="transparent",
        )
        self.status_frame.pack(
            side="left",
            padx=(0, 8),
        )

        self.status_dot = ctk.CTkLabel(
            self.status_frame,
            text="●",
            font=ctk.CTkFont(size=16),
            text_color=self.STATUS_CONFIG["Очікую на ключову фразу"],
        )
        self.status_dot.pack(
            side="left",
            padx=5,
        )

        # Fixed-size microphone container
        self.mic_container = ctk.CTkFrame(
            self.row,
            width=40,
            height=40,
            fg_color="transparent",
        )
        self.mic_container.pack(side="left")
        self.mic_container.pack_propagate(False)

        # Microphone button
        self.mic_button = ctk.CTkButton(
            self.mic_container,
            text="",
            image=mic_icon,
            width=40,
            height=40,
            corner_radius=8,
            fg_color="transparent",
            hover_color="#4B5563",
            cursor="hand2",
            command=self.on_microphone,
        )
        self.mic_button.place(
            relwidth=1,
            relheight=1,
        )

        # Mode button
        self.activation_button = ctk.CTkButton(
            self.row,
            text="",
            image=activation_wait_icon,
            width=40,
            height=40,
            corner_radius=8,
            fg_color="transparent",
            hover_color="#4B5563",
            cursor="hand2",
            command=self.on_manual_command,
        )
        self.activation_button.pack(side="left")

        # Settings button
        self.settings_button = ctk.CTkButton(
            self.row,
            text="",
            image=settings_icon,
            width=40,
            height=40,
            corner_radius=8,
            fg_color="transparent",
            hover_color="#4B5563",
            cursor="hand2",
            command=self.open_settings,
        )
        self.settings_button.pack(side="left")

        # Close button
        self.close_button = ctk.CTkButton(
            self.row,
            text="",
            image=close_icon,
            width=40,
            height=40,
            corner_radius=8,
            fg_color="transparent",
            hover_color="#AA3333",
            command=self.hide,
        )
        self.close_button.pack(
            side="left",
            padx=(0, 5),
        )

        # Dragging
        self.drag_area.bind(
            "<Button-1>",
            self.start_drag,
        )
        self.drag_area.bind(
            "<B1-Motion>",
            self.drag_window,
        )

        # Microphone level
        self.mic_level = 0.0

        self.mic_level_bar = ctk.CTkProgressBar(
            self.mic_button,
            height=3,
            corner_radius=2,
            progress_color="#22C55E",
        )
        self.mic_level_bar.set(0)

        self.mic_level_bar.place(
            relx=0.5,
            rely=1.0,
            relwidth=0.65,
            anchor="s",
            y=-5,
        )        

        # Calculate window size based on content
        self.update_idletasks()

        width = self.winfo_reqwidth()
        height = self.winfo_reqheight()

        self.geometry(f"{width}x{height}+300+200")

        # Apply no-activate whenever the window is mapped
        self.bind(
            "<Map>",
            lambda event: self.after_idle(self.set_no_activate),
            add="+",
        )

        # Recognized text popup
        self.text_popup = ctk.CTkToplevel(self)
        self.text_popup.overrideredirect(True)
        self.text_popup.attributes("-topmost", True)
        self.text_popup.withdraw()

        self.text_popup_frame = ctk.CTkFrame(
            self.text_popup,
            corner_radius=8,
            fg_color="#1E1E1E",
            border_width=1,
            border_color="#444444",
        )
        self.text_popup_frame.pack(fill="both", expand=True)

        self.recognized_text_label = ctk.CTkLabel(
            self.text_popup_frame,
            text="",
            font=("Arial", 12),
            text_color="#FFFFFF",
            anchor="w",
            justify="left",
            wraplength=350,
        )
        self.recognized_text_label.pack(
            anchor="w",
            padx=12,
            pady=2,
        )

        self.text_popup_after_id = None

        self.after(100, self.set_no_activate)

    # Status
    def set_status(self, status):
        if status not in self.STATUS_CONFIG:
            raise ValueError(f"Unknown status: {status}")

        self.status_dot.configure(
            text_color=self.STATUS_CONFIG[status],
        )

    # Microphone visualization
    def update_mic_level(self, level):
        level = max(0.0, min(1.0, level))
        self.mic_level = level

        self.mic_level_bar.set(level)

        if level < 0.35:
            color = "#22C55E"
        elif level < 0.75:
            color = "#EAB308"
        else:
            color = "#EF4444"

        self.mic_level_bar.configure(
            progress_color=color,
        )

    # Visibility
    def show(self):
        self.deiconify()
        self.attributes("-topmost", True)

        # Reapply after Windows maps the window
        self.after(50, self.set_no_activate)

        self._report_visibility(True)

    def hide(self):
        self._hide_text_popup()
        self.withdraw()

        self._report_visibility(False)

    def _report_visibility(self, visible):
        if self.on_visibility_change is not None:
            self.on_visibility_change(visible)

    # Dragging
    def start_drag(self, event):
        self.x = event.x_root - self.winfo_x()
        self.y = event.y_root - self.winfo_y()

    def drag_window(self, event):
        x = event.x_root - self.x
        y = event.y_root - self.y

        self.geometry(f"+{x}+{y}")

    # Windows no-activate
    def set_no_activate(self):
        if not self.winfo_exists():
            return

        user32 = ctypes.windll.user32

        GWL_EXSTYLE = -20
        WS_EX_NOACTIVATE = 0x08000000

        SWP_NOSIZE = 0x0001
        SWP_NOMOVE = 0x0002
        SWP_NOZORDER = 0x0004
        SWP_NOACTIVATE = 0x0010
        SWP_FRAMECHANGED = 0x0020

        GA_ROOT = 2

        hwnd = user32.GetAncestor(
            self.winfo_id(),
            GA_ROOT,
        )

        if not hwnd:
            return

        # Use pointer-sized APIs on 64-bit Windows
        if ctypes.sizeof(ctypes.c_void_p) == 8:
            get_style = user32.GetWindowLongPtrW
            set_style = user32.SetWindowLongPtrW
        else:
            get_style = user32.GetWindowLongW
            set_style = user32.SetWindowLongW

        get_style.argtypes = [
            wintypes.HWND,
            ctypes.c_int,
        ]
        get_style.restype = ctypes.c_ssize_t

        set_style.argtypes = [
            wintypes.HWND,
            ctypes.c_int,
            ctypes.c_ssize_t,
        ]
        set_style.restype = ctypes.c_ssize_t

        style = get_style(hwnd, GWL_EXSTYLE)

        if not style & WS_EX_NOACTIVATE:
            set_style(
                hwnd,
                GWL_EXSTYLE,
                style | WS_EX_NOACTIVATE,
            )

        # Refresh native window styles without activating it
        user32.SetWindowPos(
            hwnd,
            None,
            0, 0, 0, 0,
            SWP_NOSIZE
            | SWP_NOMOVE
            | SWP_NOZORDER
            | SWP_NOACTIVATE
            | SWP_FRAMECHANGED,
        )

    def open_settings(self):
        app = self.master

        app.restore_window()
        app.tabview.set("Налаштування")

    def set_microphone_state(self, enabled):
        self.mic_enabled = enabled

        icon = mic_icon if enabled else mic_muted_icon
        self.mic_button.configure(image=icon)

        if enabled:
            self.mic_level_bar.place(
                relx=0.5,
                rely=1.0,
                relwidth=0.65,
                anchor="s",
                y=-5,
            )
        else:
            self.mic_level_bar.place_forget()
            self.mic_level_bar.set(0)

    def set_command_mode(self, enabled):
        self.activation_button.configure(
            image=command_mode_icon if enabled else activation_wait_icon
        )

    def set_recognized_text(self, text):
        self._hide_text_popup()

        # Subtitles are shown only together with the toolbar
        if not text or not self.winfo_viewable():
            return

        self.update_idletasks()

        max_width = self.winfo_width() - 12

        text_font = tkfont.Font(
            font=self.recognized_text_label.cget("font")
        )

        display_text = text

        if text_font.measure(display_text) > max_width:
            while display_text and text_font.measure(display_text + "...") > max_width:
                display_text = display_text[:-1]

            display_text = display_text.rstrip() + "..."

        self.recognized_text_label.configure(
            text=display_text,
            wraplength=self.winfo_width() - 24,
        )

        self.text_popup.deiconify()
        self.text_popup.attributes("-topmost", True)

        self._position_text_popup()

        self.text_popup_after_id = self.after(
            10000,
            self._hide_text_popup,
        )

    def _hide_text_popup(self):
        if self.text_popup_after_id is not None:
            self.after_cancel(self.text_popup_after_id)
            self.text_popup_after_id = None

        self.text_popup.withdraw()

    def _position_text_popup(self):
        if not hasattr(self, "text_popup"):
            return

        if not self.text_popup.winfo_exists():
            return

        if not self.text_popup.winfo_viewable():
            return

        self.text_popup.update_idletasks()

        max_width = self.winfo_width()
        width = min(self.text_popup.winfo_reqwidth(), max_width)
        height = self.text_popup.winfo_reqheight()

        x = self.winfo_rootx()
        y = self.winfo_y() + self.winfo_height() + 5

        self.text_popup.geometry(f"{width}x{height}+{x}+{y}")

    def _on_toolbar_configure(self, event):
        if event.widget is self and hasattr(self, "text_popup"):
            self.after_idle(self._position_text_popup)