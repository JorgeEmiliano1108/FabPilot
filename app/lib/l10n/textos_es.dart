// ignore: unused_import
import 'package:intl/intl.dart' as intl;

import 'textos.dart';

// ignore_for_file: type=lint

/// The translations for Spanish Castilian (`es`).
class TextosEs extends Textos {
  TextosEs([String locale = 'es']) : super(locale);

  @override
  String get nombreApp => 'FabPilot';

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
  String get problemasParaEntrar => '¿Problemas para entrar? Ver diagnóstico';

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
  String get servidorDespertando =>
      'El servidor está despertando. Espera un momento e inténtalo de nuevo.';

  @override
  String get servidorNoVerificado =>
      'No pudimos verificar el servidor. Revisa la fecha y hora de tu teléfono.';

  @override
  String get appSinConfigurar =>
      'La app no está configurada para este servidor. Contacta a tu administrador.';

  @override
  String get accesoFallido => 'No pudimos iniciar sesión. Inténtalo de nuevo.';

  @override
  String get servidorNoDisponible =>
      'El servidor no está disponible en este momento. Inténtalo de nuevo en un minuto.';

  @override
  String get respuestaInesperada =>
      'El servidor respondió algo inesperado. Inténtalo de nuevo o actualiza la app.';

  @override
  String get sesionNoGuardada =>
      'No pudimos guardar tu sesión en este teléfono. Inténtalo de nuevo.';

  @override
  String get diagnosticoDeAcceso => 'Diagnóstico de acceso';

  @override
  String get diagnosticoApp => 'App';

  @override
  String get diagnosticoServidor => 'Servidor';

  @override
  String get diagnosticoTelefono => 'Teléfono';

  @override
  String get diagnosticoUltimoError => 'Último error';

  @override
  String get diagnosticoConexion => 'Conexión';

  @override
  String get diagnosticoProbar => 'Probar conexión';

  @override
  String get diagnosticoCopiar => 'Copiar detalles';

  @override
  String get diagnosticoCopiado => 'Detalles copiados.';

  @override
  String get diagnosticoSinError => 'Sin errores registrados.';

  @override
  String get diagnosticoSinProbar => 'Sin probar.';

  @override
  String get diagnosticoProbando => 'Probando…';

  @override
  String diagnosticoConexionOk(String ms) {
    return 'El servidor respondió en $ms ms.';
  }

  @override
  String get diagnosticoSinConfigurar => 'Sin configurar';

  @override
  String get diagnosticoAyuda =>
      'Si esto no te ayuda, contacta a tu administrador.';

  @override
  String get cerrar => 'Cerrar';

  @override
  String get tituloComponentes => 'Componentes';

  @override
  String get tituloBitacora => 'Bitácora técnica';

  @override
  String get tituloHistorial => 'Historial de la máquina';

  @override
  String get tituloInforme => 'Informe técnico';

  @override
  String get tituloComponenteCompacto => 'Componente';

  @override
  String get tituloBitacoraCompacto => 'Bitácora';

  @override
  String get tituloHistorialCompacto => 'Historial';

  @override
  String get tituloInformeCompacto => 'Informe';

  @override
  String get sinMaquinas => 'No hay máquinas registradas en tu PYME.';

  @override
  String get sinAlertas => 'No hay alertas para mostrar.';

  @override
  String get sinBorradores => 'No hay borradores pendientes.';

  @override
  String get sinParos => 'No hay paros registrados para esta máquina.';

  @override
  String get sinComponentes => 'No hay componentes en el catálogo de tu PYME.';

  @override
  String get sinBitacora => 'Sin entradas registradas.';

  @override
  String get aprobar => 'Aprobar';

  @override
  String get rechazar => 'Rechazar';

  @override
  String get descargarInforme => 'Descargar informe';

  @override
  String get registrarParo => 'Registrar paro de línea';

  @override
  String get cerrarParo => 'Cerrar paro';

  @override
  String get crearComponente => 'Nuevo componente';

  @override
  String get desactivarComponente => 'Desactivar';

