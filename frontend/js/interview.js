
let interviewTargetJobs = [];
let currentInterviewId = null;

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
function handleTargetJobSelection() {

    const targetJobSelect = document.getElementById("interview-target-job");

    const selectedJobId = targetJobSelect.value;

    const selectedJob = interviewTargetJobs.find(function(job) {
        return job.id == selectedJobId;
    });

    displaySelectedJob(selectedJob);
}
function displaySelectedJob(job) {

    const preview = document.getElementById("target-job-preview");

    if (!job) {
        preview.hidden = true;
        return;
    }

    preview.hidden = false;

    document.getElementById("preview-job-title").textContent = job.role_title;

    document.getElementById("preview-seniority").textContent = job.seniority_level;

    document.getElementById("preview-job-description").textContent = job.role_description;

    const skillsContainer = document.getElementById("preview-job-skills");
    skillsContainer.innerHTML = "";

    for (let i = 0; i < job.role_skills.length; i++) {
        const skill = document.createElement("span");
        skill.textContent = job.role_skills[i];
        skillsContainer.appendChild(skill);
    }

    const responsibilitiesContainer = document.getElementById("preview-job-responsibilities");
    responsibilitiesContainer.innerHTML = "";

    for (let i = 0; i < job.target_job_descriptions.length; i++) {
        const item = document.createElement("li");
        item.textContent = job.target_job_descriptions[i];
        responsibilitiesContainer.appendChild(item);
    }
}


const targetJobSelect = document.getElementById("interview-target-job");

targetJobSelect.addEventListener("change", handleTargetJobSelection);

//

const startInterviewButton = document.getElementById("start-interview-button");

startInterviewButton.addEventListener("click", async function() {

    const selectedJobId = document.getElementById("interview-target-job").value;
    const interviewType = document.getElementById("interview-type").value;
    const difficulty = document.getElementById("interview-difficulty").value;
    const questionCount = document.getElementById("interview-question-count").value;

    if (selectedJobId === "") {
        alert("Please select a target job first.");
        return;
    }

    const interviewData = {
        target_job_id: Number(selectedJobId),
        interview_type: interviewType,
        difficulty: difficulty,
        question_count: Number(questionCount)
    };

    try {

        const response = await apiRequest("/interview/create", {
            method: "POST",
            body: JSON.stringify(interviewData)
        });
        console.log("Created Interview:", response);

        currentInterviewId = response.id;

        const setupPanel = document.getElementById("interview-setup-panel");
        const chatPanel = document.getElementById("interview-chat-panel");
        const messagesContainer = document.getElementById("interview-messages");

        setupPanel.hidden = true;
        chatPanel.hidden = false;

        messagesContainer.innerHTML = "";

        const welcomeMessage = document.createElement("div");

        welcomeMessage.className = "interview-message ai-message";
        welcomeMessage.textContent = "Welcome! Your personalized interview session has started. I will ask you questions based on your selected target job and profile.";

        messagesContainer.appendChild(welcomeMessage);

    } catch (error) {

        alert(error.message);

        console.log("Interview Creation Error:", error);

    }

});