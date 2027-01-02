
export function initEmailAutosave(form, recipientData) {

    const recipients = recipientData.recipients;
    const addRecipient = recipientData.addRecipient;

    const emailIdInput = document.getElementById("email-id");
    const status = document.getElementById("email-autosave-status");

    let saveTimer = null;
    let isSaving = false;
    let saveAgain = false;

    // Display autosave status.
    function showStatus(message) {
        if (status) {
            status.textContent = message;
        }
    }

    // Automatically save the current email.
    async function saveDraft() {

        // Do not lose changes made during an active request.
        if (isSaving) {
            saveAgain = true;
            return;
        }

        // Convert typed recipient addresses into chips.
        Object.keys(recipients).forEach((type) => {

            const input = recipients[type]?.input;

            if (input?.value.trim()) {
                addRecipient(type);
            }
        });

        // Do not save while a recipient address is invalid.
        const hasInvalidInput = Object.values(recipients).some(
            (recipient) => recipient.input?.value.trim()
        );

        if (hasInvalidInput) {
            showStatus("Please check recipient addresses");
            return;
        }

        const data = new FormData();

        data.append(
            "csrfmiddlewaretoken",
            form.querySelector("[name=csrfmiddlewaretoken]").value
        );

        data.append("email_action", "auto_save");
        data.append("email_id", emailIdInput.value);

        ["to", "cc", "bcc"].forEach((type) => {

            const fields = recipients[type].chips.querySelectorAll(
                `input[name="${type}"]`
            );

            fields.forEach((field) => {
                data.append(type, field.value);
            });
        });

        data.append(
            "subject",
            document.getElementById("id_subject")?.value || ""
        );

        data.append(
            "body",
            document.getElementById("id_body")?.value || ""
        );

        isSaving = true;
        showStatus("Saving...");

        try {

            const response = await fetch(form.action || window.location.href, {
                method: "POST",
                body: data,
            });

            if (!response.ok) {
                throw new Error("Autosave failed");
            }

            const result = await response.json();

            if (result.saved) {

                emailIdInput.value = result.email_id;
                showStatus("Draft saved");

            } else {

                showStatus(result.error || "");
            }

        } catch (error) {

            console.error("EMAIL AUTOSAVE ERROR:", error);
            showStatus("Unable to autosave");

        } finally {

            isSaving = false;

            // Run another save if changes occurred during the request.
            if (saveAgain) {
                saveAgain = false;
                saveTimer = setTimeout(saveDraft, 0);
            }
        }
    }

    // Wait 2.5 seconds after the last change.
    function scheduleAutosave() {

        clearTimeout(saveTimer);

        showStatus("Unsaved changes");

        saveTimer = setTimeout(saveDraft, 2500);
    }

    // Watch changes in the email form.
    form.addEventListener("input", scheduleAutosave);

    form.addEventListener("change", scheduleAutosave);

    // Watch recipient chip removal.
    Object.values(recipients).forEach((recipient) => {

        recipient.chips?.addEventListener("click", (event) => {

            if (event.target.closest(".recipient-chip-remove")) {
                scheduleAutosave();
            }
        });
    });

    // Stop autosave when the user submits the form manually.
    form.addEventListener("submit", () => {
        clearTimeout(saveTimer);
    });
}
