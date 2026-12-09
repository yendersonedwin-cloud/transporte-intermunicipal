(() => {
  const panels = [...document.querySelectorAll('[data-catalog]')];
  if (panels.length) {
    const normalize = value => value.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase().trim();
    function showCatalog() {
      const key = location.hash.slice(1);
      const selected = panels.some(panel => panel.id === key) ? key : 'trips';
      panels.forEach(panel => { panel.hidden = panel.id !== selected; });
      document.querySelectorAll('[data-nav]').forEach(link => {
        if (link.dataset.nav === selected) link.setAttribute('aria-current', 'page');
        else link.removeAttribute('aria-current');
      });
    }
    panels.forEach(panel => {
      const input = panel.querySelector('[data-filter]');
      const records = [...panel.querySelectorAll('[data-record]')];
      const count = panel.querySelector('[data-count]');
      const empty = panel.querySelector('[data-no-results]');
      function filter() {
        const query = normalize(input.value);
        let visible = 0;
        records.forEach(row => { row.hidden = !normalize(row.textContent).includes(query); if (!row.hidden) visible++; });
        count.textContent = `${visible} de ${records.length} registros`;
        empty.hidden = !query || visible !== 0 || records.length === 0;
      }
      input.addEventListener('input', filter);
      filter();
    });
    window.addEventListener('hashchange', showCatalog);
    showCatalog();
  }

  document.querySelectorAll('input[name="document"][pattern="[0-9]+"]').forEach(input => {
    const checkDigits = () => {
      const value = input.value;
      if (value && !/^\d+$/.test(value)) {
        input.setCustomValidity('El número de documento debe contener únicamente caracteres numéricos.');
      } else {
        input.setCustomValidity('');
      }
    };
    input.addEventListener('input', checkDigits);
    checkDigits();
  });

  const dispatchForm = document.querySelector('[data-dispatch-form]');
  if (!dispatchForm) return;

  const durationsNode = document.getElementById('route-durations-data');
  const durations = durationsNode ? JSON.parse(durationsNode.textContent) : {};
  const schedulesNode = document.getElementById('base-schedules-data');
  const schedules = schedulesNode ? JSON.parse(schedulesNode.textContent) : {};

  const routeField = document.getElementById('id_route');
  const busField = document.getElementById('id_bus');
  const driverField = document.getElementById('id_driver');
  const priceField = document.getElementById('id_price');
  const scheduleField = document.getElementById('id_schedule');
  const departureDateField = document.getElementById('id_travel_date');
  const depTimeField = document.getElementById('id_departure_time');
  const arrivalDateField = document.getElementById('id_arrival_date');
  const arrTimeField = document.getElementById('id_arrival_time');

  let arrivalTouched = Boolean(arrTimeField && arrTimeField.value);
  if (arrTimeField) {
    arrTimeField.addEventListener('input', () => { arrivalTouched = true; });
  }
  if (arrivalDateField) {
    arrivalDateField.addEventListener('input', () => { arrivalTouched = true; });
    arrivalDateField.addEventListener('change', () => { arrivalTouched = true; });
  }

  function updateArrivalFromRoute() {
    if (!routeField || !departureDateField || !depTimeField || !arrTimeField || arrivalTouched) return;
    const minutes = Number(durations[routeField.value]);
    const match = /^(\d{2}):(\d{2})/.exec(depTimeField.value);
    const dateMatch = /^(\d{4})-(\d{2})-(\d{2})$/.exec(departureDateField.value);
    if (!Number.isFinite(minutes) || !match || !dateMatch) return;
    const totalMinutes = Number(match[1]) * 60 + Number(match[2]) + minutes;
    const dayOffset = Math.floor(totalMinutes / (24 * 60));
    const hh = String(Math.floor(totalMinutes / 60) % 24).padStart(2, '0');
    const mm = String(totalMinutes % 60).padStart(2, '0');
    arrTimeField.value = `${hh}:${mm}`;
    if (arrivalDateField) {
      const date = new Date(
        Number(dateMatch[1]), Number(dateMatch[2]) - 1, Number(dateMatch[3]) + dayOffset
      );
      const year = date.getFullYear();
      const month = String(date.getMonth() + 1).padStart(2, '0');
      const day = String(date.getDate()).padStart(2, '0');
      arrivalDateField.value = `${year}-${month}-${day}`;
    }
  }

  if (routeField) routeField.addEventListener('change', updateArrivalFromRoute);
  if (depTimeField) depTimeField.addEventListener('change', updateArrivalFromRoute);
  if (departureDateField) departureDateField.addEventListener('change', updateArrivalFromRoute);

  if (scheduleField) {
    scheduleField.addEventListener('change', () => {
      const chosen = schedules[scheduleField.value];
      if (!chosen) return;
      if (routeField) routeField.value = chosen.route;
      if (busField) busField.value = chosen.bus;
      if (driverField) driverField.value = chosen.driver;
      if (depTimeField) depTimeField.value = chosen.departure_time;
      if (arrTimeField) {
        arrTimeField.value = chosen.arrival_time;
        arrivalTouched = true;
      }
      if (arrivalDateField && departureDateField) {
        arrivalDateField.value = departureDateField.value;
      }
      if (priceField) priceField.value = chosen.price;
    });
  }
})();
