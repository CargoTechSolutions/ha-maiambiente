"""Entidade de calendário com todas as recolhas do ano."""

from __future__ import annotations

import datetime as dt

from homeassistant.components.calendar import CalendarEntity, CalendarEvent
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.util import dt as dt_util

from .const import DOMAIN
from .entity import MaiambienteEntity
from .lib.const import LABELS


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    async_add_entities([CalendarioRecolha(hass.data[DOMAIN][entry.entry_id])])


class CalendarioRecolha(MaiambienteEntity, CalendarEntity):
    _attr_name = "Recolha de resíduos"
    _attr_icon = "mdi:calendar-check"

    def __init__(self, coordinator):
        super().__init__(coordinator, "calendario")

    # ------------------------------------------------------------------ util
    def _eventos(self, inicio: dt.date, fim: dt.date) -> list[CalendarEvent]:
        hh, mm = (int(x) for x in self.coordinator.hora.split(":"))
        tz = dt_util.DEFAULT_TIME_ZONE
        out: list[CalendarEvent] = []
        for d, fluxos in sorted(self.coordinator.dados["recolhas"].items()):
            if d < inicio or d > fim:
                continue
            for f in fluxos:
                if f == "sem_recolha":
                    out.append(
                        CalendarEvent(
                            summary=LABELS[f],
                            start=d,
                            end=d + dt.timedelta(days=1),
                            uid=f"{d:%Y%m%d}-{f}",
                        )
                    )
                else:
                    ini = dt.datetime.combine(d, dt.time(hh, mm), tzinfo=tz)
                    out.append(
                        CalendarEvent(
                            summary=LABELS[f],
                            start=ini,
                            end=ini + dt.timedelta(hours=1),
                            description=f"Circuito {', '.join(self.coordinator.dados['circuitos'] or [])}",
                            uid=f"{d:%Y%m%d}-{f}",
                        )
                    )
        return out

    # ------------------------------------------------------------- interface
    @property
    def event(self) -> CalendarEvent | None:
        hoje = dt.date.today()
        seguintes = self._eventos(hoje, hoje + dt.timedelta(days=30))
        agora = dt_util.now()
        for ev in seguintes:
            fim = ev.end
            if isinstance(fim, dt.date) and not isinstance(fim, dt.datetime):
                fim = dt.datetime.combine(
                    fim, dt.time.min, tzinfo=dt_util.DEFAULT_TIME_ZONE
                )
            if fim > agora:
                return ev
        return None

    async def async_get_events(
        self, hass: HomeAssistant, start_date: dt.datetime, end_date: dt.datetime
    ) -> list[CalendarEvent]:
        return self._eventos(start_date.date(), end_date.date())
