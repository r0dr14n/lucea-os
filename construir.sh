#!/bin/bash
# Genera la ISO. Hay que ejecutarlo como root en Arch Linux (o en su contenedor).
# Uso: construir.sh [carpeta_de_salida]
set -euo pipefail
AQUI="$(cd "$(dirname "$0")" && pwd)"
SALIDA="${1:-$AQUI/salida}"
TRABAJO="${TRABAJO:-/var/tmp/vidra-trabajo}"

pacman -Sy --noconfirm archlinux-keyring
pacman -Su --noconfirm --needed archiso

echo "== Preparo los paquetes propios"
REPO=/var/tmp/vidra-paquetes
"$AQUI/paquetes/crear.sh" "$REPO"

PERFIL=/var/tmp/vidra-perfil
rm -rf "$PERFIL"; cp -a "$AQUI/perfil" "$PERFIL"
# Repositorio solo para montar la ISO. El sistema instalado usa el de GitHub
printf '\n[vidra]\nSigLevel = Optional TrustAll\nServer = file://%s\n' "$REPO" >> "$PERFIL/pacman.conf"
# De usr solo se copia lo del instalador: lo demás llega dentro del paquete vidra-os
rm -rf "$PERFIL/airootfs/usr"
mkdir -p "$PERFIL/airootfs/usr/lib/vidra" "$PERFIL/airootfs/usr/share/applications"
cp -a "$AQUI/perfil/airootfs/usr/lib/vidra/"{instalador,preparar-imagen} "$PERFIL/airootfs/usr/lib/vidra/"
cp -a "$AQUI/perfil/airootfs/usr/share/applications/vidra-instalar.desktop" "$PERFIL/airootfs/usr/share/applications/"
sed -n 's/^ *\["\(\/usr\/[^"]*\)"\]=.*/\1/p' "$PERFIL/profiledef.sh" | while read -r f; do
  if [ ! -e "$PERFIL/airootfs$f" ]; then sed -i "\\#\[\"$f\"\]=#d" "$PERFIL/profiledef.sh"; fi
done

echo "== Compruebo que existen todos los paquetes"
bash "$AQUI/pruebas/paquetes.sh" "$PERFIL/pacman.conf"

echo "== Descargo las aplicaciones de Flathub"
mkdir -p "$PERFIL/airootfs/var/lib/vidra"
"$AQUI/tienda/flathub.sh" "$PERFIL/airootfs/var/lib/vidra/flatpak.tar" "$(pacman -Sp --print-format '%v' nvidia-utils | tail -1)"

rm -rf "$TRABAJO"; mkdir -p "$TRABAJO" "$SALIDA"
mkarchiso -v -r -w "$TRABAJO" -o "$SALIDA" "$PERFIL"
cd "$SALIDA"
sha256sum ./*.iso | tee sha256.txt
ls -lh ./*.iso
