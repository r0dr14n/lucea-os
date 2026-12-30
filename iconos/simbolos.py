"""Símbolos de una tinta (barra, botones y menús), en una caja de 16 píxeles.

Cada dibujo se escribe una vez y cada estilo lo resuelve a su manera:
  Líquido   línea fina y hueco por dentro, como el borde del cristal.
  Blur      línea con una capa esmerilada dentro.
  Material  figura llena, con los detalles calados.
  Puntos    línea muy fina de cortes rectos, y lo apagado, a puntos.
  Esencia   como Blur, con la línea más fina.
Se guardan como figuras rellenas, porque GTK recolorea el relleno y no todas sus versiones entienden los trazos.
"""
import math

from shapely import affinity
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

GRUESO = {"liquido": 1.45, "blur": 1.6, "material": 1.75, "puntos": 1.15, "esencia": 1.4}


def arco(x, y, r, desde, hasta, ry=None):
    """Grados desde arriba, en el sentido del reloj."""
    n = max(8, int(abs(hasta - desde) / 5))
    return [(x + r * math.sin(math.radians(desde + (hasta - desde) * i / n)),
             y - (ry or r) * math.cos(math.radians(desde + (hasta - desde) * i / n))) for i in range(n + 1)]


def caja(x, y, w, h, r=2.0):
    r = min(r, w / 2 - .01, h / 2 - .01)
    return box(x + r, y + r, x + w - r, y + h - r).buffer(r, quad_segs=10)


def disco(x, y, r):
    return Point(x, y).buffer(r, quad_segs=20)


def poli(*pts, r=1.0):
    """Polígono de esquinas redondas que no crece."""
    p = Polygon(pts)
    return p.buffer(-r).buffer(r, quad_segs=10) if r else p


class T:
    def __init__(self, est):
        self.est, self.w = est, GRUESO[est]
        self.solido, self.suave, self.hueco = [], [], []

    def linea(self, *pts, w=None):
        self.solido.append(self.raya(pts, w))
        return self

    def raya(self, pts, w=None):
        # En Puntos, los trazos se cortan rectos; las curvas de muchos tramos siguen siendo suaves
        if self.est == "puntos":
            return LineString(pts).buffer(min(w or self.w, self.w) / 2, cap_style="square", join_style="mitre", mitre_limit=3)
        return LineString(pts).buffer((w or self.w) / 2, quad_segs=8)

    def figura(self, g):
        self.solido.append(g)
        return self

    def tenue(self, *pts, w=None):
        """Parte apagada: un nivel que no se alcanza."""
        if self.est == "puntos":
            l = LineString(pts)
            n = max(2, round(l.length / 1.9))
            self.solido += [l.interpolate(i / n, normalized=True).buffer(.42) for i in range(n + 1)]
        else:
            self.suave.append(self.raya(pts, w))
        return self

    def cuerpo(self, g):
        if self.est == "material":
            self.solido.append(g)
        else:
            self.solido.append(g.difference(g.buffer(-self.w)))
            if self.est in ("blur", "esencia"):
                self.suave.append(g)
        return self

    def detalle(self, g, w=None):
        """Va sobre un cuerpo: calado en Material, dibujado en los demás."""
        if isinstance(g, list):
            g = self.raya(g, w)
        (self.hueco if self.est == "material" else self.solido).append(g)
        return self

    def quitar(self, g):
        self.hueco.append(g)
        return self

    def barra(self):
        """Tachado en diagonal, con aire alrededor."""
        l = LineString([(2.6, 2.6), (13.4, 13.4)])
        h = l.buffer(self.w / 2 + 1.1)
        self.solido = [s.difference(h) for s in self.solido] + [l.buffer(self.w / 2, quad_segs=8)]
        self.suave = [s.difference(h) for s in self.suave]
        return self

    def svg(self):
        hueco = unary_union(self.hueco) if self.hueco else Polygon()
        s = unary_union(self.solido).difference(hueco)
        t = unary_union(self.suave).difference(s).difference(hueco) if self.suave else Polygon()
        # Un trazo grueso puede asomar un poco: se encoge lo justo para que quepa
        x0, y0, x1, y1 = unary_union([s, t]).bounds
        fuera = max(-x0, -y0, x1 - 16, y1 - 16)
        assert fuera < .9, (x0, y0, x1, y1)
        if fuera > 0:
            s, t = (affinity.scale(g, 8 / (8 + fuera), 8 / (8 + fuera), origin=(8, 8)) for g in (s, t))
        c = "".join(f'<path d="{trazo(g)}" fill="#222222" fill-rule="evenodd"{o}/>' for g, o in
                    ((t, ' fill-opacity="0.35"'), (s, "")) if not g.is_empty)
        return f'<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 16 16">{c}</svg>\n'


