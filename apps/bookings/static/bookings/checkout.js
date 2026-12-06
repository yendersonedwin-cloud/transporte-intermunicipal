"use strict";
(() => {
    const form = document.querySelector("#checkout-form");
    const submit = document.querySelector("#checkout-submit");
    const clock = document.querySelector("#checkout-clock");
    if (!form || !submit || !clock) return;

    const deadline = Number(clock.dataset.expires) * 1000;
    const serverNow = Number(clock.dataset.serverNow) * 1000;
    const started = Date.now();
    const now = () => serverNow + Math.max(0, Date.now() - started);
    const countdown = document.querySelector("#checkout-countdown");
    const progress = document.querySelector("#checkout-progress");
    const title = document.querySelector("#clock-title");
    const message = document.querySelector("#clock-message");
    const expired = document.querySelector("#checkout-expired");
    const radios = Array.from(form.querySelectorAll('input[name="method"]'));
    const previews = form.querySelectorAll("[data-preview]");
    let submitting = false;
    let timer;

    function showMethod() {
        const selected = radios.find(radio => radio.checked);
        previews.forEach(preview => {
            preview.hidden = preview.dataset.preview !== selected?.value;
        });
    }

    function tick() {
        window.clearTimeout(timer);
        const validDeadline = Number.isFinite(deadline) && deadline > 0 && Number.isFinite(serverNow) && serverNow > 0;
        if (!validDeadline) {
            countdown.textContent = "--:--";
            title.textContent = "No se pudo consultar el plazo";
            message.textContent = "Actualiza la página antes de pagar.";
            submit.disabled = true;
            return;
        }
        const left = Math.max(0, Math.ceil((deadline - now()) / 1000));
        countdown.textContent = `${String(Math.floor(left / 60)).padStart(2, "0")}:${String(left % 60).padStart(2, "0")}`;
        progress.hidden = false;
        progress.value = Math.min(600, left);
        clock.classList.toggle("is-urgent", left > 0 && left <= 60);
        clock.classList.toggle("is-expired", left === 0);
        submit.disabled = submitting || left === 0 || !radios.some(radio => radio.checked);
        if (left === 0) {
            title.textContent = "Tiempo agotado";
            message.textContent = "Consulta el estado actualizado de tu reserva.";
            expired.hidden = false;
            return;
        }
        expired.hidden = true;
        title.textContent = left <= 60 ? "Último minuto de tu reserva" : "Tu reserva sigue activa";
        message.textContent = "Completa el pago antes de que termine el plazo.";
        timer = window.setTimeout(tick, 250);
    }

    radios.forEach(radio => radio.addEventListener("change", () => { showMethod(); tick(); }));
    form.addEventListener("submit", event => {
        if (submitting || !Number.isFinite(deadline) || !Number.isFinite(serverNow) || serverNow <= 0 || now() >= deadline || !radios.some(radio => radio.checked)) {
            event.preventDefault();
            tick();
            return;
        }
        submitting = true;
        submit.disabled = true;
        submit.textContent = "Procesando pago…";
    });
    window.addEventListener("pageshow", event => {
        if (event.persisted) { window.location.reload(); return; }
        submitting = false;
        submit.textContent = "Confirmar pago →";
        showMethod();
        tick();
    });
    document.addEventListener("visibilitychange", () => { if (!document.hidden) tick(); });
    showMethod();
    tick();
})();
