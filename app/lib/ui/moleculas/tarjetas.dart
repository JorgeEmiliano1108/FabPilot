import 'package:flutter/material.dart';

import '../../l10n/textos.dart';
import '../../nucleo/datos/modelos.dart';
import '../../nucleo/tema/tokens.dart';
import '../atomos/atomos.dart';

/// Tarjetas de lista (moléculas): solo átomos + datos. Sin providers, red ni base local (ADR 0022).
/// El borde de 1.5 dp y el riel de 6 dp son los del sistema visual (DESIGN §5).

BoxDecoration _borde(BuildContext c) => BoxDecoration(
      color: Theme.of(c).colorScheme.surfaceContainerLowest,
      border: Border.all(color: Theme.of(c).colorScheme.outline, width: 1.5),
      borderRadius: BorderRadius.circular(Tokens.rRadioTarjeta),
    );

class TarjetaDeMaquina extends StatelessWidget {
  const TarjetaDeMaquina({super.key, required this.maquina, this.alTocar, this.alVerPlan});
  final MaquinaPanel maquina;
  final VoidCallback? alTocar;
  final VoidCallback? alVerPlan;

  @override
  Widget build(BuildContext context) {
    final t = Textos.of(context);
    final nivel = nivelDeRiesgoDesde(maquina.nivelDeRiesgo);
    return InkWell(
      onTap: alTocar,
      child: Container(
        decoration: _borde(context),
        padding: const EdgeInsets.all(Tokens.e4),
        child: Row(children: [
          IconoDeRiesgo(nivel: nivel),
          const SizedBox(width: Tokens.e3),
          Expanded(child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            Text(maquina.nombre, style: Theme.of(context).textTheme.titleMedium),
            if (maquina.marca.isNotEmpty || maquina.modelo.isNotEmpty)
              Text('${maquina.marca} ${maquina.modelo}'.trim(), style: Theme.of(context).textTheme.bodyMedium),
            const SizedBox(height: Tokens.e2),
            ChipDeEstado(estado: switch (nivel) {
              NivelDeRiesgo.alto => EstadoDeDominio.riesgoAlto,
              NivelDeRiesgo.medio => EstadoDeDominio.riesgoMedio,
              NivelDeRiesgo.bajo => EstadoDeDominio.riesgoBajo,
              NivelDeRiesgo.sinDato => EstadoDeDominio.sinDato,
            }),
          ])),
          if (alVerPlan != null)
            IconButton(
              icon: const Icon(Icons.event_available_outlined),
              tooltip: t.verPlan,
              onPressed: alVerPlan,
            ),
          const Icon(Icons.chevron_right),
        ]),
      ),
    );
  }
}

class TarjetaDeAlerta extends StatelessWidget {
  const TarjetaDeAlerta({super.key, required this.alerta, this.alTocar});
  final AlertaItem alerta;
  final VoidCallback? alTocar;

  @override
  Widget build(BuildContext context) {
    final t = Textos.of(context);
    final diag = alerta.diagnostico;
    return InkWell(
      onTap: alTocar,
      child: Container(
        decoration: _borde(context),
        padding: const EdgeInsets.all(Tokens.e4),
        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Row(children: [
            Expanded(child: Text('${t.tituloAlerta} · ${t.maquina} ${alerta.maquinaId}', style: Theme.of(context).textTheme.titleMedium)),
            ChipDeEstado(estado: estadoDeDiagnostico(diag?.estado)),
          ]),
          const SizedBox(height: Tokens.e2),
          Text('${alerta.puntaje.toStringAsFixed(2)} / ${alerta.umbral.toStringAsFixed(2)}',
              style: Theme.of(context).textTheme.bodyMedium),
          if (diag != null && diag.causaProbable.isNotEmpty) ...[
            const SizedBox(height: Tokens.e2),
            Text(diag.causaProbable, style: Theme.of(context).textTheme.bodyLarge),
          ],
        ]),
      ),
    );
  }
}

/// RF-15/RF-16: ficha curada y aprobada por R-01. Solo lectura, con lenguaje de planta.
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

class TarjetaDeBorrador extends StatelessWidget {
  const TarjetaDeBorrador({super.key, required this.borrador, this.alAprobar, this.alRechazar});
  final BorradorItem borrador;
  final VoidCallback? alAprobar, alRechazar;

