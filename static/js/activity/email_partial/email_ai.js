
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

            if (!aiInstruction || !aiInstruction.value.trim()) {
                aiInstruction?.focus();
                return;
            }

            aiActionInput.value = action;

            form.requestSubmit();
        });
    });

    // Read AI response.
    const aiResponse = document.getElementById("email-ai-response");

    if (aiResponse) {

        try {

            const response = JSON.parse(aiResponse.value);
            handleAIResponse(response);

        } catch (error) {

            console.error("EMAIL AI RESPONSE ERROR:", error);

            showAIMessage(
                "Unable to read the AI response. Please try again."
            );
        }
    }

    // Handle different AI response statuses.
    function handleAIResponse(response) {

        if (!response || typeof response !== "object") {
            showAIMessage("Invalid AI response.");
            return;
        }

        if (aiPanel) {
            aiPanel.hidden = false;
        }

        if (response.status === "ready") {

            const subjectField = document.getElementById("id_subject");
            const bodyField = document.getElementById("id_body");

            if (subjectField && response.subject) {
                subjectField.value = response.subject;
            }

            if (bodyField && response.body) {
                bodyField.value = response.body;
            }

            showAIMessage("AI result added to the email fields.");

        } else if (
            ["clarification", "message", "error"].includes(response.status)
        ) {

            showAIMessage(
                response.message || "The AI could not complete this request."
            );

        } else {

            showAIMessage("Unexpected AI response status.");
        }
    }

    // Display AI messages.
    function showAIMessage(message) {

        const resultElement = document.getElementById("email-ai-result");

        if (!resultElement) {
            return;
        }

        resultElement.textContent = message;
        resultElement.hidden = false;
    }

    // Return AI action input for form validation.
    return {
        aiActionInput,
    };
}
