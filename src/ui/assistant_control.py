
import customtkinter as ctk
from ctkfontawesome import icon_to_ctkimage

from src.ui.overlay_toolbar import OverlayToolbar

microphone_icon = icon_to_ctkimage(
    "microphone",
    fill="#FFFFFF",
    scale_to_width=12
)

toolbar_icon = icon_to_ctkimage(
    "picture-in-picture",
    fill="#FFFFFF",
    scale_to_width=18,
)

class AssistantControl(ctk.CTkFrame):
    STATUS_CONFIG = {
        "Зупинено": ("#9CA3AF", "Старт", "#16A34A"),
        "Ініціалізація...": ("#60A5FA", "Запуск...", "#374151"),        
        "Очікую на ключову фразу": ("#FFBF00", "Стоп", "#DC2626"),
        "Слухаю": ("#4ADE80", "Стоп", "#DC2626"),
        "Обробляю": ("#60A5FA", "Стоп", "#DC2626"),
        "Говорю": ("#C084FC", "Стоп", "#DC2626"),
        "Зупиняюсь...": ("#FBBF24", "Зупиняюсь...", "#374151"),
        "Помилка": ("#F87171", "Перезавантажити", "#16A34A"),
    }

    BUSY_STATES = {
        "Ініціалізація...",
        "Зупиняюсь...",
    }

    def __init__(
        self,
        master,
        on_start,
        on_stop,
        on_manual_command=None,
        **kwargs,
    ):
        super().__init__(
            master,
            fg_color="#1E1E1E",
            corner_radius=16,
            border_width=1,
            border_color="#4B5563",
            **kwargs,
        )

        self.on_start = on_start
        self.on_stop = on_stop
        self.on_manual_command_callback = on_manual_command
        self.status = "Зупинено"

        self.overlay_toolbar = OverlayToolbar(
            self.winfo_toplevel(),
            on_microphone=self._toggle,
            on_manual_command=self.on_manual_command_callback,
        )
        self.overlay_toolbar.withdraw()

        self.grid_columnconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=0)
        self.grid_columnconfigure(2, weight=0)

        # Left side: title and status stacked vertically.
        info_frame = ctk.CTkFrame(
            self,
            fg_color="transparent",
        )
        info_frame.grid(
            row=0,
            column=0,
            sticky="w",
            padx=(16, 10),
            pady=14,
        )

        title_frame = ctk.CTkFrame(
            info_frame,
            fg_color="transparent",
        )

        title_frame.pack(anchor="w")

        ctk.CTkLabel(
            title_frame,
            text="Jarvis",
            font=ctk.CTkFont(
                family="Arial",
                size=18,
                weight="bold",
            ),
        ).pack(side="left")

        activation_badge = ctk.CTkLabel(
            title_frame,
            image=microphone_icon,
            compound="left",
            text="  Скажи: Хей, Джарвіс* ",
            font=ctk.CTkFont(size=12),
            text_color=("gray35", "gray75"),
            fg_color=("gray90", "gray20"),
            corner_radius=6,
        )

        activation_badge.pack(
            side="left",
            padx=(12, 0),
        )

        status_frame = ctk.CTkFrame(
            info_frame,
            fg_color="transparent",
        )
        status_frame.pack(anchor="w", pady=(3, 0))

        self.status_dot = ctk.CTkLabel(
            status_frame,
            text="●",
            font=ctk.CTkFont(size=12),
        )
        self.status_dot.pack(side="left", padx=(0, 5))

        self.status_label = ctk.CTkLabel(
            status_frame,
            text=self.status,
            font=ctk.CTkFont(size=13),
        )
        self.status_label.pack(side="left")

        # Right side: toolbar + compact Start/Stop button.       

        self.toolbar_button = ctk.CTkButton(
            self,
            text="",
            image=toolbar_icon,
            width=32,
            height=32,
            corner_radius=8,
            fg_color="#374151",
            hover_color="#4B5563",
            command=self.toggle_overlay_toolbar,
        )

        self.toolbar_button.grid(
            row=0,
            column=1,
            padx=5,
            pady=14,
        )

        self.control_button = ctk.CTkButton(
            self,
            text="Старт",
            width=85,
            height=32,
            font=ctk.CTkFont(
                family="Arial",
                size=14,
                weight="bold",
            ),
            command=self._toggle,
        )
        self.control_button.grid(
            row=0,
            column=2,
            sticky="e",
            padx=(5, 16),
            pady=14,
        )

        self.set_status("Зупинено")

    def set_status(self, status):
        if status not in self.STATUS_CONFIG:
            raise ValueError(f"Unknown status: {status}")

        self.status = status
        color, button_text, button_color = (
            self.STATUS_CONFIG[status]
        )

        self.status_dot.configure(text_color=color)
        self.status_label.configure(
            text=status,
            text_color=color,
        )

        busy = status in {"Ініціалізація...", "Зупиняюсь..."}

        self.control_button.configure(
            text=button_text,
            state="disabled" if busy else "normal",
            fg_color=button_color,
            hover_color=(
                button_color if busy else
                "#15803D" if status in {"Зупинено", "Помилка"} else
                "#B91C1C"
            ),
        )

        self.overlay_toolbar.set_microphone_state(
            status not in {"Зупинено", "Зупиняюсь...", "Помилка"}
        )

        self.overlay_toolbar.set_status(status)

    def _toggle(self):
        if self.status in {"Ініціалізація...", "Зупиняюсь..."}:
            return

        if self.status in {"Зупинено", "Помилка"}:
            self.set_status("Ініціалізація...")
            self.on_start()
        else:
            self.set_status("Зупиняюсь...")
            self.on_stop()

    def toggle_overlay_toolbar(self):

        if self.overlay_toolbar.winfo_viewable():
            self.overlay_toolbar.hide()
        else:
            self.overlay_toolbar.show()

    def on_manual_command(self):
        if self.on_manual_command_callback:
            self.on_manual_command_callback()