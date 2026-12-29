#!/usr/bin/python3
"""Vidra Shell: fondo, barra, dock, menú de aplicaciones, ajustes rápidos y notificaciones.

Uso: vidra-shell [menu|rapidos|captura|subir|bajar|silencio|probar]
"""
import os
import re
import subprocess
import sys
import threading
import time
from ctypes import CDLL

# Tiene que cargarse antes que GTK
CDLL("libgtk4-layer-shell.so.0")
import gi  # noqa: E402  pylint: disable=wrong-import-position

gi.require_version("Gtk", "4.0")
gi.require_version("Gdk", "4.0")
gi.require_version("Gtk4LayerShell", "1.0")
import cairo  # noqa: E402
from gi.repository import Gdk, Gio, GLib, Gtk, Pango  # noqa: E402
from gi.repository import Gtk4LayerShell as Capa  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nucleo  # noqa: E402

DIAS = ["lun", "mar", "mié", "jue", "vie", "sáb", "dom"]
MESES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]


def lanzar(*orden):
    try:
        subprocess.Popen(orden, start_new_session=True)
    except OSError as e:
        print("No se pudo abrir", orden, e, flush=True)


def en_hilo(tarea, al_acabar=None):
    """Ejecuta tarea fuera del hilo de la interfaz y entrega el resultado en él."""
    def cuerpo():
        try:
            r = tarea()
        except Exception as e:  # pylint: disable=broad-except
            print("Tarea:", repr(e), flush=True)
            r = None
        if al_acabar:
            GLib.idle_add(lambda: al_acabar(r) and False)
    threading.Thread(target=cuerpo, daemon=True).start()


def salida(*orden, entrada=None):
    r = subprocess.run(orden, capture_output=True, text=True, timeout=30, input=entrada, check=False)
    return r.stdout if r.returncode == 0 else None


def caja(vertical=False, sep=0, *hijos, clases=(), **props):
    c = Gtk.Box(orientation=Gtk.Orientation.VERTICAL if vertical else Gtk.Orientation.HORIZONTAL,
                spacing=sep, **props)
    for h in hijos:
        c.append(h)
    for k in clases:
        c.add_css_class(k)
    return c


def boton(icono=None, texto=None, al_pulsar=None, ayuda=None, clases=(), tam=18):
    b = Gtk.Button()
    dentro = caja(sep=9)
    if icono:
        dentro.append(Gtk.Image(icon_name=icono, pixel_size=tam))
    if texto:
        dentro.append(Gtk.Label(label=texto, ellipsize=Pango.EllipsizeMode.END, xalign=0))
    b.set_child(dentro)
    if al_pulsar:
        b.connect("clicked", lambda *_: al_pulsar())
    if ayuda:
        b.set_tooltip_text(ayuda)
        b.update_property([Gtk.AccessibleProperty.LABEL], [ayuda])
    for k in clases:
        b.add_css_class(k)
    return b


class Ventana(Gtk.Window):
    """Ventana de panel: siempre por encima o por debajo de las aplicaciones."""

    def __init__(self, app, nombre, capa=Capa.Layer.TOP, bordes=(), margen=0, reservar=False, teclado=False):
        super().__init__(application=app, decorated=False)
        self.add_css_class("vidra")
        Capa.init_for_window(self)
        Capa.set_namespace(self, nombre)
        Capa.set_layer(self, capa)
        for b in bordes:
            Capa.set_anchor(self, b, True)
            Capa.set_margin(self, b, margen)
        if reservar:
            Capa.auto_exclusive_zone_enable(self)
        Capa.set_keyboard_mode(self, Capa.KeyboardMode.EXCLUSIVE if teclado else Capa.KeyboardMode.NONE)


class Emergente(Ventana):
    """Panel que ocupa toda la pantalla de forma invisible, para cerrarse al pulsar fuera."""

    def __init__(self, app, nombre, contenido, h=Gtk.Align.CENTER, v=Gtk.Align.CENTER, margen=0):
        super().__init__(app, nombre, Capa.Layer.OVERLAY, tuple(Capa.Edge(i) for i in range(4)), teclado=True)
        Capa.set_exclusive_zone(self, -1)
        contenido.set_halign(h)
        contenido.set_valign(v)
        for lado in ("top", "bottom", "start", "end"):
            getattr(contenido, f"set_margin_{lado}")(margen)
        self.contenido = contenido
        fuera = Gtk.Box()
        encima = Gtk.Overlay(child=fuera)
        encima.add_overlay(contenido)
        self.set_child(encima)
        g = Gtk.GestureClick()
        g.connect("pressed", lambda *_: self.cerrar())
        fuera.add_controller(g)
        k = Gtk.EventControllerKey()
        k.connect("key-pressed", lambda _c, t, *_: t == Gdk.KEY_Escape and (self.cerrar() or True))
        self.add_controller(k)

    def cerrar(self):
        self.set_visible(False)

    def alternar(self):
        if self.get_visible():
            self.cerrar()
        else:
            self.al_abrir()
            self.present()

    def al_abrir(self):
        pass


# ---------------------------------------------------------------- piezas

class Fondo(Ventana):
    def __init__(self, app):
        super().__init__(app, "fondo", Capa.Layer.BACKGROUND, tuple(Capa.Edge(i) for i in range(4)))
        Capa.set_exclusive_zone(self, -1)
        self.foto = Gtk.Picture(content_fit=Gtk.ContentFit.COVER)
        self.set_child(self.foto)
        self.ruta = None

    def aplicar(self, conf):
        ruta = conf["comun"]["fondo"]
        if ruta != self.ruta:
            self.ruta = ruta
            self.foto.set_filename(ruta if os.path.exists(ruta) else nucleo.DEFECTO["comun"]["fondo"])


