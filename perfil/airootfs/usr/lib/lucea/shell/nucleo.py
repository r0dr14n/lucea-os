"""Núcleo de Lucea Shell: configuración, colores, estilos y órdenes a Wayfire.

No importa GTK, así que se puede probar en cualquier sitio.
"""
import colorsys
import configparser
import copy
import json
import os
import re
import socket
import struct
import tempfile

ESTILOS = {"liquido": "Líquido", "blur": "Blur", "material": "Material", "puntos": "Puntos"}

# Nombre para la persona -> efecto de Wayfire
ANIMACIONES = {
    "genio": ("Genio", "squeezimize"),
    "zoom": ("Zoom", "zoom"),
    "muelle": ("Muelle", "muelle"),
    "puntos": ("Puntos", "puntos"),
    "desvanecer": ("Desvanecer", "fade"),
    "giro": ("Giro", "spin"),
    "relampago": ("Relámpago", "zap"),
    "fuego": ("Fuego", "fire"),
    "ninguna": ("Ninguna", "none"),
}
# El genio necesita un icono de destino: solo tiene sentido al minimizar
# Cómo aparece el dock al bajar el ratón
DOCK_ANIM = {"muelle": "Muelle", "deslizar": "Deslizar", "gota": "Gota", "zoom": "Zoom",
             "cascada": "Cascada", "desvanecer": "Desvanecer", "ninguna": "Ninguna"}
# Qué hace el icono al pulsarlo, hasta que se abre la aplicación
ICONO_ANIM = {"rebote": "Rebote", "gelatina": "Gelatina", "pulso": "Pulso", "giro": "Giro",
              "destello": "Destello", "balanceo": "Balanceo", "parpadeo": "Parpadeo", "ninguna": "Ninguna"}
LUCES = {"galaxy": "Galaxy, según la zona", "fondo": "Del fondo de pantalla", "propia": "A medida"}
# Degradado del cristal líquido: cuánto, hacia dónde y con qué colores
DEG_NIVEL = {"sin": "Sin degradado", "suave": "Suave", "medio": "Medio", "intenso": "Intenso", "maximo": "Máximo"}
DEG_FUERZA = {"sin": 0.0, "suave": .25, "medio": .5, "intenso": .75, "maximo": 1.0}
DEG_FORMA = {"diagonal": "En diagonal, desde la luz", "caida": "De arriba abajo", "centro": "Del centro a los bordes"}
DEG_COLOR = {"cristal": "Del tinte del cristal", "fondo": "Del fondo de pantalla", "galaxy": "Galaxy", "propio": "A medida"}
ICONOS = {"liquido": "Lucea Líquido", "blur": "Lucea Blur", "material": "Lucea Material", "puntos": "Lucea Puntos",
          "esencia": "Lucea Esencia", "sistema": "Los de GNOME"}
TEMA_ICONOS = {"liquido": "Lucea-Liquido", "blur": "Lucea-Blur", "material": "Lucea-Material", "puntos": "Lucea-Puntos",
               "esencia": "Lucea-Esencia", "sistema": "Adwaita"}
VENTANAS = {"maximizada": "Maximizadas", "completa": "A pantalla completa, sin barra", "normal": "En su tamaño normal"}
ANIM_ABRIR = [a for a in ANIMACIONES if a != "genio"]

DEFECTO = {
    "version": 1,
    "estilo": "puntos",
    "comun": {
        "dock": "abajo",
        "tam_iconos": 48,
        "dock_auto": True,
        "ventanas": "maximizada",
        "fijadas": ["lucea-modo-juego", "steam", "com.shellyorg.shelly", "firefox", "org.gnome.Nautilus",
                    "org.gnome.Console", "lucea-ajustes"],
        "fondo": "/usr/share/backgrounds/lucea/cristal.jpg",
        # Aplicación -> ruta de la imagen que ha elegido la persona
        "iconos_propios": {},
        "temperaturas": True,
        "claro": False,
    },
    "estilos": {
        "liquido": {
            "iconos": "liquido", "iconos_apps": True,
            "transparencia": 78, "tinte": "#cfeaf5", "grosor": 100, "desenfoque": 22, "gelatina": True,
            "deg_nivel": "intenso", "deg_forma": "diagonal", "deg_color": "cristal", "deg_a": "#7fd8ff", "deg_b": "#7a5cff",
            "abrir": "muelle", "cerrar": "zoom", "minimizar": "genio",
            "dock": "muelle", "icono": "rebote", "velocidad": 100, "rebote": 45, "expresividad": 65,
        },
        "blur": {
            "iconos": "blur", "iconos_apps": True,
            "transparencia": 45, "tinte": "#3a404c", "desenfoque": 60, "luz_tipo": "galaxy", "luz": "#b9a2ff", "luz_borde": 55, "luz_toque": 100,
            "gelatina": False,
            "abrir": "zoom", "cerrar": "zoom", "minimizar": "zoom",
            "dock": "zoom", "icono": "pulso", "velocidad": 100, "rebote": 45, "expresividad": 65,
        },
        "material": {
            "iconos": "material", "iconos_apps": True,
            "color": "fondo", "tinte": "#4f8f9f", "redondez": 60, "gelatina": False,
            "abrir": "desvanecer", "cerrar": "desvanecer", "minimizar": "desvanecer",
            "dock": "deslizar", "icono": "destello",
            "velocidad": 100, "rebote": 45, "expresividad": 65,
        },
        "puntos": {
            "iconos": "puntos", "iconos_apps": True, "iconos_grises": True,
            "acento": "#ef3329", "trama": 50, "transparencia": 0, "letra": True, "fondo_propio": True, "gelatina": False,
            "abrir": "puntos", "cerrar": "puntos", "minimizar": "puntos",
            "dock": "cascada", "icono": "parpadeo", "velocidad": 100, "rebote": 15, "expresividad": 55,
        },
    },
}


