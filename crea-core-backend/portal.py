#!/usr/bin/env python3
"""Lokalny portal testowy CREA CORE. Nie przyjmuje danych produkcyjnych."""
import argparse
import hashlib
import hmac
import html
import os
import re
import secrets
import sqlite3
import time
from http.cookies import CookieError, SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

ESC = html.escape
BASE = Path(__file__).parent
CATEGORIES = ("Program", "Aplikacja", "Gra", "Szablon", "Skrypt", "Integracja", "Materiały")
STATES = {"pending": "Oczekuje", "approved": "Zatwierdzone", "rejected": "Odrzucone"}
SCHEMA = """
CREATE TABLE IF NOT EXISTS member(
 id INTEGER PRIMARY KEY, email TEXT UNIQUE NOT NULL, password TEXT NOT NULL,
 role TEXT NOT NULL DEFAULT 'member' CHECK(role IN ('member','admin')),
 verified INTEGER NOT NULL DEFAULT 0, nickname TEXT NOT NULL DEFAULT '');
CREATE TABLE IF NOT EXISTS session(
 token TEXT PRIMARY KEY, uid INTEGER REFERENCES member(id) ON DELETE CASCADE,
 csrf TEXT NOT NULL, answer TEXT NOT NULL, expiry INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS code(
 email TEXT NOT NULL, purpose TEXT NOT NULL, uid INTEGER NOT NULL REFERENCES member(id),
 digest TEXT NOT NULL, expiry INTEGER NOT NULL, PRIMARY KEY(email,purpose));
CREATE TABLE IF NOT EXISTS throttle(bucket TEXT PRIMARY KEY, count INTEGER NOT NULL, expiry INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS entry(
 id INTEGER PRIMARY KEY, uid INTEGER NOT NULL REFERENCES member(id), title TEXT NOT NULL,
 category TEXT NOT NULL, description TEXT NOT NULL, state TEXT NOT NULL DEFAULT 'pending',
 comment TEXT NOT NULL DEFAULT '', created INTEGER NOT NULL, updated INTEGER);
"""

def hash_password(password):
    salt = secrets.token_hex(16)
    return salt + "$" + hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), n=2**15, r=8, p=1, maxmem=67108864).hex()

def matches(password, stored):
    salt, digest = stored.split("$", 1)
    actual = hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), n=2**15, r=8, p=1, maxmem=67108864)
    return hmac.compare_digest(actual.hex(), digest)

def acceptable(password):
    return 12 <= len(password) <= 128 and any(c.isalpha() for c in password) and any(c.isdigit() for c in password)

def address(value):
    value = value.strip().lower()
    return value if re.fullmatch(r"[a-z0-9][a-z0-9_.+-]{0,62}@[a-z0-9-]{1,63}\.test", value) else None

def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()

def select(options):
    return "".join(f'<option>{ESC(x)}</option>' for x in options)

def field(name, title, typ="text", other=""):
    return f'<label>{title}<input name="{name}" type="{typ}" {other} required></label>'

def textarea(name, title, length, required=True):
    return f'<label>{title}<textarea name="{name}" maxlength="{length}" {"required" if required else ""}></textarea></label>'

def connect(path):
    conn = sqlite3.connect(path, timeout=5)
    conn.execute("PRAGMA foreign_keys=ON")
    conn.row_factory = sqlite3.Row
    return conn

