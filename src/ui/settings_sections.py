"""Sections of the application settings page.

A section builds its fields from the config and reports their values back
with get_values(), keyed by config attribute name.
"""

import customtkinter as ctk
from ctkfontawesome import icon_to_ctkimage

from src.speech_config import COMMAND_EVENT
from src.ui.fields import (
    CheckboxField,
    DropdownField,
    SectionHeader,
    SliderField,
)
from src.ui.microphone_selector import MicrophoneSelector
from src.ui.tts_settings import TTSEventCard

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


class SettingsSection(ctk.CTkFrame):
    """Base class: a titled group of fields bound to config attributes."""

    def __init__(self, master, config, on_change, title, icon=None):
        super().__init__(master, fg_color="transparent")

        self.initial_config = config
        self.on_change = on_change
        self.fields = {}

        SectionHeader(self, title, icon).pack(
            fill="x",
            padx=20,
            pady=(20, 10),
        )

    def add_field(self, key, field, **pack_options):
        """Place the field and bind it to the config attribute named key."""
        field.set(getattr(self.initial_config, key))
        field.on_change = self.on_change

        field.pack(**{
            "fill": "x",
            "padx": 25,
            "pady": (5, 0),
            **pack_options,
        })

        self.fields[key] = field

    def get_values(self):
        return {
            key: field.get()
            for key, field in self.fields.items()
        }

    def is_valid(self):
        # Checkboxes, dropdowns and sliders can only hold valid values
        return True


class GeneralSection(SettingsSection):
    def __init__(self, master, config, on_change):
        super().__init__(
            master,
            config,
            on_change,
            title="Загальні",
            icon=common_icon,
        )

        self.add_field(
            "startup",
            CheckboxField(
                self,
                label="Запускати Jarvis при старті системи",
            ),
            anchor="w",
            pady=7,
        )


class SpeechRecognitionSection(SettingsSection):
    MODEL_SIZE_OPTIONS = {
        "tiny": "Крихітна",
        "base": "Базова",
        "small": "Маленька",
    }

    def __init__(self, master, config, on_change):
        super().__init__(
            master,
            config,
            on_change,
            title="Розпізнавання мовлення",
            icon=speech_detection_icon,
        )

        # Use CUDA
        self.add_field(
            "use_cuda",
            CheckboxField(
                self,
                label="Використовувати CUDA",
                state="normal" if config.is_cuda_enable else "disabled",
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
        self.add_field(
            "model_size",
            DropdownField(
                self,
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


class MicrophoneSection(SettingsSection):
    def __init__(
        self,
        master,
        config,
        on_change,
        get_input_endpoints,
        on_mic_level=None,
    ):
        super().__init__(
            master,
            config,
            on_change,
            title="Мікрофон",
            icon=microphone_icon,
        )

        self.microphone_selector = MicrophoneSelector(
            self,
            microphone_id=config.microphone_id,
            get_input_endpoints=get_input_endpoints,
            on_change=on_change,
            on_mic_level=on_mic_level,
        )
        self.microphone_selector.pack(
            fill="x",
            padx=25,
            pady=10,
        )

        # VAD
        self.add_field(
            "vad_threshold",
            SliderField(
                self,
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
        self.add_field(
            "pre_speech_duration",
            SliderField(
                self,
                label="Час запису перед початком мовлення",
                minimum=1.0,
                maximum=5.0,
                steps=16,
                suffix="с",
                help_text=(
                    "Зберігає аудіо перед виявленням мовлення, щоб не обрізати початок фрази. "
                    "На початку розмови голос може бути тихішим, тому система не завжди одразу "
                    "його розпізнає. Рекомендується залишити невелике значення, щоб зберегти "
                    "перші звуки. Менше значення може трохи прискорити подальше розпізнавання, "
                    "але є ризик обрізання перших звуків."
                ),
            ),
        )

        # Silence duration
        self.add_field(
            "silence_duration",
            SliderField(
                self,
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

    def get_values(self):
        return {
            **super().get_values(),
            **self.microphone_selector.get_values(),
        }

    def is_valid(self):
        return self.microphone_selector.is_valid()


class ActivationSection(SettingsSection):
    def __init__(self, master, config, on_change):
        super().__init__(
            master,
            config,
            on_change,
            title="Активація",
            icon=activation_icon,
        )

        self.add_field(
            "wakeword_threshold",
            SliderField(
                self,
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
        self.add_field(
            "command_start_timeout",
            SliderField(
                self,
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
        self.add_field(
            "follow_up_timeout",
            SliderField(
                self,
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


class TTSSection(SettingsSection):
    # Event name in the config -> card title and description
    EVENTS = {
        "activation": (
            "Активація Jarvis",
            "Фраза після розпізнавання ключового слова.",
        ),
        "command_executed": (
            "Виконання команди",
            "Фраза перед виконанням команди.",
        ),
        "command_not_recognized": (
            "Команду не розпізнано",
            "Фраза, якщо Jarvis не зміг розпізнати команду.",
        ),
        "error": (
            "Помилка",
            "Фраза після виникнення помилки.",
        ),
        "standby": (
            "Очікування виклику",
            "Фраза після запуску асистента та завершення режиму команд.",
        ),
    }

    def __init__(self, master, config, on_change, on_preview=None):
        super().__init__(
            master,
            config,
            on_change,
            title="Синтез мовлення (TTS)",
            icon=tts_icon,
        )

        self.add_field(
            "tts_enabled",
            CheckboxField(
                self,
                label="Увімкнути голосові сповіщення",
            ),
            anchor="w",
            pady=7,
        )

        self.cards = {}

        for name, (title, description) in self.EVENTS.items():
            card = TTSEventCard(
                self,
                title=title,
                description=description,
                event=config.tts_events[name],
                on_change=on_change,
                on_preview=on_preview,
                supports_command_name=name == COMMAND_EVENT,
            )
            card.pack(fill="x", padx=25, pady=3)

            self.cards[name] = card

    def get_values(self):
        return {
            **super().get_values(),
            "tts_events": {
                # Keep the events that have no card
                **self.initial_config.tts_events,
                **{name: card.get_event() for name, card in self.cards.items()},
            },
        }

    def is_valid(self):
        return all(card.is_valid() for card in self.cards.values())


class CommandProcessingSection(SettingsSection):
    def __init__(self, master, config, on_change):
        super().__init__(
            master,
            config,
            on_change,
            title="Обробка команд",
            icon=command_processing_icon,
        )

        # Threshold
        self.add_field(
            "command_resolver_threshold",
            SliderField(
                self,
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
