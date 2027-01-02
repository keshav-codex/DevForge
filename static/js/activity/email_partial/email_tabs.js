export function initEmailTabs() {
    const tabButtons = document.querySelectorAll("[data-email-tab]");
    const tabContents = document.querySelectorAll(".email-tab-content");

    tabButtons.forEach((button) => {
        button.addEventListener("click", () => {
            const selectedTab = button.dataset.emailTab;

            // Update active tab button.
            tabButtons.forEach((tab) => {
                tab.classList.remove("active");
                tab.setAttribute("aria-selected", "false");
            });

            button.classList.add("active");
            button.setAttribute("aria-selected", "true");

            // Show selected content.
            tabContents.forEach((content) => {
                content.hidden = content.id !== `email-tab-${selectedTab}`;
            });
        });
    });
}