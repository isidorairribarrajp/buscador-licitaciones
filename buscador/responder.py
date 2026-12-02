"""RAG: recupera los fragmentos y le pide a Claude una respuesta que cite cada dato.

Usa la CLI `claude -p` (Claude Code) con la sesión del usuario, sin API key.
"""
from __future__ import annotations

import os
import shutil
import subprocess

from .fragmentar import Fragmento

SISTEMA = (
    "Respondes preguntas sobre bases de licitación usando SOLO los fragmentos entregados. "
    "Cada afirmación lleva su cita [n]. Si los fragmentos no contienen la respuesta, "
    "di exactamente: «No aparece en los documentos recuperados.» No inventes."
)


def contexto(fragmentos: list[Fragmento]) -> str:
    return "\n\n".join(f"[{i}] ({f.doc}, p. {f.pagina})\n{f.texto}"
                       for i, f in enumerate(fragmentos, 1))


def responder(pregunta: str, fragmentos: list[Fragmento], modelo: str = "sonnet") -> str:
    claude = shutil.which("claude")
    if not claude:
        raise RuntimeError("No encontré la CLI `claude`; usa solo la búsqueda (--sin-respuesta).")
    env = {k: v for k, v in os.environ.items() if k != "ANTHROPIC_API_KEY"}
    prompt = f"Fragmentos:\n{contexto(fragmentos)}\n\nPregunta: {pregunta}"
    r = subprocess.run([claude, "-p", "--model", modelo, "--append-system-prompt", SISTEMA],
                       input=prompt, text=True, capture_output=True, timeout=180, env=env)
    if r.returncode != 0:
        raise RuntimeError(r.stderr.strip() or "claude devolvió un error")
    return r.stdout.strip()
