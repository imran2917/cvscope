/* Interview session controller (setup, streaming Q&A, resume, end, and final report view) */

let interviewTargetJobs = [];

let currentInterviewId = null;
let currentQuestionCount = 0;
let currentQuestionNumber = 0;

let pendingSubmissionId = null;
let pendingAnswer = null;
let pendingUserMessageElement = null;
let isEndingInterview = false;

let lastQuestionSpeechEvents = [];

// ---------------------------------------------------------------------------
// Helpers & UI Rendering
// ---------------------------------------------------------------------------

function createSubmissionId() {
    return `submission-${Date.now()}-${Math.floor(Math.random() * 1000000)}`;
}

function appendTextElement(parent, tag, text, className = "") {
    const element = document.createElement(tag);
    if (className) element.className = className;
    element.textContent = text;
    parent.appendChild(element);
    return element;
}

function scrollMessagesToBottom() {
    const container = document.getElementById("interview-messages");
    if (container) container.scrollTop = container.scrollHeight;
}

function displayMessage(sender, message) {
    const container = document.getElementById("interview-messages");
    const className = sender === "assistant" ? "interview-message ai-message" : "interview-message user-message";
    const element = appendTextElement(container, "div", message || "", className);
    scrollMessagesToBottom();
    return element;
}

function showInterviewChat() {
    document.getElementById("interview-setup-panel").hidden = true;
    document.getElementById("interview-chat-panel").hidden = false;
}

function setProgressText(text) {
    document.getElementById("interview-progress").textContent = text;
}

function updateInterviewProgress(question) {
    if (!question) return;
    const match = question.match(/(?:^|\n)\s*\**Question\s+(\d+)/i);
    if (match) currentQuestionNumber = Number(match[1]);

    setProgressText(
        currentQuestionNumber > 0
            ? `Question ${currentQuestionNumber}/${currentQuestionCount}`
            : "Interview in progress",
    );
}

function setInterviewLoading(loading) {
    document.getElementById("send-answer-button").disabled = loading;
    setProgressText(
        loading
            ? "AI is processing your answer..."
            : `Question ${currentQuestionNumber}/${currentQuestionCount}`,
    );
}

// ---------------------------------------------------------------------------
// Target Job Selection & Preview
// ---------------------------------------------------------------------------

async function loadInterviewTargetJobs() {
    try {
        interviewTargetJobs = await apiRequest("/job/all_jobs");
        const select = document.getElementById("interview-target-job");
        select.innerHTML = '<option value="">Select Target Job</option>';

        interviewTargetJobs.forEach((job) => {
            const option = document.createElement("option");
            option.value = job.id;
            option.textContent = job.role_title;
            select.appendChild(option);
        });
    } catch (error) {
        alert(error.message);
    }
}

function displaySelectedJob(job) {
    const preview = document.getElementById("target-job-preview");
    if (!job) {
        preview.hidden = true;
        return;
    }

    preview.hidden = false;
    document.getElementById("preview-job-title").textContent = job.role_title || "";
    document.getElementById("preview-seniority").textContent = job.seniority_level || "";
    document.getElementById("preview-job-description").textContent = job.role_description || "";

    const skills = document.getElementById("preview-job-skills");
    skills.innerHTML = "";
    (job.role_skills || []).forEach((skill) => appendTextElement(skills, "span", skill));

    const responsibilities = document.getElementById("preview-job-responsibilities");
    responsibilities.innerHTML = "";
    (job.target_job_descriptions || []).forEach((item) => appendTextElement(responsibilities, "li", item));
}

function handleTargetJobSelection() {
    const id = document.getElementById("interview-target-job").value;
    displaySelectedJob(interviewTargetJobs.find((item) => item.id == id));
}

// ---------------------------------------------------------------------------
// NDJSON Streaming Client
// ---------------------------------------------------------------------------

