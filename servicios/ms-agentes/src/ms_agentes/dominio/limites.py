"""Topes fijados en código (RNF-07, Matriz §6.3). Los marcados [meta propuesta] o [Supuesto] son puntos de partida."""
from datetime import timedelta

MAX_PASOS = 10                              # RNF-07 [meta propuesta]
MAX_SEGUNDOS = 60                           # RNF-07 [meta propuesta]
MAX_TOKENS = 20_000                         # RNF-07: «un tope de tokens» sin cifra en las fuentes [Supuesto]
VENTANA_MAXIMA_LECTURAS = timedelta(days=30)   # T-01 [meta propuesta]
HISTORIAL_MAXIMO_PAROS = timedelta(days=365)   # T-03: 12 meses [meta propuesta]
MAX_CANTIDAD_BORRADOR = 999                 # [Supuesto] cota de cordura; el monto lo limita C-03 (T-05 revalida, LLM05)
