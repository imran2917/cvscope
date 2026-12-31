/* CVScope Landing Page interactions (frosted navbar on scroll + 3-step switcher) */

const landingNav = document.getElementById("landing-nav");

function updateNavScrollState() {
    if (!landingNav) return;
    landingNav.classList.toggle("scrolled", window.scrollY > 40);
}

window.addEventListener("scroll", updateNavScrollState, { passive: true });
updateNavScrollState();

const stepTabs = document.querySelectorAll(".lp-step-tab");
const stepPanels = document.querySelectorAll(".lp-step-content");

stepTabs.forEach((tab) => {
    tab.addEventListener("click", () => {
        const targetStep = tab.dataset.step;

        stepTabs.forEach((item) => {
            const isActive = item.dataset.step === targetStep;
            item.classList.toggle("active", isActive);
            item.setAttribute("aria-selected", String(isActive));
        });

        stepPanels.forEach((panel) => {
            panel.hidden = panel.dataset.stepPanel !== targetStep;
        });
    });
});
