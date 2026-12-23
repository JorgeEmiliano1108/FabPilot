import 'package:flutter/material.dart';

import '../../l10n/textos.dart';
import '../../nucleo/tema/tokens.dart';
import '../atomos/atomos.dart';

/// Estado visual de una propuesta del Asistente de IA. No es el estado del servidor:
/// la pantalla lo traduce desde el Diagnóstico o el Borrador.
enum EstadoDePropuesta {
  enProceso,
  sinEvidencia,
  propuesta,
  excedeLimite,
  error,
  aprobada,
  rechazada,
  obsoleta,
}

/// Evidencia citada, ya resuelta a texto legible. `alAbrir` nulo significa que no hay
/// destino: se muestra como texto y nunca parece tocable.
class EvidenciaDePropuesta {
  const EvidenciaDePropuesta({
    required this.referencia,
    this.descripcion = '',
    this.alAbrir,
  });

  final String referencia, descripcion;
  final VoidCallback? alAbrir;
}

/// Datos que pinta la tarjeta. Es un modelo de vista: no conoce HTTP ni providers.
class PropuestaDeAgente {
  const PropuestaDeAgente({
    required this.estado,
    required this.titulo,
    this.detalle = '',
    this.contexto = '',
    this.evidencias = const [],
    this.antiguedad = '',
    this.decididaPor = '',
    this.decididaEn = '',
    this.motivoDeRechazo = '',
    this.mensaje = '',
  });

  final EstadoDePropuesta estado;
  final String titulo, detalle, contexto;
  final List<EvidenciaDePropuesta> evidencias;

  /// «hace 4 min» para una sugerencia; vacío si no se conoce.
  final String antiguedad;
  final String decididaPor, decididaEn, motivoDeRechazo, mensaje;
}

/// Propuesta del Asistente de IA con transparencia de origen (XAI).
///
/// La propuesta vive en un bloque con borde discontinuo y la etiqueta
/// «Sugerencia del asistente · No ejecutada». La decisión humana es un bloque
/// aparte, sólido: es imposible confundir lo que la IA propone con lo que la
/// persona decide. Tras decidir, ambos bloques se funden en uno sólido con el
/// sello humano («Decidido por …»), sin botones.
class TarjetaDePropuesta extends StatelessWidget {
  const TarjetaDePropuesta({
    super.key,
    required this.propuesta,
    this.alAprobar,
    this.alRechazar,
    this.alVerBitacora,
    this.alVerAlerta,
    this.alReintentar,
    this.aprobando = false,
    this.rechazando = false,
    this.muestraDecision = false,
  });

  final PropuestaDeAgente propuesta;
  final VoidCallback? alAprobar,
      alRechazar,
      alVerBitacora,
      alVerAlerta,
      alReintentar;
  final bool aprobando, rechazando;

  /// Fuerza el bloque de decisión aunque no haya acciones disponibles (p. ej. sin
  /// conexión): la persona ve las acciones deshabilitadas en vez de un hueco.
  final bool muestraDecision;

  bool get _decidida =>
      propuesta.estado == EstadoDePropuesta.aprobada ||
      propuesta.estado == EstadoDePropuesta.rechazada ||
      propuesta.estado == EstadoDePropuesta.obsoleta;

  bool get _muestraDecision =>
      propuesta.estado == EstadoDePropuesta.propuesta &&
      (muestraDecision || alAprobar != null || alRechazar != null);

  String? get _mensaje => switch (propuesta.estado) {
    EstadoDePropuesta.sinEvidencia => null,
    EstadoDePropuesta.excedeLimite => null,
    EstadoDePropuesta.error => propuesta.mensaje,
    EstadoDePropuesta.obsoleta => null,
    _ => propuesta.mensaje.isEmpty ? null : propuesta.mensaje,
  };

