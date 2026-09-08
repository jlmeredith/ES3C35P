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

| Grade | Meaning |
|---|---|
| **probed** | Read off this physical unit over USB. |
| **firmware** | Decoded out of this board's own factory image — read off this unit before ESPHome overwrote the flash, sha256 `cb90e3d2…9971cd`, and **not redistributed here** (see [Restoring the factory firmware](#restoring-the-factory-firmware)). Byte offsets below are into that image, so a dump of your own can be checked against them. Proves what the shipped code *intends*, not what the copper does. |
| **vendor** | From the wiki, spec PDF or schematic. One source, not three — the PDF and schematic are the same author as the wiki. |
| **inferred** | Deduced. Not read from anywhere. Treat as a hypothesis. |

## Probed on this unit

| Property | Value | How |
|---|---|---|
| MCU | ESP32-S3 (QFN56) rev v0.2, Xtensa LX7 dual core @240MHz | `esptool chip-id` |
| PSRAM | **8MB embedded OPI** (AP_3v3) | esptool `Features` line |
| Flash | **16MB**, mfr `0x5e` dev `0x4018` | `esptool flash-id` |
| Crystal | 40MHz | `esptool flash-id` |
| WiFi MAC | `7c:e8:b1:xx:xx:xx (this unit; last three octets withheld)` | `esptool chip-id` |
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
2. **`rotation: 90` on `model: CUSTOM` will set a bit this chip may not have.**
   `DriverChip("CUSTOM")` carries no defaults, so `transforms` returns the full
   `{mirror_x, mirror_y, swap_xy}` set (`mipi/__init__.py:397-405`), which makes
   `rotation_as_transform` take the hardware path and OR in `MADCTL_MV` (`0x20`,
   `mipi/__init__.py:133, 587`). Two independent codebases state the ST77922
   cannot swap axes in hardware. Bring up at `rotation: 0`.

   **New conflict, unresolved.** The vendor's own Arduino driver *does* set
   MADCTL bit 5 for landscape — `LCD_Set_Rotation` case 3 computes
   `(1<<5)|(1<<7)` = `0xA0` = MV|MY and swaps `width`/`height`
   ([ydedox/st77922](https://github.com/ydedox/st77922), `Simple_test.ino`).
   That is a third source saying the hardware swap *does* exist, against
   PR #18411 (which declares only `{mirror_x, mirror_y}`) and the xiaozhi port.
   Do not treat "cannot swap axes" as established. It is now 2-against-1 and
   **the cheap experiment is to try `rotation: 90` and look** — this panel is
   known-good at `rotation: 0`, so a bad result is unambiguous.

   **Weaker than it looked (2026-09-06, PH3).** Reading the whole function
   rather than the one case: `LCD_Set_Rotation` is internally inconsistent.
   Case 3 sets MV as described, but **case 1 — the landscape case the demo's
   `setup()` actually calls** — computes `(0<<3)|(1<<2)|(1<<6)` = `0x44` =
   MX|MH, with **no MV bit**, while still swapping `width`/`height`. A MADCTL
   with no MV cannot produce a hardware axis swap, so either case 1 is dead
   code the vendor never exercised or case 3 is. The vendor driver is
   therefore not a clean third vote; it is one file voting both ways, and the
   only thing that settles this is putting `rotation: 90` on the panel.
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
matters for the real UI is drawing less per frame (partial updates, fewer
`filled_rectangle` calls), not a faster bus.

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

  **Correction (2026-09-06, PH3).** The earlier caution here — "its parameter
  blobs are a sibling variant, not this unit's" — was reading only half the
  file. `Simple_test.ino` carries **two** complete 63-entry ST77922 tables: an
  active one, and a second one directly above it commented out. They are the
  two panel variants of this reference design. Diffed entry by entry against
  our 56:

  | | matches our dump |
  |---|---|
  | **commented-out** table | **54 of 56** — including every blob previously flagged as differing (`0x86` = `0xC6…`, `0x96`/`0x97`/`0xBA`) |
  | active table | 47 of 56 |

  The two exceptions are entry 18 (`0x71`: ours `0xD0`, commented table `0xC0`)
  and entry 20 (`0xBE`: ours `0x26 00 9D`, commented table `0x1E 00 9D`) — and
  at both of those, ours matches the **active** table instead.

  So this board runs the commented-out variant with two parameters taken from
  the active one, and **every byte we recovered from the flash dump also
  appears in openly published vendor source.** That is a second independent
  confirmation that the dump was decoded correctly, and it is what makes the
  table publishable upstream without citing a firmware binary.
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

## What went back upstream

Two things came out of this bring-up that belong to other people's projects,
so they were sent there rather than kept here.

- **[esphome/esphome#19010](https://github.com/esphome/esphome/issues/19010)** —
  the hard-coded 10ms after `mipi_spi`'s appended `SLPOUT`. This is the trap
  that cost this bring-up a session: the panel lights, the sequence completes
  without error, frames clock at full rate, and the screen is black. There is
  no YAML-level fix, only the workaround this repo uses (issue `11h` yourself
  at the end of your own `init_sequence` and settle behind it). Filed with the
  vendor's own `{0x11, …, 120}` as the evidence, plus the wrong comment above
  the `PIXFMT` append in the same function.
- **[esphome/esphome#19011](https://github.com/esphome/esphome/pull/19011)** —
  a `mipi_spi` model for this board. `ES3C35P`, data only, no C++, one file. It
  carries what this repo probed: 320x480, RGB order, `invert_colors`,
  `draw_rounding: 4`, 40MHz, CS on GPIO10, and the init table. It cites the
  vendor's published Arduino source rather than the firmware dump, which the
  table diff above makes honest. Touch needs nothing new — the in-tree
  `st7123` platform already drives the controller at `0x55`. Docs row:
  [esphome/esphome.io#7341](https://github.com/esphome/esphome.io/pull/7341).

  The model declares `transforms={mirror_x, mirror_y}` only, so rotation is
  done in software. That is the conservative reading of the unsettled MV
  question above: software rotation is correct whether or not the hardware
  swap exists, while declaring a swap the chip lacks breaks every user.

  This builds directly on
  [esphome/esphome#18411](https://github.com/esphome/esphome/pull/18411)
  (Freenove FNK0104N, @pigeond), which found the same panel first. That PR was
  closed unmerged on process grounds, stated in its own thread: `boards.py` is
  generated and must not be hand-edited, and a PR should touch one component.
  It also shipped a whole `st77922_touch` C++ component, which this bring-up
  proved unnecessary. Ours is one file touching one component.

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

**The image itself is not in this repo.** It is LCDwiki's compiled firmware and
they grant no licence to redistribute it, so what is published is its identity
and not its bytes: sha256
`cb90e3d245a402ec9ea79cc464dfa15b4f31a349f39fda4e548a15117b9971cd`, 16MB,
Arduino-ESP32 core 3.2.0 on ESP-IDF v5.4.1, sketch compiled 2025-07-01. Compare
that against a dump of your own to know you have the same image this document
was written from.

**So dump yours before you flash anything.** There is exactly one chance:

```bash
esptool --port /dev/cu.usbmodem* --baud 230400 read-flash 0x0 0x1000000 backup/stock-firmware-ES3C35P.bin
```

Expect that to drop partway and read it in 256KB chunks instead — long reads
over the native USB-Serial/JTAG failed around 40% here at 921600 and 460800,
and 230400 is the rate that completed.

Writing it back: BOOT is GPIO0, RESET acts on CHIP_PU; hold BOOT while tapping
RESET to force download mode.

Use ESPHome's bundled esptool — the `esptool.py` on this Mac's `PATH` has a
dead shebang (see the probed section):

```bash
/Users/jamiemeredith/.local/pipx/venvs/esphome/bin/python -m esptool --port /dev/cu.usbmodem* --baud 230400 write-flash --flash-size keep --flash-mode keep --flash-freq keep 0x0 backup/stock-firmware-ES3C35P.bin
```

`keep` preserves the mode/size/frequency already encoded in the dump's own
bootloader header (`qio120`, 16MB). sha256 of the image:
`cb90e3d245a402ec9ea79cc464dfa15b4f31a349f39fda4e548a15117b9971cd`.

## Second unit — `7c:e8:b1:b0:ca:04` (2026-09-07)

A second board of this model was brought up on 2026-09-07. **It is not a
variant and it needed no bring-up of its own**, and the evidence for that is
stronger than a matching part number: its factory flash was read off in full
before anything was written, and the partitions compare byte for byte against
the first unit's stock image.

| Region | sha256 (first 16 hex) | Same? |
|---|---|---|
| bootloader `0x0`–`0x8000` | `a6679b7250942fb9` | **identical** |
| partition table `0x8000` | `0bcf1787e46f4bf1` | **identical** |
| `app0` `0x10000`–`0x310000` | `8d6e83f1419b22aa` | **identical** |
| `app1` `0x310000`–`0x610000` | `908b6cfc9aef496d` | **identical** |
| `ffat` `0x610000`–`0xff0000` | `db2ad35d18eb178d` | **identical** |

The whole 16MB images differ only inside `nvs`, which holds per-unit RF and ADC
calibration. Same LCDwiki build, same Arduino FQBN
(`FlashSize=16M PSRAM=opi PartitionScheme=app3M_fat9M_16MB FlashMode=qio120
USBMode=hwcdc CPUFreq=240`, compiled `Jul 1 2025`), same ST77922 QSPI panel,
same ES8311, same st7123 touch at `0x55`. Every claim in this document
therefore covers both units.

Probed identically: ESP32-S3 (QFN56) rev v0.2, 16MB flash mfr `0x5e` dev
`0x4018`, 8MB embedded PSRAM `AP_3v3`, 40MHz crystal, native USB-Serial/JTAG.

**Full-image reads worked at 921600 on this unit** — 16MB in 206s, both boards
read in parallel — which contradicts the read-rate note in
[Restoring the factory firmware](#restoring-the-factory-firmware). That note
was written against a session where 921600 and 460800 both failed around 40%;
the difference is the cable and hub, not the board. Treat 230400 as the rate to
fall back to, not the rate to start at.

Its own factory image is kept out of git for the same licensing reason as the
first unit's: `~/Backups/es3-new-boards/factory-16MB-7ce8b1b0ca04.bin`,
sha256 `2288b491f5c2b62a9884bc7e61dc537c791c9cfd9c62ea31bf09798748e58d49`.

### The config is a name, and nothing else

`esphome/es3c35p2-rooms.yaml` is twenty lines: two substitutions and a
`packages:` include of `es3c35p-rooms.yaml`. Top-level substitutions beat a
package's, so `name` and `friendly_name` are the entire difference between the
two units. Duplicating the device config would have created a second file to
keep in step with every future change, which is the drift this fleet already
pays for elsewhere. It is gitignored for the same reason the file it includes
is: a published copy would carry dangling includes.

### Verified on hardware, first ESPHome boot

- `Setting resolution to 480 x 320 (rotation 90)`, `Rotation type: software`.
- `psram: Available: YES, Size: 8192 KB`.
- `st7123.touchscreen: Address: 0x55`, `Read dimensions 320/480`, max touches 5.
- I²C scan: `0x18` alone on the cold boot after flashing, then `0x18`, `0x28`,
  `0x55` on the next soft reboot — exactly the behaviour the
  [scan-order trap](#ic-scan-order-hides-the-touch-controller) predicts, and
  the second sighting of it.
- `Local MAC: 7C:E8:B1:B0:CA:04`, DHCP `192.168.6.39`, hostname
  `es3c35p2-rooms`, API answering on 6053.
- `safe_mode: Boot seems successful; resetting boot loop counter` — no
  `Guru Meditation`, no `Boot loop detected`.

### Identify by MAC, never by device node

Three ESP32-S3 boards on this Mac enumerate as indistinguishable
`/dev/cu.usbmodemNNNNN` nodes whose numbers change on every replug. Resolve the
node before every flash:

```bash
for p in /dev/cu.usbmodem*; do printf "%s -> " $p; \
  .venv/bin/esptool.py --port $p --no-stub chip_id 2>&1 | grep -i "^MAC:"; done
```

| MAC | Board |
|---|---|
| `7c:e8:b1:b2:83:24` | ES3C35P #1 — `es3c35p-rooms`, 192.168.6.72 |
| `7c:e8:b1:b0:ca:04` | ES3C35P #2 — `es3c35p2-rooms`, 192.168.6.39 |
| `b8:1f:3f:c3:a0:c8` | ES3C28P (sibling project) |

A `read_flash` is read-only but it *does* hard-reset the board when it
finishes, so a panel that drops off Home Assistant for a minute during a survey
has been rebooted, not damaged.

## Layout: both 3.5" panels now take the derived sizing (2026-09-07)

`generate.py` computed `step_btn` and `ctl_w` from the row height and panel
width but never used them here — the climate steppers and media transports
still carried the hardcoded `62`/`62`/`100` from the original 480x320 design,
while the sibling ES3C28P had been moved onto the derived path when its narrower
panel wrapped the transport row. Two panels running the same generator down two
different code paths is the setup for the next layout bug, so both now use the
derived values (`step_btn` 46, `ctl_w` 80, play/pause 92 at 480x320).

The two `generate.py` copies now differ **only** in the geometry constants
block — `W, H`, `PAD`, `HDR_H`, `TABS_H`, `MAX_DEVICES`, `MAX_PLAYERS`, the
detail-sheet heights and the type scale. That is the intended shape: one
dashboard, one code path, per-panel geometry.

Verified in `preview.py` before flashing — all six pages (`room`, `climate`,
`media`, `menu`, `detail`, `settings`) render with no faults — then OTA'd to
both units, both of which came back with `Boot seems successful`.

### Home Assistant adoption — actions are OFF by default, again

Adding the second unit confirmed the trap the sibling project recorded: Home
Assistant creates **every** ESPHome config entry with
`allow_service_calls: false`. Read straight off the options flow the moment the
entry loaded — `default: false` on the new entry, `true` on both panels that
had already been corrected. Until it is flipped, every tap on that panel is
silently dropped and the tile goes amber then red; the panel is reporting the
refusal correctly and the fault is entirely HA-side.

Adoption also needs the API encryption key pasted into the discovery dialog.
The second unit shares the first's key, because its config `!include`s the
first's and that resolves `!secret api_encryption_key` to the same value — Home
Assistant will show it on the ES3C35P Rooms device page.

State as of 2026-09-07, all three entries verified:

| Entry | `allow_service_calls` | Entities |
|---|---|---|
| ES3C28P Rooms | true | 17 |
| ES3C35P Rooms | true | 17 |
| ES3C35P-2 Rooms | true | 17 |

## One generator, in `panel-ui/` (2026-09-07)

**Supersedes the section above.** That one ended "the two `generate.py` copies
now differ only in the geometry constants block". There is one copy now.

The two panels ran their own copies of `generate.py`. **The entire diff between
them was 72 lines, and every one of them was a number** — `W, H`, `PAD`,
`HDR_H`, `TABS_H`, `HDR_RIGHT_W`, `MAX_DEVICES`, `MAX_PLAYERS`, the
`GRID_SHAPE` table, six font sizes, two widget heights and the width PyYAML
wraps at. The other ~1,890 lines — the page tree, the Home Assistant plumbing,
the pending/failed/unreachable state machine, the generated C++ — were
duplicated character for character, and `preview.py` was duplicated exactly
apart from an HTML `<title>`.

That is a fork that costs twice for every fix and drifts when a fix lands on one
side only, which is what the header rework above had already been.

Those numbers now live in `panel_ui/panels.py` in a sibling **`panel-ui`**
checkout, one `Panel` per model, and this repo carries three files instead of a
copy: `_panel_ui.py` (which panel this is, and how to find the package) plus
three-line `generate.py` and `preview.py` drivers. `./generate.py &&
./preview.py --strict` is unchanged. Adding a panel is adding a `Panel`.

`HDR_LEFT_W`, `CONTENT_H` and `GRID_SHAPE` are **derived** rather than written
out per panel. Writing them out is how the sibling panel's `HDR_H` 26 → 40
change grew three layout faults (`../../ES3C28P/docs/hardware.md`).

The package is deliberately **not** vendored here and **not** a submodule. This
repo gitignores its whole dashboard layer because `rooms.yaml` is a
room-by-room inventory of this house; a tracked submodule entry would reverse
that quietly. The drivers find the package beside any ancestor directory, so a
git worktree needs no configuration. Nothing in `panel-ui` names an entity, a
room or a device.

### The proof is a diff of nothing

`panel-ui/accept.py` regenerates all nine fragments for **both** panels from
the shared package into a throwaway directory and requires each one
**byte-identical** to what the panel is running:

```
./accept.py es3c28p=…/ES3C28P/esphome es3c35p=…/ES3C35P/esphome
```

Both panels: nine files identical, `--strict` clean on all six pages. That is
the only affordable evidence that an edit to the shared generator is
behaviour-preserving across two models — reflashing both and eyeballing them is
~1,100–1,300 s per device. Run it before every commit that touches the
generator.

The one file that legitimately changed is the 2.8" panel’s `preview.html`, by
exactly one line: its rendered viewport was still a hardcoded `480x320` box —
`W, H` and the type scale had already been fixed in both copies, but that CSS
literal
and the `16px` fallback for an unknown font id — the 480x320 body size —
survived. Both now come from the panel. `--strict` was already honest; the
picture beside it was not.

To show the gate has teeth rather than merely passing: solving this panel’s own
pages against the 2.8"’s geometry produces **104 faults** across six
pages.

## The device index is an index now, not a bit position (2026-09-07)

`dev_on`, `dev_pending`, `dev_failed` and `btn_paint_mask` were single
`uint32_t` globals. That made the flat device index **a bit position**, and 32
a hard ceiling — the generator exited at 33, by design and with a clear
message, which was to its credit. **Five rooms already use 26.** A panel in
every room roughly doubles that and the build stops.

They are `bool[N_DEVICES]` arrays now. This is not a new mechanism: `dev_bri`
and `dev_pend_ms` have always been per-device arrays, and all six now share one
`_dev_array()` helper — including the no-`initial_value` caveat those two
already documented, because `GlobalsComponent<T>` declares `T value_{}` and
passing an initial value picks the scalar constructor instead.

- `(id(dev_on) >> d) & 1u` → `id(dev_on)[d]`
- `id(dev_pending) |= (1UL << d)` → `id(dev_pending)[d] = true`
- `if (id(dev_pending) == 0)` → `dash::any(id(dev_pending), dash::N_DEVICES)`
- `__builtin_popcount(id(btn_paint_mask))` → `dash::count_set(…)`

**Both tap sites are now bounds-checked on both ends.** A shift past the word
width was undefined behaviour; an array write past the end is a memory stomp,
so `d < dash::N_DEVICES` stopped being pedantry.

The 32-device exit is replaced by a **256 sanity rail**, framed like
`WIDGET_ARENA`: a rail against a runaway `rooms.yaml`, not a hardware limit.
256 devices costs 1KB across the four arrays on a board with 8MB of PSRAM, and
the widget budget and the ESPHome API's subscription count both bind long
before it.

### `online_mask` stays a `uint64_t` bitmask, on purpose

It is **Home Assistant's** index, not this panel's. It arrives as one decimal
integer in a `text_sensor`, so its width is HA's to choose and widening it
means changing what that template publishes. It also grows with the *house's*
Govee inventory rather than with the number of panels, so it does not scale
with a panel in every room the way the device index did — 36 of 64 today, and
`bit_order()` fails loudly rather than silently if that is ever crossed.

### What was checked, and what was not

- **`dash_tables.h` compiles**, `-Wall -Wextra` clean, on both panels. The
  header is generated C++ whose only other compiler is an ESPHome build at
  ~1,100–1,300 s per board, so a typo in it was previously found twenty minutes
  late, twice. `panel-ui/hdrcheck/` stubs the handful of LVGL symbols
  `retheme()` names and really compiles everything else, exercising every new
  symbol the way the generated lambdas use them. `accept.py` runs it.
- **`esphome config` is valid on all three device configs** (`es3c28p-rooms`,
  `es3c35p-rooms`, `es3c35p2-rooms`) on ESPHome 2026.8.2, and the expanded
  config shows `type: bool[26]` — so the array globals pass schema validation,
  which was the main unknown.
- **Both panels' generated files changed identically**, which is expected: the
  device index is panel-independent. `preview.py --strict` is clean on all
  twelve pages.
- **NOT compiled or flashed.** `esphome config` expands the YAML but does not
  compile the lambdas inside it. That needs `esphome compile`, which belongs on
  a build box rather than this Mac.

### It compiles. (2026-09-07, later the same evening)

The section above ended "NOT compiled or flashed", which was true when it was
written and is not now. **All three device configs build real ESP32-S3
firmware**, on `z370`, with **zero new warnings**:

| Config | Result | RAM | Flash |
|---|---|---|---|
| `es3c28p-rooms` | compiled | 37.2% (127,127 / 341,760) | 15.8% (1,282,719 / 8,126,464) |
| `es3c35p-rooms` | compiled | 37.2% (127,063 / 341,760) | 15.9% (1,293,075 / 8,126,464) |
| `es3c35p2-rooms` | compiled | — inherits the above | — |

The generated C++ confirms the change is what actually built:
`dev_on->value()[d]`, `dash::any(dev_pending->value(), dash::N_DEVICES)`,
`dash::count_set(btn_paint_mask->value(), dash::N_DEVICES)`.

**Three warnings, all pre-existing and none from this change:** `retheme()` ORs
an `lv_part_t` with an `lv_state_t`, which LVGL 9 deprecates — one site in
`dash_tables.h`, two in `generated_scripts.yaml`. They are deleted by the
`retheme()` → `lvgl.style.update` item, not by this one.

`panel-ui/compile-on-box.sh` is that build, packaged. It syncs the panel
directory to a build box, writes **placeholder secrets there** (real
credentials never leave the workstation; a compile only needs them to exist and
be the right shape), installs ESPHome on first use, and compiles. The firmware
it produces is deliberately not flashable — the output is the exit code.

It runs on a box because the same build is ~1,100–1,300 s here and ~90 s on 12
cores with the ESP-IDF cache warm. **Still not flashed**, and nothing on any
wall has changed.

## Layout is solved by LVGL now, not by arithmetic (2026-09-08)

`generate.py`'s 684 lines of layout were hand-derived pixel arithmetic:
`CONTENT_H`, `HDR_LEFT_W`, per-row heights, `step_btn = min(46, per - 30)`,
`ctl_w = max(32, int(W * 0.55) // 3 - 8)`. They are grid tracks now.

```
page      rows [HDR_H, FR(1), TABS_H]         chrome, what is left, chrome
header    cols [FR(1), CONTENT, CONTENT, …]   one column per thing on the right
climate   cols [FR(3), TOUCH, FR(2), TOUCH]
media     cols [FR(2), FR(1), FR(1), FR(1)]
tiles     FR(1) rows and columns, cells STRETCH
```

**The reason is not portability.** With two fixed geometries that is worth
very little. It is the cascade recorded above: `HDR_H` moved 26 → 40 and three
layout faults followed it down the page. Not one of them was a mistake in that
change — all three were neighbours of a height that had been written down
twice, and nothing knew they had been missed. A track that says *what is left*
cannot fall out of step with the thing it is left over from.

| was | is |
|---|---|
| `HDR_LEFT_W = W - 2*PAD - 4 - HDR_RIGHT_W` | `FR(1)` beside `CONTENT` columns |
| `height: CONTENT_H` **and** `flex_grow: 1` on one block | the page's middle row |
| `step_btn = min(46, per - 30)` | `TOUCH`, one thumb-target constant |
| `ctl_w = max(32, int(W * 0.55) // 3 - 8)` | `FR(2) FR(1) FR(1) FR(1)` |
| `48%` tiles paired into hand-built rows | one grid, two columns |
| `112` for the brightness box, on both panels | `FR(1)`, whatever is left |

Arithmetic in the layout region went from 22 sites to 2, and both survivors
count grid cells or choose a font size. `HDR_LEFT_W` and `HDR_RIGHT_W` no
longer exist in `panels.py`; `CONTENT_H` survives deriving nothing but a
**type** decision — whether a climate row can pay for `font_lg`'s line box.
Widgets per page went 196 → 184: a nesting level is gone from every header,
and the settings page's third hand-copied header is folded into the shared one.

### The gate was weaker than its own docstring

`preview.py --strict` has always promised to fail on *"a container whose
children overflow it"*. It never checked it: `check()` compared every box to
the screen and to its siblings, and never to its parent. **Adding the check it
already claimed found 37 faults across the twelve pages both panels were
running** — including the 2.8" panel's detail sheet, where the brightness box was
`66 + 112 = 178px` of a `152px` content area and hung **26px into the tab
bar**. That `112` was the same on both panels, a number that survived the
fork; the tab bar drew over it, so it read as a short slider rather than as a
fault.

Two smaller corrections came with it. Per-side padding was ignored entirely,
so the `pad_left: 8` on every header button was eight pixels the check could
not see. And every label was floored at three characters, on the reasoning that
generated text is a placeholder Home Assistant rewrites — true only of a label
with an **id**, since nothing addresses an anonymous one. Flooring them claimed
a `-` needed 50px of a 46px stepper button.

### Teaching the solver was the hidden cost, and it was the point

`preview.py` refuses what it cannot model — it raises and reports the page
**NOT VERIFIED** rather than passing it — so the primitives had to be
implemented before the rewrite could use them: `CONTENT` grid tracks (two
passes now, since a track cannot be sized before its occupants are measured),
`SIZE_CONTENT` recursively, per-child `grid_cell_x_align`/`y_align`, per-side
padding, and the integer and omitted grid-dimension forms `GridLayout.validate`
accepts. Two behaviours were read off LVGL's source rather than assumed: a
percentage inside a grid resolves against the **container's** content box, not
the cell (`lv_obj_get_content_width(parent)`), and `STRETCH` **overrides** a
widget's own size rather than deferring to it (`item_w = col_w`, `lv_grid.c`).

### Two capacity claims turned out to be false

`MAX_PLAYERS` was a number in `panels.py` described as "the content height
divided by ~70px" — the right calculation, written down as its answer. It said
**3** on the 3.5" panel, and three media rows do not fit it: name + state +
title is 67px of line box in a 63px row. It is derived now, from the same 1.2
line box the gate measures with, so a config the rail accepts is a config the
gate passes. There was no `MAX_ZONES` at all, and **three climate zones
overflow both panels** — which nothing had said, because the house has two
thermostats.

### What was checked

- **`--strict` clean on all twelve pages**, both panels — and on every view at
  every size the rails allow (1..`MAX_DEVICES` tiles, 1..8 menu rooms,
  1..`MAX_PLAYERS`, 1..`MAX_ZONES`, 1..`MAX_METRICS`), not just the one shape
  `rooms.yaml` happens to have. That sweep is what found the two false
  capacity claims and a `"Solar forecast"` page title too long for the
  2.8" panel's header button (it reads `"Solar"` now, matching its tab).
- **`accept.py`**: nine files regenerated byte-identically for both panels,
  `dash_tables.h` compiling `-Wall -Wextra` clean. Only `generated_pages.yaml`
  changed against the old generator — the C++ tables, the scripts and the
  entity plumbing are untouched, and **every widget id is identical**, so no
  repaint, no `paint_chrome` and no `retheme()` walk is affected.
- **Real firmware, on `z370`**, for `es3c28p-rooms` and `es3c35p-rooms`, with
  a forced rebuild of `main.cpp` so the lambdas were genuinely recompiled:
  **exactly the 3 known `retheme()` `lv_part_t | lv_state_t` warnings and no
  new ones.** RAM 37.2%, flash 15.8% / 15.9% — unchanged.
- **NOT flashed.** Nothing on any wall changed.

### One design change worth naming

`TOUCH` is a new per-panel constant (48 / 56) and the only kind of size still
written down: a thumb is a fixed physical size, so a control sized for one is
the one thing on the panel that cannot be a share of the screen — the smaller
panel needs a *bigger* fraction of itself, not a scaled copy. It replaced
`HDR_H + 8` (the night toggle) and `min(46, per - 30)` (the climate steppers),
two arithmetic routes to the same 46–56px, neither of which said what it was
for.

The steppers are `grid_cell_y_align: CENTER` rather than the grid's default
`STRETCH`, and that is a look rather than a fit: they are page-coloured, so a
stretched one is a slot cut through the card top to bottom and the row reads as
three cards with gaps rather than one card with two buttons on it.

## Views are components now, with a contract they have to keep (2026-09-08)

`generate.py`'s views assembled nested dicts by hand, and every view assembled
the same few shapes: a group of labels that shows a value and says what it is,
a button that fires one Home Assistant action, a button that commands a device
through the pending/failed machine, a grid of those. Adding the eleventh
visualization the platform plan wants meant writing that assembly an eleventh
time, and changing one meant finding every view that had written it out.

Three components now, covering five of the seven views:

| | is | used by |
|---|---|---|
| `Readout` | labels that show a value and say what it is | climate ×2, media, energy, detail, settings |
| `Control` | a button that fires one Home Assistant action | climate ×2/zone, media ×3/player |
| `DeviceButton` | a button that commands a device | the room tiles, the detail sheet's toggle |

plus `deck()` — "these things, N to a row", which **six** of the seven views
were each saying differently — and `view()`, which is chrome, content, chrome.

Anything that did not simplify at least two real views was left unbuilt. An
"icon plus a word" component was the near miss: four sites want it, and they
differ in font, colour, padding, alignment and which of the two labels carries
an id, so it would have taken more parameters than it saved lines.

### The contract, and it is checked

Each component declares three things before it emits anything, and each is
verified against what it actually emitted:

- **`binds`** — the widget ids it exposes, by role. **This is the one that
  matters.** In C++ an id is `id(x)` and a rename is a build error; in YAML it
  is `{"lvgl.label.update": {"id": "w_zone_0_cur"}}` and a rename is a label
  that quietly stops updating and a panel that still previews fine. The id is
  written once, where the widget is made, and `entities()` reads the
  declaration rather than retyping the string 600 lines later.
- **`emits`** — the Home Assistant actions it fires. Every one of them reaches
  out of the panel and changes something in the house.
- **`cost`** — what it costs in widgets.

That deleted three `if "climate" in views` guards in `entities()` — the
plumbing re-deriving whether a widget exists from the view list, which is a
guess about a page tree that function cannot see. It asks `bound("zone_0")`
now, and `None` means no view built it.

The cost declaration exists because **the layout rewrite went 196 → 184 widgets
by removing wrappers, and a component library is the classic way to spend that
back**, one hidden positioning container per instance, invisibly, across every
page at once. The budget line names them: `Control x10 = 20, DeviceButton x7 =
21, Readout x8 = 28` of 184. The total did not move.

**The pending / failed / unreachable state machine is not tidied away by any of
this.** The ESPHome API carries no response for a *refused* action — `on_error`
never fires, because nothing is sent — so the amber-then-red timeout is the
only signal a panel can give that a tap went nowhere, and Home Assistant ships
the ESPHome config entry with actions disabled, which is what this panel did on
its first day. It lived in `view_room` and again in `view_detail`; it lives in
`DeviceButton` now, written once instead of twice.

### A second gate, named after the bug it exists for

`check_lids()`: **every positioning container must be `clickable: False`.** An
LVGL `obj` is clickable by default, so one left clickable is an invisible lid
over every control it wraps — it swallows the press and passes none of it on.
That is what made the header untappable, and the press that appeared to "go
through" was landing on the tile below it. `_box()` has defaulted it off since
the header rework; this is the check that nothing composed on top of `_box()`
can quietly undo that.

Both new gates were run against a deliberately broken generator to confirm they
fire — a component that renames a widget, one that grows a wrapper per
instance, one that fires an undeclared action, and a `_box()` left clickable.

### The sweep is a script now, and it found two more false claims

The layout rewrite solved every view at every size the rails allow by hand, and
that is what found `MAX_PLAYERS` and the missing `MAX_ZONES`. It is
`panel-ui/sweep.py` now: it synthesises a config (nothing in it reads the real
`rooms.yaml`, and nothing in `panel-ui` names an entity, a room or a device),
selects every view so all seven pages are solved, holds every axis at its rail
and walks one from 1 up to it. Names are placeholders at a **stated
ten-character width**, because the gate measures text and a sweep of `"A"` and
`"B"` would pass layouts the glass would not.

It found two more, both in the room menu, and **neither is something the layout
gate can see — a pick too small for a thumb overflows nothing:**

- **The room count had no rail at all.** The menu is the one place rooms cost
  pixels rather than table bytes, and its picks drop under `TOUCH` at **six**
  rooms on both panels. The house has five, which is the edge of it, by luck.
- **`cols = 2 if len(rooms) > 3 else 1` made three rooms worse than five.**
  Four picks in one column is four rows of 35px; six picks in two columns is
  three rows of 48px. A threshold on the room count was standing in for the
  question that actually decides it, which is how many rows fit.

So the menu takes the fewest columns that gets its picks into the rows a thumb
leaves room for, and `MAX_ROOMS` follows from that. The column count is
**derived against the layout gate's own advance**, so a room count the rail
admits is a menu the gate passes: three columns is 101px on the 2.8" panel and
a ten-character name is 108px of `font_md` there, so that panel gets two
columns and five rooms where the 3.5" panel gets three and eight. The smaller
panel needing a *bigger* fraction of itself is the same thing `TOUCH` already
says about a thumb.

`MAX_ROOMS` is a rail on this menu, not on the house, and it says so where it
fails: the fix past it is a menu that scrolls or pages, not a bigger number.

That also removed a copy. `ADVANCE` and `LINE_H` were written out in **both**
`panels.py` and `preview.py` — two copies of the pair of numbers whose entire
job is that the capacity rails and the layout gate agree about what fits. The
gate imports them from `panels.py` now.

### What was checked

- **`accept.py`**: nine generated files byte-identical for **both** panels,
  `dash_tables.h` compiling `-Wall -Wextra` clean, `--strict` clean on all
  twelve pages. For a refactor that is the whole proof.
- **Stronger than that**: every shape the sweep visits was generated against
  the *pre-change* generator as well — **44 shapes × 9 files × 2 panels** — and
  the only divergence anywhere is the menu grid's row and column counts, which
  is the change that was meant. **Every widget id is identical**, so no repaint,
  no `paint_chrome` and no `retheme()` walk is affected.
- **`sweep.py`**: every size on every axis verified on both panels, all seven
  pages — including the energy page, which the house's own config does not
  build and which therefore had never been through the gate at all.
- **Real firmware on `z370`** for `es3c28p-rooms` and `es3c35p-rooms`: exactly
  the 3 known `retheme()` `lv_part_t | lv_state_t` warnings and no new ones.
  RAM 37.2%, flash 15.8% / 15.9% — unchanged.
- **NOT flashed.** Nothing on any wall changed.
