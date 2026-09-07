#!/usr/bin/env python3
"""Generate the LVGL pages and Home Assistant bindings for the CYB dashboard.

The panel is 320x480 native portrait driven at 480x320 landscape by LVGL, so
the layout constants below are landscape and match the sibling CYD project
pixel for pixel. rooms.yaml is the single source of truth; this
script expands it into six fragments the main config !includes:

    generated_pages.yaml           - the LVGL page tree
    generated_time.yaml            - the clock source and its label updates
    generated_globals.yaml         - the globals backing each widget's state
    generated_sensors.yaml         - the HA numeric sensors feeding the UI
    generated_text_sensors.yaml    - the HA text sensors feeding the UI
    generated_binary_sensors.yaml  - the HA binary sensors feeding the UI

Run after editing rooms.yaml:
    ./generate.py && esphome run es3c35p-rooms.yaml
"""
import sys, pathlib, yaml

HERE = pathlib.Path(__file__).parent
MAX_DEVICES = 4


class Lambda(str):
    """Emits as an ESPHome !lambda tag rather than a plain string."""


yaml.add_representer(
    Lambda, lambda d, v: d.represent_scalar("!lambda", str(v)))

# Layout constants, device pixels. The screen is 480x320.
W, H       = 480, 320
TABS_H     = 46
TAB_Y      = H - TABS_H
BTN_H      = 56
BTN_Y      = 186
CLIMATE_Y  = 46

FG      = 0xFFFFFF
DIM     = 0x8899AA
FAINT   = 0x55606B
ACCENT  = 0x5FA8D3
SURFACE = 0x2A3440
TAB_OFF = 0x1A2027
TAB_ON  = 0x3A4E63
BG      = 0x101418


def slug(s):
    return "".join(c if c.isalnum() else "_" for c in s.lower()).strip("_")


def load():
    doc = yaml.safe_load((HERE / "rooms.yaml").read_text())
    rooms = doc.get("rooms") or []
    if not rooms:
        sys.exit("rooms.yaml defines no rooms")
    if len(rooms) > 4:
        sys.exit(f"{len(rooms)} rooms: more than 4 will not fit the tab bar")
    for r in rooms:
        if len(r.get("devices") or []) > MAX_DEVICES:
            sys.exit(f"room {r['name']!r} has >{MAX_DEVICES} devices; "
                     "they will not fit the button row")
    return rooms


# Container styling shared by every flex row. Zero padding/border so the flex
# engine controls spacing rather than fighting default widget chrome.
def row(height, flow="ROW", main="SPACE_EVENLY", cross="CENTER", pad=0, **extra):
    d = {
        "width": "100%", "height": height,
        "bg_opa": "TRANSP", "border_width": 0, "pad_all": pad, "radius": 0,
        "layout": {"type": "FLEX", "flex_flow": flow,
                   "flex_align_main": main, "flex_align_cross": cross},
    }
    d.update(extra)
    return d


