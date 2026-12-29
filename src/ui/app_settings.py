
import customtkinter as ctk
from ctkfontawesome import icon_to_ctkimage

from CTkMessagebox import CTkMessagebox

from src.init_utils import load_setup
from src.ui.settings_sections import (
    ActivationSection,
    CommandProcessingSection,
    GeneralSection,
    MicrophoneSection,
    SpeechRecognitionSection,
    TTSSection,
)

from copy import deepcopy
from dataclasses import replace
from pathlib import Path

DEFAULT_CONFIG_PATH = Path("config/default.jarvis.config.json")

default_icon = icon_to_ctkimage(
    "history",
    fill="#FFFFFF",
    scale_to_width=15
)

save_icon = icon_to_ctkimage(
    "floppy-disk",
    fill="white",
    scale_to_width=14
)

cancel_icon = icon_to_ctkimage(
    "ban",
    fill="white",
    scale_to_width=13
)

class AppSettings(ctk.CTkFrame):
    def __init__(
        self,
        master,
        on_save=None,
        on_cancel=None,
        get_input_endpoints=None,
        on_mic_level=None,
        on_tts_preview=None,
        **kwargs
    ):
        super().__init__(master, fg_color="transparent", **kwargs)

        self.get_input_endpoints = get_input_endpoints
        self.on_mic_level = on_mic_level
        self.on_tts_preview = on_tts_preview

        self.on_save_callback = on_save
        self.on_cancel_callback = on_cancel

        self.original_config = None
        self.current_config = None

        self.sections = []

        # Main scrollable content
        self.content_frame = ctk.CTkScrollableFrame(
            self,
            orientation="vertical",
            fg_color="transparent",
        )
        self.content_frame.pack(
            side="top",
            fill="both",
            expand=True,
        )

        # Sticky footer
        self.footer = ctk.CTkFrame(
            self,
            fg_color="transparent"
        )
        self.footer.pack(
            side="bottom",
            fill="x",
        )

        self.footer.grid_columnconfigure(0, weight=1)

        self.default_button = ctk.CTkButton(
            self.footer,
            image=default_icon,
            text="За замовчуванням",
            width=145,
            fg_color="transparent",
            border_width=1,
            text_color=("gray10", "gray90"),
            hover_color=("gray80", "gray25"),
            command=self.load_default_settings,
        )
        self.default_button.grid(
            row=0,
            column=1,
            padx=(10, 0),
            pady=12,
        )

        self.cancel_button = ctk.CTkButton(
            self.footer,
            image=cancel_icon,
            text="Скасувати",
            width=110,
            fg_color="transparent",
            border_width=1,
            text_color=("gray10", "gray90"),
            hover_color=("gray80", "gray25"),
            command=self.on_cancel,
        )
        self.cancel_button.grid(
            row=0,
            column=2,
            padx=(10, 10),
            pady=12,
        )

        self.save_button = ctk.CTkButton(
            self.footer,
            image=save_icon,
            text="Зберегти",
            width=120,
            command=self.save_settings,
            state="disabled",
        )
        self.save_button.grid(
            row=0,
            column=3,
            padx=(0, 20),
            pady=12,
        )

    # --------------------------------------------------
    # Public methods
    # --------------------------------------------------

    def show_settings(self, config):
        self.original_config = deepcopy(config)
        self.current_config = deepcopy(config)

        self._build_form()

    def get_config(self):
        return self._collect_config()

    # --------------------------------------------------
    # Form construction
    # --------------------------------------------------

    def _build_form(self):

        for widget in self.content_frame.winfo_children():
            widget.destroy()

        # Header
        ctk.CTkLabel(
            self.content_frame,
            text="НАЛАШТУВАННЯ",
            text_color="gray60",
            font=ctk.CTkFont(size=14),
        ).pack(
            anchor="w",
            padx=20,
            pady=(5, 0),
        )

        parent = self.content_frame
        config = self.current_config
        on_change = self.update_save_button

        self.sections = [
            GeneralSection(parent, config, on_change),
            SpeechRecognitionSection(parent, config, on_change),
            MicrophoneSection(
                parent,
                config,
                on_change,
                get_input_endpoints=self.get_input_endpoints,
                on_mic_level=self.on_mic_level,
            ),
            ActivationSection(parent, config, on_change),
            TTSSection(
                parent,
                config,
                on_change,
                on_preview=self.on_tts_preview,
            ),
            CommandProcessingSection(parent, config, on_change),
        ]

        for section in self.sections:
            section.pack(fill="x")

        self.update_save_button()

    # --------------------------------------------------
    # Value handling
    # --------------------------------------------------

    def _collect_config(self):
        values = {}

        for section in self.sections:
            values.update(section.get_values())

        return replace(deepcopy(self.current_config), **values)

    def load_default_settings(self):

        try:
            default_config = load_setup(DEFAULT_CONFIG_PATH)

            self.current_config = deepcopy(default_config)

            # Rebuild controls using default values
            self._build_form()

            # Update save button state
            self.update_save_button()

        except Exception as exc:
            self.show_error(
                f"Не вдалося завантажити налаштування за замовчуванням:\n{exc}"
            )

    # --------------------------------------------------
    # Validation and save
    # --------------------------------------------------

    def validate_fields(self):
        return all(section.is_valid() for section in self.sections)

    def update_save_button(self):
        can_save = (
            self.validate_fields()
            and self._collect_config() != self.original_config
        )

        self.save_button.configure(
            state="normal" if can_save else "disabled"
        )

    def save_settings(self):

        if not self.validate_fields():
            return

        config = self._collect_config()

        try:
            if self.on_save_callback is not None:
                result = self.on_save_callback(config)

                if result is False:
                    self.show_error(
                        "Не вдалося зберегти налаштування."
                    )
                    return

            self.current_config = deepcopy(config)
            self.original_config = deepcopy(config)

            self.update_save_button()

        except Exception as exc:
            self.show_error(
                f"Помилка збереження налаштувань:\n{exc}"
            )

    # --------------------------------------------------
    # Cancel
    # --------------------------------------------------

    def on_cancel(self):
        if self.original_config is None:
            return

        self.current_config = deepcopy(self.original_config)

        self._build_form()

        if self.on_cancel_callback is not None:
            self.on_cancel_callback()

    # --------------------------------------------------
    # Error dialog
    # --------------------------------------------------

    @staticmethod
    def show_error(message):

        CTkMessagebox(
            title="Помилка",
            message=message,
            icon="cancel",
            option_1="OK",
            width=380,
            height=180,
            justify="center",
            button_color="#DC2626",
            button_hover_color="#B91C1C",
            bg_color="#1E1E1E",
            fg_color="#1E1E1E",
            text_color="#FFFFFF",
            title_color="#FFFFFF",
        )