  @override
  String get escribirBitacora => 'Escribir en bitácora';

  @override
  String get guardado => 'Guardado.';

  @override
  String get marca => 'Marca';

  @override
  String get modelo => 'Modelo';

  @override
  String get nivelRiesgo => 'Nivel de riesgo';

  @override
  String get sinEvidenciaDetalle =>
      'El Asistente de IA no encontró suficiente evidencia para explicar esta alerta.';

  @override
  String get evidenciaVacia => 'Sin evidencia citada.';

  @override
  String get causa => 'Causa';

  @override
  String get tipo => 'Tipo';

  @override
  String get planificado => 'Planificado';

  @override
  String get noPlanificado => 'No planificado';

  @override
  String get nombreComponente => 'Nombre del componente';

  @override
  String get fuente => 'Fuente';

  @override
  String get accion => 'Acción';

  @override
  String get sinInforme => 'Elige una máquina y descarga el informe técnico.';

  @override
  String get tituloPanel => 'Panel operativo';

  @override
  String get evidenciaCitada => 'Evidencia citada';

  @override
  String get evidenciaCitadaDetalle =>
      'Identificador citado por el Asistente de IA.';

  @override
  String get sinNotificaciones => 'No tienes notificaciones.';

  @override
  String get marcarLeida => 'Marcar como leída';

  @override
  String get notificacionLeida => 'Leída';

  @override
  String get registrarMaquina => 'Registrar máquina';

  @override
  String get nombre => 'Nombre';

  @override
  String get numeroSerie => 'Número de serie';

  @override
  String get fechaCompra => 'Fecha de compra';

  @override
  String get umbral => 'Umbral';

  @override
  String get notaTecnica => 'Nota técnica';

  @override
  String get guardarNota => 'Guardar nota';

  @override
  String maximoCaracteres(int n) {
    return 'Máximo $n caracteres';
  }

  @override
  String campoRequerido(String campo) {
    return 'Escribe $campo.';
  }

  @override
  String get fechaInvalida => 'Escribe la fecha como AAAA-MM-DD.';

  @override
  String get umbralInvalido => 'El umbral debe estar entre 0 y 1.';

  @override
  String get errorGuardar => 'No pudimos guardar. Inténtalo de nuevo.';

  @override
  String get cerrarParoTitulo => 'Cerrar paro';

  @override
  String get horaFin => 'Hora de fin';

  @override
  String get finPosteriorInicio =>
      'La hora de fin debe ser posterior a la de inicio.';

  @override
  String get cerrarParoConsecuencia =>
      'El paro quedará cerrado y la acción se registrará en la bitácora.';

  @override
  String get paroYaCerrado => 'Este paro ya está cerrado.';

  @override
  String get errorCerrarParo =>
      'No pudimos cerrar el paro. Inténtalo de nuevo.';

  @override
  String get confirmarAprobacionTitulo => 'Confirmar aprobación';

  @override
  String get confirmarRechazoTitulo => 'Confirmar rechazo';

  @override
  String get confirmarAprobar => 'Aprobar orden';

  @override
  String get confirmarRechazar => 'Rechazar borrador';

  @override
  String get confirmarAprobacionConsecuencia =>
      'La orden quedará aprobada con tu nombre. Esta acción no se puede deshacer.';

  @override
  String get confirmarRechazoConsecuencia =>
      'El borrador quedará rechazado y la decisión se registrará en la bitácora.';

  @override
  String get motivoRechazo => 'Motivo del rechazo (opcional)';

  @override
  String get sinDato => 'Sin dato';

  @override
  String get riesgoSinDatoSemantica => 'Nivel de riesgo sin dato';

  @override
  String get enProceso => 'En proceso';

  @override
  String get diagnosticoPendiente => 'El diagnóstico aún no está listo.';

  @override
  String get diagnosticoEtapaLeyendo => 'Leyendo datos y paros…';

  @override
  String get diagnosticoEtapaRedactando => 'Redactando la causa probable…';

  @override
  String get diagnosticoEtapaGuardando => 'Guardando el diagnóstico…';

