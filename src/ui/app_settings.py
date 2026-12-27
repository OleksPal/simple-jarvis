
import customtkinter as ctk
from ctkfontawesome import icon_to_ctkimage

from CTkMessagebox import CTkMessagebox

from src.init_utils import load_setup
from src.ui.fields import (
    CheckboxField,
    DropdownField,
    SectionHeader,
    SliderField,
)
from src.ui.microphone_selector import MicrophoneSelector
from src.ui.tts_settings import TTSSettings

from copy import deepcopy
from dataclasses import replace
from pathlib import Path

DEFAULT_CONFIG_PATH = Path("config/default.jarvis.config.json")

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

        self.fields = {}
        self.microphone_selector = None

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

        self.fields.clear()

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

        self._add_field(
            "startup",
            CheckboxField(
                self.content_frame,
                label="Запускати Jarvis при старті системи",
            ),
            anchor="w",
            pady=7,
        )

        # Speech recognition
        self._add_section("Розпізнавання мовлення", speech_detection_icon)

        # Use CUDA
        self._add_field(
            "use_cuda",
            CheckboxField(
                self.content_frame,
                label="Використовувати CUDA",
                state="normal" if self.current_config.is_cuda_enable else "disabled",
                help_text=(
                    "Визначає, чи використовувати відеокарту NVIDIA для обробки аудіо "
                    "замість процесора (CPU). Увімкнення може значно прискорити "
                    "розпізнавання мовлення та обробку команд, але потребує сумісної "
                    "відеокарти NVIDIA та додаткової відеопам'яті. Якщо вимкнено, "
                    "обробка виконуватиметься на процесорі."
                ),
            ),
            anchor="w",
            pady=7,
        )

        # FasterWhisper model size
        self._add_field(
            "model_size",
            DropdownField(
                self.content_frame,
                label="Розмір моделі розпізнавання мовлення",
                options=self.MODEL_SIZE_OPTIONS,
                help_text=(
                    "Визначає розмір моделі, яка використовується для перетворення мовлення на текст. "
                    "Більша модель зазвичай забезпечує точніше розпізнавання, але потребує більше "
                    "оперативної пам'яті та обчислювальних ресурсів і працює повільніше. "
                    "Менша модель працює швидше та споживає менше ресурсів, але може "
                    "допускати більше помилок."
                ),
            ),
        )

        # Microphone
        self._add_section("Мікрофон", microphone_icon)

        self.microphone_selector = MicrophoneSelector(
            self.content_frame,
            microphone_id=self.current_config.microphone_id,
            get_input_endpoints=self.get_input_endpoints,
            on_change=self.update_save_button,
            on_mic_level=self.on_mic_level,
        )
        self.microphone_selector.pack(
            fill="x",
            padx=25,
            pady=10,
        )

        # VAD
        self._add_field(
            "vad_threshold",
            SliderField(
                self.content_frame,
                label="Поріг виявлення мовлення",
                minimum=0.1,
                maximum=1.0,
                steps=99,
                suffix="%",
                help_text=(
                    "Визначає чутливість системи до голосу. Нижче значення допомагає краще виявляти "
                    "тихе мовлення, але може спричиняти реакцію на фонові шуми. Вище значення зменшує "
                    "вплив шумів, але може призвести до втрати тихих слів або початку фрази. "
                    "Не впливає безпосередньо на швидкість обробки аудіо."
                ),
            ),
        )

        # Pre speech duration
        self._add_field(
            "pre_speech_duration",
            SliderField(
                self.content_frame,
                label="Час запису перед початком мовлення",
                minimum=1.0,
                maximum=5.0,
                steps=16,
                suffix="с",
                help_text=(
                    "Зберігає аудіо перед виявленням мовлення, щоб не обрізати початок фрази."
                    "На початку розмови голос може бути тихішим, тому система не завжди одразу "
                    "його розпізнає. Рекомендується залишити невелике значення, щоб зберегти "
                    "перші звуки. Менше значення може трохи прискорити подальше розпізнавання, "
                    "але є ризик обрізання перших звуків."
                ),
            ),
        )

        # Silence duration
        self._add_field(
            "silence_duration",
            SliderField(
                self.content_frame,
                label="Час очікування після мовлення",
                minimum=1.0,
                maximum=15.0,
                steps=56,
                suffix="с",
                help_text=(
                    "Визначає, скільки секунд система чекатиме після завершення мовлення, "
                    "перш ніж завершити запис і почати розпізнавання. Менше значення "
                    "прискорює розпізнавання, але може обрізати фрази під час пауз. "
                    "Більше значення дозволяє робити довші паузи, але збільшує час обробки."
                ),
            ),
        )

        # Wakeword
        self._add_section("Активація", activation_icon)

        self._add_field(
            "wakeword_threshold",
            SliderField(
                self.content_frame,
                label="Поріг розпізнавання ключового слова",
                minimum=0.1,
                maximum=1.0,
                steps=99,
                suffix="%",
                help_text=(
                    "Визначає чутливість розпізнавання ключового слова для активації асистента. "
                    "Нижче значення полегшує виявлення ключового слова, але може спричиняти "
                    "випадкову активацію. Вище значення зменшує кількість хибних спрацьовувань, "
                    "але вимагає чіткішої вимови ключового слова."
                ),
            ),
        )

        # Сommand start timeout
        self._add_field(
            "command_start_timeout",
            SliderField(
                self.content_frame,
                label="Час очікування початку команди після активації",
                minimum=1.0,
                maximum=60.0,
                steps=236,
                suffix="с",
                help_text=(
                    "Визначає, скільки секунд Jarvis чекатиме на початок голосової команди після "
                    "активації. Якщо за цей час мовлення не буде виявлено, Jarvis припинить "
                    "прослуховування та повернеться до очікування ключової фрази."
                ),
            ),
        )

        # Follow up timeout
        self._add_field(
            "follow_up_timeout",
            SliderField(
                self.content_frame,
                label="Час очікування наступної команди",
                minimum=1.0,
                maximum=60.0,
                steps=236,
                suffix="с",
                help_text=(
                    "Визначає, скільки секунд Jarvis залишатиметься в режимі прослуховування після "
                    "виконання команди. Протягом цього часу можна давати наступні команди без "
                    "повторення ключової фрази. Після завершення часу Jarvis повернеться до "
                    "очікування ключової фрази. Таймер поновлюється після кожної обробленої команди."
                ),
            ),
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
        self._add_field(
            "tts_speed",
            SliderField(
                self.content_frame,
                label="Швидкість відтворення",
                minimum=0.1,
                maximum=3.0,
                steps=58,
                suffix="х",
                help_text=(
                    "Визначає швидкість відтворення голосу асистента. "
                    "Нижче значення робить мовлення повільнішим і чіткішим, вище — швидшим. "
                    "Збільште швидкість, щоб скоротити час озвучення відповідей."
                ),
            ),
        )

        # TTS/Volume
        self._add_field(
            "tts_volume",
            SliderField(
                self.content_frame,
                label="Гучність",
                minimum=0.0,
                maximum=3.0,
                steps=60,
                suffix="x",
                help_text=(
                    "Регулює гучність голосу асистента під час озвучення відповідей. "
                    "Збільште значення, щоб зробити голос гучнішим, або зменште, щоб зробити "
                    "його тихішим."
                ),
            ),
        )

        # Command resolver
        self._add_section("Обробка команд", command_processing_icon)

        # Threshold
        self._add_field(
            "command_resolver_threshold",
            SliderField(
                self.content_frame,
                label="Поріг розпізнавання голосової команди",
                minimum=0.1,
                maximum=1.0,
                steps=99,
                suffix="%",
                help_text=(
                    "Визначає, наскільки точно голосова команда повинна відповідати одній "
                    "із доступних команд, щоб асистент її виконав. Нижче значення дозволяє "
                    "розпізнавати більш приблизні формулювання, але збільшує ризик виконання "
                    "неправильної команди. Вище значення вимагає точнішого формулювання, "
                    "але може призвести до того, що система не розпізнає команду."
                ),
            ),
        )

        self.update_save_button()

    # --------------------------------------------------
    # UI helpers
    # --------------------------------------------------

    def _add_section(self, title, icon=None):
        SectionHeader(
            self.content_frame,
            title,
            icon,
        ).pack(
            fill="x",
            padx=20,
            pady=(20, 10),
        )

    def _add_field(self, key, field, **pack_options):
        """Place the field and bind it to the config attribute named key."""
        field.set(getattr(self.current_config, key))
        field.on_change = self.update_save_button

        field.pack(**{
            "fill": "x",
            "padx": 25,
            "pady": (5, 0),
            **pack_options,
        })

        self.fields[key] = field

    # --------------------------------------------------
    # Value handling
    # --------------------------------------------------

    def _collect_config(self):
        values = {
            key: field.get()
            for key, field in self.fields.items()
        }
        values.update(self.microphone_selector.get_values())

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
        # The other fields can only hold valid values
        return self.microphone_selector.is_valid()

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