def build(rooms):
    """Lay the page out with LVGL's flex engine rather than absolute pixels.

    Every element is placed by the layout engine, so widgets cannot overlap
    however the room list changes. The earlier absolute-coordinate version
    shipped a device row on top of the tab bar; this makes that unrepresentable.
    """
    pages = []
    zones, devices = {}, []
    for r in rooms:
        ent = r.get("climate")
        if ent and ent not in zones:
            zones[ent] = f"zone_{len(zones)}"

    for i, room in enumerate(rooms):
        rs = slug(room["name"])
        ent = room.get("climate")
        z = zones.get(ent)
        sections = []

        # Header: room name left, clock right.
        sections.append({"obj": dict(row(34, main="SPACE_BETWEEN", pad=4), widgets=[
            {"label": {"id": f"hdr_{rs}", "text": room["name"],
                       "text_font": "font_md", "text_color": FG}},
            {"label": {"id": f"clk_{rs}", "text": "--:--",
                       "text_font": "font_md", "text_color": DIM}},
        ])})

        if ent:
            # Climate: current temp, then setpoint flanked by -/+.
            sections.append({"obj": dict(row(104, main="SPACE_EVENLY"), widgets=[
                {"obj": dict(row(96, flow="COLUMN", main="CENTER", cross="CENTER"),
                             width="30%", widgets=[
                    {"label": {"id": f"cur_{rs}", "text": "--",
                               "text_font": "font_xl", "text_color": FG}},
                    {"label": {"id": f"curlbl_{rs}", "text": "now",
                               "text_font": "font_sm", "text_color": FAINT}},
                ])},
                {"button": {"id": f"dn_{rs}", "width": 70, "height": 70,
                            "bg_color": SURFACE,
                            "widgets": [{"label": {"align": "CENTER", "text": "-",
                                                   "text_font": "font_lg"}}],
                            "on_click": [{"homeassistant.action": {
                                "action": "climate.set_temperature",
                                "data": {"entity_id": ent},
                                "data_template": {"temperature": "{{ t }}"},
                                "variables": {"t": Lambda(f"return id({z}_target) - 1;")}}}]}},
                {"obj": dict(row(96, flow="COLUMN", main="CENTER", cross="CENTER"),
                             width="22%", widgets=[
                    {"label": {"id": f"set_{rs}", "text": "--",
                               "text_font": "font_lg", "text_color": ACCENT}},
                    {"label": {"id": f"setlbl_{rs}", "text": "set",
                               "text_font": "font_sm", "text_color": FAINT}},
                ])},
                {"button": {"id": f"up_{rs}", "width": 70, "height": 70,
                            "bg_color": SURFACE,
                            "widgets": [{"label": {"align": "CENTER", "text": "+",
                                                   "text_font": "font_lg"}}],
                            "on_click": [{"homeassistant.action": {
                                "action": "climate.set_temperature",
                                "data": {"entity_id": ent},
                                "data_template": {"temperature": "{{ t }}"},
                                "variables": {"t": Lambda(f"return id({z}_target) + 1;")}}}]}},
            ])})
            sections.append({"obj": dict(row(18, main="CENTER"), widgets=[
                {"label": {"id": f"mode_{rs}", "text": "", "text_font": "font_sm",
                           "text_color": DIM}}])})

        # Device toggles, evenly spread by flex.
        devs = room.get("devices") or []
        if devs:
            btns = []
            for dev in devs:
                bid = f"btn_{rs}_{slug(dev['name'])}"
                # NOT `checkable`. A checkable button toggles its own CHECKED
                # state on touch, which makes it lie: it flips the instant you
                # tap it whether or not the switch actually changed, and its
                # checked style then masks whatever colour Home Assistant's
                # real state tries to paint. Home Assistant is the only thing
                # allowed to move this button - a tap just sends the toggle and
                # the button follows when HA echoes the new state back.
                btns.append({"button": {
                    "id": bid, "width": f"{100 // len(devs) - 3}%", "height": 56,
                    "bg_color": SURFACE,
                    "checked": {"bg_color": ACCENT},
                    "widgets": [{"label": {"id": f"lbl_{bid}", "align": "CENTER",
                                           "text": dev["name"],
                                           "text_font": "font_sm"}}],
                    "on_click": [{"homeassistant.action": {
                        "action": "homeassistant.toggle",
                        "data": {"entity_id": dev["entity"]}}}]}})
                devices.append((bid, dev["entity"]))
            sections.append({"obj": dict(row(64, main="SPACE_EVENLY"), widgets=btns)})

        # Tab bar. The page uses SPACE_BETWEEN so this lands at the bottom
        # regardless of how much climate/device content sits above it.
        tabs = [{"button": {
            "id": f"tab_{rs}_{t_i}", "width": f"{100 // len(rooms) - 2}%",
            "height": TABS_H, "bg_color": TAB_ON if t_i == i else TAB_OFF,
            "widgets": [{"label": {"align": "CENTER", "text": other["name"],
                                   "text_font": "font_sm"}}],
            "on_click": [{"lvgl.page.show": f"page_{slug(other['name'])}"}]}}
            for t_i, other in enumerate(rooms)]
        sections.append({"obj": dict(row(TABS_H + 4, main="SPACE_EVENLY"), widgets=tabs)})

        pages.append({
            "id": f"page_{rs}", "bg_color": BG,
            "layout": {"type": "FLEX", "flex_flow": "COLUMN",
                       "flex_align_main": "SPACE_BETWEEN",
                       "flex_align_cross": "CENTER"},
            "pad_all": 6,
            "widgets": sections,
        })

    return pages, zones, devices


