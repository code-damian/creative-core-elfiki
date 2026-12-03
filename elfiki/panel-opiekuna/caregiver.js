'use strict';

const $ = (id) => document.getElementById(id);
const reg = $('register'),
  login = $('login');
const regField = (name) => reg.elements.namedItem(name);
const sessionKey = 'elfiki.caregiver-demo.session.v1';
const accountsKey = 'elfiki.caregiver-demo.accounts.v1';
const suffix = '@example.test';
const aliases = Object.freeze({
  'opiekun-sowa': 'Opiekun Sowa',
  'opiekun-lis': 'Opiekun Lis',
  'opiekun-jez': 'Opiekun Jeż',
  'opiekun-wydra': 'Opiekun Wydra',
});
const roles = Object.freeze({
  rodzic: 'Rodzic',
  opiekun: 'Opiekun prawny',
  upowazniony: 'Opiekun upoważniony',
});
const places = Object.freeze({
  integracja: {
    label: 'Przedszkole i żłobek integracyjny',
    groups: ['Słoneczka', 'Listki'],
    notice: 'Na próbnych zajęciach plastycznych grupa stworzy wspólny kolaż.',
    request: 'Zgłoszenie do grupy przedszkolnej',
    status: 'Weryfikacja dokumentów',
  },
  punkt: {
    label: 'Punkt terapeutyczny',
    groups: ['Iskierki', 'Kropelki'],
    notice: 'Przykładowe spotkanie adaptacyjne obejmuje poznanie sali i planu zajęć.',
    request: 'Zgłoszenie na spotkanie adaptacyjne',
    status: 'Oczekuje na kontakt',
  },
  centrum: {
    label: 'Centrum Elfi',
    groups: ['Gwiazdeczki', 'Obłoczki'],
    notice: 'Na pokazowym spotkaniu zespół omawia przebieg pierwszej konsultacji.',
    request: 'Zapytanie o konsultację',
    status: 'Termin przykładowy',
  },
});
const sample = {
  alias: 'opiekun-sowa',
  relation: 'rodzic',
  site: 'integracja',
  group: 'Słoneczka',
  view: 'standard',
};
const steps = [...reg.querySelectorAll('[data-step]')];
const progress = [...document.querySelectorAll('.steps li')];
let index = 0,
  challenge = null,
  busy = false;

