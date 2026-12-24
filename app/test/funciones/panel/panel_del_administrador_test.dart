import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:mantenimiento_predictivo/funciones/panel/presentacion/pantalla_panel.dart';
import 'package:mantenimiento_predictivo/l10n/textos.dart';
import 'package:mantenimiento_predictivo/nucleo/datos/modelos.dart';
import 'package:mantenimiento_predictivo/nucleo/sesion/rol.dart';

import '../../ayudas.dart';

List<String> etiquetasDeBarra(WidgetTester t) =>
    t.widgetList<NavigationDestination>(find.byType(NavigationDestination)).map((d) => d.label).toList();

class _RepoConLogs extends RepositorioVacio {
  String? ultimoNivel;

  @override
  Future<List<LogDeSistema>> logsDelSistema({String? nivel, String? componente, String? solicitud,
      String? texto, int limite = 50, int offset = 0}) async {
    ultimoNivel = nivel;
    return const [
      LogDeSistema(id: 1, nivel: 'error', componente: 'ms-agentes', evento: 'conversacion',
          mensaje: 'Fallo de lote', solicitud: 'req-9', creado: '2026-12-07T10:00:00Z'),
    ];
  }
}

class _RepoConAltas extends RepositorioVacio {
  Map<String, Object?>? usuario;

  @override
  Future<int> crearUsuarioPlataforma({required String email, required String password, required String nombre, required String rol, int? pyme}) async {
    usuario = {'email': email, 'nombre': nombre, 'rol': rol, 'pyme': pyme};
    return 1;
  }
}

Future<void> _abrirAltaDeUsuario(WidgetTester t, RepositorioVacio repo) async {
  await montar(t, Rol.r05, repositorio: repo);
  await t.tap(find.text('Altas'));
  await t.pumpAndSettle();
  await t.tap(find.text('Nueva PYME'));
  await t.pumpAndSettle();
  await t.tap(find.text('Nuevo usuario').last);
  await t.pumpAndSettle();
}

Finder _campo(String etiqueta) => find.widgetWithText(TextField, etiqueta);

