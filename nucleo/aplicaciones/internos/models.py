"""Caché de replay de los tokens de servicio (DT-97, ADR 0006): cada `jti` se acepta una sola vez mientras el token vive.

Vive en PostgreSQL y no en memoria porque gunicorn corre con varios procesos: con una caché por proceso, el mismo token entraría
una vez en cada worker. La clave primaria hace la comprobación atómica: el segundo INSERT del mismo `jti` falla."""
from django.db import models


class JtiConsumido(models.Model):
    jti = models.CharField(max_length=64, primary_key=True)
    caduca = models.DateTimeField(db_index=True)

    class Meta:
        db_table = "internos_jti_consumido"
