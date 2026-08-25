import datetime

from waste_collection_schedule import Collection  # type: ignore[attr-defined]
from waste_collection_schedule.service.Maiambiente import (
    LABELS,
    Cliente,
    ler_calendario,
)

TITLE = "Maiambiente"
DESCRIPTION = "Recolha de resíduos no concelho da Maia (Maiambiente, E.M.)"
URL = "https://www.maiambiente.pt"
COUNTRY = "pt"

TEST_CASES = {
    "Rua Sol 20, Milheirós": {"rua": "Rua Sol (Milheirós)", "numero": "20"},
    "Rua Monte Cruzes 76, Milheirós": {"rua": "Rua Monte Cruzes (Milheirós)",
                                       "numero": "76, 1"},
}

ICON_MAP = {
    "vidro": "mdi:bottle-wine-outline",
    "embalagens": "mdi:recycle-variant",
    "papel": "mdi:newspaper-variant-outline",
    "alimentares": "mdi:food-apple-outline",
    "jardim": "mdi:leaf",
    "indiferenciados": "mdi:trash-can-outline",
    "sem_recolha": "mdi:calendar-remove-outline",
}

EXTRA_INFO = [{"title": "Maiambiente", "url": "https://www.maiambiente.pt",
               "country": "pt"}]

HOW_TO_GET_ARGUMENTS_DESCRIPTION = {
    "en": "Search your street at https://servicos.maiambiente.pt/cal2026/ and use "
          "the exact street name shown (for example `Rua Sol (Milheirós)`) plus the "
          "house number as listed. Note the site's search ignores Portuguese "
          "prepositions: search for `Monte Cruzes`, not `Monte das Cruzes`.",
    "pt": "Procure o arruamento em https://servicos.maiambiente.pt/cal2026/ e use o "
          "nome exato apresentado (por exemplo `Rua Sol (Milheirós)`) e o número de "
          "porta tal como está listado. A pesquisa ignora as preposições: procure "
          "`Monte Cruzes` e não `Monte das Cruzes`.",
}

PARAM_DESCRIPTIONS = {
    "pt": {"rua": "Nome exato do arruamento",
           "numero": "Número de polícia, como aparece na lista"},
    "en": {"rua": "Exact street name", "numero": "House number as listed"},
}


class Source:
    """
    Sem login e sem OCR.

    A consulta pública da Maiambiente resolve arruamento -> número -> circuito
    -> PDF anual. O miolo do PDF é uma imagem com uma grelha regular de
    círculos coloridos: a data sai da geometria (bloco = mês, linha = dia da
    semana, coluna = semana) e o fluxo sai da cor. Os números impressos nunca
    são lidos.

    O calendário é do CIRCUITO, não da morada, e vale um ano inteiro — por
    isso o resultado fica em cache e só se volta a ir buscar quando o
    calendário está a acabar (ou muda de ano).
    """

    def __init__(self, rua: str, numero: str):
        self._rua = rua
        self._numero = str(numero)
        self._cache: dict[int, dict] = {}

    # ------------------------------------------------------------------ util
    def _calendario(self, ano: int) -> dict:
        if ano in self._cache:
            return self._cache[ano]
        cli = Cliente(ano)
        numeros = cli.numeros(self._rua)
        if not numeros:
            raise Exception(f"arruamento {self._rua!r} não encontrado em {ano}")
        alvo = next((n for n in numeros if n["numero"] == self._numero), None)
        if alvo is None:
            alvo = next((n for n in numeros
                         if n["numero"].split(",")[0].strip() == self._numero), None)
        if alvo is None:
            raise Exception(
                f"número {self._numero!r} não existe em {self._rua!r}; "
                f"disponíveis: {', '.join(n['numero'] for n in numeros)}")
        pdf = cli.pdf(alvo["idcal"], alvo["idunico"], self._rua, alvo["numero"])
        eventos, _ = ler_calendario(pdf, ano)
        self._cache[ano] = eventos
        return eventos

    # ----------------------------------------------------------------- fetch
    def fetch(self) -> list[Collection]:
        hoje = datetime.date.today()
        eventos: dict[datetime.date, list[str]] = {}
        eventos.update(self._calendario(hoje.year))
        # o calendário acaba nos primeiros dias de janeiro: perto do fim, tenta o
        # ano seguinte (todos os caminhos da Maiambiente têm o ano lá dentro)
        if eventos and (max(eventos) - hoje).days < 45:
            try:
                eventos.update(self._calendario(hoje.year + 1))
            except Exception:
                pass                      # ainda não foi publicado

        saida: list[Collection] = []
        for dia, fluxos in sorted(eventos.items()):
            if dia < hoje - datetime.timedelta(days=1):
                continue
            for f in fluxos:
                saida.append(Collection(date=dia, t=LABELS[f],
                                        icon=ICON_MAP.get(f)))
        return saida
