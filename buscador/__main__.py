"""CLI:  python -m buscador indexar <carpeta_pdfs>
        python -m buscador buscar "pregunta" [--modo hibrida|significado|palabras] [--k 5]
        python -m buscador preguntar "pregunta"     (RAG: busca + responde con citas)"""
from __future__ import annotations

import argparse
import textwrap
from pathlib import Path

from .busqueda import Indice
from .extraer import todas
from .fragmentar import fragmentar

INDICE = Path(__file__).resolve().parent.parent / "datos" / "indice"


def main() -> None:
    ap = argparse.ArgumentParser(prog="buscador")
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("indexar"); a.add_argument("carpeta", type=Path)
    b = sub.add_parser("buscar"); b.add_argument("pregunta")
    b.add_argument("--modo", default="hibrida", choices=["rerank", "hibrida", "significado", "palabras"])
    b.add_argument("--k", type=int, default=5)
    c = sub.add_parser("preguntar"); c.add_argument("pregunta"); c.add_argument("--k", type=int, default=6)
    args = ap.parse_args()

    if args.cmd == "indexar":
        pags = todas(args.carpeta)
        frs = fragmentar(pags)
        print(f"{len(pags)} páginas → {len(frs)} fragmentos")
        Indice.construir(frs).guardar(INDICE)
        print(f"índice guardado en {INDICE}")
        return

    idx = Indice.abrir(INDICE)
    if args.cmd == "buscar":
        for i, f in enumerate(idx.buscar(args.pregunta, args.modo, args.k), 1):
            print(f"\n[{i}] {f.doc} · p. {f.pagina}\n" + textwrap.fill(f.texto[:400], 100))
    else:
        from .responder import responder
        frs = idx.buscar(args.pregunta, "rerank", args.k)
        print(responder(args.pregunta, frs))
        print("\nFuentes:")
        for i, f in enumerate(frs, 1):
            print(f"  [{i}] {f.doc} · p. {f.pagina}")


if __name__ == "__main__":
    main()
