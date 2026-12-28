"""Reusable settings widgets.

Every field builds its own label, help icon and input, and exposes the same
interface: get(), set(value) and an on_change callback. Placing the field
(pack/grid) is up to the caller.
"""

import customtkinter as ctk
from ctkfontawesome import icon_to_ctkimage

from src.ui.tooltip import ToolTip
from src.ui.underlined_entry import UnderlinedEntry

question_icon = icon_to_ctkimage(
    "circle-question",
    fill="#FFFFFF",
    scale_to_width=14
)


class HelpIcon(ctk.CTkLabel):
    def __init__(self, master, help_text):
        super().__init__(
            master,
            text="",
            image=question_icon,
            cursor="hand2",
        )

        ToolTip(self, help_text)


class SectionHeader(ctk.CTkFrame):
    """Section title with an optional icon and a separator below."""

    def __init__(self, master, title, icon=None):
        super().__init__(master, fg_color="transparent")

        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", pady=(0, 8))

        if icon:
            ctk.CTkLabel(
                header,
                text="",
                image=icon,
            ).pack(side="left", padx=(0, 8))

        ctk.CTkLabel(
            header,
            text=title,
            font=ctk.CTkFont(size=16, weight="bold"),
        ).pack(side="left")

        ctk.CTkFrame(
            self,
            height=2,
            fg_color=("gray80", "gray30"),
        ).pack(fill="x")


class SettingField(ctk.CTkFrame):
    """Base class for a single setting."""

    def __init__(self, master, on_change=None):
        super().__init__(master, fg_color="transparent")

        self.on_change = on_change

    def get(self):
        raise NotImplementedError

    def set(self, value):
        """Show the value without calling on_change."""
        raise NotImplementedError

    def _notify(self):
        if self.on_change is not None:
            self.on_change()

    def _add_label(self, label, help_text=None):
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(anchor="w")

        ctk.CTkLabel(
            header,
            text=label,
            font=ctk.CTkFont(size=13),
        ).pack(side="left")

        if help_text:
            HelpIcon(header, help_text).pack(side="left", padx=(6, 0))


class CheckboxField(SettingField):
    def __init__(
        self,
        master,
        label,
        help_text=None,
        state="normal",
        on_change=None,
    ):
        super().__init__(master, on_change)

        self.variable = ctk.BooleanVar(value=False)

        ctk.CTkCheckBox(
            self,
            text=label,
            variable=self.variable,
            command=self._notify,
            state=state,
        ).pack(side="left", padx=5 if help_text else 0)

        if help_text:
            HelpIcon(self, help_text).pack(side="left", padx=(6, 0))

    def get(self):
        return self.variable.get()

    def set(self, value):
        self.variable.set(value)


class TextField(SettingField):
    def __init__(
        self,
        master,
        label,
        help_text=None,
        on_change=None,
    ):
        super().__init__(master, on_change)

        self._add_label(label, help_text)

        self.entry = UnderlinedEntry(self, font_size=14)
        self.entry.pack(fill="x")

        # Called on every edit, including paste
        self.entry.variable.trace_add("write", lambda *_: self._notify())

    def get(self):
        return self.entry.get()

    def set(self, value):
        on_change, self.on_change = self.on_change, None
        self.entry.set(value)
        self.on_change = on_change


class DropdownField(SettingField):
    """Dropdown that shows translated labels but works with internal values."""

    def __init__(
        self,
        master,
        label,
        options,
        help_text=None,
        on_change=None,
    ):
        super().__init__(master, on_change)

        self.label_by_value = dict(options)
        self.value_by_label = {
            text: value
            for value, text in options.items()
        }

        self._add_label(label, help_text)

        self.variable = ctk.StringVar()

        ctk.CTkOptionMenu(
            self,
            variable=self.variable,
            values=list(self.value_by_label),
            command=lambda _: self._notify(),
        ).pack(anchor="w", pady=7)

    def get(self):
        return self.value_by_label[self.variable.get()]

    def set(self, value):
        self.variable.set(self.label_by_value[value])


class SliderField(SettingField):
    """Slider with its current value and limits.

    With the "%" suffix the value is stored as a fraction (0.5)
    and displayed as a percentage (50%). With decimals=0 the value
    is a whole number.
    """

    def __init__(
        self,
        master,
        label,
        minimum,
        maximum,
        steps=100,
        suffix="",
        decimals=2,
        help_text=None,
        on_change=None,
    ):
        super().__init__(master, on_change)

        self.suffix = suffix
        self.decimals = decimals

        self._add_label(label, help_text)

        # Slider and current value
        slider_row = ctk.CTkFrame(self, fg_color="transparent")
        slider_row.pack(fill="x")

        self.slider = ctk.CTkSlider(
            slider_row,
            from_=minimum,
            to=maximum,
            number_of_steps=steps,
            command=self._on_slide,
        )
        self.slider.pack(side="left", fill="x", expand=True)

        self.value_label = ctk.CTkLabel(
            slider_row,
            text="",
            font=ctk.CTkFont(size=16, weight="bold"),
            text_color="gray60",
            width=50,
        )
        self.value_label.pack(side="right", padx=(10, 0))

        # Minimum and maximum values
        limits_row = ctk.CTkFrame(self, fg_color="transparent")
        limits_row.pack(fill="x", padx=7)

        ctk.CTkLabel(
            limits_row,
            text=self._format(minimum),
            font=ctk.CTkFont(size=11),
            text_color="gray60",
        ).pack(side="left")

        ctk.CTkLabel(
            limits_row,
            text=self._format(maximum),
            font=ctk.CTkFont(size=11),
            text_color="gray60",
        ).pack(side="right", padx=(0, 60))

    def get(self):
        value = self.slider.get()

        if self.decimals == 0:
            return round(value)

        return round(value, self.decimals)

    def set(self, value):
        self.slider.set(value)
        self.value_label.configure(text=self._format(value))

    def _on_slide(self, _):
        self.value_label.configure(text=self._format(self.get()))
        self._notify()

    def _format(self, value):
        if self.suffix == "%":
            return f"{value * 100:.0f}%"

        return f"{value:.{self.decimals}f}{self.suffix}"
