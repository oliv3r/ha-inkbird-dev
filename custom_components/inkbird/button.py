"""Buttons for the INKBIRD IDT-34c-B."""

from __future__ import annotations

from homeassistant.components.button import ButtonEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import INKBIRDConfigEntry
from .entity import INKBIRDSettingEntity, has_settings


async def async_setup_entry(
    hass: HomeAssistant,
    entry: INKBIRDConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the buttons."""
    if has_settings(entry.runtime_data):
        async_add_entities(
            [
                INKBIRDStopAlarmButton(entry.runtime_data, "stop_alarm"),
                INKBIRDBeepButton(entry.runtime_data, "beep"),
            ]
        )


class INKBIRDStopAlarmButton(INKBIRDSettingEntity, ButtonEntity):
    """Silence a sounding alarm."""

    _attr_translation_key = "stop_alarm"

    async def async_press(self) -> None:
        """Silence the alarm."""
        await self._async_command(self._data.async_stop_alarm)


class INKBIRDBeepButton(INKBIRDSettingEntity, ButtonEntity):
    """Make the unit beep to find it (needs a plugged-in probe)."""

    _attr_translation_key = "beep"

    async def async_press(self) -> None:
        """Beep."""
        await self._async_command(self._data.async_beep)
