
/* =====================================================
   1. INTERVIEW VARIABLES
===================================================== */

let interviewTargetJobs = [];

let currentInterviewId = null;
let currentQuestionCount = 0;
let currentQuestionNumber = 0;

let pendingSubmissionId = null;
let pendingAnswer = null;
let pendingUserMessageElement = null;


/* =====================================================
   2. VOICE RECORDING VARIABLES
===================================================== */

let mediaRecorder = null;
let audioStream = null;
let audioChunks = [];

let voiceAudioContext = null;
let voiceAnalyser = null;
let voiceAnimationId = null;

let isLiveRecording = false;
let isTranscribing = false;

let speechDetected = false;
let silenceStartTime = null;

const SILENCE_DURATION = 5000;
const SPEECH_THRESHOLD = 0.015;
const SPEECH_START_TIMEOUT = 30000;


/* =====================================================
   3. COMMON INTERVIEW HELPERS
===================================================== */

// Generate a unique ID for every answer.
function createSubmissionId() {

    return "submission-" +
        Date.now() + "-" +
        Math.floor(Math.random() * 1000000);
}


// Load saved Target Jobs.
async function loadInterviewTargetJobs() {

    try {

        interviewTargetJobs = await apiRequest(
            "/job/all_jobs"
        );

        const targetJobSelect = document.getElementById(
            "interview-target-job"
        );

        targetJobSelect.innerHTML =
            '<option value="">Select Target Job</option>';

        for (let i = 0; i < interviewTargetJobs.length; i++) {

            const option = document.createElement("option");

            option.value = interviewTargetJobs[i].id;

            option.textContent =
                interviewTargetJobs[i].role_title;

            targetJobSelect.appendChild(option);
        }

    } catch (error) {

        alert(error.message);

        console.log("Target jobs error:", error);
    }
}


// Handle Target Job selection.
function handleTargetJobSelection() {

    const selectedJobId = document.getElementById(
        "interview-target-job"
    ).value;

    const selectedJob = interviewTargetJobs.find(
        function (job) {
            return job.id == selectedJobId;
        }
    );

    displaySelectedJob(selectedJob);
}


// Display selected Target Job details.
function displaySelectedJob(job) {

    const preview = document.getElementById(
        "target-job-preview"
    );

    if (!job) {

        preview.hidden = true;

        return;
    }

    preview.hidden = false;

    document.getElementById(
        "preview-job-title"
    ).textContent = job.role_title || "";

    document.getElementById(
        "preview-seniority"
    ).textContent = job.seniority_level || "";

    document.getElementById(
        "preview-job-description"
    ).textContent = job.role_description || "";

    const skillsContainer = document.getElementById(
        "preview-job-skills"
    );

    skillsContainer.innerHTML = "";

    const skills = job.role_skills || [];

    for (let i = 0; i < skills.length; i++) {

        const skill = document.createElement("span");

        skill.textContent = skills[i];

        skillsContainer.appendChild(skill);
    }

    const responsibilitiesContainer = document.getElementById(
        "preview-job-responsibilities"
    );

    responsibilitiesContainer.innerHTML = "";

    const responsibilities =
        job.target_job_descriptions || [];

    for (let i = 0; i < responsibilities.length; i++) {

        const item = document.createElement("li");

        item.textContent = responsibilities[i];

        responsibilitiesContainer.appendChild(item);
    }
}


// Display a message in interview chat.
function displayMessage(sender, message) {

    const messagesContainer = document.getElementById(
        "interview-messages"
    );

    const messageElement = document.createElement("div");

    messageElement.className =
        sender === "assistant"
            ? "interview-message ai-message"
            : "interview-message user-message";

    messageElement.textContent = message || "";

    messagesContainer.appendChild(messageElement);

    messagesContainer.scrollTop =
        messagesContainer.scrollHeight;

    return messageElement;
}


// Create an empty AI message bubble for streaming.
function createStreamingMessage() {

    return displayMessage("assistant", "");
}


// Open chat panel.
function showInterviewChat() {

    document.getElementById(
        "interview-setup-panel"
    ).hidden = true;

    document.getElementById(
        "interview-chat-panel"
    ).hidden = false;

    document.getElementById(
        "record-answer-button"
    ).disabled = false;
}


