#!/usr/bin/env python3
"""Dibuja el logo de Lucea OS (vectorial) y saca de él todas las versiones que usa el sistema.
Los colores van a juego con el estilo Puntos, que es el de serie. El primero, en lila y azul, está en marca/original."""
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
<linearGradient id="g" x1=".2" y1="0" x2=".5" y2="1"><stop offset="0" stop-color="#a09f9f"/><stop offset=".45" stop-color="#454547"/><stop offset="1" stop-color="#7d7a7a"/></linearGradient>
<linearGradient id="g2" x1="0" y1="0" x2="1" y2="0"><stop offset=".55" stop-color="#d6d4d2" stop-opacity="0"/><stop offset=".9" stop-color="#d6d4d2" stop-opacity=".8"/><stop offset="1" stop-color="#aba8a6" stop-opacity=".55"/></linearGradient>
<radialGradient id="g3" gradientUnits="userSpaceOnUse" cx="565" cy="150" r="230"><stop offset="0" stop-color="#ffe3da" stop-opacity=".85"/><stop offset="1" stop-color="#ffe3da" stop-opacity="0"/></radialGradient>
<linearGradient id="b" gradientUnits="userSpaceOnUse" x1="52" y1="0" x2="1340" y2="0"><stop offset="0" stop-color="#b8362a"/><stop offset=".3" stop-color="#7f251d"/><stop offset=".5" stop-color="#8a5a52"/><stop offset="1" stop-color="#d9d5d1"/></linearGradient>
<radialGradient id="b2" gradientUnits="userSpaceOnUse" cx="215" cy="1130" r="400"><stop offset="0" stop-color="#ff5236"/><stop offset=".45" stop-color="#ef3329" stop-opacity=".75"/><stop offset="1" stop-color="#b3261e" stop-opacity="0"/></radialGradient>
<radialGradient id="b3" gradientUnits="userSpaceOnUse" cx="1030" cy="1160" r="520"><stop offset="0" stop-color="#ffffff"/><stop offset=".4" stop-color="#e6e2de" stop-opacity=".7"/><stop offset="1" stop-color="#b9b3ae" stop-opacity="0"/></radialGradient>
<linearGradient id="t" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#6e6c6b"/><stop offset=".4" stop-color="#565453"/><stop offset="1" stop-color="#a19d9a"/></linearGradient>
<linearGradient id="f" gradientUnits="userSpaceOnUse" x1="0" y1="849" x2="0" y2="1187"><stop offset="0" stop-color="#f0ebe6" stop-opacity=".32"/><stop offset="1" stop-color="#f0ebe6" stop-opacity=".05"/></linearGradient>
<linearGradient id="r" gradientUnits="userSpaceOnUse" x1="52" y1="1187" x2="1348" y2="600"><stop offset="0" stop-color="#ffb09f"/><stop offset=".45" stop-color="#f7f3f1"/><stop offset="1" stop-color="#ffffff"/></linearGradient>
<radialGradient id="s" gradientUnits="userSpaceOnUse" cx="390" cy="680" r="210" gradientTransform="translate(0 -20) scale(1 1.03)"><stop offset="0" stop-color="#262324" stop-opacity=".55"/><stop offset="1" stop-color="#262324" stop-opacity="0"/></radialGradient>
</defs>
<path d="{BASE}" fill="url(#b)"/><path d="{BASE}" fill="url(#b2)"/><path d="{FONDO}" fill="url(#f)"/><path d="{BASE}" fill="url(#b3)"/>
<path d="{TAPA}" fill="url(#t)"/>
<path d="{GOTA}" fill="url(#g)"/><path d="{GOTA}" fill="url(#g2)"/><path d="{GOTA}" fill="url(#g3)"/>
<path d="M390 440L390 826L575 706C590 696 600 685 608 672L560 440Z" fill="url(#s)"/>
<path d="{PLIEGUE}" fill="#171516"/>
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
    os = f'<linearGradient id="os" gradientUnits="userSpaceOnUse" x1="1042" y1="0" x2="1424" y2="200"><stop offset="0" stop-color="{oscuro or "#ff5238"}"/><stop offset="1" stop-color="{oscuro or "#ef3329"}"/></linearGradient>'
    trazos = lambda lista, c: "".join(f'<path d="{d}" stroke="{c}"/>' for d in lista)
    return (f'<defs>{os}</defs><g transform="translate({x} {y}) scale({escala})" fill="none" stroke-width="29" stroke-linejoin="miter">'
            + trazos(L_U_C_E_A, claro) + trazos(O_S, "url(#os)") + "</g>")