def dir_conf():
    return os.path.join(os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config"), "lucea")


def ruta_conf():
    return os.path.join(dir_conf(), "lucea.json")


def fundir(base, nuevo):
    """Copia de base con los valores de nuevo que existan en base y sean del mismo tipo."""
    sal = copy.deepcopy(base)
    if not isinstance(nuevo, dict):
        return sal
    for k, v in nuevo.items():
        if k not in sal:
            continue
        if isinstance(sal[k], dict):
            sal[k] = fundir(sal[k], v)
        elif isinstance(sal[k], bool) or isinstance(v, bool):
            if type(sal[k]) is type(v):
                sal[k] = v
        elif isinstance(sal[k], (int, float)) and isinstance(v, (int, float)):
            sal[k] = v
        elif type(sal[k]) is type(v):
            sal[k] = v
    return sal


def dir_datos():
    return os.environ.get("XDG_DATA_HOME") or os.path.expanduser("~/.local/share")


def iconos_mios():
    return os.path.join(dir_datos(), "icons")


def nombre_de_tema(n):
    return bool(re.fullmatch(r"[\w][\w .+()-]{0,80}", n))


def carpeta_de_tema(tema):
    """Dónde está instalado un paquete de iconos, o None."""
    if nombre_de_tema(tema):
        for base in (iconos_mios(), "/usr/share/icons"):
            if os.path.isfile(os.path.join(base, tema, "index.theme")):
                return os.path.join(base, tema)
    return None


def leer_tema(carpeta):
    """El nombre de un paquete de iconos, o None si no lo es. Los de cursores no tienen carpetas de iconos."""
    cp = configparser.ConfigParser(interpolation=None, strict=False)
    try:
        cp.read(os.path.join(carpeta, "index.theme"), encoding="utf-8")
    except (configparser.Error, UnicodeDecodeError):
        return None
    if not cp.get("Icon Theme", "Directories", fallback="").strip() or cp.get("Icon Theme", "Hidden", fallback="").lower() == "true":
        return None
    return cp.get("Icon Theme", "Name", fallback="").strip() or os.path.basename(carpeta)


def paquetes_iconos():
    """Todos los que se pueden elegir: los de Lucea y los que haya instalados, estos como «tema:carpeta»."""
    sal, vistos = dict(ICONOS), {"hicolor", "default", "locolor", *TEMA_ICONOS.values()}
    for base in (iconos_mios(), "/usr/share/icons"):
        try:
            hay = sorted(os.listdir(base), key=str.casefold)
        except OSError:
            continue
        for n in hay:
            if n not in vistos and nombre_de_tema(n) and (nombre := leer_tema(os.path.join(base, n))):
                vistos.add(n)
                sal["tema:" + n] = nombre
    return sal


def tema_de(clave):
    return clave[5:] if clave.startswith("tema:") else TEMA_ICONOS[clave]


def tema_iconos(e):
    """El tema de iconos que le toca a un estilo."""
    return tema_de(e["iconos"])


def para_iconos(conf):
    """Lo que necesita iconos.Iconos.poner_tema."""
    e = conf["estilos"][conf["estilo"]]
    return tema_iconos(e), e["iconos_apps"], e.get("iconos_grises", False), conf["comun"]["iconos_propios"]


def validar(conf):
    try:
        propios = conf["comun"]["iconos_propios"].items()
    except (AttributeError, KeyError, TypeError):
        propios = ()
    conf = fundir(DEFECTO, conf)
    conf["comun"]["iconos_propios"] = {k: v for k, v in propios if isinstance(k, str) and isinstance(v, str) and os.path.isabs(v)}
    if conf["estilo"] not in ESTILOS:
        conf["estilo"] = DEFECTO["estilo"]
    c = conf["comun"]
    if c["dock"] not in ("abajo", "izquierda", "derecha"):
        c["dock"] = "abajo"
    if c["ventanas"] not in VENTANAS:
        c["ventanas"] = "maximizada"
    c["tam_iconos"] = min(96, max(28, int(c["tam_iconos"])))
    c["fijadas"] = [x for x in c["fijadas"] if isinstance(x, str)]
    for nombre, e in conf["estilos"].items():
        base = DEFECTO["estilos"][nombre]
        for clave, tope in (("transparencia", 100), ("desenfoque", 100), ("rebote", 100),
                            ("luz_borde", 200), ("luz_toque", 200), ("expresividad", 100), ("redondez", 100), ("trama", 100)):
            if clave in e:
                e[clave] = min(tope, max(0, e[clave]))
        if "grosor" in e:
            e["grosor"] = min(250, max(20, e["grosor"]))
        e["velocidad"] = min(300, max(25, e["velocidad"]))
        for clave in ("tinte", "luz", "deg_a", "deg_b", "acento"):
            if clave in e and not es_color(e[clave]):
                e[clave] = base[clave]
        for clave in ("abrir", "cerrar", "minimizar"):
            validas = ANIMACIONES if clave == "minimizar" else ANIM_ABRIR
            if e[clave] not in validas:
                e[clave] = base[clave]
        if e.get("luz_tipo", "propia") not in LUCES:
            e["luz_tipo"] = "galaxy"
        for clave, validas in (("dock", DOCK_ANIM), ("icono", ICONO_ANIM), ("iconos", ICONOS), ("deg_nivel", DEG_NIVEL),
                               ("deg_forma", DEG_FORMA), ("deg_color", DEG_COLOR)):
            if clave == "iconos" and e[clave].startswith("tema:") and carpeta_de_tema(e[clave][5:]):
                continue
            if clave in e and e[clave] not in validas:
                e[clave] = base[clave]
    return conf


def cargar(ruta=None):
    try:
        with open(ruta or ruta_conf(), encoding="utf-8") as f:
            return validar(json.load(f))
    except (OSError, ValueError):
        return copy.deepcopy(DEFECTO)


def escribir(ruta, texto):
    """Escribe sin dejar el archivo a medias si algo falla."""
    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(ruta))
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(texto)
    os.replace(tmp, ruta)


