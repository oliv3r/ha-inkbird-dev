# INKBIRD (dev)

Test build of Home Assistant's built-in `inkbird` integration (from core
2026.12.4) that overrides it with a patched
[inkbird-ble](https://github.com/oliv3r/inkbird-ble/tree/idt34-login):

- IDT-34c-B: performs the `fb`/`fc` login on `ff02` so the unit streams probe
  temperatures instead of only reporting battery
  ([inkbird-ble#266](https://github.com/Bluetooth-Devices/inkbird-ble/issues/266)).
- Adds a Bluetooth discovery matcher for `IDT-34c-B`.

Install through the Marketplace as a custom integration repository, restart
Home Assistant, and existing INKBIRD config entries use this version. Remove it
to fall back to the built-in integration.
