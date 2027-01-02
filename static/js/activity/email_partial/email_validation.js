
export function initEmailValidation(form, recipientData, aiActionInput) {

    const recipients = recipientData.recipients;
    const addRecipient = recipientData.addRecipient;
    const clearEmailMessages = recipientData.clearEmailMessages;
    const clearRecipientError = recipientData.clearRecipientError;

    const subjectField = document.getElementById("id_subject");
    const bodyField = document.getElementById("id_body");
    const aiInstruction = document.getElementById("email-ai-instruction");

    // Move to message body when Enter is pressed in subject.
    if (subjectField) {
        subjectField.addEventListener("keydown", (event) => {
            if (event.key === "Enter") {
                event.preventDefault();
                bodyField?.focus();
            }
        });
    }

    // Clear errors when the user edits fields.
    [subjectField, bodyField, aiInstruction].forEach((field) => {

        if (field) {
            field.addEventListener("input", () => {
                clearRecipientError();
                clearEmailMessages();
            });
        }
    });

    // Show recipient error.
    function showRecipientError() {

        let error = document.getElementById("email-recipient-error");

        if (!error) {
            error = document.createElement("div");

            error.id = "email-recipient-error";
            error.className = "email-form-error";

            const firstRecipient = document.querySelector(".recipient-field");

            if (firstRecipient) {
                firstRecipient.before(error);
            } else {
                form.prepend(error);
            }
        }

        error.textContent = "Please add at least one recipient.";
    }

    // Normal email submission.
    form.addEventListener("submit", (event) => {

        // AI actions are handled separately.
        if (aiActionInput?.value) {
            return;
        }

        // Saving a draft does not require recipients.
        if (event.submitter?.value === "save_draft") {
            return;
        }

        // Convert typed emails into recipient chips.
        let invalidRecipient = false;

        Object.keys(recipients).forEach((type) => {

            const input = recipients[type]?.input;

            if (input?.value.trim()) {

                addRecipient(type);

                if (input.value.trim()) {
                    invalidRecipient = true;
                }
            }
        });

        if (invalidRecipient) {
            event.preventDefault();

            const invalidInput = Object.values(recipients).find(
                (recipient) => recipient.input?.value.trim()
            );

            invalidInput?.input?.focus();

            return;
        }

        // Check whether at least one recipient exists.
        const hasRecipient = Object.keys(recipients).some((type) => {

            const chips = recipients[type]?.chips;

            return chips?.querySelectorAll(
                `input[name="${type}"]`
            ).length > 0;
        });

        if (!hasRecipient) {
            event.preventDefault();
            showRecipientError();
            recipients.to?.input?.focus();
            return;
        }

        // Check subject.
        if (!subjectField?.value.trim()) {
            event.preventDefault();
            subjectField?.focus();
            return;
        }

        // Check body.
        if (!bodyField?.value.trim()) {
            event.preventDefault();
            bodyField?.focus();
            return;
        }

        // Prevent accidental double sending.
        const sendButton = document.getElementById("email-send-button");

        if (sendButton) {
            sendButton.disabled = true;
            sendButton.textContent = "Sending...";
        }
    });
}
