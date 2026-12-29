#!/bin/bash
# Crea los paquetes de la tienda (Shelly), que no está en los repositorios oficiales de Arch.
# Usa la receta de sus autores, fijada a una versión concreta y con sus sumas de verificación.
# Uso (como root, en Arch): empaquetar.sh carpeta_de_salida
set -euo pipefail
# Última revisión de la receta de la 3.4.4: los autores corrigen las sumas después de etiquetar
REVISION=83d13d34b0f8d7cf9a865659218f2c5394032f2c
SALIDA="$1"; mkdir -p "$SALIDA"
pacman -S --noconfirm --needed base-devel git go-md2man patchelf flatpak gtk4 libpng sqlite dconf polkit
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
git init -q "$T/shelly"
git -C "$T/shelly" fetch -q --depth 1 https://github.com/Seafoam-Labs/Shelly-ALPM "$REVISION"
git -C "$T/shelly" checkout -q FETCH_HEAD
cp "$T/shelly/PKGBUILD-bin" "$T/shelly/PKGBUILD"
# makepkg no funciona como administrador
id fabrica >/dev/null 2>&1 || useradd -r -d "$T" -s /usr/bin/nologin fabrica
chmod 755 "$T"; chown -R fabrica "$T/shelly"
# --nodeps: un paquete depende del otro, que aún no está instalado
(cd "$T/shelly" && HOME="$T/shelly" PKGDEST="$T/shelly/hechos" setpriv --reuid fabrica --regid fabrica --clear-groups \
  bash -c 'mkdir -p hechos && makepkg --nodeps --noconfirm')
rm -f "$SALIDA"/shelly-*
find "$T/shelly/hechos" -name 'shelly-*.pkg.tar.*' ! -name '*-debug-*' -exec cp {} "$SALIDA/" \;
ls -lh "$SALIDA"
