/* Voice I/O module for CVScope AI Interview (TTS playback, waveform visualizer, auto-VAD recording, STT upload) */

let audioQueue = Promise.resolve();

let mediaRecorder = null;
let audioStream = null;
let audioChunks = [];

let voiceAudioContext = null;
let voiceAnalyser = null;

let visualizerAnimationId = null;
let speechMonitorAnimationId = null;
let autoRecordingTimer = null;

let isLiveRecording = false;
let isTranscribing = false;
let isAutoVoiceMode = false;

let speechDetected = false;
let silenceStartTime = null;
let recordingStartTime = 0;
let noSpeechRetryCount = 0;

const AI_SPEECH_DELAY_MS = 4000;
const SILENCE_DURATION_MS = 6000;
const NO_SPEECH_TIMEOUT_MS = 5000;
const SPEECH_THRESHOLD = 0.025;

// ---------------------------------------------------------------------------
// AI Speech Playback (with word-by-word sync)
// ---------------------------------------------------------------------------

async function playSpeechEvent(event, onText) {
    const words = (event.text || "").split(/\s+/).filter(Boolean);
    if (!words.length || !event.audio) {
        onText((event.text || "") + " ");
        return;
    }

    let audioUrl = null;
    try {
        const binary = atob(event.audio);
        const bytes = new Uint8Array(binary.length);
        for (let i = 0; i < binary.length; i++) {
            bytes[i] = binary.charCodeAt(i);
        }

        audioUrl = URL.createObjectURL(new Blob([bytes], { type: "audio/wav" }));
        const audio = new Audio(audioUrl);

        let displayedWords = 0;
        let displayedChars = 0;
        const totalChars = words.reduce((sum, word) => sum + word.length, 0);

        audio.addEventListener("timeupdate", () => {
            if (!audio.duration || !Number.isFinite(audio.duration)) return;
            const target = totalChars * Math.min(audio.currentTime / audio.duration, 1);

            while (displayedWords < words.length) {
                const word = words[displayedWords];
                if (displayedChars + word.length > target) break;
                onText(word + " ");
                displayedChars += word.length;
                displayedWords++;
            }
        });

        const finished = new Promise((resolve, reject) => {
            audio.addEventListener("ended", resolve, { once: true });
            audio.addEventListener("error", () => reject(new Error("AI audio playback failed.")), { once: true });
        });

        await audio.play();
        await finished;

        while (displayedWords < words.length) {
            onText(words[displayedWords++] + " ");
        }
    } catch (error) {
        console.error("AI speech error:", error);
        onText((event.text || "") + " ");
    } finally {
        if (audioUrl) URL.revokeObjectURL(audioUrl);
    }
}

// ---------------------------------------------------------------------------
// Microphone Visualizer & Volume Detection
// ---------------------------------------------------------------------------

function getMicrophoneVolume() {
    if (!voiceAnalyser) return 0;
    const data = new Uint8Array(voiceAnalyser.fftSize);
    voiceAnalyser.getByteTimeDomainData(data);

    let sum = 0;
    for (const value of data) {
        const normalized = (value - 128) / 128;
        sum += normalized * normalized;
    }
    return Math.sqrt(sum / data.length);
}

async function startVoiceVisualizer(stream) {
    const visualizer = document.getElementById("live-voice-visualizer");
    const waveform = document.querySelectorAll("#voice-waveform span");

    voiceAudioContext = new AudioContext();
    await voiceAudioContext.resume();

    voiceAnalyser = voiceAudioContext.createAnalyser();
    voiceAnalyser.fftSize = 2048;
    voiceAudioContext.createMediaStreamSource(stream).connect(voiceAnalyser);

    visualizer?.classList.add("recording");

    function animate() {
        if (!voiceAnalyser) return;
        const volume = getMicrophoneVolume();
        waveform.forEach((bar, index) => {
            const variation = Math.abs(Math.sin(Date.now() / 150 + index));
            bar.style.height = `${Math.max(5, Math.min(40, volume * 180 * variation))}px`;
        });
        visualizerAnimationId = requestAnimationFrame(animate);
    }

    animate();
}

