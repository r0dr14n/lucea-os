#!/bin/bash
# Publica la ISO de salida/ como versión en GitHub. Lo llama iso.yml.
# GitHub no admite archivos de más de 2 GB en las versiones, así que va en un 7z por trozos, sin comprimir.
set -euo pipefail
cd "$(dirname "$0")/salida"
ISO=$(ls ./*.iso | head -1); ISO=${ISO#./}
V=$(sed -E 's/^lucea-os-([0-9]+\.[0-9]+\.[0-9]+)\..*/\1/' <<<"$ISO"); ETIQUETA="v$V"
SUMA=$(sha256sum "$ISO" | cut -d' ' -f1)
NOMBRE="lucea-os-$V.iso"
mv "$ISO" "$NOMBRE"
sudo rm -rf /var/tmp/lucea-*; df -h /var/tmp
7z a -t7z -mx=0 -v1900m "/var/tmp/lucea-os-$V.7z" "$NOMBRE" >/dev/null
cd /var/tmp
7z t "lucea-os-$V.7z.001" | tail -4
TROZOS=("lucea-os-$V.7z".0*)
echo "$SUMA  $NOMBRE" > "$NOMBRE.sha256"
cat > notas.md <<F
Versión instalable de Lucea OS. Se prueba desde un USB sin tocar los discos y se instala en el SSD, sola o junto a Windows 11.

## Descargar

La imagen va en **${#TROZOS[@]} trozos** porque GitHub no admite archivos de más de 2 GB. Descárgalos todos en la misma carpeta y:

- **Windows:** con [7-Zip](https://www.7-zip.org), clic derecho en \`lucea-os-$V.7z.001\` > 7-Zip > **Extraer aquí**. Los demás trozos se leen solos y sale \`$NOMBRE\`.
- **Linux:** \`7z x lucea-os-$V.7z.001\`

También está [entera, en un zip](https://github.com/$GITHUB_REPOSITORY/actions/runs/$GITHUB_RUN_ID), con cuenta de GitHub y durante 90 días.

## Instalar

Graba la imagen en un USB con balenaEtcher o Rufus (modo imagen DD) y sigue la [guía](https://github.com/$GITHUB_REPOSITORY#instalarla-junto-a-windows-11).

SHA-256: \`$SUMA\`
F
R="repos/$GITHUB_REPOSITORY/releases"
VIEJA=$(gh api "$R/tags/$ETIQUETA" -q .id 2>/dev/null) && gh api -X DELETE "$R/$VIEJA" || true
gh release create "$ETIQUETA" --repo "$GITHUB_REPOSITORY" --target "$GITHUB_SHA" --title "Lucea OS $V" --notes-file notas.md --latest "${TROZOS[@]}" "$NOMBRE.sha256"
