"""S11 - Re-ranking de fragmentos: $(". consulta") exacta y procedencia reciente primero."""
from ms_conocimiento.dominio.reranking import rerankear


def frag(id, texto, pagina=1, fecha="", hash_contenido=""):
    return {"fragmento_id": id, "texto": texto, "pagina": pagina,
            "fecha_verificacion": fecha, "hash_contenido": hash_contenido}


def test_la_frase_exacta_sube_y_el_ruido_baja():
    fragmentos = [
        frag(1, "Revisión general del modelo y su historia."),
        frag(2, "Cambiar el aceite del husillo cada 500 horas."),
        frag(3, "Cambiar aceite cada 500 horas. Nota de seguridad."),
    ]
    orden = rerankear(fragmentos, "cambiar aceite cada 500 horas")
    assert [f["fragmento_id"] for f in orden] == [2, 3, 1]


def test_la_fecha_de_verificacion_desempata_sin_cambiar_la_relevancia():
    fragmentos = [
        frag(1, "cambiar aceite cada 500 horas", fecha="2025-01-01", hash_contenido="a"),
        frag(2, "cambiar aceite cada 500 horas", fecha="2026-12-01", hash_contenido="b"),
    ]
    assert [f["fragmento_id"] for f in rerankear(fragmentos, "cambiar aceite")] == [2, 1]


def test_duplicados_por_hash_se_deprimen():
    fragmentos = [
        frag(1, "cambiar aceite cada 500 horas", hash_contenido="mismo"),
        frag(2, "cambiar aceite cada 500 horas", hash_contenido="mismo"),
        frag(3, "cambiar aceite cada 500 horas", hash_contenido="otro"),
    ]
    orden = rerankear(fragmentos, "cambiar aceite")
    assert orden[0]["fragmento_id"] in (1, 3)