/* =====================================================
   4. STREAMING API HELPER
===================================================== */

// Read NDJSON events from the streaming API.

// Read NDJSON events and play AI speech.

async function readInterviewStream(payload, onText) {

    const token = localStorage.getItem("access_token");

    if (!token) {
        throw new Error("Authentication token is missing.");
    }

    const response = await fetch(
        `${API_BASE_URL}/interview/stream`,
        {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
                "Authorization": "jwt " + token
            },
            body: JSON.stringify(payload)
        }
    );

    if (!response.ok) {

        let errorMessage = "Interview streaming failed.";

        try {
            const errorData = await response.json();
            errorMessage = errorData.detail || errorMessage;
        } catch (error) {
            // Use default error message.
        }

        throw new Error(errorMessage);
    }

    if (!response.body) {
        throw new Error("Streaming response is not supported.");
    }

    const reader = response.body.getReader();
    const decoder = new TextDecoder();

    let buffer = "";
    let completeEvent = null;

    // Maintain sequential audio playback.
    let audioQueue = Promise.resolve();


    // Play one phrase and display its words.
    async function playSpeechEvent(event) {

        const words = (event.text || "")
            .split(/\s+/)
            .filter(Boolean);

        if (!words.length || !event.audio) {
            onText((event.text || "") + " ");
            return;
        }

        const binary = atob(event.audio);
        const audioBytes = new Uint8Array(binary.length);

        for (let i = 0; i < binary.length; i++) {
            audioBytes[i] = binary.charCodeAt(i);
        }

        const audioBlob = new Blob(
            [audioBytes],
            { type: "audio/wav" }
        );

        const audioUrl = URL.createObjectURL(audioBlob);
        const audio = new Audio(audioUrl);

        const totalCharacters = words.reduce(
            (total, word) => total + word.length,
            0
        );

        let displayedWords = 0;
        let displayedCharacters = 0;


        // Reveal words based on audio progress.
        function revealWords() {

            if (
                !Number.isFinite(audio.duration) ||
                audio.duration <= 0
            ) {
                return;
            }

            const progress = Math.min(
                audio.currentTime / audio.duration,
                1
            );

            const targetCharacters =
                totalCharacters * progress;

            while (displayedWords < words.length) {

                const nextWord = words[displayedWords];

                if (
                    displayedCharacters + nextWord.length >
                    targetCharacters
                ) {
                    break;
                }

                onText(nextWord + " ");

                displayedCharacters += nextWord.length;
                displayedWords++;
            }
        }

        audio.addEventListener("timeupdate", revealWords);

        try {

            const playbackFinished = new Promise(
                (resolve, reject) => {

                    audio.addEventListener(
                        "ended",
                        resolve,
                        { once: true }
                    );

                    audio.addEventListener(
                        "error",
                        () => reject(
                            new Error("Audio playback failed.")
                        ),
                        { once: true }
                    );
                }
            );

            await audio.play();
            await playbackFinished;

        } catch (error) {

            console.error("Speech playback error:", error);

        } finally {

            audio.removeEventListener(
                "timeupdate",
                revealWords
            );

            // Display remaining words.
            while (displayedWords < words.length) {

                onText(words[displayedWords] + " ");
                displayedWords++;
            }

            URL.revokeObjectURL(audioUrl);
        }
    }


    // Process one NDJSON event.
    function processEvent(line) {

        if (!line.trim()) {
            return;
        }

        const event = JSON.parse(line);

        if (event.event === "text") {

            // Support older text-only backend events.
            onText(event.content || "");

        } else if (event.event === "speech") {

            // Queue phrases in their original order.
            audioQueue = audioQueue.then(
                () => playSpeechEvent(event)
            );

        } else if (event.event === "complete") {

            completeEvent = event;

        } else if (event.event === "error") {

            throw new Error(
                event.message || "Interview processing failed."
            );
        }
    }


    // Read streaming response.
    while (true) {

        const { value, done } = await reader.read();

        if (done) {
            break;
        }

        buffer += decoder.decode(value, { stream: true });

        const lines = buffer.split("\n");

        buffer = lines.pop();

        for (const line of lines) {
            processEvent(line);
        }
    }

    // Flush remaining decoder data.
    buffer += decoder.decode();

    if (buffer.trim()) {
        processEvent(buffer);
    }

    // Wait for all audio phrases to finish.
    await audioQueue;

    return completeEvent;
}




