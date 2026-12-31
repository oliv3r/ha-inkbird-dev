"""Display unit for the INKBIRD IDT-34c-B."""

from __future__ import annotations

from inkbird_ble import Units

from homeassistant.components.select import SelectEntity
from homeassistant.const import EntityCategory, UnitOfTemperature
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import INKBIRDConfigEntry
from .entity import INKBIRDSettingEntity, has_settings

UNITS = {
    UnitOfTemperature.CELSIUS: Units.TEMP_CELSIUS,
    UnitOfTemperature.FAHRENHEIT: Units.TEMP_FAHRENHEIT,
}


async def async_setup_entry(
    hass: HomeAssistant,
    entry: INKBIRDConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the display unit select."""
    if has_settings(entry.runtime_data):
        async_add_entities([INKBIRDDisplayUnitSelect(entry.runtime_data, "display_unit")])


class INKBIRDDisplayUnitSelect(INKBIRDSettingEntity, SelectEntity):
    """The unit shown on the device's display. Readings are unaffected."""

    _attr_entity_category = EntityCategory.CONFIG
    _attr_translation_key = "display_unit"
    _attr_options = list(UNITS)

    @property
    def current_option(self) -> str | None:
        """Return the current display unit."""
        unit = self._data.settings.display_unit
        return next((option for option, u in UNITS.items() if u == unit), None)

    async def async_select_option(self, option: str) -> None:
        """Change the display unit."""
        await self._async_command(
            lambda: self._data.async_set_display_unit(UNITS[option])
        )
