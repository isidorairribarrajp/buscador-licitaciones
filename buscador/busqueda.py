"""Tres formas de buscar: por palabras (BM25), por significado (vectores) e híbrida (RRF)."""
from __future__ import annotations

import json
import re
import unicodedata
from dataclasses import asdict
from pathlib import Path

import numpy as np
from rank_bm25 import BM25Okapi

from .fragmentar import Fragmento

MODELO = "intfloat/multilingual-e5-small"   # multilingüe, 384 dimensiones, corre en un notebook
RERANKER = "cross-encoder/mmarco-mMiniLMv2-L12-H384-v1"  # cross-encoder multilingüe


def tokens(texto: str) -> list[str]:
    """Minúsculas, sin tildes, solo palabras de 2+ caracteres (para BM25)."""
    t = unicodedata.normalize("NFD", texto.lower())
    t = "".join(c for c in t if unicodedata.category(c) != "Mn")
    return re.findall(r"[a-z0-9]{2,}", t)


def con_encabezado(f: Fragmento) -> str:
    """Contextual chunk header: el nombre del documento (hospital, código) va pegado al texto,
    porque las preguntas suelen nombrar el hospital y eso no aparece en cada página."""
    return f"{f.doc}\n{f.texto}"


def rrf(rankings: list[list[int]], k: int = 60) -> list[int]:
    """Reciprocal Rank Fusion: suma 1/(k + posición) de cada lista y reordena."""
    puntos: dict[int, float] = {}
    for ranking in rankings:
        for pos, idx in enumerate(ranking):
            puntos[idx] = puntos.get(idx, 0.0) + 1.0 / (k + pos + 1)
    return sorted(puntos, key=lambda i: -puntos[i])


class Indice:
    def __init__(self, fragmentos: list[Fragmento], vectores: np.ndarray, modelo=None):
        self.fragmentos = fragmentos
        self.vectores = vectores                    # normalizados: producto punto = coseno
        self.bm25 = BM25Okapi([tokens(con_encabezado(f)) for f in fragmentos])
        self._modelo = modelo
        self._reranker = None

    # --- construcción y disco -------------------------------------------------
    @staticmethod
    def cargar_modelo():
        from sentence_transformers import SentenceTransformer
        return SentenceTransformer(MODELO)

    @classmethod
    def construir(cls, fragmentos: list[Fragmento], modelo=None) -> "Indice":
        modelo = modelo or cls.cargar_modelo()
        vec = modelo.encode([f"passage: {con_encabezado(f)}" for f in fragmentos], batch_size=32,
                            normalize_embeddings=True, show_progress_bar=True)
        return cls(fragmentos, np.asarray(vec, dtype=np.float32), modelo)

    def guardar(self, carpeta: Path) -> None:
        carpeta.mkdir(parents=True, exist_ok=True)
        np.save(carpeta / "vectores.npy", self.vectores)
        with open(carpeta / "fragmentos.jsonl", "w", encoding="utf-8") as f:
            for fr in self.fragmentos:
                f.write(json.dumps(asdict(fr), ensure_ascii=False) + "\n")

    @classmethod
    def abrir(cls, carpeta: Path) -> "Indice":
        frs = [Fragmento(**json.loads(l)) for l in open(carpeta / "fragmentos.jsonl", encoding="utf-8")]
        return cls(frs, np.load(carpeta / "vectores.npy"))

    # --- búsqueda ---------------------------------------------------------------
    def _vector(self, pregunta: str) -> np.ndarray:
        if self._modelo is None:
            self._modelo = self.cargar_modelo()
        return self._modelo.encode([f"query: {pregunta}"], normalize_embeddings=True)[0]

    def por_palabras(self, pregunta: str, n: int = 50) -> list[int]:
        puntos = self.bm25.get_scores(tokens(pregunta))
        return [int(i) for i in np.argsort(-puntos)[:n] if puntos[i] > 0]

    def por_significado(self, pregunta: str, n: int = 50) -> list[int]:
        sim = self.vectores @ self._vector(pregunta)
        return [int(i) for i in np.argsort(-sim)[:n]]

    def hibrida(self, pregunta: str, n: int = 50) -> list[int]:
        return rrf([self.por_palabras(pregunta, n), self.por_significado(pregunta, n)])[:n]

    def rerank(self, pregunta: str, n: int = 30) -> list[int]:
        """Híbrida y después un cross-encoder que lee pregunta y fragmento juntos y
        reordena los `n` mejores (más lento, más preciso)."""
        if self._reranker is None:
            from sentence_transformers import CrossEncoder
            self._reranker = CrossEncoder(RERANKER, max_length=512)
        cand = self.hibrida(pregunta, n)[:n]
        puntos = self._reranker.predict([(pregunta, con_encabezado(self.fragmentos[i])) for i in cand])
        return [cand[j] for j in np.argsort(-np.asarray(puntos))]

    def buscar(self, pregunta: str, modo: str = "hibrida", k: int = 5) -> list[Fragmento]:
        fn = {"palabras": self.por_palabras, "significado": self.por_significado,
              "hibrida": self.hibrida, "rerank": self.rerank}[modo]
        return [self.fragmentos[i] for i in fn(pregunta)[:k]]
