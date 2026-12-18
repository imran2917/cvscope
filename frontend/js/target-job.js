
// Get form elements
const addTargetJobButton = document.getElementById("add-target-job-button");
const targetJobForm = document.getElementById("target-job-form");
const cancelButton = document.querySelector(".cancel-button");
const targetJobFormElement = document.getElementById("target-job-form-element");

// Get input fields
const roleTitleInput = document.getElementById("role-title");
const roleDescriptionInput = document.getElementById("role-description");
const roleSkillsInput = document.getElementById("role-skills");
const jobDescriptionsInput = document.getElementById("target-job-descriptions");

// Get saved jobs elements
const emptyTargetJobs = document.getElementById("empty-target-jobs");
const targetJobsContainer = document.getElementById("target-jobs-container");

// Store the ID of the job being edited
let editingTargetJobId = null;


// Show empty form when Add Target Job is clicked
addTargetJobButton.addEventListener("click", function () {

    targetJobFormElement.reset();

    editingTargetJobId = null;

    targetJobForm.style.display = "block";

});


// Hide form when Cancel is clicked
cancelButton.addEventListener("click", function () {

    targetJobFormElement.reset();

    editingTargetJobId = null;

    targetJobForm.style.display = "none";

});


// Create a text element
function createTextElement(tag, className, text) {

    const element = document.createElement(tag);

    element.className = className;
    element.textContent = text;

    return element;
}


// Create a card for one target job
function createTargetJobCard(job) {

    const jobCard = document.createElement("div");
    jobCard.className = "target-job-card";

    // Card header
    const cardHeader = document.createElement("div");
    cardHeader.className = "target-job-header";

    const title = createTextElement(
        "h3",
        "target-job-title",
        job.role_title
    );

    const status = createTextElement(
        "span",
        "target-job-status",
        "Active"
    );

    // Edit button
    const editButton = document.createElement("button");

    editButton.className = "edit-target-job-button";
    editButton.textContent = "Edit";

    editButton.addEventListener("click", function () {
        editTargetJob(job);
    });

    cardHeader.appendChild(title);
    cardHeader.appendChild(status);
    cardHeader.appendChild(editButton);

    // Role description
    const description = createTextElement(
        "p",
        "target-job-description",
        job.role_description
    );

    // Skills section
    const skillsSection = document.createElement("div");
    skillsSection.className = "target-job-section";

    const skillsHeading = createTextElement(
        "h4",
        "",
        "Required Skills"
    );

    const skillsContainer = document.createElement("div");
    skillsContainer.className = "target-job-skills";

    for (let skill of job.role_skills) {

        const skillTag = createTextElement(
            "span",
            "target-skill-tag",
            skill
        );

        skillsContainer.appendChild(skillTag);
    }

    skillsSection.appendChild(skillsHeading);
    skillsSection.appendChild(skillsContainer);

    // Responsibilities section
    const responsibilitiesSection = document.createElement("div");
    responsibilitiesSection.className = "target-job-section";

    const responsibilitiesHeading = createTextElement(
        "h4",
        "",
        "Job Responsibilities"
    );

    const responsibilitiesList = document.createElement("ul");

    for (let item of job.target_job_descriptions) {

        const listItem = createTextElement(
            "li",
            "",
            item
        );

        responsibilitiesList.appendChild(listItem);
    }

    responsibilitiesSection.appendChild(responsibilitiesHeading);
    responsibilitiesSection.appendChild(responsibilitiesList);

    // Add sections to card
    jobCard.appendChild(cardHeader);
    jobCard.appendChild(description);
    jobCard.appendChild(skillsSection);
    jobCard.appendChild(responsibilitiesSection);

    return jobCard;
}


// Fill the form with existing job details
function editTargetJob(job) {

    editingTargetJobId = job.id;

    roleTitleInput.value = job.role_title;

    roleDescriptionInput.value = job.role_description;

    roleSkillsInput.value = job.role_skills.join(", ");

    jobDescriptionsInput.value = job.target_job_descriptions.join("\n");

    targetJobForm.style.display = "block";
}


// Display saved target jobs
function displayTargetJobs(jobs) {

    targetJobsContainer.innerHTML = "";

    // Check if there are no saved jobs
    if (jobs.length === 0) {

        emptyTargetJobs.style.display = "block";

        return;
    }

    emptyTargetJobs.style.display = "none";

    // Create a card for every job
    for (let job of jobs) {

        const jobCard = createTargetJobCard(job);

        targetJobsContainer.appendChild(jobCard);
    }
}


// Load saved jobs from backend
async function loadTargetJobs() {

    try {

        const jobs = await apiRequest("/job/all_jobs");

        displayTargetJobs(jobs);

    } catch (error) {

        alert(error.message);
    }
}


// Handle form submission
targetJobFormElement.addEventListener("submit", async function (event) {

    event.preventDefault();

    // Get skills
    const skills = roleSkillsInput.value.split(",");

    const cleanSkills = [];

    for (let skill of skills) {

        if (skill.trim() !== "") {
            cleanSkills.push(skill.trim());
        }
    }

    // Get job descriptions
    const descriptions = jobDescriptionsInput.value.split("\n");

    const cleanDescriptions = [];

    for (let description of descriptions) {

        if (description.trim() !== "") {
            cleanDescriptions.push(description.trim());
        }
    }

    // Prepare data for backend
    const payload = {
        role_title: roleTitleInput.value.trim(),
        role_description: roleDescriptionInput.value.trim(),
        role_skills: cleanSkills,
        target_job_descriptions: cleanDescriptions
    };

    try {

        let requestUrl = "/job/create";
        let requestMethod = "POST";

        // Check whether we are editing an existing job
        if (editingTargetJobId !== null) {

            requestUrl = "/job/update_job/" + editingTargetJobId;

            requestMethod = "PUT";
        }

        // Send request to backend
        await apiRequest(requestUrl, {
            method: requestMethod,
            body: JSON.stringify(payload)
        });

        // Reset form after successful save
        targetJobFormElement.reset();

        editingTargetJobId = null;

        targetJobForm.style.display = "none";

        // Reload saved jobs
        await loadTargetJobs();

        alert("Target Job saved successfully!");

    } catch (error) {

        alert(error.message);
    }
});


// Load jobs when page opens
loadTargetJobs();
