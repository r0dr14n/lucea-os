"""Lo que comparten las aplicaciones Fondos e Iconos: ventana a juego con el estilo, configuración al día y trabajo aparte."""
import os
import threading
from concurrent.futures import ThreadPoolExecutor

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gdk, Gio, GLib, Gtk  # noqa: E402

import nucleo  # noqa: E402

HOJA = """
.ficha-lucea { padding: 0; border-radius: 16px; }
.ficha-lucea.puesta { outline: 3px solid var(--accent-bg-color); outline-offset: 2px; }
.ficha-lucea .marca-puesta { background: var(--accent-bg-color); color: var(--accent-fg-color); border-radius: 99px; padding: 5px; margin: 8px; }
.ficha-lucea .pie { padding: 9px 14px; }
"""
_mini = ThreadPoolExecutor(2)


def color_acento(hoja, conf, mas=""):
    """El color de los interruptores y selecciones de una ventana, a juego con el estilo."""
    p = nucleo.paleta(conf)
    c = p.get("marca", p["acento"])
    sobre = max(((255, 255, 255), (12, 14, 18)), key=lambda x: nucleo.contraste(x, c))
    hoja.load_from_string(f":root {{ --accent-bg-color: {nucleo.rgba(c, 1)}; --accent-fg-color: {nucleo.rgba(sobre, 1)};"
                          f" --accent-color: {nucleo.rgba(c, 1)}; }}" + mas)


def aparte(tarea, luego):
    """Hace la tarea sin parar la ventana y entrega luego(resultado, error)."""
    def hacer():
        try:
            r = (tarea(), None)
        except Exception as e:  # pylint: disable=broad-except
            r = (None, e)
        GLib.idle_add(lambda: luego(*r) and False)
    threading.Thread(target=hacer, daemon=True).start()


def miniatura(foto, ruta, ancho=560, alto=320):
    """Pone en un Gtk.Picture la imagen en pequeño, para no tener las grandes enteras en memoria."""
    def leer():
        from PIL import Image
        with Image.open(ruta) as img:
            img.draft("RGB", (ancho * 2, alto * 2))
            img.thumbnail((ancho * 2, alto * 2))
            img = img.convert("RGBA")
        return img.tobytes(), img.size

    def hecho(f):
        def poner():
            try:
                datos, (w, h) = f.result()
                foto.set_paintable(Gdk.MemoryTexture.new(w, h, Gdk.MemoryFormat.R8G8B8A8, GLib.Bytes.new(datos), w * 4))
            except Exception:  # pylint: disable=broad-except
                foto.set_filename(ruta)     # lo que Pillow no entiende, como SVG
            return False
        GLib.idle_add(poner)
    _mini.submit(leer).add_done_callback(hecho)


def ficha(contenido, nombre, pulsar, puesta=False, pie=None):
    """Tarjeta que se elige con un clic. La que está en uso lleva un borde y una marca."""
    encima = Gtk.Overlay(child=contenido, overflow=Gtk.Overflow.HIDDEN)
    marca = Gtk.Image(icon_name="object-select-symbolic", halign=Gtk.Align.END, valign=Gtk.Align.START, visible=puesta)
    marca.add_css_class("marca-puesta")
    encima.add_overlay(marca)
    c = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
    c.append(encima)
    c.append(pie or Gtk.Label(label=nombre, ellipsize=3, xalign=0, css_classes=["pie"]))
    b = Gtk.Button(child=c, overflow=Gtk.Overflow.HIDDEN, valign=Gtk.Align.START, css_classes=["card", "ficha-lucea"])
    b.update_property([Gtk.AccessibleProperty.LABEL], [nombre + (", en uso" if puesta else "")])
    if puesta:
        b.add_css_class("puesta")
    b.connect("clicked", lambda *_: pulsar())
    return b


def rejilla(ancho_max=3):
    return Gtk.FlowBox(selection_mode=Gtk.SelectionMode.NONE, homogeneous=True, row_spacing=16, column_spacing=16,
                       min_children_per_line=1, max_children_per_line=ancho_max, margin_top=4)


def meter(rej, b):
    rej.append(Gtk.FlowBoxChild(child=b, focusable=False))


def a_la_papelera(ruta):
    Gio.File.new_for_path(ruta).trash(None)


class Ventana(Adw.ApplicationWindow):
    """Lee la configuración al abrirse y cada vez que otra ventana la cambia. Escribe solo lo que toca, sobre lo último guardado."""

    def __init__(self, app, titulo, ancho=900, alto=680):
        super().__init__(application=app, title=titulo, default_width=ancho, default_height=alto)
        self.conf = nucleo.cargar()
        self.hoja = Gtk.CssProvider()
        Gtk.StyleContext.add_provider_for_display(Gdk.Display.get_default(), self.hoja, Gtk.STYLE_PROVIDER_PRIORITY_USER)
        color_acento(self.hoja, self.conf, HOJA)
        self.avisos = Adw.ToastOverlay()
        self.set_content(self.avisos)
        self.pendiente = 0
        os.makedirs(nucleo.dir_conf(), exist_ok=True)
        self.vigia = Gio.File.new_for_path(nucleo.ruta_conf()).monitor_file(Gio.FileMonitorFlags.WATCH_MOVES, None)
        self.vigia.connect("changed", self.mirar)

    def mirar(self, *_):
        if self.pendiente:
            GLib.source_remove(self.pendiente)

        def ya():
            self.pendiente = 0
            nueva = nucleo.cargar()
            if nueva != self.conf:
                self.conf = nueva
                self.al_dia()
            return False
        self.pendiente = GLib.timeout_add(150, ya)

    def cambiar(self, f):
        self.conf = nucleo.cargar()
        f(self.conf)
        nucleo.guardar(self.conf)
        self.al_dia()

    def al_dia(self):
        color_acento(self.hoja, self.conf, HOJA)
        self.refrescar()

    def refrescar(self):
        """Vuelve a dibujar lo que depende de la configuración."""

    def aviso(self, texto, boton=None, hacer=None):
        t = Adw.Toast(title=GLib.markup_escape_text(texto))
        if boton:
            t.set_button_label(boton)
            t.connect("button-clicked", lambda *_: hacer())
        self.avisos.add_toast(t)

    @property
    def estilo(self):
        return self.conf["estilos"][self.conf["estilo"]]
