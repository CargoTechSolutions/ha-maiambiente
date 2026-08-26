"""Coordinator: mantém o calendário do circuito em cache e calcula o estado."""

from __future__ import annotations

import datetime as dt
import logging

from homeassistant.core import HomeAssistant
from homeassistant.helpers.storage import Store
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import (
    CONF_HORA,
    CONF_IDCAL,
    CONF_IDUNICO,
    CONF_NUMERO,
    CONF_RUA,
    DEFAULT_HORA,
    REFRESH_PDF,
    STORAGE_KEY,
    STORAGE_VERSION,
    UPDATE_INTERVAL,
)
from .lib import LABELS, Cliente, assinatura, ler_calendario
from .lib.calendario import CalendarioError

_LOGGER = logging.getLogger(__name__)

# a partir de quantos dias antes do fim do calendário se começa a procurar o
# do ano seguinte (a Maiambiente costuma publicar cal<ANO+1> em dezembro)
MARGEM_FIM = 45


# What the entities see before the first calendar has been read. The first
# refresh runs in the background, so every entity has to survive `data is None`.
VAZIO: dict = {
    "recolhas": {},
    "proxima_data": None,
    "proxima_fluxos": [],
    "proxima_desc": "",
    "dias": None,
    "hoje": [],
    "amanha": [],
    "por_fluxo": {},
    "circuitos": None,
    "cache_keys": {},
    "obtido": None,
    "fim": None,
}


