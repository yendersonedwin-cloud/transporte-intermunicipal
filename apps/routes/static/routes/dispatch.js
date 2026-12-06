(() => {
  const panels = [...document.querySelectorAll('[data-catalog]')];
  if (!panels.length) return;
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
})();
