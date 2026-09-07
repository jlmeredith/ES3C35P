# ES3C35P

Bring-up notes and an ESPHome hardware profile for the **LCDwiki ES3C35P** —
the 3.5" ESP32-S3 display board with the USB-C connector, sold as `ES3C35P`
(with speaker) or `ES3C35P-NS` (without).

It runs a Home Assistant wall dashboard, but that layer is private and not
published here. What is published is the part that was expensive to work out
and that nobody else had written down: what is actually on this board, how each
claim was established, and what ESPHome does with it.

It is the second such display in the house. The first was a Sunton
ESP32-3248S035C. The two look interchangeable on a desk and are not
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

**The panel and the touchscreen both work under ESPHome, with no new C++.**
Working config: [`esphome/es3c35p-diag.yaml`](esphome/es3c35p-diag.yaml).

Two things carried the bring-up, and both held:

- **The panel's real initialisation sequence** — 56 commands in
  [`esphome/st77922-init-sequence.yaml`](esphome/st77922-init-sequence.yaml),
  decoded out of this board's own factory image rather than adapted from another
  vendor's board. It ran clean on the first flash. It has since been diffed
  against the vendor's published Arduino source, which carries the same table,
  so every byte in it now has two independent sources.
- **Neither half of the display needed new C++.** `mipi_spi` takes a `CUSTOM`
  quad-SPI model from YAML, and ESPHome already ships `st7123`, a Sitronix touch
  platform whose register map matches the ST77922's integrated controller. Both
  worked as-is — the expensive path of writing and maintaining an external
  component was avoidable, and a
  [PR that took it](https://github.com/esphome/esphome/pull/18411) did not need
  to.

What actually cost the session was none of the flagged risks. The LCD reset line
on this board is tied to `EN`/`CHIP_PU`, so a reset over USB resets the CPU
without resetting the panel: the init sequence completes, the backlight lights,
frames clock at full rate, and the screen stays black until you physically
unplug it. `SWRESET` does not recover it.

Read [docs/HARDWARE.md](docs/HARDWARE.md) before writing any config. It grades
every claim by how it was established — probed / firmware / vendor / inferred —
and it records the traps that each produce a black or garbled screen with no
error in the log, including which of them turned out to be false alarms.

## Layout

- `esphome/es3c35p-diag.yaml` — the layered bring-up diagnostic. Each stage
  disambiguates the next, so one boot tells you which half is broken.
- `esphome/st77922-init-sequence.yaml` — the panel init sequence, with its
  provenance and the two decoys in the dump that look like it.
- `docs/HARDWARE.md` — hardware profile, pinout, landmines, ESPHome traps, prior
  art, what went back upstream, and how to put the factory firmware back.
- `backup/` — **empty here on purpose.** The full 16MB factory image was read
  off this board before ESPHome overwrote its flash, and everything in this repo
  that is graded *firmware* was decoded out of it. It is not redistributed:
  LCDwiki grant no licence to their compiled image. What is published instead is
  its sha256, the byte offsets every claim was read from, and the decoded init
  table — enough to verify a dump of your own, not enough to reconstruct theirs.
  If you have one of these boards, dump it before you flash anything; that
  window does not reopen.
