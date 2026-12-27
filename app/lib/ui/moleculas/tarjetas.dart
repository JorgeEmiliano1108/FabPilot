import 'package:flutter/material.dart';

import '../../l10n/textos.dart';
import '../../nucleo/datos/modelos.dart';
import '../../nucleo/tema/tokens.dart';
import '../atomos/atomos.dart';
import 'antiguedad_de_lectura.dart';

/// Tarjetas de lista (moléculas): solo átomos + datos. Sin providers, red ni base local (ADR 0022).
/// El borde de 1.5 dp y el riel de 6 dp son los del sistema visual (DESIGN §5).

BoxDecoration _borde(BuildContext c) => BoxDecoration(
      color: Theme.of(c).colorScheme.surfaceContainerLowest,
      border: Border.all(color: Theme.of(c).colorScheme.outline, width: 1.5),
      borderRadius: BorderRadius.circular(Tokens.rRadioTarjeta),
    );

/// Casilla de la cuadrícula de Máquinas (ADR 0066): riesgo con forma, color y texto, y qué le pasa.
/// El puntaje, su barra y la calidad sin novedad viven en el Hub.
class TarjetaDeMaquina extends StatelessWidget {
  const TarjetaDeMaquina({super.key, required this.maquina, this.pendiente = '', this.detenida = false, this.alTocar, this.alVerPlan});
  final MaquinaPanel maquina;

  /// «Detenida» o «Con alerta»; vacío si no hay nada que atender.
  final String pendiente;

  /// Con paro abierto: manda sobre el riesgo en el marco y el icono.
  final bool detenida;
  final VoidCallback? alTocar;

  /// Solo en Modo Básico, donde el plan por fecha es lo principal.
  final VoidCallback? alVerPlan;

  @override
  Widget build(BuildContext context) {
    final t = Textos.of(context);
    final texto = Theme.of(context).textTheme;
    final nivel = nivelDeRiesgoDesde(maquina.nivelDeRiesgo);
    final basico = maquina.esModoBasico;
    final conRiesgo = !basico && (nivel == NivelDeRiesgo.alto || nivel == NivelDeRiesgo.medio);
    final calidad = maquina.calidad;
    return InkWell(
      onTap: alTocar,
      child: Container(
        constraints: const BoxConstraints(minHeight: Tokens.objetivoPlanta * 2),
        decoration: detenida || conRiesgo
            ? _borde(context).copyWith(border: Border.all(
                color: detenida ? Theme.of(context).colorScheme.error : estiloDeRiesgo(context, nivel).borde, width: 2))
            : _borde(context),
        padding: const EdgeInsets.all(Tokens.e3),
        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          ChipDeEstado(estado: basico
              ? EstadoDeDominio.modoBasico
              : maquina.esMuda
                  ? EstadoDeDominio.maquinaMuda
                  : estadoDeRiesgo(nivel)),
          const SizedBox(height: Tokens.e2),
          Text(maquina.nombre, style: texto.titleMedium),
          if (maquina.marca.isNotEmpty || maquina.modelo.isNotEmpty)
            Text('${maquina.marca} ${maquina.modelo}'.trim(), style: texto.bodyMedium),
          if (pendiente.isNotEmpty) ...[
            const SizedBox(height: Tokens.e2),
            Row(children: [
              Icon(detenida ? Icons.pause_circle : Icons.notification_important_outlined,
                  size: 20, color: detenida ? Theme.of(context).colorScheme.error : null),
              const SizedBox(width: Tokens.e1),
              Flexible(child: Text(pendiente, style: texto.titleSmall)),
            ]),
          ],
          // DT-86: en Predictivo se informa la antigüedad real; en Básico no hay lecturas que mostrar.
          if (!basico && maquina.ultimaLectura != null) ...[
            const SizedBox(height: Tokens.e1),
            AntiguedadDeLectura(marca: maquina.ultimaLectura!),
          ],
          // ND-03: aquí solo cuando hay rechazos; el «sin rechazos» explícito está en el Hub.
          if (calidad != null && calidad.rechazadas > 0) ...[
            const SizedBox(height: Tokens.e1),
            Text(t.rechazoDelDia((calidad.porcentajeRechazo * 100).round(),
                calidad.motivos.isEmpty ? '' : calidad.motivos.first.motivo)),
          ],
          if (alVerPlan != null)
            TextButton(onPressed: alVerPlan, child: Text(t.hoyVerPlan)),
        ]),
      ),
    );
  }
}

