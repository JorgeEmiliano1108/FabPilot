"""Consultas, tiempo y tamaño de cada lista con 5 y con 25 máquinas. Lo ejecuta `rendimiento.sh` dentro de la imagen.

Todo ocurre en una transacción que se deshace al final.
"""
import time, uuid
from datetime import timedelta, date
from decimal import Decimal
from django.conf import settings
settings.ALLOWED_HOSTS=['*']
from django.db import connection
from django.utils import timezone
from rest_framework.test import APIClient
from aplicaciones.pymes.models import Pyme
from aplicaciones.cuentas.models import Usuario
from aplicaciones.activos.models import Maquina
from aplicaciones.paros.models import Paro
from aplicaciones.alertas.models import Alerta, Diagnostico, Evidencia
from aplicaciones.notificaciones.models import Notificacion
from nucleo_comun.roles import Rol
ahora=timezone.now()
def mundo(n_maq,n_alertas,n_paros):
    p=Pyme.objects.create(nombre=f'P{uuid.uuid4().hex[:6]}',limite_monto='100')
    u=Usuario(email=f'{uuid.uuid4().hex[:6]}@x.mx',nombre='T',rol=Rol.TECNICO,pyme=p); u.set_unusable_password(); u.save()
    ms=Maquina.objects.bulk_create([Maquina(pyme=p,nombre=f'M{i}',marca='Haas',modelo='VF-2',numero_serie=f'S{i}',umbral=Decimal('.7'),fecha_compra=date(2024,1,1)) for i in range(n_maq)])
    al=Alerta.objects.bulk_create([Alerta(pyme=p,maquina=ms[i%n_maq],puntaje=Decimal('.8'),umbral=Decimal('.7')) for i in range(n_alertas)])
    ds=Diagnostico.objects.bulk_create([Diagnostico(pyme=p,alerta=a,estado='completo',causa_probable='c') for a in al])
    Evidencia.objects.bulk_create([Evidencia(pyme=p,diagnostico=d,tipo='lectura',referencia=f'l{i}') for d in ds for i in range(2)])
    Paro.objects.bulk_create([Paro(pyme=p,maquina=ms[i%n_maq],inicio=ahora-timedelta(hours=i+2),fin=ahora-timedelta(hours=i+1),captured_at=ahora,tipo='no_planificado',causa='x',registrado_por=u) for i in range(n_paros)])
    Notificacion.objects.bulk_create([Notificacion(pyme=p,tipo='mantenimiento',titulo='t',cuerpo='c',referencia_id=f'maquina:{ms[i%n_maq].pk}:{i}') for i in range(n_maq)])
    c=APIClient(); c.force_authenticate(u); return c
from django.db import transaction
class Fin(Exception): pass
try:
  with transaction.atomic():
    chico=mundo(5,10,50); grande=mundo(25,100,1000)
    with connection.cursor() as c: c.execute('ANALYZE')
    for ruta in ['/api/v1/hoy/','/api/v1/maquinas/','/api/v1/maquinas/panel/','/api/v1/paros/','/api/v1/alertas/','/api/v1/diagnosticos/','/api/v1/notificaciones/','/api/v1/mantenimiento/','/api/v1/bitacora/','/api/v1/tablero/']:
        fila=[]
        for c in (chico,grande):
            c.get(ruta)
            q=[]
            with connection.execute_wrapper(lambda ex,sql,p,m,ctx:(q.append(sql),ex(sql,p,m,ctx))[1]): r=c.get(ruta)
            ts=[]
            for _ in range(3):
                t=time.perf_counter(); c.get(ruta); ts.append((time.perf_counter()-t)*1000)
            fila.append(f'{r.status_code} consultas={len(q)} ms={sorted(ts)[1]:.0f} KB={len(r.content)/1024:.0f}')
        print('MEDIDA',ruta,'| 5 maq:',fila[0],'| 25 maq:',fila[1],flush=True)
    raise Fin
except Fin: pass
