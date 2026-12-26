# Star Citizen cockpit displays (ESPHome, LVGL)

ESPHome configs for Guition's ESP32-P4 touch panels (ESP32-C6 for Wi-Fi), showing Star
Citizen telemetry published by [sc-telemetry-bridge](https://github.com/jsenecal/sc-telemetry-bridge). They read the bridge's
retained MQTT topics directly, so they work without Home Assistant.

Built against the bridge's MQTT contract as of **v0.1** (topics and field ids in its
[PLAN.md, section 4](https://github.com/jsenecal/sc-telemetry-bridge/blob/main/PLAN.md#4-mqtt-contract)). Home Assistant
manages the display itself (backlight, co-processor firmware) through the ESPHome API.

| Device file | Board | Screen | Layout |
|---|---|---|---|
| `sc-cockpit-7in.yaml` | JC1060P470 | 7", 1024x600 | full, landscape, six pages |
| `sc-cockpit-10in.yaml` | JC8012P4A1 | 10.1", 1280x800 (panel turned to landscape) | complete HUD, three pages |
| `sc-cockpit-4in.yaml` | JC4880P443 | 4.3", 480x800 | compact, portrait |

## Screenshots

Rendered from the screen files on a PC (see [Screenshots](#updating-the-screenshots) below), with
made-up values. The pages are a work in progress: they change as the screens get used and
improved, and the screenshots follow.

**7"**: flight, quantum travel, combat, mining, the emergency modal, driving and on foot.

<p>
<img src="docs/screenshots/7in/page_flight.png" width="49%" alt="7-inch flight page">
<img src="docs/screenshots/7in/page_quantum.png" width="49%" alt="7-inch quantum page">
<img src="docs/screenshots/7in/page_combat.png" width="49%" alt="7-inch combat page">
<img src="docs/screenshots/7in/page_mining.png" width="49%" alt="7-inch mining page">
<img src="docs/screenshots/7in/page_flight_emergency.png" width="49%" alt="7-inch emergency modal">
<img src="docs/screenshots/7in/page_drive.png" width="49%" alt="7-inch driving page">
<img src="docs/screenshots/7in/page_foot.png" width="49%" alt="7-inch on-foot page">
<img src="docs/screenshots/7in/page_offline.png" width="49%" alt="Offline page">
</p>

**10.1"**: flight, driving and on foot. **4.3"**: the cockpit page.

<p>
<img src="docs/screenshots/10in/page_flight.png" width="49%" alt="10-inch flight page">
<img src="docs/screenshots/10in/page_drive.png" width="49%" alt="10-inch driving page">
<img src="docs/screenshots/10in/page_foot.png" width="49%" alt="10-inch on-foot page">
<img src="docs/screenshots/4in/cockpit.png" width="24%" alt="4.3-inch cockpit page">
</p>

## Layouts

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
and IFCS CORE need a long press, so a stray touch can't turn the ship off: the button fills
while held and sends when full, with a pulse of its border; letting go early sends nothing. The
time to hold is `hold_ms` in `common/base.yaml` (800 ms). Vitals and
environment values turn orange or red at the catalog's warning limits.

**Full layout (7"):** the same three pages as the 10.1", chosen the same way, with less on each,
and three focus pages in a spaceship: **combat** for 20 s after a major hit, missile or shield
warning, **quantum** while the drive aligns or travels, and **mining** while the seat is in
mining mode, in that order of priority. A FLIGHT PAGE button leaves combat or quantum until the
situation ends. Every page has a header with the vehicle (or the player on foot), an armistice
badge and the bridge status (in a vehicle, its name without the maker's prefix, which has its
own topic); in a ship, also the operator mode and chips for the HUD and assist
settings that are on (course prediction, advanced HUD and navigation, labels, brake boost, boost without
G-safe), right-aligned next to the link status; a chip that doesn't fit is hidden whole. The
cards of a page share a row grid, so their rows line up.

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
- **Quantum:** destination, a progress bar, ETA and distance in large figures, speed (km/s in
  quantum), quantum fuel, spool and calibration; beside it hull, hydrogen fuel and the pilot's
  vitals, hunger and thirst in large figures. The game drops the shields in quantum travel, so
  this page leaves them out.
- **Combat:** shields and hull, speed, G, boost, health and master mode, the weapons (preset,
  ready guns, decoys, noise), power and weapon tiles, the annunciators; SCM and EMERGENCY.
- **Mining:** the flight data that matters near a rock, power and assist tiles; FLIGHT MODE,
  SCAN MODE, LASER TYPE, MODIFIER and EMERGENCY. The game's telemetry has no mining data
  (laser, rock, cargo) yet.

A panel whose system has no power is veiled (SHIELDS OFFLINE, WEAPONS OFFLINE, SHIP POWER OFF);
power coming on reads POWERING UP and fades in. While HIT or MISL is a major warning, a red frame
flashes around the screen. Hunger and thirst, which have no alert limits, turn orange at 30 and
red at 15. EMERGENCY opens a modal with EJECT, EXIT SEAT, SELF-DESTRUCT and JETTISON CARGO: a
first tap arms the action, a second within 3 s sends it.

**Compact layout:** vehicle name and status, the shield gauge, hull, quantum state and ETA, and
two buttons: GEAR and LIGHTS.

**Page lock (7" and 10.1"):** Home Assistant has an "Auto page" switch and a "Page" select per
screen. With the switch on, the situation picks the page as above; picking a page turns it off
and keeps the screen on that page until it is turned back on. The offline page still shows while
the link is down.

**Wake on connect (every screen):** a "Wake on connect" switch in Home Assistant, on by default.
When the link comes up, a screen whose backlight was turned off lights up, so a screen switched
off between sessions wakes when the game starts. Turning it off while the link is up keeps it
off.

**Offline page (every screen):** shown at boot and when the link is down: after 60 s without
a message, or 60 s of a bridge status other than online. It shows what is missing (Wi-Fi, the
broker, the bridge or the game), the last data received, the last vehicle and the uptime. When
the link returns, the screen goes back to the page for the situation. It is one package,
`common/offline.yaml`, included by every device file.

**Design:** amber on warm black. Amber fill means on, an outline means off or normal, orange is
a caution and red only a major warning. Labels are Rajdhani and big numbers Share Tech Mono
(fetched from Google Fonts at build time). The shield gauge is a ring of four segments, front on
top, back below, left and right at the sides; each fills with its face's level and turns orange
under 50% and red under 25%, with the total in the middle. Colours are in `common/base.yaml`;
every text colour must reach a contrast of 4.5:1 on its background, which
`tools/check_contrast.py` checks in CI.

**Theme colour:** each screen has a "Theme colour" picker in Home Assistant (an RGB light). The
palette is derived from the colour's hue and saturation (`common/theme.h`, generated by
`tools/gen_theme.py`), keeping each colour's brightness, so the contrast holds for any colour;
orange and red keep their meaning. A change shows as the screen redraws, without a restart.

A button fills amber while its state is on in the game (gear deployed, lights on, doors open,
doors locked). "-" means the game has no value (not in a seat, no vehicle).

## Files

- `common/base.yaml`: network, API, OTA and MQTT, plus the colours.
- `boards/`: hardware only (display, touch, backlight, Wi-Fi co-processor).
- `ui/hud.yaml`, `ui/full.yaml`, `ui/compact.yaml`: the screens. Sizes are relative, so a layout fits any
  screen of the same orientation. The device files set the fonts and the arc size.
- `common/offline.yaml`, `common/theme.yaml` (with `common/theme.h`): the offline page and the theme
  colour, shared by every screen.
- `tools/`: the scripts that write the screens (`gen_hud.py` for `ui/hud.yaml`, `gen_ui.py` for the
  other two, `lvgl_common.py` for what they share: state colours, styles, the shield gauge),
  `gen_theme.py` for `common/theme.h`, `check_contrast.py`, and `screenshots/` for the images.
- `docs/screenshots/`: the rendered pages shown above.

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

### Updating the screenshots

The images above are rendered, not photographed: `tools/screenshots/run.sh [7in|10in|4in|all]`
builds each screen as an ESPHome host program (SDL, headless) with the real screen files, plays
the values of `tools/screenshots/scenario.yaml` through the same handlers as the bridge's
messages, and saves every page to `docs/screenshots/<board>/`. It needs SDL2 and a C++ compiler.

**Standing rule:** every change to the screens comes with updated screenshots. Run
`tools/screenshots/run.sh all` and commit, in the same commit as the change, only the images of
the pages that change shows on; discard the others (`git checkout -- docs/screenshots/...`): the
offline page's uptime and the blinking alarm frame differ on every run. When a change adds a
page or a state the scenario doesn't show, add a scene for it.

## The rule

The buttons send a command only when they are tapped. Never make a display (or anything else)
send a command in reaction to telemetry: Star Citizen's Developer Terms forbid automated game
actions. Eject, self-destruct and the other destructive actions are only behind the 7"'s
EMERGENCY modal, which needs a second tap to confirm; the bridge requires `"confirmed": true` for
them, which should only be sent after such a confirmation step or a long press.