def guardar(conf, ruta=None):
    escribir(ruta or ruta_conf(), json.dumps(conf, ensure_ascii=False, indent=2) + "\n")


# ---------------------------------------------------------------- colores

def es_color(t):
    if not isinstance(t, str) or len(t) != 7 or t[0] != "#":
        return False
    try:
        int(t[1:], 16)
        return True
    except ValueError:
        return False


def rgb(hexa):
    return tuple(int(hexa[i:i + 2], 16) for i in (1, 3, 5))


def a_hex(c):
    return "#" + "".join(f"{max(0, min(255, round(v))):02x}" for v in c)


def mezcla(a, b, t):
    return tuple(x + (y - x) * t for x, y in zip(a, b))


def rgba(c, alfa):
    return f"rgba({round(c[0])},{round(c[1])},{round(c[2])},{alfa:.3f})"


def luminancia(c):
    v = [x / 255 for x in c]
    v = [x / 12.92 if x <= .03928 else ((x + .055) / 1.055) ** 2.4 for x in v]
    return .2126 * v[0] + .7152 * v[1] + .0722 * v[2]


def contraste(a, b):
    x, y = sorted((luminancia(a), luminancia(b)), reverse=True)
    return (x + .05) / (y + .05)


_cache_fondo = {}


def color_del_fondo(ruta):
    """Color más representativo del fondo de pantalla, dando ventaja a los vivos."""
    try:
        clave = (ruta, os.path.getmtime(ruta))
    except OSError:
        return None
    if clave not in _cache_fondo:
        try:
            from PIL import Image
            img = Image.open(ruta).convert("RGB")
            img.thumbnail((96, 96))
            pal = img.quantize(12)
            colores = pal.getpalette()
            mejor, nota = None, -1
            for n, i in pal.getcolors():
                c = tuple(colores[3 * i:3 * i + 3])
                _, l, s = colorsys.rgb_to_hls(*[v / 255 for v in c])
                p = n ** .5 * (.15 + s) * (1 - abs(l - .5))
                if p > nota:
                    mejor, nota = c, p
            _cache_fondo[clave] = mejor
        except Exception:  # pylint: disable=broad-except
            _cache_fondo[clave] = None
    return _cache_fondo[clave]


def tono(c, luz, sat=None):
    h, _, s = colorsys.rgb_to_hls(*[v / 255 for v in c])
    return tuple(v * 255 for v in colorsys.hls_to_rgb(h, luz, s if sat is None else min(s, sat)))


def color_luz(conf):
    """Color de la luz de Blur, o None para la de Galaxy, que cambia de un lado a otro de la pantalla."""
    e = conf["estilos"]["blur"]
    if e["luz_tipo"] == "galaxy":
        return None
    if e["luz_tipo"] == "fondo":
        c = color_del_fondo(conf["comun"]["fondo"])
        return tono(c, .68) if c else (255, 255, 255)
    return rgb(e["luz"])


