import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../l10n/textos.dart';
import '../../../nucleo/red/cliente_api.dart';
import '../../../nucleo/sesion/rol.dart';
import '../../../ui/atomos/atomos.dart';
import '../../../ui/plantillas/plantillas.dart';
import '../datos/panel_providers.dart';

enum _Alta { pyme, usuario, maquina }

/// R-05: alta de empresas, usuarios y máquinas (pestaña del panel). El servidor valida; aquí solo se evita lo que siempre rechazaría.
class AltaDePlataforma extends ConsumerStatefulWidget {
  const AltaDePlataforma({super.key});

  @override
  ConsumerState<AltaDePlataforma> createState() => _EstadoAlta();
}

class _EstadoAlta extends ConsumerState<AltaDePlataforma> {
  final _nombre = TextEditingController();
  final _limite = TextEditingController();
  final _correo = TextEditingController();
  final _contrasena = TextEditingController();
  final _umbral = TextEditingController();
  _Alta _alta = _Alta.pyme;
  Rol _rol = Rol.r04;
  int? _pyme;
  bool _enviando = false;
  String? _error;

  List<TextEditingController> get _campos => [_nombre, _limite, _correo, _contrasena, _umbral];

  bool get _pideEmpresa => _alta == _Alta.maquina || (_alta == _Alta.usuario && _rol == Rol.r04);

  @override
  void dispose() {
    for (final c in _campos) {
      c.dispose();
    }
    super.dispose();
  }

  void _limpiar() {
    for (final c in _campos) {
      c.clear();
    }
    _pyme = null;
    _error = null;
  }

  Future<void> _enviar() {
    final acciones = ref.read(accionesDelPanelProvider);
    final nombre = _nombre.text.trim();
    return switch (_alta) {
      _Alta.pyme => acciones.crearPyme(nombre: nombre, limiteMonto: _limite.text.trim()),
      _Alta.usuario => acciones.crearUsuario(
          email: _correo.text.trim(), password: _contrasena.text, nombre: nombre, rol: _rol.codigo, pyme: _pideEmpresa ? _pyme : null),
      _Alta.maquina => acciones.crearMaquina(pyme: _pyme!, nombre: nombre, umbral: _umbral.text.trim()),
    };
  }

  Future<void> _guardar() async {
    final t = Textos.of(context);
    if (_pideEmpresa && _pyme == null) {
      setState(() => _error = t.eligeEmpresaParaContinuar);
      return;
    }
    setState(() {
      _enviando = true;
      _error = null;
    });
    String? error;
    try {
      await _enviar();
    } on ErrorDelServidor catch (e) {
      error = e.detalle;
    } catch (_) {
      error = t.errorGuardar;
    }
    if (!mounted) return;
    setState(() {
      _enviando = false;
      error == null ? _limpiar() : _error = error;
    });
    if (error != null) return;
    ref.invalidate(bitacoraPlataformaProvider);
    if (_alta == _Alta.pyme) ref.invalidate(pymesProvider);
    ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(t.guardado)));
  }

  Widget _selector<T>({
    required String etiqueta, required T? valor, required List<(T, String)> opciones, required ValueChanged<T?> alCambiar, String? pista,
  }) =>
      DropdownButtonFormField<T>(
        key: ValueKey((etiqueta, valor)),
        initialValue: valor,
        isExpanded: true,
        hint: pista == null ? null : Text(pista),
        decoration: InputDecoration(labelText: etiqueta),
        items: [for (final (v, texto) in opciones) DropdownMenuItem(value: v, child: Text(texto, overflow: TextOverflow.ellipsis))],
        onChanged: _enviando ? null : (v) => setState(() => alCambiar(v)),
      );

  Widget _texto(String etiqueta, TextEditingController c, {TextInputType? teclado, bool oculto = false, String? ayuda}) =>
      CampoDeTexto(etiqueta: etiqueta, controlador: c, habilitado: !_enviando, teclado: teclado, oculto: oculto, ayuda: ayuda);

  @override
  Widget build(BuildContext context) {
    final t = Textos.of(context);
    const decimal = TextInputType.numberWithOptions(decimal: true);
    final empresas = _pideEmpresa ? ref.watch(pymesProvider) : null;
    return PlantillaDeFormulario(
      enviando: _enviando,
      error: _error ?? (empresas?.hasError ?? false ? t.errorCargarEmpresas : null),
      accion: t.guardar,
      alEnviar: _guardar,
      alCancelar: () => setState(_limpiar),
      campos: [
        _selector(
          etiqueta: t.altas, valor: _alta,
          opciones: [(_Alta.pyme, t.nuevaPyme), (_Alta.usuario, t.nuevoUsuario), (_Alta.maquina, t.nuevaMaquina)],
          alCambiar: (v) {
            _limpiar();
            _alta = v ?? _Alta.pyme;
          },
        ),
        if (_alta == _Alta.usuario)
          _selector(etiqueta: t.rol, valor: _rol, opciones: [(Rol.r04, t.rolR04), (Rol.r05, t.rolR05)], alCambiar: (v) => _rol = v ?? Rol.r04),
        _texto(t.nombre, _nombre),
        ...switch (_alta) {
          _Alta.pyme => [_texto(t.limiteDeMonto, _limite, teclado: decimal)],
          _Alta.usuario => [
              _texto(t.correoElectronico, _correo, teclado: TextInputType.emailAddress),
              _texto(t.contrasena, _contrasena, oculto: true),
            ],
          _Alta.maquina => [_texto(t.umbral, _umbral, teclado: decimal, ayuda: t.umbralEntreCeroYUno)],
        },
        if (_pideEmpresa)
          _selector(
            etiqueta: t.empresa, valor: _pyme, pista: t.eligeEmpresa,
            opciones: [for (final p in empresas?.value ?? const []) (p.id, p.nombre)],
            alCambiar: (v) => _pyme = v,
          ),
      ],
    );
  }
}
