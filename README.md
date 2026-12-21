# Star Citizen cockpit displays (ESPHome, LVGL)

ESPHome configs for Guition's ESP32-P4 touch panels (ESP32-C6 for Wi-Fi), showing Star
Citizen telemetry published by [sc-telemetry-bridge](https://github.com/jsenecal/sc-telemetry-bridge). They read the bridge's
retained MQTT topics directly, so they work without Home Assistant.

Built against the bridge's MQTT contract as of **v0.1** (topics and field ids in its
[PLAN.md, section 4](https://github.com/jsenecal/sc-telemetry-bridge/blob/main/PLAN.md#4-mqtt-contract)). Home Assistant
manages the display itself (backlight, co-processor firmware) through the ESPHome API.

| Device file | Board | Screen | Layout |
|---|---|---|---|
| `sc-cockpit-7in.yaml` | JC1060P470 | 7", 1024x600 | full, landscape, three pages |
| `sc-cockpit-10in.yaml` | JC8012P4A1 | 10.1", 1280x800 (panel turned to landscape) | complete HUD, three pages |
| `sc-cockpit-4in.yaml` | JC4880P443 | 4.3", 480x800 | compact, portrait |

**Complete HUD (10.1"):** nearly every field of the SDK catalog, on three pages chosen
automatically from the telemetry:

- **Flight** (seated in a spaceship): flight instruments, shields and hull, quantum travel and
  fuels, pilot vitals; IFCS, power, systems and weapons tiles; warnings; FLIGHT READY, MODE,
  QUANTUM, ATC and DOCKING buttons.
- **Driving** (seated in a ground vehicle, grav-lev or boat): speed, heading, fuel, boost,
  shields and hull, vitals; power, systems and weapons tiles; warnings.
- **On foot** (walking, EVA, or anything else): large health and oxygen, all vitals, the
  environment (gravity, pressure, temperature, radiation, breathable air), location,
  jurisdiction, CrimeStat and wallet; HELMET, FLASHLIGHT, VISOR WIPE, MOBIGLAS and STARMAP
  buttons.

Every page has a header with the ship, location, jurisdiction, an armistice badge, CrimeStat,
aUEC and the bridge status. Status tiles are filled amber when on, outlined when off, dark amber
while moving (gear, VTOL), and dark when not installed or without a value. Tiles for toggleable systems are
also buttons that send the toggle action the SDK field catalog gives for that field; PWR ALL
and IFCS CORE need a long press, so a stray touch can't turn the ship off. Vitals and
environment values turn orange or red at the catalog's warning limits.

**Full layout (7"):** the same three pages as the 10.1", chosen the same way, with less on each.
Every page has a header with the vehicle (or the player on foot), an armistice badge and the
bridge status.

- **Flight:** four panels: the shield gauge with hull, flight (speed, altitude, radar altitude,
  vertical speed, heading, G), quantum (state, destination, ETA, fuel, calibration) and the
  pilot's vitals (coloured at the catalog's limits); a row of IFCS tiles and a row of power and
  systems tiles that toggle their system when tapped (long press for PWR ALL and CORE; GEAR and
  VTOL blink while moving); the ten annunciators (outlined when nominal, amber minor, red
  major); six buttons: FLIGHT READY, MODE (shows the master mode), QUANTUM, DOORS, LOCKS, ATC.
- **Driving:** the shield gauge with hull, the vehicle (speed, heading, fuel, boost), vitals and
  location (system, jurisdiction, CrimeStat); power tiles, systems tiles (lights, doors, locks,
  light amplification, boost) and the annunciators.
- **On foot:** large health and oxygen with the other vitals, the environment, and location
  with CrimeStat and wallet; HELMET, FLASHLIGHT, VISOR WIPE, MOBIGLAS and STARMAP buttons.

**Compact layout:** vehicle name and status, the shield gauge, hull, quantum state and ETA, and
two buttons: GEAR and LIGHTS.

**Offline page (every screen):** shown at boot and when the link is down: after 60 s without
a message, or 60 s of a bridge status other than online. It shows what is missing (Wi-Fi, the
broker, the bridge or the game), the last data received, the last vehicle and the uptime. When
the link returns, the screen goes back to the page for the situation. It is one package,
`common/offline.yaml`, included by every device file.

**Design:** amber on warm black. Amber fill means on, an outline means off or normal, orange is
a caution and red only a major warning. Labels are Rajdhani and big numbers Share Tech Mono
(fetched from Google Fonts at build time). The shield gauge is a ring of four segments, front on
top, back below, left and right at the sides; each fills with its face's level and turns orange
under 50% and red under 25%, with the total in the middle. Colours are in `common/base.yaml`.

A button fills amber while its state is on in the game (gear deployed, lights on, doors open,
doors locked). "-" means the game has no value (not in a seat, no vehicle).

## Files

- `common/base.yaml`: network, API, OTA and MQTT, plus the colours.
- `boards/`: hardware only (display, touch, backlight, Wi-Fi co-processor).
- `ui/hud.yaml`, `ui/full.yaml`, `ui/compact.yaml`: the screens. Sizes are relative, so a layout fits any
  screen of the same orientation. The device files set the fonts and the arc size.
- `tools/`: the scripts that write the screens (`gen_hud.py` for `ui/hud.yaml`, `gen_ui.py` for the
  other two, `lvgl_common.py` for what they share: state colours, styles, the shield gauge).

## Setup

1. ESPHome is pinned in `mise.toml`: `mise install`.
2. `cp secrets.example.yaml secrets.yaml` and fill it in. The displays share one broker user;
   on EMQX, give it these rules: subscribe `sc/#`, publish `sc/cmd/trigger`, publish
   `sc-display/#`.
3. Connect the board over USB-C and run `esphome run sc-cockpit-7in.yaml` (or `-10in`, `-4in`).
   After that, updates go over Wi-Fi.
4. Add the display in Home Assistant (it is discovered over the ESPHome API, with the
   `api_key`). Install the "Wi-Fi co-processor firmware" update if it offers one: the C6's
   firmware must match ESPHome's.
5. For the buttons, set `SCB_ENABLE_COMMANDS=true` on the bridge and enable trigger actions in
   the game's telemetry options.

Each command is sent with `source` set to `<device name>/<button>` (for example
`sc-cockpit-7in/gear`), and the bridge logs it. If the bridge uses another base topic, set
`base` under `substitutions` in the device file.

## Board revisions

- **JC1060P470:** boards with "V2" after the material number (2026 batches) need
  `display_model: JC1060P470-V2` in the device file's substitutions. The wrong model gives a
  white or noisy screen.
- **JC8012P4A1:** batch 2624 or later needs `display_model: JC8012P4A1-V2`. The wrong model shows
  horizontal lines. Set `rotation: "270"` if the image is upside down for how it is mounted.
- **Older ESP32-P4 chips:** if flashing reports `ESP32-P4 (revision v1.x)`, build with
  `esphome -s engineering_sample true run sc-cockpit-7in.yaml`, or set
  `engineering_sample: "true"` in the device file's substitutions.

Pins come from Guition's demo code and the community configs of
[agillis/esphome-modular-lvgl-buttons](https://github.com/agillis/esphome-modular-lvgl-buttons)
(MIT).

## Changing the screens

`ui/hud.yaml`, `ui/full.yaml` and `ui/compact.yaml` are plain ESPHome YAML: edit them directly. To add a value,
subscribe to its topic (`sc/state/<field_id>`, field ids in the bridge's
[PLAN.md section 4](https://github.com/jsenecal/sc-telemetry-bridge/blob/main/PLAN.md#4-mqtt-contract) and the SDK catalog) and update a widget from it.

The screens were generated by the scripts in `tools/`, which avoid repeating the same blocks by
hand. For a change that touches many widgets, edit the script and run it
(`python3 tools/gen_hud.py`); it overwrites the YAML, so carry over any hand edits first.

## The rule

The buttons send a command only when they are tapped. Never make a display (or anything else)
send a command in reaction to telemetry: Star Citizen's Developer Terms forbid automated game
actions. Eject, self-destruct and the other destructive actions are deliberately left off; if
you add one, the bridge requires `"confirmed": true`, which should only be sent after a long
press or a confirmation step.
