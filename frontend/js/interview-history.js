
// ============================================
// Interview History Data
// ============================================

let pendingInterviews = [];
let completedInterviews = [];


// ============================================
// Utility Functions
// ============================================

// Escape HTML values before displaying them.
function escapeHTML(value) {

    const element = document.createElement("div");

    element.textContent = value ?? "";

    return element.innerHTML;
}


// Check whether a score is valid.
function isValidScore(value) {

    return (
        value !== null &&
        value !== undefined &&
        value !== "" &&
        Number.isFinite(Number(value))
    );
}


// Format score values.
function formatScore(value) {

    return isValidScore(value)
        ? Number(value).toFixed(1)
        : "N/A";
}


// ============================================
// Pending Interview Cards
// ============================================

function displayPendingInterviews(interviews) {

    const container = document.getElementById("pending-interviews");

    if (!container) return;

    if (interviews.length === 0) {

        container.innerHTML = `
            <p class="empty-message">
                No active interviews found.
            </p>
        `;

        return;
    }

    container.innerHTML = "";

    interviews.forEach(interview => {

        const isInProgress = interview.status === "in_progress";

        const statusText = isInProgress
            ? "In Progress"
            : "Pending";

        const label = isInProgress
            ? "IN-PROGRESS INTERVIEW"
            : "PENDING INTERVIEW";

        const progress = Math.min(
            100,
            Math.max(0, Number(interview.progress) || 0)
        );

        const card = document.createElement("div");

        card.className = "history-card pending-card";

        card.innerHTML = `

            <div class="card-top">

                <span class="card-label">
                    ${label}
                </span>

                <span class="status-badge pending-badge">
                    ${statusText}
                </span>

            </div>


            <h3 class="card-title">
                ${escapeHTML(interview.role_title)}
            </h3>


            <div class="card-details">

                <div class="card-detail-item">

                    <span>Experience Level</span>

                    <strong>
                        ${escapeHTML(interview.experience_level)}
                    </strong>

                </div>


                <div class="card-detail-item">

                    <span>Total Questions</span>

                    <strong>
                        ${Number(interview.question_count) || 0}
                    </strong>

                </div>

            </div>


            <div class="progress-section">

                <div class="progress-info">

                    <span>Interview Progress</span>

                    <strong>${progress}%</strong>

                </div>


                <div class="progress-track">

                    <div
                        class="progress-fill"
                        style="width: ${progress}%"
                    ></div>

                </div>

            </div>


            <div class="card-actions">

                <button class="continue-button">
                    Continue Interview
                </button>

                <button class="delete-button">
                    Delete
                </button>

            </div>

        `;


        // Continue interview.
        card.querySelector(".continue-button").addEventListener(
            "click",
            () => continueInterview(interview)
        );


        // Delete interview.
        card.querySelector(".delete-button").addEventListener(
            "click",
            () => deleteInterview(interview.interview_id)
        );


        container.appendChild(card);

    });
}


// ============================================
// Completed Interview Cards
// ============================================

function displayCompletedInterviews(interviews) {

    const container = document.getElementById("completed-interviews");

    if (!container) return;

    if (interviews.length === 0) {

        container.innerHTML = `
            <p class="empty-message">
                No completed interviews found.
            </p>
        `;

        return;
    }

    container.innerHTML = "";

    interviews.forEach(interview => {

        const validScore = isValidScore(interview.overall_score);

        const score = validScore
            ? Number(interview.overall_score)
            : null;

        const progress = validScore
            ? Math.min(100, Math.max(0, score))
            : 0;

        const card = document.createElement("div");

        card.className = "history-card completed-card";

        card.innerHTML = `

            <div class="card-top">

                <span class="card-label">
                    COMPLETED INTERVIEW
                </span>

                <span class="status-badge completed-badge">
                    Completed
                </span>

            </div>


            <h3 class="card-title">
                ${escapeHTML(interview.role_title)}
            </h3>


            <div class="card-details">

                <div class="card-detail-item">

                    <span>Experience Level</span>

                    <strong>
                        ${escapeHTML(interview.experience_level)}
                    </strong>

                </div>


                <div class="card-detail-item">

                    <span>Total Questions</span>

                    <strong>
                        ${Number(interview.question_count) || 0}
                    </strong>

                </div>

            </div>


            <div class="score-section">

                <span>Technical Overall Score</span>

                <span class="score-value">
                    ${validScore ? score.toFixed(1) + "%" : "N/A"}
                </span>

            </div>


            <div class="progress-track">

                <div
                    class="progress-fill completed-fill"
                    style="width: ${progress}%"
                ></div>

            </div>


            <div class="card-actions">

                <button class="view-report-button">
                    View Report
                </button>

                <button class="delete-button">
                    Delete
                </button>

            </div>

        `;


        // View report.
        card.querySelector(".view-report-button").addEventListener(
            "click",
            () => viewInterviewReport(interview.interview_id)
        );


        // Delete interview.
        card.querySelector(".delete-button").addEventListener(
            "click",
            () => deleteInterview(interview.interview_id)
        );


        container.appendChild(card);

    });
}


// ============================================
// Continue Interview
// ============================================

