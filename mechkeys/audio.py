"""Sound synthesis and low-latency playback engine.

- Press + release sounds derived from each profile (key-up always matches key-down).
- Random pitch/amplitude jitter per press so no two keystrokes sound identical.
- Optional WAV sample loading for custom sound packs.
- Overlapping playback, clipping protection, minimal CPU/RAM.
"""
import os
import threading
from pathlib import Path

import numpy as np

try:
    import sounddevice as sd
    _SD_OK = True
except Exception:  # pragma: no cover - sounddevice missing on some build machines
    sd = None
    _SD_OK = False

SR = 44100
MAX_BUFFER_SAMPLES = 10_000_000  # safety cap (~227 s at 44.1 kHz)


def _highpass_noise(n: int, cutoff: float, rng: np.random.Generator) -> np.ndarray:
    noise = rng.standard_normal(n).astype(np.float32)
    if cutoff <= 0 or n == 0:
        return noise
    rc = 1.0 / (2 * np.pi * cutoff)
    dt = 1.0 / SR
    alpha = rc / (rc + dt)
    out = np.zeros(n, dtype=np.float32)
    prev_in = 0.0
    prev_out = 0.0
    for i in range(n):
        out[i] = alpha * (prev_out + noise[i] - prev_in)
        prev_in = noise[i]
        prev_out = out[i]
    return out


def _waveshape(freq: float, t: np.ndarray, wave: str) -> np.ndarray:
    x = 2 * np.pi * freq * t
    if wave == "square":
        return np.sign(np.sin(x)).astype(np.float32)
    if wave == "saw":
        return (2 * (t * freq - np.floor(0.5 + t * freq))).astype(np.float32)
    return np.sin(x).astype(np.float32)


def synth(profile, key_class: str = "normal", variant: int = 0) -> np.ndarray:
    """Generate a mono float32 press buffer for the given profile + key class."""
    from .profiles import KEY_CLASSES

    kc = KEY_CLASSES.get(key_class, KEY_CLASSES["normal"])
    seed = variant * 9973 + hash(profile.name) % 100000
    rng = np.random.default_rng(seed)

    fj = 1.0 + rng.uniform(-profile.body_pitch_jitter, profile.body_pitch_jitter)
    cj = 1.0 + rng.uniform(-profile.click_pitch_jitter, profile.click_pitch_jitter)

    freq = profile.body_freq * kc["freq_mul"] * fj
    dur = 0.09 * kc["dur_mul"]
    amp = kc["amp_mul"]

    n = int(SR * dur)
    if n < 64:
        n = 64
    t = np.arange(n) / SR

    click_n = min(n, int(SR * 0.012))
    click_env = np.exp(-np.arange(click_n) / (SR * max(profile.click_decay, 1e-4)))
    click = (
        _highpass_noise(click_n, profile.click_hp, rng)
        * click_env
        * profile.click_amp
        * cj
    )

    body_env = np.exp(-t / max(profile.body_decay, 1e-4))
    body = (
        _waveshape(freq, t, profile.body_wave) * body_env * profile.body_amp
    )
    if profile.body_freq2 > 0:
        body += (
            _waveshape(profile.body_freq2 * fj, t, profile.body_wave)
            * body_env
            * profile.body_freq2_amp
        )
    body += rng.standard_normal(n).astype(np.float32) * body_env * profile.noise_mix * 0.3

    # release tail appended to press buffer (short "let-go" thud)
    rel_n = min(n, int(SR * profile.release_decay * 3))
    if rel_n > 0:
        rel_t = np.arange(rel_n) / SR
        rel_env = np.exp(-rel_t / max(profile.release_decay, 1e-4))
        rel = (
            np.sin(2 * np.pi * freq * 0.7 * rel_t) * rel_env * profile.release_amp
        )
        body[-rel_n:] += rel

    buf = np.zeros(n, dtype=np.float32)
    buf[:click_n] += click
    buf += body
    buf *= amp

    peak = float(np.max(np.abs(buf))) if buf.size else 1.0
    if peak > 0:
        buf = buf / peak * 0.9
    fade = int(SR * 0.002)
    if fade < n:
        buf[-fade:] *= np.linspace(1, 0, fade)

    buf = buf * (1.0 + rng.uniform(-0.05, 0.05))
    return buf.astype(np.float32)


