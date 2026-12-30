"""Física de Lucea Shell: los mismos muelles que Vidra Launcher y Vidra Keyboard.

  - Fisica: los números de una pulsación (gota, luz o ensanchado). Sin GTK, se puede probar aparte.
  - Vivo: envoltorio que da esa respuesta a cualquier botón, con onda hacia los vecinos.
  - PanelVivo: panel que nace de lo que se ha pulsado y vuelve a ello al cerrarse.

En reposo nada pide fotogramas: solo hay trabajo mientras algo se mueve.
"""
import math
import weakref

USUAL = .65


class Aspecto:
    """Lo que comparten todas las piezas. Lo rellena la shell al cambiar la configuración."""
    estilo = "liquido"
    fuerza = USUAL          # expresividad, de 0 a 1
    panel = (20, 40, 50, .3)  # color del panel: r, g, b de 0 a 255 y opacidad
    degradado = ()          # paradas (sitio, color, opacidad) del cristal, o vacío si es liso
    deg_forma = "diagonal"
    trama = 0.0             # fuerza de los puntos del fondo, en el estilo Puntos
    marca = (239, 51, 41)
    texto = (244, 244, 241)
    radio = 24
    acento = (120, 220, 240)
    luz = None              # color fijo de la luz de Blur, o None para la de Galaxy
    luz_toque = 1.0
    quieto = False          # la persona ha pedido menos animaciones


GALAXY = [(180, 140, 255), (108, 140, 255), (63, 169, 255), (55, 214, 192)]


def galaxy(x):
    """Color de la luz según la zona de la pantalla, de 0 a 1 a lo ancho."""
    x = min(.999, max(0, x)) * 3
    a, b, t = GALAXY[int(x)], GALAXY[int(x) + 1], x - int(x)
    return tuple(p + (q - p) * t for p, q in zip(a, b))


# Letras de luces, de cinco por siete. Solo las que hacen falta en la barra
LUCES = {
    "0": "01110 10001 10001 10001 10001 10001 01110", "1": "00100 01100 00100 00100 00100 00100 01110",
    "2": "01110 10001 00001 00110 01000 10000 11111", "3": "11110 00001 00001 01110 00001 00001 11110",
    "4": "00010 00110 01010 10010 11111 00010 00010", "5": "11111 10000 11110 00001 00001 10001 01110",
    "6": "01110 10000 10000 11110 10001 10001 01110", "7": "11111 00001 00010 00010 00100 00100 00100",
    "8": "01110 10001 10001 01110 10001 10001 01110", "9": "01110 10001 10001 01111 00001 00001 01110",
    ":": "0 0 1 0 1 0 0", "L": "10000 10000 10000 10000 10000 10000 11111",
    "u": "0000 0000 1001 1001 1001 1001 0111", "c": "0000 0000 0111 1000 1000 1000 0111",
    "e": "00000 00000 01110 10001 11111 10000 01110", "a": "00000 00000 01110 00001 01111 10001 01111",
}


def luces(texto):
    """Columna, fila y letra de cada luz encendida, y cuántas columnas ocupa todo."""
    sal, x = [], 0
    for letra in texto:
        filas = LUCES[letra].split()
        sal += [(x + i, j, letra) for j, fila in enumerate(filas) for i, v in enumerate(fila) if v == "1"]
        x += len(filas[0]) + 1
    return sal, max(0, x - 1)


class Muelle:
    def __init__(self, valor=0.0, amort=.8, rigidez=500.0):
        self.v, self.vel, self.meta = valor, 0.0, valor
        self.amort, self.rigidez = amort, rigidez

    def ir(self, meta, amort=None, rigidez=None, impulso=None):
        self.meta = meta
        if amort is not None:
            self.amort = amort
        if rigidez is not None:
            self.rigidez = rigidez
        if impulso is not None:
            self.vel = impulso
        if Aspecto.quieto:
            self.v, self.vel = meta, 0.0

    def paso(self, ms):
        """Avanza y dice si sigue moviéndose."""
        c = 2 * self.amort * math.sqrt(self.rigidez)
        while ms > 0:
            dt = min(4.0, ms) / 1000
            ms -= 4
            self.vel += (self.rigidez * (self.meta - self.v) - c * self.vel) * dt
            self.v += self.vel * dt
        if abs(self.v - self.meta) < .002 and abs(self.vel) < .03:
            self.v, self.vel = self.meta, 0.0
            return False
        return True


