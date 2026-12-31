
import io

import av
import numpy as np
from faster_whisper import WhisperModel

import wave
from kokoro import KPipeline

# Shared speech model
speech_model = None


# Load Whisper model only once
def load_speech_model():

    global speech_model

    if speech_model is None:
        speech_model = WhisperModel(
            "base.en",
            device="cpu",
            compute_type="int8"
        )


# Convert audio into 16 kHz mono format
def decode_audio(audio_bytes):

    audio_frames = []

    with av.open(io.BytesIO(audio_bytes)) as container:

        audio_stream = next(
            (
                stream for stream in container.streams
                if stream.type == "audio"
            ),
            None
        )

        if audio_stream is None:
            raise ValueError("No audio stream found")

        resampler = av.AudioResampler(
            format="fltp",
            layout="mono",
            rate=16000
        )

        for frame in container.decode(audio_stream):

            converted_frames = resampler.resample(frame)

            for converted in converted_frames:
                audio_frames.append(
                    converted.to_ndarray().reshape(-1)
                )

        # Flush remaining audio
        for converted in resampler.resample(None):
            audio_frames.append(
                converted.to_ndarray().reshape(-1)
            )

    if not audio_frames:
        raise ValueError("No audio data found")

    audio = np.concatenate(audio_frames).astype(np.float32)

    return audio


# Validate captured audio
def validate_audio(audio):

    if len(audio) < 6400:
        raise ValueError("Recording is too short")

    if not np.all(np.isfinite(audio)):
        raise ValueError("Invalid audio data")

    audio_rms = np.sqrt(
        np.mean(np.square(audio))
    )

    if audio_rms < 0.003:
        raise ValueError("No clear speech detected. Please speak louder.")

    return audio


# Run accurate Whisper transcription
def transcribe_audio_data(audio):

    segments, info = speech_model.transcribe(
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
            "speech_pad_ms": 300
        }
    )

    segments = list(segments)

    valid_segments = []

    for segment in segments:

        if segment.no_speech_prob >= 0.6:
            continue

        if segment.avg_logprob <= -1.0:
            continue

        text = segment.text.strip()

        if text:
            valid_segments.append(text)

    transcript = " ".join(valid_segments).strip()

    return {
        "transcript": transcript,
        "language": info.language,
        "language_probability": info.language_probability
    }


# Complete recording transcription
def transcribe_audio(audio_bytes):

    if speech_model is None:
        raise RuntimeError("Speech model is not loaded")

    audio = decode_audio(audio_bytes)

    audio = validate_audio(audio)

    result = transcribe_audio_data(audio)

    if not result["transcript"]:
        raise ValueError("No reliable speech detected")

    if result["language_probability"] < 0.5:
        raise ValueError("Speech language could not be identified reliably")

    return result


# Live audio transcription
def transcribe_live_audio(audio_bytes):

    if speech_model is None:
        raise RuntimeError("Speech model is not loaded")

    audio = decode_audio(audio_bytes)

    audio = validate_audio(audio)

    return transcribe_audio_data(audio)




# =====================================================
# KOKORO TEXT-TO-SPEECH
# =====================================================

tts_pipeline = None

TTS_SAMPLE_RATE = 24000
TTS_VOICE = "af_heart"


# Load Kokoro only once
def load_tts_model():

    global tts_pipeline

    if tts_pipeline is None:

        tts_pipeline = KPipeline(
            lang_code="a",
            device="cpu"
        )

    return tts_pipeline


# Convert AI text into WAV audio
def generate_speech(text):

    if not text or not text.strip():
        raise ValueError("Text cannot be empty")

    pipeline = load_tts_model()

    audio_chunks = []

    generator = pipeline(
        text.strip(),
        voice=TTS_VOICE
    )

    for _, _, audio in generator:

        if hasattr(audio, "detach"):
            audio = audio.detach().cpu().numpy()

        audio = np.asarray(audio, dtype=np.float32)

        if audio.size:
            audio_chunks.append(audio.reshape(-1))

    if not audio_chunks:
        raise ValueError("Kokoro could not generate audio")

    audio = np.concatenate(audio_chunks)

    # Convert float audio into 16-bit PCM
    audio = np.clip(audio, -1.0, 1.0)

    audio_pcm = (audio * 32767).astype(np.int16)

    # Create WAV bytes in memory
    audio_buffer = io.BytesIO()

    with wave.open(audio_buffer, "wb") as wav_file:

        wav_file.setnchannels(1)
        wav_file.setsampwidth(2)
        wav_file.setframerate(TTS_SAMPLE_RATE)

        wav_file.writeframes(audio_pcm.tobytes())

    return audio_buffer.getvalue()
