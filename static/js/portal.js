// Zakariya Bacchus
// Summary: Small browser helper script for the live RSVP preview, private link copy button, and confirmation print button.
// Note: Runs only plain DOM listeners after page load; Django still enforces all real validation and permissions on the server.

// Wait until the browser finishes loading the HTML before looking up any elements by ID
document.addEventListener("DOMContentLoaded", function () {
    // Grab the organizer's create/edit event form if we're on that page
    const eventForm = document.getElementById("event-form");
    // Only wire up the live preview on pages that actually have #event-form
    if (eventForm) {
        // Grab the checkboxes and access dropdown that control what the RSVP form collects
        const emailToggle = document.getElementById("id_collect_email");
        const phoneToggle = document.getElementById("id_collect_whatsapp_number");
        const qrToggle = document.getElementById("id_qr_confirmation_enabled");
        const accessSelect = document.getElementById("id_registration_access");
        // Sync the right-hand preview panel with whatever toggles the organizer currently picked
        function syncRsvpPrev() {
            // Hide the mock email field when email collection is turned off
            document.getElementById("preview-email").hidden = !emailToggle.checked;
            // Hide the mock WhatsApp field and preference note when phone collection is off
            document.getElementById("preview-phone").hidden = !phoneToggle.checked;
            // Hide the QR confirmation banner when QR tickets are disabled
            document.getElementById("preview-qr").hidden = !qrToggle.checked;
            // Switch the preview message depending on whether login is required or guests are allowed
            document.getElementById("preview-access").textContent = accessSelect.value === "LOGIN_REQUIRED" ? "Sign-in is required before registering." : "Guests can register without an account.";
        }
        // Re-run the preview whenever any toggle or dropdown inside the form changes
        eventForm.addEventListener("change", syncRsvpPrev);
        // Run it once right away on load so the preview matches saved/default values
        syncRsvpPrev();
    }

    // Grab the copy button on the guest RSVP confirmation page
    const copyButton = document.getElementById("copy-link");
    // Skip this section on pages without a private management link to copy
    if (copyButton) {
        // Named async click handler so we can await the browser's clipboard API
        async function copyPrivLink() {
            // Read-only input holding the full private URL (UUID + secret token)
            const input = document.getElementById("management-link");
            // Small status span beside the button for showing feedback
            const result = document.getElementById("copy-result");
            // Try writing directly to the clipboard without sending the link anywhere external
            try {
                // Copy the URL to the user's clipboard
                await navigator.clipboard.writeText(input.value);
                // Confirm it worked and remind the guest to keep the link private
                result.textContent = " Link copied. Keep it private.";
                // Fallback in case the browser blocks clipboard access (e.g. strict permissions or non-HTTPS)
            } catch (error) {
                // Highlight the text inside the input so they can press Ctrl+C manually
                input.select();
                // Tell the user to copy it manually instead of pretending it succeeded
                result.textContent = " Select and copy the link above.";
            }
        }
        copyButton.addEventListener("click", copyPrivLink);
    }

    // Grab the print button on the RSVP confirmation page
    const printButton = document.getElementById("print-confirmation");
    // Skip this on pages without a confirmation card to print
    if (printButton) {
        // Open the browser's normal print dialog when clicked (CSS hides buttons via .no-print)
        function openPrintView() {
            window.print();
        }
        printButton.addEventListener("click", openPrintView);
    }
});
