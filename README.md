<p align="center"><img src="marca/lucea-completo.png" width="380" alt="Lucea OS"></p>

# Lucea OS 0.3.5

*Play. Focus. Enjoy.*

Sistema basado en Arch Linux para usar el PC como consola, con mando, o como ordenador normal con Lucea Shell, un escritorio propio sobre Wayfire.
Se prueba desde un USB sin tocar los discos y, si te convence, se instala en el SSD, solo o junto a Windows 11.

## Al encender

| Lo primero que tocas | Entra en |
|---|---|
| **A** o Start en el mando | Modo juego (Steam sobre gamescope) |
| **X** en el mando | Modo compatible (Steam Big Picture sobre GNOME) |
| Una tecla o un clic | Escritorio |
| Nada, 10 segundos | Modo juego |

Si gamescope falla dos veces, pasa solo al modo compatible. Si se queda la pantalla en negro sin fallar, reinicia y pulsa X.

## Lucea Shell

Cuatro estéticas, **Puntos** (la de serie), **Líquido**, **Blur** y **Material**, cada una con sus ajustes y animaciones guardados aparte. Se cambian en los ajustes rápidos (arriba a la derecha) o en **Ajustes de Lucea**.

| Atajo | Qué hace |
|---|---|
| Windows | Menú de aplicaciones |
| Windows + A | Ajustes rápidos |
| Windows + W | Ver todas las ventanas |
| Windows + E | Ver los tres escritorios |
| Windows + flechas | Colocar la ventana a un lado, maximizar o restaurar |
| Windows + M | Minimizar |
| Windows + D | Mostrar el escritorio |
| Windows + G | Modo juego |
| Windows + T | Terminal |
| Windows + coma | Ajustes de Lucea |
| Alt + Tab | Cambiar de ventana |
| Impr Pant | Captura de pantalla |

El dock se esconde solo y aparece al llevar el ratón al borde de la pantalla. Las aplicaciones se abren maximizadas. Las dos cosas se cambian en **Ajustes de Lucea > Escritorio**, y sus animaciones en **Animaciones**, por estilo.

El cajón, los ajustes rápidos y los avisos salen del botón que los abre y vuelven a él, y los botones se deforman al pulsarlos según el estilo. Cuánto, se elige en **Ajustes de Lucea > Animaciones > Expresividad**.

En **Líquido**, el cristal lleva un degradado con nivel (de «Sin» a «Máximo»), dirección y colores a elegir en **Ajustes de Lucea > Estética > Degradado**.

**Puntos** es blanco y negro con matriz de puntos y un solo color para señalar. Es un diseño propio, sin relación con ninguna marca.

**Aplicaciones de serie:** Firefox, Showtime (vídeo), Decibels (sonido), Papers (PDF), Calculadora, Discos, LibreOffice, GIMP, Kdenlive, OBS Studio, LocalSend, Steam, Heroic, ProtonPlus, Prism Launcher y RetroArch. Discord y Spotify se instalan solas la primera vez que se abren, porque no se pueden repartir dentro de otra imagen. Las que vienen de Flathub están en `tienda/flathub.txt`.

**Capturas:** `Impr Pant` guarda la pantalla, `Mayús + Impr Pant` una zona o una ventana, y `Super + R` empieza y para una grabación con el sonido del PC. También están en los ajustes rápidos.

**Fondos:** la aplicación **Fondos** enseña los de Lucea y los tuyos. Se añaden con el botón o arrastrando las imágenes, y se guardan en `~/.local/share/backgrounds`.

**Iconos:** hay cinco paquetes. Lucea Líquido, Blur, Material y Puntos son los de cada estilo. **Lucea Esencia** los reúne y va con cualquiera: casi sin color, con los planos de Material, el canto de luz de Líquido, la capa esmerilada de Blur y el detalle único de Puntos, en lila. Se cambian en la aplicación **Iconos**, que también añade otros paquetes desde un `.zip` o `.tar.gz` y cambia el icono de una sola aplicación (o clic derecho en el dock > Cambiar el icono). Los de otras aplicaciones se ponen en la misma forma sin tocar su dibujo. Se dibujan en `iconos/`; para volver a crearlos: `python3 iconos/generar.py perfil/airootfs/usr/share/icons` (necesita python-shapely, python-pillow y librsvg).