async function readInterviewStream(payload, onText) {
    if (!getAuthToken()) {
        throw new Error("Authentication token is missing.");
    }
    if (payload.action !== "resume") {
        lastQuestionSpeechEvents = [];
        audioQueue = Promise.resolve();
    }

    const response = await fetch(`${API_BASE_URL}/interview/stream`, {
        method: "POST",
        headers: getAuthHeaders(true),
        body: JSON.stringify(payload),
    });

    if (!response.ok) {
        let message = "Interview streaming failed.";
        try {
            const data = await response.json();
            message = data.detail || message;
        } catch {
            // Keep default message when response body is not JSON.
        }
        throw new Error(message);
    }

    if (!response.body) {
        throw new Error("Streaming is not supported.");
    }

    const reader = response.body.getReader();
    const decoder = new TextDecoder();
    let buffer = "";
    let completeEvent = null;

    function processEvent(line) {
        if (!line.trim()) return;
        const event = JSON.parse(line);

        if (event.event === "text") {
            onText(event.content || "");
        } else if (event.event === "speech") {
            lastQuestionSpeechEvents.push(event);
            if (event.audio) {
                audioQueue = audioQueue
                    .then(() => playSpeechEvent(event, onText))
                    .catch((error) => {
                        console.error("Speech playback error:", error);
                        onText((event.text || "") + " ");
                    });
            } else {
                onText((event.text || "") + " ");
            }
        } else if (event.event === "complete") {
            completeEvent = event;
        } else if (event.event === "error") {
            throw new Error(event.message || "Interview failed.");
        }
    }

    while (true) {
        const { value, done } = await reader.read();
        if (done) break;
        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split("\n");
        buffer = lines.pop();
        lines.forEach(processEvent);
    }

    buffer += decoder.decode();
    if (buffer.trim()) processEvent(buffer);

    await audioQueue;

    if (isAutoVoiceMode && payload.action !== "resume" && completeEvent?.status !== "completed") {
        startAutoRecording();
    }

    return completeEvent;
}

// ---------------------------------------------------------------------------
// Interview Actions (Start, Resume, Answer, End)
// ---------------------------------------------------------------------------

async function startInterview() {
    const startButton = document.getElementById("start-interview-button");
    startButton.disabled = true;

    try {
        if (!currentInterviewId) {
            const jobId = document.getElementById("interview-target-job").value;
            if (!jobId) {
                alert("Please select a target job first.");
                return;
            }

            currentQuestionCount = Number(document.getElementById("interview-question-count").value);
            const result = await apiRequest("/interview/create", {
                method: "POST",
                body: JSON.stringify({
                    target_job_id: Number(jobId),
                    experience_level: document.getElementById("interview-experience-level").value,
                    question_count: currentQuestionCount,
                }),
            });
            currentInterviewId = result.id;
        }

        currentQuestionNumber = 0;
        noSpeechRetryCount = 0;
        isAutoVoiceMode = true;

        showInterviewChat();
        document.getElementById("interview-messages").innerHTML = "";
        setProgressText("Starting interview...");

        const endButton = document.getElementById("end-interview-button");
        if (endButton) endButton.disabled = false;

        const assistantMessage = displayMessage("assistant", "");
        const completeEvent = await readInterviewStream(
            { action: "start", interview_id: currentInterviewId },
            (chunk) => {
                assistantMessage.textContent += chunk;
                scrollMessagesToBottom();
            },
        );

        if (!assistantMessage.textContent) {
            assistantMessage.textContent = completeEvent?.question || "";
        }
        updateInterviewProgress(completeEvent?.question || assistantMessage.textContent);
    } catch (error) {
        alert(error.message);
        console.error("Start interview error:", error);
    } finally {
        startButton.disabled = false;
    }
}

