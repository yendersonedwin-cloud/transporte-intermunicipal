"use strict";
(() => {
    const timer = document.querySelector("#timer");
    if (!timer) return;
    const seconds = Number(timer.dataset.seconds);
    if (!Number.isFinite(seconds)) return;
    // The server supplies remaining seconds on each request. Never restart at 600.
    // A monotonic clock avoids jumps when the local wall clock is changed.
    const start = performance.now();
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
    window.addEventListener("pageshow", (event) => {
        if (event.persisted) window.location.reload();
    });
    tick();
})();
