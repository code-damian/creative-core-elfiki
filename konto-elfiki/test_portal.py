import base64, os, re, secrets, socket, subprocess, sys, tempfile, time
from html import unescape
from pathlib import Path
from urllib.parse import urlencode
from urllib.error import HTTPError
from urllib.request import build_opener, HTTPCookieProcessor, HTTPRedirectHandler, Request
from http.cookiejar import CookieJar

HERE=Path(__file__).parent
ADMIN="FikcyjneHasloAdmin!123"
CARE="FikcyjneHasloOpiekun!123"
PNG=base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+jRhwAAAAASUVORK5CYII=")
PHRASE="Proszę o informację o spotkaniu organizacyjnym."
def client():return build_opener(HTTPCookieProcessor(CookieJar()))
class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*a,**kw):return None
def input_value(page,name):
    return unescape(re.search(r'name="'+name+r'" value="([^"]+)',page).group(1))
def part(fields,blob):
    border="----ELFIKI-TEST-BOUNDARY"
    buf=b""
    for k,v in fields.items():buf+=f'--{border}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode()
    return buf+f'--{border}\r\nContent-Disposition: form-data; name="image"; filename="demo"\r\nContent-Type: image/png\r\n\r\n'.encode()+blob+f'\r\n--{border}--\r\n'.encode(),"multipart/form-data; boundary="+border
def request(base,cli,path,fields=None,raw=None,headers=None):
    data=None; headers=dict(headers or {})
    if raw:data,headers['Content-Type']=raw
    elif fields is not None:data=urlencode(fields).encode()
    req=Request(base+path,data=data,headers=headers)
    try:
        with cli.open(req,timeout=8) as r:
            content=r.read()
            return r.status,r.geturl(),content if r.headers.get('Content-Type','').startswith('image/') else content.decode(),r.headers
    except HTTPError as e:return e.code,e.geturl(),e.read().decode(),e.headers
def start(path,mode="local"):
    with socket.socket() as sock:
        sock.bind(("127.0.0.1",0));port=sock.getsockname()[1]
    env={**os.environ,"PORT":str(port),"ELFIKI_MODE":mode,"ELFIKI_ADMIN_PASSWORD":ADMIN,"ELFIKI_CARE_PASSWORD":CARE,"RENDER_EXTERNAL_URL":"https://demo.example.test"}
    env.pop("ELFIKI_PUBLIC_ORIGIN",None)
    output=path.parent/("log-"+secrets.token_hex(4))
    with output.open("wb") as stream:
        process=subprocess.Popen([sys.executable,"-B",str(HERE/"portal.py"),"--db",str(path)],stdout=stream,stderr=subprocess.STDOUT,env=env)
    base="http://127.0.0.1:"+str(port)
    for _ in range(60):
        try:
            if request(base,client(),"/healthz")[0]==200:return process,base,output
        except OSError:
            if process.poll() is not None:raise AssertionError(output.read_text())
            time.sleep(.1)
    process.terminate();raise AssertionError(output.read_text())
def stop(proc):
    if proc.poll() is None:proc.terminate()
    proc.wait(timeout=5)
