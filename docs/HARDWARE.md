# Hardware profile — LCDwiki ES3C35P

3.5" ESP32-S3 display board, sold as **ES3C35P** (with speaker) or **ES3C35P-NS**
(without). Vendor page: <https://www.lcdwiki.com/3.5inch_ESP32-S3_Display>.

Everything below is graded by how it was established. That grading is the point
of this document: the sibling project was burned twice by trusting a vendor
table, so a claim's provenance is recorded next to the claim.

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
| WiFi MAC | `7c:e8:b1:xx:xx:xx (this unit; last three octets withheld)` | `esptool chip-id` |
| USB | **native USB-Serial/JTAG**, VID `0x303A` PID `0x1001`, USB-C | `ioreg -p IOUSB` |
| Port (macOS) | `/dev/cu.usbmodem*` — no CH340, no `usbserial` | `ls /dev/cu.*` |
| Partitions | nvs, otadata, app0/app1 3MB each, ffat 9.875MB, coredump 64K | parsed from flash `0x8000` |

Long flash reads over the native USB drop partway. Read in 256KB chunks at
230400 baud; 921600 and 460800 both failed around 40%.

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

| Property | Value | Where |
|---|---|---|
| Panel | **ST77922**, QSPI, **320x480 native portrait** | CASET `00 00 01 3F`, RASET `00 00 01 DF` |
| Pixel format | RGB565, COLMOD written as **`0x01`** | init entry 61 |
| Init sequence | 63 entries at `app0.bin 0x0b3ec4` | see [`esphome/st77922-init-sequence.yaml`](../esphome/st77922-init-sequence.yaml) |
| QSPI clock | **80MHz** (`pclk_hz = 0x04C4B400`) | `l32r` at `app0.bin 0x113f9x` |
| Touch I²C address | **`0x55`**, 16-bit big-endian registers | vendor BSP + three sibling drivers |
| ES8311 codec | `0x18`, same I²C bus | BSP |
| LVGL orientation | ran **480x320 software-rotated** (`LV_DISP_ROT_90`) | `hres`/`vres` swap at VA `0x420043bd` |

**Two traps inside the dump.** A 60-entry table at `0x0b43d0` looks like an init
sequence but is the upstream driver's default for a *532x300* panel — it is
loaded only in the branch this board never takes. And the byte range around
`0x1007c0` is a shared `.data` parameter pool feeding both tables, not a third
sequence; an earlier pass mistook it for evidence of multiple panel profiles.

## Pinout

Vendor table and the shipped firmware's register writes agree on all of these.
Nothing here has been probed with a meter.

| Function | GPIO | Grade |
|---|---|---|
| LCD QSPI CS / CLK | 10 / 12 | vendor + firmware |
| LCD QSPI D0 / D1 / D2 / D3 | 11 / 13 / 14 / 9 | vendor + firmware |
| LCD reset | **tied to `EN` / CHIP_PU** — not independently resettable | vendor + schematic |
| LCD backlight | 41 | vendor + firmware |
| LCD tearing-effect (TE) | **42** — absent from every vendor pin table | firmware |
| Touch I²C SDA / SCL | 38 / 39 | vendor + firmware |
| Touch INT / RST | 47 / 48 (INT is 47, *not* the reverse) | vendor + schematic |
| microSD (4-bit SDIO) CLK / CMD | 5 / 4 | vendor |
| microSD D0 / D1 / D2 / D3 | 6 / 7 / 2 / 3 | vendor |
| Audio I²S MCLK / BCLK / LRCLK | 17 / 18 / 21 | vendor |
| Audio I²S DOUT / DIN | 15 / 16 | vendor *(see landmine)* |
| Amplifier enable (SC8002B SHUTDOWN) | 1 | vendor *(polarity disputed)* |
| RGB LED (single-wire addressable) | 40 | vendor |
| Battery sense (ADC1_CH7) | 8 | vendor |
| BOOT button | 0 | vendor |
| UART0 TX / RX | 43 / 44 | corrected — *see landmine* |
| Free expansion | 45 / 46 | vendor |

Touch I²C, the ES8311 codec and the 4-pin expansion I²C header are **one
physical bus**. GPIO38/39 are only free if both touch and audio are unused.

### Landmines

1. **The vendor table swaps UART0.** It prints `RXD0(IO43)` / `TXD0(IO44)`. In
   ESP32-S3 silicon U0TXD is GPIO43 and U0RXD is GPIO44. The table is backwards.
