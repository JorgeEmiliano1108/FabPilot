import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../l10n/textos.dart';
import '../../../nucleo/datos/modelos.dart';
import '../../../nucleo/datos/repositorio_api.dart';

/// RF-10 (P6): indicadores del mes para R-01. Los números vienen de C-03; sin datos no se inventan ceros.
class PantallaTablero extends ConsumerWidget {
  const PantallaTablero({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final t = Textos.of(context);
    return Scaffold(
      appBar: AppBar(title: Text(t.tituloTablero)),
      body: FutureBuilder<TableroIndicadores>(
        future: ref.watch(repositorioApiProvider).tablero(),
        builder: (context, estado) {
          if (estado.connectionState != ConnectionState.done) {
            return const Center(child: CircularProgressIndicator());
          }
          if (estado.hasError || estado.data == null) {
            return Center(child: Semantics(header: true, child: Text(t.tableroError)));
          }
          final datos = estado.data!;
          if (datos.sinDatos) {
            return Center(child: Semantics(header: true, child: Text(t.tableroSinDatos)));
          }
          final filas = <(String, String?)>[
            (t.tableroHorasParo, _numero(datos.horasParo)),
            (t.tableroDisponibilidad, _porcentaje(datos.disponibilidad)),
            (t.tableroMtbf, _numero(datos.mtbf)),
            (t.tableroMttr, _numero(datos.mttr)),
            (t.tableroPrecision, _porcentaje(datos.precision)),
          ];
          return ListView(
            padding: const EdgeInsets.all(16),
            children: [
              Semantics(header: true, child: Text(datos.mes, style: Theme.of(context).textTheme.headlineSmall)),
              const SizedBox(height: 12),
              for (final (etiqueta, valor) in filas)
                Card(
                  child: ListTile(
                    title: Text(etiqueta),
                    trailing: Text(valor ?? '—'),
                  ),
                ),
            ],
          );
        },
      ),
    );
  }

  static String? _numero(double? valor) {
    if (valor == null) return null;
    return valor.toStringAsFixed(1);
  }

  static String? _porcentaje(double? valor) {
    if (valor == null) return null;
    return '${valor.toStringAsFixed(1)} %';
  }
}
