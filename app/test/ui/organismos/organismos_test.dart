// ADR 0022: los organismos son puros — reciben datos y callbacks, y no leen providers ni red.
// Definición de terminado: una prueba por estado, las tres pautas de accesibilidad y golden en claro, oscuro y texto al 200 %.
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:mantenimiento_predictivo/ui/organismos/organismos.dart';

import '../banco.dart';

void main() {
  late TextEditingController correo, contrasena;
  setUp(() {
    correo = TextEditingController();
    contrasena = TextEditingController();
  });
  tearDown(() {
    correo.dispose();
    contrasena.dispose();
  });

  Widget campos({String? errorCorreo, String? errorContrasena}) => Scaffold(
        body: SingleChildScrollView(
          padding: const EdgeInsets.all(16),
          child: CamposDeAcceso(
            correo: correo,
            contrasena: contrasena,
            errorCorreo: errorCorreo,
            errorContrasena: errorContrasena,
          ),
        ),
      );

  const tam = Size(412, 640);

  testWidgets('pinta el nombre, el título, los dos campos con su ayuda', (t) async {
    await montarComponente(t, campos(), tam: tam);
    expect(find.text('Mantenimiento predictivo'), findsOneWidget);
    expect(find.widgetWithText(TextField, 'Correo electrónico'), findsOneWidget);
    expect(find.widgetWithText(TextField, 'Contraseña'), findsOneWidget);
    expect(find.text('¿Problemas para entrar? Contacta a tu administrador.'), findsOneWidget);
    expect(t.widget<TextField>(find.widgetWithText(TextField, 'Contraseña')).obscureText, isTrue);
  });

  testWidgets('el error de cada campo se pinta junto al campo', (t) async {
    await montarComponente(t, campos(errorCorreo: 'Escribe un correo válido, como nombre@empresa.com', errorContrasena: 'Escribe tu contraseña.'), tam: tam);
    expect(find.text('Escribe un correo válido, como nombre@empresa.com'), findsOneWidget);
    expect(find.text('Escribe tu contraseña.'), findsOneWidget);
  });

  testWidgets('sin error no hay mensajes de campo', (t) async {
    await montarComponente(t, campos(), tam: tam);
    expect(find.text('Escribe un correo válido, como nombre@empresa.com'), findsNothing);
    expect(find.text('Escribe tu contraseña.'), findsNothing);
  });

  testWidgets('cumple las tres pautas de accesibilidad (ADR 0022)', (t) async {
    await montarComponente(t, campos(), tam: tam);
    await cumpleAccesibilidad(t);
  });

  for (final (nombre, brillo, escala) in [
    ('acceso_claro', Brightness.light, 1.0),
    ('acceso_oscuro', Brightness.dark, 1.0),
    ('acceso_texto200', Brightness.light, 2.0),
  ]) {
    testWidgets('golden $nombre', (t) async {
      await montarComponente(t, campos(errorCorreo: 'Escribe un correo válido, como nombre@empresa.com'), brillo: brillo, escala: escala, tam: const Size(412, 900));
      await coincideConGolden(t, nombre);
    });
  }

  group('BarraSuperior', () {
    testWidgets('muestra título y PYME, abre el menú y la campana con su conteo', (t) async {
      var menu = 0, campana = 0;
      await montarComponente(
        t,
        BarraSuperior(titulo: 'Máquinas', nombrePyme: 'Talleres del Norte', alAbrirMenu: () => menu++, sinLeer: 3, alAbrirNotificaciones: () => campana++),
        tam: const Size(412, 200),
      );
      expect(find.text('Máquinas'), findsOneWidget);
      expect(find.text('Talleres del Norte'), findsOneWidget);
      await t.tap(find.byTooltip('Abrir menú'));
      expect(menu, 1);
      expect(find.text('3'), findsOneWidget);
      await t.tap(find.byTooltip('Notificaciones, 3 sin leer'));
      expect(campana, 1);
      await cumpleAccesibilidad(t);
    });

    testWidgets('sin menú y sin campana cuando la sesión no los ofrece', (t) async {
      await montarComponente(t, const BarraSuperior(titulo: 'Paros', nombrePyme: 'Talleres del Norte'), tam: const Size(412, 200));
      expect(find.byTooltip('Abrir menú'), findsNothing);
      expect(find.byType(IconButton), findsNothing);
    });
  });
}
