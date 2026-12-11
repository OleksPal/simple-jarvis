
import customtkinter as ctk

from CTkMessagebox import CTkMessagebox

from src.init_utils import SpeechConfig  # Adjust import to your project
from src.ui.microphone_meter import MicrophoneMeter


class AppSettings(ctk.CTkFrame):

    def __init__(self, master, on_save=None, on_cancel=None, get_input_endpoints=None, **kwargs):
        super().__init__(master, **kwargs)

        self.get_input_endpoints = get_input_endpoints

        self.on_save_callback = on_save
        self.on_cancel_callback = on_cancel

        self.original_config = None
        self.current_config = None

        self.controls = {}
        self.value_labels = {}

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
            corner_radius=0,
        )
        self.footer.pack(
            side="bottom",
            fill="x",
        )

        self.footer.grid_columnconfigure(0, weight=1)

        self.cancel_button = ctk.CTkButton(
            self.footer,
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
            column=1,
            padx=(10, 8),
            pady=12,
        )

        self.save_button = ctk.CTkButton(
            self.footer,
            text="Зберегти",
            width=120,
            command=self.save_settings,
            state="disabled",
        )
        self.save_button.grid(
            row=0,
            column=2,
            padx=(0, 20),
            pady=12,
        )

    # --------------------------------------------------
    # Public methods
    # --------------------------------------------------

    def show_settings(self, config):
        self.original_config = self.copy_config(config)
        self.current_config = self.copy_config(config)

        self._build_form()

    def get_config(self):
        return self._collect_config()

    # --------------------------------------------------
    # Form construction
    # --------------------------------------------------

    def _build_form(self):

        for widget in self.content_frame.winfo_children():
            widget.destroy()

        self.controls.clear()
        self.value_labels.clear()

        # Header
        ctk.CTkLabel(
            self.content_frame,
            text="НАЛАШТУВАННЯ",
            text_color="gray60",
            font=ctk.CTkFont(size=14),
        ).pack(
            anchor="w",
            padx=20,
            pady=(15, 5),
        )

        # General
        self._add_section("Загальні")

        self._add_checkbox(
            "startup",
            "Запускати Jarvis при старті",
        )

        # Speech recognition
        self._add_section("Розпізнавання мовлення")

        self._add_checkbox(
            "is_cuda_enable",
            "Увімкнути CUDA",
        )

        self._add_checkbox(
            "use_cuda",
            "Використовувати CUDA",
        )

        self._add_dropdown(
            "model_size",
            "Модель розпізнавання",
            ["base", "small"],
        )

        # Microphone
        self._add_section("Мікрофон")

        self._add_microphone_selector()

        self._add_slider(
            "vad_threshold",
            "Поріг VAD",
            0.1,
            1.0,
        )

        self._add_slider(
            "silence_duration",
            "Тривалість тиші",
            0.1,
            5.0,
        )

        self._add_slider(
            "pre_speech_duration",
            "Тривалість перед мовленням",
            0.1,
            5.0,
        )

        # Wakeword
        self._add_section("Ключове слово")

        self._add_slider(
            "wakeword_threshold",
            "Поріг активації",
            0.1,
            1.0,
        )

        # TTS
        self._add_section("Синтез мовлення (TTS)")

        self._add_slider(
            "tts_speed",
            "Швидкість мовлення",
            0.1,
            2.0,
        )

        self._add_slider(
            "tts_volume",
            "Гучність",
            0.1,
            2.0,
        )

        # Command resolver
        self._add_section("Обробка команд")

        self._add_slider(
            "command_resolver_threshold",
            "Поріг розпізнавання команди",
            0.1,
            1.0,
        )

        self.update_save_button()

    # --------------------------------------------------
    # UI helpers
    # --------------------------------------------------

    def _add_section(self, title):

        ctk.CTkLabel(
            self.content_frame,
            text=title,
            font=ctk.CTkFont(
                size=16,
                weight="bold",
            ),
        ).pack(
            anchor="w",
            padx=20,
            pady=(20, 8),
        )

        ctk.CTkFrame(
            self.content_frame,
            height=2,
            fg_color=("gray80", "gray30"),
        ).pack(
            fill="x",
            padx=20,
            pady=(0, 10),
        )

    def _add_checkbox(self, key, label):

        variable = ctk.BooleanVar(
            value=getattr(self.current_config, key)
        )

        checkbox = ctk.CTkCheckBox(
            self.content_frame,
            text=label,
            variable=variable,
            command=self.update_save_button,
        )

        checkbox.pack(
            anchor="w",
            padx=25,
            pady=7,
        )

        self.controls[key] = variable

    def _add_dropdown(self, key, label, values):

        frame = ctk.CTkFrame(
            self.content_frame,
            fg_color="transparent",
        )

        frame.pack(
            fill="x",
            padx=25,
            pady=7,
        )

        ctk.CTkLabel(
            frame,
            text=label,
            font=ctk.CTkFont(size=13),
        ).pack(
            anchor="w",
            pady=(0, 5),
        )

        variable = ctk.StringVar(
            value=getattr(self.current_config, key)
        )

        dropdown = ctk.CTkOptionMenu(
            frame,
            variable=variable,
            values=values,
            command=lambda _: self.update_save_button(),
        )

        dropdown.pack(anchor="w")

        self.controls[key] = variable

    def _add_integer_input(self, key, label):

        frame = ctk.CTkFrame(
            self.content_frame,
            fg_color="transparent",
        )

        frame.pack(
            fill="x",
            padx=25,
            pady=7,
        )

        ctk.CTkLabel(
            frame,
            text=label,
            font=ctk.CTkFont(size=13),
        ).pack(
            anchor="w",
            pady=(0, 5),
        )

        entry = ctk.CTkEntry(
            frame,
            width=160,
        )

        entry.insert(
            0,
            str(getattr(self.current_config, key)),
        )

        entry.pack(anchor="w")

        entry.bind(
            "<KeyRelease>",
            self.update_save_button,
            add="+",
        )

        self.controls[key] = entry

    def _add_slider(self, key, label, minimum, maximum):

        frame = ctk.CTkFrame(
            self.content_frame,
            fg_color="transparent",
        )

        frame.pack(
            fill="x",
            padx=25,
            pady=10,
        )

        # Label and current value
        header = ctk.CTkFrame(
            frame,
            fg_color="transparent",
        )

        header.pack(fill="x")

        ctk.CTkLabel(
            header,
            text=label,
            font=ctk.CTkFont(size=13),
        ).pack(side="left")

        value_label = ctk.CTkLabel(
            header,
            text=f"{getattr(self.current_config, key):.2f}",
            text_color="gray60",
            font=ctk.CTkFont(size=13),
        )

        value_label.pack(side="right")

        self.value_labels[key] = value_label

        # Slider
        slider = ctk.CTkSlider(
            frame,
            from_=minimum,
            to=maximum,
            number_of_steps=(
                int(round((maximum - minimum) * 100))
            ),
            command=lambda value, k=key: self.on_slider_change(
                k, value
            ),
        )

        slider.set(getattr(self.current_config, key))

        slider.pack(
            fill="x",
            pady=(5, 0),
        )

        self.controls[key] = slider

    # --------------------------------------------------
    # Value handling
    # --------------------------------------------------

    def on_slider_change(self, key, value):

        value = round(float(value), 2)

        self.value_labels[key].configure(
            text=f"{value:.2f}"
        )

        self.update_save_button()

    def _collect_config(self):

        config = self.copy_config(self.current_config)

        for key, control in self.controls.items():

            if isinstance(control, ctk.BooleanVar):
                value = control.get()

            elif isinstance(control, ctk.StringVar):
                value = control.get()

            elif isinstance(control, ctk.CTkEntry):
                value = int(control.get())

            elif isinstance(control, ctk.CTkSlider):
                value = round(control.get(), 2)

            else:
                continue

            setattr(config, key, value)

        config.microphone_id = self.selected_endpoint["index"]
        config.sample_rate = self.selected_endpoint["sample_rate"]

        return config

    # --------------------------------------------------
    # Validation and save
    # --------------------------------------------------

    def validate_fields(self):

        # Ensure a microphone is selected
        if self.selected_endpoint is None:
            return False

        # Ensure microphone information is valid
        try:
            microphone_id = int(self.selected_endpoint["index"])
            sample_rate = int(self.selected_endpoint["sample_rate"])

            if microphone_id < 0 or sample_rate <= 0:
                return False

        except (KeyError, ValueError, TypeError):
            return False

        # Validate sliders
        for key in (
            "vad_threshold",
            "silence_duration",
            "pre_speech_duration",
            "wakeword_threshold",
            "tts_speed",
            "tts_volume",
            "command_resolver_threshold",
        ):
            try:
                value = float(self.controls[key].get())

                if value <= 0:
                    return False

            except (ValueError, TypeError, KeyError):
                return False

        # Validate model
        if self.controls["model_size"].get() not in ("base", "small"):
            return False

        return True

    def update_save_button(self, *args):

        if not self.validate_fields():
            self.save_button.configure(state="disabled")
            return

        try:
            current = self._collect_config()
        except (ValueError, TypeError):
            self.save_button.configure(state="disabled")
            return

        is_changed = current != self.original_config

        self.save_button.configure(
            state="normal" if is_changed else "disabled"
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

            self.current_config = self.copy_config(config)
            self.original_config = self.copy_config(config)

            self.update_save_button()

        except Exception as exc:
            self.show_error(
                f"Помилка збереження налаштувань:\n{exc}"
            )

    def copy_config(self, config):
        return SpeechConfig(
            startup=config.startup,
            is_cuda_enable=config.is_cuda_enable,
            use_cuda=config.use_cuda,
            model_size=config.model_size,
            microphone_id=config.microphone_id,
            sample_rate=config.sample_rate,
            vad_threshold=config.vad_threshold,
            silence_duration=config.silence_duration,
            pre_speech_duration=config.pre_speech_duration,
            wakeword_threshold=config.wakeword_threshold,
            tts_speed=config.tts_speed,
            tts_volume=config.tts_volume,
            command_resolver_threshold=config.command_resolver_threshold,
        )

    def _add_microphone_selector(self):

        frame = ctk.CTkFrame(
            self.content_frame,
            fg_color="transparent",
        )

        frame.pack(
            fill="x",
            padx=25,
            pady=10,
        )

        ctk.CTkLabel(
            frame,
            text="Мікрофон:",
            font=ctk.CTkFont(size=13, weight="bold"),
        ).pack(anchor="w", pady=(0, 5))

        # Get available microphones
        try:
            self.microphone_endpoints = self.get_input_endpoints()
        except Exception as exc:
            self.microphone_endpoints = []
            print(f"Microphone discovery failed: {exc}")

        self.microphone_options = {
            f"{endpoint['name']} ({endpoint['index']})": endpoint
            for endpoint in self.microphone_endpoints
        }

        # Find currently configured microphone
        selected_endpoint = next(
            (
                endpoint
                for endpoint in self.microphone_endpoints
                if endpoint["index"] == self.current_config.microphone_id
            ),
            None,
        )

        if selected_endpoint is None and self.microphone_endpoints:
            selected_endpoint = self.microphone_endpoints[0]

            self.current_config.microphone_id = selected_endpoint["index"]
            self.current_config.sample_rate = selected_endpoint["sample_rate"]

        self.selected_endpoint = selected_endpoint

        selected_label = (
            f"{selected_endpoint['name']} ({selected_endpoint['index']})"
            if selected_endpoint else "Мікрофон не знайдено"
        )

        self.microphone_var = ctk.StringVar(value=selected_label)

        self.microphone_dropdown = ctk.CTkOptionMenu(
            frame,
            variable=self.microphone_var,
            values=list(self.microphone_options.keys()) or ["Мікрофон не знайдено"],
            command=self.on_microphone_change,
        )

        self.microphone_dropdown.pack(
            fill="x",
            pady=(0, 5),
        )

        if not self.microphone_options:
            self.microphone_dropdown.configure(state="disabled")

        self.sample_rate_label = ctk.CTkLabel(
            frame,
            text=(
                f"Частота дискретизації: {selected_endpoint['sample_rate']} Hz"
                if selected_endpoint else "Частота дискретизації: невідома"
            ),
            text_color="gray60",
            font=ctk.CTkFont(size=11),
        )

        self.sample_rate_label.pack(
            anchor="w",
            pady=(0, 5),
        )

        # Live microphone visualization
        self.microphone_meter = MicrophoneMeter(
            master=frame,
            device_index=(
                selected_endpoint["index"]
                if selected_endpoint else None
            ),
            sample_rate=(
                selected_endpoint["sample_rate"]
                if selected_endpoint else 44100
            ),
        )

        self.microphone_meter.pack(
            fill="x",
            pady=(5, 0),
        )


    def on_microphone_change(self, value):

        endpoint = self.microphone_options.get(value)

        if endpoint is None:
            return

        self.selected_endpoint = endpoint

        self.current_config.microphone_id = endpoint["index"]
        self.current_config.sample_rate = endpoint["sample_rate"]

        self.sample_rate_label.configure(
            text=f"Частота дискретизації: {endpoint['sample_rate']} Hz"
        )

        self.microphone_meter.set_device(
            device_index=endpoint["index"],
            sample_rate=endpoint["sample_rate"],
        )

        self.update_save_button()

    # --------------------------------------------------
    # Cancel
    # --------------------------------------------------

    def on_cancel(self):
        if self.original_config is None:
            return

        self.current_config = self.copy_config(self.original_config)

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