function own(object, key) {
  return Object.prototype.hasOwnProperty.call(object, key);
}
function accounts() {
  const value = JSON.parse(localStorage.getItem(accountsKey) || '{}');
  if (!value || Array.isArray(value) || typeof value !== 'object') throw new Error('Zły format danych');
  return value;
}
function session(profile) {
  sessionStorage.setItem(sessionKey, JSON.stringify(profile));
}
function validProfile(p) {
  return (
    p &&
    own(aliases, p.alias) &&
    own(roles, p.relation) &&
    own(places, p.site) &&
    places[p.site].groups.includes(p.group) &&
    ['standard', 'kontrast'].includes(p.view)
  );
}
function report(id, message) {
  const n = $(id);
  n.textContent = message;
  if (n.hasAttribute('hidden') || id === 'status') n.hidden = !message;
}
function fieldError(form, prefix, name, message = '') {
  const f = form.elements.namedItem(name);
  if (message) f.setAttribute('aria-invalid', 'true');
  else f.removeAttribute('aria-invalid');
  $(prefix + '-' + name + '-error').textContent = message;
  return !!message;
}
function clearErrors(form, prefix) {
  for (const f of form.elements)
    if (f.name && $(prefix + '-' + f.name + '-error')) fieldError(form, prefix, f.name);
}
function updateDerived() {
  const a = regField('alias').value;
  $('derived-email').textContent = own(aliases, a)
    ? 'Próbny adres do logowania: ' + a + suffix
    : 'Adres do logowania zostanie wybrany na podstawie pseudonimu.';
}
function updateGroups() {
  const site = regField('site').value,
    group = regField('group');
  const list = own(places, site) ? places[site].groups : [];
  group.replaceChildren(
    new Option(list.length ? 'Wybierz grupę' : 'Najpierw wybierz placówkę', ''),
    ...list.map((g) => new Option(g, g)),
  );
  group.disabled = !list.length;
}
function profile() {
  return Object.fromEntries(
    ['alias', 'relation', 'site', 'group', 'view'].map((n) => [n, regField(n).value]),
  );
}
function review() {
  const p = profile();
  const values = [
    ['Pseudonim', aliases[p.alias]],
    ['Adres próbny', p.alias + suffix],
    ['Rola', roles[p.relation]],
    ['Placówka', places[p.site]?.label],
    ['Grupa', p.group],
    ['Komunikaty', p.view === 'kontrast' ? 'Podwyższony kontrast' : 'Standardowe'],
  ];
  $('review').replaceChildren(
    ...values.flatMap(([label, value]) => {
      const term = document.createElement('dt'),
        data = document.createElement('dd');
      term.textContent = label;
      data.textContent = value || '—';
      return [term, data];
    }),
  );
  challenge = String(crypto.getRandomValues(new Uint32Array(1))[0] % 1000000).padStart(6, '0');
  $('verify-code').textContent = challenge;
  regField('verify').value = '';
  regField('confirmLocal').checked = false;
}
function showStep(n, focus = true) {
  index = n;
  for (let i = 0; i < steps.length; i++) {
    steps[i].hidden = i !== n;
    progress[i].classList.toggle('complete', i < n);
    if (i === n) progress[i].setAttribute('aria-current', 'step');
    else progress[i].removeAttribute('aria-current');
  }
  $('previous').hidden = n === 0;
  $('next').textContent = n === 3 ? 'Utwórz konto próbne' : 'Dalej';
  if (n === 3) review();
  if (focus) steps[n].querySelector('h2').focus();
}
function resetRegister() {
  reg.reset();
  clearErrors(reg, 'reg');
  updateGroups();
  updateDerived();
  challenge = null;
  showStep(0, false);
}
function view(mode, message = '', focus = true) {
  $('auth').hidden = false;
  $('dashboard').hidden = true;
  document.body.classList.remove('contrast');
  const logging = mode === 'login';
  $('sign-up').hidden = logging;
  $('sign-in').hidden = !logging;
  $('choose-register').setAttribute('aria-pressed', String(!logging));
  $('choose-login').setAttribute('aria-pressed', String(logging));
  $('choose-register').classList.toggle('subtle', logging);
  $('choose-login').classList.toggle('subtle', !logging);
  if (logging) {
    clearErrors(login, 'login');
    report('login-error', '');
  }
  report('status', message);
  if (focus) (logging ? $('sign-in').querySelector('h2') : steps[index].querySelector('h2')).focus();
}
function dashboard(p) {
  const group = places[p.site];
  $('auth').hidden = true;
  $('dashboard').hidden = false;
  document.body.classList.toggle('contrast', p.view === 'kontrast');
  $('dashboard-profile').textContent =
    aliases[p.alias] + ' · ' + roles[p.relation] + ' · ' + group.label + ' / ' + p.group;
  $('news-title').textContent = 'Co słychać w grupie ' + p.group + '?';
  $('news-content').textContent = group.notice;
  $('request-title').textContent = group.request;
  $('request-content').textContent =
    'Przykładowe zgłoszenie ELF-DEMO-014. Nie zostało przesłane do placówki.';
  $('request-status').textContent = group.status;
  $('dashboard-title').focus();
}
function passwordOk(p) {
  return (
    p.length >= 8 &&
    p.length <= 128 &&
    /\p{Lu}/u.test(p) &&
    /\p{Ll}/u.test(p) &&
    /[0-9]/.test(p) &&
    /[\p{P}\p{S}]/u.test(p)
  );
}
async function derive(password, salt) {
  const raw = await crypto.subtle.importKey('raw', new TextEncoder().encode(password), 'PBKDF2', false, [
    'deriveBits',
  ]);
  const bytes = new Uint8Array(salt.match(/../g).map((a) => parseInt(a, 16)));
  const out = await crypto.subtle.deriveBits(
    { name: 'PBKDF2', salt: bytes, iterations: 600000, hash: 'SHA-256' },
    raw,
    256,
  );
  return toHex(new Uint8Array(out));
}
const toHex = (a) => [...a].map((b) => b.toString(16).padStart(2, '0')).join('');

