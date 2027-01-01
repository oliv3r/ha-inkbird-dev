"""Brightness, probe alarms and calibration for the INKBIRD IDT-34c-B."""

from __future__ import annotations

import math

from inkbird_ble import IDT34cBProbeAlarm

from homeassistant.components.number import (
    NumberDeviceClass,
    NumberEntity,
    NumberMode,
)
from homeassistant.const import PERCENTAGE, EntityCategory, UnitOfTemperature
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util.percentage import (
    percentage_to_ranged_value,
    ranged_value_to_percentage,
)

from .coordinator import (
    INKBIRDActiveBluetoothProcessorCoordinator,
    INKBIRDConfigEntry,
)
from .entity import INKBIRDSettingEntity, has_settings

PROBES = range(1, 5)
# The unit's display levels (it refuses 0 and 100).
BRIGHTNESS_LEVELS = (1, 99)
# The manual's calibration range.
CALIBRATION_RANGE = 7.0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: INKBIRDConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up brightness, alarm and calibration numbers."""
    coordinator = entry.runtime_data
    if not has_settings(coordinator):
        return
    entities: list[NumberEntity] = [
        INKBIRDBrightnessNumber(coordinator, "display_brightness")
    ]
    for probe in PROBES:
        entities.append(INKBIRDProbeAlarmNumber(coordinator, probe, high=True))
        entities.append(INKBIRDProbeAlarmNumber(coordinator, probe, high=False))
        entities.append(INKBIRDProbeCalibrationNumber(coordinator, probe))
    async_add_entities(entities)


class INKBIRDBrightnessNumber(INKBIRDSettingEntity, NumberEntity):
    """Display brightness, shown as 1-100 % over the unit's levels 1-99."""

    _attr_entity_category = EntityCategory.CONFIG
    _attr_translation_key = "display_brightness"
    _attr_native_unit_of_measurement = PERCENTAGE
    _attr_native_min_value = 1
    _attr_native_max_value = 100
    _attr_native_step = 1
    _attr_mode = NumberMode.SLIDER

    @property
    def native_value(self) -> int | None:
        """Return the brightness."""
        if (level := self._data.settings.brightness) is None:
            return None
        return ranged_value_to_percentage(BRIGHTNESS_LEVELS, level)

    async def async_set_native_value(self, value: float) -> None:
        """Set the brightness."""
        level = math.ceil(percentage_to_ranged_value(BRIGHTNESS_LEVELS, value))
        await self._async_command(lambda: self._data.async_set_brightness(level))


class INKBIRDProbeAlarmNumber(INKBIRDSettingEntity, NumberEntity):
    """A probe's high (target) or low alarm temperature; 0 turns it off."""

    _attr_device_class = NumberDeviceClass.TEMPERATURE
    _attr_native_unit_of_measurement = UnitOfTemperature.CELSIUS
    _attr_native_min_value = 0
    _attr_native_max_value = 300
    _attr_native_step = 1
    _attr_mode = NumberMode.BOX

    def __init__(
        self,
        coordinator: INKBIRDActiveBluetoothProcessorCoordinator,
        probe: int,
        high: bool,
    ) -> None:
        """Initialize the alarm number."""
        side = "high" if high else "low"
        super().__init__(coordinator, f"probe_{probe}_{side}_alarm")
        self._probe = probe
        self._high = high
        self._attr_translation_key = f"{side}_alarm"
        self._attr_translation_placeholders = {"probe": str(probe)}
        # Most cooks only use the target (high) alarm.
        self._attr_entity_registry_enabled_default = high

    @property
    def _alarm(self) -> IDT34cBProbeAlarm:
        return self._data.settings.alarms.get(self._probe, IDT34cBProbeAlarm())

    @property
    def native_value(self) -> float | None:
        """Return the alarm temperature, 0 when off."""
        if self._probe not in self._data.settings.alarms:
            return None
        value = self._alarm.high if self._high else self._alarm.low
        return 0 if value is None else value

    async def async_set_native_value(self, value: float) -> None:
        """Set the alarm temperature, keeping the other side as it is."""
        new = None if value == 0 else value
        alarm = self._alarm
        low, high = (alarm.low, new) if self._high else (new, alarm.high)
        await self._async_command(
            lambda: self._data.async_set_probe_alarm(self._probe, low, high)
        )


class INKBIRDProbeCalibrationNumber(INKBIRDSettingEntity, NumberEntity):
    """A probe's calibration offset, added to its readings."""

    _attr_entity_category = EntityCategory.CONFIG
    _attr_translation_key = "calibration"
    _attr_device_class = NumberDeviceClass.TEMPERATURE_DELTA
    _attr_native_unit_of_measurement = UnitOfTemperature.CELSIUS
    _attr_native_min_value = -CALIBRATION_RANGE
    _attr_native_max_value = CALIBRATION_RANGE
    _attr_native_step = 0.1
    _attr_mode = NumberMode.BOX

    def __init__(
        self, coordinator: INKBIRDActiveBluetoothProcessorCoordinator, probe: int
    ) -> None:
        """Initialize the calibration number."""
        super().__init__(coordinator, f"probe_{probe}_calibration")
        self._probe = probe
        self._attr_translation_placeholders = {"probe": str(probe)}

    @property
    def native_value(self) -> float | None:
        """Return the calibration offset."""
        return self._data.settings.calibration.get(self._probe)

    async def async_set_native_value(self, value: float) -> None:
        """Set the calibration offset."""
        await self._async_command(
            lambda: self._data.async_set_probe_calibration(self._probe, value)
        )