def paleta(conf):
    """Colores ya resueltos del estilo activo."""
    est = conf["estilo"]
    e = conf["estilos"][est]
    claro = conf["comun"]["claro"]
    if est == "material":
        base = (color_del_fondo(conf["comun"]["fondo"]) if e["color"] == "fondo" else None) or rgb(e["tinte"])
        if claro:
            panel, alto, acento = tono(base, .93, .45), tono(base, .86, .45), tono(base, .32, .7)
            texto, sobre = (24, 27, 30), (255, 255, 255)
        else:
            panel, alto, acento = tono(base, .14, .42), tono(base, .235, .38), tono(base, .78, .75)
            texto, sobre = (236, 239, 242), tono(base, .12, .5)
        return {"panel": panel, "alfa": 1.0, "alto": rgba(alto, 1), "texto": texto,
                "acento": acento, "sobre": sobre, "radio": 14 + e["redondez"] * .22}
    if est == "puntos":
        panel, texto = ((244, 244, 241), (17, 17, 18)) if claro else ((0, 0, 0), (244, 244, 241))
        # El rojo es solo para señalar: lo activo va en el color del texto
        marca = rgb(e["acento"])
        while contraste(marca, panel) < 3:
            marca = mezcla(marca, texto, .08)
        return {"panel": panel, "alfa": 1 - e["transparencia"] / 100 * .3, "alto": rgba(texto, .12), "texto": texto,
                "acento": texto, "sobre": panel, "marca": marca, "radio": 22}
    # El cristal nunca baja de este mínimo: por debajo no se distingue el panel del fondo
    # y en claro hace falta más cuerpo, porque el texto es oscuro.
    minimo = (.52 if claro else .16) if est == "liquido" else (.58 if claro else .22)
    alfa = 1 - e["transparencia"] / 100 * (1 - minimo)
    tinte = rgb(e["tinte"])
    if est == "liquido":
        panel = mezcla(tinte, (255, 255, 255), .25) if claro else mezcla(tinte, (14, 26, 34), .62)
    else:
        panel = mezcla(tinte, (240, 242, 246), .85) if claro else mezcla(tinte, (30, 33, 40), .45)
    texto = (18, 24, 28) if claro else (248, 251, 253)
    acento = ((color_luz(conf) or (185, 162, 255)) if est == "blur" else mezcla(tinte, (70, 200, 235), .65))
    if claro:
        acento = tono(acento, .36)
    # Texto sobre el color de acento: se ajusta el acento hasta que se lea bien
    sobre = max(((255, 255, 255), (12, 18, 24)), key=lambda c: contraste(c, acento))
    while contraste(sobre, acento) < 4.6:
        acento = mezcla(acento, (0, 0, 0) if sobre[0] > 128 else (255, 255, 255), .08)
    alto = rgba((0, 0, 0), .10) if claro else rgba((255, 255, 255), .13)
    return {"panel": panel, "alfa": alfa, "alto": alto, "texto": texto,
            "acento": acento, "sobre": sobre, "radio": 24}


def degradado(conf):
    """Paradas (sitio, color, opacidad) del cristal líquido, de la parte clara a la densa. Vacío si no lleva.
    Donde el color aclararía el panel se le da más cuerpo, para que el texto se lea al menos igual que sin degradado."""
    e = conf["estilos"][conf["estilo"]]
    f = DEG_FUERZA.get(e.get("deg_nivel"), 0)
    if not f:
        return []
    claro, p = conf["comun"]["claro"], paleta(conf)
    tinte = rgb(e["tinte"])
    if e["deg_color"] == "galaxy":
        colores = [(180, 140, 255), (108, 140, 255), (63, 169, 255), (55, 214, 192)]
    elif e["deg_color"] == "propio":
        colores = [rgb(e["deg_a"]), rgb(e["deg_b"])]
    else:
        base = (color_del_fondo(conf["comun"]["fondo"]) if e["deg_color"] == "fondo" else None) or p["acento"]
        hondo = mezcla(base, (24, 52, 140), .55)     # hacia lo hondo tira a azul, como el agua
        colores = ([tono(tinte, .9), tono(base, .84), mezcla(tono(base, .78), (150, 170, 255), .4)] if claro else
                   [mezcla(tinte, base, .35), tono(base, .40), tono(hondo, .17)])
    fondos = ((0, 0, 0), (128, 128, 128), (255, 255, 255))

    def lectura(c, a):
        return [contraste(p["texto"], mezcla(d, c, a)) for d in fondos]
    antes = [min(4.5, x) for x in lectura(p["panel"], p["alfa"])]
    sal = []
    for i in range(9):          # nueve paradas: el cambio se ve continuo, sin escalones
        u = i / 8
        x = u * (len(colores) - 1)
        n = min(len(colores) - 2, int(x))
        c = mezcla(colores[n], colores[n + 1], x - n)
        # Que el texto se lea aunque el panel sea opaco. Hacia negro o blanco puro, para no apagar el color
        while contraste(p["texto"], c) < 4.8:
            c = mezcla(c, (255, 255, 255) if claro else (0, 0, 0), .05)
        c = mezcla(p["panel"], c, f ** .7)
        a = min(1, p["alfa"] + (1 - p["alfa"]) * f * (.10 + .68 * u ** 1.4))
        while a < 1 and any(x < y for x, y in zip(lectura(c, a), antes)):
            a = min(1, a + .01)
        sal.append((u, c, a))
    return sal


