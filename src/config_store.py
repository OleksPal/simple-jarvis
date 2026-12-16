
from dataclasses import replace
from threading import Lock

from src.speech_config import SpeechConfig


class ConfigStore:

    def __init__(self, config: SpeechConfig):
        self._config = replace(config)
        self._lock = Lock()

    def get(self) -> SpeechConfig:
        """Return a consistent configuration snapshot."""
        with self._lock:
            return replace(self._config)

    def update(self, config: SpeechConfig):
        """Atomically replace the active configuration."""
        with self._lock:
            self._config = replace(config)
