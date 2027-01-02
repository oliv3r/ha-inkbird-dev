"""Repairs for the INKBIRD IDT-34c-B: pairing after the login is refused."""

from __future__ import annotations

import asyncio
from typing import Any

from homeassistant import data_entry_flow
from homeassistant.components.repairs import RepairsFlow
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import issue_registry as ir

from .const import DOMAIN
from .coordinator import INKBIRDConfigEntry

# The unit waits 30 s for the button press; allow for a reconnect first.
PAIR_WAIT = 90


def issue_id(entry: INKBIRDConfigEntry) -> str:
    """Return the pairing issue id of a config entry."""
    return f"pairing_required_{entry.entry_id}"


@callback
def async_track_pairing(hass: HomeAssistant, entry: INKBIRDConfigEntry) -> None:
    """Raise a repair while the unit refuses the login."""
    data = entry.runtime_data.inkbird_data

    @callback
    def _update() -> None:
        if data.pairing_required:
            ir.async_create_issue(
                hass,
                DOMAIN,
                issue_id(entry),
                is_fixable=True,
                severity=ir.IssueSeverity.WARNING,
                translation_key="pairing_required",
                translation_placeholders={"name": entry.title},
                data={"entry_id": entry.entry_id},
            )
        else:
            ir.async_delete_issue(hass, DOMAIN, issue_id(entry))

    entry.async_on_unload(data.subscribe_settings(_update))
    entry.async_on_unload(lambda: ir.async_delete_issue(hass, DOMAIN, issue_id(entry)))


class PairingRepairFlow(RepairsFlow):
    """Pair the unit with a button press."""

    def __init__(self, entry: INKBIRDConfigEntry) -> None:
        """Initialize the flow."""
        self._entry = entry
        self._task: asyncio.Task[bool] | None = None

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> data_entry_flow.FlowResult:
        """Explain the button press."""
        if user_input is not None:
            return await self.async_step_pair()
        return self.async_show_form(
            step_id="init", description_placeholders={"name": self._entry.title}
        )

    async def async_step_pair(
        self, user_input: dict[str, Any] | None = None
    ) -> data_entry_flow.FlowResult:
        """Wait for the unit to be paired."""
        if self._task is None:
            self._task = self.hass.async_create_task(self._async_pair())
        if not self._task.done():
            return self.async_show_progress(
                step_id="pair",
                progress_action="pairing",
                progress_task=self._task,
                description_placeholders={"name": self._entry.title},
            )
        paired = self._task.result()
        self._task = None
        return self.async_show_progress_done(
            next_step_id="done" if paired else "failed"
        )

    async def _async_pair(self) -> bool:
        data = self._entry.runtime_data.inkbird_data
        data.request_pairing()
        paired = asyncio.Event()

        def _check() -> None:
            if data.settings_available:
                paired.set()

        unsubscribe = data.subscribe_settings(_check)
        try:
            async with asyncio.timeout(PAIR_WAIT):
                await paired.wait()
        except TimeoutError:
            data.request_pairing(False)
            return False
        finally:
            unsubscribe()
        return True

    async def async_step_done(
        self, user_input: dict[str, Any] | None = None
    ) -> data_entry_flow.FlowResult:
        """Paired."""
        return self.async_create_entry(data={})

    async def async_step_failed(
        self, user_input: dict[str, Any] | None = None
    ) -> data_entry_flow.FlowResult:
        """Not paired."""
        return self.async_abort(reason="not_paired")


async def async_create_fix_flow(
    hass: HomeAssistant, issue_id: str, data: dict[str, Any] | None
) -> RepairsFlow:
    """Create the pairing flow."""
    assert data is not None
    entry = hass.config_entries.async_get_entry(data["entry_id"])
    assert entry is not None
    return PairingRepairFlow(entry)
