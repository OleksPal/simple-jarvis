import warnings
import json
from dataclasses import asdict
from pathlib import Path
import time
warnings.filterwarnings(
    "ignore",
    message=".*torch.jit.load.*"
)

from faster_whisper import WhisperModel
from silero_vad import load_silero_vad
from sentence_transformers import SentenceTransformer
from openwakeword.model import Model as WakeWordModel
import torch

from src.voice_recording import record_audio, wait_for_wake_word
from src.voice_recognition import transcribe, create_speech_recognition_model
from src.utils import cleanup_memory
from src.tts import (
    clear_previews,
    load_voice,
    prepare_phrase,
    speak,
)

from src.command_manager import execute_command, get_phrases
from src.command_resolver import encode_options, get_command

from src.logger import get_logger
from src.speech_config import (
    COMMAND_EVENT,
    COMMAND_PLACEHOLDER,
    SpeechConfig,
    TTSEventConfig,
    default_tts_events,
)
from src.config_store import ConfigStore

logger = get_logger(__name__)

import json

def load_tts_events(saved_events):
    """Read the known events, using defaults for anything missing in the file."""
    events = {}

    for name, default in default_tts_events().items():
        saved = saved_events.get(name, {})

        events[name] = TTSEventConfig(**{
            key: saved.get(key, value)
            for key, value in asdict(default).items()
        })

    return events

def load_setup(config_path):
    with open(config_path, "r", encoding="utf-8") as file:
        data = json.load(file)

    settings = data.get("settings", {})

    general = settings.get("general", {})
    speech = settings.get("speech_recognition", {})
    microphone = settings.get("microphone", {})
    wakeword = settings.get("wakeword", {})
    tts = settings.get("tts", {})
    command_resolver = settings.get("command_resolver", {})

    config = SpeechConfig(
        # General
        startup=general.get("startup", True),

        # Speech recognition
        is_cuda_enable=speech.get("is_cuda_enable", False),
        use_cuda=speech.get("use_cuda", False),
        model_size=speech.get("model_size", "base"),

        # Microphone
        microphone_id=int(microphone.get("microphone_id", 0)),
        sample_rate=microphone.get("sample_rate", 44100),
        vad_threshold=microphone.get("vad_threshold", 0.5),
        silence_duration=microphone.get("silence_duration", 1.0),
        pre_speech_duration=microphone.get("pre_speech_duration", 0.3),

        # Wakeword
        wakeword_threshold=wakeword.get("threshold", 0.5),
        command_start_timeout=wakeword.get("command_start_timeout", 15.0),
        follow_up_timeout=wakeword.get("follow_up_timeout", 15.0), 

        # TTS
        tts_enabled=tts.get("enabled", True),
        tts_events=load_tts_events(tts.get("events", {})),

        # Command resolver
        command_resolver_threshold=command_resolver.get("threshold", 0.8)
    )

    logger.info("Конфігураційний файл завантажено успішно.")

    return config

def setup_vad(vad_path: Path):
    """Load the local Silero VAD TorchScript model."""

    if not vad_path.is_file():
        raise FileNotFoundError(
            f"Модель виявлення голосу не знайдено: {vad_path}"
        )

    vad_model = torch.jit.load(
        str(vad_path),
        map_location="cpu",
    )
    vad_model.eval()

    logger.info("Модель виявлення голосу завантажено успішно")

    return vad_model

def setup_speech_recognition(model_size, use_cuda):
    device = "cuda" if use_cuda else "cpu"

    model = create_speech_recognition_model(
        model_size,
        device=device,
    )

    logger.info(
        "Faster Whisper завантажено: %s, пристрій = %s",
        model_size,
        device,
    )

    return model

def setup_tts(use_cuda: bool):
    """Load the voice, or return None if it can't be loaded."""
    try:
        voice = load_voice(use_cuda)
    except Exception:
        # Jarvis can work without the voice
        logger.exception("Не вдалося завантажити голос. Jarvis працюватиме без озвучення.")
        return None

    clear_previews()

    logger.info(
        "Голос для озвучення завантажено успішно, пристрій = %s",
        "cuda" if use_cuda else "cpu",
    )
    
    return voice

def setup_tts_phrases(voice, config, should_stop=None):
    """Generate the missing phrases of all enabled events in advance."""
    if voice is None or not config.tts_enabled:
        return

    for name, event in config.tts_events.items():
        if should_stop is not None and should_stop():
            return

        # Phrases with a command name are generated on the first use of a command
        if name == COMMAND_EVENT and COMMAND_PLACEHOLDER in event.phrase:
            continue

        if event.enabled:
            # A failed phrase must not stop the others or the assistant
            try:
                prepare_phrase(
                    voice,
                    name,
                    event.phrase,
                    event.speaker_id,
                    event.num_steps,
                )
            except Exception:
                logger.exception("Не вдалося підготувати фразу: %s", name)

    logger.info("Голосові фрази підготовлено.")

def speak_event(voice, config, event_name, command_name=None):
    """Say the phrase of the event, unless it is turned off."""
    event = config.tts_events[event_name]

    if voice is None or not config.tts_enabled or not event.enabled:
        return

    phrase = event.phrase

    if command_name is not None and COMMAND_PLACEHOLDER in phrase:
        phrase = phrase.replace(COMMAND_PLACEHOLDER, command_name)
    else:
        # The same recording is used for every command
        command_name = None

    # A failed phrase must not stop the assistant
    try:
        speak(
            voice,
            phrase,
            event.speed,
            event.volume,
            event.speaker_id,
            event.num_steps,
            event_name,
            command_name,
        )
    except Exception:
        logger.exception("Не вдалося озвучити фразу: %s", event_name)

