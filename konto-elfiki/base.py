#!/usr/bin/env python3
"""Elfiki: wersja lokalna oparta na bibliotece standardowej Pythona."""
import argparse, base64, hashlib, hmac, html, io, json, os, re, secrets, sqlite3, time
from datetime import date
from email import policy
from email.parser import BytesParser
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

ROOT = Path(__file__).parent
STATUSES = ("Nowe", "W trakcie", "Do uzupełnienia", "Zaakceptowane", "Zamknięte")
TYPES = ("text", "textarea", "date", "select")
SALT_ROUNDS = 600_000
IMAGE_MAX = 2 * 1024 * 1024
DB = None
HEADERS = {
    "Cache-Control":"no-store", "X-Content-Type-Options":"nosniff",
    "Referrer-Policy":"same-origin", "X-Frame-Options":"DENY",
    "Content-Security-Policy":"default-src 'none'; img-src 'self'; style-src 'self'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'",
}

def esc(value):
    return html.escape(str(value if value is not None else ""), quote=True)

def stamp():
    return time.strftime("%Y-%m-%d %H:%M", time.localtime())

def db():
    conn=sqlite3.connect(DB)
    conn.row_factory=sqlite3.Row
    conn.execute("PRAGMA foreign_keys=ON")
    return conn

def hashed(password,salt=None):
    salt=salt or secrets.token_bytes(16)
    digest=hashlib.pbkdf2_hmac("sha256",password.encode(),salt,SALT_ROUNDS)
    return salt.hex()+":"+digest.hex()

def matches(password, stored):
    return hmac.compare_digest(hashed(password,bytes.fromhex(stored.split(":")[0])),stored)