def trazo(g):
    g = g.simplify(.012)
    d = ""
    for p in getattr(g, "geoms", [g]):
        if p.geom_type == "Polygon" and p.area > .01:
            for a in (p.exterior, *p.interiors):
                d += "M" + "L".join(f"{x:.2f} {y:.2f}" for x, y in list(a.coords)[:-1]) + "Z"
    return d


# ------------------------------------------------------------ piezas que se repiten

def flecha(t, giro):
    pts = [affinity.rotate(LineString([(10, 3), (5, 8), (10, 13)]), giro, origin=(8, 8))]
    return t.linea(*pts[0].coords)


def wifi(t, n):
    for i, r in enumerate((3.9, 7.4, 10.9)):
        (t.linea if n > i + 1 else t.tenue)(*arco(8, 13, r, -43, 43))
    (t.figura if n else t.suave.append)(disco(8, 12.7, 1.35))
    return t


def altavoz(t, n):
    t.cuerpo(poli((1, 5.4), (4, 5.4), (8.2, 1.7), (8.2, 14.3), (4, 10.6), (1, 10.6), r=.7))
    for i, r in enumerate((2.6, 5.3)):
        if n > i:
            t.linea(*arco(8.6, 8, r, 42, 138))
        elif n:
            t.tenue(*arco(8.6, 8, r, 42, 138))
    return t


def bateria(t, n, carga=False):
    t.figura(caja(14.2, 6, 1.5, 4, .7))
    c = caja(.6, 3.6, 13, 8.8, 2.6)
    t.solido.append(c.difference(c.buffer(-1.2)))
    if n:
        t.figura(caja(2.5, 5.5, max(1.4, 9.2 * n / 100), 5, 1.1))
    if carga:
        rayo = poli((8.3, 1.2), (3.9, 8.9), (6.7, 8.9), (5.9, 14.8), (10.4, 7.1), (7.6, 7.1), r=.3)
        t.quitar(rayo.buffer(.8))
        t.svg_extra = rayo
    return t


def engranaje(t):
    n = 8 * 20
    g = Polygon([(8 + r * math.sin(a), 8 - r * math.cos(a)) for a, r in
                 ((2 * math.pi * i / n, 6.6 + .75 * max(-1, min(1, 2 * math.cos(16 * math.pi * i / n)))) for i in range(n))])
    if t.est == "material":
        return t.figura(g).quitar(disco(8, 8, 2.5))
    t.cuerpo(g)
    return t.figura(disco(8, 8, 2.9).difference(disco(8, 8, 2.9 - t.w)))


def carpeta(t):
    return t.cuerpo(unary_union([caja(1, 4.2, 14, 9.6, 2.2), caja(1, 2.4, 6.4, 6, 1.8)]))


def pagina(t):
    return t.cuerpo(caja(2.6, 1, 10.8, 14, 2.4))


def lapiz(t):
    return t.cuerpo(affinity.rotate(poli((6, 1), (10, 1), (10, 12), (8, 15.4), (6, 12), r=.6), 45, origin=(8, 8)))


def luna():
    return disco(7.6, 8.4, 6.6).difference(disco(10.8, 5.6, 5.3)).buffer(-.35).buffer(.35)


def escudo(t):
    return t.cuerpo(Polygon([(8, .9), (13.9, 3), (13.9, 7.8), (12.6, 11.2), (8, 15.1), (3.4, 11.2), (2.1, 7.8), (2.1, 3)]).buffer(-.9).buffer(.9))


def campana(t):
    t.cuerpo(Polygon([(1.9, 12), *arco(8, 6.2, 4.6, -90, 90, 4.9), (14.1, 12)]).buffer(-.5).buffer(.5))
    return t.linea((6.7, 14.6), (9.3, 14.6), w=1.4)


def persona(t):
    return t.cuerpo(disco(8, 4.7, 3.5)).cuerpo(Polygon([*arco(8, 15.2, 6.2, -90, 90, 5.6), (14.2, 15.2)]).buffer(-.3).buffer(.3))


def papelera(t):
    t.linea((2, 3.9), (14, 3.9)).linea((6.2, 1.6), (9.8, 1.6))
    return t.cuerpo(poli((3.3, 4.6), (12.7, 4.6), (11.9, 15), (4.1, 15), r=1.4)).detalle([(6.6, 7.6), (6.8, 12)], 1.2).detalle([(9.4, 7.6), (9.2, 12)], 1.2)


