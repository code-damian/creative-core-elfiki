const button = document.querySelector('.author-open'),
  author = document.querySelector('#autor-strony');
if (button && author) {
  button.addEventListener('click', () => author.showModal());
  author.addEventListener('click', (e) => {
    if (e.target === author) author.close();
  });
  author.addEventListener('close', () => button.focus({ preventScroll: true }));
}
const selected = new URLSearchParams(location.search).get('placowka');
if (['integracja', 'punkt', 'centrum'].includes(selected)) {
  const filter = document.querySelector('[data-filter="' + selected + '"]');
  if (filter) filter.click();
}
