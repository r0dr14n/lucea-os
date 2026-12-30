#!/usr/bin/python3
"""Ajustes de Lucea: estética, animaciones, dock y fondo. Cada estética guarda lo suyo."""
import json
import os
import sys

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gdk, Gio, GLib, Gtk  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nucleo  # noqa: E402

FONDOS = "/usr/share/backgrounds/lucea"


class Ajustes(Adw.PreferencesWindow):
    def __init__(self, app):
        super().__init__(application=app, title="Ajustes de Lucea", default_width=700, default_height=600,
                         search_enabled=False)
        self.conf = nucleo.cargar()
        self.hoja = Gtk.CssProvider()
        Gtk.StyleContext.add_provider_for_display(Gdk.Display.get_default(), self.hoja, Gtk.STYLE_PROVIDER_PRIORITY_USER)
        self.guardado = 0
        self.paginas = []
        self.montar()

    # --- guardar
    def cambio(self):
        """Guarda al momento, pero agrupa los pasos seguidos de una barra."""
        if self.guardado:
            GLib.source_remove(self.guardado)

        def ya():
            self.guardado = 0
            nucleo.guardar(self.conf)
            self.pintar()
            return False
        self.guardado = GLib.timeout_add(120, ya)

    def pintar(self):
        """El color de los interruptores y selecciones de esta ventana, a juego con el estilo."""
        p = nucleo.paleta(self.conf)
        c = p.get("marca", p["acento"])
        sobre = max(((255, 255, 255), (12, 14, 18)), key=lambda x: nucleo.contraste(x, c))
        self.hoja.load_from_string(f":root {{ --accent-bg-color: {nucleo.rgba(c, 1)}; --accent-fg-color: {nucleo.rgba(sobre, 1)};"
                                   f" --accent-color: {nucleo.rgba(c, 1)}; }}")

    def montar(self, visible=None):
        self.pintar()
        for p in self.paginas:
            self.remove(p)
        self.paginas = [self.estetica(), self.animaciones(), self.escritorio(), self.copia()]
        for p in self.paginas:
            self.add(p)
        if visible is not None:
            self.set_visible_page(self.paginas[visible])

    # --- filas
    def pagina(self, titulo, icono, *grupos):
        p = Adw.PreferencesPage(title=titulo, icon_name=icono)
        for g in grupos:
            p.add(g)
        return p

    def grupo(self, titulo, *filas, nota=None):
        g = Adw.PreferencesGroup(title=titulo)
        if nota:
            g.set_description(nota)
        for f in filas:
            g.add(f)
        return g

    def barra(self, d, clave, titulo, desde, hasta, paso=1, unidad=" %", nota=""):
        f = Adw.ActionRow(title=titulo, subtitle=nota)
        s = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, desde, hasta, paso)
        s.set_value(d[clave])
        s.set_size_request(250, -1)
        s.set_draw_value(True)
        s.set_value_pos(Gtk.PositionType.RIGHT)
        s.set_format_value_func(lambda _s, v: f"{round(v)}{unidad}")
        s.set_valign(Gtk.Align.CENTER)
        s.update_property([Gtk.AccessibleProperty.LABEL], [titulo])

        def mover(x):
            d[clave] = round(x.get_value())
            self.cambio()
        s.connect("value-changed", mover)
        f.add_suffix(s)
        return f

    def lista(self, d, clave, titulo, opciones, despues=None):
        claves = list(opciones)
        f = Adw.ComboRow(title=titulo, model=Gtk.StringList.new([opciones[k] for k in claves]))
        f.set_selected(claves.index(d[clave]) if d[clave] in claves else 0)

        def elegir(x, _p):
            d[clave] = claves[x.get_selected()]
            self.cambio()
            if despues:
                GLib.idle_add(lambda: despues() and False)
        f.connect("notify::selected", elegir)
        return f

    def interruptor(self, d, clave, titulo, nota=""):
        f = Adw.SwitchRow(title=titulo, subtitle=nota, active=d[clave])

        def poner(x, _p):
            d[clave] = x.get_active()
            self.cambio()
        f.connect("notify::active", poner)
        return f

    def color(self, d, clave, titulo, nota=""):
        f = Adw.ActionRow(title=titulo, subtitle=nota)
        c = Gdk.RGBA()
        c.parse(d[clave])
        b = Gtk.ColorDialogButton(dialog=Gtk.ColorDialog(with_alpha=False), rgba=c, valign=Gtk.Align.CENTER)

        def poner(x, _p):
            v = x.get_rgba()
            d[clave] = nucleo.a_hex((v.red * 255, v.green * 255, v.blue * 255))
            self.cambio()
        b.connect("notify::rgba", poner)
        f.add_suffix(b)
        return f

    def accion(self, titulo, texto, f, nota="", clase=None):
        fila = Adw.ActionRow(title=titulo, subtitle=nota)
        b = Gtk.Button(label=texto, valign=Gtk.Align.CENTER)
        if clase:
            b.add_css_class(clase)
        b.connect("clicked", lambda *_: f())
        fila.add_suffix(b)
        return fila

    # --- páginas
    def estetica(self):
        est = self.conf["estilo"]
        e = self.conf["estilos"][est]
        nombre = nucleo.ESTILOS[est]
        elegir = self.grupo(
            "Estética", self.lista(self.conf, "estilo", "Estilo", nucleo.ESTILOS, lambda: self.montar(0)),
            self.interruptor(self.conf["comun"], "claro", "Modo claro"),
            nota="Cada estilo recuerda sus propios ajustes y animaciones.")
        extra = []
        if est == "liquido":
            filas = [self.barra(e, "transparencia", "Transparencia", 0, 100),
                     self.barra(e, "grosor", "Grosor del cristal", 20, 250, 5, nota="Ancho del borde y cuánto dobla el fondo"),
                     self.barra(e, "desenfoque", "Desenfoque", 0, 100), self.color(e, "tinte", "Tinte")]
            deg = [self.lista(e, "deg_nivel", "Nivel", nucleo.DEG_NIVEL, lambda: self.montar(0))]
            if e["deg_nivel"] != "sin":
                deg += [self.lista(e, "deg_forma", "Dirección", nucleo.DEG_FORMA),
                        self.lista(e, "deg_color", "Colores", nucleo.DEG_COLOR, lambda: self.montar(0))]
                if e["deg_color"] == "propio":
                    deg += [self.color(e, "deg_a", "Color del principio"), self.color(e, "deg_b", "Color del final")]
            extra = [self.grupo("Degradado", *deg, nota="Da profundidad al cristal: más claro por un lado y más denso por el otro.")]
        elif est == "blur":
            filas = [self.barra(e, "desenfoque", "Intensidad del blur", 0, 100),
                     self.barra(e, "transparencia", "Transparencia", 0, 100), self.color(e, "tinte", "Tinte"),
                     self.lista(e, "luz_tipo", "Color de la luz", nucleo.LUCES, lambda: self.montar(0)),
                     *([self.color(e, "luz", "Luz a medida")] if e["luz_tipo"] == "propia" else []),
                     self.barra(e, "luz_toque", "Luz que sigue al ratón", 0, 200, 5, nota="En los botones de Lucea. A 0 se apaga"),
                     self.barra(e, "luz_borde", "Luz del borde", 0, 200, 5)]
        elif est == "puntos":
            filas = [self.color(e, "acento", "Color para señalar", "El foco, los avisos y el frente de las animaciones"),
                     self.barra(e, "trama", "Trama de puntos", 0, 100, 5, nota="Los del fondo de los paneles. A 0 se quita"),
                     self.barra(e, "transparencia", "Transparencia", 0, 100),
                     self.interruptor(e, "letra", "Letra de puntos", "En la hora y el nombre de la barra"),
                     self.interruptor(e, "fondo_propio", "Fondo de pantalla a juego", "Cambia con el modo claro")]
        else:
            filas = [self.lista(e, "color", "Color", {"fondo": "Del fondo de pantalla", "propio": "A medida"},
                                lambda: self.montar(0))]
            if e["color"] == "propio":
                filas.append(self.color(e, "tinte", "Color base"))
            filas.append(self.barra(e, "redondez", "Redondez", 0, 100))
        ico = [self.lista(e, "iconos", "Paquete de iconos", nucleo.ICONOS, lambda: self.montar(0))]
        muestra = self.muestra_iconos(nucleo.TEMA_ICONOS[e["iconos"]])
        if muestra:
            ico += [self.interruptor(e, "iconos_apps", "Adaptar los de otras aplicaciones",
                                     "Se ponen en la misma forma, sin cambiarles el dibujo"),
                    *([self.interruptor(e, "iconos_grises", "Otras aplicaciones en blanco y negro")] if "iconos_grises" in e else []), muestra]
        extra.append(self.grupo("Iconos", *ico, nota="Cualquier paquete va con cualquier estilo."))
        filas.append(self.accion(f"Valores de serie de {nombre}", "Restablecer", self.restablecer))
        return self.pagina("Estética", "applications-graphics-symbolic", elegir, *extra, self.grupo(nombre, *filas))

    def muestra_iconos(self, tema):
        fila = Gtk.Box(homogeneous=True, margin_top=12)
        for n in ("apps/preferences-desktop-theme", "apps/org.gnome.Nautilus", "apps/input-gaming", "apps/shelly",
                  "apps/org.gnome.Settings", "places/folder-pictures", "mimetypes/audio-x-generic"):
            ruta = f"/usr/share/icons/{tema}/scalable/{n}.svg"
            if not os.path.exists(ruta):
                return None
            fila.append(Gtk.Image(file=ruta, pixel_size=52))
        return fila

    def animaciones(self):
        e = self.conf["estilos"][self.conf["estilo"]]
        nombre = nucleo.ESTILOS[self.conf["estilo"]]
        abrir = {k: nucleo.ANIMACIONES[k][0] for k in nucleo.ANIM_ABRIR}
        todas = {k: v[0] for k, v in nucleo.ANIMACIONES.items()}
        return self.pagina(
            "Animaciones", "media-playback-start-symbolic",
            self.grupo(f"Ventanas en {nombre}", self.lista(e, "abrir", "Al abrir", abrir),
                       self.lista(e, "cerrar", "Al cerrar", abrir), self.lista(e, "minimizar", "Al minimizar y restaurar", todas),
                       nota="Solo cambian en este estilo."),
            self.grupo("Dock e iconos", self.lista(e, "dock", "Cómo aparece el dock", nucleo.DOCK_ANIM),
                       self.lista(e, "icono", "Al pulsar un icono", nucleo.ICONO_ANIM),
                       nota="El dock se asoma al cambiarlo, para que veas cómo queda."),
            self.grupo("Movimiento", self.barra(e, "expresividad", "Expresividad", 0, 100, 5,
                                                nota="Cuánto se deforman los botones y paneles al tocarlos"),
                       self.barra(e, "velocidad", "Velocidad", 25, 300, 5),
                       self.barra(e, "rebote", "Rebote", 0, 100, nota="Para el muelle y la gelatina"),
                       self.interruptor(e, "gelatina", "Ventanas de gelatina", "Se deforman al moverlas")),
            self.grupo("Probar", self.accion("Ventana de prueba", "Verla ahora", self.probar,
                                             "Se abre, se minimiza, vuelve y se cierra", "suggested-action")))

    def escritorio(self):
        c = self.conf["comun"]
        fondo = Adw.ActionRow(title="Imagen", subtitle=os.path.basename(nucleo.fondo(self.conf)))
        b = Gtk.Button(label="Elegir", valign=Gtk.Align.CENTER)
        b.connect("clicked", lambda *_: self.elegir_fondo())
        fondo.add_suffix(b)
        muestras = Gtk.Grid(row_spacing=8, column_spacing=8, column_homogeneous=True, margin_top=10)
        for n, f in enumerate(sorted(os.listdir(FONDOS)) if os.path.isdir(FONDOS) else []):
            ruta = os.path.join(FONDOS, f)
            foto = Gtk.Picture(content_fit=Gtk.ContentFit.COVER, height_request=92)
            foto.set_filename(ruta)
            x = Gtk.Button(child=foto, tooltip_text=os.path.splitext(f)[0].replace("-", " ").capitalize(), overflow=Gtk.Overflow.HIDDEN)
            x.connect("clicked", lambda _b, r=ruta: self.poner_fondo(r))
            muestras.attach(x, n % 4, n // 4, 1, 1)
        return self.pagina(
            "Escritorio", "user-desktop-symbolic",
            self.grupo("Fondo", fondo, muestras),
            self.grupo("Dock", self.lista(c, "dock", "Posición", {"abajo": "Abajo", "izquierda": "Izquierda", "derecha": "Derecha"}),
                       self.barra(c, "tam_iconos", "Tamaño de los iconos", 28, 96, 2, " px"),
                       self.interruptor(c, "dock_auto", "Esconder automáticamente", "Aparece al llevar el ratón a su borde"),
                       nota="Es igual en todos los estilos."),
            self.grupo("Ventanas", self.lista(c, "ventanas", "Al abrir una aplicación", nucleo.VENTANAS)),
            self.grupo("Barra", self.interruptor(c, "temperaturas", "Mostrar temperaturas", "Procesador y gráfica NVIDIA")))

    def copia(self):
        return self.pagina(
            "Copia", "document-save-symbolic",
            self.grupo("Tu configuración", self.accion("Guardar en un archivo", "Exportar", self.exportar),
                       self.accion("Recuperar de un archivo", "Importar", self.importar),
                       self.accion("Volver a empezar", "Restablecer todo", self.restablecer_todo, clase="destructive-action")))

    # --- acciones
    def ahora(self):
        if self.guardado:
            GLib.source_remove(self.guardado)
            self.guardado = 0
        nucleo.guardar(self.conf)

    def restablecer(self):
        est = self.conf["estilo"]
        self.conf["estilos"][est] = json.loads(json.dumps(nucleo.DEFECTO["estilos"][est]))
        self.ahora()
        self.montar(0)

    def restablecer_todo(self):
        d = Adw.AlertDialog(heading="¿Restablecer todo?", body="Se pierden los ajustes de todos los estilos, el dock y el fondo.")
        d.add_response("no", "Cancelar")
        d.add_response("si", "Restablecer")
        d.set_response_appearance("si", Adw.ResponseAppearance.DESTRUCTIVE)

        def hecho(_d, r):
            if r == "si":
                self.conf = nucleo.validar({})
                self.ahora()
                self.montar(3)
        d.connect("response", hecho)
        d.present(self)

    def aviso(self, texto):
        self.add_toast(Adw.Toast(title=texto))

    def exportar(self):
        dlg = Gtk.FileDialog(title="Guardar la configuración", initial_name="lucea-ajustes.json")

        def hecho(x, r):
            try:
                nucleo.guardar(self.conf, x.save_finish(r).get_path())
                self.aviso("Configuración guardada")
            except GLib.Error:
                pass  # cancelado
            except OSError as e:
                self.aviso(f"No se pudo guardar: {e.strerror}")
        dlg.save(self, None, hecho)

    def importar(self):
        dlg = Gtk.FileDialog(title="Elegir una configuración de Lucea")

        def hecho(x, r):
            try:
                with open(x.open_finish(r).get_path(), encoding="utf-8") as f:
                    datos = json.load(f)
                if not isinstance(datos, dict) or "estilos" not in datos:
                    raise ValueError
                self.conf = nucleo.validar(datos)
                self.ahora()
                self.montar(3)
                self.aviso("Configuración recuperada")
            except GLib.Error:
                pass
            except (OSError, ValueError):
                self.aviso("Ese archivo no es una configuración de Lucea")
        dlg.open(self, None, hecho)

    def poner_fondo(self, ruta):
        self.conf["comun"]["fondo"] = ruta
        e = self.conf["estilos"][self.conf["estilo"]]
        if "fondo_propio" in e:
            e["fondo_propio"] = False
        self.ahora()
        self.montar(2)

    def elegir_fondo(self):
        filtro = Gtk.FileFilter(name="Imágenes")
        filtro.add_pixbuf_formats()
        dlg = Gtk.FileDialog(title="Elegir un fondo", default_filter=filtro)

        def hecho(x, r):
            try:
                self.poner_fondo(x.open_finish(r).get_path())
            except GLib.Error:
                pass
        dlg.open(self, None, hecho)

    def probar(self):
        self.ahora()
        # Un instante para que Wayfire lea los cambios
        GLib.timeout_add(350, lambda: Prueba(self.get_application()).present() and False)


class Prueba(Adw.ApplicationWindow):
    """Ventana que enseña las animaciones: se abre, se minimiza, vuelve y se cierra."""

    def __init__(self, app):
        super().__init__(application=app, title="Lucea en movimiento", default_width=560, default_height=380)
        conf = nucleo.cargar()
        e = conf["estilos"][conf["estilo"]]
        texto = "  ·  ".join(f"{t}: {nucleo.ANIMACIONES[e[k]][0]}" for t, k in
                             (("Abrir", "abrir"), ("Minimizar", "minimizar"), ("Cerrar", "cerrar")))
        v = Adw.ToolbarView()
        v.add_top_bar(Adw.HeaderBar())
        v.set_content(Adw.StatusPage(icon_name="view-reveal-symbolic", title=nucleo.ESTILOS[conf["estilo"]], description=texto))
        self.set_content(v)
        GLib.timeout_add(1500, lambda: self.minimize() and False)
        GLib.timeout_add(3300, self.volver)
        GLib.timeout_add(5000, lambda: self.close() and False)

    def volver(self):
        try:
            wf = nucleo.Wayfire()
            for w in wf.ventanas():
                if w["title"] == self.get_title():
                    wf.pedir("wm-actions/set-minimized", view_id=w["id"], state=False)
        except (OSError, KeyError, ValueError) as e:
            print("Prueba:", e, flush=True)
        return False


class App(Adw.Application):
    def __init__(self, prueba):
        super().__init__(application_id="es.lucea.Prueba" if prueba else "es.lucea.Ajustes",
                         flags=Gio.ApplicationFlags.DEFAULT_FLAGS)
        self.prueba = prueba

    def do_activate(self):
        v = self.get_active_window() or (Prueba if self.prueba else Ajustes)(self)
        v.present()


if __name__ == "__main__":
    sys.exit(App("--prueba" in sys.argv).run([sys.argv[0]]))
