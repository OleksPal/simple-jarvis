from dataclasses import replace

import customtkinter as ctk
from ctkfontawesome import icon_to_ctkimage

from src.speech_config import COMMAND_EVENT, COMMAND_PLACEHOLDER
from src.ui.fields import STRESS_MARK, DropdownField, SliderField, TextField

volume_icon = icon_to_ctkimage(
    "volume",
    fill="#FFFFFF",
    scale_to_width=12
)

SPEAKER_OPTIONS = {
    speaker_id: f"Голос {speaker_id}"
    for speaker_id in range(10)
}

BORDER_COLOR = ("gray80", "gray30")
HOVER_COLOR = ("gray85", "gray25")
SELECTED_COLOR = ("gray80", "gray30")

STRESS_HINT = f"Кнопка «а{STRESS_MARK}» ставить наголос на голосну перед курсором"

COMMAND_NAME_HINT = (
    f"Додайте {COMMAND_PLACEHOLDER}, щоб Jarvis називав команду, "
    f"наприклад: «Виконую команду: {COMMAND_PLACEHOLDER}»"
)

# Used instead of the command name in the preview
EXAMPLE_COMMAND_NAME = "Блокнот"

PREVIEW_TEXT = "Прослухати"
PREVIEW_BUSY_TEXT = "Відтворення..."
PREVIEW_NOT_READY_TEXT = "Голос ще завантажується"


class TTSEventRow(ctk.CTkFrame):
    """Event in the list: turns the event on or off and opens its settings."""

    def __init__(self, master, title, enabled, on_select, on_change):
        super().__init__(
            master,
            corner_radius=6,
            fg_color="transparent",
            cursor="hand2",
        )

        self.selected = False
        self.hovered = False

        self.enabled_variable = ctk.BooleanVar(value=enabled)

        checkbox = ctk.CTkCheckBox(
            self,
            text="",
            width=24,
            variable=self.enabled_variable,
            command=on_change,
        )
        checkbox.pack(side="left", padx=(10, 5), pady=6)

        # Separate from the checkbox, so clicking it selects the event
        title_label = ctk.CTkLabel(self, text=title, cursor="hand2")
        title_label.pack(side="left", padx=(0, 10))

        for widget in (self, title_label):
            widget.bind("<Button-1>", lambda _: on_select())

        # The mouse leaves the row when it moves onto a widget inside it,
        # so every widget has to keep the row highlighted
        for widget in (self, checkbox, title_label):
            widget.bind("<Enter>", lambda _: self._set_hovered(True))
            widget.bind("<Leave>", lambda _: self._set_hovered(False))

    def is_enabled(self):
        return self.enabled_variable.get()

    def set_selected(self, selected):
        self.selected = selected
        self._update_color()

    def _set_hovered(self, hovered):
        self.hovered = hovered
        self._update_color()

    def _update_color(self):
        if self.selected:
            color = SELECTED_COLOR
        elif self.hovered:
            color = HOVER_COLOR
        else:
            color = "transparent"

        if self.cget("fg_color") != color:
            self.configure(fg_color=color)


class TTSEventPanel(ctk.CTkFrame):
    """Voice settings of one event."""

    # Field name -> row, column and the number of columns it takes
    LAYOUT = {
        "phrase": (1, 0, 2),
        "speaker_id": (2, 0, 1),
        "num_steps": (2, 1, 1),
        "speed": (3, 0, 1),
        "volume": (3, 1, 1),
    }

    def __init__(
        self,
        master,
        description,
        event,
        on_change,
        on_preview=None,
        supports_command_name=False,
    ):
        super().__init__(master, fg_color="transparent")

        self.event_config = event
        self.on_change = on_change
        self.on_preview = on_preview
        self.supports_command_name = supports_command_name
        self.fields = {}

        self.grid_columnconfigure((0, 1), weight=1, uniform="fields")

        ctk.CTkLabel(
            self,
            text=description,
            text_color="gray60",
            font=ctk.CTkFont(size=11),
            anchor="w",
        ).grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 5))

        hints = [STRESS_HINT]

        if supports_command_name:
            hints.append(COMMAND_NAME_HINT)

        self._add_field(
            "phrase",
            TextField(
                self,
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
                self,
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
                self,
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
                self,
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
                self,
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
            self.fields["phrase"].row,
            image=volume_icon,
            text=PREVIEW_TEXT,
            height=28,
            fg_color=("gray80", "#343434"),
            hover_color=("gray70", "#454545"),
            text_color=("gray10", "white"),
            command=self.preview,
        )
        # The gap separates it from the stress button, which edits the text
        self.preview_button.pack(side="left", padx=(24, 0))

    def get_event(self, enabled):
        return replace(
            self.event_config,
            enabled=enabled,
            **{key: field.get() for key, field in self.fields.items()},
        )

    def preview(self):
        """Play the phrase with the values shown now, without saving them."""
        if self.on_preview is None or not self.fields["phrase"].get():
            return

        event = self.get_event(enabled=True)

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
        row, column, columnspan = self.LAYOUT[key]

        field.set(getattr(self.event_config, key))
        field.on_change = self.on_change
        field.grid(
            row=row,
            column=column,
            columnspan=columnspan,
            sticky="new",
            padx=(0 if column == 0 else 10, 0),
            pady=(0, 10),
        )

        self.fields[key] = field


class TTSSettings(ctk.CTkFrame):
    """List of events on the left, settings of the selected one on the right."""

    def __init__(self, master, titles, events, on_change, on_preview=None):
        """titles: event name -> title and description."""
        super().__init__(
            master,
            corner_radius=6,
            border_width=1,
            border_color=BORDER_COLOR,
            fg_color="transparent",
        )

        self.rows = {}
        self.panels = {}

        self.grid_columnconfigure(2, weight=1)

        event_list = ctk.CTkFrame(self, fg_color="transparent")
        event_list.grid(row=0, column=0, sticky="n", padx=8, pady=8)

        ctk.CTkFrame(
            self,
            width=1,
            height=1,
            corner_radius=0,
            fg_color=BORDER_COLOR,
        ).grid(row=0, column=1, sticky="ns", pady=1)

        for name, (title, description) in titles.items():
            row = TTSEventRow(
                event_list,
                title=title,
                enabled=events[name].enabled,
                on_select=lambda name=name: self.select(name),
                on_change=on_change,
            )
            row.pack(fill="x", pady=1)

            panel = TTSEventPanel(
                self,
                description=description,
                event=events[name],
                on_change=on_change,
                on_preview=on_preview,
                supports_command_name=name == COMMAND_EVENT,
            )

            self.rows[name] = row
            self.panels[name] = panel

        self.select(next(iter(titles)))

    def select(self, selected_name):
        for name, row in self.rows.items():
            row.set_selected(name == selected_name)

        # Hidden panels keep their unsaved changes
        for name, panel in self.panels.items():
            if name == selected_name:
                panel.grid(row=0, column=2, sticky="new", padx=14, pady=10)
            else:
                panel.grid_forget()

    def get_events(self):
        return {
            name: panel.get_event(self.rows[name].is_enabled())
            for name, panel in self.panels.items()
        }

    def is_valid(self):
        return all(
            event.phrase or not event.enabled
            for event in self.get_events().values()
        )
