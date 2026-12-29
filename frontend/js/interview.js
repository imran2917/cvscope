
let interviewTargetJobs = [];

let currentInterviewId = null;
let currentQuestionCount = 0;
let currentQuestionNumber = 0;

let pendingSubmissionId = null;
let pendingAnswer = null;


// Generate a unique ID for every answer submission.
function createSubmissionId() {
    return "submission-" + Date.now() + "-" +
        Math.floor(Math.random() * 1000000);
}


// Load saved Target Jobs.
async function loadInterviewTargetJobs() {
    try {
        interviewTargetJobs = await apiRequest("/job/all_jobs");

        const targetJobSelect = document.getElementById(
            "interview-target-job"
        );

        targetJobSelect.innerHTML =
            '<option value="">Select Target Job</option>';

        for (let i = 0; i < interviewTargetJobs.length; i++) {
            const option = document.createElement("option");

            option.value = interviewTargetJobs[i].id;
            option.textContent = interviewTargetJobs[i].role_title;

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

    const selectedJob = interviewTargetJobs.find(function (job) {
        return job.id == selectedJobId;
    });

    displaySelectedJob(selectedJob);
}


// Display selected Target Job details.
function displaySelectedJob(job) {
    const preview = document.getElementById("target-job-preview");

    if (!job) {
        preview.hidden = true;
        return;
    }

    preview.hidden = false;

    document.getElementById("preview-job-title").textContent =
        job.role_title || "";

    document.getElementById("preview-seniority").textContent =
        job.seniority_level || "";

    document.getElementById("preview-job-description").textContent =
        job.role_description || "";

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

    const responsibilities = job.target_job_descriptions || [];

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
}


// Open chat panel and hide setup panel.
function showInterviewChat() {
    document.getElementById(
        "interview-setup-panel"
    ).hidden = true;

    document.getElementById(
        "interview-chat-panel"
    ).hidden = false;
}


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
        progressElement.textContent = "Interview in progress";
    }
}


// Show loading state while API is processing.
function setInterviewLoading(isLoading) {
    const sendButton = document.getElementById(
        "send-answer-button"
    );

    const progressElement = document.getElementById(
        "interview-progress"
    );

    sendButton.disabled = isLoading;

    if (isLoading) {
        progressElement.textContent = "AI is processing your answer...";
    } else if (currentQuestionNumber > 0 && currentQuestionCount > 0) {
        progressElement.textContent =
            `Question ${currentQuestionNumber}/${currentQuestionCount}`;
    } else {
        progressElement.textContent = "Interview in progress";
    }
}


// Create and start a new or pending interview.
async function startInterview() {
    const startButton = document.getElementById(
        "start-interview-button"
    );

    startButton.disabled = true;

    try {
        // Create a new interview only when ID does not exist.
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

        document.getElementById(
            "interview-progress"
        ).textContent = "Starting interview...";

        // Start the existing pending interview.
        const startResponse = await apiRequest(
            "/interview/start",
            {
                method: "POST",
                body: JSON.stringify({
                    interview_id: currentInterviewId
                })
            }
        );

        showInterviewChat();

        document.getElementById(
            "interview-messages"
        ).innerHTML = "";

        displayMessage(
            "assistant",
            "Welcome! Your personalized interview has started."
        );

        displayMessage(
            "assistant",
            startResponse.question
        );

        updateInterviewProgress(startResponse.question);

    } catch (error) {
        alert(error.message);

        console.log("Interview start error:", error);

    } finally {
        startButton.disabled = false;
    }
}


// Resume an existing in-progress interview.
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

        // Get existing interview data and conversation.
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

        // Open the existing interview chat.
        showInterviewChat();

        const messagesContainer = document.getElementById(
            "interview-messages"
        );

        messagesContainer.innerHTML = "";

        // Restore previous conversation.
        if (Array.isArray(response.messages)) {
            response.messages.forEach(function (message) {
                displayMessage(
                    message.sender,
                    message.message
                );
            });
        }

        // Update progress using the current question.
        updateInterviewProgress(response.question);

    } catch (error) {
        alert(error.message);

        console.log("Interview resume error:", error);

    } finally {
        answerInput.disabled = false;
        sendButton.disabled = false;
    }
}


