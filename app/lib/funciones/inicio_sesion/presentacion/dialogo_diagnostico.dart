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

/// Abre el diagnóstico de acceso desde P1 (diálogo, no ruta: no interrumpe lo escrito en el formulario).
Future<void> mostrarDiagnostico(BuildContext context) =>
    showDialog<void>(context: context, builder: (_) => const DialogoDiagnostico());

/// Informe que un tester puede capturar o copiar SIN logs ni ADB: versión instalada, servidor, entorno,
/// último error y una prueba de conexión real. Nunca incluye correo, contraseña ni tokens.
class DialogoDiagnostico extends ConsumerStatefulWidget {
  const DialogoDiagnostico({super.key});

  @override
  ConsumerState<DialogoDiagnostico> createState() => _Estado();
}

class _Estado extends ConsumerState<DialogoDiagnostico> {
  bool _copiado = false;

  Future<void> _copiar(String texto) async {
    await Clipboard.setData(ClipboardData(text: texto));
    if (mounted) setState(() => _copiado = true);
  }

  @override
  Widget build(BuildContext context) {
    final t = Textos.of(context);
    final estado = ref.watch(diagnosticoProvider);
    final info = ref.watch(infoDeLaAppProvider).value;
    final entorno = ref.watch(entornoDelTelefonoProvider);
    final ahora = ref.read(relojProvider)();
    final detalles = textoDeDetalles(
      t: t,
      info: info,
      servidor: hostDelServidor(urlDelProxy),
      entorno: entorno,
      ahora: ahora,
      estado: estado,
    );
    return AlertDialog(
      title: Text(t.diagnosticoDeAcceso),
      content: SingleChildScrollView(
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            for (final linea in detalles.split('\n'))
              Padding(
                padding: const EdgeInsets.only(bottom: Tokens.e2),
                child: Text(linea),
              ),
            const SizedBox(height: Tokens.e4),
            BotonSecundario(
              texto: t.diagnosticoProbar,
              cargando: estado.probando,
              alPulsar: estado.probando ? null : () => ref.read(diagnosticoProvider.notifier).probarConexion(),
            ),
            const SizedBox(height: Tokens.e2),
            BotonSecundario(texto: _copiado ? t.diagnosticoCopiado : t.diagnosticoCopiar, alPulsar: () => _copiar(detalles)),
            const SizedBox(height: Tokens.e4),
            Text(t.diagnosticoAyuda, style: Theme.of(context).textTheme.bodySmall),
          ],
        ),
      ),
      actions: [
        TextButton(onPressed: () => Navigator.of(context).pop(), child: Text(t.cerrar)),
      ],
    );
  }
}

/// Host de la base configurada en la build, sin esquema ni puerto. Vacío si la build no lleva `API_URL`.
String hostDelServidor(String url) {
  final uri = Uri.tryParse(url);
  return uri == null ? '' : uri.host;
}

/// Detalle técnico breve para soporte. Se recorta: un volcado enorme no cabe en una captura.
String detalleTecnico(Object error) => _recorta(switch (error) {
      ErrorDelServidor(:final estado, :final detalle) => 'HTTP $estado${detalle.isEmpty ? '' : ' · $detalle'}',
      ProviderException(:final exception) => 'Riverpod · ${detalleTecnico(exception)}',
      _ => error.runtimeType.toString(),
    });

String _recorta(String s, [int max = 160]) => s.length <= max ? s : '${s.substring(0, max)}…';

String _fecha(DateTime d) =>
    '${d.day.toString().padLeft(2, '0')}/${d.month.toString().padLeft(2, '0')}/${d.year} '
    '${d.hour.toString().padLeft(2, '0')}:${d.minute.toString().padLeft(2, '0')}';

String _textoDeLaConexion(Textos t, EstadoDeDiagnostico estado, DateTime ahora) {
  if (estado.probando) return t.diagnosticoProbando;
  final prueba = estado.prueba;
  if (prueba == null) return t.diagnosticoSinProbar;
  if (prueba.exito) return t.diagnosticoConexionOk('${prueba.latencia!.inMilliseconds}');
  final error = prueba.error!;
  return '${mensajeDeAcceso(t, error, ahora)} (${detalleTecnico(error)})';
}

/// Informe en una sola pieza: la misma cadena se muestra y se copia, así la captura y lo pegado coinciden.
String textoDeDetalles({
  required Textos t,
  required InfoDeLaApp? info,
  required String servidor,
  required String entorno,
  required DateTime ahora,
  required EstadoDeDiagnostico estado,
}) {
  final error = estado.ultimoError;
  return [
    '${t.diagnosticoApp}: ${t.nombreApp} ${info?.etiqueta ?? '…'}',
    '${t.diagnosticoServidor}: ${servidor.isEmpty ? t.diagnosticoSinConfigurar : servidor}',
    '${t.diagnosticoTelefono}: $entorno · ${_fecha(ahora)}',
    '${t.diagnosticoUltimoError}: ${error == null ? t.diagnosticoSinError : '${mensajeDeAcceso(t, error, ahora)} (${detalleTecnico(error)})'}',
    '${t.diagnosticoConexion}: ${_textoDeLaConexion(t, estado, ahora)}',
  ].join('\n');
}
