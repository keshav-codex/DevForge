
import { initEmailTabs } from "./email_partial/email_tabs.js";
import { initEmailRecipients } from "./email_partial/email_recipients.js";
import { initEmailAttachments } from "./email_partial/email_attachments.js";
import { initEmailAI } from "./email_partial/email_ai.js";
import { initEmailValidation } from "./email_partial/email_validation.js";
import { initEmailAutosave } from "./email_partial/email_autosave.js";  


document.addEventListener("DOMContentLoaded", () => {

    // Initialise email tabs.
    initEmailTabs();

    // Check whether the email form exists.
    const form = document.getElementById("email-activity-form");

    if (!form) {
        return;
    }

    // Initialise recipient functionality.
    const recipientData = initEmailRecipients();

    // Initialise automatic draft saving.
    initEmailAutosave(form, recipientData);

    // Initialise attachment functionality.
    initEmailAttachments();

    // Initialise AI Assistant.
    const aiData = initEmailAI(form);

    // Initialise form validation.
    initEmailValidation(
        form,
        recipientData,
        aiData.aiActionInput
    );

});
