"""Los dibujos de los iconos de color, en una caja de 0 a 100. Cada pieza lleva un papel, no un color:
A = principal, B = capa de detrás, H = hueco. Cada estilo decide luego con qué los pinta."""
import math


def R(x, y, w, h, r, c="A"):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{{{c}}}"/>'


def C(x, y, r, c="A"):
    return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{{{c}}}"/>'


def E(x, y, rx, ry, c="A"):
    return f'<ellipse cx="{x}" cy="{y}" rx="{rx}" ry="{ry}" fill="{{{c}}}"/>'


def P(d, c="A"):
    """Relleno con las esquinas suavizadas por un trazo del mismo color."""
    return f'<path d="{d}" fill="{{{c}}}"/>'


def L(d, w=8, c="A"):
    return f'<path d="{d}" fill="none" stroke="{{{c}}}" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round"/>'


def Q(d, w=6, c="A"):
    """Figura rellena de esquinas redondas. Solo para piezas opacas."""
    return (f'<path d="{d}" fill="{{{c}}}" stroke="{{{c}}}" stroke-width="{w}" stroke-linejoin="round"/>')


def aro(x, y, r, w=8, c="A"):
    return f'<circle cx="{x}" cy="{y}" r="{r}" fill="none" stroke="{{{c}}}" stroke-width="{w}"/>'


def rueda(x, y, r, dientes=8, c="A", hueco=.36):
    n, pts = dientes * 24, []
    for i in range(n):
        a = 2 * math.pi * i / n
        k = max(-1, min(1, math.cos(dientes * a) * 2.2))
        q = r * (.89 + .11 * k)
        pts.append(f"{x + q * math.sin(a):.1f} {y - q * math.cos(a):.1f}")
    return P("M" + "L".join(pts) + "Z", c) + C(x, y, r * hueco, "H")


GOTA = "M46 11 C48 8.500 52 8.500 54 11 C61 20 82 43 82 60 C82 77.700 67.700 91 50 91 C32.300 91 18 77.700 18 60 C18 43 39 20 46 11 Z"
NUBE = "M30 78 a18 18 0 0 1 -3 -35.700 a24 24 0 0 1 45 -3 a19.500 19.500 0 0 1 0 38.700 z"
BURBUJA = "M24 14 H76 a14 14 0 0 1 14 14 V56 a14 14 0 0 1 -14 14 H48 L30 86 a3 3 0 0 1 -5 -2.200 V70 H24 a14 14 0 0 1 -14 -14 V28 a14 14 0 0 1 14 -14 z"

