#!/usr/bin/env python3
"""Recorre Lucea Shell y hace capturas. Lo llama shell.sh."""
import glob
import json
import os
import subprocess
import sys
import time

sys.path.insert(0, "/usr/lib/lucea/shell")
import nucleo  # noqa: E402

SAL = os.environ["SAL"]
conf = nucleo.cargar()
nucleo.guardar(conf)
# En las pruebas hace falta el complemento que simula ratón y teclado
os.makedirs(nucleo.dir_conf(), exist_ok=True)
with open(nucleo.dir_conf() + "/wayfire-extra.ini", "w", encoding="utf-8") as f:
    f.write("[core]\nplugins = " + nucleo.wayfire_ini(conf)["core"]["plugins"] + " wobbly stipc\n[output:Virtual-1]\nmode = 1600x900\n")
nucleo.aplicar_wayfire(conf)
with open("/tmp/wayfire.log", "w", encoding="utf-8") as registro:
    wf = subprocess.Popen(["wayfire", "-c", nucleo.ruta_wayfire()], stdout=registro, stderr=registro)
for _ in range(60):
    time.sleep(.5)
    enchufes = glob.glob(os.environ["XDG_RUNTIME_DIR"] + "/wayfire-*.socket")
    if enchufes:
        break
    if wf.poll() is not None:
        sys.exit("Wayfire no arranca")
os.environ["WAYFIRE_SOCKET"] = enchufes[0]
os.environ["WAYLAND_DISPLAY"] = os.path.basename(enchufes[0])[len("wayfire-"):].split("-.socket")[0].rstrip("-")
n = 0


def foto(nombre, espera=0.0):
    global n  # pylint: disable=global-statement
    time.sleep(espera)
    n += 1
    subprocess.run(["grim", "-t", "jpeg", "-q", "88", f"{SAL}/{n:02d}-{nombre}.jpg"], check=False, timeout=15)
    print("foto", nombre, flush=True)


def poner(**estilo):
    c = nucleo.cargar()
    for k, v in estilo.items():
        if k in c["comun"]:
            c["comun"][k] = v
        else:
            c[k] = v
    nucleo.guardar(c)


c = nucleo.Wayfire()
c.s.settimeout(10)
def raton(x, y):
    c.pedir("stipc/move_cursor", x=x, y=y)


def dock_en_pantalla():
    """Zona del panel del dock que recibe el ratón: vacía cuando está escondido."""
    return [v for v in c.pedir("window-rules/list-views") if v["app-id"] == "lucea-dock"][0]


foto("inicio", 5)
print(json.dumps([[v["app-id"], v["bbox"]] for v in c.pedir("window-rules/list-views")]))
fondo = [v for v in c.pedir("window-rules/list-views") if v["app-id"] == "fondo"][0]["bbox"]
ANCHO, ALTO = int(fondo["width"]), int(fondo["height"])
raton(512, 300)
foto("dock-escondido", 3)
for est in ("liquido", "blur", "material", "puntos"):
    poner(estilo=est)
    time.sleep(3.2)
    raton(300, ALTO - 1)          # fuera del ancho del dock: vale cualquier punto del borde
    for k in range(4):
        foto(f"{est}-dock{k}", .02)
    raton(512, 300)
    time.sleep(1.2)
