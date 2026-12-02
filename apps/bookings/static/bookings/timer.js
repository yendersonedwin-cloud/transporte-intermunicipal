const timer = document.querySelector("#timer");
if (timer) {
    const end = Date.now() + Number(timer.dataset.seconds) * 1000;
    function tick() {
        const left = Math.max(0, Math.ceil((end - Date.now()) / 1000));
        timer.textContent = Math.floor(left / 60) + ":" + String(left % 60).padStart(2, "0");
        if (left > 0) window.setTimeout(tick, 500);
        else window.setTimeout(() => window.location.reload(), 1100);
    }
    tick();
}
