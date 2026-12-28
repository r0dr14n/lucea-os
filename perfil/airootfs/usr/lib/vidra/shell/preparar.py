#!/usr/bin/python3
"""Deja lista la configuración antes de abrir Wayfire."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nucleo  # noqa: E402

conf = nucleo.cargar()
if not os.path.exists(nucleo.ruta_conf()):
    nucleo.guardar(conf)
nucleo.aplicar_wayfire(conf)
