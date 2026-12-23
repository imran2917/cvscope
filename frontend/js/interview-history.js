
// Display pending interviews

function displayPendingInterviews(interviews) {

    const container = document.getElementById("pending-interviews");

    container.innerHTML = "";

    if (interviews.length === 0) {
        container.innerHTML = "<p class='empty-message'>No pending interviews found.</p>";
        return;
    }

    for (let i = 0; i < interviews.length; i++) {

        const interview = interviews[i];

        container.innerHTML += `
            <div class="history-card pending-card">

                <div class="card-top">
                    <div>
                        <span class="card-label">PENDING INTERVIEW</span>
                        <h3>${interview.role_title}</h3>
                    </div>

                    <span class="status-badge pending-badge">
                        Pending
                    </span>
                </div>

                <div class="card-details">

                    <div>
                        <span>Experience Level</span>
                        <strong>${interview.experience_level}</strong>
                    </div>

                    <div>
                        <span>Total Questions</span>
                        <strong>${interview.question_count}</strong>
                    </div>

                </div>

                <div class="progress-section">

                    <div class="progress-info">
                        <span>Interview Progress</span>
                        <strong>${interview.progress}%</strong>
                    </div>

                    <div class="progress-track">
                        <div class="progress-fill"
                             style="width: ${interview.progress}%">
                        </div>
                    </div>

                </div>

            </div>
        `;

    }

}


// Display completed interviews

function displayCompletedInterviews(interviews) {

    const container = document.getElementById("completed-interviews");

    container.innerHTML = "";

    if (interviews.length === 0) {
        container.innerHTML = "<p class='empty-message'>No completed interviews found.</p>";
        return;
    }

    for (let i = 0; i < interviews.length; i++) {

        const interview = interviews[i];

        container.innerHTML += `
            <div class="history-card completed-card">

                <div class="card-top">
                    <div>
                        <span class="card-label">COMPLETED INTERVIEW</span>
                        <h3>${interview.role_title}</h3>
                    </div>

                    <span class="status-badge completed-badge">
                        Completed
                    </span>
                </div>

                <div class="card-details">

                    <div>
                        <span>Experience Level</span>
                        <strong>${interview.experience_level}</strong>
                    </div>

                    <div>
                        <span>Total Questions</span>
                        <strong>${interview.question_count}</strong>
                    </div>

                </div>

                <div class="score-section">

                    <div>
                        <span>Overall Score</span>
                        <strong class="score-value">
                            ${Number(interview.overall_score).toFixed(1)}%
                        </strong>
                    </div>

                    <div class="progress-info">
                        <span>Interview Progress</span>
                        <strong>${interview.progress}%</strong>
                    </div>

                </div>

                <div class="progress-track">
                    <div class="progress-fill completed-fill"
                         style="width: ${interview.progress}%">
                    </div>
                </div>

            </div>
        `;

    }

}


// Display interview statistics

function displayInterviewStats(interviews, pendingInterviews, completedInterviews) {

    document.getElementById("total-interviews").textContent =
        interviews.length;

    document.getElementById("pending-count").textContent =
        pendingInterviews.length;

    document.getElementById("completed-count").textContent =
        completedInterviews.length;

    let totalScore = 0;

    for (let i = 0; i < completedInterviews.length; i++) {

        totalScore += Number(completedInterviews[i].overall_score);

    }

    let averageScore = 0;

    if (completedInterviews.length > 0) {
        averageScore = totalScore / completedInterviews.length;
    }

    document.getElementById("average-score").textContent =
        averageScore.toFixed(1) + "%";

}


// Load interview history from backend

async function loadInterviewHistory() {

    try {

        const interviews = await apiRequest("/interview/history");

        const pendingInterviews = [];
        const completedInterviews = [];

        for (let i = 0; i < interviews.length; i++) {

            if (interviews[i].status === "pending") {
                pendingInterviews.push(interviews[i]);
            }

            if (interviews[i].status === "completed") {
                completedInterviews.push(interviews[i]);
            }

        }

        displayPendingInterviews(pendingInterviews);

        displayCompletedInterviews(completedInterviews);

        displayInterviewStats(
            interviews,
            pendingInterviews,
            completedInterviews
        );

    } catch (error) {

        console.log("Interview History Error:", error.message);

    }

}


// Load history when page opens

loadInterviewHistory();
