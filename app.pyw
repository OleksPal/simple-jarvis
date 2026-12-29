import sys

from src.single_instance import acquire_single_instance, is_show_requested

# Checked before the other imports, because they take several seconds
if __name__ == "__main__" and not acquire_single_instance():
    sys.exit()

import customtkinter as ctk
from ctkfontawesome import icon_to_ctkimage
from pathlib import Path
import threading
import queue
import pystray
import os
from PIL import Image, ImageDraw

from src.ui.command_row import CommandRow
from src.ui.command_settings import CommandSettings
from src.ui.app_settings import AppSettings
from src.check_microphone import get_input_endpoints
from src.command_manager import load_commands, load_enabled_commands, save_commands, get_phrases
from src.logger import setup_logger
from dataclasses import asdict, replace
from src.config_store import ConfigStore
from src.speech_config import COMMAND_EVENT
from src.tts import remove_phrases, remove_unused_command_phrases, speak
from src.ui.log_console import LogConsole
from src.ui.assistant_control import AssistantControl

import src.init_utils as init_utils
from src.utils import create_shortcut, delete_shortcut

logger = setup_logger()

COMMANDS_PATH = Path("config/commands.json")
CONFIG_PATH = Path("config/jarvis.config.json")
VAD_PATH = Path("resources/vad/silero_vad.jit")

ACTION_MAP = {
    "Відкрити файл": "open_file",
    "Закрити файл": "close_file",
    "Відкрити посилання": "open_url",
    "Комбінація клавіш": "execute_shortcut",
    "Закрити Jarvis": "close_jarvis",
}

add_icon = icon_to_ctkimage(
    "plus",
    fill="#FFFFFF",
    scale_to_width=14
)

