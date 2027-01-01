"""Stop-alarm buttons for the INKBIRD IDT-34c-B."""

from __future__ import annotations

from homeassistant.components.button import ButtonEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import INKBIRDConfigEntry
from .coordinator import INKBIRDActiveBluetoothProcessorCoordinator
from .entity import INKBIRDSettingEntity, has_settings
from .number import PROBES


async def async_setup_entry(
    hass: HomeAssistant,
    entry: INKBIRDConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the stop-alarm buttons."""
    if has_settings(coordinator := entry.runtime_data):
        async_add_entities(
            [
                INKBIRDStopAlarmButton(coordinator, "stop_alarm"),
                *(INKBIRDProbeStopAlarmButton(coordinator, probe) for probe in PROBES),
            ]
        )


class INKBIRDStopAlarmButton(INKBIRDSettingEntity, ButtonEntity):
    """Silence a sounding alarm."""

    _attr_translation_key = "stop_alarm"

    async def async_press(self) -> None:
        """Silence the alarm."""
        await self._async_command(self._data.async_stop_alarm)


class INKBIRDProbeStopAlarmButton(INKBIRDSettingEntity, ButtonEntity):
    """Silence one probe's alarm (disabled by default)."""

    _attr_translation_key = "probe_stop_alarm"
    _attr_entity_registry_enabled_default = False

    def __init__(
        self, coordinator: INKBIRDActiveBluetoothProcessorCoordinator, probe: int
    ) -> None:
        """Initialize the button."""
        super().__init__(coordinator, f"probe_{probe}_stop_alarm")
        self._probe = probe
        self._attr_translation_placeholders = {"probe": str(probe)}

    async def async_press(self) -> None:
        """Silence this probe's alarm."""
        await self._async_command(lambda: self._data.async_stop_alarm([self._probe]))
