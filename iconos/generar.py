#!/usr/bin/env python3
"""Crea los paquetes de iconos de Lucea OS: Lucea-Liquido, Lucea-Blur, Lucea-Material, Lucea-Puntos y Lucea-Esencia.

Uso: generar.py carpeta    (necesita python-shapely, python-pillow y rsvg-convert)

Las formas y la luz son las de Vidra Launcher:
  Líquido   esquinas continuas, color de cristal, canto con luz y agua en el fondo, como la gota de su icono.
  Blur      la forma de One UI, color vivo con luz Galaxy y símbolos en dos capas, una de ellas esmerilada.
  Material  círculos, flores y galletas de color plano, con el símbolo en el mismo tono.
Y aparte:
  Puntos    blanco y negro, lo de detrás hecho con puntos y un solo detalle en rojo.
  Esencia   los cuatro en uno y casi sin color: planos de Material, canto de luz de Líquido, capa esmerilada de Blur
            y el detalle único de Puntos, en el lila del logo.
"""
import colorsys
import functools
import io
import math
import os
import re
import shutil
import subprocess
import sys

from dibujos import APPS, ARCHIVOS, CARPETAS, D, ROJO
import simbolos

ESTILOS = {"liquido": "Lucea-Liquido", "blur": "Lucea-Blur", "material": "Lucea-Material", "puntos": "Lucea-Puntos", "esencia": "Lucea-Esencia"}
NOMBRES = {"liquido": "Lucea Líquido", "blur": "Lucea Blur", "material": "Lucea Material", "puntos": "Lucea Puntos", "esencia": "Lucea Esencia"}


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


SUAVE = redondeado(esquina=.31)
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


TINTA, PAPEL, ACENTO = "#1b1b1d", "#f1f1ee", "#ef3329"


# Esencia: cuatro tintes apagados y el lila del logo. Cada dibujo coge el tinte más cercano al suyo
LILA = ("#a78be6", "#86a9e6")
TINTES = ((35, .20), (150, .12), (215, .20), (265, .20), (340, .16))


def tinte(h):
    return min(TINTES, key=lambda t: min(abs(h - t[0]), 360 - abs(h - t[0])))


def esencia(dibujo, tinta, detras, hueco):
    """El dibujo en una tinta, lo de detrás esmerilado y un solo detalle en lila."""
    s = ""
    for i, pieza in enumerate(re.findall(r"<[^>]+>", D[dibujo])):
        papel = re.search(r"\{([ABH])\}", pieza)[1]
        s += pieza.replace("{" + papel + "}", "url(#lila)" if i in ROJO.get(dibujo, ()) else {"A": tinta, "B": detras, "H": hueco}[papel])
    return s


def bandeja_esencia(f, h, oscura):
    """Definiciones y fondo de un icono de Esencia."""
    h, s = (238, .13) if oscura else tinte(h)
    c1, c2 = (hx(h, s * .7, .30), hx(h, s * .8, .20)) if oscura else (hx(h, s * 1.5, .965), hx(h, s * 1.3, .885))
    defs = (lineal("t", [(0, c1, 1), (1, c2, 1)], 20, 0, 80, 100) + lineal("lila", [(0, LILA[0], 1), (1, LILA[1], 1)], 10, 10, 90, 90)
            + lineal("canto", [(0, "#fff", .55 if oscura else 1), (.5, "#fff", .06 if oscura else .25), (1, "#fff", .22 if oscura else .7)], 8, 0, 92, 100)
            + f'<clipPath id="r"><path d="{f}"/></clipPath>')
    return defs, (f'<path d="{f}" transform="translate(0 2)" fill="#0c0c18" fill-opacity=".16"/><path d="{f}" fill="url(#t)"/>'
                  f'<g clip-path="url(#r)"><path d="{f}" fill="none" stroke="url(#canto)" stroke-width="3"/></g>')


@functools.lru_cache(None)
def mascara(dibujo, papeles):
    """Dónde pinta un dibujo con esas piezas, a cuatro píxeles por unidad."""
    from PIL import Image
    d = D[dibujo]
    for k in "ABH":
        d = d.replace("{" + k + "}", "#fff" if k in papeles else "none")
    t = f'<svg xmlns="http://www.w3.org/2000/svg" width="400" height="400" viewBox="0 0 100 100">{d}</svg>'
    r = subprocess.run(["rsvg-convert"], input=t.encode(), capture_output=True, check=True)
    return Image.open(io.BytesIO(r.stdout)).convert("RGBA").getchannel("A")