class Barra(Ventana):
    def __init__(self, app):
        super().__init__(app, "vidra-barra", bordes=(Capa.Edge.TOP, Capa.Edge.LEFT, Capa.Edge.RIGHT),
                         margen=8, reservar=True)
        self.app = app
        self.titulo = Gtk.Label(ellipsize=Pango.EllipsizeMode.END, max_width_chars=42)
        self.reloj = Gtk.Label()
        self.reloj.add_css_class("reloj")
        self.temp = Gtk.Label(visible=False)
        self.red = Gtk.Image(icon_name="network-offline-symbolic", pixel_size=16)
        self.volumen = Gtk.Image(icon_name="audio-volume-high-symbolic", pixel_size=16)
        estado = Gtk.Button(child=caja(False, 12, self.temp, self.red, self.volumen,
                                       Gtk.Image(icon_name="system-shutdown-symbolic", pixel_size=16)))
        estado.set_tooltip_text("Ajustes rápidos")
        estado.connect("clicked", lambda *_: app.rapidos.alternar())
        c = Gtk.CenterBox()
        c.add_css_class("panel")
        c.add_css_class("barra")
        c.set_start_widget(caja(False, 4, boton("view-app-grid-symbolic", "Vidra", app.menu.alternar, "Aplicaciones"),
                                self.titulo))
        c.set_center_widget(boton_reloj := Gtk.Button(child=self.reloj))
        boton_reloj.set_tooltip_text("Todas las ventanas")
        boton_reloj.connect("clicked", lambda *_: app.orden("scale/toggle"))
        c.set_end_widget(estado)
        self.set_child(c)
        self.hora()
        self.estado()
        GLib.timeout_add_seconds(1, self.hora)
        GLib.timeout_add_seconds(6, self.estado)

    def hora(self):
        t = time.localtime()
        texto = f"{DIAS[t.tm_wday]} {t.tm_mday} {MESES[t.tm_mon - 1]}   {t.tm_hour}:{t.tm_min:02d}"
        if texto != self.reloj.get_text():
            self.reloj.set_text(texto)
        return True

    def estado(self):
        temperaturas = self.app.conf["comun"]["temperaturas"]
        self.temp.set_visible(temperaturas)

        def leer():
            red = salida("nmcli", "-t", "-f", "TYPE,STATE", "device") or ""
            return red, leer_volumen(), leer_temperaturas() if temperaturas else ""

        def poner(r):
            if not r:
                return
            red, vol, temp = r
            conectadas = [x.split(":")[0] for x in red.splitlines() if x.endswith(":connected")]
            self.red.set_from_icon_name(
                "network-wired-symbolic" if "ethernet" in conectadas else
                "network-wireless-signal-excellent-symbolic" if "wifi" in conectadas else "network-offline-symbolic")
            self.volumen.set_from_icon_name(icono_volumen(vol))
            self.temp.set_text(temp)
        en_hilo(leer, poner)
        return True


def leer_volumen():
    """(porcentaje, silenciado) o None si no hay sonido."""
    m = re.search(r"([\d.]+)(.*MUTED)?", salida("wpctl", "get-volume", "@DEFAULT_AUDIO_SINK@") or "")
    return (round(float(m[1]) * 100), bool(m[2])) if m else None


def icono_volumen(v):
    if not v or v[1] or not v[0]:
        return "audio-volume-muted-symbolic"
    return f"audio-volume-{'low' if v[0] < 34 else 'medium' if v[0] < 67 else 'high'}-symbolic"


def leer_temperaturas():
    partes = []
    base = "/sys/class/hwmon"
    try:
        for h in sorted(os.listdir(base)):
            with open(f"{base}/{h}/name", encoding="ascii") as f:
                if f.read().strip() in ("coretemp", "k10temp"):
                    with open(f"{base}/{h}/temp1_input", encoding="ascii") as t:
                        partes.append(f"CPU {int(t.read()) // 1000}°")
    except (OSError, ValueError):
        pass
    if os.path.exists("/proc/driver/nvidia/version"):
        g = salida("nvidia-smi", "--query-gpu=temperature.gpu", "--format=csv,noheader")
        if g and g.strip().isdigit():
            partes.append(f"GPU {g.strip()}°")
    return "  ".join(partes)


class Borde(Ventana):
    """Tira invisible en el canto de la pantalla: al tocarla con el ratón aparece el dock."""

    def __init__(self, app, al_entrar, al_salir):
        super().__init__(app, "borde-dock")
        Capa.set_exclusive_zone(self, -1)
        # GTK no enseña una ventana vacía: este color es inapreciable, pero cuenta como contenido
        self.set_child(caja(clases=("casi-nada",)))
        m = Gtk.EventControllerMotion()
        m.connect("enter", lambda *_: al_entrar())
        m.connect("leave", lambda *_: al_salir())
        self.add_controller(m)

    def colocar(self, lado):
        contrario = {Capa.Edge.BOTTOM: Capa.Edge.TOP, Capa.Edge.LEFT: Capa.Edge.RIGHT, Capa.Edge.RIGHT: Capa.Edge.LEFT}[lado]
        for i in range(4):
            Capa.set_anchor(self, Capa.Edge(i), Capa.Edge(i) != contrario)
        fino = (-1, 2) if lado == Capa.Edge.BOTTOM else (2, -1)
        self.get_child().set_size_request(*fino)
        self.set_default_size(*fino)


