const addProfileButton = document.getElementById("add-profile-button");
const editProfileButton = document.getElementById("edit-profile-button");
const cancelProfileButton = document.getElementById("cancel-profile-button");
const profileFormPanel = document.getElementById("profile-form-panel");
const profileForm = document.getElementById("profile-form");

const cvInput = document.getElementById("profile-cv");
const skillsInput = document.getElementById("profile-skills");
const descriptionInput = document.getElementById("profile-description");

const profileEmptyState = document.getElementById("profile-empty-state");
const profileDetails = document.getElementById("profile-details");
const displayProfileSkills = document.getElementById("display-profile-skills");
const displayProfileDescription = document.getElementById("display-profile-description");
const displayProfileCv = document.getElementById("display-profile-cv");

addProfileButton?.addEventListener("click", () => {
    profileFormPanel.style.display = "block";
});

cancelProfileButton?.addEventListener("click", () => {
    profileFormPanel.style.display = "none";
});

editProfileButton?.addEventListener("click", async () => {
    try {
        const profile = await apiRequest("/profile/me");
        if (!profile) {
            alert("No profile found to edit.");
            return;
        }
        skillsInput.value = (profile.skills || []).join(", ");
        descriptionInput.value = profile.professional_description || "";
        profileFormPanel.style.display = "block";
    } catch (error) {
        alert("Error loading profile: " + error.message);
    }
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
        alert("Profile Saved Successfully!");
        profileFormPanel.style.display = "none";
        await loadProfile();
    } catch (error) {
        alert("Error saving profile: " + error.message);
    }
});

async function loadProfile() {
    try {
        const profile = await apiRequest("/profile/me");
        if (!profile) {
            profileEmptyState.style.display = "block";
            profileDetails.style.display = "none";
            return;
        }

        profileEmptyState.style.display = "none";
        profileDetails.style.display = "block";
        displayProfileSkills.textContent = (profile.skills || []).join(", ");
        displayProfileDescription.textContent = profile.professional_description || "Not provided";
        displayProfileCv.textContent = profile.cv_path ? "CV uploaded" : "No CV uploaded";
    } catch (error) {
        alert("Error loading profile: " + error.message);
    }
}

loadProfile();
