#!/usr/bin/env python3
"""Generate esphome/audio/speaker-test-tone.wav: 16 kHz mono 16-bit, ~2.4 s.

Three notes (C5 E5 G5), then a 200 Hz -> 4 kHz sweep. Pure stdlib, no numpy,
so it runs on /usr/bin/python3 (arm64) and takes well under a second.
"""
import math
import struct
import wave
from pathlib import Path

RATE = 16000
OUT = Path(__file__).resolve().parent.parent / "esphome" / "audio" / "speaker-test-tone.wav"


def tone(freq, secs, amp=0.5):
    n = int(RATE * secs)
    fade = int(RATE * 0.01)
    for i in range(n):
        env = min(1.0, i / fade, (n - i) / fade)
        yield amp * env * math.sin(2 * math.pi * freq * i / RATE)


def silence(secs):
    for _ in range(int(RATE * secs)):
        yield 0.0


def sweep(f0, f1, secs, amp=0.5):
    n = int(RATE * secs)
    fade = int(RATE * 0.02)
    phase = 0.0
    for i in range(n):
        f = f0 * (f1 / f0) ** (i / n)   # exponential sweep
        phase += 2 * math.pi * f / RATE
        env = min(1.0, i / fade, (n - i) / fade)
        yield amp * env * math.sin(phase)


samples = []
for f in (523.25, 659.25, 783.99):
    samples += tone(f, 0.25)
    samples += silence(0.05)
samples += silence(0.15)
samples += sweep(200, 4000, 1.0)
samples += silence(0.2)

OUT.parent.mkdir(parents=True, exist_ok=True)
with wave.open(str(OUT), "wb") as w:
    w.setnchannels(1)
    w.setsampwidth(2)
    w.setframerate(RATE)
    w.writeframes(b"".join(struct.pack("<h", int(max(-1, min(1, s)) * 32767)) for s in samples))
print(f"{OUT} {OUT.stat().st_size} bytes, {len(samples)/RATE:.2f} s")