D = {
    "gota": P(GOTA) + L("M43 48 V71 H59", 8, "H") + L("M30 53 C32 47 35 42 39 37", 4, "B"),
    "carpeta": P("M12 30 a10 10 0 0 1 10 -10 H38 a8 8 0 0 1 6 2.700 L50 29 H78 a10 10 0 0 1 10 10 V60 H12 z", "B") + R(8, 38, 84, 44, 11),
    "terminal": R(8, 15, 84, 70, 16, "B") + L("M28 36 L43 50 L28 64", 9) + L("M53 65 H72", 9),
    "editor": R(16, 8, 58, 84, 12, "B") + L("M30 28 H58 M30 44 H50", 6) + Q("M48 78 L51 64 L80 35 L90 45 L61 74 Z", 7),
    "pulso": R(8, 14, 84, 72, 16, "B") + L("M18 52 H33 L43 30 L56 70 L65 52 H82", 7.5),
    "lupa_pulso": C(43, 43, 33, "B") + aro(43, 43, 31, 8) + L("M68 68 L87 87", 11) + L("M25 45 H34 L40 34 L47 54 L52 45 H61", 5),
    "rueda": rueda(50, 50, 42),
    "deslizadores": L("M14 28 H86 M14 72 H86", 9, "B") + C(63, 28, 14) + C(37, 72, 14) + C(63, 28, 5, "H") + C(37, 72, 5, "H"),
    "mando": P("M31 24 H69 C84 24 90 38 93 56 C96 74 90 81 82 81 C73 81 70 67 63 65 H37 C30 67 27 81 18 81 C10 81 4 74 7 56 C10 38 16 24 31 24 Z")
    + L("M32 37 V53 M24 45 H40", 6.5, "H") + C(63, 50, 4.6, "H") + C(74, 41, 4.6, "H"),
    "bolsa": L("M34 38 V28 a16 16 0 0 1 32 0 V38", 7.5, "B") + P("M22 32 H78 a8 8 0 0 1 8 7.200 L90 78 a11 11 0 0 1 -11 12 H21 a11 11 0 0 1 -11 -12 L14 39.200 a8 8 0 0 1 8 -7.200 z")
    + L("M34 57 a17 17 0 0 0 32 0", 7, "H"),
    "globo": C(50, 50, 41, "B") + aro(50, 50, 38, 7.5) + '<ellipse cx="50" cy="50" rx="17" ry="38" fill="none" stroke="{A}" stroke-width="6.5"/>' + L("M14 50 H86", 6.5),
    "sobre": R(8, 18, 84, 64, 14, "B") + P("M22 18 H78 a14 14 0 0 1 13 9 L58 53 a13 13 0 0 1 -16 0 L9 27 a14 14 0 0 1 13 -9 z"),
    "calendario": R(12, 16, 76, 74, 14, "B") + P("M26 16 H74 a14 14 0 0 1 14 14 V38 H12 V30 a14 14 0 0 1 14 -14 z") + L("M32 9 V20 M68 9 V20", 8)
    + "".join(C(x, y, 5.2) for y in (54, 72) for x in (32, 50, 68)),
    "reloj": C(50, 50, 42, "B") + aro(50, 50, 38, 8) + L("M50 28 V51 L65 60", 8),
    "tiempo": C(66, 34, 21, "B") + P(NUBE),
    "pin": E(50, 86, 24, 7, "B") + P("M50 86 C42 76 20 58 20 38 a30 30 0 0 1 60 0 C80 58 58 76 50 86 z") + C(50, 38, 11.5, "H"),
    "camara": P("M34 24 L39 16 a8 8 0 0 1 6.500 -3.500 H54.500 a8 8 0 0 1 6.500 3.500 L66 24 z", "B") + R(8, 24, 84, 60, 15) + C(50, 54, 19, "H") + C(50, 54, 11),
    "nota": E(28, 74, 17, 14) + E(72, 66, 17, 14) + P("M37 26 a7 7 0 0 1 5.500 -6.800 L80 11 a7 7 0 0 1 8.500 6.800 V66 H80 V32 L45 40 V74 H37 z") ,
    "disco": C(50, 50, 42, "B") + C(50, 50, 26) + C(50, 50, 8, "H"),
    "video": R(8, 16, 84, 68, 16, "B") + Q("M41 36 L63 50 L41 64 Z", 9),
    "calculadora": R(16, 7, 68, 86, 15, "B") + R(27, 18, 46, 17, 6) + "".join(C(x, y, 5.6) for y in (50, 65, 80) for x in (32, 50, 68)),
    "personas": C(66, 36, 13, "B") + P("M52 80 a21 21 0 0 1 40 -8 a8 8 0 0 1 -8 8 z", "B") + C(38, 33, 17) + P("M8 80 a30 27 0 0 1 60 0 a5 5 0 0 1 -5 5 H13 a5 5 0 0 1 -5 -5 z"),
    "foto": R(8, 14, 84, 72, 16, "B") + C(68, 34, 8.5) + P("M8 70 L31 43 a7 7 0 0 1 10.500 0 L56 61 L63 53 a7 7 0 0 1 10 0 L92 73 a16 13 0 0 1 -16 13 H24 a16 16 0 0 1 -16 -16 z"),
    "notas": R(14, 10, 72, 80, 14, "B") + P("M28 10 H72 a14 14 0 0 1 14 14 V28 H14 V24 a14 14 0 0 1 14 -14 z") + L("M29 46 H71 M29 60 H71 M29 74 H52", 6),
    "disco_duro": R(10, 12, 80, 76, 15, "B") + P("M10 56 H90 V73 a15 15 0 0 1 -15 15 H25 a15 15 0 0 1 -15 -15 z") + C(74, 72, 5, "H") + L("M27 72 H48", 6, "H"),
    "cremallera": R(18, 7, 64, 86, 14, "B") + L("M45 14 H53 M49 26 H57 M45 38 H53", 6.5) + R(41, 48, 20, 30, 8) + R(47.5, 63, 7, 9, 3, "H"),
    "llave": aro(32, 50, 18, 11) + L("M50 50 H88 M74 50 V65 M87 50 V61", 10),
    "captura": L("M10 32 V22 a12 12 0 0 1 12 -12 H32 M68 10 H78 a12 12 0 0 1 12 12 V32 M90 68 V78 a12 12 0 0 1 -12 12 H68 M32 90 H22 a12 12 0 0 1 -12 -12 V68", 8.5) + C(50, 50, 21, "B") + C(50, 50, 12),
    "impresora": R(26, 9, 48, 30, 7, "B") + R(8, 33, 84, 42, 13) + R(27, 57, 46, 34, 6, "H") + L("M37 70 H63 M37 80 H54", 5),
    "letra": R(8, 10, 84, 80, 16, "B") + L("M29 74 L47 27 H53 L71 74 M36 58 H64", 8.5),
    "burbuja": P(BURBUJA) + C(33, 42, 5.500, "H") + C(50, 42, 5.500, "H") + C(67, 42, 5.500, "H"),
    "codigo": L("M31 28 L11 50 L31 72 M69 28 L89 50 L69 72", 10) + L("M58 20 L42 80", 9, "B"),
    "papelera": L("M38 20 V16 a6 6 0 0 1 6 -6 H56 a6 6 0 0 1 6 6 V20", 7, "B") + R(12, 19, 76, 13, 6.5) + P("M20 38 H80 L76 82 a11 11 0 0 1 -11 10 H35 a11 11 0 0 1 -11 -10 z")
    + L("M41 50 L42.500 78 M59 50 L57.500 78", 6, "H"),
    "ayuda": C(50, 50, 42, "B") + L("M37 38 a13.500 13.500 0 1 1 19 12.500 c-4 2 -6 4 -6 9", 9) + C(50, 74, 6),
    "info": C(50, 50, 42, "B") + C(50, 29, 6.5) + L("M50 47 V72", 10),
    "actualizar": L("M83 44 a34 34 0 0 0 -62 -12 M17 56 a34 34 0 0 0 62 12", 9.5) + Q("M13 17 L16 37 L35 31 Z", 6) + Q("M87 83 L84 63 L65 69 Z", 6),
    "teclado": R(6, 22, 88, 56, 14, "B") + "".join(C(x, y, 4.6) for y, xs in ((38, (22, 36, 50, 64, 78)), (51, (22, 36, 50, 64, 78))) for x in xs) + L("M34 65 H66", 7),
    "raton": R(24, 7, 52, 86, 26, "B") + '<rect x="27.500" y="10.500" width="45" height="79" rx="22.500" fill="none" stroke="{A}" stroke-width="7"/>' + L("M50 25 V38", 8),
    "pantalla": R(7, 11, 86, 60, 13) + R(16, 20, 68, 42, 6, "H") + L("M50 72 V86 M32 88 H68", 8, "B"),
    "wifi": L("M12 40 a55 55 0 0 1 76 0", 9.5, "B") + L("M27 56 a33 33 0 0 1 46 0", 9.5) + C(50, 75, 8.5),
    "bluetooth": L("M28 31 L71 68 L50 89 V11 L71 32 L28 69", 8.5),
    "altavoz": P("M10 40 a7 7 0 0 1 7 -7 H28 L46 17 a5 5 0 0 1 8 4 V79 a5 5 0 0 1 -8 4 L28 67 H17 a7 7 0 0 1 -7 -7 z") + L("M66 37 a18 18 0 0 1 0 26", 8) + L("M76 23 a38 38 0 0 1 0 54", 8, "B"),
    "rayo": C(50, 50, 42, "B") + Q("M55 17 L28 55 H47 L44 83 L72 44 H53 Z", 5),
    "colores": C(50, 33, 25, "B") + C(33, 63, 25, "B") + C(67, 63, 25, "B") + C(50, 53, 11),
    "microfono": R(34, 7, 32, 54, 16) + L("M20 46 a30 30 0 0 0 60 0 M50 77 V91", 8, "B"),
    "libro": P("M50 24 C40 14 24 13 12 15 a5 5 0 0 0 -4 5 V74 a5 5 0 0 0 6 5 C27 77 41 79 50 88 z") + P("M50 24 C60 14 76 13 88 15 a5 5 0 0 1 4 5 V74 a5 5 0 0 1 -6 5 C73 77 59 79 50 88 z", "B"),
    "lupa": C(43, 43, 33, "B") + aro(43, 43, 30, 9) + L("M67 67 L87 87", 11.5),
    "escudo": P("M50 7 L83 18 a6 6 0 0 1 4 6 V48 C87 70 70 86 50 94 C30 86 13 70 13 48 V24 a6 6 0 0 1 4 -6 z", "B") + L("M33 50 L45 62 L68 37", 9),
    "caja": P("M46 9 a8 8 0 0 1 8 0 L86 27 L50 47 L14 27 z") + P("M10 34 L46 54 V92 L14 74 a8 8 0 0 1 -4 -7 z", "B") + P("M90 34 L54 54 V92 L86 74 a8 8 0 0 0 4 -7 z", "B"),
    "cuadros": R(10, 10, 35, 35, 11) + R(55, 10, 35, 35, 11, "B") + R(10, 55, 35, 35, 11, "B") + R(55, 55, 35, 35, 11),
    "candado": L("M30 46 V31 a20 20 0 0 1 40 0 V46", 9, "B") + R(16, 42, 68, 50, 14) + C(50, 63, 7, "H") + L("M50 66 V76", 6, "H"),
    "pagina": R(18, 7, 64, 86, 13, "B") + L("M33 30 H67 M33 46 H67 M33 62 H55", 7),
    "hoja": R(10, 12, 80, 76, 14, "B") + L("M14 38 H86 M14 62 H86 M37 16 V84 M63 16 V84", 6),
    "presenta": R(8, 13, 84, 58, 12, "B") + L("M50 72 L36 91 M50 72 L64 91", 7, "B") + L("M29 55 V44 M43 55 V33 M57 55 V39 M71 55 V27", 8),
    "tele": R(7, 24, 86, 60, 14, "B") + L("M33 9 L50 24 L67 9", 7) + L("M24 42 H52 M24 56 H42", 6.5) + Q("M62 45 L76 54 L62 63 Z", 6),
    "disquete": P("M22 9 H66 L91 34 V78 a13 13 0 0 1 -13 13 H22 a13 13 0 0 1 -13 -13 V22 a13 13 0 0 1 13 -13 z") + R(29, 54, 42, 37, 6, "H") + R(30, 9, 32, 20, 5, "H"),
    "pincel": L("M20 80 C30 82 40 78 40 66 a11 11 0 0 0 -22 0 C18 74 14 77 10 78 C13 80 16 80 20 80", 7) + L("M44 56 L85 14", 12, "B"),
    "movil": R(25, 5, 50, 90, 14) + R(32, 16, 36, 62, 4, "H") + C(50, 86.500, 3.500, "H"),
    "servidor": R(10, 12, 80, 34, 11) + R(10, 54, 80, 34, 11, "B") + C(72, 29, 5, "H") + C(72, 71, 5) + L("M25 29 H45", 6, "H") + L("M25 71 H45", 6),
    "usb": R(32, 8, 36, 28, 6, "B") + R(24, 33, 52, 59, 14) + L("M42 18 V25 M58 18 V25", 5) + L("M42 62 L48 69 L60 55", 6.5, "H"),
    "corazon": P("M50 88 C24 70 8 54 8 34 a22 22 0 0 1 42 -9 a22 22 0 0 1 42 9 C92 54 76 70 50 88 z"),
    "paisaje": R(7, 11, 86, 60, 13, "B") + C(67, 29, 7.500) + P("M7 60 L28 38 a7 7 0 0 1 10 0 L52 53 L60 45 a7 7 0 0 1 10 0 L93 63 a13 13 0 0 1 -12 8 H20 a13 13 0 0 1 -13 -11 z")
    + L("M33 87 H67", 8),
    "formas": R(10, 10, 35, 35, 11) + C(72.5, 27.5, 18, "B") + P("M23.200 58 a5 5 0 0 1 8.600 0 L45 82 a5 5 0 0 1 -4.300 7.500 H14.300 a5 5 0 0 1 -4.300 -7.500 z", "B")
    + P("M68.250 57 a6 6 0 0 1 8.500 0 L88 68.250 a6 6 0 0 1 0 8.500 L76.750 88 a6 6 0 0 1 -8.500 0 L57 76.750 a6 6 0 0 1 0 -8.500 z"),
    "accesible": aro(50, 50, 39, 7, "B") + C(50, 27, 7) + L("M28 40 L50 45 L72 40 M50 45 V58 M38 78 L50 58 L62 78", 7.5),
}

