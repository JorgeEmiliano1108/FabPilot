import 'package:flutter/material.dart';

import '../../nucleo/demo/modelos.dart';
import '../../l10n/textos.dart';
import '../../nucleo/tema/tokens.dart';
import '../atomos/atomos.dart';
import '../moleculas/barra_de_riesgo.dart';
import '../moleculas/fila_de_evidencia.dart';

/// Encabezado de P4: máquina, código, riesgo y fecha.
class EncabezadoDeAlerta extends StatelessWidget {
  const EncabezadoDeAlerta({super.key, required this.alerta});
  final AlertaDemo alerta;

  @override
  Widget build(BuildContext context) {
    final t = Textos.of(context);
    final nivel = alerta.puntaje >= alerta.umbral ? NivelDeRiesgo.alto : alerta.puntaje >= alerta.umbral * 0.72 ? NivelDeRiesgo.medio : NivelDeRiesgo.bajo;
    return Card(
      margin: EdgeInsets.zero,
      child: Padding(
        padding: const EdgeInsets.all(Tokens.e4),
        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Row(children: [
            Expanded(child: Text(alerta.maquinaNombre, style: Theme.of(context).textTheme.headlineSmall)),
            IconoDeRiesgo(nivel: nivel),
            const SizedBox(width: Tokens.e1),
            ChipDeEstado(estado: switch (nivel) {
              NivelDeRiesgo.bajo => EstadoDeDominio.riesgoBajo,
              NivelDeRiesgo.medio => EstadoDeDominio.riesgoMedio,
              NivelDeRiesgo.alto => EstadoDeDominio.riesgoAlto,
            }),
          ]),
          const SizedBox(height: Tokens.e1),
          Text('${t.alertaCodigo(alerta.codigo)} · ${fechaCorta(alerta.fecha)}', style: Theme.of(context).textTheme.bodyMedium),
          const SizedBox(height: Tokens.e3),
          BarraDeRiesgo(puntaje: alerta.puntaje, umbral: alerta.umbral, nivel: nivel),
        ]),
      ),
    );
  }
}

/// Tarjeta de diagnóstico (P4): causa probable en una frase y chip del estado.
class TarjetaDeDiagnostico extends StatelessWidget {
  const TarjetaDeDiagnostico({super.key, required this.alerta});
  final AlertaDemo alerta;

  @override
  Widget build(BuildContext context) {
    final t = Textos.of(context);
    final estado = switch (alerta.estado) {
      'completa' => EstadoDeDominio.completo,
      'sin_evidencia' => EstadoDeDominio.sinEvidencia,
      'incompleta' => EstadoDeDominio.incompleto,
      _ => EstadoDeDominio.enProceso,
    };
    final causa = alerta.estado == 'sin_evidencia'
        ? t.alertaSinEvidencia
        : alerta.estado == 'incompleta'
            ? t.alertaIncompleta
            : alerta.estado == 'en_proceso'
                ? t.alertaEnProceso
                : alerta.diagnostico?.causaProbable ?? t.alertaSinEvidencia;
    return Card(
      margin: const EdgeInsets.only(top: Tokens.e4),
      child: Padding(
        padding: const EdgeInsets.all(Tokens.e4),
        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Row(children: [
            Expanded(child: Text(t.diagnostico, style: Theme.of(context).textTheme.titleMedium)),
            ChipDeEstado(estado: estado),
          ]),
          const SizedBox(height: Tokens.e2),
          Text(causa, style: Theme.of(context).textTheme.bodyLarge),
          const SizedBox(height: Tokens.e2),
          Text(t.diagnosticoIA, style: Theme.of(context).textTheme.bodySmall),
        ]),
      ),
    );
  }
}

/// Evidencia usada (P4): una fila expandible por elemento, con su identificador visible.
class EvidenciaDeAlerta extends StatelessWidget {
  const EvidenciaDeAlerta({super.key, required this.alerta});
  final AlertaDemo alerta;

  @override
  Widget build(BuildContext context) {
    final t = Textos.of(context);
    if (alerta.evidencias.isEmpty) return const SizedBox.shrink();
    return Card(
      margin: const EdgeInsets.only(top: Tokens.e4),
      child: Padding(
        padding: const EdgeInsets.all(Tokens.e4),
        child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
          Text(t.evidenciaUsada, style: Theme.of(context).textTheme.titleMedium),
          const SizedBox(height: Tokens.e2),
          for (final e in alerta.evidencias)
            FilaDeEvidencia(
              titulo: '${e.tipo == 'lectura' ? 'Lectura' : 'Paro'} ${e.referencia}',
              detalle: e.detalle.isEmpty ? e.referencia : e.detalle,
            ),
        ]),
      ),
    );
  }
}

/// Repuesto sugerido (P4): catálogo, monto y acceso al borrador. Si supera el límite, no se ofrece compra.
class TarjetaDeRepuesto extends StatelessWidget {
  const TarjetaDeRepuesto({super.key, required this.alerta, required this.alVerBorrador});
  final AlertaDemo alerta;
  final VoidCallback? alVerBorrador;

  @override
  Widget build(BuildContext context) {
    final t = Textos.of(context);
    final r = alerta.repuesto;
    if (r == null) {
      return Card(
        margin: const EdgeInsets.only(top: Tokens.e4),
        child: Padding(padding: const EdgeInsets.all(Tokens.e4), child: Text(t.noHayBorrador)),
      );
    }
    final total = r.precio * r.cantidad;
    return Card(
      margin: const EdgeInsets.only(top: Tokens.e4),
      child: Padding(
        padding: const EdgeInsets.all(Tokens.e4),
        child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
          Text(t.repuestoSugerido, style: Theme.of(context).textTheme.titleMedium),
          const SizedBox(height: Tokens.e2),
          Text('${r.codigo} · ${r.nombre}', style: Theme.of(context).textTheme.bodyLarge),
          const SizedBox(height: Tokens.e1),
          Text('${t.cantidad}: ${r.cantidad} · ${t.monto}: \$${total.toStringAsFixed(2)} MXN',
              style: Theme.of(context).textTheme.bodyMedium),
          const SizedBox(height: Tokens.e3),
          if (!alerta.dentroDelLimite)
            Text(t.limiteSuperado, style: TextStyle(color: Theme.of(context).colorScheme.error))
          else if (alerta.borradorId != null)
            BotonSecundario(texto: t.verBorradorDeOrden, alPulsar: alVerBorrador),
        ]),
      ),
    );
  }
}
