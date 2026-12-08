import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:url_launcher/url_launcher.dart';

import '../../../l10n/textos.dart';
import '../../../nucleo/tema/tokens.dart';
import '../../../nucleo/datos/modelos.dart';
import '../../../nucleo/datos/repositorio_api.dart';
import '../../../nucleo/estados/async.dart';
import '../../../nucleo/red/cliente_api.dart';
import '../../../nucleo/sesion/rol.dart';
import '../../../nucleo/sesion/sesion.dart';
import '../../../ui/atomos/atomos.dart';
import '../../../ui/moleculas/moleculas.dart';
import '../../../ui/plantillas/plantillas.dart';
import '../../maquinas/datos/maquinas_providers.dart';
import '../datos/borradores_providers.dart';

/// P5 · Borradores de orden: el Asistente de IA propone, el Administrador R-01 decide
/// (principio rector). La propuesta se pinta con borde discontinuo y la decisión en un
/// bloque sólido aparte (`TarjetaDePropuesta`): nunca se confunden.
class PantallaBorradores extends ConsumerStatefulWidget {
  const PantallaBorradores({super.key});

  @override
  ConsumerState<PantallaBorradores> createState() => _EstadoBorradores();
}

class _EstadoBorradores extends ConsumerState<PantallaBorradores> {
  /// Decisión enviada por esta pantalla, para reflejarla al instante sin esperar la recarga.
  final _decisionLocal = <int, String>{};
  final _sello = <int, (String, String)>{};
  (int, bool)? _decidiendo;

  String _estadoDe(BorradorItem b) => _decisionLocal[b.id] ?? b.estado;

  EstadoDePropuesta _propuestaDe(String estado) => switch (estado) {
        'aprobado' => EstadoDePropuesta.aprobada,
        'rechazado' => EstadoDePropuesta.rechazada,
        _ => EstadoDePropuesta.propuesta,
      };