/* =====================================================
   5. INTERVIEW PROGRESS AND LOADING
===================================================== */

// Update interview progress.
function updateInterviewProgress(question) {

    const progressElement = document.getElementById(
        "interview-progress"
    );

    if (!question) {
        return;
    }

    const match = question.match(
        /(?:^|\n)\s*\**Question\s+(\d+)/i
    );

    if (match) {

        currentQuestionNumber = Number(match[1]);
    }

    if (currentQuestionNumber > 0 && currentQuestionCount > 0) {

        progressElement.textContent =
            `Question ${currentQuestionNumber}/${currentQuestionCount}`;

    } else {

        progressElement.textContent =
            "Interview in progress";
    }
}


// Show loading state.
function setInterviewLoading(isLoading) {

    const sendButton = document.getElementById(
        "send-answer-button"
    );

    const progressElement = document.getElementById(
        "interview-progress"
    );

    sendButton.disabled = isLoading;

    if (isLoading) {

        progressElement.textContent =
            "AI is processing your answer...";

    } else if (
        currentQuestionNumber > 0 &&
        currentQuestionCount > 0
    ) {

        progressElement.textContent =
            `Question ${currentQuestionNumber}/${currentQuestionCount}`;

    } else {

        progressElement.textContent =
            "Interview in progress";
    }
}


/* =====================================================
   6. START INTERVIEW
===================================================== */

async function startInterview() {

    const startButton = document.getElementById(
        "start-interview-button"
    );

    startButton.disabled = true;

    try {

        if (!currentInterviewId) {

            const selectedJobId = document.getElementById(
                "interview-target-job"
            ).value;

            if (selectedJobId === "") {

                alert("Please select a target job first.");

                return;
            }

            currentQuestionCount = Number(
                document.getElementById(
                    "interview-question-count"
                ).value
            );

            const interviewData = {

                target_job_id: Number(selectedJobId),

                experience_level: document.getElementById(
                    "interview-experience-level"
                ).value,

                question_count: currentQuestionCount
            };

            const createResponse = await apiRequest(
                "/interview/create",
                {
                    method: "POST",
                    body: JSON.stringify(interviewData)
                }
            );

            currentInterviewId = createResponse.id;
        }

        currentQuestionNumber = 0;

        showInterviewChat();

        document.getElementById(
            "interview-messages"
        ).innerHTML = "";

        document.getElementById(
            "interview-progress"
        ).textContent = "Starting interview...";

        displayMessage(
            "assistant",
            "Welcome! Your personalized interview has started."
        );

        // Create one AI bubble for incoming text.
        const assistantMessage = createStreamingMessage();

        const completeEvent = await readInterviewStream(
            {
                action: "start",
                interview_id: currentInterviewId
            },
            function (chunk) {

                assistantMessage.textContent += chunk;

                const messagesContainer =
                    document.getElementById("interview-messages");

                messagesContainer.scrollTop =
                    messagesContainer.scrollHeight;
            }
        );

        // Fallback if text chunks were not received.
        if (!assistantMessage.textContent) {

            assistantMessage.textContent =
                completeEvent.question || "";
        }

        updateInterviewProgress(
            completeEvent.question ||
            assistantMessage.textContent
        );

    } catch (error) {

        alert(error.message);

        console.log("Interview start error:", error);

    } finally {

        startButton.disabled = false;
    }
}


/* =====================================================
   7. RESUME INTERVIEW
===================================================== */

