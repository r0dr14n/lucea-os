#!/usr/bin/env python3
"""Crea los tres paquetes de iconos de Vidra OS: Vidra-Liquido, Vidra-Blur y Vidra-Material.

Uso: generar.py carpeta    (necesita python-shapely, solo para los símbolos)

Las formas y la luz son las de Vidra Launcher:
  Líquido   esquinas continuas, color de cristal, canto con luz y agua en el fondo, como la gota de su icono.
  Blur      la forma de One UI, color vivo con luz Galaxy y símbolos en dos capas, una de ellas esmerilada.
  Material  círculos, flores y galletas de color plano, con el símbolo en el mismo tono.
"""
import colorsys
import math
import os
import shutil
import sys

from dibujos import APPS, ARCHIVOS, CARPETAS, D
import simbolos

ESTILOS = {"liquido": "Vidra-Liquido", "blur": "Vidra-Blur", "material": "Vidra-Material"}
NOMBRES = {"liquido": "Vidra Líquido", "blur": "Vidra Blur", "material": "Vidra Material"}


def hx(h, s, l):
    # El amarillo y el verde se ven más claros que el azul con los mismos números
    return "#" + "".join(f"{round(v * 255):02x}" for v in colorsys.hls_to_rgb((h % 360) / 360, l, s))


# ------------------------------------------------------------ formas, en una caja de 100

SQUIRCLE = "M50 0C10 0 0 10 0 50C0 90 10 100 50 100C90 100 100 90 100 50C100 10 90 0 50 0Z"


def redondeado(lado=100.0, esquina=.25):
    """Cuadrado de esquinas continuas de Vidra Launcher."""
    r = lado * esquina
    f = (1.5287, 1.0885, .8684, .6315, .3728, .1691, .0749)

    def p(t, a, i):
        a, i = a * r, i * r
        x, y = ((lado - a, i), (lado - i, lado - a), (a, lado - i), (i, a))[t]
        return f"{x:.2f} {y:.2f}"
    d = f"M{r * f[0]:.2f} 0"
    for t in range(4):
        d += f"L{p(t, f[0], 0)}"
        for c in (((f[1], 0), (f[2], 0), (f[3], f[6])), ((f[4], f[5]), (f[5], f[4]), (f[6], f[3])), ((0, f[2]), (0, f[1]), (0, f[0]))):
            d += "C" + " ".join(p(t, *q) for q in c)
    return d + "Z"


def ondas(n, hondo):   # con hondo negativo, los picos quedan en las esquinas
    """Flor (ocho pétalos) o galleta (doce ondas suaves) de Material."""
    pts = []
    for i in range(n * 16):
        a = 2 * math.pi * i / (n * 16)
        r = 50 * (1 - abs(hondo) + hondo * math.cos(n * a)) * (1.05 if hondo < 0 else 1)
        pts.append(f"{50 + r * math.sin(a):.2f} {50 - r * math.cos(a):.2f}")
    return "M" + "L".join(pts) + "Z"


CIRCULO = "M50 0A50 50 0 0 1 50 100A50 50 0 0 1 50 0Z"
FORMAS = {"circulo": CIRCULO, "flor": ondas(8, .06), "galleta": ondas(4, -.065)}


# ------------------------------------------------------------ pintura

def lineal(i, paradas, x1=0, y1=0, x2=0, y2=100):
    return (f'<linearGradient id="{i}" gradientUnits="userSpaceOnUse" x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}">'
            + "".join(f'<stop offset="{o}" stop-color="{c}" stop-opacity="{a}"/>' for o, c, a in paradas) + "</linearGradient>")


def radial(i, x, y, r, c, a):
    return (f'<radialGradient id="{i}" gradientUnits="userSpaceOnUse" cx="{x}" cy="{y}" r="{r}">'
            f'<stop offset="0" stop-color="{c}" stop-opacity="{a}"/><stop offset="1" stop-color="{c}" stop-opacity="0"/></radialGradient>')


def svg(defs, cuerpo):
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="128" height="128" viewBox="0 0 128 128">'
            f"<defs>{defs}</defs>{cuerpo}</svg>\n")


def pintar(dibujo, a, b, h):
    return D[dibujo].replace("{A}", a).replace("{B}", b).replace("{H}", h)


def en_bandeja(dentro):
    return f'<g transform="translate(8 6) scale(1.12)">{dentro}</g>'


def simbolo(dentro, lado, x=50, y=50, mas=""):
    k = lado / 100
    return f'<g transform="translate({x - 50 * k:.2f} {y - 50 * k:.2f}) scale({k:.3f})"{mas}>{dentro}</g>'


