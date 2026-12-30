#!/usr/bin/python3
"""Iconos: elegir el paquete de iconos, añadir otros y cambiar el de una aplicación suelta.

--app nombre abre directamente el cambio de icono de esa aplicación."""
import hashlib
import os
import sys
import unicodedata

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comun import Adw, Gdk, Gio, GLib, Gtk, Ventana, a_la_papelera, aparte, ficha, meter, rejilla  # noqa: E402
import iconos  # noqa: E402
import nucleo  # noqa: E402
import paquetes  # noqa: E402

DESCRIPCION = {"liquido": "Cristal con brillo y color", "blur": "Bandejas claras y suaves", "material": "Formas planas de color",
               "puntos": "Blanco y negro, con un detalle rojo", "esencia": "Casi sin color: un poco de cada uno", "sistema": "Los de serie de GNOME"}
MUESTRA = (("org.gnome.Nautilus", "system-file-manager"), ("org.gnome.Console", "utilities-terminal"), ("web-browser", "firefox"),
           ("input-gaming", "applications-games"), ("org.gnome.Settings", "preferences-system"), ("folder",), ("audio-x-generic",))


def llano(t):
    return "".join(c for c in unicodedata.normalize("NFD", t.casefold()) if not unicodedata.combining(c))


class Eleccion(Adw.Dialog):
    """Todos los dibujos de un paquete, para ponerle uno a una aplicación."""

    def __init__(self, ventana, ident, info):
        super().__init__(title=info.get_display_name(), content_width=640, content_height=600)
        self.v, self.ident = ventana, ident
        self.todos, self.vez = [], 0
        self.claves = [k for k in nucleo.paquetes_iconos() if k != "sistema"]
        nombres = nucleo.paquetes_iconos()
        de = ventana.estilo["iconos"]
        self.paquete = Gtk.DropDown.new_from_strings([nombres[k] for k in self.claves])
        self.paquete.set_selected(self.claves.index(de) if de in self.claves else 0)
        self.paquete.connect("notify::selected", lambda *_: self.leer())
        self.busca = Gtk.SearchEntry(placeholder_text="Buscar por su nombre en inglés", hexpand=True)
        self.busca.connect("search-changed", lambda *_: self.filtrar())
        self.modelo = Gtk.StringList()
        fabrica = Gtk.SignalListItemFactory()
        fabrica.connect("setup", lambda _f, x: x.set_child(Gtk.Image(pixel_size=64, margin_top=6, margin_bottom=6)))

        def atar(_f, x):
            ruta = x.get_item().get_string()
            x.get_child().set_from_file(ruta)
            x.get_child().set_tooltip_text(os.path.splitext(os.path.basename(ruta))[0])
        fabrica.connect("bind", atar)
        malla = Gtk.GridView(model=Gtk.NoSelection(model=self.modelo), factory=fabrica, single_click_activate=True,
                             min_columns=3, max_columns=8)
        malla.connect("activate", lambda _m, i: self.poner(self.modelo.get_string(i)))
        self.pila = Gtk.Stack(vexpand=True)
        self.pila.add_named(Gtk.ScrolledWindow(child=malla, hscrollbar_policy=Gtk.PolicyType.NEVER), "hay")
        self.pila.add_named(Adw.StatusPage(title="Nada con ese nombre", icon_name="system-search-symbolic"), "nada")
        arriba = Gtk.Box(spacing=8, margin_top=6, margin_bottom=8, margin_start=14, margin_end=14)
        arriba.append(self.paquete)
        arriba.append(self.busca)
        abajo = Gtk.Box(spacing=8, margin_top=10, margin_bottom=12, margin_start=14, margin_end=14)
        for texto, f, hay in (("Usar una imagen", self.imagen, True),
                              ("Volver al suyo", lambda: self.poner(None), ident in ventana.conf["comun"]["iconos_propios"])):
            b = Gtk.Button(label=texto, hexpand=True, sensitive=hay, css_classes=["pill"])
            b.connect("clicked", lambda _b, f=f: f())
            abajo.append(b)
        t = Adw.ToolbarView(content=self.pila)
        t.add_top_bar(Adw.HeaderBar())
        t.add_top_bar(arriba)
        t.add_bottom_bar(abajo)
        self.set_child(t)
        self.leer()

    def leer(self):
        self.vez += 1
        vez, carpeta = self.vez, nucleo.carpeta_de_tema(nucleo.tema_de(self.claves[self.paquete.get_selected()]))

        def luego(r, _e):
            if vez == self.vez:
                self.todos = [(ruta, llano(" ".join(ns))) for ruta, ns in r or []]
                self.filtrar()
        aparte(lambda: paquetes.dibujos(carpeta) if carpeta else [], luego)

    def filtrar(self):
        t = llano(self.busca.get_text()).split()
        rutas = [r for r, ns in self.todos if all(x in ns for x in t)]
        self.modelo.splice(0, self.modelo.get_n_items(), rutas)
        self.pila.set_visible_child_name("hay" if rutas or not self.todos else "nada")

    def poner(self, ruta):
        self.v.icono_propio(self.ident, ruta)
        self.close()

    def imagen(self):
        filtro = Gtk.FileFilter(name="Imágenes")
        for x in ("png", "svg", "jpg", "jpeg", "webp", "ico"):
            filtro.add_suffix(x)

        def hecho(x, r):
            try:
                origen = x.open_finish(r).get_path()
            except GLib.Error:
                return  # cancelado

            def tarea():
                # Se guarda aparte, para que no dependa de la imagen original
                img = iconos.leer(origen)
                with open(origen, "rb") as f:
                    sal = os.path.join(nucleo.dir_datos(), "lucea", "iconos", hashlib.sha1(f.read()).hexdigest()[:16] + ".png")
                os.makedirs(os.path.dirname(sal), exist_ok=True)
                img.save(sal)
                return sal

            def luego(ruta, error):
                if error:
                    self.v.aviso("Esa imagen no se puede usar")
                else:
                    self.poner(ruta)
            aparte(tarea, luego)
        Gtk.FileDialog(title="Elegir una imagen", default_filter=filtro).open(self.v, None, hecho)