class Dock(Ventana):
    MARGEN = 8   # separación con el canto de la pantalla

    def __init__(self, app):
        super().__init__(app, "vidra-dock")
        self.app = app
        self.panel = caja(clases=("panel", "dock"), sep=2)
        # Sin este punto, al esconderse del todo GTK dejaría puesto el último cuadro de la animación
        punto = caja(clases=("casi-nada",), halign=Gtk.Align.START, valign=Gtk.Align.START, can_target=False)
        punto.set_size_request(1, 1)
        encima = Gtk.Overlay(child=self.panel)
        encima.add_overlay(punto)
        self.set_child(encima)
        self.botones = {}
        self.abriendo = {}      # icono -> temporizador que lo para si la aplicación no llega a abrirse
        self.firma = None
        self.lado = None
        self.oculto = False
        self.dentro = {"dock": False, "borde": False}
        self.menus = 0
        self.espera = 0
        self.borde = Borde(app, lambda: self.raton("borde", True), lambda: self.raton("borde", False))
        m = Gtk.EventControllerMotion()
        m.connect("enter", lambda *_: self.raton("dock", True))
        m.connect("leave", lambda *_: self.raton("dock", False))
        self.add_controller(m)
        self.connect("realize", lambda *_: self.get_surface().connect("layout", lambda *_: GLib.idle_add(self.zona)))

    def aplicar(self, conf):
        lado = {"abajo": Capa.Edge.BOTTOM, "izquierda": Capa.Edge.LEFT, "derecha": Capa.Edge.RIGHT}[conf["comun"]["dock"]]
        self.lado = conf["comun"]["dock"]
        for i in range(4):
            Capa.set_anchor(self, Capa.Edge(i), Capa.Edge(i) == lado)
        self.panel.set_orientation(Gtk.Orientation.HORIZONTAL if lado == Capa.Edge.BOTTOM else Gtk.Orientation.VERTICAL)
        # Hueco invisible hacia dentro, para que los iconos puedan saltar sin cortarse
        aire = round(conf["comun"]["tam_iconos"] * .6)
        for nombre, valor in (("bottom", self.MARGEN if self.lado == "abajo" else 0), ("top", aire if self.lado == "abajo" else 0),
                              ("start", {"izquierda": self.MARGEN, "derecha": aire}.get(self.lado, 0)),
                              ("end", {"derecha": self.MARGEN, "izquierda": aire}.get(self.lado, 0))):
            getattr(self.panel, f"set_margin_{nombre}")(valor)
        self.firma = None
        self.actualizar()
        self.borde.colocar(lado)
        self.borde.set_visible(conf["comun"]["dock_auto"])
        if conf["comun"]["dock_auto"]:
            Capa.set_exclusive_zone(self, 0)
            # Se enseña un momento, así se ve el cambio al ajustarlo
            self.asomar(2200)
        else:
            alto = self.panel.measure(Gtk.Orientation.VERTICAL if self.lado == "abajo" else Gtk.Orientation.HORIZONTAL, -1)[1]
            Capa.set_exclusive_zone(self, max(1, alto - aire))
            self.mostrar()

    # --- ocultar y mostrar
    def raton(self, donde, dentro):
        self.dentro[donde] = dentro
        if dentro:
            self.mostrar()
        else:
            self.esconder_en(380)

    def mostrar(self):
        self.parar_espera()
        self.oculto = False
        self.panel.remove_css_class("oculto")
        self.zona()

    def esconder_en(self, ms):
        self.parar_espera()
        if self.app.conf["comun"]["dock_auto"]:
            self.espera = GLib.timeout_add(ms, self.esconder)

    def parar_espera(self):
        if self.espera:
            GLib.source_remove(self.espera)
            self.espera = 0

    def esconder(self):
        self.espera = 0
        if self.app.conf["comun"]["dock_auto"] and not (any(self.dentro.values()) or self.menus or self.abriendo):
            self.oculto = True
            self.panel.add_css_class("oculto")
            self.zona()
        return False

    def asomar(self, ms):
        """Lo enseña un rato aunque el ratón no esté encima."""
        self.mostrar()
        self.esconder_en(ms)

    def zona(self):
        """Solo el panel recibe el ratón: el hueco de los saltos, y el dock escondido, dejan pasar los clics."""
        s = self.get_surface()
        w, h = self.get_width(), self.get_height()
        if not s or not w:
            return False
        if self.oculto:
            z = cairo.Region()
        else:
            aire = self.panel.get_margin_top() if self.lado == "abajo" else 0
            x = self.panel.get_margin_start() if self.lado == "derecha" else 0
            ancho = w - x - (self.panel.get_margin_end() if self.lado == "izquierda" else 0)
            z = cairo.Region(cairo.RectangleInt(x, aire, max(1, ancho), max(1, h - aire)))
        s.set_input_region(z)
        return False

    # --- iconos
    def anunciar(self, ident):
        """Anima el icono hasta que se abra la ventana, o ocho segundos como mucho."""
        if ident not in self.botones:
            return
        self.llegada(ident)
        self.botones[ident][2].add_css_class("abriendo")
        self.abriendo[ident] = GLib.timeout_add(8000, lambda: self.llegada(ident, True))
        self.mostrar()

    def llegada(self, ident, caducado=False):
        temporizador = self.abriendo.pop(ident, 0)
        if temporizador:
            if not caducado:
                GLib.source_remove(temporizador)
            if ident in self.botones:
                self.botones[ident][2].remove_css_class("abriendo")
            self.esconder_en(450)
        return False

    def toque(self, ident):
        icono = self.botones[ident][2]
        icono.remove_css_class("toque")
        GLib.idle_add(lambda: icono.add_css_class("toque"))
        GLib.timeout_add(1600, lambda: icono.remove_css_class("toque"))

    def abierta(self):
        """Se acaba de abrir una ventana: el dock se aparta aunque el ratón siga encima."""
        self.dentro = {"dock": False, "borde": False}
        self.esconder_en(450)

    def actualizar(self):
        conf = self.app.conf["comun"]
        grupos = {}
        for v in self.app.ventanas:
            grupos.setdefault(self.app.id_de(v["app-id"]), []).append(v)
        orden = [i for i in conf["fijadas"] if i in self.app.catalogo] + \
            [i for i in grupos if i not in conf["fijadas"]]
        firma = (tuple(orden), conf["tam_iconos"], self.lado)
        if firma != self.firma:
            self.firma = firma
            while (h := self.panel.get_first_child()):
                self.panel.remove(h)
            self.botones = {}
            for i in orden:
                self.panel.append(self.crear(i, conf["tam_iconos"]))
                if i in self.abriendo:
                    self.botones[i][2].add_css_class("abriendo")
            # Al quitar iconos, la ventana no encoge sola
            self.set_default_size(-1, -1)
        for i, (_b, punto, _icono) in self.botones.items():
            vs = grupos.get(i, [])
            (punto.add_css_class if vs else punto.remove_css_class)("abierta")
            (punto.add_css_class if any(v["activated"] for v in vs) else punto.remove_css_class)("foco")
        GLib.timeout_add(120, self.destinos)

    def crear(self, ident, tam):
        info = self.app.catalogo.get(ident)
        img = Gtk.Image(pixel_size=tam)
        img.add_css_class("icono")
        if info and info.get_icon():
            img.set_from_gicon(info.get_icon())
        else:
            img.set_from_icon_name("application-x-executable")
        nombre = info.get_display_name() if info else ident
        punto = Gtk.Box(halign=Gtk.Align.CENTER)
        punto.add_css_class("punto")
        b = Gtk.Button(child=caja(True, 3, img, punto, clases=("cascada",)), tooltip_text=nombre)
        b.update_property([Gtk.AccessibleProperty.LABEL], [nombre])
        b.connect("clicked", lambda *_: self.pulsar(ident))
        g = Gtk.GestureClick(button=3)
        g.connect("pressed", lambda *_: self.opciones(b, ident))
        b.add_controller(g)
        medio = Gtk.GestureClick(button=2)
        medio.connect("pressed", lambda *_: self.app.abrir(ident))
        b.add_controller(medio)
        self.botones[ident] = (b, punto, img)
        return b

    def del_grupo(self, ident):
        return [v for v in self.app.ventanas if self.app.id_de(v["app-id"]) == ident]

    def pulsar(self, ident):
        vs = self.del_grupo(ident)
        if not vs:
            self.app.abrir(ident)
            return
        self.toque(ident)
        activa = next((v for v in vs if v["activated"] and not v["minimized"]), None)
        if activa and len(vs) == 1:
            self.app.orden("wm-actions/set-minimized", view_id=activa["id"], state=True)
        else:
            vs.sort(key=lambda v: v.get("last-focus-timestamp", 0))
            v = vs[0] if activa else vs[-1]
            self.app.enfocar(v)

    def opciones(self, b, ident):
        fijadas = self.app.conf["comun"]["fijadas"]
        pop = Gtk.Popover(has_arrow=False)
        pop.set_parent(b)

        def hacer(f):
            pop.popdown()
            f()

        def fijar():
            conf = nucleo.cargar()
            lista = conf["comun"]["fijadas"]
            (lista.remove if ident in lista else lista.append)(ident)
            nucleo.guardar(conf)
        filas = [("Nueva ventana", lambda: self.app.abrir(ident)),
                 ("Quitar del dock" if ident in fijadas else "Fijar en el dock", fijar)]
        if self.del_grupo(ident):
            filas.append(("Cerrar", lambda: [self.app.orden("window-rules/close-view", id=v["id"])
                                             for v in self.del_grupo(ident)]))
        c = caja(True, 2)
        for texto, f in filas:
            x = Gtk.Button(label=texto, has_frame=False)
            x.connect("clicked", lambda _b, f=f: hacer(f))
            c.append(x)
        pop.set_child(c)

        def cerrado(p):
            self.menus = 0
            GLib.idle_add(p.unparent)
            self.esconder_en(380)
        pop.connect("closed", cerrado)
        self.menus = 1
        pop.popup()

    def destinos(self):
        """Dice a Wayfire dónde está el icono de cada ventana, para que el genio apunte bien."""
        propia = next((v for v in self.app.paneles if v.get("app-id") == "vidra-dock"), None)
        if propia:
            # Se cuenta desde el sitio del panel a la vista, aunque ahora esté escondido o moviéndose
            g, pw, ph = propia["geometry"], self.panel.get_width(), self.panel.get_height()
            px = {"abajo": g["x"] + (g["width"] - pw) / 2, "izquierda": g["x"] + self.MARGEN,
                  "derecha": g["x"] + g["width"] - self.MARGEN - pw}[self.lado]
            py = g["y"] + (g["height"] - self.MARGEN - ph if self.lado == "abajo" else (g["height"] - ph) / 2)
            for ident, (b, _punto, _icono) in self.botones.items():
                ok, r = b.compute_bounds(self.panel)
                if ok:
                    for v in self.del_grupo(ident):
                        self.app.orden("vidra/destino", id=v["id"], x=round(px + r.get_x()),
                                       y=round(py + r.get_y()), width=round(r.get_width()),
                                       height=round(r.get_height()))
        return False


