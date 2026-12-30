#!/bin/bash
# Compila el complemento (hace falta wayfire instalado). Uso: compilar.sh carpeta_raiz
set -euo pipefail
cd "$(dirname "$0")"
RAIZ="${1:-/}"
wl=$(pkg-config --print-requires --print-requires-private wayfire | grep -o 'wlroots-[0-9.]*' | head -1)
install -d "$RAIZ/usr/lib/wayfire" "$RAIZ/usr/share/wayfire/metadata"
# shellcheck disable=SC2046
g++ -std=c++20 -O2 -fPIC -shared -DWLR_USE_UNSTABLE -DWAYFIRE_PLUGIN -o "$RAIZ/usr/lib/wayfire/liblucea.so" lucea.cpp \
  $(pkg-config --cflags --libs wayfire "${wl:-wlroots-0.19}" pixman-1 glesv2 yyjson) -lwayfire-blur-base
install -m644 lucea.xml "$RAIZ/usr/share/wayfire/metadata/"