def init():
    DB.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
    fd=os.open(DB,os.O_CREAT|os.O_RDWR,0o600);os.close(fd)
    with db() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY,email TEXT UNIQUE NOT NULL, name TEXT NOT NULL, pass TEXT NOT NULL, role TEXT CHECK(role IN ('admin','care')) NOT NULL);
        CREATE TABLE IF NOT EXISTS groups(id INTEGER PRIMARY KEY,name TEXT NOT NULL, address TEXT NOT NULL, description TEXT NOT NULL, date TEXT NOT NULL, announcement TEXT NOT NULL, theme INTEGER NOT NULL, fields TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS sessions(token TEXT PRIMARY KEY, csrf TEXT NOT NULL, user INTEGER REFERENCES users(id), expires INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS applications(id INTEGER PRIMARY KEY, owner INTEGER NOT NULL REFERENCES users(id), grp INTEGER NOT NULL REFERENCES groups(id), submitted TEXT NOT NULL, status TEXT NOT NULL, answers TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS messages(id INTEGER PRIMARY KEY, app INTEGER NOT NULL REFERENCES applications(id), at TEXT NOT NULL, role TEXT NOT NULL, body TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS photos(id INTEGER PRIMARY KEY, grp INTEGER NOT NULL REFERENCES groups(id), caption TEXT NOT NULL, mime TEXT NOT NULL, data BLOB NOT NULL);
        CREATE TABLE IF NOT EXISTS audit(id INTEGER PRIMARY KEY, at TEXT NOT NULL, actor INTEGER NOT NULL REFERENCES users(id), action TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS throttle(key TEXT PRIMARY KEY, start INTEGER NOT NULL, tries INTEGER NOT NULL);
        """)
        if not c.execute("SELECT id FROM groups LIMIT 1").fetchone():
            fields=json.dumps([{"label":"Preferowany termin rozpoczęcia","type":"date","required":True},{"label":"Dodatkowa informacja organizacyjna","type":"textarea","required":False}],ensure_ascii=False)
            for i,(name,desc) in enumerate([("Przedszkole i żłobek integracyjny","Opieka i nauka przez zabawę."),("Terapeutyczny Punkt Przedszkolny","Informacje organizacyjne dla opiekunów."),("Centrum Terapii i Diagnozy Elfi","Konsultacje i informacje o terminach.")]):
                c.execute("INSERT INTO groups(name,address,description,date,announcement,theme,fields) VALUES(?,?,?,?,?,?,?)",(name,"Adres demonstracyjny "+str(i+1),desc,"","Przykładowy komunikat organizacyjny.",i,fields))
        has_admin=c.execute("SELECT 1 FROM users WHERE role='admin'").fetchone()
        if not has_admin:
            password=os.environ.get("ELFIKI_ADMIN_PASSWORD") or secrets.token_urlsafe(17)
            c.execute("INSERT INTO users(email,name,pass,role) VALUES(?,?,?,'admin')",("admin@example.test","Administrator demo",hashed(password)))
            print("Pierwsze uruchomienie. Konto demonstracyjne: admin@example.test",flush=True)
            if not os.environ.get("ELFIKI_ADMIN_PASSWORD"): print("Jednorazowy wydruk hasła: "+password,flush=True)

class Rejected(Exception):
    def __init__(self,status,reason): self.status=status; self.reason=reason

def required(f,key,limit=250,optional=False):
    s=f.get(key,"").strip()
    if (not s and not optional) or len(s)>limit:
        raise Rejected(400,"Sprawdź wymagane pola i długość podanego tekstu.")
    return s

def date_value(value):
    if value:
        try:
            if date.fromisoformat(value).isoformat()!=value:raise ValueError
        except ValueError:raise Rejected(400,"Wprowadź poprawną datę.")
    return value

def new_fields(value):
    rows=[]
    for line in value.splitlines():
        if not line.strip():continue
        parts=[p.strip() for p in line.split("|")]
        if len(parts) not in (3,4) or not parts[0] or len(parts[0])>90 or parts[1] not in TYPES or parts[2] not in ("tak","nie"):
            raise Rejected(400,"Schemat: Etykieta | text/textarea/date/select | tak/nie | opcje wyboru.")
        options=[x.strip() for x in parts[3].split(";") if x.strip()] if len(parts)==4 else []
        if (parts[1]=="select" and (len(options)<2 or len(options)>12 or any(len(x)>90 for x in options) or len(set(options))!=len(options))) or (parts[1]!="select" and options):
            raise Rejected(400,"Lista wyboru musi mieć od 2 do 12 różnych opcji oddzielonych średnikami.")
        if parts[0].casefold() in {x["label"].casefold() for x in rows}:raise Rejected(400,"Etykiety pól nie mogą się powtarzać.")
        rows.append({"label":parts[0],"type":parts[1],"required":parts[2]=="tak","options":options})
    if not 1<=len(rows)<=15:raise Rejected(400,"Formularz musi mieć od 1 do 15 pól.")
    return rows

def file_type(data):
    if len(data)<24 or len(data)>IMAGE_MAX:return None
    if data.startswith(b"\x89PNG\r\n\x1a\n") and data[12:16]==b"IHDR":
        w,h=int.from_bytes(data[16:20],"big"),int.from_bytes(data[20:24],"big")
        return "image/png" if 0<w<=10000 and 0<h<=10000 and w*h<=40_000_000 and b"IEND" in data[-16:] else None
    if data.startswith(b"\xff\xd8\xff") and data.endswith(b"\xff\xd9"):return "image/jpeg"
    if data[:4]==b"RIFF" and data[8:12]==b"WEBP" and int.from_bytes(data[4:8],"little")==len(data)-8 and data[12:16] in (b"VP8 ",b"VP8L",b"VP8X"):return "image/webp"
    return None

def badge(label):return '<span class="badge">'+esc(label)+'</span>'
def txt(label,name,value="",kind="text",limit=250,required=True):
    return f'<label>{esc(label)}<input name="{esc(name)}" type="{kind}" value="{esc(value)}" maxlength="{limit}"'+(' required' if required else '')+'></label>'
def area(label,name,value="",limit=4000,required=False):
    return f'<label>{esc(label)}<textarea name="{esc(name)}" maxlength="{limit}"'+(' required' if required else '')+f'>{esc(value)}</textarea></label>'
def select(label,name,options,chosen="",required=True):
    opts=''.join(f'<option value="{esc(x)}"'+(' selected' if x==chosen else '')+f'>{esc(x)}</option>' for x in options)
    return f'<label>{esc(label)}<select name="{esc(name)}"'+(' required' if required else '')+'><option value="">Wybierz…</option>'+opts+'</select></label>'
def btn(text):return f'<button type="submit">{esc(text)}</button>'
def link(text,url):return f'<a class="button secondary" href="{esc(url)}">{esc(text)}</a>'

class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args):pass
    def response(self,status,content,kind="text/html; charset=utf-8",location=None):
        data=content if isinstance(content,bytes) else content.encode()
        self.send_response(status)
        for k,v in HEADERS.items():self.send_header(k,v)
        self.send_header("Content-Type",kind);self.send_header("Content-Length",str(len(data)))
        if getattr(self,"cookie",None):self.send_header("Set-Cookie",self.cookie)
        if location:self.send_header("Location",location)
        self.end_headers();self.wfile.write(data)
    def redirect(self,path):self.response(303,b"",location=path)
    def session(self,user=None):
        token=secrets.token_urlsafe(32)
        self.csrf=secrets.token_urlsafe(32)
        self.c.execute("DELETE FROM sessions WHERE expires<?",(int(time.time()),))
        self.c.execute("INSERT INTO sessions VALUES(?,?,?,?)",(self.digest(token),self.csrf,user,int(time.time())+28800))
        self.cookie=f"elfiki_session={token}; Path=/; Max-Age=28800; HttpOnly; SameSite=Strict"
        self.token=self.digest(token)
    @staticmethod
    def digest(token):return hashlib.sha256(token.encode()).hexdigest()
    def load_session(self):
        try:
            jar=SimpleCookie(self.headers.get("Cookie","")); token=jar["elfiki_session"].value
        except (KeyError,ValueError):token=""
        self.token=self.digest(token);self.user=None;self.csrf=None
        row=self.c.execute("SELECT * FROM sessions WHERE token=? AND expires>?",(self.token,int(time.time()))).fetchone()
        if row:
            self.csrf=row["csrf"]
            if row["user"]:self.user=self.c.execute("SELECT id,email,name,role FROM users WHERE id=?",(row["user"],)).fetchone()
    def form(self,action,body,text,upload=False):
        if not self.csrf:self.session()
        return f'<form class="stack" method="post" action="{esc(action)}"'+(' enctype="multipart/form-data"' if upload else '')+'>'+f'<input type="hidden" name="csrf" value="{esc(self.csrf)}">'+body+btn(text)+'</form>'
    def page(self,title,body,status=200):
        nav='<a href="/login">Logowanie</a><a href="/register">Rejestracja opiekuna</a>'
        if self.user:
            nav='<a href="/">Start</a>'+('<a href="/admin">Admin</a>' if self.user["role"]=="admin" else '<a href="/opiekun">Opiekun</a>')+self.form("/logout","","Wyloguj")
        self.response(status,f"""<!doctype html><html lang="pl"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>{esc(title)} · Elfiki</title><link rel="stylesheet" href="/style.css"></head><body><header><a class="brand" href="/"><span>✦</span> elfiki.</a><nav aria-label="Menu">{nav}</nav></header><main><p class="eyebrow">Przestrzeń Elfików <span>LOKALNE DEMO</span></p><h1>{esc(title)}</h1>{body}</main><footer><span>✦ &nbsp; Elfiki</span><span>Prototyp offline · Nie wpisuj prawdziwych danych rodzin</span></footer></body></html>""")
    def require(self,role):
        if not self.user or self.user["role"]!=role:raise Rejected(403,"Nie masz dostępu do tej części panelu.")
    def row(self,sql,params):
        item=self.c.execute(sql,params).fetchone()
        if item is None:raise Rejected(404,"Nie znaleziono tej pozycji.")
        return item
    def group(self,idx):return self.row("SELECT * FROM groups WHERE id=?",(idx,))
    def app(self,idx):
        if not self.user:raise Rejected(403,"Zaloguj się, aby otworzyć zgłoszenie.")
        return self.row("SELECT a.*,g.name group_name,u.name owner_name FROM applications a JOIN groups g ON g.id=a.grp JOIN users u ON u.id=a.owner WHERE a.id=? AND (?='admin' OR a.owner=?)",(idx,self.user["role"],self.user["id"]))
    def log(self,action):
        self.c.execute("INSERT INTO audit(at,actor,action) VALUES(?,?,?)",(stamp(),self.user["id"],action))
    def formdata(self):
        try:n=int(self.headers.get("Content-Length","0"))
        except ValueError:raise Rejected(400,"Nieprawidłowe żądanie.")
        if n<1 or n>IMAGE_MAX+20000:raise Rejected(413,"Plik lub formularz jest za duży.")
        ctype=self.headers.get("Content-Type","")
        if "\r" in ctype or "\n" in ctype:raise Rejected(400,"Nieprawidłowy formularz.")
        raw=self.rfile.read(n); form={}; files={}
        try:
            if ctype.split(";")[0].strip()=="application/x-www-form-urlencoded":
                form={key:values[-1] for key,values in parse_qs(raw.decode(),keep_blank_values=True,max_num_fields=40).items()}
            elif ctype.startswith("multipart/form-data;"):
                msg=BytesParser(policy=policy.default).parsebytes(("Content-Type: "+ctype+"\r\nMIME-Version: 1.0\r\n\r\n").encode()+raw)
                for i,part in enumerate(msg.iter_parts()):
                    key=part.get_param("name",header="Content-Disposition")
                    if i>=6 or not key or key in form or key in files:raise ValueError
                    content=part.get_payload(decode=True) or b""
                    if part.get_filename() is not None:files[key]=content
                    else:form[key]=content.decode("utf-8")
            else:raise Rejected(415,"Nieobsługiwany typ formularza.")
        except (UnicodeError,ValueError):raise Rejected(400,"Nieprawidłowy formularz.")
        origin=self.headers.get("Origin")
        if origin and origin!=getattr(self,"expected_origin","http://"+self.headers["Host"]):raise Rejected(403,"Nieprawidłowe źródło żądania.")
        if not self.csrf or not hmac.compare_digest(self.csrf.encode(),form.get("csrf","").encode()):raise Rejected(403,"Formularz wygasł. Wróć do poprzedniej strony i spróbuj ponownie.")
        return form,files
    def throttle(self,key,max_tries):
        now=int(time.time())
        self.c.execute("DELETE FROM throttle WHERE start<?",(now-300,))
        row=self.c.execute("SELECT * FROM throttle WHERE key=?",(key,)).fetchone()
        if row and row["tries"]>=max_tries:raise Rejected(429,"Za dużo prób. Odczekaj pięć minut.")
        self.c.execute("INSERT INTO throttle VALUES(?,?,1) ON CONFLICT(key) DO UPDATE SET tries=tries+1",(key,now))
        self.c.commit()
    def auth(self,action,f):
        email=required(f,"email",200).lower()
        password=f.get("password","")
        if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+",email) or not 1<=len(password)<=128:raise Rejected(400,"Wprowadź poprawny e-mail i hasło.")
        self.throttle(action+":local",20 if action=="login" else 10)
        if action=="login":
            u=self.c.execute("SELECT * FROM users WHERE email=?",(email,)).fetchone()
            encoded=u["pass"] if u else "00"*16+":"+"00"*32
            if not matches(password,encoded) or not u:raise Rejected(401,"E-mail lub hasło nie pasuje.")
        else:
            name=required(f,"name",100)
            if len(password)<10 or not all(re.search(reg,password) for reg in ("[a-z]","[A-Z]","[0-9]","[^A-Za-z0-9]")):
                raise Rejected(400,"Hasło: co najmniej 10 znaków, mała i wielka litera, cyfra oraz znak specjalny.")
            try:self.c.execute("INSERT INTO users(email,name,pass,role) VALUES(?,?,?,'care')",(email,name,hashed(password)))
            except sqlite3.IntegrityError:raise Rejected(409,"Konto z takim adresem już istnieje.")
            u=self.row("SELECT * FROM users WHERE email=?",(email,))
        self.c.execute("DELETE FROM sessions WHERE token=?",(self.token,))
        self.session(u["id"])
        self.redirect("/admin" if u["role"]=="admin" else "/opiekun")
    def run(self,method):
        port=self.server.server_port
        if self.headers.get("Host") not in (f"127.0.0.1:{port}",f"localhost:{port}","127.0.0.1","localhost"):
            return self.response(403,"Uruchom aplikację lokalnie.", "text/plain; charset=utf-8")
        try:
            with db() as self.c:
                self.load_session(); path=urlsplit(self.path).path
                if method=="POST":
                    f,files=self.formdata();self.post(path,f,files)
                else:self.get(path)
        except Rejected as e:
            with db() as self.c:
                self.page("Nie udało się wykonać operacji",f'<div class="notice">{esc(e.reason)}</div><p>{link("Wróć na start","/")}</p>',e.status)
        except (BrokenPipeError,ConnectionResetError):pass
    def do_GET(self):self.run("GET")
    def do_POST(self):self.run("POST")
    def get(self,path):
        if path=="/style.css":return self.response(200,(ROOT/"style.css").read_bytes(),"text/css; charset=utf-8")
        if path=="/":
            dest="/admin" if self.user and self.user["role"]=="admin" else "/opiekun" if self.user else "/login"
            return self.page("Dobry dzień w Elfikach",'<section class="hero"><h2>Jedna przestrzeń, dwa panele</h2><p>Treści placówek, zgłoszenia i komunikacja z opiekunami. To osobny prototyp, który niczego nie publikuje.</p>'+link("Otwórz swój panel",dest)+'</section>')
        if path in ("/login","/register"):
            reg=path=="/register"
            body=(txt("Imię i nazwisko opiekuna","name",limit=100) if reg else "")+txt("E-mail","email",kind="email",limit=200)+txt("Hasło","password",kind="password",limit=128)
            if reg:body+='<p class="hint">Minimum 10 znaków: użyj małej i wielkiej litery, cyfry i znaku specjalnego.</p>'
            return self.page("Konto opiekuna" if reg else "Zaloguj się",'<section class="card narrow">'+self.form(path,body,"Zarejestruj" if reg else "Zaloguj")+'</section>')
        if path=="/admin":
            self.require("admin")
            groups=self.c.execute("SELECT * FROM groups ORDER BY id").fetchall()
            apps=self.c.execute("SELECT a.id,a.status,g.name,u.name owner_name FROM applications a JOIN groups g ON a.grp=g.id JOIN users u ON a.owner=u.id ORDER BY a.id DESC LIMIT 100").fetchall()
            audit=self.c.execute("SELECT a.at,a.action,u.name FROM audit a JOIN users u ON u.id=a.actor ORDER BY a.id DESC LIMIT 15").fetchall()
            cards=''.join(f'<article class="card theme{g["theme"]}"><h3>{esc(g["name"])}</h3><p>{esc(g["address"])}</p>{link("Edytuj grupę","/admin/grupa/"+str(g["id"]))}</article>' for g in groups)
            queue=''.join(f'<li>{link("Zgłoszenie "+str(a["id"]),"/zgloszenie/"+str(a["id"]))}<span>{esc(a["name"])} · {esc(a["owner_name"])}</span>{badge(a["status"])}</li>' for a in apps)
            trail=''.join(f'<li><span>{esc(a["at"])} · {esc(a["name"])}</span><strong>{esc(a["action"])}</strong></li>' for a in audit)
            return self.page("Panel administratora",'<div class="summary"><div><strong>'+str(len(groups))+'</strong> przestrzenie</div><div><strong>'+str(self.c.execute("SELECT count(*) FROM applications").fetchone()[0])+'</strong> zgłoszeń</div></div><h2>Treści według grup</h2><div class="grid">'+cards+'</div><h2>Kolejka zgłoszeń</h2><ul class="list">'+(queue or '<li>Nie ma jeszcze zgłoszeń.</li>')+'</ul><h2>Ostatnie zmiany</h2><ul class="list">'+(trail or '<li>Brak zapisanych zmian.</li>')+'</ul>')
        if m:=re.fullmatch(r"/admin/grupa/([1-9]\d{0,8})",path):
            self.require("admin");g=self.group(int(m[1]));i=str(g["id"])
            items=json.loads(g["fields"])
            schema="\n".join(f"{r['label']} | {r['type']} | "+("tak" if r["required"] else "nie")+(" | "+"; ".join(r.get("options",[])) if r.get("options") else "") for r in items)
            details=txt("Nazwa grupy","name",g["name"],limit=120)+txt("Adres","address",g["address"])+txt("Najbliższy termin","date",g["date"],kind="date",required=False)+area("Opis strony","description",g["description"],required=True)+area("Komunikat dla opiekunów","announcement",g["announcement"])
            fields=area("Pola formularza (po jednym wierszu)","fields",schema,3000,True)+'<p class="hint">Etykieta | typ | wymagane (tak/nie). Typy: text, textarea, date, select. Dla select dodaj czwartą kolumnę z opcjami, np. Rano; Po południu.</p>'
            pics=self.c.execute("SELECT id,caption FROM photos WHERE grp=? ORDER BY id DESC",(i,)).fetchall()
            photos=''.join(f'<article class="card"><img src="/zdjecie/{p["id"]}" alt="{esc(p["caption"])}" loading="lazy">'+self.form("/admin/zdjecie/"+str(p["id"])+"/opis",txt("Podpis","caption",p["caption"],limit=150),"Zapisz podpis")+self.form("/admin/zdjecie/"+str(p["id"])+"/usun","","Usuń zdjęcie")+'</article>' for p in pics)
            uploader=txt("Podpis zdjęcia","caption",limit=150)+'<label>Zdjęcie PNG, JPEG lub WebP do 2 MB<input type="file" name="image" accept="image/png,image/jpeg,image/webp" required></label>'
            return self.page(g["name"],link("Wróć do panelu","/admin")+'<div class="split"><section class="card"><h2>Opis, data i adres</h2>'+self.form(path,details,"Zapisz treść")+'</section><section class="card"><h2>Formularz zgłoszeń</h2>'+self.form(path+"/pola",fields,"Zapisz formularz")+'</section></div><h2>Zdjęcia grupy</h2><section class="card">'+self.form(path+"/zdjecia",uploader,"Dodaj zdjęcie",True)+'</section><div class="grid">'+photos+'</div>')
        if path=="/opiekun":
            self.require("care")
            groups=self.c.execute("SELECT * FROM groups ORDER BY id").fetchall()
            cards=''.join(f'<article class="card theme{g["theme"]}"><h3>{esc(g["name"])}</h3><p>{esc(g["description"])}</p>{link("Informacje i formularz","/opiekun/grupa/"+str(g["id"]))}</article>' for g in groups)
            apps=self.c.execute("SELECT a.id,a.submitted,a.status,g.name FROM applications a JOIN groups g ON a.grp=g.id WHERE owner=? ORDER BY a.id DESC",(self.user["id"],)).fetchall()
            queue=''.join(f'<li>{link("Zgłoszenie "+str(a["id"]),"/zgloszenie/"+str(a["id"]))}<span>{esc(a["name"])} · {esc(a["submitted"])}</span>{badge(a["status"])}</li>' for a in apps)
            return self.page("Panel opiekuna",f'<section class="hero"><h2>Cześć, {esc(self.user["name"])}!</h2><p>Wybierz przestrzeń, aby sprawdzić informacje i otworzyć jej formularz.</p></section><h2>Informacje według grup</h2><div class="grid">{cards}</div><h2>Moje zgłoszenia</h2><ul class="list">'+(queue or '<li>Nie masz jeszcze zgłoszeń.</li>')+'</ul>')
        if m:=re.fullmatch(r"/opiekun/grupa/([1-9]\d{0,8})",path):
            self.require("care");g=self.group(int(m[1]))
            fields=[]
            schemahash=hashlib.sha256(g["fields"].encode()).hexdigest()
            for n,r in enumerate(json.loads(g["fields"])):
                k="field"+str(n);label=r["label"]+(" *" if r["required"] else "")
                fields.append(select(label,k,r["options"],required=r["required"]) if r["type"]=="select" else area(label,k,limit=1200,required=r["required"]) if r["type"]=="textarea" else txt(label,k,kind=r["type"],limit=300,required=r["required"]))
            pics=self.c.execute("SELECT id,caption FROM photos WHERE grp=? ORDER BY id DESC",(g["id"],)).fetchall()
            photos=''.join(f'<figure><img src="/zdjecie/{p["id"]}" alt="{esc(p["caption"])}"><figcaption>{esc(p["caption"])}</figcaption></figure>' for p in pics)
            return self.page(g["name"],link("Moje zgłoszenia","/opiekun")+f'<section class="hero theme{g["theme"]}"><p>{esc(g["description"])}</p><p><strong>Adres:</strong> {esc(g["address"])}</p><p><strong>Termin:</strong> {esc(g["date"] or "nieustalony")}</p></section><div class="split"><section class="card"><h2>Komunikat grupy</h2><p>{esc(g["announcement"] or "Brak komunikatów.")}</p><div class="photos">{photos}</div></section><section class="card"><h2>Zgłoszenie do grupy</h2><p class="hint">Tryb demonstracyjny. Wprowadź tylko dane fikcyjne. * pole wymagane</p>'+self.form(path,'<input type="hidden" name="schema" value="'+schemahash+'">'+''.join(fields),"Złóż zgłoszenie")+'</section></div>')
        if m:=re.fullmatch(r"/zdjecie/([1-9]\d{0,8})",path):
            if not self.user:raise Rejected(403,"Zaloguj się, aby zobaczyć zdjęcie.")
            p=self.row("SELECT mime,data FROM photos WHERE id=?",(int(m[1]),));return self.response(200,p["data"],p["mime"])
        if m:=re.fullmatch(r"/zgloszenie/([1-9]\d{0,8})",path):
            a=self.app(int(m[1]));admin=self.user["role"]=="admin"
            answers=''.join(f'<dt>{esc(k)}</dt><dd>{esc(v or "—")}</dd>' for k,v in json.loads(a["answers"]))
            msgs=self.c.execute("SELECT * FROM messages WHERE app=? ORDER BY id",(a["id"],)).fetchall()
            chat=''.join(f'<li><strong>{esc("Administracja" if x["role"]=="admin" else "Opiekun")} · {esc(x["at"])}</strong><p>{esc(x["body"])}</p></li>' for x in msgs)
            status=self.form(path+"/status",select("Status","status",STATUSES,a["status"]),"Zapisz status") if admin else ""
            return self.page("Zgłoszenie "+m[1],link("Wróć do panelu","/admin" if admin else "/opiekun")+'<div class="split"><section class="card"><h2>'+esc(a["group_name"])+'</h2>'+badge(a["status"])+f'<p>{esc(a["submitted"])} · {esc(a["owner_name"])}</p><dl>{answers}</dl>'+status+'</section><section class="card"><h2>Wiadomości</h2><ul class="list chat">'+(chat or '<li>Nie ma jeszcze wiadomości.</li>')+'</ul>'+self.form(path+"/wiadomosc",area("Treść wiadomości","body",limit=2000,required=True),"Wyślij")+'</section></div>')
        raise Rejected(404,"Nie znaleziono tej strony.")
    def post(self,path,f,files):
        if path in ("/login","/register"):return self.auth(path[1:],f)
        if path=="/logout":
            self.c.execute("DELETE FROM sessions WHERE token=?",(self.token,))
            self.cookie="elfiki_session=; Path=/; Max-Age=0; HttpOnly; SameSite=Strict"
            return self.redirect("/")
        if m:=re.fullmatch(r"/admin/grupa/([1-9]\d{0,8})(/pola|/zdjecia)?",path):
            self.require("admin");g=self.group(int(m[1]));i=g["id"];mode=m[2]
            if mode=="/pola":
                value=new_fields(required(f,"fields",3000))
                self.c.execute("UPDATE groups SET fields=? WHERE id=?",(json.dumps(value,ensure_ascii=False),i));self.log("Zmieniono formularz grupy "+str(i))
            elif mode=="/zdjecia":
                caption=required(f,"caption",150);data=files.get("image",b"");mime=file_type(data)
                if mime is None:raise Rejected(400,"Dodaj poprawne zdjęcie PNG, JPEG lub WebP do 2 MB.")
                if self.c.execute("SELECT count(*) FROM photos WHERE grp=?",(i,)).fetchone()[0]>=15:raise Rejected(400,"Limit zdjęć: maksymalnie 15 na grupę.")
                self.c.execute("INSERT INTO photos(grp,caption,mime,data) VALUES(?,?,?,?)",(i,caption,mime,data));self.log("Dodano zdjęcie grupy "+str(i))
            else:
                values=(required(f,"name",120),required(f,"address"),required(f,"description",4000),date_value(required(f,"date",10,True)),required(f,"announcement",4000,True),i)
                self.c.execute("UPDATE groups SET name=?,address=?,description=?,date=?,announcement=? WHERE id=?",values);self.log("Zmieniono treść grupy "+str(i))
            return self.redirect("/admin/grupa/"+str(i))
        if m:=re.fullmatch(r"/admin/zdjecie/([1-9]\d{0,8})/(opis|usun)",path):
            self.require("admin")
            p=self.row("SELECT id,grp FROM photos WHERE id=?",(int(m[1]),))
            if m[2]=="opis":self.c.execute("UPDATE photos SET caption=? WHERE id=?",(required(f,"caption",150),p["id"]));self.log("Zmieniono podpis zdjęcia "+m[1])
            else:self.c.execute("DELETE FROM photos WHERE id=?",(p["id"],));self.log("Usunięto zdjęcie "+m[1])
            return self.redirect("/admin/grupa/"+str(p["grp"]))
        if m:=re.fullmatch(r"/opiekun/grupa/([1-9]\d{0,8})",path):
            self.require("care");g=self.group(int(m[1]));rows=json.loads(g["fields"]);answers=[]
            if f.get("schema")!=hashlib.sha256(g["fields"].encode()).hexdigest():raise Rejected(409,"Formularz został zmieniony. Załaduj stronę grupy ponownie.")
            for n,r in enumerate(rows):
                value=required(f,"field"+str(n),1200 if r["type"]=="textarea" else 300,not r["required"])
                if r["type"]=="date":date_value(value)
                if r["type"]=="select" and value and value not in r["options"]:raise Rejected(400,"Wybierz wartość z listy.")
                answers.append((r["label"],value))
            cur=self.c.execute("INSERT INTO applications(owner,grp,submitted,status,answers) VALUES(?,?,?,?,?)",(self.user["id"],g["id"],stamp(),STATUSES[0],json.dumps(answers,ensure_ascii=False)));return self.redirect("/zgloszenie/"+str(cur.lastrowid))
        if m:=re.fullmatch(r"/zgloszenie/([1-9]\d{0,8})/(status|wiadomosc)",path):
            a=self.app(int(m[1]))
            if m[2]=="status":
                self.require("admin")
                status=required(f,"status")
                if status not in STATUSES:raise Rejected(400,"Wybierz poprawny status.")
                self.c.execute("UPDATE applications SET status=? WHERE id=?",(status,a["id"]));self.log("Zmieniono status zgłoszenia "+m[1])
            else:
                value=required(f,"body",2000)
                self.c.execute("INSERT INTO messages(app,at,role,body) VALUES(?,?,?,?)",(a["id"],stamp(),self.user["role"],value))
            return self.redirect("/zgloszenie/"+m[1])
        raise Rejected(404,"Nie znaleziono tej operacji.")

def main():
    global DB
    parser=argparse.ArgumentParser(description="Uruchom lokalne demo Elfiki")
    parser.add_argument("--db",type=Path,default=ROOT/"dane"/"elfiki.sqlite")
    parser.add_argument("--port",type=int,default=8766)
    parser.add_argument("--reset-admin",action="store_true",help="Wylosuj nowe hasło dla konta demo i unieważnij jego sesje.")
    args=parser.parse_args(); DB=args.db.resolve();init()
    if args.reset_admin:
        pw=secrets.token_urlsafe(17)
        with db() as c:
            c.execute("UPDATE users SET pass=? WHERE email=? AND role='admin'",(hashed(pw),"admin@example.test"))
            c.execute("DELETE FROM sessions WHERE user IN (SELECT id FROM users WHERE role='admin')")
        print("Nowe hasło admin@example.test: "+pw,flush=True)
        return
    server=ThreadingHTTPServer(("127.0.0.1",args.port),Handler)
    print(f"Elfiki offline: http://127.0.0.1:{server.server_port}/",flush=True)
    try:server.serve_forever()
    except KeyboardInterrupt:pass
    finally:server.server_close()
if __name__=="__main__":main()
