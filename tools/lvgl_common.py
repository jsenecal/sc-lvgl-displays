"""Shared by the screen generators: design E's state colours and the four-face shield gauge.

Design E ("amber glass"): amber on warm black. Amber fill means on, an outline means off or
normal, orange is a caution, red only a major warning. The palette itself is in
common/base.yaml.
"""

# State -> (background, border, text) colour substitutions.
STATES = {
    "on": ("c_accent", "c_accent", "c_ink"),
    "off": ("c_panel", "c_frame", "c_muted"),
    "key": ("c_panel", "c_key", "c_text"),
    "moving": ("c_move", "c_accent", "c_text"),
    "na": ("c_void", "c_dim", "c_faint"),
    "nominal": ("c_panel", "c_frame", "c_text"),
    "minor": ("c_accent", "c_accent", "c_ink"),
    "major": ("c_bad", "c_bad", "c_ink"),
}


def paint(widget_id, cases, default):
    """lvgl.widget.update colouring a tile or button from the topic value `x`.

    cases: list of (C++ condition, state); default: the state when none match.
    """
    out = f"""      - lvgl.widget.update:
          id: {widget_id}
"""
    for i, prop in enumerate(("bg_color", "border_color", "text_color")):
        body = "".join(
            f"\n            if ({cond}) return theme_color(${{{STATES[state][i]}}});"
            for cond, state in cases
        )
        out += f"""          {prop}: !lambda |-{body}
            return theme_color(${{{STATES[default][i]}}});
"""
    return out


# Blinking: a widget whose system is moving (gear deploying, VTOL retracting) alternates
# between the moving colours and its resting colours. Each such widget keeps a flag that its
# topic sets; one interval flips the phase and repaints the flagged widgets.
MOVING = ("DEPLOYING", "RETRACTING")
BLINKERS = []  # (widget_id, resting state)


def _colours(widget_id, state):
    return f"""          - lvgl.widget.update:
              id: {widget_id}
              bg_color: !lambda 'return theme_color(${{{STATES[state][0]}}});'
              border_color: !lambda 'return theme_color(${{{STATES[state][1]}}});'
              text_color: !lambda 'return theme_color(${{{STATES[state][2]}}});'
"""


def blink_paint(widget_id, cases, default, rest="off"):
    """paint(), plus blinking while the value is DEPLOYING or RETRACTING (painted "moving")."""
    BLINKERS.append((widget_id, rest))
    cond = " || ".join(f'x == "{v}"' for v in MOVING)
    return f"""      - lambda: 'id(mv_{widget_id}) = ({cond});'
""" + paint(widget_id, cases + [(cond, "moving")], default)


def blink_yaml(period="400ms", extra_globals="", extra_steps=""):
    """The globals and the interval for every widget registered by blink_paint(). A screen's
    other globals (`extra_globals`, list items) go in the same block: a file has one, and so do
    other actions on the blink (`extra_steps`, run after the phase flips)."""
    if not BLINKERS and not extra_steps:
        return f"\nglobals:\n{extra_globals}" if extra_globals else ""
    flags = extra_globals + "".join(f"""  - id: mv_{w}
    type: bool
    initial_value: "false"
""" for w, _ in BLINKERS)
    steps = "".join(f"""      - if:
          condition:
            lambda: 'return id(mv_{w});'
          then:
            - if:
                condition:
                  lambda: 'return id(blink_phase);'
                then:
{indent_(_colours(w, "moving"), 8)}                else:
{indent_(_colours(w, rest), 8)}""" for w, rest in BLINKERS)
    return f"""
globals:
  - id: blink_phase
    type: bool
    initial_value: "false"
{flags}
interval:
  - interval: {period}
    then:
      - lambda: 'id(blink_phase) = !id(blink_phase);'
{steps}{extra_steps}"""


# Alarm frame: while a hit or an incoming missile is a major warning (ann_hit, ann_misl), a red
# frame flashes around the screen's edge with the blink, on every page but the offline one.
ALARMS = ("hit", "misl")


