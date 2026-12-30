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
    ruta = os.path.join(AIR, "usr/lib/lucea/selector")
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
assert s.modo_forzado("quiet lucea.modo=escritorio x") == "escritorio"
assert s.modo_forzado("lucea.modo=otro") is None
c = s.leer_conf(os.path.join(AIR, "etc/lucea/arranque.conf"))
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
    os.makedirs(t + "/etc/lucea")

    def poner(modo, clave):
        with open(t + "/etc/lucea/arranque.conf", "w", encoding="utf-8") as f:
            f.write(f"usuario=lucea\npedir_clave={clave}\n")
        r = subprocess.run(["bash", AIR + "/usr/lib/lucea/poner-modo", modo],
                           env={**os.environ, "LUCEA_RAIZ": t}, stderr=subprocess.DEVNULL, check=False)
        if r.returncode:
            return r.returncode
        with open(t + "/etc/gdm/custom.conf", encoding="utf-8") as f:
            auto = "Enable=True" in f.read()
        with open(t + "/var/lib/AccountsService/users/lucea", encoding="utf-8") as f:
            return re.search(r"Session=(.*)", f.read())[1], auto

    assert poner("juego", "no") == ("lucea-juego", True)
    assert poner("escritorio", "no") == ("lucea", True)
    assert poner("escritorio", "si") == ("lucea", False)
    assert poner("juego", "si") == ("lucea-juego", True)
    assert poner("compatible", "si") == ("gnome", True)
    assert poner("nada", "no") == 2

# Núcleo de Lucea Shell
sys.path.insert(0, AIR + "/usr/lib/lucea/shell")
import nucleo as nuc  # noqa: E402
assert nuc.validar(None) == nuc.DEFECTO and nuc.validar({"estilo": 3, "comun": {"tam_iconos": 900}})["comun"]["tam_iconos"] == 96
raro = nuc.validar({"estilos": {"blur": {"abrir": "genio", "tinte": "rojo", "gelatina": 1}}})
assert raro["estilos"]["blur"] == nuc.DEFECTO["estilos"]["blur"]
with tempfile.TemporaryDirectory() as t:
    c = nuc.validar({})
    c["estilos"]["blur"]["minimizar"] = "fuego"
    nuc.guardar(c, t + "/a/b.json")
    leido = nuc.cargar(t + "/a/b.json")
    # Cambiar un estilo no toca los otros, y se conserva al guardar
    assert leido == c and leido["estilos"]["liquido"] == nuc.DEFECTO["estilos"]["liquido"]
    with open(t + "/extra.ini", "w", encoding="utf-8") as f:
        f.write("[input]\nxkb_layout = us\n")
    assert "xkb_layout = us" in nuc.ini_texto(nuc.wayfire_ini(c), t + "/extra.ini")
serie = {"liquido": "squeezimize", "blur": "zoom", "material": "fade", "puntos": "puntos"}
for est, efecto in serie.items():
    for claro in (False, True):
        for transparencia in (0, 50, 100):
            c = nuc.validar({"estilo": est, "comun": {"claro": claro}})
            if "transparencia" in c["estilos"][est]:
                c["estilos"][est]["transparencia"] = transparencia
            assert nuc.wayfire_ini(c)["animate"]["minimize_animation"] == efecto
            p = nuc.paleta(c)
            assert nuc.contraste(p["texto"], p["panel"]) >= 4.5, (est, claro)
            assert nuc.contraste(p["sobre"], p["acento"]) >= 4.5, (est, claro, nuc.contraste(p["sobre"], p["acento"]))
            assert nuc.css(c).count("{") == nuc.css(c).count("}")

# El degradado nunca deja el texto peor que el cristal liso, con cualquier fondo
for claro in (False, True):
    for transparencia in (0, 78, 100):
        for nivel in nuc.DEG_NIVEL:
            for col in nuc.DEG_COLOR:
                c = nuc.validar({"estilo": "liquido", "comun": {"claro": claro}, "estilos": {"liquido": {
                    "transparencia": transparencia, "deg_nivel": nivel, "deg_color": col,
                    "deg_a": "#ffffff", "deg_b": "#ffe000"}}})
                p, paradas = nuc.paleta(c), nuc.degradado(c)
                assert bool(paradas) == (nivel != "sin")
                for detras in ((0, 0, 0), (128, 128, 128), (255, 255, 255)):
                    liso = nuc.contraste(p["texto"], nuc.mezcla(detras, p["panel"], p["alfa"]))
                    for u, color, a in paradas:
                        nota = nuc.contraste(p["texto"], nuc.mezcla(detras, color, a))
                        assert nota >= min(4.5, liso) - .01, (claro, transparencia, nivel, col, u, detras, nota, liso)
                assert nuc.css(c).count("{") == nuc.css(c).count("}")
