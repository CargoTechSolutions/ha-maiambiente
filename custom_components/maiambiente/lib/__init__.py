"""
Biblioteca de leitura do calendário de recolha de resíduos da Maiambiente (Maia).

Sem login e sem OCR: a consulta pública resolve arruamento -> número de polícia
-> circuito -> PDF anual; o miolo do PDF é uma imagem com uma grelha regular, por
isso a data sai da geometria e o fluxo sai da cor.

Só depende da Pillow (e do requests, para ir buscar o PDF).
"""
from .const import FLUXOS, LABELS, PALETTE, VERSION
from .calendario import ler_calendario, assinatura, para_ics
from .consulta import (
    MaiambienteError,
    Cliente,
    procurar_arruamento,
    procurar_numeros,
    obter_circuitos,
    descarregar_pdf,
)

__all__ = [
    "VERSION", "FLUXOS", "LABELS", "PALETTE",
    "MaiambienteError", "Cliente",
    "procurar_arruamento", "procurar_numeros", "obter_circuitos",
    "descarregar_pdf", "ler_calendario", "assinatura", "para_ics",
]
