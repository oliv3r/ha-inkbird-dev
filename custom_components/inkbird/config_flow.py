"""Config flow for inkbird ble integration."""

import asyncio
import logging
from typing import Any, override

from bleak.exc import BleakError
from inkbird_ble import INKBIRDBluetoothDeviceData as DeviceData, Model
import probatio

from homeassistant.components import bluetooth
from homeassistant.components.bluetooth import (
    BluetoothServiceInfoBleak,
    async_discovered_service_info,
)
from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.const import CONF_ADDRESS

from .const import CONF_DEVICE_TYPE, DOMAIN

_LOGGER = logging.getLogger(__name__)


class INKBIRDConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow for inkbird."""

    VERSION = 1

    def __init__(self) -> None:
        """Initialize the config flow."""
        self._discovery_info: BluetoothServiceInfoBleak | None = None
        self._discovered_device: DeviceData | None = None
        self._discovered_devices: dict[str, tuple[str, str]] = {}
        self._title = ""
        self._device_type = ""
        self._pair_task: asyncio.Task[bool] | None = None

    @override
    async def async_step_bluetooth(
        self, discovery_info: BluetoothServiceInfoBleak
    ) -> ConfigFlowResult:
        """Handle the bluetooth discovery step."""
        await self.async_set_unique_id(discovery_info.address)
        self._abort_if_unique_id_configured()
        device = DeviceData()
        if not device.supported(discovery_info):
            return self.async_abort(reason="not_supported")
        self._discovery_info = discovery_info
        self._discovered_device = device
        return await self.async_step_bluetooth_confirm()

    async def async_step_bluetooth_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Confirm discovery."""
        assert self._discovered_device is not None
        device = self._discovered_device
        assert self._discovery_info is not None
        discovery_info = self._discovery_info
        title = device.title or device.get_device_name() or discovery_info.name
        if user_input is not None:
            return await self._async_finish(
                title, str(self._discovered_device.device_type)
            )

        placeholders = {"name": title}
        self.context["title_placeholders"] = placeholders
        return self.async_show_form(
            step_id="bluetooth_confirm", description_placeholders=placeholders
        )

    @override
    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Handle the user step to pick discovered device."""
        if user_input is not None:
            address = user_input[CONF_ADDRESS]
            await self.async_set_unique_id(address, raise_on_progress=False)
            self._abort_if_unique_id_configured()
            title, device_type = self._discovered_devices[address]
            return await self._async_finish(title, device_type)

        await bluetooth.async_request_active_scan(self.hass)
        current_addresses = self._async_current_ids(include_ignore=False)
        for discovery_info in async_discovered_service_info(self.hass, False):
            address = discovery_info.address
            if address in current_addresses or address in self._discovered_devices:
                continue
            device = DeviceData()
            if device.supported(discovery_info):
                self._discovered_devices[address] = (
                    device.title or device.get_device_name() or discovery_info.name,
                    str(device.device_type),
                )

        if not self._discovered_devices:
            return self.async_abort(reason="no_devices_found")

        return self.async_show_form(
            step_id="user",
            data_schema=probatio.Schema(
                {probatio.Required(CONF_ADDRESS): probatio.In(self._discovered_devices)}
            ),
        )

    async def _async_finish(self, title: str, device_type: str) -> ConfigFlowResult:
        """Create the entry, pairing first for models that support it."""
        self._title = title
        self._device_type = device_type
        if device_type == str(Model.IDT_34C_B):
            return await self.async_step_pair()
        return self._async_create()

    def _async_create(self) -> ConfigFlowResult:
        return self.async_create_entry(
            title=self._title, data={CONF_DEVICE_TYPE: self._device_type}
        )

    async def async_step_pair(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask the user to get ready to press the unit's power button."""
        if user_input is not None:
            return await self.async_step_pairing()
        return self.async_show_form(
            step_id="pair", description_placeholders={"name": self._title}
        )

    async def async_step_pairing(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Wait for the power button press."""
        if self._pair_task is None:
            self._pair_task = self.hass.async_create_task(self._async_pair())
        if not self._pair_task.done():
            return self.async_show_progress(
                step_id="pairing",
                progress_action="pairing",
                progress_task=self._pair_task,
                description_placeholders={"name": self._title},
            )
        paired = self._pair_task.result()
        self._pair_task = None
        return self.async_show_progress_done(
            next_step_id="paired" if paired else "pair_failed"
        )

    async def _async_pair(self) -> bool:
        assert self.unique_id is not None
        ble_device = bluetooth.async_ble_device_from_address(
            self.hass, self.unique_id, connectable=True
        )
        if ble_device is None:
            _LOGGER.debug("%s is not connectable right now", self.unique_id)
            return False
        try:
            return await DeviceData(Model.IDT_34C_B).async_pair(ble_device)
        except (BleakError, TimeoutError) as err:
            _LOGGER.debug("Pairing %s failed: %s", self.unique_id, err)
            return False

    async def async_step_paired(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """The unit confirmed the button press."""
        return self._async_create()

    async def async_step_pair_failed(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Offer to retry or to continue without pairing."""
        return self.async_show_menu(
            step_id="pair_failed",
            menu_options=["pair", "skip_pair"],
            description_placeholders={"name": self._title},
        )

    async def async_step_skip_pair(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Set up without pairing; current firmware still accepts the login."""
        return self._async_create()
