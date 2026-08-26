"""Sensores: a próxima recolha, os dias que faltam e a próxima data por fluxo."""

from __future__ import annotations

import datetime as dt

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import UnitOfTime
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN
from .entity import MaiambienteEntity
from .lib.const import FLUXOS, LABELS, MDI


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    c = hass.data[DOMAIN][entry.entry_id]
    entidades: list[SensorEntity] = [
        ProximaRecolha(c),
        DiasEmFalta(c),
        RecolhaDeHoje(c),
        RecolhaDeAmanha(c),
    ]
    entidades += [ProximaPorFluxo(c, f) for f in FLUXOS]
    async_add_entities(entidades)


class ProximaRecolha(MaiambienteEntity, SensorEntity):
    _attr_translation_key = "proxima_recolha"
    _attr_name = "Próxima recolha"

    def __init__(self, coordinator):
        super().__init__(coordinator, "proxima")

    @property
    def native_value(self) -> str | None:
        return self.coordinator.dados["proxima_desc"] or None

    @property
    def entity_picture(self) -> str | None:
        fluxos = self.coordinator.dados["proxima_fluxos"]
        return self.imagem(fluxos[0]) if fluxos else None

    @property
    def extra_state_attributes(self) -> dict:
        d = self.coordinator.data
        data = d["proxima_data"]
        dias = d["dias"]
        return {
            "data": data.isoformat() if data else None,
            "dias": dias,
            "quando": {0: "hoje", 1: "amanhã"}.get(dias, f"em {dias} dias")
            if dias is not None
            else None,
            "fluxos": d["proxima_fluxos"],
            "hoje": [LABELS[f] for f in d["hoje"]],
            "amanha": [LABELS[f] for f in d["amanha"]],
            "por_fluxo": {f: v.isoformat() for f, v in d["por_fluxo"].items()},
            "circuitos": d["circuitos"],
            "calendario_ate": d["fim"].isoformat() if d["fim"] else None,
            "obtido": d["obtido"],
        }


class DiasEmFalta(MaiambienteEntity, SensorEntity):
    _attr_name = "Dias até à recolha"
    _attr_native_unit_of_measurement = UnitOfTime.DAYS
    _attr_icon = "mdi:calendar-clock"

    def __init__(self, coordinator):
        super().__init__(coordinator, "dias")

    @property
    def native_value(self):
        return self.coordinator.dados["dias"]


class RecolhaDeHoje(MaiambienteEntity, SensorEntity):
    _attr_name = "Recolha de hoje"

    def __init__(self, coordinator):
        super().__init__(coordinator, "hoje")

    @property
    def native_value(self) -> str:
        f = self.coordinator.dados["hoje"]
        return ", ".join(LABELS[x] for x in f) if f else "nenhuma"

    @property
    def entity_picture(self) -> str | None:
        f = self.coordinator.dados["hoje"]
        return self.imagem(f[0]) if f else None

    @property
    def icon(self) -> str | None:
        return None if self.entity_picture else "mdi:calendar-blank-outline"


class RecolhaDeAmanha(MaiambienteEntity, SensorEntity):
    _attr_name = "Recolha de amanhã"

    def __init__(self, coordinator):
        super().__init__(coordinator, "amanha")

    @property
    def native_value(self) -> str:
        f = self.coordinator.dados["amanha"]
        return ", ".join(LABELS[x] for x in f) if f else "nenhuma"

    @property
    def entity_picture(self) -> str | None:
        f = self.coordinator.dados["amanha"]
        return self.imagem(f[0]) if f else None

    @property
    def icon(self) -> str | None:
        return None if self.entity_picture else "mdi:calendar-blank-outline"


class ProximaPorFluxo(MaiambienteEntity, SensorEntity):
    """Data da próxima recolha de um fluxo específico."""

    _attr_device_class = SensorDeviceClass.DATE

    def __init__(self, coordinator, fluxo: str):
        super().__init__(coordinator, f"fluxo_{fluxo}")
        self._fluxo = fluxo
        self._attr_name = LABELS[fluxo]
        self._attr_entity_picture = self.imagem(fluxo)

    @property
    def native_value(self) -> dt.date | None:
        return self.coordinator.dados["por_fluxo"].get(self._fluxo)

    @property
    def available(self) -> bool:
        # há circuitos sem jardim, por exemplo: a entidade fica indisponível
        return super().available and self._fluxo in self.coordinator.dados["por_fluxo"]

    @property
    def extra_state_attributes(self) -> dict:
        d = self.coordinator.dados["por_fluxo"].get(self._fluxo)
        return {
            "dias": (d - dt.date.today()).days if d else None,
            "icone": MDI[self._fluxo],
        }