async function resumeInterview(interviewId) {
    const sendButton = document.getElementById("send-answer-button");
    const answerInput = document.getElementById("interview-answer");

    try {
        sendButton.disabled = true;
        answerInput.disabled = true;
        setProgressText("Resuming interview...");

        const response = await apiRequest(`/interview/resume/${interviewId}`);
        currentInterviewId = response.interview_id;
        currentQuestionCount = Number(response.question_count || currentQuestionCount);
        currentQuestionNumber = Number(response.question_number || 0);

        if (!response.question) throw new Error("Current question was not received.");

        showInterviewChat();
        document.getElementById("interview-messages").innerHTML = "";
        (response.messages || []).forEach((msg) => displayMessage(msg.sender, msg.message));
        updateInterviewProgress(response.question);

        const endButton = document.getElementById("end-interview-button");
        if (endButton) endButton.disabled = false;
    } catch (error) {
        alert(error.message);
        console.error("Resume error:", error);
    } finally {
        answerInput.disabled = false;
        sendButton.disabled = false;
    }
}

async function sendAnswer() {
    const answerInput = document.getElementById("interview-answer");
    const message = answerInput.value.trim();

    if (!message || !currentInterviewId) {
        alert("Please enter your answer.");
        return;
    }

    if (!pendingSubmissionId) {
        pendingSubmissionId = createSubmissionId();
        pendingAnswer = message;
    }
    if (message !== pendingAnswer) {
        alert("Please retry your previous answer.");
        return;
    }

    // Stop any active mic capture or countdown before sending a manual or voice answer.
    cancelAutoRecording();
    clearInactivityCountdown();
    if (isLiveRecording) stopRecording(false, false);

    setInterviewLoading(true);
    let assistantMessage = null;

    try {
        if (!pendingUserMessageElement) {
            pendingUserMessageElement = displayMessage("user", pendingAnswer);
        }
        assistantMessage = displayMessage("assistant", "");

        const completeEvent = await readInterviewStream(
            {
                action: "answer",
                interview_id: currentInterviewId,
                message: pendingAnswer,
                submission_id: pendingSubmissionId,
            },
            (chunk) => {
                assistantMessage.textContent += chunk;
                scrollMessagesToBottom();
            },
        );

        if (!completeEvent) throw new Error("Interview completion event missing.");

        pendingSubmissionId = null;
        pendingAnswer = null;
        pendingUserMessageElement = null;
        answerInput.value = "";

        if (completeEvent.status === "completed") {
            stopAutoVoiceMode();
            answerInput.disabled = true;
            document.getElementById("send-answer-button").disabled = true;
            setProgressText("Interview Completed");
            assistantMessage.remove();

            const endButton = document.getElementById("end-interview-button");
            if (endButton) endButton.disabled = true;

            const reportData = await apiRequest(`/interview/report/${currentInterviewId}`);
            displayFinalReport(reportData);
            return;
        }

        noSpeechRetryCount = 0;
        if (!assistantMessage.textContent) {
            assistantMessage.textContent = completeEvent.question || "";
        }
        updateInterviewProgress(completeEvent.question || assistantMessage.textContent);
    } catch (error) {
        alert(error.message);
        console.error("Answer error:", error);
        assistantMessage?.remove();
    } finally {
        if (!answerInput.disabled) setInterviewLoading(false);
    }
}

async function endInterview(askConfirmation = true) {
    if (!currentInterviewId || isEndingInterview) return;

    if (askConfirmation) {
        const confirmed = confirm("Are you sure you want to end this interview?");
        if (!confirmed) return;
    }

    isEndingInterview = true;
    stopAutoVoiceMode();

    const button = document.getElementById("end-interview-button");
    if (button) button.disabled = true;

    try {
        await apiRequest(`/interview/end/${currentInterviewId}`, { method: "POST" });
        setProgressText("Interview Ended");
        document.getElementById("interview-answer").disabled = true;
        document.getElementById("send-answer-button").disabled = true;
        window.location.href = "interview-history.html";
    } catch (error) {
        isEndingInterview = false;
        if (button) button.disabled = false;
        alert(error.message);
        console.error("End interview error:", error);
    }
}