def entities(rooms, zones, devices):
    """Emit complete ESPHome lists. They must be complete rather than partial
    because !include replaces a whole key - it cannot merge into a list that
    already has entries - so the static telemetry lives here too."""
    zone_rooms = {}
    for r in rooms:
        if r.get("climate"):
            zone_rooms.setdefault(r["climate"], []).append(slug(r["name"]))

    globals_, sensors, texts, binaries = [], [], [], []

    # Static telemetry, kept here so `sensor:` can be a single !include.
    sensors += [
        {"platform": "wifi_signal", "name": "WiFi Signal", "update_interval": "60s"},
        {"platform": "uptime", "name": "Uptime"},
    ]

    for ent, z in zones.items():
        rs_list = zone_rooms[ent]
        globals_.append({"id": f"{z}_target", "type": "float",
                         "restore_value": False, "initial_value": "70.0"})
        sensors.append({
            "platform": "homeassistant", "id": f"{z}_current",
            "entity_id": ent, "attribute": "current_temperature",
            "name": f"{z} current",
            "on_value": [{"lvgl.label.update": {
                "id": f"cur_{rs}",
                "text": {"format": "%.0f", "args": ["x"]}}} for rs in rs_list]})
        sensors.append({
            "platform": "homeassistant", "id": f"{z}_setpoint",
            "entity_id": ent, "attribute": "temperature",
            "name": f"{z} setpoint",
            "on_value": [{"lambda": Lambda(f"id({z}_target) = x;")}]
                        + [{"lvgl.label.update": {
                                "id": f"set_{rs}",
                                "text": {"format": "%.0f", "args": ["x"]}}}
                           for rs in rs_list]})
        texts.append({
            "platform": "homeassistant", "id": f"{z}_mode", "entity_id": ent,
            "name": f"{z} mode",
            "on_value": [{"lvgl.label.update": {
                "id": f"mode_{rs}",
                "text": {"format": "%s", "args": ["x.c_str()"]}}} for rs in rs_list]})

    texts.append({"platform": "wifi_info", "ip_address": {"name": "IP Address",
                                                          "id": "ip_addr"}})

    for n, (bid, ent) in enumerate(devices):
        binaries.append({
            "platform": "homeassistant", "id": f"st_{bid}", "entity_id": ent,
            "name": f"state {bid}",
            # THE reason the buttons never showed device state at boot.
            # ESPHome's binary_sensor codegen does:
            #     trigger = config.get(CONF_TRIGGER_ON_INITIAL_STATE, False) \
            #               or config.get(CONF_PUBLISH_INITIAL_STATE, False)
            #     cg.add(var.set_trigger_on_initial_state(trigger))
            # so `on_state:` is suppressed for the FIRST state a binary_sensor
            # ever receives (StatefulEntityBase::set_new_state only calls the
            # callbacks when `had_state || trigger_on_initial_state`). The
            # homeassistant platform delivers HA's boot value through
            # publish_initial_state() - which is precisely that first state.
            # So the subscription resolved, has_state() went true, and the
            # repaint automation was skipped. Every later change worked, which
            # is why a config-entry reload "fixed" it: after the first value,
            # had_state is true and callbacks fire normally.
            #
            # sensor/text_sensor do not have this behaviour - they extend
            # EntityBase, not StatefulEntityBase - which is why the climate
            # labels always populated at boot and only the buttons did not.
            "trigger_on_initial_state": True,
            "on_state": [
                {"logger.log": {
                    "level": "WARN",
                    "format": f"STATE {bid} -> %s",
                    "args": [Lambda('x ? "ON" : "off"')]}},
                # Record that this button was actually repainted, not merely
                # that its subscription resolved. The two are different
                # failures and were conflated once already.
                {"lambda": Lambda(f"id(btn_paint_mask) |= (1UL << {n});")},
                # The button's own CHECKED state is the single source of truth
                # for its look; the `checked:` style block supplies the colour.
                # The label carries its own text_color because the theme sets
                # one on every label, which blocks it inheriting the button's.
                {"if": {
                    "condition": {"lambda": Lambda("return x;")},
                    "then": [
                        {"lvgl.widget.update": {
                            "id": bid, "state": {"checked": True}}},
                        {"lvgl.widget.update": {
                            "id": f"lbl_{bid}", "text_color": 0x0B1620}}],
                    "else": [
                        {"lvgl.widget.update": {
                            "id": bid, "state": {"checked": False}}},
                        {"lvgl.widget.update": {
                            "id": f"lbl_{bid}", "text_color": 0xFFFFFF}}],
                }},
            ]})
    binaries.append({"platform": "status", "name": "Status"})

    # The BOOT button, here rather than in the main config because `!include`
    # replaces a whole key - a second `binary_sensor:` in es3c35p-rooms.yaml
    # would be a duplicate mapping key, not a merge. It cycles pages, which is
    # a way to change page that does not depend on the touch controller.
    binaries.append({
        "platform": "gpio", "id": "boot_button", "name": "BOOT button",
        "pin": {"number": "GPIO0",
                "mode": {"input": True, "pullup": True},
                "inverted": True},
        "on_press": [{"lvgl.page.next": None}],
    })

    # --- HA subscription health -------------------------------------------
    # ESPHome hands Home Assistant its state-subscription list exactly once
    # per API connection and then latches (see the api: block in
    # cyb-dashboard.yaml). A subscription that registers late is dropped
    # silently and permanently, which is invisible from HA - the device stays
    # "connected" while half the UI never updates.
    #
    # So publish the count of subscriptions that actually resolved. It is a
    # real entity in HA, so the failure is visible without attaching a log
    # stream, and a boot-order regression shows up as a number below total.
    sub_ids = ([f"{z}_current" for z in zones.values()]
               + [f"{z}_setpoint" for z in zones.values()]
               + [f"{z}_mode" for z in zones.values()]
               + [f"st_{bid}" for bid, _ in devices])
    body = "int n = 0;\n" + "".join(
        f"n += id({sid})->has_state() ? 1 : 0;\n" for sid in sub_ids
    ) + "return n;"
    globals_.append({"id": "btn_paint_mask", "type": "uint32_t",
                     "restore_value": False, "initial_value": "0"})
    sensors.append({
        "platform": "template",
        "id": "btns_painted",
        "name": f"Buttons painted (of {len(devices)})",
        "entity_category": "diagnostic",
        "accuracy_decimals": 0,
        "update_interval": "10s",
        "lambda": Lambda("return __builtin_popcount(id(btn_paint_mask));"),
    })
    sensors.append({
        "platform": "template",
        "id": "ha_subs_resolved",
        "name": f"HA subs resolved (of {len(sub_ids)})",
        "entity_category": "diagnostic",
        "accuracy_decimals": 0,
        "update_interval": "10s",
        "lambda": Lambda(body),
    })

    return globals_, sensors, texts, binaries


