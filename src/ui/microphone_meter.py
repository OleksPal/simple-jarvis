
import threading

import customtkinter as ctk
import numpy as np
import sounddevice as sd


class MicrophoneMeter(ctk.CTkFrame):

    def __init__(
        self,
        master,
        device_index=None,
        sample_rate=44100,
        on_level=None,
        **kwargs,
    ):
        super().__init__(
            master,
            fg_color="transparent",
            **kwargs,
        )

        self.device_index = device_index
        self.sample_rate = sample_rate
        self.on_level = on_level

        self.audio_stream = None
        self.audio_lock = threading.Lock()

        self.audio_level = 0.0
        self.display_level = 0.0

        self.monitoring = False
        self.destroyed = False
        self.after_id = None

        self._build_ui()

        if device_index is not None:
            self.start()

    def _build_ui(self):

        ctk.CTkLabel(
            self,
            text="Перевірка мікрофона",
            font=ctk.CTkFont(
                size=13,
                weight="bold",
            ),
        ).pack(
            anchor="w",
            pady=(5, 5),
        )

        self.meter_frame = ctk.CTkFrame(
            self,
            height=14,
            corner_radius=5,
            fg_color=("gray85", "gray25"),
        )

        self.meter_frame.pack(
            fill="x",
            pady=(5, 3),
        )

        self.meter_frame.pack_propagate(False)

        self.meter = ctk.CTkProgressBar(
            self.meter_frame,
            height=14,
            corner_radius=5,
            progress_color="#22C55E",
        )

        self.meter.pack(
            fill="both",
            expand=True,
            padx=1,
            pady=1,
        )

        self.meter.set(0)

        self.status_label = ctk.CTkLabel(
            self,
            text="Очікування сигналу...",
            text_color="gray60",
            font=ctk.CTkFont(size=11),
        )

        self.status_label.pack(
            anchor="w",
            pady=(2, 0),
        )

    def start(self):

        self.stop()

        if self.device_index is None:
            self.status_label.configure(
                text="Мікрофон не вибрано",
                text_color="#EF4444",
            )
            return False

        self.destroyed = False

        with self.audio_lock:
            self.audio_level = 0.0
            self.display_level = 0.0

        def audio_callback(indata, frames, time_info, status):

            # Peak amplitude, similar to Windows endpoint metering.
            peak = float(np.max(np.abs(indata)))

            level = min(max(peak, 0.0), 1.0)

            with self.audio_lock:
                self.audio_level = level

        try:

            self.audio_stream = sd.InputStream(
                device=self.device_index,
                samplerate=self.sample_rate,
                channels=1,
                dtype="float32",

                # Approximately 100 ms at 44100 Hz.
                blocksize=max(1, int(self.sample_rate * 0.1)),

                callback=audio_callback,
            )

            self.audio_stream.start()

            self.monitoring = True

            self.status_label.configure(
                text="Слухаю...",
                text_color="gray60",
            )

            if self.after_id is None:
                self._schedule_update()

            return True

        except Exception as exc:

            self.audio_stream = None
            self.monitoring = False

            self.status_label.configure(
                text=f"Помилка мікрофона: {exc}",
                text_color="#EF4444",
            )

            return False

    def stop(self):

        self.monitoring = False

        if self.audio_stream is not None:

            try:
                self.audio_stream.stop()
                self.audio_stream.close()

            except Exception:
                pass

            self.audio_stream = None

        with self.audio_lock:
            self.audio_level = 0.0
            self.display_level = 0.0

        if hasattr(self, "meter"):
            self.meter.set(0)

    def set_device(self, device_index, sample_rate=44100):

        self.stop()

        self.device_index = device_index
        self.sample_rate = sample_rate

        return self.start()

    def _schedule_update(self):

        if self.destroyed:
            return

        if self.monitoring:

            with self.audio_lock:
                level = self.audio_level

            if self.on_level:
                self.on_level(level)

            # No artificial smoothing or averaging.
            self.display_level = level

            self.meter.set(level)

            if level < 0.01:
                color = "#22C55E"
                text = "Очікування сигналу..."

            elif level < 0.35:
                color = "#22C55E"
                text = "Низький рівень сигналу"

            elif level < 0.75:
                color = "#EAB308"
                text = "Хороший рівень сигналу"

            else:
                color = "#EF4444"
                text = "Високий рівень сигналу"

            self.meter.configure(
                progress_color=color
            )

            self.status_label.configure(
                text=text,
            )

        self.after_id = self.after(
            50,
            self._schedule_update,
        )

    def destroy(self):

        self.destroyed = True

        self.stop()

        if self.after_id is not None:

            try:
                self.after_cancel(self.after_id)
            except Exception:
                pass

            self.after_id = None

        super().destroy()