# The frame: a thin red strip along each edge of the screen, each with a soft shadow. The half
# of the shadow past the screen's edge is cut off, which leaves a smooth glow fading inward
# (LVGL has no inner shadow). (align, width, height) of each strip.
ALARM_EDGES = [("TOP_MID", "100%", 3), ("BOTTOM_MID", "100%", 3), ("LEFT_MID", 3, "100%"), ("RIGHT_MID", 3, "100%")]


def alarm_frame(frame_id):
    """The frame widget, drawn over a page and letting taps through."""
    edges = "".join(f"""    - obj:
        align: {align}
        width: {w}
        height: {h}
        bg_color: ${{c_bad}}
        bg_opa: COVER
        border_width: 0
        radius: 0
        shadow_color: ${{c_bad}}
        shadow_width: 28
        shadow_spread: 2
        shadow_opa: 70%
        clickable: false
        scrollable: false
""" for align, w, h in ALARM_EDGES)
    return f"""- obj:
    id: {frame_id}
    hidden: true
    align: TOP_LEFT
    width: 100%
    height: 100%
    bg_opa: TRANSP
    border_width: 0
    radius: 0
    pad_all: 0
    clickable: false
    scrollable: false
    widgets:
{edges}"""


def alarm_actions(field):
    """Actions for ann_<field>: remember whether it is a major warning."""
    return f"""      - lambda: 'id(alarm_{field}) = x.rfind("MAJOR", 0) == 0;'
"""


ALARM_GLOBALS = "".join(f"""  - id: alarm_{a}
    type: bool
    initial_value: "false"
""" for a in ALARMS)


def alarm_steps(frame_ids):
    """Interval actions flashing the frames with the blink phase while an alarm is on."""
    cond = " || ".join(f"id(alarm_{a})" for a in ALARMS)
    show = "".join(f"            - lvgl.widget.show: {f}\n" for f in frame_ids)
    hide = "".join(f"            - lvgl.widget.hide: {f}\n" for f in frame_ids)
    return f"""      - if:
          condition:
            lambda: 'return ({cond}) && id(blink_phase);'
          then:
{show}          else:
{hide}"""


def indent_(text, n):
    pad = " " * n
    return "".join(pad + line if line.strip() else line for line in text.splitlines(True))


def ann_paint(tile_id):
    """Annunciator: outline when nominal, amber when minor, red when major."""
    return paint(
        tile_id,
        [('x == "NOMINAL"', "nominal"), ('x.rfind("MINOR", 0) == 0', "minor"), ('x.rfind("MAJOR", 0) == 0', "major")],
        "na",
    )


def flag_paint(tile_id, on_values=("ON",), moving=()):
    """Status tile: amber when on, blinking while moving, dark when not installed."""
    cases = [(" || ".join(f'x == "{v}"' for v in on_values), "on"),
             ('x == "NOT_INSTALLED" || x == "none"', "na")]
    if moving:
        return blink_paint(tile_id, cases, "off")
    return paint(tile_id, cases, "off")


# Shield gauge: four 86-degree segments (front on top, then right, back, left; LVGL angles run
# clockwise from 3 o'clock), each filling with its face's level. The total sits in the middle.
FACES = [("front", "f", 227), ("right", "r", 317), ("back", "b", 47), ("left", "l", 137)]


def _segment(prefix, letter, value_expr):
    """lvgl.arc.update filling a face's segment from the C++ expression `value_expr` (a string)."""
    return f"""- lvgl.arc.update:
    id: {prefix}arc_s{letter}
    value: !lambda 'return parse_number<float>({value_expr}).value_or(0);'
    indicator:
      arc_color: !lambda |-
        float v = parse_number<float>({value_expr}).value_or(0);
        if (v < 25) return theme_color(${{c_bad}});
        if (v < 50) return theme_color(${{c_warn}});
        return theme_color(${{c_accent}});
"""


def _absent(sensor_id):
    return f'id({sensor_id}).state == "none" || id({sensor_id}).state.empty()'


