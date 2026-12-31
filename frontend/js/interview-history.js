/* Interview history page controller (active/completed cards, stats, delete, report modal) */

function escapeHTML(value) {
    const element = document.createElement("div");
    element.textContent = value ?? "";
    return element.innerHTML;
}

function isValidScore(value) {
    return value !== null && value !== undefined && value !== "" && Number.isFinite(Number(value));
}

function formatScore(value) {
    return isValidScore(value) ? Number(value).toFixed(1) : "N/A";
}

function clampPercent(value) {
    return Math.min(100, Math.max(0, Number(value) || 0));
}

// ---------------------------------------------------------------------------
// Card Renderers
// ---------------------------------------------------------------------------

function buildCardDetails(interview) {
    return `
        <div class="card-details">
            <div class="card-detail-item">
                <span>Experience Level</span>
                <strong>${escapeHTML(interview.experience_level)}</strong>
            </div>
            <div class="card-detail-item">
                <span>Total Questions</span>
                <strong>${Number(interview.question_count) || 0}</strong>
            </div>
        </div>
    `;
}

function displayPendingInterviews(interviews) {
    const container = document.getElementById("pending-interviews");
    if (!container) return;

    if (!interviews.length) {
        container.innerHTML = '<p class="empty-message">No active interviews found.</p>';
        return;
    }

    container.innerHTML = "";
    interviews.forEach((interview) => {
        const isInProgress = interview.status === "in_progress";
        const progress = clampPercent(interview.progress);
        const card = document.createElement("div");
        card.className = "history-card pending-card";

        card.innerHTML = `
            <div class="card-top">
                <span class="card-label">${isInProgress ? "IN-PROGRESS INTERVIEW" : "PENDING INTERVIEW"}</span>
                <span class="status-badge pending-badge">${isInProgress ? "In Progress" : "Pending"}</span>
            </div>
            <h3 class="card-title">${escapeHTML(interview.role_title)}</h3>
            ${buildCardDetails(interview)}
            <div class="progress-section">
                <div class="progress-info">
                    <span>Interview Progress</span>
                    <strong>${progress}%</strong>
                </div>
                <div class="progress-track">
                    <div class="progress-fill" style="width: ${progress}%"></div>
                </div>
            </div>
            <div class="card-actions">
                <button class="continue-button">Continue Interview</button>
                <button class="delete-button">Delete</button>
            </div>
        `;

        card.querySelector(".continue-button").addEventListener("click", () => continueInterview(interview));
        card.querySelector(".delete-button").addEventListener("click", () => deleteInterview(interview.interview_id));
        container.appendChild(card);
    });
}

function displayCompletedInterviews(interviews) {
    const container = document.getElementById("completed-interviews");
    if (!container) return;

    if (!interviews.length) {
        container.innerHTML = '<p class="empty-message">No completed interviews found.</p>';
        return;
    }

    container.innerHTML = "";
    interviews.forEach((interview) => {
        const validScore = isValidScore(interview.overall_score);
        const progress = validScore ? clampPercent(interview.overall_score) : 0;
        const card = document.createElement("div");
        card.className = "history-card completed-card";

        card.innerHTML = `
            <div class="card-top">
                <span class="card-label">COMPLETED INTERVIEW</span>
                <span class="status-badge completed-badge">Completed</span>
            </div>
            <h3 class="card-title">${escapeHTML(interview.role_title)}</h3>
            ${buildCardDetails(interview)}
            <div class="score-section">
                <span>Technical Overall Score</span>
                <span class="score-value">${validScore ? `${Number(interview.overall_score).toFixed(1)}%` : "N/A"}</span>
            </div>
            <div class="progress-track">
                <div class="progress-fill completed-fill" style="width: ${progress}%"></div>
            </div>
            <div class="card-actions">
                <button class="view-report-button">View Report</button>
                <button class="delete-button">Delete</button>
            </div>
        `;

        card.querySelector(".view-report-button").addEventListener("click", () => viewInterviewReport(interview.interview_id));
        card.querySelector(".delete-button").addEventListener("click", () => deleteInterview(interview.interview_id));
        container.appendChild(card);
    });
}

// ---------------------------------------------------------------------------
// Report Modal Helpers
// ---------------------------------------------------------------------------

function createReportList(items) {
    if (!Array.isArray(items) || !items.length) return "<p>None available.</p>";
    return `<ul class="report-list">${items.map((item) => `<li>${escapeHTML(item)}</li>`).join("")}</ul>`;
}

function createSkillBars(scores) {
    if (!scores || typeof scores !== "object" || Array.isArray(scores) || !Object.keys(scores).length) {
        return "<p>No skill scores available.</p>";
    }

    return Object.entries(scores)
        .map(([skill, value]) => {
            const valid = isValidScore(value);
            const progress = valid ? clampPercent(value) : 0;
            return `
                <div class="skill-item">
                    <div class="skill-info">
                        <strong>${escapeHTML(skill)}</strong>
                        <span>${valid ? Number(value).toFixed(1) : "N/A"}</span>
                    </div>
                    <div class="skill-track">
                        <div class="skill-fill" style="width: ${progress}%"></div>
                    </div>
                </div>
            `;
        })
        .join("");
}

function createMetricCards(scores) {
    if (!scores || typeof scores !== "object" || Array.isArray(scores) || !Object.keys(scores).length) {
        return "<p>No communication scores available.</p>";
    }

    const cards = Object.entries(scores)
        .map(([name, value]) => `
            <div class="metric-card">
                <span>${escapeHTML(name)}</span>
                <strong>${formatScore(value)}</strong>
            </div>
        `)
        .join("");

    return `<div class="communication-metrics">${cards}</div>`;
}