function continueInterview(interview) {

    const params = new URLSearchParams({

        interview_id: interview.interview_id,

        question_count: interview.question_count,

        status: interview.status

    });

    window.location.href =
        `interview.html?${params.toString()}`;
}


// ============================================
// Fetch Interview Report
// ============================================

async function viewInterviewReport(interviewId) {

    try {

        const response = await apiRequest(
            `/interview/report/${interviewId}`
        );

        displayInterviewReport(response);

    } catch (error) {

        console.error("Interview Report Error:", error);

        alert(
            error.message ||
            "Unable to load interview report."
        );

    }
}


// ============================================
// Report Helper: Lists
// ============================================

function createReportList(items) {

    if (!Array.isArray(items) || items.length === 0) {

        return `
            <p>None available.</p>
        `;
    }

    return `

        <ul class="report-list">

            ${items.map(item => `

                <li>
                    ${escapeHTML(item)}
                </li>

            `).join("")}

        </ul>

    `;
}


// ============================================
// Report Helper: Skill Progress Bars
// ============================================

function createSkillBars(scores) {

    if (
        !scores ||
        typeof scores !== "object" ||
        Array.isArray(scores) ||
        Object.keys(scores).length === 0
    ) {

        return `
            <p>No skill scores available.</p>
        `;
    }

    return Object.entries(scores).map(([skill, value]) => {

        const validScore = isValidScore(value);

        const score = validScore
            ? Number(value)
            : 0;

        const progress = Math.min(
            100,
            Math.max(0, score)
        );

        return `

            <div class="skill-item">

                <div class="skill-info">

                    <strong>
                        ${escapeHTML(skill)}
                    </strong>

                    <span>
                        ${validScore ? score.toFixed(1) : "N/A"}
                    </span>

                </div>


                <div class="skill-track">

                    <div
                        class="skill-fill"
                        style="width: ${progress}%"
                    ></div>

                </div>

            </div>

        `;

    }).join("");
}


// ============================================
// Report Helper: Communication Metric Cards
// ============================================

function createMetricCards(scores) {

    if (
        !scores ||
        typeof scores !== "object" ||
        Array.isArray(scores) ||
        Object.keys(scores).length === 0
    ) {

        return `
            <p>No communication scores available.</p>
        `;
    }

    return `

        <div class="communication-metrics">

            ${Object.entries(scores).map(([name, value]) => {

                return `

                    <div class="metric-card">

                        <span>
                            ${escapeHTML(name)}
                        </span>

                        <strong>
                            ${formatScore(value)}
                        </strong>

                    </div>

                `;

            }).join("")}

        </div>

    `;
}


// ============================================
// Report Helper: Individual Communication Answers
// ============================================

function createCommunicationEvaluations(evaluations) {

    if (!Array.isArray(evaluations) || evaluations.length === 0) {

        return `
            <p>No communication evaluations available.</p>
        `;
    }

    return evaluations.map((evaluation, index) => {

        return `

            <div class="communication-evaluation-card">

                <h4>
                    Answer ${index + 1}
                </h4>


                <div class="communication-answer">

                    ${escapeHTML(
                        evaluation.answer || "No answer available."
                    )}

                </div>


                <h4>
                    Communication Scores
                </h4>


                ${createMetricCards({

                    Clarity: evaluation.clarity,

                    Fluency: evaluation.fluency,

                    Confidence: evaluation.confidence,

                    Relevance: evaluation.relevance,

                    Structure: evaluation.structure

                })}


                <h4 style="margin-top: 18px;">
                    Feedback
                </h4>


                <div class="communication-feedback">

                    ${escapeHTML(
                        evaluation.feedback ||
                        "No feedback available."
                    )}

                </div>

            </div>

        `;

    }).join("");
}


// ============================================
// Close Report Modal
// ============================================

function closeInterviewReport() {

    const modal = document.getElementById(
        "interview-report-modal"
    );

    if (modal) {
        modal.remove();
    }

    document.removeEventListener(
        "keydown",
        closeReportOnEscape
    );
}


// ============================================
// Close Modal With Escape Key
// ============================================

function closeReportOnEscape(event) {

    if (event.key === "Escape") {
        closeInterviewReport();
    }
}


// ============================================
// Display Complete Interview Report
// ============================================

