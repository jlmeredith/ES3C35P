# ES3C35P

Home Assistant wall dashboard for the **LCDwiki ES3C35P** — the 3.5" ESP32-S3
display board with the USB-C connector — running ESPHome.

This is the second display in the house. The first, a Sunton ESP32-3248S035C,
lives in [its own repo](https://github.com/jlmeredith/ESP32-3248S035) and is
finished and working. The two look interchangeable on a desk and are not
interchangeable in any other sense.

## Why this is a separate project

| | ESP32-3248S035C | **ES3C35P** |
|---|---|---|
| MCU | ESP32-D0WD-V3, Xtensa LX6 | **ESP32-S3**, Xtensa LX7 |
| PSRAM / flash | none / 4MB | **8MB OPI / 16MB** |
| USB | CH340 bridge | **native USB-Serial/JTAG**, USB-C |
| Panel | ILI9488, 1-bit SPI, 18-bit RGB666 | **ST77922, quad SPI**, RGB565 |
| Geometry | 480x320 landscape | **320x480 portrait** |
| Touch | GT911, separate chip | **integrated into the ST77922** |
| Audio / SD | FM8002A amp, SD over SPI | ES8311 codec, SD over 4-bit SDIO |

Not one GPIO is shared, and not one driver. What *does* cross over is the
dashboard: same rooms, same layout, same Home Assistant bindings. Both panels
are 480x320 worth of pixels, so the UI ports across a rotation rather than a
redesign.

## Status

**Working.** The panel, touch and the Home Assistant rooms dashboard all run
under ESPHome 2026.8.2. Two configs live here and they are necessarily
separate, because LVGL and a test-pattern `lambda:` cannot share a display:

- [`esphome/es3c35p-rooms.yaml`](esphome/es3c35p-rooms.yaml) — **the
  dashboard.** 480x320 landscape, four room pages, climate control and sixteen
  device toggles, generated from `rooms.yaml`.
- [`esphome/es3c35p-diag.yaml`](esphome/es3c35p-diag.yaml) — the PH1 bring-up
  diagnostic. Keep it. It is the layered test pattern that settles colour
  order, inversion, geometry and draw alignment from one photograph, and it is
  the right thing to flash first if the panel ever comes up wrong again.

What the bring-up settled, and what it cost:

- **The init sequence was never the problem.** All 56 commands, decoded from
  this board's own factory image, ran clean first time. The flagged blocker —
  that ESPHome forces COLMOD `0x55` where the vendor writes `0x01` — was a
  false alarm; the panel accepts both.
- **The real blocker was reset.** The LCD reset line is tied to `CHIP_PU`, and
  a reset over native USB-Serial/JTAG does not toggle it. The symptom is a
  black screen with a completely clean log. The fix is to physically unplug the
  USB-C cable. Read
  [that section](docs/HARDWARE.md#the-one-that-actually-cost-the-session)
  before debugging anything else.
- **Landscape belongs to LVGL, not the display.** The long-running argument in
  the sources about whether the ST77922 can swap axes in hardware turned out to
  be answerable but not load-bearing: ESPHome rejects `rotation:` on a display
  under LVGL, and `lvgl: rotation: 90` drives the panel's MADCTL itself. The
  touchscreen correctly needs no `transform:`. See
  [How landscape actually happens](docs/HARDWARE.md#how-landscape-actually-happens-lvgl-not-the-display).

Read [docs/HARDWARE.md](docs/HARDWARE.md) before changing any config. It grades
every claim by how it was established — probed, firmware, vendor or inferred —
and it lists the traps that each produce a black or garbled screen with no
error in the log.

## Layout

- `esphome/es3c35p-rooms.yaml` — the dashboard. `rooms.yaml` is the single
  source of truth; `generate.py` expands it into the six `generated_*.yaml`
  fragments the config `!include`s, and `preview.py` renders the layout before
  flashing.
- `esphome/es3c35p-diag.yaml` — the bring-up diagnostic test pattern.
- `esphome/st77922-init-sequence.yaml` — the panel init sequence, with its
  provenance and the two decoys in the dump that look like it.
- `docs/HARDWARE.md` — hardware profile, pinout, landmines, ESPHome traps, prior
  art, and how to put the factory firmware back.
- `backup/stock-firmware-ES3C35P.bin` — the full 16MB vendor image. It cannot be
  regenerated once ESPHome writes the flash.
