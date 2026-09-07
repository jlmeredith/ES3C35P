# backup/

The 16MB factory image read off this board before ESPHome overwrote its flash
belongs here, as `stock-firmware-ES3C35P.bin`. It is **not** in this repo and
never has been in its published history — it is LCDwiki's compiled firmware and
they grant no licence to redistribute it.

What is published instead:

- **sha256** `cb90e3d245a402ec9ea79cc464dfa15b4f31a349f39fda4e548a15117b9971cd`
  — so you can tell whether your board carries the same image this project's
  `firmware`-graded claims were decoded from.
- **Every byte offset** those claims were read at, in `../docs/HARDWARE.md`.
- **The decoded init sequence itself**, in `../esphome/st77922-init-sequence.yaml`
  — which is also published, independently, in LCDwiki's own Arduino examples.

If you have one of these boards and have not flashed it yet, dump it now. See
[Restoring the factory firmware](../docs/HARDWARE.md#restoring-the-factory-firmware).
