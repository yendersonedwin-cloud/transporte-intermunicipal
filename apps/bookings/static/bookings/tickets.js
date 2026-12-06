(() => {
  const root = document.querySelector('#va-tickets');
  if (!root) return;
  const nav = root.querySelector('.vt-filters');
  if (!nav) return;
  const buttons = [...nav.querySelectorAll('[data-filter]')];
  const tickets = [...root.querySelectorAll('[data-ticket]')];
  const empty = root.querySelector('#vt-filter-empty');
  const title = root.querySelector('#vt-empty-title');
  const labels = {upcoming:'No tienes próximos viajes',past:'Todavía no tienes salidas anteriores',cancelled:'No tienes tiquetes cancelados'};
  function show(category) {
    let visible = 0;
    tickets.forEach(ticket => { ticket.hidden = ticket.dataset.category !== category; if (!ticket.hidden) visible++; });
    buttons.forEach(button => button.setAttribute('aria-pressed', String(button.dataset.filter === category)));
    empty.hidden = visible !== 0;
    title.textContent = labels[category];
  }
  buttons.forEach(button => {
    const category = button.dataset.filter;
    button.querySelector('[data-count]').textContent = `(${tickets.filter(ticket => ticket.dataset.category === category).length})`;
    button.addEventListener('click', () => show(category));
  });
  nav.hidden = false;
  show(['upcoming','past','cancelled'].find(category => tickets.some(ticket => ticket.dataset.category === category)) || 'upcoming');
})();
