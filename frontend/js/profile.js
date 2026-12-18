const addProfileButton = document.getElementById("add-profile-button");
const editProfileButton = document.getElementById("edit-profile-button");
const cancelProfileButton = document.getElementById("cancel-profile-button");
const profileFormPanel = document.getElementById("profile-form-panel");

// Open profile form
addProfileButton.addEventListener("click", function () {
    profileFormPanel.style.display = "block";
});


// Open profile form for editing
editProfileButton.addEventListener("click", function () {
    profileFormPanel.style.display = "block";
});

// Close profile form
cancelProfileButton.addEventListener("click", function () {
    profileFormPanel.style.display = "none";
});

// Get profile form
const profileForm = document.getElementById("profile-form");

// Get profile input fields
const cvInput = document.getElementById("profile-cv");
const skillsInput = document.getElementById("profile-skills");
const descriptionInput = document.getElementById("profile-description");

// Handle profile form submission
profileForm.addEventListener("submit", async function (event) {

    event.preventDefault();

    const skills = skillsInput.value;
    const description = descriptionInput.value;

    const skillsList = skills.split(",").map(function (skill) {
        return skill.trim();    
        
    })
    // Prepare profile data
    const formData = new FormData();

    formData.append("skills", JSON.stringify(skillsList));
    formData.append("professional_description", description);

    const cvFile = cvInput.files[0];
    if (cvFile) {
        formData.append("cv_file", cvFile);
    }
    // Send profile data to the backend
    try {
        const result = await apiRequest("/profile/save", {
            method : "POST",
            body : formData
        });
        alert("Profile Saved Successfully!");
        profileFormPanel.style.display = "none";   
    } catch (error) {
        alert("Error saving profile: " + error.message);
    }

});


const profileEmptyState = document.getElementById("profile-empty-state");
const profileDetails = document.getElementById("profile-details");

const displayProfileSkills = document.getElementById("display-profile-skills");
const displayProfileDescription = document.getElementById("display-profile-description");
const displayProfileCv = document.getElementById("display-profile-cv");

// Load and display saved profile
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

        displayProfileSkills.textContent = profile.skills.join(", ");

        displayProfileDescription.textContent =
            profile.professional_description || "Not provided";

        if (profile.cv_path) {
            displayProfileCv.textContent = "CV uploaded";
        } else {
            displayProfileCv.textContent = "No CV uploaded";
        }

    } catch (error) {
        alert("Error loading profile: " + error.message);
    }
}
loadProfile();


// Edit button opens form with existing profile details
editProfileButton.addEventListener("click", async function () {

    try {
        const profile = await apiRequest("/profile/me");

        if (!profile) {
            alert("No profile found to edit.");
            return;
        }

        skillsInput.value = profile.skills.join(", ");

        descriptionInput.value =
            profile.professional_description || "";

        profileFormPanel.style.display = "block";

    } catch (error) {
        alert("Error loading profile: " + error.message);
    }

});
