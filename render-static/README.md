# Demo Elfików na Renderze
Typ usługi: Static Site. Build Command: `sh render-static/build.sh`. Publish Directory: `public`.
Treść i podstrony są w katalogu `elfiki/`; Render nie publikuje plików Jupytera. Zmiany w wybranej gałęzi mogą automatycznie uruchomić nowe wdrożenie.
Plik `fonty.tar.gz.b64` zawiera wyłącznie statyczne czcionki WOFF2, które polecenie budowania kopiuje do publicznego folderu zasobów.
Oryginalne zasoby dopuszczone do publicznego demo znajdują się w archiwum `zdjecia.tar.gz.b64`. Archiwum jest rozpakowywane w trakcie budowania do `public/elfiki/assets/`; samo archiwum nie jest publikowane na stronie.
