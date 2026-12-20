"""Sensor platform for the BESCOM Smart Meter integration."""
from __future__ import annotations

from homeassistant.components.sensor import SensorEntity, SensorEntityDescription
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN, SENSORS
from .coordinator import BescomCoordinator


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Create a sensor entity per (consumer number x available field)."""
    coordinator: BescomCoordinator = hass.data[DOMAIN][entry.entry_id]
    data = coordinator.data or {}

    entities: list[BescomSensor] = []
    for kno in coordinator.knos:
        available = data.get(kno, {})
        for sensor in SENSORS:
            # Only create entities for fields this meter actually returns.
            if sensor["key"] in available:
                entities.append(BescomSensor(coordinator, kno, sensor))
    async_add_entities(entities)


class BescomSensor(CoordinatorEntity[BescomCoordinator], SensorEntity):
    """A single BESCOM reading."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: BescomCoordinator, kno: str, sensor: dict) -> None:
        super().__init__(coordinator)
        self._kno = kno
        self._key = sensor["key"]
        self.entity_description = SensorEntityDescription(
            key=sensor["key"],
            name=sensor["name"],
            native_unit_of_measurement=sensor["unit"],
            device_class=sensor["device_class"],
            state_class=sensor["state_class"],
            icon=sensor["icon"],
        )
        self._attr_unique_id = f"bescom_{kno}_{sensor['key']}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, f"bescom_{kno}")},
            name=f"BESCOM Meter {kno}",
            manufacturer="BESCOM",
            model="Smart Meter",
        )

    @property
    def native_value(self):
        return (self.coordinator.data or {}).get(self._kno, {}).get(self._key)

    @property
    def available(self) -> bool:
        return (
            super().available
            and self._key in (self.coordinator.data or {}).get(self._kno, {})
        )
