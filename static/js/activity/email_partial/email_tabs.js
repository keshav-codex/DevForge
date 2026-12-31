export function initEmailTabs() {
    const tabButtons = document.querySelectorAll("[data-email-tab]");
    const tabContents = document.querySelectorAll(".email-tab-content");

    tabButtons.forEach((button) => {
        button.addEventListener("click", () => {
            const selectedTab = button.dataset.emailTab;

            // Update active tab button.
            tabButtons.forEach((tab) => {
                tab.classList.remove("active");
            });

            button.classList.add("active");

            // Show selected content.
            tabContents.forEach((content) => {
                content.hidden = content.id !== `email-tab-${selectedTab}`;
            });
        });
    });
}