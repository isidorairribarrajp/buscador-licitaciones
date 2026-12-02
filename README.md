# Buscador semántico de bases de licitación (RAG)

*English summary below.*

Busca por **significado** en las bases de licitaciones públicas chilenas (Mercado Público) y responde preguntas **citando la página exacta** de donde sale cada dato.

> «¿Pueden pedir muestras del producto?» → encuentra la cláusula aunque diga *«entrega de muestras con tal de corroborar el cumplimiento de las especificaciones»*.

Nació de un problema real: en una pyme que postula a licitaciones de hospitales, cada proceso trae 20–60 páginas de bases. Buscar con Ctrl+F falla cuando cada hospital redacta lo mismo con otras palabras, y la mitad de los PDF son escaneados.

## Cómo funciona

```
PDF ──► texto (PyMuPDF) ──► OCR si es escaneado (ocrmypdf + Tesseract)
    ──► fragmentos de ~900 caracteres con 150 de traslape + encabezado del documento
    ──► embeddings (multilingual-e5-small)  +  índice BM25
pregunta ──► búsqueda híbrida (vectores + BM25, fusión RRF) ──► reranker (cross-encoder)
         ──► Claude responde solo con esos fragmentos y cita [n] cada dato
```

| Pieza | Elección | Por qué |
|---|---|---|
| Embeddings | `intfloat/multilingual-e5-small` | multilingüe, 384 dim., corre en un notebook de 8 GB |
| Búsqueda por palabras | BM25 (sin tildes) | los códigos, normas (EN 1822, MERV) y nombres propios se encuentran mejor por palabra exacta |
| Fusión | Reciprocal Rank Fusion | combina dos rankings sin calibrar puntajes |
| Reranker | `cross-encoder/mmarco-mMiniLMv2-L12-H384-v1` | lee pregunta y fragmento juntos; reordena los 30 mejores |
| Respuesta | Claude (CLI) | solo con los fragmentos recuperados; si no está, dice que no está |

## Evaluación

Un set de preguntas redactadas **con otras palabras** que las bases, cada una con el documento y la frase que prueba la respuesta (`evaluacion/preguntas.jsonl`). Un acierto es recuperar ese fragmento.


Corpus completo: **30 bases de licitación (3.901 fragmentos), 25 preguntas**.

| Método | Recall@1 | Recall@5 | MRR |
|---|---:|---:|---:|
| Solo palabras (BM25) | 28 % | 52 % | 0,39 |
| Solo significado (embeddings) | 28 % | 56 % | 0,40 |
| Híbrida (RRF) | 36 % | 80 % | 0,51 |
| Híbrida + reranker | **52 %** | **84 %** | **0,66** |

La búsqueda híbrida es la que más suma: cada método por separado falla en preguntas distintas (BM25 en las paráfrasis; los embeddings en códigos y normas), y la fusión recupera ambas. El reranker sube sobre todo el primer lugar.

**Lo que todavía falla** (4 de 25): por ejemplo, el peso del precio dentro de una tabla de evaluación escaneada, o cláusulas que solo se responden juntando dos partes distintas de las bases. Próximos pasos: extraer las tablas como estructura y probar fragmentos más grandes para cláusulas largas.

## Uso

```bash
python -m venv .venv && .venv/bin/pip install -r requirements.txt
./ocr.sh datos/bases datos/ocr                # OCR solo donde hace falta
.venv/bin/python -m buscador indexar datos/ocr
.venv/bin/python -m buscador buscar "¿cuánto es la multa por atraso?"
.venv/bin/python -m buscador preguntar "¿hay que despachar a Tierra del Fuego?"
.venv/bin/python evaluacion/evaluar.py
.venv/bin/python -m pytest
```

Los PDF no se incluyen en el repositorio; son documentos públicos descargables desde Mercado Público.

---

## English summary

Semantic search and question answering over Chilean public-procurement tender documents (30 PDFs, many scanned). Pipeline: PyMuPDF text extraction with OCR fallback (ocrmypdf), 900-character chunks with contextual headers, multilingual-e5-small embeddings plus BM25, Reciprocal Rank Fusion, a cross-encoder reranker, and Claude answering **only** from retrieved chunks with a citation for every claim.

Evaluated on a 25-question golden set written with different wording than the documents: Recall@5 goes from **52 % (BM25 only) to 84 % (hybrid + reranker)**, and Recall@1 from 28 % to 52 %. Remaining misses involve scanned scoring tables and clauses split across sections; next steps are table-aware extraction and larger chunks for long clauses.
