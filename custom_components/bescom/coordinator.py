"""Data update coordinator for the BESCOM Smart Meter integration."""
from __future__ import annotations

import logging
from datetime import timedelta

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import BescomApi, BescomApiError, BescomAuthError, is_placeholder
from .const import CONF_KNO, SENSORS

_LOGGER = logging.getLogger(__name__)


def _to_number(value):
    try:
        if value is None or value == "":
            return None
        return float(value)
    except (TypeError, ValueError):
        return None


def _compute_values(sources: dict) -> dict:
    """Turn the merged source payloads into {sensor_key: value}."""
    values: dict = {}
    for sensor in SENSORS:
        value = sources.get(sensor["source"], {}).get(sensor["field"])
        if (value is None or value == "") and sensor.get("alt"):
            asrc, afield = sensor["alt"]
            value = sources.get(asrc, {}).get(afield)
        if value is None or value == "" or is_placeholder(value):
            continue
        if sensor.get("device_class") or sensor.get("state_class") == "measurement":
            num = _to_number(value)
            if num is None:
                continue
            value = num
        values[sensor["key"]] = value
    return values


class BescomCoordinator(DataUpdateCoordinator[dict]):
    """Fetches all consumer numbers once per interval."""

    def __init__(
        self,
        hass: HomeAssistant,
        entry: ConfigEntry,
        api: BescomApi,
        scan_minutes: int,
    ) -> None:
        super().__init__(
            hass,
            _LOGGER,
            name="BESCOM Smart Meter",
            update_interval=timedelta(minutes=scan_minutes),
        )
        self.api = api
        self.entry = entry
        self.knos: list[str] = []

    async def _async_update_data(self) -> dict:
        def _refresh() -> dict:
            if not self.api.jwt:
                self.api.login()
            if not self.knos:
                self.knos = self.api.resolve_knos(self.entry.data.get(CONF_KNO))
            result: dict = {}
            for kno in self.knos:
                result[kno] = _compute_values(self.api.fetch_kno(kno))
            return result

        try:
            data = await self.hass.async_add_executor_job(_refresh)
        except BescomAuthError as exc:
            # Credentials no longer valid -> trigger reauth.
            raise UpdateFailed(str(exc)) from exc
        except BescomApiError as exc:
            raise UpdateFailed(str(exc)) from exc

        if not self.knos:
            raise UpdateFailed(
                "No consumer number (KNO) found - set it in the integration options."
            )
        return data
