const reduce = matchMedia('(prefers-reduced-motion: reduce)');
const reel = document.querySelector('.film-reel');
if (reel) {
  const area = reel.closest('.demo-showcase'),
    controls = area.querySelector('.reel-controls');
  const play = controls.querySelector('.reel-play'),
    indicator = controls.querySelector('.demo-position');
  const slides = [...reel.querySelectorAll('figure')];
  let selected = 0,
    timer = null,
    touch = null,
    skipClickUntil = 0;
  function show(n) {
    selected = (n + slides.length) % slides.length;
    slides.forEach((s, i) => {
      const active = i === selected;
      s.classList.toggle('reel-active', active);
      s.inert = !active;
      s.setAttribute('aria-hidden', String(!active));
    });
    indicator.textContent = selected + 1 + ' / ' + slides.length;
    indicator.setAttribute('aria-label', 'Kadr ' + (selected + 1) + ' z ' + slides.length);
  }
  function stop() {
    if (timer !== null) clearInterval(timer);
    timer = null;
    play.textContent = 'Odtwórz prezentację';
    play.setAttribute('aria-pressed', 'false');
    indicator.setAttribute('aria-live', 'polite');
  }
  function start() {
    indicator.setAttribute('aria-live', 'off');
    play.textContent = 'Wstrzymaj prezentację';
    play.setAttribute('aria-pressed', 'true');
    timer = setInterval(() => show(selected + 1), 4000);
  }
  const move = (n) => {
    stop();
    show(selected + n);
  };
  controls.hidden = false;
  area.classList.add('reel-ready');
  stop();
  show(0);
  play.addEventListener('click', () => (timer === null ? start() : stop()));
  controls
    .querySelectorAll('[data-step]')
    .forEach((button) => button.addEventListener('click', () => move(Number(button.dataset.step))));
  reel.addEventListener('keydown', (e) => {
    if (e.key === 'ArrowLeft' || e.key === 'ArrowRight') {
      e.preventDefault();
      reel.focus({ preventScroll: true });
      move(e.key === 'ArrowRight' ? 1 : -1);
    }
  });
  reel.addEventListener('pointerdown', (e) => {
    if (e.pointerType === 'touch') touch = { id: e.pointerId, x: e.clientX, y: e.clientY };
  });
  reel.addEventListener('pointerup', (e) => {
    if (!touch || touch.id !== e.pointerId) return;
    const dx = e.clientX - touch.x,
      dy = e.clientY - touch.y;
    touch = null;
    if (Math.abs(dx) >= 42 && Math.abs(dx) > 1.35 * Math.abs(dy)) {
      skipClickUntil = performance.now() + 430;
      move(dx < 0 ? 1 : -1);
    }
  });
  reel.addEventListener('pointercancel', () => (touch = null));
  reel.addEventListener(
    'click',
    (e) => {
      if (performance.now() < skipClickUntil) {
        e.preventDefault();
        e.stopImmediatePropagation();
      } else stop();
    },
    true,
  );
  reel.addEventListener('focusin', stop);
  document.addEventListener('visibilitychange', () => {
    if (document.hidden) stop();
  });
  reduce.addEventListener('change', () => {
    if (reduce.matches) stop();
  });
  if ('IntersectionObserver' in window)
    new IntersectionObserver(
      (items) => {
        if (items.some((x) => !x.isIntersecting)) stop();
      },
      { threshold: 0.08 },
    ).observe(area);
}
if ('IntersectionObserver' in window) {
  const sections = new IntersectionObserver(
    (items) => {
      for (const entry of items)
        if (entry.isIntersecting) {
          if (!reduce.matches) entry.target.classList.add('enter-visible');
          sections.unobserve(entry.target);
        }
    },
    { threshold: 0.16 },
  );
  document
    .querySelectorAll(
      '.info-card,.place,.section-intro,.section h2,.story-grid .scene,.demo-showcase .film-kicker',
    )
    .forEach((el, i) => {
      const role = el.matches('.place,.info-card')
        ? 'enter-card'
        : el.matches('.scene')
          ? 'enter-media'
          : 'enter-text';
      el.classList.add(role);
      el.style.setProperty('--enter-index', String(i % 3));
      sections.observe(el);
    });
}
