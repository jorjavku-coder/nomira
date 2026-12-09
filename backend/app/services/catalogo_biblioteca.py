"""Catálogos de claves de referencia que cualquier despacho puede agregar con un clic.

Se agregan siempre como BORRADOR: el cálculo solo usa un catálogo cuando una persona del despacho lo revisa y lo
activa. Si el de referencia no corresponde a sus recibos, el despacho sube el suyo desde PDF.
"""
from __future__ import annotations

from .semilla import RUTA_REFERENCIA, leer_referencia

_BIBLIOTECA = [
    {"id": "edomex-gobierno", "nombre": "Gobierno del Estado de México — percepciones",
     "descripcion": "Claves de percepciones de los recibos del Gobierno del Estado de México (sector central y magisterio estatal, "
                    "cotizan al ISSEMYM), de 4 dígitos: 0102 sueldo base, 0103 otro sueldo magisterio, 0104 compensación…",
     "fuente": "Transcripción del catálogo de prestaciones con el que empezó Nomira. Verifíquelo contra el documento de su dependencia "
               "y desactive las claves que no deban sumarse.",
     "archivo": RUTA_REFERENCIA.name, "leer": leer_referencia},
]


def lista() -> list[dict]:
    return [b | {"claves": len(b["leer"]())} for b in _BIBLIOTECA]


def obtener(bid: str) -> dict | None:
    return next((b for b in _BIBLIOTECA if b["id"] == bid), None)
