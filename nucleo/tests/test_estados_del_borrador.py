"""S3 / PL-12 / RF-09: la máquina de estados del borrador es una función pura, sin base de datos ni HTTP. Un borrador pendiente se aprueba o se
rechaza una sola vez (D-27: la decisión es final); cualquier otra transición es inválida."""
import pytest

from aplicaciones.ordenes.estados import Decision, Estado, TransicionInvalida, decidir


@pytest.mark.parametrize("decision,esperado", [(Decision.APROBAR, Estado.APROBADO), (Decision.RECHAZAR, Estado.RECHAZADO)])
def test_un_borrador_pendiente_se_aprueba_o_se_rechaza(decision, esperado):
    assert decidir(Estado.PENDIENTE, decision) is esperado


@pytest.mark.parametrize("decidido", [Estado.APROBADO, Estado.RECHAZADO])
@pytest.mark.parametrize("decision", list(Decision))
def test_un_borrador_ya_decidido_no_cambia_de_estado(decidido, decision):
    with pytest.raises(TransicionInvalida, match=decidido.value):
        decidir(decidido, decision)


def test_una_decision_desconocida_se_rechaza():
    with pytest.raises(ValueError):
        decidir(Estado.PENDIENTE, "editar")


def test_los_estados_son_los_del_glosario():
    assert [e.value for e in Estado] == ["pendiente", "aprobado", "rechazado"]   # D-25 (CONTEXT.md)
