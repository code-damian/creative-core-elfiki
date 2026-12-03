'use strict';
const GROUPS = [
  {
    id: 'integracja',
    short: 'Przedszkole i żłobek',
    title: 'Przedszkole i żłobek integracyjny',
    theme: 'mint',
    address: 'ul. Przykładowa 8, 00-001 Miasto',
    date: '18.01.2027',
    note: 'Spotkanie adaptacyjne',
    description: 'Opieka i nauka przez zabawę. Organizacja dnia z udziałem opiekunów.',
    photo: 'Sala z kącikiem czytelniczym',
    fields: [
      ['Termin rozpoczęcia', 'Data', true],
      ['Oddział', 'Wybór: żłobek / przedszkole', true],
      ['Wiadomość organizacyjna', 'Dłuższy tekst', false],
    ],
  },
  {
    id: 'punkt',
    short: 'Punkt terapeutyczny',
    title: 'Terapeutyczny Punkt Przedszkolny',
    theme: 'honey',
    address: 'ul. Przykładowa 14, 00-001 Miasto',
    date: '25.01.2027',
    note: 'Spotkanie organizacyjne',
    description: 'Plan dnia, zasady pierwszej wizyty i informacje dla opiekunów.',
    photo: 'Kącik wspólnych zajęć',
    fields: [
      ['Termin konsultacji', 'Data', true],
      ['Preferowana pora', 'Wybór: rano / po południu', false],
      ['Informacje organizacyjne', 'Dłuższy tekst', false],
    ],
  },
  {
    id: 'elfi',
    short: 'Centrum Elfi',
    title: 'Centrum Terapii i Diagnozy Elfi',
    theme: 'lilac',
    address: 'ul. Przykładowa 20, 00-001 Miasto',
    date: '01.02.2027',
    note: 'Konsultacje wstępne',
    description: 'Zakres konsultacji i praktyczne wskazówki przed pierwszą wizytą.',
    photo: 'Pokój konsultacyjny',
    fields: [
      ['Rodzaj konsultacji', 'Wybór: wstępna / organizacyjna', true],
      ['Preferowana data', 'Data', true],
      ['Preferowana pora', 'Wybór: rano / po południu', false],
    ],
  },
];
const APPLICATIONS = [
  {
    id: 'DEMO-104',
    group: 'integracja',
    contact: 'Opiekun A',
    status: 'Nowe',
    date: '04.01.2027',
    summary: 'Prośba o termin adaptacji',
    facts: [
      ['Termin rozpoczęcia', '18.01.2027'],
      ['Oddział', 'Przedszkole'],
      ['Wiadomość organizacyjna', 'Proszę o informację o przebiegu pierwszego spotkania.'],
    ],
  },
  {
    id: 'DEMO-103',
    group: 'punkt',
    contact: 'Opiekun B',
    status: 'W trakcie',
    date: '04.01.2027',
    summary: 'Ustalenie pory spotkania',
    facts: [
      ['Termin konsultacji', '25.01.2027'],
      ['Preferowana pora', 'Rano'],
    ],
  },
  {
    id: 'DEMO-102',
    group: 'elfi',
    contact: 'Opiekun C',
    status: 'Zaakceptowane',
    date: '03.01.2027',
    summary: 'Spotkanie organizacyjne',
    facts: [
      ['Rodzaj konsultacji', 'Organizacyjna'],
      ['Preferowana data', '01.02.2027'],
    ],
  },
  {
    id: 'DEMO-101',
    group: 'integracja',
    contact: 'Opiekun D',
    status: 'Do uzupełnienia',
    date: '02.01.2027',
    summary: 'Potwierdzenie oddziału',
    facts: [['Termin rozpoczęcia', '20.01.2027']],
  },
];
const CONVERSATIONS = [
  {
    app: 'DEMO-104',
    messages: [
      ['Opiekun A', '04.01.2027, 10:15', 'Dzień dobry, jak długo trwa pierwsze spotkanie adaptacyjne?'],
      [
        'Administracja',
        '04.01.2027, 12:20',
        'Prosimy zarezerwować około 30 minut. Szczegóły omówimy na miejscu.',
      ],
    ],
  },
  { app: 'DEMO-103', messages: [['Opiekun B', '04.01.2027, 09:00', 'Czy można zaplanować spotkanie rano?']] },
  {
    app: 'DEMO-102',
    messages: [['Administracja', '03.01.2027, 15:10', 'Potwierdzamy demonstracyjny termin konsultacji.']],
  },
];
const HISTORY = [
  {
    time: '04.01.2027, 12:20',
    type: 'Kontakt',
    group: 'integracja',
    text: 'Wyświetlono przykładową odpowiedź w wątku DEMO-104.',
  },
  {
    time: '04.01.2027, 11:10',
    type: 'Formularz',
    group: 'elfi',
    text: 'Dodano pole preferowanej pory konsultacji.',
  },
  {
    time: '03.01.2027, 15:10',
    type: 'Zgłoszenie',
    group: 'elfi',
    text: 'Zmieniono status DEMO-102 na Zaakceptowane.',
  },
  {
    time: '03.01.2027, 09:40',
    type: 'Treść',
    group: 'punkt',
    text: 'Zaktualizowano termin spotkania organizacyjnego.',
  },
];
const TITLES = {
  przeglad: 'Centrum zarządzania',
  grupy: 'Przestrzenie Elfików',
  tresci: 'Treści, terminy i zdjęcia',
  formularze: 'Schematy formularzy',
  zgloszenia: 'Kolejka zgłoszeń',
  opiekunowie: 'Opiekunowie i kontakt',
  historia: 'Historia operacji',
  dostep: 'Dostęp i role',
};
const DESCS = {
  przeglad: 'Zobacz, jak łączą się treści grup, formularze i korespondencja w jednym panelu.',
  grupy: 'Trzy przestrzenie, a każda z własnymi informacjami i formularzem.',
  tresci: 'Podgląd tego, co docelowo można edytować. Grafiki są ilustracjami demonstracyjnymi.',
  formularze: 'Każda grupa może mieć inny zestaw pól i reguły wymagania odpowiedzi.',
  zgloszenia: 'Przefiltruj zgłoszenia i otwórz szczegóły jednego z nich.',
  opiekunowie:
    'Przykładowe wątki organizacyjne powiązane ze zgłoszeniami. Nie ma możliwości wysłania wiadomości.',
  historia: 'Przykład rejestru zmian. To fikcyjna oś czasu, a nie dziennik tego podglądu.',
  dostep: 'Zakres ról opisuje projekt docelowej aplikacji. Podgląd nie obsługuje kont ani uwierzytelniania.',
};
const groupById = (id) => GROUPS.find((g) => g.id === id);
const esc = (s) =>
  String(s ?? '').replace(
    /[&<>"']/g,
    (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c],
  );
const norm = (s) =>
  String(s ?? '')
    .toLocaleLowerCase('pl-PL')
    .normalize('NFD')
    .replace(/\p{M}/gu, '')
    .replace(/ł/g, 'l');
function applicationFilter(items, group, status, query) {
  const kw = norm(query).trim();
  return items.filter(
    (a) =>
      (!group || a.group === group) &&
      (!status || a.status === status) &&
      (!kw || norm([a.id, a.contact, a.summary, groupById(a.group)?.short].join(' ')).includes(kw)),
  );
}
const action = (label, destination) =>
  '<a class="action" href="#' + esc(destination) + '">' + esc(label) + '</a>';
const tag = (text, tone = '') => '<span class="tag ' + esc(tone) + '">' + esc(text) + '</span>';
const section = (title, body) => '<section class="section"><h2>' + esc(title) + '</h2>' + body + '</section>';
const details = (rows) =>
  '<dl>' + rows.map(([k, v]) => '<dt>' + esc(k) + '</dt><dd>' + esc(v) + '</dd>').join('') + '</dl>';
const groupOptions = (active, all = false) =>
  (all ? '<option value="">Wszystkie grupy</option>' : '') +
  GROUPS.map(
    (g) =>
      '<option value="' +
      g.id +
      '"' +
      (active === g.id ? ' selected' : '') +
      '>' +
      esc(g.short) +
      '</option>',
  ).join('');
const groupSelect = (active, all = false) =>
  '<label>Grupa<select id="group-filter">' + groupOptions(active, all) + '</select></label>';
const heading = (sectionId, title = TITLES[sectionId], sub = DESCS[sectionId]) =>
  '<div class="hero"><p class="kicker">ELFIKI • ADMINISTRACJA</p><h1 tabindex="-1">' +
  esc(title) +
  '</h1><p>' +
  esc(sub) +
  '</p></div>';

function groupCards() {
  return (
    '<div class="cards">' +
    GROUPS.map(
      (g) =>
        '<article class="card ' +
        g.theme +
        '">' +
        tag(g.short, g.theme) +
        '<h3>' +
        esc(g.title) +
        '</h3><p>' +
        esc(g.description) +
        '</p><div class="actions">' +
        action('Treść i zdjęcia', 'tresci/' + g.id) +
        action('Formularz', 'formularze/' + g.id) +
        '</div></article>',
    ).join('') +
    '</div>'
  );
}
function queue(items) {
  return items.length
    ? '<ul class="list">' +
        items
          .map(
            (a) =>
              '<li class="row"><div><strong>' +
              esc(a.id) +
              ' · ' +
              esc(a.summary) +
              '</strong><small>' +
              esc(groupById(a.group).short) +
              ' · ' +
              esc(a.contact) +
              ' · ' +
              esc(a.date) +
              '</small></div><div class="actions">' +
              tag(
                a.status,
                a.status === 'Zaakceptowane' ? 'mint' : a.status === 'Do uzupełnienia' ? 'honey' : '',
              ) +
              action('Szczegóły ' + a.id, 'zgloszenia/' + a.id) +
              '</div></li>',
          )
          .join('') +
        '</ul>'
    : '<p class="hint">Nie znaleziono zgłoszeń odpowiadających filtrom.</p>';
}
function illustration(g) {
  const colors = {
    mint: ['#e1f4e7', '#87bd9c', '#fae5dc'],
    honey: ['#fff0d6', '#dba875', '#e7efcf'],
    lilac: ['#f3e8fb', '#bb9bd4', '#dbf0e2'],
  }[g.theme];
  return (
    '<figure class="art"><svg viewBox="0 0 640 320" role="img" aria-label="Ilustracyjny kadr wnętrza, bez osób"><rect width="640" height="320" rx="22" fill="' +
    colors[0] +
    '"/><path fill="' +
    colors[1] +
    '" d="M75 227V97a58 58 0 0 1 116 0v130Zm152 0V123a54 54 0 0 1 108 0v104Z"/><circle fill="' +
    colors[2] +
    '" cx="481" cy="111" r="63"/><path fill="#fffdf8" d="M372 249c45-87 119-87 175 0z"/><path d="M61 253h522M435 111h92M481 66v90" stroke="#fffdf8" stroke-width="6" stroke-linecap="round"/><circle cx="566" cy="66" r="10" fill="#fffdf8"/></svg><figcaption>' +
    esc(g.photo) +
    ' · ilustracja demonstracyjna</figcaption></figure>'
  );
}
function oneGroup(g, mode) {
  if (mode === 'tresci') {
    return (
      '<div class="split"><article class="card ' +
      g.theme +
      '"><h2>Treść strony grupy</h2>' +
      details([
        ['Nazwa', g.title],
        ['Opis', g.description],
        ['Adres przykładowy', g.address],
        ['Termin', g.date],
        ['Komunikat', g.note],
      ]) +
      '</article><article class="card"><h2>Media i podpis</h2>' +
      illustration(g) +
      '</article></div>'
    );
  }
  return (
    '<div class="split"><article class="card ' +
    g.theme +
    '"><h2>Ustawienia formularza</h2>' +
    details([
      ['Przestrzeń', g.title],
      ['Układ', 'Kolejność poniższych pól jest przykładowa.'],
      ['Wymagalność', 'Pola obowiązkowe oznaczono odznaką.'],
    ]) +
    '</article><article class="card"><h2>Pola i reguły</h2><ol class="lines">' +
    g.fields
      .map(
        ([label, kind, required], i) =>
          '<li><div class="row"><strong>' +
          String(i + 1).padStart(2, '0') +
          ' · ' +
          esc(label) +
          '</strong>' +
          tag(required ? 'Wymagane' : 'Opcjonalne', required ? 'honey' : 'mint') +
          '</div><small>' +
          esc(kind) +
          '</small></li>',
      )
      .join('') +
    '</ol></article></div>'
  );
}
function detailView(a) {
  return (
    heading('zgloszenia', a.id + ' · ' + a.summary, 'Podgląd szczegółów fikcyjnego zgłoszenia.') +
    section(
      'Dane zgłoszenia',
      '<div class="actions">' +
        action('Wróć do kolejki', 'zgloszenia') +
        action('Opiekunowie i kontakt', 'opiekunowie') +
        '</div><div class="split"><article class="card"><h3>Metryka</h3>' +
        tag(a.status, 'mint') +
        details([
          ['Grupa', groupById(a.group).title],
          ['Utworzono', a.date],
          ['Konto demonstracyjne', a.contact],
        ]) +
        '</article><article class="card"><h3>Przesłane odpowiedzi</h3>' +
        details(a.facts) +
        '</article></div>',
    )
  );
}
function overview() {
  return (
    heading('przeglad') +
    '<div class="summary"><article class="card mint"><strong>' +
    GROUPS.length +
    '</strong> przestrzenie</article><article class="card lilac"><strong>' +
    APPLICATIONS.length +
    '</strong> przykładowe zgłoszenia</article><article class="card honey"><strong>' +
    CONVERSATIONS.length +
    '</strong> przykładowe wątki</article></div>' +
    section('Przestrzenie placówki', groupCards()) +
    section('Ostatnie zgłoszenia', '<article class="card">' + queue(APPLICATIONS.slice(0, 2)) + '</article>')
  );
}
function connections() {
  return (
    heading('opiekunowie') +
    section(
      'Wątki demonstracyjne',
      '<div class="cards">' +
        CONVERSATIONS.map((t) => {
          const a = APPLICATIONS.find((x) => x.id === t.app);
          return (
            '<article class="card">' +
            tag(groupById(a.group).short, groupById(a.group).theme) +
            '<h3>' +
            esc(a.contact) +
            '</h3><ul class="lines">' +
            t.messages
              .map(
                ([role, time, text]) =>
                  '<li><strong>' +
                  esc(role) +
                  '</strong><small>' +
                  esc(time) +
                  '</small><p>' +
                  esc(text) +
                  '</p></li>',
              )
              .join('') +
            '</ul>' +
            action('Podgląd ' + a.id, 'zgloszenia/' + a.id) +
            '</article>'
          );
        }).join('') +
        '</div>',
    )
  );
}
function audit() {
  return (
    heading('historia') +
    section(
      'Oś czasu',
      '<article class="card"><ul class="list">' +
        HISTORY.map(
          (h) =>
            '<li><div class="row"><strong>' +
            esc(h.text) +
            '</strong>' +
            tag(h.type, groupById(h.group).theme) +
            '</div><small>' +
            esc(h.time) +
            ' · ' +
            esc(groupById(h.group).short) +
            '</small></li>',
        ).join('') +
        '</ul></article>',
    )
  );
}
function roles() {
  return (
    heading('dostep') +
    section(
      'Projektowana widoczność',
      '<div class="cards"><article class="card lilac">' +
        tag('Administrator') +
        '<h3>Obsługuje placówkę</h3><p>Treści grup, ustawienia formularzy, kolejka zgłoszeń i historia zmian.</p></article><article class="card mint">' +
        tag('Opiekun', 'mint') +
        '<h3>Widok rodzinny</h3><p>Informacje organizacyjne oraz własne zgłoszenia i rozmowy.</p><a class="action" href="/elfiki/panel-opiekuna/">Zobacz panel opiekuna</a></article><article class="card honey">' +
        tag('Gość', 'honey') +
        '<h3>Tylko podgląd</h3><p>Fikcyjne dane, bez logowania, uprawnień, importu, zapisywania i wysyłania.</p></article></div>',
    )
  );
}
const readRoute = (hash) => {
  const [a, b] = String(hash || '')
    .replace(/^#/, '')
    .split('/');
  return [Object.hasOwn(TITLES, a) ? a : 'przeglad', b || ''];
};
function renderView(moveFocus = false) {
  const [page, sub] = readRoute(location.hash);
  let html = '';
  const g = groupById(sub) || GROUPS[0];
  switch (page) {
    case 'grupy':
      html = heading(page) + section('Grupy i ich podglądy', groupCards());
      break;
    case 'tresci':
    case 'formularze':
      html =
        heading(page) + '<div class="section filters">' + groupSelect(g.id) + '</div>' + oneGroup(g, page);
      break;
    case 'zgloszenia': {
      const a = APPLICATIONS.find((x) => x.id === sub);
      html = a
        ? detailView(a)
        : heading(page) +
          section(
            'Lista zgłoszeń',
            '<article class="card"><div class="filters">' +
              groupSelect('', true) +
              '<label>Status<select id="status-filter"><option value="">Wszystkie statusy</option>' +
              [...new Set(APPLICATIONS.map((a) => a.status))]
                .map((s) => '<option>' + esc(s) + '</option>')
                .join('') +
              '</select></label><label>Szukaj<input id="search-filter" type="search" placeholder="Numer lub fraza"></label></div><p class="hint" id="results-count" aria-live="polite"></p><div id="queue-results">' +
              queue(APPLICATIONS) +
              '</div></article>',
          );
      break;
    }
    case 'opiekunowie':
      html = connections();
      break;
    case 'historia':
      html = audit();
      break;
    case 'dostep':
      html = roles();
      break;
    default:
      html = overview();
  }
  const view = document.getElementById('view');
  view.innerHTML = '<div class="animated">' + html + '</div>';
  document.title = (TITLES[page] || TITLES.przeglad) + ' · Panel administratora Elfiki';
  document.querySelectorAll('.rail nav a').forEach((a) => {
    if (a.hash === '#' + page) a.setAttribute('aria-current', 'page');
    else a.removeAttribute('aria-current');
  });
  const group = document.getElementById('group-filter'),
    status = document.getElementById('status-filter'),
    search = document.getElementById('search-filter');
  if (group && (page === 'tresci' || page === 'formularze'))
    group.addEventListener('change', () => {
      location.hash = page + '/' + group.value;
    });
  if (group && status && search) {
    const refresh = () => {
      const rows = applicationFilter(APPLICATIONS, group.value, status.value, search.value);
      document.getElementById('results-count').textContent = 'Liczba wyników: ' + rows.length;
      document.getElementById('queue-results').innerHTML = queue(rows);
    };
    group.addEventListener('change', refresh);
    status.addEventListener('change', refresh);
    search.addEventListener('input', refresh);
    refresh();
  }
  if (moveFocus) view.querySelector('h1')?.focus({ preventScroll: true });
}
if (typeof module !== 'undefined') module.exports = { applicationFilter, APPLICATIONS, GROUPS, readRoute };
if (typeof document !== 'undefined') {
  renderView();
  addEventListener('hashchange', () => renderView(true));
}