class MaiambienteCoordinator(DataUpdateCoordinator):
    """
    Vai buscar o PDF do calendário no máximo uma vez por mês e guarda o
    resultado em .storage. Entre buscas só recalcula, localmente, qual é a
    próxima recolha — não toca na rede.

    Tudo o que é da Maiambiente tem o ano no caminho (`cal2026/cal2026.php`,
    `type=arruamento2026`, ...), por isso o ano é sempre um parâmetro e a
    morada é RE-RESOLVIDA a cada ano: o `idcal`/`idunico` de um ano não é
    necessariamente válido no seguinte. Os anos ficam guardados lado a lado e
    as recolhas são fundidas, o que resolve a transição de dezembro para
    janeiro sem buracos.

    A chave de cache de cada ano é o nome do PNG embutido no PDF: se não
    mudou, o calendário do circuito não mudou.
    """

    def __init__(self, hass: HomeAssistant, entry) -> None:
        super().__init__(
            hass, _LOGGER, name="Maiambiente", update_interval=UPDATE_INTERVAL
        )
        self.entry = entry
        self._store = Store(
            hass, STORAGE_VERSION, STORAGE_KEY.format(entry_id=entry.entry_id)
        )
        self._cache: dict | None = None

    # --------------------------------------------------------------- ajudantes
    @property
    def dados(self) -> dict:
        """Coordinator data, or an empty state while the first read is pending."""
        return self.data or VAZIO

    @property
    def hora(self) -> str:
        return self.entry.options.get(
            CONF_HORA, self.entry.data.get(CONF_HORA, DEFAULT_HORA)
        )

    @property
    def morada(self) -> str:
        return f"{self.entry.data[CONF_RUA]}, {self.entry.data[CONF_NUMERO]}"

    async def _carregar_cache(self) -> dict:
        if self._cache is None:
            self._cache = await self._store.async_load() or {"anos": {}}
            self._cache.setdefault("anos", {})
        return self._cache

    # ------------------------------------------------------------------ rede
    def _buscar_ano(self, ano: int) -> dict:
        """Corre no executor: re-resolve a morada nesse ano, busca e lê o PDF."""
        d = self.entry.data
        cli = Cliente(ano)
        idcal, idunico = d.get(CONF_IDCAL), d.get(CONF_IDUNICO)
        try:  # o id do ano anterior pode não servir
            numeros = cli.numeros(d[CONF_RUA])
            alvo = next((n for n in numeros if n["numero"] == d[CONF_NUMERO]), None)
            if alvo:
                idcal, idunico = alvo["idcal"], alvo["idunico"]
            elif numeros:
                raise CalendarioError(
                    f"o número {d[CONF_NUMERO]!r} já não consta de {d[CONF_RUA]!r} "
                    f"em {ano}"
                )
        except CalendarioError:
            raise
        except Exception as err:  # falha na resolução: tenta os ids antigos
            _LOGGER.debug("Maiambiente: não re-resolvi a morada em %s (%s)", ano, err)
        if not idcal:
            raise CalendarioError(f"sem idcal para {ano}")

        pdf = cli.pdf(idcal, idunico, d[CONF_RUA], d[CONF_NUMERO])
        meta = assinatura(pdf)
        eventos, avisos = ler_calendario(pdf, ano)
        for a in avisos:
            _LOGGER.warning("Maiambiente %s: %s", ano, a)
        return {
            "ano": ano,
            "idcal": idcal,
            "idunico": idunico,
            "cache_key": meta.get("png"),
            "circuitos": meta.get("circuitos"),
            "morada_pdf": meta.get("morada"),
            "obtido": dt.datetime.now().isoformat(timespec="seconds"),
            "recolhas": {d_.isoformat(): f for d_, f in sorted(eventos.items())},
        }

    def _anos_em_falta(self, cache: dict, hoje: dt.date) -> list[int]:
        """Que anos é preciso (re)buscar agora."""
        anos = cache.get("anos", {})
        precisa: list[int] = []

        def stale(ano: int) -> bool:
            info = anos.get(str(ano))
            if not info or not info.get("recolhas"):
                return True
            obtido = dt.datetime.fromisoformat(info["obtido"])
            return (dt.datetime.now() - obtido) > REFRESH_PDF

        if stale(hoje.year):
            precisa.append(hoje.year)

        # o calendário de um ano acaba nos primeiros dias de janeiro seguinte;
        # quando o fim já está perto, procura-se o do ano a seguir
        fins = [max(i["recolhas"]) for i in anos.values() if i.get("recolhas")]
        fim = max(fins) if fins else None
        perto_do_fim = (
            fim is None or (dt.date.fromisoformat(fim) - hoje).days < MARGEM_FIM
        )
        if perto_do_fim and stale(hoje.year + 1):
            precisa.append(hoje.year + 1)
        return precisa

    async def _async_update_data(self) -> dict:
        cache = await self._carregar_cache()
        hoje = dt.date.today()
        mudou = False

        for ano in self._anos_em_falta(cache, hoje):
            try:
                cache["anos"][str(ano)] = await self.hass.async_add_executor_job(
                    self._buscar_ano, ano
                )
                mudou = True
                _LOGGER.info(
                    "Maiambiente: calendário de %s atualizado (%s)",
                    ano,
                    cache["anos"][str(ano)].get("cache_key"),
                )
            except CalendarioError as err:
                _LOGGER.error(
                    "Maiambiente %s: não consegui ler o calendário (%s)", ano, err
                )
            except Exception as err:  # 404 do ano ainda não publicado, 403, rede
                _LOGGER.debug("Maiambiente %s: sem calendário por agora (%s)", ano, err)

        # limpa anos antigos (mantém o corrente e o anterior)
        for k in [k for k in cache["anos"] if int(k) < hoje.year - 1]:
            cache["anos"].pop(k)
            mudou = True

        if mudou:
            await self._store.async_save(cache)

        estado = self._estado(cache)
        if not estado["recolhas"]:
            raise UpdateFailed("ainda não tenho nenhum calendário da Maiambiente")
        return estado

    # ----------------------------------------------------------------- estado
    def _estado(self, cache: dict) -> dict:
        recolhas: dict[dt.date, list[str]] = {}
        circuitos, chaves, obtido = None, {}, None
        for ano, info in sorted(cache.get("anos", {}).items()):
            for k, v in (info.get("recolhas") or {}).items():
                recolhas[dt.date.fromisoformat(k)] = v
            circuitos = info.get("circuitos") or circuitos
            chaves[ano] = info.get("cache_key")
            obtido = max(obtido or "", info.get("obtido") or "")

        agora = dt.datetime.now()
        hoje = agora.date()
        hh, mm = (int(x) for x in self.hora.split(":"))
        # depois da hora da recolha, hoje já não conta como "próxima"
        corte = hoje if agora.time() < dt.time(hh, mm) else hoje + dt.timedelta(days=1)

        futuras = [
            (d, f)
            for d, f in sorted(recolhas.items())
            if d >= corte and "sem_recolha" not in f
        ]
        proxima_data, proxima_fluxos = futuras[0] if futuras else (None, [])

        por_fluxo: dict[str, dt.date] = {}
        for d, fluxos in futuras:
            for f in fluxos:
                por_fluxo.setdefault(f, d)

        return {
            "recolhas": recolhas,
            "proxima_data": proxima_data,
            "proxima_fluxos": proxima_fluxos,
            "proxima_desc": ", ".join(LABELS[f] for f in proxima_fluxos),
            "dias": (proxima_data - hoje).days if proxima_data else None,
            "hoje": recolhas.get(hoje, []),
            "amanha": recolhas.get(hoje + dt.timedelta(days=1), []),
            "por_fluxo": por_fluxo,
            "circuitos": circuitos,
            "cache_keys": chaves,
            "obtido": obtido,
            "fim": max(recolhas) if recolhas else None,
        }