function displayInterviewReport(reportData) {

    const report = reportData?.report;

    const communication = reportData?.communication;


    // Validate report data.
    if (!report) {

        alert("Technical report is not available.");

        return;
    }


    // Remove an existing modal before creating a new one.
    closeInterviewReport();


    // Create modal.
    const modal = document.createElement("div");

    modal.id = "interview-report-modal";

    modal.className = "report-modal";

    document.body.appendChild(modal);


    // Validate overall score.
    const validOverallScore = isValidScore(
        report.overall_score
    );

    const overallScore = validOverallScore
        ? Number(report.overall_score)
        : null;


    // Prepare communication evaluations.
    const communicationEvaluations =
        createCommunicationEvaluations(
            communication?.evaluations
        );


    // Build complete report.
    modal.innerHTML = `

        <div class="report-container">


            <!-- Report Header -->

            <div class="report-header">

                <h2>
                    Interview Performance Report
                </h2>

                <button
                    id="close-report-button"
                    class="close-report-button"
                    type="button"
                >
                    Close
                </button>

            </div>


            <!-- Technical Overall Score -->

            <div class="report-score-card">

                <span>
                    Technical Overall Score
                </span>

                <strong>
                    ${
                        validOverallScore
                            ? overallScore.toFixed(1) + "%"
                            : "N/A"
                    }
                </strong>

            </div>


            <!-- Performance Summary -->

            <section class="report-section">

                <h3>
                    Performance Summary
                </h3>

                <p>
                    ${escapeHTML(
                        report.summary ||
                        "No summary available."
                    )}
                </p>

            </section>


            <!-- Technical Strengths -->

            <section class="report-section">

                <h3>
                    Technical Strengths
                </h3>

                ${createReportList(report.strengths)}

            </section>


            <!-- Areas to Improve -->

            <section class="report-section">

                <h3>
                    Areas to Improve
                </h3>

                ${createReportList(report.weaknesses)}

            </section>


            <!-- Recommendations -->

            <section class="report-section">

                <h3>
                    Recommendations
                </h3>

                ${createReportList(report.recommendations)}

            </section>


            <!-- Skill Analysis -->

            <section class="report-section">

                <h3>
                    Skill Analysis
                </h3>

                ${createSkillBars(report.skill_analysis)}

            </section>


            <!-- Communication Evaluation -->

            <section class="report-section">

                <h3>
                    Communication Performance
                </h3>

                <p style="margin-bottom: 18px;">

                    Average scores across introductory answers.

                </p>

                ${createMetricCards(
                    communication?.average_scores
                )}

            </section>


            <!-- Individual Communication Feedback -->

            <section class="report-section">

                <h3>
                    Individual Communication Feedback
                </h3>

                ${communicationEvaluations}

            </section>


        </div>

    `;


    // Close button.
    document.getElementById(
        "close-report-button"
    ).addEventListener(
        "click",
        closeInterviewReport
    );


    // Close when clicking outside report container.
    modal.addEventListener("click", event => {

        if (event.target === modal) {
            closeInterviewReport();
        }

    });


    // Close with Escape key.
    document.addEventListener(
        "keydown",
        closeReportOnEscape
    );

}


// ============================================
// Delete Interview
// ============================================

async function deleteInterview(interviewId) {

    const isConfirmed = confirm(
        "Are you sure you want to delete this interview? This action cannot be undone."
    );

    if (!isConfirmed) return;

    try {

        await apiRequest(
            `/interview/${interviewId}`,
            {
                method: "DELETE"
            }
        );

        alert("Interview deleted successfully.");

        await loadInterviewHistory();

    } catch (error) {

        console.error("Delete Interview Error:", error);

        alert(
            error.message ||
            "Unable to delete interview."
        );

    }
}


// ============================================
// Interview Statistics
// ============================================

function displayInterviewStats(interviews) {

    const totalElement = document.getElementById(
        "total-interviews"
    );

    const pendingElement = document.getElementById(
        "pending-count"
    );

    const completedElement = document.getElementById(
        "completed-count"
    );

    const averageElement = document.getElementById(
        "average-score"
    );


    // Separate completed and pending interviews.
    const completed = interviews.filter(
        interview => interview.status === "completed"
    );

    const pending = interviews.filter(
        interview =>
            interview.status === "pending" ||
            interview.status === "in_progress"
    );


    // Total interviews.
    if (totalElement) {
        totalElement.textContent = interviews.length;
    }


    // Pending interviews.
    if (pendingElement) {
        pendingElement.textContent = pending.length;
    }


    // Completed interviews.
    if (completedElement) {
        completedElement.textContent = completed.length;
    }


    // Average technical score.
    if (averageElement) {

        const scoredInterviews = completed.filter(
            interview => isValidScore(interview.overall_score)
        );

        const totalScore = scoredInterviews.reduce(
            (sum, interview) =>
                sum + Number(interview.overall_score),
            0
        );

        const average = scoredInterviews.length
            ? totalScore / scoredInterviews.length
            : 0;

        averageElement.textContent = average.toFixed(1);

    }

}


// ============================================
// Load Interview History
// ============================================

async function loadInterviewHistory() {

    try {

        const interviews = await apiRequest(
            "/interview/history"
        );


        // Reset previous data.
        pendingInterviews = [];

        completedInterviews = [];


        // Separate interviews by status.
        for (let i = 0; i < interviews.length; i++) {

            const interview = interviews[i];

            if (
                interview.status === "pending" ||
                interview.status === "in_progress"
            ) {

                pendingInterviews.push(interview);

            }

            else if (interview.status === "completed") {

                completedInterviews.push(interview);

            }

        }


        // Display interview cards.
        displayPendingInterviews(pendingInterviews);

        displayCompletedInterviews(completedInterviews);


        // Update statistics.
        displayInterviewStats(interviews);

    } catch (error) {

        console.error(
            "Interview History Error:",
            error
        );

    }

}


// ============================================
// Load History When Page Opens
// ============================================

loadInterviewHistory();
