# Changelog

All notable changes to ES3C35P are recorded here, newest first. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/): record each change under `## [Unreleased]` in the commit that makes it; when you cut a release, rename that heading to `## [x.y.z] - YYYY-MM-DD` and start a new `## [Unreleased]`.

## [Unreleased]

### Added

- Light presets page (tab "Light"): the Office dashboard's Light Presets on the glass. Three rows of swatch buttons (Day / Orange / Night), Off, On and a brightness slider; `rooms.yaml` `presets:` names the target lights in ONE list (Jamie's desk lamps for now; this unit becomes Jensen's room controller) and `es3c35p-rooms.yaml` includes the generated `generated_presets.yaml` package, which exposes `select.es3c35p_rooms_light_preset` and `number.es3c35p_rooms_light_brightness` to Home Assistant (panel-ui `light-presets`, 2026-12-06).
- Touch test overlays every clickable widget's hit box in red, shows the raw touchscreen point beside the LVGL point for every press, and marks five target rings whose presses log raw-vs-expected for calibration. `touchscreen: on_touch` in both private rooms yamls feeds `paint_raw_touch` (panel-ui touch-hit, 2026-10-06).
- Settings → Touch test: an overlay that marks each press with a ring and the LVGL x,y, for measuring touch misalignment (panel-ui touch-test).
- This changelog (2026-10-06).
- Talk page shows received intercom messages on every panel, queued newest-first, the newest large; the panel wakes and switches to Talk when one lands (panel-ui `talk-queue-aa`, HA relay clears the broadcast after 3 s). Documented in `docs/intercom.md` §7.

### Fixed

- Announcements come from piper on z370 (`tts.piper`, `--length-scale 1.15`) instead of Google Translate, which had no speed control.
- Settings page: four single-row cards instead of six rows that ran off the glass; the brightness and volume knobs and readouts are set from the restored values when the page opens, so the knob no longer shows zero on a bright screen (panel-ui 52d3721).
- Labels sit where the preview shows them: every flex container centres its track (`flex_align_track`), the climate page gets breathing room, and the Talk bar's microphone glyph renders (panel-ui 695987a).
- The volume slider spans −40…0 dB instead of the ES8311's raw −95…+32 dB register, so 50 % is audible and 80 % no longer clips (panel-ui 5db9b65).
- Listening closes ~0.5 s after you stop speaking: HA finished-speaking detection set to aggressive on all three panels.
- Fonts render anti-aliased (`bpp: 4`; ESPHome's default 1-bit glyphs were the jagged text on every page).