  @override
  Widget build(BuildContext context) {
    final t = Textos.of(context);
    final agente = coloresDeAgente(context);
    final esquema = Theme.of(context).colorScheme;
    final titulo = switch (propuesta.estado) {
      EstadoDePropuesta.sinEvidencia => t.propuestaSinEvidencia,
      EstadoDePropuesta.excedeLimite => t.propuestaExcedeLimite,
      EstadoDePropuesta.error => t.propuestaError,
      EstadoDePropuesta.obsoleta => t.propuestaObsoleta,
      EstadoDePropuesta.enProceso => t.propuestaEnProceso,
      _ => propuesta.titulo,
    };

    final cuerpo = Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        EtiquetaDeOrigen(
          origen: _decidida
              ? OrigenDelContenido.decisionHumana
              : OrigenDelContenido.sugerenciaIA,
          actor: _decidida ? propuesta.decididaPor : '',
          detalle: _decidida ? propuesta.decididaEn : propuesta.antiguedad,
        ),
        if (propuesta.estado != EstadoDePropuesta.enProceso) ...[
          const SizedBox(height: Tokens.e2),
          Text(titulo, style: Theme.of(context).textTheme.titleMedium),
        ],
        if (propuesta.detalle.isNotEmpty) ...[
          const SizedBox(height: Tokens.e1),
          Text(propuesta.detalle, style: Theme.of(context).textTheme.bodyLarge),
        ],
        if (propuesta.contexto.isNotEmpty) ...[
          const SizedBox(height: Tokens.e1),
          Text(
            propuesta.contexto,
            style: Theme.of(context).textTheme.bodyMedium,
          ),
        ],
        if (propuesta.evidencias.isNotEmpty) ...[
          const SizedBox(height: Tokens.e3),
          Text(
            t.propuestaBasadaEn(propuesta.evidencias.length),
            style: Theme.of(context).textTheme.labelLarge,
          ),
          const SizedBox(height: Tokens.e2),
          Wrap(
            spacing: Tokens.e2,
            runSpacing: Tokens.e1,
            children: [
              for (final evidencia in propuesta.evidencias)
                evidencia.alAbrir == null
                    ? Chip(
                        label: Text(evidencia.referencia),
                        avatar: const Icon(
                          Icons.description_outlined,
                          size: 18,
                        ),
                      )
                    : ActionChip(
                        label: Text(evidencia.referencia),
                        avatar: const Icon(
                          Icons.description_outlined,
                          size: 18,
                        ),
                        onPressed: evidencia.alAbrir,
                      ),
            ],
          ),
        ],
        if (_mensaje != null) ...[
          const SizedBox(height: Tokens.e3),
          Text(_mensaje!, style: Theme.of(context).textTheme.bodyMedium),
        ],
        if (propuesta.estado == EstadoDePropuesta.error &&
            alReintentar != null) ...[
          const SizedBox(height: Tokens.e3),
          Align(
            alignment: Alignment.centerLeft,
            child: BotonSecundario(
              texto: t.reintentar,
              icono: Icons.refresh,
              alPulsar: alReintentar,
            ),
          ),
        ],
        if (propuesta.estado == EstadoDePropuesta.enProceso) ...[
          const SizedBox(height: Tokens.e3),
          IndicadorDeProgreso(
            mensaje: propuesta.mensaje.isEmpty
                ? t.propuestaEnProceso
                : propuesta.mensaje,
          ),
        ],
        if (propuesta.motivoDeRechazo.isNotEmpty) ...[
          const SizedBox(height: Tokens.e3),
          Text(
            '«${propuesta.motivoDeRechazo}»',
            style: Theme.of(context).textTheme.bodyMedium
                ?.copyWith(fontStyle: FontStyle.italic),
          ),
        ],
        if (_decidida && alVerBitacora != null) ...[
          const SizedBox(height: Tokens.e2),
          Align(
            alignment: Alignment.centerLeft,
            child: TextButton.icon(
              onPressed: alVerBitacora,
              icon: const Icon(Icons.history_toggle_off, size: 18),
              label: Text(t.propuestaVerBitacora),
            ),
          ),
        ],
        if ((propuesta.estado == EstadoDePropuesta.sinEvidencia ||
                propuesta.estado == EstadoDePropuesta.excedeLimite ||
                propuesta.estado == EstadoDePropuesta.obsoleta) &&
            alVerAlerta != null) ...[
          const SizedBox(height: Tokens.e2),
          Align(
            alignment: Alignment.centerLeft,
            child: BotonSecundario(texto: t.verAlerta, alPulsar: alVerAlerta),
          ),
        ],
      ],
    );

    final bloque = _decidida
        ? Container(
            padding: const EdgeInsets.all(Tokens.e4),
            decoration: BoxDecoration(
              color: esquema.surfaceContainerLowest,
              border: Border.all(
                color: propuesta.estado == EstadoDePropuesta.aprobada
                    ? esquema.primary
                    : propuesta.estado == EstadoDePropuesta.obsoleta
                    ? esquema.outlineVariant
                    : esquema.outline,
                width: propuesta.estado == EstadoDePropuesta.aprobada ? 2 : 1,
              ),
              borderRadius: BorderRadius.circular(Tokens.rRadioTarjeta),
            ),
            child: cuerpo,
          )
        : BordeDiscontinuo(
            color: agente.borde,
            child: Container(
              padding: const EdgeInsets.all(Tokens.e4),
              decoration: BoxDecoration(
                color: agente.fondo,
                borderRadius: BorderRadius.circular(Tokens.rRadioTarjeta),
              ),
              child: cuerpo,
            ),
          );

    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        bloque,
        if (_muestraDecision) ...[
          const SizedBox(height: Tokens.e2),
          Container(
            padding: const EdgeInsets.all(Tokens.e4),
            decoration: BoxDecoration(
              color: esquema.surfaceContainerLowest,
              border: Border.all(color: esquema.outline),
              borderRadius: BorderRadius.circular(Tokens.rRadioTarjeta),
            ),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                Text(
                  t.origenDecisionHumana,
                  style: Theme.of(context).textTheme.titleSmall,
                ),
                const SizedBox(height: Tokens.e2),
                BotoneraDeDecision(
                  alAprobar: alAprobar,
                  alRechazar: alRechazar,
                  aprobando: aprobando,
                  rechazando: rechazando,
                ),
              ],
            ),
          ),
        ],
      ],
    );
  }
}