void main() {
  testWidgets('el menú llama Administrador a R-05, nunca vigilante ni operador', (t) async {
    await montar(t, Rol.r05);
    expect(Textos.of(t.element(find.byType(PantallaPanel))).rolR05, 'Administrador');
  });

  testWidgets('dar de alta un Técnico pide su empresa por nombre y oculta la contraseña', (t) async {
    final repo = _RepoConAltas();
    await _abrirAltaDeUsuario(t, repo);
    expect(t.widget<TextField>(_campo('Contraseña')).obscureText, isTrue);
    expect(_campo('Rol'), findsNothing, reason: 'el rol se elige, no se escribe');

    await t.enterText(_campo('Correo electrónico'), 'ana@taller.mx');
    await t.enterText(_campo('Contraseña'), 'una-clave-larga-1');
    await t.enterText(_campo('Nombre'), 'Ana');
    await t.ensureVisible(find.text('Elige una empresa'));
    await t.tap(find.text('Elige una empresa'));
    await t.pumpAndSettle();
    await t.tap(find.text('Taller Norte').last);
    await t.pumpAndSettle();
    await t.tap(find.text('Guardar'));
    await t.pumpAndSettle();
    expect(repo.usuario, {'email': 'ana@taller.mx', 'nombre': 'Ana', 'rol': 'R-04', 'pyme': 7});
  });

  testWidgets('un Administrador se da de alta sin empresa', (t) async {
    final repo = _RepoConAltas();
    await _abrirAltaDeUsuario(t, repo);
    await t.ensureVisible(find.text('Técnico'));
    await t.tap(find.text('Técnico'));
    await t.pumpAndSettle();
    await t.tap(find.text('Administrador').last);
    await t.pumpAndSettle();
    expect(find.text('Elige una empresa'), findsNothing);
    await t.tap(find.text('Guardar'));
    await t.pumpAndSettle();
    expect(repo.usuario!['rol'], 'R-05');
    expect(repo.usuario!['pyme'], isNull);
  });

  testWidgets('sin elegir empresa no se envía el alta de un Técnico', (t) async {
    final repo = _RepoConAltas();
    await _abrirAltaDeUsuario(t, repo);
    await t.tap(find.text('Guardar'));
    await t.pumpAndSettle();
    expect(repo.usuario, isNull);
    expect(find.text('Elige una empresa para continuar.'), findsOneWidget);
  });

  testWidgets('R-05 inicia en el panel, ve un destino y los componentes', (t) async {
    await montar(t, Rol.r05);
    expect(etiquetasDeBarra(t), isEmpty);  // un solo destino: no hay barra inferior
    expect(find.text('Panel operativo'), findsWidgets);
    expect(find.text('Núcleo Django'), findsOneWidget);
    expect(find.byTooltip('Interfaz técnico'), findsOneWidget);
  });

  testWidgets('la interfaz técnica es de ejemplo y vuelve al panel sin cambiar de rol', (t) async {
    await montar(t, Rol.r05);
    await t.tap(find.byTooltip('Interfaz técnico'));
    await t.pumpAndSettle();
    expect(find.text('Vista de ejemplo. No son datos reales.'), findsOneWidget);
    expect(find.byTooltip('Cerrar paro'), findsNothing);
    await t.tap(find.text('Volver al panel'));
    await t.pumpAndSettle();
    expect(find.text('Panel operativo'), findsWidgets);
    expect(GoRouterAyuda.de(t).state.uri.path, '/panel');
  });

  testWidgets('la vista de ejemplo conserva acciones legibles y sin controles de escritura', (t) async {
    await montar(t, Rol.r05, tam: const Size(360, 640));
    await t.tap(find.byTooltip('Interfaz técnico'));
    await t.pumpAndSettle();
    expect(find.text('Volver al panel'), findsOneWidget);
    expect(find.byTooltip('Registrar paro de línea'), findsNothing);
    expect(find.byType(TextField), findsNothing);
  });

  testWidgets('una alta muestra mensaje claro y limpia los campos', (t) async {
    await montar(t, Rol.r05);
    await t.tap(find.text('Altas'));
    await t.pumpAndSettle();
    final campo = find.byType(TextField).first;
    await t.enterText(campo, 'PYME de prueba');
    await t.pumpAndSettle();
    await t.tap(find.text('Guardar'));
    await t.pumpAndSettle();
    expect(find.text('Guardado.'), findsOneWidget);
    expect(find.text('PYME de prueba'), findsNothing);
  });

  testWidgets('la pestaña Logs muestra el log enmascarado y abre su detalle', (t) async {
    await montar(t, Rol.r05, repositorio: _RepoConLogs());
    await t.tap(find.text('Logs'));
    await t.pumpAndSettle();
    expect(find.text('Fallo de lote'), findsOneWidget);
    expect(find.text('Solicitud: req-9'), findsOneWidget);

    await t.tap(find.text('Fallo de lote'));
    await t.pumpAndSettle();
    expect(find.text('Detalle del log'), findsOneWidget);
    expect(find.text('req-9'), findsOneWidget);
  });

  testWidgets('el filtro de nivel de Logs consulta al servidor', (t) async {
    final repo = _RepoConLogs();
    await montar(t, Rol.r05, repositorio: repo);
    await t.tap(find.text('Logs'));
    await t.pumpAndSettle();

    await t.tap(find.widgetWithText(ChoiceChip, 'Error'));
    await t.pumpAndSettle();

    expect(repo.ultimoNivel, 'error');
  });

  testWidgets('los roles de PYME no pueden abrir el panel', (t) async {
    for (final (rol, inicio) in [(Rol.r04, '/hoy')]) {
      await montar(t, rol);
      GoRouterAyuda.de(t).go('/panel');
      await t.pumpAndSettle();
      expect(GoRouterAyuda.de(t).state.uri.path, inicio);
      expect(find.text('Panel operativo'), findsNothing);
    }
  });
}
