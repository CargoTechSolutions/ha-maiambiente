"""Reader for Maiambiente's waste collection calendar (Maia, Portugal).

No login and no OCR: the public lookup resolves street -> house number ->
collection circuit -> yearly PDF, and the body of that PDF is read
geometrically - the month block, weekday row and week column give the date,
the fill colour gives the waste stream.

Depends on Pillow only (plus requests, to fetch the PDF).
"""

from .calendario import assinatura, ler_calendario, para_ics
from .const import FLUXOS, LABELS, PALETTE, VERSION
from .consulta import (
    Cliente,
    MaiambienteError,
    descarregar_pdf,
    obter_circuitos,
    procurar_arruamento,
    procurar_numeros,
)

__all__ = [
    "FLUXOS",
    "LABELS",
    "PALETTE",
    "VERSION",
    "Cliente",
    "MaiambienteError",
    "assinatura",
    "descarregar_pdf",
    "ler_calendario",
    "obter_circuitos",
    "para_ics",
    "procurar_arruamento",
    "procurar_numeros",
]
