
export function initEmailRecipients() {

    const recipients = {
        to: {
            input: document.getElementById("email-to-input"),
            chips: document.getElementById("email-to-chips"),
        },

        cc: {
            input: document.getElementById("email-cc-input"),
            chips: document.getElementById("email-cc-chips"),
        },

        bcc: {
            input: document.getElementById("email-bcc-input"),
            chips: document.getElementById("email-bcc-chips"),
        },
    };

    // Clear displayed email messages.
    function clearEmailMessages() {
        document.querySelectorAll(".email-message").forEach((message) => {
            message.remove();
        });
    }

    // Clear recipient error.
    function clearRecipientError() {
        const error = document.getElementById("email-recipient-error");

        if (error) {
            error.remove();
        }
    }

    // Add recipient chip.
    function addRecipient(type) {

        const input = recipients[type]?.input;
        const chips = recipients[type]?.chips;

        if (!input || !chips) return;

        const email = input.value.trim().toLowerCase();

        if (!email) {
            input.setCustomValidity("");
            return;
        }

        const emailPattern = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

        if (!emailPattern.test(email)) {
            input.setCustomValidity("Please enter a valid email address.");
            input.reportValidity();
            return;
        }

        input.setCustomValidity("");

        const existingFields = chips.querySelectorAll(
            `input[name="${type}"]`
        );

        for (const field of existingFields) {
            if (field.value.toLowerCase() === email) {
                input.value = "";
                return;
            }
        }

        const hiddenInput = document.createElement("input");
        hiddenInput.type = "hidden";
        hiddenInput.name = type;
        hiddenInput.value = email;

        const chip = document.createElement("span");
        chip.className = "recipient-chip";

        const text = document.createElement("span");
        text.className = "recipient-chip-text";
        text.textContent = email;

        const removeButton = document.createElement("button");
        removeButton.type = "button";
        removeButton.className = "recipient-chip-remove";
        removeButton.setAttribute("aria-label", `Remove ${email}`);
        removeButton.textContent = "×";

        removeButton.addEventListener("click", () => {
            hiddenInput.remove();
            chip.remove();
        });

        chip.appendChild(text);
        chip.appendChild(removeButton);

        chips.appendChild(hiddenInput);
        chips.appendChild(chip);

        input.value = "";
        input.focus();

        clearRecipientError();
    }

    // Handle Enter and comma input.
    Object.keys(recipients).forEach((type) => {

        const input = recipients[type]?.input;

        if (!input) return;

        input.addEventListener("keydown", (event) => {

            if (event.key === "Enter" || event.key === ",") {
                event.preventDefault();

                addRecipient(type);

                if (type === "to" && !input.value.trim()) {
                    document.getElementById("id_subject")?.focus();
                }
            }
        });

        input.addEventListener("input", () => {
            clearRecipientError();
            clearEmailMessages();
        });
    });

    // Show Cc field.
    const showCcButton = document.getElementById("email-show-cc");
    const ccSection = document.getElementById("email-cc-section");

    if (showCcButton && ccSection) {
        showCcButton.addEventListener("click", () => {
            ccSection.classList.remove("recipient-hidden");
            showCcButton.hidden = true;
            recipients.cc?.input?.focus();
        });
    }

    // Show Bcc field.
    const showBccButton = document.getElementById("email-show-bcc");
    const bccSection = document.getElementById("email-bcc-section");

    if (showBccButton && bccSection) {
        showBccButton.addEventListener("click", () => {
            bccSection.classList.remove("recipient-hidden");
            showBccButton.hidden = true;
            recipients.bcc?.input?.focus();
        });
    }

    // Load saved draft recipients.
    function loadDraftRecipients() {

        const recipientTypes = ["to", "cc", "bcc"];

        recipientTypes.forEach((type) => {

            const dataElement = document.getElementById(`draft-${type}-data`);

            if (!dataElement) return;

            const emails = JSON.parse(dataElement.textContent);

            emails.forEach((email) => {
                const input = recipients[type]?.input;

                if (!input) return;

                input.value = email;
                addRecipient(type);
            });

            if (type === "cc" && emails.length > 0) {
                ccSection?.classList.remove("recipient-hidden");
                if (showCcButton) showCcButton.hidden = true;
            }

            if (type === "bcc" && emails.length > 0) {
                bccSection?.classList.remove("recipient-hidden");
                if (showBccButton) showBccButton.hidden = true;
            }
        });
    }

    loadDraftRecipients();

    // Return functions needed by other modules.
    return {
        recipients,
        addRecipient,
        clearEmailMessages,
        clearRecipientError,
    };
}
