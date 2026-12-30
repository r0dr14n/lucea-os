#!/bin/bash
# Crea los paquetes propios de Lucea OS y su repositorio de pacman (lucea.db).
#   lucea-os      escritorio, iconos, ajustes y efectos: todo lo que hay en perfil/airootfs/usr menos el instalador
#   shelly-*      la Tienda, que no está en los repositorios de Arch
# Uso (como root, en Arch): crear.sh carpeta_de_salida
set -euo pipefail
AQUI="$(cd "$(dirname "$0")/.." && pwd)"
SALIDA="$1"
rm -rf "$SALIDA"; mkdir -p "$SALIDA"
"$AQUI/tienda/empaquetar.sh" "$SALIDA"

pacman -S --noconfirm --needed base-devel wayfire glm yyjson
VERSION=$(sed -n 's/^iso_version="\([0-9.]*\)\..*/\1/p' "$AQUI/perfil/profiledef.sh")
T=/var/tmp/lucea-paquete; rm -rf "$T"; mkdir -p "$T/raiz"
cp -a "$AQUI/perfil/airootfs/usr" "$T/raiz/"
# Esto solo va en el USB
rm -rf "$T/raiz/usr/lib/lucea/"{instalador,preparar-imagen} "$T/raiz/usr/share/applications/lucea-instalar.desktop"
find "$T/raiz" -name __pycache__ -prune -exec rm -rf {} +
"$AQUI/complemento/compilar.sh" "$T/raiz"
# Los permisos salen de la misma lista que usa la imagen
find "$T/raiz" -type d -exec chmod 755 {} +; find "$T/raiz" -type f -exec chmod 644 {} +
sed -n 's/^ *\["\(\/usr\/[^"]*\)"\]="0:0:755".*/\1/p' "$AQUI/perfil/profiledef.sh" | while read -r f; do
  if [ -f "$T/raiz$f" ]; then chmod 755 "$T/raiz$f"; fi
done
find "$T/raiz" -name '*.so' -exec chmod 755 {} +
cat > "$T/PKGBUILD" <<P
pkgname=lucea-os
pkgver=$VERSION
pkgrel=$(date -u +%Y%m%d%H%M)
pkgdesc="Escritorio, iconos, efectos y herramientas de Lucea OS"
arch=(x86_64)
url="https://github.com/r0dr14n/vidra-os"
license=(custom)
# El complemento solo vale para la versión de Wayfire con la que se compila
depends=("wayfire=$(pacman -Q wayfire | cut -d' ' -f2)" gtk4-layer-shell librsvg libadwaita python-gobject python-cairo python-evdev python-pillow
         grim slurp wf-recorder wl-clipboard gdm gamescope btrfs-progs efibootmgr sbctl zenity flatpak)
options=(!strip !debug)
package() { cp -a "\$startdir/raiz/." "\$pkgdir/"; chown -R root:root "\$pkgdir"; }
P
id fabrica >/dev/null 2>&1 || useradd -r -d "$T" -s /usr/bin/nologin fabrica
chown -R fabrica "$T"
(cd "$T" && HOME="$T" PKGDEST="$T/hechos" setpriv --reuid fabrica --regid fabrica --clear-groups bash -c 'mkdir -p hechos && makepkg --nodeps --noconfirm')
cp "$T"/hechos/lucea-os-*.pkg.tar.* "$SALIDA/"
rm -rf "$T"
cd "$SALIDA"
repo-add -q lucea.db.tar.gz ./*.pkg.tar.*
# En GitHub no hay enlaces simbólicos: los índices van con su nombre final
for n in db files; do rm -f "lucea.$n"; mv "lucea.$n.tar.gz" "lucea.$n"; done
ls -lh
