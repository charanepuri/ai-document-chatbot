document.addEventListener("DOMContentLoaded", () => {
    const togglePreviewBtn = document.getElementById("toggle-preview-btn");
    const extractedPreview = document.getElementById("extracted-preview");

    if (togglePreviewBtn && extractedPreview) {
        togglePreviewBtn.addEventListener("click", () => {
            const isHidden = extractedPreview.hasAttribute("hidden");
            if (isHidden) {
                extractedPreview.removeAttribute("hidden");
                togglePreviewBtn.textContent = "Hide Preview";
                togglePreviewBtn.setAttribute("aria-expanded", "true");
            } else {
                extractedPreview.setAttribute("hidden", "");
                togglePreviewBtn.textContent = "Preview Text";
                togglePreviewBtn.setAttribute("aria-expanded", "false");
            }
        });
    }

    const queryTextarea = document.getElementById("id_query");
    const promptChips = document.querySelectorAll(".prompt-chip[data-prompt]");

    promptChips.forEach((chip) => {
        chip.addEventListener("click", () => {
            if (!queryTextarea) {
                return;
            }
            queryTextarea.value = chip.dataset.prompt || "";
            queryTextarea.focus();
            queryTextarea.setSelectionRange(
                queryTextarea.value.length,
                queryTextarea.value.length
            );
        });
    });

    if (queryTextarea) {
        queryTextarea.addEventListener("keydown", (event) => {
            if ((event.ctrlKey || event.metaKey) && event.key === "Enter") {
                const form = queryTextarea.closest("form");
                if (form) {
                    event.preventDefault();
                    if (typeof form.requestSubmit === "function") {
                        form.requestSubmit();
                    } else {
                        form.submit();
                    }
                }
            }
        });
    }

    const loadingForms = document.querySelectorAll("[data-loading-form]");
    loadingForms.forEach((form) => {
        form.addEventListener("submit", () => {
            const submitBtn = form.querySelector("button[type='submit']");
            if (!submitBtn) {
                return;
            }
            const loadingText = submitBtn.dataset.loadingText;
            if (loadingText) {
                submitBtn.textContent = loadingText;
            }
            submitBtn.disabled = true;
            submitBtn.classList.add("is-loading");
        });
    });

    const copyButtons = document.querySelectorAll("[data-copy-answer]");
    copyButtons.forEach((btn) => {
        btn.addEventListener("click", async () => {
            const messageEl = btn.closest(".ai-message");
            const answerEl = messageEl
                ? messageEl.querySelector(".ai-answer-text")
                : null;
            if (!answerEl) {
                return;
            }

            try {
                await navigator.clipboard.writeText(answerEl.textContent.trim());
                const original = btn.textContent;
                btn.textContent = "✓ Copied";
                btn.classList.add("copied");
                setTimeout(() => {
                    btn.textContent = original;
                    btn.classList.remove("copied");
                }, 1800);
            } catch {
                btn.textContent = "Copy failed";
            }
        });
    });
});
