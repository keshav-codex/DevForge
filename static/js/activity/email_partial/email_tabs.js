export function initEmailTabs() {
    const tabButtons = document.querySelectorAll("[data-email-tab]");
    const tabContents = document.querySelectorAll(".email-tab-content");

    function showTab(selectedTab) {
        tabButtons.forEach((button) => {
            const isActive = button.dataset.emailTab === selectedTab;

            button.classList.toggle("active", isActive);
            button.setAttribute("aria-selected", String(isActive));
        });

        tabContents.forEach((content) => {
            content.hidden = content.id !== `email-tab-${selectedTab}`;
        });
    }

    tabButtons.forEach((button) => {
        button.addEventListener("click", () => {
            showTab(button.dataset.emailTab);
        });
    });

    const requestedTab = new URLSearchParams(
        window.location.search
    ).get("tab");

    const validTab = Array.from(tabButtons).some(
        (button) => button.dataset.emailTab === requestedTab
    );

    showTab(validTab ? requestedTab : "compose");
}