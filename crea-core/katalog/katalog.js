(() => {
  const panel = document.querySelector('[data-filters]');
  if (!panel) return;
  const cards = [...document.querySelectorAll('[data-entry]')];
  const status = document.querySelector('[data-result]');
  const empty = document.querySelector('[data-empty]');
  const search = panel.querySelector('#szukaj');
  const filter = panel.querySelector('#rodzaj');
  const availability = panel.querySelector('#dostepnosc');
  const normal = (str) => str.toLocaleLowerCase('pl').normalize('NFD')
    .replace(/[\u0300-\u036f]/g, '').replace(/ł/g, 'l').trim();
  const index = cards.map(card => normal(card.textContent));
  function update() {
    const terms = normal(search.value).split(/\s+/).filter(Boolean);
    let count = 0;
    for (const [i, card] of cards.entries()) {
      const match = (!filter.value || card.dataset.type === filter.value)
        && (!availability.value || card.dataset.availability === availability.value)
        && terms.every(term => index[i].includes(term));
      card.hidden = !match;
      count += Number(match);
    }
    status.textContent = `${count} z ${cards.length} pozycji`;
    empty.hidden = count > 0;
  }
  panel.addEventListener('input', update);
  panel.addEventListener('change', update);
  panel.addEventListener('submit', event => { event.preventDefault(); update(); });
  panel.addEventListener('reset', () => requestAnimationFrame(update));
  panel.hidden = false;
  status.hidden = false;
  update();
})();
