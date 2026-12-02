"""Mide qué tan bien encuentra cada método el fragmento correcto.

Un acierto = un fragmento recuperado que es del documento esperado Y contiene la frase
esperada. Métricas: Recall@1, Recall@5 y MRR (posición del primer acierto)."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from buscador.__main__ import INDICE  # noqa: E402
from buscador.busqueda import Indice  # noqa: E402

MODOS = ("palabras", "significado", "hibrida", "rerank")


def main(k: int = 10) -> None:
    idx = Indice.abrir(INDICE)
    preguntas = [json.loads(l) for l in open(Path(__file__).parent / "preguntas.jsonl", encoding="utf-8")]
    tabla = {m: {"r1": 0, "r5": 0, "mrr": 0.0} for m in MODOS}
    fallas = []
    for q in preguntas:
        for m in MODOS:
            frs = idx.buscar(q["pregunta"], m, k)
            pos = next((i for i, f in enumerate(frs, 1)
                        if q["doc"] in f.doc and re.search(q["frase"], f.texto, re.I)), None)
            if pos:
                tabla[m]["r1"] += pos == 1
                tabla[m]["r5"] += pos <= 5
                tabla[m]["mrr"] += 1 / pos
            elif m == "rerank":
                fallas.append(q["pregunta"])
    n = len(preguntas)
    print(f"{n} preguntas · {len(idx.fragmentos)} fragmentos\n")
    print(f"{'método':<13}{'Recall@1':>10}{'Recall@5':>10}{'MRR':>8}")
    for m in MODOS:
        t = tabla[m]
        print(f"{m:<13}{t['r1']/n:>10.0%}{t['r5']/n:>10.0%}{t['mrr']/n:>8.2f}")
    if fallas:
        print("\nEl rerank no encontró:", *fallas, sep="\n  - ")


if __name__ == "__main__":
    main()