def png(texto, destino, ancho):
    destino.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["rsvg-convert", "-w", str(ancho), "-o", str(destino)], input=texto.encode(), check=True)

def fondos(carpeta):
    """El logo encendido sobre negro, y ese mismo cuadro en píxeles y en puntos de luz."""
    from PIL import Image, ImageChops, ImageDraw, ImageFilter
    import numpy as np
    w, h = 2560, 1440
    png(svg(color(6), "-1160 -640 3720 2092.5"), pathlib.Path("/tmp/marca-f.png"), w)
    capa = Image.open("/tmp/marca-f.png").convert("RGBA").resize((w, h))
    luz = Image.new("RGB", (w, h))
    luz.paste(capa, mask=capa)
    luz = luz.resize((w // 8, h // 8), Image.BOX)
    suma = Image.new("RGB", luz.size, (8, 8, 9))
    for radio, fuerza in ((5, .26), (16, .36), (46, .50)):
        suma = ImageChops.add(suma, luz.filter(ImageFilter.GaussianBlur(radio)).point(lambda v, f=fuerza: int(v * f)))
    a = np.asarray(suma.resize((w, h), Image.BICUBIC)).astype("f4")
    a += np.random.default_rng(7).normal(0, 1.3, (h, w, 1))      # grano: sin él se ven escalones en lo oscuro
    img = Image.fromarray(a.clip(0, 255).astype("u1"))
    img.paste(capa, mask=capa)
    img.save(carpeta / "lucea.jpg", quality=93)

    # Píxeles: pocos colores y los grises del brillo tramados, como en las consolas de antes
    paso = 16
    n = (w // paso, h // paso)
    borde = capa.filter(ImageFilter.MaxFilter(9)).resize(n, Image.BOX)
    base = np.asarray(suma.resize(n, Image.BOX)).astype("f4")
    base[..., 1:] = base[..., 1:].mean(axis=2, keepdims=True)      # solo grises y rojos
    base = np.maximum(base - 9, 0) * 1.15
    trama = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16 - .47
    base += np.tile(trama, (n[1] // 4 + 1, n[0] // 4 + 1))[:n[1], :n[0], None] * 20
    pix = Image.fromarray((np.round(base.clip(0, 255) / 20) * 20).clip(9, 255).astype("u1"))
    pleno = borde.getchannel("A").point(lambda v: 255 if v > 120 else 0)
    dibujo = borde.convert("RGB").quantize(18, dither=Image.Dither.NONE).convert("RGB")
    pix.paste(dibujo, mask=pleno)
    pix.resize((w, h), Image.NEAREST).save(carpeta / "lucea-pixel.png", optimize=True)

    # Puntos: la misma rejilla que el fondo de serie, con el tamaño según la luz
    paso, k = 20, 2
    n = (w // paso, h // paso)
    borde = capa.filter(ImageFilter.MaxFilter(7)).resize(n, Image.BOX)
    dentro, brillo = borde, suma.resize(n, Image.BOX)
    img = Image.new("RGB", (w * k, h * k), (6, 6, 7))
    d = ImageDraw.Draw(img)
    for y in range(n[1]):
        for x in range(n[0]):
            r, g, b, alfa = dentro.getpixel((x, y))
            if alfa > 110:
                tono = .42 + .58 * max(r, g, b) / 255
                c = (r, g, b)
            else:
                v = max(brillo.getpixel((x, y))) / 255
                tono, c = .05 + v * .5, tuple(round(74 + 150 * v) for _ in range(3))
            q = paso * .42 * tono ** .5
            cx, cy = (x + .5) * paso, (y + .5) * paso
            d.ellipse(((cx - q) * k, (cy - q) * k, (cx + q) * k, (cy + q) * k), fill=c)
    img.resize((w, h), Image.LANCZOS).save(carpeta / "lucea-puntos.jpg", quality=90)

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
    png(completo.replace("<defs>", '<rect x="-60" y="-20" width="1520" height="1660" fill="#08080a"/><defs>', 1), AQUI / "lucea-completo.png", 760)
    fondos(usr / "backgrounds/lucea")
