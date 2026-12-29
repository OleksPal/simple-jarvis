from dataclasses import dataclass, field

# The phrase of this event can contain the name of the command
COMMAND_EVENT = "command_executed"
COMMAND_PLACEHOLDER = "$"


@dataclass
class TTSEventConfig:
    """Voice settings for one event."""

    phrase: str
    enabled: bool = True
    speaker_id: int = 7
    speed: float = 1.0
    volume: float = 1.0
    num_steps: int = 8


def default_tts_events() -> dict[str, TTSEventConfig]:
    return {
        "activation": TTSEventConfig("Слухаю"),
        "command_executed": TTSEventConfig("Виконую"),
        "command_not_recognized": TTSEventConfig("Не зрозумів, повторіть ще раз"),
        "error": TTSEventConfig("Виникла помилка під час виконання операції."),
        # Jarvis is waiting for the wake word: after launch and after command mode
        "standby": TTSEventConfig("Чекаю на виклик"),
        "shutdown": TTSEventConfig("До зустрічі!", enabled=False),
    }


@dataclass
class SpeechConfig:
    # General
    startup: bool = True

    # Speech recognition
    is_cuda_enable: bool = False
    use_cuda: bool = False
    model_size: str = "base"

    # Microphone
    microphone_id: int = 0
    sample_rate: int = 44100
    vad_threshold: float = 0.5
    silence_duration: float = 0.7
    pre_speech_duration: float = 0.3

    # Wakeword
    wakeword_threshold: float = 0.5
    command_start_timeout: float = 15.0
    follow_up_timeout: float = 15.0

    # TTS
    tts_enabled: bool = True
    tts_events: dict[str, TTSEventConfig] = field(default_factory=default_tts_events)

    # Command resolver
    command_resolver_threshold: float = 0.8