assert not nuc.degradado(nuc.validar({"estilo": "blur"}))

# Todos los estilos tienen todo lo suyo, y cada lista de opciones se corresponde con algo que existe
for est, e in nuc.DEFECTO["estilos"].items():
    assert est in nuc.ESTILOS and e["iconos"] == est
    for clave, validas in (("abrir", nuc.ANIM_ABRIR), ("dock", nuc.DOCK_ANIM), ("icono", nuc.ICONO_ANIM)):
        assert e[clave] in validas
        for x in validas:
            nuc.css(nuc.validar({"estilo": est, "estilos": {est: {clave: x}}}))
assert set(nuc.DEFECTO["estilos"]) == set(nuc.ESTILOS)
for claro in (False, True):
    ruta = nuc.fondo(nuc.validar({"estilo": "puntos", "comun": {"claro": claro}}))
    assert os.path.exists(AIR + ruta), ruta
for c in ("#ef3329", "#000000", "#ffffff"):
    for claro in (False, True):
        p = nuc.paleta(nuc.validar({"estilo": "puntos", "comun": {"claro": claro}, "estilos": {"puntos": {"acento": c}}}))
        assert nuc.contraste(p["marca"], p["panel"]) >= 3

# mkarchiso no admite comentarios ni espacios detrás del nombre de un paquete
with open(os.path.join(os.path.dirname(AIR), "packages.x86_64"), encoding="utf-8") as f:
    for linea in f.read().splitlines():
        assert not linea or linea[0] == "#" or re.fullmatch(r"[a-z0-9@._+-]+", linea), repr(linea)

# Los paquetes de iconos: completos, sin enlaces rotos y con todos los que pide la shell
import glob  # noqa: E402
import xml.dom.minidom  # noqa: E402
usados = set()
for ruta in glob.glob(AIR + "/usr/lib/lucea/shell/*.py"):
    with open(ruta, encoding="utf-8") as f:
        usados |= set(re.findall(r'"([a-z][a-z-]+-symbolic)"', f.read()))
usados |= {f"audio-volume-{x}-symbolic" for x in ("low", "medium", "high")}
listas = []
for tema in ("Lucea-Liquido", "Lucea-Blur", "Lucea-Material", "Lucea-Puntos", "Lucea-Esencia"):
    base, hay = f"{AIR}/usr/share/icons/{tema}", set()
    assert os.path.exists(base + "/index.theme")
    for ruta in glob.glob(base + "/*/*/*.svg"):
        assert os.path.exists(ruta), "enlace roto: " + ruta
        if not os.path.islink(ruta):
            xml.dom.minidom.parse(ruta)
        hay.add(os.path.relpath(ruta, base))
    listas.append(hay)
    faltan = {u for u in usados if f"symbolic/status/{u}.svg" not in hay}
    faltan -= {f[:-4] for f in os.listdir(AIR + "/usr/share/icons/hicolor/symbolic/apps")}     # el logo no cambia con el estilo
    assert not faltan, (tema, faltan)
assert all(x == listas[0] for x in listas) and set(nuc.TEMA_ICONOS) == set(nuc.ICONOS)

# Añadir paquetes de iconos: con enlaces dentro, sin dejar escribir fuera, y sin tocar los de Lucea
import io  # noqa: E402
import stat  # noqa: E402
import tarfile  # noqa: E402
import tempfile  # noqa: E402
import zipfile  # noqa: E402
import paquetes  # noqa: E402
TEMA = b"[Icon Theme]\nName=Prueba %\nDirectories=48x48/apps,scalable/apps,16x16/actions\n[48x48/apps]\nSize=48\nContext=Applications\n" \
       b"[scalable/apps]\nSize=64\nType=Scalable\nContext=Applications\n[16x16/actions]\nSize=16\nContext=Actions\n"
