import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:url_launcher/url_launcher.dart';

import '../../../l10n/textos.dart';
import '../../../nucleo/tema/tokens.dart';
import '../../../nucleo/datos/modelos.dart';
import '../../../nucleo/estados/async.dart';
import '../../../nucleo/red/cliente_api.dart';
import '../../../nucleo/sesion/sesion.dart';
import '../../../ui/atomos/atomos.dart';
import '../../../ui/moleculas/moleculas.dart';
import '../../../ui/plantillas/plantillas.dart';
import '../../maquinas/datos/maquinas_providers.dart';
import '../../../nucleo/navegacion/disposicion.dart';
import '../../alerta/presentacion/porque_de_alerta.dart';
import '../datos/borradores_providers.dart';

/// P5 · Borradores de orden: el Asistente de IA propone, el Administrador R-04 decide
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

  /// Con dos paneles, el borrador que se ve a la derecha.
  int? _elegido;

  String _estadoDe(BorradorItem b) => _decisionLocal[b.id] ?? b.estado;

  EstadoDePropuesta _propuestaDe(String estado) => switch (estado) {
        'aprobado' => EstadoDePropuesta.aprobada,
        'rechazado' => EstadoDePropuesta.rechazada,
        _ => EstadoDePropuesta.propuesta,
      };

  @override
  Widget build(BuildContext context) {
    final t = Textos.of(context);
    // DESIGN §P5: sin conexión no se decide ni se paga; el servidor confirma cada decisión.
    final enLinea = ref.watch(conexionProvider);
    final nombres = {
      for (final m in ref.watch(panelProvider).value ?? const <MaquinaPanel>[]) m.id: m.nombre,
    };

    final items = ref.watch(borradoresProvider).value ?? const <BorradorItem>[];
    Widget propuesta(BorradorItem b) => Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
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
              alAprobar: enLinea && _estadoDe(b) == 'pendiente' ? () => _decidir(b, aprobar: true) : null,
              alRechazar: enLinea && _estadoDe(b) == 'pendiente' ? () => _decidir(b, aprobar: false) : null,
              muestraDecision: _estadoDe(b) == 'pendiente',
              aprobando: _decidiendo == (b.id, true),
              rechazando: _decidiendo == (b.id, false),
            ),
            if (_estadoDe(b) == 'aprobado') ...[
              const SizedBox(height: Tokens.e2),
              BotonSecundario(texto: t.pagarPrueba, alPulsar: enLinea ? () => _pagar(b) : null),
              const SizedBox(height: Tokens.e2),
              BotoneraDeFeedback(
                etiqueta: t.feedbackRepuesto,
                alSi: () => _opinar(b.id, 'correcto'),
                alNo: () => _opinar(b.id, 'incorrecto'),
              ),
            ],
          ]);

    // Primero el porqué y después la decisión: con sitio, también la evidencia.
    Widget tarjeta(BorradorItem b, {bool conEvidencia = false}) => Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            if (b.alertaId != null) PorQueDeAlerta(alertaId: b.alertaId!, conEvidencia: conEvidencia),
            propuesta(b),
            // Cierra el grupo: el porqué de abajo es del siguiente borrador.
            if (!conEvidencia) const Divider(height: Tokens.e6),
          ],
        );

    return Column(children: [
      if (!enLinea)
        BannerDeEstado(tipo: TipoDeBanner.informativo, mensaje: t.decisionSinConexion),
      Expanded(
        child: LayoutBuilder(builder: (context, limites) {
          if (!cabenDosPaneles(limites.maxWidth) || items.isEmpty) {
            return ListaPerezosa<BorradorItem>(
              estado: estadoDesdeAsync(ref.watch(borradoresProvider)),
              mensajeVacio: t.sinBorradores,
              iconoVacio: Icons.description_outlined,
              alReintentar: () => ref.invalidate(borradoresProvider),
              padding: const EdgeInsets.all(Tokens.margenLateral),
              itemBuilder: (context, b) => tarjeta(b),
            );
          }
          final elegido = items.where((b) => b.id == _elegido).firstOrNull ??
              items.where((b) => _estadoDe(b) == 'pendiente').firstOrNull ??
              items.first;
          return Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
            SizedBox(
              width: 400,
              child: ListView.separated(
                itemCount: items.length,
                separatorBuilder: (_, _) => const Divider(height: 1),
                itemBuilder: (context, i) => _fila(items[i], elegido: items[i].id == elegido.id),
              ),
            ),
            const VerticalDivider(width: 1),
            Expanded(
              child: SingleChildScrollView(
                key: ValueKey(elegido.id),
                padding: const EdgeInsets.all(Tokens.margenLateral),
                child: Align(
                  alignment: Alignment.topCenter,
                  child: ConstrainedBox(constraints: const BoxConstraints(maxWidth: 640), child: tarjeta(elegido, conEvidencia: true)),
                ),
              ),
            ),
          ]);
        }),
      ),
    ]);
  }

  Widget _fila(BorradorItem b, {required bool elegido}) => FilaDeCola(
        origen: EtiquetaDeOrigen(
            origen: _estadoDe(b) == 'pendiente' ? OrigenDelContenido.sugerenciaIA : OrigenDelContenido.decisionHumana),
        titulo: b.descripcion,
        detalle: '${b.cantidad} · \$${b.monto.toStringAsFixed(2)} MXN',
        pie: [
          ChipDeEstado(
              estado: switch (_estadoDe(b)) {
            'aprobado' => EstadoDeDominio.aprobado,
            'rechazado' => EstadoDeDominio.rechazado,
            _ => EstadoDeDominio.borrador,
          }),
        ],
        elegida: elegido,
        alPulsar: () => setState(() => _elegido = b.id),
      );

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
      final pago = await ref.read(accionesDeBorradoresProvider).crearPagoDePrueba(b.id);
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
    await ref.read(accionesDeBorradoresProvider).enviarFeedback(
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

    // Decidir fija lo que se está viendo: el resultado no puede saltar a otro borrador.
    setState(() {
      _elegido = b.id;
      _decidiendo = (b.id, aprobar);
    });
    try {
      await ref.read(accionesDeBorradoresProvider).decidir(b.id, aprobar: aprobar);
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
