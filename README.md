# INKBIRD (temporary IDT-34c-B fix)

> **This is a temporary override.** Remove it as soon as the changes below are
> merged and released in Home Assistant. Home Assistant then falls back to its
> built-in INKBIRD integration, with no further changes needed. It is not
> maintained beyond that point.

This is a copy of Home Assistant's built-in `inkbird` integration (from core
2026.12.4) with two additions for the INKBIRD IDT-34c-B 4-probe BBQ
thermometer:

1. **Login (`fb`/`fc` handshake):** the thermometer only sends probe
   temperatures after a login, and drops the connection after a minute or two
   without one. The built-in integration skips it, so only the battery level
   appears
   ([inkbird-ble#266](https://github.com/Bluetooth-Devices/inkbird-ble/issues/266)).
   This override uses
   [a patched inkbird-ble](https://github.com/oliv3r/inkbird-ble/tree/idt34-login)
   that does the same login as the official app.
2. **Bluetooth auto-detection:** the built-in integration has no discovery rule
   for `IDT-34c-B`, so Home Assistant never offers it as a discovered device.
   This override adds one.

It also drops the two probe slots the 4-port unit never uses (5 and 6), and
adds the unit's settings as entities while it is connected:

- **Display unit** (°C/°F, display only; readings are always reported in °C)
- **Sound** (the buzzer; the app calls this "Mute")
- **Display brightness** (1-100 %, scaled onto the unit's 99 levels)
- **Probe 1-4 high alarm** and **low alarm** (disabled by default): the unit
  beeps when a probe passes it. Set 0 to turn an alarm off.
- **Stop alarm** button (all probes), plus **Probe 1-4 stop alarm** buttons
  (disabled by default)
- **Probe 1-4 calibration** (±7 °C, added to the readings)
- **Logging** switch for the unit's own temperature log (the LOG icon).
  Turning it off clears the unit's clock, which also stops its probe timers.
- **Pairing** when adding the unit: press its power button while the BL
  indicator blinks to confirm it is yours, as in the official app. If the unit
  does not answer you can attempt to continue without pairing, which current
  firmware still allows.

All of these will be proposed upstream (to inkbird-ble and home-assistant/core)
once they are confirmed working.

## Install

1. In the Marketplace, add `https://github.com/oliv3r/ha-inkbird-dev` as a
   custom repository of type **Integration**, then install it.
2. Restart Home Assistant. Existing INKBIRD entries switch to this version.

## Remove

Uninstall it from the Marketplace and restart Home Assistant.