def matriz(dibujo, tinta, fondo, detras, paso=8.2, r=2.75):
    """El dibujo con su capa de detrás hecha de puntos y su detalle en rojo."""
    cuerpo = ""
    for i, pieza in enumerate(re.findall(r"<[^>]+>", D[dibujo])):
        papel = re.search(r"\{([ABH])\}", pieza)[1]
        if i in ROJO.get(dibujo, ()):
            cuerpo += pieza.replace("{" + papel + "}", ACENTO)
        elif papel != "B":
            cuerpo += pieza.replace("{" + papel + "}", tinta if papel == "A" else fondo)
    si, no = mascara(dibujo, "B"), mascara(dibujo, "AH")
    puntos = ""
    n = int(100 / paso)
    for j in range(n + 1):
        for i in range(n + 1):
            x, y = 50 + (i - n / 2) * paso, 50 + (j - n / 2) * paso
            if not (r < x < 100 - r and r < y < 100 - r) or si.getpixel((int(x * 4), int(y * 4))) < 128:
                continue
            borde = [(x + (r + 1.1) * math.sin(a), y + (r + 1.1) * math.cos(a)) for a in (k * math.pi / 4 for k in range(8))]
            if any(no.getpixel((min(399, max(0, int(u * 4))), min(399, max(0, int(v * 4))))) > 90 for u, v in (*borde, (x, y))):
                continue
            puntos += f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}"/>'
    return f'<g fill="{detras}">{puntos}</g>{cuerpo}'


def degradado_puntos(x0, y0, ancho, alto, color, paso=6.5):
    """Trama de puntos que crece hacia la esquina de abajo a la derecha."""
    s = ""
    for j in range(int(alto / paso)):
        for i in range(int(ancho / paso)):
            u = (i * paso / ancho + j * paso / alto) / 2
            r = 2.3 * max(0, (u - .42) / .5)
            if r > .45:
                s += f'<circle cx="{x0 + (i + .5) * paso:.1f}" cy="{y0 + (j + .5) * paso:.1f}" r="{min(2.3, r):.2f}"/>'
    return f'<g fill="{color}">{s}</g>'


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
    if est == "puntos":
        f = redondeado(esquina=.31) if forma == "galleta" else CIRCULO
        # Unos pocos van al revés, en blanco, para que se encuentren de un vistazo
        tinta, fondo = (TINTA, PAPEL) if forma == "flor" else (PAPEL, TINTA)
        c = (f'<path d="{f}" fill="{fondo}"/><path d="{f}" transform="translate(.6 .6) scale(.988)" fill="none" stroke="{tinta}" stroke-opacity="{.20 if fondo == TINTA else .34}" stroke-width="{1.2 if fondo == TINTA else 1.8}"/>'
             + simbolo(matriz(dibujo, tinta, fondo, "#9a9a97" if fondo == TINTA else "#7e7e7c"), 62))
        return svg("", en_bandeja(c))
    if est == "esencia":
        # Los de forma de flor, que son los principales, van en grafito
        oscura = forma == "flor"
        defs, c = bandeja_esencia(SUAVE, h, oscura)
        t, s = (238, .13) if oscura else tinte(h)
        a, b, k = ("#f3f2f8", "#ffffff4d", hx(t, s * .8, .24)) if oscura else (hx(t, s * .9, .24), hx(t, s * 1.1, .50) + "66", hx(t, s * 1.4, .93))
        return svg(defs, en_bandeja(c + simbolo(esencia(dibujo, a, b, k), 56)))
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
    elif est == "puntos":
        c = (f'<path d="{CARPETA_FONDO}" fill="#77777a"/><path d="{frente}" fill="{PAPEL}"/>'
             + (simbolo(matriz(dibujo, TINTA, PAPEL, "#8a8a88"), 36, 50, 62.5) if dibujo else
                "" if abierta else degradado_puntos(8, 40, 84, 46, "#b9b9b5") + f'<circle cx="16" cy="48.500" r="3.200" fill="{ACENTO}"/>'))
        return svg("", en_bandeja(c))
    elif est == "esencia":
        t, s = tinte(h)
        defs = (lineal("f", [(0, hx(t, s * .6, .50), 1), (1, hx(t, s * .6, .42), 1)], 0, 14, 0, 60) + lineal("d", [(0, hx(t, s * 1.2, .94), .98), (1, hx(t, s * 1.1, .84), .98)], 14, 36, 80, 90)
                + lineal("c", [(0, "#fff", 1), (.5, "#fff", .2), (1, "#fff", .6)], 5, 36, 92, 90) + lineal("lila", [(0, LILA[0], 1), (1, LILA[1], 1)], 10, 10, 90, 90)
                + f'<clipPath id="r"><path d="{frente}"/></clipPath>')
        c = (f'<path d="{frente}" transform="translate(0 2)" fill="#0c0c18" fill-opacity=".16"/><path d="{CARPETA_FONDO}" fill="url(#f)"/><path d="{frente}" fill="url(#d)"/>'
             f'<g clip-path="url(#r)"><path d="{frente}" fill="none" stroke="url(#c)" stroke-width="2.600"/></g>')
        c += simbolo(esencia(dibujo, hx(t, s * .9, .28), hx(t, s, .5) + "66", hx(t, s * 1.2, .90)), 34, 50, 62.5) if dibujo else (
            "" if abierta else '<rect x="42" y="76" width="16" height="4" rx="2" fill="url(#lila)"/>')
        return svg(defs, en_bandeja(c))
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
    elif est == "puntos":
        c = f'<path d="{HOJA}" fill="{PAPEL}"/><path d="{DOBLEZ}" fill="{ACENTO if dibujo in ("lineas", "pagina", "hoja") else "#8f8f8c"}"/>'
        return svg("", en_bandeja(c + simbolo(matriz(dibujo, TINTA, PAPEL, "#8a8a88"), 46, 50, 61)))
    elif est == "esencia":
        t, s = tinte(h)
        defs = (lineal("t", [(0, "#ffffff", 1), (1, hx(t, s * 1.3, .91), 1)], 20, 0, 80, 100) + lineal("lila", [(0, LILA[0], 1), (1, LILA[1], 1)], 10, 10, 90, 90))
        c = (f'<path d="{HOJA}" transform="translate(0 2)" fill="#0c0c18" fill-opacity=".16"/><path d="{HOJA}" fill="url(#t)"/>'
             f'<path d="{DOBLEZ}" fill="{"url(#lila)" if dibujo not in ROJO else hx(t, s, .70)}"/>')
        return svg(defs, en_bandeja(c + simbolo(esencia(dibujo, hx(t, s * .9, .28), hx(t, s, .5) + "66", hx(t, s * 1.2, .95)), 42, 50, 61)))
    else:
        defs = ""
        c = f'<path d="{HOJA}" fill="{hx(h, .75, .87)}"/><path d="{DOBLEZ}" fill="{hx(h, .55, .62)}"/>'
        s = (hx(h, .62, .26), hx(h, .55, .62), hx(h, .75, .87))
    return svg(defs, en_bandeja(c + simbolo(pintar(dibujo, *s), 44, 50, 61)))


