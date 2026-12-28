import hashlib
from pathlib import Path

import numpy as np
import sherpa_onnx
import sounddevice as sd
import soundfile as sf

MODEL_NAME = "sherpa-onnx-supertonic-3-tts-int8-2026-05-11"
MODEL_DIR = Path("resources/tts/supertonic")
CACHE_DIR = Path("resources/tts/cache")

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


def load_voice():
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
            provider="cpu",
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


def _get_cache_path(text, speed, speaker_id, num_steps):
    """Any change in these parameters gives a different file name."""
    key = "|".join((
        MODEL_NAME,
        LANGUAGE,
        text,
        f"{speed:.2f}",
        str(speaker_id),
        str(num_steps),
    ))

    return CACHE_DIR / f"{hashlib.sha256(key.encode('utf-8')).hexdigest()[:16]}.wav"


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


def _get_audio(voice, text, speed, speaker_id, num_steps):
    path = _get_cache_path(text, speed, speaker_id, num_steps)
    cached = _load_cached(path)

    if cached is not None:
        return cached

    audio, sample_rate = _generate(voice, text, speed, speaker_id, num_steps)

    # The model can return silence for short phrases at a high speed
    if speed > 1.0 and _is_silent(audio):
        audio, sample_rate = _generate(voice, text, 1.0, speaker_id, num_steps)

    if not _is_silent(audio):
        _save_cached(path, audio, sample_rate)

    return audio, sample_rate


def prepare_phrase(voice, text, speed, speaker_id, num_steps):
    """Generate the phrase if it isn't cached yet, so speak() plays it at once."""
    text = text.strip()

    if text:
        _get_audio(voice, text, speed, speaker_id, num_steps)


def speak(
    voice,
    text: str,
    speed: float = 1.0,
    volume: float = 1.0,
    speaker_id: int = SPEAKER_ID,
    num_steps: int = NUM_STEPS,
):
    """
    Convert text to speech and play it.
    Generated audio is cached on disk, so repeated phrases play at once.
    """
    text = text.strip()

    if not text:
        return

    if speed <= 0:
        raise ValueError("speed must be greater than zero")

    if volume < 0:
        raise ValueError("volume cannot be negative")

    audio, sample_rate = _get_audio(voice, text, speed, speaker_id, num_steps)
    audio = np.clip(audio * volume, -1.0, 1.0)

    sd.play(audio, samplerate=sample_rate)
    sd.wait()
