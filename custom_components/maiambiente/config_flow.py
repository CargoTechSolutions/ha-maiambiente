"""Config flow: procurar a rua, escolher o número, e já está."""

from __future__ import annotations

import datetime as dt
import logging

import voluptuous as vol
from homeassistant.core import callback
from homeassistant.helpers.selector import (
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
)

from homeassistant import config_entries

from .const import (
    CONF_HORA,
    CONF_IDCAL,
    CONF_IDUNICO,
    CONF_NUMERO,
    CONF_RUA,
    DEFAULT_HORA,
    DOMAIN,
)
from .lib import Cliente

_LOGGER = logging.getLogger(__name__)


class MaiambienteConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    def __init__(self) -> None:
        self._ano = dt.date.today().year
        self._ruas: list[str] = []
        self._rua: str | None = None
        self._numeros: list[dict] = []

    # ------------------------------------------------------- 1. procurar rua
    async def async_step_user(self, user_input=None):
        erros = {}
        if user_input is not None:
            termo = user_input["procura"].strip()
            try:
                self._ruas = await self.hass.async_add_executor_job(
                    lambda: Cliente(self._ano).arruamentos(termo)
                )
            except Exception as err:
                _LOGGER.error("Maiambiente: falha na pesquisa (%s)", err)
                erros["base"] = "cannot_connect"
            else:
                if not self._ruas:
                    erros["procura"] = "sem_resultados"
                else:
                    return await self.async_step_rua()

        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema({vol.Required("procura"): str}),
            errors=erros,
            description_placeholders={"ano": str(self._ano)},
        )

    # -------------------------------------------------------- 2. escolher rua
    async def async_step_rua(self, user_input=None):
        if user_input is not None:
            self._rua = user_input[CONF_RUA]
            try:
                self._numeros = await self.hass.async_add_executor_job(
                    lambda: Cliente(self._ano).numeros(self._rua)
                )
            except Exception as err:
                _LOGGER.error("Maiambiente: falha a listar números (%s)", err)
                return self.async_abort(reason="cannot_connect")
            if not self._numeros:
                return self.async_abort(reason="sem_numeros")
            return await self.async_step_numero()

        return self.async_show_form(
            step_id="rua",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_RUA): SelectSelector(
                        SelectSelectorConfig(
                            options=self._ruas, mode=SelectSelectorMode.DROPDOWN
                        )
                    )
                }
            ),
        )

    # ----------------------------------------------------- 3. escolher número
    async def async_step_numero(self, user_input=None):
        if user_input is not None:
            alvo = next(
                n for n in self._numeros if n["numero"] == user_input[CONF_NUMERO]
            )
            await self.async_set_unique_id(f"{self._rua}|{alvo['numero']}")
            self._abort_if_unique_id_configured()
            return self.async_create_entry(
                title=f"{self._rua}, {alvo['numero']}",
                data={
                    CONF_RUA: self._rua,
                    CONF_NUMERO: alvo["numero"],
                    CONF_IDCAL: alvo["idcal"],
                    CONF_IDUNICO: alvo["idunico"],
                    CONF_HORA: DEFAULT_HORA,
                },
            )

        return self.async_show_form(
            step_id="numero",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_NUMERO): SelectSelector(
                        SelectSelectorConfig(
                            options=[n["numero"] for n in self._numeros],
                            mode=SelectSelectorMode.DROPDOWN,
                        )
                    )
                }
            ),
            description_placeholders={"rua": self._rua or ""},
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        return MaiambienteOptionsFlow()


class MaiambienteOptionsFlow(config_entries.OptionsFlow):
    async def async_step_init(self, user_input=None):
        if user_input is not None:
            return self.async_create_entry(data=user_input)
        atual = self.config_entry.options.get(
            CONF_HORA, self.config_entry.data.get(CONF_HORA, DEFAULT_HORA)
        )
        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema({vol.Required(CONF_HORA, default=atual): str}),
        )
