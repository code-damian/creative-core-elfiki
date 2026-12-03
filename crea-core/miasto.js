(() => {
  const journey = document.querySelector('[data-journey]');
  if (!journey) return;
  const stops = Array.from(journey.querySelectorAll('[data-scene]'));
  const links = Array.from(document.querySelectorAll('[data-stop]'));
  const label = journey.querySelector('[data-scene-name]');
  const reduced = matchMedia('(prefers-reduced-motion: reduce)');
  let frame = 0;
  let active = -1;
  const clamp = (n, min, max) => Math.min(max, Math.max(min, n));

  function paint() {
    frame = 0;
    const guide = innerHeight * (innerWidth <= 768 ? .63 : .5);
    const centers = stops.map(stop => {
      const box = stop.getBoundingClientRect();
      return box.top + box.height * .5;
    });
    let cursor = 0;
    for (let i = 0; i < centers.length - 1; i++) {
      cursor += clamp((guide - centers[i]) / Math.max(1, centers[i + 1] - centers[i]), 0, 1);
    }
    const next = Math.round(cursor);
    journey.style.setProperty('--shift', reduced.matches ? '-33.333%' : `${(-100 * cursor / stops.length).toFixed(3)}%`);
    if (active !== next) {
      label.textContent = stops[next].dataset.scene;
      links.forEach((link, i) => {
        if (i === next) link.setAttribute('aria-current', 'location');
        else link.removeAttribute('aria-current');
      });
      active = next;
    }
  }

  function schedule() {
    if (!frame) frame = requestAnimationFrame(paint);
  }
  addEventListener('scroll', schedule, { passive: true });
  addEventListener('resize', schedule, { passive: true });
  reduced.addEventListener('change', schedule);
  schedule();
})();
