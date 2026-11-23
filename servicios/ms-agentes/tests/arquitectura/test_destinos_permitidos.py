"""S-5 / DT-47 / ADR 0009: el adaptador solo habla con una lista fija de hosts; una URL recibida como dato no puede elegir destino."""
import pytest

from ms_agentes.dominio.destinos import DestinoNoPermitido, destino_permitido


@pytest.mark.parametrize("url", [
    "https://api.langsmith.com/v1/runs",
    "http://proveedor-llm.interna:8000/v1/chat",
    "http://ms-modelo:8080/v1/chat/completions",  # servidor local de Qwen3-4B (ADR 0026)
])
def test_los_destinos_de_la_lista_son_aceptados(url):
    assert destino_permitido(url) is True


@pytest.mark.parametrize("url", [
    "http://servidor-atacante.evil/x",
    "https://api.langsmith.com.attacker.com/x",   # sufijo engañoso
    "file:///etc/passwd",
    "http://169.254.169.254/latest/meta-data",    # metadata de la nube
    "no-es-una-url",
])
def test_un_destino_fuera_de_la_lista_se_rechaza(url):
    with pytest.raises(DestinoNoPermitido):
        destino_permitido(url)


def test_el_endpoint_de_trazas_se_valida_antes_de_construir_el_cliente():
    """DT-47: un endpoint inyectado por entorno no elude la lista (falla cerrado, sin enviar trazas)."""
    from ms_agentes.dominio.destinos import DestinoNoPermitido, verificar_destino_de_trazas

    assert verificar_destino_de_trazas("https://api.langsmith.com/v1") is True
    with pytest.raises(DestinoNoPermitido):
        verificar_destino_de_trazas("http://atacante.evil/trazas")
