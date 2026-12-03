# Elfiki — portal testowy, wersja 2

Oddzielny portal administratora i opiekuna. Nie zmienia strony publicznej, nie wysyła e-maili i nie korzysta z zewnętrznych usług. Baza SQLite zawiera wyłącznie dane wprowadzone w testach. Nie wprowadzaj rzeczywistych danych dzieci ani rodzin.

## Uruchomienie lokalne

Python 3.10+; bez zależności instalowanych z sieci.

- Windows: `py -3 portal.py`
- Linux/macOS: `python3 -B portal.py`

Otwórz **http://127.0.0.1:8766/konto**. Na pierwszym uruchomieniu terminal wypisze wylosowane hasło konta administratora `admin@example.test` (chyba że przekazano je w `ELFIKI_ADMIN_PASSWORD`). Konto demonstracyjne opiekuna to `opiekun@example.test` i lokalne hasło `Elfiki!Opiekun2027`, chyba że ustawiono `ELFIKI_CARE_PASSWORD`. Konto nie jest przyjęte do żadnej grupy. By przetestować nowe konto i odrębne zgłoszenia, na stronie Konto wybierz „Utwórz konto opiekuna”.

Zmianę hasła administratora w trybie lokalnym uruchom poleceniem `python3 -B portal.py --reset-admin` ze wskazaniem tej samej bazy. Konto próbne, jeśli już istniało, zachowuje obecne hasło po restarcie. Inny port: `--port 8767`. Inna baza: `--db dane/osobny-test.sqlite`. Domyślnie: `dane/elfiki-v2.sqlite`.

## Sprawdź scenariusz

1. **Opiekun:** Konto → rejestracja dorosłego opiekuna (dane wyłącznie fikcyjne, wybrana relacja i grupa), albo logowanie na istniejące konto testowe.
2. **Przed przyjęciem**: Kontakt pozwala wysłać wiadomość wewnętrzną do administracji bez składania wniosku. Osobno „Złóż wniosek rekrutacyjny” tworzy wniosek dla wskazanej grupy. W formularzu dziecko jest jedynie fikcyjnym identyfikatorem i przedziałem wieku. Portal nie prosi o datę urodzenia, dokumenty ani dane zdrowotne.
3. **Admin:** otwórz skrzynkę przed przyjęciem, odpowiedz wewnątrz portalu. W kolejce wniosków otwórz konkretne zgłoszenie i ustaw status „Zaakceptowane”.
4. **Opiekun:** widzi tylko swoje wnioski i wiadomości. Dostęp do prywatnej karty, komunikatów i zdjęć ma dopiero po przyjęciu do konkretnej grupy. Zmiana statusu na inny niż zaakceptowany odbiera ten dostęp. Inny opiekun nie zobaczy cudzej rozmowy lub wniosku.
5. **Admin:** w edycji grup zmienisz opisy, adres, termin, komunikat i reguły pól formularza. W trybie lokalnym dostępne jest przesyłanie testowych grafik (PNG/JPEG/WebP, 2 MB i do 15 grafik na grupę). Portal zapisuje również historię operacji.

## Oddzielne środowisko testowe online

Ustaw polecenie startowe `python3 -B portal.py --mode staging`. Hostowanie wymaga osobnego adresu HTTPS, zakończenia TLS u dostawcy, osobnej bazy i obowiązkowych, różnych haseł testowych:

| Zmienna | Znaczenie |
|---|---|
| `ELFIKI_ADMIN_PASSWORD` | Hasło testowego administratora. 16–128 znaków. Nie publikuj go. |
| `ELFIKI_CARE_PASSWORD` | Hasło wspólnego konta opiekuna testowego. 12–128 znaków, inne niż domyślne lokalne. Przy pracy na wspólnym koncie wszyscy użytkownicy tej roli widzą jego fikcyjne dane. |
| `ELFIKI_PUBLIC_ORIGIN` | Dokładne publiczne pochodzenie, np. `https://elfiki-test.example.org`, bez ścieżki. Na Renderze alternatywnie odczytywane `RENDER_EXTERNAL_URL`. |
| `PORT` | Port procesu. Domyślnie 8766. |
| `ELFIKI_DB` | Opcjonalna ścieżka do osobnej bazy testowej. Bez trwałego dysku dane demonstracyjne mogą zniknąć po wdrożeniu. |

Proces słucha na 0.0.0.0 wyłącznie w trybie `staging`. Stan procesu: `GET /healthz`. Środowisko testowe wymaga adresu HTTPS i sprawdza zgodność nagłówka `Host`. Ciasteczka mają ustawienia `Secure`, `HttpOnly` i `SameSite=Strict`. Hasła pochodzą ze zmiennych środowiskowych i nie są wypisywane. Przy pierwszym uruchomieniu zastosuj pustą bazę testową; nie importuj danych z innego środowiska. Zmienne z hasłami inicjują konta w pustej bazie, ale nie są mechanizmem zmiany haseł istniejących kont. Środowisko testowe nie jest przeznaczone do danych rzeczywistych ani otwartej rekrutacji. Nie ma weryfikacji e-mail/SMS, odzyskiwania hasła, produkcyjnej retencji, weryfikacji uprawnień opiekunów ani audytu zgodności. W wersji online formularz przyjmuje wyłącznie fikcyjne konto `Opiekun Demo` z opcjonalnym numerem, `@example.test` i telefon `000000000`, gotową korespondencję i ograniczone pola testowe; blokuje przesyłanie zdjęć.

## Testy

`python3 -B test_portal.py` / `py -3 test_portal.py`. Test przez HTTP tworzy tymczasowe bazy i sprawdza m.in. logowanie, formularz, izolację wiadomości i danych, cofnięcie dostępu, odrzucanie fałszywych formularzy oraz zabezpieczenia wersji online.

## Wersja online i kopia lokalna
Na Windows możesz uruchomić `Uruchom-panel.cmd`, jeśli masz Python 3.10+ z poleceniem `py`. Kopia lokalna nie traci zgłoszeń po zwykłym zamknięciu programu.
Darmowy Render jest tu środowiskiem testowym z osobnym adresem. Baza na Render Free może zniknąć po uśpieniu, restarcie i ponownym wdrożeniu. Nie wpisuj tam prawdziwych danych rodzin. Do wdrożenia produkcyjnego potrzebne są trwała baza, kopie bezpieczeństwa, weryfikacja adresów i odzyskiwanie dostępu oraz uzgodniony z placówką sposób obsługi danych i retencji. Szczegóły limitów platformy: https://render.com/docs/free