with tempfile.TemporaryDirectory() as casa:
    os.environ["XDG_DATA_HOME"] = casa + "/datos"
    cosas = {"repo/Pack-1/index.theme": TEMA, "repo/Pack-1/48x48/apps/uno.png": b"x", "repo/Pack-1/48x48/apps/dos.png": b"y", "repo/Pack-1/scalable/apps/uno.svg": b"z",
             "repo/Lucea-Falso/index.theme": TEMA, "repo/Cursor/index.theme": b"[Icon Theme]\nName=C\n"}
    enlaces = {"repo/Pack-1/scalable/apps/tres.svg": "uno.svg", "repo/Pack-1/scalable/apps/malo.svg": "/etc/passwd", "repo/Pack-1/scalable/apps/peor.svg": "../../../../../../fuera"}
    with tarfile.open(casa + "/a.tar.gz", "w:gz") as t, zipfile.ZipFile(casa + "/a.zip", "w") as z:
        for n, b in {**cosas, "../fuera.txt": b"no"}.items():
            m = tarfile.TarInfo(n)
            m.size = len(b)
            t.addfile(m, io.BytesIO(b))
            z.writestr(n, b)
        for n, a in enlaces.items():
            m = tarfile.TarInfo(n)
            m.type, m.linkname = tarfile.SYMTYPE, a
            t.addfile(m)
            i = zipfile.ZipInfo(n)
            i.external_attr = (stat.S_IFLNK | 0o777) << 16
            z.writestr(i, a)
    for archivo in ("a.tar.gz", "a.zip", "a.zip"):      # la tercera, encima de la anterior
        assert paquetes.instalar(f"{casa}/{archivo}") == ["Pack-1"], archivo
        assert os.listdir(casa + "/datos/icons") == ["Pack-1"], os.listdir(casa + "/datos/icons")
        base = nuc.carpeta_de_tema("Pack-1")
        assert sorted(os.listdir(base + "/scalable/apps")) == ["tres.svg", "uno.svg"], (archivo, os.listdir(base + "/scalable/apps"))
        assert [(os.path.basename(r), ns) for r, ns in paquetes.dibujos(base)] == [("dos.png", ["dos"]), ("uno.svg", ["tres", "uno"])]
    assert not glob.glob(casa + "/**/fuera*", recursive=True)
    for malo in (b"hola", b""):
        with open(casa + "/malo.zip", "wb") as f:
            f.write(malo)
        try:
            paquetes.instalar(casa + "/malo.zip")
        except paquetes.NoVale:
            continue
        raise AssertionError("No es un paquete y se ha aceptado")
    assert nuc.paquetes_iconos()["tema:Pack-1"] == "Prueba %"
    c = nuc.validar({"comun": {"iconos_propios": {"firefox": "/a.png", "x": 3, "y": "sin/raiz"}}, "estilos": {"blur": {"iconos": "tema:Pack-1"}, "puntos": {"iconos": "tema:../x"}}})
    assert c["comun"]["iconos_propios"] == {"firefox": "/a.png"} and c["estilos"]["blur"]["iconos"] == "tema:Pack-1" and c["estilos"]["puntos"]["iconos"] == "puntos"
    assert nuc.validar(c) == c and nuc.tema_iconos(c["estilos"]["blur"]) == "Pack-1"
    del os.environ["XDG_DATA_HOME"]
assert nuc.validar({"estilos": {"blur": {"iconos": "tema:Pack-1"}}})["estilos"]["blur"]["iconos"] == "blur"
assert nuc.validar({"comun": 3})["comun"]["iconos_propios"] == {} == nuc.DEFECTO["comun"]["iconos_propios"]
assert paquetes.dibujos(AIR + "/usr/share/icons/Lucea-Puntos")[0][0].endswith(".svg")

# Selector con Windows: solo si está instalado al lado
assert s.decidir("mando", 1, s.BTN_EAST, 1) is None and s.decidir("mando", 1, s.BTN_EAST, 1, True) == "windows"
assert s.decidir("teclado", 1, s.KEY_W, 1) == "escritorio" and s.decidir("teclado", 1, s.KEY_W, 1, True) == "windows"
s.Pantalla(1920, 1080, "juego", True)