  @override
  String get manualesParaRevisar => 'Manuales para revisar';

  @override
  String get verManual => 'Ver manual';

  @override
  String get sinManualesParaRevisar =>
      'No hay manuales pendientes de revisión.';

  @override
  String get ingestaTitulo => 'Buscar manual en la web';

  @override
  String get ingestaAyuda =>
      'Solo fuentes permitidas. Revisa el contenido antes de aprobarlo.';

  @override
  String get ingestaUrl => 'URL del manual';

  @override
  String get ingestaMarca => 'Marca';

  @override
  String get ingestaModelo => 'Modelo';

  @override
  String get ingestaBoton => 'Solicitar manual';

  @override
  String get ingestaSolicitada =>
      'La fuente quedó en cola. Revisa el resultado en esta bandeja.';

  @override
  String get ingestasParaRevisar => 'Fuentes solicitadas';

  @override
  String get verIngesta => 'Ver contenido extraído';

  @override
  String get verTareas => 'Ver tareas detectadas';

  @override
  String get consultarBorrador => 'Consultar borrador';

  @override
  String get guardarTareas => 'Guardar revisión';

  @override
  String get preguntaBorrador => 'Pregunta sobre el borrador';

  @override
  String get consultar => 'Consultar';

  @override
  String get respuestaNoAprobada =>
      'Contenido no aprobado. No se puede citar como Manual.';

  @override
  String get sinRespuestaBorrador =>
      'No encontré esa información en el borrador.';

  @override
  String get verPlan => 'Ver plan de mantenimiento';

  @override
  String get planDeMantenimiento => 'Plan de mantenimiento';

  @override
  String get fechaCompraApp => 'Fecha de compra';

  @override
  String get nivelDeRiesgo => 'Nivel de riesgo';

  @override
  String get estadoAlDia => 'Al día';

  @override
  String get estadoProximo => 'Próximo';

  @override
  String get estadoVencido => 'Vencido';

  @override
  String get estadoSinFecha => 'Sin fecha de compra';

  @override
  String get estadoSinConocimiento => 'Sin conocimiento aprobado';

  @override
  String get estadoSinHorometro => 'Sin contador de horas';

  @override
  String get fuenteCita => 'Fuente';

  @override
  String get preguntarAlAsistente => 'Preguntar al Asistente';

  @override
  String get chatTitulo => 'Conversación con el Asistente';

  @override
  String get chatTu => 'Tú';

  @override
  String get chatAsistente => 'Asistente de IA';

  @override
  String get chatEnProceso => 'En proceso';

  @override
  String get chatSinEvidencia => 'Sin evidencia suficiente';

  @override
  String get chatEnviar => 'Enviar pregunta';

  @override
  String get chatPregunta => 'Escribe tu pregunta';

  @override
  String get chatAviso =>
      'El Asistente solo explica: no aprueba, no crea Borradores ni paga.';

  @override
  String get chatCerrar => 'Cerrar conversación';

  @override
  String get feedbackUtilidad => '¿Te sirvió el diagnóstico?';

  @override
  String get feedbackSi => 'Sí';

  @override
  String get feedbackNo => 'No';

  @override
  String get feedbackRepuesto => '¿Era correcto el repuesto?';

  @override
  String get feedbackGracias => 'Gracias. Tu opinión quedó registrada.';

  @override
  String get pagarPrueba => 'Pagar en modo de prueba';

  @override
  String get modoPruebaAviso => 'Modo de prueba: no se hará ningún cargo.';

  @override
  String get confirmarPagoTitulo => 'Confirmar pago de prueba';

  @override
  String get abrirCheckout => 'Abrir checkout';

  @override
  String get pagoPreparado => 'La página de pago de prueba está lista.';

  @override
  String get tituloAdministrar => 'Administrar';

  @override
  String get editar => 'Editar';

  @override
  String get tituloRepuestos => 'Repuestos';

  @override
  String get estadoComponentes => 'Estado de los componentes';

  @override
  String get bitacoraPlataforma => 'Bitácora de la plataforma';

