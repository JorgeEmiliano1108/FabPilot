"""Contrato de BuscadorDeRepuestos (T-04 → C-03, TL-2). El endpoint de C-03 no existe (HU-07, DT-17).

Condición firme (Matriz §6.3, T-04): solo el catálogo de la PYME de la alerta.
[Supuesto] El grafo envía a T-04 la FRASE de la causa probable (abastecimiento en grafo_langgraph.py), no una palabra clave:
coincide el repuesto cuyo nombre contiene alguna palabra de 4 letras o más del texto, sin distinguir mayúsculas. HU-07 debe
fijar la búsqueda real (palabras vacías, acentos, relevancia); una contención literal del texto completo no encontraría nada.
"""
from ms_agentes.dominio.modelos import Repuesto

RODAMIENTO = Repuesto(id=5, nombre="Rodamiento 6205-2RS", precio=1250.0)
FILTRO = Repuesto(id=6, nombre="Filtro de aceite", precio=180.0)


def test_encuentra_por_una_palabra_del_texto_contenida_en_el_nombre_sin_distinguir_mayusculas(fabrica_nucleo):
    buscador = fabrica_nucleo.repuestos((1, RODAMIENTO), (1, FILTRO))
    assert buscador.buscar(1, "RODAMIENTO") == [RODAMIENTO]


def test_encuentra_con_una_frase_como_la_que_envia_el_grafo(fabrica_nucleo):
    buscador = fabrica_nucleo.repuestos((1, RODAMIENTO), (1, FILTRO))
    assert buscador.buscar(1, "Desgaste del rodamiento del husillo") == [RODAMIENTO]


def test_las_palabras_cortas_no_producen_coincidencias(fabrica_nucleo):
    assert fabrica_nucleo.repuestos((1, FILTRO)).buscar(1, "Falla de eje") == []  # «de» está en «Filtro de aceite», pero es una palabra corta


def test_los_acentos_y_las_mayusculas_no_impiden_encontrar_el_repuesto(fabrica_nucleo):
    buscador = fabrica_nucleo.repuestos((1, Repuesto(id=7, nombre="Cojinete Ámbar", precio=10.0)))
    assert buscador.buscar(1, "COJINETE AMBAR") == [Repuesto(id=7, nombre="Cojinete Ámbar", precio=10.0)]


def test_una_causa_con_palabras_vacias_no_descarta_candidatos_validos(fabrica_nucleo):
    buscador = fabrica_nucleo.repuestos((1, RODAMIENTO))
    assert buscador.buscar(1, "de el la") == []
    assert buscador.buscar(1, "de el rodamiento") == [RODAMIENTO]


def test_un_texto_sin_coincidencias_devuelve_una_lista_vacia(fabrica_nucleo):
    assert fabrica_nucleo.repuestos((1, RODAMIENTO)).buscar(1, "turbina") == []


def test_solo_busca_en_el_catalogo_de_la_pyme_pedida(fabrica_nucleo):
    buscador = fabrica_nucleo.repuestos((1, RODAMIENTO), (2, FILTRO))
    assert buscador.buscar(1, "filtro") == []  # existe, pero en el catálogo de otra PYME (RF-02)
    assert buscador.buscar(2, "filtro") == [FILTRO]