function stopVoiceVisualizer() {
    if (visualizerAnimationId) {
        cancelAnimationFrame(visualizerAnimationId);
        visualizerAnimationId = null;
    }
    if (voiceAudioContext) {
        voiceAudioContext.close();
        voiceAudioContext = null;
    }
    voiceAnalyser = null;

    document.getElementById("live-voice-visualizer")?.classList.remove("recording");
    document.querySelectorAll("#voice-waveform span").forEach((bar) => {
        bar.style.height = "8px";
    });
}

function getSupportedAudioMimeType() {
    const formats = ["audio/webm;codecs=opus", "audio/webm", "audio/ogg;codecs=opus", "audio/mp4"];
    return formats.find((format) => MediaRecorder.isTypeSupported(format)) || "";
}

function setVoiceStatus(text) {
    const status = document.getElementById("voice-status");
    if (status) status.textContent = text;
}

// ---------------------------------------------------------------------------
// Recording Lifecycle & Auto-VAD
// ---------------------------------------------------------------------------

function monitorSpeechActivity() {
    if (!isLiveRecording) return;

    const now = Date.now();
    const volume = getMicrophoneVolume();

    if (volume >= SPEECH_THRESHOLD) {
        speechDetected = true;
        silenceStartTime = null;
        setVoiceStatus("Listening to your answer...");
    } else if (!speechDetected) {
        if (now - recordingStartTime >= NO_SPEECH_TIMEOUT_MS) {
            setVoiceStatus("No speech detected.");
            stopRecording(false, true);
            return;
        }
    } else {
        if (silenceStartTime === null) silenceStartTime = now;
        if (now - silenceStartTime >= SILENCE_DURATION_MS) {
            setVoiceStatus("Processing your answer...");
            stopRecording(true);
            return;
        }
    }

    speechMonitorAnimationId = requestAnimationFrame(monitorSpeechActivity);
}

async function startRecording() {
    if (!currentInterviewId || isLiveRecording || isTranscribing || !isAutoVoiceMode) return;

    const button = document.getElementById("record-answer-button");
    try {
        if (!navigator.mediaDevices?.getUserMedia) {
            throw new Error("Microphone requires localhost or HTTPS.");
        }

        if (button) button.disabled = true;
        setVoiceStatus("Connecting to microphone...");

        audioStream = await navigator.mediaDevices.getUserMedia({
            audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true },
        });

        if (!isAutoVoiceMode) {
            audioStream.getTracks().forEach((track) => track.stop());
            audioStream = null;
            return;
        }

        const mimeType = getSupportedAudioMimeType();
        const recorder = new MediaRecorder(audioStream, mimeType ? { mimeType } : {});
        const chunks = [];

        mediaRecorder = recorder;
        audioChunks = chunks;
        speechDetected = false;
        silenceStartTime = null;
        recordingStartTime = Date.now();

        recorder.ondataavailable = (event) => {
            if (event.data?.size > 0) chunks.push(event.data);
        };

        recorder.onstop = async () => {
            const shouldProcess = recorder.shouldProcessAudio !== false;
            const shouldRetry = recorder.retryRecording === true;
            const blob = new Blob(chunks, { type: recorder.mimeType || "audio/webm" });

            if (shouldProcess) {
                await finishRecording(blob);
            } else {
                resetRecordingControls();
                if (shouldRetry && isAutoVoiceMode) {
                    await handleNoSpeechTimeout();
                }
            }
        };

        recorder.start(1000);
        isLiveRecording = true;

        await startVoiceVisualizer(audioStream);

        if (button) {
            button.disabled = false;
            button.textContent = "Voice Mode Enabled";
        }
        setVoiceStatus("Speak now...");
        monitorSpeechActivity();
    } catch (error) {
        console.error("Recording error:", error);
        setVoiceStatus(error.message);
        resetRecordingControls();
    }
}

