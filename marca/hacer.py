#!/usr/bin/env python3
"""Dibuja el logo de Lucea OS (vectorial) y saca de él todas las versiones que usa el sistema."""
import pathlib
import subprocess
AQUI = pathlib.Path(__file__).parent
# Coordenadas sobre un lienzo de 1400 x 1240
GOTA = "M52 500C52 410 82 335 135 278L310 112C350 70 400 46 455 46C552 46 631 125 631 235L631 600C631 652 610 684 575 706L385 829C200 800 52 672 52 500Z"
BASE = ("M52 500L52 850C52 1036 203 1187 390 1187L965 1187C1045 1187 1112 1156 1160 1100L1290 932C1328 884 1348 840 1348 797"
        "C1348 718 1284 655 1200 655L830 655C738 655 672 685 610 746C556 800 512 832 445 832C225 832 52 684 52 500Z")
PLIEGUE = "M385 829L575 706C606 686 624 662 629 630C628 680 622 715 606 750C556 800 512 832 445 832C425 832 404 831 385 829Z"
TAPA = "M445 832C512 832 556 800 610 746C672 685 738 655 830 655L1200 655C1284 655 1348 718 1348 797C1348 814 1345 832 1339 849L520 849C490 849 466 842 445 832Z"
FONDO = "M405 836C440 1010 600 1130 870 1150C930 1168 965 1187 965 1187C1045 1187 1112 1156 1160 1100L1290 932C1318 897 1334 868 1339 849L520 849C480 849 440 842 405 836Z"

COLOR = f'''<defs>
<linearGradient id="g" x1=".2" y1="0" x2=".5" y2="1"><stop offset="0" stop-color="#8b8a96"/><stop offset=".45" stop-color="#4c4c5c"/><stop offset="1" stop-color="#6a72a0"/></linearGradient>
<linearGradient id="g2" x1="0" y1="0" x2="1" y2="0"><stop offset=".55" stop-color="#b9b8cf" stop-opacity="0"/><stop offset=".9" stop-color="#b9b8cf" stop-opacity=".8"/><stop offset="1" stop-color="#8f93ad" stop-opacity=".55"/></linearGradient>
<radialGradient id="g3" gradientUnits="userSpaceOnUse" cx="565" cy="150" r="230"><stop offset="0" stop-color="#ead6d3" stop-opacity=".85"/><stop offset="1" stop-color="#ead6d3" stop-opacity="0"/></radialGradient>
<linearGradient id="b" gradientUnits="userSpaceOnUse" x1="52" y1="0" x2="1340" y2="0"><stop offset="0" stop-color="#7a5fb4"/><stop offset=".3" stop-color="#574a86"/><stop offset=".5" stop-color="#56628f"/><stop offset="1" stop-color="#8fb0da"/></linearGradient>
<radialGradient id="b2" gradientUnits="userSpaceOnUse" cx="215" cy="1130" r="400"><stop offset="0" stop-color="#a964e6"/><stop offset=".45" stop-color="#8f5bd2" stop-opacity=".75"/><stop offset="1" stop-color="#6a4fb0" stop-opacity="0"/></radialGradient>
<radialGradient id="b3" gradientUnits="userSpaceOnUse" cx="1030" cy="1160" r="520"><stop offset="0" stop-color="#a6dcf8"/><stop offset=".4" stop-color="#8dbbe4" stop-opacity=".7"/><stop offset="1" stop-color="#7b9bcb" stop-opacity="0"/></radialGradient>
<linearGradient id="t" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#59667a"/><stop offset=".4" stop-color="#4e5768"/><stop offset="1" stop-color="#7d8aa8"/></linearGradient>
<linearGradient id="f" gradientUnits="userSpaceOnUse" x1="0" y1="849" x2="0" y2="1187"><stop offset="0" stop-color="#8ea4d4" stop-opacity=".32"/><stop offset="1" stop-color="#8ea4d4" stop-opacity=".05"/></linearGradient>
<linearGradient id="r" gradientUnits="userSpaceOnUse" x1="52" y1="1187" x2="1348" y2="600"><stop offset="0" stop-color="#d9b0ff"/><stop offset=".45" stop-color="#e9e6fb"/><stop offset="1" stop-color="#cfe2fb"/></linearGradient>
<radialGradient id="s" gradientUnits="userSpaceOnUse" cx="390" cy="680" r="210" gradientTransform="translate(0 -20) scale(1 1.03)"><stop offset="0" stop-color="#30304a" stop-opacity=".55"/><stop offset="1" stop-color="#30304a" stop-opacity="0"/></radialGradient>
</defs>
<path d="{BASE}" fill="url(#b)"/><path d="{BASE}" fill="url(#b2)"/><path d="{FONDO}" fill="url(#f)"/><path d="{BASE}" fill="url(#b3)"/>
<path d="{TAPA}" fill="url(#t)"/>
<path d="{GOTA}" fill="url(#g)"/><path d="{GOTA}" fill="url(#g2)"/><path d="{GOTA}" fill="url(#g3)"/>
<path d="M390 440L390 826L575 706C590 696 600 685 608 672L560 440Z" fill="url(#s)"/>
<path d="{PLIEGUE}" fill="#1f2438"/>
<g fill="none" stroke="url(#r)" stroke-width="GROSOR" stroke-linejoin="round" stroke-linecap="round">
<path d="M405 838C440 1010 600 1130 870 1150" stroke-opacity=".25"/><path d="M445 832C490 849 520 849 560 849L1338 849" stroke-opacity=".75"/>
<path d="{BASE}"/><path d="{GOTA}"/></g>'''