def face_update(prefix, letter, total_id):
    """Actions for a shield face topic. Ships report 1 face (bubble), 2 (front/back) or 4: a face
    the ship doesn't have draws at the overall level (`total_id`, the shields text sensor) with no
    label, so a bubble shield shows as a full ring."""
    sep = "\\n" if letter in "lr" else " "
    seg_face = indent_(_segment(prefix, letter, "x"), 12)
    seg_total = indent_(_segment(prefix, letter, f"id({total_id}).state"), 12)
    return f"""      - if:
          condition:
            lambda: 'return x == "none";'
          then:
{seg_total}          else:
{seg_face}      - lvgl.label.update:
          id: {prefix}lbl_s{letter}
          text: !lambda 'return x == "none" ? std::string("") : std::string("{letter.upper()}{sep}") + x;'
"""


def total_update(prefix, face_ids):
    """Actions for the overall shield topic: segments of absent faces follow it.

    face_ids: letter -> the face's text sensor id.
    """
    out = ""
    for _, letter, _ in FACES:
        out += f"""      - if:
          condition:
            lambda: 'return {_absent(face_ids[letter])};'
          then:
{indent_(_segment(prefix, letter, "x"), 12)}"""
    return out


def shield_gauge(prefix="", size="${arc_size}", width=16):
    """The gauge widgets: a square of `size` holding four arcs, the total and the face labels."""
    arcs = "".join(f"""    - arc:
        id: {prefix}arc_s{letter}
        align: CENTER
        width: 100%
        height: 100%
        rotation: {rot}
        start_angle: 0
        end_angle: 86
        min_value: 0
        max_value: 100
        value: 0
        adjustable: false
        clickable: false
        bg_opa: TRANSP
        arc_width: {width}
        arc_color: ${{c_dim}}
        arc_rounded: false
        indicator:
          arc_width: {width}
          arc_color: ${{c_accent}}
          arc_rounded: false
        knob:
          bg_opa: TRANSP
          pad_all: 0
""" for _, letter, rot in FACES)
    inset = width + 8
    # L and R sit outside the ring, at the sides, on two lines; F and B inside, top and bottom.
    return f"""- obj:
    width: 100%
    height: {size}
    bg_opa: TRANSP
    border_width: 0
    pad_all: 0
    scrollable: false
    widgets:
    - obj:
        width: {size}
        height: {size}
        align: CENTER
        bg_opa: TRANSP
        border_width: 0
        pad_all: 0
        scrollable: false
        widgets:
{indent_(arcs, 4)}        - label: {{ id: {prefix}lbl_shields, align: CENTER, text: "-", text_font: ${{font_mid}}, text_color: ${{c_text}} }}
        - label: {{ id: {prefix}lbl_sf, align: TOP_MID, y: {inset}, text: "F -", text_color: ${{c_text}} }}
        - label: {{ id: {prefix}lbl_sb, align: BOTTOM_MID, y: -{inset}, text: "B -", text_color: ${{c_text}} }}
    - label: {{ id: {prefix}lbl_sl, align: LEFT_MID, text: "L\\n-", text_align: CENTER, text_color: ${{c_text}} }}
    - label: {{ id: {prefix}lbl_sr, align: RIGHT_MID, text: "R\\n-", text_align: CENTER, text_color: ${{c_text}} }}
"""


# Styles shared by every screen. A framed panel, a frameless box, a tile and a command button.
STYLES = """  style_definitions:
    - id: panel
      bg_color: ${c_panel}
      bg_opa: COVER
      border_color: ${c_frame}
      border_width: 1
      radius: 6
      pad_all: 10
      pad_top: ${legend_pad}
      pad_row: 6
      pad_column: 8
    - id: bare
      bg_opa: TRANSP
      border_width: 0
      pad_all: 0
      pad_row: 8
      pad_column: 8
    - id: tile
      bg_color: ${c_void}
      bg_opa: COVER
      border_color: ${c_dim}
      border_width: 1
      radius: 4
      pad_all: 0
      text_color: ${c_faint}
    - id: cmd_button
      bg_color: ${c_panel}
      bg_opa: COVER
      border_color: ${c_key}
      border_width: 1
      radius: 6
      pad_left: 4
      pad_right: 4
      shadow_width: 0
      text_color: ${c_text}
  theme:
    button:
      shadow_width: 0
      checked:
        bg_color: ${c_accent}
        border_color: ${c_accent}
        text_color: ${c_ink}
"""