# Instalador: huecos, detección de Windows y planes que hay que rechazar
cargador = importlib.machinery.SourceFileLoader("motor", os.path.join(AIR, "usr/lib/lucea/instalador/motor"))
mt = importlib.util.module_from_spec(importlib.util.spec_from_loader("motor", cargador))
cargador.exec_module(mt)
tb = {"label": "gpt", "sectorsize": 512, "firstlba": 34, "lastlba": 209715166, "partitions": [
    {"start": 2048, "size": 204800}, {"start": 206848, "size": 32768}, {"start": 239616, "size": 62914560}, {"start": 208281600, "size": 1433566}]}
assert mt.huecos(tb) == [(63154176, 145127424)], mt.huecos(tb)
assert mt.huecos({"firstlba": 34, "lastlba": 209715166, "partitions": []}) == [(2048, 209711104)]
raro = {"firstlba": 34, "lastlba": 1000000, "partitions": [{"start": 2048, "size": 1001}, {"start": 500001, "size": 10}]}
for ini, n in mt.huecos(raro):      # nunca pisa a nadie, aunque lo demás no esté alineado
    assert ini % 2048 == 0 and all(ini + n <= q["start"] or ini >= q["start"] + q["size"] for q in raro["partitions"])
assert mt.es_windows([{"parttype": mt.MSR.lower()}, {"fstype": "ntfs"}]) and mt.es_windows([{"fstype": "BitLocker"}])
assert not mt.es_windows([{"fstype": "ntfs"}])
hueco = {"inicio": 63154176, "sectores": 145127424, "bytes": 74 * 10 ** 9}
visto = {"uefi": True, "tpm": False, "discos": [{"disco": "/dev/sda", "modelo": "M", "serie": "S", "bytes": 107 * 10 ** 9, "trozos": [], "huecos": [hueco], "en_uso": False}]}
bueno = {"disco": "/dev/sda", "modo": "hueco", "hueco": hueco, "usuario": "adrian", "nombre": "Adrián", "equipo": "lucea", "contrasena": "1234", "cifrado": "no", "clave": ""}
mt.comprobar(bueno, visto)
for mal in ({"disco": "/dev/sdb"}, {"hueco": {**hueco, "inicio": 2048}}, {"modo": "entero", "huella": "otra"}, {"modo": "entero"}, {"usuario": "root"},
            {"usuario": "a b"}, {"equipo": "x;y"}, {"contrasena": "1"}, {"cifrado": "tpm", "clave": "12345678"}, {"cifrado": "clave", "clave": "corta"}, {"nombre": "a:b"}):
    try:
        mt.comprobar({**bueno, **mal}, visto)
    except mt.Fallo:
        continue
    raise AssertionError(f"No se ha rechazado {mal}")
mt.comprobar({**bueno, "modo": "entero", "huella": mt.huella(visto["discos"][0])}, visto)

# Física: cada pulsación se nota, y siempre acaba quieta y en su sitio
import movimiento as mv  # noqa: E402
for est in nuc.ESTILOS:
    for fuerza in (0, .65, 1):
        mv.Aspecto.estilo, mv.Aspecto.fuerza = est, fuerza
        f, cambio = mv.Fisica(), 0
        f.bajar(.2, .5)
        for k in range(400):
            if k == 8:
                f.subir()
            sigue = f.paso(16)
            ex, ey = f.escala(50, 50)
            assert .5 < ex < 1.7 and .5 < ey < 1.7, (est, fuerza, ex, ey)
            cambio = max(cambio, abs(ex - 1), abs(ey - 1))
            if not sigue:
                break
        assert not sigue and f.escala(50, 50) == (1, 1), (est, fuerza)
        assert fuerza == 0 or cambio > .04, (est, fuerza, cambio)
for letra, filas in mv.LUCES.items():
    assert len(filas.split()) == 7 and len({len(x) for x in filas.split()}) == 1, letra
assert all(mv.luces(f"{h}:{m:02d}")[1] < 32 for h in range(24) for m in range(60)) and mv.luces("Lucea")[0]
m = mv.Muelle(0, .78, 480)
m.ir(1, impulso=5)
tope = 0
while m.paso(16):
    tope = max(tope, m.v)
assert m.v == 1 and 1.01 < tope < 1.2, tope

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
