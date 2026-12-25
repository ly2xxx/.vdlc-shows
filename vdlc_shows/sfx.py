"""The room and its sounds: laughs, groans, applause, stings and machines.

Everything is made from noise and oscillators, so a show needs no sample library and owns every sound it plays. Each function gives
a mono float32 array at RATE; cue("big laugh", seconds) is the sound of a script's beat.
"""
from __future__ import annotations

import zlib

import numpy as np
from scipy.signal import butter, fftconvolve, lfilter, sosfilt

RATE = 24000


def _rng(seed: int) -> np.random.Generator:
    return np.random.default_rng(seed)


def _band(x: np.ndarray, lo: float, hi: float, order: int = 2) -> np.ndarray:
    return sosfilt(butter(order, [lo, hi], btype="band", fs=RATE, output="sos"), x)


def _low(x: np.ndarray, hz: float) -> np.ndarray:
    return sosfilt(butter(2, hz, btype="low", fs=RATE, output="sos"), x)


def _high(x: np.ndarray, hz: float) -> np.ndarray:
    return sosfilt(butter(2, hz, btype="high", fs=RATE, output="sos"), x)


def _resonator(x: np.ndarray, hz: float, bw: float) -> np.ndarray:
    r = np.exp(-np.pi * bw / RATE)
    a = [1, -2 * r * np.cos(2 * np.pi * hz / RATE), r * r]
    return lfilter([1 - r], a, x)


def _room(x: np.ndarray, seconds: float = 0.45, wet: float = 0.25, seed: int = 9) -> np.ndarray:
    n = int(seconds * RATE)
    ir = _rng(seed).standard_normal(n) * np.exp(-np.linspace(0, 7, n))
    ir = _low(ir, 4000)
    tail = fftconvolve(x, ir)[: len(x)]
    tail *= np.abs(x).max() / (np.abs(tail).max() + 1e-9)
    return x * (1 - wet) + tail * wet


def _envelope(n: int, attack: float, release: float) -> np.ndarray:
    t = np.arange(n) / RATE
    env = np.minimum(1.0, t / max(attack, 1e-3))
    tail = n / RATE - release
    return env * np.clip(1 - (t - tail) / release, 0, 1) if release > 0 else env


def _norm(x: np.ndarray, peak: float) -> np.ndarray:
    return (x / (np.abs(x).max() + 1e-9) * peak).astype(np.float32)


band, low, room, envelope, norm = _band, _low, _room, _envelope, _norm   # for the sounds of a program that is no show


def _voice(n: int, f0: float, glide: float, formants, rng) -> np.ndarray:
    """One laughing (or groaning) voice: a buzzy pitch train through vowel resonances."""
    t = np.arange(n) / RATE
    pitch = f0 * (1 + glide * t / (n / RATE)) * (1 + 0.04 * np.sin(2 * np.pi * rng.uniform(4, 7) * t))
    phase = 2 * np.pi * np.cumsum(pitch) / RATE
    buzz = sum(np.sin(k * phase) / k ** 1.2 for k in range(1, 14))
    buzz = buzz + 0.35 * rng.standard_normal(n)
    return sum(_resonator(buzz, f, bw) * g for f, bw, g in formants)


def _crowd_voices(seconds, people, rate, glide, f0s, formants, seed, duty=0.55):
    rng = _rng(seed)
    n = int(seconds * RATE)
    out = np.zeros(n)
    t = np.arange(n) / RATE
    for _ in range(people):
        start = rng.uniform(0, 0.35)
        f0 = rng.uniform(*f0s)
        v = _voice(n, f0, glide * rng.uniform(0.5, 1.5), formants, rng)
        syll = rng.uniform(*rate)
        gate = 0.5 + 0.5 * np.sin(2 * np.pi * syll * t + rng.uniform(0, 6.3))
        gate = np.clip((gate - (1 - duty)) / duty, 0, 1) ** 1.5
        life = rng.uniform(0.55, 1.0) * seconds
        env = np.clip((t - start) / 0.08, 0, 1) * np.clip(1 - (t - start) / life, 0, 1) ** 0.7
        out += v * gate * env * rng.uniform(0.4, 1.0)
    return out