class Menu(Emergente):
    def __init__(self, app):
        self.app = app
        self.busca = Gtk.Entry(placeholder_text="Buscar aplicaciones", hexpand=True)
        self.rejilla = Gtk.FlowBox(max_children_per_line=6, min_children_per_line=6, homogeneous=True,
                                   selection_mode=Gtk.SelectionMode.NONE, row_spacing=4, column_spacing=4,
                                   valign=Gtk.Align.START)
        rollo = Gtk.ScrolledWindow(child=self.rejilla, hscrollbar_policy=Gtk.PolicyType.NEVER, vexpand=True)
        panel = caja(True, 14, self.busca, rollo, clases=("panel", "grande"))
        panel.set_size_request(840, 580)
        super().__init__(app, "vidra-menu", panel)
        self.busca.connect("changed", lambda *_: self.filtrar())
        self.busca.connect("activate", lambda *_: self.primera())
        self.rejilla.set_filter_func(lambda f: self.texto in f.busqueda)
        self.texto = ""

    def rellenar(self):
        while (h := self.rejilla.get_first_child()):
            self.rejilla.remove(h)
        for ident, info in sorted(self.app.catalogo.items(), key=lambda p: p[1].get_display_name().lower()):
            if not info.should_show():
                continue
            img = Gtk.Image(pixel_size=52)
            if info.get_icon():
                img.set_from_gicon(info.get_icon())
            else:
                img.set_from_icon_name("application-x-executable")
            nombre = info.get_display_name()
            b = Gtk.Button(child=caja(True, 7, img, Gtk.Label(
                label=nombre, wrap=True, lines=2, justify=Gtk.Justification.CENTER, max_width_chars=13,
                ellipsize=Pango.EllipsizeMode.END)))
            b.connect("clicked", lambda _b, i=ident: self.elegir(i))
            hijo = Gtk.FlowBoxChild(child=b, focusable=False)
            hijo.ident = ident
            hijo.busqueda = " ".join([nombre, info.get_description() or "", ident]).lower()
            self.rejilla.append(hijo)

    def filtrar(self):
        self.texto = self.busca.get_text().strip().lower()
        self.rejilla.invalidate_filter()

    def primera(self):
        h = self.rejilla.get_first_child()
        while h:
            if self.texto in h.busqueda:
                self.elegir(h.ident)
                return
            h = h.get_next_sibling()

    def elegir(self, ident):
        self.cerrar()
        self.app.abrir(ident)

    def al_abrir(self):
        self.busca.set_text("")
        self.busca.grab_focus()