/// Resumen canónico de una Alerta: máquina, estado del Diagnóstico, fecha, puntaje contra umbral,
/// explicación y una acción opcional (el botón del Asistente). P-10 la usa como encabezado.
class TarjetaDeAlerta extends StatelessWidget {
  const TarjetaDeAlerta({super.key, required this.alerta, this.alTocar, this.accion});
  final AlertaItem alerta;
  final VoidCallback? alTocar;
  final Widget? accion;

  @override
  Widget build(BuildContext context) {
    final t = Textos.of(context);
    final diag = alerta.diagnostico;
    final estado = estadoDeDiagnostico(diag?.estado);
    final explicacion = switch (estado) {
      EstadoDeDominio.sinEvidencia => t.sinEvidenciaDetalle,
      EstadoDeDominio.enProceso => t.diagnosticoPendiente,
      _ => diag?.causaProbable ?? '',
    };
    final local = alerta.creadaEn.toLocal();
    final material = MaterialLocalizations.of(context);
    final fecha = '${material.formatShortDate(local)} · '
        '${material.formatTimeOfDay(TimeOfDay.fromDateTime(local), alwaysUse24HourFormat: true)}';
    return InkWell(
      onTap: alTocar,
      child: Container(
        decoration: _borde(context),
        padding: const EdgeInsets.all(Tokens.e4),
        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Row(children: [
            Expanded(
              child: Text(
                alerta.maquinaNombre.isEmpty ? '${t.maquina} ${alerta.maquinaId}' : alerta.maquinaNombre,
                style: Theme.of(context).textTheme.titleMedium,
              ),
            ),
            ?accion,
          ]),
          const SizedBox(height: Tokens.e2),
          Wrap(spacing: Tokens.e2, runSpacing: Tokens.e1, children: [
            // «Completo» es el estado del diagnóstico, no de la máquina: al técnico no le dice nada.
            if (estado != EstadoDeDominio.completo) ChipDeEstado(estado: estado),
            Text(fecha, style: Theme.of(context).textTheme.bodyMedium),
          ]),
          const SizedBox(height: Tokens.e2),
          Text(
            t.puntajeContraUmbral(alerta.puntaje.toStringAsFixed(2), alerta.umbral.toStringAsFixed(2)),
            style: Theme.of(context).textTheme.bodyMedium,
          ),
          if (explicacion.isNotEmpty) ...[
            const SizedBox(height: Tokens.e3),
            Text(explicacion, style: Theme.of(context).textTheme.bodyLarge),
          ],
        ]),
      ),
    );
  }
}

/// RF-15/RF-16: ficha curada y aprobada por R-04. Solo lectura, con lenguaje de planta.
class TarjetaDeFicha extends StatelessWidget {
  const TarjetaDeFicha({super.key, required this.ficha});
  final FichaTecnicaItem ficha;