# The bridge publishes speed in km/h (the SDK catalog's unit); the screens show m/s, as the
# game's cockpit does, and km/s from 10 km/s up (quantum travel), where m/s runs to 8 digits.
SPEED_MS = """auto v = parse_number<float>(x);
if (!v.has_value()) return std::string("-");
float ms = *v / 3.6f;
char buf[24];
if (ms >= 10000) snprintf(buf, sizeof(buf), "%.0f km/s", ms / 1000);
else snprintf(buf, sizeof(buf), "%.0f m/s", ms);
return std::string(buf);"""


def speed_text(label_id):
    body = "".join("            " + line + "\n" for line in SPEED_MS.splitlines())
    return f"""      - lvgl.label.update:
          id: {label_id}
          text: !lambda |-
{body}"""


def title(text):
    """Marks a panel's title: the first line of a panel body. The panel helpers turn it into a
    legend (see legend_wrap)."""
    return f"@legend {text}\n"


def split_title(body):
    """(title or None, rest of the body)."""
    if body.startswith("@legend "):
        first, rest = body.split("\n", 1)
        return first[len("@legend "):], rest
    return None, body


def legend_wrap(text, panel, grow, size, veil_=""):
    """A panel whose title sits on its top frame line, like a legend. The title is the panel's
    sibling, drawn after it in a frameless wrapper, because LVGL clips a child at its parent's
    edge. The wrapper's pad_top (${legend_gap}, half the label line) leaves room for the half
    above the line; the title's background (page colour above the line, panel colour below)
    breaks the frame. `panel` is the panel's YAML, filling the wrapper; `veil_`, if given, is a
    veil() drawn over it, under the title."""
    return f"""- obj:
    styles: bare
    flex_grow: {grow}
    {size}
    scrollable: false
    pad_top: ${{legend_gap}}
    widgets:
{indent_(panel + veil_, 4)}    - label: {{ text: "{text}", text_color: ${{c_accent}}, floating: true, align: TOP_LEFT, x: 10, y: ${{legend_y}}, pad_left: 6, pad_right: 6, pad_top: 0, pad_bottom: 0, bg_opa: COVER, bg_color: ${{c_bg}}, bg_grad_color: ${{c_panel}}, bg_grad_dir: VER, bg_main_stop: 128, bg_grad_stop: 128 }}
"""


def veil(veil_id, text):
    """A dark veil over a panel whose system has no power ("SHIELDS OFFLINE"), hidden until its
    group's actions (veil_wiring) show it. It also takes the taps meant for what it covers."""
    return f"""- obj:
    id: {veil_id}
    hidden: true
    align: TOP_LEFT
    width: 100%
    height: 100%
    radius: 6
    bg_color: ${{c_bg}}
    bg_opa: 85%
    border_color: ${{c_frame}}
    border_width: 1
    pad_all: 0
    scrollable: false
    widgets:
    - label: {{ id: {veil_id}_txt, text: "{text}", align: CENTER, width: 90%, long_mode: WRAP, text_align: CENTER, text_font: ${{font_mid}}, text_color: ${{c_muted}} }}
"""


POWER_UP_TEXT = "POWERING UP"


