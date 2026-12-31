import io
import threading
import wave

import av
import numpy as np
from faster_whisper import WhisperModel
from kokoro import KPipeline

# Speech-to-Text (Faster-Whisper)
WHISPER_MODEL_SIZE = "base.en"
AUDIO_SAMPLE_RATE = 16000
MIN_AUDIO_SAMPLES = 6400
MIN_AUDIO_RMS = 0.003

_speech_model = None
_speech_lock = threading.Lock()

# Text-to-Speech (Kokoro)
TTS_SAMPLE_RATE = 24000
TTS_VOICE = "af_heart"

_tts_pipeline = None
_tts_lock = threading.Lock()


def load_speech_model() -> WhisperModel:
    global _speech_model
    if _speech_model is None:
        with _speech_lock:
            if _speech_model is None:
                _speech_model = WhisperModel(
                    WHISPER_MODEL_SIZE,
                    device="cpu",
                    compute_type="int8",
                )
    return _speech_model


def load_tts_model() -> KPipeline:
    global _tts_pipeline
    if _tts_pipeline is None:
        with _tts_lock:
            if _tts_pipeline is None:
                _tts_pipeline = KPipeline(lang_code="a", device="cpu")
    return _tts_pipeline


def decode_audio(audio_bytes: bytes) -> np.ndarray:
    """Decode uploaded audio bytes into 16 kHz mono float32 samples."""
    audio_frames = []

    with av.open(io.BytesIO(audio_bytes)) as container:
        audio_stream = next((s for s in container.streams if s.type == "audio"), None)
        if audio_stream is None:
            raise ValueError("No audio stream found")

        resampler = av.AudioResampler(format="fltp", layout="mono", rate=AUDIO_SAMPLE_RATE)

        for frame in container.decode(audio_stream):
            for converted in resampler.resample(frame):
                audio_frames.append(converted.to_ndarray().reshape(-1))

        # Flush remaining buffered samples.
        for converted in resampler.resample(None):
            audio_frames.append(converted.to_ndarray().reshape(-1))

    if not audio_frames:
        raise ValueError("No audio data found")

    return np.concatenate(audio_frames).astype(np.float32)


def validate_audio(audio: np.ndarray) -> np.ndarray:
    if len(audio) < MIN_AUDIO_SAMPLES:
        raise ValueError("Recording is too short")
    if not np.all(np.isfinite(audio)):
        raise ValueError("Invalid audio data")

    rms = float(np.sqrt(np.mean(np.square(audio))))
    if rms < MIN_AUDIO_RMS:
        raise ValueError("No clear speech detected. Please speak louder.")

    return audio


def transcribe_audio_data(audio: np.ndarray) -> dict:
    segments, info = _speech_model.transcribe(
        audio,
        language="en",
        beam_size=5,
        best_of=5,
        temperature=0.0,
        condition_on_previous_text=False,
        compression_ratio_threshold=2.4,
        log_prob_threshold=-1.0,
        no_speech_threshold=0.6,
        vad_filter=True,
        vad_parameters={
            "threshold": 0.5,
            "min_speech_duration_ms": 250,
            "min_silence_duration_ms": 500,
            "speech_pad_ms": 300,
        },
    )

    valid_segments = [
        segment.text.strip()
        for segment in segments
        if segment.no_speech_prob < 0.6 and segment.avg_logprob > -1.0 and segment.text.strip()
    ]

    return {
        "transcript": " ".join(valid_segments).strip(),
        "language": info.language,
        "language_probability": info.language_probability,
    }


def _prepare_audio(audio_bytes: bytes) -> dict:
    if _speech_model is None:
        raise RuntimeError("Speech model is not loaded")
    audio = validate_audio(decode_audio(audio_bytes))
    return transcribe_audio_data(audio)


def transcribe_audio(audio_bytes: bytes) -> dict:
    result = _prepare_audio(audio_bytes)
    if not result["transcript"]:
        raise ValueError("No reliable speech detected")
    if result["language_probability"] < 0.5:
        raise ValueError("Speech language could not be identified reliably")
    return result


def transcribe_live_audio(audio_bytes: bytes) -> dict:
    return _prepare_audio(audio_bytes)


def generate_speech(text: str) -> bytes:
    """Convert text into in-memory 16-bit mono WAV bytes using Kokoro TTS."""
    clean_text = (text or "").strip()
    if not clean_text:
        raise ValueError("Text cannot be empty")

    pipeline = load_tts_model()
    chunks = []

    for _, _, audio in pipeline(clean_text, voice=TTS_VOICE):
        if hasattr(audio, "detach"):
            audio = audio.detach().cpu().numpy()
        arr = np.asarray(audio, dtype=np.float32)
        if arr.size:
            chunks.append(arr.reshape(-1))

    if not chunks:
        raise ValueError("Kokoro could not generate audio")

    pcm_data = (np.clip(np.concatenate(chunks), -1.0, 1.0) * 32767).astype(np.int16)

    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as wav_file:
        wav_file.setnchannels(1)
        wav_file.setsampwidth(2)
        wav_file.setframerate(TTS_SAMPLE_RATE)
        wav_file.writeframes(pcm_data.tobytes())

    return buffer.getvalue()
