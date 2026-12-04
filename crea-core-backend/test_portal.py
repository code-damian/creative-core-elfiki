"""Test przepływu HTTP na 127.0.0.1, bez zewnętrznych usług."""
from http.cookiejar import CookieJar
from pathlib import Path
from tempfile import TemporaryDirectory
import re
import threading
import unittest
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import build_opener, HTTPCookieProcessor, Request
from portal import new_server, connect, hash_password

class Browser:
    def __init__(self,url):
        self.url=url
        self.client=build_opener(HTTPCookieProcessor(CookieJar()))
    def request(self,path,params=None,headers=None):
        request=Request(self.url+path,urlencode(params).encode() if params is not None else None,headers=headers or {})
        try:
            response=self.client.open(request,timeout=10)
        except HTTPError as exc:
            response=exc
        with response:
            return response.status,response.read().decode(),response.geturl()
    def submit(self,form,values,path=None,challenge=False,headers=None):
        status,body,_=self.request(form)
        assert status==200,status
        token=re.search(r'name="csrf" value="([^"]+)',body)[1]
        data=dict(values,csrf=token)
        if challenge:
            a,b=re.search(r'Sprawdzenie: (\d+) \+ (\d+) =',body).groups()
            data["answer"]=str(int(a)+int(b))
        return self.request(path or form,data,headers)

class Flow(unittest.TestCase):
    def setUp(self):
        self.tmp=TemporaryDirectory()
        self.server=new_server(self.tmp.name,0)
        self.worker=threading.Thread(target=self.server.serve_forever)
        self.worker.start()
        self.url=f"http://127.0.0.1:{self.server.server_port}"
        self.member=Browser(self.url)
        self.admin=Browser(self.url)
        self.guest=Browser(self.url)
        conn=connect(self.server.db_path)
        with conn:
            conn.execute("INSERT INTO member(email,password,role,verified) VALUES(?,?,'admin',1)",("admin@example.test",hash_password("Zarzadzenie123")))
        conn.close()
    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.worker.join()
        self.tmp.cleanup()

    def code(self,purpose):
        return next(line.split(" | ")[-1] for line in reversed(Path(self.server.outbox).read_text().splitlines()) if line.startswith(purpose+" | "))

    def test_full_flow(self):
        email="opiekun@example.test"
        pw="HasloPoczatkowe123"
        self.assertIn("/logowanie",self.guest.request("/profil")[2])
        self.assertEqual(self.guest.request("/zgloszenia",{"title":"Test","csrf":"zly"})[0],403)
        status,_,_=self.member.submit("/rejestracja",{"email":"real@example.org","password":pw,"repeat":pw},challenge=True)
        self.assertEqual(status,400)
        status,_,_=self.member.submit("/rejestracja",{"email":email,"password":pw,"repeat":pw,"website":"spam"},challenge=True)
        self.assertEqual(status,400)
        self.assertEqual(self.member.submit("/rejestracja",{"email":email,"password":pw,"repeat":pw},challenge=True)[0],200)
        self.assertEqual(self.member.submit("/logowanie",{"email":email,"password":pw},challenge=True)[0],400)
        token=self.code("registration")
        self.assertEqual(self.member.submit("/potwierdzenie",{"email":email,"code":token})[0],200)
        self.assertEqual(self.member.submit("/potwierdzenie",{"email":email,"code":token})[0],400)
        status,html,_=self.member.submit("/logowanie",{"email":email,"password":pw},challenge=True)
        self.assertEqual(status,200)
        self.assertIn(email,html)
        self.assertEqual(self.member.request("/admin")[0],403)
        self.assertEqual(self.member.submit("/profil",{"nickname":"Test"},path="/profil/nazwa",headers={"Origin":"http://inna-strona.test"})[0],403)
        self.assertEqual(self.member.submit("/profil",{"nickname":"Test"},path="/profil/nazwa")[0],200)
        self.assertEqual(self.member.submit("/zgloszenia",{"title":"Edytor testowy <tag>","category":"Program","description":"Wersja demonstracyjna narzędzia."})[0],200)
        self.assertNotIn("Edytor testowy",self.guest.request("/spis")[1])
        self.assertEqual(self.member.submit("/zgloszenia",{"id":"1","state":"approved"},path="/admin/decyzja")[0],403)
        self.assertEqual(self.admin.submit("/logowanie",{"email":"admin@example.test","password":"Zarzadzenie123"},challenge=True)[0],200)
        self.assertIn("Oczekujące: 1",self.admin.request("/admin")[1])
        query={"id":"1","state":"approved","comment":"Informacja dla autora."}
        self.assertEqual(self.admin.submit("/admin",query,path="/admin/decyzja")[0],200)
        self.assertEqual(self.admin.submit("/admin",query,path="/admin/decyzja")[0],409)
        approved=self.guest.request("/spis")[1]
        self.assertIn("Edytor testowy &lt;tag&gt;",approved)
        self.assertNotIn("Informacja dla autora",approved)
        self.assertIn("Informacja dla autora",self.member.request("/zgloszenia")[1])
        self.assertEqual(self.member.submit("/profil",{"email":"nowy@example.test","password":pw},path="/profil/adres")[0],200)
        self.assertIn(email,self.member.request("/profil")[1])
        query={"email":"nowy@example.test","password":pw,"code":self.code("email-change")}
        self.assertIn("nowy@example.test",self.member.submit("/profil",query,path="/profil/potwierdz-adres")[1])
        second=Browser(self.url)
        self.assertEqual(second.submit("/logowanie",{"email":"nowy@example.test","password":pw},challenge=True)[0],200)
        new="HasloPoZmianie993"
        self.assertEqual(self.member.submit("/profil",{"password":pw,"new":new,"repeat":new},path="/profil/haslo")[0],200)
        self.assertIn("/logowanie",second.request("/profil")[2])
        self.assertEqual(self.member.submit("/profil",{},path="/wyloguj")[0],200)
        self.assertEqual(self.member.submit("/logowanie",{"email":"nowy@example.test","password":new},challenge=True)[0],200)

    def test_rate_limit(self):
        for _ in range(6):
            self.assertEqual(self.guest.submit("/logowanie",{"email":"x@example.test","password":"Niezgodne123"},challenge=True)[0],400)
        self.assertEqual(self.guest.submit("/logowanie",{"email":"x@example.test","password":"Niezgodne123"},challenge=True)[0],429)
        self.assertEqual(self.guest.request("/",headers={"Host":"inne.example.test"})[0],400)

if __name__=="__main__":
    unittest.main()
