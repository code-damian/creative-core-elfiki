import { GardenScene } from './garden.js';
const spaces = ['integracja', 'punkt', 'centrum'];
const isSpace = (value) => spaces.some(space => space === value);
const isFilter = (value) => value === 'all' || isSpace(value);
const byId = (id) => document.getElementById(id);
const nav = byId('nav');
const menu = document.querySelector('.menu');
function closeMenu() {
    nav.classList.remove('open');
    menu.setAttribute('aria-expanded', 'false');
}
menu.addEventListener('click', () => menu.setAttribute('aria-expanded', String(nav.classList.toggle('open'))));
nav.addEventListener('click', event => { if (event.target.closest('a'))
    closeMenu(); });
document.addEventListener('keydown', event => {
    if (event.key === 'Escape' && nav.classList.contains('open')) {
        closeMenu();
        menu.focus();
    }
});
const routes = {
    integracja: '/elfiki/przedszkole-i-zlobek/',
    punkt: '/elfiki/punkt-terapeutyczny/',
    centrum: '/elfiki/centrum-elfi/',
};
function updateRoute() {
    const section = decodeHash();
    // Preserve links to the group panels from the previous release.
    if (location.pathname === '/elfiki/' && isSpace(section)) {
        location.replace(routes[section]);
        return;
    }
    if (location.pathname === '/elfiki/' && ['rodzice', 'historia', 'kontakt'].includes(section)) {
        location.replace({ rodzice: '/elfiki/dla-rodzicow/', historia: '/elfiki/#o-nas', kontakt: '/elfiki/kontakt/' }[section]);
        return;
    }
    const target = document.getElementById(section);
    if (target instanceof HTMLDetailsElement) {
        target.open = true;
        requestAnimationFrame(() => target.scrollIntoView());
    }
}
function decodeHash() {
    try {
        return decodeURIComponent(location.hash.slice(1));
    }
    catch {
        return '';
    }
}
updateRoute();
addEventListener('hashchange', updateRoute);
const filters = [...document.querySelectorAll('[data-filter]')];
const places = [...document.querySelectorAll('.place')];
function filterPlaces(type) {
    filters.forEach(button => button.setAttribute('aria-pressed', String(button.dataset.filter === type)));
    places.forEach(place => { place.hidden = type !== 'all' && place.dataset.type !== type; });
    const visible = places.filter(place => !place.hidden).length;
    const count = byId('wynik-filtra');
    if (count) count.textContent = visible === 1 ? '1 kontakt do placówki' : visible === 0 ? 'Brak wyników' : visible + ' kontakty do placówek';
}
filters.forEach(button => button.addEventListener('click', () => {
    const value = button.dataset.filter ?? '';
    if (isFilter(value))
        filterPlaces(value);
}));
document.querySelectorAll('[data-contact]').forEach(link => {
    link.addEventListener('click', () => {
        const value = link.dataset.contact ?? '';
        if (isFilter(value))
            filterPlaces(value);
    });
});
const planner = byId('planer');
const need = byId('potrzeba');
const recommendation = byId('wynik-planera');
const needLabels = {
    integracja: 'Zobacz przedszkole i żłobek',
    punkt: 'Zobacz terapeutyczny punkt przedszkolny',
    centrum: 'Zobacz Centrum Terapii i Diagnozy Elfi',
};
function updatePlanner() {
    if (!isSpace(need.value)) {
        recommendation.hidden = true;
        return;
    }
    recommendation.href = routes[need.value];
    recommendation.textContent = needLabels[need.value];
    recommendation.hidden = false;
}
need?.addEventListener('change', updatePlanner);
planner?.addEventListener('submit', event => event.preventDefault());
if (planner)
    updatePlanner();
const sceneElement = document.querySelector('.scene');
const scene = sceneElement ? new GardenScene(sceneElement) : null;
const preference = matchMedia('(prefers-reduced-motion: reduce)');
function applyMotion() {
    document.documentElement.classList.toggle('motion-off', preference.matches);
    scene?.setEnabled(!preference.matches);
}
preference.addEventListener('change', applyMotion);
applyMotion();
if ('IntersectionObserver' in window) {
    const observer = new IntersectionObserver(entries => {
        for (const entry of entries) {
            if (!entry.isIntersecting)
                continue;
            entry.target.classList.add('reveal');
            observer.unobserve(entry.target);
        }
    }, { threshold: .14 });
    document.querySelectorAll('.section h2').forEach(heading => observer.observe(heading));
}
const gallery = document.querySelector('.gallery');
if (gallery && typeof HTMLDialogElement !== 'undefined') {
    const dialog = document.createElement('dialog');
    dialog.className = 'lightbox';
    dialog.setAttribute('aria-label', 'Powiększone zdjęcie');
    dialog.innerHTML = '<button type="button" class="btn" autofocus>Zamknij</button><img alt="">';
    const enlarged = dialog.querySelector('img');
    const close = dialog.querySelector('button');
    document.body.append(dialog);
    close.addEventListener('click', () => dialog.close());
    dialog.addEventListener('click', event => { if (event.target === dialog)
        dialog.close(); });
    gallery.querySelectorAll('figure').forEach(figure => {
        const photo = figure.querySelector('img');
        const trigger = document.createElement('button');
        trigger.type = 'button';
        trigger.className = 'photo-trigger';
        trigger.setAttribute('aria-label', 'Powiększ zdjęcie: ' + photo.alt);
        photo.replaceWith(trigger);
        trigger.append(photo);
        trigger.addEventListener('click', () => {
            enlarged.src = photo.src;
            enlarged.alt = photo.alt;
            dialog.showModal();
        });
    });
}

// Demo deterrents only; public files still reach the browser. Do not intercept forms,
// contact links, browser shortcuts, or text outside the public showcase.
if (document.body.matches('.home,.integracja,.punkt,.centrum')) {
    const showcase = document.querySelector('main');
    const protectedMedia = '.portal-album,.demo-showcase img,.lightbox img';
    document.querySelectorAll('.demo-showcase img,.lightbox img').forEach(image => {
        image.draggable = false;
        image.setAttribute('data-album-image', '');
    });
    const mediaEvent = event => {
        if (event.target instanceof Element && event.target.closest(protectedMedia))
            event.preventDefault();
    };
    document.addEventListener('contextmenu', mediaEvent);
    document.addEventListener('dragstart', mediaEvent);
    document.addEventListener('copy', event => {
        const selection = document.getSelection();
        if (!showcase || event.defaultPrevented || !selection || selection.isCollapsed)
            return;
        const exempt = 'input,textarea,select,[contenteditable],a,button,address,.contacts,.places,.contact-office,.family-access';
        const textNodeInShowcase = node => {
            const parent = node.nodeType === Node.ELEMENT_NODE ? node : node.parentElement;
            return parent && showcase.contains(parent) && !parent.closest(exempt);
        };
        const range = selection.getRangeAt(0);
        if (!textNodeInShowcase(range.startContainer) || !textNodeInShowcase(range.endContainer))
            return;
        if ([...showcase.querySelectorAll(exempt)].some(el => range.intersectsNode(el)))
            return;
        event.preventDefault();
    });
}
