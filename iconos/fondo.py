#!/usr/bin/env python3
"""Dibuja los fondos de pantalla del estilo Puntos. Uso: fondo.py carpeta"""
import math
import sys

from PIL import Image, ImageDraw

W, H, K, PASO = 2560, 1440, 2, 20
for nombre, fondo, luz in (("puntos", (6, 6, 7), (240, 240, 236)), ("puntos-claro", (236, 236, 232), (20, 20, 22))):
    img = Image.new("RGB", (W * K, H * K), fondo)
    d = ImageDraw.Draw(img)
    for j in range(H // PASO):
        for i in range(W // PASO):
            x, y = (i + .5) * PASO, (j + .5) * PASO
            # Tres lomas, una detrás de otra: cada una se apaga hacia abajo
            tono, sol = .055, False
            for n, (alto, amplio, onda, fase, brillo) in enumerate(((.50, .13, 1.15, .4, .34), (.64, .12, 1.5, 2.3, .62), (.80, .09, 1.9, 4.4, 1.0))):
                cresta = H * (alto + amplio * math.sin(x / W * math.pi * onda + fase))
                if y > cresta:
                    tono, sol = max(.05, brillo * (1 - (y - cresta) / (H * .26))), False
                elif n == 0:
                    s = math.hypot(x - W * .72, y - H * .27)
                    if s < H * .125:
                        tono, sol = .95 - .45 * (s / (H * .125)) ** 2, True
            r = PASO * .40 * math.sqrt(min(1, max(0, tono)))
            c = (239, 51, 41) if sol else tuple(round(a + (b - a) * (.30 + .70 * tono)) for a, b in zip(fondo, luz))
            d.ellipse(((x - r) * K, (y - r) * K, (x + r) * K, (y + r) * K), fill=c)
    img.resize((W, H), Image.Resampling.LANCZOS).save(f"{sys.argv[1]}/{nombre}.jpg", quality=88)