def laugh(seconds: float = 1.6, size: float = 1.0, seed: int = 1) -> np.ndarray:
    a = [(750, 130, 1.0), (1150, 160, 0.6), (2600, 300, 0.2)]
    e = [(520, 120, 1.0), (1700, 200, 0.5), (2500, 300, 0.2)]
    x = _crowd_voices(seconds, int(22 * size), (4.2, 6.2), -0.25, (130, 300), a, seed)
    x += 0.6 * _crowd_voices(seconds, int(10 * size), (4.5, 6.8), -0.2, (180, 320), e, seed + 50)
    x += 0.15 * _band(_rng(seed).standard_normal(len(x)), 400, 3000) * _envelope(len(x), 0.1, seconds * 0.7)
    x = _high(x, 120)
    return _norm(_room(x) * _envelope(len(x), 0.05, seconds * 0.5), 0.55 * min(1.3, size))


def groan(seconds: float = 1.0, seed: int = 2) -> np.ndarray:
    o = [(500, 120, 1.0), (850, 140, 0.6), (2400, 300, 0.15)]
    x = _crowd_voices(seconds, 18, (0.6, 1.0), -0.35, (100, 220), o, seed, duty=0.9)
    return _norm(_room(_high(x, 90)) * _envelope(len(x), 0.12, seconds * 0.6), 0.4)


def murmur(seconds: float = 1.4, seed: int = 3) -> np.ndarray:
    """The crowd shouting out guesses."""
    mixed = [(650, 150, 1.0), (1500, 200, 0.6), (2600, 300, 0.25)]
    x = _crowd_voices(seconds, 16, (2.0, 3.4), 0.1, (120, 260), mixed, seed, duty=0.7)
    return _norm(_room(_high(x, 120)) * _envelope(len(x), 0.08, 0.5), 0.45)