class Fisica:
    """Una pulsación. Los números vienen de Press.kt, del launcher."""

    def __init__(self, alcance=60):
        self.alcance = alcance
        self.pulsado = False
        self.vida = self.hasta = 0.0
        self.sx = self.sy = 1.0
        self.vsx = self.vsy = self.a = self.va = 0.0
        self.p = self.vp = 0.0
        self.mx = self.my = self.vmx = self.vmy = 0.0
        self.brillo = 0.0
        self.dedo = (.5, .5)   # de 0 a 1 dentro del botón
        self.callado = False

    def bajar(self, x, y):
        f = Aspecto.fuerza
        self.pulsado, self.vida, self.hasta, self.dedo, self.callado = True, 0.0, 0.0, (x, y), False
        if Aspecto.estilo == "liquido":
            self.vsx += 5 * f
            self.vsy -= 4.5 * f
        elif Aspecto.estilo == "blur":
            self.vp += (10 + 10 * f) * self.mueve
        else:
            self.vp += 9 * f

    def subir(self):
        if self.pulsado:
            self.pulsado = False
            # Un toque muy corto también se tiene que ver
            self.hasta = max(self.vida, 90)

    def posar(self):
        """Llegada de algo que se acaba de desplegar: se pasa un poco y vuelve."""
        f = Aspecto.fuerza
        self.pulsado, self.callado, self.dedo, self.vida, self.hasta = False, True, (.5, .5), 0.0, 110.0
        if Aspecto.estilo == "liquido":
            self.vsx += 5 * f
            self.vsy += 4 * f
        elif Aspecto.estilo == "blur":
            self.hasta = 0.0
            self.vp -= 22 * self.mueve
        else:
            self.vp += 9 * f

    @property
    def mueve(self):
        return min(1.0, Aspecto.fuerza * 5)

    def paso(self, ms):
        f = Aspecto.fuerza
        self.vida += ms
        si = self.pulsado or self.vida < self.hasta
        meta = 1.0 if si else 0.0
        resto = ms
        while resto > 0:
            dt = min(4.0, resto) / 1000
            resto -= 4
            if Aspecto.estilo == "liquido":
                z = .72 - .40 * f
                self.vsx += (1050 * ((1 + .17 * f / USUAL if si else 1) - self.sx) - 2 * 32.4 * z * self.vsx) * dt
                self.sx += self.vsx * dt
                self.vsy += (760 * ((1 + .15 * f / USUAL if si else 1) - self.sy) - 2 * 27.6 * z * self.vsy) * dt
                self.sy += self.vsy * dt
                self.va += ((1100 * (1 - self.a) - 66 * self.va) if si else (-420 * self.a - 41 * self.va)) * dt
                self.a += self.va * dt
            else:
                luz = Aspecto.estilo == "blur"
                blando = .95 - (.66 if luz else .58) * f
                self.vp += ((1700 if si else 640) * (meta - self.p) - 2 * (41.2 if si else 25.3) * blando * self.vp) * dt
                self.p += self.vp * dt
                if luz:
                    calma = 60 * (.95 - .6 * f)
                    tx, ty = ((self.dedo[0] * 2 - 1, self.dedo[1] * 2 - 1) if si else (0, 0))
                    self.vmx += (900 * (tx - self.mx) - calma * self.vmx) * dt
                    self.mx += self.vmx * dt
                    self.vmy += (900 * (ty - self.my) - calma * self.vmy) * dt
                    self.my += self.vmy * dt
        self.brillo = 0.0 if self.callado else 1.0 if si else max(0.0, self.brillo - ms / 380)
        if Aspecto.estilo == "liquido":
            vivo = (si or self.a > .01 or abs(self.sx - 1) + abs(self.sy - 1) > .004 or abs(self.vsx) + abs(self.vsy) > .08)
        else:
            vivo = (si or self.brillo > 0 or abs(self.p) > .004 or abs(self.vp) > .05
                    or abs(self.mx) + abs(self.my) > .01 or abs(self.vmx) + abs(self.vmy) > .1)
        if not vivo:
            self.sx = self.sy = 1.0
            self.vsx = self.vsy = self.a = self.va = self.p = self.vp = 0.0
            self.mx = self.my = self.vmx = self.vmy = self.brillo = 0.0
        return vivo

    def suave(self, lado):
        """Lo grande se mueve lo mismo en milímetros que lo pequeño, no en proporción."""
        return min(1.0, self.alcance / max(1.0, lado))

    def escala(self, w, h):
        f, e = Aspecto.fuerza, Aspecto.estilo
        if e == "liquido":
            x, y = self.sx - 1, self.sy - 1
        elif e == "blur":
            v = max(-.10, min(.10, self.vp * .0035 * f))
            hundido = (.05 + .13 * f) * self.p * self.mueve
            x, y = v - hundido, -v - hundido
        elif e == "puntos":
            # Se hunde recto, como una tecla
            x = y = -(.03 + .11 * f) * self.p * self.mueve
        else:
            x = (.12 + .32 * f) * .62 * self.p * self.mueve
            y = (.02 + .05 * f) * 2 * self.p * self.mueve
        return max(.3, 1 + self.suave(w) * x), max(.3, 1 + self.suave(h) * y)

    def desliz(self, w, h):
        """En Blur, además, el botón se va un poco hacia donde se toca."""
        if Aspecto.estilo != "blur":
            return 0.0, 0.0
        d = (1.5 + 3.5 * Aspecto.fuerza) * self.mueve
        return self.mx * d * self.suave(w), self.my * d * self.suave(h)

    def cantidad(self):
        return 0.0 if self.callado else max(0.0, min(1.0, self.a if Aspecto.estilo == "liquido" else self.p))