def css_degradado(conf):
    paradas = ", ".join(f"{rgba(c, a)} {u * 100:.1f}%" for u, c, a in degradado(conf))
    if not paradas:
        return ""
    forma = {"diagonal": "linear-gradient(to bottom right, ", "caida": "linear-gradient(to bottom, ",
             "centro": "radial-gradient(ellipse farthest-corner at center, "}[conf["estilos"][conf["estilo"]]["deg_forma"]]
    f = DEG_FUERZA[conf["estilos"][conf["estilo"]]["deg_nivel"]]
    # Los botones llevan el suyo, muy leve: luz arriba y sombra abajo
    return f""".panel {{ background: {forma}{paradas}); }}
.panel button.ficha {{ background-image: linear-gradient(to bottom, rgba(255,255,255,{.16 * f:.3f}), rgba(255,255,255,0) 55%, rgba(0,0,0,{.10 * f:.3f})); }}
"""


def fondo(conf):
    """El fondo de pantalla que toca. El estilo Puntos puede llevar el suyo, a juego con el modo claro u oscuro."""
    if conf["estilos"][conf["estilo"]].get("fondo_propio"):
        return f"/usr/share/backgrounds/lucea/puntos{'-claro' if conf['comun']['claro'] else ''}.jpg"
    return conf["comun"]["fondo"]


def css_puntos(conf, p):
    e = conf["estilos"]["puntos"]
    r = round(p["radio"])
    trama = "" if not e["trama"] else f"""
.panel {{ background-image: radial-gradient(circle at center, {rgba(p['texto'], .30 * e['trama'] / 100)} 0.8px, {rgba(p['texto'], 0)} 1.2px);
  background-size: 8px 8px; }}"""
    return f"""{trama}
.panel {{ box-shadow: inset 0 0 0 1px {rgba(p['texto'], .16)}; }}
.panel.grande, .panel.aviso {{ border-radius: {r + 4}px; }}
.panel button.ficha {{ box-shadow: inset 0 0 0 1px {rgba(p['texto'], .10)}; }}
.panel button.activo {{ box-shadow: none; }}
.panel button.marca image {{ color: {rgba(p['marca'], 1)}; }}
"""


def css(conf):
    p = paleta(conf)
    est = conf["estilo"]
    t, a = rgba(p["texto"], 1), rgba(p["acento"], 1)
    r = round(p["radio"])
    claro = conf["comun"]["claro"]
    m = rgba(p.get("marca", p["acento"]), 1)    # para señalar: foco, página, volumen
    sombra = "none" if est in ("material", "puntos") else f"0 1px 3px {rgba((255, 255, 255) if claro else (0, 0, 0), .45)}"
    forma = f".panel button:active {{ border-radius: {max(6, r // 3)}px; }}" if est == "material" else ""
    return f"""
window.lucea {{ background: transparent; color: {t}; font-family: "Adwaita Sans", "Noto Sans", sans-serif; }}
.casi-nada {{ background-color: rgba(0,0,0,.01); }}
.panel {{ background-color: {rgba(p['panel'], p['alfa'])}; border-radius: {r}px; color: {t}; }}
{css_degradado(conf)}.panel label, .panel image {{ text-shadow: {sombra}; }}
.panel.barra {{ border-radius: {min(r, 20)}px; padding: 3px 6px; }}
.panel.dock {{ padding: 7px; }}
.panel.grande {{ padding: 18px; background: transparent; }}
.panel.aviso {{ background: transparent; }}
.panel button.marca {{ font-weight: 700; }}
.panel button.grabando image {{ color: #ff4b3e; }}
.panel button.grabando {{ font-weight: 700; font-feature-settings: "tnum"; }}
.panel button.app {{ padding: 8px 4px; font-weight: 500; }}
.panel button.grupo {{ padding: 6px 14px; border-radius: 17px; }}
.panel button.pag {{ min-width: 8px; min-height: 8px; padding: 0; border-radius: 4px; background-color: {rgba(p['texto'], .35)};
  transition: min-width 320ms cubic-bezier(.34,1.6,.5,1), background-color 200ms; }}
.panel button.pag.activa {{ min-width: 26px; background-color: {m}; }}
.panel button {{ background: transparent; border: none; box-shadow: none; outline: none; color: {t};
  border-radius: {max(8, r - 8)}px; padding: 6px 10px; min-height: 22px; min-width: 22px;
  transition: background-color 180ms, border-radius 260ms cubic-bezier(.34,1.5,.5,1); }}
.panel button:hover {{ background-color: {p['alto']}; }}
.panel button:focus-visible {{ box-shadow: inset 0 0 0 2px {m}; }}
.panel button.ficha {{ background-color: {p['alto']}; padding: 11px 14px; }}
.panel button.activo {{ background-color: {a}; color: {rgba(p['sobre'], 1)}; }}
.panel button.activo label, .panel button.activo image {{ color: {rgba(p['sobre'], 1)}; text-shadow: none; }}
.dock button {{ padding: 5px; }}
.panel.dock button:hover {{ background: transparent; }}
.dock .punto {{ min-width: 5px; min-height: 5px; border-radius: 3px; background-color: transparent; }}
.dock .punto.abierta {{ background-color: {rgba(p['texto'], .65)}; }}
.dock .punto.foco {{ background-color: {m}; min-width: 14px; }}
.reloj {{ font-weight: 700; font-feature-settings: "tnum"; }}
.titulo {{ font-size: 19px; font-weight: 700; }}
.suave {{ opacity: .82; font-size: 13px; }}
.panel entry {{ background: {p['alto']}; color: {t}; border: none; box-shadow: none; outline: none;
  border-radius: {max(10, r - 6)}px; padding: 9px 14px; font-size: 16px; }}
.panel entry:focus-within {{ box-shadow: inset 0 0 0 2px {m}; }}
.panel scale trough {{ background: {p['alto']}; min-height: 10px; border-radius: 6px; border: none; }}
.panel scale highlight {{ background: {m}; border-radius: 6px; border: none; }}
.panel scale slider {{ background: {t}; border: none; box-shadow: none; min-width: 18px; min-height: 18px; }}
.panel flowboxchild {{ padding: 0; background: transparent; }}
.panel scrolledwindow, .panel list, .panel row {{ background: transparent; }}
.aviso {{ padding: 13px 15px; }}
{forma}
""" + (css_puntos(conf, p) if est == "puntos" else "") + css_dock(conf)


