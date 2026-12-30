#!/bin/bash
# Genera la ISO. Hay que ejecutarlo como root en Arch Linux (o en su contenedor).
# Uso: construir.sh [carpeta_de_salida]
set -euo pipefail
AQUI="$(cd "$(dirname "$0")" && pwd)"
SALIDA="${1:-$AQUI/salida}"
TRABAJO="${TRABAJO:-/var/tmp/vidra-trabajo}"

pacman -Sy --noconfirm archlinux-keyring
pacman -Su --noconfirm --needed archiso

echo "== Preparo la tienda de aplicaciones"
REPO=/var/tmp/vidra-paquetes
rm -rf "$REPO"
"$AQUI/tienda/empaquetar.sh" "$REPO"
repo-add -q "$REPO/vidra-local.db.tar.gz" "$REPO"/*.pkg.tar.*

PERFIL=/var/tmp/vidra-perfil
rm -rf "$PERFIL"; cp -a "$AQUI/perfil" "$PERFIL"
# Repositorio solo para montar la ISO: el sistema final no lo lleva
printf '\n[vidra-local]\nSigLevel = Optional TrustAll\nServer = file://%s\n' "$REPO" >> "$PERFIL/pacman.conf"

echo "== Compruebo que existen todos los paquetes"
bash "$AQUI/pruebas/paquetes.sh" "$PERFIL/pacman.conf"

echo "== Descargo las aplicaciones de Flathub"
mkdir -p "$PERFIL/airootfs/var/lib/vidra"
"$AQUI/tienda/flathub.sh" "$PERFIL/airootfs/var/lib/vidra/flatpak.tar" "$(pacman -Sp --print-format '%v' nvidia-utils | tail -1)"

echo "== Compilo el complemento de Wayfire"
pacman -S --noconfirm --needed base-devel wayfire glm yyjson
"$AQUI/complemento/compilar.sh" "$PERFIL/airootfs"

rm -rf "$TRABAJO"; mkdir -p "$TRABAJO" "$SALIDA"
mkarchiso -v -r -w "$TRABAJO" -o "$SALIDA" "$PERFIL"
cd "$SALIDA"
sha256sum ./*.iso | tee sha256.txt
ls -lh ./*.iso
