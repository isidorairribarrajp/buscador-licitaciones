"""Texto de los PDF de bases, página por página."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import fitz  # PyMuPDF


@dataclass(frozen=True)
class Pagina:
    doc: str      # nombre legible del documento (carpeta del proceso + archivo)
    pagina: int   # 1-indexada
    texto: str


def nombre_doc(pdf: Path, raiz: Path) -> str:
    rel = pdf.relative_to(raiz)
    carpeta = rel.parent.name or rel.parent.as_posix()
    return f"{carpeta} · {rel.name}"


def paginas(pdf: Path, raiz: Path) -> list[Pagina]:
    doc = nombre_doc(pdf, raiz)
    with fitz.open(pdf) as d:
        return [Pagina(doc, i + 1, p.get_text("text")) for i, p in enumerate(d)]


def todas(raiz: Path) -> list[Pagina]:
    res: list[Pagina] = []
    for pdf in sorted(raiz.rglob("*.pdf")):
        try:
            res.extend(paginas(pdf, raiz))
        except Exception as e:  # PDF dañado: se informa y se sigue
            print(f"no pude leer {pdf.name}: {e}")
    return res
