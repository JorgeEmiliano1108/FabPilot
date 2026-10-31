import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../datos/local/base_local.dart';
import '../../../datos/local/clave_de_cifrado.dart';
import '../dominio/puertos.dart';

/// null en web (sin persistencia) y en cualquier plataforma donde no haya base local.
final repositorioLocalProvider = FutureProvider<RepositorioLocalDeParos?>((ref) => abrirRepositorioLocal(ProveedorDeClaveSegura()));