def veil_wiring(groups):
    """The veils of a screen, by power topic: {topic: (C++ condition on x for "no power",
    [(veil id, text)])}. Returns (actions by topic, globals, animations).

    Power coming on ("ON") reads POWERING UP, then the veils fade out; power going off fades
    them in. The bridge re-sends every value, so each group remembers whether its veils are
    shown and only animates on a change. Any other value (no vehicle, not installed) hides them
    at once."""
    actions, globals_, anims = {}, "", ""
    for topic, (cond, veils) in groups.items():
        g = topic.split("/")[-1]
        ids = [v for v, _ in veils]
        texts = "".join(f"""  - lvgl.label.update:
      id: {v}_txt
      text: "{t}"
""" for v, t in veils)
        up_texts = "".join(f"""  - lvgl.label.update:
      id: {v}_txt
      text: "{POWER_UP_TEXT}"
""" for v in ids)
        opa = lambda value: "".join(f"""  - lvgl.widget.update:
      id: {v}
      opa: {value}
""" for v in ids)
        show = "".join(f"  - lvgl.widget.show: {v}\n" for v in ids)
        hide = "".join(f"  - lvgl.widget.hide: {v}\n" for v in ids)
        actions[topic] = f"""      - if:
          condition:
            lambda: 'return {cond};'
          then:
            - if:
                condition:
                  lambda: 'return !id(veil_on_{g}) || id(veil_lifting_{g});'
                then:
                  - lvgl.animation.stop: veil_up_{g}
                  - lambda: 'id(veil_on_{g}) = true; id(veil_lifting_{g}) = false;'
{indent_(texts + opa("0%") + show, 16)}                  - lvgl.animation.start: veil_down_{g}
          else:
            - if:
                condition:
                  lambda: 'return x == "ON" && id(veil_on_{g}) && !id(veil_lifting_{g});'
                then:
                  - lambda: 'id(veil_lifting_{g}) = true;'
{indent_(up_texts, 16)}                  - lvgl.animation.start: veil_up_{g}
                else:
                  - if:
                      condition:
                        lambda: 'return x != "ON" && id(veil_on_{g});'
                      then:
                        - lvgl.animation.stop: veil_up_{g}
                        - lambda: 'id(veil_on_{g}) = false; id(veil_lifting_{g}) = false;'
{indent_(hide + opa("100%") + texts, 22)}"""
        globals_ += "".join(f"""  - id: veil_{k}_{g}
    type: bool
    initial_value: "false"
""" for k in ("on", "lifting"))
        fade = lambda frm, to: "".join(f"""      - id: {v}
        opa: {{ from: {frm}, to: {to} }}
""" for v in ids)
        anims += f"""    - id: veil_down_{g}
      duration: 400ms
      widgets:
{fade("0%", "100%")}    - id: veil_up_{g}
      duration: 1500ms
      timing: ease_in
      widgets:
{fade("100%", "0%")}      on_stop:
        - if:
            condition:
              lambda: 'return id(veil_lifting_{g});'
            then:
              - lambda: 'id(veil_on_{g}) = false; id(veil_lifting_{g}) = false;'
{indent_(hide + opa("100%") + texts, 12)}"""
    return actions, globals_, ("  animations:\n" + anims) if anims else ""


# The offline page (common/offline.yaml) is fed from the screen's subscriptions: every message
# stamps last_rx, the bridge status and the vehicle name are kept for the page.
def link_hooks(topic):
    """Actions for the start of a topic's on_value."""
    out = "      - lambda: 'id(last_rx) = millis();'\n"
    if topic == "bridge/status":
        out += "      - lambda: 'id(link_status) = x;'\n"
    if topic == "state/veh_name":
        out += "      - lambda: 'if (x != \"none\") id(last_vehicle) = x;'\n"
    return out


def choose_page_yaml(rule, comment, lock=None):
    """The script choose_page: page_offline while the link is down (common/offline.yaml), else
    `rule` (actions, unindented). Changing page is a display update only.

    lock: [(name, page id)] adds an "Auto page" switch and a "Page" select in Home Assistant:
    with the switch off, the screen stays on the selected page (the offline page still shows
    while the link is down). Picking a page turns the switch off."""
    if lock:
        picked = "".join(f"""- if:
    condition:
      lambda: 'return id(page_pick).current_option() == "{name}";'
    then:
      - lvgl.page.show: {page}
""" for name, page in lock)
        rule = f"""- if:
    condition:
      lambda: 'return id(page_auto).state;'
    then:
{indent_(rule, 6)}    else:
{indent_(picked, 6)}"""
    out = f"""
# Page choice, a display update only (nothing is sent to the game): no link -> offline;
{comment}
script:
  - id: choose_page
    then:
      - if:
          condition:
            lambda: 'return !id(link_up);'
          then:
            - lvgl.page.show: page_offline
          else:
{indent_(rule, 12)}"""
    return out