# dibujo, tono (0-360), segundo tono, forma en Material y nombres con los que lo piden los programas
APPS = [
    ("gota", 252, 188, "flor", "preferences-desktop-theme es.lucea.Ajustes lucea-ajustes"),
    ("paisaje", 200, 262, "galleta", "es.lucea.Fondos"),
    ("formas", 286, 330, "circulo", "es.lucea.Iconos"),
    ("carpeta", 208, 190, "circulo", "org.gnome.Nautilus system-file-manager org.gnome.Files nautilus thunar org.xfce.thunar"),
    ("terminal", 222, 262, "galleta", "org.gnome.Console utilities-terminal org.gnome.Terminal org.gnome.Ptyxis foot gnome-terminal"),
    ("editor", 36, 14, "circulo", "org.gnome.TextEditor accessories-text-editor org.gnome.gedit text-editor"),
    ("lupa_pulso", 172, 205, "galleta", "utilities-system-monitor lucea-diagnostico"),
    ("pulso", 152, 180, "circulo", "org.gnome.SystemMonitor gnome-system-monitor org.gnome.SystemMonitor.Devel"),
    ("mando", 268, 318, "flor", "input-gaming applications-games lucea-modo-juego"),
    ("bolsa", 330, 14, "galleta", "shelly com.shellyorg.shelly org.gnome.Software system-software-install"),
    ("rueda", 220, 212, "flor", "org.gnome.Settings preferences-system gnome-control-center org.gnome.ControlCenter applications-system"),
    ("deslizadores", 190, 226, "circulo", "org.gnome.tweaks gnome-tweaks org.gnome.Tweaks preferences-other"),
    ("foto", 200, 160, "circulo", "org.gnome.Loupe image-viewer org.gnome.eog eog org.gnome.Photos multimedia-photo-viewer"),
    ("teclado", 240, 214, "galleta", "ibus-setup ibus-keyboard preferences-desktop-keyboard input-keyboard preferences-desktop-locale"),
    ("colores", 300, 30, "circulo", "org.gnome.ColorProfileViewer gnome-color-manager preferences-color preferences-desktop-color"),
    ("globo", 214, 188, "circulo", "web-browser internet-web-browser org.gnome.Epiphany applications-internet"),
    ("sobre", 206, 228, "galleta", "internet-mail org.gnome.Geary mail-client"),
    ("calendario", 4, 24, "galleta", "org.gnome.Calendar x-office-calendar office-calendar"),
    ("reloj", 28, 48, "flor", "org.gnome.clocks preferences-system-time"),
    ("tiempo", 212, 192, "circulo", "org.gnome.Weather weather-app"),
    ("pin", 142, 172, "circulo", "org.gnome.Maps maps-app"),
    ("camara", 340, 300, "galleta", "org.gnome.Snapshot org.gnome.Cheese camera-photo camera-web accessories-camera"),
    ("nota", 336, 286, "circulo", "org.gnome.Music multimedia-audio-player org.gnome.Decibels applications-multimedia"),
    ("video", 12, 338, "galleta", "org.gnome.Totem org.gnome.Showtime multimedia-video-player video-player"),
    ("calculadora", 24, 40, "galleta", "org.gnome.Calculator accessories-calculator"),
    ("personas", 170, 200, "circulo", "org.gnome.Contacts x-office-address-book system-users"),
    ("notas", 44, 28, "galleta", "org.gnome.Notes bijiben notes-app"),
    ("disco_duro", 216, 236, "galleta", "org.gnome.DiskUtility gnome-disks disk-utility"),
    ("cremallera", 32, 14, "galleta", "org.gnome.FileRoller file-roller archive-manager"),
    ("llave", 46, 28, "flor", "org.gnome.seahorse.Application org.gnome.World.Secrets preferences-desktop-user-password"),
    ("captura", 286, 330, "circulo", "org.gnome.Screenshot applets-screenshooter"),
    ("impresora", 214, 196, "galleta", "printer preferences-devices-printer"),
    ("letra", 262, 288, "galleta", "org.gnome.font-viewer preferences-desktop-font"),
    ("burbuja", 146, 172, "circulo", "internet-chat org.gnome.Polari internet-group-chat"),
    ("codigo", 230, 268, "galleta", "applications-development org.gnome.Builder text-x-code"),
    ("ayuda", 198, 222, "circulo", "help-browser org.gnome.Yelp system-help"),
    ("info", 208, 230, "circulo", "help-about dialog-information org.gnome.Settings-about"),
    ("actualizar", 150, 186, "flor", "system-software-update software-update-available"),
    ("raton", 222, 200, "circulo", "input-mouse preferences-desktop-mouse"),
    ("pantalla", 210, 250, "galleta", "video-display preferences-desktop-display computer"),
    ("wifi", 202, 224, "circulo", "network-wireless preferences-system-network"),
    ("bluetooth", 218, 240, "circulo", "bluetooth preferences-system-bluetooth"),
    ("altavoz", 318, 280, "circulo", "multimedia-volume-control preferences-desktop-sound audio-speakers org.pulseaudio.pavucontrol"),
    ("rayo", 48, 26, "flor", "preferences-system-power org.gnome.PowerStats gnome-power-statistics"),
    ("microfono", 0, 330, "circulo", "org.gnome.SoundRecorder audio-input-microphone"),
    ("libro", 20, 40, "galleta", "org.gnome.Books ebook-reader accessories-dictionary"),
    ("pagina", 6, 350, "galleta", "org.gnome.Evince org.gnome.Papers evince document-viewer"),
    ("lupa", 206, 250, "circulo", "system-search org.gnome.baobab"),
    ("escudo", 156, 190, "circulo", "security-high preferences-system-privacy firewall-config"),
    ("caja", 30, 16, "galleta", "package-manager system-installer"),
    ("cuadros", 226, 268, "flor", "application-x-executable application-default-icon applications-other"),
    ("candado", 210, 180, "circulo", "system-lock-screen preferences-desktop-screensaver"),
    ("pagina", 214, 200, "galleta", "applications-office x-office-document-app"),
    ("tele", 284, 322, "galleta", "video-television tv-app"),
    ("pincel", 316, 28, "flor", "applications-graphics preferences-desktop-wallpaper"),
    ("movil", 224, 252, "galleta", "phone"),
    ("servidor", 220, 206, "galleta", "network-server network-workgroup network-wired"),
    ("disco_duro", 212, 222, "galleta", "drive-harddisk drive-harddisk-system drive-multidisk drive-harddisk-solidstate"),
    ("usb", 168, 196, "galleta", "drive-removable-media drive-harddisk-usb media-removable media-flash"),
    ("disco", 262, 196, "circulo", "media-optical drive-optical media-optical-cd media-optical-dvd"),
    ("accesible", 208, 180, "circulo", "preferences-desktop-accessibility"),
    ("papelera", 214, 226, "circulo", "user-trash trash-app"),
]

