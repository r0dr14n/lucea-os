#!/usr/bin/env python3
"""Pruebas rápidas de las piezas propias. No necesitan Arch ni root.
Uso: python3 pruebas/probar.py [imagen_de_muestra.png]"""
import importlib.machinery
import importlib.util
import os
import re
import subprocess
import sys
import tempfile

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AIR = os.path.join(RAIZ, "perfil/airootfs")
sys.dont_write_bytecode = True


def cargar():
    ruta = os.path.join(AIR, "usr/lib/vidra/selector")
    cargador = importlib.machinery.SourceFileLoader("selector", ruta)
    m = importlib.util.module_from_spec(importlib.util.spec_from_loader("selector", cargador))
    cargador.exec_module(m)
    return m


s = cargar()
# Clasificación y decisiones
assert s.clasificar({s.BTN_SOUTH, s.BTN_X}) == "mando"
assert s.clasificar({s.KEY_ENTER, s.KEY_A}) == "teclado"
assert s.clasificar({s.BTN_LEFT}) == "raton"
assert s.clasificar({116}) is None  # botón de encendido
assert s.decidir("mando", 1, s.BTN_SOUTH, 1) == "juego"
assert s.decidir("mando", 1, s.BTN_SOUTH, 0) is None  # soltar no cuenta
assert s.decidir("mando", 1, s.BTN_X, 1) == "compatible"
assert s.decidir("mando", 3, 0, 1) is None  # mover un stick no decide
assert s.decidir("teclado", 1, 57, 1) == "escritorio"
assert s.decidir("raton", 2, 0, 5) is None  # mover el ratón no decide
assert s.decidir("raton", 1, s.BTN_LEFT, 1) == "escritorio"
assert s.modo_forzado("quiet vidra.modo=escritorio x") == "escritorio"
assert s.modo_forzado("vidra.modo=otro") is None
c = s.leer_conf(os.path.join(AIR, "etc/vidra/arranque.conf"))
assert c["espera"] == 10 and c["predeterminado"] == "juego"

# Dibujo en varias resoluciones, sin salirse de la pantalla
for w, h in ((1920, 1080), (3840, 2160), (1280, 800), (1024, 768), (2560, 1080)):
    p = s.Pantalla(w, h, "juego")
    reloj, (x, y) = p.reloj(7.3, 10)
    assert p.fondo.size == (w, h) and x >= 0 and y >= 0
    assert x + reloj.size[0] <= w and y + reloj.size[1] <= h
    if w == 1920 and len(sys.argv) > 1:
        p.fondo.paste(reloj, (x, y))
        p.fondo.save(sys.argv[1])
from PIL import Image  # noqa: E402
d, bpl = s.convertir(Image.new("RGB", (2, 1), (255, 0, 0)), 32)
assert d[:3] == b"\x00\x00\xff" and bpl == 8
assert s.convertir(Image.new("RGB", (1, 1), (255, 0, 0)), 16)[0] == b"\x00\xf8"

# poner-modo escribe lo que GDM espera
with tempfile.TemporaryDirectory() as t:
    os.makedirs(t + "/etc/vidra")

    def poner(modo, clave):
        with open(t + "/etc/vidra/arranque.conf", "w", encoding="utf-8") as f:
            f.write(f"usuario=vidra\npedir_clave={clave}\n")
        r = subprocess.run(["bash", AIR + "/usr/lib/vidra/poner-modo", modo],
                           env={**os.environ, "VIDRA_RAIZ": t}, stderr=subprocess.DEVNULL, check=False)
        if r.returncode:
            return r.returncode
        with open(t + "/etc/gdm/custom.conf", encoding="utf-8") as f:
            auto = "Enable=True" in f.read()
        with open(t + "/var/lib/AccountsService/users/vidra", encoding="utf-8") as f:
            return re.search(r"Session=(.*)", f.read())[1], auto

    assert poner("juego", "no") == ("vidra-juego", True)
    assert poner("escritorio", "no") == ("gnome", True)
    assert poner("escritorio", "si") == ("gnome", False)
    assert poner("juego", "si") == ("vidra-juego", True)
    assert poner("compatible", "si") == ("gnome", True)
    assert poner("nada", "no") == 2

# Todo ejecutable propio está en file_permissions, y nada sobra
with open(RAIZ + "/perfil/profiledef.sh", encoding="utf-8") as f:
    permisos = dict(re.findall(r'\["(.+?)"\]="0:0:(\d+)"', f.read()))
propios = set()
for carpeta, _, ficheros in os.walk(AIR):
    for n in ficheros:
        r = os.path.join(carpeta, n)
        if not os.path.islink(r):
            with open(r, "rb") as f:
                if f.read(2) == b"#!":
                    propios.add(r[len(AIR):])
assert propios == {k for k, v in permisos.items() if v == "755"}, propios
assert all(os.path.exists(AIR + k) for k in permisos)
print("Pruebas superadas")
