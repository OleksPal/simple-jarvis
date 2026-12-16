
import customtkinter as ctk


class UnderlinedEntry(ctk.CTkFrame):
    def __init__(
        self,
        master,
        value="",
        font_size=22,
        underline_color="#808080",
        active_color="#8ab4f8",
        **kwargs,
    ):
        super().__init__(
            master,
            fg_color="transparent",
            **kwargs,
        )

        self.active_color = active_color
        self.underline_color = underline_color

        self.grid_columnconfigure(0, weight=1)

        # String variable
        self.variable = ctk.StringVar(value=value)

        # Entry container
        self.container = ctk.CTkFrame(
            self,
            fg_color="transparent",
        )
        self.container.grid(
            row=0,
            column=0,
            sticky="ew",
        )
        self.container.grid_columnconfigure(0, weight=1)

        # Standard CustomTkinter entry
        self.entry = ctk.CTkEntry(
            self.container,
            textvariable=self.variable,
            font=ctk.CTkFont(
                size=font_size,
                weight="bold",
            ),
            fg_color="transparent",
            border_width=0,
            corner_radius=0,
        )
        self.entry.grid(
            row=0,
            column=0,
            sticky="ew",
        )

        # Bottom underline
        self.underline = ctk.CTkFrame(
            self.container,
            height=2,
            fg_color=underline_color,
            corner_radius=0,
        )
        self.underline.grid(
            row=1,
            column=0,
            sticky="ew",
            pady=(2, 0),
        )

        # Focus events
        self.entry.bind(
            "<FocusIn>",
            self._on_focus_in,
        )
        self.entry.bind(
            "<FocusOut>",
            self._on_focus_out,
        )

        self._bind_shortcuts()

    def _on_focus_in(self, event=None):
        self.underline.configure(
            fg_color=self.active_color,
        )

    def _on_focus_out(self, event=None):
        self.underline.configure(
            fg_color=self.underline_color,
        )

    def _bind_shortcuts(self):
        # Access the actual tkinter.Entry inside CTkEntry
        entry = self.entry._entry

        def handle_shortcut(event):
            # Windows Ctrl key flag
            if not (event.state & 0x4):
                return

            # Windows virtual key codes (independent of keyboard layout)
            keycode = event.keycode

            if keycode == 65:  # Ctrl+A
                entry.selection_range(0, "end")
                entry.icursor("end")
                return "break"

            elif keycode == 67:  # Ctrl+C
                if entry.selection_present():
                    selected = entry.get()[
                        entry.index("sel.first"):entry.index("sel.last")
                    ]
                    entry.clipboard_clear()
                    entry.clipboard_append(selected)
                return "break"

            elif keycode == 88:  # Ctrl+X
                if entry.selection_present():
                    selected = entry.get()[
                        entry.index("sel.first"):entry.index("sel.last")
                    ]
                    entry.clipboard_clear()
                    entry.clipboard_append(selected)

                    entry.delete("sel.first", "sel.last")

                return "break"

            elif keycode == 86:  # Ctrl+V
                try:
                    clipboard_text = entry.clipboard_get()

                    if entry.selection_present():
                        entry.delete("sel.first", "sel.last")

                    entry.insert("insert", clipboard_text)

                except Exception:
                    pass

                return "break"

        # Bind directly to the underlying Tkinter Entry
        entry.bind("<KeyPress>", handle_shortcut, add="+")

    # Public interface (same as original)

    def get(self):
        return self.variable.get().strip()

    def set(self, value):
        self.variable.set(value)

    def focus(self):
        self.entry.focus_set()
