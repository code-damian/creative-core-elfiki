# Elfiki na Renderze

Kontakt w sprawie projektu: Damian Kudławiec · Creative Core.

## Ustawienia witryny

- Typ usługi: witryna statyczna.
- Polecenie budowania: `sh render-static/build.sh`.
- Katalog publikacji: `public`.
- Adres prezentacji: `/elfiki/`.

Uruchom polecenie budowania z katalogu repozytorium. Skrypt kopiuje treść z `elfiki/`
i rozpakowuje zdjęcia oraz czcionki do `public/elfiki/assets/`. Archiwa źródłowe
i pliki Jupytera nie są publikowane.

## Gdzie edytować

- `elfiki/index.html`: strona główna, wybór przestrzeni i galeria.
- `elfiki/album-demo.css`: kolaże i animacja wejścia.
- `elfiki/*/index.html`: podstrony, dane kontaktowe i podglądy paneli.
- `konto-elfiki/`: oddzielny portal testowy. Nie jest częścią witryny statycznej.

Po zmianach sprawdź trzy odnośniki na stronie głównej, menu na telefonie, galerię
oraz okno z informacjami o projekcie. Zdjęcia w prezentacji są przeznaczone do
oglądania, a formularze testowe wyłącznie do pracy na fikcyjnych danych.