**Tienda** es [Shelly](https://github.com/Seafoam-Labs/Shelly-ALPM): instala aplicaciones de Flathub y paquetes de Arch. El AUR viene apagado. En esta imagen de prueba no pide contraseña para instalar, y lo instalado desaparece al apagar.

Todo se puede hacer también con el ratón. Si Wayfire no arrancara, se abre GNOME en su lugar.

## Grabarla en un USB desde Windows

1. Descarga todos los trozos de la [última versión](https://github.com/r0dr14n/lucea-os/releases/latest) y, con 7-Zip, extrae el que acaba en `.001`: sale la imagen entera.
2. Grábalo con balenaEtcher o Rufus (en Rufus, elige «modo imagen DD»). **Se borra todo el USB**: comprueba que eliges el correcto.
3. En la BIOS, desactiva Secure Boot. Antes, si Windows usa BitLocker, guarda la clave de recuperación.
4. Conecta el monitor a la RTX, pon el adaptador del mando y arranca desde el USB. Mejor con cable de red.

## Qué probar

1. Que A entra en el Modo juego y Steam se maneja entero con el mando. La primera vez tarda, porque Steam se descarga.
2. Un juego pequeño.
3. «Cambiar al escritorio» desde el menú de apagado de Steam, y volver con el icono **Modo juego**.
4. Las cuatro estéticas y sus animaciones, con **Ajustes de Lucea > Animaciones > Verla ahora**.
5. En el escritorio, abre **Diagnóstico de Lucea** y haz una foto o copia del texto.

## Instalarla junto a Windows 11

1. En Windows, guarda lo importante y la clave de BitLocker ([aka.ms/myrecoverykey](https://aka.ms/myrecoverykey)).
2. Clic derecho en Inicio > **Administración de discos** > clic derecho en C: > **Reducir volumen**. Déjalo «Sin asignar». Mínimo 40 GB.
3. Apaga con **Mayús + Apagar** y desactiva el **arranque seguro** (Secure Boot) en la placa: el USB no está firmado. Después de instalar se puede volver a encender.
4. Arranca el USB en modo UEFI, entra en el Escritorio y abre **Instalar Lucea OS**.

El instalador solo crea dos particiones dentro del hueco: su propio arranque (2 GB) y el sistema (Btrfs). No monta, no mueve ni cambia las de Windows, y la prueba automática lo comprueba byte a byte. Al encender sale el selector de Lucea, con Windows en la **B** del mando o la tecla **W**. También está en los ajustes rápidos.

**Cifrado (opcional, LUKS2):** con contraseña cada vez, o que se abra solo con el chip TPM 2.0 del PC. La segunda protege el disco si se lo llevan suelto, pero no si se llevan el PC entero.

**Arranque seguro (opcional):** algunos juegos online de Windows lo exigen. La aplicación **Arranque seguro** crea una clave propia de este PC, firma con ella el arranque y la añade a la placa junto a las de Microsoft. Hay que entrar una vez en la BIOS para borrar las claves de fábrica; la aplicación guía cada paso. Las actualizaciones se firman solas. Con el cifrado automático, la primera vez pide la contraseña y desde la misma ventana se vuelve a atar al chip. Se firman el gestor de arranque y el núcleo, no el initramfs: sirve para convivir con Windows, no como defensa frente a quien pueda tocar el disco.

**Programas de Windows:** los juegos van con Steam y Heroic. Para otros `.exe` y `.msi` está Bottles, que se abre con doble clic. Ve Descargas y el Escritorio, no el resto de archivos.

**Copias del sistema:** antes de actualizar piezas importantes se guarda una copia, y se conservan tres. Si algo va mal, se elige en el menú de arranque y Lucea ofrece dejarla fija. Los archivos personales no cambian.

**Actualizaciones:** lo de Arch viene de Arch; lo propio, del repositorio [paquetes](https://github.com/r0dr14n/lucea-os/releases/tag/paquetes), que se rehace solo cuando cambia algo.

## Límites de esta versión

- **Desde el USB todo vive en la memoria**: al apagar se pierde lo que instales. Instalada en el disco, no.
- En el USB, usuario y contraseña son `lucea` / `lucea`. No lleva acceso remoto (SSH).
- El USB necesita el arranque seguro (Secure Boot) apagado.
- El instalador no encoge particiones: el hueco se hace desde Windows.
- El cristal se aplica a los paneles de Lucea, no al interior de las aplicaciones.
- Para mandos por Bluetooth directo o adaptador oficial de Xbox faltan `xpadneo` y `xone`. Con cable o con 8BitDo no hacen falta.

## Estructura

- `perfil/`: receta de la ISO para `archiso`
- `perfil/airootfs/usr/lib/lucea/`: selector de arranque y cambio de modo
- `perfil/airootfs/usr/bin/lucea-juego`: sesión de Modo juego
- `perfil/airootfs/etc/lucea/arranque.conf`: segundos de espera, opción de serie y contraseña
- `perfil/airootfs/usr/lib/lucea/shell/`: Lucea Shell y sus ajustes
- `complemento/`: complemento de Wayfire con el cristal, el muelle y el destino del genio
- `construir.sh`: genera la ISO en Arch Linux
- `pruebas/`: comprobaciones rápidas y arranque en máquina virtual

Parte de la plantilla `releng` de [archiso](https://gitlab.archlinux.org/archlinux/archiso) (GPL-3.0-or-later). El cristal deriva del complemento «blur» de [Wayfire](https://github.com/WayfireWM/wayfire) (MIT). No es un producto oficial de Arch Linux ni de Valve.