class VentanaIconos(Ventana):
    def __init__(self, app):
        super().__init__(app, "Iconos")
        self.set_size_request(360, 300)
        self.todos_los_estilos = False
        self.pintor = iconos.Iconos()
        self.pintor.poner_tema(*nucleo.para_iconos(self.conf))
        self.b_mas = Gtk.Button(child=Adw.ButtonContent(icon_name="list-add-symbolic", label="Añadir"), tooltip_text="Añadir un paquete de un archivo")
        self.b_mas.connect("clicked", lambda *_: self.elegir())
        self.giro = Adw.Spinner(visible=False)
        self.pila = Adw.ViewStack()
        self.hueco = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER, vexpand=True)
        self.pila.add_titled_with_icon(self.hueco, "paquetes", "Paquetes", "view-app-grid-symbolic")
        self.pila.add_titled_with_icon(self.pagina_apps(), "apps", "Aplicaciones", "view-list-symbolic")
        cab = Adw.HeaderBar(title_widget=Adw.ViewSwitcher(stack=self.pila, policy=Adw.ViewSwitcherPolicy.WIDE))
        cab.pack_start(self.b_mas)
        cab.pack_start(self.giro)
        self.pila.connect("notify::visible-child-name", lambda *_: self.b_mas.set_visible(self.pila.get_visible_child_name() == "paquetes"))
        v = Adw.ToolbarView(content=self.pila)
        v.add_top_bar(cab)
        self.avisos.set_child(v)
        soltar = Gtk.DropTarget.new(Gdk.FileList, Gdk.DragAction.COPY)
        soltar.connect("drop", lambda _d, x, *_: self.traer([f.get_path() for f in x.get_files()][0]) or True)
        self.add_controller(soltar)
        self.refrescar()

    def refrescar(self):
        self.pintor.poner_tema(*nucleo.para_iconos(self.conf))
        self.paquetes()
        self.aplicaciones()

    # --- paquetes
    def paquetes(self):
        e = self.estilo
        c = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=22, margin_top=12, margin_bottom=28, margin_start=22, margin_end=22)
        g = Adw.PreferencesGroup()
        para = Adw.ComboRow(title="Al elegir un paquete, ponerlo", subtitle="Cada estilo guarda el suyo",
                            model=Gtk.StringList.new([f"Solo en {nucleo.ESTILOS[self.conf['estilo']]}", "En todos los estilos"]),
                            selected=int(self.todos_los_estilos))
        para.connect("notify::selected", lambda x, _p: setattr(self, "todos_los_estilos", bool(x.get_selected())))
        g.add(para)
        if nucleo.tema_iconos(e).startswith("Lucea-"):
            g.add(self.interruptor("iconos_apps", "Adaptar los de otras aplicaciones", "Se ponen en la misma forma, con su dibujo"))
            if "iconos_grises" in e:
                g.add(self.interruptor("iconos_grises", "Otras aplicaciones en blanco y negro", ""))
        c.append(g)
        r = rejilla(2)
        for k, n in nucleo.paquetes_iconos().items():
            meter(r, self.tarjeta(k, n, k == e["iconos"]))
        c.append(r)
        c.append(Gtk.Label(label="Para poner otros, pulsa Añadir y elige el .zip o .tar.gz del paquete. Los hay en gnome-look.org.",
                           wrap=True, xalign=0, css_classes=["dim-label", "caption"]))
        alto = self.hueco.get_vadjustment().get_value()
        self.hueco.set_child(Adw.Clamp(child=c, maximum_size=980))
        GLib.timeout_add(60, lambda: self.hueco.get_vadjustment().set_value(alto) and False)

    def interruptor(self, clave, titulo, nota):
        s = Adw.SwitchRow(title=titulo, subtitle=nota, active=self.estilo[clave])
        s.connect("notify::active", lambda x, _p: self.cambiar(lambda k: k["estilos"][k["estilo"]].update({clave: x.get_active()})))
        return s

    def tarjeta(self, clave, nombre, puesta):
        tema = Gtk.IconTheme()
        tema.set_theme_name(nucleo.tema_de(clave))
        fila = Gtk.Box(homogeneous=True, spacing=4, margin_top=20, margin_bottom=12, margin_start=14, margin_end=14)
        for n, *otros in MUESTRA:
            fila.append(Gtk.Image(paintable=tema.lookup_icon(n, otros, 48, self.get_scale_factor(), Gtk.TextDirection.NONE, 0), pixel_size=44))
        textos = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, hexpand=True)
        textos.append(Gtk.Label(label=nombre, xalign=0, ellipsize=3, css_classes=["heading"]))
        textos.append(Gtk.Label(label=DESCRIPCION.get(clave, "Añadido por ti"), xalign=0, ellipsize=3, css_classes=["dim-label", "caption"]))
        pie = Gtk.Box(css_classes=["pie"])
        pie.append(textos)
        ruta = clave.startswith("tema:") and nucleo.carpeta_de_tema(clave[5:])
        if ruta and ruta.startswith(nucleo.iconos_mios()):
            q = Gtk.Button(icon_name="user-trash-symbolic", tooltip_text="Quitar", valign=Gtk.Align.CENTER, css_classes=["flat", "circular"])
            q.connect("clicked", lambda *_: self.quitar(clave, ruta))
            pie.append(q)
        return ficha(fila, nombre, lambda: self.poner(clave), puesta, pie)

    def poner(self, clave):
        antes = {n: e["iconos"] for n, e in self.conf["estilos"].items()}

        def f(k):
            for n, e in k["estilos"].items():
                if self.todos_los_estilos or n == k["estilo"]:
                    e["iconos"] = clave

        def deshacer():
            self.cambiar(lambda k: [e.update(iconos=antes[n]) for n, e in k["estilos"].items()])
        self.cambiar(f)
        if antes != {n: e["iconos"] for n, e in self.conf["estilos"].items()}:
            self.aviso("Iconos cambiados", "Deshacer", deshacer)

    def quitar(self, clave, ruta):
        def f(k):
            for n, e in k["estilos"].items():
                if e["iconos"] == clave:
                    e["iconos"] = nucleo.DEFECTO["estilos"][n]["iconos"]
            p = k["comun"]["iconos_propios"]
            for i in [i for i, r in p.items() if r.startswith(ruta + "/")]:
                del p[i]
        try:
            self.cambiar(f)
            a_la_papelera(ruta)
            self.aviso("Está en la papelera")
        except (GLib.Error, OSError) as e:
            self.aviso(f"No se ha podido quitar: {getattr(e, 'message', None) or e}")
        self.refrescar()

    def traer(self, archivo):
        if not archivo:
            return
        self.giro.set_visible(True)
        self.b_mas.set_sensitive(False)

        def luego(puestos, error):
            self.giro.set_visible(False)
            self.b_mas.set_sensitive(True)
            if error:
                print("Paquete sin instalar:", archivo, repr(error), flush=True)
                self.aviso(str(error) if isinstance(error, paquetes.NoVale) else "No se ha podido leer ese archivo")
                return
            self.refrescar()
            self.aviso("Paquete añadido. Púlsalo para usarlo" if len(puestos) == 1 else f"{len(puestos)} paquetes añadidos")
        aparte(lambda: paquetes.instalar(archivo), luego)

    def elegir(self):
        filtro = Gtk.FileFilter(name="Paquetes de iconos")
        for x in ("zip", "tar.gz", "tgz", "tar.xz", "txz", "tar.bz2", "tar.zst", "tar"):
            filtro.add_suffix(x)

        def hecho(x, r):
            try:
                self.traer(x.open_finish(r).get_path())
            except GLib.Error:
                pass  # cancelado
        Gtk.FileDialog(title="Añadir un paquete de iconos", default_filter=filtro).open(self, None, hecho)

    # --- aplicaciones
    def pagina_apps(self):
        self.busca = Gtk.SearchEntry(placeholder_text="Buscar una aplicación")
        self.busca.connect("search-changed", lambda *_: self.lista.invalidate_filter())
        self.lista = Gtk.ListBox(selection_mode=Gtk.SelectionMode.NONE, css_classes=["boxed-list"], valign=Gtk.Align.START)
        self.lista.set_filter_func(lambda f: llano(self.busca.get_text()) in f.buscar)
        self.lista.connect("row-activated", lambda _l, f: self.abrir(f.ident))
        self.lista.set_placeholder(Gtk.Label(label="Ninguna aplicación se llama así", margin_top=24, margin_bottom=24, css_classes=["dim-label"]))
        self.apps, self.filas = {}, {}
        c = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14, margin_top=12, margin_bottom=28, margin_start=22, margin_end=22)
        c.append(self.busca)
        c.append(self.lista)
        c.append(Gtk.Label(label="El icono que elijas se ve en el dock y en el cajón, con cualquier paquete.", wrap=True, xalign=0,
                           css_classes=["dim-label", "caption"]))
        for a in sorted(Gio.AppInfo.get_all(), key=lambda a: llano(a.get_display_name())):
            if a.get_id() and a.should_show():
                ident = a.get_id().removesuffix(".desktop")
                f = Adw.ActionRow(title=GLib.markup_escape_text(a.get_display_name()), activatable=True)
                f.ident, f.buscar = ident, llano(a.get_display_name() + " " + ident)
                f.img = Gtk.Image(pixel_size=40, margin_top=6, margin_bottom=6)
                f.add_prefix(f.img)
                f.add_suffix(Gtk.Image(icon_name="go-next-symbolic"))
                self.apps[ident], self.filas[ident] = a, f
                self.lista.append(f)
        return Gtk.ScrolledWindow(child=Adw.Clamp(child=c, maximum_size=700), hscrollbar_policy=Gtk.PolicyType.NEVER)

    def aplicaciones(self):
        propios = self.conf["comun"]["iconos_propios"]
        for ident, f in self.filas.items():
            self.pintor.poner(f.img, self.apps[ident].get_icon(), ident)
            f.set_subtitle("Cambiado por ti" if ident in propios else "")

    def icono_propio(self, ident, ruta):
        antes = self.conf["comun"]["iconos_propios"].get(ident)

        def poner(k, r):
            if r:
                k["comun"]["iconos_propios"][ident] = r
            else:
                k["comun"]["iconos_propios"].pop(ident, None)
        self.cambiar(lambda k: poner(k, ruta))
        self.aviso("Icono cambiado", "Deshacer", lambda: self.cambiar(lambda k: poner(k, antes)))

    def abrir(self, ident):
        self.pila.set_visible_child_name("apps")
        if ident in self.apps:
            Eleccion(self, ident, self.apps[ident]).present(self)


class App(Adw.Application):
    def __init__(self):
        super().__init__(application_id="es.lucea.Iconos", flags=Gio.ApplicationFlags.HANDLES_COMMAND_LINE)

    def do_command_line(self, orden):
        v = self.get_active_window() or VentanaIconos(self)
        v.present()
        args = orden.get_arguments()
        if "--app" in args[:-1]:
            v.abrir(args[args.index("--app") + 1])
        return 0


if __name__ == "__main__":
    sys.exit(App().run(sys.argv))
