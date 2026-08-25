"""Integração Maiambiente — recolha de resíduos na Maia."""
from __future__ import annotations

import logging
from pathlib import Path

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant

from .const import DOMAIN, ICON_URL, PLATFORMS
from .coordinator import MaiambienteCoordinator

_LOGGER = logging.getLogger(__name__)


async def _registar_icones(hass: HomeAssistant) -> None:
    """Serve as imagens dos contentores em /api/maiambiente/icons/<fluxo>.png."""
    if hass.data.get(DOMAIN, {}).get("_icons"):
        return
    pasta = str(Path(__file__).parent / "icons")
    try:                                    # HA >= 2024.7
        from homeassistant.components.http import StaticPathConfig
        await hass.http.async_register_static_paths(
            [StaticPathConfig(ICON_URL, pasta, True)])
    except ImportError:                     # pragma: no cover
        hass.http.register_static_path(ICON_URL, pasta, True)
    hass.data.setdefault(DOMAIN, {})["_icons"] = True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    await _registar_icones(hass)
    coordinator = MaiambienteCoordinator(hass, entry)
    await coordinator.async_config_entry_first_refresh()
    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(_recarregar))
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if ok:
        hass.data[DOMAIN].pop(entry.entry_id, None)
    return ok


async def _recarregar(hass: HomeAssistant, entry: ConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)