  @override
  Widget build(BuildContext context) {
    final t = Textos.of(context);
    return Container(
      decoration: _borde(context),
      padding: const EdgeInsets.all(Tokens.e4),
      child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
        Text(t.fichaDelModelo, style: Theme.of(context).textTheme.titleMedium),
        const SizedBox(height: Tokens.e2),
        Text(ficha.nombre.isEmpty ? '${ficha.marca} ${ficha.modelo}'.trim() : ficha.nombre,
            style: Theme.of(context).textTheme.bodyLarge),
        if (ficha.usoPrevisto.isNotEmpty) ...[
          const SizedBox(height: Tokens.e3),
          Text(t.usoPrevisto, style: Theme.of(context).textTheme.labelLarge),
          Text(ficha.usoPrevisto, style: Theme.of(context).textTheme.bodyMedium),
        ],
        const SizedBox(height: Tokens.e3),
        Text(t.mantenimientoRecomendado, style: Theme.of(context).textTheme.labelLarge),
        const SizedBox(height: Tokens.e2),
        if (ficha.mantenimiento.isEmpty)
          Text(t.sinDato, style: Theme.of(context).textTheme.bodyMedium)
        else
          Table(
            columnWidths: const {0: FlexColumnWidth(2), 1: FlexColumnWidth(2), 2: FlexColumnWidth(2)},
            children: [
              TableRow(children: [
                Text(t.tarea, style: Theme.of(context).textTheme.labelMedium),
                Text(t.cadaCuanto, style: Theme.of(context).textTheme.labelMedium),
                Text(t.proxima, style: Theme.of(context).textTheme.labelMedium),
              ]),
              for (final item in ficha.mantenimiento)
                TableRow(children: [
                  Padding(padding: const EdgeInsets.only(top: Tokens.e1, right: Tokens.e1), child: Text(item.tarea)),
                  Padding(padding: const EdgeInsets.only(top: Tokens.e1, right: Tokens.e1), child: Text(item.cadaCuanto)),
                  Padding(padding: const EdgeInsets.only(top: Tokens.e1), child: Text(item.proxima.isEmpty ? t.sinDato : item.proxima)),
                ]),
            ],
          ),
        const SizedBox(height: Tokens.e3),
        Text(t.conocimientoAprobado, style: Theme.of(context).textTheme.bodySmall),
      ]),
    );
  }
}

class TarjetaDeParo extends StatelessWidget {
  const TarjetaDeParo({super.key, required this.paro, this.nombreDeMaquina = '', this.alCerrar, this.alRevisar});
  final ParoItem paro;
  /// Nombre de la Máquina ya resuelto por la pantalla; vacío si no se conoce.
  final String nombreDeMaquina;
  /// RF-05: acción para cerrar un paro abierto; ausente cuando el paro ya tiene fin.
  final VoidCallback? alCerrar;
  /// Matriz §3.3: solo el Técnico recibe esta acción en un paro por revisar.
  final VoidCallback? alRevisar;

  @override
  Widget build(BuildContext context) {
    final t = Textos.of(context);
    final material = MaterialLocalizations.of(context);
    final local = paro.inicio.toLocal();
    final fecha = '${material.formatShortDate(local)} · '
        '${material.formatTimeOfDay(TimeOfDay.fromDateTime(local), alwaysUse24HourFormat: true)}';
    final tipo = paro.tipo == 'planificado' ? t.planificado : t.noPlanificado;
    return Container(
      decoration: _borde(context),
      padding: const EdgeInsets.all(Tokens.e4),
      child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
        Row(children: [
          Expanded(
            child: Tooltip(
              message: paro.causa,
              child: Text(paro.causa,
                  style: Theme.of(context).textTheme.titleMedium,
                  maxLines: 2,
                  overflow: TextOverflow.ellipsis),
            ),
          ),
          ChipDeEstado(estado: paro.fin == null ? EstadoDeDominio.abierto : EstadoDeDominio.cerrado),
        ]),
        const SizedBox(height: Tokens.e2),
        if (nombreDeMaquina.isNotEmpty)
          Padding(
            padding: const EdgeInsets.only(bottom: Tokens.e1),
            child: Text(nombreDeMaquina,
                style: Theme.of(context).textTheme.bodyLarge,
                maxLines: 1,
                overflow: TextOverflow.ellipsis),
          ),
        Text('$fecha · $tipo', style: Theme.of(context).textTheme.bodyMedium),
        if (paro.requiereRevision) ...[
          const SizedBox(height: Tokens.e2),
          const ChipDeEstado(estado: EstadoDeDominio.porRevisar),
          if (alRevisar != null) ...[
            const SizedBox(height: Tokens.e3),
            BotonSecundario(texto: t.confirmarParo, alPulsar: alRevisar!),
          ],
        ],
        if (paro.fin == null && alCerrar != null) ...[
          const SizedBox(height: Tokens.e3),
          BotonSecundario(texto: Textos.of(context).cerrarParo, alPulsar: alCerrar!),
        ],
      ]),
    );
  }
}