class Rapidos(Emergente):
    def __init__(self, app):
        self.app = app
        self.estilos = {}
        fila = caja(False, 6, homogeneous=True)
        for k, nombre in nucleo.ESTILOS.items():
            b = Gtk.Button(label=nombre)
            b.add_css_class("ficha")
            b.connect("clicked", lambda _b, k=k: app.cambiar(lambda c: c.update(estilo=k)))
            self.estilos[k] = b
            fila.append(b)
        self.vol = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 0, 100, 2)
        self.vol.set_hexpand(True)
        self.vol.update_property([Gtk.AccessibleProperty.LABEL], ["Volumen"])
        self.poniendo = False
        self.vol.connect("value-changed", self.al_mover)
        self.wifi = boton("network-wireless-signal-excellent-symbolic", "Wifi", self.alternar_wifi, clases=("ficha",))
        self.bt = boton("bluetooth-active-symbolic", "Bluetooth", self.alternar_bt, clases=("ficha",))
        self.claro = boton("weather-clear-symbolic", "Modo claro", lambda: app.cambiar(
            lambda c: c["comun"].update(claro=not c["comun"]["claro"])), clases=("ficha",))
        self.temp = boton("power-profile-performance-symbolic", "Temperaturas", lambda: app.cambiar(
            lambda c: c["comun"].update(temperaturas=not c["comun"]["temperaturas"])), clases=("ficha",))
        self.redes = caja(True, 2)
        rejilla = Gtk.Grid(column_spacing=6, row_spacing=6, column_homogeneous=True)
        for i, b in enumerate((self.wifi, self.bt, self.claro, self.temp)):
            rejilla.attach(b, i % 2, i // 2, 1, 1)

        def hacer(*orden):
            return lambda: (self.cerrar(), lanzar(*orden))
        pie = caja(False, 6, homogeneous=True)
        for icono, ayuda, orden in (
                ("emblem-system-symbolic", "Ajustes de Vidra", ("vidra-ajustes",)),
                ("system-log-out-symbolic", "Cerrar sesión", ("vidra-shell", "salir")),
                ("system-reboot-symbolic", "Reiniciar", ("systemctl", "reboot")),
                ("system-shutdown-symbolic", "Apagar", ("systemctl", "poweroff"))):
            b = boton(icono, None, hacer(*orden), ayuda, ("ficha",))
            b.get_child().set_halign(Gtk.Align.CENTER)
            pie.append(b)
        juego = boton("input-gaming-symbolic", "Modo juego", hacer("vidra-modo", "juego"), clases=("ficha", "activo"), tam=22)
        juego.get_child().set_halign(Gtk.Align.CENTER)
        panel = caja(True, 14, juego, fila, caja(False, 8, Gtk.Image(icon_name="audio-volume-high-symbolic"), self.vol),
                     rejilla, self.redes, pie, clases=("panel", "grande"))
        panel.set_size_request(380, -1)
        super().__init__(app, "vidra-rapidos", panel, Gtk.Align.END, Gtk.Align.START, 8)
        panel.set_margin_top(58)

    def aplicar(self, conf):
        for k, b in self.estilos.items():
            (b.add_css_class if k == conf["estilo"] else b.remove_css_class)("activo")
        for b, si in ((self.claro, conf["comun"]["claro"]), (self.temp, conf["comun"]["temperaturas"])):
            (b.add_css_class if si else b.remove_css_class)("activo")

    def al_abrir(self):
        def leer():
            return (leer_volumen(), (salida("nmcli", "radio", "wifi") or "").strip() == "enabled",
                    "Powered: yes" in (salida("bluetoothctl", "show") or ""),
                    salida("nmcli", "-t", "-f", "IN-USE,SIGNAL,SECURITY,SSID", "device", "wifi", "list"))

        def poner(r):
            if not r:
                return
            vol, wifi, bt, redes = r
            self.poniendo = True
            self.vol.set_value(vol[0] if vol else 0)
            self.vol.set_sensitive(bool(vol))
            self.poniendo = False
            (self.wifi.add_css_class if wifi else self.wifi.remove_css_class)("activo")
            (self.bt.add_css_class if bt else self.bt.remove_css_class)("activo")
            self.listar(redes if wifi else "")
        en_hilo(leer, poner)

    def listar(self, texto):
        while (h := self.redes.get_first_child()):
            self.redes.remove(h)
        vistas = set()
        for linea in (texto or "").splitlines():
            # nmcli separa con «:» y escapa los del nombre con «\:»
            p = re.split(r"(?<!\\):", linea, maxsplit=3)
            if len(p) < 4 or not p[3] or p[3] in vistas or len(vistas) >= 6:
                continue
            vistas.add(p[3])
            nombre = p[3].replace("\\:", ":").replace("\\\\", "\\")
            b = boton("object-select-symbolic" if p[0] == "*" else
                      "network-wireless-encrypted-symbolic" if p[2] else "network-wireless-symbolic",
                      nombre, lambda n=nombre, s=bool(p[2]): self.conectar(n, s))
            self.redes.append(b)

    def conectar(self, nombre, segura):
        guardadas = (salida("nmcli", "-t", "-f", "NAME", "connection") or "").splitlines()
        if segura and nombre not in guardadas:
            while (h := self.redes.get_first_child()):
                self.redes.remove(h)
            clave = Gtk.PasswordEntry(placeholder_text=f"Contraseña de {nombre}", show_peek_icon=True)
            clave.connect("activate", lambda e: self.unir(nombre, e.get_text()))
            self.redes.append(clave)
            clave.grab_focus()
        else:
            self.unir(nombre, None)

    def unir(self, nombre, clave):
        self.cerrar()

        def tarea():
            if clave is None:
                return salida("nmcli", "device", "wifi", "connect", nombre)
            # La clave va por la entrada estándar: así no se ve en la lista de procesos
            return salida("nmcli", "--ask", "device", "wifi", "connect", nombre, entrada=clave + "\n")
        en_hilo(tarea, lambda r: self.app.avisos.poner(
            "Wifi", f"Conectado a {nombre}" if r else f"No se pudo conectar a {nombre}", "network-wireless-symbolic"))

    def al_mover(self, s):
        if not self.poniendo:
            lanzar("wpctl", "set-volume", "@DEFAULT_AUDIO_SINK@", f"{round(s.get_value())}%")

    def alternar_wifi(self):
        si = not self.wifi.has_css_class("activo")
        en_hilo(lambda: salida("nmcli", "radio", "wifi", "on" if si else "off"), lambda _r: self.al_abrir())

    def alternar_bt(self):
        si = not self.bt.has_css_class("activo")
        en_hilo(lambda: salida("bluetoothctl", "power", "on" if si else "off"), lambda _r: self.al_abrir())


AVISOS_XML = """<node><interface name="org.freedesktop.Notifications">
<method name="GetCapabilities"><arg type="as" direction="out"/></method>
<method name="Notify"><arg type="s" direction="in"/><arg type="u" direction="in"/><arg type="s" direction="in"/>
<arg type="s" direction="in"/><arg type="s" direction="in"/><arg type="as" direction="in"/><arg type="a{sv}" direction="in"/>
<arg type="i" direction="in"/><arg type="u" direction="out"/></method>
<method name="CloseNotification"><arg type="u" direction="in"/></method>
<method name="GetServerInformation"><arg type="s" direction="out"/><arg type="s" direction="out"/>
<arg type="s" direction="out"/><arg type="s" direction="out"/></method>
<signal name="NotificationClosed"><arg type="u"/><arg type="u"/></signal>
<signal name="ActionInvoked"><arg type="u"/><arg type="s"/></signal></interface></node>"""


class Avisos(Ventana):
    def __init__(self, app):
        super().__init__(app, "vidra-avisos", Capa.Layer.OVERLAY, (Capa.Edge.TOP, Capa.Edge.RIGHT), 8)
        self.lista = caja(True)
        self.set_child(self.lista)
        self.puestos = {}
        self.ultimo = 0
        self.bus = None
        Gio.bus_own_name(Gio.BusType.SESSION, "org.freedesktop.Notifications", Gio.BusNameOwnerFlags.NONE,
                         self.al_bus, None, lambda *_: print("Otro programa ya muestra las notificaciones", flush=True))

    def al_bus(self, bus, _nombre):
        self.bus = bus
        nodo = Gio.DBusNodeInfo.new_for_xml(AVISOS_XML)
        bus.register_object("/org/freedesktop/Notifications", nodo.interfaces[0], self.metodo, None, None)

    def metodo(self, _bus, _quien, _obj, _if, metodo, args, inv):
        if metodo == "GetCapabilities":
            inv.return_value(GLib.Variant("(as)", (["body", "actions", "icon-static"],)))
        elif metodo == "GetServerInformation":
            inv.return_value(GLib.Variant("(ssss)", ("Vidra", "Vidra", "0.2", "1.2")))
        elif metodo == "CloseNotification":
            self.quitar(args.unpack()[0], 3)
            inv.return_value(None)
        else:
            _app, sustituye, icono, titulo, cuerpo, acciones, _pistas, ms = args.unpack()
            inv.return_value(GLib.Variant("(u)", (self.poner(titulo, cuerpo, icono, acciones, ms, sustituye),)))

    def poner(self, titulo, cuerpo="", icono="", acciones=(), ms=-1, sustituye=0):
        if sustituye in self.puestos:
            n = sustituye
            self.quitar(n, None)
        else:
            self.ultimo += 1
            n = self.ultimo
        while len(self.puestos) >= 4:
            self.quitar(next(iter(self.puestos)), 1)
        img = Gtk.Image(pixel_size=34, valign=Gtk.Align.START)
        icono = icono.removeprefix("file://")
        if icono.startswith("/"):
            img.set_from_file(icono)
        else:
            img.set_from_icon_name(icono or "dialog-information-symbolic")
        limpio = re.sub(r"<[^>]*>", "", cuerpo)
        textos = caja(True, 3, Gtk.Label(label=titulo, xalign=0, wrap=True, max_width_chars=36))
        textos.get_first_child().add_css_class("reloj")
        if limpio:
            textos.append(Gtk.Label(label=limpio, xalign=0, wrap=True, max_width_chars=36, lines=5,
                                    ellipsize=Pango.EllipsizeMode.END))
        pares = [(acciones[i], acciones[i + 1]) for i in range(0, len(acciones) - 1, 2)]
        botones = caja(False, 6)
        for clave, texto in pares:
            if clave != "default":
                b = Gtk.Button(label=texto)
                b.add_css_class("ficha")
                b.connect("clicked", lambda _b, k=clave: self.accion(n, k))
                botones.append(b)
        if botones.get_first_child():
            textos.append(botones)
        c = caja(False, 12, img, textos, clases=("panel", "aviso"))
        c.set_size_request(340, -1)
        g = Gtk.GestureClick()
        g.connect("released", lambda *_: self.accion(n, "default") if any(k == "default" for k, _ in pares)
                  else self.quitar(n, 2))
        c.add_controller(g)
        self.puestos[n] = c
        self.lista.append(c)
        self.present()
        if ms != 0:
            GLib.timeout_add(ms if ms > 0 else 5500, lambda: self.puestos.get(n) is c and self.quitar(n, 1))
        return n

    def accion(self, n, clave):
        if self.bus:
            self.bus.emit_signal(None, "/org/freedesktop/Notifications", "org.freedesktop.Notifications",
                                 "ActionInvoked", GLib.Variant("(us)", (n, clave)))
        self.quitar(n, 2)

    def quitar(self, n, motivo):
        c = self.puestos.pop(n, None)
        if c:
            self.lista.remove(c)
            self.set_default_size(-1, -1)
            if self.bus and motivo:
                self.bus.emit_signal(None, "/org/freedesktop/Notifications", "org.freedesktop.Notifications",
                                     "NotificationClosed", GLib.Variant("(uu)", (n, motivo)))
        if not self.puestos:
            self.set_visible(False)
        return False


# ---------------------------------------------------------------- programa

class Shell(Gtk.Application):
    def __init__(self):
        super().__init__(application_id="es.vidra.Shell", flags=Gio.ApplicationFlags.HANDLES_COMMAND_LINE)
        self.conf = nucleo.cargar()
        self.catalogo, self.ventanas, self.paneles = {}, [], []
        self.listo = False
        self.vistas, self.minimizadas = set(), set()
        self.wf = None
        self.cerrojo = threading.Lock()

    def do_startup(self):
        Gtk.Application.do_startup(self)
        self.hold()
        self.estilo = Gtk.CssProvider()
        Gtk.StyleContext.add_provider_for_display(Gdk.Display.get_default(), self.estilo,
                                                  Gtk.STYLE_PROVIDER_PRIORITY_USER)
        try:
            self.wf = nucleo.Wayfire()
        except (OSError, KeyError) as e:
            print("Sin conexión con Wayfire:", e, flush=True)
        self.vigia_apps = Gio.AppInfoMonitor.get()
        self.vigia_apps.connect("changed", lambda *_: self.leer_apps())
        self.fondo = Fondo(self)
        self.avisos = Avisos(self)
        self.menu = Menu(self)
        self.rapidos = Rapidos(self)
        self.barra = Barra(self)
        self.dock = Dock(self)
        self.leer_apps()
        self.aplicar()
        for v in (self.fondo, self.barra, self.dock):
            v.present()
        os.makedirs(nucleo.dir_conf(), exist_ok=True)
        self.vigia = Gio.File.new_for_path(nucleo.ruta_conf()).monitor_file(Gio.FileMonitorFlags.WATCH_MOVES, None)
        self.vigia.connect("changed", lambda *_: self.recargar())
        self.pendiente = 0
        if self.wf:
            threading.Thread(target=self.escuchar, daemon=True).start()
        self.refrescar()
        # La posición definitiva del dock se conoce cuando Wayfire ya lo ha colocado
        GLib.timeout_add(900, lambda: self.refrescar() and False)
        self.listo = True

    def do_command_line(self, linea):
        args = linea.get_arguments()[1:]
        if args:
            self.accion(args[0])
        return 0

    def accion(self, que):
        if que == "menu":
            self.rapidos.cerrar()
            self.menu.alternar()
        elif que == "rapidos":
            self.menu.cerrar()
            self.rapidos.alternar()
        elif que in ("subir", "bajar", "silencio"):
            def tarea():
                if que == "silencio":
                    salida("wpctl", "set-mute", "@DEFAULT_AUDIO_SINK@", "toggle")
                else:
                    salida("wpctl", "set-volume", "-l", "1", "@DEFAULT_AUDIO_SINK@", "5%+" if que == "subir" else "5%-")
                return leer_volumen()
            en_hilo(tarea, lambda v: v and setattr(self, "aviso_vol", self.avisos.poner(
                "Volumen", "Silenciado" if v[1] else f"{v[0]} %", icono_volumen(v), ms=1500,
                sustituye=getattr(self, "aviso_vol", 0))))
        elif que == "captura":
            fotos = GLib.get_user_special_dir(GLib.UserDirectory.DIRECTORY_PICTURES) or os.path.expanduser("~")
            ruta = os.path.join(fotos, time.strftime("Captura %Y-%m-%d %H-%M-%S.png"))
            en_hilo(lambda: salida("grim", ruta), lambda r: self.avisos.poner(
                "Captura guardada" if r is not None else "No se pudo hacer la captura", os.path.basename(ruta),
                ruta if r is not None else ""))
        elif que == "salir":
            subprocess.Popen(["loginctl", "terminate-session", os.environ.get("XDG_SESSION_ID", "")])
        elif que == "probar":
            lanzar("vidra-ajustes", "--prueba")

    # --- configuración
    def recargar(self):
        """Agrupa los avisos seguidos: guardar un archivo genera varios."""
        if self.pendiente:
            GLib.source_remove(self.pendiente)

        def ya():
            self.pendiente = 0
            self.conf = nucleo.cargar()
            self.aplicar()
            return False
        self.pendiente = GLib.timeout_add(60, ya)

    def cambiar(self, f):
        conf = nucleo.cargar()
        f(conf)
        nucleo.guardar(conf)

    def aplicar(self):
        self.estilo.load_from_string(nucleo.css(self.conf))
        nucleo.aplicar_wayfire(self.conf)
        aj = Gio.Settings.new("org.gnome.desktop.interface")
        aj.set_string("color-scheme", "prefer-light" if self.conf["comun"]["claro"] else "prefer-dark")
        self.fondo.aplicar(self.conf)
        self.rapidos.aplicar(self.conf)
        self.barra.estado()
        self.dock.aplicar(self.conf)

    # --- aplicaciones
    def leer_apps(self):
        self.catalogo = {a.get_id().removesuffix(".desktop"): a for a in Gio.AppInfo.get_all() if a.get_id()}
        self.clases = {}
        for ident, a in self.catalogo.items():
            clase = a.get_startup_wm_class() if hasattr(a, "get_startup_wm_class") else None
            if clase:
                self.clases[clase.lower()] = ident
            self.clases.setdefault(ident.lower(), ident)
            self.clases.setdefault(ident.lower().split(".")[-1], ident)
        # La ventana de prueba de las animaciones usa el icono de los ajustes
        self.clases["es.vidra.prueba"] = "vidra-ajustes"
        self.menu.rellenar()
        if self.listo:
            self.dock.firma = None
            self.dock.actualizar()

    def id_de(self, app_id):
        return self.clases.get((app_id or "").lower(), app_id)

    def abrir(self, ident):
        info = self.catalogo.get(ident)
        if info:
            self.dock.anunciar(ident)
            try:
                info.launch([], Gdk.Display.get_default().get_app_launch_context())
            except GLib.Error as e:
                self.dock.llegada(ident)
                self.avisos.poner("No se pudo abrir", f"{info.get_display_name()}: {e.message}", "dialog-error-symbolic")

    # --- Wayfire
    def orden(self, metodo, **datos):
        if not self.wf:
            return None
        try:
            with self.cerrojo:
                r = self.wf.pedir(metodo, **datos)
            if isinstance(r, dict) and r.get("error"):
                print(metodo, datos, r["error"], flush=True)
            return r
        except (OSError, ValueError) as e:
            print("Wayfire:", e, flush=True)
            return None

    def enfocar(self, v):
        if v["minimized"]:
            self.orden("wm-actions/set-minimized", view_id=v["id"], state=False)
        self.orden("window-rules/focus-view", id=v["id"])

    def refrescar(self):
        r = self.orden("window-rules/list-views")
        if isinstance(r, list):
            self.ventanas = [v for v in r if v.get("role") == "toplevel" and v.get("mapped") and v.get("parent", -1) == -1]
            self.paneles = [v for v in r if v.get("role") != "toplevel"]
            activa = next((v for v in self.ventanas if v["activated"] and not v["minimized"]), None)
            self.barra.titulo.set_text(activa["title"] if activa else "")
            nuevas = [v for v in self.ventanas if v["id"] not in self.vistas]
            minimizadas = {v["id"] for v in self.ventanas if v["minimized"]}
            self.dock.actualizar()
            if nuevas:
                for v in nuevas:
                    self.dock.llegada(self.id_de(v["app-id"]))
                self.dock.abierta()
            elif minimizadas != self.minimizadas:
                # Al minimizar o restaurar se asoma, para que se vea a dónde va la ventana
                self.dock.asomar(1100)
            self.vistas = {v["id"] for v in self.ventanas}
            self.minimizadas = minimizadas
        return True

    def escuchar(self):
        try:
            wf = nucleo.Wayfire()
            wf.pedir("window-rules/events/watch", events=[
                "view-mapped", "view-unmapped", "view-focused", "view-minimized", "view-title-changed",
                "view-app-id-changed", "output-added"])
            while True:
                wf.recibir()
                GLib.idle_add(self.pedir_refresco)
        except (OSError, ValueError) as e:
            print("Eventos:", e, flush=True)

    def pedir_refresco(self):
        if not getattr(self, "refresco", 0):
            def ya():
                self.refresco = 0
                self.refrescar()
                return False
            self.refresco = GLib.timeout_add(40, ya)
        return False


if __name__ == "__main__":
    sys.exit(Shell().run(sys.argv))