async function handleNoSpeechTimeout() {
    if (!isAutoVoiceMode) return;

    if (noSpeechRetryCount === 0) {
        noSpeechRetryCount = 1;
        setVoiceStatus("Repeating the same question...");

        audioQueue = Promise.resolve();
        for (const event of lastQuestionSpeechEvents || []) {
            audioQueue = audioQueue.then(() => playSpeechEvent(event, () => {}));
        }
        await audioQueue;
        startAutoRecording();
    } else {
        await endInterview();
    }
}

function startAutoRecording() {
    if (!isAutoVoiceMode || !currentInterviewId || isLiveRecording || isTranscribing) return;
    cancelAutoRecording();
    setVoiceStatus("Microphone starting...");
    autoRecordingTimer = setTimeout(() => {
        autoRecordingTimer = null;
        startRecording();
    }, AI_SPEECH_DELAY_MS);
}

function cancelAutoRecording() {
    if (autoRecordingTimer) {
        clearTimeout(autoRecordingTimer);
        autoRecordingTimer = null;
    }
}

function stopRecording(processAudio = true, retryRecording = false) {
    if (!isLiveRecording) return;
    isLiveRecording = false;

    if (speechMonitorAnimationId) {
        cancelAnimationFrame(speechMonitorAnimationId);
        speechMonitorAnimationId = null;
    }

    if (mediaRecorder && mediaRecorder.state !== "inactive") {
        mediaRecorder.shouldProcessAudio = processAudio;
        mediaRecorder.retryRecording = retryRecording;
        mediaRecorder.stop();
    } else {
        resetRecordingControls();
    }

    stopVoiceVisualizer();
}

// ---------------------------------------------------------------------------
// Transcription & Controls
// ---------------------------------------------------------------------------

async function transcribeRecordedAudio(blob) {
    if (!currentInterviewId || !blob?.size) {
        throw new Error("Recording or interview ID is missing.");
    }

    const formData = new FormData();
    formData.append("audio", blob, "interview-answer.webm");

    const result = await apiRequest(`/interview/transcribe?interview_id=${currentInterviewId}`, {
        method: "POST",
        body: formData,
    });

    const transcript = result?.transcript?.trim();
    if (!transcript) {
        throw new Error("No reliable speech detected.");
    }
    return transcript;
}

async function finishRecording(blob) {
    const answerInput = document.getElementById("interview-answer");
    isTranscribing = true;

    try {
        setVoiceStatus("Transcribing your answer...");
        answerInput.value = await transcribeRecordedAudio(blob);
        setVoiceStatus("Submitting your answer...");
        await sendAnswer();
    } catch (error) {
        console.error("Voice processing error:", error);
        setVoiceStatus(error.message);
        alert("Voice processing failed: " + error.message);
    } finally {
        isTranscribing = false;
        resetRecordingControls();
    }
}

function toggleRecording() {
    if (isTranscribing) return;

    if (!isAutoVoiceMode) {
        isAutoVoiceMode = true;
        const button = document.getElementById("record-answer-button");
        if (button) button.textContent = "Voice Mode Enabled";
        startRecording();
        return;
    }

    if (isLiveRecording) {
        stopRecording(true);
    } else {
        cancelAutoRecording();
        startRecording();
    }
}

function resetRecordingControls() {
    isLiveRecording = false;

    if (speechMonitorAnimationId) {
        cancelAnimationFrame(speechMonitorAnimationId);
        speechMonitorAnimationId = null;
    }
    if (audioStream) {
        audioStream.getTracks().forEach((track) => track.stop());
        audioStream = null;
    }

    stopVoiceVisualizer();
    mediaRecorder = null;
    audioChunks = [];
    speechDetected = false;
    silenceStartTime = null;

    const button = document.getElementById("record-answer-button");
    if (button) {
        button.disabled = false;
        button.textContent = isAutoVoiceMode ? "Voice Mode Enabled" : "Enable Voice Mode";
    }
}

function stopAutoVoiceMode() {
    isAutoVoiceMode = false;
    cancelAutoRecording();
    if (isLiveRecording) stopRecording(false);
    resetRecordingControls();
}

document.getElementById("record-answer-button")?.addEventListener("click", toggleRecording);
