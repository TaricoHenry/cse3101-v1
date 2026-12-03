// Wait until the browser has built the HTML before looking up its elements.
document.addEventListener("DOMContentLoaded", function () {
    // Find the organizer's event form using the ID written in its template.
    const eventForm = document.getElementById("event-form");
    // Only run the preview code on pages that actually contain this form.
    if (eventForm) {
        // Find the checkbox that controls email collection for the event.
        const emailToggle = document.getElementById("id_collect_email");
        // Find the checkbox that controls WhatsApp number collection.
        const phoneToggle = document.getElementById("id_collect_whatsapp_number");
        // Find the checkbox that enables downloadable QR confirmations.
        const qrToggle = document.getElementById("id_qr_confirmation_enabled");
        // Find the dropdown that chooses guest or login-required registration.
        const accessSelect = document.getElementById("id_registration_access");
        // Keep the preview in step with the organizer's current form choices.
        function updatePreview() {
            // Hide the example email field when its collection checkbox is off.
            document.getElementById("preview-email").hidden = !emailToggle.checked;
            // Hide the example WhatsApp field when its collection checkbox is off.
            document.getElementById("preview-phone").hidden = !phoneToggle.checked;
            // Hide the QR note when downloadable QR confirmations are disabled.
            document.getElementById("preview-qr").hidden = !qrToggle.checked;
            // Explain whether this event's registration will require sign-in.
            document.getElementById("preview-access").textContent = accessSelect.value === "LOGIN_REQUIRED" ? "Sign-in is required before registering." : "Guests can register without an account.";
        }
        // Refresh the preview whenever a control in the event form changes.
        eventForm.addEventListener("change", updatePreview);
        // Also show the right preview as soon as the page first loads.
        updatePreview();
    }

    // Find the copy button on a guest's private confirmation page.
    const copyButton = document.getElementById("copy-link");
    // Skip the copy code on pages that do not contain a private link.
    if (copyButton) {
        // Wait for a click; async allows us to wait for the browser's clipboard.
        copyButton.addEventListener("click", async function () {
            // Read the input containing this guest's authorized private URL.
            const input = document.getElementById("management-link");
            // Find the short message area beside the copy button.
            const result = document.getElementById("copy-result");
            // Attempt copying without sending the link to another website.
            try {
                // Ask the browser to copy the link to the visitor's clipboard.
                await navigator.clipboard.writeText(input.value);
                // Tell the visitor that copying worked and that the link is private.
                result.textContent = " Link copied. Keep it private.";
            // Some browsers or permissions may prevent automatic clipboard access.
            } catch (error) {
                // Select the link so the visitor can copy it manually instead.
                input.select();
                // Explain the manual option rather than pretending copying worked.
                result.textContent = " Select and copy the link above.";
            }
        });
    }

    // Find the print button on the RSVP confirmation page.
    const printButton = document.getElementById("print-confirmation");
    // Skip this code on pages without a confirmation to print.
    if (printButton) {
        // Open the browser's normal print dialog when this button is clicked.
        printButton.addEventListener("click", function () { window.print(); });
    }
});
