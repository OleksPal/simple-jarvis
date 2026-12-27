
import customtkinter as ctk
from ctkfontawesome import icon_to_ctkimage

from CTkMessagebox import CTkMessagebox

from src.init_utils import load_setup
from src.speech_config import SpeechConfig
from src.ui.tooltip import ToolTip
from src.ui.microphone_meter import MicrophoneMeter
from src.ui.tts_settings import TTSSettings

from pathlib import Path

DEFAULT_CONFIG_PATH = Path("config/default.jarvis.config.json")

question_icon = icon_to_ctkimage(
    "circle-question",
    fill="#FFFFFF",
    scale_to_width=14
)

common_icon = icon_to_ctkimage(
    "gear",
    fill="#FFFFFF",
    scale_to_width=16
)

speech_detection_icon = icon_to_ctkimage(
    "comment-dots",
    fill="#FFFFFF",
    scale_to_width=18
)

microphone_icon = icon_to_ctkimage(
    "microphone",
    fill="#FFFFFF",
    scale_to_width=13
)

activation_icon = icon_to_ctkimage(
    "play",
    fill="#FFFFFF",
    scale_to_width=13
)

tts_icon = icon_to_ctkimage(
    "language",
    fill="#FFFFFF",
    scale_to_width=18
)

command_processing_icon = icon_to_ctkimage(
    "gears",
    fill="#FFFFFF",
    scale_to_width=22
)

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
    MODEL_SIZE_OPTIONS = {
        "tiny": "Крихітна",
        "base": "Базова",
        "small": "Маленька",
    }

    def __init__(
        self,
        master,
        on_save=None,
        on_cancel=None,
        get_input_endpoints=None,
        on_mic_level=None,
        **kwargs
    ):
        super().__init__(master, fg_color="transparent", **kwargs)

        self.get_input_endpoints = get_input_endpoints
        self.on_mic_level = on_mic_level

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
            pady=(5, 0),
        )

        # General
        self._add_section("Загальні", common_icon)

        self._add_checkbox(
            "startup",
            "Запускати Jarvis при старті системи",
        )

        # Speech recognition
        self._add_section("Розпізнавання мовлення", speech_detection_icon)

        # Use CUDA
        use_cuda_header = ctk.CTkFrame(
            self.content_frame,
            fg_color="transparent",
        )

        use_cuda_header.pack(
            anchor="w",
            padx=25,
            pady=7,
        )

        self._add_checkbox(
            "use_cuda",
            "Використовувати CUDA",
            parent=use_cuda_header,
            state="normal" if self.current_config.is_cuda_enable else "disabled"
        )

        self._add_help_icon(
            use_cuda_header,
            "Визначає, чи використовувати відеокарту NVIDIA для обробки аудіо "
            "замість процесора (CPU). Увімкнення може значно прискорити "
            "розпізнавання мовлення та обробку команд, але потребує сумісної "
            "відеокарти NVIDIA та додаткової відеопам'яті. Якщо вимкнено, "
            "обробка виконуватиметься на процесорі.",
        ).pack(
            side="left",
            padx=(6, 0),
        )

        # FasterWhisper model size
        use_cuda_header = ctk.CTkFrame(
            self.content_frame,
            fg_color="transparent",
        )

        use_cuda_header.pack(
            anchor="w",
            padx=25,
            pady=(5, 0),
        )

        ctk.CTkLabel(
            use_cuda_header,
            text="Розмір моделі розпізнавання мовлення",
            font=ctk.CTkFont(size=13),
        ).pack(side="left")

        self._add_help_icon(
            use_cuda_header,
            "Визначає розмір моделі, яка використовується для перетворення мовлення на текст. " \
            "Більша модель зазвичай забезпечує точніше розпізнавання, але потребує більше " \
            "оперативної пам'яті та обчислювальних ресурсів і працює повільніше. " \
            "Менша модель працює швидше та споживає менше ресурсів, але може " \
            "допускати більше помилок.",
        ).pack(
            side="left",
            padx=(6, 0),
        )

        self._add_dropdown(
            "model_size",
            self.MODEL_SIZE_OPTIONS,
        )

        # Microphone
        self._add_section("Мікрофон", microphone_icon)

        self._add_microphone_selector()

        # VAD
        vad_header = ctk.CTkFrame(
            self.content_frame,
            fg_color="transparent",
        )

        vad_header.pack(
            anchor="w",
            padx=25,
            pady=(5, 0),
        )

        ctk.CTkLabel(
            vad_header,
            text="Поріг виявлення мовлення",
            font=ctk.CTkFont(size=13),
        ).pack(side="left")

        self._add_help_icon(
            vad_header,
            "Визначає чутливість системи до голосу. Нижче значення допомагає краще виявляти " \
            "тихе мовлення, але може спричиняти реакцію на фонові шуми. Вище значення зменшує " \
            "вплив шумів, але може призвести до втрати тихих слів або початку фрази. " \
            "Не впливає безпосередньо на швидкість обробки аудіо.",
        ).pack(
            side="left",
            padx=(6, 0),
        )

        self._add_slider(
            "vad_threshold",
            0.1,
            1.0,
            "%",
            99
        )

        # Pre speech duration
        pre_speech_duration_header = ctk.CTkFrame(
            self.content_frame,
            fg_color="transparent",
        )

        pre_speech_duration_header.pack(
            anchor="w",
            padx=25,
            pady=(5, 0),
        )

        ctk.CTkLabel(
            pre_speech_duration_header,
            text="Час запису перед початком мовлення",
            font=ctk.CTkFont(size=13),
        ).pack(side="left")

        self._add_help_icon(
            pre_speech_duration_header,
            "Зберігає аудіо перед виявленням мовлення, щоб не обрізати початок фрази." \
            "На початку розмови голос може бути тихішим, тому система не завжди одразу " \
            "його розпізнає. Рекомендується залишити невелике значення, щоб зберегти " \
            "перші звуки. Менше значення може трохи прискорити подальше розпізнавання, " \
            "але є ризик обрізання перших звуків.",
        ).pack(
            side="left",
            padx=(6, 0),
        )

        self._add_slider(
            "pre_speech_duration",
            1.0,
            5.0,
            "с",
            16
        )

        # Silence duration
        silence_duration_header = ctk.CTkFrame(
            self.content_frame,
            fg_color="transparent",
        )

        silence_duration_header.pack(
            anchor="w",
            padx=25,
            pady=(5, 0),
        )

        ctk.CTkLabel(
            silence_duration_header,
            text="Час очікування після мовлення",
            font=ctk.CTkFont(size=13),
        ).pack(side="left")

        self._add_help_icon(
            silence_duration_header,
            "Визначає, скільки секунд система чекатиме після завершення мовлення, " \
            "перш ніж завершити запис і почати розпізнавання. Менше значення " \
            "прискорює розпізнавання, але може обрізати фрази під час пауз. " \
            "Більше значення дозволяє робити довші паузи, але збільшує час обробки.",
        ).pack(
            side="left",
            padx=(6, 0),
        )

        self._add_slider(
            "silence_duration",
            1.0,
            15.0,
            "с",
            56
        )

        # Wakeword
        self._add_section("Активація", activation_icon)

        wakeword_header = ctk.CTkFrame(
            self.content_frame,
            fg_color="transparent",
        )

        wakeword_header.pack(
            anchor="w",
            padx=25,
            pady=(5, 0),
        )

        ctk.CTkLabel(
            wakeword_header,
            text="Поріг розпізнавання ключового слова",
            font=ctk.CTkFont(size=13),
        ).pack(side="left")

        self._add_help_icon(
            wakeword_header,
            "Визначає чутливість розпізнавання ключового слова для активації асистента. " \
            "Нижче значення полегшує виявлення ключового слова, але може спричиняти " \
            "випадкову активацію. Вище значення зменшує кількість хибних спрацьовувань, " \
            "але вимагає чіткішої вимови ключового слова.",
        ).pack(
            side="left",
            padx=(6, 0),
        )

        self._add_slider(
            "wakeword_threshold",
            0.1,
            1.0,
            "%",
            99
        )

        # Сommand start timeout
        command_start_timeout_header = ctk.CTkFrame(
            self.content_frame,
            fg_color="transparent",
        )

        command_start_timeout_header.pack(
            anchor="w",
            padx=25,
            pady=(5, 0),
        )

        ctk.CTkLabel(
            command_start_timeout_header,
            text="Час очікування початку команди після активації",
            font=ctk.CTkFont(size=13),
        ).pack(side="left")

        self._add_help_icon(
            command_start_timeout_header,
            "Визначає, скільки секунд Jarvis чекатиме на початок голосової команди після " \
            "активації. Якщо за цей час мовлення не буде виявлено, Jarvis припинить " \
            "прослуховування та повернеться до очікування ключової фрази.",
        ).pack(
            side="left",
            padx=(6, 0),
        )

        self._add_slider(
            "command_start_timeout",
            1.0,
            60.0,
            "с",
            236
        )

        # Follow up timeout
        follow_up_timeout_header = ctk.CTkFrame(
            self.content_frame,
            fg_color="transparent",
        )

        follow_up_timeout_header.pack(
            anchor="w",
            padx=25,
            pady=(5, 0),
        )

        ctk.CTkLabel(
            follow_up_timeout_header,
            text="Час очікування наступної команди",
            font=ctk.CTkFont(size=13),
        ).pack(side="left")

        self._add_help_icon(
            follow_up_timeout_header,
            "Визначає, скільки секунд Jarvis залишатиметься в режимі прослуховування після " \
            "виконання команди. Протягом цього часу можна давати наступні команди без " \
            "повторення ключової фрази. Після завершення часу Jarvis повернеться до " \
            "очікування ключової фрази. Таймер поновлюється після кожної обробленої команди.",
        ).pack(
            side="left",
            padx=(6, 0),
        )

        self._add_slider(
            "follow_up_timeout",
            1.0,
            60.0,
            "с",
            236
        )

        # TTS
        self._add_section("Синтез мовлення (TTS)", tts_icon)

        tts_settings = TTSSettings(self.content_frame)
        tts_settings.pack(
            fill="x",
            expand=False,
            padx=20,
            pady=10
        )

        # TTS/Speed
        tts_speed_header = ctk.CTkFrame(
            self.content_frame,
            fg_color="transparent",
        )

        tts_speed_header.pack(
            anchor="w",
            padx=25,
            pady=(5, 0),
        )

        ctk.CTkLabel(
            tts_speed_header,
            text="Швидкість відтворення",
            font=ctk.CTkFont(size=13),
        ).pack(side="left")

        self._add_help_icon(
            tts_speed_header,
            "Визначає швидкість відтворення голосу асистента. " \
            "Нижче значення робить мовлення повільнішим і чіткішим, вище — швидшим. " \
            "Збільште швидкість, щоб скоротити час озвучення відповідей.",
        ).pack(
            side="left",
            padx=(6, 0),
        )

        self._add_slider(
            "tts_speed",
            0.1,
            3.0,            
            "х",
            58
        )

        # TTS/Volume
        tts_volume_header = ctk.CTkFrame(
            self.content_frame,
            fg_color="transparent",
        )

        tts_volume_header.pack(
            anchor="w",
            padx=25,
            pady=(5, 0),
        )

        ctk.CTkLabel(
            tts_volume_header,
            text="Гучність",
            font=ctk.CTkFont(size=13),
        ).pack(side="left")

        self._add_help_icon(
            tts_volume_header,
            "Регулює гучність голосу асистента під час озвучення відповідей. " \
            "Збільште значення, щоб зробити голос гучнішим, або зменште, щоб зробити " \
            "його тихішим.",
        ).pack(
            side="left",
            padx=(6, 0),
        )

        self._add_slider(
            "tts_volume",
            0.0,
            3.0,            
            "x",
            60
        )

        # Command resolver
        self._add_section("Обробка команд", command_processing_icon)

        # Threshold
        resolver_threshold_header = ctk.CTkFrame(
            self.content_frame,
            fg_color="transparent",
        )

        resolver_threshold_header.pack(
            anchor="w",
            padx=25,
            pady=(5, 0),
        )

        ctk.CTkLabel(
            resolver_threshold_header,
            text="Поріг розпізнавання голосової команди",
            font=ctk.CTkFont(size=13),
        ).pack(side="left")

        self._add_help_icon(
            resolver_threshold_header,
            "Визначає, наскільки точно голосова команда повинна відповідати одній " \
            "із доступних команд, щоб асистент її виконав. Нижче значення дозволяє " \
            "розпізнавати більш приблизні формулювання, але збільшує ризик виконання " \
            "неправильної команди. Вище значення вимагає точнішого формулювання, " \
            "але може призвести до того, що система не розпізнає команду.",
        ).pack(
            side="left",
            padx=(6, 0),
        )
        
        self._add_slider(
            "command_resolver_threshold",
            0.1,
            1.0,            
            "%",
            99
        )

        self.update_save_button()

    # --------------------------------------------------
    # UI helpers
    # --------------------------------------------------

    def _add_section(self, title, icon=None):

        # Header container
        header = ctk.CTkFrame(
            self.content_frame,
            fg_color="transparent",
        )

        header.pack(
            fill="x",
            padx=20,
            pady=(20, 8),
        )

        # Section icon
        if icon:
            ctk.CTkLabel(
                header,
                text="",
                image=icon,
            ).pack(
                side="left",
                padx=(0, 8),
            )

        # Section title
        ctk.CTkLabel(
            header,
            text=title,
            font=ctk.CTkFont(
                size=16,
                weight="bold",
            ),
        ).pack(
            side="left",
        )

        # Separator
        ctk.CTkFrame(
            self.content_frame,
            height=2,
            fg_color=("gray80", "gray30"),
        ).pack(
            fill="x",
            padx=20,
            pady=(0, 10),
        )

    def _add_checkbox(self, key, label, parent=None, state="normal"):

        if parent is None:
            parent = self.content_frame

        variable = ctk.BooleanVar(
            value=getattr(self.current_config, key)
        )

        checkbox = ctk.CTkCheckBox(
            parent,
            text=label,
            variable=variable,
            command=self.update_save_button,
            state=state,
        )

        checkbox.pack(
            anchor="w",
            padx=5 if parent != self.content_frame else 25,
            pady=0 if parent != self.content_frame else 7,
            side="left" if parent != self.content_frame else "top",
        )

        self.controls[key] = variable

    def _add_dropdown(self, key, options):

        frame = ctk.CTkFrame(
            self.content_frame,
            fg_color="transparent",
        )

        frame.pack(
            fill="x",
            padx=25,
            pady=7,
        )

        # Internal value -> translated label
        display_options = {
            value: label
            for value, label in options.items()
        }

        # Translated label -> internal value
        reverse_options = {
            label: value
            for value, label in options.items()
        }

        current_value = getattr(self.current_config, key)
        current_display = display_options[current_value]

        variable = ctk.StringVar(value=current_display)

        def on_change(selected_label):
            internal_value = reverse_options[selected_label]

            setattr(self.current_config, key, internal_value)

            self.update_save_button()

        dropdown = ctk.CTkOptionMenu(
            frame,
            variable=variable,
            values=list(reverse_options.keys()),
            command=on_change,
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

    def _add_slider(self, key, minimum, maximum, suffix="", steps=100):

        frame = ctk.CTkFrame(
            self.content_frame,
            fg_color="transparent",
        )

        frame.pack(
            fill="x",
            padx=25,
            pady=0,
        )

        initial_value = getattr(self.current_config, key)
        display_value = initial_value * 100 if suffix == "%" else initial_value

        text=(
            f"{display_value:.0f}{suffix}"
            if suffix == "%"
            else f"{display_value:.2f}{suffix}"
        )

        # Slider row
        slider_row = ctk.CTkFrame(
            frame,
            fg_color="transparent",
        )

        slider_row.pack(
            fill="x",
            pady=0,
        )

        # Slider
        slider = ctk.CTkSlider(
            slider_row,
            from_=minimum,
            to=maximum,
            number_of_steps=steps,
            command=lambda value, k=key, s=suffix: self.on_slider_change(k, value, s),
        )

        slider.set(initial_value)

        slider.pack(
            side="left",
            fill="x",
            expand=True,
        )

        # Current value
        value_label = ctk.CTkLabel(
            slider_row,
            text=text,
            font=ctk.CTkFont(size=16, weight="bold"),
            text_color="gray60",
            width=50,
        )

        value_label.pack(
            side="right",
            padx=(10, 0),
        )

        self.value_labels[key] = value_label

        # Minimum and maximum values
        limits_frame = ctk.CTkFrame(
            frame,
            fg_color="transparent",
        )

        limits_frame.pack(
            fill="x",
            padx=(7, 7),
            pady=0,
        )

        min_display = minimum * 100 if suffix == "%" else minimum
        max_display = maximum * 100 if suffix == "%" else maximum

        min_text = f"{min_display:.0f}" if suffix == "%" else f"{min_display:.2f}"
        max_text = f"{max_display:.0f}" if suffix == "%" else f"{max_display:.2f}"

        ctk.CTkLabel(
            limits_frame,
            text=f"{min_text}{suffix}",
            font=ctk.CTkFont(size=11),
            text_color="gray60",
        ).pack(side="left")

        ctk.CTkLabel(
            limits_frame,
            text=f"{max_text}{suffix}",
            font=ctk.CTkFont(size=11),
            text_color="gray60",
        ).pack(side="right", padx = (0, 60))

        self.controls[key] = slider

    # --------------------------------------------------
    # Value handling
    # --------------------------------------------------

    def on_slider_change(self, key, value, suffix=""):

        value = round(float(value), 2)

        display_value = value * 100 if suffix == "%" else value

        text = (
            f"{display_value:.0f}{suffix}"
            if suffix == "%"
            else f"{display_value:.2f}{suffix}"
        )

        self.value_labels[key].configure(text=text)

        self.update_save_button()

    def _collect_config(self):

        config = self.copy_config(self.current_config)

        for key, control in self.controls.items():

            if key == "model_size":
                continue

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

    def load_default_settings(self):

        try:
            default_config = load_setup(DEFAULT_CONFIG_PATH)

            self.current_config = self.copy_config(default_config)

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
            "command_start_timeout",
            "follow_up_timeout",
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

            except (ValueError, TypeError, KeyError):
                return False

        # Validate model
        if self.current_config.model_size not in self.MODEL_SIZE_OPTIONS:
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
            command_start_timeout=config.command_start_timeout,
            follow_up_timeout=config.follow_up_timeout,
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
            text="Оберіть мікрофон",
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
            on_level=self.on_mic_level
        )

        self.microphone_meter.pack(
            fill="x",
            pady=(5, 0),
        )

        on_level=self.on_mic_level

    def on_microphone_change(self, value):

        endpoint = self.microphone_options.get(value)

        if endpoint is None:
            return

        self.selected_endpoint = endpoint

        self.current_config.microphone_id = endpoint["index"]
        self.current_config.sample_rate = endpoint["sample_rate"]

        self.microphone_meter.set_device(
            device_index=endpoint["index"],
            sample_rate=endpoint["sample_rate"],
        )

        self.update_save_button()

    def _add_help_icon(self, parent, tooltip_text):
        help_icon = ctk.CTkLabel(
            parent,
            text="",
            image=question_icon,
            cursor="hand2",
        )

        ToolTip(help_icon, tooltip_text)

        return help_icon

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
