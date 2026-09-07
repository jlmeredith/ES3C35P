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

**Nothing has been flashed to this board yet.** The vendor image is still on it,
and is backed up. What exists here is the ported dashboard layer and a hardware
profile assembled from the board's own firmware.

The bring-up is not a blank sheet. Two things carry most of it:

- **The panel's real initialisation sequence is already recovered** — 56
  commands in [`esphome/st77922-init-sequence.yaml`](esphome/st77922-init-sequence.yaml),
  decoded out of this board's own factory image rather than adapted from another
  vendor's board, and validated through ESPHome's own sequence parser.
- **Neither half of the display needs new C++.** `mipi_spi` takes a `CUSTOM`
  quad-SPI model from YAML, and ESPHome already ships `st7123`, a Sitronix touch
  platform whose register map matches the ST77922's integrated controller
  exactly. Both are unproven on this silicon, but the expensive path — writing
  and maintaining an external component — is probably avoidable.

Read [docs/HARDWARE.md](docs/HARDWARE.md) before writing any config. It grades
every claim by how it was established, and it lists five ESPHome traps that each
produce a black or garbled screen with no error in the log. The most likely way
this bring-up goes wrong is a day spent blaming the init sequence, which is the
best-verified artifact here.

## Layout

- `esphome/` — `rooms.yaml` is the single source of truth; `generate.py` expands
  it and `preview.py` renders the result before flashing. Ported unchanged from
  the sibling project and verified to produce byte-identical output.
- `esphome/st77922-init-sequence.yaml` — the panel init sequence, with its
  provenance and the two decoys in the dump that look like it.
- `docs/HARDWARE.md` — hardware profile, pinout, landmines, ESPHome traps, prior
  art, and how to put the factory firmware back.
- `backup/stock-firmware-ES3C35P.bin` — the full 16MB vendor image. It cannot be
  regenerated once ESPHome writes the flash.
