
let interviewTargetJobs = [];
let currentInterviewId = null;

let pendingSubmissionId = null;
let pendingAnswer = null;


// Generate a unique submission ID

function createSubmissionId() {

    return "submission-" + Date.now() + "-" +
        Math.floor(Math.random() * 1000000);

}


// Load target jobs from backend

async function loadInterviewTargetJobs() {

    try {

        interviewTargetJobs = await apiRequest("/job/all_jobs");

        const targetJobSelect = document.getElementById("interview-target-job");

        for (let i = 0; i < interviewTargetJobs.length; i++) {

            const option = document.createElement("option");

            option.value = interviewTargetJobs[i].id;
            option.textContent = interviewTargetJobs[i].role_title;

            targetJobSelect.appendChild(option);
        }

    } catch (error) {

        alert(error.message);

    }
}


// Handle target job selection

function handleTargetJobSelection() {

    const selectedJobId = document.getElementById("interview-target-job").value;

    const selectedJob = interviewTargetJobs.find(function(job) {
        return job.id == selectedJobId;
    });

    displaySelectedJob(selectedJob);
}


// Display selected job details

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

    const skillsContainer = document.getElementById("preview-job-skills");

    skillsContainer.innerHTML = "";

    const skills = job.role_skills || [];

    for (let i = 0; i < skills.length; i++) {

        const skill = document.createElement("span");

        skill.textContent = skills[i];

        skillsContainer.appendChild(skill);
    }

    const responsibilitiesContainer = document.getElementById("preview-job-responsibilities");

    responsibilitiesContainer.innerHTML = "";

    const responsibilities = job.target_job_descriptions || [];

    for (let i = 0; i < responsibilities.length; i++) {

        const item = document.createElement("li");

        item.textContent = responsibilities[i];

        responsibilitiesContainer.appendChild(item);
    }
}


// Display a conversation message

function displayMessage(sender, message) {

    const messagesContainer = document.getElementById("interview-messages");

    const messageElement = document.createElement("div");

    if (sender === "assistant") {
        messageElement.className = "interview-message ai-message";
    } else {
        messageElement.className = "interview-message user-message";
    }

    messageElement.textContent = message;

    messagesContainer.appendChild(messageElement);

    messagesContainer.scrollTop = messagesContainer.scrollHeight;
}


// Display answer evaluation

// function displayEvaluation(evaluation) {

//     if (!evaluation) {
//         return;
//     }

//     const messagesContainer = document.getElementById("interview-messages");

//     const evaluationContainer = document.createElement("div");

//     evaluationContainer.className = "interview-message ai-message";

//     const heading = document.createElement("h3");
//     heading.textContent = "Answer Evaluation";

//     const score = document.createElement("p");
//     score.textContent = "Score: " + evaluation.score + "/100";

//     const feedback = document.createElement("p");
//     feedback.textContent = evaluation.feedback || "";

//     evaluationContainer.appendChild(heading);
//     evaluationContainer.appendChild(score);
//     evaluationContainer.appendChild(feedback);

//     const strengthsHeading = document.createElement("h4");
//     strengthsHeading.textContent = "Strengths";

//     evaluationContainer.appendChild(strengthsHeading);

//     const strengthsList = document.createElement("ul");

//     const strengths = evaluation.strengths || [];

//     for (let i = 0; i < strengths.length; i++) {

//         const item = document.createElement("li");

//         item.textContent = strengths[i];

//         strengthsList.appendChild(item);
//     }

//     evaluationContainer.appendChild(strengthsList);

//     const improvementsHeading = document.createElement("h4");
//     improvementsHeading.textContent = "Areas to Improve";

//     evaluationContainer.appendChild(improvementsHeading);

//     const improvementsList = document.createElement("ul");

//     const improvements = evaluation.improvements || [];

//     for (let i = 0; i < improvements.length; i++) {

//         const item = document.createElement("li");

//         item.textContent = improvements[i];

//         improvementsList.appendChild(item);
//     }

//     evaluationContainer.appendChild(improvementsList);

//     const skillScores = evaluation.skill_scores || {};

//     const skillsHeading = document.createElement("h4");
//     skillsHeading.textContent = "Skill Scores";

//     evaluationContainer.appendChild(skillsHeading);

//     for (const skill in skillScores) {

//         const skillItem = document.createElement("p");

//         skillItem.textContent = skill + ": " + skillScores[skill] + "/100";

//         evaluationContainer.appendChild(skillItem);
//     }

//     messagesContainer.appendChild(evaluationContainer);

//     messagesContainer.scrollTop = messagesContainer.scrollHeight;
// }


// Start interview