# nombre: (dibujo del emblema o nada, tono)
CARPETAS = {
    "folder": (None, 208), "folder-open": (None, 208), "folder-documents": ("pagina", 214), "folder-download": ("bajar", 160),
    "folder-music": ("nota", 330), "folder-pictures": ("foto", 190), "folder-videos": ("play", 12), "folder-publicshare": ("personas", 172),
    "folder-templates": ("codigo", 262), "folder-remote": ("globo", 226), "user-home": ("casa", 208), "user-desktop": ("pantalla", 236),
    "folder-games": ("mando", 280), "folder-recent": ("reloj", 34), "folder-starred": ("corazon", 344),
}
D["bajar"] = L("M50 14 V64 M27 44 L50 67 L73 44", 12) + L("M20 86 H80", 11)
D["play"] = Q("M30 20 L76 50 L30 80 Z", 14)
D["casa"] = P("M44 13 a9 9 0 0 1 12 0 L89 43 a6 6 0 0 1 -4 10 H82 V78 a10 10 0 0 1 -10 10 H28 a10 10 0 0 1 -10 -10 V53 H15 a6 6 0 0 1 -4 -10 z") + R(41, 58, 18, 30, 6, "H")

ARCHIVOS = {
    "text-x-generic": ("lineas", 214, "text-plain text-x-readme unknown"),
    "image-x-generic": ("foto", 190, "image-png image-jpeg image-svg+xml"), "audio-x-generic": ("nota", 330, "audio-mpeg audio-flac"),
    "video-x-generic": ("play", 12, "video-mp4"), "package-x-generic": ("caja", 32, "application-zip application-x-tar application-x-compressed-tar"),
    "application-pdf": ("pagina", 2, "x-office-document-pdf"), "x-office-document": ("lineas", 220, "application-vnd.oasis.opendocument.text"),
    "x-office-spreadsheet": ("hoja", 148, "text-csv"), "x-office-presentation": ("presenta", 26, ""), "text-html": ("globo", 206, "application-xml"),
    "text-x-script": ("codigo", 256, "text-x-python application-x-shellscript application-json text-x-csrc application-javascript"),
    "font-x-generic": ("letra", 286, "font-ttf font-otf"), "application-x-generic": ("cuadros", 226, "application-octet-stream"),
    "application-x-cd-image": ("disco", 196, "application-x-iso9660-image"), "application-certificate": ("escudo", 160, ""),
}
D["lineas"] = L("M12 22 H88 M12 50 H88 M12 78 H56", 11)