def page_lock_yaml(lock):
    """The Home Assistant controls of choose_page_yaml's lock. Restoring the select at boot
    must not turn the switch off, hence the uptime check."""
    options = "".join(f"      - \"{name}\"\n" for name, _ in lock)
    return f"""
# Home Assistant: "Auto page" on lets the situation pick the page; off locks the screen to "Page".
switch:
  - platform: template
    id: page_auto
    name: Auto page
    icon: mdi:page-next-outline
    optimistic: true
    restore_mode: RESTORE_DEFAULT_ON
    on_turn_on:
      - script.execute: choose_page
    on_turn_off:
      - script.execute: choose_page

select:
  - platform: template
    id: page_pick
    name: Page
    icon: mdi:monitor-dashboard
    optimistic: true
    restore_value: true
    options:
{options}    on_value:
      - if:
          condition:
            lambda: 'return millis() > 10000;'
          then:
            - switch.turn_off: page_auto
      - script.execute: choose_page
"""


def link_status_paint(label_id, dot_id=None, src="x"):
    """Actions showing a bridge status (common/link_status.h) on a label, and on a dot if given:
    LINK OK muted with an amber dot, a caution in orange, AUTH FAILED in red."""
    level = f"link_level({src})"
    text_colour = (f"return {level} == 0 ? theme_color(${{c_muted}}) : {level} == 1 ? "
                   f"theme_color(${{c_warn}}) : theme_color(${{c_bad}});")
    out = f"""      - lvgl.label.update:
          id: {label_id}
          text: !lambda 'return link_text({src});'
          text_color: !lambda '{text_colour}'
"""
    if dot_id:
        dot_colour = text_colour.replace("${c_muted}", "${c_accent}", 1)
        out += f"""      - lvgl.widget.update:
          id: {dot_id}
          bg_color: !lambda '{dot_colour}'
"""
    return out


def link_dot(dot_id):
    """The small round light before the header's link status."""
    return (f"- obj: {{ id: {dot_id}, width: 10, height: 10, radius: 5, pad_all: 0, border_width: 0, "
            "bg_opa: COVER, bg_color: ${c_warn}, scrollable: false }\n")


# ---- value formatting, shared by every screen -------------------------------------------------

def number(label_id, suffix="", whole=False):
    """lvgl.label.update showing a value without a zero decimal part (100.0 -> 100, 1.00 -> 1,
    36.5 stays), followed by `suffix`; "none" shows as "-". Text values pass through.
    whole: round to a whole number (large figures)."""
    tail = f' + "{suffix}"' if suffix else ""
    rounding = """
            auto n = parse_number<float>(x);
            if (n.has_value()) return to_string((int) roundf(*n))""" + tail + ";" if whole else ""
    return f"""      - lvgl.label.update:
          id: {label_id}
          text: !lambda |-
            if (x == "none") return std::string("-");{rounding}
            std::string v = x;
            if (v.find('.') != std::string::npos && v.find_first_not_of("-0123456789.") == std::string::npos) {{
              while (v.back() == '0') v.pop_back();
              if (v.back() == '.') v.pop_back();
            }}
            return v{tail};
"""


# Fields read as a yes/no question rather than a switch.
YES_NO = {"breathable"}
YES_NO_EXPR = 'if (x == "ON") return std::string("YES"); if (x == "OFF") return std::string("NO"); return x == "none" ? std::string("-") : x;'


def clean_text(label_id):
    """A name, with non-breaking spaces made plain and anything but printable ASCII trimmed
    from both ends: the game's strings can carry a symbol the font lacks, drawn as a box."""
    return f"""      - lvgl.label.update:
          id: {label_id}
          text: !lambda |-
            if (x == "none") return std::string("-");
            std::string v = x;
            for (size_t i; (i = v.find("\\xC2\\xA0")) != std::string::npos;) v.replace(i, 2, " ");
            auto bad = [](char c) {{ return (unsigned char) c <= 0x20 || (unsigned char) c >= 0x7F; }};
            while (!v.empty() && bad(v.front())) v.erase(0, 1);
            while (!v.empty() && bad(v.back())) v.pop_back();
            return v.empty() ? std::string("-") : v;
"""


# Vitals that count down and have no alert topic (the catalog gives them no limits): hunger
# and thirst fall over time and refill by eating and drinking. (warning, danger) limits, at or
# below which the value turns orange, then red.
LOW_LIMITS = {"hunger": (30, 15), "thirst": (30, 15)}


