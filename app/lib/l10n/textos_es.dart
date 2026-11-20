// ignore: unused_import
import 'package:intl/intl.dart' as intl;

import 'textos.dart';

// ignore_for_file: type=lint

/// The translations for Spanish Castilian (`es`).
class TextosEs extends Textos {
  TextosEs([String locale = 'es']) : super(locale);

  @override
  String get nombreApp => 'Mantenimiento predictivo';

  @override
  String pantallaEnConstruccion(int sprint) {
    return 'Esta pantalla se construye en el Sprint $sprint.';
  }

  @override
  String get tituloInicioSesion => 'Inicio de sesión';

  @override
  String get tituloMaquinas => 'Máquinas';

  @override
  String get tituloParos => 'Paros';

  @override
  String get tituloAlerta => 'Alerta';

  @override
  String get tituloBorradores => 'Borradores';

  @override
  String get tituloTablero => 'Tablero';

  @override
  String get tituloNotificaciones => 'Notificaciones';

  @override
  String get abrirMenu => 'Abrir menú';

  @override
  String notificacionesConConteo(int n) {
    return 'Notificaciones, $n sin leer';
  }

  @override
  String get volver => 'Volver';

  @override
  String pendientesDeEnviar(int n) {
    return 'Pendientes de enviar ($n)';
  }

  @override
  String get ayuda => 'Ayuda';

  @override
  String get apariencia => 'Apariencia';

  @override
  String get acercaDe => 'Acerca de';

  @override
  String get cerrarSesion => 'Cerrar sesión';

  @override
  String get rolR01 => 'Administrador';

  @override
  String get rolR02 => 'Jefe de mantenimiento';

  @override
  String get rolR03 => 'Compras';

  @override
  String get rolR04 => 'Técnico';

  @override
  String get rolR05 => 'Operador de plataforma';

  @override
  String get estadoCargando => 'Cargando';

  @override
  String get estadoVacioAccion => 'Actualizar';

  @override
  String get estadoErrorTitulo => 'No pudimos cargar la información.';

  @override
  String get estadoErrorCuerpo =>
      'Algo falló al hablar con el servidor. Inténtalo de nuevo.';

  @override
  String get reintentar => 'Reintentar';

  @override
  String get bannerSinConexion =>
      'Sin conexión. Ves los datos guardados; pueden estar desactualizados.';

  @override
  String get bannerSinConexionParos =>
      'Sin conexión. Tu paro se guardó en este teléfono y se enviará al reconectar.';

  @override
  String get sesionVencidaTitulo => 'Tu sesión venció';

  @override
  String get sesionVencidaCuerpo =>
      'Por seguridad, escribe de nuevo tu contraseña. Lo que estabas haciendo sigue abierto.';

  @override
  String get contrasena => 'Contraseña';

  @override
  String get continuar => 'Continuar';

  @override
  String enviandoParos(int actual, int total) {
    return 'Enviando $actual de $total';
  }

  @override
  String get estadoPendienteDeEnviar => 'Pendiente de envío';

  @override
  String get estadoSincronizado => 'Sincronizado';

  @override
  String get estadoErrorDeEnvio => 'Error de envío';

  @override
  String get riesgoBajo => 'Bajo';

  @override
  String get riesgoMedio => 'Medio';

  @override
  String get riesgoAlto => 'Alto';

  @override
  String get riesgoBajoSemantica => 'Riesgo bajo';

  @override
  String get riesgoMedioSemantica => 'Riesgo medio';

  @override
  String get riesgoAltoSemantica => 'Riesgo alto';

  @override
  String get estadoAbierto => 'Abierto';

  @override
  String get estadoCerrado => 'Cerrado';

  @override
  String get estadoEnProceso => 'En proceso';

  @override
  String get estadoCompleto => 'Completo';

  @override
  String get estadoIncompleto => 'Incompleto';

  @override
  String get estadoSinEvidencia => 'Sin evidencia suficiente';

  @override
  String get estadoBorrador => 'Borrador';

  @override
  String get estadoAprobado => 'Aprobado';

  @override
  String get estadoRechazado => 'Rechazado';

  @override
  String get mostrarContrasena => 'Mostrar contraseña';

  @override
  String get ocultarContrasena => 'Ocultar contraseña';

  @override
  String enProgreso(String accion) {
    return '$accion, en curso';
  }

  @override
  String get sinDatosGuardados => 'No hay datos guardados en este teléfono.';

  @override
  String get cancelar => 'Cancelar';

  @override
  String get maquina => 'Máquina';

  @override
  String get buscarMaquina => 'Buscar máquina';

  @override
  String get ningunaMaquina => 'Ninguna máquina coincide con la búsqueda.';

  @override
  String get ultimaUsada => 'Última usada';

  @override
  String get elegirMaquina => 'Elige una máquina';

  @override
  String puntajeContraUmbral(String puntaje, String umbral) {
    return '$puntaje / umbral $umbral';
  }

  @override
  String puntajeSemantica(String puntaje, String umbral) {
    return 'Puntaje $puntaje, umbral $umbral';
  }

  @override
  String verDetalle(String elemento) {
    return 'Ver detalle de $elemento';
  }

  @override
  String ocultarDetalle(String elemento) {
    return 'Ocultar detalle de $elemento';
  }

  @override
  String get correoElectronico => 'Correo electrónico';

  @override
  String get iniciarSesion => 'Iniciar sesión';

  @override
  String get problemasParaEntrar =>
      '¿Problemas para entrar? Contacta a tu administrador.';

  @override
  String get correoInvalido =>
      'Escribe un correo válido, como nombre@empresa.com';

  @override
  String get contrasenaVacia => 'Escribe tu contraseña.';