class App(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("Jarvis")
        self.geometry("950x600")
        self.minsize(950, 600)

        self.protocol("WM_DELETE_WINDOW", self.hide_to_tray)
        self.tray_icon = None
        self.overlay_visible = False

        # Application state
        self.enabled_commands = load_enabled_commands(COMMANDS_PATH)
        self.commands_for_edit = load_commands(COMMANDS_PATH)
        self.rows = {}
        self.selected_command = None
        self.command_mode_active = False

        self.config = init_utils.load_setup(CONFIG_PATH)
        self.config_store = ConfigStore(self.config)

        # Create tabs
        # Main container
        self.main_container = ctk.CTkFrame(
            self,
            fg_color="transparent",
        )

        self.main_container.pack(
            fill="both",
            expand=True,
            padx=10,
            pady=5,
        )

        self.main_container.grid_columnconfigure(0, weight=1)
        self.main_container.grid_rowconfigure(1, weight=1)

        # Create tabs
        self.tabview = ctk.CTkTabview(
            self.main_container,
            corner_radius=10,
            border_width=1,
            fg_color="#1E1E1E",

            segmented_button_font=ctk.CTkFont(
                family="Arial",
                size=15,
                weight="bold",
            ),

            segmented_button_fg_color="#1E1E1E",
            segmented_button_selected_color="#2563EB",
            segmented_button_selected_hover_color="#1D4ED8",
            segmented_button_unselected_color="#2B2B2B",
            segmented_button_unselected_hover_color="#3B3B3B",

            text_color="#FFFFFF",
            anchor="nw",
        )

        self.tabview.grid(
            row=1,
            column=0,
            sticky="nsew",
        )

        self.tabview._segmented_button.configure(
            font=ctk.CTkFont(
                family="Arial",
                size=15,
                weight="bold",
            )
        )

        self.command_center_tab = self.tabview.add("Журнал")
        self.commands_tab = self.tabview.add("Команди")
        self.settings_tab = self.tabview.add("Налаштування")

        # Assistant control ABOVE all tabs
        self.assistant_control = AssistantControl(
            master=self.main_container,
            on_start=self.start_assistant,
            on_stop=self.stop_assistant,
            on_manual_command=self.request_manual_command,
        )
        self.assistant_control.overlay_toolbar.on_visibility_change = (
            self._on_overlay_visibility_change
        )

        self.assistant_control.grid(
            row=0,
            column=0,
            sticky="ew",
            pady=5,
        )

        # Build the interface
        self._configure_layout()
        self._create_command_list()
        self._create_command_settings_panel()
        self._create_settings_panel()

        # Populate command list
        for name, data in self.commands_for_edit.items():
            self._create_command_row(name, data)

        # Select the first command
        if self.commands_for_edit:
            self.select_command(next(iter(self.commands_for_edit)))

        # Create the live log console
        self.log_console = LogConsole(
            master=self.command_center_tab,
            logger=logger,
        )
        self.log_console.pack(
            fill="both",
            expand=True,
            padx=10
        )

        # Assistant state
        self.assistant_thread = None
        self.launch_announced = False
        self.outdated_tts_events = set()
        self.assistant_running = False
        self.restart_requested = False

        # A new event is created for every execution.
        self.assistant_stop_event = threading.Event()
        self.assistant_events = queue.Queue()
        self.command_request_event = threading.Event()

        # Persistent resources, reused across Start/Stop cycles.
        self.assistant_resources = {
            "vad_model": None,
            "speech_model": None,
            "speech_model_size": None,
            "speech_device": None,
            "voice": None,
            "tts_use_cuda": None,
            "resolver_model": None,
            "wakeword_model": None,
            "command_resolver_threshold": 0.8,
        }

        threading.Thread(
            target=self.create_tray_icon,
            daemon=True
        ).start()

        # Start the assistant after the GUI has had time to appear.
        self.after(100, self.start_assistant)

        # Poll status messages on the Tkinter main thread.
        self.after(100, self._process_assistant_events)
    
    def _configure_layout(self):
        self.commands_tab.grid_columnconfigure(0, weight=0, minsize=290)
        self.commands_tab.grid_columnconfigure(1, weight=1)
        self.commands_tab.grid_rowconfigure(0, weight=1)
    
    def _create_command_list(self):
        self.command_container = ctk.CTkFrame(
            self.commands_tab,
            width=290,
            fg_color="transparent",
            corner_radius=12,
            border_width=1,
            border_color="#4B5563",
        )

        self.command_container.grid(
            row=0,
            column=0,
            sticky="nsew",
            padx=10,
            pady=10,
        )

        self.command_container.grid_columnconfigure(0, weight=1)
        self.command_container.grid_rowconfigure(2, weight=1)

        # Command name filter (outside scrollable frame)
        self.command_filter_entry = ctk.CTkEntry(
            self.command_container,
            fg_color="transparent",
            placeholder_text="Пошук команд...",
        )

        self.command_filter_entry.grid(
            row=0,
            column=0,
            sticky="ew",
            padx=5,
            pady=(5, 10),
        )

        self.command_filter_entry.bind(
            "<KeyRelease>",
            self.filter_commands,
        )

        # Add command button (outside scrollable frame)
        self.add_command_button = ctk.CTkButton(
            self.command_container,
            text="Додати нову команду",
            image=add_icon,
            command=self.add_new_command,
        )

        self.add_command_button.grid(
            row=1,
            column=0,
            sticky="ew",
            padx=5,
            pady=(0, 10),
        )

        # Scrollable command list (below the controls)
        self.command_list = ctk.CTkScrollableFrame(
            self.command_container,
            fg_color="transparent",
        )

        self.command_list.grid(
            row=2,
            column=0,
            sticky="nsew",
            padx=5,
            pady=(0, 5),
        )
    
    def _create_settings_panel(self):
        self.settings_container = ctk.CTkFrame(
            self.settings_tab,
            fg_color="transparent",
        )

        self.settings_container.pack(
            fill="both",
            expand=True,
            padx=10,
            pady=10,
        )

        self.settings_view = AppSettings(
            master=self.settings_container,
            on_save=self.save_config,
            get_input_endpoints=get_input_endpoints,
            on_mic_level=self.assistant_control.overlay_toolbar.update_mic_level,
            on_tts_preview=self.preview_tts,
        )

        self.settings_view.pack(
            fill="both",
            expand=True,
        )

        self.settings_view.show_settings(self.config)

    def _create_command_settings_panel(self):
        self.settings_container = ctk.CTkFrame(
            self.commands_tab,
            fg_color="transparent",
            corner_radius=12,
        )

        self.settings_container.grid(
            row=0,
            column=1,
            sticky="nsew",
            padx=(0, 10),
            pady=5,
        )

        self.settings_container.grid_rowconfigure(0, weight=1)
        self.settings_container.grid_columnconfigure(0, weight=1)

        self.settings_panel = CommandSettings(
            self.settings_container,
            on_create=self.create_command,
            on_edit=self.edit_command,
            on_delete=self.delete_command,
        )

        self.settings_panel.pack(
            fill="both",
            expand=True
        )

    def select_command(self, name):
        self.selected_command = name

        for row_name, row in self.rows.items():
            row.set_selected(row_name == name)

        self.show_settings(name)

    def toggle_command(self, name, enabled):
        self.commands_for_edit[name]["action"]["enabled"] = enabled

        save_commands(COMMANDS_PATH, self.commands_for_edit)

        self.enabled_commands = load_enabled_commands(COMMANDS_PATH)

        if self.selected_command == name:
            self.show_settings(name)

        self.restart_assistant_if_running()

    def show_settings(self, name):
        command = self.commands_for_edit[name]
        self.settings_panel.show_settings(name, command)

    def add_new_command(self):
        # Deselect the currently selected command
        for row in self.rows.values():
            row.set_selected(False)

        self.selected_command = None

        # Display the empty settings view
        self.settings_panel.show_empty_settings()

    def _create_command_row(self, name, command):
        action = command["action"]

        row = CommandRow(
            master=self.command_list,
            name=name,
            description=self.key_to_action(action["type"]),
            enabled=action.get("enabled", True),
            on_select=self.select_command,
            on_toggle=self.toggle_command,
        )

        row.pack(fill="x", pady=1)
        self.rows[name] = row

        return row

    def create_command(self, name, command):
        name = name.strip()

        if not name:
            return False

        if name in self.commands_for_edit:
            return False

        self.commands_for_edit[name] = command
        save_commands(COMMANDS_PATH, self.commands_for_edit)

        self._create_command_row(name, command)

        self.select_command(name)

        self.restart_assistant_if_running()
        return True
    
    def edit_command(self, old_name, new_name, command):
        new_name = new_name.strip()

        if not new_name or old_name not in self.commands_for_edit:
            return False

        if new_name != old_name and new_name in self.commands_for_edit:
            return False

        # Preserve command order
        updated_commands = {
            (new_name if name == old_name else name):
                (command if name == old_name else data)
            for name, data in self.commands_for_edit.items()
        }

        old_row = self.rows[old_name]

        if new_name == old_name:
            # Update the existing row without destroying it
            old_row.update_content(
                name=new_name,
                description=self.key_to_action(
                    command["action"]["type"]
                ),
            )
            old_row.set_enabled(
                command["action"].get("enabled", True)
            )

        else:
            # A renamed command needs a new row with the new callback identity
            old_row.destroy()
            self.rows.pop(old_name)

            self._create_command_row(new_name, command)

            # Restore the original visual order
            for row in self.rows.values():
                row.pack_forget()

            for name in updated_commands:
                self.rows[name].pack(fill="x", pady=3)

        self.commands_for_edit = updated_commands

        save_commands(COMMANDS_PATH, self.commands_for_edit)
        self.select_command(new_name)

        self.restart_assistant_if_running()
        return True

    def delete_command(self, name):
        if not name:
            return

        if name in self.commands_for_edit:
            del self.commands_for_edit[name]

            # Remove the old entry and its row
            old_row = self.rows.pop(name, None)
            if old_row:
                old_row.destroy()

            if self.commands_for_edit:
                self.select_command(next(iter(self.commands_for_edit)))
            else:
                self.selected_command = None
                self.settings_panel.show_empty_settings()

            save_commands(COMMANDS_PATH, self.commands_for_edit)
            self.restart_assistant_if_running()
        else:
            return
    
    def filter_commands(self, event=None):
        query = self.command_filter_entry.get().strip().casefold()

        # Hide all command rows
        for row in self.rows.values():
            row.pack_forget()

        # Show matching rows in their original order
        for name in self.commands_for_edit:
            if query in name.casefold():
                self.rows[name].pack(fill="x", pady=3)

    
    def start_assistant(self):
        self.command_request_event.clear()

        # Never launch a second worker while the previous one is alive.
        if self.assistant_thread and self.assistant_thread.is_alive():
            return

        # A fresh event is essential for each new execution.
        self.assistant_stop_event = threading.Event()
        stop_event = self.assistant_stop_event

        self.assistant_running = True

        self.assistant_thread = threading.Thread(
            target=self._assistant_worker,
            args=(stop_event,),
            daemon=True,
            name="JarvisAssistant",
        )
        self.assistant_thread.start()

    def restart_assistant_if_running(self):
        """Restart the loop after the current worker exits."""

        # Don't automatically start the assistant if it is stopped.
        if not self.assistant_running:
            return

        if self.assistant_thread and self.assistant_thread.is_alive():
            self.restart_requested = True
            self.assistant_stop_event.set()
        else:
            self.start_assistant()
    
    def _get_assistant_resources(self, config, stop_event):
        resources = self.assistant_resources

        def should_stop():
            return stop_event.is_set()

        # VAD: never reload unless missing.
        if resources["vad_model"] is None:
            resources["vad_model"] = init_utils.setup_vad(VAD_PATH)

        if should_stop():
            return None

        # Whisper: reload only if size or device changed.
        desired_size = config.model_size
        desired_device = "cuda" if config.use_cuda else "cpu"

        whisper_changed = (
            resources["speech_model"] is None
            or resources["speech_model_size"] != desired_size
            or resources["speech_device"] != desired_device
        )

        if whisper_changed:
            logger.info("Ініціалізація Whisper моделі...")

            # Remove old model before allocating the new one.
            old_model = resources["speech_model"]

            resources["speech_model"] = None
            resources["speech_model_size"] = None
            resources["speech_device"] = None

            del old_model

            init_utils.cleanup_memory()

            if should_stop():
                return None

            new_model = init_utils.setup_speech_recognition(
                desired_size,
                config.use_cuda,
            )

            if should_stop():
                del new_model
                init_utils.cleanup_memory()
                return None

            resources["speech_model"] = new_model
            resources["speech_model_size"] = desired_size
            resources["speech_device"] = desired_device

        if should_stop():
            return None

        # TTS: reload only when the device changes.
        if (
            resources["voice"] is None
            or resources["tts_use_cuda"] != config.use_cuda
        ):
            # Free the old voice before loading the new one.
            resources["voice"] = None
            init_utils.cleanup_memory()

            new_voice = init_utils.setup_tts(config.use_cuda)

            if should_stop():
                del new_voice
                init_utils.cleanup_memory()
                return None

            resources["voice"] = new_voice
            resources["tts_use_cuda"] = config.use_cuda

        # The previous run could still be recording a phrase with the old
        # settings when they were changed, so remove these recordings again.
        while self.outdated_tts_events:
            remove_phrases([self.outdated_tts_events.pop()])

        # Only missing phrases are generated.
        init_utils.setup_tts_phrases(
            resources["voice"],
            config,
            should_stop,
        )

        if should_stop():
            return None

        # Semantic resolver: reuse.
        if resources["resolver_model"] is None:
            resources["resolver_model"] = (
                init_utils.setup_sentence_transformer()
            )

        resources["command_resolver_threshold"] = config.command_resolver_threshold

        if should_stop():
            return None

        # Wakeword detector: reuse.
        if resources["wakeword_model"] is None:
            resources["wakeword_model"] = init_utils.setup_wake_word()

        return resources

    def _assistant_worker(self, stop_event):
        failed = False

        try:
            self.assistant_events.put(("status", "Ініціалізація..."))

            config = self.config

            resources = self._get_assistant_resources(
                config,
                stop_event,
            )

            # Stop may have been requested during model initialization.
            if resources is None or stop_event.is_set():
                return

            # Rebuild command phrases for each run, since commands may
            # have been added, edited, or deleted in the UI.
            commands = load_enabled_commands(COMMANDS_PATH)
            phrases = get_phrases(commands)

            # Turned off commands keep their recordings.
            remove_unused_command_phrases(
                COMMAND_EVENT,
                load_commands(COMMANDS_PATH),
            )

            encoded_options = init_utils.setup_encoded_phrases(
                resources["resolver_model"],
                phrases,
            )

            if stop_event.is_set():
                return

            # Announce only the app launch, not every assistant restart.
            if not self.launch_announced:
                self.launch_announced = True
                init_utils.speak_event(resources["voice"], config, "standby")

            self.assistant_events.put(("status", "Слухаю"))

            init_utils.start_loop(
                config_store=self.config_store,
                speech_recognition_model=resources["speech_model"],
                wakeword_model=resources["wakeword_model"],
                resolver_model=resources["resolver_model"],
                vad_model=resources["vad_model"],
                encoded_options=encoded_options,
                commands=commands,
                voice=resources["voice"],
                stop_event=stop_event,
                status_callback=self._report_status,
                command_event=self.command_request_event,
                command_mode_callback=self._report_command_mode,
                recognized_text_callback=self._report_recognized_text,
            )

        except Exception:
            failed = True
            logger.exception("Assistant failed")
            self._speak_error()

        finally:
            self.assistant_running = False
            self.assistant_events.put(("command_mode", False))
            self.assistant_events.put((
                "status",
                "Помилка" if failed else "Зупинено",
            ))


    def _speak_error(self):
        voice = self.assistant_resources["voice"]

        # The failure may have happened before the voice was loaded.
        if voice is None:
            return

        try:
            init_utils.speak_event(voice, self.config, "error")
        except Exception:
            logger.exception("Failed to speak the error phrase")

    def stop_assistant(self):
        if self.assistant_thread and self.assistant_thread.is_alive():
            self.assistant_events.put(("status", "Зупиняюсь..."))
            self.assistant_stop_event.set()

    def _report_status(self, status):
        """Called by the assistant worker thread."""
        self.assistant_events.put(("status", status))

    def _process_assistant_events(self):
        """Update Tkinter widgets only on the main thread."""
        if is_show_requested():
            self.restore_window()

        try:
            while True:
                event_type, value = self.assistant_events.get_nowait()

                if event_type == "status":
                    self.assistant_control.set_status(value)

                elif event_type == "command_mode":
                    self.command_mode_active = value
                    self.assistant_control.overlay_toolbar.set_command_mode(value)

                elif event_type == "recognized_text":
                    self.assistant_control.overlay_toolbar.set_recognized_text(value)

        except queue.Empty:
            pass

        if (
            self.restart_requested
            and (
                self.assistant_thread is None
                or not self.assistant_thread.is_alive()
            )
        ):
            self.restart_requested = False
            self.start_assistant()

        self.after(100, self._process_assistant_events)

    @staticmethod
    def _get_tts_phrases(config):
        """Return the parameters of every phrase that needs generated audio."""
        if not config.tts_enabled:
            return set()

        return {
            (name, event.phrase, event.speaker_id, event.num_steps)
            for name, event in config.tts_events.items()
            if event.enabled
        }

    @staticmethod
    def _get_outdated_tts_events(old, new):
        """Return the events whose recording no longer matches the settings."""

        def get_recording_settings(event):
            # These don't affect the recorded audio
            return replace(event, enabled=True, volume=1.0, speed=1.0)

        return {
            name
            for name, event in new.tts_events.items()
            if get_recording_settings(event)
            != get_recording_settings(old.tts_events[name])
        }

    def preview_tts(self, event):
        """Play the event phrase in the background, or return None if not ready."""
        voice = self.assistant_resources["voice"]

        if voice is None:
            return None

        def play():
            try:
                speak(
                    voice,
                    event.phrase,
                    event.speed,
                    event.volume,
                    event.speaker_id,
                    event.num_steps,
                )
            except Exception:
                logger.exception("TTS preview failed")

        thread = threading.Thread(target=play, daemon=True, name="TTSPreview")
        thread.start()

        return thread

    def requires_restart(self, old, new):
        """Check whether the running loop needs to restart."""

        return any((
            # Audio input configuration
            old.microphone_id != new.microphone_id,
            old.sample_rate != new.sample_rate,

            # Whisper model configuration
            old.model_size != new.model_size,
            old.use_cuda != new.use_cuda,

            # Some voice phrases have to be generated
            self._get_tts_phrases(new) - self._get_tts_phrases(old),
        ))

    @staticmethod
    def action_to_key(action_name):
        """Convert display name to internal key."""
        return ACTION_MAP.get(action_name)

    @staticmethod
    def key_to_action(action_key):
        """Convert internal key to display name."""
        return {value: key for key, value in ACTION_MAP.items()}.get(action_key)

    def hide_to_tray(self):
        # Hide the window instead of closing it
        self.withdraw()

    def create_tray_icon(self):
        # Create a simple tray icon image
        image = Image.new("RGB", (64, 64), (30, 144, 255))
        draw = ImageDraw.Draw(image)
        draw.ellipse((12, 12, 52, 52), fill="white")

        menu = pystray.Menu(
            pystray.MenuItem(
                "Відкрити",
                self.show_window,
                default=True
            ),
            pystray.MenuItem(
                lambda item: (
                    "Приховати оверлей" if self.overlay_visible
                    else "Показати оверлей"
                ),
                self.toggle_overlay
            ),
            pystray.MenuItem(
                "Вийти",
                self.exit_app
            )
        )

        self.tray_icon = pystray.Icon(
            "my_app",
            image,
            "Jarvis",
            menu
        )

        self.tray_icon.run()

    def toggle_overlay(self, icon=None, item=None):
        # Schedule Tkinter operations on its main thread
        self.after(0, self.assistant_control.toggle_overlay_toolbar)

    def _on_overlay_visibility_change(self, visible):
        """Keep the tray menu text right, however the overlay was opened."""
        self.overlay_visible = visible

        if self.tray_icon:
            self.tray_icon.update_menu()

    def show_window(self, icon=None, item=None):
        # Schedule Tkinter operations on its main thread
        self.after(0, self.restore_window)

    def restore_window(self):
        self.deiconify()
        self.lift()
        self.focus_force()

    def exit_app(self, icon=None, item=None):
        # Stop the tray icon and close the application
        if self.tray_icon:
            self.tray_icon.stop()

        self.after(0, self.destroy)

    def save_config(self, config):

        old_config = self.config

        data = {
            "settings": {
                "general": {
                    "startup": config.startup,
                },
                "speech_recognition": {
                    "is_cuda_enable": config.is_cuda_enable,
                    "use_cuda": config.use_cuda,
                    "model_size": config.model_size,
                },
                "microphone": {
                    "microphone_id": config.microphone_id,
                    "sample_rate": config.sample_rate,
                    "vad_threshold": config.vad_threshold,
                    "silence_duration": config.silence_duration,
                    "pre_speech_duration": config.pre_speech_duration,
                },
                "wakeword": {
                    "threshold": config.wakeword_threshold,
                    "command_start_timeout": config.command_start_timeout,
                    "follow_up_timeout": config.follow_up_timeout,
                },
                "tts": {
                    "enabled": config.tts_enabled,
                    "events": {
                        name: asdict(event)
                        for name, event in config.tts_events.items()
                    },
                },
                "command_resolver": {
                    "threshold": config.command_resolver_threshold,
                },
            }
        }

        if old_config.startup != config.startup:
            try:
                self.update_autostart(config.startup)
            except Exception as e:
                print(f"Failed to update autostart: {e}")
                raise

        # Remove before saving: a missing recording is always generated again.
        outdated_events = self._get_outdated_tts_events(old_config, config)
        self.outdated_tts_events |= outdated_events
        remove_phrases(outdated_events)

        import json

        with open(CONFIG_PATH, "w", encoding="utf-8") as file:
            json.dump(data, file, ensure_ascii=False, indent=4)

        new_config = init_utils.load_setup(CONFIG_PATH)

        self.config = new_config
        self.config_store.update(new_config)       

        if self.requires_restart(old_config, self.config):
            self.restart_assistant_if_running()

        return True

    def update_config_store(self, config):
        if hasattr(self, "config_store") and self.config_store is not None:
            self.config_store.update(config)

    def update_autostart(self, enabled: bool):
        startup_folder = (
            Path(os.environ["APPDATA"])
            / "Microsoft"
            / "Windows"
            / "Start Menu"
            / "Programs"
            / "Startup"
        )

        shortcut_path = startup_folder / "Jarvis.lnk"

        if enabled:
            startup_folder.mkdir(parents=True, exist_ok=True)

            current_folder = Path(__file__).resolve().parent
            script_path = current_folder / "app.pyw"

            create_shortcut(
                shortcut_path,
                script_path,
                current_folder
            )
        else:
            delete_shortcut(shortcut_path)

    def request_manual_command(self):
        if not self.assistant_running:
            return

        if not self.command_mode_active:
            # Enter command mode
            self.command_mode_active = True
            self.command_request_event.set()

            self.assistant_control.overlay_toolbar.set_command_mode(True)

        else:
            # Exit command mode and restart the listening loop
            self.command_mode_active = False
            self.command_request_event.clear()

            self.assistant_control.overlay_toolbar.set_command_mode(False)

            self.restart_assistant_if_running()

    def _report_command_mode(self, enabled):
        self.assistant_events.put(("command_mode", enabled))

    def _report_recognized_text(self, text):
        self.assistant_events.put(("recognized_text", text))

if __name__ == "__main__":
    ctk.set_appearance_mode("dark")
    ctk.set_default_color_theme("blue")

    App().mainloop()
