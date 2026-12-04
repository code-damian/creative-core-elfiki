# CREA CORE · lokalny portal kont i moderacji

To oddzielna, **lokalna wersja testowa**, bez opłat, wysyłania poczty i transmisji danych. Uruchamia się wyłącznie na adresie 127.0.0.1. Przyjmuje tylko adresy zakończone na `.test`; używaj wymyślonych danych i nie wpisuj prawdziwych haseł. Nie umieszczaj tego katalogu w publicznej części witryny.

## Szybki start

Python 3.10+; nie potrzeba zewnętrznych bibliotek. Z katalogu `crea-core-backend`:

```sh
python3 portal.py --demo --admin admin@example.test
```

Podaj własne **hasło testowe** (12–128 znaków, litera i cyfra). Potem otwórz [127.0.0.1:8767](http://127.0.0.1:8767/). Parametr `--admin` służy wyłącznie do jednorazowego utworzenia administratora; przy kolejnych uruchomieniach pomiń go. Przy uruchomieniu w środowisku testowym bez dostępu do katalogu domowego można wskazać prywatny katalog przez `--state-dir`.

1. W osobnym oknie lub profilu przeglądarki utwórz zwykłe konto, np. `autor@example.test`.
2. Kod znajdziesz w `~/.crea-core-demo/skrzynka-testowa.txt` (lub w katalogu podanym przez `--state-dir`). Wykorzystaj najnowszy kod oznaczony `registration` dla tego adresu.
3. Po potwierdzeniu zaloguj się i zgłoś **opis** gry, programu, aplikacji lub szablonu. Nie dodawaj prawdziwych danych. Nie ma wysyłania załączników ani wykonywania kodu.
4. Zaloguj się jako administrator w drugim profilu, otwórz **Moderację** i zatwierdź lub odrzuć wpis. W spisie gościa widać wyłącznie zatwierdzone tytuły, kategorie i opisy.
5. W ustawieniach profilu przetestuj nazwę wyświetlaną, zmianę hasła i zmianę adresu. Zmiana adresu wymaga potwierdzenia aktualnego hasła i odrębnego kodu `email-change`.

Stan jest w prywatnym katalogu `.crea-core-demo` poza repozytorium. Publiczne strony używają wyłącznie oddzielnego interfejsu statycznego.

## Testy

```sh
python3 -B -m unittest -v
```

Test HTTP uruchamia serwer na tymczasowym porcie i sprawdza m.in. wymaganie potwierdzenia adresu, jednorazowość kodu, wypełnienie pola antybotowego, limity prób, żądania z obcej strony, zmianę adresu oraz hasła, odebranie wcześniejszych sesji, rozdział ról i przejście zgłoszenia przez kolejkę. Żadna prawdziwa wiadomość e-mail nie jest wysyłana.

## Warunki dojścia do produkcji

Nie przenoś tej wersji wprost na hosting publiczny. Trzeba zastąpić testową skrzynkę dostawcą poczty, użyć HTTPS i ciastek Secure, zabezpieczyć klucze i bazę na trwałym hostingu, uzgodnić retencję danych, wdrożyć odporniejszą ochronę przed nadużyciami oraz zweryfikować kopie zapasowe. Płatności, rzeczywiste pliki społeczności i przesyłanie załączników są poza tym wdrożeniem. Przed ich dodaniem potrzebne będą m.in. izolacja, kontrola plików i oddzielny przegląd konfiguracji.
