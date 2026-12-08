"use strict";

(() => {
    const form = document.querySelector("#passenger-form");
    if (!form) return;

    const cards = Array.from(form.querySelectorAll("[data-passenger]"));
    const progress = document.querySelector("#passenger-progress");
    const counter = document.querySelector("#passenger-counter");

    const fields = (card) => Array.from(card.querySelectorAll(
        '.passenger-fields input, .passenger-fields select'
    ));
    function updateDocumentRule(card) {
        const type = card.querySelector('[name$="-document_type"]');
        const document = card.querySelector('[name$="-document"]');
        if (!type || !document) return;
        const numeric = type.value !== "PASSPORT";
        if (numeric) {
            document.setAttribute("inputmode", "numeric");
            document.setAttribute("pattern", "[0-9]+");
            document.setAttribute("title", "Ingresa únicamente caracteres numéricos.");
        } else {
            document.removeAttribute("inputmode");
            document.removeAttribute("pattern");
            document.removeAttribute("title");
        }
        const invalid = numeric && document.value && !/^[0-9]+$/.test(document.value);
        document.setCustomValidity(
            invalid ? "El número de documento debe contener únicamente caracteres numéricos." : ""
        );
    }
    const complete = (card) => fields(card).every((field) =>
        field.value.trim() !== "" && field.validity.valid
    );

    function updateProgress() {
        let count = 0;
        cards.forEach((card) => {
            const done = complete(card);
            card.dataset.complete = String(done);
            card.querySelector(".passenger-state").textContent =
                done ? "Datos completos" : "Datos pendientes";
            if (done) count++;
        });
        progress.value = count;
        counter.textContent = `${count} de ${cards.length} completos`;
    }

    function openCard(card) {
        card.open = true;
        card.querySelector("summary").scrollIntoView({block: "nearest"});
    }

    const firstError = cards.find((card) => card.querySelector(".errorlist"));
    cards.forEach((card, index) => {
        updateDocumentRule(card);
        card.querySelector('[name$="-document_type"]')?.addEventListener("change", () => {
            updateDocumentRule(card);
            updateProgress();
        });
        card.open = firstError ? card === firstError || !!card.querySelector(".errorlist") : index === 0;
        const fill = card.querySelector(".passenger-fill");
        if (fill) {
            fill.hidden = false;
            fill.addEventListener("click", () => {
                const name = card.querySelector('[name$="-name"]');
                const type = card.querySelector('[name$="-document_type"]');
                const doc = card.querySelector('[name$="-document"]');
                if (!name || !type || !doc) return;
                name.value = fill.dataset.fillName;
                type.value = fill.dataset.fillType;
                doc.value = fill.dataset.fillDocument;
                updateProgress();
            });
        }
        const next = card.querySelector(".passenger-next");
        if (next) {
            next.hidden = false;
            next.addEventListener("click", () => {
                const invalid = fields(card).find((field) => !field.value.trim() || !field.validity.valid);
                if (invalid) {
                    invalid.focus();
                    invalid.reportValidity();
                    return;
                }
                card.open = false;
                openCard(cards[index + 1]);
                fields(cards[index + 1])[0]?.focus({preventScroll: true});
            });
        }
    });
    // Reveal collapsed invalid fields before native browser validation focuses them.
    form.addEventListener("invalid", (event) => {
        const card = event.target.closest("[data-passenger]");
        if (card) card.open = true;
    }, true);
    form.addEventListener("input", (event) => {
        if (event.target.matches('[name$="-document"]')) {
            updateDocumentRule(event.target.closest("[data-passenger]"));
        }
        updateProgress();
    });
    form.addEventListener("change", updateProgress);
    form.addEventListener("submit", (event) => {
        const invalid = cards.find((card) => !complete(card));
        if (invalid) {
            event.preventDefault();
            openCard(invalid);
            const field = fields(invalid).find((item) => !item.value.trim() || !item.validity.valid);
            field?.focus();
            field?.reportValidity();
        }
    });
    progress.hidden = false;
    counter.hidden = false;
    updateProgress();
})();