poner(estilo="liquido")
time.sleep(3)
# Abrir la terminal pulsando su icono
raton(ANCHO // 2, ALTO - 1)
time.sleep(1.2)
d = dock_en_pantalla()["geometry"]
print("dock", d)
raton(ANCHO // 2, ALTO - 48)
foto("encima", .4)
x = d["x"] + 8 + (d["width"] - 16) * .5
raton(int(x) - 24, ALTO - 48)
c.pedir("stipc/feed_button", combo="BTN_LEFT", mode="full")
for k in range(5):
    foto(f"pulsado{k}", .02)
time.sleep(4)
v = c.ventanas()
print("ventanas", [[x["app-id"], x["geometry"], x["tiled-edges"]] for x in v])
foto("abierta", .5)
for x in v:
    c.pedir("window-rules/close-view", id=x["id"])


def clic(x, y):
    raton(x, y)
    time.sleep(.15)
    c.pedir("stipc/feed_button", combo="BTN_LEFT", mode="full")


for est in ("liquido", "blur", "material", "puntos"):
    poner(estilo=est)
    time.sleep(1.5)
    clic(50, 27)
    for k in range(5):
        foto(f"cajon-{est}-abre{k}", .01)
    foto(f"cajon-{est}", 1)
    raton(120, 300)
    time.sleep(.2)
    c.pedir("stipc/feed_button", combo="BTN_LEFT", mode="press")
    foto(f"cajon-{est}-pulsa", .1)
    c.pedir("stipc/feed_button", combo="BTN_LEFT", mode="release")
    time.sleep(3)
    clic(50, 27)
    time.sleep(1.2)
    clic(ANCHO - 30, ALTO - 200)
    for k in range(3):
        foto(f"cajon-{est}-cierra{k}", .01)
    clic(ANCHO - 40, 27)
    for k in range(2):
        foto(f"rapidos-{est}-abre{k}", .02)
    foto(f"rapidos-{est}", 1)
    clic(200, ALTO - 200)
    time.sleep(1)
    for x in c.ventanas():
        c.pedir("window-rules/close-view", id=x["id"])
poner(estilo="liquido")
time.sleep(2)


def degradado(nombre, claro=False, **deg):
    x = nucleo.cargar()
    x["comun"]["claro"] = claro
    x["estilos"]["liquido"].update(deg)
    nucleo.guardar(x)
    time.sleep(1.2)
    clic(50, 27)
    time.sleep(1.2)
    raton(ANCHO // 2, ALTO - 1)
    foto(f"deg-{nombre}", 1.2)
    raton(ANCHO - 60, ALTO // 2)
    c.pedir("stipc/feed_button", combo="BTN_LEFT", mode="full")
    time.sleep(.8)


for est in ("liquido", "blur", "material", "puntos"):
    poner(estilo=est)
    time.sleep(3)
    degradado(f"iconos-{est}")
    clic(ANCHO - 40, 27)
    foto(f"iconos-{est}-rapidos", 1.5)
    clic(200, ALTO - 200)
    time.sleep(1)
    subprocess.Popen(["nautilus", "--new-window", "/tmp/casa"])
    foto(f"iconos-{est}-archivos", 6)
    subprocess.run(["nautilus", "-q"], check=False)
    time.sleep(1)
# El paquete Esencia, que va con cualquier estilo
for est in ("liquido", "material"):
    cc = nucleo.cargar()
    cc["estilos"][est]["iconos"] = "esencia"
    nucleo.guardar(cc)
    poner(estilo=est)
    time.sleep(3)
    degradado(f"esencia-{est}")
    subprocess.Popen(["nautilus", "--new-window", "/tmp/casa"])
    foto(f"esencia-{est}-archivos", 6)
    subprocess.run(["nautilus", "-q"], check=False)
    time.sleep(1)
    cc = nucleo.cargar()
    cc["estilos"][est]["iconos"] = est
    nucleo.guardar(cc)
poner(estilo="liquido")
time.sleep(2)
degradado("galaxy", deg_nivel="intenso", deg_forma="diagonal", deg_color="galaxy")
degradado("claro", claro=True, deg_color="cristal")
degradado("serie", deg_nivel="intenso", deg_color="cristal")
subprocess.Popen(["shelly-ui"], stdout=subprocess.DEVNULL)
foto("tienda", 14)
print("tienda", [[x["app-id"], x["title"], x["geometry"]] for x in c.ventanas()])
subprocess.Popen(["shelly-ui", "--page", "flatpak-install"], stdout=subprocess.DEVNULL)
foto("tienda-flatpak", 25)
subprocess.run(["pkill", "shelly-ui"], check=False)
time.sleep(1.5)
subprocess.Popen(["gnome-text-editor"])
foto("ventana", 6)
print("editor", [[x["app-id"], x["geometry"], x["tiled-edges"]] for x in c.ventanas()])
for est in ("liquido", "blur", "material", "puntos"):
    poner(estilo=est)
    time.sleep(2)
    # Minimizar a cámara lenta para ver la animación a medias
    v = c.ventanas()
    if v:
        c.pedir("wayfire/set-config-options", **{"animate/squeezimize_duration": "4000ms linear",
                                                  "animate/duration": "4000ms linear", "lucea/puntos": "4000ms linear"})
        c.pedir("wm-actions/set-minimized", view_id=v[0]["id"], state=True)
        for k, espera in enumerate((.2, .6, .6, .6) if est in ("liquido", "puntos") else (1.4,)):
            foto(f"{est}-minimizando{k}", espera)
        time.sleep(3)
        c.pedir("wm-actions/set-minimized", view_id=v[0]["id"], state=False)
        time.sleep(5)
subprocess.run(["lucea-shell", "grabar"], check=False)
foto("grabando", 5)
subprocess.run(["lucea-shell", "grabar"], check=False)
foto("grabado", 2.5)
subprocess.Popen(["lucea-shell", "zona"])
time.sleep(2)
raton(300, 200)
c.pedir("stipc/feed_button", combo="BTN_LEFT", mode="press")
raton(700, 500)
foto("eligiendo-zona", .6)
c.pedir("stipc/feed_button", combo="BTN_LEFT", mode="release")
foto("zona-hecha", 2)
subprocess.run("ls -la /tmp/casa/*/Grab* /tmp/casa/*/Capt*; file /tmp/casa/*/Capt*", shell=True, check=False)
# El instalador, con discos inventados
import json  # noqa: E402
import os  # noqa: E402
G = 1000 ** 3
with open("/tmp/casa/discos.json", "w", encoding="utf-8") as f:
    json.dump({"uefi": True, "tpm": True, "minimo": 40 * G, "discos": [
        {"disco": "/dev/nvme0n1", "modelo": "Samsung SSD 970 EVO 1TB", "serie": "X", "bytes": 1000 * G, "tabla": "gpt", "windows": True, "bitlocker": True,
         "trozos": [{"inicio": 1, "bytes": G // 10, "nombre": "Arranque", "clase": "windows"}, {"inicio": 2, "bytes": 690 * G, "nombre": "Windows", "clase": "windows"},
                    {"inicio": 3, "bytes": 309 * G, "nombre": "Libre", "clase": "libre"}, {"inicio": 4, "bytes": G, "nombre": "R", "clase": "windows"}],
         "huecos": [{"inicio": 3, "sectores": 9, "bytes": 309 * G}], "mayor_hueco": 309 * G, "en_uso": False},
        {"disco": "/dev/sda", "modelo": "Kingston A400", "serie": "Y", "bytes": 480 * G, "tabla": "gpt", "windows": False, "bitlocker": False,
         "trozos": [{"inicio": 1, "bytes": 480 * G, "nombre": "Juegos", "clase": "otra"}], "huecos": [], "mayor_hueco": 0, "en_uso": False}]}, f)
for paso in ("inicio", "disco", "cifrado", "usuario", "resumen"):
    p = subprocess.Popen(["python3", "/usr/lib/lucea/instalador/asistente"],
                         env={**os.environ, "LUCEA_INSTALADOR_PRUEBA": "/tmp/casa/discos.json", "LUCEA_INSTALADOR_PASO": paso})
    foto(f"instalador-{paso}", 4.5)
    p.kill()
    time.sleep(1)
# Fondos e Iconos, con un fondo y un paquete añadidos
from PIL import Image  # noqa: E402
os.makedirs("/tmp/casa/.local/share/backgrounds", exist_ok=True)
Image.linear_gradient("L").resize((1600, 900)).save("/tmp/casa/.local/share/backgrounds/foto_del_embalse.jpg")
poner(estilo="puntos")
time.sleep(2)
p = subprocess.Popen(["lucea-fondos"])
foto("fondos", 7)
cc = nucleo.cargar()
cc["comun"]["fondo"] = "/usr/share/backgrounds/lucea/lucea-pixel.png"
cc["estilos"]["puntos"]["fondo_propio"] = False
nucleo.guardar(cc)
foto("fondos-pixel", 3)
p.kill()
time.sleep(1)
foto("fondo-pixel", 1)
subprocess.run("cp -a /usr/share/icons/Lucea-Blur /tmp/Mio && sed -i 's/^Name=.*/Name=Mi paquete/' /tmp/Mio/index.theme && tar czf /tmp/mio.tar.gz -C /tmp Mio", shell=True, check=True)
print("instalado", subprocess.run(["python3", "-c", "import sys; sys.path.insert(0, '/usr/lib/lucea/shell'); import paquetes; print(paquetes.instalar('/tmp/mio.tar.gz'))"],
                                  capture_output=True, text=True, check=False))
p = subprocess.Popen(["lucea-iconos"])
foto("iconos-app", 7)
subprocess.run(["timeout", "20", "lucea-iconos", "--app", "org.gnome.Nautilus"], check=False)
foto("iconos-eleccion", 5)
p.kill()
cc = nucleo.cargar()
cc["comun"]["iconos_propios"] = {"org.gnome.Nautilus": "/usr/share/icons/Lucea-Liquido/scalable/apps/es.lucea.Iconos.svg", "firefox": "/tmp/casa/.local/share/backgrounds/foto_del_embalse.jpg"}
nucleo.guardar(cc)
p = subprocess.Popen(["lucea-iconos"])
raton(ANCHO // 2, ALTO - 1)
foto("iconos-propios-dock", 5)
raton(ANCHO // 2, ALTO // 2)
cc["estilos"]["puntos"]["iconos"] = "tema:Mio"
nucleo.guardar(cc)
foto("iconos-paquete-mio", 4)
p.kill()
nucleo.guardar(nucleo.validar({}))
time.sleep(2)
for paso in ("placa,", "clave,si", "encender,", "activo,si"):
    p = subprocess.Popen(["lucea-arranque-seguro"], env={**os.environ, "LUCEA_SEGURO_PASO": paso})
    foto(f"seguro-{paso.split(',')[0]}", 4)
    p.kill()
    time.sleep(1)
poner(estilo="puntos", claro=True)
time.sleep(3)
for x in c.ventanas():
    c.pedir("window-rules/close-view", id=x["id"])
foto("puntos-claro", 5)
clic(50, 27)
raton(ANCHO // 2, ALTO - 1)
foto("puntos-claro-cajon", 1.8)
raton(ANCHO - 60, ALTO // 2)
c.pedir("stipc/feed_button", combo="BTN_LEFT", mode="full")
poner(estilo="puntos", claro=False)
time.sleep(2)
subprocess.Popen(["lucea-ajustes"])
foto("puntos-ajustes", 7)
subprocess.run(["gdbus", "call", "--session", "--dest", "org.freedesktop.Notifications", "--object-path",
                "/org/freedesktop/Notifications", "--method", "org.freedesktop.Notifications.Notify", "Prueba", "0",
                "", "Descarga terminada", "Tu juego ya está listo", "[]", "{}", "5000"], check=False)
foto("puntos-aviso", 1.5)
poner(estilo="liquido", claro=True, dock="izquierda")
foto("claro-izquierda", 3)
poner(estilo="liquido", claro=False, dock="abajo")
subprocess.Popen(["lucea-ajustes"])
foto("ajustes", 7)
subprocess.run(["gdbus", "call", "--session", "--dest", "org.freedesktop.Notifications", "--object-path",
                "/org/freedesktop/Notifications", "--method", "org.freedesktop.Notifications.Notify", "Prueba", "0",
                "", "Descarga terminada", "Tu juego ya está listo", "[]", "{}", "5000"], check=False)
foto("aviso", 1.5)
subprocess.run(["pkill", "-f", "ajustes.py"], check=False)
subprocess.Popen(["lucea-ajustes", "--prueba"])
for i in range(4):
    foto(f"verla-ahora{i}", .7)
print("Wayfire sigue abierto:", wf.poll() is None)
wf.terminate()
