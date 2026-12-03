// This file only adds convenience. All permissions and validation stay in Django.
document.addEventListener("DOMContentLoaded", function () {
    // Show the organizer what the selected RSVP settings will look like.
    const eventForm = document.getElementById("event-form");
    if (eventForm) {
        const emailToggle = document.getElementById("id_collect_email");
        const phoneToggle = document.getElementById("id_collect_whatsapp_number");
        const qrToggle = document.getElementById("id_qr_confirmation_enabled");
        const accessSelect = document.getElementById("id_registration_access");
        function updatePreview() {
            document.getElementById("preview-email").hidden = !emailToggle.checked;
            document.getElementById("preview-phone").hidden = !phoneToggle.checked;
            document.getElementById("preview-qr").hidden = !qrToggle.checked;
            document.getElementById("preview-access").textContent = accessSelect.value === "LOGIN_REQUIRED" ? "Sign-in is required before registering." : "Guests can register without an account.";
        }
        eventForm.addEventListener("change", updatePreview);
        updatePreview();
    }

    // A guest can copy their private link without sending it to any other service.
    const copyButton = document.getElementById("copy-link");
    if (copyButton) {
        copyButton.addEventListener("click", async function () {
            const input = document.getElementById("management-link");
            const result = document.getElementById("copy-result");
            try {
                await navigator.clipboard.writeText(input.value);
                result.textContent = " Link copied. Keep it private.";
            } catch (error) {
                input.select();
                result.textContent = " Select and copy the link above.";
            }
        });
    }

    // Printing uses the browser's own print dialog and the CSS print rules.
    const printButton = document.getElementById("print-confirmation");
    if (printButton) {
        printButton.addEventListener("click", function () { window.print(); });
    }
});
