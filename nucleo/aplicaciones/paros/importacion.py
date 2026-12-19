"""Validación PURA del CSV del historial de paros (RF-18, ADR 0020, PL-31). Sin Django, sin base de datos y sin red: recibe los bytes del archivo y
los nombres de las máquinas de ESA PYME, y devuelve las filas válidas y los errores. El archivo es una entrada no confiable (A05:2025, LLM01):
trae un esquema cerrado, nunca la PYME, y nada de lo que diga cambia lo que se valida. Escribir en la base (vista previa, confirmación,
transacción y bitácora) es PL-32."""
from typing import Any
import csv
import hashlib
import io
from dataclasses import dataclass, field
from datetime import datetime, timezone
from uuid import UUID, uuid5, NAMESPACE_URL

COLUMNAS = ("maquina", "tipo", "causa", "inicio", "fin")
TIPOS = frozenset({"planificado", "no_planificado"})
LARGO_DE_CAUSA = 200                 # igual que `Paro.causa`
LIMITE_BYTES = 1_048_576             # [meta propuesta] 1 MiB: un historial de miles de paros cabe de sobra
LIMITE_FILAS = 5_000                 # [meta propuesta] filas de datos por carga, sin contar líneas en blanco
INICIO_DE_FORMULA = ("=", "+", "-", "@", "\t", "\r")


@dataclass(frozen=True)
class FilaValida:
    numero: int                      # número de línea del archivo (la cabecera es la 1)
    maquina: str
    tipo: str
    causa: str
    inicio: datetime                 # siempre en UTC
    fin: datetime | None             # None = paro abierto (RF-05)

    @property
    def clave(self) -> str:
        """Identidad del paro: máquina, tipo e instante de inicio. La causa y el fin pueden corregirse sin crear otro paro."""
        return f"{self.maquina}|{self.tipo}|{self.inicio.isoformat()}"

    def uuid_de(self, pyme_id: int) -> UUID:
        """UUID estable por PYME y paro: reimportar el mismo archivo da los mismos UUID, así `Paro.uuid_cliente` (único) evita duplicados.
        Incluye la PYME para que dos empresas con una máquina del mismo nombre no choquen."""
        resumen = hashlib.sha256(f"{pyme_id}|{self.clave}".encode()).hexdigest()
        return uuid5(NAMESPACE_URL, f"fabpilot:importacion-de-paros:{resumen}")


@dataclass(frozen=True)
class ErrorDeFila:
    numero: int                      # 0 = el archivo entero; 1 = la cabecera; 2 en adelante = filas de datos
    columna: str | None
    motivo: str


@dataclass
class Resultado:
    validas: list[FilaValida] = field(default_factory=list)
    errores: list[ErrorDeFila] = field(default_factory=list)


def neutralizar_formula(texto: str) -> str:
    """Al EXPORTAR un texto a una hoja de cálculo, un valor que empieza con = + - @ (o tabulación o retorno) podría ejecutarse como fórmula:
    se le antepone una comilla simple. Al importar, la causa se guarda tal cual (es texto) y nunca se interpreta."""
    return "'" + texto if texto.startswith(INICIO_DE_FORMULA) else texto


def _archivo(motivo: str) -> Resultado:
    return Resultado(errores=[ErrorDeFila(0, None, motivo)])


def _fecha(valor: str, columna: str, numero: int, errores: list[ErrorDeFila]) -> datetime | None:
    try:
        d = datetime.fromisoformat(valor)
    except ValueError:
        errores.append(ErrorDeFila(numero, columna, "Fecha y hora no válidas: usa el formato 2026-10-25T08:00:00-06:00."))
        return None
    if d.tzinfo is None or d.utcoffset() is None:
        errores.append(ErrorDeFila(numero, columna, "Falta la zona horaria (por ejemplo -06:00 o Z)."))
        return None
    return d.astimezone(timezone.utc)


