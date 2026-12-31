"""Settings entities for the INKBIRD IDT-34c-B."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from typing import Any

from bleak.exc import BleakError
from inkbird_ble import INKBIRDNotConnectedError, Model

from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.device_registry import CONNECTION_BLUETOOTH, DeviceInfo
from homeassistant.helpers.entity import Entity

from .const import DOMAIN
from .coordinator import INKBIRDActiveBluetoothProcessorCoordinator


def has_settings(coordinator: INKBIRDActiveBluetoothProcessorCoordinator) -> bool:
    """Return True if the device exposes settings."""
    return coordinator.inkbird_data.device_type is Model.IDT_34C_B


class INKBIRDSettingEntity(Entity):
    """An entity backed by a setting reported on the device's command channel."""

    _attr_has_entity_name = True
    _attr_should_poll = False

    def __init__(
        self, coordinator: INKBIRDActiveBluetoothProcessorCoordinator, key: str
    ) -> None:
        """Initialize the entity."""
        self._data = coordinator.inkbird_data
        self._attr_unique_id = f"{coordinator.address}-{key}"
        self._attr_device_info = DeviceInfo(
            connections={(CONNECTION_BLUETOOTH, coordinator.address)}
        )

    @property
    def available(self) -> bool:
        """Settings can only be read and changed while connected."""
        return self._data.settings_available

    async def async_added_to_hass(self) -> None:
        """Follow setting changes."""
        self.async_on_remove(self._data.subscribe_settings(self.async_write_ha_state))

    async def _async_command(self, command: Callable[[], Awaitable[Any]]) -> None:
        try:
            await command()
        except (INKBIRDNotConnectedError, BleakError) as err:
            raise HomeAssistantError(
                translation_domain=DOMAIN,
                translation_key="command_failed",
                translation_placeholders={"error": str(err)},
            ) from err
