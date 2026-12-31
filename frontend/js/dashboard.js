/* Simple live dashboard script — pulls real data from /profile/me, /job/all_jobs, and /interview/history */

function escapeHtml(text) {
    const div = document.createElement("div");
    div.textContent = text ?? "";
    return div.innerHTML;
}

function formatShortDate(dateValue) {
    if (!dateValue) return "—";
    const date = new Date(dateValue);
    if (Number.isNaN(date.getTime())) return "—";
    return date.toLocaleDateString("en-US", { month: "short", day: "numeric", year: "numeric" });
}

function formatTinyDate(dateValue) {
    if (!dateValue) return "";
    const date = new Date(dateValue);
    if (Number.isNaN(date.getTime())) return "";
    return date.toLocaleDateString("en-US", { month: "short", day: "numeric" });
}

// Pick red / amber / green color class based on percentage.
function getScoreColorClass(value) {
    if (value >= 75) return "good";
    if (value >= 50) return "warn";
    return "low";
}

function updateKpiCard(valueId, dotId, noteId, valueText, colorClass, noteText) {
    const valueEl = document.getElementById(valueId);
    const dotEl = document.getElementById(dotId);
    const noteEl = document.getElementById(noteId);

    if (valueEl) {
        valueEl.textContent = valueText;
        valueEl.className = `dash-kpi-value ${colorClass}`;
    }
    if (dotEl) dotEl.className = `dash-dot ${colorClass}`;
    if (noteEl) noteEl.textContent = noteText;
}

// Simple inline SVG chart (no external libraries needed).
function renderPerformanceChart(completedInterviews) {
    const box = document.getElementById("performance-chart");
    if (!box) return;

    const width = 560;
    const height = 170;
    const padLeft = 36;
    const padRight = 18;
    const padTop = 16;
    const padBottom = 28;
    const plotW = width - padLeft - padRight;
    const plotH = height - padTop - padBottom;

    // Horizontal grid lines (0, 20, 40, 60, 80, 100)
    let gridLines = "";
    for (let score = 0; score <= 100; score += 20) {
        const y = padTop + plotH - (score / 100) * plotH;
        gridLines += `
            <line x1="${padLeft}" y1="${y}" x2="${width - padRight}" y2="${y}" stroke="rgba(255,255,255,0.08)" stroke-width="1" />
            <text x="${padLeft - 8}" y="${y + 4}" text-anchor="end" fill="rgba(255,255,255,0.45)" font-size="10">${score}</text>
        `;
    }

    const scored = completedInterviews
        .filter((item) => item.overall_score !== null && item.overall_score !== undefined && Number.isFinite(Number(item.overall_score)))
        .slice()
        .sort((a, b) => new Date(a.created_at) - new Date(b.created_at));

    if (!scored.length) {
        const baselineY = padTop + plotH;
        box.innerHTML = `
            <svg viewBox="0 0 ${width} ${height}" role="img" aria-label="No interview scores yet">
                ${gridLines}
                <circle cx="${padLeft + plotW / 2}" cy="${baselineY}" r="4" fill="#10b981" />
                <text x="${padLeft + plotW / 2}" y="${baselineY - 12}" text-anchor="middle" fill="rgba(255,255,255,0.55)" font-size="11">
                    Complete an interview to see your score chart
                </text>
            </svg>
        `;
        return;
    }

    const points = scored.map((item, index) => {
        const x = scored.length === 1
            ? padLeft + plotW / 2
            : padLeft + (index / (scored.length - 1)) * plotW;
        const clampedScore = Math.max(0, Math.min(100, Number(item.overall_score)));
        const y = padTop + plotH - (clampedScore / 100) * plotH;
        return { x, y, score: clampedScore, label: formatTinyDate(item.created_at) };
    });

    const polylinePoints = points.map((p) => `${p.x},${p.y}`).join(" ");
    const dots = points
        .map(
            (p) => `
                <circle cx="${p.x}" cy="${p.y}" r="4.5" fill="#10d99f" stroke="#161817" stroke-width="2" />
                <text x="${p.x}" y="${p.y - 10}" text-anchor="middle" fill="#a7f3d0" font-size="10">${p.score.toFixed(0)}%</text>
                <text x="${p.x}" y="${height - 8}" text-anchor="middle" fill="rgba(255,255,255,0.5)" font-size="10">${escapeHtml(p.label)}</text>
            `,
        )
        .join("");

    box.innerHTML = `
        <svg viewBox="0 0 ${width} ${height}" role="img" aria-label="Interview performance chart">
            ${gridLines}
            ${points.length > 1 ? `<polyline fill="none" stroke="#10d99f" stroke-width="2.5" stroke-linejoin="round" stroke-linecap="round" points="${polylinePoints}" />` : ""}
            ${dots}
        </svg>
    `;
}

function renderInterviewRows(interviews) {
    const container = document.getElementById("dash-interview-rows");
    if (!container) return;

    if (!interviews.length) {
        container.innerHTML = `
            <div class="dash-table-empty">
                <p>No interviews yet — launch your first mock session!</p>
                <a href="interview.html" class="dash-cyan-btn">Start Now →</a>
            </div>
        `;
        return;
    }

    container.innerHTML = interviews
        .slice(0, 4)
        .map((item) => {
            const href =
                item.status === "completed"
                    ? "interview-history.html"
                    : `interview.html?interview_id=${encodeURIComponent(item.interview_id)}&question_count=${encodeURIComponent(item.question_count)}&status=${encodeURIComponent(item.status)}`;

            return `
                <a href="${href}" class="dash-table-row">
                    <span>${escapeHtml(formatShortDate(item.created_at))}</span>
                    <span>${escapeHtml(item.role_title)}</span>
                    <span class="dash-row-action dash-row-link">
                        ${item.status === "completed" ? "View more" : "Resume"}
                        <span class="dash-arrow-dot">&gt;</span>
                    </span>
                </a>
            `;
        })
        .join("");
}

