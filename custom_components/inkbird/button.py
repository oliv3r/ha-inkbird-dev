"""Buttons for the INKBIRD IDT-34c-B."""

from __future__ import annotations

import asyncio
import logging
import time

from bleak.exc import BleakError
from inkbird_ble.parser import (
    IDT_34C_B_CMD_PAIR,
    IDT_34C_B_COMMAND_UUID,
    IDT_34C_B_PAIR_TIMEOUT,
    idt_34c_b_command,
)

from homeassistant.components import persistent_notification

from homeassistant.components.button import ButtonEntity
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import INKBIRDConfigEntry
from .entity import INKBIRDSettingEntity, has_settings

_LOGGER = logging.getLogger(__name__)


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
                INKBIRDPairTestButton(entry.runtime_data, "pair_test"),
            ]
        )


class INKBIRDStopAlarmButton(INKBIRDSettingEntity, ButtonEntity):
    """Silence a sounding alarm."""

    _attr_translation_key = "stop_alarm"

    async def async_press(self) -> None:
        """Silence the alarm."""
        await self._async_command(self._data.async_stop_alarm)


class INKBIRDPairTestButton(INKBIRDSettingEntity, ButtonEntity):
    """TEMPORARY experiment: send the app's fd pairing request on the session.

    Not for upstream. Waits for the power-button press and reports the
    outcome as a persistent notification.
    """

    _attr_translation_key = "pair_test"

    async def async_press(self) -> None:
        """Send fd and wait for the unit to answer."""
        data = self._data
        client = data._idt_34c_b_client  # noqa: SLF001
        if client is None:
            raise HomeAssistantError("Not connected")
        future: asyncio.Future[bytes] = asyncio.get_running_loop().create_future()
        data._idt_34c_b_pending[IDT_34C_B_CMD_PAIR] = future  # noqa: SLF001
        start = time.monotonic()
        persistent_notification.async_create(
            self.hass,
            f"Press the unit's power button within {IDT_34C_B_PAIR_TIMEOUT:.0f} s.",
            "INKBIRD pair test",
            "inkbird_pair_test",
        )
        try:
            await client.write_gatt_char(
                IDT_34C_B_COMMAND_UUID, idt_34c_b_command(IDT_34C_B_CMD_PAIR)
            )
            async with asyncio.timeout(IDT_34C_B_PAIR_TIMEOUT):
                reply = await future
            result = f"Unit answered `{reply.hex()}` after {time.monotonic() - start:.1f} s."
        except TimeoutError:
            result = f"No answer within {IDT_34C_B_PAIR_TIMEOUT:.0f} s."
        except BleakError as err:
            result = f"Write failed: {err}"
        finally:
            data._idt_34c_b_pending.pop(IDT_34C_B_CMD_PAIR, None)  # noqa: SLF001
        _LOGGER.warning("IDT-34c-B pair test: %s", result)
        persistent_notification.async_create(
            self.hass, result, "INKBIRD pair test", "inkbird_pair_test"
        )
