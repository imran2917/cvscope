/* Clean Profile page script — manages hero stats, skill tags, CV preview, and edit form */

const addProfileButton = document.getElementById("add-profile-button");
const emptyAddProfileButton = document.getElementById("empty-add-profile-btn");
const editProfileButton = document.getElementById("edit-profile-button");
const cancelProfileButton = document.getElementById("cancel-profile-button");
const cancelProfileBottom = document.getElementById("cancel-profile-bottom");
const profileFormPanel = document.getElementById("profile-form-panel");
const profileForm = document.getElementById("profile-form");

const cvInput = document.getElementById("profile-cv");
const fileNameLabel = document.getElementById("pf-file-name");
const skillsInput = document.getElementById("profile-skills");
const descriptionInput = document.getElementById("profile-description");

const profileEmptyState = document.getElementById("profile-empty-state");
const profileDetails = document.getElementById("profile-details");
const statusBadge = document.getElementById("profile-status-badge");

const displaySkills = document.getElementById("display-profile-skills");
const displayDescription = document.getElementById("display-profile-description");
const displayCv = document.getElementById("display-profile-cv");
const cvPreviewWrap = document.getElementById("pf-cv-preview-wrap");
const cvPreviewText = document.getElementById("pf-cv-preview");

let currentProfile = null;

function setHeroIdentity() {
    const username = localStorage.getItem("cvscope_username") || "Candidate";
    const nameEl = document.getElementById("pf-username");
    const avatarEl = document.getElementById("pf-avatar");
    if (nameEl) nameEl.textContent = username;
    if (avatarEl) avatarEl.textContent = username.charAt(0).toUpperCase();
}

function openProfileForm(focusField = null) {
    skillsInput.value = (currentProfile?.skills || []).join(", ");
    descriptionInput.value = currentProfile?.professional_description || "";
    fileNameLabel.textContent = "Click to choose a PDF file";
    profileFormPanel.style.display = "block";
    profileFormPanel.scrollIntoView({ behavior: "smooth", block: "start" });

    if (focusField === "skills") skillsInput.focus();
    else if (focusField === "description") descriptionInput.focus();
    else if (focusField === "cv") cvInput.click();
}

function closeProfileForm() {
    profileFormPanel.style.display = "none";
}

function renderSkillTags(skills) {
    displaySkills.innerHTML = "";
    const clean = (skills || []).map((s) => s.trim()).filter(Boolean);

    if (!clean.length) {
        const empty = document.createElement("p");
        empty.className = "pf-muted-note";
        empty.textContent = "No skills added yet. Click + Edit to list your top technologies and strengths.";
        displaySkills.appendChild(empty);
        return;
    }

    clean.forEach((skill) => {
        const tag = document.createElement("span");
        tag.className = "pf-skill-chip";
        tag.textContent = skill;
        displaySkills.appendChild(tag);
    });
}

function updateStats(profile) {
    const skills = (profile?.skills || []).map((s) => s.trim()).filter(Boolean);
    const hasBio = Boolean((profile?.professional_description || "").trim());
    const hasCv = Boolean(profile?.cv_path);

    let strength = 0;
    if (skills.length > 0) strength += 34;
    if (hasBio) strength += 33;
    if (hasCv) strength += 33;

    const skillsEl = document.getElementById("pf-stat-skills");
    if (skillsEl) {
        skillsEl.textContent = skills.length;
        skillsEl.className = `dash-kpi-value ${skills.length > 0 ? "good" : "low"}`;
    }

    const cvEl = document.getElementById("pf-stat-cv");
    const cvNote = document.getElementById("pf-stat-cv-note");
    if (cvEl) {
        cvEl.textContent = hasCv ? "Ready" : "Missing";
        cvEl.className = `dash-kpi-value ${hasCv ? "good" : "warn"}`;
    }
    if (cvNote) {
        cvNote.innerHTML = hasCv
            ? '<span class="dash-dot good"></span>Parsed for AI interviews'
            : '<span class="dash-dot warn"></span>Upload a PDF resume';
    }

    const strengthEl = document.getElementById("pf-stat-strength");
    const strengthFill = document.getElementById("pf-strength-fill");
    if (strengthEl) {
        strengthEl.textContent = `${strength}%`;
        strengthEl.className = `dash-kpi-value ${strength >= 90 ? "good" : strength >= 50 ? "warn" : "low"}`;
    }
    if (strengthFill) strengthFill.style.width = `${strength}%`;

    if (statusBadge) {
        if (strength === 100) {
            statusBadge.textContent = "Complete";
            statusBadge.className = "pf-status-pill complete";
        } else if (strength > 0) {
            statusBadge.textContent = "In Progress";
            statusBadge.className = "pf-status-pill progress";
        } else {
            statusBadge.textContent = "Incomplete";
            statusBadge.className = "pf-status-pill incomplete";
        }
    }
}

