
export function initEmailAI(form) {

    // AI Assistant toggle.
    const aiToggle = document.getElementById("email-ai-toggle");
    const aiPanel = document.getElementById("email-ai-panel");

    if (aiToggle && aiPanel) {

        aiToggle.addEventListener("click", () => {

            aiPanel.hidden = !aiPanel.hidden;

            if (!aiPanel.hidden) {
                document.getElementById(
                    "email-ai-instruction"
                )?.focus();
            }
        });
    }

    // AI action elements.
    const aiActionInput = document.getElementById("email-ai-action");
    const aiInstruction = document.getElementById("email-ai-instruction");

    const aiActionButtons = document.querySelectorAll(
        "[data-ai-action]"
    );

    aiActionButtons.forEach((button) => {

        button.addEventListener("click", () => {

            const action = button.dataset.aiAction;

            if (!action || !aiActionInput) {
                return;
            }

            // AI instruction is required.
            if (!aiInstruction || !aiInstruction.value.trim()) {
                aiInstruction?.focus();
                return;
            }

            aiActionInput.value = action;

            // Submit the existing email form.
            form.requestSubmit();
        });
    });

    // Read AI response.
    const aiResponse = document.getElementById("email-ai-response");

    if (aiResponse) {

        const responseText = aiResponse.textContent.trim();

        if (responseText) {
            parseAIResponse(responseText);
        }
    }

    // Put AI response into subject and body fields.
    function parseAIResponse(response) {

        const subjectMatch = response.match(
            /SUBJECT:\s*([\s\S]*?)(?=\n\s*BODY:|$)/i
        );

        const bodyMatch = response.match(
            /BODY:\s*([\s\S]*)$/i
        );

        const subjectField = document.getElementById("id_subject");
        const bodyField = document.getElementById("id_body");

        if (subjectMatch && subjectField) {
            subjectField.value = subjectMatch[1].trim();
        }

        if (bodyMatch && bodyField) {
            bodyField.value = bodyMatch[1].trim();
        }
    }

    // Return AI action input for form validation.
    return {
        aiActionInput,
    };
}
