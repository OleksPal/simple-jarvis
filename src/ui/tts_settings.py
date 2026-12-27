import customtkinter as ctk
from src.ui.underlined_entry import UnderlinedEntry
from ctkfontawesome import icon_to_ctkimage

chevron_down_icon = icon_to_ctkimage(
    "chevron-down",
    fill="#FFFFFF",
    scale_to_width=12
)

chevron_up_icon = icon_to_ctkimage(
    "chevron-up",
    fill="#FFFFFF",
    scale_to_width=12,
    scale_to_height=16,
)

volume_icon = icon_to_ctkimage(
    "volume",
    fill="#FFFFFF",
    scale_to_width=12
)

class TTSEventCard(ctk.CTkFrame):
    def __init__(
        self,
        master,
        title,
        description,
        phrase,
        speaker=1,
        speed=1.0,
        volume=80,
        quality=2,
        enabled=True,
        **kwargs
    ):
        super().__init__(
            master,
            corner_radius=10,
            border_width=1,
            border_color=("gray80", "gray30"),
            fg_color="transparent",
            **kwargs
        )

        self.expanded = False

        # Event header
        self.header = ctk.CTkFrame(
            self,
            fg_color="transparent"
        )
        self.header.pack(fill="x", padx=14, pady=10)

        self.enabled_var = ctk.BooleanVar(value=enabled)

        self.enabled_checkbox = ctk.CTkCheckBox(
            self.header,
            text=title,
            variable=self.enabled_var
        )
        self.enabled_checkbox.pack(side="left", padx=5)

        self.expand_button = ctk.CTkButton(
            self.header,
            text="",
            image=chevron_down_icon,
            width=28,
            height=28,
            fg_color="transparent",
            hover_color=("gray80", "gray35"),
            command=self.toggle
        )
        self.expand_button.pack(side="right")

        # Expandable content
        self.body = ctk.CTkFrame(
            self,
            fg_color="transparent"
        )

        self.description = ctk.CTkLabel(
            self.body,
            text=description,
            text_color="gray60",
            font=ctk.CTkFont(size=11),
            anchor="w",
        )
        self.description.pack(fill="x", pady=(0, 10))

        # Phrase
        self.add_label("Текст повідомлення")

        self.phrase_entry = UnderlinedEntry(
            self.body
        )
        self.phrase_entry.pack(fill="x", pady=(0, 12))

        # Speaker
        self.add_label("Голос (Speaker ID)")

        self.speaker_menu = ctk.CTkOptionMenu(
            self.body,
            values=[f"Speaker {i}" for i in range(1, 11)],
            width=150,
        )
        self.speaker_menu.set(f"Speaker {speaker}")
        self.speaker_menu.pack(anchor="w", pady=(0, 12))

        # Speed
        self.add_slider(
            "Швидкість",
            0.5,
            2.0,
            speed,
            "{:.2f}x",
        )

        # Volume
        self.add_slider(
            "Гучність",
            0,
            100,
            volume,
            "{:.0f}%",
        )

        # Quality
        self.add_slider(
            "Якість синтезу",
            1,
            3,
            quality,
            "{:.0f}",
        )

        # Test button
        self.test_button = ctk.CTkButton(
            self.body,
            image=volume_icon,
            text="Прослухати приклад",
            height=34,
            fg_color=("gray80", "#343434"),
            hover_color=("gray70", "#454545"),
            text_color=("gray10", "white"),
            command=self.test,
        )
        self.test_button.pack(
            anchor="w",
            pady=(12, 5)
        )

    def add_label(self, text):
        ctk.CTkLabel(
            self.body,
            text=text,
            font=ctk.CTkFont(size=12),
            anchor="w",
        ).pack(fill="x", pady=(0, 5))

    def add_slider(self, title, minimum, maximum, value, fmt):
        container = ctk.CTkFrame(
            self.body,
            fg_color="transparent"
        )
        container.pack(fill="x", pady=(0, 10))

        header = ctk.CTkFrame(
            container,
            fg_color="transparent"
        )
        header.pack(fill="x")

        ctk.CTkLabel(
            header,
            text=title,
            font=ctk.CTkFont(size=12),
        ).pack(side="left")

        value_label = ctk.CTkLabel(
            header,
            text=fmt.format(value),
            text_color="gray60",
            font=ctk.CTkFont(size=12, weight="bold"),
        )
        value_label.pack(side="right")

        slider = ctk.CTkSlider(
            container,
            from_=minimum,
            to=maximum,
            number_of_steps=100,
            command=lambda v: value_label.configure(
                text=fmt.format(v)
            ),
        )
        slider.set(value)
        slider.pack(fill="x", pady=(5, 0))

    def toggle(self):
        if self.expanded:
            self.body.pack_forget()
            self.expand_button.configure(image=chevron_down_icon)
        else:
            self.body.pack(
                fill="x",
                padx=14,
                pady=(0, 12)
            )
            self.expand_button.configure(image=chevron_up_icon)

        self.expanded = not self.expanded

        self.update_idletasks()
        self.master.update_idletasks()

    def test(self):
        print(
            f"Testing: {self.phrase_entry.get()} | "
            f"{self.speaker_menu.get()}"
        )

class TTSSettings(ctk.CTkFrame):

    def __init__(self, master, **kwargs):
        super().__init__(
            master,
            fg_color="transparent",
            **kwargs
        )

        self.events = []

        # Global settings
        self.global_enabled = ctk.BooleanVar(value=True)

        ctk.CTkCheckBox(
            self,
            text="Увімкнути голосові сповіщення",
            variable=self.global_enabled,
        ).pack(
            anchor="w",
            padx=15,
            pady=(0, 15)
        )

        # Events
        self.add_tts_event(
            "Активація Jarvis",
            "Фраза після розпізнавання ключового слова.",
            "Jarvis готовий до роботи!",
            speaker=1,
            speed=1.0,
            volume=80,
        )

        self.add_tts_event(
            "Виконання команди",
            "Фраза після успішного виконання команди.",
            "Команду успішно виконано.",
            speaker=1,
            speed=1.0,
            volume=80,
        )

        self.add_tts_event(
            "Команду не розпізнано",
            "Фраза, якщо Jarvis не зміг розпізнати команду.",
            "Не вдалося розпізнати команду. Повторіть, будь ласка.",
            speaker=1,
            speed=0.95,
            volume=80,
        )

        self.add_tts_event(
            "Помилка",
            "Фраза після виникнення помилки.",
            "Виникла помилка під час виконання операції.",
            speaker=3,
            speed=0.85,
            volume=100,
        )

        self.add_tts_event(
            "Запуск Jarvis",
            "Фраза після запуску асистента.",
            "Jarvis запущено.",
            speaker=1,
            speed=1.0,
            volume=80,
            enabled=False,
        )

        self.add_tts_event(
            "Завершення роботи",
            "Фраза перед завершенням роботи асистента.",
            "До зустрічі!",
            speaker=1,
            speed=1.0,
            volume=80,
            enabled=False,
        )

    def add_tts_event(self, title, description, phrase, **kwargs):
        card = TTSEventCard(
            self,
            title=title,
            description=description,
            phrase=phrase,
            **kwargs
        )
        card.pack(
            fill="x",
            padx=10,
            pady=3
        )

        self.events.append(card)