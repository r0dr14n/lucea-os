#!/usr/bin/python3
"""Fondos: elegir el fondo de pantalla entre los de Lucea y los tuyos."""
import os
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comun import Adw, Gdk, Gio, GLib, Gtk, Ventana, a_la_papelera, aparte, ficha, meter, miniatura, rejilla  # noqa: E402
import nucleo  # noqa: E402

DE_SERIE = "/usr/share/backgrounds/lucea"
NOMBRES = {"puntos": "Puntos, de noche", "puntos-claro": "Puntos, de día", "lucea": "Logo", "lucea-pixel": "Logo en píxeles",
           "lucea-puntos": "Logo en puntos"}
VALEN = (".jpg", ".jpeg", ".png", ".webp", ".avif", ".bmp", ".tif", ".tiff", ".gif", ".svg")


def mios():
    return os.path.join(nucleo.dir_datos(), "backgrounds")


def lista(carpeta):
    try:
        return [os.path.join(carpeta, f) for f in sorted(os.listdir(carpeta), key=str.casefold) if f.lower().endswith(VALEN)]
    except OSError:
        return []


def nombre(ruta):
    n = os.path.splitext(os.path.basename(ruta))[0]
    return NOMBRES.get(n) if ruta.startswith(DE_SERIE) and n in NOMBRES else (n[:1].upper() + n[1:]).replace("-", " ").replace("_", " ")


def sitio_libre(ruta):
    base, ext = os.path.splitext(ruta)
    n = 2
    while os.path.exists(ruta):
        ruta, n = f"{base}-{n}{ext}", n + 1
    return ruta


def copiar(origen):
    """Copia una imagen a los fondos del usuario, para que siga ahí si se borra la original. Las fotos del móvil se enderezan."""
    from PIL import Image, ImageOps
    os.makedirs(mios(), exist_ok=True)
    if os.path.dirname(os.path.realpath(origen)) == os.path.realpath(mios()):
        return origen
    destino = sitio_libre(os.path.join(mios(), os.path.basename(origen)))
    if origen.lower().endswith(".svg"):
        shutil.copyfile(origen, destino)
        return destino
    with Image.open(origen) as img:
        img.load()
        if img.getexif().get(0x0112, 1) != 1:
            destino = sitio_libre(os.path.splitext(destino)[0] + ".jpg")
            ImageOps.exif_transpose(img).convert("RGB").save(destino, quality=95)
        else:
            shutil.copyfile(origen, destino)
    return destino