class TarjetaDeComponente extends StatelessWidget {
  const TarjetaDeComponente({super.key, required this.componente, this.alDesactivar, this.alEditar, this.desactivando = false});
  final ComponenteItem componente;
  final VoidCallback? alDesactivar, alEditar;
  final bool desactivando;

  @override
  Widget build(BuildContext context) {
    final t = Textos.of(context);
    return Container(
      decoration: _borde(context),
      padding: const EdgeInsets.all(Tokens.e4),
      child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
        Row(children: [
          Expanded(child: Text(componente.nombre, style: Theme.of(context).textTheme.titleMedium)),
          if (!componente.activo) ChipDeEstado(estado: EstadoDeDominio.rechazado),
        ]),
        const SizedBox(height: Tokens.e2),
        Text('${componente.tipo} · ${componente.fuente.isEmpty ? '—' : componente.fuente}',
            style: Theme.of(context).textTheme.bodyMedium),
        if (componente.activo && (alDesactivar != null || alEditar != null)) ...[
          const SizedBox(height: Tokens.e2),
          Wrap(spacing: Tokens.e3, runSpacing: Tokens.e2, children: [
            if (alEditar != null) BotonSecundario(texto: t.editar, alPulsar: alEditar),
            if (alDesactivar != null) BotonDestructivo(texto: t.desactivarComponente, alPulsar: alDesactivar, cargando: desactivando),
          ]),
        ],
      ]),
    );
  }
}

/// RF-12: una notificación muestra tipo, título, cuerpo y fecha. El color nunca es la única señal:
/// las leídas llevan etiqueta y las no leídas conservan la acción (molécula pura, sin providers).
/// S4: tarea del Plan con fecha, estado y fuente verificable. Componente puro.
class TarjetaDeEstimacion extends StatelessWidget {
  const TarjetaDeEstimacion({super.key, required this.estimacion, this.alVerPlan, this.alAnotar, this.alRegistrar});
  final EstimacionItem estimacion;
  final VoidCallback? alVerPlan, alAnotar, alRegistrar;

  @override
  Widget build(BuildContext context) {
    final t = Textos.of(context);
    final e = estimacion;
    final letra = Theme.of(context).textTheme;
    final fecha = DateTime.tryParse(e.fecha ?? '');
    final estado = switch (e.estado) {
      'al_dia' => t.estadoAlDia,
      'proximo' => t.estadoProximo,
      'vencido' => t.estadoVencido,
      _ => t.estadoSinFecha,
    };
    final base = switch (e.base) {
      'fallas' => t.baseFallas,
      'ficha' => t.baseFicha,
      _ => t.baseIntervalo,
    };
    final costo = e.costoEstimado;
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(Tokens.e4),
        child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
          Text(e.nombre, style: letra.titleMedium),
          Text(estado, style: letra.labelLarge?.copyWith(
              color: e.estado == 'vencido' ? Theme.of(context).colorScheme.error : null)),
          if (fecha != null) ...[
            Text(t.proximaRevision(MaterialLocalizations.of(context).formatMediumDate(fecha)), style: letra.bodyLarge),
            Text(base, style: letra.bodySmall),
          ],
          const SizedBox(height: Tokens.e2),
          if (costo != null)
            Text(t.costoDelParo(costo.toStringAsFixed(2), e.horasEstimadas!.toStringAsFixed(1)), style: letra.bodyLarge),
          if (e.faltan.contains('fecha_compra')) Text(t.faltaFechaDeCompra, style: letra.bodyMedium),
          if (e.faltan.contains('costo_hora')) Text(t.faltaCosto, style: letra.bodyMedium),
          if (e.faltan.contains('paros')) Text(t.faltanParos, style: letra.bodyMedium),
          const SizedBox(height: Tokens.e2),
          Wrap(alignment: WrapAlignment.end, spacing: Tokens.e2, runSpacing: Tokens.e2, children: [
            TextButton(onPressed: alVerPlan, child: Text(t.verPlan)),
            TextButton(onPressed: alAnotar, child: Text(t.anotarDatos)),
            FilledButton.tonal(onPressed: alRegistrar, child: Text(t.registrarRevision)),
          ]),
        ]),
      ),
    );
  }
}