2. **Two byte-different copies of the spec PDF**, both stamped `V1.0 / First
   Release / 2025-06-14`, disagree on which I²S pin is output and which is input.
3. **The touch address is disputed in vendor material.** The spec PDF says
   `0x38`. Every working driver — the factory BSP, Espressif's `st7123` and
   `st77926`, and the merged xiaozhi port — says `0x55`. The ST77922 datasheet's
   own I²C section gives no address at all. Settle by bus scan.
4. **Amplifier polarity is genuinely unresolved.** Two verifiers reached
   opposite conclusions and each marked its own "confirmed". The pin is named
   SHUTDOWN, the vendor table says "low level enable", and the xiaozhi port
   passes `pa_inverted = true` — three votes for active-low. Do not trust the
   active-high reading.
5. **The backlight's boot state is not established.** "GPIO41 gate pulldown, so
   dark until driven" is *inferred* from PDF text-extraction, which gives label
   positions, not connectivity. This is the claim most likely to cost a session,
   because a dark backlight and a failed panel init look identical.
6. **Colour order rests on an inferred byte.** MADCTL's payload is not in the
   flash image — its pointer lands in `.bss`, so `0x00` is deduced from "GCC puts
   zero initialisers in .bss". Nine of the 63 payloads are like this.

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

Five traps, each verified in source:

1. **COLMOD cannot be overridden, and the vendor disagrees with ESPHome.** The
   factory writes `3Ah = 0x01`; ESPHome writes `0x55` and *rejects* a `3Ah` in
   your sequence (`mipi_spi/display.py:276-279`). The escape hatch is a
   `PAGESEL` 0xFE/0xFF in the sequence — this panel pages on 0xF0/0xF1/0xF2, so
   the guard is live. **This gates the entire display and can only be settled by
   flashing.**
2. **`rotation: 90` on `model: CUSTOM` will set a bit this chip may not have.**
   `DriverChip("CUSTOM")` carries no defaults, so `transforms` returns the full
   `{mirror_x, mirror_y, swap_xy}` set (`mipi/__init__.py:397-405`), which makes
   `rotation_as_transform` take the hardware path and OR in `MADCTL_MV` (`0x20`,
   `mipi/__init__.py:133, 587`). Two independent codebases state the ST77922
   cannot swap axes in hardware. Bring up at `rotation: 0`.
3. **`draw_rounding` defaults to 1** (`mipi_spi/display.py:210`) but the ST77922
   is dual-gate and needs 4-pixel alignment. Wrong value corrupts partial
   redraws intermittently — which reads exactly like a bus or clock fault.
4. **No backlight support in `mipi_spi`.** GPIO41 must be driven separately
   (`ledc` output + `monochromatic` light, or the display's `enable_pin:`).
5. **No TE support.** The vendor built a whole GPIO42 tearing-effect subsystem
   with an ISR and two semaphores. ESPHome has no equivalent, so expect tearing
   on full-frame redraws.

Also note: **the factory runs the panel 28% over spec.** 80MHz against the
datasheet's 62.5MHz maximum write clock. ESPHome offers only 80 / 40 / 26.67MHz,
so there is no in-spec-and-fast option — 40MHz is the conservative start.

**Reset is the residual risk of `EN`-tied LCD reset.** `mipi_spi` does not
require a `reset_pin`; when absent it prepends `SWRESET` + 10ms. But a soft
reboot (OTA, `esp_restart`, watchdog) never toggles `EN`, so a wedged panel has
no recovery path from YAML.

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
- `components/mipi_spi/models/st77916.py` in-tree is the closest style
  precedent for how a model file should cite its provenance.

Treat the vendor wiki, spec PDF and schematic as **one** source, and the xiaozhi
and Freenove ports as **one** lineage (they share 46 init commands). The only
genuinely independent leg is this board's own binary.

## Restoring the factory firmware

Write this down before the first erase, not after. BOOT is GPIO0, RESET acts on
CHIP_PU; hold BOOT while tapping RESET to force download mode.

```bash
esptool --port /dev/cu.usbmodem* --baud 230400 write-flash --flash-size keep --flash-mode keep --flash-freq keep 0x0 backup/stock-firmware-ES3C35P.bin
```

`keep` preserves the mode/size/frequency already encoded in the dump's own
bootloader header (`qio120`, 16MB). sha256 of the image:
`cb90e3d245a402ec9ea79cc464dfa15b4f31a349f39fda4e548a15117b9971cd`.
