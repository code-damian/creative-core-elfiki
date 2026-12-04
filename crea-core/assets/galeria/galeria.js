(() => {
  const film = document.querySelector('.entry-film');
  const studio = document.querySelector('.light-studio');
  const motion = matchMedia('(prefers-reduced-motion: reduce)');
  const tints = ['#dcd0ff', '#daf5eb', '#ffe4d8', '#e3dcff'];
  const tracks = [...document.querySelectorAll('[data-track]')];
  let filmOnScreen = true;
  let frame = 0;
  function refreshFilm() {
    if (!film) return;
    const stopped = motion.matches || studio.dataset.still === 'true';
    if (stopped || navigator.connection?.saveData || !filmOnScreen || document.hidden) { film.pause(); return; }
    if (!film.getAttribute('src')) film.src = film.dataset.source;
    film.play().catch(() => {});
  }
  new MutationObserver(refreshFilm).observe(studio, { attributes: true, attributeFilter: ['data-still'] });
  motion.addEventListener('change', refreshFilm);
  document.addEventListener('visibilitychange', refreshFilm);
  if (film && 'IntersectionObserver' in window) {
    new IntersectionObserver(([entry]) => { filmOnScreen = entry.isIntersecting; refreshFilm(); }, { threshold: .12 }).observe(film);
  }
  function light() {
    frame = 0;
    const guide = innerHeight * .58;
    const nearest = tracks.map((track, i) => [(track.getBoundingClientRect().top + track.clientHeight / 2 - guide) ** 2, i])
      .sort((a,b) => a[0]-b[0])[0][1];
    studio.style.setProperty('--scene-tint', tints[nearest % tints.length]);
  }
  function schedule() { if (!frame) frame = requestAnimationFrame(light); }
  addEventListener('scroll', schedule, { passive: true });
  addEventListener('resize', schedule, { passive: true });
  schedule();
  refreshFilm();

  const orbit = document.querySelector('[data-orbit]');
  const stage = orbit.querySelector('.orbit-stage');
  const cards = [...orbit.querySelectorAll('[data-card]')];
  const counter = orbit.querySelector('[data-index]');
  let current = 0;
  let origin = null;
  function show(index) {
    current = (index + cards.length) % cards.length;
    cards.forEach((card, i) => {
      const o = ((i - current + cards.length + 1) % cards.length) - 1;
      card.style.setProperty('--offset', o);
      card.style.setProperty('--depth', Math.abs(o));
      card.style.setProperty('--sat', o ? '.7' : '1');
      card.style.zIndex = o ? '1' : '2';
      card.setAttribute('aria-hidden', String(o !== 0));
    });
    counter.textContent = cards[current].querySelector('strong').textContent + ' · ' + (current + 1) + ' / ' + cards.length;
  }
  orbit.querySelector('[data-prev]').addEventListener('click', () => show(current - 1));
  orbit.querySelector('[data-next]').addEventListener('click', () => show(current + 1));
  stage.addEventListener('keydown', e => {
    if (e.key !== 'ArrowLeft' && e.key !== 'ArrowRight') return;
    e.preventDefault();
    show(current + (e.key === 'ArrowRight' ? 1 : -1));
  });
  stage.addEventListener('pointerdown', e => {
    if (!e.isPrimary || e.button !== 0) return;
    origin = e.clientX;
    stage.setPointerCapture(e.pointerId);
  });
  stage.addEventListener('pointercancel', () => { origin = null; });
  stage.addEventListener('pointerup', e => {
    if (origin === null) return;
    const diff = e.clientX - origin;
    if (Math.abs(diff) >= 30) show(current + (diff < 0 ? 1 : -1));
    origin = null;
  });
  orbit.dataset.enhanced = '';
  orbit.querySelector('.orbit-controls').hidden = false;
  show(0);

  const form = document.querySelector('[data-brief]');
  const sample = document.querySelector('.type-specimen');
  const mail = document.querySelector('[data-brief-mail]');
  const accents = {lawenda:['#533296','#bb9ce5','#f2e7ff'],mieta:['#17584d','#70c1a8','#d9f4e9'],koral:['#873d30','#ef9d88','#fee4da']};
  function brief() {
    const x = new FormData(form);
    const [ink, shadow, surface] = accents[x.get('akcent')] || accents.lawenda;
    sample.style.setProperty('--sample', ink);
    sample.style.setProperty('--sample-shadow', shadow);
    sample.style.background = 'linear-gradient(140deg,#fff,' + surface + ')';
    const body = ['Dzień dobry,', '', 'Rodzaj projektu: ' + x.get('rodzaj'), 'Akcent: ' + form.elements.akcent.selectedOptions[0].text, 'Potrzeby: ' + (x.get('potrzeby').trim() || '(uzupełnij przed wysłaniem)'), '', 'Pozdrawiam'].join('\n');
    mail.href = 'mailto:info@creacore.pl?subject=' + encodeURIComponent('Zapytanie projektowe · CREA CORE') + '&body=' + encodeURIComponent(body);
  }
  form.addEventListener('input', brief);
  form.addEventListener('submit', e => e.preventDefault());
  sample.addEventListener('pointermove', e => {
    if (motion.matches || studio.dataset.still === 'true' || e.pointerType === 'touch') return;
    const b = sample.getBoundingClientRect();
    sample.style.setProperty('--tx', ((e.clientX - b.left) / b.width * 38 - 19) + 'deg');
    sample.style.setProperty('--ty', (9 - (e.clientY - b.top) / b.height * 18) + 'deg');
  });
  sample.addEventListener('pointerleave', () => { sample.style.removeProperty('--tx'); sample.style.removeProperty('--ty'); });
  brief();
})();
