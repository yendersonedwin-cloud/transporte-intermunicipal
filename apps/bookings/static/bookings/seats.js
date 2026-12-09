
"use strict";

const picker = document.querySelector("#picker");

if (picker) {
    const MAX_SEATS = 5;
    const MIN_SEATS = 1;

    const price = Number(picker.dataset.price);

    // Only seats marked as FREE by the server.
    const availableSeats = Array.from(
        picker.querySelectorAll(
            '.bus-seat.FREE input[type="checkbox"]'
        )
    );

    const chosenContainer = document.querySelector("#chosen");
    const seatCount = document.querySelector("#seat-count");
    const availableCount = document.querySelector("#available-count");
    const amount = document.querySelector("#amount");
    const nextButton = document.querySelector("#next");
    const clearButton = document.querySelector("#clear-seats");
    const selectionHint = document.querySelector("#selection-hint");

    const money = new Intl.NumberFormat("es-CO", {
        minimumFractionDigits: 0,
        maximumFractionDigits: 2,
    });

    // Get the selected seats.
    function getSelectedSeats() {
        return availableSeats.filter((seat) => seat.checked);
    }

    // Render selected seat chips.
    function renderSelectedSeats(selected) {
        chosenContainer.replaceChildren();

        if (selected.length === 0) {
            chosenContainer.textContent =
                "Ninguna silla seleccionada";

            return;
        }

        selected
            .map((seat) => Number(seat.value))
            .sort((a, b) => a - b)
            .forEach((number) => {
                const chip = document.createElement("span");

                chip.className = "chosen-chip";
                chip.textContent = `Silla ${number}`;

                chosenContainer.appendChild(chip);
            });
    }

    // Update selection, price and available controls.
    function updateSelection() {
        const selected = getSelectedSeats();
        const count = selected.length;

        const reachedLimit = count >= MAX_SEATS;

        // Disable unselected seats when the limit is reached.
        availableSeats.forEach((seat) => {
            seat.disabled = reachedLimit && !seat.checked;
        });

        // Update seat counter.
        seatCount.textContent = `${count} / ${MAX_SEATS}`;

        // Update selected seats.
        renderSelectedSeats(selected);

        // Update total price.
        amount.textContent =
            `$${money.format(price * count)} COP`;

        // Block invalid selections.
        nextButton.disabled =
            count < MIN_SEATS || count > MAX_SEATS;

        // Show clear button only when needed.
        clearButton.hidden = count === 0;
        clearButton.disabled = count === 0;

        // Update instructions.
        selectionHint.classList.remove("limit-reached");

        if (count > MAX_SEATS) {
            selectionHint.textContent =
                "No puedes seleccionar más de cinco sillas.";

            selectionHint.classList.add("limit-reached");

        } else if (reachedLimit) {
            selectionHint.textContent =
                "Alcanzaste el máximo de cinco sillas. " +
                "Deselecciona una para elegir otra.";

            selectionHint.classList.add("limit-reached");

        } else if (count === 0) {
            selectionHint.textContent =
                "Selecciona al menos una silla para continuar.";

        } else {
            selectionHint.textContent =
                "Completa los datos de los pasajeros " +
                "en el siguiente paso.";
        }
    }

    // Validate every seat selection.
    availableSeats.forEach((seat) => {
        seat.addEventListener("change", () => {
            const selected = getSelectedSeats();

            // Reject any selection exceeding the limit.
            if (
                seat.checked &&
                selected.length > MAX_SEATS
            ) {
                seat.checked = false;
            }

            updateSelection();
        });
    });

    // Clear all selected seats.
    clearButton.addEventListener("click", () => {
        availableSeats.forEach((seat) => {
            seat.checked = false;
        });

        updateSelection();
    });

    // Final client-side validation before submitting.
    picker.addEventListener("submit", (event) => {
        const selected = getSelectedSeats();
        const count = selected.length;

        if (
            count < MIN_SEATS ||
            count > MAX_SEATS
        ) {
            event.preventDefault();

            updateSelection();

            selectionHint.textContent =
                "Debes seleccionar entre una y cinco sillas.";

            selectionHint.classList.add("limit-reached");

            selectionHint.scrollIntoView({
                block: "nearest",
            });
        }
    });

    // Display availability reported by the server.
    if (availableCount) {
        availableCount.hidden = false;

        availableCount.textContent =
            `${availableSeats.length} disponibles al consultar`;
    }

    // Initialize the interface.
    updateSelection();

    // Restore the correct state after browser navigation.
    window.addEventListener("pageshow", updateSelection);
}