class TarjetaDeTareaDeMantenimiento extends StatelessWidget {
  const TarjetaDeTareaDeMantenimiento({super.key, required this.tarea});
  final TareaDePlanItem tarea;

  String _estado(Textos t) => switch (tarea.estado) {
        'al_dia' => t.estadoAlDia,
        'proximo' => t.estadoProximo,
        'vencido' => t.estadoVencido,
        'sin_fecha_de_compra' => t.estadoSinFecha,
        'sin_conocimiento_aprobado' => t.estadoSinConocimiento,
        'sin_contador_de_horas' => t.estadoSinHorometro,
        _ => tarea.estado.replaceAll('_', ' '),
      };

  @override
  Widget build(BuildContext context) {
    final t = Textos.of(context);
    final fecha = tarea.fechaSugerida ?? _estado(t);
    final fuente = tarea.pagina != null ? '${t.fuenteCita}: ${tarea.fuente} · p.${tarea.pagina}' : '${t.fuenteCita}: ${tarea.fuente}';
    return Container(
      decoration: _borde(context),
      padding: const EdgeInsets.all(Tokens.e3),
      child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
        Row(children: [
          const Icon(Icons.build_circle_outlined),
          const SizedBox(width: Tokens.e3),
          Expanded(child: Text(tarea.tarea, style: Theme.of(context).textTheme.titleMedium)),
        ]),
        const SizedBox(height: Tokens.e2),
        Text('${tarea.cadaCuanto} · $fecha', style: Theme.of(context).textTheme.bodyLarge),
        if (tarea.fuente.isNotEmpty) ...[
          const SizedBox(height: Tokens.e2),
          Text(fuente, style: Theme.of(context).textTheme.bodyMedium),
        ],
      ]),
    );
  }
}

class TarjetaDeNotificacion extends StatelessWidget {
  const TarjetaDeNotificacion({super.key, required this.notificacion, this.alMarcar, this.alVerPlan,
      this.alPreguntar, this.alVerAlerta});
  final Notificacion notificacion;
  final VoidCallback? alMarcar;
  final VoidCallback? alVerPlan;
  final VoidCallback? alPreguntar;
  final VoidCallback? alVerAlerta;

  @override
  Widget build(BuildContext context) {
    final t = Textos.of(context);
    final material = MaterialLocalizations.of(context);
    final local = notificacion.creado.toLocal();
    final fecha = '${material.formatShortDate(local)} · '
        '${material.formatTimeOfDay(TimeOfDay.fromDateTime(local), alwaysUse24HourFormat: true)}';
    final tipo = switch (notificacion.tipo) {
      'alerta' => t.notificacionDeAlerta,
      'mantenimiento' => t.notificacionDeMantenimiento,
      'borrador' => t.notificacionDeBorrador,
      _ => t.tipoAviso,
    };
    return Container(
      decoration: _borde(context),
      padding: const EdgeInsets.all(Tokens.e4),
      child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
        Row(children: [
          Icon(notificacion.leida ? Icons.notifications_none_outlined : Icons.notifications_active_outlined),
          const SizedBox(width: Tokens.e3),
          // Se parte en dos líneas antes que desbordar con la letra grande.
          Expanded(child: Wrap(spacing: Tokens.e2, children: [
            Text(tipo, style: Theme.of(context).textTheme.labelLarge),
            Text(fecha, style: Theme.of(context).textTheme.bodyMedium),
          ])),
          if (notificacion.leida) Chip(label: Text(t.notificacionLeida)),
        ]),
        const SizedBox(height: Tokens.e2),
        Text(notificacion.titulo, style: Theme.of(context).textTheme.titleMedium),
        const SizedBox(height: Tokens.e2),
        Text(notificacion.cuerpo, style: Theme.of(context).textTheme.bodyMedium),
        if ((notificacion.contextoTipo == 'alerta' && notificacion.contextoAlertaId != null ||
                notificacion.contextoTipo == 'mantenimiento' && notificacion.contextoMaquinaId != null) &&
            alPreguntar != null) ...[
          const SizedBox(height: Tokens.e4),
          BotonSecundario(texto: t.preguntarAlAsistente, alPulsar: alPreguntar),
        ],
        if (notificacion.contextoTipo == 'alerta' && notificacion.contextoMaquinaId != null && alVerAlerta != null) ...[
          const SizedBox(height: Tokens.e4),
          BotonSecundario(texto: t.verAlerta, alPulsar: alVerAlerta),
        ],
        if (notificacion.contextoTipo == 'mantenimiento' && notificacion.contextoMaquinaId != null && alVerPlan != null) ...[
          const SizedBox(height: Tokens.e4),
          BotonSecundario(texto: t.verPlan, alPulsar: alVerPlan),
        ],
        if (!notificacion.leida && alMarcar != null) ...[
          const SizedBox(height: Tokens.e4),
          BotonSecundario(texto: t.marcarLeida, alPulsar: alMarcar),
        ],
      ]),
    );
  }
}

