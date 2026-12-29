import customtkinter as ctk

from src.ui.microphone_meter import MicrophoneMeter

NOT_FOUND_LABEL = "Мікрофон не знайдено"


class MicrophoneSelector(ctk.CTkFrame):
    """Microphone dropdown with a live level meter.

    The sample rate is a property of the chosen device, so it is
    always taken from the selected endpoint together with its index.
    """

    def __init__(
        self,
        master,
        microphone_id,
        get_input_endpoints,
        on_change=None,
        on_mic_level=None,
    ):
        super().__init__(master, fg_color="transparent")

        self.on_change = on_change

        try:
            endpoints = get_input_endpoints()
        except Exception as exc:
            endpoints = []
            print(f"Microphone discovery failed: {exc}")

        self.options = {
            self._get_label(endpoint): endpoint
            for endpoint in endpoints
        }

        # Use the configured microphone or fall back to the first available
        self.selected_endpoint = next(
            (
                endpoint
                for endpoint in endpoints
                if endpoint["index"] == microphone_id
            ),
            endpoints[0] if endpoints else None,
        )

        ctk.CTkLabel(
            self,
            text="Оберіть мікрофон",
            font=ctk.CTkFont(size=13, weight="bold"),
        ).pack(anchor="w", pady=(0, 5))

        self.variable = ctk.StringVar(
            value=(
                self._get_label(self.selected_endpoint)
                if self.selected_endpoint else NOT_FOUND_LABEL
            )
        )

        ctk.CTkOptionMenu(
            self,
            variable=self.variable,
            values=list(self.options) or [NOT_FOUND_LABEL],
            command=self._on_select,
            state="normal" if self.options else "disabled",
        ).pack(fill="x", pady=(0, 5))

        # Live microphone visualization
        device = self.selected_endpoint or {"index": None, "sample_rate": 44100}

        self.meter = MicrophoneMeter(
            master=self,
            device_index=device["index"],
            sample_rate=device["sample_rate"],
            on_level=on_mic_level,
        )
        self.meter.pack(fill="x", pady=(5, 0))

    @staticmethod
    def _get_label(endpoint):
        return f"{endpoint['name']} ({endpoint['index']})"

    def is_valid(self):
        if self.selected_endpoint is None:
            return False

        try:
            return (
                int(self.selected_endpoint["index"]) >= 0
                and int(self.selected_endpoint["sample_rate"]) > 0
            )
        except (KeyError, ValueError, TypeError):
            return False

    def get_values(self):
        """Return the config values defined by the selected microphone."""
        if self.selected_endpoint is None:
            return {}

        return {
            "microphone_id": self.selected_endpoint["index"],
            "sample_rate": self.selected_endpoint["sample_rate"],
        }

    def _on_select(self, label):
        endpoint = self.options.get(label)

        if endpoint is None:
            return

        self.selected_endpoint = endpoint

        self.meter.set_device(
            device_index=endpoint["index"],
            sample_rate=endpoint["sample_rate"],
        )

        if self.on_change is not None:
            self.on_change()