def applause(seconds: float = 2.0, density: float = 260, seed: int = 4) -> np.ndarray:
    rng = _rng(seed)
    n = int(seconds * RATE)
    out = np.zeros(n + RATE // 10)
    clap_len = int(0.025 * RATE)
    shape = np.exp(-np.linspace(0, 9, clap_len))
    for _ in range(int(density * seconds)):
        at = rng.integers(0, n)
        burst = _band(rng.standard_normal(clap_len), rng.uniform(700, 1400), rng.uniform(2200, 4200)) * shape
        out[at:at + clap_len] += burst * rng.uniform(0.3, 1.0)
    out = out[:n]
    return _norm(_room(out, 0.6, 0.3) * _envelope(n, 0.15, seconds * 0.45), 0.5)


def cheer(seconds: float = 2.2, seed: int = 5) -> np.ndarray:
    woo = [(400, 120, 1.0), (900, 150, 0.4), (2400, 300, 0.1)]
    x = _crowd_voices(seconds, 16, (0.5, 0.9), 0.3, (220, 420), woo, seed, duty=0.85)
    return _norm(_room(_high(x, 150)) * _envelope(len(x), 0.1, seconds * 0.6), 0.4) + applause(seconds, 300, seed) * 0.8


def gasp(seconds: float = 0.9, seed: int = 6) -> np.ndarray:
    rng = _rng(seed)
    n = int(seconds * RATE)
    x = sum(_resonator(rng.standard_normal(n), f, 250) for f in (900, 1600, 2600))
    env = np.clip(np.arange(n) / (0.25 * RATE), 0, 1) ** 2 * np.clip(1 - (np.arange(n) / RATE - 0.35) / 0.5, 0, 1)
    return _norm(_room(x * env), 0.45)


def _drum(n, tone, decay, noise_lo, noise_hi, rng):
    t = np.arange(n) / RATE
    body = np.sin(2 * np.pi * tone * t) * np.exp(-t * decay * 1.5)
    snare = _band(rng.standard_normal(n), noise_lo, noise_hi) * np.exp(-t * decay)
    return body * 0.6 + snare


def rimshot(seed: int = 7) -> np.ndarray:
    rng = _rng(seed)
    n = int(1.4 * RATE)
    out = np.zeros(n)
    hit = int(0.22 * RATE)
    out[:hit] += _drum(hit, 190, 30, 1500, 6000, rng) * 0.7
    out[int(0.16 * RATE):int(0.16 * RATE) + hit] += _drum(hit, 110, 22, 120, 1800, rng) * 0.8
    crash_at = int(0.34 * RATE)
    t = np.arange(n - crash_at) / RATE
    out[crash_at:] += _high(rng.standard_normal(n - crash_at), 5000) * np.exp(-t * 3.2) * 0.8
    out[crash_at:crash_at + hit] += _drum(hit, 200, 28, 1500, 6000, rng) * 0.6
    return _norm(_room(out, 0.3, 0.15), 0.6)


def _saw(freq: np.ndarray) -> np.ndarray:
    phase = np.cumsum(freq) / RATE
    return 2 * (phase % 1.0) - 1


def air_horn(seconds: float = 1.0) -> np.ndarray:
    n = int(seconds * RATE)
    t = np.arange(n) / RATE
    x = np.zeros(n)
    for hz in (233.1, 293.7, 349.2):
        x += _saw(np.full(n, hz) * (1 + 0.004 * np.sin(2 * np.pi * 7 * t)))
    x = _low(np.tanh(2.5 * x), 3500)
    gate = np.ones(n)
    for a, b in ((0.18, 0.24), (0.42, 0.48)):
        gate[int(a * RATE):int(b * RATE)] = 0.05
    return _norm(x * gate * _envelope(n, 0.02, 0.1), 0.5)


def sad_trombone() -> np.ndarray:
    notes = [(293.7, 0.32), (277.2, 0.32), (261.6, 0.32), (246.9, 1.1)]
    parts = []
    for i, (hz, dur) in enumerate(notes):
        n = int(dur * RATE)
        t = np.arange(n) / RATE
        wobble = 1 + (0.03 * np.sin(2 * np.pi * 6 * t) if i == 3 else 0)
        tone = _saw(np.full(n, hz) * wobble)
        bright = 600 + 1800 * np.clip(t / 0.12, 0, 1) * np.exp(-t * 1.5)
        tone = _low(tone, float(bright.mean()))
        parts.append(tone * _envelope(n, 0.04, 0.08))
    return _norm(_room(np.concatenate(parts), 0.4, 0.2), 0.5)


def error_chime() -> np.ndarray:
    """Two soft notes, the second lower: something has gone wrong, politely."""
    n = int(0.9 * RATE)
    out = np.zeros(n)
    for hz, at in ((659.3, 0.0), (466.2, 0.2)):
        first = int(at * RATE)
        t = np.arange(n - first) / RATE
        tone = sum(np.sin(2 * np.pi * hz * k * t) * level for k, level in ((1, 1.0), (2, 0.35), (3, 0.12)))
        out[first:] += tone * np.exp(-t * 5.5) * np.minimum(1.0, t / 0.006)
    return _norm(_room(out, 0.3, 0.15), 0.4)


def dial_up() -> np.ndarray:
    """A made-up modem: a few key tones, a carrier, then two machines hissing at each other."""
    rng, parts = _rng(10), []
    for low, high in ((697, 1336), (852, 1209), (770, 1477), (941, 1336)):
        t = np.arange(int(0.09 * RATE)) / RATE
        parts += [(np.sin(2 * np.pi * low * t) + np.sin(2 * np.pi * high * t)) * 0.35 * _envelope(len(t), 0.004, 0.01), np.zeros(int(0.04 * RATE))]
    t = np.arange(int(0.45 * RATE)) / RATE
    parts.append(np.sin(2 * np.pi * np.where(t < 0.25, 2100, 1300) * t) * 0.5 * _envelope(len(t), 0.02, 0.04))
    n = int(0.9 * RATE)
    steps = np.repeat(rng.choice([1200, 1800, 2400], n // 160 + 1), 160)[:n]   # the hiss jumps between three notes
    hiss = _band(rng.standard_normal(n), 900, 3200) + 0.5 * np.sin(2 * np.pi * np.cumsum(steps) / RATE)
    parts.append(hiss / np.abs(hiss).max() * 0.7 * _envelope(n, 0.03, 0.25))
    return _norm(_band(np.concatenate(parts), 300, 3400), 0.24)


def room_tone(samples: int, seed: int = 8) -> np.ndarray:
    """The quiet of the room, this many samples long: seconds would lose one to rounding."""
    return _norm(_low(_rng(seed).standard_normal(samples), 700), 0.012) if samples > 0 else np.zeros(0, np.float32)


def cue(beat: str, seconds: float) -> np.ndarray | None:
    """The sound for a script's beat, such as "big laugh", "rimshot" or "groans, then laughs". None for words with no sound."""
    b = beat.casefold()
    seed = zlib.crc32(b.encode()) % 1000
    for word, sound in (("rimshot", rimshot), ("air horn", air_horn), ("trombone", sad_trombone), ("error chime", error_chime), ("dial-up", dial_up)):
        if word in b:
            return sound()
    if "groan" in b:
        sad = groan(0.9, seed)
        return np.concatenate([sad, laugh(max(0.8, seconds - 0.7), 0.9, seed)]) if "laugh" in b else sad
    if "gasp" in b:
        return gasp()
    if "shout" in b:
        return murmur(seconds, seed)
    if "cheer" in b or "applause" in b or "roar" in b:
        return cheer(max(seconds, 1.6), seed)
    if "laugh" in b:
        return laugh(seconds + 0.4, 1.5 if "big" in b else 1.0, seed)
    return None