async function resumeInterview(interviewId) {

    const sendButton = document.getElementById(
        "send-answer-button"
    );

    const answerInput = document.getElementById(
        "interview-answer"
    );

    try {

        document.getElementById(
            "interview-progress"
        ).textContent = "Resuming your interview...";

        sendButton.disabled = true;

        answerInput.disabled = true;

        const response = await apiRequest(
            `/interview/resume/${interviewId}`
        );

        currentInterviewId = response.interview_id;

        currentQuestionCount = Number(
            response.question_count || currentQuestionCount
        );

        currentQuestionNumber = Number(
            response.question_number || 0
        );

        if (!response.question) {

            throw new Error(
                "No current interview question was received."
            );
        }

        showInterviewChat();

        const messagesContainer = document.getElementById(
            "interview-messages"
        );

        messagesContainer.innerHTML = "";

        if (Array.isArray(response.messages)) {

            response.messages.forEach(function (message) {

                displayMessage(
                    message.sender,
                    message.message
                );
            });
        }

        updateInterviewProgress(
            response.question
        );

    } catch (error) {

        alert(error.message);

        console.log("Interview resume error:", error);

    } finally {

        answerInput.disabled = false;

        sendButton.disabled = false;
    }
}


/* =====================================================
   8. INITIALIZE INTERVIEW PAGE
===================================================== */

async function initializeInterviewFromUrl() {

    const params = new URLSearchParams(
        window.location.search
    );

    const interviewId = params.get("interview_id");

    const interviewStatus = params.get("status");

    const questionCount = params.get("question_count");

    if (!interviewId) {

        await loadInterviewTargetJobs();

        return;
    }

    currentInterviewId = Number(interviewId);

    currentQuestionCount = Number(
        questionCount || 0
    );

    if (interviewStatus === "pending") {

        await startInterview();

        return;
    }

    if (interviewStatus === "in_progress") {

        await resumeInterview(currentInterviewId);

        return;
    }

    alert(
        "Invalid interview status. Please return to interview history."
    );
}


/* =====================================================
   9. SUBMIT CANDIDATE ANSWER
===================================================== */

async function sendAnswer() {

    const answerInput = document.getElementById(
        "interview-answer"
    );

    const sendButton = document.getElementById(
        "send-answer-button"
    );

    const message = answerInput.value.trim();

    if (isLiveRecording || isTranscribing) {

        alert(
            "Please wait until voice transcription is completed."
        );

        return;
    }

    if (!message) {

        alert("Please enter your answer first.");

        return;
    }

    if (!currentInterviewId) {

        alert(
            "Interview ID is missing. Please start or resume an interview."
        );

        return;
    }

    if (!pendingSubmissionId) {

        pendingSubmissionId = createSubmissionId();

        pendingAnswer = message;
    }

    if (message !== pendingAnswer) {

        alert(
            "Please retry your previous answer first."
        );

        return;
    }

    setInterviewLoading(true);

    let assistantMessage = null;

    try {

        // Display user answer only once.
        if (!pendingUserMessageElement) {

            pendingUserMessageElement = displayMessage(
                "user",
                pendingAnswer
            );
        }

        // Create AI bubble for streamed response.
        assistantMessage = createStreamingMessage();

        const completeEvent = await readInterviewStream(
            {
                action: "answer",
                interview_id: currentInterviewId,
                message: pendingAnswer,
                submission_id: pendingSubmissionId
            },
            function (chunk) {

                assistantMessage.textContent += chunk;

                const messagesContainer =
                    document.getElementById("interview-messages");

                messagesContainer.scrollTop =
                    messagesContainer.scrollHeight;
            }
        );

        // Clear pending state after successful completion.
        pendingSubmissionId = null;

        pendingAnswer = null;

        pendingUserMessageElement = null;

        answerInput.value = "";

        // Handle completed interview.
        if (completeEvent.status === "completed") {

            answerInput.disabled = true;

            sendButton.disabled = true;

            document.getElementById(
                "interview-progress"
            ).textContent = "Interview Completed";

            // Remove empty AI bubble if no question was generated.
            if (!assistantMessage.textContent) {

                assistantMessage.remove();
            }

            const reportData = await apiRequest(
                `/interview/report/${currentInterviewId}`
            );

            displayFinalReport(reportData);

            return;
        }

        // Fallback if no text chunks were received.
        if (!assistantMessage.textContent) {

            assistantMessage.textContent =
                completeEvent.question || "";
        }

        updateInterviewProgress(
            completeEvent.question ||
            assistantMessage.textContent
        );

    } catch (error) {

        alert(error.message);

        console.log(
            "Answer streaming error:",
            error
        );

        // Remove incomplete AI response.
        if (assistantMessage) {

            assistantMessage.remove();
        }

        // Keep pending answer and submission ID for retry.

    } finally {

        if (!answerInput.disabled) {

            setInterviewLoading(false);
        }
    }
}