String etiquetaDeTipoDeBitacora(Textos t, String tipo) => switch (tipo) {
      'nota_tecnica' => t.tipoNotaTecnica,
      'cierre_paro' => t.tipoCierreParo,
      'correccion_paro' => t.tipoCorreccionParo,
      'decision_borrador' => t.tipoDecisionBorrador,
      'agente' => t.tipoAgente,
      _ => t.tipoSistema,
    };

IconData _iconoDeTipoDeBitacora(String tipo) => switch (tipo) {
      'nota_tecnica' => Icons.edit_note,
      'cierre_paro' => Icons.build_circle_outlined,
      'correccion_paro' => Icons.build_outlined,
      'decision_borrador' => Icons.description_outlined,
      'agente' => Icons.smart_toy_outlined,
      _ => Icons.history_toggle_off_outlined,
    };

class FilaDeBitacora extends StatelessWidget {
  const FilaDeBitacora({super.key, required this.entrada});
  final EntradaBitacoraItem entrada;

  @override
  Widget build(BuildContext context) {
    final t = Textos.of(context);
    final colores = Theme.of(context).colorScheme;
    final material = MaterialLocalizations.of(context);
    final local = entrada.creado.toLocal();
    final fecha = '${material.formatShortDate(local)} · '
        '${material.formatTimeOfDay(TimeOfDay.fromDateTime(local), alwaysUse24HourFormat: true)}';
    return Container(
      decoration: _borde(context),
      padding: const EdgeInsets.all(Tokens.e3),
      child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
        Row(children: [
          Icon(_iconoDeTipoDeBitacora(entrada.tipo), size: 18, color: colores.onSurfaceVariant),
          const SizedBox(width: Tokens.e1),
          Expanded(
            child: Text(etiquetaDeTipoDeBitacora(t, entrada.tipo),
                style: Theme.of(context).textTheme.labelLarge),
          ),
        ]),
        const SizedBox(height: Tokens.e2),
        Text(entrada.accion, style: Theme.of(context).textTheme.bodyLarge),
        const SizedBox(height: Tokens.e2),
        Wrap(spacing: Tokens.e3, runSpacing: Tokens.e1, children: [
          if (entrada.maquinaNombre != null)
            _DatoDeBitacora(icono: Icons.precision_manufacturing_outlined, texto: entrada.maquinaNombre!),
          if (entrada.actorNombre.isNotEmpty)
            _DatoDeBitacora(icono: Icons.person_outline, texto: entrada.actorNombre),
          _DatoDeBitacora(icono: Icons.schedule, texto: fecha),
        ]),
      ]),
    );
  }
}

class _DatoDeBitacora extends StatelessWidget {
  const _DatoDeBitacora({required this.icono, required this.texto});
  final IconData icono;
  final String texto;

  @override
  Widget build(BuildContext context) => Row(mainAxisSize: MainAxisSize.min, children: [
        Icon(icono, size: 16, color: Theme.of(context).colorScheme.onSurfaceVariant),
        const SizedBox(width: Tokens.e1),
        Flexible(child: Text(texto, style: Theme.of(context).textTheme.bodyMedium)),
      ]);
}