def svg(dentro, caja="0 0 1400 1240", ancho=None):
    x, y, w, h = map(float, caja.split())
    ancho = ancho or w
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{caja}" width="{ancho:g}" height="{ancho*h/w:g}">{dentro}</svg>\n'

def color(grosor=7):
    return COLOR.replace("GROSOR", str(grosor))

# El rótulo son trazos de grosor constante, sobre 1440 x 233
L_U_C_E_A = ("M29.5 23V195H193", "M226 65V115C226 172 250 199 304 199C358 199 381 172 381 115V65",
             "M593 114C584 87 560 75 518 75C458 75 435 95 435 137C435 179 458 199 518 199C560 199 584 187 593 160",
             "M648 136.500H816.500M802 137C802 92 775 75 722 75C665 75 642 95 642 137C642 179 665 199 722 199C766 199 789 188 797 166",
             "M999 209V122C999 88 974 75 921 75C897 75 876 77 856 82M999 130H917C870 130 852 142 852 165C852 188 870 199 917 199C967 199 999 187 999 150")
O_S = ("M1158 31.500C1218 31.500 1259.500 66 1259.500 115.500C1259.500 165 1218 199.500 1158 199.500C1098 199.500 1056.500 165 1056.500 115.500C1056.500 66 1098 31.500 1158 31.500Z",
       "M1417 79C1396 76 1378 75 1360 75C1325 75 1309 85 1309 105C1309 127 1325 133 1360 136C1393 139 1409 148 1409 169C1409 190 1392 199 1354 199C1331 199 1315 197 1297 193")

def rotulo(x, y, escala, claro="#eeeef2", oscuro=None):
    os = f'<linearGradient id="os" gradientUnits="userSpaceOnUse" x1="1042" y1="0" x2="1424" y2="200"><stop offset="0" stop-color="{oscuro or "#a294dc"}"/><stop offset="1" stop-color="{oscuro or "#90b4e8"}"/></linearGradient>'
    trazos = lambda lista, c: "".join(f'<path d="{d}" stroke="{c}"/>' for d in lista)
    return (f'<defs>{os}</defs><g transform="translate({x} {y}) scale({escala})" fill="none" stroke-width="29" stroke-linejoin="miter">'
            + trazos(L_U_C_E_A, claro) + trazos(O_S, "url(#os)") + "</g>")

def png(texto, destino, ancho):
    destino.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["rsvg-convert", "-w", str(ancho), "-o", str(destino)], input=texto.encode(), check=True)

def fondo(destino):
    """Fondo de pantalla: el logo encendido sobre negro, con su luz alrededor."""
    from PIL import Image, ImageChops, ImageFilter
    import numpy as np
    w, h = 2560, 1440
    png(svg(color(6), "-1160 -640 3720 2092.5"), pathlib.Path("/tmp/marca-f.png"), w)
    capa = Image.open("/tmp/marca-f.png").convert("RGBA").resize((w, h))
    luz = Image.new("RGB", (w, h)); luz.paste(capa, mask=capa)
    luz = luz.resize((w // 8, h // 8), Image.BOX)
    suma = Image.new("RGB", luz.size, (11, 11, 17))
    for radio, fuerza in ((5, .30), (16, .42), (46, .60)):
        suma = ImageChops.add(suma, luz.filter(ImageFilter.GaussianBlur(radio)).point(lambda v, f=fuerza: int(v * f)))
    a = np.asarray(suma.resize((w, h), Image.BICUBIC)).astype("f4")
    a += np.random.default_rng(7).normal(0, 1.3, (h, w, 1))      # grano: sin él se ven escalones en lo oscuro
    img = Image.fromarray(a.clip(0, 255).astype("u1"))
    img.paste(capa, mask=capa)
    img.save(destino, quality=93)

if __name__ == "__main__":
    usr = AQUI.parent / "perfil/airootfs/usr/share"
    iconos = usr / "icons/hicolor"
    (iconos / "scalable/apps").mkdir(parents=True, exist_ok=True)
    (iconos / "symbolic/apps").mkdir(parents=True, exist_ok=True)
    cuadrado = svg(color(12), "-20 -100 1440 1440", 256)
    completo = svg(color() + rotulo(-20, 1370, 1), "-60 -20 1520 1660")
    (AQUI / "lucea.svg").write_text(svg(color()))
    (AQUI / "lucea-completo.svg").write_text(completo)
    for n in ("lucea-logo", "distributor-logo-lucea"):
        (iconos / f"scalable/apps/{n}.svg").write_text(cuadrado)
        for lado in (48, 128, 256):
            png(cuadrado, iconos / f"{lado}x{lado}/apps/{n}.png", lado)
    # Para la barra: una tinta, sin línea fina que se pierda a 18 píxeles
    (iconos / "symbolic/apps/lucea-logo-symbolic.svg").write_text(
        svg(f'<path d="{GOTA}" fill="#222"/><path d="{BASE}" fill="#222" fill-opacity=".62"/>', "20 -70 1360 1360", 16))
    horizontal = svg(color(12) + rotulo(1560, 385, 2.05), "0 0 4520 1240")
    png(horizontal, usr / "lucea/logo.png", 1600)
    png(horizontal, usr / "lucea/logo-acceso.png", 260)
    png(svg(color()), usr / "lucea/marca.png", 700)
    png(completo.replace("<defs>", '<rect x="-60" y="-20" width="1520" height="1660" fill="#0b0b11"/><defs>', 1), AQUI / "lucea-completo.png", 760)
    fondo(usr / "backgrounds/lucea/lucea.jpg")