/* =====================================================
   10. FINAL INTERVIEW REPORT
===================================================== */

function displayFinalReport(reportData) {

    if (!reportData || !reportData.report) {

        alert("No final report was received.");

        return;
    }

    const report = reportData.report;

    const communication = reportData.communication;

    let reportContainer = document.getElementById(
        "interview-report"
    );

    if (!reportContainer) {

        reportContainer = document.createElement("section");

        reportContainer.id = "interview-report";

        document.getElementById(
            "interview-chat-panel"
        ).appendChild(reportContainer);
    }

    reportContainer.innerHTML = "";

    const heading = document.createElement("h2");

    heading.textContent = "Interview Final Report";

    reportContainer.appendChild(heading);

    const score = document.createElement("h3");

    score.textContent =
        `Technical Overall Score: ${report.overall_score ?? "N/A"}`;

    reportContainer.appendChild(score);

    const summary = document.createElement("p");

    summary.textContent =
        report.summary || "No summary available.";

    reportContainer.appendChild(summary);

    addReportList(
        reportContainer,
        "Technical Strengths",
        report.strengths
    );

    addReportList(
        reportContainer,
        "Technical Weaknesses",
        report.weaknesses
    );

    addReportList(
        reportContainer,
        "Recommendations",
        report.recommendations
    );

    addReportList(
        reportContainer,
        "Skill Analysis",
        report.skill_analysis
    );

    if (communication) {

        const communicationHeading =
            document.createElement("h2");

        communicationHeading.textContent =
            "Communication Evaluation";

        reportContainer.appendChild(
            communicationHeading
        );

        addReportList(
            reportContainer,
            "Average Communication Scores",
            communication.average_scores
        );

        displayCommunicationEvaluations(
            reportContainer,
            communication.evaluations
        );

    } else {

        const message = document.createElement("p");

        message.textContent =
            "Communication report is not available.";

        reportContainer.appendChild(message);
    }

    reportContainer.scrollIntoView({
        behavior: "smooth",
        block: "start"
    });
}


// Display individual communication evaluations.
function displayCommunicationEvaluations(
    container,
    evaluations
) {

    if (
        !Array.isArray(evaluations) ||
        evaluations.length === 0
    ) {

        const message = document.createElement("p");

        message.textContent =
            "No communication evaluations available.";

        container.appendChild(message);

        return;
    }

    const section = document.createElement("div");

    const heading = document.createElement("h3");

    heading.textContent = "Communication Feedback";

    section.appendChild(heading);

    for (let i = 0; i < evaluations.length; i++) {

        const evaluation = evaluations[i];

        const card = document.createElement("div");

        card.className =
            "communication-evaluation-card";

        const answer = document.createElement("p");

        answer.textContent =
            `Answer: ${evaluation.answer || "Not available"}`;

        card.appendChild(answer);

        addReportList(
            card,
            "Communication Scores",
            {
                Clarity: evaluation.clarity,
                Fluency: evaluation.fluency,
                Confidence: evaluation.confidence,
                Relevance: evaluation.relevance,
                Structure: evaluation.structure
            }
        );

        const feedback = document.createElement("p");

        feedback.textContent =
            `Feedback: ${evaluation.feedback || "No feedback available."}`;

        card.appendChild(feedback);

        section.appendChild(card);
    }

    container.appendChild(section);
}


