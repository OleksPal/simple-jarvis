import hashlib
import re
from pathlib import Path

import numpy as np
import sherpa_onnx
import sounddevice as sd
import soundfile as sf

MODEL_NAME = "sherpa-onnx-supertonic-3-tts-int8-2026-05-11"
MODEL_DIR = Path("resources/tts/supertonic")

# Phrases of the saved events
CACHE_DIR = Path("resources/tts/cache")

# Trial recordings, removed on every app launch
PREVIEW_DIR = CACHE_DIR / "preview"

# Model option -> file name
MODEL_FILES = {
    "duration_predictor": "duration_predictor.int8.onnx",
    "text_encoder": "text_encoder.int8.onnx",
    "vector_estimator": "vector_estimator.int8.onnx",
    "vocoder": "vocoder.int8.onnx",
    "tts_json": "tts.json",
    "unicode_indexer": "unicode_indexer.bin",
    "voice_style": "voice.bin",
}

LANGUAGE = "uk"
SPEAKER_ID = 7

# More steps improve the quality but make synthesis slower
NUM_STEPS = 8

# Generated audio with a lower peak is treated as silence
SILENCE_PEAK = 0.01


def load_voice(use_cuda: bool = False):
    """Load the TTS model. Call once and keep the result in memory."""
    missing = [
        name
        for name in MODEL_FILES.values()
        if not (MODEL_DIR / name).is_file()
    ]

    if missing:
        raise FileNotFoundError(
            f"TTS model files not found in {MODEL_DIR}: {', '.join(missing)}. "
            "Run setup.py to download them."
        )

    config = sherpa_onnx.OfflineTtsConfig(
        model=sherpa_onnx.OfflineTtsModelConfig(
            supertonic=sherpa_onnx.OfflineTtsSupertonicModelConfig(**{
                option: str(MODEL_DIR / name)
                for option, name in MODEL_FILES.items()
            }),
            num_threads=4,
            debug=False,
            provider="cuda" if use_cuda else "cpu",
        )
    )

    return sherpa_onnx.OfflineTts(config)


def _generate(voice, text, speed, speaker_id, num_steps):
    config = sherpa_onnx.GenerationConfig()
    config.sid = speaker_id
    config.num_steps = num_steps
    config.speed = speed
    # Assign the whole dict: extra["lang"] = ... only changes a temporary copy
    config.extra = {"lang": LANGUAGE}

    generated = voice.generate(text, config)
    audio = np.asarray(generated.samples, dtype=np.float32)

    return audio, generated.sample_rate


def _is_silent(audio):
    return audio.size == 0 or np.abs(audio).max() < SILENCE_PEAK


def _get_phrase_path(event_name, command_name=None):
    if command_name is None:
        return CACHE_DIR / f"{event_name}.wav"

    # Replace the characters Windows doesn't allow in file names
    file_name = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", command_name)[:80]

    # Different commands must not share a file, for example "A/B" and "A:B"
    if file_name != command_name:
        code = hashlib.sha256(command_name.encode("utf-8")).hexdigest()[:8]
        file_name = f"{file_name}_{code}"

    return CACHE_DIR / f"{event_name}_{file_name}.wav"


def _get_preview_path(text, speed, speaker_id, num_steps):
    """One event can have many trial recordings, so the name has all settings."""
    key = "|".join((MODEL_NAME, LANGUAGE, text))
    text_code = hashlib.sha256(key.encode("utf-8")).hexdigest()[:8]

    return PREVIEW_DIR / (
        f"preview_voice{speaker_id}_speed{speed:.2f}"
        f"_steps{num_steps}_{text_code}.wav"
    )


def _load_cached(path):
    if not path.is_file():
        return None

    try:
        return sf.read(path, dtype="float32")
    except sf.SoundFileError:
        # Damaged file: generate the phrase again
        return None


def _save_cached(path, audio, sample_rate):
    temp_path = path.with_suffix(".part")

    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        sf.write(temp_path, audio, sample_rate, format="WAV", subtype="PCM_16")
        temp_path.replace(path)
    except (OSError, sf.SoundFileError) as exc:
        # The phrase can still be played without the cache
        print(f"Failed to cache TTS audio: {exc}")


def _get_audio(
    voice,
    text,
    speed,
    speaker_id,
    num_steps,
    event_name=None,
    command_name=None,
):
    """
    Without an event name the recording is temporary.

    The recording of an event is played as it is, so it must be removed
    with remove_phrases() when the event settings change.
    """
    preview_path = _get_preview_path(text, speed, speaker_id, num_steps)
    path = (
        _get_phrase_path(event_name, command_name)
        if event_name else preview_path
    )

    cached = _load_cached(path)

    if cached is not None:
        return cached

    # Reuse the trial recording if these settings were just tried and saved
    if event_name:
        cached = _load_cached(preview_path)

        if cached is not None:
            _save_cached(path, *cached)
            return cached

    audio, sample_rate = _generate(voice, text, speed, speaker_id, num_steps)

    # The model can return silence for short phrases at a high speed
    if speed > 1.0 and _is_silent(audio):
        audio, sample_rate = _generate(voice, text, 1.0, speaker_id, num_steps)

    if not _is_silent(audio):
        _save_cached(path, audio, sample_rate)

    return audio, sample_rate


def prepare_phrase(voice, event_name, text, speed, speaker_id, num_steps):
    """Generate the phrase if it isn't cached yet, so speak() plays it at once."""
    text = text.strip()

    if text:
        _get_audio(voice, text, speed, speaker_id, num_steps, event_name)


def _remove_files(paths):
    for path in paths:
        try:
            path.unlink()
        except OSError as exc:
            print(f"Failed to remove {path}: {exc}")


def remove_phrases(event_names):
    """Remove outdated recordings, so they are generated again."""
    for event_name in event_names:
        path = _get_phrase_path(event_name)

        if path.is_file():
            _remove_files([path])

        # Recordings with command names
        _remove_files(CACHE_DIR.glob(f"{event_name}_*.wav"))


def remove_unused_command_phrases(event_name, command_names):
    """Remove recordings of renamed and deleted commands."""
    used_paths = {
        _get_phrase_path(event_name, command_name)
        for command_name in command_names
    }
    _remove_files(set(CACHE_DIR.glob(f"{event_name}_*.wav")) - used_paths)


def clear_previews():
    _remove_files(PREVIEW_DIR.glob("*.wav"))


def speak(
    voice,
    text: str,
    speed: float = 1.0,
    volume: float = 1.0,
    speaker_id: int = SPEAKER_ID,
    num_steps: int = NUM_STEPS,
    event_name: str | None = None,
    command_name: str | None = None,
):
    """
    Convert text to speech and play it.
    Generated audio is cached on disk, so repeated phrases play at once.
    Without an event name it is kept only until the next app launch.
    With a command name every command has its own recording.
    """
    text = text.strip()

    if not text:
        return

    if speed <= 0:
        raise ValueError("speed must be greater than zero")

    if volume < 0:
        raise ValueError("volume cannot be negative")

    audio, sample_rate = _get_audio(
        voice,
        text,
        speed,
        speaker_id,
        num_steps,
        event_name,
        command_name,
    )
    audio = np.clip(audio * volume, -1.0, 1.0)

    sd.play(audio, samplerate=sample_rate)
    sd.wait()