/// Decisión humana con dos acciones de **igual peso** (DESIGN §1): mismo ancho,
/// mismo alto de 56 dp, misma tipografía y elevación. El icono y el texto las
/// distinguen aunque el color se pierda (escala de grises).
class BotoneraDeDecision extends StatelessWidget {
  const BotoneraDeDecision({
    super.key,
    this.alAprobar,
    this.alRechazar,
    this.aprobando = false,
    this.rechazando = false,
  });

  final VoidCallback? alAprobar, alRechazar;
  final bool aprobando, rechazando;

  @override
  Widget build(BuildContext context) {
    final t = Textos.of(context);
    final esquema = Theme.of(context).colorScheme;
    final ocupado = aprobando || rechazando;

    Widget boton({
      required Key clave,
      required String texto,
      required IconData icono,
      required Color fondo,
      required Color frente,
      required bool cargando,
      required VoidCallback? accion,
    }) => FilledButton(
        key: clave,
        style: FilledButton.styleFrom(
          minimumSize: const Size.fromHeight(Tokens.objetivoPlanta),
          backgroundColor: fondo,
          foregroundColor: frente,
          elevation: 0,
          textStyle: Theme.of(context).textTheme.labelLarge,
        ),
        onPressed: ocupado ? null : accion,
        child: Row(
          mainAxisSize: MainAxisSize.min,
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            if (cargando)
              const SizedBox.square(
                dimension: 18,
                child: CircularProgressIndicator(strokeWidth: 2),
              )
            else
              Icon(icono, size: 18),
            const SizedBox(width: Tokens.e2),
            Flexible(child: Text(texto, textAlign: TextAlign.center)),
          ],
        ),
      );

    final botones = [
        boton(
          clave: const Key('aprobar'),
          texto: t.aprobar,
          icono: Icons.check,
          fondo: esquema.primaryContainer,
          frente: esquema.onPrimaryContainer,
          cargando: aprobando,
          accion: alAprobar,
        ),
        boton(
          clave: const Key('rechazar'),
          texto: t.rechazar,
          icono: Icons.block,
          fondo: esquema.surfaceContainerHigh,
          frente: esquema.onSurface,
          cargando: rechazando,
          accion: alRechazar,
        ),
    ];

    // Lado a lado mientras cada palabra quepa entera; con letra grande, uno sobre otro (DESIGN §5).
    return LayoutBuilder(builder: (context, limites) {
      if (limites.maxWidth < MediaQuery.textScalerOf(context).scale(180)) {
        return Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [botones.first, const SizedBox(height: Tokens.e3), botones.last],
        );
      }
      return Row(children: [
        Expanded(child: botones.first),
        const SizedBox(width: Tokens.e3),
        Expanded(child: botones.last),
      ]);
    });
  }
}
