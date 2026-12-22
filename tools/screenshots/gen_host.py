"""Generate an ESPHome host-platform config that screenshots every page of a screen.

The config reuses the device file's substitutions and fonts, the substitutions of
common/base.yaml, and the real packages common/offline.yaml, common/theme.yaml and the UI file,
unchanged. It drops what only the boards have (Wi-Fi, API, OTA, MQTT, the board package) and
shows LVGL on a headless SDL display at the board's resolution. MQTT is replaced by the
external component in components/mqtt_subscribe, which lets the scenario feed payloads to the
same topics the bridge publishes on.

At boot the program plays the scenario (scenario.yaml): the offline page with the link down,
then one scene per page with the link up, saving each page to a BMP in $ESPHOME_SNAPSHOT_DIR,
and exits.

Usage: gen_host.py <board> <build dir>; prints the path of the generated config.
"""

import json
from pathlib import Path
import sys

import yaml

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent

# Resolution as LVGL sees it (after the board's rotation).
BOARDS = {
    "7in": ("sc-cockpit-7in.yaml", 1024, 600),
    "10in": ("sc-cockpit-10in.yaml", 1280, 800),
    "4in": ("sc-cockpit-4in.yaml", 480, 800),
}

# Time for the link check (1 s interval) and the labels to settle, and for LVGL to redraw.
SETTLE_MS = 2500
RENDER_MS = 900


class Tagged:
    """A tagged node (!include, !secret, !lambda...), kept only as its text."""

    def __init__(self, tag, value):
        self.tag = tag
        self.value = value


class Loader(yaml.SafeLoader):
    pass


def _tagged(loader, suffix, node):
    if isinstance(node, yaml.ScalarNode):
        return Tagged(suffix, loader.construct_scalar(node))
    return Tagged(suffix, None)


Loader.add_multi_constructor("!", _tagged)


def load(path):
    with open(path, encoding="utf-8") as f:
        return yaml.load(f, Loader=Loader) or {}


def dump(data):
    return yaml.safe_dump(data, sort_keys=False, default_flow_style=False, width=1000, allow_unicode=True)


def page_ids(ui):
    return [p["id"] for p in ui.get("lvgl", {}).get("pages", []) if isinstance(p, dict) and "id" in p]


def c_str(s):
    return json.dumps(str(s))


def inject_lambda(values):
    lines = [f"id(mqtt_client).inject({c_str('${base}/' + k)}, {c_str(v)});" for k, v in values.items()]
    return "      - lambda: |-\n" + "".join(f"          {line}\n" for line in lines)


def capture(page):
    return (
        f"      - lvgl.page.show: {page}\n"
        f"      - delay: {RENDER_MS}ms\n"
        f"      - lambda: 'ESP_LOGI(\"shots\", \"capturing {page}\");'\n"
        f"      - snapshot.take: {{ filename: {page} }}\n"
    )


# Overlays drawn over a page, captured as an extra shot when the UI file has them:
# (widget id, page shown under it, shot name).
OVERLAYS = [("emg_modal", "page_flight", "page_flight_emergency")]


def overlays(ui_text):
    return [o for o in OVERLAYS if f"id: {o[0]}" in ui_text]


def capture_overlay(widget, shot):
    return (
        f"      - lvgl.widget.show: {widget}\n"
        f"      - delay: {RENDER_MS}ms\n"
        f"      - lambda: 'ESP_LOGI(\"shots\", \"capturing {shot}\");'\n"
        f"      - snapshot.take: {{ filename: {shot} }}\n"
        f"      - lvgl.widget.hide: {widget}\n"
    )


def scene_values(scenario, scene):
    values = dict(scenario.get("common", {}))
    values.update(scene.get("set", {}))
    return values


def script(scenario, pages, extra=()):
    offline = scenario.get("offline", {})
    scenes = scenario.get("scenes", [])
    default = scenes[0]["name"] if scenes else None
    # Each page is shown in the scene that lists it, or in the default scene.
    plan = {s["name"]: [] for s in scenes}
    for page in pages:
        if page == "page_offline":
            continue
        owner = next((s["name"] for s in scenes if page in s.get("pages", [])), default)
        plan[owner].append(page)

    out = "script:\n  - id: take_screenshots\n    then:\n"
    out += "      - delay: 1500ms\n"
    if "page_offline" in pages:
        out += inject_lambda(offline)
        out += f"      - delay: {SETTLE_MS}ms\n"
        out += capture("page_offline")
    for s in scenes:
        if not plan[s["name"]]:
            continue
        out += f"      - lambda: 'ESP_LOGI(\"shots\", \"scene {s['name']}\");'\n"
        out += inject_lambda(scene_values(scenario, s))
        out += f"      - delay: {SETTLE_MS}ms\n"
        for page in plan[s["name"]]:
            out += capture(page)
            for widget, under, shot in extra:
                if under == page:
                    out += capture_overlay(widget, shot)
    out += "      - lambda: 'ESP_LOGI(\"shots\", \"done\"); fflush(stdout); exit(0);'\n"
    return out


def main():
    board, build = sys.argv[1], Path(sys.argv[2]).resolve()
    device_file, width, height = BOARDS[board]
    device = load(REPO / device_file)
    base = load(REPO / "common" / "base.yaml")
    packages = device.get("packages", {})
    ui_path = packages["ui"].value
    ui = load(REPO / ui_path)
    pages = page_ids(load(REPO / packages["offline"].value)) + page_ids(ui)
    scenario = load(HERE / "scenario.yaml")

    build.mkdir(parents=True, exist_ok=True)
    # Includes resolve against the config's directory: point it at the repo's folders.
    for name in ("common", "ui"):
        link = build / name
        if link.is_symlink() or link.exists():
            link.unlink()
        link.symlink_to(REPO / name)

    subs = dict(base.get("substitutions", {}))
    subs.update(device.get("substitutions", {}))

    config = "# Generated by tools/screenshots/gen_host.py: do not edit.\n"
    config += dump({"substitutions": subs})
    config += dump(
        {
            "esphome": {
                "name": "${name}",
                "friendly_name": "${friendly_name}",
                "on_boot": {"priority": -200, "then": [{"script.execute": "take_screenshots"}]},
            },
            "host": {},
            "network": {},
            "logger": {"level": "INFO"},
            "external_components": [
                {"source": {"type": "local", "path": str(HERE / "components")}, "components": ["mqtt_subscribe"]}
            ],
            "mqtt_subscribe": {"id": "mqtt_client"},
            "display": [
                {
                    "platform": "sdl",
                    "id": "screen",
                    "headless": True,
                    "dimensions": {"width": width, "height": height},
                    "update_interval": "never",
                    "auto_clear_enabled": False,
                }
            ],
            "lvgl": {"buffer_size": "100%"},
        }
    )
    config += "packages:\n"
    for key in ("offline", "theme", "ui"):
        config += f"  {key}: !include {packages[key].value}\n"
    config += dump({"font": device.get("font", [])})
    extra = overlays((REPO / ui_path).read_text(encoding="utf-8"))
    config += script(scenario, pages, extra)

    out = build / "host.yaml"
    out.write_text(config, encoding="utf-8")
    shots = pages + [shot for _, under, shot in extra if under in pages]
    (build / "pages.txt").write_text("\n".join(shots) + "\n", encoding="utf-8")
    print(out)


if __name__ == "__main__":
    main()
