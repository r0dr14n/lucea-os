#!/bin/bash
# Abre Lucea Shell en un contenedor de Arch, sin pantalla, y hace capturas.
# Uso (como root, en Arch): shell.sh carpeta_de_capturas
set -uo pipefail
AQUI="$(cd "$(dirname "$0")/.." && pwd)"; SAL="$1"; mkdir -p "$SAL"
sed -i "/^NoExtract/d" /etc/pacman.conf
pacman -Syu --noconfirm --needed base-devel wayfire glm yyjson gtk4-layer-shell libadwaita python-gobject python-cairo python-pillow \
  grim adwaita-fonts adwaita-icon-theme gnome-text-editor gnome-console gsettings-desktop-schemas dbus mesa networkmanager \
  slurp wf-recorder wl-clipboard librsvg nautilus xorg-xwayland wireplumber seatd >/tmp/pacman.log 2>&1 || { tail -20 /tmp/pacman.log; exit 1; }
"$AQUI/complemento/compilar.sh" / || exit 1
"$AQUI/tienda/empaquetar.sh" /tmp/tienda || exit 1
pacman -U --noconfirm /tmp/tienda/shelly-*.pkg.tar.*  2>&1 | tail -4
mkdir -p /run/dbus && dbus-daemon --system --fork
flatpak update --appstream 2>&1 | tail -3
flatpak remotes --columns=name,url; ls /etc/flatpak/remotes.d /usr/share/flatpak/remotes.d 2>&1
cp -a "$AQUI/perfil/airootfs/usr/lib/lucea" /usr/lib/
mkdir -p /usr/local/share && cp -a "$AQUI/perfil/airootfs/usr/local/share/applications" /usr/local/share/
cp -a "$AQUI"/perfil/airootfs/usr/bin/lucea-* /usr/bin/; chmod +x /usr/bin/lucea-* /usr/lib/lucea/shell/*
cp -a "$AQUI/perfil/airootfs/usr/share/icons" "$AQUI/perfil/airootfs/usr/share/backgrounds" "$AQUI/perfil/airootfs/usr/share/applications" "$AQUI/perfil/airootfs/usr/share/lucea" /usr/share/
gtk-update-icon-cache -qf /usr/share/icons/hicolor
export XDG_RUNTIME_DIR=/tmp/rt HOME=/tmp/casa LANG=C.UTF-8 XDG_CURRENT_DESKTOP=Lucea:Wayfire
mkdir -p /tmp/casa && cp -a "$AQUI/perfil/airootfs/etc/skel/." /tmp/casa/
pacman -S --noconfirm glibc >/dev/null 2>&1   # la imagen de Docker viene sin idiomas
sed -i "s/^#es_ES.UTF-8/es_ES.UTF-8/" /etc/locale.gen; locale-gen >/dev/null; export LANG=es_ES.UTF-8
# Tres aplicaciones ajenas inventadas: una con icono cuadrado, otra redondo y otra con una silueta clara
python3 - <<'PY'
from PIL import Image, ImageDraw
for n, f in {"cuadrada": lambda d: (d.rounded_rectangle((20, 20, 236, 236), 40, "#d8412f"), d.ellipse((90, 90, 166, 166), "white")),
             "redonda": lambda d: (d.ellipse((12, 12, 244, 244), "#1b2c4a"), d.rectangle((100, 70, 156, 186), "#8fd0ff")),
             "Consolaciones larguísimas de texto": lambda d: d.rectangle((60, 60, 200, 200), "#40c080"), "Diagnóstico de texto": lambda d: d.rectangle((60, 60, 200, 200), "#c08040"), "clara": lambda d: d.polygon([(128, 30), (226, 220), (30, 220)], "white")}.items():
    i = Image.new("RGBA", (256, 256)); f(ImageDraw.Draw(i)); i.save(f"/usr/share/pixmaps/ajena-{n}.png")
    open(f"/usr/share/applications/ajena-{n}.desktop", "w").write(f"[Desktop Entry]\nType=Application\nName={n.capitalize()}\nExec=true\nIcon=ajena-{n}\n")
PY
useradd -M -d "$HOME" prueba; mkdir -p "$XDG_RUNTIME_DIR" "$HOME"; chmod 700 "$XDG_RUNTIME_DIR"
chown -R prueba "$XDG_RUNTIME_DIR" "$HOME" "$SAL"; chmod a+rw /dev/dri/* 2>/dev/null
export WLR_BACKENDS=drm WLR_LIBINPUT_NO_DEVICES=1 WLR_RENDERER=gles2 WLR_RENDERER_ALLOW_SOFTWARE=1 GSK_RENDERER=cairo
ls -l /dev/dri 2>&1
for d in /sys/class/drm/card[0-9]; do
  case "$(readlink -f "$d")" in *vkms*) export WLR_DRM_DEVICES="/dev/dri/${d##*/}" ;; esac
done
echo "Pantalla virtual: ${WLR_DRM_DEVICES:?falta vkms}"
SEATD_VTBOUND=0 seatd -u prueba >/tmp/seatd.log 2>&1 &
export LIBSEAT_BACKEND=seatd SEATD_VTBOUND=0
export SAL
setpriv --reuid prueba --regid prueba --clear-groups timeout -k 5 720 dbus-run-session -- python3 -u "$AQUI/pruebas/shell_pasos.py"
cp "$HOME/.local/state/lucea/shell.log" /tmp/wayfire.log "$SAL/" 2>/dev/null
tail -60 "$SAL/shell.log"; grep -aE '^(EE|WW)|lucea' "$SAL/wayfire.log" | tail -40

# Al final, para no retrasar las capturas: que existan todos los paquetes de la imagen
echo "== Paquetes de la imagen"
grep -vE '^(shelly|lucea-os)' "$AQUI/perfil/packages.x86_64" > /tmp/lista
sed 's#\$AQUI/perfil/packages.x86_64#/tmp/lista#' "$AQUI/pruebas/paquetes.sh" > /tmp/paquetes.sh
bash /tmp/paquetes.sh "$AQUI/perfil/pacman.conf" && echo "Existen todos"
