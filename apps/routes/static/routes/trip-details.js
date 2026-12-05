document.querySelectorAll('.route-duration[data-minutes]').forEach(element => {
    const minutes = Number(element.dataset.minutes);
    if (!Number.isSafeInteger(minutes) || minutes < 0) return;
    const hours = Math.floor(minutes / 60);
    const remainder = minutes % 60;
    element.textContent = [hours ? `${hours} h` : '', remainder || !hours ? `${remainder} min` : ''].filter(Boolean).join(' ');
});