// Create report sections safely.
function addReportList(
    container,
    headingText,
    items
) {

    if (
        items === null ||
        items === undefined
    ) {

        return;
    }

    const section = document.createElement("div");

    const heading = document.createElement("h3");

    heading.textContent = headingText;

    section.appendChild(heading);

    if (Array.isArray(items)) {

        const list = document.createElement("ul");

        for (let i = 0; i < items.length; i++) {

            const item = document.createElement("li");

            item.textContent =
                typeof items[i] === "object"
                    ? JSON.stringify(items[i])
                    : String(items[i]);

            list.appendChild(item);
        }

        section.appendChild(list);

    } else if (typeof items === "object") {

        const list = document.createElement("ul");

        for (const key in items) {

            const item = document.createElement("li");

            item.textContent =
                `${key}: ${items[key]}`;

            list.appendChild(item);
        }

        section.appendChild(list);

    } else {

        const paragraph = document.createElement("p");

        paragraph.textContent = String(items);

        section.appendChild(paragraph);
    }

    container.appendChild(section);
}


/* =====================================================
   11. VOICE VISUALIZER
===================================================== */

async function startVoiceVisualizer(stream) {

    const visualizer = document.getElementById(
        "live-voice-visualizer"
    );

    const waveform = document.querySelectorAll(
        "#voice-waveform span"
    );

    voiceAudioContext = new AudioContext();

    await voiceAudioContext.resume();

    voiceAnalyser = voiceAudioContext.createAnalyser();

    voiceAnalyser.fftSize = 2048;

    const microphone =
        voiceAudioContext.createMediaStreamSource(stream);

    microphone.connect(voiceAnalyser);

    const audioData = new Uint8Array(
        voiceAnalyser.fftSize
    );

    visualizer.classList.add("recording");

    function animateWaveform() {

        if (!voiceAnalyser) {
            return;
        }

        voiceAnalyser.getByteTimeDomainData(
            audioData
        );

        let sum = 0;

        for (const value of audioData) {

            const normalized = (value - 128) / 128;

            sum += normalized * normalized;
        }

        const volume = Math.sqrt(
            sum / audioData.length
        );

        waveform.forEach(function (bar, index) {

            const variation = Math.abs(
                Math.sin(Date.now() / 150 + index)
            );

            const height = Math.max(
                5,
                Math.min(40, volume * 180 * variation)
            );

            bar.style.height = `${height}px`;
        });

        voiceAnimationId = requestAnimationFrame(
            animateWaveform
        );
    }

    animateWaveform();
}


// Stop voice visualizer.
function stopVoiceVisualizer() {

    if (voiceAnimationId) {

        cancelAnimationFrame(voiceAnimationId);

        voiceAnimationId = null;
    }

    if (voiceAudioContext) {

        voiceAudioContext.close();

        voiceAudioContext = null;
    }

    voiceAnalyser = null;

    const visualizer = document.getElementById(
        "live-voice-visualizer"
    );

    if (visualizer) {

        visualizer.classList.remove("recording");
    }

    document.querySelectorAll(
        "#voice-waveform span"
    ).forEach(function (bar) {

        bar.style.height = "8px";
    });
}


/* =====================================================
   12. AUDIO FORMAT SELECTION
===================================================== */

// Select a browser-supported audio format.
function getSupportedAudioMimeType() {

    const formats = [
        "audio/webm;codecs=opus",
        "audio/webm",
        "audio/ogg;codecs=opus",
        "audio/mp4"
    ];

    for (const format of formats) {

        if (MediaRecorder.isTypeSupported(format)) {

            return format;
        }
    }

    return "";
}


/* =====================================================
   13. SPEECH AND SILENCE DETECTION
===================================================== */

function getMicrophoneVolume() {

    if (!voiceAnalyser) {
        return 0;
    }

    const audioData = new Uint8Array(
        voiceAnalyser.fftSize
    );

    voiceAnalyser.getByteTimeDomainData(
        audioData
    );

    let sum = 0;

    for (const value of audioData) {

        const normalized = (value - 128) / 128;

        sum += normalized * normalized;
    }

    return Math.sqrt(
        sum / audioData.length
    );
}