def app(est, dibujo, h, h2, forma):
    if est == "liquido":
        f = redondeado()
        hondo = hx(h, .75, .24)
        defs = (lineal("t", [(0, hx(h, .82, .47), .96), (.55, hx((h + h2) / 2 if abs(h - h2) < 180 else h, .78, .53), .92), (1, hx(h2, .8, .5), .94)], 10, 0, 90, 100)
                + radial("l1", 88, 8, 62, hx(h + 42, .95, .74), .75) + radial("l2", 8, 96, 60, hx(h2 - 14, .95, .70), .7)
                + lineal("agua", [(0, "#fff", 0), (1, "#eafbff", .5)], 0, 66, 0, 100)
                + lineal("canto", [(0, "#fff", .95), (.4, "#fff", .18), (.7, "#fff", .12), (1, "#fff", .7)], 8, 0, 92, 100)
                + lineal("s", [(0, "#fff", 1), (.5, "#fff", .93), (1, hx(h2, .9, .9), .86)], 20, 5, 80, 95)
                + f'<clipPath id="r"><path d="{f}"/></clipPath>')
        c = (f'<path d="{f}" transform="translate(0 2.600)" fill="#000" fill-opacity=".10"/><path d="{f}" transform="translate(1 3.200) scale(.98 1)" fill="{hondo}" fill-opacity=".22"/>'
             f'<path d="{f}" fill="url(#t)"/><path d="{f}" fill="url(#l1)"/><path d="{f}" fill="url(#l2)"/>'
             '<g clip-path="url(#r)"><path d="M0 70C22 86 78 86 100 70V100H0Z" fill="url(#agua)"/>'
             f'<path d="{f}" fill="none" stroke="url(#canto)" stroke-width="4.400"/></g>'
             + simbolo(pintar(dibujo, hondo, "none", "none"), 64, 50, 52.4, ' opacity=".28"')
             + simbolo(pintar(dibujo, "url(#s)", "#ffffff66", hx(h, .72, .42)), 64)
             + '<path d="M9.500 33C10.500 20 17 12 29 9.800" fill="none" stroke="#fff" stroke-opacity=".8" stroke-width="2.600" stroke-linecap="round"/>')
        return svg(defs, en_bandeja(c))
    if est == "blur":
        defs = (lineal("t", [(0, hx(h, .92, .63), 1), (1, hx(h2, .86, .46), 1)], 30, 0, 70, 100)
                + radial("l1", 92, 96, 70, hx(h2 - 32 if h2 < 80 else h2 + 40, 1, .72), .8) + radial("l2", 14, 4, 60, "#ffffff", .42)
                + lineal("b", [(0, "#fff", .62), (1, "#fff", .30)], 10, 0, 90, 100))
        c = (f'<path d="{SQUIRCLE}" transform="translate(0 2.400)" fill="#000" fill-opacity=".12"/>'
             f'<path d="{SQUIRCLE}" fill="url(#t)"/><path d="{SQUIRCLE}" fill="url(#l1)"/><path d="{SQUIRCLE}" fill="url(#l2)"/>'
             + simbolo(pintar(dibujo, "#ffffff", "url(#b)", hx((h * 2 + h2) / 3 if abs(h - h2) < 180 else h, .85, .5)), 62))
        return svg(defs, en_bandeja(c))
    f = FORMAS[forma]
    tinta = hx(h, .62, .22)
    c = (f'<path d="{f}" fill="{hx(h, .86, .84)}"/>'
         + simbolo(pintar(dibujo, tinta, hx(h, .58, .62), hx(h, .86, .84)), 56))
    return svg("", en_bandeja(c))


CARPETA_FONDO = "M6 26a12 12 0 0 1 12 -12H36a11 11 0 0 1 8 3.400L50.500 24H82a12 12 0 0 1 12 12V74H6z"
CARPETA_FRENTE = "M4 47a11 11 0 0 1 11 -11H85a11 11 0 0 1 11 11V76a13 13 0 0 1 -13 13H17a13 13 0 0 1 -13 -13z"
ABIERTA_FRENTE = "M17 52a11 11 0 0 1 10.500 -8H92a7 7 0 0 1 6.800 8.800L90 80a12 12 0 0 1 -11.500 9H12a8 8 0 0 1 -7.800 -10z"