def lupa(t, mas=None):
    t.cuerpo(disco(6.7, 6.7, 5.7)).linea((10.9, 10.9), (14.4, 14.4), w=t.w + .3)
    if mas:
        t.detalle([(4.4, 6.7), (9, 6.7)])
    if mas == "+":
        t.detalle([(6.7, 4.4), (6.7, 9)])
    return t


def vuelta(t, giro=1):
    s = (lambda p: [(16 - x, y) for x, y in p]) if giro < 0 else list
    t.linea(*s(arco(8, 8.4, 5.7, 55, 330)))
    return t.figura(Polygon(s([(9.6, .4), (9.6, 7), (14.1, 3.7)])).buffer(.25) if False else Polygon(s([(14.6, 1.6), (14.6, 7.4), (8.9, 6.6)])).buffer(-.3).buffer(.55))


def cruz(t, g=3.4):
    return t.linea((g, g), (16 - g, 16 - g)).linea((16 - g, g), (g, 16 - g))


def redondo(t):
    return t.cuerpo(disco(8, 8, 7.1))


def mando(t):
    g = unary_union([caja(2.6, 3.4, 10.8, 6.8, 3.2), affinity.rotate(caja(.9, 4.6, 4.4, 9, 2.2), 14, origin=(3, 9)),
                     affinity.rotate(caja(10.7, 4.6, 4.4, 9, 2.2), -14, origin=(13, 9))]).buffer(.6).buffer(-.6)
    t.cuerpo(g.intersection(box(.1, 0, 15.9, 16)))
    return t.detalle([(5.2, 5.4), (5.2, 8.2)], 1.15).detalle([(3.8, 6.8), (6.6, 6.8)], 1.15).detalle(disco(10.1, 7.9, .8)).detalle(disco(11.8, 6, .8))


def altav_mic(t):
    return t.cuerpo(caja(5.2, .8, 5.6, 9, 2.8)).linea(*arco(8, 7.2, 5.3, 100, 260)).linea((8, 12.6), (8, 15))


def rotulo(t, g):
    return redondo(t).detalle(g) if not isinstance(g, list) or g else redondo(t)


def pulgar(t, *cosas):
    for c in cosas:
        t.detalle(*c) if isinstance(c, tuple) else t.detalle(c)
    return t


def ventana(t, *, lleno=True):
    return t.cuerpo(caja(1.4, 2, 13.2, 12, 2.6))