  @override
  String get altas => 'Altas';

  @override
  String get nuevaPyme => 'Nueva PYME';

  @override
  String get nuevoUsuario => 'Nuevo usuario';

  @override
  String get nuevaMaquina => 'Nueva máquina';

  @override
  String get interfazTecnico => 'Interfaz técnico';

  @override
  String get volverAlPanel => 'Volver al panel';

  @override
  String get datosDeEjemplo => 'Vista de ejemplo. No son datos reales.';

  @override
  String get operativo => 'Operativo';

  @override
  String get degradado => 'Degradado';

  @override
  String get caido => 'Caído';

  @override
  String get estadoComponentesCompacto => 'Componentes';

  @override
  String get eventos => 'Eventos';

  @override
  String get comprobar => 'Comprobar';

  @override
  String get sinEventos => 'Sin eventos recientes';

  @override
  String get estadoSinDatos => 'Sin datos recientes';

  @override
  String get trazasAsistente => 'Trazas del Asistente';

  @override
  String get sinTrazas => 'Sin ejecuciones registradas';

  @override
  String get ejecuciones => 'Ejecuciones';

  @override
  String get fichaDelModelo => 'Ficha del modelo';

  @override
  String get usoPrevisto => 'Uso previsto';

  @override
  String get mantenimientoRecomendado => 'Mantenimiento recomendado';

  @override
  String get sinFichaAprobada =>
      'Aún no hay una ficha aprobada para esta máquina.';

  @override
  String get tarea => 'Tarea';

  @override
  String get cadaCuanto => 'Cada cuánto';

  @override
  String get proxima => 'Próxima';

  @override
  String get verComo => 'Cómo';

  @override
  String get conocimientoAprobado =>
      'Revisado por el Administrador · Fuente citada';

  @override
  String get tableroHorasParo => 'Horas de paro no planificado';

  @override
  String get tableroDisponibilidad => 'Disponibilidad';

  @override
  String get tableroMtbf => 'MTBF';

  @override
  String get tableroMttr => 'MTTR';

  @override
  String get tableroPrecision => 'Precisión de alertas';

  @override
  String get tableroSinDatos => 'Sin datos para este mes';

  @override
  String get tableroError => 'No se pudo cargar el tablero. Reintenta.';
}

/// The translations for Spanish Castilian, as used in Mexico (`es_MX`).
class TextosEsMx extends TextosEs {
  TextosEsMx() : super('es_MX');

  @override
  String get sinBitacora => 'Sin entradas registradas.';

  @override
  String get guardado => 'Guardado.';

  @override
  String get tituloPanel => 'Panel operativo';

  @override
  String get tituloAdministrar => 'Administrar';

  @override
  String get editar => 'Editar';

  @override
  String get tituloRepuestos => 'Repuestos';

  @override
  String get estadoComponentes => 'Estado de los componentes';

  @override
  String get bitacoraPlataforma => 'Bitácora de la plataforma';

  @override
  String get altas => 'Altas';

  @override
  String get nuevaPyme => 'Nueva PYME';

  @override
  String get nuevoUsuario => 'Nuevo usuario';

  @override
  String get nuevaMaquina => 'Nueva máquina';

  @override
  String get interfazTecnico => 'Interfaz técnico';

  @override
  String get volverAlPanel => 'Volver al panel';

  @override
  String get datosDeEjemplo => 'Vista de ejemplo. No son datos reales.';

  @override
  String get operativo => 'Operativo';

  @override
  String get degradado => 'Degradado';

  @override
  String get caido => 'Caído';

  @override
  String get estadoComponentesCompacto => 'Componentes';

  @override
  String get eventos => 'Eventos';

  @override
  String get comprobar => 'Comprobar';

  @override
  String get sinEventos => 'Sin eventos recientes';

  @override
  String get estadoSinDatos => 'Sin datos recientes';

  @override
  String get trazasAsistente => 'Trazas del Asistente';

  @override
  String get sinTrazas => 'Sin ejecuciones registradas';

  @override
  String get ejecuciones => 'Ejecuciones';
}
