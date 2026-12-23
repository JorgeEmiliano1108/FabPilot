"""RF-22: la nota técnica del informe sale de la entrada más reciente de la Bitácora de esa Máquina."""
from aplicaciones.bitacora.models import Entrada
from nucleo_comun.roles import Rol

URL = "/api/v1/informes/tecnico/"


def nota_de(contenido):
    """El texto de la sección, sin lo que sigue después del siguiente encabezado."""
    return contenido.split("## Nota técnica del técnico", 1)[1].split("\n## ", 1)[0]


def test_la_nota_es_el_texto_de_la_entrada_mas_reciente(crear_usuario, cliente_de, pyme_a, maquina_a):
    Entrada.objects.create(pyme=pyme_a, maquina=maquina_a, actor_tipo=Entrada.ActorTipo.PERSONA,
                           tipo=Entrada.Tipo.NOTA_TECNICA, accion="Primera revisión del husillo")
    Entrada.objects.create(pyme=pyme_a, maquina=maquina_a, actor_tipo=Entrada.ActorTipo.PERSONA,
                           tipo=Entrada.Tipo.NOTA_TECNICA, accion="Última revisión: se ajustó la correa")
    cliente = cliente_de(crear_usuario(Rol.TECNICO, pyme_a))

    r = cliente.get(URL, {"maquina_id": maquina_a.pk})

    assert r.status_code == 200
    contenido = r.content.decode()
    assert "## Nota técnica del técnico" in contenido
    nota = nota_de(contenido)
    assert "Última revisión: se ajustó la correa" in nota
    assert "Primera revisión del husillo" not in nota


def test_sin_entradas_la_nota_es_texto_fijo(crear_usuario, cliente_de, pyme_a, maquina_a):
    cliente = cliente_de(crear_usuario(Rol.TECNICO, pyme_a))

    r = cliente.get(URL, {"maquina_id": maquina_a.pk})

    assert r.status_code == 200
    assert "Sin nota registrada" in nota_de(r.content.decode())


def test_la_nota_no_expone_otra_pyme_ni_correos(crear_usuario, cliente_de, pyme_a, pyme_b, maquina_a, maquina_b):
    tecnico = crear_usuario(Rol.TECNICO, pyme_a, email="tecnico-privado@prueba.mx")
    Entrada.objects.create(pyme=pyme_a, maquina=maquina_a, actor_tipo=Entrada.ActorTipo.PERSONA,
                           tipo=Entrada.Tipo.NOTA_TECNICA, usuario=tecnico, accion="Revisión técnica")
    Entrada.objects.create(pyme=pyme_b, maquina=maquina_b, actor_tipo=Entrada.ActorTipo.PERSONA,
                           tipo=Entrada.Tipo.NOTA_TECNICA, accion="Secreto de otra PYME")
    cliente = cliente_de(tecnico)

    contenido = cliente.get(URL, {"maquina_id": maquina_a.pk}).content.decode()

    assert "Revisión técnica" in nota_de(contenido)
    assert "Secreto de otra PYME" not in contenido
    assert "tecnico-privado@prueba.mx" not in contenido


def test_un_correo_dentro_del_texto_de_la_entrada_no_se_publica(crear_usuario, cliente_de, pyme_a, maquina_a):
    Entrada.objects.create(pyme=pyme_a, maquina=maquina_a, actor_tipo=Entrada.ActorTipo.PERSONA,
                           tipo=Entrada.Tipo.NOTA_TECNICA, accion="Revisión con juan.perez@ejemplo.mx")
    cliente = cliente_de(crear_usuario(Rol.TECNICO, pyme_a))

    contenido = cliente.get(URL, {"maquina_id": maquina_a.pk}).content.decode()

    assert "juan.perez@ejemplo.mx" not in contenido
