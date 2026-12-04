const credit = document.querySelector('body.home .opening-credit');
if (credit) {
  function showCredit() {
    credit.hidden = false;
    window.setTimeout(() => { credit.hidden = true; }, 4000);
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