def css_dock(conf):
    """Movimientos del dock y de sus iconos. El sentido depende del lado en el que esté."""
    e = conf["estilos"][conf["estilo"]]
    c = conf["comun"]
    v = e["velocidad"]
    lejos = c["tam_iconos"] + 60

    def mover(px):
        """Desplazamiento hacia fuera de la pantalla (px > 0) o hacia dentro (px < 0)."""
        return {"abajo": f"translateY({px:.0f}px)", "izquierda": f"translateX({-px:.0f}px)",
                "derecha": f"translateX({px:.0f}px)"}[c["dock"]]
    rebote = f"cubic-bezier(.3,{1 + e['rebote'] / 100 * 1.2:.2f},.5,1)"
    suave = "cubic-bezier(.2,.8,.2,1)"
    oculto, curva, ms = {
        "muelle": (f"transform: {mover(lejos)};", rebote, 420),
        "deslizar": (f"transform: {mover(lejos)};", suave, 280),
        "gota": (f"transform: {mover(lejos)} scale(.35,1.5); opacity: .4;", rebote, 460),
        "zoom": (f"transform: {mover(lejos * .45)} scale(.4); opacity: 0;", suave, 260),
        "cascada": ("opacity: 0;", suave, 200),
        "desvanecer": ("opacity: 0;", "ease-out", 240),
        "ninguna": ("opacity: 0;", "linear", 0),
    }[e["dock"]]
    ms = round(ms * 100 / v)
    s = f"""
.panel.dock {{ transition: transform {ms}ms {curva}, opacity {round(ms * .7)}ms ease-out; }}
.panel.dock.oculto {{ {oculto} transition: transform {round(ms * .65)}ms ease-in, opacity {round(ms * .6)}ms ease-in; }}
"""
    if e["dock"] == "cascada":
        s += f".dock .cascada {{ transition: transform {_ms(380, v)}ms {rebote}; }}\n"
        s += f".dock.oculto .cascada {{ transform: {mover(lejos)}; transition: transform {_ms(160, v)}ms ease-in; }}\n"
        s += "".join(f".dock .pieza:nth-child({i + 1}) .cascada {{ transition-delay: {round(i * 4500 / v)}ms; }}\n"
                     for i in range(1, 16))
        s += ".dock.oculto .pieza .cascada { transition-delay: 0ms; }\n"
    cuadros, ms, ritmo = {
        # Salto con gravedad: la altura sigue una parábola, y luego descansa un instante
        "rebote": (" ".join(f"{k}% {{ transform: {mover(-c['tam_iconos'] * .5 * 4 * (k / 85) * (1 - k / 85))}; }}"
                            for k in range(0, 86, 5)) + " 100% { transform: none; }", 640, "linear"),
        "gelatina": ("0% { transform: none; } 20% { transform: scale(1.22,.78); } 42% { transform: scale(.84,1.2); }"
                     " 62% { transform: scale(1.1,.92); } 80% { transform: scale(.97,1.04); } 100% { transform: none; }", 700, "ease-in-out"),
        "pulso": ("0% { transform: none; opacity: 1; } 50% { transform: scale(1.2); opacity: .75; } 100% { transform: none; opacity: 1; }",
                  760, "ease-in-out"),
        "giro": ("0% { transform: rotate(0deg); } 100% { transform: rotate(360deg); }", 720, "cubic-bezier(.5,0,.3,1)"),
        "destello": ("0% { filter: brightness(1); transform: none; } 35% { filter: brightness(1.55); transform: scale(1.08); }"
                     " 100% { filter: brightness(1); transform: none; }", 720, "ease-out"),
        "balanceo": ("0% { transform: none; } 25% { transform: rotate(-14deg); } 75% { transform: rotate(14deg); } 100% { transform: none; }",
                     560, "ease-in-out"),
        # A saltos, como una luz que se enciende y se apaga
        "parpadeo": ("0% { opacity: 1; } 24% { opacity: 1; } 25% { opacity: .15; } 49% { opacity: .15; } 50% { opacity: 1; }"
                     " 74% { opacity: 1; } 75% { opacity: .15; } 99% { opacity: .15; } 100% { opacity: 1; }", 620, "linear"),
        "ninguna": ("0% { opacity: 1; } 100% { opacity: 1; }", 400, "linear"),
    }[e["icono"]]
    # Dos nombres iguales: cambiar de uno a otro reinicia la animación
    s += f"@keyframes lucea-icono {{ {cuadros} }}\n@keyframes lucea-toque {{ {cuadros} }}\n"
    s += f".dock .icono.abriendo {{ animation: lucea-icono {_ms(ms, v)}ms {ritmo} infinite; }}\n"
    s += f".dock .icono.toque {{ animation: lucea-toque {_ms(ms, v)}ms {ritmo} 1; }}\n"
    return s


