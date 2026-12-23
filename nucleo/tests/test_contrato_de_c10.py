"""DT-124: el doble de C-10 de estas pruebas se verifica contra el OpenAPI publicado; sin contrato montado no probaría nada."""


def test_el_doble_de_c10_tiene_contrato(c10):
    assert c10.contrato is not None, "falta docs/contratos/ms-conocimiento.openapi.json (CONTRATOS_DIR)"