reg.addEventListener('change', (e) => {
  const n = e.target.name;
  if (n && $('reg-' + n + '-error')) fieldError(reg, 'reg', n);
  if (n === 'alias') updateDerived();
  if (n === 'site') updateGroups();
});
for (const f of [reg, login])
  f.addEventListener('input', (e) => {
    const prefix = f === reg ? 'reg' : 'login',
      n = e.target.name;
    if (n && $(prefix + '-' + n + '-error')) fieldError(f, prefix, n);
  });
$('previous').addEventListener('click', () => {
  if (!busy && index > 0) showStep(index - 1);
});
$('choose-register').addEventListener('click', () => {
  if (!busy) view('register');
});
$('choose-login').addEventListener('click', () => {
  if (!busy) {
    resetRegister();
    view('login');
  }
});
$('try-demo').addEventListener('click', () => {
  if (busy) return;
  try {
    session(sample);
    resetRegister();
    login.reset();
    dashboard(sample);
  } catch {
    report('startup-error', 'Przeglądarka zablokowała lokalne dane demo.');
  }
});
$('logout').addEventListener('click', () => {
  sessionStorage.removeItem(sessionKey);
  login.reset();
  resetRegister();
  view('login', 'Wylogowano z konta próbnego.');
});
let resetArmed = false;
$('reset-local').addEventListener('click', () => {
  if (busy) return;
  if (!resetArmed) {
    resetArmed = true;
    $('reset-local').textContent = 'Potwierdź usunięcie kont próbnych';
    return;
  }
  localStorage.removeItem(accountsKey);
  sessionStorage.removeItem(sessionKey);
  resetArmed = false;
  $('reset-local').textContent = 'Usuń dane demo z tej przeglądarki';
  resetRegister();
  login.reset();
  view('register', 'Usunięto konta próbne i sesję z tej przeglądarki.');
});
$('reset-local').addEventListener('blur', () => {
  resetArmed = false;
  $('reset-local').textContent = 'Usuń dane demo z tej przeglądarki';
});
reg.addEventListener('submit', async (e) => {
  e.preventDefault();
  if (busy) return;
  clearErrors(reg, 'reg');
  const inputs = [];
  const fail = (n, m) => {
    fieldError(reg, 'reg', n, m);
    inputs.push(regField(n));
  };
  const p = profile();
  if (index === 0) {
    if (!own(aliases, p.alias)) fail('alias', 'Wybierz fikcyjny pseudonim.');
    else
      try {
        if (own(accounts(), p.alias))
          fail('alias', 'Ten pseudonim już ma konto w tej przeglądarce. Zaloguj się lub wybierz inny.');
      } catch {
        fail('alias', 'Dane demo w tej przeglądarce są niedostępne.');
      }
    if (!own(roles, p.relation)) fail('relation', 'Wybierz rolę na potrzeby przykładu.');
  } else if (index === 1) {
    if (!own(places, p.site)) fail('site', 'Wybierz przestrzeń Elfików.');
    else if (!places[p.site].groups.includes(p.group)) fail('group', 'Wybierz grupę próbną.');
  } else if (index === 2) {
    if (!passwordOk(regField('password').value))
      fail('password', 'Uzupełnij wszystkie wymagania dotyczące hasła.');
    if (!regField('confirm').value || regField('password').value !== regField('confirm').value)
      fail('confirm', 'Wpisz ponownie to samo hasło.');
  } else {
    if (regField('verify').value.trim() !== challenge)
      fail('verify', 'Przepisz dokładnie sześć cyfr kodu próbnego.');
    if (!regField('confirmLocal').checked) fail('confirmLocal', 'Potwierdź, że to wyłącznie lokalny test.');
  }
  if (inputs.length) {
    inputs[0].focus();
    return;
  }
  if (index < 3) {
    showStep(index + 1);
    return;
  }
  if (!validProfile(p) || !passwordOk(regField('password').value)) {
    resetRegister();
    view('register', 'Sprawdź dane i zacznij rejestrację od początku.');
    return;
  }
  try {
    busy = true;
    $('next').disabled = true;
    const salt = toHex(crypto.getRandomValues(new Uint8Array(16)));
    const hash = await derive(regField('password').value, salt),
      data = accounts();
    if (own(data, p.alias)) {
      showStep(0);
      fail('alias', 'Ten pseudonim ma już konto.');
      return;
    }
    data[p.alias] = { profile: p, salt, hash };
    localStorage.setItem(accountsKey, JSON.stringify(data));
    resetRegister();
    login.reset();
    view('login', 'Konto próbne jest gotowe. Zaloguj się adresem ' + p.alias + suffix + '.');
    login.elements.namedItem('email').value = p.alias + suffix;
    login.elements.namedItem('password').focus();
  } catch {
    report(
      'startup-error',
      'Nie udało się zapisać lokalnego konta próbnego. Przejdź do podglądu bez rejestracji.',
    );
  } finally {
    busy = false;
    $('next').disabled = false;
  }
});
login.addEventListener('submit', async (e) => {
  e.preventDefault();
  if (busy) return;
  clearErrors(login, 'login');
  report('login-error', '');
  const email = login.elements.namedItem('email'),
    password = login.elements.namedItem('password');
  const raw = email.value.trim().toLowerCase(),
    alias = raw.endsWith(suffix) ? raw.slice(0, -suffix.length) : '';
  if (!own(aliases, alias)) {
    fieldError(
      login,
      'login',
      'email',
      'Wpisz adres próbny przydzielony przy rejestracji (domena example.test).',
    );
    email.focus();
    return;
  }
  if (!password.value) {
    fieldError(login, 'login', 'password', 'Wpisz próbne hasło.');
    password.focus();
    return;
  }
  const submit = login.querySelector('[type=submit]');
  try {
    busy = true;
    submit.disabled = true;
    const data = accounts(),
      entry = own(data, alias) ? data[alias] : null;
    const salt = entry && /^[a-f0-9]{32}$/.test(entry.salt) ? entry.salt : '00000000000000000000000000000000';
    const accepted = await derive(password.value, salt);
    password.value = '';
    if (!entry || !validProfile(entry.profile) || entry.hash !== accepted) {
      report('login-error', 'Próbny adres lub hasło nie pasuje do kont zapisanych w tej przeglądarce.');
      password.focus();
      return;
    }
    session(entry.profile);
    login.reset();
    dashboard(entry.profile);
  } catch {
    report(
      'login-error',
      'Lokalne konto próbne jest niedostępne. Możesz skorzystać z podglądu bez rejestracji.',
    );
  } finally {
    busy = false;
    submit.disabled = false;
  }
});
try {
  if (!window.isSecureContext || !crypto.subtle) throw new Error('brak bezpiecznego kontekstu');
  localStorage.getItem(accountsKey);
  sessionStorage.getItem(sessionKey);
  const existing = JSON.parse(sessionStorage.getItem(sessionKey) || 'null');
  $('reset-local').hidden = false;
  if (validProfile(existing)) dashboard(existing);
  else
    view(new URLSearchParams(location.search).get('widok') === 'logowanie' ? 'login' : 'register', '', false);
} catch {
  report(
    'startup-error',
    'Tryb próbny wymaga strony HTTPS lub localhost oraz włączonego zapisu danych przeglądarki.',
  );
}
