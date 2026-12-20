// Tráfico real en el teléfono: la app de desarrollo habla con el proxy local por HTTPS
// confiando en la CA de desarrollo. Requiere `adb reverse tcp:8443 tcp:8443` y
// `--dart-define=CA_LOCAL_B64=$(base64 -w0 ca.crt)`.
import 'dart:io';

import 'package:flutter_test/flutter_test.dart';
import 'package:integration_test/integration_test.dart';
import 'package:mantenimiento_predictivo/nucleo/red/ca_de_desarrollo.dart';

void main() {
  IntegrationTestWidgetsFlutterBinding.ensureInitialized();

  // Opt-in: sin CA ni proxy local (CI, emulador limpio) no hay con quién hablar, y un rojo ahí
  // no diría nada del producto. Se marca como omitida en vez de fallar; para correrla: CA_LOCAL_B64 y adb reverse tcp:8443.
  final sinCa = caLocalB64.isEmpty;
  testWidgets('la app llega al proxy local por HTTPS confiando en la CA de desarrollo', (tester) async {
    final contexto = contextoConCaLocal();
    expect(contexto, isNotNull, reason: 'compila con --dart-define=CA_LOCAL_B64=...');
    final cliente = HttpClient(context: contexto);
    final peticion = await cliente.getUrl(Uri.parse('https://localhost:8443/salud'));
    final respuesta = await peticion.close();

    expect(respuesta.statusCode, 200);
    await respuesta.drain();
  }, skip: sinCa);
}
