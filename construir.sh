#!/bin/bash
# Genera la ISO. Hay que ejecutarlo como root en Arch Linux (o en su contenedor).
# Uso: construir.sh [carpeta_de_salida]
set -euo pipefail
AQUI="$(cd "$(dirname "$0")" && pwd)"
SALIDA="${1:-$AQUI/salida}"
TRABAJO="${TRABAJO:-/var/tmp/vidra-trabajo}"

pacman -Sy --noconfirm archlinux-keyring
pacman -Su --noconfirm --needed archiso

echo "== Compruebo que existen todos los paquetes"
conf=$(mktemp); cp "$AQUI/perfil/pacman.conf" "$conf"
bd=$(mktemp -d)
pacman --config "$conf" --dbpath "$bd" -Sy >/dev/null
faltan=0
while read -r p; do
  if ! pacman --config "$conf" --dbpath "$bd" -Sp --print-format '%n' "$p" >/dev/null 2>&1; then
    echo "NO EXISTE: $p"; faltan=1
  fi
done < <(sed 's/#.*//' "$AQUI/perfil/packages.x86_64" | awk 'NF {print $1}')
rm -rf "$bd" "$conf"
[ "$faltan" = 0 ] || exit 1

echo "== Compilo el complemento de Wayfire"
pacman -S --noconfirm --needed base-devel wayfire glm yyjson
PERFIL=/var/tmp/vidra-perfil
rm -rf "$PERFIL"; cp -a "$AQUI/perfil" "$PERFIL"
"$AQUI/complemento/compilar.sh" "$PERFIL/airootfs"

rm -rf "$TRABAJO"; mkdir -p "$TRABAJO" "$SALIDA"
mkarchiso -v -r -w "$TRABAJO" -o "$SALIDA" "$PERFIL"
cd "$SALIDA"
sha256sum ./*.iso | tee sha256.txt
ls -lh ./*.iso
