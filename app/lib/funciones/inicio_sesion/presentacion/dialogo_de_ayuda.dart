import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_riverpod/misc.dart' show ProviderException;

import '../../../l10n/textos.dart';
import '../../../nucleo/red/cliente_api.dart';
import '../../../nucleo/reloj.dart';
import '../../../nucleo/tema/tokens.dart';
import '../../../ui/atomos/atomos.dart';
import '../datos/diagnostico.dart';
import 'mensajes_de_acceso.dart';

/// Abre la ayuda de acceso desde P1 (diálogo, no ruta: no interrumpe lo escrito en el formulario).
Future<void> mostrarAyuda(BuildContext context) =>
    showDialog<void>(context: context, builder: (_) => const DialogoDeAyuda());

/// Ayuda para entrar: pasos en lenguaje humano y, si hace falta, un informe que se copia SOLO al
/// pedirlo. La pantalla pública nunca muestra el servidor, la versión del build ni el detalle de un
/// error (auditoría: CWE-200 en el acceso). El informe copiado tampoco lleva correo ni contraseña.
class DialogoDeAyuda extends ConsumerStatefulWidget {
  const DialogoDeAyuda({super.key});

  @override
  ConsumerState<DialogoDeAyuda> createState() => _Estado();
}

class _Estado extends ConsumerState<DialogoDeAyuda> {
  bool _copiado = false;

  Future<void> _copiar() async {
    final t = Textos.of(context);
    InfoDeLaApp? info;
    try {
      // Se lee al copiar, no al abrir: la ayuda no carga nada que no muestre.
      info = await ref.read(infoDeLaAppProvider.future);
    } catch (_) {
      info = null; // sin la versión el informe sigue siendo útil
    }
    if (!mounted) return;
    final informe = textoDeDetalles(
      t: t,
      info: info,
      servidor: ref.read(servidorDelProxyProvider),
      entorno: ref.read(entornoDelTelefonoProvider),
      ahora: ref.read(relojProvider)(),
      estado: ref.read(diagnosticoProvider),
      modoDepuracion: ref.read(modoDeDepuracionProvider),
    );
    await Clipboard.setData(ClipboardData(text: informe));
    if (mounted) setState(() => _copiado = true);
  }

  @override
  Widget build(BuildContext context) {
    final t = Textos.of(context);
    final estado = ref.watch(diagnosticoProvider);
    final ahora = ref.read(relojProvider)();
    final error = estado.ultimoError;
    final prueba = estado.prueba;
    final titulo = Theme.of(context).textTheme.titleSmall;
    return AlertDialog(
      title: Text(t.ayudaParaEntrar),
      content: SingleChildScrollView(
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            for (final paso in [t.ayudaPasoRed, t.ayudaPasoCredenciales, t.ayudaPasoAdministrador])
              Padding(
                padding: const EdgeInsets.only(bottom: Tokens.e2),
                child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
                  const Icon(Icons.chevron_right, size: 20),
                  Expanded(child: Text(paso)),
                ]),
              ),
            if (error != null) ...[
              const SizedBox(height: Tokens.e2),
              Text(t.diagnosticoUltimoError, style: titulo),
              Text(mensajeDeAcceso(t, error, ahora)),
            ],
            if (prueba != null) ...[
              const SizedBox(height: Tokens.e2),
              Text(t.diagnosticoConexion, style: titulo),
              Text(_textoVisibleDeLaConexion(t, estado, ahora)),
            ],
            const SizedBox(height: Tokens.e4),
            BotonSecundario(
              texto: t.diagnosticoProbar,
              cargando: estado.probando,
              alPulsar: estado.probando ? null : () => ref.read(diagnosticoProvider.notifier).probarConexion(),
            ),
            const SizedBox(height: Tokens.e2),
            BotonSecundario(texto: _copiado ? t.diagnosticoCopiado : t.diagnosticoCopiar, alPulsar: _copiar),
            const SizedBox(height: Tokens.e2),
            Text(t.diagnosticoPrivacidad, style: Theme.of(context).textTheme.bodySmall),
          ],
        ),
      ),
      actions: [
        TextButton(onPressed: () => Navigator.of(context).pop(), child: Text(t.cerrar)),
      ],
    );
  }
}

