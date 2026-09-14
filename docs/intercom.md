# Intercom: mic → Home Assistant Assist → announce → the other panels

**Phase (SoT):** `[#panels·E1] intercom: mic → HA Assist → announce → panels`

Press and hold **Talk** on any wall panel, say something, let go. Home Assistant
turns the audio into text and every OTHER panel speaks it, prefixed with the
room that sent it ("Office says: dinner is ready"). Anyone can answer the same
way from theirs.

**This is text-relayed, not live voice.** ESPHome has no panel-to-panel audio
path. The panel streams its microphone to Home Assistant's Assist pipeline,
speech-to-text produces a transcript, and an automation fans that transcript
out as text-to-speech. Tone of voice does not survive; a five-word message
lands two to three seconds after the button is released. Real-time audio would
be a different design (a raw UDP stream to HA and a custom media source) and is
deliberately not attempted here.

## Work breakdown

| WBS | Work package | Deliverable → acceptance | Status |
|---|---|---|---|
| 1 | Panel firmware (rooms yamls, gitignored, in the main checkouts) | | |
| 1.1 | ES3C28P: `microphone` (i2s, DIN GPIO6) + es8311 `use_microphone: true` + `voice_assistant` with `on_listening/on_stt_end/on_end/on_error` writing the Talk status and an `intercom` text sensor; `room` substitution | `compile-on-box.sh` compiles; RAM delta noted | done |
| 1.2 | ES3C35P: same block, DIN GPIO16; #2 wrapper overrides `room` | `compile-on-box.sh` compiles for both units | done |
| 2 | Panel UI (panel-ui, branch `intercom`) | | |
| 2.1 | `TalkPad` component + `view_talk`: a `talk` view whose body is one press-and-hold button (`on_press` → `voice_assistant.start`, `on_release` → `voice_assistant.stop`) and a status label; `paint_talk(text)` script always emitted | `accept.py`, `sweep.py`, `preview.py --strict` on both panels | done |
| 2.2 | `views: [room, climate, media, talk]` in both panels' rooms.yaml | regenerated fragments differ only by the new page | done |
| 3 | Speech-to-text | | |
| 3.1 | `wyoming-faster-whisper` on z370 (venv + systemd, port 10300, CPU `small-int8`) | `systemctl status` active; TCP 10300 answers | done |
| 3.2 | HA: Wyoming integration → z370:10300; Assist pipeline STT set to it | pipeline JSON shows `stt_engine` set | **needs HA_TOKEN or two UI clicks** |
| 4 | HA automation (`homeassistant/packages/intercom.yaml`) | | |
| 4.1 | Trigger on any panel's `sensor.*_intercom` going non-empty; `tts.speak` (`tts.google_translate_en_com`) to the other two speakers, prefixed with the room; also sets `input_text.panel_broadcast` so the banner shows it | deployed to `/config/packages`, `ha core check` clean, automations reloaded | done |
| 5 | Flash all three (Mac build, esptool by MAC) and verify by ear | flashed 2026-09-14, all three back on Wi-Fi and their `Intercom` sensors registered in HA (ES3C35P #1 now leases 192.168.6.71); the by-ear test waits on 3.2 | flashed, unheard |
| 6 | Docs (this file, HARDWARE.md), memory, checkpoint | committed on the `intercom` branches | done |

## What was found on the way

- **HA had no STT engine at all.** The only Assist pipeline (`Home Assistant`)
  had `stt_engine: null` and `tts_engine: cloud` with no Nabu Casa config entry
  behind it. The only working TTS is `tts.google_translate_en_com`, which is what
  the automation uses. STT now comes from faster-whisper on z370 (12 cores,
  30 GB; the HA VM has 2 vCPUs and ~375 MB free, too thin for the add-on).
- **HA's ESPHome satellite always runs the pipeline to the TTS stage**
  (`end_stage = PipelineStage.TTS`, unconditional). The intent stage will try to
  parse "dinner is ready" as a command and fail; that failure goes nowhere
  because `voice_assistant:` declares no speaker or media player. `on_stt_end`
  has fired by then, which is the only hook the intercom needs.
- **Same message twice would not retrigger a state trigger**, so the panel
  clears its `intercom` text sensor on `on_end`. Every message is an
  `"" → text → ""` transition.
- The panels have no HA area assigned, so the sender name is a `room`
  substitution in each rooms yaml, not `area_name()`.

## Operating it

- **Send:** any page → **Talk** tab → hold the big button, speak, release.
  Status reads *Listening…* → *Sending…* → *Sent* (or *Failed: …*).
- **Receive:** the other panels announce over their speaker (pre-empting
  nothing — there is no music pipeline) and the banner shows the text on all
  three; tap the banner to dismiss it on that panel.
- **Tune:** `mic_gain` on the es8311 block (default 42DB), `noise_suppression_level`
  and `auto_gain` on `voice_assistant`.

## Sequence

    panel A  hold Talk ──voice_assistant.start(silence_detection:false)──▶ HA Assist
    panel A  release  ──voice_assistant.stop───────────────────────────▶ HA Assist
    HA Assist ── STT (faster-whisper on z370) ── transcript ──▶ panel A on_stt_end
    panel A   text_sensor intercom = transcript   (on_end clears it)
    HA automation "Intercom relay"  ── tts.speak "<Room> says: <text>" ──▶ panels B, C
                                    ── input_text.panel_broadcast ──▶ banner on A, B, C
