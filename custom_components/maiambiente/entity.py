"""Base comum às entidades."""

from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN, ICON_URL
from .coordinator import MaiambienteCoordinator


class MaiambienteEntity(CoordinatorEntity[MaiambienteCoordinator]):
    _attr_has_entity_name = True

    def __init__(self, coordinator: MaiambienteCoordinator, chave: str) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{coordinator.entry.entry_id}_{chave}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, coordinator.entry.entry_id)},
            manufacturer="Maiambiente",
            name=coordinator.morada,
            model=", ".join(coordinator.dados.get("circuitos") or [])
            or "Recolha de resíduos",
            configuration_url="https://www.maiambiente.pt/cliente/o-meu-calendario-de-recolha/",
        )

    @property
    def available(self) -> bool:
        # the first calendar is fetched in the background, so "no data yet" is a
        # normal state rather than a failure
        return super().available and self.coordinator.data is not None

    @staticmethod
    def imagem(fluxo: str) -> str | None:
        """URL da imagem do contentor do fluxo (None para 'sem_recolha')."""
        if not fluxo or fluxo == "sem_recolha":
            return None
        return f"{ICON_URL}/{fluxo}.png"