def low_colour(field, label_id):
    """lvgl.label.update colouring a LOW_LIMITS value from the topic value `x`."""
    warn, bad = LOW_LIMITS[field]
    return f"""      - lvgl.label.update:
          id: {label_id}
          text_color: !lambda |-
            auto v = parse_number<float>(x);
            if (!v.has_value()) return theme_color(${{c_text}});
            if (*v <= {bad}) return theme_color(${{c_bad}});
            if (*v <= {warn}) return theme_color(${{c_warn}});
            return theme_color(${{c_text}});
"""


def distance_text(label_id):
    """A quantum distance (published in metres) in km, Mm or Gm."""
    return f"""      - lvgl.label.update:
          id: {label_id}
          text: !lambda |-
            auto m = parse_number<float>(x);
            if (!m.has_value() || *m <= 0) return std::string("-");
            char buf[24];
            if (*m >= 1e9) snprintf(buf, sizeof(buf), "%.1f Gm", *m / 1e9);
            else if (*m >= 1e6) snprintf(buf, sizeof(buf), "%.1f Mm", *m / 1e6);
            else snprintf(buf, sizeof(buf), "%.0f km", *m / 1e3);
            return std::string(buf);
"""


# A value label that scrolls inside the room its caption leaves, for long names.
SCROLL_FIT = ", flex_grow: 1, width: 10, long_mode: SCROLL_CIRCULAR, text_align: RIGHT"


# Long press: the button fills while held, over the board's long-press time (hold_ms in
# common/base.yaml, which the boards give LVGL), sends when full, pulses its border, and drains
# on release. Letting go early sends nothing.
def hold_fill(btn_id):
    """The fill, a bar under the label (list it before the label)."""
    return f"""- bar:
    id: {btn_id}_fill
    align: CENTER
    width: 100%
    height: 100%
    min_value: 0
    max_value: 100
    value: 0
    bg_opa: TRANSP
    radius: 0
    clickable: false
    indicator: {{ bg_color: ${{c_text}}, bg_opa: 45%, radius: 0 }}
"""


def hold_events(btn_id, send):
    """on_press, on_release and on_long_press of a hold button; `send` is the action list
    (unindented) run when the fill completes."""
    return f"""on_press:
  - lambda: |-
      lv_obj_t *f = id({btn_id}_fill);
      lv_obj_set_style_anim_duration(f, ${{hold_ms}}, LV_PART_MAIN);
      lv_bar_set_value(f, 100, LV_ANIM_ON);
on_release:
  - lambda: |-
      lv_obj_t *f = id({btn_id}_fill);
      lv_obj_set_style_anim_duration(f, 150, LV_PART_MAIN);
      lv_bar_set_value(f, 0, LV_ANIM_ON);
on_long_press:
{indent_(send, 2)}  - lvgl.widget.update: {{ id: {btn_id}, border_width: 3 }}
  - delay: 250ms
  - lvgl.widget.update: {{ id: {btn_id}, border_width: 1 }}
"""


def hold_button(btn_id, text_, send, styles="tile", extra=""):
    """A tile-sized button sending `send` after a long press, with the fill."""
    label = f'- label: {{ text: "{text_}", align: CENTER }}\n'
    return f"""- button:
    id: {btn_id}
    styles: {styles}
    flex_grow: 1
    height: 100%
{extra}    widgets:
{indent_(hold_fill(btn_id) + label, 6)}{indent_(hold_events(btn_id, send), 4)}"""


def power_key(key_id, text_, action, source):
    """A tile-sized key that only sends its action on a long press and shows no state. For PWR
    ALL: players use it to power everything up, and its telemetry state reads off while single
    systems are on, which looked wrong as a lit/unlit tile."""
    send = f"""- mqtt.publish:
    topic: ${{base}}/cmd/trigger
    payload: '{{"action":"{action}","source":"${{source}}/{source}"}}'
"""
    extra = "    bg_color: ${c_panel}\n    border_color: ${c_key}\n    text_color: ${c_text}\n"
    return hold_button(key_id, text_, send, extra=extra)
