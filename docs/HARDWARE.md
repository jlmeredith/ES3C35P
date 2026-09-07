# Hardware profile — LCDwiki ES3C35P

3.5" ESP32-S3 display board, sold as **ES3C35P** (with speaker) or **ES3C35P-NS**
(without). Vendor page: <https://www.lcdwiki.com/3.5inch_ESP32-S3_Display>.

Everything below is graded by how it was established. That grading is the point
of this document: the sibling project was burned twice by trusting a vendor
table, so a claim's provenance is recorded next to the claim.

> **Bring-up status (2026-09-06).** The panel draws a correct test pattern and
> the touch controller reports under ESPHome 2026.8.2. Claims settled during
> that bring-up are promoted to **probed** below and the questions it closed
> are struck. Two things it changed materially: COLMOD `0x55` turned out
> **not** to be a blocker, and the real blocker was reset — see
> [The one that actually cost the session](#the-one-that-actually-cost-the-session),
> which no source predicted. Working config:
> [`esphome/es3c35p-diag.yaml`](../esphome/es3c35p-diag.yaml).
>
> **Dashboard status (PH2, same day).** The LVGL rooms dashboard builds, flashes
> over OTA and runs: [`esphome/es3c35p-rooms.yaml`](../esphome/es3c35p-rooms.yaml).
> The 480x320 landscape question is closed, and the answer was not on either
> side of the argument this document recorded — the rotation belongs to LVGL,
> not to the display, and LVGL drives the panel's hardware MADCTL itself. See
> [How landscape actually happens](#how-landscape-actually-happens-lvgl-not-the-display),
> which also explains why the touchscreen block correctly has no `transform:`.

| Grade | Meaning |
|---|---|
| **probed** | Read off this physical unit over USB. |
| **firmware** | Decoded out of this board's own factory image (`backup/stock-firmware-ES3C35P.bin`). Proves what the shipped code *intends*, not what the copper does. |
| **vendor** | From the wiki, spec PDF or schematic. One source, not three — the PDF and schematic are the same author as the wiki. |
| **inferred** | Deduced. Not read from anywhere. Treat as a hypothesis. |

## Probed on this unit

| Property | Value | How |
|---|---|---|
| MCU | ESP32-S3 (QFN56) rev v0.2, Xtensa LX7 dual core @240MHz | `esptool chip-id` |
| PSRAM | **8MB embedded OPI** (AP_3v3) | esptool `Features` line |
| Flash | **16MB**, mfr `0x5e` dev `0x4018` | `esptool flash-id` |
| Crystal | 40MHz | `esptool flash-id` |
| WiFi MAC | `7c:e8:b1:b2:83:24` | `esptool chip-id` |
| USB | **native USB-Serial/JTAG**, VID `0x303A` PID `0x1001`, USB-C | `ioreg -p IOUSB` |
| Port (macOS) | `/dev/cu.usbmodem*` — no CH340, no `usbserial` | `ls /dev/cu.*` |
| Partitions | nvs, otadata, app0/app1 3MB each, ffat 9.875MB, coredump 64K | parsed from flash `0x8000` |
| PSRAM mode | **octal @ 80MHz confirmed at runtime** | booted with `psram: {mode: octal, speed: 80MHz, ignore_not_found: false}` — ESPHome validates either mode, so only a successful boot proves it |
| I²C devices | **`0x18`, `0x28`, `0x55`** | ESPHome `i2c: scan: true` — see [the scan-order trap](#i²c-scan-order-hides-the-touch-controller) |

Long flash reads over the native USB drop partway. Read in 256KB chunks at
230400 baud; 921600 and 460800 both failed around 40%. Writes at 230400 are
fine — the full 949KB factory image wrote and verified in 6.1s.

`esptool.py` on this Mac's `PATH` is broken (its shebang points at a removed
`python@3.9`). Use the interpreter from ESPHome's own venv instead, which
carries a working esptool:

```bash
/Users/jamiemeredith/.local/pipx/venvs/esphome/bin/python -m esptool --port /dev/cu.usbmodem* --baud 230400 chip-id
```

## Recovered from the factory firmware

The vendor image is Arduino-ESP32 core 3.2.0 on ESP-IDF v5.4.1, sketch compiled
2025-07-01 on Windows. (The `Mar 28 2025` in the app descriptor is the
prebuilt `arduino-lib-builder` library, not the sketch.) Its FQBN records the
board's own build settings verbatim:

```
FlashSize=16M  PSRAM=opi  PartitionScheme=app3M_fat9M_16MB
FlashMode=qio120  USBMode=hwcdc  CPUFreq=240
```

That is the authoritative answer to "is the PSRAM octal?" — yes, `opi`, read
from the string at `app0.bin 0x001ff0`, not assumed from the part marking.

| Property | Value | Where | Now |
|---|---|---|---|
| Panel | **ST77922**, QSPI, **320x480 native portrait** | CASET `00 00 01 3F`, RASET `00 00 01 DF` | **probed** — draws correctly at 320x480, `rotation: 0` |
| Pixel format | RGB565, COLMOD written as **`0x01`** | init entry 61 | superseded — the panel also accepts ESPHome's **`0x55`**; see trap 1 |
| Init sequence | 63 entries at `app0.bin 0x0b3ec4` | see [`esphome/st77922-init-sequence.yaml`](../esphome/st77922-init-sequence.yaml) | **probed** — runs clean through `mipi_spi`, panel draws |
| QSPI clock | **80MHz** (`pclk_hz = 0x04C4B400`) | `l32r` at `app0.bin 0x113f9x` | 40MHz probed working; 80MHz still untried |
| Touch I²C address | **`0x55`**, 16-bit big-endian registers | vendor BSP + three sibling drivers | **probed** — answers, and the spec PDF's `0x38` is wrong |
| ES8311 codec | `0x18`, same I²C bus | BSP | **probed** — answers the bus scan |
| LVGL orientation | ran **480x320 software-rotated** (`LV_DISP_ROT_90`) | `hres`/`vres` swap at VA `0x420043bd` | vendor Arduino driver contradicts this — see trap 2 |

**Two traps inside the dump.** A 60-entry table at `0x0b43d0` looks like an init
sequence but is the upstream driver's default for a *532x300* panel — it is
loaded only in the branch this board never takes. And the byte range around
`0x1007c0` is a shared `.data` parameter pool feeding both tables, not a third
sequence; an earlier pass mistook it for evidence of multiple panel profiles.

## Pinout

Nothing here has been probed with a meter, but every line marked **probed** was
exercised on this unit under ESPHome and produced the expected physical effect.

| Function | GPIO | Grade |
|---|---|---|
| LCD QSPI CS / CLK | 10 / 12 | **probed** — panel draws |
| LCD QSPI D0 / D1 / D2 / D3 | 11 / 13 / 14 / 9 | **probed** — panel draws |
| LCD reset | **tied to `EN` / CHIP_PU** — not independently resettable | **probed** — and it bites, see below |
| LCD backlight | 41, **active HIGH** | **probed** — driven to both rails; HIGH lit the panel |
| LCD tearing-effect (TE) | **42** — absent from every vendor pin table | firmware |
| Touch I²C SDA / SCL | 38 / 39 | **probed** — three devices answer |
| Touch INT / RST | 47 / 48 (INT is 47, *not* the reverse) | RST 48 **probed**; INT 47 still untried |
| microSD (4-bit SDIO) CLK / CMD | 5 / 4 | vendor |
| microSD D0 / D1 / D2 / D3 | 6 / 7 / 2 / 3 | vendor |
| Audio I²S MCLK / BCLK / LRCLK | 17 / 18 / 21 | vendor |
| Audio I²S DOUT / DIN | 15 / 16 | vendor *(see landmine)* |
| Amplifier enable (SC8002B SHUTDOWN) | 1 | vendor *(polarity disputed)* |
| RGB LED (single-wire addressable) | 40 | **probed** — WS2812, `channel_colors: GRB` |
| Battery sense (ADC1_CH7) | 8 | vendor |
| BOOT button | 0 | **probed** |
| UART0 TX / RX | 43 / 44 | corrected — *see landmine* |
| Free expansion | 45 / 46 | vendor |

Touch I²C, the ES8311 codec and the 4-pin expansion I²C header are **one
physical bus**. GPIO38/39 are only free if both touch and audio are unused.

### Landmines

1. **The vendor table swaps UART0.** It prints `RXD0(IO43)` / `TXD0(IO44)`. In
   ESP32-S3 silicon U0TXD is GPIO43 and U0RXD is GPIO44. The table is backwards.
2. **Two byte-different copies of the spec PDF**, both stamped `V1.0 / First
   Release / 2025-06-14`, disagree on which I²S pin is output and which is input.
3. ~~**The touch address is disputed in vendor material.**~~ **SETTLED: `0x55`.**
   The bus scan finds `0x18`, `0x28` and `0x55`, and `0x55` answers every read.
   Nothing responds at `0x38`, so the spec PDF is simply wrong and the drivers
   are right. `0x28` is undocumented and new — see the I²C notes below.
4. **Amplifier polarity is genuinely unresolved.** Two verifiers reached
   opposite conclusions and each marked its own "confirmed". The pin is named
   SHUTDOWN, the vendor table says "low level enable", and the xiaozhi port
   passes `pa_inverted = true` — three votes for active-low. Do not trust the
   active-high reading.
5. ~~**The backlight's boot state is not established.**~~ **SETTLED: GPIO41 is
   active HIGH.** Probed by alternating the pin between both rails and watching
   which level lit the panel. Drive it high to light. The "dark until driven"
   inference was right about the direction, and a `ledc` output at 100% duty is
   the correct way to light it.

   The layered diagnostic did its job here but the read-out was still nearly
   misleading: with the panel dark, a *lit* backlight looks black to the naked
   eye, and it was first reported as "no backlight glow" when the backlight was
   in fact on. **Do not settle backlight polarity by asking whether it glows —
   settle it by toggling the pin and watching for a change.**
6. ~~**Colour order rests on an inferred byte.**~~ **SETTLED: MADCTL = `0x00`,
   colour order RGB.** Probed — an R/G/B/white test pattern renders in the
   correct order with `color_order: RGB` — and independently corroborated by
   the vendor Arduino driver, which writes `{0x36, {0x00}, 1, 0}`
   ([ydedox/st77922](https://github.com/ydedox/st77922)). The `.bss`-zero
   deduction was correct. **Inversion is also settled: `invert_colors: true`**
   is required (PR #18411 was right, the xiaozhi port is wrong for this panel).

## ESPHome: what works, what bites

Checked against **ESPHome 2026.8.2**, from the installed source tree. Pin this
version — `st7123` only landed 2026-07-02, so the conclusions below rot.

**There is no `ST77922` display model and no `st77922` touchscreen platform.**
But neither half needs new C++:

- **Display** — `mipi_spi` accepts `model: CUSTOM` with `bus_mode: quad` and a
  user `init_sequence`. That is a data-only path, already generated in
  [`esphome/st77922-init-sequence.yaml`](../esphome/st77922-init-sequence.yaml).
- **Touch** — ESPHome already ships **`st7123`**, a Sitronix platform that
  defaults to I²C `0x55` and uses the identical register file: 16-bit big-endian
  addresses `0x0001`/`0x0005`/`0x0009`/`0x0010`/`0x0014`, 7-byte stride, 10
  points, `0x80` valid bit, `0x3F` coordinate mask
  (`components/st7123/touchscreen/st7123_touchscreen.h`). It is a plausible
  zero-code drop-in, unproven on this silicon.

Seven traps. The first five were verified in source before flashing; traps 6
and 7 were found by flashing, and trap 7 is the only one that actually stopped
the display working:

1. ~~**COLMOD cannot be overridden**~~ — **NOT A BLOCKER. The panel accepts
   `0x55`.** It is still true that YAML cannot override it: with
   `bus_mode: quad` the schema forces `pixel_mode` to `16bit`
   (`mipi_spi/display.py:154`) and the framework appends `3Ah = 0x55`
   unconditionally (`mipi/__init__.py:637`, whose "if not already in the custom
   sequence" comment is wrong — it appends either way). But the panel renders
   correct RGB565 from it, so the vendor's `0x01` is one valid encoding rather
   than the only one. In-tree corroboration: `models/st77916.py` is a QSPI
   Sitronix driven through the identical path.

   **This was the flagged gate and it was a false alarm.** A day spent
   engineering around it — external component, patched model — would have been
   wasted. Check it by flashing before designing around it.
2. ~~**`rotation: 90` on `model: CUSTOM` will set a bit this chip may not
   have.**~~ **MOOT UNDER LVGL, and the question was the wrong one.** The
   mechanism described here is real — `DriverChip("CUSTOM")` carries no
   defaults, so `transforms` returns the full `{mirror_x, mirror_y, swap_xy}`
   set (`mipi/__init__.py:397-405`), `rotation_as_transform` takes the hardware
   path and ORs in `MADCTL_MV` (`0x20`, `mipi/__init__.py:133, 587`) — but you
   never reach it from a `display:` block, because **LVGL rejects `rotation:`
   on a display outright**. See
   [How landscape actually happens](#how-landscape-actually-happens-lvgl-not-the-display).
   The dispute this trap recorded is resolved there.
3. **`draw_rounding` defaults to 1** (`mipi_spi/display.py:210`) but the ST77922
   is dual-gate and needs 4-pixel alignment. Wrong value corrupts partial
   redraws intermittently — which reads exactly like a bus or clock fault.
   `draw_rounding: 4` **probed** clean: an 8px edge frame renders even on all
   four sides with no offset and all four corner markers intact.
4. **No backlight support in `mipi_spi`.** GPIO41 must be driven separately
   (`ledc` output + `monochromatic` light, or the display's `enable_pin:`).
5. **No TE support.** The vendor built a whole GPIO42 tearing-effect subsystem
   with an ISR and two semaphores. ESPHome has no equivalent, so expect tearing
   on full-frame redraws.

6. **ESPHome's SLPOUT settle is 10ms; this panel wants 120ms.** `get_sequence`
   appends `11h SLPOUT`, `delay(10)`, `29h DISPON`
   (`mipi/__init__.py:648-654`). The vendor's own table pairs SLPOUT with a
   120ms delay — `{0x11, ..., 0, 120}` — before DISPON, and PR #18411 opens its
   sequence with a 200ms settle. Ten milliseconds leaves the booster unready.
   You cannot inject a delay into ESPHome's appended tail, but you can pre-empt
   it: issue `11h` yourself at the end of your own `init_sequence` and follow it
   with `- delay 200ms`. ESPHome's later SLPOUT is then a no-op on an
   already-woken panel. Note the syntax needs a unit — `delay 200ms`, not
   `delay 200` — and `map_sequence` caps it at 255ms.

### The one that actually cost the session

7. **The panel needs one genuine power-on reset before it will ever
   initialise. `SWRESET` is not enough, and neither is esptool's reset.**

   This is the sharp edge of the `EN`-tied LCD reset, and it is worse than the
   "residual risk" framing suggested. Symptom: the init sequence completes with
   no error, `Setup display took 151ms`, full frames clock out in 28ms, the
   backlight is confirmed lit — and the screen is **black**. Nothing in the log
   is wrong, because SPI writes are write-only and always "succeed".

   The tell is that INVON has no effect either: if pixel data were the problem
   but commands were landing, `invert_colors: true` over an all-zero panel RAM
   would give a **white** screen. A black screen under INVON means *no command
   is reaching the panel at all* — it is still in its power-on default of
   sleep-in, display-off.

   Cause: on this board a reset over native USB-Serial/JTAG (`esptool
   --after hard-reset`, OTA, `esp_restart`) resets the CPU without toggling
   `CHIP_PU`, so the panel is never hardware-reset. Coming off the factory
   firmware it stays in whatever state that left it, and `SWRESET` does not
   recover it.

   **The fix is physical: unplug the USB-C cable, wait ~10s, plug it back in.**
   The panel came up correctly on the first genuine cold boot and has worked
   since.

   Good news for the residual-risk question: **once the panel has had one
   power-on init, soft reboots are fine.** An OTA was verified to re-init it
   cleanly (`rst:0xc RTC_SW_CPU_RST`) with the image still on screen after.
   So the rule is a bring-up rule, not an operating rule:

   > After flashing a board that was running other firmware, power-cycle it.
   > A black screen with a clean log is this, not your init sequence.

8. **OTA + hard reset within ~60s silently rolls back to the previous
   firmware, and the log looks like your change did nothing.** ESP-IDF
   bootloader rollback is enabled (`Bootloader rollback: supported` in
   `dump_config`), so a freshly OTA'd image is provisional until ESPHome marks
   it valid — `[I][safe_mode]: Boot seems successful; resetting boot loop
   counter`, about 60 seconds after boot. Reset before that and the bootloader
   reverts to the previous app.

   The symptom is maddening because the OTA reports success: `INFO OTA
   successful`, then the device comes back running the *old* code. Two flashes
   were burned on this. **The tell is the compile timestamp** — check
   `[I][app:151]: ESPHome version ... compiled on <time>` against the
   `build_time_str` the compile printed. If they disagree, you are looking at a
   rollback, not at your change failing.

   So: after an OTA, do not `esptool ... run`, `esp_restart` or power-cycle
   until you have seen "Boot seems successful". The OTA reboots the device by
   itself; no extra reset is wanted.

9. **`esphome run` can upload a stale binary.** `.esphome/build/<name>/build/`
   holds both `<name>.bin` and `firmware.ota.bin`, and they are not always the
   same age — observed here as `<name>.bin` at 22:38:04 carrying a 22:00:35
   build while `firmware.ota.bin` was current. `esphome upload` sends the
   former. When a change refuses to appear, compare the two timestamps and
   upload the fresh one explicitly:

   ```bash
   esphome compile es3c35p-rooms.yaml
   esphome upload es3c35p-rooms.yaml --device <ip> \
       --file .esphome/build/es3c35p-rooms/build/firmware.ota.bin
   ```

   This compounds with trap 8: a stale upload and a rolled-back upload look
   identical from the outside, and both are diagnosed by the compile timestamp.

Also note: **the factory runs the panel 28% over spec.** 80MHz against the
datasheet's 62.5MHz maximum write clock. ESPHome offers only 80 / 40 / 26.67MHz,
so there is no in-spec-and-fast option. **40MHz is probed working** — a full
307,200-byte frame clocks out in 28ms. PR #18411 uses 80MHz; that remains
untried here and is not needed, since the SPI write is not the bottleneck (see
the performance note below).

## Touch: what the controller actually reported

`st7123` is a **working zero-code drop-in**. No external component, no C++.

```yaml
touchscreen:
  - platform: st7123
    address: 0x55
    reset_pin: GPIO48
    display: lcd          # no interrupt_pin — keeps the 50ms poller alive
```

Read off the controller itself at `dump_config` / setup:

| Property | Value | Source |
|---|---|---|
| Max touches | **5** | read from `ST7123_REG_MAX_TOUCHES` (`0x0009`) — the driver's own default is 10, so the chip really said 5 |
| Raw X / Y range | **320 / 480** | read from `ST7123_REG_MAX_X` (`0x0005`) — matches panel native, no scaling needed |
| Status register | `0` at first read | no "Failed to read status register", so the reset-timing hazard never fired |

Live touches map straight through with no calibration — `x_raw` runs one count
above `x`, which is the driver's own coordinate mapping, not an offset to
correct:

```
TOUCH x=274 y=50   x_raw=275 y_raw=51     TOUCH x=58  y=49   x_raw=59  y_raw=50
TOUCH x=282 y=427  x_raw=283 y_raw=428    TOUCH x=43  y=428  x_raw=44  y_raw=429
```

**The 100ms TTPRT reset hazard did not fire.** ESPHome's 5ms pulse + 30ms
settle was sufficient on this unit, on both cold boot and soft reboot. It is
not disproven as a risk — the driver's `update()` retries while the status
register reads `INIT`, but a hard I²C NAK on the first read calls `mark_failed`
permanently — it simply never happened here.

### I²C scan order hides the touch controller

**A cold-boot bus scan will not find `0x55`, and that is not a fault.** The
`i2c` component scans during its own setup, which runs *before* the
touchscreen's `setup()` drives `reset_pin` GPIO48 — so on a cold boot the
touch controller is still held in reset and only `0x18` answers. After any
soft reboot GPIO48 is still high from the previous run, so the same scan
reports all three devices.

| Boot type | Scan finds |
|---|---|
| Cold power-on | `0x18` only |
| Soft reboot / OTA | `0x18`, `0x28`, `0x55` |

Do not read a cold-boot scan as evidence about the touch address. Also note
the bus needs recovery on every boot — `Performing bus recovery` →
`Recovery: bus successfully recovered` — consistent with the un-reset touch
controller holding SDA low.

**`0x28` is new and undocumented.** It appears and disappears exactly with
`0x55`, so it belongs to the touch controller — most plausibly its ISP /
bootloader address, which is common on Sitronix parts. Not needed for
operation; recorded so the next bus scan does not treat it as a mystery.

## How landscape actually happens (LVGL, not the display)

Established 2026-09-06 during PH2, by reading ESPHome 2026.8.2's own source and
then flashing. This supersedes trap 2 above and the "cannot swap axes" claim
inherited from PR #18411 and the xiaozhi port.

**The panel is 320x480 native portrait. The dashboard is 480x320. The rotation
belongs in the `lvgl:` block and nowhere else.**

1. **A `rotation:` in the `display:` block is a hard error under LVGL.**
   `lvgl/__init__.py:252-256` raises *"use of 'rotation' in the display config
   is not compatible with LVGL, please set rotation in the LVGL config
   instead"*. The same check also rejects `lambda:`, `pages:`,
   `auto_clear_enabled: true` and `show_test_card: true` on the display. So the
   diagnostic config's test-pattern lambda and the dashboard's LVGL tree cannot
   coexist in one file — they are necessarily two configs.

2. **`lvgl: rotation: 90` picks the hardware path on this panel, and that is
   the answer to the open dispute.** LVGL chooses at codegen time
   (`lvgl/__init__.py:405-418`): if every display reports
   `has_hardware_rotation`, it uses `ROTATION_HARDWARE`. `mipi_spi` reports
   that from `model.has_hardware_transform(config)`, which for `CUSTOM` — no
   defaults, therefore the full transform set — is **true**. Compiling prints
   `INFO LVGL will use hardware rotation via display driver`, and at runtime
   `LvglComponent::setup()` → `set_resolution_()` calls
   `display->set_rotation(90)`, which lands in `mipi_spi`'s `reset_params_()`
   and rewrites MADCTL as `MX|MV`.

   Probed on this unit — `dump_config` after the change reports:

   ```
   [display.mipi_spi]  Width: 480   Height: 320   Hardware rotation: YES
   [lvgl]              Rotation: 90   Rotation type: hardware via display driver
   ```

   So the vendor's Arduino driver was right and the two ports were wrong: the
   ST77922 does take `MADCTL_MV`. **Note the grade carefully** — what is probed
   here is that the driver takes the hardware path and the geometry follows.

3. **The escape hatch, if the glass ever disagrees:** put `transform: disabled`
   in the `display:` block. That forces `has_hardware_transform` false, LVGL
   falls back to `ROTATION_SOFTWARE`, and every flushed rectangle is transposed
   on the CPU into a second buffer of the same size. Nothing else in the config
   changes. It costs one extra buffer allocation and some CPU per flush, and it
   is what the factory firmware did (`LV_DISP_ROT_90`).

   **Verified by building it**, not just read out of the source — adding that
   one line flips the compile-time message to `INFO LVGL will use software
   rotation`. Worth knowing before you need it at 1am.

4. **Touch needs no `transform:` and no `calibration:`, and adding one breaks
   it.** This looks wrong and is not. `Touchscreen::call_setup()` caches
   `display->get_width()`/`get_height()`, and it runs at priority `DATA` (600)
   while `LvglComponent` runs at `PROCESSOR - 5` (395) — so the touchscreen
   caches the panel's **un-rotated** 320x480 and reports points in the native
   portrait frame. LVGL's own indev callback then calls `rotate_coordinates()`
   (`lvgl_esphome.cpp:454`), which for 90° maps `(x, y) → (y, 320 - x - 1)`:
   exactly a native-portrait point turned into a 480x320 landscape one.

   A `transform: swap_xy: true` on the touchscreen would apply the rotation a
   second time. If touches land transposed, the fix is the rotation *direction*
   (`90` vs `270`), not a touchscreen transform.

5. **`draw_rounding` does not need repeating in the `lvgl:` block.**
   `lvgl/__init__.py:257` takes `max(display draw_rounding, lvgl
   draw_rounding)`, so the display's `4` propagates. Confirmed in
   `dump_config`: `[lvgl] Draw rounding: 4`.

## Performance note for the dashboard

At 40MHz with a full 320x480 framebuffer in PSRAM (307,200 bytes, which fits
easily in the 8MB — no need for the sibling project's `buffer_size: 12%`):

| Stage | Time |
|---|---|
| Lambda drawing into the buffer | ~146ms |
| SPI write of the full frame | ~28ms |
| **Total update** | **~177ms** |

ESPHome logs `display took a long time for an operation (178 ms), max is 50 ms`.
**The bottleneck is the drawing, not the bus** — five times the SPI cost — so
raising the clock to 80MHz would buy ~14ms of a 177ms frame. The lever that
matters for the real UI is drawing less per frame, not a faster bus.

**Those figures are for a lambda redrawing the whole frame every second, which
is not how the dashboard draws.** Under LVGL only invalidated rectangles are
rendered and flushed, and the running dashboard logs no `took a long time`
warning at all. The number that carries over is the *ratio*: drawing dominates,
so make the draw buffer fast rather than large.

**Which is why `buffer_size: 25%`, not `100%`, despite 8MB of PSRAM.** The
obvious call is wrong here. `LvglComponent::setup()` only tries internal RAM
first when the buffer fraction is small enough
(`if (this->buffer_frac_ >= MIN_BUFFER_FRAC / 2)`), so asking for a full
307,200-byte framebuffer *guarantees* it lands in PSRAM, where every blend the
CPU does is slower. 25% is 76,800 bytes, fits internal SRAM alongside a build
that uses 36% of it, and LVGL redraws only dirty rectangles anyway. It falls
back to PSRAM on its own if the internal allocation fails.

Hardware rotation also saves a buffer: `ROTATION_SOFTWARE` allocates a second
`rotate_buf_` of the same size, `ROTATION_HARDWARE` does not.

## Prior art worth reading before writing anything

- **[esphome/esphome#18411](https://github.com/esphome/esphome/pull/18411)** —
  Freenove FNK0104N support. A complete ST77922 touch component plus a
  `mipi_spi` model, `320x480`, `draw_rounding 4`, 80MHz, and a 200ms settle
  delay to survive warm restarts. **Closed unmerged for process reasons — no
  reviewer disputed the logic** — and ESPHome's bot published the YAML to use it
  as an external component today. Its init table differs from ours in 8 of 12
  sampled parameter blobs, so it is a template, not a drop-in.
- **[78/xiaozhi-esp32#2112](https://github.com/78/xiaozhi-esp32/pull/2112)** —
  a merged ESP-IDF port of **this exact board**, at
  `main/boards/lcdwiki-es3c35p/`. Independent corroboration of the pinout and
  the `0x55` touch register map. Note it does *not* invert colours, while
  PR #18411 does — a direct conflict to settle by probe.
- **[ydedox/st77922](https://github.com/ydedox/st77922)** — *added during
  bring-up, and the most useful of the lot.* A mirror of the vendor's own
  Arduino example set for this board (29 examples). `Example_01_Simple_test`
  carries the complete driver in two files: `spi_dev.h` confirms the pinout
  independently (CS 10, BL 41, SCLK 12, D0/D1/D2/D3 = 11/13/14/9, 80MHz,
  `SPI_MODE0`, 320x480) and `Simple_test.ino` carries the init table **with
  per-entry delays**, which is what the flash dump could not give. Its tail is
  the thing to read:

  ```c
  {0x21, ..., 0,   0},   // INVON
  {0x11, ..., 0, 120},   // SLPOUT + 120ms   <- ESPHome allows only 10ms
  {0x29, ..., 0,   0},   // DISPON
  {0x2C, ..., 0,   0},   // RAMWR
  {0x3A, {0x01}, 1, 0},  // COLMOD
  {0x36, {0x00}, 1, 0},  // MADCTL  <- corroborates the .bss-zero deduction
  {0x35, {0x01}, 1, 20}, // TEON
  ```

  Caution: its parameter blobs are a **sibling variant, not this unit's** —
  `0x86` is `0xCD…` against our dump's `0xC6…`, and `0x96`/`0x97`/`0xBA` differ
  too. Take its *structure and timing*, not its bytes. Our flash dump remains
  authoritative for this board.
- **[espressif/arduino-esp32#12694](https://github.com/espressif/arduino-esp32/issues/12694)**
  — someone in exactly this position (erased the factory firmware, wanted
  working example code) on the same N16R8 ST77922 board. Open, no comments, no
  resolution. Useful only as confirmation that no official example exists.
- `components/mipi_spi/models/st77916.py` in-tree is the closest style
  precedent for how a model file should cite its provenance — and, now,
  evidence that a QSPI Sitronix panel works through this exact framework path
  with COLMOD `0x55`.

Treat the vendor wiki, spec PDF and schematic as **one** source, and the xiaozhi
and Freenove ports as **one** lineage (they share 46 init commands). The vendor
Arduino examples are a **third** leg — same author as the wiki, but working
code with timings rather than prose. The only genuinely independent leg remains
this board's own binary.

## Reproducing first light

```bash
cd esphome
esphome run es3c35p-diag.yaml            # serial for the first flash, OTA after
# then PHYSICALLY power-cycle: unplug USB-C, wait 10s, replug
```

`esphome/secrets.yaml` is gitignored and must exist first with `wifi_ssid`,
`wifi_password`, `api_encryption_key`, `ota_password`. Keep `logger:` at
`DEBUG`, not `VERBOSE` — VERBOSE prints the WiFi PSK in clear text, and buries
the display command dump under per-byte I²C traffic.

## Restoring the factory firmware

Write this down before the first erase, not after. BOOT is GPIO0, RESET acts on
CHIP_PU; hold BOOT while tapping RESET to force download mode.

Use ESPHome's bundled esptool — the `esptool.py` on this Mac's `PATH` has a
dead shebang (see the probed section):

```bash
/Users/jamiemeredith/.local/pipx/venvs/esphome/bin/python -m esptool --port /dev/cu.usbmodem* --baud 230400 write-flash --flash-size keep --flash-mode keep --flash-freq keep 0x0 backup/stock-firmware-ES3C35P.bin
```

`keep` preserves the mode/size/frequency already encoded in the dump's own
bootloader header (`qio120`, 16MB). sha256 of the image:
`cb90e3d245a402ec9ea79cc464dfa15b4f31a349f39fda4e548a15117b9971cd`.