# nombre: (dibujo, otros nombres)
S = {
    "network-wireless-signal-excellent": (lambda t: wifi(t, 4), "network-wireless network-wireless-connected"),
    "network-wireless-signal-good": (lambda t: wifi(t, 3), ""),
    "network-wireless-signal-ok": (lambda t: wifi(t, 2), ""),
    "network-wireless-signal-weak": (lambda t: wifi(t, 1), ""),
    "network-wireless-signal-none": (lambda t: wifi(t, 0).figura(disco(8, 12.7, .8)), ""),
    "network-wireless-disabled": (lambda t: wifi(t, 4).barra(), "network-wireless-offline network-wireless-hardware-disabled"),
    "network-wireless-encrypted": (lambda t: t.linea(*arco(8, 6, 3.1, -90, 90), (11.1, 7.4)).linea((4.9, 6), (4.9, 7.4)).cuerpo(caja(2.6, 6.8, 10.8, 8.2, 2.2)).detalle(disco(8, 10.9, 1.15)),
                                   "system-lock-screen changes-prevent channel-secure"),
    "changes-allow": (lambda t: t.linea((4.9, 7.4), *arco(8, 4.6, 3.1, -90, 70)).cuerpo(caja(2.6, 6.8, 10.8, 8.2, 2.2)).detalle(disco(8, 10.9, 1.15)), "channel-insecure"),
    "network-wired": (lambda t: t.cuerpo(caja(4.9, .9, 6.2, 5, 1.5)).cuerpo(caja(.8, 10.4, 5.4, 4.7, 1.5)).cuerpo(caja(9.8, 10.4, 5.4, 4.7, 1.5))
                      .linea((8, 5.6), (8, 8.2)).linea((3.5, 10.8), (3.5, 8.2), (12.5, 8.2), (12.5, 10.8)), "network-transmit-receive network-workgroup"),
    "network-offline": (lambda t: S["network-wired"][0](t).barra(), "network-wired-disconnected network-error network-wired-offline"),
    "network-vpn": (lambda t: escudo(t).detalle([(5.6, 8), (7.4, 9.8), (10.6, 6)]), "security-high"),
    "bluetooth-active": (lambda t: t.linea((3.9, 4.8), (11.4, 11.1), (8, 14.4), (8, 1.6), (11.4, 4.9), (3.9, 11.2)), "bluetooth"),
    "bluetooth-disabled": (lambda t: t.linea((3.9, 4.8), (11.4, 11.1), (8, 14.4), (8, 1.6), (11.4, 4.9), (3.9, 11.2)).barra(), "bluetooth-disconnected"),
    "audio-volume-muted": (lambda t: altavoz(t, 0).linea((10.9, 5.9), (15, 10.1)).linea((15, 5.9), (10.9, 10.1)), ""),
    "audio-volume-low": (lambda t: altavoz(t, 1), ""),
    "audio-volume-medium": (lambda t: altavoz(t, 1.5), ""),
    "audio-volume-high": (lambda t: altavoz(t, 2), "audio-speakers multimedia-volume-control preferences-desktop-sound audio-volume-overamplified"),
    "audio-input-microphone": (altav_mic, "microphone-sensitivity-high microphone-sensitivity-medium"),
    "microphone-sensitivity-muted": (lambda t: altav_mic(t).barra(), "microphone-disabled"),
    "audio-headphones": (lambda t: t.linea((2.2, 10.5), *arco(8, 8, 5.8, -90, 90), (13.8, 10.5)).cuerpo(caja(1, 8.8, 4, 6.2, 1.8)).cuerpo(caja(11, 8.8, 4, 6.2, 1.8)), "audio-headset"),
    "system-shutdown": (lambda t: t.linea(*arco(8, 8.7, 5.9, 35, 325)).linea((8, 1.6), (8, 7.6)), ""),
    "system-reboot": (lambda t: vuelta(t), "view-refresh object-rotate-right"),
    "object-rotate-left": (lambda t: vuelta(t, -1), ""),
    "system-log-out": (lambda t: t.linea((6.2, 2), (3.8, 2), (2.2, 3.6), (2.2, 12.4), (3.8, 14), (6.2, 14)).linea((6.4, 8), (13.8, 8)).linea((10.7, 4.7), (14, 8), (10.7, 11.3)), "application-exit"),
    "emblem-system": (engranaje, "preferences-system applications-system"),
    "preferences-other": (lambda t: t.linea((1.6, 4.8), (14.4, 4.8)).linea((1.6, 11.2), (14.4, 11.2)).quitar(disco(10.4, 4.8, 3)).quitar(disco(5.6, 11.2, 3)), ""),
    "view-app-grid": (lambda t: [t.figura(disco(x, y, 1.55)) for x in (3, 8, 13) for y in (3, 8, 13)] and t, "view-grid"),
    "view-list": (lambda t: [t.linea((5.8, y), (14.2, y)).figura(disco(2.4, y, 1.1)) for y in (3.4, 8, 12.6)] and t, "view-list-bullet"),
    "open-menu": (lambda t: t.linea((2.2, 3.6), (13.8, 3.6)).linea((2.2, 8), (13.8, 8)).linea((2.2, 12.4), (13.8, 12.4)), ""),
    "view-more": (lambda t: t.figura(disco(8, 3, 1.5)).figura(disco(8, 8, 1.5)).figura(disco(8, 13, 1.5)), ""),
    "view-more-horizontal": (lambda t: t.figura(disco(3, 8, 1.5)).figura(disco(8, 8, 1.5)).figura(disco(13, 8, 1.5)), ""),
    "system-search": (lupa, "edit-find"),
    "zoom-in": (lambda t: lupa(t, "+"), ""),
    "zoom-out": (lambda t: lupa(t, "-"), ""),
    "input-gaming": (mando, "applications-games"),
    "input-keyboard": (lambda t: [t.detalle(disco(x, 6.6, .75)) for x in (4, 6.7, 9.3, 12)] and t.cuerpo(caja(.7, 3, 14.6, 10, 2.4)).detalle([(5.4, 10), (10.6, 10)], 1.3), "preferences-desktop-keyboard"),
    "input-mouse": (lambda t: t.cuerpo(caja(3.4, .8, 9.2, 14.4, 4.5)).detalle([(8, 4), (8, 6.4)]), ""),
    "video-display": (lambda t: t.cuerpo(caja(.8, 1.6, 14.4, 10, 2.3)).linea((5, 14.4), (11, 14.4)), "user-desktop computer preferences-desktop-display"),
    "weather-clear": (lambda t: t.cuerpo(disco(8, 8, 3.4)) and [t.linea(*[(8 + r * math.sin(math.radians(a)), 8 - r * math.cos(math.radians(a))) for r in (5.7, 7)], w=1.4) for a in range(0, 360, 45)] and t,
                      "display-brightness"),
    "weather-clear-night": (lambda t: t.cuerpo(luna()), "night-light"),
    "power-profile-performance": (lambda t: t.linea(*arco(8, 9.4, 6.4, -115, 115)).linea((8, 9.6), (11, 5.6)).figura(disco(8, 9.6, 1.5)), "speedometer"),
    "power-profile-balanced": (lambda t: t.linea(*arco(8, 9.4, 6.4, -115, 115)).linea((8, 9.6), (8, 4.8)).figura(disco(8, 9.6, 1.5)), ""),
    "power-profile-power-saver": (lambda t: t.cuerpo(Polygon([(2, 13), *arco(7.4, 7.6, 6, -100, 20, 6.2), (14.4, 1.6), (13.6, 8), (9.6, 12.8)]).buffer(-.6).buffer(.6)).detalle([(4.6, 11.4), (9.4, 6.4)]), ""),
    "object-select": (lambda t: t.linea((2.2, 8.6), (6.2, 12.6), (13.8, 3.8), w=t.w + .25), "emblem-ok emblem-default"),
    "checkbox-checked": (lambda t: redondo(t).detalle([(4.8, 8.2), (7.1, 10.5), (11.3, 5.8)]), "emblem-success"),
    "list-add": (lambda t: t.linea((8, 2.4), (8, 13.6)).linea((2.4, 8), (13.6, 8)), ""),
    "list-remove": (lambda t: t.linea((2.4, 8), (13.6, 8)), ""),
    "window-close": (cruz, ""),
    "window-minimize": (lambda t: t.linea((3.6, 11.6), (12.4, 11.6)), ""),
    "window-maximize": (lambda t: t.cuerpo(caja(3, 3, 10, 10, 2.4)), ""),
    "window-restore": (lambda t: t.linea((6.2, 2.7), (11.4, 2.7), (13.3, 4.6), (13.3, 9.8)).cuerpo(caja(2, 5.2, 8.8, 8.8, 2.2)), ""),
    "window-new": (lambda t: ventana(t).detalle([(8, 5.4), (8, 10.6)]).detalle([(5.4, 8), (10.6, 8)]), "tab-new"),
    "view-fullscreen": (lambda t: t.linea((9.6, 2.4), (13.6, 2.4), (13.6, 6.4)).linea((13.3, 2.7), (9.6, 6.4)).linea((6.4, 13.6), (2.4, 13.6), (2.4, 9.6)).linea((2.7, 13.3), (6.4, 9.6)), ""),
    "view-restore": (lambda t: t.linea((13.4, 6.6), (9.4, 6.6), (9.4, 2.6)).linea((9.7, 6.3), (13.6, 2.4)).linea((2.6, 9.4), (6.6, 9.4), (6.6, 13.4)).linea((6.3, 9.7), (2.4, 13.6)), ""),
    "sidebar-show": (lambda t: t.cuerpo(caja(.9, 2, 14.2, 12, 2.6)).detalle([(5.9, 2.6), (5.9, 13.4)], 1.3), ""),
    "go-previous": (lambda t: flecha(t, 0), "pan-start"), "go-next": (lambda t: flecha(t, 180), "pan-end"),
    "go-up": (lambda t: flecha(t, 90), "pan-up"), "go-down": (lambda t: flecha(t, -90), "pan-down"),
    "go-home": (lambda t: t.cuerpo(poli((8, .9), (15.2, 7), (13.4, 8.4), (13.4, 15), (2.6, 15), (2.6, 8.4), (.8, 7), r=.8)).detalle([(8, 11.4), (8, 14.2)], 2), "user-home"),
    "media-playback-start": (lambda t: t.cuerpo(poli((3.4, 1.2), (14.4, 8), (3.4, 14.8), r=1.2)), ""),
    "media-playback-pause": (lambda t: t.cuerpo(caja(2.8, 2, 4.2, 12, 1.6)).cuerpo(caja(9, 2, 4.2, 12, 1.6)), ""),
    "media-playback-stop": (lambda t: t.cuerpo(caja(2.8, 2.8, 10.4, 10.4, 2.4)), ""),
    "media-skip-forward": (lambda t: t.cuerpo(poli((2, 2), (11.4, 8), (2, 14), r=1)).linea((13.6, 3), (13.6, 13)), ""),
    "media-skip-backward": (lambda t: t.cuerpo(poli((14, 2), (4.6, 8), (14, 14), r=1)).linea((2.4, 3), (2.4, 13)), ""),
    "media-record": (lambda t: redondo(t).detalle(disco(8, 8, 3)), ""),
    "edit-copy": (lambda t: t.linea((3.4, 11), (2, 9.6), (2, 3.4), (3.4, 2), (9.6, 2), (11, 3.4)).cuerpo(caja(5, 5, 10, 10, 2.4)), ""),
    "edit-paste": (lambda t: t.cuerpo(caja(2, 2.4, 12, 12.8, 2.4)).detalle(caja(5, .8, 6, 3.6, 1.4)), ""),
    "edit-cut": (lambda t: t.linea((4.8, 10), (12, 1.6)).linea((11.2, 10), (4, 1.6)).cuerpo(disco(3.8, 12, 2.6)).cuerpo(disco(12.2, 12, 2.6)), ""),
    "edit-delete": (papelera, "user-trash user-trash-full"),
    "edit-clear": (lambda t: redondo(t).detalle([(5.6, 5.6), (10.4, 10.4)]).detalle([(10.4, 5.6), (5.6, 10.4)]), "process-stop"),
    "edit-clear-all": (lambda t: t.linea((2, 3.6), (14, 3.6)).linea((4, 8), (14, 8)).linea((6, 12.4), (14, 12.4)), ""),
    "edit-undo": (lambda t: t.linea((5.2, 1.9), (1.9, 5.2), (5.2, 8.5)).linea((2.3, 5.2), (9.6, 5.2), *arco(9.6, 9.4, 4.2, 0, 180), (5, 13.6)), ""),
    "edit-redo": (lambda t: t.linea((10.8, 1.9), (14.1, 5.2), (10.8, 8.5)).linea((13.7, 5.2), (6.4, 5.2), *arco(6.4, 9.4, 4.2, 0, -180), (11, 13.6)), ""),
    "document-edit": (lapiz, "edit"),
    "document-new": (lambda t: pagina(t).detalle([(8, 5.4), (8, 10.6)]).detalle([(5.4, 8), (10.6, 8)]), ""),
    "document-open": (carpeta, "folder folder-open"),
    "folder-new": (lambda t: carpeta(t).detalle([(8, 6.8), (8, 11.4)]).detalle([(5.7, 9.1), (10.3, 9.1)]), ""),
    "folder-documents": (lambda t: pagina(t).detalle([(5.6, 5.2), (10.4, 5.2)], 1.2).detalle([(5.6, 8), (10.4, 8)], 1.2).detalle([(5.6, 10.8), (8.4, 10.8)], 1.2), "text-x-generic x-office-document"),
    "folder-download": (lambda t: t.linea((8, 1.4), (8, 10)).linea((4.2, 6.6), (8, 10.4), (11.8, 6.6)).linea((2, 11), (2, 14.2), (14, 14.2), (14, 11)), "document-save emblem-downloads"),
    "document-send": (lambda t: t.linea((8, 10.4), (8, 1.9)).linea((4.2, 5.4), (8, 1.6), (11.8, 5.4)).linea((2, 11), (2, 14.2), (14, 14.2), (14, 11)), "send-to emblem-shared"),
    "folder-music": (lambda t: t.linea((5.6, 12), (5.6, 3.4), (13.4, 1.9), (13.4, 10.4)).cuerpo(disco(3.7, 12.4, 2.6)).cuerpo(disco(11.5, 10.9, 2.6)), "audio-x-generic emblem-music"),
    "folder-pictures": (lambda t: t.cuerpo(caja(.9, 1.9, 14.2, 12.2, 2.7)).detalle(disco(11.1, 5.6, 1.3)).detalle([(3, 11.4), (6.1, 7.4), (8.6, 10.2), (10.1, 8.9), (12.9, 11.6)]), "image-x-generic"),
    "folder-videos": (lambda t: t.cuerpo(caja(.9, 1.9, 14.2, 12.2, 2.7)).detalle(poli((6.2, 4.9), (11.2, 8), (6.2, 11.1), r=.5)), "video-x-generic"),
    "folder-publicshare": (lambda t: t.linea((4.4, 8), (11.6, 4)).linea((4.4, 8), (11.6, 12)).cuerpo(disco(3.7, 8, 2.8)).cuerpo(disco(12.2, 3.7, 2.8)).cuerpo(disco(12.2, 12.3, 2.8)), "folder-remote"),
    "folder-templates": (lambda t: t.linea((5.2, 3.6), (1.4, 8), (5.2, 12.4)).linea((10.8, 3.6), (14.6, 8), (10.8, 12.4)).linea((9, 2.6), (7, 13.4), w=1.35), "text-x-script"),
    "document-open-recent": (lambda t: redondo(t).detalle([(8, 4.2), (8, 8.2), (10.7, 9.8)]), "preferences-system-time alarm"),
    "x-office-calendar": (lambda t: t.linea((5, 1), (5, 3)).linea((11, 1), (11, 3)).cuerpo(caja(1.3, 2.2, 13.4, 12.9, 2.7)).detalle([(2.6, 6.4), (13.4, 6.4)], 1.2).detalle(disco(5.2, 10.4, 1.1)).detalle(disco(10.6, 10.4, 1.1)), ""),
    "starred": (lambda t: t.figura(estrella()), ""), "non-starred": (lambda t: t.figura(estrella().difference(estrella().buffer(-t.w * .85))), ""),
    "avatar-default": (persona, "system-users"),
    "mail-unread": (lambda t: t.cuerpo(caja(.8, 2.4, 14.4, 11.2, 2.5)).detalle([(3.4, 5.4), (8, 9), (12.6, 5.4)]), "mail-send"),
    "preferences-system-notifications": (campana, ""),
    "notifications-disabled": (lambda t: campana(t).barra(), ""),
    "view-reveal": (lambda t: t.cuerpo(ojo()).detalle(disco(8, 8, 2.3)), ""),
    "view-conceal": (lambda t: t.cuerpo(ojo()).detalle(disco(8, 8, 2.3)).barra(), ""),
    "dialog-information": (lambda t: redondo(t).detalle(disco(8, 4.9, 1.1)).detalle([(8, 7.8), (8, 11.4)]), "help-about"),
    "dialog-question": (lambda t: redondo(t).detalle([*arco(8, 6.1, 1.9, -95, 130), (8, 8.7)], 1.35).detalle(disco(8, 11.4, 1)), "help-browser"),
    "dialog-warning": (lambda t: t.cuerpo(poli((8, .6), (15.6, 14.6), (.4, 14.6), r=1.3)).detalle([(8, 6.2), (8, 9.2)]).detalle(disco(8, 11.8, 1)), ""),
    "dialog-error": (lambda t: t.cuerpo(poli((5, .9), (11, .9), (15.1, 5), (15.1, 11), (11, 15.1), (5, 15.1), (.9, 11), (.9, 5), r=.9)).detalle([(8, 4.4), (8, 8.6)]).detalle(disco(8, 11.4, 1)), ""),
    "applications-graphics": (lambda t: t.cuerpo(affinity.scale(disco(8, 8, 7.1), 1, .96).difference(disco(12.4, 13.2, 3.1)).buffer(-.5).buffer(.5))
                              .detalle(disco(4.7, 8.2, 1.1)).detalle(disco(6.7, 4.8, 1.1)).detalle(disco(10.6, 5.2, 1.1)), "preferences-desktop-appearance preferences-color"),
    "preferences-desktop-wallpaper": (lambda t: t.cuerpo(caja(.9, 1.9, 14.2, 12.2, 2.7)).detalle([(3, 11.4), (6.1, 7.4), (8.6, 10.2), (10.1, 8.9), (12.9, 11.6)]), ""),
    "preferences-desktop-accessibility": (lambda t: redondo(t).detalle(disco(8, 4.5, 1.1)).detalle([(4.9, 6.9), (8, 7.4), (11.1, 6.9)], 1.2).detalle([(6.4, 11.8), (8, 8.8), (9.6, 11.8)], 1.2), ""),
    "utilities-terminal": (lambda t: t.cuerpo(caja(.9, 1.9, 14.2, 12.2, 2.7)).detalle([(4, 5.4), (6.7, 8), (4, 10.6)]).detalle([(8.6, 10.6), (11.6, 10.6)]), ""),
    "system-software-install": (lambda t: t.linea((5.2, 5.6), *arco(8, 4.2, 2.8, -90, 90, 3), (10.8, 5.6)).cuerpo(poli((2.4, 5), (13.6, 5), (14.6, 15), (1.4, 15), r=1.6)).detalle(arco(8, 8, 2.7, 105, 255)), ""),
    "package-x-generic": (lambda t: t.cuerpo(caja(1.4, 5, 13.2, 10, 2)).cuerpo(caja(.8, 1.2, 14.4, 4.8, 1.5)).detalle([(6.4, 9), (9.6, 9)]), ""),
    "drive-harddisk": (lambda t: t.cuerpo(caja(1, 3, 14, 10, 2.5)).detalle(disco(11.4, 10, 1.1)).detalle([(4, 10), (7, 10)], 1.3), "drive-multidisk"),
    "drive-removable-media": (lambda t: t.linea((5.6, 5.4), (5.6, 1.6), (10.4, 1.6), (10.4, 5.4)).cuerpo(caja(3, 5, 10, 10.2, 2.4)), "media-removable media-flash drive-harddisk-usb"),
    "media-eject": (lambda t: t.cuerpo(poli((8, 1.8), (14.6, 9.6), (1.4, 9.6), r=.9)).linea((2.4, 13.2), (13.6, 13.2)), ""),
    "media-optical": (lambda t: redondo(t).detalle(disco(8, 8, 1.8)), "drive-optical"),
    "printer": (lambda t: t.linea((4.4, 4.6), (4.4, 1.6), (11.6, 1.6), (11.6, 4.6)).cuerpo(caja(.9, 4.6, 14.2, 7.6, 2.2)).detalle(caja(4.4, 9.2, 7.2, 5.6, 1.1)), ""),
    "phone": (lambda t: t.cuerpo(caja(3.6, .8, 8.8, 14.4, 2.4)).detalle([(7.2, 12.4), (8.8, 12.4)], 1.2), ""),
    "camera-photo": (lambda t: t.cuerpo(unary_union([caja(.8, 3.6, 14.4, 10.6, 2.5), poli((4.6, 5), (5.8, 1.6), (10.2, 1.6), (11.4, 5), r=.5)])).detalle(disco(8, 8.8, 2.9).difference(disco(8, 8.8, 1.5))), "camera-web"),
    "applets-screenshooter": (lambda t: [t.linea(*[(8 + sx * a, 8 + sy * b) for a, b in ((6.2, 3), (6.2, 6.2), (3, 6.2))]) for sx in (-1, 1) for sy in (-1, 1)] and t.cuerpo(disco(8, 8, 3)), ""),
    "accessories-calculator": (lambda t: [t.detalle(disco(x, y, .85)) for x in (5.4, 8, 10.6) for y in (9, 11.8)] and t.cuerpo(caja(2.4, .8, 11.2, 14.4, 2.5)).detalle([(5.6, 4.9), (10.4, 4.9)]), ""),
    "find-location": (lambda t: t.cuerpo(Polygon([(8, 15.2), (4.2, 10.8), *arco(8, 6.4, 5.6, -100, 100), (11.8, 10.8)]).buffer(-.4).buffer(.4)).detalle(disco(8, 6.4, 1.9)), "mark-location"),
    "web-browser": (lambda t: redondo(t).detalle([(1.8, 8), (14.2, 8)], 1.2).detalle(affinity.scale(disco(8, 8, 6.6), .48, 1).difference(affinity.scale(disco(8, 8, 5.5), .36, 1))), "applications-internet emblem-web"),
    "airplane-mode": (lambda t: t.cuerpo(poli((8, .5), (9.5, 2.4), (9.5, 6), (15.2, 9.6), (15.2, 11.2), (9.5, 9.7), (9.3, 12.6), (11, 14), (11, 15.4), (8, 14.6), (5, 15.4), (5, 14), (6.7, 12.6), (6.5, 9.7), (.8, 11.2), (.8, 9.6), (6.5, 6), (6.5, 2.4), r=.3)), ""),
    "insert-link": (lambda t: t.linea((6.4, 9.6), (9.6, 6.4)).linea((7.4, 4.4), (9.2, 2.6), *arco(11, 5, 3, -25, 115), (11.6, 8.6)).linea((8.6, 11.6), (6.8, 13.4), *arco(5, 11, 3, 155, 295), (4.4, 7.4)), ""),
}
for _n in range(0, 101, 10):
    S[f"battery-level-{_n}"] = (lambda t, n=_n: bateria(t, n), {0: "battery-empty battery-caution", 20: "battery-low", 60: "battery-good", 100: "battery-full battery"}.get(_n, ""))
    S[f"battery-level-{_n}-charging"] = (lambda t, n=_n: bateria(t, n, True), {100: "battery-full-charging battery-full-charged battery-level-100-charged", 60: "battery-good-charging", 20: "battery-low-charging"}.get(_n, ""))


def estrella():
    return Polygon([(8 + r * math.sin(math.radians(36 * i)), 8.5 - r * math.cos(math.radians(36 * i))) for i, r in enumerate((7.8, 3.7) * 5)]).buffer(-.5).buffer(.8)


def ojo():
    return Polygon(arco(8, 13.6, 9, -51, 51) + arco(8, 2.4, 9, 129, 231)).buffer(-.5).buffer(.5)


def todos(est):
    for n, (f, otros) in S.items():
        t = f(T(est)) if n not in ("preferences-other",) else ajustes(T(est))
        extra = getattr(t, "svg_extra", None)
        s = t.svg()
        if extra is not None:
            s = s.replace("</svg>", f'<path d="{trazo(extra)}" fill="#222222"/></svg>')
        yield n, s, otros.split()


def ajustes(t):
    t.linea((1.6, 4.8), (14.4, 4.8)).linea((1.6, 11.2), (14.4, 11.2))
    for x, y in ((10.4, 4.8), (5.6, 11.2)):
        t.solido = [s.difference(disco(x, y, 2.6)) for s in t.solido]
        t.cuerpo(disco(x, y, 2.6))
    return t
