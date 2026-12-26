
import logging
import queue
import customtkinter as ctk
from ctkfontawesome import icon_to_ctkimage
from datetime import datetime

broom_icon = icon_to_ctkimage(
    "broom",
    fill="#FFFFFF",
    scale_to_width=22
)

class QueueLogHandler(logging.Handler):
    """Send formatted log records to a thread-safe queue."""

    def __init__(self, log_queue):
        super().__init__()
        self.log_queue = log_queue

    def emit(self, record):
        try:
            timestamp = datetime.fromtimestamp(
                record.created
            ).strftime("%d-%m-%Y %H:%M:%S")

            self.log_queue.put(
                (timestamp, record.levelname, record.getMessage())
            )
        except Exception:
            self.handleError(record)

class LogConsole(ctk.CTkFrame):
    COLORS = {
        "DEBUG":    "#60A5FA",  # Blue
        "INFO":     "#4ADE80",  # Green
        "WARNING":  "#FBBF24",  # Yellow
        "ERROR":    "#F87171",  # Red
        "CRITICAL": "#C084FC",  # Purple
    }

    def __init__(self, master, logger, **kwargs):
        super().__init__(
            master,
            fg_color="#1E1E1E",
            **kwargs,
        )

        self.logger = logger
        self.log_queue = queue.Queue()
        self._destroyed = False
        self._after_id = None

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # Terminal container
        terminal = ctk.CTkFrame(
            self,
            fg_color="#111827",
            corner_radius=12,
            border_width=0,
        )

        terminal.grid(
            row=0,
            column=0,
            sticky="nsew",
            padx=10,
            pady=(0, 10),
        )

        terminal.grid_columnconfigure(0, weight=1)
        terminal.grid_rowconfigure(0, weight=1)

        # Terminal output
        self.textbox = ctk.CTkTextbox(
            terminal,
            fg_color="#111827",
            text_color="#E5E7EB",
            font=ctk.CTkFont(
                family="Consolas",
                size=16,
            ),
            wrap="none",
            activate_scrollbars=True,
            corner_radius=8,
        )

        self.textbox.grid(
            row=0,
            column=0,
            sticky="nsew",
        )

        # Floating clear button (inside terminal)
        ctk.CTkButton(
            terminal,
            text="",
            image=broom_icon,
            width=32,
            height=36,
            command=self.clear,
            fg_color="transparent",
            hover_color="#1F2937",
            corner_radius=10,
            border_width=0,
        ).place(
            relx=1.0,
            x=-15,
            y=5,
            anchor="ne",
        )

        # Configure colors for each logging level
        for level, color in self.COLORS.items():
            self.textbox.tag_config(
                level,
                foreground=color,
            )

        self.textbox.tag_config(
            "timestamp",
            foreground="#9CA3AF",
        )
        
        self.textbox.tag_config(
            "message",
            foreground="#E5E7EB",
        )

        self.textbox.configure(state="disabled")

        # Connect this console to the existing logger
        self.handler = QueueLogHandler(self.log_queue)
        self.handler.setLevel(logging.DEBUG)
        self.handler.setFormatter(
            logging.Formatter(
                fmt="%(asctime)s %(message)s",
                datefmt="%d-%m-%Y %H:%M:%S",
            )
        )

        self.logger.addHandler(self.handler)

        # Start reading queued records on Tkinter's main thread
        self._poll_logs()

    def _poll_logs(self):
        if self._destroyed:
            return

        try:
            messages = []

            while True:
                try:
                    messages.append(self.log_queue.get_nowait())
                except queue.Empty:
                    break

            if messages:
                # Save current scroll positions
                x_pos = self.textbox.xview()
                y_pos = self.textbox.yview()

                was_at_bottom = y_pos[1] >= 0.999

                self.textbox.configure(state="normal")

                for timestamp, level, message in messages:
                    self.textbox.insert("end", f"[{level}] ", (level,))
                    self.textbox.insert("end", f"{timestamp} ", ("timestamp",))
                    self.textbox.insert("end", message + "\n", ("message",))

                # Restore horizontal scrolling
                self.textbox.xview_moveto(x_pos[0])

                if was_at_bottom:
                    self.textbox.see("end")
                else:
                    self.textbox.yview_moveto(y_pos[0])

                self.textbox.configure(state="disabled")

        finally:
            if not self._destroyed:
                self._after_id = self.after(100, self._poll_logs)

    def clear(self):
        """Clear displayed messages without deleting log files."""
        self.textbox.configure(state="normal")
        self.textbox.delete("1.0", "end")
        self.textbox.configure(state="disabled")

    def destroy(self):
        """Detach the handler when the console is destroyed."""
        self._destroyed = True

        if self._after_id is not None:
            try:
                self.after_cancel(self._after_id)
            except Exception:
                pass

        self.logger.removeHandler(self.handler)
        self.handler.close()

        super().destroy()
