#!/bin/bash
# Comprueba que existen todos los paquetes de la imagen. Uso (en Arch): paquetes.sh pacman.conf
AQUI="$(cd "$(dirname "$0")/.." && pwd)"
bd=$(mktemp -d)
pacman --config "$1" --dbpath "$bd" -Sy >/dev/null
faltan=0
while read -r p; do
  if ! pacman --config "$1" --dbpath "$bd" -Sp --print-format '%n' "$p" >/dev/null 2>&1; then
    echo "NO EXISTE: $p"; faltan=1
  fi
done < <(sed 's/#.*//' "$AQUI/perfil/packages.x86_64" | awk 'NF {print $1}')
rm -rf "$bd"
exit "$faltan"
