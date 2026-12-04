(() => {
  const ui = (selector) => document.querySelector(selector);
  const all = (selector) => [...document.querySelectorAll(selector)];
  const steps = ['start','profil','moderacja'];
  const labels = {pending:'Oczekuje',approved:'Zaakceptowane',rejected:'Odrzucone'};
  const options = {budzet:['Budżet domowy','Szablony'],labirynt:['Labirynt neonów','Gry'],sortowanie:['Porządek w folderach','Skrypty'],notatki:['Notatnik codzienny','Aplikacje'],magazyn:['Mini magazyn','Systemy firmowe']};
  const picks = {'lowcy':'Łowcy par','tablica':'Tablica zadań','tekst':'Porządek w tekście'};
  const fresh = () => ({account:0,signed:false,email:0,password:0,stars:['lowcy'],own:{},samples:{magazyn:'pending',notatki:'approved'}});
  const key = 'crea-preview-konto-v2';
  let data = fresh();
  try {
    const saved = JSON.parse(sessionStorage.getItem(key) || 'null');
    if(saved && [0,1,2].includes(saved.account)){
      data.account=saved.account;data.signed=saved.account===2 && saved.signed===true;data.email=saved.email===1?1:0;data.password=saved.password===1?1:0;
      if(Array.isArray(saved.stars))data.stars=saved.stars.filter(x=>Object.hasOwn(picks,x));
      for(const field of ['samples','own'])if(saved[field])data[field]=Object.fromEntries(Object.entries(saved[field]).filter(([id,status])=>Object.hasOwn(options,id)&&Object.hasOwn(labels,status)));
    }
  } catch {}
  const node = (tag,text) => {const e=document.createElement(tag);if(text)e.textContent=text;return e;};
  const save = () => {try{sessionStorage.setItem(key,JSON.stringify(data));}catch{}};
  const say = (text) => {ui('.notice').textContent=text;};
  function show(view,focus=true){
    if(!steps.includes(view))view='start';
    steps.forEach(id=>{document.getElementById(id).hidden=id!==view;});
    all('[data-view]').forEach(button=>{const selected=button.dataset.view===view;button.classList.toggle('active',selected);button.setAttribute('aria-pressed',String(selected));});
    if(focus) document.querySelector('#'+view+' h2').focus();
  }
  function list(target,items,append) {
    target.replaceChildren();
    if(!items.length){target.append(node('p','Brak pozycji w tym widoku.'));return;}
    const ul=node('ul');ul.className='plain';
    items.forEach(item=>ul.append(append(item)));
    target.append(ul);
  }
  function render(){
    ui('[data-register]').disabled=data.account>0;
    ui('[data-verify]').disabled=data.account!==1;
    ui('[data-login]').disabled=data.account!==2 || data.signed;
    ui('[data-register]').textContent=data.account>0?'Konto demo utworzone':'Utwórz konto demo';
    ui('[data-verify]').textContent=data.account===2?'Fikcyjny e-mail potwierdzony':'Potwierdź fikcyjny e-mail';
    ui('[data-login]').textContent=data.signed?'Konto demo otwarte':'Otwórz konto demo';
    ui('[data-profile-content]').hidden=!data.signed;
    ui('[data-return]').hidden=data.signed;
    ui('[data-profile-note]').textContent=data.signed?'Zmiany są demonstracyjne i pozostają w tej karcie.':'Otwórz konto demonstracyjne, aby zobaczyć, jak wygląda ten panel.';
    ui('[data-address]').textContent=data.email?'ola.nowa@example.invalid':'ola@example.invalid';
    const fav=ui('[data-favorites]');fav.replaceChildren();
    for(const [id,title] of Object.entries(picks)){
      const li=node('li'),b=node('button',data.stars.includes(id)?'Usuń z ulubionych':'Dodaj do ulubionych');
      b.type='button';b.className='quiet';b.setAttribute('aria-label',b.textContent+': '+title);
      b.addEventListener('click',()=>{data.stars=data.stars.includes(id)?data.stars.filter(x=>x!==id):[...data.stars,id];save();render();const live=[...fav.querySelectorAll('button')].find(x=>x.getAttribute('aria-label')?.endsWith(title));live?.focus();say('Zmieniono ulubione: '+title+'.');});li.append(node('strong',title),b);fav.append(li);
    }
    list(ui('[data-own]'),Object.entries(data.own),([id,status])=>{
      const li=node('li');li.append(node('strong',options[id][0]),node('span',labels[status]));return li;
    });
    renderQueue();
  }
  function renderQueue(){
    const entries=[...Object.entries(data.samples).map(([id,status])=>['samples',id,status]),...Object.entries(data.own).map(([id,status])=>['own',id,status])];
    const filter=ui('[data-filter]').value, queue=ui('[data-queue]'),m=ui('[data-metrics]');queue.replaceChildren();m.replaceChildren();
    for(const status of Object.keys(labels)){
      const count=entries.filter(item=>item[2]===status).length, metric=node('div');
      metric.append(node('strong',String(count)),document.createTextNode(' · '+labels[status]));m.append(metric);
    }
    const selected=entries.filter(item=>filter==='all'||item[2]===filter);
    if(!selected.length){queue.append(node('li','Nie ma zgłoszeń o tym statusie.'));return;}
    for(const [group,id,status] of selected){
      const li=node('li'),description=node('div'),actions=node('div');actions.className='actions';
      description.append(node('strong',options[id][0]),node('small',options[id][1]+' · '+(group==='own'?'Ola demo':'Przykładowy autor')+' · '+labels[status]));
      if(status==='pending')for(const [to,caption] of [['approved','Zaakceptuj'],['rejected','Odrzuć']]){
        const b=node('button',caption);b.type='button';b.className=to==='approved'?'action':'quiet';b.setAttribute('aria-label',caption+': '+options[id][0]);
        b.addEventListener('click',()=>{data[group][id]=to;save();render();ui('[data-filter]').focus();say(caption==='Zaakceptuj'?'Zaakceptowano przykładowe zgłoszenie. Nic nie zostało opublikowane.':'Odrzucono przykładowe zgłoszenie.');});actions.append(b);
      }
      li.append(description,actions);queue.append(li);
    }
  }
  all('[data-view]').forEach(button=>button.addEventListener('click',()=>{say('');show(button.dataset.view);}));
  ui('[data-return]').addEventListener('click',()=>show('start'));
  ui('[data-filter]').addEventListener('change',renderQueue);
  ui('[data-register]').addEventListener('click',()=>{if(data.account!==0)return;data.account=1;save();render();ui('[data-verify]').focus();say('Utworzono przykładowe konto. Możesz zasymulować potwierdzenie adresu.');});
  ui('[data-verify]').addEventListener('click',()=>{if(data.account!==1)return;data.account=2;save();render();ui('[data-login]').focus();say('Fikcyjny adres potwierdzony. Nie wysłano wiadomości.');});
  ui('[data-login]').addEventListener('click',()=>{if(data.account!==2 || data.signed)return;data.signed=true;save();render();show('profil');say('Otworzono demonstracyjny panel użytkownika.');});
  ui('[data-logout]').addEventListener('click',()=>{data.signed=false;save();render();show('start');ui('[data-login]').focus();say('Sesja demo zakończona.');});
  ui('[data-email]').addEventListener('click',()=>{if(!data.signed)return;data.email=1-data.email;save();render();say('Zmieniono przykładowy adres. Nie wysłano wiadomości.');});
  ui('[data-password]').addEventListener('click',()=>{if(!data.signed)return;data.password=1;save();say('Zasymulowano zmianę hasła. Hasła nie są przyjmowane ani zapisywane.');});
  ui('[data-submission]').addEventListener('submit',event=>{
    event.preventDefault();if(!data.signed)return;
    const id=ui('#przyklad').value;if(!Object.hasOwn(options,id))return;
    if(data.own[id]){say('Ta przykładowa pozycja jest już na Twojej liście.');return;}
    data.own[id]='pending';save();render();say('Dodano przykładowe zgłoszenie do demonstracyjnej kolejki.');
  });
  ui('.reset').addEventListener('click',()=>{data=fresh();try{sessionStorage.removeItem(key);}catch{}ui('[data-filter]').value='all';render();show('start');say('Przywrócono początkowy stan demonstracji.');});
  render();show('start',false);
})();