class App(BaseHTTPRequestHandler):
    server_version = "CreaCoreLocal/1.0"
    sys_version = ""

    def log_message(self, fmt, *args):
        # Nie zapisuj danych formularzy, tokenów ani adresów w dzienniku HTTP.
        return

    def do_GET(self):
        self.handle_request(False)

    def do_POST(self):
        self.handle_request(True)

    def reply(self, body="", status=200, location=None, content="text/html; charset=utf-8"):
        payload = body.encode()
        if getattr(self,"db",None):
            self.db.commit()
        self.send_response(status)
        self.send_header("Content-Type", content)
        self.send_header("Content-Length", str(len(payload)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Security-Policy", "default-src 'none'; style-src 'self'; form-action 'self'; base-uri 'none'; frame-ancestors 'none'")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        if getattr(self, "new_cookie", None):
            value, age = self.new_cookie
            self.send_header("Set-Cookie", f"crea={value}; Path=/; Max-Age={age}; HttpOnly; SameSite=Strict")
        if location:
            self.send_header("Location", location)
        self.end_headers()
        if payload:
            self.wfile.write(payload)

    def page(self, title, body, status=200):
        if self.user:
            links = '<a href="/profil">Profil</a><a href="/zgloszenia">Moje zgłoszenia</a>'
            if self.user["role"] == "admin":
                links += '<a href="/admin">Moderacja</a>'
            links += self.form("/wyloguj", "", "Wyloguj")
        else:
            links = '<a href="/rejestracja">Zarejestruj</a><a href="/logowanie">Zaloguj</a>'
        self.reply(f'''<!doctype html><html lang="pl"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{ESC(title)} · CREA CORE</title><link rel="stylesheet" href="/styl.css"><header><a href="/">CREA CORE</a><nav aria-label="Konto">{links}</nav></header><main><p class="badge">LOKALNA WERSJA TESTOWA · WYŁĄCZNIE PRZYKŁADOWE DANE</p><h1>{ESC(title)}</h1>{body}</main></html>''', status)

    def form(self, action, body, button, guard=False):
        assert self.sess
        if guard:
            left, right = self.sess["answer"].split("+")
            body += f'<div class="trap" aria-hidden="true"><label>Witryna<input name="website" tabindex="-1" autocomplete="off"></label></div>{field("answer", f"Sprawdzenie: {left} + {right} = ?", other="inputmode=numeric maxlength=2")}'
        return f'<form action="{action}" method="post"><input type="hidden" name="csrf" value="{self.sess["csrf"]}">{body}<button>{button}</button></form>'

    def redirect(self, path):
        self.reply(status=303, location=path)

    def notice(self, value, status=400):
        self.page("Sprawdź dane", f"<p>{ESC(value)}</p><p><a href=\"/\">Wróć do portalu</a></p>", status)

    def session(self, uid=None):
        token = secrets.token_urlsafe(34)
        age = 8*3600 if uid else 3600
        self.db.execute("INSERT INTO session VALUES(?,?,?,?,?)", (digest(token), uid, secrets.token_urlsafe(28), f"{secrets.randbelow(8)+1}+{secrets.randbelow(8)+1}", int(time.time())+age))
        self.sess = self.db.execute("SELECT * FROM session WHERE token=?", (digest(token),)).fetchone()
        self.new_cookie = (token, age)

    def load_session(self):
        try:
            jar = SimpleCookie(self.headers.get("Cookie", ""))
            token = jar["crea"].value
            if len(token) != 46:
                return
            self.sess = self.db.execute("SELECT * FROM session WHERE token=? AND expiry>?", (digest(token), int(time.time()))).fetchone()
        except (CookieError, KeyError, ValueError):
            return
        if self.sess and self.sess["uid"]:
            self.user = self.db.execute("SELECT * FROM member WHERE id=? AND verified=1", (self.sess["uid"],)).fetchone()

    def handle_request(self, post):
        path = urlsplit(self.path).path
        self.user = self.sess = self.new_cookie = None
        if self.headers.get("Host", "") not in self.server.hosts:
            self.reply("Nieprawidłowy adres portalu.", 400)
            return
        if path == "/styl.css" and not post:
            self.reply((BASE/"styl.css").read_text(), content="text/css; charset=utf-8")
            return
        con = connect(self.server.db_path)
        try:
            with con:
                self.db = con
                self.load_session()
                if not post:
                    if not self.sess:
                        self.session()
                    self.route(path)
                    return
                origin = self.headers.get("Origin")
                if origin and origin != "http://" + self.headers["Host"]:
                    self.reply("Żądanie spoza portalu.", 403)
                    return
                if self.headers.get("Sec-Fetch-Site") == "cross-site":
                    self.reply("Żądanie spoza portalu.", 403)
                    return
                try:
                    size = int(self.headers.get("Content-Length", "0"))
                    if not 0 < size <= 8192 or self.headers.get_content_type() != "application/x-www-form-urlencoded":
                        raise ValueError
                    parsed = parse_qs(self.rfile.read(size).decode(), keep_blank_values=True, max_num_fields=16)
                    if any(len(v) != 1 for v in parsed.values()):
                        raise ValueError
                    self.data = {k:v[0] for k,v in parsed.items()}
                except (ValueError, UnicodeDecodeError):
                    self.reply("Nieprawidłowy formularz.", 400)
                    return
                if not self.sess or not hmac.compare_digest(self.data.get("csrf", "").encode(), self.sess["csrf"].encode()):
                    self.reply("Formularz wygasł. Wróć i otwórz go ponownie.", 403)
                    return
                self.post(path)
        finally:
            con.close()

    def controlled(self, scope, limit=8, period=600, account=""):
        now = int(time.time())
        key = digest(scope + ":" + self.client_address[0] + ":" + account)
        self.db.execute("DELETE FROM throttle WHERE expiry<=?", (now,))
        self.db.execute("INSERT INTO throttle VALUES(?,1,?) ON CONFLICT(bucket) DO UPDATE SET count=count+1", (key, now+period))
        count = self.db.execute("SELECT count FROM throttle WHERE bucket=?", (key,)).fetchone()[0]
        if count > limit:
            self.notice("Za dużo prób. Odczekaj kilka minut.", 429)
            return False
        return True

    def guard(self):
        stored = [int(x) for x in self.sess["answer"].split("+")]
        if self.data.get("website", "").strip() or self.data.get("answer", "").strip() != str(sum(stored)):
            self.notice("Sprawdzenie nie powiodło się. Spróbuj ponownie.")
            return False
        self.db.execute("UPDATE session SET answer=? WHERE token=?", (f"{secrets.randbelow(8)+1}+{secrets.randbelow(8)+1}", self.sess["token"]))
        return True

    def send_code(self, email, purpose, uid):
        value = f"{secrets.randbelow(100_000_000):08}"
        # HMAC z lokalnym kluczem chroni krótkie kody przed zgadywaniem z samej kopii bazy.
        stamp = hmac.new(self.server.mail_key, f"{purpose}:{email}:{value}".encode(), hashlib.sha256).hexdigest()
        self.db.execute("INSERT OR REPLACE INTO code VALUES(?,?,?,?,?)", (email,purpose,uid,stamp,int(time.time())+900))
        fd = os.open(self.server.outbox, os.O_APPEND | os.O_CREAT | os.O_WRONLY, 0o600)
        with os.fdopen(fd, "a") as out:
            out.write(f"{purpose} | {email} | {value}\n")

    def get_code(self, email, purpose):
        value = self.data.get("code", "")
        if not re.fullmatch(r"[0-9]{8}", value):
            return None
        row = self.db.execute("SELECT * FROM code WHERE email=? AND purpose=? AND expiry>?", (email,purpose,int(time.time()))).fetchone()
        stamp = hmac.new(self.server.mail_key, f"{purpose}:{email}:{value}".encode(), hashlib.sha256).hexdigest()
        return row if row and hmac.compare_digest(row["digest"],stamp) else None

    def route(self, path):
        email = field("email", "Adres testowy (np. osoba@example.test)", "email", 'maxlength=128 autocomplete="username"')
        password = field("password", "Hasło", "password", 'maxlength=128 autocomplete="current-password"')
        if path == "/":
            self.page("Konta i moderacja", '<p>Rejestracja, potwierdzanie adresu, profil i zgłoszenia do moderacji. Ten portal działa tylko na komputerze testującym. Kody trafiają do lokalnej skrzynki testowej, a nie do prawdziwej poczty.</p><p>Zgłoszenie nie publikuje pliku. Zatwierdzona zostaje tylko jego wizytówka.</p><p><a href="/spis">Zatwierdzony spis zgłoszeń</a></p>')
        elif path == "/rejestracja":
            if self.user:
                self.redirect("/profil"); return
            self.page("Załóż konto", "<p>Hasło: 12–128 znaków, przynajmniej jedna litera i jedna cyfra.</p>" + self.form(path,email+field("password","Nowe hasło","password",'minlength=12 maxlength=128 autocomplete="new-password"')+field("repeat","Powtórz hasło","password",'minlength=12 maxlength=128 autocomplete="new-password"'), "Zarejestruj", True))
        elif path == "/logowanie":
            if self.user:
                self.redirect("/profil"); return
            self.page("Zaloguj", self.form(path,email+password,"Zaloguj",True) + '<p><a href="/potwierdzenie">Potwierdź lub wyślij ponownie kod</a></p>')
        elif path == "/potwierdzenie":
            self.page("Potwierdź adres", "<p>Kod z lokalnej skrzynki testowej jest ważny 15 minut.</p>" + self.form(path,email+field("code","Ośmiocyfrowy kod",other="inputmode=numeric maxlength=8"),"Potwierdź adres")+self.form("/ponow",email,"Wygeneruj nowy kod",True))
        elif path == "/spis":
            rows=self.db.execute("SELECT title,category,description FROM entry WHERE state='approved' ORDER BY updated DESC").fetchall()
            self.page("Zatwierdzony spis", ''.join(f'<article><h2>{ESC(r["title"])}</h2><p>{ESC(r["category"])}</p><p>{ESC(r["description"])}</p></article>' for r in rows) or "<p>Nie ma jeszcze zatwierdzonych pozycji.</p>")
        elif path in ("/profil","/zgloszenia","/admin"):
            if not self.user:
                self.redirect("/logowanie")
            elif path == "/profil":
                self.profile()
            elif path == "/zgloszenia":
                self.submissions()
            else:
                self.admin()
        else:
            self.notice("Nie znaleziono tej strony.",404)

    def post(self, path):
        d = self.data
        email = address(d.get("email", ""))
        password = d.get("password", "")
        uid = self.user["id"] if self.user else None
        if path == "/rejestracja":
            if self.user:
                self.redirect("/profil"); return
            if not self.controlled("register", 8) or not self.guard():
                return
            if not email or not acceptable(password) or not hmac.compare_digest(password.encode(), d.get("repeat","").encode()):
                self.notice("Użyj adresu w domenie .test oraz zgodnych, 12–128 znakowych haseł z literą i cyfrą.")
                return
            inserted = self.db.execute("INSERT OR IGNORE INTO member(email,password) VALUES(?,?)",(email,hash_password(password)))
            if inserted.rowcount:
                self.send_code(email,"registration",inserted.lastrowid)
            self.redirect("/potwierdzenie")
        elif path == "/logowanie":
            if self.user:
                self.redirect("/profil"); return
            if not self.controlled("login",10) or not self.controlled("login-address",6,account=email or "") or not self.guard():
                return
            user = self.db.execute("SELECT id,password,verified FROM member WHERE email=?",(email,)).fetchone()
            checked = matches(password[:128],user["password"] if user else self.server.dummy)
            if not user or not user["verified"] or not checked or len(password) > 128:
                self.notice("Nie udało się zalogować. Sprawdź dane i potwierdzenie adresu."); return
            self.db.execute("DELETE FROM session WHERE token=?",(self.sess["token"],))
            self.session(user["id"])
            self.redirect("/profil")
        elif path == "/potwierdzenie":
            if not self.controlled("verify",10) or not self.controlled("verify-address",5,account=email or ""):
                return
            row = self.get_code(email,"registration")
            if not row:
                self.notice("Kod jest nieprawidłowy lub wygasł."); return
            self.db.execute("UPDATE member SET verified=1 WHERE id=? AND email=?",(row["uid"],email))
            self.db.execute("DELETE FROM code WHERE email=? AND purpose='registration'",(email,))
            self.redirect("/logowanie")
        elif path == "/ponow":
            if not self.controlled("resend",6) or not self.controlled("resend-address",2,account=email or "") or not self.guard():
                return
            user = self.db.execute("SELECT id FROM member WHERE email=? AND verified=0",(email,)).fetchone()
            if user:
                self.send_code(email,"registration",user["id"])
            self.page("Kod potwierdzający", '<p>Jeśli pasujące konto czeka na potwierdzenie, nowy kod trafił do lokalnej skrzynki testowej.</p><a href="/potwierdzenie">Wpisz kod</a>')
        elif not uid:
            self.notice("Ta czynność wymaga zalogowania.",403)
        elif path == "/wyloguj":
            self.db.execute("DELETE FROM session WHERE token=?",(self.sess["token"],))
            self.new_cookie = ("",0)
            self.redirect("/")
        elif path == "/profil/nazwa":
            nickname = d.get("nickname","").strip()
            if len(nickname)>60:
                self.notice("Nazwa może mieć najwyżej 60 znaków."); return
            self.db.execute("UPDATE member SET nickname=? WHERE id=?",(nickname,uid))
            self.redirect("/profil")
        elif path == "/profil/haslo":
            if not self.controlled("profile-password",5,account=str(uid)):
                return
            new = d.get("new","")
            if not acceptable(new) or new != d.get("repeat") or not self.current_password(password):
                self.notice("Sprawdź aktualne hasło i warunki nowego hasła."); return
            self.db.execute("UPDATE member SET password=? WHERE id=?",(hash_password(new),uid))
            self.db.execute("DELETE FROM session WHERE uid=?",(uid,))
            self.db.execute("DELETE FROM code WHERE uid=?",(uid,))
            self.session(uid)
            self.redirect("/profil")
        elif path == "/profil/adres":
            if not self.controlled("profile-email",5,account=str(uid)):
                return
            if not email or email == self.user["email"] or not self.current_password(password) or self.db.execute("SELECT 1 FROM member WHERE email=?",(email,)).fetchone():
                self.notice("Sprawdź nowy adres testowy i aktualne hasło."); return
            self.db.execute("DELETE FROM code WHERE uid=? AND purpose='email-change'",(uid,))
            # Nie pozwól innemu kontu zastąpić kodu aktywnej zmiany dla tego samego adresu.
            occupied=self.db.execute("SELECT 1 FROM code WHERE email=? AND purpose='email-change' AND expiry>?",(email,int(time.time()))).fetchone()
            if occupied:
                self.notice("Ten adres nie jest obecnie dostępny."); return
            self.send_code(email,"email-change",uid)
            self.redirect("/profil#potwierdz-adres")
        elif path == "/profil/potwierdz-adres":
            if not self.controlled("profile-verify",7,account=str(uid)):
                return
            row = self.get_code(email,"email-change")
            if not row or row["uid"] != uid or not self.current_password(password) or self.db.execute("SELECT 1 FROM member WHERE email=?",(email,)).fetchone():
                self.notice("Sprawdź adres, aktualne hasło i kod."); return
            self.db.execute("UPDATE member SET email=? WHERE id=?",(email,uid))
            self.db.execute("DELETE FROM code WHERE uid=?",(uid,))
            self.db.execute("DELETE FROM session WHERE uid=?",(uid,))
            self.session(uid)
            self.redirect("/profil")
        elif path == "/zgloszenia":
            if not self.controlled("entries",10,account=str(uid)):
                return
            title, desc, cat = d.get("title","").strip(),d.get("description","").strip(),d.get("category","")
            if not 3<=len(title)<=100 or not 12<=len(desc)<=1400 or cat not in CATEGORIES:
                self.notice("Uzupełnij tytuł, kategorię i opis."); return
            self.db.execute("INSERT INTO entry(uid,title,category,description,created) VALUES(?,?,?,?,?)",(uid,title,cat,desc,int(time.time())))
            self.redirect("/zgloszenia")
        elif path == "/admin/decyzja":
            if self.user["role"]!="admin":
                self.notice("Ta strona jest tylko dla administratora.",403); return
            eid,state,comment=d.get("id",""),d.get("state",""),d.get("comment","").strip()
            if not re.fullmatch(r"[0-9]{1,10}",eid) or state not in ("approved","rejected") or len(comment)>600:
                self.notice("Sprawdź decyzję i notatkę."); return
            row=self.db.execute("UPDATE entry SET state=?,comment=?,updated=? WHERE id=? AND state='pending' AND uid<>?",(state,comment,int(time.time()),int(eid),uid))
            if row.rowcount!=1:
                self.notice("Pozycja nie oczekuje już na decyzję lub należy do Ciebie.",409); return
            self.redirect("/admin")
        else:
            self.notice("Nie znaleziono tej strony.",404)

    def current_password(self,pw):
        return 12 <= len(pw) <=128 and matches(pw,self.user["password"])

    def profile(self):
        old = field("password","Aktualne hasło","password",'maxlength=128 autocomplete="current-password"')
        addr = field("email","Nowy adres testowy","email","maxlength=128")
        name=ESC(self.user["nickname"],quote=True)
        edit=self.form("/profil/nazwa",f'<label>Nazwa wyświetlana<input name="nickname" value="{name}" maxlength="60"></label>',"Zapisz nazwę")
        edit+='<h2>Zmień hasło</h2><p>12–128 znaków, przynajmniej jedna litera i jedna cyfra.</p>'
        edit+=self.form("/profil/haslo",old+field("new","Nowe hasło","password",'minlength=12 maxlength=128 autocomplete="new-password"')+field("repeat","Powtórz hasło","password",'minlength=12 maxlength=128 autocomplete="new-password"'),"Zmień hasło")
        edit+='<h2>Zmień adres</h2>'+self.form("/profil/adres",addr+old,"Wygeneruj kod")
        edit+='<h2 id="potwierdz-adres">Potwierdź nowy adres</h2>'+self.form("/profil/potwierdz-adres",addr+field("code","Ośmiocyfrowy kod",other="inputmode=numeric maxlength=8")+old,"Potwierdź nowy adres")
        self.page("Twój profil",f'<p>Potwierdzony adres: <strong>{ESC(self.user["email"])}</strong>.</p>'+edit)

    def submissions(self):
        body = '<p>Prześlij opis programu, bez danych osobowych i załączników. Wizytówka stanie się publiczna dopiero po akceptacji.</p>'
        body += self.form("/zgloszenia", field("title","Tytuł",other="maxlength=100")+'<label>Kategoria<select name="category">'+select(CATEGORIES)+'</select></label>'+textarea("description","Opis programu i jego przeznaczenia",1400),"Wyślij do moderacji")
        rows=self.db.execute("SELECT * FROM entry WHERE uid=? ORDER BY id DESC",(self.user["id"],)).fetchall()
        self.page("Moje zgłoszenia",body+'<h2>Historia</h2>'+self.entry_list(rows))

    def entry_list(self,rows,moderation=False):
        items=[]
        for r in rows:
            text=f'<article><h3>{ESC(r["title"])}</h3><p><strong>{ESC(r["category"])}</strong> · {ESC(STATES[r["state"]])}</p><p>{ESC(r["description"])}</p>'
            if r["comment"]:
                text+=f'<p>Notatka moderatora: {ESC(r["comment"])}</p>'
            if moderation and r["state"]=="pending":
                text+=self.form("/admin/decyzja",f'<input type="hidden" name="id" value="{r["id"]}"><label>Decyzja<select name="state"><option value="approved">Zatwierdź opis</option><option value="rejected">Odrzuć</option></select></label>'+textarea("comment","Notatka widoczna autorowi",600,False),"Zapisz decyzję")
            items.append(text+"</article>")
        return ''.join(items) or "<p>Brak zgłoszeń.</p>"

    def admin(self):
        if self.user["role"]!="admin":
            self.notice("Ta strona jest tylko dla administratora.",403); return
        rows=self.db.execute("SELECT * FROM entry ORDER BY state='pending' DESC,id DESC").fetchall()
        count=sum(r["state"]=="pending" for r in rows)
        self.page("Moderacja zgłoszeń",f"<p>Oczekujące: {count}. Po akceptacji w spisie widać tylko tytuł, kategorię i opis, nie adres autora ani notatkę.</p>"+self.entry_list(rows,True))

class LocalServer(ThreadingHTTPServer):
    daemon_threads = True

def new_server(directory, port=8767):
    directory=Path(directory).expanduser().resolve()
    directory.mkdir(mode=0o700,parents=True,exist_ok=True)
    if directory.stat().st_mode & 0o077:
        raise ValueError("Katalog stanu musi być prywatny (chmod 700).")
    db_path=directory/"portal.sqlite3"
    con=connect(db_path)
    with con:
        con.executescript(SCHEMA)
        con.execute("DELETE FROM session WHERE expiry<=?",(int(time.time()),))
        con.execute("DELETE FROM code WHERE expiry<=?",(int(time.time()),))
    con.close()
    keyfile=directory/"klucz-testowy"
    try:
        fd=os.open(keyfile,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
        with os.fdopen(fd,"wb") as file:
            file.write(secrets.token_bytes(32))
    except FileExistsError:
        pass
    server=LocalServer(("127.0.0.1",port),App)
    server.hosts={f"127.0.0.1:{server.server_port}",f"localhost:{server.server_port}"}
    server.db_path=db_path
    server.outbox=directory/"skrzynka-testowa.txt"
    server.mail_key=keyfile.read_bytes()
    server.dummy=hash_password(secrets.token_urlsafe(27))
    return server

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--demo",action="store_true",required=True)
    parser.add_argument("--port",type=int,default=8767)
    parser.add_argument("--state-dir",type=Path,default=Path.home()/".crea-core-demo")
    parser.add_argument("--admin",help="Opcjonalny adres .test do założenia lokalnego administratora")
    args=parser.parse_args()
    with new_server(args.state_dir,args.port) as server:
        if args.admin:
            import getpass
            email=address(args.admin)
            if not email: parser.error("Administrator musi mieć adres .test")
            password=getpass.getpass("Hasło administratora testowego: ")
            if not acceptable(password): parser.error("Hasło: 12–128 znaków, litera i cyfra.")
            con=connect(server.db_path)
            try:
                with con:
                    con.execute("INSERT INTO member(email,password,role,verified) VALUES(?,?,'admin',1)",(email,hash_password(password)))
            except sqlite3.IntegrityError:
                parser.error("Ten adres jest zajęty (rola nie została zmieniona).")
            finally:
                con.close()
        print(f"Portal lokalny: http://127.0.0.1:{server.server_port} · tylko adresy .test",flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass

if __name__=="__main__":
    main()