def test_local(tmp):
    db=tmp/"local.sqlite"; proc,base,log=start(db);adm,care,other=client(),client(),client()
    def get(cli,path):return request(base,cli,path)
    def form(cli,path,fields,source=None):
        data=get(cli,source or path)[2]
        return request(base,cli,path,{"csrf":input_value(data,"csrf"),**fields})
    try:
        assert "Konto" in get(care,"/")[2]
        assert "Utwórz konto opiekuna" in get(care,"/konto")[2]
        assert get(care,"/opiekun/zapis/1")[0]==403
        assert request(base,care,"/register",{"name":"x"})[0]==403
        assert form(adm,"/login",{"email":"admin@example.test","password":ADMIN})[1].endswith("/admin")
        assert form(adm,"/admin/grupa/2",{"name":"Grupa Test 2","address":"Fikcyjna 5","date":"2027-01-03","description":"Opis testowy","announcement":"PRYWATNY KOMUNIKAT 2"})[0]==200
        assert form(adm,"/admin/grupa/2/pola",{"fields":"Termin | date | tak\nPora | select | tak | Rano; Wieczór"},"/admin/grupa/2")[0]==200
        cf=input_value(get(adm,"/admin/grupa/2")[2],"csrf")
        assert request(base,adm,"/admin/grupa/2/zdjecia",raw=part({"csrf":cf,"caption":"PRYWATNA GRAFIKA 2"},PNG))[0]==200
        profile={"name":"Opiekun Demo 1","email":"a@example.test","phone":"000000000","relationship":"Rodzic","group":"2","adult":"yes","demo":"yes","password":"DemoPass1!&","password_repeat":"DemoPass1!&","role":"admin"}
        assert form(care,"/register",{**profile,"password_repeat":"Different1!"})[0]==400
        assert form(care,"/register",profile)[1].endswith("/opiekun")
        assert "000000000" in get(care,"/konto")[2]
        assert get(care,"/admin")[0]==403
        assert "PRYWATNY KOMUNIKAT" not in get(care,"/opiekun")[2]
        assert get(care,"/opiekun/grupa/2")[0]==403
        assert get(care,"/zdjecie/1")[0]==403
        assert form(care,"/kontakt",{"group":"2","subject":"Pytanie testowe","body":"Czy potrzebny jest termin?"})[1].endswith("/kontakt/1")
        assert "Pytanie testowe" in get(adm,"/admin/kontakt")[2]
        assert form(adm,"/kontakt/1",{"body":"Tak, potwierdzamy demonstracyjny termin."})[0]==200
        assert "potwierdzamy" in get(care,"/kontakt/1")[2]
        assert form(other,"/register",{**profile,"name":"Opiekun Demo 2","email":"b@example.test"})[0]==200
        assert get(other,"/kontakt/1")[0]==404
        assert form(other,"/kontakt/1",{"body":"Cudza rozmowa"},"/kontakt")[0]==404
        page=get(care,"/opiekun/zapis/2")[2]
        assert "Wniosek rekrutacyjny" in page and "PRYWATNY KOMUNIKAT" not in page
        submission={"csrf":input_value(page,"csrf"),"schema":input_value(page,"schema"),"start":"2027-01-08","age":"3–4 lata","sample":"Uczestnik Demo A","demo":"yes","field0":"2027-01-08","field1":"Rano"}
        assert request(base,care,"/opiekun/zapis/2",{**submission,"field1":"Inna wartość"})[0]==400
        result=request(base,care,"/opiekun/zapis/2",submission)
        assert result[1].endswith("/zgloszenie/1") and "Nowe" in result[2]
        assert request(base,care,"/opiekun/zapis/2",submission)[0]==409
        assert get(care,"/opiekun/grupa/2")[0]==403
        assert get(other,"/zgloszenie/1")[0]==404
        assert form(care,"/zgloszenie/1/status",{"status":"Zaakceptowane"},"/zgloszenie/1")[0]==403
        assert form(adm,"/zgloszenie/1/status",{"status":"Zaakceptowane"},"/zgloszenie/1")[0]==200
        assert "PRYWATNY KOMUNIKAT 2" in get(care,"/opiekun/grupa/2")[2]
        assert get(care,"/zdjecie/1")[2]==PNG
        assert get(care,"/opiekun/grupa/1")[0]==403
        assert get(other,"/opiekun/grupa/2")[0]==403
        assert get(other,"/zdjecie/1")[0]==403
        assert form(adm,"/zgloszenie/1/status",{"status":"Zamknięte"},"/zgloszenie/1")[0]==200
        assert get(care,"/opiekun/grupa/2")[0]==403
        assert get(care,"/zdjecie/1")[0]==403
        assert form(care,"/logout",{},"/konto")[0]==200
        assert get(care,"/konto")[0]==200 and get(care,"/kontakt")[0]==403
        stop(proc)
        proc,base,log=start(db)
        assert form(care,"/login",{"email":"a@example.test","password":"DemoPass1!&"})[0]==200
        assert "Zamknięte" in get(care,"/zgloszenie/1")[2]
        assert "potwierdzamy" in get(care,"/kontakt/1")[2]
    finally:stop(proc)
def test_staging(tmp):
    proc,base,log=start(tmp/"staging.sqlite","staging"); c=build_opener(NoRedirect())
    try:
        assert request(base,c,"/")[0]==403
        headers={"Host":"demo.example.test","Origin":"https://demo.example.test"}
        state=request(base,c,"/register",headers=headers)
        session=state[3]["Set-Cookie"]
        assert "Secure" in session and "HttpOnly" in session and "SameSite=Strict" in session
        headers["Cookie"]=session.split(";")[0]
        profile={"name":"Inny test","email":"public@example.test","phone":"000000000","relationship":"Rodzic","group":"1","adult":"yes","demo":"yes","password":"DemoPass1!&","password_repeat":"DemoPass1!&","csrf":input_value(state[2],"csrf")}
        assert request(base,c,"/register",profile,headers=headers)[0]==400
        assert request(base,c,"/register",{**profile,"name":"Opiekun Demo 9"},headers={**headers,"Origin":"https://inny.example.test"})[0]==403
        registered=request(base,c,"/register",{**profile,"name":"Opiekun Demo 9"},headers=headers)
        assert registered[0]==303 and registered[3]["Location"]=="/opiekun"
        headers["Cookie"]=registered[3]["Set-Cookie"].split(";")[0]
        state=request(base,c,"/kontakt",headers=headers)
        msg={"group":"1","subject":"Pytanie organizacyjne","body":PHRASE,"csrf":input_value(state[2],"csrf")}
        assert request(base,c,"/kontakt",{**msg,"body":"Niedozwolony dowolny tekst"},headers=headers)[0]==400
        assert request(base,c,"/kontakt",msg,headers=headers)[0]==303
        assert request(base,c,"/opiekun/grupa/1",headers=headers)[0]==403
        text=log.read_text()
        assert ADMIN not in text and CARE not in text and "Elfiki · tryb testowy online: https://demo.example.test" in text
    finally:stop(proc)
if __name__=="__main__":
    with tempfile.TemporaryDirectory() as path:
        root=Path(path);test_local(root);test_staging(root)
    print("PASS: pełny przepływ lokalny (konto, kontakt, rekrutacja, akceptacja, cofnięcie, izolacja grup i zdjęć, restart); staging (HTTPS-cookie, host, CSRF, dane syntetyczne, brak haseł w logach).")