  @override
  Widget build(BuildContext context) {
    final t = Textos.of(context);
    return Container(
      decoration: _borde(context),
      padding: const EdgeInsets.all(Tokens.e4),
      child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
        Row(children: [
          Expanded(child: Text(borrador.descripcion, style: Theme.of(context).textTheme.titleMedium)),
          ChipDeEstado(estado: switch (borrador.estado) {
            'aprobado' => EstadoDeDominio.aprobado,
            'rechazado' => EstadoDeDominio.rechazado,
            _ => EstadoDeDominio.borrador,
          }),
        ]),
        const SizedBox(height: Tokens.e2),
        Text('${borrador.cantidad} · \$${borrador.monto.toStringAsFixed(2)}', style: Theme.of(context).textTheme.bodyMedium),
        if (borrador.estado == 'pendiente' && (alAprobar != null || alRechazar != null)) ...[
          const SizedBox(height: Tokens.e4),
          Row(children: [
            if (alRechazar != null) BotonSecundario(texto: t.rechazar, alPulsar: alRechazar),
            const SizedBox(width: Tokens.e4),
            if (alAprobar != null) BotonPrincipal(texto: t.aprobar, alPulsar: alAprobar),
          ]),
        ],
      ]),
    );
  }
}

class TarjetaDeParo extends StatelessWidget {
  const TarjetaDeParo({super.key, required this.paro, this.alCerrar});
  final ParoItem paro;
  /// RF-05: acción para cerrar un paro abierto; ausente cuando el paro ya tiene fin.
  final VoidCallback? alCerrar;

  @override
  Widget build(BuildContext context) {
    return Container(
      decoration: _borde(context),
      padding: const EdgeInsets.all(Tokens.e4),
      child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
        Row(children: [
          Expanded(child: Text(paro.causa, style: Theme.of(context).textTheme.titleMedium)),
          ChipDeEstado(estado: paro.fin == null ? EstadoDeDominio.abierto : EstadoDeDominio.cerrado),
        ]),
        const SizedBox(height: Tokens.e2),
        Text('${paro.inicio.toLocal().toString().substring(0, 16)} · ${paro.tipo}',
            style: Theme.of(context).textTheme.bodyMedium),
        if (paro.fin == null && alCerrar != null) ...[
          const SizedBox(height: Tokens.e3),
          BotonSecundario(texto: Textos.of(context).cerrarParo, alPulsar: alCerrar!),
        ],
      ]),
    );
  }
}

class TarjetaDeComponente extends StatelessWidget {
  const TarjetaDeComponente({super.key, required this.componente, this.alDesactivar});
  final ComponenteItem componente;
  final VoidCallback? alDesactivar;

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
        if (componente.activo && alDesactivar != null) ...[
          const SizedBox(height: Tokens.e2),
          BotonDestructivo(texto: t.desactivarComponente, alPulsar: alDesactivar),
        ],
      ]),
    );
  }
}

/// RF-12: una notificación muestra tipo, título, cuerpo y fecha. El color nunca es la única señal:
/// las leídas llevan etiqueta y las no leídas conservan la acción (molécula pura, sin providers).
/// S4: tarea del Plan con fecha, estado y fuente verificable. Componente puro.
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
  const TarjetaDeNotificacion({super.key, required this.notificacion, this.alMarcar, this.alVerPlan, this.alPreguntar});
  final Notificacion notificacion;
  final VoidCallback? alMarcar;
  final VoidCallback? alVerPlan;
  final VoidCallback? alPreguntar;

  @override
  Widget build(BuildContext context) {
    final t = Textos.of(context);
    return Container(
      decoration: _borde(context),
      padding: const EdgeInsets.all(Tokens.e4),
      child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
        Row(children: [
          Icon(notificacion.leida ? Icons.notifications_none_outlined : Icons.notifications_active_outlined),
          const SizedBox(width: Tokens.e3),
          Text(notificacion.tipo, style: Theme.of(context).textTheme.labelLarge),
          const SizedBox(width: Tokens.e2),
          Expanded(child: Text(notificacion.creado.toLocal().toString().substring(0, 16), style: Theme.of(context).textTheme.bodyMedium)),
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

class FilaDeBitacora extends StatelessWidget {
  const FilaDeBitacora({super.key, required this.entrada});
  final EntradaBitacoraItem entrada;

  @override
  Widget build(BuildContext context) => Container(
        decoration: _borde(context),
        padding: const EdgeInsets.all(Tokens.e3),
        child: Row(children: [
          const Icon(Icons.history_toggle_off_outlined),
          const SizedBox(width: Tokens.e3),
          Expanded(child: Text(entrada.accion, style: Theme.of(context).textTheme.bodyLarge)),
          Text(entrada.creado.toLocal().toString().substring(0, 16), style: Theme.of(context).textTheme.bodyMedium),
        ]),
      );
}