async function startInterview() {

    const startButton = document.getElementById("start-interview-button");

    startButton.disabled = true;

    try {

        // Create interview

        if (!currentInterviewId) {

            const selectedJobId = document.getElementById("interview-target-job").value;

            if (selectedJobId === "") {
                alert("Please select a target job first.");
                return;
            }

            const interviewData = {

                target_job_id: Number(selectedJobId),

                experience_level: document.getElementById("interview-experience-level").value,

                question_count: Number(
                    document.getElementById("interview-question-count").value
                )

            };

            const createResponse = await apiRequest("/interview/create", {

                method: "POST",

                body: JSON.stringify(interviewData)

            });

            currentInterviewId = createResponse.id;
        }

        // Start LangGraph workflow

        const startResponse = await apiRequest("/interview/start", {

            method: "POST",

            body: JSON.stringify({

                interview_id: currentInterviewId

            })

        });

        document.getElementById("interview-setup-panel").hidden = true;

        document.getElementById("interview-chat-panel").hidden = false;

        document.getElementById("interview-messages").innerHTML = "";

        displayMessage(
            "assistant",
            "Welcome! Your personalized interview has started."
        );

        displayMessage("assistant", startResponse.question);

        document.getElementById("interview-progress").textContent =
            "Interview in progress";

    } catch (error) {

        alert(error.message);

        console.log("Interview Start Error:", error);

    } finally {

        startButton.disabled = false;

    }
}


// Submit candidate answer

async function sendAnswer() {

    const answerInput = document.getElementById("interview-answer");

    const sendButton = document.getElementById("send-answer-button");

    const message = answerInput.value.trim();

    if (!message) {
        alert("Please enter your answer first.");
        return;
    }

    // Generate ID only for a new submission

    if (!pendingSubmissionId) {

        pendingSubmissionId = createSubmissionId();

        pendingAnswer = message;
    }

    // Do not change the answer while retrying

    if (message !== pendingAnswer) {

        alert("Please retry your previous answer first.");

        return;
    }

    sendButton.disabled = true;

    try {

        const response = await apiRequest("/interview/message", {

            method: "POST",

            body: JSON.stringify({

                interview_id: currentInterviewId,

                submission_id: pendingSubmissionId,

                message: pendingAnswer

            })

        });

        displayMessage("user", pendingAnswer);

        // displayEvaluation(response.evaluation);

        // Clear submission data after success

        pendingSubmissionId = null;

        pendingAnswer = null;

        answerInput.value = "";

        // Check whether interview is completed

        if (response.status === "completed") {

            displayFinalReport(response.report);

            answerInput.disabled = true;

            sendButton.disabled = true;

            document.getElementById("interview-progress").textContent =
                "Interview Completed";

            return;
        }

        // Display next or follow-up question

        if (response.question) {

            displayMessage("assistant", response.question);

        }

    } catch (error) {

        alert(error.message);

        console.log("Answer Submission Error:", error);

    } finally {

        if (!answerInput.disabled) {

            sendButton.disabled = false;

        }

    }
}


// Display final interview report

function displayFinalReport(report) {

    if (!report) {
        return;
    }

    const chatPanel = document.getElementById("interview-chat-panel");

    const reportContainer = document.createElement("section");

    reportContainer.className = "dashboard-panel";

    const heading = document.createElement("h2");
    heading.textContent = "Final Interview Report";

    reportContainer.appendChild(heading);

    const score = document.createElement("h3");

    score.textContent = "Overall Score: " + report.overall_score + "/100";

    reportContainer.appendChild(score);

    const summary = document.createElement("p");

    summary.textContent = report.summary || "";

    reportContainer.appendChild(summary);

    addReportList(reportContainer, "Strengths", report.strengths);

    addReportList(reportContainer, "Weaknesses", report.weaknesses);

    addReportList(reportContainer, "Recommendations", report.recommendations);

    const skillsHeading = document.createElement("h3");

    skillsHeading.textContent = "Skill Analysis";

    reportContainer.appendChild(skillsHeading);

    const skillAnalysis = report.skill_analysis || {};

    for (const skill in skillAnalysis) {

        const item = document.createElement("p");

        const value = skillAnalysis[skill];

        if (typeof value === "object") {

            item.textContent = skill + ": " + JSON.stringify(value);

        } else {

            item.textContent = skill + ": " + value;

        }

        reportContainer.appendChild(item);
    }

    chatPanel.appendChild(reportContainer);
}


// Display report lists

function addReportList(container, headingText, items) {

    const heading = document.createElement("h3");

    heading.textContent = headingText;

    container.appendChild(heading);

    const list = document.createElement("ul");

    const values = items || [];

    for (let i = 0; i < values.length; i++) {

        const item = document.createElement("li");

        if (typeof values[i] === "object") {

            item.textContent = JSON.stringify(values[i]);

        } else {

            item.textContent = values[i];

        }

        list.appendChild(item);
    }

    container.appendChild(list);
}


// Connect buttons and dropdowns

document.getElementById("interview-target-job").addEventListener(
    "change",
    handleTargetJobSelection
);

document.getElementById("start-interview-button").addEventListener(
    "click",
    startInterview
);

document.getElementById("send-answer-button").addEventListener(
    "click",
    sendAnswer
);
