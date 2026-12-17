import 'dart:convert';
import 'dart:io';

import 'package:flutter/foundation.dart' show kReleaseMode;

/// CA local en base64 (PEM) para builds de desarrollo:
/// `--dart-define=CA_LOCAL_B64=$(base64 -w0 ca.crt)`.
const caLocalB64 = String.fromEnvironment('CA_LOCAL_B64');

/// Contexto TLS que confía además en la CA local del proxy de podman.
///
/// En release nunca se activa, aunque la variable llegue: la app publicada solo confía en las
/// roots del sistema. Vacío devuelve `null` (se usa el cliente normal).
SecurityContext? contextoConCaLocal({String b64 = caLocalB64, bool release = kReleaseMode}) {
  if (release || b64.isEmpty) return null;
  final String pem;
  try {
    pem = utf8.decode(base64.decode(b64));
  } on FormatException {
    throw StateError('CA_LOCAL_B64 no es base64 válido.');
  }
  return SecurityContext(withTrustedRoots: true)..setTrustedCertificatesBytes(utf8.encode(pem));
}
