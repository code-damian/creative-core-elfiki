(() => {
  const page = document.querySelector('.space-page');
  const stops = [...document.querySelectorAll('[data-track]')];
  const gates = [...document.querySelectorAll('.space-gate')];
  const controls = document.querySelector('.space-controls');
  const motionButton = document.querySelector('[data-motion]');
  const soundButton = document.querySelector('[data-sound]');
  const hud = document.querySelector('.space-hud');
  const name = document.querySelector('[data-scene]');
  const systemMotion = matchMedia('(prefers-reduced-motion: reduce)');
  const Audio = globalThis.AudioContext || globalThis.webkitAudioContext;
  let still = systemMotion.matches;
  let motionChosen = false;
  let audio;
  let sound = false;
  let active;
  let frame = 0;
  let lastCue = -Infinity;
  const clamp = (x, a, b) => Math.min(b, Math.max(a, x));

  function cue(index) {
    if (!sound || audio?.state !== 'running' || audio.currentTime - lastCue < .19) return;
    const start = audio.currentTime;
    lastCue = start;
    const osc = audio.createOscillator();
    const vol = audio.createGain();
    osc.type = 'sine';
    osc.frequency.value = 196 * 2 ** (index / 12);
    vol.gain.setValueAtTime(.0001, start);
    vol.gain.exponentialRampToValueAtTime(.05, start + .06);
    vol.gain.exponentialRampToValueAtTime(.0001, start + .33);
    osc.connect(vol).connect(audio.destination);
    osc.start(start);
    osc.stop(start + .35);
    osc.addEventListener('ended', () => { osc.disconnect(); vol.disconnect(); }, { once: true });
  }
  function draw() {
    frame = 0;
    const guide = innerHeight * .56;
    const centers = stops.map(section => {
      const r = section.getBoundingClientRect();
      return r.top + r.height * .5;
    });
    let cursor = 0;
    for (let i = 0; i < centers.length - 1; i++) cursor += clamp((guide - centers[i]) / Math.max(1, centers[i + 1] - centers[i]), 0, 1);
    const progress = cursor / (stops.length - 1);
    page.style.setProperty('--scene-progress', progress.toFixed(3));
    if (!still) {
      page.style.setProperty('--view-scale', (1 + progress * 1.48).toFixed(3));
      page.style.setProperty('--view-brightness', (1 - progress * .23).toFixed(3));
      gates.forEach((gate, i) => {
        const z = -200 - i * 255 + progress * 2040;
        const alpha = clamp((z + 1100) / 550, 0, 1) * clamp((225 - z) / 270, 0, 1) * .68;
        gate.style.transform = `translateZ(${z.toFixed(1)}px)`;
        gate.style.opacity = alpha.toFixed(3);
      });
    }
    const next = Math.round(cursor);
    if (next !== active) {
      name.textContent = stops[next].dataset.track;
      if (active !== undefined) cue(next);
      active = next;
    }
  }
  function schedule() {
    if (!frame) frame = requestAnimationFrame(draw);
  }
  function applyMotion() {
    page.dataset.still = String(still);
    motionButton.setAttribute('aria-pressed', String(still));
    if (still) page.style.setProperty('--view-brightness', '1');
    schedule();
  }
  motionButton.addEventListener('click', () => {
    motionChosen = true;
    still = !still;
    applyMotion();
  });
  systemMotion.addEventListener('change', () => {
    if (!motionChosen) { still = systemMotion.matches; applyMotion(); }
  });
  if (!Audio) soundButton.hidden = true;
  soundButton.addEventListener('click', async () => {
    if (sound) {
      sound = false;
      soundButton.setAttribute('aria-pressed', 'false');
      await audio.suspend().catch(() => {});
      return;
    }
    try {
      audio ??= new Audio();
      await audio.resume();
      sound = audio.state === 'running';
      soundButton.setAttribute('aria-pressed', String(sound));
      if (sound) cue(active ?? 0);
    } catch { soundButton.setAttribute('aria-pressed', 'false'); }
  });
  addEventListener('scroll', schedule, { passive: true });
  addEventListener('resize', schedule, { passive: true });
  controls.hidden = false;
  hud.hidden = false;
  applyMotion();
})();
