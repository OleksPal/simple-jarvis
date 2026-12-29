from dataclasses import replace

import customtkinter as ctk
from ctkfontawesome import icon_to_ctkimage

from src.speech_config import COMMAND_PLACEHOLDER
from src.ui.fields import STRESS_MARK, DropdownField, SliderField, TextField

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

SPEAKER_OPTIONS = {
    speaker_id: f"Голос {speaker_id}"
    for speaker_id in range(10)
}

HEADER_HOVER_COLOR = ("gray85", "gray25")

STRESS_HINT = (
    f"Кнопка «а{STRESS_MARK}» додає наголос: поставте курсор "
    "одразу після наголошеної голосної та натисніть її"
)

COMMAND_NAME_HINT = (
    f"Додайте {COMMAND_PLACEHOLDER}, щоб Jarvis називав команду, "
    f"наприклад: «Виконую команду: {COMMAND_PLACEHOLDER}»"
)

# Used instead of the command name in the preview
EXAMPLE_COMMAND_NAME = "Блокнот"

PREVIEW_TEXT = "Прослухати"
PREVIEW_BUSY_TEXT = "Відтворення..."
PREVIEW_NOT_READY_TEXT = "Голос ще завантажується"


class TTSEventCard(ctk.CTkFrame):
    """Expandable card with the voice settings of one event."""

    def __init__(
        self,
        master,
        title,
        description,
        event,
        on_change=None,
        on_preview=None,
        supports_command_name=False,
    ):
        super().__init__(
            master,
            corner_radius=6,
            border_width=1,
            border_color=("gray80", "gray30"),
            fg_color="transparent",
        )

        self.event_config = event
        self.on_change = on_change
        self.on_preview = on_preview
        self.supports_command_name = supports_command_name
        self.fields = {}
        self.expanded = False

        # Header
        self.header = ctk.CTkFrame(
            self,
            fg_color="transparent",
            cursor="hand2",
        )
        # A smaller gap would cover the rounded corners of the card border
        self.header.pack(fill="x", padx=2, pady=2)

        self.enabled_variable = ctk.BooleanVar(value=event.enabled)

        checkbox = ctk.CTkCheckBox(
            self.header,
            text="",
            width=24,
            variable=self.enabled_variable,
            command=self._notify,
        )
        checkbox.pack(side="left", padx=(17, 5), pady=8)

        # Separate from the checkbox, so clicking it opens the card
        title_label = ctk.CTkLabel(self.header, text=title, cursor="hand2")
        title_label.pack(side="left")

        self.expand_icon = ctk.CTkLabel(
            self.header,
            text="",
            image=chevron_down_icon,
            width=28,
            cursor="hand2",
        )
        self.expand_icon.pack(side="right", padx=(0, 12), pady=8)

        for widget in (self.header, title_label, self.expand_icon):
            widget.bind("<Button-1>", lambda _: self.toggle())

        # The mouse leaves the row when it moves onto a widget inside it,
        # so every widget has to keep the row highlighted
        for widget in (self.header, checkbox, title_label, self.expand_icon):
            widget.bind(
                "<Enter>",
                lambda _: self._set_highlight(True),
            )
            widget.bind(
                "<Leave>",
                lambda _: self._set_highlight(False),
            )

        # Expandable content
        # The solid color covers the card highlight and stops it from redrawing
        # all the settings inside, which would make hovering slow
        self.panel = ctk.CTkFrame(
            self,
            corner_radius=0,
            fg_color=self.cget("bg_color"),
        )

        self.body = ctk.CTkFrame(self.panel, fg_color="transparent")
        self.body.pack(fill="x", padx=12, pady=(0, 10))

        ctk.CTkLabel(
            self.body,
            text=description,
            text_color="gray60",
            font=ctk.CTkFont(size=11),
            anchor="w",
        ).pack(fill="x", pady=(0, 10))

        hints = [STRESS_HINT]

        if supports_command_name:
            hints.append(COMMAND_NAME_HINT)

        self._add_field(
            "phrase",
            TextField(
                self.body,
                label="Текст повідомлення",
                hints=hints,
                stress_button=True,
                help_text=(
                    "Вимову можна змінити розділовими знаками та наголосами.\n\n"
                    "Кома або тире додає коротку паузу, крапка — довшу.\n\n"
                    "Наголос може змінити значення слова: "
                    "за\u0301мок або замо\u0301к."
                ),
            ),
        )

        self._add_field(
            "speaker_id",
            DropdownField(
                self.body,
                label="Голос",
                options=SPEAKER_OPTIONS,
                help_text=(
                    "Голос, яким Jarvis озвучує цю фразу. "
                    "Голоси 0–4 — жіночі, 5–9 — чоловічі."
                ),
            ),
        )

        self._add_field(
            "speed",
            SliderField(
                self.body,
                label="Швидкість",
                minimum=0.5,
                maximum=2.0,
                steps=30,
                suffix="x",
                help_text=(
                    "Визначає швидкість мовлення. Висота голосу не змінюється, "
                    "але на крайніх значеннях він може звучати менш природно."
                ),
            ),
        )

        self._add_field(
            "volume",
            SliderField(
                self.body,
                label="Гучність",
                minimum=0.0,
                maximum=3.0,
                steps=60,
                suffix="%",
                help_text=(
                    "Визначає гучність цієї фрази. 100% — звичайна гучність голосу. "
                    "На високих значеннях звук може спотворюватися."
                ),
            ),
        )

        self._add_field(
            "num_steps",
            SliderField(
                self.body,
                label="Якість синтезу (кроки)",
                minimum=4,
                maximum=16,
                steps=12,
                decimals=0,
                help_text=(
                    "Більше кроків покращує якість голосу, але фраза довше створюється. "
                    "Зачекати потрібно лише перед першим відтворенням фрази, "
                    "далі вона звучатиме без затримки."
                ),
            ),
        )

        self.preview_button = ctk.CTkButton(
            self.body,
            image=volume_icon,
            text=PREVIEW_TEXT,
            height=34,
            fg_color=("gray80", "#343434"),
            hover_color=("gray70", "#454545"),
            text_color=("gray10", "white"),
            command=self.preview,
        )
        self.preview_button.pack(anchor="w", pady=(12, 5))

    def get_event(self):
        return replace(
            self.event_config,
            enabled=self.enabled_variable.get(),
            **{key: field.get() for key, field in self.fields.items()},
        )

    def is_valid(self):
        event = self.get_event()

        return bool(event.phrase) or not event.enabled

    def toggle(self):
        self.expanded = not self.expanded

        if self.expanded:
            self.panel.pack(fill="x", padx=2, pady=(0, 2))
        else:
            self.panel.pack_forget()

        self.expand_icon.configure(
            image=chevron_up_icon if self.expanded else chevron_down_icon
        )

    def _set_highlight(self, active):
        """Highlight the card. The settings of an open card cover their part."""
        self.configure(
            fg_color=HEADER_HOVER_COLOR if active else "transparent"
        )

    def preview(self):
        """Play the phrase with the values shown now, without saving them."""
        if self.on_preview is None or not self.fields["phrase"].get():
            return

        event = self.get_event()

        if self.supports_command_name:
            event = replace(
                event,
                phrase=event.phrase.replace(
                    COMMAND_PLACEHOLDER,
                    EXAMPLE_COMMAND_NAME,
                ),
            )

        thread = self.on_preview(event)

        if thread is None:
            self._set_preview_state(PREVIEW_NOT_READY_TEXT, "disabled")
            self.after(2000, self._reset_preview)
            return

        self._set_preview_state(PREVIEW_BUSY_TEXT, "disabled")
        self._wait_for_preview(thread)

    def _wait_for_preview(self, thread):
        if thread.is_alive():
            self.after(200, lambda: self._wait_for_preview(thread))
        else:
            self._reset_preview()

    def _reset_preview(self):
        self._set_preview_state(PREVIEW_TEXT, "normal")

    def _set_preview_state(self, text, state):
        # The form may have been rebuilt while the phrase was playing
        if self.winfo_exists():
            self.preview_button.configure(text=text, state=state)

    def _add_field(self, key, field):
        field.set(getattr(self.event_config, key))
        field.on_change = self._notify
        field.pack(fill="x", pady=(0, 10))

        self.fields[key] = field

    def _notify(self):
        if self.on_change is not None:
            self.on_change()
