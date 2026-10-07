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
| 7 | Receive on the glass (2026-10-06) | | |
| 7.1 | panel-ui: `TalkPad` is a `TOUCH` bar plus an N-slot message queue; `push_talk(text)` script (ring, resume, page show) and a `talk_in` binding on `input_text.panel_broadcast`, always emitted | `accept.py`, `sweep.py`, `preview.py --strict` on both panels; `esphome compile` on z370 | done |
| 7.2 | panel-ui: `bpp: 4` on every font | same gates; flash +1.3 % | done |
| 7.3 | HA relay clears `panel_broadcast` 3 s after a message | `ha core check` clean, automations reloaded | done |
| 7.5 | Glass matches the preview: `flex_align_track: CENTER` on every flex container (LVGL centres items in a track that sits at START; the preview centred against the container), `fits()` wants a `PAD` around each line, preview text drawn at true size; microphone glyph in the chrome face | gates + z370 compile; flashed 2026-10-06 | done |
| 7.6 | Listening ends sooner: HA `select.*_finished_speaking_detection` = `aggressive` on all three (HA's segmenter closes the capture after ~0.5 s of silence instead of ~1 s); whisper is already `small-int8`, `beam-size 1` | set over REST 2026-10-06 | done |
| 7.7 | Volume slider spans −40…0 dB: `apply_volume` maps the slider onto ES8311 register 0x32 so 100 % is unity. ESPHome's `media_player.volume_set` with `audio_dac:` is LINEAR over −95.5…+32 dB, which is why 50 % was silent and 80 % clipped | flashed 2026-10-06; listen | done |
| 7.8 | Playback speed and the boxed-in sound: Google Translate TTS has no rate control and ESPHome's speaker path has no EQ. Run **wyoming-piper on z370** (`~/piper-venv` is installed; unit below) with `--length-scale 1.15`, add it to HA as a Wyoming service (host 192.168.6.100, port 10200) and point the relay's `tts.speak` at `tts.piper`. Piper's `lessac`/`amy` voices sit lower than Google's and boom less in a closed case; the rest is the enclosure | installed 2026-10-06; HA entry `piper`; relay on `tts.piper` | done |
| 7.4 | Flash all three | each unit back on Wi-Fi with the Talk queue; a message sent from one shows on all three | see WBS E35-6.15 |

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
  nothing — there is no music pipeline), and every panel — sender included —
  pushes the text onto the **Talk page's message queue**, wakes if it was
  dimmed, and switches to Talk. The newest message is large (`font_md`, two
  lines); the ones before it are one dim line each, newest first — four slots
  on the 3.5" panel, three on the 2.8". The tap-to-talk control is a single
  `TOUCH`-high bar above the queue, with the status beside it (2026-10-06).
  Before this the relay wrote `input_text.panel_broadcast` and nothing on the
  panel read it: the `ann_banner` in `generated_top_layer.yaml` has no writer,
  so only the sender ever saw text, as its own "Sent: …" status.
- **Rendering:** every font is now `bpp: 4` (ESPHome's default is 1 bit, a
  stencil with no anti-aliasing — the staircase edges on every glyph). Costs
  ~100 KB of flash across the six faces (19.4 % → 20.7 % on the ES3C35P).
- **Tune:** `mic_gain` on the es8311 block (default 42DB), `noise_suppression_level`
  and `auto_gain` on `voice_assistant`.

## Touch test: hit boxes, both streams, five targets (2026-10-06)

Settings → **Touch test** overlays the touch data on the graphics so a missed
press can be read off the glass rather than guessed. Three things appear:

- **Red outlines on every clickable widget's hit box.** A lambda walks the
  active screen and the top layer and gives each `LV_OBJ_FLAG_CLICKABLE`
  object a 2 px red outline; the outline's inner edge is the hit edge,
  padded out by the widget's `ext_click_area` when it has one. Where the
  red box and the drawn button disagree is where a press misses. *Done*
  removes the outlines (it removes the local style props, so a widget with
  its own outline keeps it). A parent clips a child's outline at its own
  edge, so a box flush with its card shows three sides.
- **Both streams per press:** `raw x,y -> lvgl x,y`. *raw* is the point the
  touchscreen component reported, in the panel's native un-rotated frame
  (320×480 on the 3.5", 240×320 on the 2.8"), delivered by the rooms yaml's
  `touchscreen: on_touch` → `paint_raw_touch(x, y)`. *lvgl* is
  `lv_indev_get_point` after rotation, the 480×320 frame the widgets are
  laid out in. The ring sits at the LVGL point and follows a drag.
- **Five target rings** at known LVGL points (corners inset 24 px, centre).
  Every press logs the nearest target, the LVGL error, and the raw point the
  rotation note says that target should produce:

  ```
  [I][touchtest]: press lvgl=26,25 raw=294,26 | target 0 lvgl=24,24 err=+2,+1 | raw expected=295,24 err=-1,+2
  ```

  Expected raw for LVGL `(x, y)` is `(H-1-y, x)` — the 90° map in the rooms
  yaml's rotation note, inverted. Tap all five and the five `err` pairs say
  whether the mapping needs a swap, a mirror, a scale or an offset. Until
  the taps are read nothing changes in the touchscreen block: the contract
  there (no `transform:`, LVGL rotates) stands until measured wrong.

**Read it from logs, not the glass:** `esphome logs <panel>.yaml --device <ip>`
on z370 shows `[D][touchtest]: raw x,y` on every report and the `press …`
line per press while the test is on. Each `[I][touchtest]: hit boxes
outlined: N` confirms the walk ran.

## Sequence

    panel A  hold Talk ──voice_assistant.start(silence_detection:false)──▶ HA Assist
    panel A  release  ──voice_assistant.stop───────────────────────────▶ HA Assist
    HA Assist ── STT (faster-whisper on z370) ── transcript ──▶ panel A on_stt_end
    panel A   text_sensor intercom = transcript   (on_end clears it)
    HA automation "Intercom relay"  ── tts.speak "<Room> says: <text>" ──▶ panels B, C
                                    ── input_text.panel_broadcast ──▶ Talk queue on A, B, C
                                       (text_sensor talk_in → script push_talk → lvgl.resume,
                                        lvgl.page.show page_talk); cleared 3 s later so a
                                       repeat is a new transition and a reboot does not replay it

## Piper on z370 (installed 2026-10-06)

To change the voice or speed, edit `/etc/systemd/system/wyoming-piper.service` on z370 and `sudo systemctl restart wyoming-piper`. `--length-scale` above 1.0 slows it. The unit as installed:

```bash
cat > /tmp/wyoming-piper.service <<'EOF2'
[Unit]
Description=Wyoming piper (TTS for the wall-panel intercom)
After=network-online.target
Wants=network-online.target
[Service]
User=jamie
ExecStart=/home/jamie/piper-venv/bin/wyoming-piper --uri tcp://0.0.0.0:10200 --voice en_US-lessac-medium --length-scale 1.15 --data-dir /home/jamie/piper-data --download-dir /home/jamie/piper-data
Restart=always
RestartSec=5
[Install]
WantedBy=multi-user.target
EOF2
sudo cp /tmp/wyoming-piper.service /etc/systemd/system/ && sudo systemctl daemon-reload && sudo systemctl enable --now wyoming-piper
```

Then HA → Settings → Integrations → Wyoming → host `192.168.6.100`, port `10200`,
and change `tts.google_translate_en_com` to `tts.piper` in
`homeassistant/packages/intercom.yaml`. `--length-scale` above 1.0 slows the
voice; 1.15 is a first guess.
