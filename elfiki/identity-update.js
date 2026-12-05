const credit = document.querySelector('body.home .opening-credit');
const counter = credit?.querySelector('.opening-credit-timer');
const close = credit?.querySelector('.opening-credit-close');

if (credit && counter && close) {
  function showCredit() {
    const expires = performance.now() + 10_000;
    let tick;

    function dismiss() {
      window.clearTimeout(tick);
      const hadFocus = document.activeElement === close;
      credit.hidden = true;
      if (hadFocus) document.querySelector('.bar .brand')?.focus({ preventScroll: true });
    }

    function update() {
      const remaining = expires - performance.now();
      if (remaining <= 0) {
        dismiss();
        return;
      }

      const seconds = Math.ceil(remaining / 1000);
      counter.textContent = seconds + ' s';
      tick = window.setTimeout(update, Math.max(1, remaining - (seconds - 1) * 1000));
    }

    credit.hidden = false;
    close.addEventListener('click', dismiss, { once: true });
    close.addEventListener('keydown', (event) => {
      if (event.key === 'Escape') dismiss();
    });
    update();
  }

  if (document.visibilityState === 'visible') {
    showCredit();
  } else {
    document.addEventListener('visibilitychange', function onVisible() {
      if (document.visibilityState !== 'visible') return;
      document.removeEventListener('visibilitychange', onVisible);
      showCredit();
    });
  }
}

const selected = new URLSearchParams(location.search).get('placowka');
if (['integracja', 'punkt', 'centrum'].includes(selected)) {
  const filter = document.querySelector('[data-filter="' + selected + '"]');
  if (filter) filter.click();
}
