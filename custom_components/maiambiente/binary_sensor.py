"""Binários: pôr o contentor hoje / amanhã."""
from __future__ import annotations

from homeassistant.components.binary_sensor import BinarySensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN
from .entity import MaiambienteEntity
from .lib.const import LABELS


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry,
                            async_add_entities: AddEntitiesCallback) -> None:
    c = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([PorContentor(c, "hoje"), PorContentor(c, "amanha")])


class PorContentor(MaiambienteEntity, BinarySensorEntity):
    def __init__(self, coordinator, quando: str):
        super().__init__(coordinator, f"por_contentor_{quando}")
        self._quando = quando
        self._attr_name = ("Pôr o contentor hoje" if quando == "hoje"
                           else "Pôr o contentor amanhã")

    @property
    def is_on(self) -> bool:
        return bool([f for f in self.coordinator.data[self._quando]
                     if f != "sem_recolha"])

    @property
    def icon(self) -> str:
        return "mdi:trash-can" if self.is_on else "mdi:trash-can-outline"

    @property
    def extra_state_attributes(self) -> dict:
        f = self.coordinator.data[self._quando]
        return {"fluxos": f, "descricao": [LABELS[x] for x in f]}
