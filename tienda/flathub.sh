#!/bin/bash
# Descarga las aplicaciones de flathub.txt con todo lo que necesitan y las deja en un archivo para la imagen.
# Flatpak comprueba la firma de Flathub en cada descarga.
# Uso (como root, en Arch): flathub.sh archivo.tar [versión_de_nvidia]
set -euo pipefail
AQUI="$(cd "$(dirname "$0")" && pwd)"
SALIDA="$1"; NVIDIA="${2:-}"
pacman -S --noconfirm --needed flatpak
export FLATPAK_SYSTEM_DIR=/var/tmp/lucea-flatpak
rm -rf "$FLATPAK_SYSTEM_DIR"; mkdir -p "$FLATPAK_SYSTEM_DIR"
fp() { flatpak "$@"; }
fp remote-add --system --if-not-exists flathub https://dl.flathub.org/repo/flathub.flatpakrepo
fp config --system --set languages "es;en"
mapfile -t APPS < <(grep -v '^#' "$AQUI/flathub.txt")
fp install --system --noninteractive -y flathub "${APPS[@]}"
if [ -n "$NVIDIA" ]; then
  V="${NVIDIA%%-*}"; V="${V//./-}"
  for e in GL GL32; do
    fp install --system --noninteractive -y flathub "runtime/org.freedesktop.Platform.$e.nvidia-$V/x86_64/1.4" ||
      echo "AVISO: Flathub aún no tiene $e para NVIDIA $V. Se instalará solo en cuanto salga."
  done
fi
# Los programas de Windows ven Descargas y el Escritorio, no el resto de tus archivos
fp override --system --filesystem=xdg-download --filesystem=xdg-desktop com.usebottles.bottles
fp list --system --columns=application,version,branch,size
for a in "${APPS[@]}"; do [ -d "$FLATPAK_SYSTEM_DIR/app/$a/current/active/files" ] || { echo "FALTA $a"; exit 1; }; done
rm -rf "$FLATPAK_SYSTEM_DIR"/repo/tmp/* "$FLATPAK_SYSTEM_DIR"/appstream
du -sh "$FLATPAK_SYSTEM_DIR"
tar -C "$FLATPAK_SYSTEM_DIR" -cf "$SALIDA" .
rm -rf "$FLATPAK_SYSTEM_DIR"