def validar(contenido: bytes, maquinas: frozenset[str], *, ahora: datetime | None = None) -> Resultado:
    """`maquinas` son los nombres de las máquinas de la PYME de quien importa, y solo esas: un nombre ajeno es «desconocido» sin revelar nada."""
    ahora = ahora or datetime.now(timezone.utc)
    if len(contenido) > LIMITE_BYTES:
        return _archivo("El archivo supera el tamaño máximo permitido.")
    if b"\x00" in contenido:
        return _archivo("El archivo contiene bytes nulos y no es un CSV de texto.")
    try:
        texto = contenido.decode("utf-8-sig")
    except UnicodeDecodeError:
        return _archivo("El archivo no está en UTF-8.")
    if not texto.strip():
        return _archivo("El archivo está vacío.")
    lector = csv.reader(io.StringIO(texto, newline=""), strict=True)
    try:
        cabecera = [c.strip() for c in next(lector)]
        resultado = Resultado()
        indice: dict[Any, Any] = {}
        for c in cabecera:
            if c not in COLUMNAS or c in indice:
                return Resultado(errores=[ErrorDeFila(1, c, "Columna no permitida o repetida: el archivo solo puede traer " + ", ".join(COLUMNAS) + ".")])
            indice[c] = len(indice)
        faltan = [c for c in COLUMNAS if c not in indice]
        if faltan:
            return Resultado(errores=[ErrorDeFila(1, faltan[0], "Falta la columna «" + faltan[0] + "».")])
        vistas: dict[str, int] = {}
        con_datos = 0
        for fila in lector:
            numero = lector.line_num
            if not fila:
                continue                                  # línea en blanco
            con_datos += 1
            if con_datos > LIMITE_FILAS:
                return _archivo("El archivo tiene demasiadas filas.")
            if len(fila) != len(COLUMNAS):
                resultado.errores.append(ErrorDeFila(numero, None, f"La fila tiene {len(fila)} columnas y debe tener {len(COLUMNAS)}."))
                continue
            valores = {c: fila[i].strip() for c, i in indice.items()}
            errores: list[ErrorDeFila] = []
            if valores["maquina"] not in maquinas:
                errores.append(ErrorDeFila(numero, "maquina", "La máquina no existe en tu empresa (se compara el nombre exacto)."))
            if valores["tipo"] not in TIPOS:
                errores.append(ErrorDeFila(numero, "tipo", "El tipo debe ser planificado o no_planificado."))
            causa = valores["causa"]
            if not causa:
                errores.append(ErrorDeFila(numero, "causa", "La causa es obligatoria."))
            elif len(causa) > LARGO_DE_CAUSA:
                errores.append(ErrorDeFila(numero, "causa", f"La causa pasa de {LARGO_DE_CAUSA} caracteres."))
            elif any(ord(ch) < 32 for ch in causa):
                errores.append(ErrorDeFila(numero, "causa", "La causa tiene caracteres de control."))
            inicio = fin = None
            if not valores["inicio"]:
                errores.append(ErrorDeFila(numero, "inicio", "El inicio es obligatorio."))
            else:
                inicio = _fecha(valores["inicio"], "inicio", numero, errores)
                if inicio is not None and inicio > ahora:
                    errores.append(ErrorDeFila(numero, "inicio", "El inicio está en el futuro."))
            if valores["fin"]:
                fin = _fecha(valores["fin"], "fin", numero, errores)
                if fin is not None and inicio is not None and fin <= inicio:
                    errores.append(ErrorDeFila(numero, "fin", "El fin debe ser posterior al inicio."))
                elif fin is not None and fin > ahora:
                    errores.append(ErrorDeFila(numero, "fin", "El fin está en el futuro."))
            if errores:
                resultado.errores.extend(errores)
                continue
            assert inicio is not None  # sin `errores`, el inicio ya se validó como obligatorio
            valida = FilaValida(numero, valores["maquina"], valores["tipo"], causa, inicio, fin)
            if valida.clave in vistas:
                resultado.errores.append(ErrorDeFila(numero, None, f"Paro repetido: es el mismo de la fila {vistas[valida.clave]}."))
                continue
            vistas[valida.clave] = numero
            resultado.validas.append(valida)
        return resultado
    except csv.Error as e:
        return _archivo(f"El archivo no es un CSV válido: {e}.")