try:
    import gi
    gi.require_version("Gtk", "4.0")
    gi.require_version("Gsk", "4.0")
    gi.require_version("Graphene", "1.0")
    from gi.repository import Gdk, GLib, Graphene, Gsk, Gtk
except (ImportError, ValueError):   # para probar los números sin GTK
    Gtk = None


if Gtk:
    def punto(x, y):
        return Graphene.Point().init(x, y)

    def rect(x, y, w, h):
        return Graphene.Rect().init(x, y, max(0.0, w), max(0.0, h))

    def color(c, alfa):
        r = Gdk.RGBA()
        r.red, r.green, r.blue, r.alpha = c[0] / 255, c[1] / 255, c[2] / 255, max(0.0, min(1.0, alfa))
        return r

    def redondo(r, radio):
        x = Gsk.RoundedRect()
        x.init_from_rect(r, max(0.0, min(radio, r.get_width() / 2, r.get_height() / 2)))
        return x

    def mancha(s, zona, x, y, radio, c, fuerza):
        """Luz suave que se apaga hacia fuera."""
        paradas = []
        for donde, cuanto in ((0, 1), (.45, .46), (1, 0)):
            p = Gsk.ColorStop()
            p.offset, p.color = donde, color(c, fuerza * cuanto)
            paradas.append(p)
        s.append_radial_gradient(zona, punto(x, y), radio, radio, 0, 1, paradas)

    def cristal(s, marco, vis):
        """Fondo de un panel: liso o con su degradado, que se estira con él igual que el de la hoja de estilos."""
        if not Aspecto.degradado:
            s.append_color(color(Aspecto.panel[:3], Aspecto.panel[3] * vis), marco)
            if Aspecto.trama:
                p0, p1, p2 = Gsk.ColorStop(), Gsk.ColorStop(), Gsk.ColorStop()
                fuerza = .30 * Aspecto.trama * vis
                p0.offset, p0.color = 0, color(Aspecto.texto, fuerza)
                p1.offset, p1.color = .66, color(Aspecto.texto, fuerza)
                p2.offset, p2.color = 1, color(Aspecto.texto, 0)
                pieza = rect(marco.get_x(), marco.get_y(), 8, 8)
                s.push_repeat(marco, pieza)
                s.append_radial_gradient(pieza, punto(marco.get_x() + 4, marco.get_y() + 4), 1.2, 1.2, 0, 1, [p0, p1, p2])
                s.pop()
            return
        paradas = []
        for u, c, a in Aspecto.degradado:
            p = Gsk.ColorStop()
            p.offset, p.color = u, color(c, a * vis)
            paradas.append(p)
        w, h = max(1.0, marco.get_width()), max(1.0, marco.get_height())
        cx, cy = marco.get_x() + w / 2, marco.get_y() + h / 2
        if Aspecto.deg_forma == "centro":
            s.append_radial_gradient(marco, punto(cx, cy), w * .7071, h * .7071, 0, 1, paradas)
            return
        dx, dy = 0.0, h / 2
        if Aspecto.deg_forma == "diagonal":
            k = w * h / (w * w + h * h)
            dx, dy = h * k, w * k
        s.append_linear_gradient(marco, punto(cx - dx, cy - dy), punto(cx + dx, cy + dy), paradas)

    class Animado:
        """Pone en marcha el reloj de fotogramas solo mientras avanzar() diga que queda movimiento."""
        reloj = 0
        ultimo = 0

        def mover(self):
            if not self.reloj:
                self.ultimo = 0
                self.reloj = self.add_tick_callback(self._cuadro)

        def _cuadro(self, _w, clock):
            ahora = clock.get_frame_time()
            ms = 8.0 if not self.ultimo else max(1.0, min(40.0, (ahora - self.ultimo) / 1000))
            self.ultimo = ahora
            sigue = self.avanzar(ms)
            self.queue_draw()
            if not sigue:
                self.reloj = 0
            return GLib.SOURCE_CONTINUE if sigue else GLib.SOURCE_REMOVE

    class Vivo(Gtk.Box, Animado):
        """Envuelve un botón y lo mueve entero: su fondo, su icono y su texto."""
        __gtype_name__ = "LuceaVivo"
        todos = weakref.WeakSet()

        def __init__(self, hijo, radio=14, ondas=True, alcance=60, apoyo=(.5, .5), brilla=True):
            super().__init__()
            self.append(hijo)
            hijo.set_hexpand(True)
            self.hijo, self.radio, self.ondas, self.apoyo, self.brilla = hijo, radio, ondas, apoyo, brilla
            self.fis = Fisica(alcance)
            self.lupa = Muelle(1.0, .72, 420)
            self.llegada = Muelle(1.0, .76, 560)
            self.tarda = 0.0
            self.golpes = []
            self.encima = Muelle(0.0, 1.0, 300)
            self.raton = (0.0, 0.0)
            self.add_css_class("pieza")
            Vivo.todos.add(self)
            m = Gtk.EventControllerMotion()
            m.connect("enter", self._entra)
            m.connect("motion", self._entra)
            m.connect("leave", lambda *_: (self.encima.ir(0.0), self.fis.subir(), self.mover()))
            self.add_controller(m)
            # El propio botón dice cuándo está pulsado: con ratón, con el dedo o con el teclado
            hijo.connect("state-flags-changed", self._estado)

        def _entra(self, _c, x, y):
            self.raton = (x, y)
            if Aspecto.estilo == "blur" and self.brilla:
                self.encima.ir(1.0)
                self.mover()

        def _estado(self, hijo, antes):
            pulsado = bool(hijo.get_state_flags() & Gtk.StateFlags.ACTIVE)
            if pulsado == bool(antes & Gtk.StateFlags.ACTIVE):
                return
            if pulsado:
                w, h = max(1, self.get_width()), max(1, self.get_height())
                x, y = self.raton if self.raton != (0.0, 0.0) else (w / 2, h / 2)
                self.fis.bajar(min(1, max(0, x / w)), min(1, max(0, y / h)))
                if self.ondas:
                    self._onda()
            else:
                self.fis.subir()
            self.mover()

        def _onda(self):
            """Empuja un poco a los que tiene cerca, como las teclas vecinas del teclado."""
            raiz = self.get_root()
            ok, yo = self.compute_point(raiz, punto(self.get_width() / 2, self.get_height() / 2))
            if not ok:
                return
            for v in list(Vivo.todos):
                if v is self or not v.ondas or not v.get_mapped() or v.get_root() is not raiz:
                    continue
                ok, el = v.compute_point(raiz, punto(v.get_width() / 2, v.get_height() / 2))
                dx, dy = el.x - yo.x, el.y - yo.y
                d = math.hypot(dx, dy)
                if ok and 1 < d < 180:
                    v.golpes = v.golpes[-2:] + [[dx / d, dy / d, d, 0.0]]
                    v.mover()

        def entrar(self, tarda=0.0):
            """Aparece en su sitio con un muelle, después de tardar esos milisegundos."""
            self.llegada.v, self.llegada.vel, self.tarda = 0.0, 4.0, tarda
            self.llegada.ir(1.0, impulso=4.0)
            self.mover()

        def acercar(self, tam):
            if abs(self.lupa.meta - tam) > .003:
                self.lupa.ir(tam)
                self.mover()

        def avanzar(self, ms):
            sigue = self.fis.paso(ms)
            if self.tarda > 0:
                self.tarda -= ms
                sigue = True
            else:
                sigue = self.llegada.paso(ms) or sigue
            sigue = self.lupa.paso(ms) or sigue
            sigue = self.encima.paso(ms) or sigue
            for g in self.golpes:
                g[3] += ms
            self.golpes = [g for g in self.golpes if g[3] < 460]
            return sigue or bool(self.golpes)

        def do_snapshot(self, s):
            w, h = self.get_width(), self.get_height()
            ex, ey = self.fis.escala(w, h)
            dx, dy = self.fis.desliz(w, h)
            for ux, uy, d, edad in self.golpes:
                t = edad - d * .85
                if t > 0:
                    f = (1 - d / 180) * math.exp(-t / 92) * math.sin(t * .025) * 5.5 * Aspecto.fuerza
                    dx, dy = dx + ux * f, dy + uy * f
            ll = self.llegada.v
            if ll != 1:
                ex, ey, dy = ex * max(.05, .55 + .45 * ll), ey * max(.05, .55 + .45 * ll), dy + (1 - ll) * 30
            z = self.lupa.v
            ax, ay = w * self.apoyo[0], h * self.apoyo[1]
            s.save()
            s.translate(punto(ax + dx, ay + dy))
            s.scale(z, z)
            s.translate(punto(w / 2 - ax, h / 2 - ay))
            s.scale(ex, ey)
            s.translate(punto(-w / 2, -h / 2))
            opaco = max(0.0, min(1.0, ll * 1.4))
            if opaco < 1:
                s.push_opacity(opaco)
            self.snapshot_child(self.hijo, s)
            self._luz(s, w, h)
            if opaco < 1:
                s.pop()
            s.restore()

        def _matriz(self, s, w, h, x, y, n, resto):
            """Una matriz de luces: se encienden bajo el dedo y una onda las recorre al soltar."""
            paso = max(7.0, math.sqrt(w * h / 420))
            onda = (1 - resto) * math.hypot(w, h) * 1.15 if not self.fis.pulsado else 0.0
            for j in range(int(h / paso) + 1):
                for i in range(int(w / paso) + 1):
                    px, py = (i + .5) * paso, (j + .5) * paso
                    d = math.hypot(px - x, py - y)
                    f = n * math.exp(-(d / 26) ** 2) + resto * math.exp(-((d - onda) / 9) ** 2)
                    if f > .06:
                        s.append_color(color(Aspecto.marca, min(1.0, f)), rect(px - 1.4, py - 1.4, 2.8, 2.8))

        def _luz(self, s, w, h):
            n, resto, cerca = self.fis.cantidad(), self.fis.brillo, self.encima.v
            if not self.brilla or (n <= .01 and resto <= .01 and cerca <= .01):
                return
            zona = rect(0, 0, w, h)
            s.push_rounded_clip(redondo(zona, self.radio))
            alcance = min(120, max(44, min(w, h) * 1.1))
            x, y = self.fis.dedo[0] * w, self.fis.dedo[1] * h
            if Aspecto.estilo == "liquido":
                mancha(s, zona, x, y, alcance, (255, 255, 255), .30 * n)
            elif Aspecto.estilo == "blur":
                raiz = self.get_root()
                ok, p = self.compute_point(raiz, punto(w / 2, h / 2)) if raiz else (False, None)
                tinte = Aspecto.luz or galaxy(p.x / max(1, raiz.get_width()) if ok else .5)
                f = Aspecto.luz_toque
                if cerca > .01:
                    mancha(s, zona, self.raton[0], self.raton[1], alcance * 1.15, tinte, min(.9, .34 * cerca * f))
                mancha(s, zona, x, y, alcance, tinte, min(.95, .55 * f * resto * resto))
                mancha(s, zona, x, y, alcance, (255, 255, 255), min(.4, .26 * n * f))
            elif Aspecto.estilo == "puntos":
                self._matriz(s, w, h, x, y, n, resto)
            else:
                s.append_color(color(Aspecto.acento, .30 * n), zona)
            s.pop()

    class Matriz(Gtk.Widget):
        """Texto hecho de luces, con los dos puntos en el color de señalar."""
        __gtype_name__ = "LuceaMatriz"
        PASO, LUZ = 3, 2

        def __init__(self, texto=""):
            super().__init__(valign=Gtk.Align.CENTER, accessible_role=Gtk.AccessibleRole.IMG)
            self.texto = None
            self.set_text(texto)

        def set_text(self, texto):
            if texto != self.texto:
                self.texto = texto
                self.puntos, self.columnas = luces(texto)
                self.update_property([Gtk.AccessibleProperty.LABEL], [texto])
                self.queue_resize()

        def do_measure(self, orientacion, _para):
            n = (self.columnas if orientacion == Gtk.Orientation.HORIZONTAL else 7) * self.PASO
            return n, n, -1, -1

        def do_snapshot(self, s):
            tinta, marca = self.get_color(), color(Aspecto.marca, 1)
            for i, j, letra in self.puntos:
                s.append_color(marca if letra == ":" else tinta, rect(i * self.PASO, j * self.PASO, self.LUZ, self.LUZ))

    class PanelVivo(Gtk.Box, Animado):
        """Panel de cristal que sale de un origen y vuelve a él. El contenido viaja dentro."""
        __gtype_name__ = "LuceaPanelVivo"

        def __init__(self, contenido):
            super().__init__()
            self.append(contenido)
            contenido.set_hexpand(True)
            self.contenido = contenido
            self.crece = Muelle(0.0, .78, 480)
            self.fis = Fisica(110)
            self.origen = None      # (x, y, ancho, alto) respecto a este panel
            self.abierto = False
            self.al_irse = None
            self.posado = True
            self.al_llegar = None

        def abrir(self, origen=None, al_llegar=None):
            """origen puede ser una función, por si el sitio aún no se conoce."""
            self.origen, self.abierto, self.al_irse, self.posado = origen, True, None, False
            self.al_llegar = al_llegar
            self.crece.ir(1.0, .78, 480, max(self.crece.vel, 5.0))
            self.mover()

        def cerrar(self, al_irse=None):
            self.abierto, self.al_irse = False, al_irse
            self.crece.ir(0.0, 1.0, 1000)
            if Aspecto.quieto:
                self.crece.v = 0.0
            self.mover()

        def avanzar(self, ms):
            sigue = self.crece.paso(ms)
            if self.abierto and not self.posado and self.crece.v > .93:
                self.posado = True
                self.fis.posar()
                if self.al_llegar:
                    self.al_llegar()
            sigue = self.fis.paso(ms) or sigue
            if not self.abierto and self.crece.v < .01:
                self.crece.v = self.crece.vel = 0.0
                irse, self.al_irse = self.al_irse, None
                if irse:
                    GLib.idle_add(lambda: irse() and False)
                return False
            return sigue

        def _contorno(self, w, h):
            t = max(0.0, self.crece.v)
            o = self.origen() if callable(self.origen) else self.origen
            x0, y0, w0, h0 = o or (w / 2 - 20, h / 2 - 20, 40, 40)
            x, y, an, al = x0 * (1 - t), y0 * (1 - t), w0 + (w - w0) * t, h0 + (h - h0) * t
            ex, ey = self.fis.escala(an, al)
            r0 = min(w0, h0) / 2
            radio = r0 + (Aspecto.radio - r0) * min(1.0, t)
            return x - an * (ex - 1) / 2, y - al * (ey - 1) / 2, an * ex, al * ey, radio

        def do_snapshot(self, s):
            w, h, t = self.get_width(), self.get_height(), self.crece.v
            if t <= .001 or not w or not h:
                return
            x, y, an, al, radio = self._contorno(w, h)
            marco = rect(x, y, an, al)
            s.push_rounded_clip(redondo(marco, radio))
            # Junto a su origen se desvanece, para no taparlo de golpe
            cristal(s, marco, min(1.0, t * 5))
            ve = max(0.0, min(1.0, (t - .35) / .4))
            if ve > 0:
                # El contenido viaja con el cristal y aparece cuando ya hay sitio para leerlo
                if ve < 1:
                    s.push_opacity(ve)
                s.save()
                s.translate(punto(x, y))
                s.scale(an / w, al / h)
                self.snapshot_child(self.contenido, s)
                s.restore()
                if ve < 1:
                    s.pop()
            s.pop()