// Monitor microphone volume and detect silence.
function monitorSpeechActivity() {

    if (!isLiveRecording) {
        return;
    }

    const volume = getMicrophoneVolume();

    const currentTime = Date.now();

    // Detect when candidate starts speaking.
    if (volume >= SPEECH_THRESHOLD) {

        speechDetected = true;

        silenceStartTime = null;

        document.getElementById(
            "voice-status"
        ).textContent = "Listening...";

    } else if (speechDetected) {

        // Start silence timer after speech.
        if (silenceStartTime === null) {

            silenceStartTime = currentTime;
        }

        const silenceDuration =
            currentTime - silenceStartTime;

        if (silenceDuration >= SILENCE_DURATION) {

            document.getElementById(
                "voice-status"
            ).textContent =
                "Silence detected. Processing your answer...";

            stopRecording();

            return;
        }
    }

    // Avoid recording forever if no speech is detected.
    if (
        !speechDetected &&
        currentTime - recordingStartTime >= SPEECH_START_TIMEOUT
    ) {

        document.getElementById(
            "voice-status"
        ).textContent =
            "No speech detected. Please try again.";

        stopRecording(false);

        return;
    }

    voiceAnimationId = requestAnimationFrame(
        monitorSpeechActivity
    );
}


/* =====================================================
   14. START RECORDING
===================================================== */

let recordingStartTime = 0;

async function startRecording() {

    const recordButton = document.getElementById(
        "record-answer-button"
    );

    const status = document.getElementById(
        "voice-status"
    );

    if (!currentInterviewId) {

        alert("Start or resume an interview first.");

        return;
    }

    if (
        !navigator.mediaDevices ||
        !navigator.mediaDevices.getUserMedia
    ) {

        alert(
            "Microphone access is unavailable. Open this page using localhost or HTTPS."
        );

        return;
    }

    if (!window.MediaRecorder) {

        alert(
            "Your browser does not support audio recording."
        );

        return;
    }

    try {

        recordButton.disabled = true;

        status.textContent =
            "Requesting microphone permission...";

        // Request microphone with browser audio processing.
        audioStream = await navigator.mediaDevices.getUserMedia({

            audio: {
                echoCancellation: true,
                noiseSuppression: true,
                autoGainControl: true
            }
        });

        const mimeType = getSupportedAudioMimeType();

        const recorderOptions = mimeType
            ? { mimeType: mimeType }
            : {};

        mediaRecorder = new MediaRecorder(
            audioStream,
            recorderOptions
        );

        // Reset recording state.
        audioChunks = [];

        speechDetected = false;

        silenceStartTime = null;

        recordingStartTime = Date.now();

        // Collect complete audio recording.
        mediaRecorder.ondataavailable = function (event) {

            if (event.data && event.data.size > 0) {

                audioChunks.push(event.data);
            }
        };

        // Process audio after recording stops.
        mediaRecorder.onstop = async function () {

            if (mediaRecorder.shouldProcessAudio === false) {

                resetRecordingControls();

                return;
            }

            const audioBlob = new Blob(
                audioChunks,
                {
                    type: mediaRecorder.mimeType ||
                        "audio/webm"
                }
            );

            await finishRecording(audioBlob);
        };

        // Start recording.
        mediaRecorder.start(1000);

        isLiveRecording = true;

        await startVoiceVisualizer(audioStream);

        recordButton.disabled = false;

        recordButton.textContent = "Stop Recording";

        status.textContent =
            "Listening... speak your answer.";

        // Start speech and silence monitoring.
        monitorSpeechActivity();

    } catch (error) {

        console.error(
            "Microphone recording error:",
            error
        );

        status.textContent =
            "Could not start recording.";

        resetRecordingControls();

        alert(error.message);
    }
}


/* =====================================================
   15. STOP RECORDING
===================================================== */

function stopRecording(processAudio = true) {

    if (!isLiveRecording) {
        return;
    }

    isLiveRecording = false;

    const recordButton = document.getElementById(
        "record-answer-button"
    );

    recordButton.disabled = true;

    if (voiceAnimationId) {

        cancelAnimationFrame(voiceAnimationId);

        voiceAnimationId = null;
    }

    if (
        mediaRecorder &&
        mediaRecorder.state !== "inactive"
    ) {

        mediaRecorder.shouldProcessAudio = processAudio;

        mediaRecorder.stop();

    } else {

        resetRecordingControls();
    }

    stopVoiceVisualizer();
}


/* =====================================================
   16. FINAL AUDIO TRANSCRIPTION
===================================================== */