def carpeta(est, dibujo, h, abierta=False):
    frente = ABIERTA_FRENTE if abierta else CARPETA_FRENTE
    if est == "liquido":
        defs = (lineal("f", [(0, hx(h, .8, .50), .96), (1, hx(h + 14, .8, .38), .96)], 0, 14, 0, 74)
                + lineal("d", [(0, hx(h - 14, .9, .76), .88), (.6, hx(h, .82, .58), .86), (1, hx(h - 26, .85, .60), .92)], 14, 36, 80, 90)
                + lineal("c", [(0, "#fff", .95), (.45, "#fff", .15), (1, "#fff", .6)], 5, 36, 92, 90)
                + lineal("g", [(0, "#fff", 0), (1, "#eafbff", .48)], 0, 66, 0, 89) + f'<clipPath id="r"><path d="{frente}"/></clipPath>')
        c = (f'<path d="{frente}" transform="translate(0 3)" fill="{hx(h, .7, .16)}" fill-opacity=".22"/><path d="{CARPETA_FONDO}" fill="url(#f)"/>'
             + ('' if abierta else '<path d="M14 30H86V50H14z" fill="#fff" fill-opacity=".55"/>') + f'<path d="{frente}" fill="url(#d)"/>'
             f'<g clip-path="url(#r)"><path d="M0 72C24 82 76 82 100 72V92H0Z" fill="url(#g)"/><path d="{frente}" fill="none" stroke="url(#c)" stroke-width="3.600"/></g>')
        s = ("#ffffff", "#ffffff88", hx(h, .75, .5))
    elif est == "blur":
        defs = (lineal("f", [(0, hx(h + 12, .9, .52), 1), (1, hx(h + 22, .86, .42), 1)], 0, 14, 0, 74)
                + lineal("d", [(0, hx(h, .95, .72), .97), (1, hx(h + 6, .9, .56), .97)], 0, 36, 0, 90) + radial("l", 90, 92, 62, hx(h + 60, 1, .76), .7))
        c = f'<path d="{CARPETA_FONDO}" fill="url(#f)"/><path d="{frente}" fill="url(#d)"/><path d="{frente}" fill="url(#l)"/>'
        s = ("#ffffff", "#ffffff80", hx(h, .85, .6))
    else:
        defs = ""
        c = f'<path d="{CARPETA_FONDO}" fill="{hx(h, .55, .50)}"/><path d="{frente}" fill="{hx(h, .80, .80)}"/>'
        s = (hx(h, .62, .24), hx(h, .55, .58), hx(h, .80, .80))
    if dibujo:
        c += simbolo(pintar(dibujo, *s), 35, 50, 62.5)
    return svg(defs, en_bandeja(c))


HOJA = "M27 2H62a10 10 0 0 1 7 3L85 21a10 10 0 0 1 3 7V85a13 13 0 0 1 -13 13H25a13 13 0 0 1 -13 -13V17a15 15 0 0 1 15 -15z"
DOBLEZ = "M64 3.500V18a8 8 0 0 0 8 8H87.500L64 3.500z"


def archivo(est, dibujo, h):
    if est == "liquido":
        defs = (lineal("t", [(0, "#ffffff", .97), (1, hx(h, .7, .87), .95)], 20, 0, 80, 100) + radial("l", 16, 100, 60, hx(h, .9, .72), .55)
                + lineal("c", [(0, "#fff", 1), (.5, hx(h, .6, .75), .5), (1, "#fff", .9)], 10, 0, 90, 100) + lineal("s", [(0, hx(h, .85, .55), 1), (1, hx(h + 24, .8, .42), 1)], 0, 10, 0, 90))
        c = (f'<path d="{HOJA}" transform="translate(0 2.500)" fill="{hx(h, .6, .15)}" fill-opacity=".22"/><path d="{HOJA}" fill="url(#t)"/><path d="{HOJA}" fill="url(#l)"/>'
             f'<path d="{HOJA}" fill="none" stroke="url(#c)" stroke-width="2.200"/><path d="{DOBLEZ}" fill="{hx(h, .75, .70)}" fill-opacity=".75"/>')
        s = ("url(#s)", hx(h, .7, .74), hx(h, .6, .92))
    elif est == "blur":
        defs = lineal("t", [(0, "#ffffff", 1), (1, hx(h, .65, .93), 1)]) + lineal("s", [(0, hx(h, .9, .62), 1), (1, hx(h + 26, .86, .48), 1)], 0, 0, 100, 100)
        c = (f'<path d="{HOJA}" transform="translate(0 2)" fill="#000" fill-opacity=".13"/><path d="{HOJA}" fill="url(#t)"/>'
             f'<path d="{DOBLEZ}" fill="{hx(h, .85, .78)}"/>')
        s = ("url(#s)", hx(h, .85, .82), hx(h, .65, .95))
    else:
        defs = ""
        c = f'<path d="{HOJA}" fill="{hx(h, .75, .87)}"/><path d="{DOBLEZ}" fill="{hx(h, .55, .62)}"/>'
        s = (hx(h, .62, .26), hx(h, .55, .62), hx(h, .75, .87))
    return svg(defs, en_bandeja(c + simbolo(pintar(dibujo, *s), 44, 50, 61)))


