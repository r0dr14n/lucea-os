# Vidra OS 0.1 (imagen de prueba)

Sistema basado en Arch Linux para usar el PC como consola, con mando, o como ordenador normal con GNOME.
Esta versión arranca desde un USB y **no se instala ni toca los discos**. Sirve para saber si el Modo juego funciona en tu PC.

## Al encender

| Lo primero que tocas | Entra en |
|---|---|
| **A** o Start en el mando | Modo juego (Steam sobre gamescope) |
| **X** en el mando | Modo compatible (Steam Big Picture sobre GNOME) |
| Una tecla o un clic | Escritorio |
| Nada, 10 segundos | Modo juego |

Si gamescope falla dos veces, pasa solo al modo compatible. Si se queda la pantalla en negro sin fallar, reinicia y pulsa X.

## Grabarla en un USB desde Windows

1. Descarga `vidra-os-iso` de la pestaña Actions y descomprímelo.
2. Grábalo con balenaEtcher o Rufus (en Rufus, elige «modo imagen DD»). **Se borra todo el USB**: comprueba que eliges el correcto.
3. En la BIOS, desactiva Secure Boot. Antes, si Windows usa BitLocker, guarda la clave de recuperación.
4. Conecta el monitor a la RTX, pon el adaptador del mando y arranca desde el USB. Mejor con cable de red.

## Qué probar

1. Que A entra en el Modo juego y Steam se maneja entero con el mando. La primera vez tarda, porque Steam se descarga.
2. Un juego pequeño.
3. «Cambiar al escritorio» desde el menú de apagado de Steam, y volver con el icono **Modo juego**.
4. En el escritorio, abre **Diagnóstico de Vidra** y haz una foto o copia del texto.

## Límites de esta versión

- **Todo vive en la memoria RAM**: al apagar se pierden la sesión de Steam y los juegos descargados.
- Usuario y contraseña: `vidra` / `vidra`. No lleva acceso remoto (SSH).
- Aún no lleva Vidra Shell, instalador ni instantáneas.
- Para mandos por Bluetooth directo o adaptador oficial de Xbox faltan `xpadneo` y `xone`. Con cable o con 8BitDo no hacen falta.

## Estructura

- `perfil/`: receta de la ISO para `archiso`
- `perfil/airootfs/usr/lib/vidra/`: selector de arranque y cambio de modo
- `perfil/airootfs/usr/bin/vidra-juego`: sesión de Modo juego
- `perfil/airootfs/etc/vidra/arranque.conf`: segundos de espera, opción de serie y contraseña
- `construir.sh`: genera la ISO en Arch Linux
- `pruebas/`: comprobaciones rápidas y arranque en máquina virtual

Parte de la plantilla `releng` de [archiso](https://gitlab.archlinux.org/archlinux/archiso) (GPL-3.0-or-later). No es un producto oficial de Arch Linux ni de Valve.
