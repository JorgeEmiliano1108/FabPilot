"""F3 · Importa un Manual local ya convertido a Markdown. Sin scraping en vivo (ADR 0045).

Solo fuentes permitidas y con `robots: permitido` en el frontmatter; sanitiza antes de
guardar y NUNCA aprueba: R-01 decide después. El comando es la rebanada de infra del spike;
no sustituye la revisión legal de la fuente.
"""
import hashlib
import re
from pathlib import Path
from urllib.parse import urlparse

from django.core.management.base import BaseCommand, CommandError

from aplicaciones.bitacora.models import Entrada
from aplicaciones.conocimiento import repositorio
from aplicaciones.pymes.models import Pyme
from nucleo_comun.entorno import leer

FRONTMATTER = re.compile(r"\A---\s*\n(.*?)\n---\s*\n", re.DOTALL)
INSTRUCCION = re.compile(r"(?im)^.*(ignore previous|ignora todo lo anterior).*$")


def sanear(markdown: str) -> str:
    limpio = re.sub(r"(?is)<script.*?</script>", "", markdown)
    limpio = re.sub(r"(?i)\bon[a-z]+\s*=\s*\"[^\"]*\"", "", limpio)
    limpio = re.sub(r"(?i)\[[^\]]*\]\(javascript:[^)]*\)", "", limpio)
    return "\n".join(linea for linea in INSTRUCCION.sub("", limpio).splitlines() if linea.strip())


class Command(BaseCommand):
    help = "Importa un Manual Markdown local como documento pendiente de aprobación."

    def add_arguments(self, parser):
        parser.add_argument("--archivo", required=True)
        parser.add_argument("--pyme-id", type=int, required=True)
        parser.add_argument("--marca", required=True)
        parser.add_argument("--modelo", required=True)

    def handle(self, *args, **opciones):
        pyme = Pyme.objects.filter(pk=opciones["pyme_id"]).first()
        if pyme is None:
            raise CommandError("La PYME no existe.")

        texto = Path(opciones["archivo"]).read_text(encoding="utf-8")
        coincidencia = FRONTMATTER.match(texto)
        if coincidencia is None:
            raise CommandError("Falta el frontmatter YAML del Manual.")
        cabecera = dict(re.findall(r"^(\w+):\s*(.+)$", coincidencia[1], re.MULTILINE))

        url = cabecera.get("url", "")
        permitidos = {h.strip() for h in leer("MANUALES_HOSTS_PERMITIDOS", "").split(",") if h.strip()}
        if urlparse(url).hostname not in permitidos:
            raise CommandError("El host del Manual no está en la allowlist.")
        if cabecera.get("robots", "").strip() != "permitido":
            raise CommandError("robots.txt no permite esa fuente.")

        markdown = sanear(texto[coincidencia.end():])
        if not markdown.strip():
            raise CommandError("El Manual quedó vacío después de sanearlo.")
        hash_contenido = cabecera.get("hash") or hashlib.sha256(markdown.encode()).hexdigest()[:32]

        documento_id = repositorio.crear_documento(
            pyme_id=pyme.pk, marca=opciones["marca"], modelo=opciones["modelo"],
            fuente=cabecera.get("fuente", "")[:120], url=url,
            hash_contenido=hash_contenido, markdown=markdown,
        )
        repositorio.indexar(
            pyme_id=pyme.pk, documento_id=documento_id,
            marca=opciones["marca"], modelo=opciones["modelo"], hash_contenido=hash_contenido, markdown=markdown,
        )
        Entrada.objects.create(pyme=pyme, actor_tipo=Entrada.ActorTipo.AGENTE,
                               accion="importar manual", referencia=f"manual:{documento_id}")
        self.stdout.write(f"id={documento_id} pendiente de aprobación por R-01")