# Estilo Puntos: qué piezas de cada dibujo van en rojo, por su orden. Los que no salen aquí no llevan rojo
ROJO = {
    "gota": (1,), "terminal": (2,), "editor": (2,), "pulso": (1,), "lupa_pulso": (3,), "rueda": (1,), "deslizadores": (3,), "mando": (3,),
    "bolsa": (2,), "calendario": (8,), "reloj": (2,), "tiempo": (0,), "pin": (2,), "camara": (3,), "nota": (0,), "disco": (2,),
    "video": (1,), "calculadora": (10,), "foto": (1,), "disco_duro": (2,), "cremallera": (3,), "captura": (2,), "burbuja": (3,), "codigo": (1,),
    "ayuda": (2,), "info": (1,), "actualizar": (1,), "teclado": (11,), "raton": (2,), "wifi": (2,), "altavoz": (1,), "rayo": (1,), "colores": (3,),
    "microfono": (0,), "escudo": (1,), "cuadros": (3,), "candado": (2, 3), "tele": (3,), "movil": (2,), "servidor": (2,), "usb": (3,),
    "paisaje": (1,), "formas": (3,), "accesible": (1,), "corazon": (0,), "personas": (1,), "llave": (0,), "presenta": (2,), "pincel": (0,), "play": (0,), "bajar": (1,), "casa": (1,),
}
