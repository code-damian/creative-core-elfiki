const motion = matchMedia('(prefers-reduced-motion: reduce)');
const stage = document.querySelector('.film-stage');
let waiting = false;
function updateStage() {
  waiting = false;
  if (!stage || motion.matches) return;
  const r = stage.getBoundingClientRect();
  if (r.bottom < 0 || r.top > innerHeight) return;
  const progress = Math.max(
    -1,
    Math.min(1, (innerHeight * 0.53 - (r.top + r.height * 0.5)) / (innerHeight * 0.53)),
  );
  stage.style.setProperty('--shot-y', (progress * 18).toFixed(1) + 'px');
  stage.style.setProperty('--shot-tilt', (progress * 7).toFixed(1) + 'deg');
  stage.style.setProperty('--shot-scale', (1 + Math.abs(progress) * 0.017).toFixed(3));
}
function queue() {
  if (!waiting && !motion.matches) {
    waiting = true;
    requestAnimationFrame(updateStage);
  }
}
if (stage) {
  addEventListener('scroll', queue, { passive: true });
  addEventListener('resize', queue, { passive: true });
  motion.addEventListener('change', queue);
  queue();
}
if ('IntersectionObserver' in window) {
  const reveals = new IntersectionObserver(
    (entries) => {
      for (const entry of entries)
        if (entry.isIntersecting) {
          if (!motion.matches) entry.target.classList.add('film-visible');
          reveals.unobserve(entry.target);
        }
    },
    { threshold: 0.18 },
  );
  document.querySelectorAll('.film-scene,.feature-grid,.demo-showcase').forEach((el) => {
    el.classList.add('film-reveal');
    reveals.observe(el);
  });
  const track = document.querySelector('.demo-track');
  if (track) {
    const cuts = new IntersectionObserver(
      (entries) => {
        for (const entry of entries) {
          if (!entry.isIntersecting) entry.target.classList.remove('film-cut');
          else if (!motion.matches) entry.target.classList.add('film-cut');
        }
      },
      { root: track, threshold: 0.8 },
    );
    track.querySelectorAll('figure').forEach((slide) => cuts.observe(slide));
  }
}
