const addTargetJobButton = document.getElementById("add-target-job-button");
const targetJobForm = document.getElementById("target-job-form");
const cancelButton = document.querySelector(".cancel-button");
const targetJobFormElement = document.getElementById("target-job-form-element");

const roleTitleInput = document.getElementById("role-title");
const seniorityLevelInput = document.getElementById("seniority-level");
const roleDescriptionInput = document.getElementById("role-description");
const roleSkillsInput = document.getElementById("role-skills");
const jobDescriptionsInput = document.getElementById("target-job-descriptions");

const emptyTargetJobs = document.getElementById("empty-target-jobs");
const targetJobsContainer = document.getElementById("target-jobs-container");

const SENIORITY_LABELS = {
    intern: "Intern",
    junior: "Junior",
    associate: "Associate",
    mid: "Mid-Level",
    senior: "Senior",
    lead: "Lead / Principal",
};

let editingTargetJobId = null;

function createTextElement(tag, className, text) {
    const element = document.createElement(tag);
    if (className) element.className = className;
    element.textContent = text;
    return element;
}

function splitAndClean(value, separator) {
    return value
        .split(separator)
        .map((item) => item.trim())
        .filter(Boolean);
}

function resetAndHideForm() {
    targetJobFormElement.reset();
    editingTargetJobId = null;
    targetJobForm.style.display = "none";
}

function createTargetJobCard(job) {
    const jobCard = document.createElement("div");
    jobCard.className = "target-job-card";

    // Header
    const cardHeader = document.createElement("div");
    cardHeader.className = "target-job-header";

    const titleGroup = document.createElement("div");
    titleGroup.className = "target-job-title-group";

    const badges = document.createElement("div");
    badges.className = "target-job-badges";
    badges.append(
        createTextElement("span", "target-job-seniority", SENIORITY_LABELS[job.seniority_level] || job.seniority_level),
        createTextElement("span", "target-job-status", "Active"),
    );

    titleGroup.append(
        createTextElement("h3", "target-job-title", job.role_title),
        badges,
    );

    const editButton = createTextElement("button", "edit-target-job-button", "Edit");
    editButton.addEventListener("click", () => editTargetJob(job));

    const deleteButton = createTextElement("button", "delete-target-job-button", "Delete");
    deleteButton.addEventListener("click", () => deleteTargetJob(job.id));

    const actionGroup = document.createElement("div");
    actionGroup.className = "target-job-action-group";
    actionGroup.append(editButton, deleteButton);

    cardHeader.append(titleGroup, actionGroup);

    // Description
    const description = createTextElement("p", "target-job-description", job.role_description);

    // Skills
    const skillsSection = document.createElement("div");
    skillsSection.className = "target-job-section";
    const skillsContainer = document.createElement("div");
    skillsContainer.className = "target-job-skills";
    for (const skill of job.role_skills || []) {
        skillsContainer.appendChild(createTextElement("span", "target-skill-tag", skill));
    }
    skillsSection.append(createTextElement("h4", "", "Required Skills"), skillsContainer);

    // Responsibilities
    const responsibilitiesSection = document.createElement("div");
    responsibilitiesSection.className = "target-job-section";
    const responsibilitiesList = document.createElement("ul");
    for (const item of job.target_job_descriptions || []) {
        responsibilitiesList.appendChild(createTextElement("li", "", item));
    }
    responsibilitiesSection.append(createTextElement("h4", "", "Job Responsibilities"), responsibilitiesList);

    // Quick practice footer link
    const footer = document.createElement("div");
    footer.className = "target-job-card-footer";
    const practiceLink = createTextElement("a", "dash-cyan-btn", "Practice Interview →");
    practiceLink.href = "interview.html";
    footer.appendChild(practiceLink);

    jobCard.append(cardHeader, description, skillsSection, responsibilitiesSection, footer);
    return jobCard;
}

function editTargetJob(job) {
    editingTargetJobId = job.id;
    roleTitleInput.value = job.role_title;
    seniorityLevelInput.value = job.seniority_level;
    roleDescriptionInput.value = job.role_description;
    roleSkillsInput.value = (job.role_skills || []).join(", ");
    jobDescriptionsInput.value = (job.target_job_descriptions || []).join("\n");
    targetJobForm.style.display = "block";
}

async function deleteTargetJob(jobId) {
    if (!confirm("Are you sure you want to delete this target job?")) return;
    try {
        await apiRequest(`/job/delete_job/${jobId}`, { method: "DELETE" });
        await loadTargetJobs();
        alert("Target Job deleted successfully!");
    } catch (error) {
        alert(error.message);
    }
}

function displayTargetJobs(jobs) {
    targetJobsContainer.innerHTML = "";
    if (!jobs.length) {
        emptyTargetJobs.style.display = "block";
        return;
    }
    emptyTargetJobs.style.display = "none";
    for (const job of jobs) {
        targetJobsContainer.appendChild(createTargetJobCard(job));
    }
}

async function loadTargetJobs() {
    try {
        const jobs = await apiRequest("/job/all_jobs");
        displayTargetJobs(jobs);
    } catch (error) {
        alert(error.message);
    }
}

addTargetJobButton?.addEventListener("click", () => {
    targetJobFormElement.reset();
    editingTargetJobId = null;
    targetJobForm.style.display = "block";
});

cancelButton?.addEventListener("click", resetAndHideForm);

targetJobFormElement?.addEventListener("submit", async (event) => {
    event.preventDefault();

    const payload = {
        role_title: roleTitleInput.value.trim(),
        seniority_level: seniorityLevelInput.value,
        role_description: roleDescriptionInput.value.trim(),
        role_skills: splitAndClean(roleSkillsInput.value, ","),
        target_job_descriptions: splitAndClean(jobDescriptionsInput.value, "\n"),
    };

    const isEditing = editingTargetJobId !== null;
    const url = isEditing ? `/job/update_job/${editingTargetJobId}` : "/job/create";
    const method = isEditing ? "PUT" : "POST";

    try {
        await apiRequest(url, { method, body: JSON.stringify(payload) });
        resetAndHideForm();
        await loadTargetJobs();
        alert("Target Job saved successfully!");
    } catch (error) {
        alert(error.message);
    }
});

loadTargetJobs();
