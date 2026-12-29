import numpy as np

# Long enough for a few periods of a low voice, short enough to keep the sounds clear
FRAME_SECONDS = 0.03

# How far a frame can be moved to join the previous one smoothly
SEARCH_SECONDS = 0.01


def change_speed(audio, sample_rate, speed):
    """
    Change the speed of mono speech without changing its pitch (WSOLA).

    The audio is cut into short overlapping frames, which are placed closer
    together or further apart. Each frame is moved slightly to the position
    where its wave matches the previous frame, so the joints aren't heard.
    """
    if audio.size == 0 or abs(speed - 1.0) < 0.01:
        return audio

    step = int(FRAME_SECONDS * sample_rate) // 2
    frame = step * 2
    search = int(SEARCH_SECONDS * sample_rate)

    # Two half-overlapping windows always add up to 1, so the volume is even
    window = 0.5 - 0.5 * np.cos(2 * np.pi * np.arange(frame) / frame)

    # Silence around the audio, so frames never go out of its bounds
    source = np.pad(audio, (search, 2 * (search + frame)))

    source_step = step * speed
    frame_count = int(np.ceil(audio.size / source_step))
    result = np.zeros(frame_count * step + frame)

    position = search

    for index in range(frame_count):
        if index > 0:
            # What would follow the previous frame at the normal speed
            expected = source[position + step:position + step + frame]

            start = int(index * source_step)
            area = source[start:start + 2 * search + frame]

            # Find the most similar frame, regardless of its loudness
            similarity = np.correlate(area, expected, mode="valid")
            energy = np.concatenate(([0.0], np.cumsum(area.astype(np.float64) ** 2)))
            loudness = np.sqrt(np.maximum(energy[frame:] - energy[:-frame], 0) + 1e-8)

            position = start + int(np.argmax(similarity / loudness))

        output_start = index * step
        result[output_start:output_start + frame] += (
            source[position:position + frame] * window
        )

    return result[:round(audio.size / speed)].astype(np.float32)
