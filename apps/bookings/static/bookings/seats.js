const picker = document.querySelector("#picker");
const seats = Array.from(picker.querySelectorAll("input[type=checkbox]:not(:disabled)"));
const money = new Intl.NumberFormat("es-CO", {maximumFractionDigits: 2});
function updateSelection() {
    const chosen = seats.filter(seat => seat.checked);
    document.querySelector("#chosen").textContent = chosen.map(seat => seat.value).join(", ") || "—";
    document.querySelector("#amount").textContent = money.format(Number(picker.dataset.price) * chosen.length) + " COP";
    document.querySelector("#next").disabled = chosen.length === 0;
    seats.forEach(seat => { seat.disabled = !seat.checked && chosen.length >= 5; });
}
picker.addEventListener("change", updateSelection);
updateSelection();
