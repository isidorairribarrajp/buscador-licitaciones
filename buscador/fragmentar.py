"""Divide las páginas en fragmentos (chunks) con traslape, sin cortar palabras."""
from __future__ import annotations

import re
from dataclasses import dataclass

from .extraer import Pagina


@dataclass(frozen=True)
class Fragmento:
    id: int
    doc: str
    pagina: int
    texto: str


def limpiar(texto: str) -> str:
    texto = texto.replace("­", "")              # guiones blandos
    texto = re.sub(r"-\n(\w)", r"\1", texto)          # palabras cortadas al final de línea
    return re.sub(r"\s+", " ", texto).strip()


def partir(texto: str, largo: int = 900, traslape: int = 150) -> list[str]:
    """Ventanas de ~`largo` caracteres que terminan en un espacio; cada una repite
    los últimos ~`traslape` caracteres de la anterior para no perder contexto."""
    if traslape >= largo:
        raise ValueError("el traslape debe ser menor que el largo")
    texto = limpiar(texto)
    if len(texto) <= largo:
        return [texto] if texto else []
    trozos, i = [], 0
    while i < len(texto):
        fin = min(i + largo, len(texto))
        if fin < len(texto):
            corte = texto.rfind(" ", i + largo // 2, fin)
            fin = corte if corte != -1 else fin
        trozos.append(texto[i:fin].strip())
        if fin >= len(texto):
            break
        siguiente = texto.find(" ", max(fin - traslape, i + 1))
        i = siguiente + 1 if siguiente != -1 and siguiente < fin else fin
    return [t for t in trozos if t]


def fragmentar(paginas: list[Pagina], largo: int = 900, traslape: int = 150,
               minimo: int = 80) -> list[Fragmento]:
    res: list[Fragmento] = []
    for p in paginas:
        for t in partir(p.texto, largo, traslape):
            if len(t) >= minimo:          # descarta pies de página y páginas casi vacías
                res.append(Fragmento(len(res), p.doc, p.pagina, t))
    return res
