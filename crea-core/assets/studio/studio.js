(() => {
  const menu = document.getElementById('menu');
  const opener = document.querySelector('[aria-controls="menu"]');
  const closer = document.querySelector('[data-close-menu]');
  opener.addEventListener('click', () => {
    if (!menu.open) {
      menu.showModal();
      opener.setAttribute('aria-expanded', 'true');
    }
  });
  closer.addEventListener('click', () => menu.close());
  menu.addEventListener('close', () => {
    opener.setAttribute('aria-expanded', 'false');
    opener.focus({ preventScroll: true });
  });
  menu.querySelectorAll('a[href^="#"]').forEach(link => link.addEventListener('click', () => menu.close()));
  const form = document.querySelector('[data-brief]');
  const mail = document.querySelector('[data-mail]');
  function updateBrief() {
    const data = new FormData(form);
    const text = 'Dzień dobry,\n\nRodzaj projektu: ' + data.get('rodzaj') + '\nCel: ' + data.get('potrzeby').trim();
    mail.href = 'mailto:info@creacore.pl?subject=' + encodeURIComponent('Zapytanie projektowe · CREA CORE') + '&body=' + encodeURIComponent(text);
  }
  form.addEventListener('input', updateBrief);
  form.addEventListener('submit', event => event.preventDefault());
  updateBrief();
  if ('IntersectionObserver' in window && !matchMedia('(prefers-reduced-motion: reduce)').matches) {
    const observer = new IntersectionObserver(items => {
      for (const {isIntersecting,target} of items) {
        if (isIntersecting) { target.classList.add('seen'); observer.unobserve(target); }
      }
    }, {threshold:.16});
    document.querySelectorAll('[data-reveal]').forEach(node => observer.observe(node));
  }
})();