addProfileButton?.addEventListener("click", () => openProfileForm("skills"));
emptyAddProfileButton?.addEventListener("click", () => openProfileForm("skills"));
editProfileButton?.addEventListener("click", () => openProfileForm());
cancelProfileButton?.addEventListener("click", closeProfileForm);
cancelProfileBottom?.addEventListener("click", closeProfileForm);

document.querySelectorAll("[data-open-form]").forEach((btn) => {
    btn.addEventListener("click", () => openProfileForm(btn.dataset.openForm));
});

cvInput?.addEventListener("change", () => {
    const file = cvInput.files[0];
    fileNameLabel.textContent = file ? file.name : "Click to choose a PDF file";
});

profileForm?.addEventListener("submit", async (event) => {
    event.preventDefault();

    const skillsList = skillsInput.value
        .split(",")
        .map((skill) => skill.trim())
        .filter(Boolean);

    const formData = new FormData();
    formData.append("skills", JSON.stringify(skillsList));
    formData.append("professional_description", descriptionInput.value.trim());

    const cvFile = cvInput.files[0];
    if (cvFile) {
        formData.append("cv_file", cvFile);
    }

    try {
        await apiRequest("/profile/save", { method: "POST", body: formData });
        cvInput.value = "";
        fileNameLabel.textContent = "Click to choose a PDF file";
        closeProfileForm();
        await loadProfile();
        alert("Profile saved successfully!");
    } catch (error) {
        alert("Error saving profile: " + error.message);
    }
});

async function loadProfile() {
    setHeroIdentity();

    try {
        const profile = await apiRequest("/profile/me");
        currentProfile = profile;
        updateStats(profile);

        const hasProfile = Boolean(profile);
        if (addProfileButton) addProfileButton.style.display = hasProfile ? "none" : "inline-flex";
        if (editProfileButton) editProfileButton.style.display = hasProfile ? "inline-flex" : "none";

        if (!hasProfile) {
            profileEmptyState.style.display = "block";
            profileDetails.style.display = "none";
            return;
        }

        profileEmptyState.style.display = "none";
        profileDetails.style.display = "grid";

        renderSkillTags(profile.skills);

        const bio = (profile.professional_description || "").trim();
        displayDescription.textContent = bio || "No career summary added yet. Click + Edit to introduce yourself.";
        displayDescription.classList.toggle("pf-muted-note", !bio);

        displayCv.textContent = profile.cv_path
            ? "PDF uploaded and ready for AI interviews"
            : "No CV uploaded yet — click Replace PDF to upload one.";

        const preview = (profile.cv_text || "").trim();
        if (preview) {
            cvPreviewWrap.style.display = "block";
            cvPreviewText.textContent = preview.length > 320 ? `${preview.slice(0, 320)}...` : preview;
        } else {
            cvPreviewWrap.style.display = "none";
        }
    } catch (error) {
        alert("Error loading profile: " + error.message);
    }
}

loadProfile();