def synth_release(profile, key_class: str = "normal", variant: int = 0) -> np.ndarray:
    """Generate the key-up sound for a profile/key class.

    Softer than the press, shorter, and derived from the same timbre so it
    always feels like the same physical switch.
    """
    from .profiles import KEY_CLASSES

    kc = KEY_CLASSES.get(key_class, KEY_CLASSES["normal"])
    seed = variant * 31337 + hash(profile.name + "release") % 100000
    rng = np.random.default_rng(seed)

    fj = 1.0 + rng.uniform(-profile.body_pitch_jitter * 0.5, profile.body_pitch_jitter * 0.5)
    freq = profile.body_freq * kc["freq_mul"] * 0.9 * fj
    dur = 0.05 * kc["dur_mul"]
    amp = kc["amp_mul"] * 0.45

    n = int(SR * dur)
    if n < 32:
        n = 32
    t = np.arange(n) / SR

    body_env = np.exp(-t / max(profile.release_decay, 1e-4))
    body = (
        np.sin(2 * np.pi * freq * t) * body_env * profile.release_amp * 0.6
    )
    body += rng.standard_normal(n).astype(np.float32) * body_env * profile.noise_mix * 0.15

    buf = np.zeros(n, dtype=np.float32)
    buf += body
    buf *= amp

    peak = float(np.max(np.abs(buf))) if buf.size else 1.0
    if peak > 0:
        buf = buf / peak * 0.9
    fade = int(SR * 0.0015)
    if fade < n:
        buf[-fade:] *= np.linspace(1, 0, fade)

    buf = buf * (1.0 + rng.uniform(-0.03, 0.03))
    return buf.astype(np.float32)


def synth_variants(profile, key_class: str = "normal", count: int = 4):
    return [synth(profile, key_class, v) for v in range(count)]


def synth_release_variants(profile, key_class: str = "normal", count: int = 4):
    return [synth_release(profile, key_class, v) for v in range(count)]


# ── Optional WAV sample loading ─────────────────────────────────────────


def _load_wav(path: str | Path) -> np.ndarray | None:
    """Load a mono WAV file as float32 in [-1, 1]. No external deps."""
    try:
        import wave
        with wave.open(str(path), "rb") as w:
            n_channels = w.getnchannels()
            sampwidth = w.getsampwidth()
            n_frames = w.getnframes()
            framerate = w.getframerate()
            raw = w.readframes(n_frames)
    except Exception:
        return None
    if n_frames == 0 or sampwidth not in (1, 2, 4):
        return None
    try:
        if sampwidth == 1:
            data = np.frombuffer(raw, dtype=np.uint8).astype(np.float32)
            data = (data - 128) / 128.0
        elif sampwidth == 2:
            data = np.frombuffer(raw, dtype="<i2").astype(np.float32) / 32768.0
        else:
            data = np.frombuffer(raw, dtype="<i4").astype(np.float32) / 2147483648.0
    except Exception:
        return None
    if n_channels > 1:
        data = data.reshape(-1, n_channels).mean(axis=1)
    peak = float(np.max(np.abs(data))) if data.size else 0.0
    if peak > 0:
        data = data / peak * 0.95
    return data.astype(np.float32)


def load_samples(directory: str | Path) -> dict[str, list[np.ndarray]]:
    """Load all WAV files in a directory, keyed by stem name.

    Returns {} if directory missing or unreadable. Safe to call repeatedly.
    """
    samples: dict[str, list[np.ndarray]] = {}
    try:
        d = Path(directory)
        if not d.is_dir():
            return samples
        for p in sorted(d.glob("*.wav")):
            buf = _load_wav(p)
            if buf is not None and buf.size > 0:
                samples.setdefault(p.stem, []).append(buf)
    except Exception:
        pass
    return samples


# ── Low-latency mixer ───────────────────────────────────────────────────


class AudioEngine:
    """Low-latency mixer that plays overlapping press/release buffers."""

    def __init__(self, sr: int = SR, volume: float = 0.6):
        if not _SD_OK:
            raise RuntimeError("sounddevice is not available; install it for audio")
        self.sr = sr
        self.volume = float(volume)
        self.voices: list = []
        self.lock = threading.Lock()
        self.stream = sd.OutputStream(
            samplerate=sr,
            channels=1,
            dtype="float32",
            callback=self._callback,
            blocksize=256,
            latency="low",
        )
        self.stream.start()

    def _callback(self, outdata, frames, time_info, status):
        buf = np.zeros(frames, dtype=np.float32)
        with self.lock:
            new_voices = []
            for data, pos in self.voices:
                remaining = len(data) - pos
                if remaining <= 0:
                    continue
                n = min(frames, remaining)
                buf[:n] += data[pos:pos + n]
                new_pos = pos + n
                if new_pos < len(data):
                    new_voices.append((data, new_pos))
            self.voices = new_voices
        outdata[:, 0] = np.clip(buf * self.volume, -1.0, 1.0)

    def play(self, data) -> None:
        if isinstance(data, (list, tuple)):
            import random
            data = random.choice(data)
        if data is None:
            return
        arr = np.asarray(data, dtype=np.float32)
        if arr.size == 0 or arr.size > MAX_BUFFER_SAMPLES:
            return
        if not np.all(np.isfinite(arr)):
            return
        with self.lock:
            self.voices.append((arr, 0))

    def set_volume(self, v: float) -> None:
        self.volume = max(0.0, min(1.0, float(v)))

    def close(self) -> None:
        try:
            self.stream.stop()
            self.stream.close()
        except Exception:
            pass
