#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
mkdir -p public/elfiki
cp -R elfiki/. public/elfiki/
base64 -d render-static/fonty.tar.gz.b64 | tar -xz -C public/elfiki/assets
base64 -d render-static/zdjecia.tar.gz.b64 | tar -xz -C public/elfiki/assets
cp render-static/index.html public/index.html
mkdir -p public/crea-core
cp crea-core/index.html crea-core/styl.css crea-core/znak.svg public/crea-core/