# ---------------------------------------------------------------- Wayfire

def _ms(base, velocidad):
    return max(40, round(base * 100 / velocidad))


def color_wf(c, alfa=1.0):
    """Color para Wayfire. En su archivo «#» empieza un comentario, así que va con números."""
    return " ".join(f"{v / 255:.3f}" for v in c) + f" {alfa:.2f}"


def wayfire_ini(conf):
    est = conf["estilo"]
    e = conf["estilos"][est]
    v = e["velocidad"]
    rebote = 1 + e["rebote"] / 100 * 1.1
    p = paleta(conf)
    if est == "liquido":
        g = e["grosor"] / 100
        cristal = {"para": 'app_id contains "lucea-"', "lente": f"{26 * g:.1f}", "ancho": f"{8 + 9 * g:.1f}",
                   "borde": f"{min(1.6, .35 + .45 * g):.2f}", "luz": color_wf((255, 255, 255))}
        desenfoque = e["desenfoque"]
    elif est == "blur":
        cristal = {"para": 'app_id contains "lucea-"', "lente": "0", "ancho": "4",
                   "borde": f"{e['luz_borde'] / 100:.2f}", "luz": color_wf(mezcla((255, 255, 255), color_luz(conf) or (255, 255, 255), .7))}
        desenfoque = e["desenfoque"]
    else:
        cristal = {"para": "none", "lente": "0", "ancho": "4", "borde": "0", "luz": color_wf((255, 255, 255))}
        desenfoque = 0
    cristal["abrir"] = conf["comun"]["ventanas"]
    cristal["muelle"] = f"{_ms(440, v)}ms cubic-bezier 0.34 {rebote:.2f} 0.5 1"
    cristal["puntos"] = f"{_ms(560, v)}ms linear"
    cristal["acento"] = color_wf(p["marca"] if est == "puntos" else p["acento"])
    efecto = {k: ANIMACIONES[e[k]][1] for k in ("abrir", "cerrar", "minimizar")}
    complementos = ("animate autostart command decoration expo fast-switcher foreign-toplevel grid gtk-shell idle "
                    "ipc ipc-rules move place preserve-output resize scale session-lock shortcuts-inhibit switcher "
                    "lucea vswipe vswitch wayfire-shell window-rules wm-actions xdg-activation")
    if e["gelatina"]:
        complementos += " wobbly"
    ini = {
        "core": {"plugins": complementos, "vwidth": 3, "vheight": 1, "close_top_view": "<super> KEY_Q | <alt> KEY_F4",
                 "preferred_decoration_mode": "client", "xwayland": "true"},
        "autostart": {"autostart_wf_shell": "false", "lucea": "/usr/lib/lucea/shell/arrancar"},
        "input": {"xkb_layout": "es", "natural_scroll": "true", "tap_to_click": "true", "kb_numlock_default_state": "true"},
        "lucea": cristal,
        # Más intensidad = más pasadas y más separación entre muestras
        "blur": {"method": "kawase", "kawase_degrade": 1 if desenfoque < 15 else 2,
                 "kawase_iterations": 1 + round(desenfoque / 100 * 3), "kawase_offset": f"{1 + desenfoque / 100 * 3.2:.2f}",
                 "alpha_threshold": "0.14", "saturation": "1.25" if est == "liquido" else "1.15"},
        "animate": {
            "open_animation": efecto["abrir"], "close_animation": efecto["cerrar"],
            "minimize_animation": efecto["minimizar"],
            # Los paneles propios se animan solos con un fundido corto
            "enabled_for": '(type equals "toplevel" | (type equals "x-or" & focusable equals true))',
            "fade_enabled_for": "none",
            "fade_duration": f"{_ms(200, v)}ms circle", "duration": f"{_ms(300, v)}ms circle",
            "squeezimize_duration": f"{_ms(430, v)}ms cubic-bezier 0.4 0 0.3 1",
            "zap_duration": f"{_ms(260, v)}ms linear", "spin_duration": f"{_ms(420, v)}ms circle",
            "startup_duration": "400ms linear",
        },
        "wobbly": {"friction": f"{4.2 - e['rebote'] / 100 * 1.8:.2f}", "spring_k": "9", "grid_resolution": 6},
        "decoration": {"title_height": 30, "border_size": 2, "font": "Adwaita Sans",
                       "active_color": color_wf(p["panel"], .94), "inactive_color": color_wf(p["panel"], .78)},
        "move": {"activate": "<super> BTN_LEFT", "enable_snap": "true", "snap_threshold": 12},
        "resize": {"activate": "<super> BTN_RIGHT"},
        "grid": {"duration": f"{_ms(260, v)}ms circle", "type": "crossfade",
                 "slot_l": "<super> KEY_LEFT", "slot_r": "<super> KEY_RIGHT", "slot_c": "<super> KEY_UP",
                 "restore": "<super> KEY_DOWN"},
        "place": {"mode": "center"},
        "scale": {"toggle": "<super> KEY_W | hotspot top-left 24x24 250", "duration": f"{_ms(300, v)}ms circle"},
        "expo": {"toggle": "<super> KEY_E", "duration": f"{_ms(300, v)}ms circle"},
        "vswitch": {"binding_left": "<ctrl> <super> KEY_LEFT", "binding_right": "<ctrl> <super> KEY_RIGHT",
                    "with_win_left": "<shift> <super> KEY_LEFT", "with_win_right": "<shift> <super> KEY_RIGHT",
                    "duration": f"{_ms(300, v)}ms circle"},
        "switcher": {"next_view": "<alt> KEY_TAB", "prev_view": "<alt> <shift> KEY_TAB",
                     "speed": f"{_ms(300, v)}ms circle"},
        "fast-switcher": {"activate": "<super> KEY_TAB", "activate_backward": "<super> <shift> KEY_TAB"},
        "wm-actions": {"minimize": "<super> KEY_M", "toggle_maximize": "<super> KEY_F",
                       "toggle_showdesktop": "<super> KEY_D"},
        "idle": {"screensaver_timeout": -1, "dpms_timeout": 900, "disable_on_fullscreen": "true"},
        "command": {
            "binding_menu": "<super>", "command_menu": "lucea-shell menu",
            "binding_terminal": "<super> KEY_T", "command_terminal": "kgx",
            "binding_rapidos": "<super> KEY_A", "command_rapidos": "lucea-shell rapidos",
            "binding_ajustes": "<super> KEY_COMMA", "command_ajustes": "lucea-ajustes",
            "binding_juego": "<super> KEY_G", "command_juego": "lucea-modo juego",
            "binding_captura": "KEY_SYSRQ", "command_captura": "lucea-shell captura",
            "binding_zona": "<shift> KEY_SYSRQ", "command_zona": "lucea-shell zona",
            "binding_grabar": "<super> KEY_R", "command_grabar": "lucea-shell grabar",
            "repeatable_binding_subir": "KEY_VOLUMEUP", "command_subir": "lucea-shell subir",
            "repeatable_binding_bajar": "KEY_VOLUMEDOWN", "command_bajar": "lucea-shell bajar",
            "binding_silencio": "KEY_MUTE", "command_silencio": "lucea-shell silencio",
        },
        "workarounds": {"dynamic_repaint_delay": "true"},
    }
    return ini