/// Lo que se ve en la ayuda: solo lenguaje humano. El detalle técnico vive en el informe copiado.
String _textoVisibleDeLaConexion(Textos t, EstadoDeDiagnostico estado, DateTime ahora) {
  if (estado.probando) return t.diagnosticoProbando;
  final prueba = estado.prueba;
  if (prueba == null) return t.diagnosticoSinProbar;
  if (prueba.exito) return t.diagnosticoConexionResponde;
  return mensajeDeAcceso(t, prueba.error!, ahora);
}

/// Detalle técnico breve para soporte. En release, solo la categoría (HTTP 500, almacén seguro…):
/// nunca el cuerpo que devolvió el servidor ni nombres de tipos internos. En depuración, completo.
String detalleTecnico(Object error, {required bool modoDepuracion}) => _recorta(switch (error) {
      ErrorDelServidor(:final estado, :final detalle) =>
        modoDepuracion && detalle.isNotEmpty ? 'HTTP $estado · $detalle' : 'HTTP $estado',
      ProviderException(:final exception) =>
        'Riverpod · ${detalleTecnico(exception, modoDepuracion: modoDepuracion)}',
      PlatformException() => 'Almacén seguro del teléfono',
      FormatException() => 'Respuesta no válida',
      _ => modoDepuracion ? error.runtimeType.toString() : '',
    });

String _recorta(String s, [int max = 160]) => s.length <= max ? s : '${s.substring(0, max)}…';

String _fecha(DateTime d) =>
    '${d.day.toString().padLeft(2, '0')}/${d.month.toString().padLeft(2, '0')}/${d.year} '
    '${d.hour.toString().padLeft(2, '0')}:${d.minute.toString().padLeft(2, '0')}';

String _conDetalle(String mensaje, Object error, bool modoDepuracion) {
  final detalle = detalleTecnico(error, modoDepuracion: modoDepuracion);
  return detalle.isEmpty ? mensaje : '$mensaje ($detalle)';
}

String _textoDeLaConexion(Textos t, EstadoDeDiagnostico estado, DateTime ahora, bool modoDepuracion) {
  if (estado.probando) return t.diagnosticoProbando;
  final prueba = estado.prueba;
  if (prueba == null) return t.diagnosticoSinProbar;
  if (prueba.exito) return t.diagnosticoConexionOk('${prueba.latencia!.inMilliseconds}');
  final error = prueba.error!;
  return _conDetalle(mensajeDeAcceso(t, error, ahora), error, modoDepuracion);
}

/// Informe en una sola pieza: la misma cadena se copia, así la captura y lo pegado coinciden.
/// Incluye el host del servidor porque soporte lo necesita; se arma solo al pulsar «Copiar».
String textoDeDetalles({
  required Textos t,
  required InfoDeLaApp? info,
  required String servidor,
  required String entorno,
  required DateTime ahora,
  required EstadoDeDiagnostico estado,
  required bool modoDepuracion,
}) {
  final error = estado.ultimoError;
  return [
    t.diagnosticoDeAcceso,
    '${t.diagnosticoApp}: ${t.nombreApp} ${info?.etiqueta ?? '…'}',
    '${t.diagnosticoServidor}: ${servidor.isEmpty ? t.diagnosticoSinConfigurar : servidor}',
    '${t.diagnosticoTelefono}: $entorno · ${_fecha(ahora)}',
    '${t.diagnosticoUltimoError}: ${error == null ? t.diagnosticoSinError : _conDetalle(mensajeDeAcceso(t, error, ahora), error, modoDepuracion)}',
    '${t.diagnosticoConexion}: ${_textoDeLaConexion(t, estado, ahora, modoDepuracion)}',
  ].join('\n');
}