// Read interview information passed from History page.
async function initializeInterviewFromUrl() {
    const params = new URLSearchParams(
        window.location.search
    );

    const interviewId = params.get("interview_id");
    const interviewStatus = params.get("status");
    const questionCount = params.get("question_count");

    // Normal interview page.
    if (!interviewId) {
        await loadInterviewTargetJobs();
        return;
    }

    currentInterviewId = Number(interviewId);

    currentQuestionCount = Number(questionCount || 0);

    // Existing pending interview.
    if (interviewStatus === "pending") {
        await startInterview();
        return;
    }

    // Existing in-progress interview.
    if (interviewStatus === "in_progress") {
        await resumeInterview(currentInterviewId);
        return;
    }

    alert(
        "Invalid interview status. Please return to interview history."
    );
}


// Submit candidate answer.
async function sendAnswer() {
    const answerInput = document.getElementById(
        "interview-answer"
    );

    const sendButton = document.getElementById(
        "send-answer-button"
    );

    const message = answerInput.value.trim();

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

    // Keep the same submission ID when retrying a failed request.
    if (!pendingSubmissionId) {
        pendingSubmissionId = createSubmissionId();
        pendingAnswer = message;
    }

    if (message !== pendingAnswer) {
        alert("Please retry your previous answer first.");
        return;
    }

    setInterviewLoading(true);

    try {
        const response = await apiRequest(
            "/interview/message",
            {
                method: "POST",

                body: JSON.stringify({
                    interview_id: currentInterviewId,
                    submission_id: pendingSubmissionId,
                    message: pendingAnswer
                })
            }
        );

        displayMessage("user", pendingAnswer);

        pendingSubmissionId = null;
        pendingAnswer = null;

        answerInput.value = "";

        // Interview completed.
        if (response.status === "completed") {
            answerInput.disabled = true;
            sendButton.disabled = true;

            document.getElementById(
                "interview-progress"
            ).textContent = "Interview Completed";

            try {
                // Fetch complete saved technical and communication report.
                const reportData = await apiRequest(
                    `/interview/report/${currentInterviewId}`
                );

                displayFinalReport(reportData);

            } catch (error) {
                alert(
                    "Interview completed, but report could not be loaded."
                );

                console.log("Report loading error:", error);
            }

            return;
        }

        // Display next question or follow-up.
        if (response.question) {
            displayMessage(
                "assistant",
                response.question
            );

            updateInterviewProgress(response.question);
        }

    } catch (error) {
        alert(error.message);

        console.log("Answer submission error:", error);

    } finally {
        if (!answerInput.disabled) {
            setInterviewLoading(false);
        }
    }
}


// Display technical and communication reports.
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

    // Technical overall score.
    const score = document.createElement("h3");

    score.textContent =
        `Technical Overall Score: ${report.overall_score ?? "N/A"}`;

    reportContainer.appendChild(score);

    // Technical summary.
    const summary = document.createElement("p");

    summary.textContent =
        report.summary || "No summary available.";

    reportContainer.appendChild(summary);

    // Technical evaluation sections.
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

    // Communication evaluation section.
    if (communication) {
        const communicationHeading = document.createElement("h2");

        communicationHeading.textContent =
            "Communication Evaluation";

        reportContainer.appendChild(communicationHeading);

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
function displayCommunicationEvaluations(container, evaluations) {

    if (!Array.isArray(evaluations) || evaluations.length === 0) {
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

        card.className = "communication-evaluation-card";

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
function addReportList(container, headingText, items) {
    if (items === null || items === undefined) {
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


// Event listeners.
document.getElementById(
    "interview-target-job"
).addEventListener(
    "change",
    handleTargetJobSelection
);

document.getElementById(
    "start-interview-button"
).addEventListener(
    "click",
    startInterview
);

document.getElementById(
    "send-answer-button"
).addEventListener(
    "click",
    sendAnswer
);


// Initialize interview page.
initializeInterviewFromUrl();