def setup_sentence_transformer():
    MODEL_PATH = "resources/semantic_model"
    resolver_model = SentenceTransformer(MODEL_PATH, local_files_only=True)

    logger.info("Розпізнавач команд завантажено успішно.")

    return resolver_model

def setup_encoded_phrases(resolver_model, phrases):
    encoded_options = encode_options(resolver_model, phrases)

    logger.info("Ключові фрази завантажено успішно.")

    return encoded_options

def setup_wake_word():
    WAKEWORD_DIR = Path("resources/wakewords")

    WAKEWORD_PATH = WAKEWORD_DIR / "hey_jarvis.onnx"
    MELSPEC_PATH = WAKEWORD_DIR / "melspectrogram.onnx"
    EMBEDDING_PATH = WAKEWORD_DIR / "embedding_model.onnx"

    logger.info("Модель розпізнавання активації завантажено успішно.")

    return WakeWordModel(
        wakeword_models=[str(WAKEWORD_PATH)],
        inference_framework="onnx",
        melspec_model_path=str(MELSPEC_PATH),
        embedding_model_path=str(EMBEDDING_PATH),
    )

def start_loop(
    config_store: ConfigStore,
    speech_recognition_model: WhisperModel,
    wakeword_model: WakeWordModel,
    resolver_model: SentenceTransformer,
    vad_model,
    encoded_options,
    commands,
    voice,
    stop_event=None,
    status_callback=None,
    command_event=None,
    command_mode_callback=None,
    recognized_text_callback=None,
):
    def set_status(status):
        if status_callback:
            status_callback(status)
    
    while stop_event is None or not stop_event.is_set():
        config = config_store.get()

        set_status("Очікую на ключову фразу")
        logger.info("Очікую на ключову фразу")

        detected = wait_for_wake_word(
            wakeword_model=wakeword_model,
            device_id=config.microphone_id,
            sample_rate=config.sample_rate,
            threshold=config.wakeword_threshold,
            stop_event=stop_event,
            command_event=command_event,
        )

        if not detected:
            break

        # Do not speak or process commands after Stop.
        if stop_event is not None and stop_event.is_set():
            break

        manual_triggered = command_event is not None and command_event.is_set()

        if not detected:
            break

        if stop_event is not None and stop_event.is_set():
            break

        if manual_triggered:
            logger.info("Ручний запуск команди.")
        else:
            logger.info("Ключову фразу розпізнано!")
            
        set_status("Говорю")

        config = config_store.get()
        speak_event(voice, config, "activation")

        if stop_event is not None and stop_event.is_set():
            break

        follow_up_deadline = None
        phrases = get_phrases(commands)

        if command_mode_callback:
            command_mode_callback(True)

        while stop_event is None or not stop_event.is_set():
            config = config_store.get()

            set_status("Слухаю")
            logger.info("Слухаю...")

            if follow_up_deadline is None:
                start_timeout = config.command_start_timeout
            else:
                remaining = follow_up_deadline - time.monotonic()

                if remaining <= 0:
                    logger.info("Режим зчитування команди завершено.")
                    break

                start_timeout = min(config.command_start_timeout, remaining)

            audio = record_audio(
                vad_model,
                config.microphone_id,
                config.sample_rate,
                config.vad_threshold,
                config.silence_duration,
                config.pre_speech_duration,
                start_timeout=start_timeout,
                stop_event=stop_event,
            )

            if stop_event is not None and stop_event.is_set():
                break

            if audio.size == 0:
                logger.info("Повертаюся до очікування ключової фрази.")
                break

            logger.info("Розшифровую...")
            set_status("Обробляю")

            words = transcribe(speech_recognition_model, audio)

            if stop_event is not None and stop_event.is_set():
                break

            recognized_text = " ".join(words)

            if recognized_text_callback:
                recognized_text_callback(recognized_text)

            if not recognized_text:
                continue

            command_name = get_command(
                resolver_model,
                encoded_options,
                phrases,
                recognized_text,
                commands,
                config.command_resolver_threshold
            )

            if stop_event is not None and stop_event.is_set():
                break

            if command_name is None:
                logger.error(
                    "Невідома команда. Не зрозумів, повторіть ще раз"
                )
                set_status("Говорю")

                config = config_store.get()
                speak_event(voice, config, "command_not_recognized")
            else:
                logger.info(f"Виконую: {command_name}")
                set_status("Говорю")

                config = config_store.get()
                speak_event(voice, config, COMMAND_EVENT, command_name)

                if stop_event is not None and stop_event.is_set():
                    break

                # A failed command must not stop the assistant
                try:
                    execute_command(commands[command_name])
                except Exception:
                    logger.exception("Не вдалося виконати команду: %s", command_name)
                    speak_event(voice, config, "error")

            cleanup_memory()
            follow_up_deadline = time.monotonic() + config.follow_up_timeout

        if command_mode_callback:
            command_mode_callback(False)

        if stop_event is None or not stop_event.is_set():
            set_status("Говорю")
            speak_event(voice, config_store.get(), "standby")
