"""Iconos de las aplicaciones con la forma del estilo activo, como hace Lucea Launcher.

Los programas del sistema tienen su dibujo en los paquetes Lucea-Liquido, Lucea-Blur, Lucea-Material, Lucea-Puntos y Lucea-Esencia. A los
demás no se les cambia el dibujo: se ajusta de tamaño y se pone en la bandeja del estilo. Se hace una vez y se guarda.
"""
import hashlib
import io
import os
import queue
import subprocess
import threading

LADO = 256
# Sitio de la bandeja dentro del icono, el mismo que usa iconos/generar.py
BANDEJA = (16, 12, 224)
TEMAS = "/usr/share/icons"
VERSION = 1


def leer(ruta, lado=LADO):
    """Cualquier icono como imagen cuadrada, centrado."""
    from PIL import Image
    if ruta.endswith((".svg", ".svgz")):
        r = subprocess.run(["rsvg-convert", "-a", "-w", str(lado), "-h", str(lado), ruta], capture_output=True, timeout=20, check=True)
        img = Image.open(io.BytesIO(r.stdout)).convert("RGBA")
    else:
        img = Image.open(ruta).convert("RGBA")
        k = lado / max(img.size)
        img = img.resize((max(1, round(img.width * k)), max(1, round(img.height * k))), Image.Resampling.LANCZOS)
    sal = Image.new("RGBA", (lado, lado))
    sal.paste(img, ((lado - img.width) // 2, (lado - img.height) // 2))
    return sal


def mirar(img):
    """Qué es un icono: su caja, si es un cuadrado lleno, si es un círculo lleno y si es una silueta clara."""
    from PIL import ImageStat
    alfa = img.getchannel("A")
    c = alfa.point(lambda v: 255 if v > 77 else 0).getbbox()
    if not c:
        return None
    an, al = c[2] - c[0], c[3] - c[1]
    llena = ImageStat.Stat(alfa.crop(c).point(lambda v: 255 if v > 128 else 0)).mean[0] / 255
    parejo = abs(an - al) < .06 * max(an, al)
    media = ImageStat.Stat(img.convert("RGB"), alfa).mean
    grande = min(an, al) > .6 * img.width
    return {"caja": c, "cuadrado": grande and llena > .88, "circulo": grande and parejo and .765 < llena < .81,
            "claro": min(media) > 205}


def vestir(img, tema, material=False, gris=False):
    """Pone el icono en la bandeja del tema. No cambia su dibujo; con gris, le quita el color, y en Esencia se lo baja."""
    from PIL import Image, ImageChops, ImageEnhance
    if gris:
        alfa = img.getchannel("A")
        img = img.convert("L").convert("RGBA")
        img.putalpha(alfa)
    m = mirar(img)
    if not m:
        return None
    if tema.endswith("Esencia") and not gris:
        img = ImageEnhance.Color(img).enhance(.55)
    x0, y0, lado = BANDEJA
    cx, cy = x0 + lado / 2, y0 + lado / 2
    a, b, c, d = m["caja"]
    pieza = img.crop(m["caja"])
    entero = m["cuadrado"] or (material and m["circulo"])
    if entero:
        # Se agranda con su propia forma hasta que sus esquinas quedan fuera de la nuestra
        k = lado * (1.18 if m["cuadrado"] and not material else 1.03) / min(c - a, d - b)
    else:
        largo, fino = max(c - a, d - b), 1 - min(c - a, d - b) / max(c - a, d - b)
        k = lado * (.76 if m["circulo"] else .60 * (1 + .22 * fino)) / largo
    pieza = pieza.resize((max(1, round((c - a) * k)), max(1, round((d - b) * k))), Image.Resampling.LANCZOS)
    capa = Image.new("RGBA", (LADO, LADO))
    sitio = (round(cx - pieza.width / 2), round(cy - pieza.height / 2))
    capa.paste(pieza, sitio)
    fondo = leer(os.path.join(tema, f"scalable/apps/lucea-bandeja{'-oscura' if m['claro'] and not entero else ''}.svg"))
    if entero:
        capa.putalpha(ImageChops.multiply(capa.getchannel("A"), leer(os.path.join(tema, "scalable/apps/lucea-forma.svg")).getchannel("A")))
    sal = Image.alpha_composite(fondo, capa)
    if entero:
        sal = Image.alpha_composite(sal, leer(os.path.join(tema, "scalable/apps/lucea-luz.svg")))
    return sal


class Iconos:
    """Pone a cada Gtk.Image el icono que le toca. Lo que hay que preparar se hace aparte, sin parar la interfaz."""

    def __init__(self):
        self.tema, self.adaptar, self.gris, self.propios = "", True, False, {}
        self.cola = queue.Queue()
        self.cache = os.path.join(os.environ.get("XDG_CACHE_HOME") or os.path.expanduser("~/.cache"), "lucea", "iconos")
        threading.Thread(target=self.trabajar, daemon=True).start()

    def poner_tema(self, tema, adaptar, gris=False, propios=None):
        """Devuelve si ha cambiado algo."""
        nuevo = (tema, adaptar, gris, dict(propios or {}))
        cambia = nuevo != (self.tema, self.adaptar, self.gris, self.propios)
        self.tema, self.adaptar, self.gris, self.propios = nuevo
        return cambia

    def poner(self, img, gicon, ident=None):
        from gi.repository import Gdk, Gio, Gtk
        img.pedido = None
        carpeta = os.path.join(TEMAS, self.tema)
        se_visten = self.adaptar and os.path.exists(f"{carpeta}/scalable/apps/lucea-forma.svg")
        propio = self.propios.get(ident)
        if propio and os.path.exists(propio):
            img.set_from_file(propio)
            # Los dibujos de un paquete ya tienen su forma; una imagen suelta se viste como las demás
            if se_visten and "/icons/" not in propio:
                self.vestir(img, propio, carpeta)
            return
        if not gicon:
            img.set_from_icon_name("application-x-executable")
            return
        nombres = gicon.get_names() if isinstance(gicon, Gio.ThemedIcon) else []
        for n in nombres:
            if self.tema and os.path.exists(f"{carpeta}/scalable/apps/{n}.svg"):
                img.set_from_icon_name(n)
                return
        img.set_from_gicon(gicon)
        if not se_visten:
            return
        tema = Gtk.IconTheme.get_for_display(Gdk.Display.get_default())
        if nombres and not any(tema.has_icon(n) for n in nombres):
            img.set_from_icon_name("application-x-executable")
            return
        f = tema.lookup_by_gicon(gicon, LADO, 1, Gtk.TextDirection.NONE, 0).get_file()
        ruta = f.get_path() if f else None
        if not ruta or not os.path.exists(ruta):
            return
        self.vestir(img, ruta, carpeta)

    def vestir(self, img, ruta, carpeta):
        clave = hashlib.sha1(f"{VERSION}|{ruta}|{os.path.getmtime(ruta)}".encode()).hexdigest()[:20]
        sal = os.path.join(self.cache, self.tema + ("-gris" if self.gris else ""), clave + ".png")
        if os.path.exists(sal):
            img.set_from_file(sal)
            return
        img.pedido = sal
        self.cola.put((img, ruta, carpeta, sal, self.gris))

    def trabajar(self):
        from gi.repository import GLib
        while True:
            img, ruta, tema, sal, gris = self.cola.get()
            try:
                if not os.path.exists(sal):
                    r = vestir(leer(ruta), tema, tema.endswith(("Material", "Puntos")), gris)
                    if r is None:
                        continue
                    os.makedirs(os.path.dirname(sal), exist_ok=True)
                    r.save(sal + ".tmp", "PNG")
                    os.replace(sal + ".tmp", sal)
            except Exception as e:  # pylint: disable=broad-except
                print("Icono sin adaptar:", ruta, repr(e), flush=True)
                continue
            GLib.idle_add(self.colocar, img, sal)

    @staticmethod
    def colocar(img, sal):
        # Si mientras tanto ha cambiado el tema, ya no es el suyo
        if getattr(img, "pedido", None) == sal:
            img.set_from_file(sal)
        return False
