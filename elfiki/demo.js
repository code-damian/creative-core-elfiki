const track = document.querySelector('.demo-track');
const controls = document.querySelector('.demo-controls');
if (track && controls && !track.classList.contains('film-reel')) {
  const slides = Array.from(track.querySelectorAll('figure'));
  const position = controls.querySelector('.demo-position');
  let current = 0;
  let queued = false;
  function paint() {
    const edges = track.getBoundingClientRect();
    const atEnd = track.scrollLeft > 2 && track.scrollWidth - track.clientWidth - track.scrollLeft < 3;
    current = atEnd
      ? slides.length - 1
      : slides.reduce(
          (best, item, i) =>
            Math.abs(item.getBoundingClientRect().left - edges.left) <
            Math.abs(slides[best].getBoundingClientRect().left - edges.left)
              ? i
              : best,
          0,
        );
    position.textContent = current + 1 + ' / ' + slides.length;
    queued = false;
  }
  function move(delta) {
    const destination = slides[(current + delta + slides.length) % slides.length];
    const left =
      track.scrollLeft + destination.getBoundingClientRect().left - track.getBoundingClientRect().left;
    track.scrollTo({
      left,
      behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'instant' : 'smooth',
    });
  }
  controls.hidden = false;
  controls
    .querySelectorAll('button')
    .forEach((button) => button.addEventListener('click', () => move(Number(button.dataset.step))));
  track.addEventListener(
    'scroll',
    () => {
      if (!queued) {
        queued = true;
        requestAnimationFrame(paint);
      }
    },
    { passive: true },
  );
  track.addEventListener('keydown', (event) => {
    if (event.target !== track || !['ArrowLeft', 'ArrowRight'].includes(event.key)) return;
    event.preventDefault();
    move(event.key === 'ArrowLeft' ? -1 : 1);
  });
  paint();
}
const hint = document.querySelector('.demo-assist-toggle');
const panel = document.querySelector('#demo-faq');
if (hint && panel) {
  function setFAQ(isOpen) {
    hint.setAttribute('aria-expanded', String(isOpen));
    panel.hidden = !isOpen;
  }
  hint.addEventListener('click', () => setFAQ(panel.hidden));
  document.addEventListener('keydown', (event) => {
    if (
      !event.defaultPrevented &&
      event.key === 'Escape' &&
      !panel.hidden &&
      !document.querySelector('dialog[open]')
    ) {
      setFAQ(false);
      hint.focus();
    }
  });
}
