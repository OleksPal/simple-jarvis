
import customtkinter as ctk


class ToolTip:
    def __init__(self, widget, text, delay=500):
        self.widget = widget
        self.text = text
        self.delay = delay

        self.tooltip = None
        self.after_id = None

        widget.bind("<Enter>", self.schedule_show, add="+")
        widget.bind("<Leave>", self.hide, add="+")
        widget.bind("<ButtonPress>", self.hide, add="+")

    def schedule_show(self, event=None):
        self.cancel_schedule()

        self.after_id = self.widget.after(
            self.delay,
            self.show,
        )

    def show(self):
        if self.tooltip is not None:
            return

        if not self.widget.winfo_exists():
            return

        x = self.widget.winfo_rootx() + 15
        y = self.widget.winfo_rooty() + self.widget.winfo_height() + 5

        self.tooltip = ctk.CTkToplevel(self.widget)
        self.tooltip.wm_overrideredirect(True)
        self.tooltip.attributes("-topmost", True)

        self.tooltip.geometry(f"+{x}+{y}")

        label = ctk.CTkLabel(
            self.tooltip,
            text=self.text,
            fg_color="#252525",
            text_color="#FFFFFF",
            corner_radius=6,
            padx=10,
            pady=6,
            font=ctk.CTkFont(size=12),
            wraplength=250,
            justify="left",
        )

        label.pack()

    def hide(self, event=None):
        self.cancel_schedule()

        if self.tooltip is not None:
            self.tooltip.destroy()
            self.tooltip = None

    def cancel_schedule(self):
        if self.after_id is not None:
            try:
                self.widget.after_cancel(self.after_id)
            except Exception:
                pass

            self.after_id = None