  @override
  String get credencialesIncorrectas => 'Correo o contraseña incorrectos.';

  @override
  String cuentaBloqueadaHasta(String hora) {
    return 'Tu cuenta está bloqueada por un tiempo. Intenta de nuevo a las $hora.';
  }

  @override
  String get cuentaBloqueada =>
      'Tu cuenta está bloqueada por un tiempo. Inténtalo más tarde.';

  @override
  String get accesoSinConexion =>
      'No hay conexión. Revisa tu red e inténtalo de nuevo.';

  @override
  String get accesoFallido => 'No pudimos iniciar sesión. Inténtalo de nuevo.';

  @override
  String get actualizadoHace => 'Actualizado hace unos minutos';

  @override
  String get filtroTodos => 'Todos';

  @override
  String get filtroAlto => 'Alto';

  @override
  String get filtroMedio => 'Medio';

  @override
  String get filtroBajo => 'Bajo';

  @override
  String get maquinasVacio =>
      'Aún no hay máquinas registradas. Pide a tu administrador que las agregue.';

  @override
  String get sinAlertaActiva => 'Sin alerta activa';

  @override
  String get ultimosParos => 'Últimos paros';

  @override
  String get parosVacio => 'Sin paros registrados';

  @override
  String get paroNoPlanificado => 'No planificado';

  @override
  String get paroPlanificado => 'Planificado';

  @override
  String duracionHoras(String horas) {
    return '$horas h';
  }

  @override
  String get causa => 'Causa';

  @override
  String get inicio => 'Inicio';

  @override
  String get fin => 'Fin';

  @override
  String get duracion => 'Duración';

  @override
  String get alertaVacio => 'Esta alerta ya no está disponible.';

  @override
  String alertaCodigo(String codigo) {
    return 'Alerta $codigo';
  }

  @override
  String get diagnostico => 'Diagnóstico';

  @override
  String get evidenciaUsada => 'Evidencia usada';

  @override
  String get diagnosticoIA => 'Diagnóstico generado por un asistente de IA';

  @override
  String get repuestoSugerido => 'Repuesto sugerido';

  @override
  String get repuestoDeCatalogo => 'Repuesto del catálogo';

  @override
  String get monto => 'Monto';

  @override
  String get cantidad => 'Cantidad';

  @override
  String get verBorradorDeOrden => 'Ver borrador de orden';

  @override
  String get noHayBorrador => 'No hay borrador de orden para esta alerta.';

  @override
  String get limiteSuperado =>
      'El monto supera el límite de tu empresa. Gestiona la compra manualmente.';

  @override
  String get alertaEnProceso =>
      'Analizando la alerta… puede tardar hasta un minuto';

  @override
  String get alertaSinEvidencia =>
      'No hay datos suficientes para explicar esta alerta';

  @override
  String get alertaIncompleta => 'El diagnóstico quedó incompleto.';

  @override
  String get borradoresVacio => 'No hay borradores pendientes';

  @override
  String get filtroPendientes => 'Pendientes';

  @override
  String get filtroAprobados => 'Aprobados';

  @override
  String get filtroRechazados => 'Rechazados';

  @override
  String get propuestoIA =>
      'Propuesto por el asistente de IA · Aún no se ha comprado nada';

  @override
  String get borradorVacio => 'Este borrador ya no está disponible.';

  @override
  String get aprobar => 'Aprobar';

  @override
  String get rechazar => 'Rechazar';

  @override
  String get editar => 'Editar';

  @override
  String get confirmar => 'Confirmar';

  @override
  String get consecuenciaAprobar =>
      'Esta acción quedará registrada con tu nombre.';

  @override
  String get consecuenciaRechazar => 'Puedes dejar un motivo opcional.';

  @override
  String get motivoRechazo => 'Motivo (opcional)';

  @override
  String get borradorAprobado => 'Borrador aprobado';

  @override
  String get borradorRechazado => 'Borrador rechazado';

  @override
  String get sinConexionDecision =>
      'Necesitas conexión para aprobar o rechazar.';

  @override
  String get tableroVacio => 'Sin datos suficientes para este mes';

  @override
  String get horasParoNoPlanificado => 'Horas de paro no planificado';

  @override
  String get precisionAlertas => 'Precisión de alertas';

  @override
  String get mtbf => 'MTBF';

  @override
  String get mttr => 'MTTR';

  @override
  String get disponibilidad => 'Disponibilidad';

  @override
  String get diasAlertaRepuesto => 'Días entre alerta y repuesto';

  @override
  String get aprobadosSinEdicion => 'Borradores aprobados sin edición';

  @override
  String comparacionAnterior(String valor) {
    return 'Mes anterior: $valor';
  }

  @override
  String get tendenciaMensual => 'Tendencia mensual de horas de paro';

  @override
  String get todasLasMaquinas => 'Todas';

  @override
  String get mesActual => 'Este mes';

  @override
  String get mesAnterior => 'Mes anterior';

  @override
  String get horasUnidad => 'h';

  @override
  String get porcentajeUnidad => '%';

  @override
  String get diasUnidad => 'días';

  @override
  String get informacion => 'Más información';

  @override
  String get sinComparacion => 'Sin comparación';

  @override
  String get verAlerta => 'Ver alerta';

  @override
  String get noSePudoCargar => 'No pudimos cargar la información.';

  @override
  String get motivoOpcional => 'Motivo';

  @override
  String alertaDe(String maquina) {
    return 'Alerta de $maquina';
  }

  @override
  String borradorDe(String maquina) {
    return 'Borrador de $maquina';
  }
}

/// The translations for Spanish Castilian, as used in Mexico (`es_MX`).
class TextosEsMx extends TextosEs {
  TextosEsMx() : super('es_MX');
}