class Fondos(Ventana):
    def __init__(self, app):
        super().__init__(app, "Fondos")
        self.set_size_request(360, 300)
        b = Gtk.Button(child=Adw.ButtonContent(icon_name="list-add-symbolic", label="Añadir"), tooltip_text="Añadir imágenes tuyas")
        b.connect("clicked", lambda *_: self.elegir())
        cab = Adw.HeaderBar()
        cab.pack_start(b)
        self.hueco = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER, vexpand=True)
        v = Adw.ToolbarView(content=self.hueco)
        v.add_top_bar(cab)
        self.avisos.set_child(v)
        soltar = Gtk.DropTarget.new(Gdk.FileList, Gdk.DragAction.COPY)
        soltar.connect("drop", lambda _d, x, *_: self.traer([f.get_path() for f in x.get_files()]) or True)
        self.add_controller(soltar)
        self.refrescar()

    def refrescar(self):
        actual = nucleo.fondo(self.conf)
        c = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=24, margin_top=12, margin_bottom=28, margin_start=22, margin_end=22)
        if "fondo_propio" in self.estilo:
            g = Adw.PreferencesGroup()
            s = Adw.SwitchRow(title="A juego con el estilo Puntos", subtitle="Cambia solo entre el de día y el de noche con el modo claro",
                              active=self.estilo["fondo_propio"])
            s.connect("notify::active", lambda x, _p: self.cambiar(lambda k: k["estilos"][k["estilo"]].update(fondo_propio=x.get_active())))
            g.add(s)
            c.append(g)
        for titulo, rutas in (("Tuyos", lista(mios())), ("De Lucea", lista(DE_SERIE))):
            caja = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
            caja.append(Gtk.Label(label=titulo, xalign=0, css_classes=["title-4"]))
            if rutas:
                r = rejilla()
                for ruta in rutas:
                    meter(r, self.tarjeta(ruta, ruta == actual, titulo == "Tuyos"))
                caja.append(r)
            else:
                caja.append(Gtk.Label(label="Pulsa Añadir o arrastra aquí tus imágenes.", xalign=0, wrap=True, css_classes=["dim-label"]))
            c.append(caja)
        alto = self.hueco.get_vadjustment().get_value()
        self.hueco.set_child(Adw.Clamp(child=c, maximum_size=1100))
        GLib.timeout_add(60, lambda: self.hueco.get_vadjustment().set_value(alto) and False)

    def tarjeta(self, ruta, puesta, mia):
        foto = Gtk.Picture(content_fit=Gtk.ContentFit.COVER, can_shrink=True)
        # Va encima de una caja de tamaño fijo: si no, cada imagen pediría su propio ancho y no cabrían en columnas
        base = Gtk.Box(hexpand=True)
        base.set_size_request(250, 178)
        marco = Gtk.Overlay(child=base, overflow=Gtk.Overflow.HIDDEN)
        marco.add_overlay(foto)
        miniatura(foto, ruta)
        if not mia:
            return ficha(marco, nombre(ruta), lambda: self.poner(ruta), puesta)
        pie = Gtk.Box(css_classes=["pie"])
        pie.append(Gtk.Label(label=nombre(ruta), ellipsize=3, xalign=0, hexpand=True))
        q = Gtk.Button(icon_name="user-trash-symbolic", tooltip_text="Quitar", css_classes=["flat", "circular"])
        q.connect("clicked", lambda *_: self.quitar(ruta))
        pie.append(q)
        return ficha(marco, nombre(ruta), lambda: self.poner(ruta), puesta, pie)

    # --- acciones
    def poner(self, ruta):
        antes = (self.conf["estilo"], self.conf["comun"]["fondo"], self.estilo.get("fondo_propio"))
        if ruta == nucleo.fondo(self.conf):
            return

        def f(k, r=ruta, propio=False):
            k["comun"]["fondo"] = r
            e = k["estilos"][k["estilo"]]
            if "fondo_propio" in e:
                e["fondo_propio"] = propio

        def deshacer():
            def g(k):
                k["comun"]["fondo"] = antes[1]
                if antes[2] is not None:
                    k["estilos"][antes[0]]["fondo_propio"] = antes[2]
            self.cambiar(g)
        self.cambiar(f)
        self.aviso("Fondo cambiado", "Deshacer", deshacer)

    def quitar(self, ruta):
        try:
            if self.conf["comun"]["fondo"] == ruta:
                self.cambiar(lambda k: k["comun"].update(fondo=nucleo.DEFECTO["comun"]["fondo"]))
            a_la_papelera(ruta)
            self.aviso("Está en la papelera")
        except (GLib.Error, OSError) as e:
            self.aviso(f"No se ha podido quitar: {getattr(e, 'message', None) or e}")
        self.refrescar()

    def traer(self, rutas):
        def tarea():
            bien, mal = [], 0
            for r in rutas:
                try:
                    bien.append(copiar(r))
                except Exception as e:  # pylint: disable=broad-except
                    print("Fondo sin añadir:", r, repr(e), flush=True)
                    mal += 1
            return bien, mal

        def luego(r, _e):
            bien, mal = r or ([], len(rutas))
            if len(bien) == 1:
                self.poner(bien[0])
            self.refrescar()
            if mal:
                self.aviso("Ese archivo no es una imagen que se pueda usar" if mal == 1 else f"{mal} archivos no eran imágenes que se puedan usar")
            elif len(bien) > 1:
                self.aviso(f"{len(bien)} fondos añadidos")
        rutas = [r for r in rutas if r]
        if rutas:
            aparte(tarea, luego)

    def elegir(self):
        filtro = Gtk.FileFilter(name="Imágenes")
        for x in VALEN:
            filtro.add_suffix(x[1:])
        d = Gtk.FileDialog(title="Añadir fondos", default_filter=filtro)
        fotos = GLib.get_user_special_dir(GLib.UserDirectory.DIRECTORY_PICTURES)
        if fotos:
            d.set_initial_folder(Gio.File.new_for_path(fotos))

        def hecho(x, r):
            try:
                self.traer([f.get_path() for f in x.open_multiple_finish(r)])
            except GLib.Error:
                pass  # cancelado
        d.open_multiple(self, None, hecho)


class App(Adw.Application):
    def __init__(self):
        super().__init__(application_id="es.lucea.Fondos")

    def do_activate(self):
        (self.get_active_window() or Fondos(self)).present()


if __name__ == "__main__":
    sys.exit(App().run(sys.argv[:1]))