// ---------------------------------------------------------------------------
// Final Report Rendering
// ---------------------------------------------------------------------------

function addReportList(container, headingText, items) {
    if (items === null || items === undefined) return;

    const section = document.createElement("div");
    appendTextElement(section, "h3", headingText);
    const list = document.createElement("ul");

    if (Array.isArray(items)) {
        items.forEach((value) => {
            appendTextElement(list, "li", typeof value === "object" ? JSON.stringify(value) : String(value));
        });
    } else if (typeof items === "object") {
        Object.entries(items).forEach(([key, value]) => {
            appendTextElement(list, "li", `${key}: ${value}`);
        });
    } else {
        appendTextElement(list, "li", String(items));
    }

    section.appendChild(list);
    container.appendChild(section);
}

function displayCommunicationEvaluations(container, evaluations) {
    if (!Array.isArray(evaluations) || !evaluations.length) return;

    const section = document.createElement("div");
    appendTextElement(section, "h3", "Communication Feedback");

    evaluations.forEach((evaluation) => {
        const card = document.createElement("div");
        card.className = "communication-evaluation-card";
        appendTextElement(card, "p", `Answer: ${evaluation.answer || "Not available"}`);
        addReportList(card, "Communication Scores", {
            Clarity: evaluation.clarity,
            Fluency: evaluation.fluency,
            Confidence: evaluation.confidence,
            Relevance: evaluation.relevance,
            Structure: evaluation.structure,
        });
        appendTextElement(card, "p", `Feedback: ${evaluation.feedback || "No feedback available."}`);
        section.appendChild(card);
    });

    container.appendChild(section);
}

function displayFinalReport(data) {
    if (!data?.report) {
        alert("No final report received.");
        return;
    }

    const { report, communication } = data;
    let container = document.getElementById("interview-report");
    if (!container) {
        container = document.createElement("section");
        container.id = "interview-report";
        document.getElementById("interview-chat-panel").appendChild(container);
    }

    container.innerHTML = "";
    appendTextElement(container, "h2", "Interview Final Report");
    appendTextElement(container, "h3", `Technical Overall Score: ${report.overall_score ?? "N/A"}`);
    appendTextElement(container, "p", report.summary || "No summary available.");

    addReportList(container, "Technical Strengths", report.strengths);
    addReportList(container, "Technical Weaknesses", report.weaknesses);
    addReportList(container, "Recommendations", report.recommendations);
    addReportList(container, "Skill Analysis", report.skill_analysis);

    if (communication) {
        appendTextElement(container, "h2", "Communication Evaluation");
        addReportList(container, "Average Communication Scores", communication.average_scores);
        displayCommunicationEvaluations(container, communication.evaluations);
    }

    container.scrollIntoView({ behavior: "smooth", block: "start" });
}

// ---------------------------------------------------------------------------
// Initialization
// ---------------------------------------------------------------------------

async function initializeInterviewFromUrl() {
    const params = new URLSearchParams(window.location.search);
    const interviewId = params.get("interview_id");
    const status = params.get("status");
    currentQuestionCount = Number(params.get("question_count") || 0);

    if (!interviewId) {
        await loadInterviewTargetJobs();
        return;
    }

    currentInterviewId = Number(interviewId);
    if (status === "pending") {
        await startInterview();
    } else if (status === "in_progress") {
        await resumeInterview(currentInterviewId);
    } else {
        alert("Invalid interview status.");
    }
}

document.getElementById("interview-target-job")?.addEventListener("change", handleTargetJobSelection);
document.getElementById("start-interview-button")?.addEventListener("click", (event) => {
    event.preventDefault();
    startInterview();
});
document.getElementById("send-answer-button")?.addEventListener("click", (event) => {
    event.preventDefault();
    sendAnswer();
});
document.getElementById("end-interview-button")?.addEventListener("click", (event) => {
    event.preventDefault();
    endInterview();
});

initializeInterviewFromUrl();