function renderJobRows(jobs) {
    const container = document.getElementById("dash-job-rows");
    if (!container) return;

    if (!jobs.length) {
        container.innerHTML = `
            <div class="dash-table-empty">
                <p>Add your target role to get tailored questions!</p>
                <a href="target-job.html" class="dash-cyan-btn">Add Target Job →</a>
            </div>
        `;
        return;
    }

    container.innerHTML = jobs
        .slice(0, 4)
        .map((job) => {
            return `
                <a href="target-job.html" class="dash-table-row">
                    <span>${escapeHtml(job.role_title)}</span>
                    <span>${escapeHtml(job.seniority_level || "General")}</span>
                    <span class="dash-row-action dash-row-link">
                        Manage
                        <span class="dash-arrow-dot">&gt;</span>
                    </span>
                </a>
            `;
        })
        .join("");
}

function wireFeedbackForm() {
    const form = document.getElementById("feedback-form");
    const input = document.getElementById("feedback-text");
    const status = document.getElementById("feedback-status");

    form?.addEventListener("submit", (event) => {
        event.preventDefault();
        const text = (input?.value || "").trim();
        if (!text) {
            if (status) status.textContent = "Please write a short message first.";
            return;
        }
        input.value = "";
        if (status) status.textContent = "Thanks! Your feedback was noted locally.";
    });
}

async function loadDashboard() {
    if (!getAuthToken()) {
        window.location.href = "login.html";
        return;
    }

    const username = localStorage.getItem("cvscope_username");
    const welcomeTitle = document.getElementById("welcome-title");
    if (username && welcomeTitle) {
        welcomeTitle.textContent = `Welcome back, ${username}!`;
    }

    // Fetch profile, jobs, and interview history in parallel.
    const [profile, jobs, interviews] = await Promise.all([
        apiRequest("/profile/me").catch(() => null),
        apiRequest("/job/all_jobs").catch(() => []),
        apiRequest("/interview/history").catch(() => []),
    ]);

    const safeJobs = Array.isArray(jobs) ? jobs : [];
    const safeInterviews = Array.isArray(interviews) ? interviews : [];
    const completed = safeInterviews.filter((item) => item.status === "completed");
    const scored = completed
        .filter((item) => item.overall_score !== null && item.overall_score !== undefined && Number.isFinite(Number(item.overall_score)))
        .sort((a, b) => new Date(a.created_at) - new Date(b.created_at));

    // 1. Overall Score
    const avgScore = scored.length
        ? Math.round(scored.reduce((sum, item) => sum + Number(item.overall_score), 0) / scored.length)
        : 0;
    updateKpiCard(
        "kpi-overall-score",
        "kpi-overall-dot",
        "kpi-overall-note",
        `${avgScore}%`,
        getScoreColorClass(avgScore),
        scored.length ? `Based on ${scored.length} completed session(s)` : "Complete an interview to set your baseline",
    );

    // 2. Interview Readiness (4 simple milestones x 25%)
    let readiness = 0;
    if (profile && (profile.skills || []).length > 0) readiness += 25;
    if (profile && profile.cv_path) readiness += 25;
    if (safeJobs.length > 0) readiness += 25;
    if (completed.length > 0) readiness += 25;

    updateKpiCard(
        "kpi-readiness",
        "kpi-readiness-dot",
        "kpi-readiness-note",
        `${readiness}%`,
        getScoreColorClass(readiness),
        readiness === 100 ? "Profile, CV, role & practice ready" : "Finish CV, skills, target role & practice",
    );

    // 3. Score Trend (latest vs previous completed session)
    let trend = 0;
    let trendText = "0%";
    let trendColor = "warn";
    let trendNote = "Complete 2 interviews to track trend";

    if (scored.length >= 2) {
        const latest = Number(scored[scored.length - 1].overall_score);
        const previous = Number(scored[scored.length - 2].overall_score);
        trend = Math.round(latest - previous);
        if (trend > 0) {
            trendText = `↑ ${trend}%`;
            trendColor = "good";
            trendNote = "Better than your last session";
        } else if (trend < 0) {
            trendText = `↓ ${Math.abs(trend)}%`;
            trendColor = "low";
            trendNote = "Lower than your last session";
        } else {
            trendText = "0%";
            trendColor = "warn";
            trendNote = "Same as your last session";
        }
    }
    updateKpiCard("kpi-trend", "kpi-trend-dot", "kpi-trend-note", trendText, trendColor, trendNote);

    // 4. Completion Rate
    const total = safeInterviews.length;
    const completionRate = total ? Math.round((completed.length / total) * 100) : 0;
    updateKpiCard(
        "kpi-completion",
        "kpi-completion-dot",
        "kpi-completion-note",
        `${completionRate}%`,
        getScoreColorClass(completionRate),
        `${completed.length} of ${total} session(s) completed`,
    );

    renderPerformanceChart(completed);
    renderInterviewRows(safeInterviews);
    renderJobRows(safeJobs);
}

wireFeedbackForm();
loadDashboard();
