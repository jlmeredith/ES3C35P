# Handoff: intercom Talk page, rendering, audio (2026-10-06 → 10-10)

**Phase (SoT):** `[#E35·6.20] touch-hit overlay + calibration → all panels`

**Goal.** Every panel shows received intercom messages on its Talk page; text is anti-aliased; layout matches the preview; volume, listening time and TTS are usable.

**State (all merged to main, all three units flashed from z370).**
- ES3C35P 0cc920f, panel-ui 0caa35e, homeassistant 1a5ac67.
- Talk queue (`talk_in` on `input_text.panel_broadcast`, `push_talk`), `bpp: 4`, `flex_align_track: CENTER`, `fits()` slack, true-size preview, volume slider −40…0 dB, Settings as four cards with knobs set on `on_load`, Touch test overlay (ring + LVGL x,y) from Settings.
- HA: relay clears the broadcast after 3 s; finished-speaking detection = aggressive; TTS = `tts.piper` (wyoming-piper on z370:10200, `--length-scale 1.15`).

**Decisions.** Text relay, not audio. Knobs set from a lambda in page `on_load`, never from `apply_brightness` (LoadStoreError on the 2.8") and never via `lvgl.slider.update` there (`check_ids`). Volume mapped onto the ES8311 register in dB. Piper over Google TTS for rate control.

**Next.** E35-6.20 (running in its own session): outline every clickable widget's hit box over the graphics, show raw st7123 point → LVGL point per touch, corner calibration targets, then apply the measured transform per unit. Then E35-6.14 docs reconciliation; PRD for Portfolio (board Repair).

**Key files.** panel-ui `panel_ui/generate.py` (`TalkPad`, `top_layer()`, `view_settings`, `apply_volume`), `docs/intercom.md` §7, `docs/wbs/es3c35p-WBS.md` E35-6.15…6.20, memory `es3c35p-talk-queue-and-font-aa.md`. Build: `~/es3c35p-build` and `~/es3c28p-build` on z370; export `PANEL_UI=<panel-ui worktree>` before generating.