function createCommunicationEvaluations(evaluations) {
    if (!Array.isArray(evaluations) || !evaluations.length) {
        return "<p>No communication evaluations available.</p>";
    }

    return evaluations
        .map((evaluation, index) => `
            <div class="communication-evaluation-card">
                <h4>Answer ${index + 1}</h4>
                <div class="communication-answer">${escapeHTML(evaluation.answer || "No answer available.")}</div>
                <h4>Communication Scores</h4>
                ${createMetricCards({
                    Clarity: evaluation.clarity,
                    Fluency: evaluation.fluency,
                    Confidence: evaluation.confidence,
                    Relevance: evaluation.relevance,
                    Structure: evaluation.structure,
                })}
                <h4 style="margin-top: 18px;">Feedback</h4>
                <div class="communication-feedback">${escapeHTML(evaluation.feedback || "No feedback available.")}</div>
            </div>
        `)
        .join("");
}

function closeReportOnEscape(event) {
    if (event.key === "Escape") closeInterviewReport();
}

function closeInterviewReport() {
    document.getElementById("interview-report-modal")?.remove();
    document.removeEventListener("keydown", closeReportOnEscape);
}

function displayInterviewReport(reportData) {
    const report = reportData?.report;
    const communication = reportData?.communication;
    if (!report) {
        alert("Technical report is not available.");
        return;
    }

    closeInterviewReport();

    const modal = document.createElement("div");
    modal.id = "interview-report-modal";
    modal.className = "report-modal";
    const validScore = isValidScore(report.overall_score);

    modal.innerHTML = `
        <div class="report-container">
            <div class="report-header">
                <h2>Interview Performance Report</h2>
                <button id="close-report-button" class="close-report-button" type="button">Close</button>
            </div>
            <div class="report-score-card">
                <span>Technical Overall Score</span>
                <strong>${validScore ? `${Number(report.overall_score).toFixed(1)}%` : "N/A"}</strong>
            </div>
            <section class="report-section">
                <h3>Performance Summary</h3>
                <p>${escapeHTML(report.summary || "No summary available.")}</p>
            </section>
            <section class="report-section">
                <h3>Technical Strengths</h3>
                ${createReportList(report.strengths)}
            </section>
            <section class="report-section">
                <h3>Areas to Improve</h3>
                ${createReportList(report.weaknesses)}
            </section>
            <section class="report-section">
                <h3>Recommendations</h3>
                ${createReportList(report.recommendations)}
            </section>
            <section class="report-section">
                <h3>Skill Analysis</h3>
                ${createSkillBars(report.skill_analysis)}
            </section>
            <section class="report-section">
                <h3>Communication Performance</h3>
                <p style="margin-bottom: 18px;">Average scores across introductory answers.</p>
                ${createMetricCards(communication?.average_scores)}
            </section>
            <section class="report-section">
                <h3>Individual Communication Feedback</h3>
                ${createCommunicationEvaluations(communication?.evaluations)}
            </section>
        </div>
    `;

    document.body.appendChild(modal);
    document.getElementById("close-report-button").addEventListener("click", closeInterviewReport);
    modal.addEventListener("click", (event) => {
        if (event.target === modal) closeInterviewReport();
    });
    document.addEventListener("keydown", closeReportOnEscape);
}

// ---------------------------------------------------------------------------
// Actions & Statistics
// ---------------------------------------------------------------------------

function continueInterview(interview) {
    const params = new URLSearchParams({
        interview_id: interview.interview_id,
        question_count: interview.question_count,
        status: interview.status,
    });
    window.location.href = `interview.html?${params.toString()}`;
}

async function viewInterviewReport(interviewId) {
    try {
        const response = await apiRequest(`/interview/report/${interviewId}`);
        displayInterviewReport(response);
    } catch (error) {
        console.error("Interview Report Error:", error);
        alert(error.message || "Unable to load interview report.");
    }
}

async function deleteInterview(interviewId) {
    if (!confirm("Are you sure you want to delete this interview? This action cannot be undone.")) return;
    try {
        await apiRequest(`/interview/${interviewId}`, { method: "DELETE" });
        alert("Interview deleted successfully.");
        await loadInterviewHistory();
    } catch (error) {
        console.error("Delete Interview Error:", error);
        alert(error.message || "Unable to delete interview.");
    }
}

function displayInterviewStats(interviews) {
    const completed = interviews.filter((item) => item.status === "completed");
    const pending = interviews.filter((item) => item.status === "pending" || item.status === "in_progress");
    const scored = completed.filter((item) => isValidScore(item.overall_score));
    const average = scored.length
        ? scored.reduce((sum, item) => sum + Number(item.overall_score), 0) / scored.length
        : 0;

    const totalEl = document.getElementById("total-interviews");
    const pendingEl = document.getElementById("pending-count");
    const completedEl = document.getElementById("completed-count");
    const averageEl = document.getElementById("average-score");

    if (totalEl) totalEl.textContent = interviews.length;
    if (pendingEl) pendingEl.textContent = pending.length;
    if (completedEl) completedEl.textContent = completed.length;
    if (averageEl) averageEl.textContent = average.toFixed(1);
}

async function loadInterviewHistory() {
    try {
        const interviews = await apiRequest("/interview/history");
        const pendingInterviews = interviews.filter(
            (item) => item.status === "pending" || item.status === "in_progress",
        );
        const completedInterviews = interviews.filter((item) => item.status === "completed");

        displayPendingInterviews(pendingInterviews);
        displayCompletedInterviews(completedInterviews);
        displayInterviewStats(interviews);
    } catch (error) {
        console.error("Interview History Error:", error);
    }
}

loadInterviewHistory();