def clock(rooms):
    """Emit the `time:` component that actually drives the clock labels.

    build() places a `clk_<room>` label on every page, but nothing ever wrote
    to them - they sat at their placeholder "--:--" forever. A `time:` source
    on its own does not repaint anything; the labels need an explicit
    automation, and it has to be generated here because only this file knows
    how many pages exist and what their labels are called.

    Two triggers, because one is not enough:
      on_time seconds: 0  - the minute tick, once the clock is running.
      on_time_sync        - the first sync after boot, which can land up to a
                            minute before the first tick. Without it the
                            display shows "--:--" for that whole minute.
    """
    labels = [f"clk_{slug(r['name'])}" for r in rooms]
    # HomeassistantTime::now() is invalid until the first sync, and strftime on
    # an invalid time yields garbage rather than an error, so guard it.
    body = ('auto t = id(ha_time).now(); '
            'return t.is_valid() ? t.strftime("%H:%M") : std::string("--:--");')

    # Built fresh for each trigger. Sharing one list makes PyYAML emit a YAML
    # anchor/alias pair, which is legal but turns a generated file that is
    # meant to be read into something that is not.
    def updates():
        return [{"lvgl.label.update": {"id": lid, "text": Lambda(body)}}
                for lid in labels]

    return [{
        "platform": "homeassistant",
        "id": "ha_time",
        "on_time": [{"seconds": 0, "then": updates()}],
        "on_time_sync": [{"then": updates()}],
    }]


def main():
    rooms = load()
    pages, zones, devices = build(rooms)
    globals_, sensors, texts, binaries = entities(rooms, zones, devices)
    times = clock(rooms)

    hdr = "# GENERATED by generate.py from rooms.yaml - do not edit by hand.\n"
    def dump(name, data):
        (HERE / name).write_text(hdr + yaml.dump(data, sort_keys=False, width=120))

    dump("generated_pages.yaml", pages)
    dump("generated_time.yaml", times)
    dump("generated_globals.yaml", globals_)
    dump("generated_sensors.yaml", sensors)
    dump("generated_text_sensors.yaml", texts)
    dump("generated_binary_sensors.yaml", binaries)

    print(f"{len(pages)} page(s), {len(zones)} climate zone(s), "
          f"{len(devices)} device binding(s)")
    for r in rooms:
        print(f"  {r['name']:<10} zone={r.get('climate') or 'none'} "
              f"devices={len(r.get('devices') or [])}")


if __name__ == "__main__":
    main()
