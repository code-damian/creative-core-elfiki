#!/usr/bin/env python3
"""Elfiki v2 — rejestracja opiekuna, rekrutacja, kontakt i dostęp do grup."""
import argparse, hashlib, hmac, json, os, re, secrets, sqlite3, time
from http.server import ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit
import base
from base import Rejected, esc, txt, area, select, btn, link, badge, required, date_value, stamp, STATUSES

RELATIONS=("Rodzic","Opiekun prawny","Inna upoważniona osoba")
CHILD_SAMPLES=("Uczestnik Demo A","Uczestnik Demo B","Uczestnik Demo C")
DEMO_ADMIN="admin@example.test"
DEMO_CARE="opiekun@example.test"
LOCAL_CARE_PASSWORD="Elfiki!Opiekun2027"
SYNTHETIC_PHRASES=(
 "Proszę o informację o spotkaniu organizacyjnym.",
 "Czy formularz testowy jest kompletny?",
 "Potwierdzamy demonstracyjny termin spotkania.",
 "Przed zakończeniem testu prosimy sprawdzić status zgłoszenia.",
)
SYNTHETIC_PROFILE = ("Opiekun Demo", "000000000", "Rodzic", 1)
ROUTE_ID=r"([1-9]\d{0,8})"
HOSTED=False
ORIGIN=""
HEADERS={**base.HEADERS,"X-Robots-Tag":"noindex, nofollow","Permissions-Policy":"geolocation=(), camera=(), microphone=()"}
base.HEADERS=HEADERS