  @override
  Widget build(BuildContext context) {
    final t = Textos.of(context);
    final sesion = ref.watch(sesionProvider);
    final esAdmin = sesion.rol == Rol.r01;
    // DESIGN §P5: sin conexión no se decide ni se paga; el servidor confirma cada decisión.
    final enLinea = ref.watch(conexionProvider);
    final nombres = {
      for (final m in ref.watch(panelProvider).value ?? const <MaquinaPanel>[]) m.id: m.nombre,
    };

    return Column(children: [
      if (esAdmin && !enLinea)
        BannerDeEstado(tipo: TipoDeBanner.informativo, mensaje: t.decisionSinConexion),
      Expanded(
        child: ListaPerezosa<BorradorItem>(
          estado: estadoDesdeAsync(ref.watch(borradoresProvider)),
          mensajeVacio: t.sinBorradores,
          iconoVacio: Icons.description_outlined,
          alReintentar: () => ref.invalidate(borradoresProvider),
          padding: const EdgeInsets.all(Tokens.margenLateral),
          itemBuilder: (context, b) => Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
            TarjetaDePropuesta(
              propuesta: PropuestaDeAgente(
                estado: _propuestaDe(_estadoDe(b)),
                titulo: b.descripcion,
                detalle: '${b.cantidad} · \$${b.monto.toStringAsFixed(2)} MXN',
                contexto: b.maquinaId == null
                    ? ''
                    : '${t.maquina}: ${nombres[b.maquinaId] ?? '#${b.maquinaId}'}',
                decididaPor: _sello[b.id]?.$1 ?? '',
                decididaEn: _sello[b.id]?.$2 ?? '',
              ),
              alAprobar: esAdmin && enLinea && _estadoDe(b) == 'pendiente' ? () => _decidir(b, aprobar: true) : null,
              alRechazar: esAdmin && enLinea && _estadoDe(b) == 'pendiente' ? () => _decidir(b, aprobar: false) : null,
              muestraDecision: esAdmin && _estadoDe(b) == 'pendiente',
              aprobando: _decidiendo == (b.id, true),
              rechazando: _decidiendo == (b.id, false),
            ),
            if (esAdmin && _estadoDe(b) == 'aprobado') ...[
              const SizedBox(height: Tokens.e2),
              BotonSecundario(texto: t.pagarPrueba, alPulsar: enLinea ? () => _pagar(b) : null),
              const SizedBox(height: Tokens.e2),
              BotoneraDeFeedback(
                etiqueta: t.feedbackRepuesto,
                alSi: () => _opinar(b.id, 'correcto'),
                alNo: () => _opinar(b.id, 'incorrecto'),
              ),
            ],
          ]),
        ),
      ),
    ]);
  }

  Future<void> _pagar(BorradorItem b) async {
    final t = Textos.of(context);
    final confirmado = await mostrarConfirmacion(
      context,
      titulo: t.confirmarPagoTitulo,
      resumen: [b.descripcion, '${b.cantidad} · \$${b.monto.toStringAsFixed(2)} MXN', t.modoPruebaAviso],
      consecuencia: t.modoPruebaAviso,
      confirmar: t.pagarPrueba,
    );
    if (!confirmado) return;
    try {
      final pago = await ref.read(repositorioApiProvider).crearPagoDePrueba(b.id);
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(t.pagoPreparado)));
      try {
        await launchUrl(Uri.parse(pago.checkoutUrl), mode: LaunchMode.externalApplication);
      } catch (_) {
        // El checkout se abre fuera de la app; un fallo del navegador no cambia el estado.
      }
    } on ErrorDelServidor catch (e) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(e.detalle)));
    } catch (_) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(t.errorGuardar)));
    }
  }

  Future<void> _opinar(int borradorId, String valor) async {
    final t = Textos.of(context);
    await ref.read(repositorioApiProvider).enviarFeedback(
          tipo: 'repuesto', referenciaId: borradorId, valor: valor);
    if (!mounted) return;
    ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(t.feedbackGracias)));
  }

  /// RF-09 y principio rector: ninguna decisión se envía sin confirmación con resumen (P-22).
  Future<void> _decidir(BorradorItem b, {required bool aprobar}) async {
    final t = Textos.of(context);
    final contexto = context;
    final material = MaterialLocalizations.of(context);
    final confirmado = await mostrarConfirmacion(
      contexto,
      titulo: aprobar ? t.confirmarAprobacionTitulo : t.confirmarRechazoTitulo,
      resumen: [b.descripcion, '${b.cantidad} · \$${b.monto.toStringAsFixed(2)} MXN'],
      consecuencia: aprobar ? t.confirmarAprobacionConsecuencia : t.confirmarRechazoConsecuencia,
      confirmar: aprobar ? t.confirmarAprobar : t.confirmarRechazar,
      destructivo: !aprobar,
    );
    if (!confirmado || !mounted) return;

    setState(() => _decidiendo = (b.id, aprobar));
    try {
      await ref.read(repositorioApiProvider).decidirBorrador(b.id, aprobar: aprobar);
      if (!mounted) return;
      final ahora = DateTime.now();
      setState(() {
        _decisionLocal[b.id] = aprobar ? 'aprobado' : 'rechazado';
        _sello[b.id] = (
          ref.read(sesionProvider).nombre ?? '',
          '${material.formatShortDate(ahora)} · ${material.formatTimeOfDay(TimeOfDay.fromDateTime(ahora), alwaysUse24HourFormat: true)}',
        );
        _decidiendo = null;
      });
      // Refresca en segundo plano; la lista anterior se conserva en pantalla (estadoDesdeAsync).
      ref.invalidate(borradoresProvider);
    } on ErrorDelServidor catch (e) {
      if (!mounted) return;
      setState(() => _decidiendo = null);
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(e.detalle)));
    } catch (_) {
      if (!mounted) return;
      setState(() => _decidiendo = null);
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(t.errorGuardar)));
    }
  }
}
