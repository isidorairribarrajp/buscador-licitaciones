from buscador.busqueda import rrf, tokens
from buscador.extraer import Pagina
from buscador.fragmentar import fragmentar, limpiar, partir


def test_limpiar_une_palabras_cortadas_y_espacios():
    assert limpiar("fil-\ntros   HEPA\n\n H13") == "filtros HEPA H13"


def test_partir_respeta_largo_y_traslapa():
    texto = " ".join(f"palabra{i}" for i in range(400))
    trozos = partir(texto, largo=200, traslape=50)
    assert len(trozos) > 1
    assert all(len(t) <= 200 for t in trozos)
    # el comienzo de cada trozo aparece al final del anterior (traslape)
    for a, b in zip(trozos, trozos[1:]):
        assert b.split()[0] in a


def test_partir_texto_corto_queda_entero():
    assert partir("garantía de 365 días") == ["garantía de 365 días"]


def test_fragmentar_descarta_pies_de_pagina():
    pags = [Pagina("doc", 1, "Página 1 de 9"), Pagina("doc", 2, "x " * 300)]
    frs = fragmentar(pags, largo=200, traslape=40, minimo=80)
    assert frs and all(f.pagina == 2 for f in frs)
    assert [f.id for f in frs] == list(range(len(frs)))


def test_tokens_sin_tildes_ni_mayusculas():
    assert tokens("Garantía de Fiel Cumplimiento: 5%") == ["garantia", "de", "fiel", "cumplimiento"]


def test_rrf_premia_lo_que_aparece_arriba_en_ambas_listas():
    assert rrf([[1, 2, 3], [3, 1, 4]])[0] == 1
    assert set(rrf([[1], [2]])) == {1, 2}
