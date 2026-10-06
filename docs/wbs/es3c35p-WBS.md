# ES3C35P — Work Breakdown

| Field | Value |
|---|---|
| Artifact ID | WBS-ES3C35P |
| Source Plan | `docs/plans/es3c35p-PLAN.md` |
| Status | Active |
| Last Updated | 2026-09-30 |

Status words the Portfolio board understands: **Not started**, **In progress**, **Blocked**, **Done**, **Deferred**.
Rows owned by `Jamie` need a person: flashing, by-ear or by-eye checks, HA configuration, publishing, and goal decisions.
Every Done row cites its evidence on `main` (a commit, or `docs/intercom.md` row plus commit). Work that exists only on another branch cites `branch @ sha`.
E35-6 folds in `docs/intercom.md`'s own table. Its row numbers are kept in brackets, for example `[intercom 3.2]`.

## Work packages

| WBS ID | Work package | Done means | Owner | Depends on | Status |
|---|---|---|---|---|---|
| **E35-1** | **Board bring-up and hardware reference (branch-era PH1)** | | | | |
| E35-1.1 | Dump the 16MB factory flash before the first ESPHome write | Image held locally and gitignored; sha256 `cb90e3d2…9971cd` published in `backup/README.md` | Jamie | | Done — 21ceb2b; sha256 in backup/README.md (7c6de3a) |
| E35-1.2 | Decode the ST77922 init sequence out of the factory image | `esphome/st77922-init-sequence.yaml` has 56 entries that validate through ESPHome's `map_sequence`; the two decoy tables are named | Claude | E35-1.1 | Done — 3e1aca1 |
| E35-1.3 | Write the provenance-graded hardware profile | `docs/HARDWARE.md` grades every claim as probed, firmware, vendor or inferred | Claude | E35-1.2 | Done — 3e1aca1 |
| E35-1.4 | First light: panel and touch under ESPHome with no new C++ | `esphome/es3c35p-diag.yaml` draws the test pattern at 320x480 and `st7123` reports touches on ESPHome 2026.8.2; the CHIP_PU power-cycle trap is recorded | Claude | E35-1.2 | Done — 59f30a4 |
| E35-1.5 | Correct the vendor-source provenance against ydedox/st77922 | HARDWARE.md records that the dump matches the commented-out vendor table on 54 of 56 entries | Claude | E35-1.3 | Done — ebf8ab3 |
| E35-1.6 | Copy the PH2 rotation finding onto main's HARDWARE.md as text | Trap 2 no longer reads "unresolved": it records software rotation via `transform: disabled` and its build evidence (c65f191, e121ffe). Copied as text, not merged, because the branch has an unrelated root that carries the factory image | Claude | | In progress — branch worktree-ph2-rooms-dashboard @ c65f191; not on main |
| E35-1.7 | Copy the PH2 flashing traps onto main's HARDWARE.md as text | Main records the OTA rollback when a board is reset within about 60 s, and `esphome run` uploading a stale `.bin` (1351e2a) | Claude | | In progress — branch worktree-ph2-rooms-dashboard @ 1351e2a; not on main |
| E35-1.8 | Carry the published audit's corrections into main's HARDWARE.md | Every correction in `public` 21163cb is present on main (SLPOUT needs 5 ms not 120 ms, the INVON test is invalid, draw_rounding regraded to datasheet, Freenove 9 of 54, arduino-esp32#12694 closed, and the rest), plus the MDI codepoint derivation from 00ba4e5 | Claude | | In progress — branch public @ 00ba4e5; not on main |
| E35-1.9 | Decide which vendor-grade items to probe | Jamie picks from touch INT GPIO47, 80MHz QSPI, microSD (SDIO), battery sense GPIO8 and TE GPIO42. Picked items become rows; the rest are marked Deferred | Jamie | | Not started |
| E35-1.10 | Update main's README status and layout list | README's Status and Layout cover the second unit, `es3c35p-speaker-test.yaml`, `intercom.yaml`, `audio/` and `tools/` | Claude | | Not started |
| **E35-2** | **Room dashboard on both units (branch-era PH2, PH5)** | | | | |
| E35-2.1 | PH2: first rooms dashboard (bottom tab bar), rotation 90, adopted in HA | Dashboard ran on unit #1 with 21 of 22 HA subscriptions resolved | Claude | E35-1.4 | Superseded — by 54b0ec0; branch worktree-ph2-rooms-dashboard @ 0f4974a |
| E35-2.2 | Port the CYD dashboard to this panel and make a refused tap visible | Hamburger room menu, tabbed views and a templated room page. A tap turns amber, then red after 4 s with no echo. Unit #1 boots with 26/26 buttons painted and 34/34 HA subscriptions, and Jamie confirmed the buttons actuate | Claude | E35-2.1 | Done — 54b0ec0 |
| E35-2.3 | Turn on device actions in HA for the panel's entry | `allow_service_calls` is true and the repair issue has cleared | Jamie | E35-2.2 | Done — 54b0ec0 |
| E35-2.4 | PH5: show offline devices differently from switched-off ones | One `sensor.govee_online_bitmask` subscription bound as a `text_sensor`; unreachable tiles draw `lan-disconnect`; boot reports 35/35 subscriptions and 8/26 unreachable, matching HA's offline list | Claude | E35-2.2 | Done — 3f4c246 |
| E35-2.5 | Night mode and header rework from the shared generator | Sun-driven `night_mode` with a 35%/3% ceiling; flashed over OTA and confirmed | Claude | E35-2.2 | Done — 92f1f3c |
| E35-2.6 | Bring up the second unit (`7c:e8:b1:b0:ca:04`) | Factory partitions byte-identical to unit #1 outside nvs; `es3c35p2-rooms.yaml` is a name plus a `packages:` include; first boot clean with no boot loop | Jamie | E35-2.2 | Done — b2e20e7 |
| E35-2.7 | Adopt the second unit in HA with actions on | All three ESPHome entries have `allow_service_calls` true, with 17 entities each | Jamie | E35-2.6 | Done — db28973 |
| **E35-3** | **Shared generator on this panel (panel-ui SEQUENCE PH1–PH6)** | | | | |
| E35-3.1 | Move this panel onto the shared generator in panel-ui (panel-ui PH1) | `_panel_ui.py` plus three-line drivers; all nine fragments and `preview.html` byte-identical | Claude | E35-2.2 | Done — 5cb96a9 |
| E35-3.2 | Widen the device index off `uint32_t` | `bool[N_DEVICES]` arrays with a 256 rail; `esphome config` valid on both units | Claude | E35-3.1 | Done — 46bbdf2 |
| E35-3.3 | Compile the generated C++ on z370 | `es3c35p-rooms` and `es3c35p2-rooms` build real firmware on z370 with no new warnings beyond the 3 known `retheme()` ones | Claude | E35-3.2 | Done — f1b6187 |
| E35-3.4 | Lay out with LVGL grid tracks (panel-ui PH2) | `--strict` clean on every page; z370 build shows exactly the 3 known warnings. Not flashed as part of this step | Claude | E35-3.3 | Done — 63ec924 |
| E35-3.5 | Record the L2 component contract (panel-ui PH3) in this repo | HARDWARE.md §"Views are components now" is on main | Claude | E35-3.4 | In progress — branch ph3-l2-components @ bce2a55 (worktree ph3-docs); unmerged |
| E35-3.6 | Adopt panel-ui PH4 (`retheme()` replaced by `lvgl.style.update`) | Regenerated; `accept.py` and `--strict` clean; `compile-on-box.sh` builds `es3c35p-rooms` on z370 with 0 warnings | Claude | E35-3.4 | Blocked — panel-ui PH4 unmerged (panel-ui ph4-style-update @ 8344f4f) |
| E35-3.7 | Flash the PH4 build to both units and check theming by eye | The night/day toggle recolours every tile on both units, and the boot logs are clean | Jamie | E35-3.6 | Not started |
| E35-3.8 | Adopt panel-ui PH6 (L3 profile, broadcast and announcement layer) | Regenerated; `accept.py`, `sweep.py` and `--strict` clean; z370 build with 0 new warnings | Claude | E35-3.6 | Blocked — panel-ui PH6 unmerged (panel-ui ph6-l3-surface @ ea27074) |
| E35-3.9 | Flash the PH6 build to both units and check the announcement layer by eye | An HA broadcast shows on both units and can be dismissed | Jamie | E35-3.8 | Not started |
| **E35-4** | **Upstream and publication (branch-era PH3, PH4)** | | | | |
| E35-4.1 | File the mipi_spi SLPOUT-settle issue upstream | esphome/esphome#19010 is linked from HARDWARE.md | Jamie | E35-1.4 | Done — ebf8ab3 |
| E35-4.2 | Open the ES3C35P mipi_spi model PR and its docs row | esphome/esphome#19011 and esphome/esphome.io#7341 are linked from HARDWARE.md | Jamie | E35-1.5 | Done — 7c6de3a |
| E35-4.3 | Check and record the current state of #19010, #19011 and esphome.io#7341 | Main's HARDWARE.md gives each one's state with the check date. The #19010 entry is reconciled with 21163cb's finding that ESPHome's 10 ms tail is not a cause | Claude | E35-4.1, E35-4.2 | Not started |
| E35-4.4 | Answer upstream review on #19011 and esphome.io#7341 until each is merged or closed | Both PRs merged or closed, with the outcome recorded in HARDWARE.md | Jamie | E35-4.3 | Not started |
| E35-4.5 | PH3: take the factory image and the house layer out of the history | `git log main -- backup/stock-firmware-ES3C35P.bin` is empty; the dashboard layer is gitignored | Claude | E35-1.3 | Done — 7c6de3a, fa7fa9c |
| E35-4.6 | PH4: rebuild the published history as a clean orphan root and push it | Branch `public` (root ee4f54a) is audited (21163cb) and MIT-licensed, with the icon map (00ba4e5). GitHub `main` = 00ba4e5 and the repo is public | Jamie | E35-4.5 | Done — origin/main @ 00ba4e5 = branch public (git ls-remote and anonymous GitHub API, 2026-09-29) |
| E35-4.7 | Decide how local main and GitHub main relate from here | A written choice of which post-2026-09-07 findings go public (second unit, I2S DOUT and amp polarity, mic DIN and the analog-mic register, the HA actions-off trap, the speaker-test config, the intercom package), and whether local main keeps its own history | Jamie | E35-4.6 | Not started |
| E35-4.8 | Draft the public-voice update on branch `public` without pushing | New commits on `public` written as findings, with no entity ids, no firmware and no pointers to private repos. An adversarial audit is run before handoff | Claude | E35-4.7, E35-1.8 | Not started |
| E35-4.9 | Push the public update to GitHub | `origin/main` advances to the drafted tip, and anonymous curl shows it | Jamie | E35-4.8 | Not started |
| **E35-5** | **Speaker** | | | | |
| E35-5.1 | Port the speaker test from ES3C28P with this board's pins | `es3c35p-speaker-test.yaml`, the tone wav and `tools/make_test_tone.py`; compiles on z370 with 0 warnings | Claude | E35-1.4 | Done — 6cd315a, a0870a5 |
| E35-5.2 | Hear the tone on both units | Tone heard on both units; landmine 2 (DOUT is GPIO15) and landmine 4 (amp active LOW) settled | Jamie | E35-5.1 | Done — 5ff07b5 |
| E35-5.3 | Put the speaker into both rooms dashboards | ES8311, I2S speaker, `media_player` "Speaker" and a "Play test tone" button; z370 build at 38.3% RAM with 0 warnings | Claude | E35-5.2 | Done — 8ade2e2 |
| E35-5.4 | Add a test-tone button to the panel's Settings page | Settings → "Speaker / Play test tone" (panel-ui `view_settings`) | Claude | E35-5.3 | Done — f4c44c0 |
| E35-5.5 | Confirm the Settings volume slider on both units | On each unit, moving the slider changes the level and the level holds after a reboot; the result is recorded in docs | Jamie | E35-5.3 | Not started — main carries only the `volume-high` icon (4f9281c); ES3C28P docs/intercom.md WBS 7 is ES3C28P's own result |
| **E35-6** | **Intercom (`[#panels·E1]`, folds docs/intercom.md WBS 1–6)** | | | | |
| E35-6.1 | [intercom 1.1] ES3C28P mic and `voice_assistant` block (lives in ES3C28P) | `compile-on-box.sh` compiles; RAM delta noted | Claude | | Done — docs/intercom.md WBS 1.1, 16f72f8 |
| E35-6.2 | [intercom 1.2] ES3C35P mic block on DIN GPIO16; the #2 wrapper overrides `room` | `esphome/intercom.yaml` package; `compile-on-box.sh` compiles for both units | Claude | E35-5.3 | Done — docs/intercom.md WBS 1.2, 16f72f8 |
| E35-6.3 | [intercom 2.1] `TalkPad` component and `view_talk` in panel-ui | `accept.py`, `sweep.py` and `preview.py --strict` clean on both panels | Claude | | Done — docs/intercom.md WBS 2.1, 16f72f8 |
| E35-6.4 | [intercom 2.2] Add the talk view to both panels' `rooms.yaml` | Regenerated fragments differ only by the new page | Claude | E35-6.3 | Done — docs/intercom.md WBS 2.2, 16f72f8 |
| E35-6.5 | [intercom 3.1] Run `wyoming-faster-whisper` on z370 | `systemctl` shows it active and TCP 10300 answers | Claude | | Done — docs/intercom.md WBS 3.1, 16f72f8 |
| E35-6.6 | [intercom 3.2] Point HA's Assist pipeline STT at the z370 whisper service | Pipeline JSON shows `stt_engine` set; confirmed and recorded here | Jamie | E35-6.5 | Blocked — this repo's docs/intercom.md WBS 3.2 (d2dc8d3) reads "needs HA_TOKEN or two UI clicks"; ES3C28P docs/intercom.md @ 833c3b4 reports it done 2026-09-15. Confirm |
| E35-6.7 | [intercom 4.1] HA relay automation (`homeassistant/packages/intercom.yaml`) | Deployed to `/config/packages`, `ha core check` clean, automations reloaded | Claude | | Done — docs/intercom.md WBS 4.1, 16f72f8 |
| E35-6.8 | [intercom 5, flash leg] Flash all three panels with the intercom build | All three back on Wi-Fi with their `Intercom` sensors registered in HA | Jamie | E35-6.2, E35-6.4 | Done — docs/intercom.md WBS 5, d2dc8d3 |
| E35-6.9 | [intercom 5, ear leg] Confirm both ES3C35P units announce a message sent from Black1 | Jamie hears the message on Red 1 and Red 2, and it is recorded here | Jamie | E35-6.6, E35-6.8 | Not started — this repo records "flashed, unheard" (d2dc8d3); ES3C28P docs/intercom.md WBS 5 @ 833c3b4 reports both Reds played Black1's transcript |
| E35-6.10 | Verify by ear that each ES3C35P unit can send | A message tapped on Red 1, then on Red 2, is heard on the other panels | Jamie | E35-6.6, E35-6.12 | Not started |
| E35-6.11 | [intercom 6] Docs, memory and checkpoint | Committed on the intercom branches | Claude | | Done — docs/intercom.md WBS 6, 16f72f8 |
| E35-6.12 | Copy the tap-to-talk change and the analog-mic fix into `esphome/intercom.yaml` | `intercom.yaml` documents tap-to-talk and writes es8311 reg `0x14` = `0x1A` on `on_start` | Claude | E35-6.2 | Done — de8f73a, a0abf75 |
| E35-6.13 | Add the microphone and volume-high icons | `mdi_icons.json` carries both codepoints | Claude | | Done — 4f9281c |
| E35-6.14 | Update docs/intercom.md and HARDWARE.md §Intercom with the confirmed results | Tap-to-talk wording, room names Red 1 and Red 2, the WBS 3.2 and 5 results, a volume row, and the analog-mic finding, each cited to its evidence | Claude | E35-5.5, E35-6.6, E35-6.9, E35-6.10 | Not started |
| E35-6.15 | Show received messages on every panel's Talk page, queued, large; anti-alias all fonts | panel-ui `talk-queue-aa`: `TalkPad` = tap bar + N-slot queue, `push_talk`, `talk_in` on `input_text.panel_broadcast`, `bpp: 4`; HA relay clears the broadcast after 3 s; all three units flashed and a message from one appears on all three | Claude | E35-6.8 | Done 2026-10-06 — panel-ui 349ccd7; homeassistant 8772907 deployed (`ha core check` clean, automations reloaded); z370 builds: es3c35p-rooms RAM 38.8 % flash 20.7 %, es3c35p2-rooms same, es3c28p-rooms flash 20.0 %, 3 known warnings each; OTA to .72, .40, .7.76 first try; logs on all three show `'input_text.panel_broadcast': Got state` followed by `Backlight >> ON` (the resume) for each test broadcast, and nothing on the empty clear. Seen on glass: not yet (Jamie) |
| E35-6.16 | Glass matches the preview; listening ends sooner; volume slider in dB | panel-ui `layout-truth` 695987a (`flex_align_track`, `fits()` slack, true-size preview, microphone glyph) and `volume-db` 5db9b65 (−40…0 dB map); HA finished-speaking detection = aggressive; all three flashed | Claude | E35-6.15 | Done 2026-10-06 — three z370 compiles clean (3 known warnings), OTA to .72/.40/.7.76 first try; by eye and ear: Jamie |
| E35-6.17 | Slower, cleaner playback: piper TTS on z370 | `wyoming-piper` service on z370:10200 (unit in docs/intercom.md), Wyoming entry in HA, relay on `tts.piper` with `--length-scale 1.15` | Jamie | E35-6.16 | Blocked — the service install on z370 needs sudo; `~/piper-venv` is ready, the unit file is in docs/intercom.md |
| **E35-7** | **Repo reconciliation and hygiene** | | | | |
| E35-7.1 | Write the plan and WBS for Portfolio (PF-4.2) | `docs/plans/es3c35p-PLAN.md` and `docs/wbs/es3c35p-WBS.md` on main; the Portfolio scan passes | Claude | | Done — fast-forwarded onto local main 2026-09-30 (bf1c30a); `portfolio check ES3C35P` PASS 2026-09-30. Local only: GitHub main shares no history with it (E35-4.7) |
| E35-7.2 | Confirm the finish line for ES3C35P | Jamie states what "finished" means (how many panels and rooms, and which features are last), and the plan's Done means is updated to match | Jamie | | Not started |
| E35-7.3 | Decide what happens to the pre-rewrite branches | Keep as a local archive or prune: `claude/es3c35p-bootstrap`, `worktree-ph1-st77922-bringup`, `worktree-ph2-rooms-dashboard`, `worktree-ph3-publish`. All five carry the house inventory (`esphome/rooms.yaml`) in their history, and the first four (root 55b0bb3) also carry the factory image; `worktree-ph3-publish` (root f03a0b8) does not. None may ever be pushed | Jamie | E35-1.6, E35-1.7 | Not started |
| E35-7.4 | Decide what happens to the merged branches and idle worktrees | Branches: `archive/pre-rebuild-2026-09-07`, `claude/display-layout-buttons-79d844`, `claude/ph5-room-surfaces`, `claude/es3c35p-speaker-test`, `intercom`, `worktree-ph4-repo-rebuild`. Worktrees: `es3c35p-speaker-test`, `intercom`, and the locked `ph1-st77922-bringup` and `ph4-repo-rebuild` (their locks are held by sessions from 2026-09-07). Removing a worktree deletes any gitignored private file that only it holds | Jamie | E35-3.5 | Not started |
| E35-7.5 | Decide where the private dashboard layer is versioned and backed up | The gitignored `rooms.yaml`, `es3c35p-rooms.yaml`, `es3c35p2-rooms.yaml`, `govee_bit_order.json` and `_panel_ui.py` have a named backup or a private versioned home | Jamie | | Not started |