async function transcribeRecordedAudio(audioBlob) {

    if (!currentInterviewId) {

        throw new Error("Interview ID is missing.");
    }

    if (!audioBlob || audioBlob.size === 0) {

        throw new Error("Recording contains no audio.");
    }

    const formData = new FormData();

    formData.append(
        "audio",
        audioBlob,
        "interview-answer.webm"
    );

    const token = localStorage.getItem("access_token");

    if (!token) {

        throw new Error("Authentication token is missing.");
    }

    const response = await fetch(
        `${API_BASE_URL}/interview/transcribe?interview_id=${currentInterviewId}`,
        {
            method: "POST",

            headers: {
                "Authorization": "jwt " + token
            },

            body: formData
        }
    );

    const result = await response.json();

    if (!response.ok) {

        throw new Error(
            result.detail || "Audio transcription failed."
        );
    }

    if (!result.transcript || !result.transcript.trim()) {

        throw new Error("No reliable speech detected.");
    }

    return result.transcript.trim();
}


/* =====================================================
   17. FINISH RECORDING AND SUBMIT ANSWER
===================================================== */

async function finishRecording(audioBlob) {

    const recordButton = document.getElementById(
        "record-answer-button"
    );

    const status = document.getElementById(
        "voice-status"
    );

    isTranscribing = true;

    recordButton.disabled = true;

    status.textContent =
        "Transcribing your complete answer...";

    try {

        // Send complete audio to Whisper once.
        const transcript = await transcribeRecordedAudio(
            audioBlob
        );

        // Put transcript in the answer input.
        document.getElementById(
            "interview-answer"
        ).value = transcript;

        status.textContent =
            "Transcription complete. Submitting your answer...";

        // Submit using the streaming interview API.
        isTranscribing = false;

        await sendAnswer();

        status.textContent =
            "Answer processed. You can record your next answer.";

    } catch (error) {

        console.error(
            "Voice transcription error:",
            error
        );

        status.textContent =
            error.message || "Transcription failed.";

        alert(
            "Voice transcription failed: " + error.message
        );

    } finally {

        isTranscribing = false;

        resetRecordingControls();
    }
}


/* =====================================================
   18. RECORDING CONTROLS
===================================================== */

function toggleRecording() {

    if (isTranscribing) {
        return;
    }

    if (isLiveRecording) {

        // Candidate manually stops recording.
        document.getElementById(
            "voice-status"
        ).textContent =
            "Finalizing your answer...";

        stopRecording();

    } else {

        startRecording();
    }
}


// Reset microphone and audio resources.
function resetRecordingControls() {

    isLiveRecording = false;

    if (audioStream) {

        audioStream.getTracks().forEach(
            track => track.stop()
        );

        audioStream = null;
    }

    if (voiceAnimationId) {

        cancelAnimationFrame(voiceAnimationId);

        voiceAnimationId = null;
    }

    if (voiceAudioContext) {

        voiceAudioContext.close();

        voiceAudioContext = null;
    }

    voiceAnalyser = null;

    mediaRecorder = null;

    audioChunks = [];

    speechDetected = false;

    silenceStartTime = null;

    const recordButton = document.getElementById(
        "record-answer-button"
    );

    if (recordButton) {

        recordButton.disabled = false;

        recordButton.textContent = "Start Recording";
    }

    const visualizer = document.getElementById(
        "live-voice-visualizer"
    );

    if (visualizer) {

        visualizer.classList.remove("recording");
    }

    document.querySelectorAll(
        "#voice-waveform span"
    ).forEach(function (bar) {

        bar.style.height = "8px";
    });
}


/* =====================================================
   19. EVENT LISTENERS
===================================================== */

// Target Job selection.
document.getElementById(
    "interview-target-job"
).addEventListener(
    "change",
    handleTargetJobSelection
);


// Start interview.
document.getElementById(
    "start-interview-button"
).addEventListener(
    "click",
    startInterview
);


// Submit text answer.
document.getElementById(
    "send-answer-button"
).addEventListener(
    "click",
    sendAnswer
);


// Start or stop voice recording.
document.getElementById(
    "record-answer-button"
).addEventListener(
    "click",
    toggleRecording
);


// Initialize interview page.
initializeInterviewFromUrl();
