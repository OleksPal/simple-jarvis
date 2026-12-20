
import customtkinter as ctk
from ctkfontawesome import icon_to_ctkimage
import pyautogui
import platform
import re

from src.ui.underlined_entry import UnderlinedEntry


edit_icon = icon_to_ctkimage(
    "pen-to-square",
    fill="#FFFFFF",
    scale_to_width=14
)

record_icon = icon_to_ctkimage(
    "keyboard",
    fill="#FFFFFF",
    scale_to_width=16
)

save_icon = icon_to_ctkimage(
    "circle-check",
    fill="#FFFFFF",
    scale_to_width=16
)

cancel_icon = icon_to_ctkimage(
    "ban",
    fill="#FFFFFF",
    scale_to_width=14
)


class ShortcutRecorder(ctk.CTkFrame):

    MODIFIERS = [
        "ctrl",
        "alt",
        "shift",
        "win",
        "command"
    ]

    ALIASES = {
        "control": "ctrl",
        "windows": "win",
        "cmd": "command",
        "return": "enter",
        "del": "delete",
    }

    def __init__(
        self,
        master,
        initial_value="",
        width=350,
        on_change=None,
        **kwargs
    ):
        super().__init__(
            master,
            width=width,
            fg_color="transparent",
            **kwargs
        )

        self.shortcut = ""
        self.original_shortcut = ""
        self.recording = False
        self.manual_mode = False
        self.editing = False
        self.record_again_button = None

        self.on_change = on_change
        self.platform = platform.system()

        self.grid_columnconfigure(0, weight=1)

        # Shortcut display
        self.entry = UnderlinedEntry(
            self,
            value=initial_value or "",
            font_size=14,
        )

        self.entry.grid(
            row=0,
            column=0,
            sticky="ew",
            padx=(8, 4)
        )

        self.input = self.entry.entry

        # Manual edit button
        self.edit_button = ctk.CTkButton(
            self,
            image=edit_icon,
            text="",
            width=32,
            height=32,
            fg_color="#374151",
            hover_color="#4B5563",
            command=self.start_manual_edit
        )

        self.edit_button.grid(
            row=0,
            column=1,
            padx=3
        )

        # Record button
        self.record_button = ctk.CTkButton(
            self,
            text="",
            image=record_icon,
            width=32,
            height=32,
            fg_color="#2563EB",
            hover_color="#1D4ED8",
            command=self.start_recording
        )

        self.record_button.grid(
            row=0,
            column=2,
            padx=(3, 8)
        )

        # Validation error
        self.error_label = ctk.CTkLabel(
            self,
            text="",
            text_color="#E74C3C",
            font=ctk.CTkFont(size=11),
            anchor="w",
        )

        self.error_label.grid(
            row=1,
            column=0,
            columnspan=4,
            sticky="w",
            padx=10,
        )

        # Keyboard events
        self.input.bind(
            "<KeyPress>",
            self.on_key_press,
            add="+"
        )

        if initial_value:
            self.set(initial_value, notify=False)
        else:
            self.show_placeholder()

    # =================================
    # DISPLAY
    # =================================

    def show_placeholder(self):
        self.input.configure(state="normal")
        self.input.delete(0, "end")
        self.input.insert(0, "Відсутня комбінація клавіш")

        self.input.configure(
            state="readonly",
            text_color="gray50"
        )

    def restore_display(self):
        if self.shortcut:
            self.input.configure(state="normal")
            self.input.delete(0, "end")
            self.input.insert(0, self.shortcut)

            self.input.configure(
                state="readonly",
                text_color=("gray10", "gray90")
            )
        else:
            self.show_placeholder()

    def show_error(self, message=""):
        self.error_label.configure(text=message)

    # =================================
    # VALIDATION
    # =================================

    @classmethod
    def normalize(cls, shortcut):

        if not shortcut or not shortcut.strip():
            raise ValueError(
                "Комбінація клавіш не може бути пустою"
            )

        # Accept +, - and spaces as separators
        shortcut = re.sub(r"[\s-]+", "+", shortcut.strip())

        parts = [
            part.strip().lower()
            for part in shortcut.split("+")
        ]

        if not all(parts):
            raise ValueError(
                "Пропущено клавішу в комбінації"
            )

        normalized = []

        for part in parts:

            key = cls.ALIASES.get(part, part)

            if key not in pyautogui.KEYBOARD_KEYS:
                raise ValueError(
                    f"Клавіша не підтримується: {part}"
                )

            if key in normalized:
                raise ValueError(
                    f"Дуплікат клавіші: {part}"
                )

            normalized.append(key)

        modifiers = [
            key for key in normalized
            if key in cls.MODIFIERS
        ]

        regular_keys = [
            key for key in normalized
            if key not in cls.MODIFIERS
        ]

        if not regular_keys:
            raise ValueError(
                "Для комбінації потрібна головна клавіша"
            )

        if len(regular_keys) > 1:
            raise ValueError(
                "В комбінації може бути тільки одна головна клавіша"
            )

        ordered_modifiers = [
            key for key in cls.MODIFIERS
            if key in modifiers
        ]

        result = ordered_modifiers + regular_keys

        # Format for display: Ctrl+Alt+Shift+K
        return "+".join(
            key.capitalize() for key in result
        )
    
    # =================================
    # PUBLIC METHODS
    # =================================

    def get(self):
        return self.shortcut

    def set(self, shortcut, notify=True):

        value = self.normalize(shortcut)

        self.shortcut = value
        self.restore_display()
        self.show_error("")

        if notify and self.on_change:
            self.on_change(value)

    def clear(self):

        self.shortcut = ""
        self.original_shortcut = ""

        self.recording = False
        self.manual_mode = False

        if self.editing:
            self.exit_edit_mode()
        else:
            self.restore_display()

        self.show_error("")

        if self.on_change:
            self.on_change("")

    # =================================
    # EDITING MODE MANAGEMENT
    # =================================

    def enter_edit_mode(self, mode):

        if self.editing:
            return

        self.editing = True
        self.original_shortcut = self.shortcut

        self.manual_mode = mode == "manual"
        self.recording = mode == "recording"

        self.edit_button.grid_remove()
        self.record_button.grid_remove()

        # Apply button
        self.apply_button = ctk.CTkButton(
            self,
            text="",
            image=save_icon,
            width=32,
            height=32,
            fg_color="#16A34A",
            hover_color="#15803D",
            command=self.apply_edit,
        )

        self.apply_button.grid(
            row=0,
            column=1,
            padx=3,
        )

        # Cancel button
        self.cancel_button = ctk.CTkButton(
            self,
            text="",
            image=cancel_icon,
            width=32,
            height=32,
            fg_color="#DC2626",
            hover_color="#B91C1C",
            command=self.cancel_edit,
        )

        self.cancel_button.grid(
            row=0,
            column=2,
            padx=3,
        )

        # Rerecord button (recording mode only)
        if mode == "recording":
            self.record_again_button = ctk.CTkButton(
                self,
                text="",
                image=record_icon,
                width=32,
                height=32,
                fg_color="#2563EB",
                hover_color="#1D4ED8",
                command=self.rerecord,
            )

            # Initially hidden until first successful capture
            self.record_again_button.grid(
                row=0,
                column=3,
                padx=(3, 8),
            )
            self.record_again_button.grid_remove()

    def exit_edit_mode(self):

        self.editing = False
        self.recording = False
        self.manual_mode = False

        self.unbind_editing_events()

        self.apply_button.destroy()
        self.cancel_button.destroy()

        if self.record_again_button is not None:
            self.record_again_button.destroy()
            self.record_again_button = None

        self.edit_button.grid()
        self.record_button.grid()

        self.restore_display()
        self.show_error("")

    def unbind_editing_events(self):

        self.input.unbind("<Return>")
        self.input.unbind("<Escape>")

    # =================================
    # MANUAL EDITING
    # =================================

    def start_manual_edit(self):

        self.enter_edit_mode("manual")

        self.recording = False
        self.manual_mode = True

        self.show_error("")

        self.input.configure(
            state="normal",
            text_color=("gray10", "gray90")
        )

        self.input.delete(0, "end")
        self.input.insert(0, self.shortcut)

        self.input.focus_set()

        self.input.bind(
            "<Return>",
            self.apply_edit,
            add="+"
        )

        self.input.bind(
            "<Escape>",
            self.cancel_edit,
            add="+"
        )

    # =================================
    # RECORDING
    # =================================

    def start_recording(self):

        self.enter_edit_mode("recording")

        self.show_error("")
        self.rerecord()

    def rerecord(self):

        if not self.editing or not self.record_again_button:
            return

        self.recording = True
        self.manual_mode = False

        self.show_error("")

        self.input.configure(
            state="normal",
            text_color="gray50"
        )

        self.input.delete(0, "end")
        self.input.insert(0, "Натисність комбінацію клавіш...")

        self.input.focus_set()

    def get_modifiers(self, event):

        modifiers = []

        if self.platform == "Darwin":

            if event.state & 0x4:
                modifiers.append("ctrl")

            if event.state & 0x8:
                modifiers.append("alt")

            if event.state & 0x1:
                modifiers.append("shift")

            if event.state & 0x10:
                modifiers.append("command")

        else:

            if event.state & 0x4:
                modifiers.append("ctrl")

            if event.state & 0x20000:
                modifiers.append("alt")

            if event.state & 0x1:
                modifiers.append("shift")

            if event.state & 0x40:
                modifiers.append("win")

        return modifiers

    def on_key_press(self, event):

        if not self.editing or not self.recording:
            return

        key = event.keysym.lower()
        display_key = self.get_key_display(event)

        # Escape cancels the entire recording session
        if key == "escape":
            self.cancel_edit()
            return "break"

        # Ignore modifier-only events
        if key in (
            "control_l", "control_r",
            "shift_l", "shift_r",
            "alt_l", "alt_r",
            "meta_l", "meta_r",
            "super_l", "super_r"
        ):
            return "break"

        key_map = {
            "return": "enter",
            "prior": "pageup",
            "next": "pagedown",
            "escape": "esc",
        }

        key = key_map.get(key, key)

        modifiers = self.get_modifiers(event)

        try:

            value = self.normalize(
                "+".join(modifiers + [key])
            )

            self.input.configure(state="normal")
            self.input.delete(0, "end")
            self.input.insert(0, value)

            self.input.configure(
                state="readonly",
                text_color=("gray10", "gray90")
            )

            self.recording = False

            # Show rerecord button after successful capture
            self.record_again_button.grid()

            self.show_error("")

        except ValueError:
            self.show_error(
                "Дана клавіша не підтримується. Перемкніться на англійську розкладку."
            )

        return "break"

    # =================================
    # APPLY / CANCEL
    # =================================

    def apply_edit(self, event=None):

        try:

            value = self.normalize(
                self.input.get()
            )

            self.shortcut = value

            self.show_error("")
            self.exit_edit_mode()

            if self.on_change:
                self.on_change(value)

        except ValueError as error:

            self.show_error(str(error))
            return "break"

        return "break"

    def cancel_edit(self, event=None):

        self.shortcut = self.original_shortcut

        self.show_error("")
        self.exit_edit_mode()

        return "break"

    def get_key_display(self, event):
        """Return the actual character pressed on the active layout."""

        char = event.char

        if char and char.isprintable() and not char.isspace():
            return char

        return event.keysym
