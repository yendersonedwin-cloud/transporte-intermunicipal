"use strict";
(() => {
    const start = performance.now();
    const timer = document.querySelector("#timer");
    if (timer) {
        const seconds = Number(timer.dataset.seconds);
        if (Number.isFinite(seconds)) {
            // The server supplies remaining seconds on each request. Never restart at 600.
            // A monotonic clock avoids jumps when the local wall clock is changed.
            const initial = Math.max(0, seconds);
            const progress = document.querySelector("#reservation-progress");
            const clock = document.querySelector("#reservation-clock");
            const announcement = document.querySelector("#timer-announcement");
            let warned = false;
            let finished = false;
            function tick() {
                if (finished) return;
                const left = Math.max(0, Math.ceil(initial - (performance.now() - start) / 1000));
                timer.textContent = `${String(Math.floor(left / 60)).padStart(2, "0")}:${String(left % 60).padStart(2, "0")}`;
                if (progress) progress.value = Math.min(600, left);
                if (clock) clock.classList.toggle("is-urgent", left <= 60);
                if (left <= 60 && left > 0 && !warned) {
                    warned = true;
                    if (announcement) announcement.textContent = "Queda un minuto o menos para completar el pago.";
                }
                if (left > 0) {
                    window.setTimeout(tick, 250);
                    return;
                }
                finished = true;
                const pay = document.querySelector("#reservation-pay");
                if (pay) pay.hidden = true;
                const message = document.querySelector("#timer-message");
                if (message) message.textContent = "Verificando el estado de tu reserva…";
                if (announcement) announcement.textContent = "Plazo agotado. Consultando el servidor.";
                // A fresh GET obtains the authoritative status, including a possible payment.
                window.setTimeout(() => window.location.reload(), 1100);
            }
            tick();
        }
    }

    const cards = Array.from(document.querySelectorAll("[data-countdown-card]"));
    if (cards.length) {
        function tickCards() {
            let anyActive = false;
            const elapsed = (performance.now() - start) / 1000;
            cards.forEach((card) => {
                const initial = Number(card.dataset.seconds);
                if (!Number.isFinite(initial)) return;
                const left = Math.max(0, Math.ceil(initial - elapsed));
                const display = card.querySelector("[data-countdown-value]");
                const box = card.querySelector("[data-countdown-box]");
                const pay = card.querySelector("[data-pay-link]");
                if (display) {
                    display.textContent = `${String(Math.floor(left / 60)).padStart(2, "0")}:${String(left % 60).padStart(2, "0")}`;
                }
                if (box) box.classList.toggle("is-urgent", left > 0 && left <= 60);
                if (left > 0) {
                    anyActive = true;
                } else {
                    if (pay) pay.hidden = true;
                    if (display) display.textContent = "00:00 (Vencida)";
                }
            });
            if (anyActive) {
                window.setTimeout(tickCards, 250);
            } else {
                window.setTimeout(() => window.location.reload(), 1100);
            }
        }
        tickCards();
    }

    window.addEventListener("pageshow", (event) => {
        if (event.persisted) window.location.reload();
    });
})();
