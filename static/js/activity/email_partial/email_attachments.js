
export function initEmailAttachments() {

    const attachmentInput = document.getElementById(
        "email-attachments-input"
    );

    const dropzone = document.getElementById(
        "email-attachment-dropzone"
    );

    const attachmentList = document.getElementById(
        "email-attachment-list"
    );

    if (!attachmentInput || !dropzone || !attachmentList) {
        return;
    }

    // Open file selector when dropzone is clicked.
    dropzone.addEventListener("click", () => {
        attachmentInput.click();
    });

    // Display selected attachments.
    attachmentInput.addEventListener("change", () => {

        attachmentList.innerHTML = "";

        const files = attachmentInput.files;

        for (let i = 0; i < files.length; i++) {

            const file = files[i];

            const item = document.createElement("div");
            item.className = "attachment-item";

            const info = document.createElement("div");
            info.className = "attachment-info";

            const name = document.createElement("span");
            name.className = "attachment-name";
            name.textContent = file.name;

            const size = document.createElement("span");
            size.className = "attachment-size";
            size.textContent = formatFileSize(file.size);

            info.appendChild(name);
            info.appendChild(size);

            item.appendChild(info);
            attachmentList.appendChild(item);
        }
    });

    // Format attachment file size.
    function formatFileSize(bytes) {

        if (bytes < 1024) {
            return `${bytes} B`;
        }

        if (bytes < 1024 * 1024) {
            return `${(bytes / 1024).toFixed(1)} KB`;
        }

        return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
    }
}
