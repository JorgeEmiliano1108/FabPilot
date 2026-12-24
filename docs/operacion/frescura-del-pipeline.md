# Frescura del pipeline de predicción

**Qué mide.** Que C-05 (ms-predicción) haya evaluado las Lecturas activas en los últimos 30 minutos
(dos intervalos de `ms-prediccion.timer`, que dispara cada 15). No mide `/salud`: un servicio que
responde pero no evalúa es el peor silencio, porque el panel dice «operativo».

**Cómo se ejecuta.** `verificar-frescura.timer` corre `infra/scripts/verificar-frescura.sh` a los
:05, :20, :35 y :50 de cada hora. La tarea pregunta a C-06 la última Lectura por Máquina (SA-01) y a
C-05 el último Puntaje (SA-02). Si una Máquina con Lecturas recientes tiene el Puntaje viejo, o
tiene Lecturas y ningún Puntaje, escribe un `EventoDeComponente` de nivel `aviso` en el componente
`Predicción` y el comando sale con código distinto de 0. El evento se deduplica por hora.

**Qué no es un fallo.**
- Una Máquina sin Lecturas recientes: no hay nada nuevo que evaluar; su Puntaje viejo no es un parón.
- Una evaluación que no superó el umbral y no creó Alerta: C-05 igual deja Puntaje.
- Ausencia de Lecturas en toda la PYME: no se puede distinguir de una planta parada y no se alarma.

**Cómo comprobarlo a mano.**
```bash
podman exec django python manage.py verificar_frescura --plazo 30
```
Imprime `{"ok": ..., "al_dia": ..., "atrasadas": [[pyme, maquina]], "sin_puntaje": [...]}`.
Los identificadores son de máquina, no nombres: el aviso no lleva datos de negocio.

**Qué revisar si avisa.**
1. `systemctl --user status ms-prediccion.timer` y `podman logs ms-prediccion`.
2. `podman logs django` busca `No se pudo consultar el último Puntaje` (C-05 caído o token rechazado).
3. Si C-05 está vivo, mirar si el lote ve Lecturas: `podman logs ms-telemetria`.
4. Si es una Máquina muda de verdad, su Puntaje no se actualizará; la regla solo alarma cuando hay
   Lecturas recientes, así que un aviso sostenido significa que sí llegan datos y C-05 no los procesa.

**A quién se avisa.** Al Administrador de la aplicación (R-05), que ve el evento en el panel. No hay
correo ni push: el panel es el canal que existe (mismo criterio que las demás alertas operativas).