def bandeja(est, pieza):
    """Con lo que la shell viste los iconos de las demás aplicaciones: bandeja clara u oscura, forma para recortar y luz de encima."""
    f = {"liquido": redondeado(), "blur": SQUIRCLE, "material": CIRCULO, "puntos": CIRCULO, "esencia": SUAVE}[est]
    if pieza == "forma":
        return svg("", en_bandeja(f'<path d="{f}" fill="#fff"/>'))
    if est == "esencia":
        defs, c = bandeja_esencia(f, 215, pieza != "bandeja")
        return svg(defs, en_bandeja(c[c.index("<g clip"):] if pieza == "luz" else c))
    canto = (lineal("canto", [(0, "#fff", 1), (.5, "#fff" if pieza != "bandeja" else "#9fb6c6", .25), (1, "#fff", .8)], 8, 0, 92, 100)
             + f'<clipPath id="r"><path d="{f}"/></clipPath>')
    borde = f'<g clip-path="url(#r)"><path d="{f}" fill="none" stroke="url(#canto)" stroke-width="4.400"/></g>'
    if pieza == "luz":
        return svg(canto, en_bandeja(borde)) if est == "liquido" else svg("", "")
    claros = {"liquido": ("#ffffff", "#d9e8f2"), "blur": ("#ffffff", "#ecedf1"), "material": ("#f1f3f8", "#f1f3f8"), "puntos": (PAPEL, PAPEL)}[est]
    c1, c2 = claros if pieza == "bandeja" else (TINTA, TINTA) if est == "puntos" else ("#5c6270", "#363a44")
    sombra = "" if est in ("material", "puntos") else f'<path d="{f}" transform="translate(0 2.500)" fill="#000" fill-opacity=".14"/>'
    if est == "puntos":    # un filo, para que no se pierda sobre un panel de su mismo color
        borde = f'<path d="{f}" transform="translate(.9 .9) scale(.982)" fill="none" stroke="{TINTA if pieza == "bandeja" else PAPEL}" stroke-opacity=".32" stroke-width="1.800"/>'
    return svg(lineal("t", [(0, c1, 1), (1, c2, 1)]) + canto, en_bandeja(f'{sombra}<path d="{f}" fill="url(#t)"/>' + (borde if est in ("liquido", "puntos") else "")))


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
        poner("apps", ["lucea-" + pieza], bandeja(est, pieza))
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
    t = (f"[Icon Theme]\nName={NOMBRES[est]}\nComment=Iconos de Lucea OS, estilo {NOMBRES[est].split()[1]}\nInherits=Adwaita,hicolor\n"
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
