
import customtkinter as ctk
import pyautogui
import platform

from src.ui.underlined_entry import UnderlinedEntry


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
        super().__init__(master, width=width, **kwargs)

        self.shortcut = ""
        self.recording = False
        self.manual_mode = False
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
            padx=(8, 4),
            pady=8
        )

        # Access underlying CTkEntry
        self.input = self.entry.entry

        # Manual editing button
        self.edit_button = ctk.CTkButton(
            self,
            text="✎",
            width=38,
            height=38,
            command=self.start_manual_edit
        )

        self.edit_button.grid(
            row=0,
            column=1,
            padx=3,
            pady=8
        )

        # Record button
        self.record_button = ctk.CTkButton(
            self,
            text="Record",
            width=85,
            height=38,
            command=self.start_recording
        )

        self.record_button.grid(
            row=0,
            column=2,
            padx=(3, 8),
            pady=8
        )

        # Validation error
        self.error_label = ctk.CTkLabel(
            self,
            text="",
            text_color="#E74C3C",
            font=ctk.CTkFont(size=11)
        )

        self.error_label.grid(
            row=1,
            column=0,
            columnspan=4,
            sticky="w",
            padx=10,
            pady=(0, 5)
        )

        # Keyboard events
        self.input.bind(
            "<KeyPress>",
            self.on_key_press,
            add="+"
        )

        self.shortcut = ""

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
        self.input.insert(0, "No shortcut assigned")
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

    # =================================
    # VALIDATION
    # =================================

    @classmethod
    def normalize(cls, shortcut):

        if not shortcut or not shortcut.strip():
            raise ValueError("Shortcut cannot be empty")

        parts = [
            part.strip().lower()
            for part in shortcut.split("+")
        ]

        if not all(parts):
            raise ValueError("Empty key in shortcut")

        normalized = []

        for part in parts:

            key = cls.ALIASES.get(part, part)

            if key not in pyautogui.KEYBOARD_KEYS:
                raise ValueError(
                    f"Unsupported key: {part}"
                )

            if key in normalized:
                raise ValueError(
                    f"Duplicate key: {part}"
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
                "Shortcut needs a main key"
            )

        if len(regular_keys) > 1:
            raise ValueError(
                "Only one main key is allowed"
            )

        ordered_modifiers = [
            key for key in cls.MODIFIERS
            if key in modifiers
        ]

        return "+".join(
            ordered_modifiers + regular_keys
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

        self.error_label.configure(text="")

        if notify and self.on_change:
            self.on_change(value)

    def clear(self):

        self.shortcut = ""
        self.recording = False
        self.manual_mode = False

        self.restore_display()

        self.record_button.configure(
            text="Record",
            fg_color=["#3B8ED0", "#1F6AA5"]
        )

        self.error_label.configure(text="")

        if self.on_change:
            self.on_change("")

    # =================================
    # RECORDING
    # =================================

    def start_recording(self):

        self.manual_mode = False
        self.recording = True

        self.error_label.configure(text="")

        self.input.configure(state="normal")
        self.input.delete(0, "end")
        self.input.insert(0, "Press shortcut...")
        self.input.configure(
            state="readonly",
            text_color="gray50"
        )

        self.record_button.configure(
            text="Cancel",
            fg_color="#C0392B"
        )

        self.input.focus_set()

    def stop_recording(self):

        self.recording = False

        self.record_button.configure(
            text="Record",
            fg_color=["#3B8ED0", "#1F6AA5"]
        )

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

        if not self.recording:
            return

        key = event.keysym.lower()

        # Cancel recording
        if key == "escape":
            self.stop_recording()
            self.restore_display()
            return "break"

        # Clear shortcut
        if key in ("backspace", "delete"):
            self.stop_recording()
            self.clear()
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

            self.stop_recording()
            self.set(value)

        except ValueError as error:

            self.stop_recording()
            self.restore_display()

            self.error_label.configure(
                text=str(error)
            )

        return "break"

    # =================================
    # MANUAL EDITING
    # =================================

    def start_manual_edit(self):

        self.recording = False
        self.manual_mode = True

        self.error_label.configure(text="")

        self.input.configure(
            state="normal",
            text_color=("gray10", "gray90")
        )

        self.input.delete(0, "end")
        self.input.insert(0, self.shortcut)

        self.record_button.grid_remove()

        self.edit_button.configure(
            text="Save",
            command=self.save_manual
        )

        self.cancel_button = ctk.CTkButton(
            self,
            text="Cancel",
            width=70,
            height=38,
            fg_color="gray",
            command=self.cancel_manual
        )

        self.cancel_button.grid(
            row=0,
            column=3,
            padx=(3, 8),
            pady=8
        )

        self.input.focus_set()

        self.input.bind(
            "<Return>",
            self.save_manual,
            add="+"
        )

        self.input.bind(
            "<Escape>",
            self.cancel_manual,
            add="+"
        )

    def save_manual(self, event=None):

        try:

            value = self.normalize(
                self.input.get()
            )

            self.finish_manual_edit()
            self.set(value)

        except ValueError as error:

            self.error_label.configure(
                text=str(error)
            )

        return "break"

    def cancel_manual(self, event=None):

        self.finish_manual_edit()
        self.restore_display()

        return "break"

    def finish_manual_edit(self):

        self.manual_mode = False

        self.input.configure(state="readonly")

        self.input.unbind("<Return>")
        self.input.unbind("<Escape>")

        self.cancel_button.destroy()

        self.edit_button.configure(
            text="✎",
            command=self.start_manual_edit
        )

        self.record_button.grid()

        self.error_label.configure(text="")