def init():
    base.init()
    with base.db() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS profiles(user_id INTEGER PRIMARY KEY REFERENCES users(id), phone TEXT NOT NULL, relationship TEXT NOT NULL, preferred_group INTEGER NOT NULL REFERENCES groups(id));
        CREATE TABLE IF NOT EXISTS contact_threads(id INTEGER PRIMARY KEY, owner INTEGER NOT NULL REFERENCES users(id), grp INTEGER NOT NULL REFERENCES groups(id), opened TEXT NOT NULL, subject TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS contact_messages(id INTEGER PRIMARY KEY, thread INTEGER NOT NULL REFERENCES contact_threads(id), author INTEGER NOT NULL REFERENCES users(id), at TEXT NOT NULL, body TEXT NOT NULL);
        CREATE INDEX IF NOT EXISTS applications_owner_group ON applications(owner,grp);
        CREATE INDEX IF NOT EXISTS thread_owner_order ON contact_threads(owner,id);
        """)
        if not c.execute("SELECT id FROM users WHERE email=?",(DEMO_CARE,)).fetchone():
            password=os.environ.get("ELFIKI_CARE_PASSWORD") or LOCAL_CARE_PASSWORD
            name,phone,role,grp=SYNTHETIC_PROFILE
            cur=c.execute("INSERT INTO users(email,name,pass,role) VALUES(?,?,?,'care')",(DEMO_CARE,name,base.hashed(password)))
            c.execute("INSERT INTO profiles VALUES(?,?,?,?)",(cur.lastrowid,phone,role,grp))
            if not HOSTED and not os.environ.get("ELFIKI_CARE_PASSWORD"):print("Konto fikcyjne opiekuna: "+DEMO_CARE+" / "+LOCAL_CARE_PASSWORD,flush=True)

def numeric(value):
    if not re.fullmatch(r"[1-9]\d{0,8}",value):raise Rejected(400,"Wybierz prawidłową przestrzeń.")
    return int(value)

def match_host(host,port):
    return host in ((urlsplit(ORIGIN).netloc,) if HOSTED else (f"127.0.0.1:{port}",f"localhost:{port}","127.0.0.1","localhost"))

def date_input(label,name,value="",required=True):return txt(label,name,value,"date",10,required)

def field_note():
    return '<p class="hint">Środowisko testowe. Podaj wyłącznie fikcyjne dane dorosłego opiekuna. Nie podawaj imion ani informacji o zdrowiu dzieci.</p>'

class Handler(base.Handler):
    def session(self,user=None):
        super().session(user)
        if HOSTED:self.cookie+="; Secure"
    def redirect(self,path):
        self.c.commit()
        return super().redirect(path)
    def form(self,action,body,text,upload=False):
        if HOSTED and upload:
            return '<p class="hint">W udostępnionym podglądzie nie przesyłamy zdjęć. W wersji lokalnej można dodać testową grafikę.</p>'
        if HOSTED and action.startswith("/zgloszenie/") and action.endswith("/wiadomosc"):
            return '<p class="hint">Nowe wiadomości testowe wyślij w skrzynce kontaktowej.</p>'+link("Otwórz kontakt","/admin/kontakt" if self.user["role"]=="admin" else "/kontakt")
        return super().form(action,body,text,upload)
    def page(self,title,body,status=200):
        nav='<a href="https://elfiki-demo.onrender.com/elfiki/">Strona Elfików</a><a href="/">Start</a><a href="/konto">Konto</a>'
        if self.user:
            role=self.user["role"]
            nav+=('<a href="/admin">Admin</a><a href="/admin/kontakt">Wiadomości</a>' if role=="admin" else '<a href="/opiekun">Opiekun</a><a href="/kontakt">Kontakt</a>')+self.form("/logout","","Wyloguj")
        if self.user and self.user["role"]=="admin" and title.startswith("Zgłoszenie "):
            body='<p class="notice">Ustaw status <strong>Zaakceptowane</strong>, aby odblokować prywatne informacje tej grupy. Zmiana na inny status cofa dostęp.</p>'+body
        if self.user and self.user["role"]=="admin" and title=="Panel administratora":
            body='<div class="actions">'+link("Skrzynka przed przyjęciem","/admin/kontakt")+link("Ustawienia konta","/konto")+'</div>'+body
        if HOSTED and title=="Konto":
            body='<p class="notice">Serwer testowy może się uśpić, a dane próbne mogą się wyzerować. Nie wpisuj rzeczywistych danych osobowych.</p>'+body
        self.response(status,f"""<!doctype html><html lang="pl"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="robots" content="noindex,nofollow"><title>{esc(title)} · Elfiki</title><link rel="stylesheet" href="/style.css"></head><body><header><a class="brand" href="/"><span>✦</span> elfiki.</a><nav aria-label="Menu">{nav}</nav></header><main><p class="eyebrow">Przestrzeń Elfików <span>TRYB TESTOWY</span></p><h1>{esc(title)}</h1>{body}</main><footer><span>✦ &nbsp; Elfiki</span><span>Oddzielny portal testowy · Wyłącznie fikcyjne dane</span></footer></body></html>""")
    def run(self,method):
        port=self.server.server_port; host=self.headers.get("Host")
        if not match_host(host,port):
            return self.response(403,"Nieprawidłowy adres portalu.", "text/plain; charset=utf-8")
        self.expected_origin=ORIGIN if HOSTED else "http://"+host
        try:
            with base.db() as self.c:
                self.load_session(); path=urlsplit(self.path).path
                if method=="POST":
                    f,files=self.formdata();self.post(path,f,files)
                else:self.get(path)
        except Rejected as e:
            with base.db() as self.c:
                self.page("Nie udało się wykonać operacji",f'<div class="notice">{esc(e.reason)}</div><p>{link("Wróć na start","/")}</p>',e.status)
        except (BrokenPipeError,ConnectionResetError):pass
    def groups(self):
        return self.c.execute("SELECT * FROM groups ORDER BY id").fetchall()
    def choose_group(self,label="Grupa",chosen=None):
        opts="".join(f'<option value="{g["id"]}"'+(' selected' if chosen==g["id"] else '')+f'>{esc(g["name"])}</option>' for g in self.groups())
        return f'<label>{esc(label)}<select name="group" required><option value="">Wybierz grupę…</option>'+opts+"</select></label>"
    def application_for(self,grp):
        return self.c.execute("SELECT id,status,submitted FROM applications WHERE owner=? AND grp=? ORDER BY id DESC LIMIT 1",(self.user["id"],grp)).fetchone()
    def require_admission(self,grp):
        self.require("care")
        app=self.application_for(grp)
        if not app or app["status"]!="Zaakceptowane":raise Rejected(403,"Informacje dla grupy pojawią się po przyjęciu zgłoszenia przez administrację.")
    def signup(self,f):
        if self.user:raise Rejected(409,"Wyloguj się przed tworzeniem nowego konta.")
        self.throttle("register:local",10)
        name=required(f,"name",100)
        email=required(f,"email",200).lower()
        phone=required(f,"phone",30)
        relation=required(f,"relationship",70)
        grp=self.group(numeric(required(f,"group",9)))
        password=f.get("password","")
        if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+",email) or not re.fullmatch(r"[+0-9 ()-]{7,30}",phone) or relation not in RELATIONS:
            raise Rejected(400,"Sprawdź adres e-mail, telefon i relację z dzieckiem.")
        if f.get("adult")!="yes" or f.get("demo")!="yes":raise Rejected(400,"Potwierdź pełnoletność oraz korzystanie tylko z danych fikcyjnych.")
        if password!=f.get("password_repeat",""):raise Rejected(400,"Oba pola hasła muszą być jednakowe.")
        if not 10<=len(password)<=128 or not all(re.search(reg,password) for reg in ("[a-z]","[A-Z]","[0-9]","[^A-Za-z0-9]")):
            raise Rejected(400,"Hasło: 10–128 znaków, mała i wielka litera, cyfra oraz znak specjalny.")
        if HOSTED and (not re.fullmatch(r"Opiekun Demo(?: [0-9]{1,4})?",name) or not re.fullmatch(r"[a-z0-9._+-]{1,60}@example\.test",email) or phone!="000000000"):
            raise Rejected(400,"W podglądzie użyj: Opiekun Demo (lub Opiekun Demo 1), e-mail w domenie example.test i telefon 000000000.")
        try:
            cur=self.c.execute("INSERT INTO users(email,name,pass,role) VALUES(?,?,?,'care')",(email,name,base.hashed(password)))
            self.c.execute("INSERT INTO profiles VALUES(?,?,?,?)",(cur.lastrowid,phone,relation,grp["id"]))
        except sqlite3.IntegrityError:raise Rejected(409,"Konto z takim adresem już istnieje.")
        self.c.execute("DELETE FROM sessions WHERE token=?",(self.token,))
        self.session(cur.lastrowid)
        self.redirect("/opiekun")
    def signup_view(self):
        staging='<p class="notice">Podgląd przyjmuje wyłącznie dane syntetyczne: Opiekun Demo (opcjonalny numer), dowolny nieużyty adres @example.test i telefon 000000000.</p>' if HOSTED else ""
        checks='<label class="check"><input type="checkbox" name="adult" value="yes" required> Jestem pełnoletnim opiekunem.</label><label class="check"><input type="checkbox" name="demo" value="yes" required> Wprowadzam wyłącznie dane fikcyjne i nie podaję danych dziecka.</label>'
        fields=txt("Imię i nazwisko dorosłego opiekuna","name",limit=100)+txt("Adres e-mail","email",kind="email",limit=200)+txt("Telefon kontaktowy","phone",kind="tel",limit=30)+select("Relacja z dzieckiem","relationship",RELATIONS)+self.choose_group("Preferowana grupa")+txt("Utwórz hasło","password",kind="password",limit=128)+txt("Powtórz hasło","password_repeat",kind="password",limit=128)+'<p class="hint">Minimum 10 znaków, mała i wielka litera, cyfra i znak specjalny. Rejestracja nie otwiera dostępu do grupy.</p>'+checks
        return self.page("Rejestracja opiekuna",staging+'<section class="card narrow">'+field_note()+self.form("/register",fields,"Utwórz konto opiekuna")+'</section>')
    def account(self):
        if not self.user:return self.page("Konto",'<section class="hero"><h2>Zaloguj się lub utwórz konto</h2><p>Po rejestracji możesz złożyć wniosek rekrutacyjny i skontaktować się z administracją. Prywatne komunikaty pojawią się dopiero po przyjęciu do konkretnej grupy.</p><div class="actions">'+link("Zaloguj się","/login")+link("Utwórz konto opiekuna","/register")+'</div></section>')
        u=self.user
        items=[("Użytkownik",u["name"]),("E-mail",u["email"]),("Rola","Administrator testowy" if u["role"]=="admin" else "Opiekun")]
        if u["role"]=="care":
            p=self.c.execute("SELECT p.*,g.name group_name FROM profiles p JOIN groups g ON g.id=p.preferred_group WHERE p.user_id=?",(u["id"],)).fetchone()
            if p:items.extend([("Telefon",p["phone"]),("Relacja",p["relationship"]),("Preferowana grupa",p["group_name"])])
        data="".join(f"<dt>{esc(k)}</dt><dd>{esc(v)}</dd>" for k,v in items)
        return self.page("Konto",'<section class="card narrow"><h2>Moje dane</h2><dl>'+data+'</dl>'+link("Otwórz panel","/admin" if u["role"]=="admin" else "/opiekun")+'</section>')
    def dashboard(self):
        self.require("care")
        cards=[]
        for g in self.groups():
            a=self.application_for(g["id"])
            i=str(g["id"])
            label=a["status"] if a else "Nie złożono wniosku"
            tip=("Dostęp do komunikatów i materiałów grupy jest aktywny." if label=="Zaakceptowane" else "Komunikaty i materiały grupy są dostępne po przyjęciu zgłoszenia.")
            actions=(link("Prywatna karta grupy","/opiekun/grupa/"+i) if label=="Zaakceptowane" else "")+(link("Status i odpowiedzi","/zgloszenie/"+str(a["id"])) if a else link("Złóż wniosek rekrutacyjny","/opiekun/zapis/"+i))+link("Kontakt z administracją","/kontakt?grupa="+i)
            cards.append(f'<article class="card theme{g["theme"]}"><h3>{esc(g["name"])}</h3>{badge(label)}<p>{esc(tip)}</p><div class="actions">{actions}</div></article>')
        return self.page("Panel opiekuna",f'<section class="hero"><h2>Cześć, {esc(self.user["name"])}!</h2><p>Wybierz grupę i złóż wniosek. Możesz też wcześniej napisać do administracji. Przyjęcie do jednej grupy nie otwiera pozostałych.</p><div class="actions">{link("Napisz do administracji","/kontakt")}{link("Moje konto","/konto")}</div></section><h2>Rekrutacja i moje grupy</h2><div class="grid">'+"".join(cards)+'</div>')
    def application_form(self,grp):
        self.require("care");g=self.group(grp);current=self.application_for(grp)
        if current:return self.redirect("/zgloszenie/"+str(current["id"]))
        schema=hashlib.sha256(g["fields"].encode()).hexdigest()
        fields='<input type="hidden" name="schema" value="'+schema+'">'+select("Fikcyjny identyfikator dziecka","sample",CHILD_SAMPLES)+date_input("Preferowana data rozpoczęcia","start")+'<label>Przedział wieku (bez daty urodzenia)<select name="age" required><option value="">Wybierz…</option><option>1–2 lata</option><option>3–4 lata</option><option>5–6 lat</option><option>7+ lat</option></select></label>'
        for n,r in enumerate(json.loads(g["fields"])):
            k="field"+str(n);label=r["label"]+(" *" if r["required"] else "")
            if r["type"]=="select": fields+=select(label,k,r["options"],required=r["required"])
            elif r["type"]=="date": fields+=date_input(label,k,required=r["required"])
            elif HOSTED:fields+=select(label,k,SYNTHETIC_PHRASES,required=r["required"])
            elif r["type"]=="textarea":fields+=area(label,k,limit=1200,required=r["required"])
            else:fields+=txt(label,k,limit=300,required=r["required"])
        fields+='<label class="check"><input type="checkbox" name="demo" value="yes" required> Zgłoszenie ma wyłącznie dane fikcyjne.</label>'
        return self.page("Wniosek rekrutacyjny",'<section class="card narrow"><h2>'+esc(g["name"])+'</h2>'+field_note()+self.form("/opiekun/zapis/"+str(grp),fields,"Złóż wniosek")+'</section>')
    def submit_application(self,grp,f):
        self.require("care");g=self.group(grp)
        if f.get("demo")!="yes":raise Rejected(400,"Potwierdź, że zgłoszenie jest testowe.")
        if f.get("schema")!=hashlib.sha256(g["fields"].encode()).hexdigest():raise Rejected(409,"Formularz został zmieniony. Załaduj stronę ponownie.")
        age=required(f,"age",14)
        if age not in ("1–2 lata","3–4 lata","5–6 lat","7+ lat"):raise Rejected(400,"Wybierz poprawny przedział wieku.")
        sample=required(f,"sample",40)
        if sample not in CHILD_SAMPLES:raise Rejected(400,"Wybierz fikcyjnego uczestnika z listy.")
        answers=[("Fikcyjny uczestnik",sample),("Preferowana data rozpoczęcia",date_value(required(f,"start",10))),("Przedział wieku",age)]
        for n,r in enumerate(json.loads(g["fields"])):
            value=required(f,"field"+str(n),1200 if r["type"]=="textarea" else 300,not r["required"])
            if r["type"]=="date":date_value(value)
            if r["type"]=="select" and value and value not in r["options"]:raise Rejected(400,"Wybierz wartość z listy.")
            if HOSTED and r["type"] in ("text","textarea") and value and value not in SYNTHETIC_PHRASES:raise Rejected(400,"Wybierz przykładową odpowiedź zamiast danych rzeczywistych.")
            answers.append((r["label"],value))
        self.c.execute("BEGIN IMMEDIATE")
        if self.application_for(grp):raise Rejected(409,"Wniosek do tej grupy już istnieje.")
        cur=self.c.execute("INSERT INTO applications(owner,grp,submitted,status,answers) VALUES(?,?,?,?,?)",(self.user["id"],grp,stamp(),STATUSES[0],json.dumps(answers,ensure_ascii=False)))
        return self.redirect("/zgloszenie/"+str(cur.lastrowid))
    def group_private(self,grp):
        self.require_admission(grp)
        g=self.group(grp);app=self.application_for(grp)
        cards=self.c.execute("SELECT id,caption FROM photos WHERE grp=? ORDER BY id DESC",(grp,)).fetchall()
        photos=''.join(f'<figure><img src="/zdjecie/{p["id"]}" alt="{esc(p["caption"])}" loading="lazy"><figcaption>{esc(p["caption"])}</figcaption></figure>' for p in cards)
        return self.page(g["name"],f'<section class="hero theme{g["theme"]}"><h2>Informacje dla przyjętych opiekunów</h2>{badge("Przyjęto do grupy")}<p>{esc(g["description"])}</p><p><strong>Adres:</strong> {esc(g["address"])}</p><p><strong>Termin:</strong> {esc(g["date"] or "nieustalony")}</p></section><div class="split"><section class="card"><h2>Komunikat grupy</h2><p>{esc(g["announcement"] or "Brak komunikatów.")}</p><div class="photos">{photos}</div></section><section class="card"><h2>Moje zgłoszenie</h2><p>Status: {esc(app["status"])}</p><div class="actions">{link("Szczegóły zgłoszenia","/zgloszenie/"+str(app["id"]))}{link("Wróć do panelu opiekuna","/opiekun")}</div></section></div>')
    def contact_body(self):
        return select("Wiadomość testowa","body",SYNTHETIC_PHRASES) if HOSTED else area("Treść wiadomości","body",limit=1200,required=True)
    def validate_contact_body(self,f):
        value=required(f,"body",1200)
        if HOSTED and value not in SYNTHETIC_PHRASES:raise Rejected(400,"Wybierz gotową wiadomość testową.")
        return value
    def thread(self,num):
        if not self.user:raise Rejected(403,"Zaloguj się, aby otworzyć wiadomości.")
        return self.row("SELECT t.*,g.name group_name,u.name owner_name FROM contact_threads t JOIN groups g ON t.grp=g.id JOIN users u ON u.id=t.owner WHERE t.id=? AND (?='admin' OR t.owner=?)",(num,self.user["role"],self.user["id"]))
    def contact_list(self,admin=False):
        self.require("admin" if admin else "care")
        rows=self.c.execute("SELECT t.*,g.name group_name,u.name owner_name, (SELECT count(*) FROM contact_messages m WHERE m.thread=t.id) total FROM contact_threads t JOIN groups g ON g.id=t.grp JOIN users u ON u.id=t.owner WHERE (?='admin' OR t.owner=?) ORDER BY t.id DESC LIMIT 100",(self.user["role"],self.user["id"])).fetchall()
        items="".join(f'<li>{link(t["subject"],"/kontakt/"+str(t["id"]))}<span>{esc(t["group_name"])} · {esc(t["owner_name"] if admin else t["opened"])}</span>{badge(str(t["total"])+" · wiadomości")}</li>' for t in rows)
        form=""
        if not admin:
            q=urlsplit(self.path).query
            m=re.fullmatch(r"grupa=([1-9]\d{0,8})",q)
            chosen=int(m[1]) if m else None
            subject=select("Temat","subject",("Pytanie organizacyjne","Pomoc ze zgłoszeniem","Prośba o termin")) if HOSTED else txt("Temat","subject",limit=100)
            form='<section class="card"><h2>Nowa wiadomość</h2><p>Nie musisz mieć jeszcze zgłoszenia ani przyjęcia do grupy. Wiadomość trafi do skrzynki administracji w tym panelu.</p>'+field_note()+self.form("/kontakt",self.choose_group("Grupa, której dotyczy kontakt",chosen)+subject+self.contact_body(),"Wyślij w panelu")+'</section>'
        return self.page("Skrzynka administracji" if admin else "Kontakt z administracją",'<div class="split">'+form+'<section class="card"><h2>Wiadomości</h2><ul class="list">'+(items or '<li>Nie ma jeszcze wiadomości.</li>')+'</ul></section></div>')
    def contact_detail(self,num):
        t=self.thread(num);admin=self.user["role"]=="admin"
        messages=self.c.execute("SELECT m.*,u.role FROM contact_messages m JOIN users u ON u.id=m.author WHERE m.thread=? ORDER BY m.id",(num,)).fetchall()
        items="".join(f'<li><strong>{esc("Administracja" if x["role"]=="admin" else t["owner_name"])} · {esc(x["at"])}</strong><p>{esc(x["body"])}</p></li>' for x in messages)
        return self.page(t["subject"],'<section class="card narrow"><p>'+esc(t["group_name"])+'</p><ul class="list chat">'+items+'</ul>'+self.form("/kontakt/"+str(num),self.contact_body(),"Odpowiedz w panelu")+link("Wróć do skrzynki","/admin/kontakt" if admin else "/kontakt")+'</section>')
    def start_contact(self,f):
        self.require("care");self.throttle("new-contact:"+str(self.user["id"]),5)
        grp=self.group(numeric(required(f,"group",9)));subject=required(f,"subject",100)
        if HOSTED and subject not in ("Pytanie organizacyjne","Pomoc ze zgłoszeniem","Prośba o termin"):raise Rejected(400,"Wybierz gotowy temat.")
        body=self.validate_contact_body(f)
        cur=self.c.execute("INSERT INTO contact_threads(owner,grp,opened,subject) VALUES(?,?,?,?)",(self.user["id"],grp["id"],stamp(),subject))
        self.c.execute("INSERT INTO contact_messages(thread,author,at,body) VALUES(?,?,?,?)",(cur.lastrowid,self.user["id"],stamp(),body))
        return self.redirect("/kontakt/"+str(cur.lastrowid))
    def reply_contact(self,num,f):
        t=self.thread(num);body=self.validate_contact_body(f)
        self.throttle("reply:"+str(self.user["id"]),15)
        self.c.execute("INSERT INTO contact_messages(thread,author,at,body) VALUES(?,?,?,?)",(t["id"],self.user["id"],stamp(),body))
        return self.redirect("/kontakt/"+str(t["id"]))
    def get(self,path):
        if path=="/":
            return self.page("Dobry dzień w Elfikach",'<section class="hero"><h2>Jedna przestrzeń, dwa panele</h2><p>Konto, rekrutacja i organizacja grup w oddzielnym portalu testowym. Wersja demonstracyjna nie zmienia strony publicznej.</p>'+link("Otwórz konto","/konto")+'</section>')
        if path=="/konto":return self.account()
        if path=="/register":return self.signup_view()
        if path=="/opiekun":return self.dashboard()
        if path=="/admin/kontakt":return self.contact_list(True)
        if path=="/kontakt":return self.contact_list()
        if m:=re.fullmatch(r"/kontakt/"+ROUTE_ID,path):return self.contact_detail(int(m[1]))
        if m:=re.fullmatch(r"/opiekun/zapis/"+ROUTE_ID,path):return self.application_form(int(m[1]))
        if m:=re.fullmatch(r"/opiekun/grupa/"+ROUTE_ID,path):return self.group_private(int(m[1]))
        if m:=re.fullmatch(r"/zdjecie/"+ROUTE_ID,path):
            if not self.user:raise Rejected(403,"Zaloguj się, aby zobaczyć zdjęcie.")
            p=self.row("SELECT grp,mime,data FROM photos WHERE id=?",(int(m[1]),))
            if self.user["role"]!="admin":self.require_admission(p["grp"])
            return self.response(200,p["data"],p["mime"])
        return super().get(path)
    def post(self,path,f,files):
        if path=="/register":return self.signup(f)
        if path=="/logout" and HOSTED:
            self.c.execute("DELETE FROM sessions WHERE token=?",(self.token,))
            self.cookie="elfiki_session=; Path=/; Max-Age=0; HttpOnly; SameSite=Strict; Secure"
            return self.redirect("/")
        if path=="/kontakt":return self.start_contact(f)
        if m:=re.fullmatch(r"/kontakt/"+ROUTE_ID,path):return self.reply_contact(int(m[1]),f)
        if m:=re.fullmatch(r"/opiekun/zapis/"+ROUTE_ID,path):return self.submit_application(int(m[1]),f)
        if re.fullmatch(r"/opiekun/grupa/"+ROUTE_ID,path):raise Rejected(404,"Skorzystaj z oddzielnego formularza rekrutacji w panelu.")
        if HOSTED and re.fullmatch(r"/admin/grupa/"+ROUTE_ID+r"/zdjecia",path):raise Rejected(403,"Dodawanie plików jest wyłączone w udostępnionym podglądzie.")
        if HOSTED and re.fullmatch(r"/zgloszenie/"+ROUTE_ID+r"/wiadomosc",path):raise Rejected(403,"W podglądzie użyj gotowej wiadomości z modułu Kontakt.")
        return super().post(path,f,files)
    def do_GET(self):
        if self.path=="/healthz":return self.response(200,"ok","text/plain; charset=utf-8")
        return super().do_GET()

def config():
    global HOSTED,ORIGIN
    parser=argparse.ArgumentParser(description="Uruchom testowy portal Elfiki")
    parser.add_argument("--mode",choices=("local","staging"),default=os.environ.get("ELFIKI_MODE","local"))
    parser.add_argument("--db",type=Path,default=Path(os.environ.get("ELFIKI_DB",str(base.ROOT/"dane"/"elfiki-v2.sqlite"))))
    parser.add_argument("--port",type=int,default=int(os.environ.get("PORT","8766")))
    parser.add_argument("--reset-admin",action="store_true",help="Tylko lokalnie: wylosuj nowe hasło dla administratora i zakończ jego sesje.")
    args=parser.parse_args()
    HOSTED=args.mode=="staging"
    if HOSTED:
        ORIGIN=(os.environ.get("ELFIKI_PUBLIC_ORIGIN") or os.environ.get("RENDER_EXTERNAL_URL") or "").rstrip("/")
        u=urlsplit(ORIGIN)
        if u.scheme!="https" or not u.hostname or u.path or u.query or u.fragment or u.username or u.password:parser.error("Staging wymaga zewnętrznego adresu HTTPS, bez ścieżki (ELFIKI_PUBLIC_ORIGIN lub RENDER_EXTERNAL_URL).")
        if args.reset_admin:parser.error("Reset z terminala jest dostępny wyłącznie w trybie lokalnym.")
        admin=os.environ.get("ELFIKI_ADMIN_PASSWORD","");care=os.environ.get("ELFIKI_CARE_PASSWORD","")
        if not 16<=len(admin)<=128 or not 12<=len(care)<=128 or admin==care or care==LOCAL_CARE_PASSWORD:
            parser.error("Staging wymaga różnych haseł z env: ELFIKI_ADMIN_PASSWORD (16–128) i ELFIKI_CARE_PASSWORD (12–128).")
    return args

def main():
    args=config();base.DB=args.db.resolve();init()
    if args.reset_admin:
        pw=secrets.token_urlsafe(17)
        with base.db() as c:
            c.execute("UPDATE users SET pass=? WHERE email=? AND role='admin'",(base.hashed(pw),DEMO_ADMIN))
            c.execute("DELETE FROM sessions WHERE user IN (SELECT id FROM users WHERE role='admin')")
        print("Nowe hasło "+DEMO_ADMIN+": "+pw,flush=True)
        return
    server=ThreadingHTTPServer(("0.0.0.0" if HOSTED else "127.0.0.1",args.port),Handler)
    print("Elfiki · tryb testowy online: "+ORIGIN if HOSTED else f"Elfiki · tryb lokalny: http://127.0.0.1:{server.server_port}/",flush=True)
    try:server.serve_forever()
    except KeyboardInterrupt:pass
    finally:server.server_close()
if __name__=="__main__":main()