def bandeja(est, pieza):
    """Con lo que la shell viste los iconos de las demás aplicaciones: bandeja clara u oscura, forma para recortar y luz de encima."""
    f = {"liquido": redondeado(), "blur": SQUIRCLE, "material": CIRCULO}[est]
    if pieza == "forma":
        return svg("", en_bandeja(f'<path d="{f}" fill="#fff"/>'))
    canto = (lineal("canto", [(0, "#fff", 1), (.5, "#fff" if pieza != "bandeja" else "#9fb6c6", .25), (1, "#fff", .8)], 8, 0, 92, 100)
             + f'<clipPath id="r"><path d="{f}"/></clipPath>')
    borde = f'<g clip-path="url(#r)"><path d="{f}" fill="none" stroke="url(#canto)" stroke-width="4.400"/></g>'
    if pieza == "luz":
        return svg(canto, en_bandeja(borde)) if est == "liquido" else svg("", "")
    claros = {"liquido": ("#ffffff", "#d9e8f2"), "blur": ("#ffffff", "#ecedf1"), "material": ("#f1f3f8", "#f1f3f8")}[est]
    c1, c2 = claros if pieza == "bandeja" else ("#5c6270", "#363a44")
    sombra = "" if est == "material" else f'<path d="{f}" transform="translate(0 2.500)" fill="#000" fill-opacity=".14"/>'
    return svg(lineal("t", [(0, c1, 1), (1, c2, 1)]) + canto, en_bandeja(f'{sombra}<path d="{f}" fill="url(#t)"/>' + (borde if est == "liquido" else "")))


def escribir(ruta, texto):
    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    with open(ruta, "w", encoding="utf-8") as f:
        f.write(texto)


def paquete(est, destino):
    raiz = os.path.join(destino, ESTILOS[est])
    shutil.rmtree(raiz, ignore_errors=True)
    puestos = set()

    def poner(grupo, nombres, texto):
        primero = nombres[0]
        for n in nombres:
            assert n not in puestos, n
            puestos.add(n)
        escribir(f"{raiz}/scalable/{grupo}/{primero}.svg", texto)
        for n in nombres[1:]:
            os.symlink(primero + ".svg", f"{raiz}/scalable/{grupo}/{n}.svg")
    for dibujo, h, h2, forma, nombres in APPS:
        poner("apps", nombres.split(), app(est, dibujo, h, h2, forma))
    for pieza in ("bandeja", "bandeja-oscura", "forma", "luz"):
        poner("apps", ["vidra-" + pieza], bandeja(est, pieza))
    for n, (dibujo, h) in CARPETAS.items():
        poner("places", [n], carpeta(est, dibujo, h, n == "folder-open"))
    poner("places", ["user-trash-full"], app(est, "papelera", 6, 24, "circulo"))
    for n, (dibujo, h, otros) in ARCHIVOS.items():
        poner("mimetypes", [n, *otros.split()], archivo(est, dibujo, h))
    for n, texto, otros in simbolos.todos(est):
        escribir(f"{raiz}/symbolic/status/{n}-symbolic.svg", texto)
        for o in otros:
            os.symlink(f"{n}-symbolic.svg", f"{raiz}/symbolic/status/{o}-symbolic.svg")
    dirs = [f"scalable/{g}" for g in ("apps", "places", "mimetypes")] + ["symbolic/status"]
    contexto = {"apps": "Applications", "places": "Places", "mimetypes": "MimeTypes", "status": "Status"}
    t = (f"[Icon Theme]\nName={NOMBRES[est]}\nComment=Iconos de Vidra OS, estilo {NOMBRES[est].split()[1]}\nInherits=Adwaita,hicolor\n"
         f"Example=folder\nDirectories={','.join(dirs)}\n")
    for d in dirs:
        lado = 16 if "symbolic" in d else 128
        t += f"\n[{d}]\nContext={contexto[d.split('/')[1]]}\nSize={lado}\nMinSize=8\nMaxSize=512\nType=Scalable\n"
    escribir(f"{raiz}/index.theme", t)
    return raiz


if __name__ == "__main__":
    for e in ESTILOS:
        r = paquete(e, sys.argv[1])
        print(r, sum(len(f) for _, _, f in os.walk(r)))
