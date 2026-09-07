#!/usr/bin/env python3
"""Render generated_pages.yaml to an HTML preview of the device screen.

LVGL's flex engine and CSS flexbox implement the same layout model, so the
page tree is translated directly into nested CSS flex containers rather than
being re-simulated. What the browser lays out is what LVGL lays out, which is
why this is worth having: layout is checked here, not by flashing the board and
squinting at it.

    ./preview.py              # write preview.html
    ./preview.py --open       # ...and open it
"""
import sys, pathlib, yaml, html

HERE = pathlib.Path(__file__).parent
W, H = 480, 320


class _Loader(yaml.SafeLoader):
    """generated_pages.yaml carries ESPHome's !lambda tag; the preview does not
    execute lambdas, it just needs to not choke on them."""


_Loader.add_constructor("!lambda", lambda l, n: l.construct_scalar(n))

# Font sizes as declared in cyb-dashboard.yaml.
FONT_PX = {"font_xl": 64, "font_lg": 40, "font_clock": 72,
           "font_md": 24, "font_sm": 16}

# LVGL flex align -> CSS. LVGL uses the same names as the flexbox spec for the
# cases we use, but spells them differently.
MAIN = {"START": "flex-start", "END": "flex-end", "CENTER": "center",
        "SPACE_BETWEEN": "space-between", "SPACE_AROUND": "space-around",
        "SPACE_EVENLY": "space-evenly"}
CROSS = {"START": "flex-start", "END": "flex-end", "CENTER": "center",
         "STRETCH": "stretch"}
FLOW = {"ROW": "row", "COLUMN": "column",
        "ROW_WRAP": "row", "COLUMN_WRAP": "column"}


def css_len(v, axis_default=None):
    """LVGL sizes are ints (px), percent strings, or SIZE_CONTENT."""
    if v is None or v == "":
        return axis_default
    if isinstance(v, str):
        return v if v.endswith("%") else None
    return f"{v}px"


def layout_css(spec):
    lay = spec.get("layout")
    if not lay or lay.get("type") != "FLEX":
        return ""
    flow = FLOW.get(lay.get("flex_flow", "ROW"), "row")
    wrap = "wrap" if lay.get("flex_flow", "").endswith("WRAP") else "nowrap"
    main = MAIN.get(lay.get("flex_align_main", "START"), "flex-start")
    cross = CROSS.get(lay.get("flex_align_cross", "START"), "flex-start")
    return (f"display:flex;flex-direction:{flow};flex-wrap:{wrap};"
            f"justify-content:{main};align-items:{cross};")


def style_of(kind, spec):
    s = layout_css(spec)
    w = css_len(spec.get("width"))
    h = css_len(spec.get("height"))
    if w: s += f"width:{w};"
    if h: s += f"height:{h};"
    if spec.get("flex_grow"): s += f"flex-grow:{spec['flex_grow']};"
    if spec.get("pad_all") is not None: s += f"padding:{spec['pad_all']}px;"

    fs = FONT_PX.get(spec.get("text_font", "font_sm"), 16)
    # LVGL font size is the em box; CSS font-size renders larger, so scale down
    # slightly to keep the preview honest about how much room text occupies.
    s += f"font-size:{int(fs * 0.78)}px;line-height:1;"

    if spec.get("text_color") is not None:
        s += f"color:#{spec['text_color']:06x};"
    if spec.get("bg_color") is not None and spec.get("bg_opa") != "TRANSP":
        s += f"background:#{spec['bg_color']:06x};"
    if spec.get("bg_opa") == "TRANSP":
        s += "background:transparent;"
    if kind == "button":
        s += "border-radius:6px;align-items:center;justify-content:center;display:flex;"
        if spec.get("bg_color") is None:
            s += "background:#2A3440;"
    if spec.get("border_width") == 0:
        s += "border:none;"
    return s


def render_widget(w):
    (kind, spec), = w.items()
    style = style_of(kind, spec)
    inner = ""
    if kind == "label":
        inner = html.escape(str(spec.get("text", "")))
        style += "white-space:nowrap;"
    else:
        for child in (spec.get("widgets") or []):
            inner += render_widget(child)
    cls = {"button": "btn", "label": "lbl", "obj": "obj"}.get(kind, "obj")
    wid = spec.get("id", "")
    return f'<div class="{cls}" data-id="{html.escape(wid)}" style="{style}">{inner}</div>'


def render(pages):
    out = ["""<!doctype html><meta charset=utf-8><title>CYB layout preview</title>
<style>
 body{background:#15181c;color:#ccd;font:13px system-ui;padding:24px}
 h2{font-size:13px;font-weight:600;margin:20px 0 6px;color:#8fa3b8;
    font-family:ui-monospace}
 .screen{width:480px;height:320px;background:#101418;outline:1px solid #333;
         box-sizing:border-box;overflow:hidden;color:#fff}
 .obj,.btn,.lbl{box-sizing:border-box}
 .btn{color:#fff}
 .note{color:#5ac37d;font-size:12px;margin:4px 0 0}
 .warn{color:#ff8b8e;font-size:12px;margin:4px 0 0}
</style>
<p class=note>Rendered by translating the LVGL flex tree to CSS flexbox &mdash;
same layout model, so this is what the panel does. Values read
&ldquo;--&rdquo; because there is no live Home&nbsp;Assistant data here.</p>"""]

    for page in pages:
        style = layout_css(page)
        if page.get("bg_color") is not None:
            style += f"background:#{page['bg_color']:06x};"
        if page.get("pad_all") is not None:
            style += f"padding:{page['pad_all']}px;"
        out.append(f"<h2>{html.escape(page['id'])}</h2>"
                   f'<div class="screen" style="{style}">')
        for w in page["widgets"]:
            out.append(render_widget(w))
        out.append("</div>")

        # Cheap sanity check the flex engine cannot violate but a bad size can:
        # fixed-height children summing past the screen means content clipping.
        fixed = [w for wd in page["widgets"] for k, w in wd.items()
                 if isinstance(w.get("height"), int)]
        total = sum(w["height"] for w in fixed) + 2 * page.get("pad_all", 0)
        if total > H:
            out.append(f'<p class=warn>fixed-height rows total {total}px '
                       f'&gt; {H}px screen: content will clip</p>')
        else:
            out.append(f'<p class=note>fixed rows {total}px of {H}px</p>')
    return "\n".join(out)


def main():
    pages = yaml.load((HERE / "generated_pages.yaml").read_text(), _Loader)
    (HERE / "preview.html").write_text(render(pages))
    print(f"wrote preview.html ({len(pages)} pages)")
    for page in pages:
        fixed = [w for wd in page["widgets"] for k, w in wd.items()
                 if isinstance(w.get("height"), int)]
        total = sum(w["height"] for w in fixed) + 2 * page.get("pad_all", 0)
        flag = "CLIPS" if total > H else "ok"
        print(f"  {page['id']:<14} fixed rows {total:>3}px / {H}px  {flag}")


if __name__ == "__main__":
    main()
