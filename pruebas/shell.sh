#!/bin/bash
# Abre Vidra Shell en un contenedor de Arch, sin pantalla, y hace capturas.
# Uso (como root, en Arch): shell.sh carpeta_de_capturas
set -uo pipefail
AQUI="$(cd "$(dirname "$0")/.." && pwd)"; SAL="$1"; mkdir -p "$SAL"
pacman -Syu --noconfirm --needed base-devel wayfire glm yyjson gtk4-layer-shell libadwaita python-gobject python-pillow \
  grim adwaita-fonts adwaita-icon-theme gnome-text-editor gnome-console gsettings-desktop-schemas dbus mesa networkmanager \
  xorg-xwayland wireplumber >/tmp/pacman.log 2>&1 || { tail -20 /tmp/pacman.log; exit 1; }
"$AQUI/complemento/compilar.sh" / || exit 1
cp -a "$AQUI/perfil/airootfs/usr/lib/vidra" /usr/lib/
cp -a "$AQUI"/perfil/airootfs/usr/bin/vidra-* /usr/bin/; chmod +x /usr/bin/vidra-* /usr/lib/vidra/shell/*
cp -a "$AQUI/perfil/airootfs/usr/share/backgrounds" "$AQUI/perfil/airootfs/usr/share/applications" /usr/share/
export XDG_RUNTIME_DIR=/tmp/rt HOME=/tmp/casa LANG=C.UTF-8 XDG_CURRENT_DESKTOP=Vidra:Wayfire
useradd -M -d "$HOME" prueba; mkdir -p "$XDG_RUNTIME_DIR" "$HOME"; chmod 700 "$XDG_RUNTIME_DIR"
chown -R prueba "$XDG_RUNTIME_DIR" "$HOME" "$SAL"; chmod a+rw /dev/dri/* 2>/dev/null
export WLR_BACKENDS=headless WLR_LIBINPUT_NO_DEVICES=1 WLR_RENDERER=gles2 WLR_RENDERER_ALLOW_SOFTWARE=1 GSK_RENDERER=cairo
ls -l /dev/dri 2>&1
for d in /sys/class/drm/card[0-9]; do
  echo "$d $(readlink -f "$d")"
  # vgem solo deja reservar memoria desde el nodo principal
  case "$(readlink -f "$d")" in *vgem*) export WLR_RENDER_DRM_DEVICE="/dev/dri/${d##*/}" ;; esac
done
echo "Gráfica: ${WLR_RENDER_DRM_DEVICE:-ninguna}"
export SAL
setpriv --reuid prueba --regid prueba --clear-groups timeout -k 5 260 dbus-run-session -- python3 -u "$AQUI/pruebas/shell_pasos.py"
cp "$HOME/.local/state/vidra/shell.log" /tmp/wayfire.log "$SAL/" 2>/dev/null
tail -60 "$SAL/shell.log"; grep -aE '^(EE|WW)|vidra' "$SAL/wayfire.log" | tail -40
