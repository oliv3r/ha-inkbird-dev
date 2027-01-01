"""Sound and logging switches for the INKBIRD IDT-34c-B."""

from __future__ import annotations

from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import INKBIRDConfigEntry
from .entity import INKBIRDSettingEntity, has_settings


async def async_setup_entry(
    hass: HomeAssistant,
    entry: INKBIRDConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the sound and logging switches."""
    if has_settings(coordinator := entry.runtime_data):
        async_add_entities(
            [
                INKBIRDSoundSwitch(coordinator, "sound"),
                INKBIRDLoggingSwitch(coordinator, "logging"),
            ]
        )


class INKBIRDSoundSwitch(INKBIRDSettingEntity, SwitchEntity):
    """The device's buzzer (the app's "Mute" setting, inverted)."""

    _attr_entity_category = EntityCategory.CONFIG
    _attr_translation_key = "sound"

    @property
    def is_on(self) -> bool | None:
        """Return whether the buzzer is enabled."""
        return self._data.settings.sound

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Enable the buzzer."""
        await self._async_command(lambda: self._data.async_set_sound(True))

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Mute the buzzer."""
        await self._async_command(lambda: self._data.async_set_sound(False))


class INKBIRDLoggingSwitch(INKBIRDSettingEntity, SwitchEntity):
    """On-device temperature logging (the LOG icon).

    Turning it off clears the unit's clock, which also stops probe timers.
    """

    _attr_entity_category = EntityCategory.CONFIG
    _attr_translation_key = "logging"

    @property
    def is_on(self) -> bool | None:
        """Return whether the unit is logging."""
        return self._data.settings.logging

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Start logging."""
        await self._async_command(lambda: self._data.async_set_logging(True))

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Stop logging."""
        await self._async_command(lambda: self._data.async_set_logging(False))