def ini_texto(ini, extra=None):
    """extra: ruta de un .ini con ajustes propios de la persona, que mandan sobre los nuestros."""
    if extra and os.path.exists(extra):
        x = configparser.RawConfigParser(strict=False, interpolation=None)
        x.optionxform = str
        try:
            x.read(extra, encoding="utf-8")
            ini = copy.deepcopy(ini)
            for s in x.sections():
                ini.setdefault(s, {}).update(x.items(s))
        except configparser.Error as err:
            print("wayfire-extra.ini no se entiende:", err, flush=True)
    sal = ["# Lo genera Lucea Shell. Para cambios propios usa ~/.config/lucea/wayfire-extra.ini\n"]
    for s, pares in ini.items():
        sal.append(f"[{s}]")
        sal += [f"{k} = {v}" for k, v in pares.items()]
        sal.append("")
    return "\n".join(sal)


def ruta_wayfire():
    return os.path.join(dir_conf(), "wayfire.ini")


def aplicar_wayfire(conf):
    texto = ini_texto(wayfire_ini(conf), os.path.join(dir_conf(), "wayfire-extra.ini"))
    try:
        with open(ruta_wayfire(), encoding="utf-8") as f:
            if f.read() == texto:
                return False
    except OSError:
        pass
    os.makedirs(dir_conf(), exist_ok=True)
    # Wayfire vigila este archivo: se escribe en su sitio, no se sustituye
    with open(ruta_wayfire(), "w", encoding="utf-8") as f:
        f.write(texto)
    return True


class Wayfire:
    """Cliente de la comunicación con Wayfire: 4 bytes con la longitud y un JSON."""

    def __init__(self, ruta=None):
        self.s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self.s.connect(ruta or os.environ["WAYFIRE_SOCKET"])

    def _leer(self, n):
        b = b""
        while len(b) < n:
            t = self.s.recv(n - len(b))
            if not t:
                raise ConnectionError("Wayfire se ha cerrado")
            b += t
        return b

    def recibir(self):
        return json.loads(self._leer(struct.unpack("<I", self._leer(4))[0]))

    def pedir(self, metodo, **datos):
        m = json.dumps({"method": metodo, "data": datos}).encode()
        self.s.sendall(struct.pack("<I", len(m)) + m)
        return self.recibir()

    def ventanas(self):
        r = self.pedir("window-rules/list-views")
        return [v for v in r if v.get("role") == "toplevel" and v.get("mapped")] if isinstance(r, list) else []
