"""Paquetes de iconos que no son de Lucea: encontrarlos, instalarlos desde un archivo y listar sus dibujos. No importa GTK."""
import configparser
import os
import shutil
import stat
import tarfile
import tempfile
import zipfile

import nucleo

TOPE_BYTES, TOPE_ARCHIVOS = 3 * 1000 ** 3, 400_000
PROHIBIDOS = {"hicolor", "default", "Adwaita"}


class NoVale(Exception):
    """El archivo no trae un paquete de iconos que se pueda usar."""


def cuenta(tamanos):
    n = total = 0
    for t in tamanos:
        n, total = n + 1, total + t
        if n > TOPE_ARCHIVOS or total > TOPE_BYTES:
            raise NoVale("Es demasiado grande para ser un paquete de iconos")


def _filtro(m, destino):
    # Lo que apunte fuera de la carpeta se salta, y con ello los trucos para escribir en otro sitio
    try:
        return tarfile.data_filter(m, destino)
    except tarfile.FilterError:
        return None


def desempaquetar(archivo, destino):
    if zipfile.is_zipfile(archivo):
        with zipfile.ZipFile(archivo) as z:
            infos = z.infolist()
            cuenta(i.file_size for i in infos)
            enlaces = [i for i in infos if stat.S_ISLNK(i.external_attr >> 16)]
            for i in infos:
                if i not in enlaces:
                    z.extract(i, destino)
            raiz = os.path.realpath(destino)
            for i in enlaces:       # zipfile no los hace: se crean al final y solo si no salen de la carpeta
                a, sitio = z.read(i).decode("utf-8", "replace"), os.path.normpath(os.path.join(raiz, i.filename))
                final = os.path.normpath(os.path.join(os.path.dirname(sitio), a))
                if not os.path.isabs(a) and sitio.startswith(raiz + os.sep) and final.startswith(raiz + os.sep) and not os.path.lexists(sitio):
                    os.makedirs(os.path.dirname(sitio), exist_ok=True)
                    os.symlink(a, sitio)
        return
    try:
        with tarfile.open(archivo) as t:
            miembros = t.getmembers()
            cuenta(m.size for m in miembros)
            t.extractall(destino, miembros, filter=_filtro)
    except tarfile.TarError as e:
        raise NoVale("Tiene que ser un .zip o un .tar.gz, .tar.xz o .tar.zst") from e


def instalar(archivo):
    """Instala los paquetes que traiga el archivo y devuelve sus carpetas."""
    casa = nucleo.iconos_mios()
    os.makedirs(casa, exist_ok=True)
    tmp = tempfile.mkdtemp(prefix=".lucea-", dir=casa)
    try:
        desempaquetar(archivo, tmp)
        temas = []
        for base, carpetas, ficheros in os.walk(tmp):
            hondo = os.path.relpath(base, tmp).count(os.sep) + 1 if base != tmp else 0
            if "index.theme" in ficheros:
                carpetas[:] = []
                n = os.path.basename(archivo).split(".")[0] if base == tmp else os.path.basename(base)
                if nucleo.leer_tema(base) and nucleo.nombre_de_tema(n) and n not in PROHIBIDOS and not n.startswith("Lucea-"):
                    temas.append((n, base))
            elif hondo >= 3:
                carpetas[:] = []
        if not temas:
            raise NoVale("Ahí no hay ningún paquete de iconos")
        puestos = []
        for n, base in temas:
            final = os.path.join(casa, n)
            viejo = tempfile.mkdtemp(prefix=".lucea-viejo-", dir=casa) if os.path.lexists(final) else None
            if viejo:
                os.rename(final, os.path.join(viejo, n))
            if base == tmp:
                shutil.copytree(base, final, symlinks=True)
            else:
                os.rename(base, final)
            if viejo:
                shutil.rmtree(viejo, ignore_errors=True)
            puestos.append(n)
        return puestos
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def dibujos(carpeta):
    """Los iconos de aplicación de un paquete, sin repetir: [(ruta, nombres)]. De cada uno, el más grande."""
    cp = configparser.ConfigParser(interpolation=None, strict=False)
    try:
        cp.read(os.path.join(carpeta, "index.theme"), encoding="utf-8")
        dirs = cp.get("Icon Theme", "Directories", fallback="").split(",")
    except (configparser.Error, UnicodeDecodeError):
        return []
    mejor = {}
    for d in filter(None, (x.strip() for x in dirs)):
        if not cp.has_section(d) or cp.get(d, "Context", fallback="").lower() != "applications" or "symbolic" in d:
            continue
        try:
            lado = 4096 if cp.get(d, "Type", fallback="").lower() == "scalable" else int(cp.get(d, "Size", fallback="0"))
            hay = os.listdir(os.path.join(carpeta, d))
        except (OSError, ValueError):
            continue
        for f in hay:
            n, ext = os.path.splitext(f)
            if ext in (".svg", ".png") and not n.startswith("lucea-") and lado > mejor.get(n, (0,))[0]:
                mejor[n] = (lado, os.path.join(carpeta, d, f))
    grupos = {}
    for n, (_l, ruta) in mejor.items():
        real = os.path.realpath(ruta)
        if os.path.exists(real):
            grupos.setdefault(real, []).append(n)
    return sorted(((r, sorted(ns)) for r, ns in grupos.items()), key=lambda x: x[1][0].split(".")[-1].casefold())
