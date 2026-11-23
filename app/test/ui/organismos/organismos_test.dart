// ADR 0022: los organismos son puros — reciben datos y callbacks, y no leen providers ni red.
// Definición de terminado: una prueba por estado, las tres pautas de accesibilidad y golden en claro, oscuro y texto al 200 %.
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:mantenimiento_predictivo/nucleo/demo/modelos.dart';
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
  // DT-43: los organismos de P2–P8 deben cumplir las tres pautas de accesibilidad (DESIGN.md §10 / ADR 0022).
  // Antes de B5 solo CamposDeAcceso y BarraSuperior tenían esta garantía; el resto la repetía cada pantalla.
  group('organismos de P2–P8', () {
    MaquinaDemo maquina() => const MaquinaDemo(id: 1, nombre: 'Torno CNC 03', umbral: 0.70, puntajeRiesgo: 0.82);

    BorradorDemo borrador() => BorradorDemo(
          id: 9, maquinaNombre: 'Torno CNC 03', descripcion: 'Rodamiento 6205-2RS',
          cantidad: 2, monto: 1250, estado: 'pendiente', editado: false,
          creadoEn: DateTime(2026, 10, 25), repuestoNombre: 'Rodamiento 6205-2RS',
        );

    ParoDemo paro() => ParoDemo(
          id: 4, maquinaId: 1, maquinaNombre: 'Torno CNC 03',
          inicio: DateTime(2026, 10, 25, 13, 50), tipo: 'no_planificado',
          causa: 'Desgaste del rodamiento del husillo', abierto: true,
        );

    testWidgets('TarjetaDeMaquina cumple las tres pautas', (t) async {
      var abierta = 0;
      await montarComponente(t, SizedBox(width: 360, child: TarjetaDeMaquina(maquina: maquina(), alAbrir: () => abierta++)), tam: const Size(412, 300));
      expect(find.text('Torno CNC 03'), findsOneWidget);
      await t.tap(find.text('Torno CNC 03'));
      expect(abierta, 1);
      await cumpleAccesibilidad(t);
    });

    testWidgets('TarjetaDeBorrador cumple las tres pautas', (t) async {
      var abierta = 0;
      await montarComponente(t, SizedBox(width: 360, child: TarjetaDeBorrador(borrador: borrador(), alAbrir: () => abierta++)), tam: const Size(412, 300));
      await t.tap(find.text('Rodamiento 6205-2RS').first);
      expect(abierta, 1);
      await cumpleAccesibilidad(t);
    });

    testWidgets('TarjetaDeIndicador cumple las tres pautas', (t) async {
      await montarComponente(
        t,
        const SizedBox(width: 300, child: TarjetaDeIndicador(
          titulo: 'Máquinas en riesgo', valor: '3', unidad: 'de 12',
          explicacion: 'Máquinas con riesgo alto en las últimas 24 horas',
          comparacion: '+1 respecto al mes anterior',
        )),
        tam: const Size(412, 300),
      );
      expect(find.text('Máquinas en riesgo'), findsOneWidget);
      await cumpleAccesibilidad(t);
    });

    testWidgets('TarjetaDeParo cumple las tres pautas', (t) async {
      await montarComponente(t, SizedBox(width: 360, child: TarjetaDeParo(paro: paro())), tam: const Size(412, 300));
      expect(find.textContaining('Torno CNC 03'), findsWidgets);
      await cumpleAccesibilidad(t);
    });
  });

  // DT-43: cobertura del resto del catálogo de organismos (filtros, gráfico, resumen y detalle de alerta).
  group('resto del catálogo de organismos', () {
    AlertaDemo alerta() => AlertaDemo(
          id: 3, codigo: 'AL-2026-003', maquinaId: 1, maquinaNombre: 'Torno CNC 03',
          puntaje: 0.82, umbral: 0.70, fecha: DateTime(2026, 10, 25, 13, 50), estado: 'completo',
          cantidadSugerida: 2, dentroDelLimite: true,
          diagnostico: const DiagnosticoDemo(causaProbable: 'Desgaste del rodamiento del husillo', estado: 'completo'),
          evidencias: const [EvidenciaDemo(id: 1, tipo: 'lectura', referencia: 'L-20481', detalle: 'Vibración 7.4 mm/s')],
          repuesto: const RepuestoDemo(id: 8, codigo: '6205-2RS', nombre: 'Rodamiento 6205-2RS', precio: 1250, cantidad: 2),
        );

    testWidgets('BarraDeFiltros cumple las tres pautas', (t) async {
      await montarComponente(t, SizedBox(width: 380, child: BarraDeFiltros(
        busqueda: '', alBuscar: (_) {}, filtros: const ['Todos', 'Alto', 'Medio', 'Bajo'],
        seleccion: 'Todos', alFiltrar: (_) {}, etiquetaBusqueda: 'Buscar máquina',
      )), tam: const Size(412, 300));
      await cumpleAccesibilidad(t);
    });

    testWidgets('FiltrosDeTablero cumple las tres pautas', (t) async {
      await montarComponente(t, SizedBox(width: 380, child: FiltrosDeTablero(
        maquinas: const [(1, 'Torno CNC 03'), (2, 'Prensa hidráulica 02')], maquina: null,
        alCambiarMaquina: (_) {}, mes: false, alCambiarMes: (_) {},
        todas: 'Todas las máquinas', etiquetaActual: 'Mes actual', etiquetaAnterior: 'Mes anterior',
      )), tam: const Size(412, 300));
      await cumpleAccesibilidad(t);
    });

    testWidgets('GraficoDeTendencia cumple las tres pautas', (t) async {
      await montarComponente(t, SizedBox(width: 360, child: GraficoDeTendencia(puntos: const [
        TendenciaDemo(mes: '2026-08', horas: 12), TendenciaDemo(mes: '2026-09', horas: 9), TendenciaDemo(mes: '2026-10', horas: 6),
      ])), tam: const Size(412, 300));
      await cumpleAccesibilidad(t);
    });

    testWidgets('ResumenDeBorrador cumple las tres pautas', (t) async {
      var visto = 0;
      await montarComponente(t, SizedBox(width: 360, child: ResumenDeBorrador(
        borrador: BorradorDemo(id: 9, maquinaNombre: 'Torno CNC 03', descripcion: 'Rodamiento 6205-2RS',
          cantidad: 2, monto: 1250, estado: 'pendiente', editado: false,
          creadoEn: DateTime(2026, 10, 25), repuestoNombre: 'Rodamiento 6205-2RS', alertaId: 3),
        alVerAlerta: () => visto++,
      )), tam: const Size(412, 420));
      expect(find.textContaining('Rodamiento'), findsWidgets);
      await cumpleAccesibilidad(t);
    });

    testWidgets('los cuatro bloques de detalle de alerta cumplen las tres pautas', (t) async {
      var visto = 0;
      for (final w in [
        EncabezadoDeAlerta(alerta: alerta()),
        TarjetaDeDiagnostico(alerta: alerta()),
        EvidenciaDeAlerta(alerta: alerta()),
        TarjetaDeRepuesto(alerta: alerta(), alVerBorrador: () => visto++),
      ]) {
        await montarComponente(t, SizedBox(width: 380, child: w), tam: const Size(412, 400));
        await cumpleAccesibilidad(t);
      }
    });
  });

}
